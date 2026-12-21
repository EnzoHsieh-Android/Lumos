severity: major

我沒建任何暫存檔,所以沒有東西要刪。

## 1. 分層與依賴方向:大致對齊,只有一處新機制(見第 3 問)

- **決定分類**:放在 `_sd_*` 這一組。這組本來就會呼叫選擇點那邊的共用件:`_sd_handed_in` 呼叫 `_choice_layer_load_result`,file: `scripts/lumos:21496`;`_sd_view` 與 `_sd_unanswered` 用 `_CHOICE_ASK_TOP`,file: `scripts/lumos:21608`、`scripts/lumos:21601`。依賴方向跟鄰居一致,沒有跨層直呼。
- **先問五題的挑法**:計劃要讓 `_sd_view` 與 `_sd_unanswered` 共用同一套挑法,不分兩處各寫一份。現況兩處各切一次 `[:_CHOICE_ASK_TOP]`,算同一規則的兩個呼叫點,所以對齊。
- **等價證據**:加在 `_choice_layer_rule_errs`、`_choice_layer_doc`、`_CHOICE_HUMAN_REST` 這條既有流程上,file: `scripts/lumos:102572`、`scripts/lumos:102731`、`scripts/lumos:104861`。「未決」是 `_CHOICE_HUMAN_REST` 多一列,對帳照舊算,位置對齊。
- **有值斷言規則**:接進 `_tg_fn_findings`、`_TG_SINGLE_VERSION_RULES`、`_TG_WHY`、`_TG_LIMITS`,跟 `tq/conditional-assert` 同路,file: `scripts/lumos:70324`、`scripts/lumos:69900`、`scripts/lumos:69611`、`scripts/lumos:70748`。對齊。
- **放行標記**:`tool_mark` 沿用放行檔與治理帳事件各一欄的做法,跟 `clause` / `clause_confirmed` 同形,file: `scripts/lumos:105139`。對齊。

## 2. 命名與錯誤處理:大致對齊,有三處小差異

**對齊的部分**
- **整份不收**:類別或 `none` 寫錯整份不收。對照 `_sd_record` 的「整份沒收(原本的清單沒有動)」與 rc 2,file: `scripts/lumos:21517`。
- **只退一筆**:`tried` 放錯層或形狀不對只退那一筆。對照 `_choice_layer_sift` 的逐筆退件,file: `scripts/lumos:102610`。
- **提醒前綴**:有值規則印「提醒:」。對照 `_cl_say_lint_guard_notes`,file: `scripts/lumos:107763`。

**差異 A:命名撞名**
- 計劃要在 `lumos test-guard --json` 每筆候選加 `report_only` 欄,並新增 `_TG_REPORT_ONLY`。
- 但新增告警閘裡 `report_only` 已經有別的意思,指「沒帶檔案佔位、被降級成只報不擋的檢查命令」。出處:`out["report_only"]`,file: `scripts/lumos:55846`;`_cl_say_lint_report_only_note`,file: `scripts/lumos:107747`。
- 同一個名字在同一道閘裡指兩件不同的事,讀的人會搞混。
severity: minor
- blocking: 否,命名跟鄰居不一致但結構沒壞。
- 引句:「`_TG_REPORT_ONLY`(新增)只放它;新增告警閘把只報不擋的候選另放」

**差異 B:第 4 層沒附 `tried` 照收,不退件**
- 鄰居的做法是缺要件就退整筆,例如第 4 層 reason 不足 10 實字就退,file: `scripts/lumos:102604`。
- 計劃改成「沒寫證據就收下,再靠『沒有這個欄位』推出未決」,等於多一種「靠欄位不存在才成立」的狀態。計劃有寫理由,理由說得通。
- ⚠ 計劃沒提 `_CHOICE_LAYER_KEYS`,file: `scripts/lumos:101387`。`_choice_layer_item_errs` 會把名單外的欄位整筆退掉(「有不認得的欄位」,file: `scripts/lumos:102595`),所以 `tried` 不加進名單,第 4 層的判讀一律被退。這點請編排者在計劃裡確認有列。
severity: minor
- blocking: 否,有理由的取捨,結構沒壞。
- 引句:「第 4 層沒附 `tried` 照收、不退件」

**差異 C:「人覆核的標記」其實已有現成欄位**
- 選擇點放行的治理帳事件已經帶 `label`(等價、不是需求、不適用),file: `scripts/lumos:54343`、`scripts/lumos:105148`。
- 計劃另造「人的標記」這個詞,又說 `_lint_waivers_add` 要多一個選用參數。
- 現況是整條放行直接呼叫 `_lint_waivers_add_many` 帶額外欄位,file: `scripts/lumos:105143`;`_lint_waivers_add` 只是固定四欄的薄包裝,file: `scripts/lumos:55679`。
- 建議計劃講清楚 `tool_mark` 走哪一條,以及人的標記沿用 `label`。
severity: minor
- blocking: 否,小差異。
- 引句:「`lint-waive --list` 印出兩個標記;`_lint_waivers_add` 多一個選用參數帶這一欄」

