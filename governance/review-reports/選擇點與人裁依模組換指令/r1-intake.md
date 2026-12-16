preflight-4: ran

## 前掃結果

類別照前掃的四類編號(①讀者讀不讀得懂、②引用與清單對不對、③計劃內部一致、④對程式的語意)。16 條逐條開程式或筆記核對過,前掃講的都對,全部已改,沒有不採的。

- ①-1|〈名詞〉|已改:補「準備物件」「抽查」「跑不出結果」「基準不綠」四條(照 `_KillPrep`、`_ChoiceKillRun.audit_done`、`_choice_kill_judge` 的實際意思寫)。
- ①-2|〈預期值表〉來源欄|已改:「編排者定的方向 N」全部換成本計劃〈做法〉的小節名,或前半計劃、問題單、驗證紀錄的具體出處;全文已無這個字樣。
- ②-1|〈筆記與說明同步清單〉|已改:「多平台換候選只清這個平台組的列」核對後在 Systems/guard-kill 摘要講「寫檔與還原的兩步各只有一份」的那行 WHY,不在 Systems/規格閘;移到 guard-kill 那一條,規格閘那一條改成只講治理帳欄位。
- ②-2|〈做法〉既有測試要翻|已改:新增小節〈既有測試要翻的清單〉,列 `t_guard_kill_module_cmd`(三條)、`t_platform_cmd_key`(空窗期那一組)、`t_cs_choice_fix4_wording`(字串釘簽名)、`t_choice_kill_timeout_gradle_hint`(釘位置參數,保留簽名所以不用翻),並寫明搜過的詞與結果。
- ②-3|〈選擇點端〉與預期值表|已改:前半章節名寫全名〈設定鍵的印法與空窗期提示〉。
- ③-1|〈驗收條款〉S4|已改:`[scope:3,4,6]`;同類漏標一併補:S1 改 `[scope:1,2,3,4]`(含治理帳欄位與加速路徑退回)、S5 改 `[scope:1,5]`(含引擎交回的結果列帶模組)。
- ③-2|〈筆記與說明同步清單〉總路線那一項|已改:補「三行回頭條件改成四行並補上問題單那一行」。
- ④-1|〈預期值表〉S1 感染觀測、S2 覆蓋資料檔|已改:核對 `_choice_unit_variant` 只認 `test<變體>UnitTest`;兩列改用 `feature/checkout/impl`(`testDebugUnitTest`),另加一列純 Kotlin 模組退回逐支跑。
- ④-2|〈選擇點端〉舊帳、預期值表 S4|已改:核對 `_ChoiceKillRun.finish` 寫的是 `[n for _p, n in aborted]`(只有測試名),`_choice_kill_pick` 的呼叫者是 `_choice_kill_ledger`;改成用測試名集合 `mod_names` 比對,寫明傳遞路徑與同名跨平台的保守判法。
- ④-3|〈治理帳〉、S4、預期值表|已改:核對 `_choice_kill_report` 是六個字典欄位(另有布林 `merge_tripped`),`merge_why` 在 `_choice_event_extra`(每個壞法那筆);全文「七個」改對,補 `merge_why` 對模組組的寫法。
- ④-4|〈組鍵〉、〈人裁〉|已改:核對人裁讀的是 `result_out["rows"]`(逐欄手寫、沒有 module);選定「交回呼叫端的結果列多帶 `module`,人裁的 `killing_module` 只從這裡取」。
- ④-5|〈狀態逐項去向〉|已改:整張表重寫,補前掃點名的三列,`_KillMerge` 十三本字典逐本點名,並照指定的八種寫法在指定範圍搜了一遍:命中 107 處,表裡涵蓋 107 處(其中 23 處是跟組無關的排序,歸在一列並逐支點名函式)。
- ④-6|〈預期值表〉例設定|已改:核對 `_kill_merge_ready` 在不同名測試不到 2 支時記「合併道不足 2 支」;例設定每個模組改成兩支不同名的測試,另加一列「一組只有一支」。
- ④-7|〈選擇點端〉、〈人裁〉、S3、S5、預期值表|已改:核對 `_situation_rule_say` 印 `擋下:` 加訊息到標準錯誤,選擇點的三道檢查與人裁的拒絕都經它;同名提醒不經它(`⚠ ` 開頭)。全部改成對得上字面的說法。
- ④-8|〈選擇點端〉Android 任務檢查、預期值表 S3|已改:核對 `_gradle_blocked_tasks` 讀的是模組資料夾的建置檔、`_gradle_module_candidate` 的來源是被改壞的原始碼檔;輸入補建置檔含 Android 外掛字樣,定下模組組不印「模組候選」、改印一行模組資料夾。
- ④-9|〈選擇點端〉、〈實務隱患〉、依據來源|已改:核對守衛資料走 `_vault_repo_root`、引擎走 `_repo_root_from_env`;選定「選擇點端算組鍵改用引擎那一支取根函式載入設定」,逐列核對留作保底。

