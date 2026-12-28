severity: minor

**結論:沒有 major;有 6 條 minor。** 主要問題是有幾處寫得沒交代清楚,實作時容易長出第二套寫法。我只讀了程式和筆記,沒有建暫存目錄,也沒有跑實驗。

## 一、分層與依賴方向:大致對齊

- **寫入位置**:放在 `question-set`、整段拿寫入鎖、讀一次寫一次,跟 `scripts/lumos:44222`(`cmd_question_set`)和 `scripts/lumos:44133`(`_pq_commit` 寫前自驗)是同一層。
- **沿用既有件**:「誰像 AI」沿用 `scripts/lumos:20566` 與 `:21916`,方括號換全形沿用 `scripts/lumos:22225`,條款指紋前後比對同 `scripts/lumos:21910`。
- **治理帳**:走 `_gate_event`,閘名登記進 `_KNOWN_GATES`(`scripts/lumos:24273`);沒列進 `_GOV_LOCAL_PAIRS`(`scripts/lumos:2012`)就進版控帳,符合計劃要的。寫帳失敗時建議用現成的 `scripts/lumos:3222`(`_gate_event_or_warn`)。
- **lint 放哪裡**:計劃沒指定,見 A5。

**A5 `blocking: 否`(minor:寫明走哪個通道即可,結構沒錯)⚠
severity: minor
引句:「`lumos lint <計劃>` 對每一筆不算的最後紀錄提醒一行,不擋。」
最像的鄰居 `_nl_rule_pending_questions`(`scripts/lumos:16370`)掛在 `_lint_new_rules`(`scripts/lumos:15385`)底下。專案開關是 on 時,這一支的結果會進錯誤清單而擋下(`scripts/lumos` 中呼叫 `_lint_new_rules(env, rel)` 後的 `errs.extend(new)`,在 `:14997` 附近),健檢也會列(`:3642`)。照鄰居掛就跟「不擋」衝突,應寫明走只提醒的 `warns`。

## 二、命名與錯誤處理:大致對齊

- `--quote`、`--who`(預設「使用者」)與 `scripts/lumos:122947-122949` 一致。
- 整份不收、講原因,回傳碼沿用 `question-set` 的 ValueError → 「擋下:」→ 2(`scripts/lumos:124695-124708`)。
- 成功後逐題印、請人核對,同 `scripts/lumos:22133`(`_sa_answer`)。
- `第1批` 放在 `Q<n>` 那個位置引數(`scripts/lumos:123189`)。「第幾批第幾題」是既有慣例(`scripts/lumos:45120`),不算第二種題號。

**A6 `blocking: 否`(minor:只是界限跟鄰居不同)
severity: minor
引句:「代號要從 A 開始連續、每個只出現一次、後面有字,至少兩個。」
既有選項限 2 到 8 個、代號 A 到 H,每段最多 400 字(`scripts/lumos:22089`(`_sa_shape`),常數是 `_SA_KEYS`、`_SA_TEXT_MAX`)。計劃只寫下限。同一種「選項」會有兩套上限,應寫明沿用。

## 三、第二種做法

**A1 `blocking: 否`(minor:另開一條路的理由查證屬實)⚠
severity: minor
引句:「手冊〈怎麼問人〉多一步:待決題的回答用這裡登記;現有的選項登記與手寫原話照舊可用,一條都不拿掉。」
- 這確實是登記回答的第二條路;第一條是 `scripts/lumos:22133` 與 `:21975`。
- 理由是寫進〈需求原話〉會影響問不問。查證屬實:讀端按那一節取內容(`scripts/lumos:20635`、`:23276`),另開一節讀不到,所以不判 major。
- 剩下的問題:現行手冊 `skills/lumos-project-notes/commands/05-設計審查迴圈.md:95-96` 叫人把 `pending_questions` 的題用 `--asked` 登記(不寫 id)。手冊要改掉或限定這句,寫清楚「只有來源欄要引時才另跑」,否則接手的人要在兩條路之間猜。
- 交編排者:若手冊不打算改第 95-96 行,我認為這條該升級。

**A2 `blocking: 否`(minor:另一節用另一種格式結構上成立,但理由沒寫)
severity: minor
引句:「- 2026-12-29 使用者 答 Q7(第 1 批第 5 題)選 B」
- 既有原話標頭是 `- [Qn] 誰 日期 答 <題號>`(`scripts/lumos:21997`),新格式把日期放前面、拿掉方括號編號。
- 選項也從 `(選項 k:…)` 三句(`scripts/lumos:22084`、`_SA_LINES`)換成 `(選的是:…)`;`(問的是:` 則跟 `scripts/lumos:22222` 一致。
- 可能的好理由是:配號那行掃整份檔的 `- [Q`(`scripts/lumos:21975` 函式內),不用方括號才不會撞號。計劃應寫出這個理由,或沿用同樣的欄位順序。

**A3 `blocking: 否`(minor:計劃沒明說要另寫,但有長出第二套拆代號的風險)
severity: minor
引句:「現有那支拆代號的函式把數字當順位,不能原樣拿來用。」
- 這句只對一半。`_sa_codes`(`scripts/lumos:22043`)在「1A 2B」那一支,回傳的鍵就是寫下的數字,順位只用在上限檢查;`scripts/lumos:22065` 已經用 `n=999` 這樣呼叫。
- 純字母那一支要求字數等於題數,正是計劃要的規則,回傳後對到題號清單即可。
- 全形、頓號等分隔在 `scripts/lumos:22036`(`_sa_code_tokens`)已處理。
- 建議寫明沿用這兩支,只新寫「照建議加例外」的外層。

**A4 `blocking: 否`(minor:語意比既有的嚴,是刻意的,但沒交代)
severity: minor
引句:「`照建議`、`全部照建議`、`都照建議`」
專案已有「整句只算同意」的判法 `_so_only_consent`(`scripts/lumos:20684`、`_SO_YES_PAT`),它也收「好」「照建議做」。計劃另立一份較窄的清單。建議寫一句為什麼不沿用(這裡要替一批題選建議,得更嚴)。

不另寫的部分:AI 名字判斷與日期檢查(`scripts/lumos:17359`)沒有第二套。

## 四、落點:對齊

- `Systems/lumos-cli-write` 已有「待決問題的兩支寫入指令」一節(`docs/lumos-toolchain-knowledge/Systems/lumos-cli-write.md:164`),指令、格式、讀法寫在這裡合理,不必另開。它現在 184 行、約 44KB。
- `Systems/細節出處檢查` 的負責範圍是 `spec-origin`(`docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:6`)。但「回答怎麼登記、完整規則只有一個家」那條就在 `:120`,範圍 5 寫進這裡合理。

附註(不計數):指令說明(`scripts/lumos:121872`、`:123189`)與計劃骨架提示(`scripts/lumos:45119-45120`)也講 `question-set`,實作時宜一起更新。

**不對齊共 6 條(A1 到 A6),其中 major 0 條。** A1、A5 標 ⚠,交編排者判。