## 3. 第二種做法:有一條 major、一條 minor

**major:逐條規則的「只報不擋」是第二種告警等級機制**
- **現有的告警等級**:專案原本只有一種,就是整道閘的模式 `lint_new.gate = block|warn|off`,file: `scripts/lumos:55913`、`scripts/lumos:107763`。
  - warn 模式下,作弊候選也會印成「提醒:」。
  - 起點是空樹時的 `no-baseline`,也是只印不擋,file: `scripts/lumos:55940`。
  - 這些都是整道閘一起切,沒有逐條規則的等級。
- **現有的 tq 規則**:全部是擋的。`tq/conditional-assert` 的計劃自己寫「test-guard 多一條會擋推送的規則」,file: `docs/lumos-toolchain-knowledge/Projects/測試訊號三條補強_計劃.md:111`。
  - 所以派工詞說的「現有 tq 規則的告警等級慣例」,目前沒有可照的前例。
- **計劃新增的東西**:`_TG_REPORT_ONLY`、`_lint_new_guard_new` 裡把候選拆成「要擋 / 只提醒」兩堆、`cmd_test_guard` 另列一段且離開碼不算它、`--json` 加欄位。
  - 其中 `cmd_test_guard` 現在是「有候選就 rc 1」,file: `scripts/lumos:70724` 一帶的 `return 1 if cands else 0`。
  - 這等於在 warn 模式與 `no-baseline` 之外,新開第三條「只提醒」路徑。
- **跨語言不一致**:計劃自己承認 C# 那份會把同一個 `tq/presence-only` 做成會擋。同一個規則 id 在兩個語言的告警等級不同。
- **可重用的做法**:重用現有 warn 模式的呈現,也就是 `_cl_say_lint_guard_notes` 的「提醒:」印法。若一定要逐條分級,應該跟 C# 那份協調成同一個分級機制再做,不要這份先蓋一套。
severity: major
- blocking: 是,判準是引入了第二種告警等級做法。
- 引句:「`_TG_REPORT_ONLY`(新增)列出只提醒的規則」
- 引句:「只報不擋,照現有 tq 規則的告警等級慣例」

**minor:另寫一支讀結果檔**
- 計劃替 spec-origin 另寫一支讀結果檔的函式。`_sd_handed_in` 與選擇點判讀現在共用 `_choice_layer_load_result`(含 BOM 處理與 `_json_shallow` 防深巢),file: `scripts/lumos:102642`。
- 另寫一支會把「BOM、巢狀深度、非 JSON」這套防護複製一份。
- 建議改成擴充既有那支(例如多收物件),或讓新函式內部呼叫既有那支的防護。
- ⚠ 這條是否算「第二種做法」我判不準,先標 minor,交編排者裁。
severity: minor
- blocking: 否。
- 引句:「讀結果檔另寫一支(共用的 `_choice_layer_load_result` 只收陣列、選擇點判讀也用它,不動它)」

## 4. 落點合不合理:合理

- 決定分類落在 `Systems/細節出處檢查`。它掛 `scripts/lumos`,且正文談到 spec-origin。
- 等價證據落在 `Systems/規格閘`。choice-points 與 choice-layer 的字眼集中在它(各 19 與 5 次)。
- 有值規則落在 `Systems/test-guard`。它的 responsibility 已寫明含「接進新增告警閘的那一層」,所以 `_lint_new_guard_new` 的改動不用另開節點。
- 測試品質標準落在 `Systems/test-quality-cli`,型錄落在 `Systems/kotlin規則包`,兩篇都已有家。
- 派工措辭落在 `Systems/每輪修補差異派工`,它的 about_code 含 `templates.md` 與 code-loop 的 `SKILL.md`。
- ⚠ 另一個檔 `commands/03-寫回圖譜.md` 不在任何節點的 about_code 裡。計劃已在〈實務隱患〉自己講了這點,所以不另計 finding。

不對齊共 5 條,其中 major 1 條。

- 大問題:逐條規則的「只報不擋」是第二種告警等級機制。
- 小問題:`report_only` 命名跟既有欄位撞名。
- 小問題:第 4 層沒附 `tried` 照收,加上 `_CHOICE_LAYER_KEYS` 沒列。
- 小問題:「人的標記」與既有 `label`,以及 `_lint_waivers_add` 的寫法。
- 小問題:另寫一支讀結果檔。