## 語意類修改前後對照

### ④-1

- 修改前(預期值表):`| S1 | 例設定;行 M 的壞法存活、觸發感染觀測 | 感染觀測那一次假腳本記到的任務是 `:core:money` 開頭的,不是 `:app` | 本計劃〈組鍵〉:感染觀測那一次引擎呼叫同樣分組 |`
- 修改後:`| S1 | 例設定;行 C 被 `checkoutOnly`、`checkoutTwo` 守著,壞法是可觀測的那一類而且兩支都沒抓到(存活),觸發感染觀測 | 感染觀測那一次假腳本記到的任務都以 `:feature:checkout:impl:` 開頭,沒有 `:app:` 開頭的;這一行有一筆感染觀測事件 | 本計劃〈組鍵〉:感染觀測那一次引擎呼叫同樣分組;〈選擇點端〉感染觀測 |`
- 修改前(預期值表):`| S2 | 例設定但把 `core/money` 那條指令的 Gradle 路徑寫成 `:money`(資料夾仍是 `core/money`);問測試結果資料夾與覆蓋資料檔的位置 | 兩個位置都在 `core/money` 底下,不是 `money` 底下 |`
- 修改後:`| S2 | 例設定但把 `feature/checkout/impl` 那條指令的 Gradle 路徑寫成 `:checkout:testDebugUnitTest`(資料夾仍是 `feature/checkout/impl`);問測試結果資料夾與覆蓋資料檔的位置 | 兩個位置都在執行目錄的 `feature/checkout/impl` 底下,不是 `checkout` 底下 |`
- 新增一列:`| S1 | 例設定並開覆蓋與合批編譯;行 M 被 `moneyOnly`、`moneyTwo` 守著,壞法存活 | (`android`, `core/money`) 那一組:假腳本沒有收到任何 `compile` 開頭的任務;沒有覆蓋資料檔(問位置回 None);兩支測試各自逐支跑過壞法;感染觀測結果是不觀測(`unobserved`);判定是存活 |`
- 修改前(〈選擇點端〉):「推不出形狀(例如純 Kotlin 模組的 `test` 任務接不上合批編譯與覆蓋)照既有規則退回逐支跑;這批不擴充認得的任務形狀。」
- 修改後:「推不出形狀照既有規則退回:任務不是 `test<變體>UnitTest` 的(例如純 Kotlin 模組的 `:core:money:test`),合批編譯不做、逐測試覆蓋接不起來(沒有覆蓋資料檔)、感染觀測不觀測,壞法逐支跑。這批不擴充認得的任務形狀。」

### ④-2

- 修改前:「存活:既有規則是守衛測試指紋沒變就帶過去不重跑。多一個例外:那筆帳的「基準不綠而拿掉的測試」清單(`aborted`)裡,有任何一支現在分得到模組組,就不帶、重跑——那支測試當時是因為用錯指令才量不到,現在量得到了,它可能殺得掉這個壞法。實作:`_choice_kill_pick` 多一個選填參數(一支「測試鍵 → 是不是模組組」的函式,預設 None 表示不檢查);`cmd_choice_kill` 傳入。沒有表的專案沒有模組組,這個例外永遠不成立。」
- 修改後(三條):
  - 「存活:既有規則是守衛測試指紋沒變就帶過去不重跑(依覆蓋判的存活另看覆蓋指紋)。多一個例外,兩種存活都適用:帳上那一筆的 `aborted`(基準不綠而拿掉的測試,只存測試名、不帶平台)裡,有任何一個名字屬於「現在分得到模組組的測試」,就不帶、重跑——那支測試當時是用錯指令才量不到,現在量得到了,它可能殺得掉這個壞法。」
  - 「名字怎麼對回測試:`_choice_kill_body` 從 `guard["gkeys"]` 算一個集合 `mod_names` =「組鍵是模組組的那些測試鍵的測試名」。同一個名字在兩個平台各有一支守衛測試、只有一支在模組組時,這個名字也算在裡面(保守:寧可多跑一次)。名字已經不在守衛測試裡的不用管(守衛測試指紋已經變了,既有規則就會重跑)。」
  - 「參數怎麼傳:`_choice_kill_body` → `_choice_kill_ledger(…, mod_names=None)` → `_choice_kill_pick(…, mod_names=None)`,兩支都是新增的選填參數、預設 None 表示不檢查(既有呼叫與既有測試的呼叫法不受影響)。`aborted` 裡不是字串的項目略過。沒有表的專案 `mod_names` 是空集合,這個例外永遠不成立。」
