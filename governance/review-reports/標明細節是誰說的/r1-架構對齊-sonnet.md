severity: major
**架構對齊審查:標明細節是誰說的_計劃(快照 r1)**

我讀了 r1-snapshot.md 與 scripts/lumos 裡 `_expected_split_cells`、`_plan_sources_problems`、`_plan_source_cell_ok`、`_PLAN_SRC_USER_RE`、`_scope_items`、`_tg_functions`、`_tg_kind`、`_rg_methods`、`_situation_rule_write` 的實作,也讀了規格閘.md 與 test-guard.md 的 responsibility。結論是有一條 major(測試函式切法),其餘為 minor 或 ⚠。

## 1. 分層與依賴方向:大致對齊,但有三處計劃沒交代

- **對齊的部分**
  - 起點用 `_lens_default_base`(scripts/lumos:82631),跟 test-guard 的 `_tg_base` 用法一致(scripts/lumos:65596-65597,先看遠端、再看本機)。
  - 單檔 5 MB 上限沿用 `_TG_MAX_BYTES`(scripts/lumos:64774)。
  - 剝字串與註解沿用 `_strip_c_comments`(scripts/lumos:7489)。
  - 規格閘多印一行、不改回傳碼,跟 `_spec_gate_expected_part` 先印 `_spec_gate_ruled_ai_lines` 的做法同形(scripts/lumos:17529-17535)。
  - 範圍標記用 `[scope:N]` 與 `[noclause:…]`,跟 `_scope_items` 的讀法一致(scripts/lumos:16084)。
- **計劃沒講的地方**
  - 新指令的分層沒有說明。鄰居是 `cmd_*` 呼叫 `_spec_gate_*_part` / `_expected_*` 這類 helper(scripts/lumos:17672 `cmd_spec_gate`、scripts/lumos:18805 `cmd_spec_trace`)。
  - 「讀 `## 需求原話` / `## 出處舉證`」要怎麼找節、切表、切格,計劃沒說借哪一組。
  - 規格閘與 spec-trace 的鉤子放在哪裡,計劃也沒說。
  - 這三件事見下面第 2、3 條。

## 2. 命名與錯誤處理:大致對齊,有 minor 缺口

- **命名對齊**
  - `spec-origin` 跟 `spec-gate`、`spec-trace` 同族。
  - 測試名 `t_spec_origin_*` 與 `[S?] [scope:N] … [test:…]` 的條款寫法,跟鄰居計劃一致。
  - 不改回傳碼、算不出來印一行,跟 `_spec_gate_sources_part` 對舊計劃只提醒的形狀相近(scripts/lumos:16332-16350)。
- **不對齊的地方**
  - 計劃多處要印計劃文字與測試值,但沒說用 `_kill_esc`(scripts/lumos:29642)或 `_esc_clean`(scripts/lumos:24240) 跳脫。鄰居一律走這兩支(scripts/lumos:15960 附近的 `_esc_clean(r[0][:40], 40)`、`_scope` 印字的 `_kill_esc(hidden=True, wide=True)` 慣例)。
  - 計劃也沒說 `spec-origin` 自己的回傳碼:找不到節點時鄰居是 rc 2 加 stderr 擋下訊息(scripts/lumos:18805 起)。計劃只講「不改規格閘與 spec-trace 的回傳碼」。

## 3. 第二種做法:三處有疑慮,一處站得住

**(a) 測試函式切法與斷言預期值判讀。**
- 範圍 3 說「切測試函式兩種語言共用一支新寫的(既有的只認 Kotlin 與 Java)」,另外「斷言的寫法不在認得的清單裡」的清單也是新的。
- 專案已有 `_tg_functions`(scripts/lumos:64959)、`_tg_split_expected`(scripts/lumos:65139)、`_tg_call_parts`(scripts/lumos:65089)。它們靠 `_rg_methods(text, java, kinds=…)`(scripts/lumos:62214)共用同一套切法,docstring 明寫「測試防竄改比對傳測試註記,同一套切法」。
- C# 確實沒有函式邊界切法。`_cs_test_attr_pattern`(scripts/lumos:6550)與 `TEST_METHOD_RE`(scripts/lumos:6596)只做存在性檢查,`_tg_kind`(scripts/lumos:64791)也只認 Kotlin 與 Java 副檔名。所以 C# 要新寫,理由站得住。
- 但計劃沒說 Kotlin 那一半為什麼不直接用 `_tg_functions` 加 `_tg_split_expected`,而是把 Kotlin 也併進新寫的那一支。
- 比較自然的做法是:Kotlin 沿用既有那組,只為 C# 補一支。或者在 `_rg_methods` 的 `kinds` 與 `_tg_functions` 上擴充。
- 這是同一件事開兩套切法與斷言判讀,test-guard 的 responsibility 明寫「測試函式切法與斷言判讀」歸它(test-guard.md:5)。
- 這條我判 major。理由只涵蓋 C# 那一半,Kotlin 那一半沒有理由。

**(b) 〈需求原話〉格式與逐值核對。**
- 專案已有「使用者 YYYY-MM-DD 加冒號或直接接引號」的人說的出處格式,由 `_PLAN_SRC_USER_RE`(scripts/lumos:15634)與 `_plan_source_cell_ok`(scripts/lumos:15847)判,日期合法性有 `_plan_src_day_ok`。
- 計劃另立 `- [Q<n>] <誰> <日期>` 加 `>` 引用行,也要求「日期不是真日期或在未來」,但沒說重用 `_plan_src_day_ok`。
- 另立格式站得住的理由是:要逐字原話、可多行、可回寫答案,且不能動條款行與指紋(〈不做〉第三行)。
- 但計劃沒說日期與真假判斷要重用既有的,這要寫清楚。我標 ⚠。

