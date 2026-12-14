severity: major

整合與知識同步鏡頭。我逐節讀完整份 spec,對照 `scripts/lumos`、`scripts/test_lumos.py`、手冊、家節點與兩份舊計劃查證。引句都逐字取自快照檔。

**驗過、沒問題的假設:**
- `_verification_system_targets`、`_impact_home_map`、`_choice_plan_sections`、`_choice_layer_plan_sides`、`_choice_layer_side_write`、`_choice_layer_cite` 都存在,行為跟 spec 描述一致。
- 交叉引用目標(`Projects/測試名收自由字串_計劃`、試用紀錄、兩份舊計劃)都存在。
- 材料不含、讀端回 None 的判斷,在程式裡是 `_VERIF_INACTIVE` 那條路。
- `invariant_test_refs` 保留反引號,所以 S7 的反引號名不會在 `_situation_rule_insert` 的「綁到 test」自驗被擋。

## 〈範圍〉3、4:旁證的內容會洩漏已記的判讀

severity: major
blocking: 是
spec 範圍 3、4 與〈用詞〉驗證紀錄:判讀代理從旁證引句判第 2 層。
引句:「判讀代理可以從旁證逐字引句判第 2 層(需求有寫、條款沒收),之後照第 2 層的路寫回成條款」
問題:舊計劃的盲判原則是「全新代理只看工具產生的材料,先看到別人的分類會被帶著走」(`docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:55`)。舊計劃 S13 也釘了「材料不含已記的層、處置提示或放行理由」。
家節點已經有一條 PITFALL 記過同族事故:材料把第 4 層的放行提示給了盲判代理(`docs/lumos-toolchain-knowledge/Systems/規格閘.md:156`,測試 `t_choice_infect_layer_redo_no_l4`)。
新旁證有兩條路會把這類內容灌回去:
- 驗證紀錄:任何 `plan_refs` 連到計劃、或驗了家節點的紀錄都會收。試用紀錄本身(`plan_refs` 指向存活寫回計劃、`system_refs` 指向規格閘)就逐個存活列了層與處置。S9 重跑後寫進驗證紀錄的「每個從第 1 層移走的存活落到哪一層」,下一次出材料就變成旁證。
- 家節點〈摘要〉:本 repo 的家節點滿是「放行」「lint-waive」「choice-kill」字樣,會原樣貼進材料。
撞牆的人:三個月後在本 repo 跑 `--template` 的人,拿到的是被已記判讀污染的盲判材料。S13 那條「不含 lint-waive/放行/待複核」的斷言,在有真實家節點的情境下會被旁證自己打破。
spec 沒有任何「旁證要過濾已記的層與處置」的機制,也沒有對應測試。

## 全文:要改的手冊、help、家節點句子,spec 一條都沒列

severity: major
blocking: 是
spec 全文:〈範圍〉1 到 7 只有程式與舊計劃指路,沒有任何「手冊、help、家節點、README 要改哪幾句」的項目,而 `lands_in` 寫了 `Systems/規格閘`。
引句:「都在既有的判讀材料產生與收件驗證裡加,不加指令與旗標」
問題:下面這些句子在上線後會變成錯的,spec 沒列:
- `skills/lumos-project-notes/commands/06-代碼審與推送.md:23`:「材料只含條款、預期值表、分段正文、壞法前後與覆蓋分類」(現在多了旁證),以及「第 3 層要引有綁測試的條款」。
- 同檔第 25 行「第 3 層在原條款補測試」、第 27 行「第 3 層在那條條款補測試」。人工驗條款的處置現在是「補自動測試或放行」。
- `skills/lumos-code-loop/SKILL.md:16`:「第 3 層在那條條款補測試」。
- `scripts/lumos:98956` 的 `choice-layer --help` 說明:「條款、預期值表、分段正文、壞法前後、覆蓋分類」與「引句要逐字出自它標的條款或段」。
- `scripts/lumos:99765` 一帶 `--gap` 的 help:`body-only` 寫成「計劃正文寫了」,但現在第 2 層也可以出自提交說明。
- `README.md:338`:「計劃正文寫了但沒有驗收條款收」。
- 家節點 `docs/lumos-toolchain-knowledge/Systems/規格閘.md`:
  - 第 126 行:「第 3 層要引有綁測試的條款(不是 manual 或 keeps)」與「basis 每一項的 plan 是材料涉及的計劃」。
  - 第 127 行:第 2 層依據指紋的算式,沒有旁證。
  - 第 128 行:推送閘第 3 層處置句。
  - 第 185 行:「第 2 層(含待複核)才寫」的前提,是依據為計劃正文。