- 修改前(預期值表):`| S4 | 舊帳有一筆行 M 的存活列,`aborted` 含 `android:moneyOnly`;守衛測試指紋沒變;現在用例設定再跑 | 這一行重跑 |`
- 修改後:`| S4 | 舊帳有一筆行 M 的存活列,`aborted` 是 [`moneyOnly`](只有測試名);守衛測試指紋沒變;現在用例設定再跑 | 這一行重跑 |`
- 修改前:`| S4 | 舊帳有一筆存活列,`aborted` 是空的或只含 `android:appOnly`;守衛測試指紋沒變;例設定 | 這一行不重跑(照既有規則帶過去) |`
- 修改後:`| S4 | 舊帳有一筆存活列,`aborted` 是空清單或 [`appOnly`];守衛測試指紋沒變;例設定 | 這一行不重跑(照既有規則帶過去) |`
- 新增一列:`| S4 | 兩個平台 `android`(例設定)與 `android2`(沒有表)各有一支守衛測試叫 `sharedName`,`android` 那一支在 core/money;舊帳存活列的 `aborted` 是 [`sharedName`] | 這一行重跑 |`

### ④-3

- 修改前(〈治理帳〉):「run 那一筆:`merge_unclean`、`merge_off`、`merge_why`、`merge_trips`、`merge_reopen`、`merge_init_off`、`merge_isolated` 七個既有欄位只放無模組組。」
- 修改後:「run 那一筆(`_choice_kill_report` 組):`merge_unclean`、`merge_off`、`merge_trips`、`merge_reopen`、`merge_init_off`、`merge_isolated` 六個既有欄位(都是 {平台名: …})只放無模組組,組的時候把 `_KillMerge` 對應那幾本裡鍵是 tuple 的濾掉。」(後面接「`merge_tripped`(整次一個布林)不變。」)
- 修改前(〈治理帳〉每個壞法那一筆):「`merge_kind`(現在是 {平台名: 種類})只放無模組組;這個壞法的測試全在模組組時它是空物件。模組組放 `module_merge_kind`:清單,每項 `{"platform", "module", "kind"}`,依 `_kill_gkey_sort` 排。」
- 修改後(三條):
  - 「`merge_kind`(現在是 {平台名: 種類})只放無模組組;這個壞法的測試全在模組組時它是空物件。」
  - 「`merge_why`(現在是 {平台名: 快篩沒跑乾淨的原因},沒有就不帶這一鍵)只放無模組組;無模組組都跑乾淨時照舊不帶。」
  - 「模組組放 `module_merge_kind`:清單,每項 `{"platform", "module", "kind"}`,那一組快篩沒跑乾淨時多一格 `why`(截到既有原因欄的長度上限),有才帶;依 `_kill_gkey_sort` 排;這個壞法沒有測試在模組組就不寫這一鍵。`_choice_event_extra` 多一個選填參數收它。」
- 修改前(S4):「判定事件 應 把模組組的快篩種類寫在 `module_merge_kind`、run 事件 應 把模組組的快篩狀態寫在 `module_groups`,既有的 `merge_kind` 與七個 `merge_` 欄位 應 只含無模組組」
- 修改後:「判定事件 應 把模組組的快篩種類與沒跑乾淨的原因寫在 `module_merge_kind`、run 事件 應 把模組組的快篩狀態寫在 `module_groups`,既有的 `merge_kind`、`merge_why` 與 run 那筆六個 `merge_` 字典欄位 應 只含無模組組」
- 修改前(預期值表):「判定事件 `merge_kind` 是空物件;run 事件七個 `merge_` 欄位裡沒有任何鍵提到 `core/money`」
- 修改後:「判定事件 `merge_kind` 是空物件;run 事件六個 `merge_` 字典欄位都是空物件」;另新增一列釘 `why`:「`module_merge_kind` 那一項 `kind` 是 `unclean`、`why` 是 W;判定事件沒有 `merge_why` 鍵(無模組組跑乾淨了)」

### ④-4

- 修改前(〈人裁〉):「殺傷力本身:人裁交給引擎的臨時配方不變(不帶 `module`);引擎因範圍 1 自己分到模組組、用模組指令量基準與跑壞法。人裁拿到的結果列多 `module`(引擎填的)。」與「人裁選擇點那條路記「殺掉它的測試」的地方(`_situation_rule_point`)維持「平台:測試名」(`_choice_test_key`);它寫治理帳的那一筆,測試在模組組時多帶 `killing_module`,有才寫。」
- 修改後(〈組鍵〉新增):「交回呼叫端的結果(`result_out["rows"]`,`cmd_guard_kill` 結尾逐欄組的那一段;人裁與 `kill-add --try` 讀的是它):同樣在結果列有 `module` 時多帶 `module` 一鍵,沒有就不帶。人裁的 `killing_module` 只從這裡取(見〈人裁〉)。」
- 修改後(〈人裁〉):「模組從哪裡來(只認一個來源):人裁讀的是引擎交回的 `result_out["rows"]`;這批讓那一列在結果列有 `module` 時多帶 `module`(〈組鍵〉)。`_situation_rule_kill` 回的那一列因此帶著引擎實際用的模組;`_situation_rule_point` 寫治理帳的那一筆,`killing_test` 維持「平台:測試名」(`_choice_test_key`),那一列有 `module` 時多帶 `killing_module`,沒有就不帶。事前檢查用 `_situation_rule_test_entry` 算出的模組只拿來選要檢查的指令與印訊息,不寫進帳。」

