severity: minor

這次修補沒有找到能導致執行任意碼、資料外洩或密鑰外露的洞。四處點名的修補對原問題都有效。新找到一個 minor:收尾新加的那段讓離開碼在少數叫法下講錯。

### S1 標準輸出或標準錯誤是關著的時候,已經合進去了卻回離開碼 1(代表「擋下、沒有合」)
severity: minor
blocking: 否
引句:「for f in (sys.stdout, sys.stderr):」
file: `scripts/merge_pr.py:691`
依據: repro: `cd /tmp && python3.14 -B /Users/enzo/orca/workspaces/lumos-toolchain/merge-guard/scripts/merge_pr.py 7 >&- 2>/dev/null; echo rc=$?`(`/tmp` 不是 git 目錄,停在第一個 git 指令,不會對外)
```
兩個出口都開著 rc=2
關掉標準輸出 rc=1
關掉標準錯誤 rc=1
```
另用假的合併動作跑完整條 `main(["7"])`,修後與修前各一次:
```
== 修後(fb9c938cf)plain-stdout-closed rc=1 mark=merged
AttributeError: 'NoneType' object has no attribute 'flush'
== 修後 plain-stderr-closed rc=1 mark=merged
== 修前(d79a1f4a1)plain-stdout-closed rc=0 mark=merged
== 修前 plain-stderr-closed rc=0 mark=merged
```
敘述:
- **原因**:出口在啟動時就關著,Python 會把 `sys.stdout` 或 `sys.stderr` 設成 `None`。`main` 的 `finally` 對它呼叫 `flush`,丟出 `AttributeError`;這裡只接 `OSError`、`ValueError`,例外一路丟出去,Python 回 1。
- **影響**:合好(0)、判不出(2)、合了但要盯主線(3)全部變成 1。
- **攻擊路徑**:誰是使用者或照常操作的 AI;從哪是用 `>&-` 或 `2>&-` 叫指令,或父程序沒開這兩個出口;送什麼是任何合併請求編號;拿到什麼是「送出之後離開碼照實」這道保證被走過,呼叫端以為沒合。
- **為何只給 minor**:這種叫法少見,也拿不到執行權或資料。

歸因:有證據的修復回歸。查證指令是上面的重現與兩版對照,修前回 0,修後回 1。

## 三問

**① 原問題真的修好了嗎(修前 → 修後的行為)**

| 修補 | 輸入 | 修前 | 修後 |
|---|---|---|---|
| 空行開頭 | 一個或多個空行、只有空白、只有 Tab、空行後縮排更深、`- run: \|` 開頭 | 步驟內容變成只剩換行,後面的 `LAST` 步驟不見;只有空白那例是判不出 | 內容完整,`LAST` 照樣讀到 |
| 空行開頭 | 整段空白 | 安靜讀成空步驟 | 判不出 |
| git 變數 | `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE`、`GIT_OBJECT_DIRECTORY`、`GIT_COMMON_DIR` | 原問題我沒重跑修前 | `clean_env` 全部清掉 |
| 送出後畫面斷 | 標準輸出在送出時斷掉,同時暫存清不掉 | 回 120,印「判不出,沒有合」 | 回 0,改從標準錯誤講合進去了 |
| GitHub 變數 | `GITHUB_REPOSITORY`、`RUNNER_OS` | 照讀,跑的時候拿到空值 | 判不出,並點名變數 |

git 變數那格只驗了清除結果,沒有自己重跑附加工作樹的 alias 整條路。

**② 正常、錯誤與相鄰路徑**
- 現在的 `ci.yml` 在兩版都讀得出 12 個步驟,沒有被誤擋。
- `|-`、`|2`、`>`、單獨一個 `-` 的寫法在兩版都是判不出。
- `REFUSED` 只在「查到還沒合」時才用。`_ci_gh` 把錯誤訊息截到 200 字,若截掉了 `(mergePullRequest)`,結果是落到「不知道合進去沒有」,方向是安全的。
- 唯一壞掉的相鄰路徑是 S1。
- 「被叫停時的收尾」與「主線紅綠分法」只讀了程式,沒有自己發信號重現。

**③ 新發現在兩版的結果**:S1 修前回 0,修後回 1。

## 逐類

- **① 提示注入**:已看,無。
  - 合併衝突的檔名現在不跳脫中文(`quote=True`),但只收本倉庫的分支,印出前也經過 `_out_clean`。
  - 分支改到的 CLAUDE.md、RELEASING、技能檔與掛鉤那一行,內容都是固定文字。
- **② 讀寫與執行越界**:修補部分已看,無。
  - `GITHUB_WORKSPACE`、`RUNNER_TEMP`、`GITHUB_STEP_SUMMARY` 都指在暫存資料夾裡。
  - 步驟的環境仍是從頭給的。
  - 在整條分支的凍結材料裡用樣式搜信箱與常見密鑰格式,沒有命中。
- **③ 一步就繞過的守衛**:S1。
- **併發類檢核**:照派工判範圍外。證據包的 E0f6f57f9a429 屬這類,標誤報。
- **資源類**(Ed448153897d0、E387b9f456026、E4fdba03bd7e0、Ea88220510600):歸資源席,我不判。
- **`pitfalls-stack` 各題**:沒有找到可利用的面。`py-external satisfied` 這條表態,在「送出後不說成沒合」上與程式相符,例外是 S1 的離開碼。

我在自己的臨時目錄建了兩版複本做實驗,做完已用派工給的那一行指令刪掉。沒有改 repo 裡的檔,沒有跑測試總檔,也沒有對真的合併請求跑指令。
