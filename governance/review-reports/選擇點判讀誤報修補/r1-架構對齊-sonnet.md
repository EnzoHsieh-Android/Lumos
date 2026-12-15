severity: minor

整體判斷:這份設計大致走既有路徑。它沿用 `_choice_plan_sections` 分段、`_impact_home_map` 找家節點、`_verification_system_targets` 判驗證紀錄、`_choice_layer_plan_sides` 與 `_choice_layer_side_write` 的旁檔機制,以及共用的 `_test_name_ok`。沒有跨層直呼,也沒有另寫一套分段、家節點對照或旁檔機制。有 5 條不一致,都屬 minor,另有一條 ⚠ 提醒。

**問 1 分層與依賴方向**

分層看起來一致。新東西都掛在 `_choice_layer_*` 這一層:`_choice_layer_cite` 改成兩種條款都認,`_choice_plan_view` 多一組人工驗條款(跟現有的 `bound` 並列),旁檔改成依種類取排版。依賴方向仍是 `_choice_layer_render` 用 `ctx`,`ctx` 不反過來呼叫上層。

家節點對照也沿用鄰居的做法。`_choice_scope_route2` 用 `_impact_home_map(guard["tenv"])` 加 `_home_systems(homes, file)`(file: `scripts/lumos:93685`)。`_impact_home_map` 是「不讀 git」的記憶體對照(file: `scripts/lumos:79141`),所以推送閘讀被推送版本時家節點用那一版的樹,跟鄰居一樣。

⚠:`_ChoiceLayerCtx` 目前只有 `text_of`、`doc_raw`、`tidx`、`blob_of` 四個來源(file: `scripts/lumos:93378`),由 `_choice_layer_ctx_here` 建出(file: `scripts/lumos:93511`)。計劃寫「讀端現場多一支讀提交說明的」,卻沒講家節點的開頭欄位從哪進來。鄰居是從 `guard["tenv"]` 直接取,不經 ctx。這只是計劃沒寫清楚的接線細節,不是已經不一致,我不列為 finding。

**問 2 命名與錯誤處理**

錯誤處理跟鄰居一致。讀不到就當不存在,對應 `ctx.view` 讀不到回 None、材料印「(讀不到)」、判讀檔 `doc` 讀不到回 None(file: `scripts/lumos:93397`、`scripts/lumos:93860`)。計劃寫「提交說明讀不到當那份旁證不存在」,走同一條路。判讀檔新欄位 `cite_manual` 與 `sources` 也跟現有的 `cite` 同形。有兩處命名或訊息跟鄰居不同:

- 新常數的前綴不一致。
severity: minor
  blocking: 否
  引句:「每個存活最多 3 份驗證紀錄(`_CHOICE_SRC_VER_MAX`)、5 筆提交(`_CHOICE_SRC_COMMIT_MAX`)」
  這一帶的常數都叫 `_CHOICE_LAYER_*`(`_CHOICE_LAYER_PART_MAX`、`_CHOICE_LAYER_DOC_MAX`、`_CHOICE_LAYER_SHARED_MAX`),計劃卻開了 `_CHOICE_SRC_*` 這個新前綴。
  file: `scripts/lumos:93271`、`scripts/lumos:93279`、`scripts/lumos:93729`

- 寫回指令的測試名檢查沒走「寫進 `[test:]` 之前」的共用那支。
severity: minor
  blocking: 否
  引句:「`situation-rule` 的 `--test` 改用 `_test_name_ok`(擋下訊息用 `_TEST_NAME_RULE_ZH`)」
  `_bind_name_problem` 是 guard bind 與 guard settle 兩條寫入路共用的。它先過 `_test_name_ok`,多平台專案還用 `_split_test_ref_ex` 擋會被讀端誤認為平台前綴的冒號。訊息格式固定是「測試名『…』不合法(…規則)」。計劃只接 `_test_name_ok`,多平台的冒號那道沒提。如果 situation-rule 下游另有處理,計劃應該寫明。
  file: `scripts/lumos:28402`、`scripts/lumos:88921`

**問 3 第二種做法**

沒有實質的第二套分段、第二套旁檔機制或第二套名稱規則。有兩處有走成第二套的風險:

- 讀提交說明的 git 寫法沒指定用哪個既有包裝。
severity: minor
  blocking: 否
  引句:「讀端現場多一支讀提交說明的(`git show -s --format=%B`,照既有的 git 逾時)」
  這份檔案已經有通用的 git 包裝 `_lens_git`(file: `scripts/lumos:80946`;docstring 寫「不另寫第三個 git 包裝」)與 `_nodehome_git`(file: `scripts/lumos:56449`)。讀被推送版本檔案用的 `_kt_sit_read_many` 是一次批次讀完(file: `scripts/lumos:45751`)。
  既有的逾時常數有 `_KILL_GIT_TIMEOUT`、`_disp_git_timeout`、`_git_timeout` 三種,計劃寫「既有的 git 逾時」沒指是哪一個。每個存活最多 5 筆提交,逐筆 `git show` 也跟鄰居的批次習慣不同。建議計劃指明走 `_lens_git`(或 `_nodehome_git`)加哪個逾時,或說明為什麼不批次。

- 驗證紀錄的「連到計劃」沒說用既有的反向索引。
severity: minor
  blocking: 否
  引句:「`plan_refs` 連到這個存活涉及的計劃;驗了它的家節點」
  `build_typed_index` 已經建好 `plan_refs` 的反向索引(file: `scripts/lumos:1150`),計劃沒提。實作時可能另寫一套掃全圖譜的反向查詢。

大小上限不算第二種做法。計劃整組超過時仍走 `_CHOICE_LAYER_SHARED_MAX` 與旁檔,三個新常數只管單項上限。

**問 4 落點**

lands_in 只列 `Systems/規格閘`,大部分是對的。規格閘的 responsibility 明寫涵蓋「存活判讀(choice-layer 的判讀材料、判讀記錄與驗證…)」,而且 `Systems/規格閘.md:74` 已有 situation-rule `--point` 的 WHY。不用另開一篇。有一處落點不完整:

- 範圍 6 的測試名檢查是共用函式,影響到另一條路。
severity: minor
  blocking: 否
  引句:「寫回指令的測試名改走全庫共用的測試名規則」
  `_situation_rule_args_problem` 有兩個呼叫端:`--seg` 情境題路徑(file: `scripts/lumos:89642`)與 `--point` 選擇點路徑(file: `scripts/lumos:96274`)。改規則會同時改兩條。`--seg` 路徑的說明在 `Systems/棧別提問表態閘.md`(第 172 行有 `--test <測試>`),計劃的 lands_in 與 S7 都沒碰它。建議二選一:lands_in 加 `Systems/棧別提問表態閘`,S7 補一案驗 `--seg` 路徑;或明講只改 `--point` 那條,並分開處理。

不對齊共 5 條,其中 major 0 條。
