severity: minor

## 發現

**F1　`docs/.ledger/FORMAT` 是捷徑時會跟過去,並把目標檔的前 40 字印出來**

severity: minor
blocking: 否
引句:「FORMAT 是這一版 lumos 不認得的格式({_esc_clean(first, 40)})」

依據:
- `_LedgerBook._format` 只用 `_repo_path_unsafe` 查到 `docs/.ledger/<帳名>` 這一層,沒有查 `FORMAT` 本身。
- 它接著用 `fp.read_text` 讀檔,會跟著捷徑走;第一行不是 `1` 就把前 40 字放進錯誤訊息。

攻擊路徑:
- 誰:別人給的 repo 的作者。
- 從哪:提交進版控的 `docs/.ledger/FORMAT`,型態是捷徑(git 模式 120000)。
- 送什麼:指向使用者本機某個檔的路徑。絕對路徑要猜得到使用者名稱,相對路徑要猜得到 clone 的深度。
- 拿到什麼:使用者或 AI 在那個 repo 跑 `lumos gov`、`lumos doctor` 或 `lumos ledger cat` 時,目標檔第一行的前 40 字進到終端與 AI 的對話內容。作者本人收不回這段字,所以只算 minor。

重現(已實跑):
1. 在臨時 repo 建捷徑 `docs/.ledger/FORMAT`,指向內容為假憑證網址 `https://bob:ghp_FAKE…@github.com` 的檔,然後提交。
2. `ledger cat canary`、`gov`、`doctor` 三個指令都印出 `https://bob:ghp_FAKEFAKEFAKE1234@github.…`,`doctor` 一次輸出裡重複印了多次。

修法方向:讀 `FORMAT` 前比照分段檔,用 `_regular_own_fd`(不跟捷徑)開檔;錯誤訊息只在內容是短數字時回顯。

**F2　新指令 `lumos ledger cat` 對舊帳檔不擋捷徑,整份目標檔原樣輸出**

severity: minor
blocking: 否
引句:「return _ledger_blank_marks(self.legacy.read_bytes(), _ledger_mark(self.name))」

依據:
- 分段檔與分段資料夾都擋捷徑,舊帳那一支沒擋。
- `cmd_ledger` 的 `cat` 走 `read_bytes`,再寫到標準輸出,中間沒有任何路徑檢查。
- 這一條是讀程式碼推出的,沒有另外實跑。

攻擊路徑:
- 誰:別人給的 repo 的作者。
- 從哪:把 `docs/.canary-log.jsonl` 提交成捷徑。
- 送什麼:指向本機任意檔的路徑。
- 拿到什麼:AI 照手冊「要讀帳用 `ledger cat`」去跑時,整份目標檔進到它的對話內容。作者本人同樣收不回。

直接 `cat` 那支舊帳也會跟著捷徑走,所以這條是少一層防護,不是新開的面。

修法方向:`cat` 之前對舊帳跑一次 `_drift_ledger_path_err`。

## 三類逐項

- **①提示注入:已看,沒有發現。**
  - 分段檔名要先通過固定格式才會使用。格式不合的檔名經 `_esc_clean` 清過才進訊息。
  - 印給人照抄的 `git checkout`、`git add … && git commit`、`grep` 指令,外來路徑與字串都過 `_sh_quote`。
  - `ledger cat` 原樣輸出帳的內容,和原本直接讀帳檔是同一批文字。
- **②讀寫與執行越界:只有 F1、F2。**
  - `docs/.ledger` 與帳名子資料夾是捷徑時會擋下。
  - 分段用 `O_EXCL` 建檔,續寫前查捷徑與硬連結。
  - `merged()` 固定跑本 repo 自己的 `scripts/lumos`,不會執行對方 repo 的程式。
  - 測試新增的 `shell=True` 只吃測試臨時 repo 產出的指令。
  - 新增行用常見憑證與信箱樣式掃過,沒有命中。
- **③一步就繞過的守衛:沒有找到可重現的路徑。**
  - 處置閘、記通過、留痕檢查、規格閘、`loop next` 開頭都先問帳壞不壞。
  - 留痕檢查在帳壞時回 1,推送前掛鉤會擋。
  - 舊版工具混寫、`git clean`、漏提交分段、只比起終兩版這幾項在計劃〈天花板〉裡已承認,不重報。

## 順手看到、不列為發現

- `docs/.ledger/` 整個資料夾列進簿記名單,放在裡面的任何檔都不算程式改動。要利用得刻意把程式放進去,屬範圍外(minor,不擋)。
- `_ledger_index` 在 git 指令失敗或逾時時回 `None`,「索引有、磁碟沒有」的比對就靜默跳過。要分段被刪和 git 同時出錯才會漏,我沒有重現。

## 讀了哪些

- **細讀:**
  - `scripts/lumos` 的分段帳整段(讀工作樹的現行檔)。
  - `scripts/lumos` 在凍結 patch 裡其餘的增刪行。這部分只看 `+`/`-` 行,每行截在 220 字,輸出總長也有截斷,所以不是每個 hunk 都完整看過。
  - `governance/` 底下的腳本與 `test_autonomous_loop.py`。
- **只掃過或用樣式搜尋:**
  - `test_lumos.py`。
  - 計劃筆記,看了天花板與部分條款。
  - 其他筆記與手冊。
  - 帳本資料行。
- **沒做:**沒有跑任何測試。臨時目錄已刪除。

模型 ID:`claude-sonnet-5-6`