撞牆的人:照手冊補測試的接手者,對人工驗條款會做錯事。
改動「會影響行為的 code」時,CLAUDE.md 鐵則 1 要求同一次工作寫回圖譜,這份 spec 沒把它排進範圍。

## 〈範圍〉5、〈實務隱患〉:提交說明旁證撐不過專案自己的提交流程

severity: major
blocking: 是
spec 〈範圍〉5 與〈用詞〉提交說明、〈實務隱患〉。
引句:「提交說明讀不到(淺複製、提交被改寫)時那份旁證當不存在,引它的判讀變待複核」
問題:spec 只提淺複製,漏了最常見的情況。專案規矩是「做到一半的本機提交,推之前壓成一個」,而「程式、圖譜筆記、審查卷證放同一個提交」。
判讀發生在推送之前,引的是 `commit:<40 位編號>`。壓提交或併入判讀檔的 amend 之後,那個編號就不存在了。
結果:所有引提交的第 2 層判讀,在推送閘與 CI 一律變待複核。重判之後又會引到新編號,下一次 amend 再變。
引提交說明這條路,在專案自己的標準流程下撐不到推送。
撞牆的人:在功能分支上做判讀的人,和在 CI 看到全數待複核的人。
spec 沒說判讀要在凍結之後做,也沒說用什麼穩定的識別取代提交編號。

## 〈用詞〉旁證上限:材料大小記帳漏了旁證

severity: major
blocking: 是
spec 〈用詞〉旁證上限。
引句:「存活自己的材料(分份用的大小)照舊不含計劃與旁證」
問題:`_choice_layer_split` 的 200KB 份上限只看存活自己的材料(`scripts/lumos:93732`),旁證只靠 `_choice_layer_plan_sides` 那條由大到小改旁檔的總量(`_CHOICE_LAYER_SHARED_MAX`,100KB)。
旁證是每個存活各自帶的:單一存活最多是家節點份數乘 16KB,加 3 份驗證紀錄乘 16KB,加 5 筆提交乘 16KB。
- 家節點份數沒有上限。〈用詞〉寫了「可能不只一篇」。
- 分組鍵是主計劃,不是檔案,同一組的 20 個存活可以來自 20 支不同的檔,各有不同的家節點與驗證紀錄。
- `_choice_layer_plan_sides` 現在是依一組的聯集算一次,每份材料共用同一組 `sides`。spec 沒說旁證在每份材料裡怎麼重複、怎麼去重。
結果:一份材料可以遠超 200KB,而且 `--template` 會把整份第 1 份印到 stdout。這正是舊計劃代碼審 r1、r2 修過的失控型態(「75 個存活切成 43 份」)。
spec 的 S5 只測單份旁證的截斷,沒有測整份材料總量。

## 〈範圍〉7:舊計劃指路漏掉會跟著翻掉的條款與 WHY

severity: major
blocking: 是
spec 〈範圍〉7。
引句:「不改它的條款定義行與預期值表」
問題:舊計劃 `選擇點存活回指條款_計劃` 裡跟這份衝突的不只 S14。
- 範圍 9 第 3 層定義,`選擇點存活回指條款_計劃.md:137`:「不是 `[manual:]` 或 `[keeps]`」。
- 預期值表:第 277 行「第 3 層,`where` 是 manual 條款 S9 | 整份拒收 rc2」。
- S14 條款定義(第 242 行):「那條是 manual」。
- 範圍 8、11(材料內容與第 3 層處置句)。
- 範圍 8 的 WHY(第 55 行盲判)與第 59 行「判成第 2、3 層的存活不問人」。
- `選擇點存活寫回成子條款_計劃` 的 WHY(第 50 行):「依據是計劃正文那一句、不是 AI 自己定的」。第 2 層現在可以出自低可信度的提交說明,這個前提不成立。
這份 spec 只在第 2 條列了 S14 與預期值表那一列。
更糟的是它讓 `t_choice_layer_record_validate` 裡的案例改了,條款定義行卻繼續寫著「那條是 manual」並綁同一支測試。條款字面與綁的測試對不上。
spec 沒有寫出「同時要處理第 2 輪、被取代的條款」這件事。

