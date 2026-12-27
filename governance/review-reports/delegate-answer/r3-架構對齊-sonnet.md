severity: major

## F1 — 「問的是」另開一種寫法,跟工具寫回計劃的那一行不同
severity: major
blocking: 是(引入第二種記錄方式;major)
引句:「(問的是 Q3:(第 1 批第 3 題)每人最多幾堂;A 3 堂、B 不限;建議 A)」
file: `scripts/lumos:22151`:`_SD_ASKED = "  (問的是:"`,由 `_sd_asked_line`(`scripts/lumos:22759`)寫在原話下面。
file: `scripts/lumos:20477`:`_so_quote_rows` 只認 `ln.startswith(_SD_ASKED)` 這個開頭,而且只認有回答的那幾筆。
file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:76`:手寫的部分同意也沿用同一個開頭 `(問的是:…)`。

- 設計寫的是 `(問的是 Q3:…)`,意思相同、開頭不同。既有的讀法認不得它,要另寫一支解析。
- 設計也沒講這支解析放在哪裡、怎麼沿用 `_so_quote_rows`。
- 既有寫法會把內容壓成一行,方括號等字換成全形(`_SD_FULL`,`scripts/lumos:22154`),避免被讀成條款或註解。設計要求「題目逐字」,沒有接上這一道。
- 建議沿用 `_SD_ASKED` 開頭(例如 `(問的是:Q3 …)`),由同一支讀原話的函式收下。

## F2 — 補充字另寫一段比對,沒走既有的掃描那一支
severity: minor
blocking: 否(結構對、重用了正規化,只是比法不一致;minor)
引句:「比對前先過同一道全形與零寬字正規化(`_door_scan_text`),不併進風險分類表」
file: `scripts/lumos:16767`:`_door_keyword_hits` 的註解寫它是「掃描唯一一份」。
file: `scripts/lumos:16779-16780`:含看不見字的行要比三份(換空格、刪掉、全換空格),不是只呼叫一次 `_door_scan_text`。
file: `scripts/lumos:51853-51854`:英文詞界固定寫成「前後不是英文字母或數字」。

字表分開放有理由(不改到判門),可以接受。但照字面實作,會長出第二個比法較弱的比對迴圈,`delete`、`drop` 的詞界也沒交代。建議讓 `_door_keyword_hits` 的逐行比法可以收外部字表,兩邊共用。

## F3 — ⚠ 清單讀不懂時的處理與訊息跟鄰居不同
severity: minor
blocking: 否(錯誤處理不一致,結構沒問題;minor)
引句:「開頭欄位讀不懂時,`spec-origin` 印一行」
file: `scripts/lumos:19122-19126`:規格閘遇到讀不懂,報第幾行與原因,指去 `lumos lint`,並回 1。
file: `scripts/lumos:19180-19182`:推送前提醒也帶行號與原因。
file: `scripts/lumos:93649-93650`:`pitfalls --stage` 同樣帶行號、指去 `lumos lint`。

- 三個鄰居都把讀不懂當「無法判定」,並指出在哪一行、怎麼查。
- 設計在 `spec-origin` 只印一行,沒有行號與指路,而且照常把那幾筆原話算成人說的。
- `spec-origin` 本來只提示,不擋可以理解,但訊息至少要照鄰居的格式。

## F4 — `pitfalls --stage` 的改動沒有落點
severity: minor
blocking: 否(筆記分工漏一項,結構對;minor,⚠)
引句:「健檢多查哪一項寫在 `Systems/lumos-cli-read`。後三篇用連結指回第一篇。」
file: `docs/lumos-toolchain-knowledge/Systems/情境出題.md:48`:寫明「`--stage` 見 [[Systems/pitfalls-code-loop]]」。
file: `docs/lumos-toolchain-knowledge/Systems/情境出題.md:91`:`--stage` 列哪些待決問題、由哪支測試守,記在這裡。

範圍 4 與 S5 改了 `--stage` 列哪些題,但四篇分工與 `lands_in` 都沒提到它的家(`pitfalls-code-loop` 或 `情境出題`)。

## 四問

**1. 分層與依賴方向:大致一致。**
- `_so_quotes` 回頭讀開頭欄位,走的是公開讀法 `pq_parse`。`_pitfalls_stage`(`scripts/lumos:93649`)與 `_secev_question_open`(`scripts/lumos:13176`)已經是別區直接呼叫它,方向沒問題。
- 第 5 條讓待決問題規則去讀原話,兩區變成互相依賴。同一支檔裡已有 `_pq_unregistered_hint` 呼叫 `_so_*`(`scripts/lumos:19111-19113`),不算新的跨層。實作時「算不算數」應直接用 `_so_quotes`,不要另判。
- `_pq_rule_problems`(`scripts/lumos:16223`)多收全文可接受。既有要看內文的檢查(已驗的測試名)放在 lint 那一層(`scripts/lumos:16273` 起),不過這次寫入時就要擋,收在規則那一支比較合理。

**2. 命名與錯誤處理:一致。**
- 寫入被擋回 2、規格閘回 1、推送前只提醒,都跟鄰居相同(`scripts/lumos:19118-19140`、`19150`)。
- `quote_ref` 近似既有的 `question_refs`、`core_refs`。`item` 跟回答裡的 `answer["item"]` 指同一個東西(`scripts/lumos:20455`)。
- `--undo`、`--quote-ref`、`--item` 跟 `question-add` 既有旗標同型。`--source` 的說明字串現在寫「自答時的出處」(`scripts/lumos:120901` 附近),實作時要一起改,手冊同步清單沒列到它。
- 讀不懂時的訊息不一致,見 F3。

**3. 第二種做法:有。**
- 「問的是」那一行(F1)是主要的一處。
- 補充字的比對迴圈(F2)是次要的一處。
- 記在待決問題清單、重用 `_door_one_way_hits`、用共用函式印題目清單,都沿用既有做法。

**4. 落點:四篇分工與現況相符。**
寫入指令在 `lumos-cli-write`,擋法與推送提醒在 `規格閘`,原話在 `細節出處檢查`,lint 規則在 `lumos-cli-read`,跟四篇現有的章節一致。只漏了 `--stage`(F4)。「什麼能交給 AI」放寫入那篇,跟「健檢、規格閘同一套規則」用連結指回,可以接受。

不對齊共 4 條,其中 major 1 條。
