severity: major

### 一、分層與依賴方向：對齊

- 指令仍掛在 `question-set` 的分派上，錯誤走既有的「擋下、回 2」（`scripts/lumos:124695`）。
- 整段讀、改、寫先拿寫入鎖，一次寫完後讀回核對，跟 `cmd_question_set` 與 `_pq_commit` 同一種掛法（`scripts/lumos:44219`、`scripts/lumos:44133`）。
- 改題指令去呼叫 `spec-origin` 那一側的拆代號與 AI 署名判斷（`scripts/lumos:22043`、`scripts/lumos:21916`），是重用，不是跨層另寫。
- lint 提醒不放進 `_lint_new_rules`，跟鄰居 `_nl_rule_pending_questions` 不同（`scripts/lumos:15385`、`scripts/lumos:16370`）。計劃寫了理由：紀錄不決定任何事，不該被開關升成擋下。`_lint_collect` 也確實有只提醒的那一路（`scripts/lumos:15015`），理由成立。

### 二、命名與錯誤處理：大致對齊

- `--quote`、`--who` 沿用 `spec-origin` 的旗標名（`scripts/lumos:22178`）。位置參數 `鍵=值` 照舊（`scripts/lumos:123189`）。
- 閘名登記進 `_KNOWN_GATES`、用 `_gate_event_or_warn`、寫不進去不改判定，跟既有記帳一致（`scripts/lumos:3222`、`scripts/lumos:24273`）。
- 新欄位名進 `_KNOWN_FRONTMATTER_KEYS`，一致（`scripts/lumos:14895`）。
- 紀錄用 `q` 而不是清單慣用的 `id`（`scripts/lumos:15451`）。這個命名連帶造成 F1。

### 三、第二種做法：不對齊

人的回答另存一份開頭欄位，沒有寫進〈需求原話〉（`scripts/lumos:21975`）。這等於多一個登記處，但計劃寫明了理由。其中「〈需求原話〉被多處讀去判斷問不問」屬實。⚠「正文會被兩道筆記檢查擋」我沒有重跑實測。照派工規則，這一點不列為發現。

### F1
severity: major
blocking: 是（照計劃字面做不出來，實作者只能另寫一支解析或改共用解析的文法，接手的人要在兩套之間猜）

引句:「讀寫沿用待決題清單的那幾支(拆清單、引號、看不見的字元、擋重複鍵),不另寫一套;鍵名避開待決題自己用的那幾個,不會被當成放錯地方的題目。」

- `_pq_scan` 雖然收 `key` 參數，裡面的文法是寫死給待決題的。
- 每一項的第一個鍵必須是 `id`（`scripts/lumos:16078`），而計劃的紀錄以 `q:` 開頭。
- 清單範圍外的每一行都套「不得出現題目的鍵」（`scripts/lumos:16056`）。掃 `question_answers` 時，`pending_questions` 整段都算範圍外。
- 我載入現行 `scripts/lumos` 實跑 `_pq_scan(fm,"question_answers",2)`，樣本照計劃格式寫：
  - 待決題的 `id`、`text`、`class`、`stage`、`status` 全被報「清單範圍外出現題目的鍵」。
  - 紀錄的第一行報「一題的第一個鍵必須是 id」，其餘各行報「讀不懂」。
- 同一份樣本用 `pq_parse` 讀待決題沒有錯誤。所以「避開鍵名」只解決了反方向。
- 計劃需要寫清楚是把 `_pq_scan` 參數化（首鍵名、範圍外規則、要跳過的另一個清單），還是另寫一支並說明理由。〈留給實作〉只留了「怎麼切、叫什麼名字」，不含這件事。

### F2
severity: minor
blocking: 否

引句:「題號加代號、只有代號兩種,拆法沿用現有拆代號的那兩支;數字拿來對「第幾題」,不套它的題數上限。只新寫「照建議加例外」外面那一層。」

- 表內列了 `第 1 題 A` 這種寫法。
- 現有 `_sa_code_tokens` 只要出現數字、大寫字母、分隔符以外的字就回 None（`scripts/lumos:22036`），「第」「題」會讓整句不收。
- 所以這種寫法也需要新寫一層剝字，「只新寫一層」的說法不準。結構仍是重用，建議在計劃寫明，免得實作者去放寬共用的拆詞函式，連帶改到 `spec-origin --asked` 收什麼。

### 四、落點：對齊（一處 ⚠）

- `Systems/lumos-cli-write` 正確：兩支待決題寫入指令的脈絡就在該篇〈待決問題的兩支寫入指令〉（`docs/lumos-toolchain-knowledge/Systems/lumos-cli-write.md:164`）。指令、欄位格式、讀法都該寫這裡，不必另開。
- `Systems/細節出處檢查` 放範圍 5 可以接受，它管 `spec-origin` 與回答寫回（`docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:6`）。
- ⚠ 範圍 5 教的是 `question-set` 的寫法，那篇的負責範圍沒有涵蓋這支指令，交編排者判。建議那篇只寫「兩條登記路怎麼分」，指令本身連回 `lumos-cli-write`。
- 兩篇已經偏大（約 44KB、35KB），這次不構成另開一篇的理由。

我沒有在 `/tmp` 建任何東西，所以沒有跑清理指令；repo 只讀，`git status` 仍是原本那四個未追蹤項目。

不對齊共 2 條。
