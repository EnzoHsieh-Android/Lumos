severity: minor

**r1 發現的核對**
- r1 A1:已解決。常數已改成 `_CHOICE_LAYER_SRC_*`,跟 `_CHOICE_LAYER_PART_MAX` 等同前綴(file: `scripts/lumos:93271`)。
- r1 A2:部分解決。測試名檢查已改走 `_bind_name_problem`(file: `scripts/lumos:28402`)。接線和多出來的三道規則還有缺口,見下面第 1 條。
- r1 A3:已解決。提交說明走 `_lens_git`(file: `scripts/lumos:80946`),沒另寫 git 包裝。
- r1 A4:已解決。16KB 的截法已寫進〈用詞〉。
- r1 A5:已解決。`lands_in` 已加 `Systems/棧別提問表態閘`。

**新發現**

severity: minor
blocking: 否
〈範圍〉6(寫回指令的測試名)。
引句:「含反引號但不是頭尾成對包住整個名稱」
- 問題 1:三道額外規則(空反引號、含 `|`、反引號不成對)只加在 situation-rule 這條路。
  - guard bind 與 guard settle 是另一條路,走同一支 `_bind_name_problem`,卻不會擋這三種。
  - `_test_name_ok` 的設計是「全庫一支」(file: `scripts/lumos:7190`)。這樣兩條寫入路對同一個測試名的判法會不一樣。
- 問題 2:「整串剛好被一對反引號包住」已有既有函式 `_unwrap_backticks`(file: `scripts/lumos:7138`),條件是頭尾都是反引號且反引號總數為 2。`_split_test_ref_ex` 也用它(file: `scripts/lumos:7160`)。spec 沒提它,實作很可能再寫一套同語意的判斷。
- 問題 3:`_situation_rule_args_problem` 目前沒有 repo 根參數(file: `scripts/lumos:88914`),而 `_bind_name_problem` 要 `repo_root` 才讀得到平台設定。spec 沒寫怎麼接。兩個呼叫端都有 `rr`(file: `scripts/lumos:89642`、`scripts/lumos:96274`)。

severity: minor
blocking: 否
〈用詞〉旁證,家節點三段的取法。
引句:「摘要裡以 `KEY:★` 起頭的行,可信度高」
- 問題:spec 用前綴(`KEY:★`、`WHY:` 等)和 `[status:superseded]` 篩摘要行,卻沒指名讀摘要的既有函式。
  - 既有的是 `_note_summary_entries`(file: `scripts/lumos:4936`),已處理區塊寫法的續行接回與單行 summary 退路。
  - `_slot_summary_entries` 用同一支加 `slot_parse` 拆欄位(file: `scripts/lumos:4951`)。
  - 沒寫明就可能自己切行,多出第二種摘要讀法;續行的行會被誤判成不是前綴行。
- 決策那段同理:`parse_decisions`(file: `scripts/lumos:34205`)與判 `valid: false` 的既有口徑(file: `scripts/lumos:34273`)沒被點名。

severity: minor
blocking: 否
〈用詞〉旁證編號。⚠
引句:「家節點用圖譜內路徑(含 `.md`,跟計劃同一種寫法」
- 問題:spec 指定用 `_impact_home_map` 加 `_home_systems` 對出家節點,但 `_home_systems` 回的是去掉 `.md` 並正規化過的名稱集合(file: `scripts/lumos:91780`),不是含 `.md` 的圖譜內路徑。
- spec 沒說名稱怎麼換回路徑。`text_of` 要的是含 `.md` 的路徑(file: `scripts/lumos:93378`)。鄰居 `_choice_test_order` 只比名稱,不需要換(file: `scripts/lumos:79141` 的對照表結構)。
- 判不準:實作可能在這裡另寫一套名稱轉路徑的對照。⚠

**其餘核對沒問題的地方**
- 圍欄走 `_choice_layer_fence`(file: `scripts/lumos:93791`)。
- 人工驗條款以 `clause_bindings` 的 `state == "manual"` 加「全部以已撤除起頭則排除」判定,跟 `_ns_tr_manual_clauses` 一致(file: `scripts/lumos:60519`)。
- 旁證的 48KB 總量上限(`_CHOICE_LAYER_SRC_PART`)另成一套,不走既有的旁檔機制(`_choice_layer_plan_sides`、`_choice_layer_split`)。
  - spec 在 PRIOR-ART 與 WHY 寫了不選旁檔的理由(旁檔只挪位置、總量不降),不算引進第二種做法。

最嚴重 severity: minor;blocking 0 條。
