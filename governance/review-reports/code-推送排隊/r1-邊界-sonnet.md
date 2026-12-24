severity: minor
模型:Claude Sonnet 5.6(claude-sonnet-5-6)

就邊界這個鏡頭,我沒找到會擋推送、略過檢查或弄壞資料的問題,只有兩條小的。

### F1 改到的測試如果前面有頂格字串行,就不會被當成「改到的測試」挑中
severity: minor
blocking: 否
引句:「改到的測試本身也會被挑中」
file: `scripts/lumos:88132`
依據: repro: 在臨時 repo 建一支測試,函式裡有三引號字串,字串內含頂格的 `import os`;只改最後一行 assert,再呼叫 `_affected_test_keys`
```
keys: ['test_x']                (缺 t_embedded)
hunk 標頭: @@ -7 +7 @@ import os
```
1. 函式名只從 hunk 標頭或 `+/-` 頂格的 def 行抽。git 預設把「前面最近一行以字母、`_`、`$` 開頭的行」放進標頭,repo 的 `.gitattributes` 沒設 `diff=python`。
2. 測試裡的內嵌腳本常有頂格行。改動落在那行之後,標頭就不是 `def t_…`,這支測試進不了第一類。
3. 現在影響範圍小:5166 支裡有 13 支是這種形狀。例如 `t_delguard`,頂格行之後還有 483 行。
4. 抽法本身是舊的。新的是本次計劃(S11 與〈範圍〉4)承諾改到的測試會被挑中。

### F2 Windows 的 Git Bash 上,掛鉤可能多印一行誤導人的「小程序壞了」
severity: minor
blocking: 否
引句:「排隊的小程序沒回報就結束了」
file: `scripts/push_queue.py:181`
依據: file: `scripts/push_queue.py:181`
1. **未能重現**(手邊沒有 Windows),以下是讀碼推論。
2. `_hold` 用 `os.getppid() == args.hook_pid` 判掛鉤還在不在。Git Bash 的 `$$` 是 MSYS 的程序號,原生 Windows Python 的父程序號是另一套,兩者對不上。
3. `acquire` 先印「這個平台沒有檔案鎖」,接著 `alive()` 為假,直接 `return 0`,不寫狀態檔。
4. 掛鉤於是再印「小程序沒回報就結束了」,叫人去跑 `hold --help` 查錯。檢查照跑,只是訊息誤導。
5. 可能的修法:`fd is None` 時先寫 `none`,再看 `alive()`。

### 試過、沒列成發現的
- **等待秒數**:`0`、`0060`、`nan`、阿拉伯數字都照規格處理(讀碼判定)。
- **鎖檔內容**:實跑了非物件 JSON、超深巢狀、非 UTF-8、空檔,都回「不知道是誰」。只有 `{"pid":Infinity,…}` 會丟 `OverflowError`,那要有人手動改鎖檔才會發生;掛鉤仍會照常跑檢查,所以不列。
- **HOME 是空字串**:`Path.home()` 變成 `/`。讀碼推論鎖目錄建不出來,會印原因後照跑。
- **掛鉤**:沒有不帶參數的 `wait`,不會被握鎖的小程序卡住。
- **自主迴圈**:只改守衛檔時 `code` 仍是空清單,整支跑的行為沒變。
- **守衛檔進關鍵字**:`anchor-baseline.json` 被當成文件排除,不會把泛用的 `governance` 帶進關鍵字。
- **anchor verify**:目前會紅(`pre-push`、`test_lumos.py` 的基準線不符)。分支頭是 wip,我當作作者還沒補簽,不列。

### 證據包判定
誤報: Eaa6c5744c5ec, E1cb66acddfb8, Ec0b18374f82c, Ecec7d97034a1 理由:鎖的檔案描述子是刻意握到程序結束;其餘是短命小程序裡的開檔與輪詢,程序結束即回收。

誤報: Efd5da2dd1c6e 理由:`push_queue.py` 沒有用事件迴圈。

### 圖譜鏡頭(前 8 篇)
以下依清單上的合約行與本次 diff 判斷,沒有逐篇開筆記全文,也沒跑它們綁的測試。

| 節點 | 會不會破壞 | 憑什麼 |
|---|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不會 | 掛鉤新增段在逐 ref 迴圈之前,只做排隊,不碰主線判定。 |
| `Systems/bound-tests-gate`(★INVARIANT★) | 不會 | `code-loop check` 逐支跑合約測試的路徑沒改;改的是子集挑法。 |
| `Systems/pitfalls-code-loop` | 不會 | `affected_keys` 變多,`autoloop_full` 仍用只含程式檔的舊清單,分級沒改。 |
| `Systems/lumos-cli-read` | 不會 | 沒碰 search。 |
| `Systems/guard-kill` | 不會 | 沒碰 guard kill 的離開碼或 JSON 輸出。 |
| `Systems/測試執行器` | 不會 | 只有不帶條件的整套會排隊,切片判斷沒改。子集上限是計劃內的新行為。 |
| `Systems/loop-convergence-recording` | 不會 | diff 沒有碰記帳。 |
| `Systems/lumos-cli-lifecycle`(★INVARIANT★) | 不會 | 沒碰 re-inject。`push_queue.py` 只進裁判檔清單,不裝進消費專案。 |

### 我動過什麼
實驗都在我自己的 `/tmp/lumos-seat-work/code-推送排隊/邊界-sonnet`,已用指定的字面指令刪掉。在 repo 裡只跑了查詢類指令(`pitfalls --json`、`--list`、`anchor verify`),沒改任何檔;`git status` 跟開工時一樣。