## 〈用詞〉人工驗條款:已撤除與作廢的條款被算進去

severity: major
blocking: 是
spec 〈用詞〉人工驗條款。
引句:「條款讀取器(`clause_bindings`)判成 `manual` 狀態的條款」
問題:`clause_bindings` 把 `[manual:已撤除,見 …]` 這種撤除後的正式寫法也判成 `state == "manual"`,也沒有排除標了 `[status:superseded]` 的條款。
程式碼已經知道這件事:`scripts/lumos:60531` 另外排除 `v.startswith("已撤除")`。
結果:判讀代理引一條已撤除的條款判第 3 層,處置寫「補一支自動測試綁上去,寫不出來就人確認後放行」。人被導去補已不存在的需求。
這是把「問白問」換成「補白補」。
spec 的 `cite_manual`、材料標「(人工驗)」、S1 都沒有把已撤除條款排除的規定與測試。

## 〈驗收條款〉S1、S7、S8 與既有測試:會翻紅的測試只列了一支

severity: major
blocking: 是
spec 〈範圍〉7、〈驗收條款〉。
引句:「條款字面其餘各案不動」
問題:spec 只承認 `t_choice_layer_record_validate` 的一案要改。我實際查到還有這幾支會紅或需要同步:
- `t_choice_layer_template`:有斷言 `"- S3:" in out`(`scripts/test_lumos.py:169045` 前後)。S1 預期是「- S3(人工驗):」,所以這支會紅。
- `t_choice_layer_plan_sides_total`(`scripts/test_lumos.py:169779`)與 `t_choice_layer_split_shared_plan`(`:169369`):用 `types.SimpleNamespace(view=...)` 的假 ctx 與只有 `clauses`、`bound`、`expected`、`sections` 的假視圖。`_choice_layer_plan_md` 與 `_choice_layer_plan_sides` 一旦讀 `v["manual"]` 或改簽名就紅。
- `:170231` 的 `deps` 夾具:直接用 3 個位置參數 `_ChoiceLayerCtx(lambda…, lambda…, tidx)` 建 ctx,並呼叫 `_choice_layer_deps(n, basis, [P], ctx)`。ctx 若為了讀 git 提交說明加了必填參數、或 deps 解析旁證編號,這支也紅。
- `t_choice_layer_push_hint`:S16 的第 3 層斷言要重看。處置句多了 `lint-waive choice:`。
改測試檔依記憶規則還要走簽章流程(`anchor approve`),spec 也沒提。

## 〈範圍〉4:旁證擋第 3 層靠實作細節

severity: minor
blocking: 否
spec 〈範圍〉4。
引句:「旁證沒有條款,只能撐第 2 層(第 3 層照舊要計劃條款)」
問題:驗證紀錄用 `_choice_plan_sections` 分段,而 `ctx.view` 只有一個 `_choice_plan_view`,會順便算出 `clauses` 與 `bound`。驗證紀錄正文常有 `- [S1]` 之類行。
spec 沒規定旁證編號一律不進 `_choice_layer_cite(3, …)` 那條 `is_cl and where in bound` 的路。
S4 只測了引〈合約行〉判第 3 層被拒,沒測引驗證紀錄裡剛好長得像條款號的 `where`。

## 〈範圍〉4:家節點段的指紋太脆,版本間會漂移

