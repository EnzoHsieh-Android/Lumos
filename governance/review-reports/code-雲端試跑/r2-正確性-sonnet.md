severity: major

上一輪的症狀大多修好了。仍有一條公開判定的漏洞(F1),另有三個合理改壞讓測試照綠(F2 到 F4)。

## F1 — 網址裡「含有」github.com/x/y 的別處遠端也被當成公開,未公開的那一行照樣送出去
severity: major
blocking: 是
引句:「form = re.compile(rf"(?:.*[/@])?{re.escape(host)}[:/]{re.escape(name)}(?:\.git)?/?", re.IGNORECASE)」
依據: repro: `python3.14 -c`,拿這個式子比三種遠端網址
```
https://gitlab.example/mirror/github.com/x/y.git True
/Users/me/ghq/github.com/x/y True
https://gitlab.example/x/y.git False
```
- **哪裡錯**:開頭的 `(?:.*[/@])?` 會吃掉任意前綴。別家主機的鏡像網址,或照 `github.com/擁有者/名稱` 擺放的本機複本,都被認成派工的那個專案。
- **端到端**:我在假的測試專案裡提交一行 `unpublished-line-xyz`,只用 `update-ref` 讓它出現在那個遠端的追蹤分支,再刪掉該行,跑 `send --diff`。
  - 修後,鏡像網址與本機路徑兩種都拿未公開提交當底,送出的差異含那一行。刪掉的行不掃秘密,所以會直接公開。
  - 修後的對照組(`gitlab.example/x/y.git`)底是公開提交,不含那一行。
  - 修前三種都含那一行。
- **另一條路,未能重現**:遠端的抓取網址是 GitHub、但 `pushurl` 指到私有庫時,推送後追蹤分支照樣前進,程式只看抓取網址。我要做的實驗被席位守衛擋下,所以只是讀碼推論。
- **最小修法**:只認固定幾種開頭並整串比對,例如 `(https?://([^/@]+@)?|ssh://([^/@]+@)?|[^/:]+@)?主機[:/]名稱`。有設 `pushurl` 或 `pushInsteadOf` 而指到別處的遠端不算公開。
- **歸因**:有證據的原有漏查(修補只堵住一部分)。兩版跑同一支腳本,結果如上。

## F2 — 估時「名字裡含它的全部加總」改成取最大值,測試照綠
severity: major
blocking: 是
引句:「secs = {u: START_SECS + sum(table.get(n, 0.0) for n in names) for u, names in runs.items()}」
依據: repro: 載入 `scripts/cloud_run.py`,把 `sum(...)` 換成 `max(..., default=0.0)`;耗時表放 86 支、各 30 秒
```
F2 orig refused
F2 mutant allowed
```
- **哪裡錯**:`t_cloud_run_send_refuses` 只用「一支 1 秒、一支 300 秒」,取最大值也一樣超時。
- **查證**:我把這個改壞套在臨時複本上跑那支測試,沒有新增紅燈。
- **後果**:很多支小測試加起來超時,正是上一輪「低估幾十倍照送」的原形,現在沒有測試守著。
- **最小修法**:加一例「每支單獨都放得下、加總放不下」。
- **歸因**:未判定。修前沒有這段行為,所以不算行為回歸,是修補帶進來的測試缺口。

## F3 — 斷言失敗標記少了左括號,別支的紅會算成目標抓到,測試照綠
severity: major
blocking: 是
引句:「for mark, how in ((f"✗ TIMEOUT {unit}:", "逾時"), (f"✗ {unit} EXCEPTION:", "例外"), (f"✗ FAILED {unit}(", ASSERTION)):」
依據: repro: 輸出檔內容是「`t_add` 零斷言」加「`✗ FAILED t_add_more(1 條斷言)`」,比對原版與改壞版的 `_how`
```
F3 沒有斷言失敗的紀錄 / 斷言
```
- **哪裡錯**:測試裡的改壞案例讓 `t_add` 與 `t_add_more` 一起用同一種方式失敗,分不出這兩支。
- **後果**:改壞版會在目標一條斷言都沒跑到時回「抓得到」。真實專案裡名字互為開頭的測試很多。
- **最小修法**:加一例「目標零斷言、同前綴的別支斷言紅」,預期判不出。
- **歸因**:未判定。修前沒有 `FAILED` 標記這段判斷。

## F4 — 「找不到這一趟」的 5 分鐘上限套到已找到的趟次,測試照綠
severity: major
blocking: 是
引句:「if run_id is None and waited >= find_limit:」
依據: repro: 拿掉 `run_id is None and`,讓假的狀態依序回 `in_progress`、`completed`,`find_limit=0`
```
in_progress u
completed u
F4 orig waited until completed
in_progress u
F4 mutant 找了 0 分鐘,in_progress,可能沒送到;晚點可以用編號再接一次
```
- **哪裡錯**:假的 gh 送出後立刻是 `completed`,沒有測試走過「找到了但還在跑」超過找尋上限的路。
- **後果**:改壞版會讓每一趟超過 5 分鐘的真實試跑中途放棄,並說可能沒送到。
- **最小修法**:用上面這組假狀態加一例。
- **歸因**:未判定。這是修補新增的上限。