### ④-5

- 修改前:「`_KillMerge` 裡以平台名為鍵的每一本字典(各組快篩的開關與原因 `plats`、斷路器的冷卻計數 `cool`、各組快篩後存活的壞法 `survived`,以及餵 run 那筆 `merge_unclean`、`merge_off`、`merge_why`、`merge_trips`、`merge_reopen`、`merge_init_off`、`merge_isolated` 的那幾本)|平台名|改組鍵」
- 修改後(拆成五列):「`_KillMerge.plats`(各組快篩的開關與沒開的原因)|平台名|改組鍵」「`_KillMerge.survived`(各組快篩判全部存活的壞法)|平台名|改組鍵」「`_KillMerge.streak`、`hang_streak`(斷路器的兩個連續計數)、`cool`(跳開後的冷卻計數)|平台名|改組鍵」「`_KillMerge.trips`、`reopen`(跳開與恢復次數)、`unclean`、`last_unclean`(沒跑乾淨的原因)、`init_off`(合併基準不帶事件腳本才通過的原因)、`isolated`(移出合併道的測試)|平台名|改組鍵」「`_KillMerge.kinds`、`whys`(這個壞法在這一組的快篩結果與沒跑乾淨的原因)|(平台名, 壞法的 `group`)|改成 (組鍵, 壞法的 `group`)」
- 新增三列(前掃點名):
  - 「`_choice_infect_tests` 的 `p["cov"].get(tk[0])`|用測試鍵的平台名查 `cov`|改成用那支測試的組鍵查(函式多一個選填參數「測試鍵 → 組鍵」,不給時照舊用平台名)」
  - 「`_ChoiceKillRun.audit_done` 的 `passing`(把 `cov` 的鍵當平台名,組出「經過的測試鍵」)|把 `cov` 的鍵直接當測試鍵的第一格|改成用 `_kill_gkey_split` 取平台名再組測試鍵」
  - 「`_choice_kill_body` 裡 `guard["pdata"]["platforms"].get(q) for q in … p["plats"]`(判要不要印 C# 跑法的逾時說明)|把 `plats` 的元素當平台名查平台資料|改成用 `_kill_gkey_split` 取平台名;模組組取模組平台資料(`_platform_module_entry`)」
- 搜尋後另外補的列(原表沒有):`_kill_merge_off` 等四支的 `plat` 參數;`_kill_merge_restore`、`_kill_merge_emit` 的結果列平台欄(不用改);`_choice_merge_init_write` 的訊息;`_KillPrep.run` 的 `_kill_err_all`(不用改);三個類別裡 `_kill_esc(c.plat)` 開頭的警告;`_InfectPrep` 的 `put`、`fail`、`_apply`、`_batches`、`_call`(不用改);`_ChoiceKillRun.recipes_of`、`_resolve`、`reach_done` 的 `passing`、`_infect_req`;`_choice_kill_guard` 與 `_choice_kill_precheck` 的逐平台迴圈;`_choice_test_blobs`(不用改);跟組無關的 23 處排序(不用改)。

### ④-6

- 修改前(例設定):「測試:`appOnly` 在 app、`moneyOnly` 在 core/money、`checkoutOnly` 在 feature/checkout/impl、`extraOnly` 在 lib/extra、`zeroIsRejected` 在 core/money 與 feature/checkout/impl 各一份。」
- 修改後:「測試(每個模組兩支不同名的,合併快篩才會啟動):`appOnly`、`appTwo` 在 app;`moneyOnly`、`moneyTwo` 在 core/money;`checkoutOnly`、`checkoutTwo` 在 feature/checkout/impl;`cartOnly`、`cartTwo` 在 feature/cart;`extraOnly` 在 lib/extra;`zeroIsRejected` 在 core/money 與 feature/checkout/impl 各一份。」(表多一列 `feature/cart`,任務是 `testDebugUnitTest`)
- 修改前:`| S2 | 例設定;讓 (`android`, `core/money`) 的合併快篩連續出錯到斷路器跳開 | (`android`, `feature/checkout/impl`) 的快篩開關仍是開;run 事件的 `module_groups` 裡只有 `core/money` 那一項帶斷路器的欄位 |`
- 修改後:`| S2 | 例設定;兩行,一行被 `checkoutOnly`、`checkoutTwo` 守,一行被 `cartOnly`、`cartTwo` 守;讓 (`android`, `feature/checkout/impl`) 的合併快篩連續沒跑乾淨到斷路器跳開 | (`android`, `feature/cart`) 的快篩開關仍是開;run 事件的 `module_groups` 裡只有 `feature/checkout/impl` 那一項帶 `merge_trips`;run 事件的 `merge_trips` 是空物件 |`
- 修改前:`| S4 | 例設定;一行被 `appOnly` 與 `moneyOnly` 守著,兩組都跑了合併快篩且通過 | 判定事件 `merge_kind` 是 {`android`: `pass`};`module_merge_kind` 是 [{`platform`: `android`, `module`: `core/money`, `kind`: `pass`}] |`
- 修改後:`| S4 | 例設定;一行被 `appOnly`、`appTwo`、`checkoutOnly`、`checkoutTwo` 四支守著,兩組都跑了合併快篩且通過 | 判定事件 `merge_kind` 是 {`android`: `pass`};`module_merge_kind` 是 [{`platform`: `android`, `module`: `feature/checkout/impl`, `kind`: `pass`}];沒有 `merge_why` 鍵 |`
- 新增一列:`| S2 | 例設定;一行只被 `cartOnly` 一支守著 | (`android`, `feature/cart`) 那一組的快篩沒有啟動(假腳本沒有收到一次帶兩個測試名的呼叫);判定事件 `module_merge_kind` 那一項的 `kind` 是 `none`;run 事件 `module_groups` 那一項的 `merge_off` 是 `合併道不足 2 支` |`
- 修改後(〈選擇點端〉新增一句):「合併快篩另有既有的門檻:同一組要有至少兩支不同名的守衛測試才啟動,只有一支時那一組記「合併道不足 2 支」、快篩種類記 `none`。」

### ④-7

- 修改前(S3):「`lumos choice-kill` 應 不跑、不寫帳、回結束碼 2、訊息以 `模組指令表:` 開頭並點名平台」
- 修改後:「`lumos choice-kill` 應 不跑、不寫帳、回結束碼 2、標準錯誤那一句在固定的 `擋下:` 之後接 `模組指令表:` 並點名平台」
- 修改前(S5):「平台的表有錯、或那支測試同名落在多個模組時 應 在叫引擎之前拒絕、回結束碼 2、計劃不動」
- 修改後:「平台的表有錯、或那支測試同名落在多個模組時 應 在叫引擎之前拒絕、回結束碼 2、計劃不動,標準錯誤那一句在固定的 `擋下:` 之後接 `模組指令表:`」
- 修改前(〈選擇點端〉表有錯):「訊息第一行:`模組指令表:平台 <平台> 的 module_cmds 有錯——<載入時那句錯誤>;選擇點沒跑,帳沒動`,第二行:`  改哪裡:.lumos/config.json 的 <_platform_cmd_key 回的平台那一鍵把 run_cmd 換成 module_cmds>`。」
- 修改後:「開跑前的檢查。三道的擋下訊息都經 `_situation_rule_say` 印到標準錯誤,所以實際印出來的每一句前面都有固定的 `擋下:`;下面寫的是 `擋下:` 之後的字」與「訊息一句:`模組指令表:平台 <平台> 的 module_cmds 有錯——<載入時那句錯誤>;選擇點沒跑,帳沒動(改 .lumos/config.json 的 <鍵>)`,`<鍵>` 是把 `_platform_cmd_key(設定, 平台)` 回的字串結尾的 `run_cmd` 換成 `module_cmds`。」
- 修改前(〈人裁〉):「兩條路的拒絕(都在叫引擎之前,結束碼 2,計劃不動、殺傷力不跑):」
- 修改後:「兩條路的拒絕(都在叫引擎之前,經 `_situation_rule_say` 印到標準錯誤、前面有固定的 `擋下:`,結束碼 2,計劃不動、殺傷力不跑;下面是 `擋下:` 之後的字):」
- 修改前(〈選擇點端〉同名):「開跑前印一行提醒:`⚠ 模組指令表:有 <N> 支守衛測試同名落在多個模組、這次不跑(…)`」
- 修改後:「往標準錯誤印一行(不經 `_situation_rule_say`,前面是 `⚠ `):`⚠ 模組指令表:有 <N> 支守衛測試同名落在多個模組、這次不跑(…)`」
- 修改前(預期值表 S3):「結束碼 2;輸出第一行以 `模組指令表:平台 android 的 module_cmds 有錯` 開頭、含 `選擇點沒跑,帳沒動`」
- 修改後:「結束碼 2;標準錯誤那一句以 `擋下:模組指令表:平台 android 的 module_cmds 有錯——` 開頭、含 `選擇點沒跑,帳沒動` 與 `platforms.android.module_cmds`」
- 修改前(預期值表 S3):「結束碼 2;訊息含 `platforms.android.module_cmds["core/money"]` 與 `模組 core/money`」
- 修改後:「結束碼 2;標準錯誤那一句是 `擋下:.lumos/config.json 的 platforms.android.module_cmds["core/money"] 要是含 {method} 的字串(只跑那一支測試);整套一起跑判不出是哪支守住這一行`」
- 修改前(預期值表 S5 兩列):「訊息以 `模組指令表:平台 android 的 module_cmds 有錯` 開頭、含 `殺傷力沒跑,計劃沒動`」「訊息以 `模組指令表:` 開頭、含兩個模組資料夾與 `殺傷力沒跑,計劃沒動`」
- 修改後:「標準錯誤那一句以 `擋下:模組指令表:平台 android 的 module_cmds 有錯——` 開頭、以 `殺傷力沒跑,計劃沒動` 結尾」「標準錯誤那一句以 `擋下:模組指令表:` 開頭、含 `core/money` 與 `feature/checkout/impl`、以 `殺傷力沒跑,計劃沒動` 結尾」
- 修改前(預期值表 S3 同名):「這一行判跑不出結果,原因以 `模組指令表:` 開頭並含兩個模組資料夾」
- 修改後:「這一行判跑不出結果,判定事件的 `reason` 以 `模組指令表:` 開頭並含 `core/money` 與 `feature/checkout/impl`」(〈選擇點端〉判定同步寫明:回的原因是那一列的 `detail`、摘錄給空字串)

### ④-8

- 修改前(〈選擇點端〉):「Android 任務檢查(`_situation_rule_android_cmd_problem`,人裁與選擇點共用):多一個選填參數 `module=None`。給了模組時檢查模組平台資料那條指令,訊息第一行的「預設平台的 run_cmd」改成「模組 <資料夾> 的測試指令」、「改哪裡」那一行用 `_platform_cmd_key` 帶模組的寫法、「正確格式」與其餘各行不變;沒給時逐字不變。」
- 修改後(逐點):
  - 「判「`<模組>:test` 形狀的任務是不是 Android 的 test 任務」時,讀的建置檔是「平台根加表的鍵」那個資料夾的(`_gradle_blocked_tasks` 多一個選填參數 `module_dir=None`,給了就用它、不用 Gradle 路徑各段去拼資料夾;不給時行為不變)。沒有模組前綴的 `test` 照舊看平台根。」
  - 「「模組候選」那一行不印(它是從被改壞的原始碼檔往上找建置檔推的,答的是「原始碼在哪個模組」,不是「測試在哪個模組」;模組組的模組已經確定),改印一行 `  模組:<資料夾>(module_cmds 的鍵就是模組資料夾;指令裡的 Gradle 模組路徑照這個模組實際的填)`。」
  - 「「正確格式」「有 product flavor 時」「工具不自動改設定」三行不變。」
- 修改前(預期值表):`| S3 | 例設定但 `core/money` 那條指令的任務寫成 Android 擋下的 `test` 任務形狀 | 擋下;訊息第一行含 `模組 core/money 的測試指令`、不含 `預設平台的 run_cmd`;「改哪裡」那一行含 `platforms.android.module_cmds["core/money"]` |`
- 修改後:`| S3 | 例設定但 `feature/cart` 那條指令寫成 `gradlew :cart:test --tests '*{method}'`,而且 `feature/cart` 的建置檔含 Android 外掛字樣(`com.android.library`);專案裡沒有 `cart` 這個資料夾;一行被 `cartOnly` 守著 | 擋下、結束碼 2;標準錯誤第一行以 `擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試` 開頭、整段不含 `預設平台的 run_cmd`、不含 `模組候選`;有一行含 `platforms.android.module_cmds["feature/cart"]`;有一行以 `  模組:feature/cart` 開頭 |`

### ④-9

- 修改前(〈選擇點端〉):「選擇點端自己算組鍵:`_ChoiceKillRun` 建構時建一份 `_ModuleCmdCache`,加一支方法 `_gkey(測試鍵)`,對每支守衛測試叫 `_kill_module_group(守衛資料裡的平台設定, 平台名, {"test": 測試名}, 快取)`,結果記住不重算。回兩格:(組鍵, None),或(None, 不跑的原因)。用的平台設定是選擇點挑守衛測試時載入的那一份(跟引擎載入的是同一個專案根)。」
- 修改後:「組鍵在開跑前算一次、放進守衛資料:新增 `_choice_gkeys(env, guard)`,`_choice_kill_body` 在 `_choice_kill_guard` 回來、確定有守衛測試之後叫它。」與「取設定:用引擎那一支取根函式與不印字的載入(`_kill_cfg_load(_repo_root_from_env(env))`),不用守衛資料裡那一份。原因:守衛資料的平台設定是從 `_vault_repo_root`(往上找 `.git`)那個根載入的,引擎是從 `_repo_root_from_env`(知識庫上面那層 `docs` 的上一層)載入的;標準佈局兩者是同一個資料夾,知識庫放在 repo 子資料夾的佈局兩者不同。組鍵一律照引擎那一份算,兩邊才一定同源。」
- 修改前(〈選擇點端〉核對):「兩邊用同一支函式讀同一個專案根,正常不會不一樣;這一道防的是跑到一半有人搬檔。」
- 修改後:「兩邊用同一支取根函式、同一支分組函式,正常不會不一樣;這一道只防跑到一半有人搬檔。」
- 修改前(〈實務隱患〉):「選擇點端與引擎各算一次分組:兩邊讀同一個專案根、用同一支函式,另有逐列核對保底;核對不過的列判跑不出結果。」
- 修改後:「選擇點端與引擎各算一次分組:選擇點端改用引擎那一支取根函式(`_repo_root_from_env`)載入設定來算,兩邊同一個根、同一支分組函式;另有逐列核對保底,核對不過的列判跑不出結果。知識庫放在 repo 子資料夾的佈局(守衛資料的根與引擎的根不同)在這批之前就存在:守衛測試的平台名在引擎那份設定裡找不到時,引擎照既有行為記「平台不在設定裡」的錯誤列,這批不改這個行為。」
- 新增一列(預期值表 S3):`| S3 | 知識庫放在 repo 的子資料夾 `sub/docs/` 底下、`sub/.lumos/config.json` 是例設定、repo 最上層沒有設定檔;對守衛測試 `moneyOnly` 叫 `_choice_gkeys` | `guard["gkeys"]` 裡 `moneyOnly` 的組鍵是 (`android`, `core/money`)(照 `sub` 那一份設定算的) |`

## 第一輪收貨(2026-12-16,七席)

席位:正確性、邊界、整合、資源併發、回滾、架構對齊、世界(全部 sonnet)。七份報告從各席逐字稿原樣存檔;`report-normalize` 七份都已是正規格式;`quote-check` 七份全數錨定;`refcheck` 七份 missing 0、out_of_range 0;`seat-check` 只有觀測提醒(報告沒寫出快照檔名、世界席沒引程式),不擋。圖譜鏡頭這一輪有附上(各席都答了 Systems/guard-kill 兩條合約,判不影響)。席位臨時目錄 `/tmp/lumos-seat-work/選擇點與人裁依模組換指令/` 收貨後已刪。

發現編號:zq=正確性 F1–F8、bj=邊界 F1–F4、zh=整合 F1–F6、zy=資源併發 F1–F5、hg=回滾 F1–F9、jg=架構對齊 F1–F2、sj=世界 F1–F3。共 37 條,席位宣告 blocking 11 條(zq1、bj1、bj2、zy1、zy2、hg1、hg4、hg6、jg1、jg2、sj1)。

### 編排者機械重現

| 編號 | 指令 | 輸出 | 結果 |
|---|---|---|---|
| bj1 | 取 `_GRADLE_UNIT_TASK_RE` 定義,對 `:core:money:test` 跑 `search` | 樣式是 `test(?:[A-Z][A-Za-z0-9]*UnitTest)?`;回 True | HIT 重現:純 `test` 任務算單元測試任務 |
| zq1 | `grep -n 'res\["module"\] = mk\|mk = self.marks\[-1\]' scripts/lumos` | 33994 蓋章、34107 flush 取標記 | HIT 重現:結果列的 module 在迴圈後才蓋 |
| jg2 bj2 | `grep -n 'def _dirty_non_bookkeeping\|^_BOOKKEEPING_FILES' scripts/lumos` | 27827、49124(含 `docs/.governance-log.jsonl`) | HIT 重現:既有簿記判法存在 |
| zq5 bj3 zh4 zy3 | `grep -n 'for (plat, gmod), plist in groups.items' scripts/lumos` | 33759,沒有 sorted | HIT 重現:組順序是插入序 |
| zq3 bj4 | `grep -n 'self.blob_of.get((plat, name))' scripts/lumos` | 34537 | HIT 重現:快取路徑用(平台名, 測試名)查指紋 |
| zq7 zy4 | `grep -n '^_CHOICE_MERGE_BREAKER\|^_CHOICE_MERGE_HANG_BREAKER' scripts/lumos` | 5 與 15 | HIT 重現 |
| zy1 | `grep -n '^_CHOICE_MAX_MUTANTS\|^_CHOICE_MAX_SECONDS\|def _isolated_worktree' scripts/lumos` | 30、1800.0、32862 | HIT 重現 |

其餘各條的佐證行號由 `refcheck` 核過存在;語意由折入時逐條開程式核對(折入者回報席位講錯的地方另記在下面〈折入核對〉)。沒有重現不到而不採的發現(refuted 0 條)。

### 分組(依根因)

1. 組鍵形狀(jg1、zq6、zq3、bj4):同一個鍵兩種型別,專案沒有先例,連帶造成混排、查指紋表用錯鍵。
2. 每組固定成本與跑不完(zy1、zy2、zy3、zy5、zq4、zq5、bj3、zh4、hg9):每組一棵全新工作樹、跨組的半份結果只在記憶體、順序的說法寫錯。
3. 舊帳怎麼判重跑(hg4、hg5、zq2):用 `aborted` 的測試名判,漏掉依覆蓋判的存活與被截斷的,新版寫的列又會每次重跑。
4. 重造既有輪子(jg2、bj2):未提交警告另寫比對。
5. 對程式現況的描述不準(zq1、bj1、zq7、zq8、zh1、zh2、zh3):回呼當下沒有模組欄、純 Kotlin 任務會快篩、斷路器輸入造不出來、載入函式不同源、平行時沒地方印、讀端是白名單。
6. 回退與上線(hg1、hg6、hg7、hg8、hg2、hg3):沒有觸發條件與驗證、沒規定一次合入、零差異測試的比對範圍。
7. 文件與依據(zh5、zh6、sj1、sj2、sj3):同步清單漏列、依據來源引錯。
8. 斷路器門檻(zy4)。

### 先查世界

- PRIOR-ART:(第 2 組,固定成本)查「Gradle multi-project incremental build fresh worktree cold build cost」。Gradle 官方效能與建置快取文件:同一份工作目錄的增量建置可略過沒變的任務;換到新路徑只能靠建置快取,而且絕對路徑這類輸入會影響命中。採用:同一個平台根的各組共用一棵隔離工作樹(做得到的前提由折入者讀程式確認)。來源 https://docs.gradle.org/current/userguide/performance.html 、https://docs.gradle.org/current/userguide/build_cache.html
- PRIOR-ART:(第 2 組,半途結果)查「mutation testing incremental mode resume interrupted run」。StrykerJS 增量模式被中斷時把已完成的部分結果寫進增量檔、下次沿用。這一輪不採(不加落盤機制):共用工作樹降低固定成本、`--only` 單行一定跑得完、總時限可調;留回頭條件(實跑出現同一行連兩次因時限沒到齊就改做落盤)。PIT 與 cargo-mutants 的續跑做法這次沒查到。來源 https://stryker-mutator.io/docs/stryker-js/incremental/ 、https://stryker-mutator.io/blog/announcing-incremental-mode/
- PRIOR-ART:(第 3 組,舊帳)帳加欄位的通行做法是寬容讀者(讀端忽略不認得的欄位)與用新欄位的有無分辨新舊版本寫的列。採用:以「有沒有 `modules` 欄」分辨,不再猜測試名。來源 https://martinfowler.com/bliki/TolerantReader.html
- PRIOR-ART:(第 7 組,依據)世界席開過各列網址:測試在別的子專案要明寫設定,出處是 gradle-pitest-plugin 的說明與 Stryker.NET 設定頁,不是原本引的 PIT 彙總頁。採用:改引。來源 https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md 、https://stryker-mutator.io/docs/stryker-net/configuration/
- PRIOR-ART:(第 1、4 組)不靠外部:專案自己的鄰居就是答案(前半引擎的兩格鍵、既有的簿記判法),照鄰居改。
- 世界席對整體方向的判定:對(一個模組一份設定、一次執行、結果再合併,與 cargo-mutants、gradle-pitest-plugin 同形狀)。

### 處置

- 折入 34 條:zq1–zq8、bj1–bj4、zh1–zh6、zy1、zy2、zy3、zy5、hg1、hg4–hg9、jg1、jg2、sj1–sj3。
- 附理由放行 3 條(都是 minor):
  - zy4:斷路器門檻對小組到不了。失敗成本有總時限兜底、不會判錯;門檻要改得有實跑數據,留回頭條件綁實驗專案實跑。
  - hg2:整包退會連問題單修補一起退。專案規矩一個功能一個提交,不拆;回退節寫撿回來的步驟與退完後的行為。
  - hg3:殺掉的行上記錯的模組欄改不掉。這欄只供人看、沒有任何閘讀它;補救是記問題單、那一行內容變了自然重判,不開作廢路徑。

### 折入核對(折入者逐條開程式後回報)

- 世界席 F2 把同一個論壇網址同時說成兩串;那頁唯一的解法是 `setFailOnNoMatchingTests(false)`,「指名子專案任務仍會失敗」那半句頁面沒講,沒寫進計劃。
- 資源併發席 F1 說每組一個壞法所以合併快篩不啟動;門檻其實是同組兩支不同名的測試。不影響它的結論。
- 架構對齊席 F2 說簿記清單只有檔案;另有 `_BOOKKEEPING_DIRS` 會扣整個資料夾,改用既有函式後留痕資料夾也不提醒,已寫成代價。
- 架構對齊席逐項檢查認為用 `_kill_cfg_load` 載入沒問題,與整合席 F1 相反;讀程式後整合席對(它遇壞 JSON 回錯誤,引擎那支只提醒)。
- 舊帳規則比編排者定的多一步:改成「帳上的 `modules` 跟這一行現在的模組清單相同才帶」,多涵蓋表後來才加、測試搬模組兩種情形;編排者採用。
- 共用工作樹收窄成「同一次引擎呼叫、同一個平台、同一個起點提交」;共用後的成本數字是下界(換模組第一次編譯當成 0,沒有量過),綁實驗專案實跑量一次。
