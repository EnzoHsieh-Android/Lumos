severity: major

## F1 — 指題號的數字只在外層包裝 `_so_atoms` 剝除,原話抽值的另一條路不經過它
severity: major
blocking: 是(同一條「人說了哪些數字」的規則會有兩種結果)
引句:「`_so_atoms(…, spoken=True)` 抽值之前,先把」
file: `scripts/lumos:20347`:`spoken=True` 的語意(原話怎麼抽值)寫在 `_so_tokens`,`_so_atoms`(20374)只是丟掉位置的薄包裝。
file: `scripts/lumos:20611`:`_SoText` 直接呼叫 `_so_tokens(text, spoken)`,在 20670 給引用到原話的〈出處舉證〉用。
我實跑 `_SoText("前 3 題照建議", True)`,`3` 仍被抽成 `num`。照 spec 的位置改,整份原話的出處那條路不算 3,舉證引句那條路照算。這條規則應放在 `_so_tokens` 的 `spoken` 分支。那裡有「位置不變」的約定(`_SO_WIDE` 一對一換字),所以要用等長塗白,不能整段刪掉。

## F2 — 同一條擋法裡混用兩種危險詞比法,另加一份刪資料字表 ⚠
severity: minor
blocking: 否(借的是既有詞表,結構對;比法沒講定)
引句:「題目、`source`、`undo` 裡有金流、對外送出、不可逆的字」
file: `scripts/lumos:65531`:`_door_one_way_hits` 走 `_door_keyword_hits`,比對前先過 `_door_scan_text`(全形、零寬、看不見的字都折掉)。
file: `scripts/lumos:51938`:`_REQ_SEC_STRONG` 的既有呼叫端只有風險面表,經 `_facet_triggered` 用 `re.search` 比原字串,而且要至少兩個不同詞才算。
這裡改成單一命中就擋。spec 沒說資安詞與新的刪除字要不要先過同一道正規化;照字面實作,全形或夾零寬字元時,前三類擋得到、後兩類擋不到。建議寫明四類都先正規化再比,刪除字做成具名常數放在 `_PQ_` 那一區。不要塞進 `PITFALL_CLASSES`,那會改到判門規則版本。

## F3 — `--quote` 在別的指令是原話全文,這裡是原話編號
severity: minor
blocking: 否(命名不一致)
引句:「多三個旗標 `--undo`、`--quote`、`--item`」
file: `scripts/lumos:22113`:`spec-origin --answer … --quote="<原話>"`,`--quote` 收的是逐字原話。
`question-add --quote Q4` 收編號,手冊同一節會同時出現兩種意思。既有指向別物的欄位叫 `decision`、`question_refs`。建議改成看得出是編號的名字,例如 `quote_ref`。

## F4 — 既有欄位 `source` 被拿來放要先照做的做法 ⚠
severity: minor
blocking: 否(欄位沿用,語意多了一層)
引句:「`source` 是既有欄位,寫先照哪個做、沒選什麼。」
file: `scripts/lumos:120902`:`--source` 的說明是「自答時的出處」。
file: `scripts/lumos:16225`:`_pq_rule_problems` 目前只在 `自答` 要求它。
本計劃自己的 `自答` 題也把做法與沒選什麼寫在 `source`,所以有先例,我判得不重。至少 `--source` 的說明與落點筆記要補上第二種用法。

## F5 — 工具清單題號只收 `v-`、`d-`,既有清單是三種開頭
severity: minor
blocking: 否(題號詞彙與鄰居不一致)
引句:「`item` 不是 `v-` 或 `d-` 加八碼。」
file: `scripts/lumos:20444`:原話標頭收 `[vdg]-[0-9a-f]{8}`。
file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:75`:清單上的題是 `v-`、`d-`、`g-` 開頭。
如果 `g-`(重述理解對不對)是故意不讓交給 AI,請寫一句理由,擋下訊息也要講。否則〈用詞〉那句對工具清單的定義跟手冊打架。

## F6 — 三處共用的清單行沒沿用各處的行首與跳脫寫法
severity: minor
blocking: 否(印法不一致)
引句:「共用一支函式出這幾行,最多印 20 題,其餘講題數:」
file: `scripts/lumos:19125`:規格閘每段是 `[spec-gate] 待決問題: …`。
file: `scripts/lumos:19177`:推送前是 `[spec-gate 推送前] 提醒:…`,檔名先過 `_esc_clean`。
範例的標頭行沒有行首。共用函式應讓呼叫端給行首,推送前那份照鄰居做跳脫。

## 四問

**1 分層與依賴方向:大致可接受,但多了一條雙向依賴。**
- 現在待決問題那一組不讀〈需求原話〉。`_pq_rule_problems`(`scripts/lumos:16223`)只讀決策。
- `_pq_unregistered_hint`(19108)只借了 `_so_since`、`_so_show` 這類小工具。
- `_so_quotes` 的呼叫端(21594、21903、22983、22994、24002、109598)全在出處與規格閘那側。
- 本案讓 `_pq_` 去讀原話,也讓 `spec-origin` 第一次去讀 `pq_parse`。都在同一支檔,我不列為跨層。
- 建議 spec 寫明用 `_so_quotes` 判「不算數」,不要另寫解析。
- 寫入端要注意:`self_fm` 只帶開頭欄位,讀原話需要全文。`_pq_commit`(43273)手上有 `lines`,應傳這份鎖內全文,不要再從磁碟或 `env` 讀一次。

**2 命名與錯誤處理:主要結構一致。**
- 寫入回 2、「擋下:…檔案沒動」(122402 起的分派)、規格閘 ✗ 回 1(19118)都照鄰居。
- 不一致處是 F3、F4、F5、F6。

**3 有沒有第二種做法:有一處實質的。**
- F1 是主要問題,F2 次之。
- 狀態記在 `PQ_STATUSES`、規則放 `_pq_rule_problems`、危險詞借 `_door_one_way_hits`,都是沿用既有做法。

**4 落點:四篇合理,但要講明誰是規則的家。**
- `Systems/lumos-cli-write`(〈待決問題的兩支寫入指令〉,163 行起):新狀態、`undo`、`quote`、`item`、三個旗標與擋下條件。我建議這篇當「什麼能交給 AI」的家,其他三篇用連結指過來。
- `Systems/規格閘`(〈待決問題的擋法〉,353 行起):規格閘與推送前的列印。另外要記一個行為改變:現在那一節只擋清單讀不懂與阻塞沒結;本案讓非阻塞的 `交給AI` 手改違規也回 1。
- `Systems/lumos-cli-read`(〈lint 的待決問題規則〉,300 行起):只補健檢多查哪幾項,擋不擋仍照 `note_lint.gate`。
- `Systems/細節出處檢查`:指題號的數字(F1)、`spec-origin` 列出與依 `item` 移出、不算同意、改寫那條 `RULE:`。
- 計劃目前只列了四個落點,沒寫各篇分工。

不對齊共 6 條,其中 major 1 條
