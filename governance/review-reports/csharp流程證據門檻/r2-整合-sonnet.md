severity: major

整體判斷:這份改動主體站得住。`_STACK_QUESTION_SPECS["cs"]` 目前 6 題(5 題加 `cs-extcode`),加四題後是 10;kt 現有 11 題;題號格式守衛是 `[a-z]+-[a-z0-9]+`;`_stack_spec_by_id`、`kt-situation` 的迴圈分流先例、`[noclause:…]` 標記,以及版本錯開 RULE 的格式(`[依據:相容]` 加 `[retire:人裁]` 加 `[until:]`,先例在 `Systems/棧別提問表態閘` 的 spec 欄那條),都查證存在且合規。問題集中在銜接處:範圍 2 的提示文字分題做不出來、同步清單漏了釘字樣的測試與兩處文件。

## 各節

- 摘要、為什麼、用詞、四題原文:已讀,無 finding。用詞中引的 `_one`、`_ev`、`_dispositions_split_test`、`--carry` 都對得上程式。
- 範圍 1(觸發字):已讀,無 finding。`shape_only` 的行為與預期值表「其餘非 `shape_only` 的五題」對得上。
- 範圍 2:finding 1、2。
- 範圍 3:finding 3、4、5、6。
- 不做、實務隱患:finding 7。
- 照實講的限制、回退:已讀,無 finding。回退裡「題組換過了」提示措辭不準的說法,對照 `_stale` 的算法成立。
- 舊否決比對:finding 4。
- 依據來源、驗收條款、預期值表:已讀,無 finding。
- 前置欄位(`lands_in`):finding 6。

## 固定席與實務隱患

- 固定席(附在派工尾端的節點):這份設計不破壞它們宣稱的行為,只有上面 finding 列到的同步缺口。理由是改動只動題目表、兩側證據判斷和文件句子,不碰表態閘的合約行(缺 id、auto 填 na、`path:line` 驗存在、`test:` 驗索引)。
- 資安、資料遷移、不可逆操作:無。只改題目表和形狀驗證,不寫檔、不連網、不刪東西。
- 效能:無。新增的觸發字是字面量或單一 `\s*`,沿用既有 `_stack_norm_line`。
- 相容性:版本錯開已由 RULE 處理,細節與 `LUMOS_VERSION` 為粗標籤的說法已查證(`scripts/lumos` 第 277 行)。

## Findings

### 1. 範圍 2「提示文字分題」與「不改形狀函式簽名」互相矛盾

範圍 2 同時要求:

- 缺 evidence 的錯誤句由 `_disp_satisfied_shape` 對帶旗標的題改印 `test:<名>`。
- `_DISP_EVIDENCE_FMT` 對帶旗標的題改印 `test:<名>`。
- 不改 `_disp_satisfied_shape` 與 `_dispositions_tension_shape` 的簽名。

做不到,因為:

- `_disp_satisfied_shape(ent, platforms, default_platform)` 拿不到題號,`ent` 裡也沒有 id。
- `_DISP_EVIDENCE_FMT` 是 `_disp_value_type_err` 的預設參數,由 `_disp_type_err(ent, "evidence")` 呼叫。寫側(`_disp_satisfied_shape`)與讀側(`_one` 的 satisfied 路徑)都走這條,呼叫端同樣不帶題號。
- 還有兩處同樣寫死「path:line 或 test:」,範圍 2 沒列:
  - `_dispositions_tension_shape` 裡 `chosen=suggested 要附 evidence(…path:line,或 test:<名>)` 的錯誤句。
  - `code-loop dispositions` 擋下時印的「規則:…satisfied 附 evidence(path:line 或 test:<名>)」那行,是全題共用的一行。

依範圍 2 現在的寫法,要嘛簽名得改,要嘛提示文字只能在錯誤回傳後由 `_dispositions_validate` 迴圈用題號重寫。spec 沒選。

查證:
- file: `scripts/lumos:86081`(`_disp_satisfied_shape`)、`scripts/lumos:86069`(`_DISP_EVIDENCE_FMT`)、`scripts/lumos:86072`(`_disp_value_type_err`)
- file: `scripts/lumos:86412`(tension 缺 evidence 句)
- file: `scripts/lumos:97212`(全題共用規則行)
- file: `scripts/lumos:95851`(`_one` 呼叫 `_disp_type_err`)

