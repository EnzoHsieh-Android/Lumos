severity: major

## F1 `_pq_stop_words` 把規格閘掃描的「三份正規化比對」又寫了一份
severity: major
blocking: 是
引句:「scans = {_door_scan_text(ln, sp) for ln in _note_lines(text) for sp in (" ", "", None)}」
file: `scripts/lumos:16942`
依據: file: `scripts/lumos:16942`

- **既有做法:** 「一行要比哪幾種寫法」(換成空格、刪掉、看不見的全換空格)寫在 `_door_keyword_hits` 裡,它的說明自稱「門判定訊號 ① 的掃描(唯一一份)」。`_door_one_way_hits` 就是借它。
- **這次的寫法:** `_pq_stop_words` 前半呼叫 `_door_one_way_hits`,後半為了掃補充詞 `_PQ_STOP_PAT`,自己再組一次同樣的三種掃法。
- **維護後果:** 這套掃法改過很多版,有 `_DOOR_SCAN_LOGIC_VERSION` 和原始碼雜湊釘值在守,新的這份兩者都管不到。下次多加一種掃法時,四類詞會跟上,「刪、清空、寄信」這組不會,接手的人要自己發現有兩處。
- **建議方向:** 抽一支「回傳一行的各種掃描寫法」的共用函式,兩邊都呼叫。

## F2 推送前另組一次 `_PqMoved`,沒走 `_so_handed_view`,清單讀不懂的處理也不同
severity: minor
blocking: 否
引句:「keep = _PqMoved(_pq_handed(env, rel, text), said).keep_group」
file: `scripts/lumos:21898`
依據: file: `scripts/lumos:21898`

- **既有做法:** 同一份 diff 的 `_so_handed_view` 會先 `pq_parse`,讀不懂就給空清單,再組 `_PqMoved`。
- **不一致處:** `_sd_push_remind` 直接呼叫 `_pq_handed`,沒檢查 `errs`。而 `_pq_handed` 的說明寫明「清單讀不懂時由呼叫端先擋」。
- **維護後果:** 「哪些題讓出名額」有兩個組裝點,改一處容易漏另一處。

## F3 「交給 AI 的原話不算原話」在兩處各濾一次
severity: minor
blocking: 否
引句:「bare = not any(not q.get("handed") for q in ok) and」
file: `scripts/lumos:20733`
依據: file: `scripts/lumos:20733`

- **既有做法:** 這次在 `_so_quotes` 立了過濾點,註解說整筆不算人說過的話,要用的另外問 `_so_handed`。
- **不一致處:** `_so_gate_line` 直接拿 `_so_quote_section` 的未過濾結果,再自己濾一次 `handed`。
- **維護後果:** 之後「算數原話」的定義再多一種排除,規格閘那行會跟出處報告講不一樣。

## F4 決策 d3 少了同篇 d1、d2 都有的兩欄
severity: minor
blocking: 否
引句:「why_chosen: 人說你先弄時工作要能往前,但不能因此被當成同意;人要一直看得到、換得掉」
file: `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:76`
依據: file: `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:86`

- **既有做法:** 同篇 d1、d2 都有 `alternatives_considered` 與 `trade_offs`,專案說明也稱「決策四欄」。
- **不一致處:** d3 只有 `context` 和 `why_chosen`。
- **維護後果:** 之後要翻案的人看不到當時否決了什麼、代價是什麼,尤其 d3 註明是 AI 代裁、待主人複核。

## F5 新函式 `_spec_gate_handed` 沒列進規格閘筆記的管轄清單
severity: minor
blocking: 否
引句:「def _spec_gate_handed(env, rel, text, qs):」
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:350`
依據: file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:350`

- **既有做法:** 那一行逐一列出這篇管的函式,鄰居 `_spec_gate_pending`、`_pq_unregistered_hint`、`_pq_push_remind` 都在裡面。
- **不一致處:** 這次在同篇加了 WHY 行,但沒把 `_spec_gate_handed` 補進清單。

## 三問

### 1. 分層與依賴方向:大致對齊,有一處 ⚠ 交編排者
- **對齊:**
  - 寫入規則仍收在 `_pq_rule_problems`(`scripts/lumos:16382`),健檢、兩支寫入指令、規格閘、推送前都經過它。
  - 規格閘的輸出掛在 `_spec_gate_pending` 底下。
  - spec-origin 的印法沿用 `_so_print_*`,JSON 鍵照 `decisions`/`restate` 那樣有值才出現。
- **⚠ `_pq_` 與 `_so_`/`_sd_` 變成互相呼叫:**
  - 寫入指令經 `_pq_item_refuse`(`scripts/lumos:16361`)呼叫整份 `_so_report`(`scripts/lumos:21866`),`question-add` 因此會去掃測試。
  - `_so_report` 又經 `_so_handed_view` 回呼 `_pq_handed`。
  - `_PqMoved` 放在 `_pq_` 區,卻直接用 `_sd_question`、`_so_item_line`。
  - 本專案是單一大檔,沒有明文分層,也沒給目標架構段,我不硬判。

### 2. 命名與錯誤處理:對齊
- 前綴 `_pq_`、`_so_`、`_PQ_` 照舊。
- 寫入端丟 `ValueError`,訊息帶「檔案沒動」,分派端回 2,跟 `cmd_question_add`/`cmd_question_set` 既有做法相同。
- `except Exception as e` 加 `_so_show` 印原因,跟 `_so_gate_line`(`scripts/lumos:23316` 一帶)一致。
- 「✗ —」的輸出格式跟 `_spec_gate_pending` 一致。
- 新測試分檔命名 `test_handed_to_ai.py`,符合「新功能另開 test_<主題>.py」。
- 除 F2 外沒有看到不一致。

### 3. 第二種做法:不對齊一處(F1),另一處 ⚠ 交編排者
- **有沿用既有工具:** `_so_flat`、`_SD_FULL`、`_so_show`、`_SD_ASKED`、`_sd_answers`、`_so_quote_section`、`_door_one_way_hits` 都是借的。原話標頭是在 `_SO_QHEAD_PAT` 上擴一支,不是另立格式。
- **⚠ 新詞表 `_PQ_STOP_PAT`(`scripts/lumos:16230`):**
  - 它是風險分類表 `PITFALL_CLASSES`(`scripts/lumos:52073`)之外的第二份詞表,`drop`、`delete`、`truncate` 跟那邊的 `DROP TABLE`、`DELETE FROM` 部分重疊。
  - 筆記寫明不併入的理由(併進去會改到判門),也附了實測。這看起來是刻意分開、用途不同,所以我沒列成 finding,請編排者裁。

證據包的 `items` 是空的,沒有可引的 E 編號。我沒跑測試,也沒建任何暫存目錄或改任何檔。

不對齊共 5 條,其中 major 1 條。