## F5 — 送出逾時時把整份請求印到畫面,約 6 萬字
severity: minor
blocking: 否
引句:「print(f"不確定有沒有送到({err}),照編號去找")」
依據: file: `scripts/cloud_run.py:828`
- **哪裡錯**:`err` 是 `_ci_gh` 組的 `gh 執行失敗: {TimeoutExpired}`,裡面帶完整指令列,含 `request=…`。我用 6 萬字參數量 `str(TimeoutExpired)`,長度 60082。
- **影響**:接回用的那一行印在它後面,容易被洗掉。測試用的是短的假訊息,看不到。
- **最小修法**:逾時只印「逾時」,或把 `err` 截到 200 字。
- **歸因**:有證據的修復回歸。修前 `git show dd7cfd2f…:scripts/cloud_run.py` 第 759 行是 `if rc is not None and rc != 0:`,`rc` 為 None 時不印。

## F6 — 接回一趟確定送過的試跑,連不上 GitHub 時說「可能沒送到」
severity: minor
blocking: 否
引句:「raise NoVerdict(f"找了 {find_limit // 60} 分鐘,{now},可能沒送到;晚點可以用編號再接一次")」
依據: file: `scripts/cloud_run.py:697`
- **哪裡錯**:本機已有那一趟的結果檔、只是還判不出時,`wait` 仍重新找。`run list` 持續失敗,或那一趟排到 100 筆以外,就印這句。
- **查證**:讓 `_gh_json` 一直回錯誤,得到「GitHub 上還找不到這一趟(connect error),可能沒送到」。
- **最小修法**:本機結果檔裡已有 `run` 時,改說「暫時查不到」。
- **歸因**:有證據的修復回歸(訊息是新的)。修前沒有 `find_limit`,會等到 90 分鐘上限。

## F7 — 「手上還有沒推的」提示仍把任何遠端算成已推
severity: minor
blocking: 否
引句:「if req["mode"] != "diff" and (git(root, "status", "--porcelain", "-uno") or git(root, "rev-list", "-n1", "HEAD", "--not", "--remotes")):」
依據: file: `scripts/cloud_run.py:810`
- **哪裡錯**:HEAD 只推到鏡像、再用 `--commit <公開提交>` 送時,不提示這些提交不在這趟裡。
- **查證**:修前與修後都是 `rc 0`,提示沒有出現。
- **最小修法**:改用 `public_remotes` 的結果。
- **歸因**:有證據的原有漏查。

## 三問

**① 原問題修好了嗎**
- **整組測試**:在原 repo 跑 `-k t_cloud_run`,229 passed、0 failed。這些是作者的測試,我沒有逐一拿去跑修前版。
- **估時**:在真實 repo 上,`t_guard` 跑 3 次、2 台被擋下,訊息是 40 分鐘、會一起跑 86 支。
- **只推到別的遠端**:一般鏡像網址的對照組,修前會帶出那一行,修後不會。兩種特殊網址仍會(F1)。

**② 有沒有弄壞別的**
- **`git()` 加 `-c` 與逾時**:整組測試過;拿掉 `-c` 那組,掛鉤的檢查會紅。
- **`sections`**:連結換一般檔、刪除、改權限、空檔、空白與中文檔名、檔案換資料夾、幾種使用者 diff 設定,段數都跟檔數一致。
- **`shard_groups`**:讀真的 `ci.yml`,第 3、28 份得到 `['3 4', '27 28']`,總數 28。
- **流程檔 `filter: blob:none`**:用本機部分複製模擬,分支上的提交通過驗證,不存在的編號被擋下。這不是在 GitHub 上實跑。
- **新舊結果合併**:讀碼看,每台仍要對上編號、提交、工具版本與第 1 次執行,我沒找到湊出假「過」的路。
- **弄壞的**:F5、F6。

**③ 同一案例修前修後**
見各條歸因。F2 到 F4 是修補新增判斷的測試缺口,沒有修前行為可比。

## 改壞實驗
| 改壞 | 結果 |
|---|---|
| 公開網址式子放寬結尾 | 紅 |
| 送出逾時不再特別處理 | 紅 |
| `git()` 拿掉 `-c` | 紅 |
| 下載失敗訊息丟掉 | 紅 |
| 找尋上限套到已找到的趟次 | 綠(F4) |
| 斷言標記少左括號 | 綠(F3) |
| 估時加總改取最大 | 綠(F2) |
| 合併時舊結果蓋新結果 | 綠(不影響必要行為) |
| 判得出也顯示下載問題 | 綠(只是顯示) |
| 雲端驗提交放寬成 `refs/` | 綠(只有標籤指到的提交也會過) |
| 拿掉總等待上限 | 綠(修前就有的行為) |

斷言標記那一例,我的臨時複本在基準就有紅(`t_cloud_run_executes_and_records`,原因未查,當時機器負載約 200)。所以 F3 以直接呼叫 `_how` 的結果為準。

## 附加資料
- **固定席節點**:鏡頭逾時,沒有附。**證據包**:沒附上。兩者都沒有可逐條答的項目。
- **be-api-compat**:請求欄位沒有增減,`follow`、`finish` 等簽名的呼叫端都同步改了。
- **be-authz**:沒有新端點,流程檔權限仍是只讀。
- **與這次修補無關**:`known_tests` 會把測試檔字串裡頂格的 `def t_add` 也認成真測試(minor 級)。

臨時目錄已刪,repo 沒有改動。跑到一半看到另一個會談的 `mut.py` 程序,沒有動它。

共 7 條,blocking 4 條