引句:「提示文字分題:缺 evidence 時的錯誤句(`_disp_satisfied_shape` 的」

severity: major
blocking: 是,spec 自己的兩條要求無法同時成立,實作者得自己猜取捨,可執行性有缺口。

### 2. 「表態樣板的證據提示」沒有可改的對象,而且 `hint` 欄位挪用有副作用

`_dispositions_template` 產出的每題只有 `status`、`question`、`evidence`、`reason`、`issue`(`evidence` 是空字串)。除了「可能撞的候選」張力提示外,沒有任何逐題的證據提示欄位。唯一的 `hint` 欄是張力候選用的。

寫入治理帳時,`_codeloop_dispositions_gov_log` 用 `sum(1 for v in dispositions.values() if ... v.get("hint") and not v.get("auto"))` 數張力候選。如果實作者為了落實「樣板證據提示只寫 `test:<名>`」,把提示塞進 `hint`,會污染候選分母,進而影響 `gov --stats`。

此外,四題的 `q` 原文本身已含 `test:<名>`,樣板會帶出這段原文。spec 應該明說這句是已被 `q` 滿足、不需改程式,或另指新欄位。

查證:
- file: `scripts/lumos:96038`(`_dispositions_template`)
- file: `scripts/lumos:96100`(新樣板項目的欄位)
- file: `scripts/lumos:86460`(`candidates` 以 `hint` 計數)

引句:「表態樣板(`--dispositions-template`)對這四題的證據提示同樣只寫 `test:<名>`。」

severity: minor
blocking: 否,實作時會發現並收斂,但 spec 該先講清楚。

### 3. 同步清單沒提到釘著字樣的既有測試

範圍 3 的測試項只列了 `t_stack_question_triggers`。實際上還有一支測試釘著 C# SKILL.md 的指路句:`t_cs_skill_points_to_catalog` 要求 `skills/csharp-idioms/SKILL.md` 第一個 `##` 之前同時含「審查」與「不接閘」。

範圍 3 要求把 SKILL.md 那句「情境決策表目前只給審查參考、不接閘(推送前不出題、不擋)」照型錄開頭那句改寫。若改寫拿掉「不接閘」,這支測試會紅;但改這支測試又要走簽名(`anchor approve`)的流程。回退節只提到「測試總檔是簽過名的檔」,沒列這支。

spec 應明寫:SKILL.md 與型錄保留「表本身不接閘」字樣,只補「D-3、D-11、D-14 的情境另由四題在推送前問」。

另有 `t_cs_situations_content_only` 釘著 D-1 到 D-16 的觸發字必須是「(無)」。這點 spec 已遵守(「觸發字仍是無」),無問題。

查證:
- file: `scripts/test_lumos.py:179660`(「不接閘」檢查)
- file: `skills/csharp-idioms/SKILL.md:8`(現有指路句)
- file: `skills/csharp-idioms/checks-catalog.md:5`、`skills/csharp-idioms/checks-catalog.md:11`

引句:「D-3、D-11、D-14 的情境由這四題在推送前問(表本身仍不出題、觸發字仍是無)」

severity: minor
blocking: 否,實作時會被測試擋下,但改句時容易誤刪字樣。

### 4. 既有 WHY 的前提被部分推翻,舊否決比對漏列

`Systems/csharp規則包` 有一條綁測試的 WHY(`[test:t_cs_situations_content_only]`):

- `[因:…推送前的情境題閘只讀 Kotlin 型錄,C# 要接得另做一條鏈]`
- `[不選:硬收成選擇點列;替 C# 另做情境題鏈]`
- `[代價:這四類只靠審查與之後的測試守衛]`

這份計劃接上 D-3、D-11、D-14 的題後,「這四類只靠審查」這個代價就不再成立。計劃走的是檢核題表而不是情境題鏈,和那條 WHY 並不字面衝突,但前提需要更新或加翻案紀錄。

spec 的〈舊否決比對〉只列三條,沒有這一條,並寫「沒有撞到」。範圍 3 也只說 csharp規則包「寫『不接閘』的句子照同一句改」,沒有點名這條決策行,也沒提 `lumos decision-add` 或翻案。

同一篇第 166 行的型錄說明也寫「不接閘的〈情境決策表〉」。

查證:
- file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:62`
- file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:166`

引句:「2026-12-13 跑 `lumos rejections` 按概念比對,沒有撞到:」

severity: minor
blocking: 否,補一條對該 WHY 的處置(改寫前提並說明和檢核題的關係)即可。

### 5. 範圍 3 的 noclause 理由說「守住」,但守衛只釘 id

`[noclause:…四個 id 由 t_stack_question_triggers 全表比對與題號格式守衛守住]` 把整個範圍 3 當成「已被測試守住」。實際上:

- `t_stack_question_triggers` 釘的是 id 集合與 id 格式,不守文件句子、題數串、`題目 id 對照` 表。
- 現有 `Systems/效能檢核目錄` 第 216 行就寫著「★這串數字每次加棧都要跟著改★——2026-09-11 加 py 時漏了」,代表同步漏過,而且至今沒有機械守衛。
- 唯一掃這批文件的漂移守衛是 `t_tension_doc_sync`,它只查「tension」一個字。

範圍 3 是整份計劃漏同步風險最高的一段,卻以「已守住」帶過。理由句應改為如實說明:id 由測試守;文件與提示句靠人工同步,並加一條回頭條件。可參考 CLAUDE.md 鐵則 4,「沒機械守衛」這類話要寫成獨立的回頭條件,不能當理由。

查證:
- file: `docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md:216`
- file: `scripts/test_lumos.py:72422`(`t_tension_doc_sync`)
- file: `scripts/test_lumos.py:71388`(`t_stack_question_triggers`)

引句:「[noclause:文件與既有守衛的同步,四個 id 由 t_stack_question_triggers 全表比對與題號格式守衛守住]」

severity: minor
blocking: 否,不影響實作,但理由宣稱超過查證所及。

### 6. `lands_in` 漏了三支技能檔的家,另有兩處同步沒列

CLAUDE.md 鐵則 5 要求「改到的每支檔都得先有家」,計劃要寫 `lands_in`。範圍 3 要改的三支檔的 about_code 家是 `Systems/每輪修補差異派工`,不在 `lands_in`(只列棧別提問表態閘、效能檢核目錄、csharp規則包):

- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-code-loop/reference.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`

`scripts/test_lumos.py` 的家則有六個節點,spec 沒指定寫進哪一個。

另外兩處同義句沒列到:

- `Projects/CSharp後端平移總路線_計劃` 第 66、78 行寫「前四類寫成型錄〈情境決策表〉給審查參考」。這是上層路線圖,計劃的 `related` 有指它,但範圍 3 不更新它。
- `Projects/CSharp架構與流程補強_調研` 第 42 行建議「優先把既有那幾列接上電,不另開一張表」,而本計劃是另走檢核題表。計劃沒說明為什麼偏離。這屬於 spec 是否承認偏離調研建議。

查證:
- file: `docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md`(about_code 列了這三支檔)
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp後端平移總路線_計劃.md:66`
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp架構與流程補強_調研.md:42`

引句:「- 指令說明:`skills/lumos-code-loop/SKILL.md` 與它的 `reference.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 裡講表態 satisfied 證據的句子補一句「帶 test_evidence_only 的題只收 test:」。」

severity: minor
blocking: 否,補進 `lands_in` 與清單即可。

### 7. 範例檔誤觸發的描述與事實不符

〈實務隱患〉說 ast-grep C# 範例檔含 `Saga`、`Compensat` 字樣。實際查證:

- `configs/ast-grep/csharp-choice/samples/choice-batch2.cs` 是唯一含觸發字的 `.cs` 檔。
- 它命中的是 `AddStandardResilienceHandler`、`DisableForUnsafeHttpMethods`、`MaxRetryAttempts`,只會亮 `cs-timeoutdone`,不會亮 `cs-compensate` 與 `cs-comprerun`。
- 檔中沒有 `Saga` 或 `Compensat` 字樣。

「答 na 附理由即可」的處置方向沒錯,但事實描述需要改正。

查證:
- file: `configs/ast-grep/csharp-choice/samples/choice-batch2.cs:152`(`AddStandardResilienceHandler`)、`configs/ast-grep/csharp-choice/samples/choice-batch2.cs:156`(`DisableForUnsafeHttpMethods`)、`configs/ast-grep/csharp-choice/samples/choice-batch2.cs:158`(`MaxRetryAttempts`)

引句:「本 repo 的 ast-grep C# 範例檔(`configs/ast-grep/csharp-choice/samples/` 底下)含 `Saga`、`Compensat` 這類字樣」

severity: minor
blocking: 否,只是描述不準。

blocking 共 1 條(finding 1)。

最高等級:major