severity: minor
blocking: 否
spec 〈範圍〉4。
引句:「判讀依據指紋把引的旁證那一段原文算進去,旁證改了就變待複核」
問題:兩點。
- CLAUDE.md 鐵則 1 要求改 code 同次寫回家節點,每次寫回都會改〈摘要〉段,等於每次都讓引〈摘要〉的判讀變待複核。〈摘要〉是一整段,任何一行變動整段原文就變。
- 指紋算的是全段還是截斷後的段,spec 沒說。範本時與記錄時各自在當下的樹截斷,截斷點會飄,引句可能在記錄時已經被截掉。
因為待複核不改擋不擋,所以不是 blocker。

## 〈範圍〉5:提交編號的讀端沒規定驗格式

severity: minor
blocking: 否
spec 〈範圍〉5。
引句:「提交寫 `commit:<40 位提交編號>`」
問題:記錄時 plan 欄有清單比對。但讀端(choice-points、推送閘)的 `commit:<編號>` 來自判讀檔,而那個檔是從 B 版的樹讀出來的,內容不可信。
spec 沒說讀端要先過 `_FULL_SHA_RE`(`scripts/lumos:97788`)再丟給 `git show`,也沒說 `--` 隔開選項。

## 〈範圍〉6:`situation-rule` 的 `--test` 改法的涵蓋範圍沒講完

severity: minor
blocking: 否
spec 〈範圍〉6。
引句:「`situation-rule` 的 `--test` 改用 `_test_name_ok`(擋下訊息用 `_TEST_NAME_RULE_ZH`)」
問題:`_situation_rule_args_problem` 被兩條路共用,`scripts/lumos:89642`(`--seg` 情境題)與 `:96274`(`--point`)。spec 只寫了選擇點路徑的 S7,沒講 `--seg` 路徑是否一起放寬。
兩條路各自的 `run_cmd` 引號修補範圍也不同,#316 只修了跑測試指令那一層。

## 〈不做〉與〈範圍〉2:放行前綴與統計

severity: minor
blocking: 否
spec 〈不做〉與〈範圍〉2。
引句:「不加新的放行前綴:人工驗條款放行沿用」
問題:`_CHOICE_WAIVE_LABELS = ("等價", "不是需求", "不適用")`(`scripts/lumos:91239`)。人工驗條款的放行混進原本「壞法本身不適用」的桶。
spec 說看 REVISIT 那天的數字,但兩條 REVISIT 都沒寫要數這個。
`gov --stats` 的 `_render_gov_choice_ruled` 也只有 `gap_via`、`gap_layer`,沒有旁證種類或 `cite_manual`。
RETIRE-IF 的兩個門檻目前都只能人工翻判讀檔數。
另外,推送閘第 3 層處置句是每層固定的一句(`_CHOICE_PUSH_FIX`,`scripts/lumos:95401`),spec 說「兩種都講」。
結果是有綁測試的第 3 層存活,提示也會教人用 `lint-waive 不適用` 放行,而這條路以前對第 3 層不存在。

## 實務隱患逐類

- **守衛面:** 有,見上面第 1、4、7 條。spec 自己只講了「判讀代理拿低可信度提交說明湊第 2 層」,沒講盲判污染。
- **資安(注入類):** 有但在本專案威脅模型內放行。提交說明、驗證紀錄、家節點是外來文字,原樣貼進判讀代理的輸入。依 `lumos 威脅模型` 記憶,外來文字回顯放行。spec 沒寫這一類。
- **並行與一致性:** 有。判讀發生在提交壓合之前(第 3 條),旁證家節點在同一個工作內被改寫(第 9 條)。
- **效能與記憶體:** 有。材料大小(第 4 條);reader 端每筆引提交的判讀都要 `git show`,`choice-points` 每次呼叫都算 deps,沒有記憶化的規定。
- **金流、對外送出、不可逆:** 無。spec 的三條「已排除」理由我同意:純材料與驗證,判讀檔在版控裡、可用 `--withdraw` 撤回。
- **相容(舊判讀檔):** S8 要求逐字相同,已涵蓋 `cite_manual` 缺欄當假;`cite` 缺欄的舊檔退路在 `_choice_layer_text` 本來就有。

最嚴重 severity: major,blocking 7 條(盲判污染、手冊與家節點沒列、提交編號撐不過壓提交、材料大小失控、舊計劃衝突漏列、已撤除條款算人工驗、翻紅測試漏列);minor 5 條。