**(c) 〈出處舉證〉表。**
- 這是第二張「誰說的」的表(第一張是〈依據來源〉的 `機制 | 依據 | 出處`,第二張是預期值表)。
- 「出處寫在另一張表、不寫條款行」跟鄰居的做法(〈依據來源〉、〈預期值表〉都是獨立表)一致,所以這個形狀是對齊的。
- 但計劃沒說切表與切格借 `_expected_table_lines`、`_expected_split_cells` 與 `_h2_section_lines`、`_plan_sources_uncomment`。
- `_expected_split_cells`(scripts/lumos:15515)的 docstring 特別警告「專案另外兩處寬鬆拆法用途不同」。計劃規定格內 `|` 要寫成 `\|`,恰好是這套嚴格版的語意,應該明講沿用,免得出現第三套拆法。我標 ⚠。

**(d) 寫回〈需求原話〉。**
- 範圍 4 的 `--answer` 寫回計劃,計劃只說「寫回」。
- 鄰居慣例是 `_vault_write_lock`(scripts/lumos:36674)加 `_situation_rule_write`(scripts/lumos:90711,內走 `_write_refusal_reason` 與 `_write_bytes_atomic`,拒符號連結與多重硬連結、寫完讀回)。
- 計劃沒提這組,有自寫一套寫入的風險。我標 ⚠(minor)。

## 4. 落點:不對齊(minor)

- 計劃 `lands_in: Systems/細節出處檢查`,這篇在會談目錄與凍結提交都找不到,是要新開的。
- 三個鄰居計劃的 `lands_in` 都是 `Systems/規格閘`(選擇點對應需求路線、高風險測試證據加嚴、條款回指範圍)。
- 規格閘.md 的 responsibility 已經包含 spec-trace、範圍回指、預期值表與〈依據來源〉(S22)。
- 新功能有三塊要改的程式:
  - 規格閘多印一行。
  - spec-trace 多印出處段。
  - 測試值核對,涉及 test-guard 擁有的切法。
- 照鐵則 5「改了程式要寫說明就寫進改到那支檔的家」,規格閘那一行與 spec-trace 那段應落在 `Systems/規格閘`。
- 新開一篇專管 `spec-origin` 指令本體可以接受:規格閘.md 已達 333 行、責任很滿。
- 但計劃要明講:規格閘與 spec-trace 的鉤子落在規格閘;若測試切法擴充既有函式,就落在 test-guard。目前只列了一個落點,沒有交代這兩處,屬 minor。

## 不對齊條目

1.
severity: major
blocking: 是
引句:「切測試函式兩種語言共用一支新寫的(既有的只認 Kotlin 與 Java)」
file: scripts/lumos:64959、scripts/lumos:62214、scripts/lumos:65139、scripts/lumos:64791。既有 `_tg_functions` 加 `_rg_methods(kinds=…)` 加 `_tg_split_expected` 已能切 Kotlin 的測試函式並判預期值。計劃把 Kotlin 也併進新寫的切法與斷言清單,等於同一件事開兩套。C# 沒有切法是真的,但 Kotlin 那一半沒有理由。

2.
severity: minor
blocking: 否
引句:「把回答寫回 `## 需求原話`(沒有這一節就補在第一個二級標題前面)」
file: scripts/lumos:90711、scripts/lumos:36674。寫回計劃的鄰居慣例是 `_vault_write_lock` 加 `_situation_rule_write`(拒符號連結、原子寫、讀回比對)。計劃沒說沿用。⚠

3.
severity: minor
blocking: 否
引句:「讀 `## 出處舉證`,逐列核對;沒舉證的條款與預期值表列一律是 AI 補的。」
file: scripts/lumos:15515、scripts/lumos:15539、scripts/lumos:15933。切表與切格要沿用 `_expected_table_lines` 與 `_expected_split_cells`(含 `\|` 語意),找節要沿用 `_h2_section_lines` 與 `_plan_sources_uncomment`。計劃沒寫,有出現第三套表解析的風險。⚠

4.
severity: minor
blocking: 否
引句:「日期不是真日期或在未來、沒有引用行、編號重複的,都不算原話」
file: scripts/lumos:15634、scripts/lumos:15847。專案已有人說的出處格式與日期真假判斷(`_plan_src_day_ok`)。計劃另立〈需求原話〉格式有理由,但日期判斷沒說重用既有的。⚠

5.
severity: minor
blocking: 否
引句:「`lumos spec-origin <計劃> --answer <題號> --quote "<原話>" [--as-is] [--who <誰>]`」
file: scripts/lumos:18805。鄰居指令找不到節點回 rc 2 加 stderr 擋下訊息,印計劃文字走 `_kill_esc` 或 `_esc_clean`(scripts/lumos:29642、scripts/lumos:24240)。計劃對 spec-origin 自己的回傳碼與外來文字跳脫都沒講。

6.
severity: minor
blocking: 否
引句:「lands_in:
  - Systems/細節出處檢查」
file: docs/lumos-toolchain-knowledge/Systems/規格閘.md:5(responsibility 已含 spec-trace、預期值表、〈依據來源〉)、docs/lumos-toolchain-knowledge/Systems/test-guard.md:5(測試函式切法與斷言判讀歸它)。三個鄰居計劃的 `lands_in` 都是 `Systems/規格閘`。新開一篇專管指令本體可接受,但規格閘與 spec-trace 的鉤子、以及切法若擴充既有函式的落點,計劃沒列。

不對齊共 6 條,其中 major 1 條
