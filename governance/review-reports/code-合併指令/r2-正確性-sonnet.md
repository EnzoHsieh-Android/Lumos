severity: minor

### C1 標準輸出或錯誤輸出啟動時就是關的,合好了卻回離開碼 1(= 擋下)(be-api-compat)
severity: minor
blocking: 否
引句:「for f in (sys.stdout, sys.stderr):」
file: `scripts/merge_pr.py:691`
依據: repro: `python3.14 -B -c "import sys;sys.path.insert(0,'scripts');import merge_pr as m;m._main=lambda a:0;raise SystemExit(m.main(['1']))" 1>&-; echo rc=$?`
```
  File "/Users/enzo/orca/workspaces/lumos-toolchain/merge-guard/scripts/merge_pr.py", line 693, in main
    f.flush()
AttributeError: 'NoneType' object has no attribute 'flush'
rc=1
```
敘述:
- 用 `1>&-` 或 `2>&-` 啟動時,Python 把對應的 `sys.stdout` / `sys.stderr` 設成 `None`。
- `main` 新加的收尾迴圈只接 `OSError` 與 `ValueError`,所以 `None.flush()` 直接拋出。原本的回傳值 0 被蓋成 1,而 1 在檔頭的定義是「擋下」。
- 合併已經送出並成功時也一樣。
- 管線斷掉、關掉終端不會走到這裡,只有啟動時就沒有那個出口才會。
- ⚠ 觸發面很窄,所以我標 minor。若把「出口是關的」算進這次修補宣稱的「畫面斷」,照「離開碼說錯」應升 major。

歸因:有證據的修復回歸。同一支假的合併程式(`merge` 回 0)加 `1>&-`:修前 d79a1f4a 得 rc=0,修後 fb9c938c 得 rc=1,而且合併記號檔已寫出。

### C2 步驟腳本的註解裡提到沒給的 GitHub 變數,整趟判不出
severity: minor
blocking: 否
引句:「used = set(re.findall(r"\b(?:GITHUB|RUNNER)_[A-Z_]+\b", "\n".join((step.get("run", ""), *step["env"].values()))))」
file: `scripts/merge_pr.py:205`
依據: repro: `python3.14 -B -c "import sys;sys.path.insert(0,'scripts');import merge_pr as m;m._check_variables({'name':'n','run':'# 這一步不讀 GITHUB_TOKEN\necho ok\n','env':{}})"`
```
cloud_run.Stop: 流程檔的「n」那一步用到 GITHUB_TOKEN,這裡沒有給。改用步驟的 env: 帶進去,或在 scripts/merge_pr.py 的 GIVEN 補上
```
敘述:
- `run: |` 裡的 shell 註解是區塊文字的一部分,照樣被掃。一個完全不讀該變數的正常步驟會被判不出。
- 現在的 `ci.yml` 能通過(讀出 gates 的 12 步,沒有誤擋)。
- 以後有人在註解裡提到這類變數名,那個合併請求就合不了。方向是保守的,錯誤訊息也有指路。

歸因:有證據的修復回歸。修前沒有 `_check_variables`。

### 三問:四處修補
① **空行開頭的區塊:修好了。** 兩版跑同一組輸入:

| 輸入 | 修前 | 修後 |
|---|---|---|
| 開頭 1 行或 3 行空行 | 步驟內容變空,後面的步驟與 `other` 工作整個消失 | 全部讀到 |
| 空行後先接註解行 | 同上 | 全部讀到 |
| `- run: \|` 開頭接空行 | 同上 | 全部讀到 |
| `env` 區塊以空行開頭 | 同上 | 全部讀到 |
| 只含空白或 Tab 的行 | 判不出 | 正確讀出 |

- 整塊只有空行時,後面照樣讀得到,那一步會被「沒有要跑的東西」擋下(這句是讀程式推得的)。
- 結尾空行、空行後縮排更深、Tab 開頭,兩版結果相同。
- `|-` 兩版都判不出。

② **git 環境變數:修好了。**
- 在附加工作樹帶 `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE`、`GIT_COMMON_DIR`、`GIT_OBJECT_DIRECTORY`,修後 `Room` 建得起來,剩下的 `GIT_` 變數只有 `GIT_EDITOR`。
- 使用者的參照與 `core.bare` 跑完沒變。
- 修前那幾個變數全部留著,`git init` 直接失敗。
- 我只實跑到建出 `Room`,沒有跑完整的合併加取出。
- 重放腳本也有呼叫 `clean_env`。

③ **送出後不說成沒合:主路徑成立,例外是 C1。**
- 送出前的 `_say` 若拋錯,不會送出。
- 送出後 `_ask` 缺欄位會落到 `Sent`。
- 收尾部分:把終端關掉,修前修後各 2 次都有清暫存,步驟程序也都收掉。第 3 次的測試腳本卡在讀 pty,我中止了。
- `REFUSED` 在錯誤訊息被截到 200 字而漏掉記號時,只會退成「不知道」,方向保守(讀程式推得)。

④ **GitHub 變數:目前的流程檔成立,誤擋見 C2。**
- 主程式裡只讀 `CI` 與 `GITHUB_ACTIONS`,這兩個都有給。
- 合併請求形狀下 `GITHUB_HEAD_REF` 固定是 `pr`,跟線上的分支名不同。它只用在紅了之後的說明訊息,不影響判定,所以不列發現。

**其他修補處**
- `_no_stop` 改用 `raise_signal`,我只讀了程式,正常路徑沒看到問題。
- 主線紅綠改用 `_CI_RED` / `_CI_GREEN`;`cancelled` 之類會印「沒有定論」,符合預期。
- 合併請求檢查改用小寫比 `_CI_GREEN`,判定集合跟原本相同。

### pitfalls 與證據包
- 誤報: E0f6f57f9a429 理由:那一行只是在問目前是不是主執行緒,沒有共享狀態;併發類本 repo 判範圍外。
- 誤報: E387b9f456026, E4fdba03bd7e0, Ed448153897d0 理由:三處 `open` 都在 `with` 裡。
- 誤報: Ea88220510600 理由:`_mute` 開的 devnull 在 `dup2` 之後就關,只有 `dup2` 本身失敗才會漏一個描述元,而程序正要結束。
- Efd5da2dd1c6e(事件迴圈)、Ef346573f6e5f(熱路徑):同意表態「不適用」。
- E876b46d7022a(外呼逾時):這支的 `gh`、`git` 與步驟都有時間上限,同意。
- Eec3e726527a6(記憶體):輸出只讀最後 64KB,同意。
- Ec13ee3166176(並行):重放腳本已改用有上限的執行緒池。

### 固定席筆記
- 這次修補沒有改 `scripts/hooks/pre-push` 的行為,補丁裡只有它的簽章帳。整條分支對它的改動是多印一行合併指令提示。
- 因此 `bound-tests-gate`、`測試假綠形態`、`anchor-integrity`、`code-loop守衛main-direct盲區` 的合約不受影響。
- `授權與歸屬`:`merge_pr.py` 帶有 SPDX 兩行,檔頭講明不裝進消費專案。
- `測試執行器`、`arch-alignment-lens`、`test-quality-handbook` 這三篇只看了名稱與牽連檔清單,修補沒有碰它們管的程式。

跟這次修補無關的舊問題:沒有要另列的。我沒有跑 `test_lumos.py`。實驗目錄 `/tmp/lumos-seat-work/code-合併指令/正確性-sonnet` 已刪除,刪後沒有殘留的相關程序。
