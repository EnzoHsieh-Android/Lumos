severity: clean

範圍:這輪只看 `r3-repair.patch` 裡的程式、測試和圖譜筆記改動,帳本與判定檔不在架構對齊範圍內。整份 snapshot 沒有重看,r1、r2 開頭的檔案沒有讀。

**一、分層與依賴方向:對齊**
- `run_fed` 仍放在鉤子共用模組,只用標準庫,不匯入主程式。呼叫端仍是 `scripts/hooks/claude/check-graph-sync.py:340` 和 `scripts/hooks/claude/impact-hook.py:1042`。
- 這次只把 `subprocess`、`tempfile` 的匯入從檔頭移進 `run_fed`(`scripts/hooks/claude/_hookshared.py:175-176`),沒有新增依賴,也沒有改呼叫方向。
- 用到才載入是鄰居已有的寫法:
  - `scripts/hooks/claude/_hookevent.py:105-106` 和 `:147` 在函式裡匯入 `shutil`、`tempfile`、`subprocess`。
  - `_hookshared.py:78` 和 `:112` 本來就在函式裡匯入 `stat`。
  - 主程式的對應函式也在函式裡匯入 `tempfile`(`scripts/lumos:68735`)。
- 筆記〈共用模組〉寫 `run_fed` 由收工點名與改檔提醒使用,跟上面兩個呼叫端一致。

**二、命名與錯誤處理:對齊**
- `run_fed` 的簽名、回傳值和例外行為沒變(`_hookshared.py:169-180`),仍跟主程式的 `_run_fed` 同一套寫法(`scripts/lumos:68730-68739`)。
- 守衛新認得的四種寫法沿用原有的 `_gfi_bad_spots`,回傳形狀和「讀不到當成空的」這個分類名稱都沒變(`scripts/lumos_tests/test_git_fed_input.py`)。
- 新增的「不誤抓」斷言沿用同檔的 `check(...)` 寫法。

**三、第二種做法:沒有引入**
- 延遲匯入是專案裡既有的做法,見第一問。
- 守衛是在原本的語法樹掃描上擴充判斷,沒有另開一支掃描器,也沒有另立第二份准許名單。
- 圖譜筆記的改動(職責描述改成「幾支鉤子共用」、刪掉過期的描述)沿用原有欄位與段落。

**⚠ 交編排者(不計入不對齊)**
- `Issues/餵輸入給git時兩邊互等卡死逾時失效` 新增一句「★認不出的★:先判斷再給空的……要靠各處自己的測試守」。
- 專案鐵則 4 要求「承認風險要附回頭看的條件」,這句沒有附 `REVISIT:`。
- 我判不準它算「會過期的話」還是這道守衛長期的設計邊界,所以不列為發現。

不對齊共 0 條,其中 major 0 條。
