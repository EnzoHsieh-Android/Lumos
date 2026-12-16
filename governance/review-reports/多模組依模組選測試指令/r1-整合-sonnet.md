severity: major

## 附加段判讀(固定席)

- gradle模組認法:不影響。`_gradle_module_of` 與 `_gradle_module_candidate` 已把「哪些資料夾有建置檔」和「歸屬判斷」拆開(`scripts/lumos:91441`、`91474`),抽 `_gradle_build_dirs_fs` 只是搬動既有那段,行為不變。
- lumos-cli-lifecycle(re-inject 的 sentinel INVARIANT):不影響。spec 沒碰 CLAUDE.md 注入。
- bound-tests-gate(INVARIANT:沒 run_cmd 不擋、帳照寫):核心不破。沒表、沒指令的平台走原路徑。「沒 run_cmd」的涵義在有表時變成「這個模組沒列、平台也沒預設」,筆記要同步,見 F7。
- guard-kill(rc 優先序、`--json` 純度):不影響。同名多模組記 error 列,依 rc 優先序落在 rc2。`module` 欄多一個鍵,`--json` 仍是單行 JSON。F2 的早退 rc2 路徑本來就在合約的範圍外。

## 風險類(實務隱患鏡頭)

- 金流:無。只換跑哪條測試指令。
- 對外送出:無。`module_cmds` 的值跟 `run_cmd` 同一信任邊界,是使用者自寫、本機執行的 shell 字串。
- 不可逆:殺傷力帳本多一欄 `module`,只增不改。回退節已涵蓋,但 F3 提到的欄位洩漏若發生,衍生平台名會寫進帳本,見 F3。
- 假綠入口:有,見 F1、F4。
- 並行:`bound_tests.parallel` 下多項指令各自成一個 job,spec 已寫「一支測試一格、取最差」。我沒找到洞。
- 成本:見 F6。
- 序列化(任務(2)):查無問題。`load_platforms` 的回傳沒有被整份 `json.dumps`、`repr`、`pickle`、寫快取或跨程序傳遞。要走訪全部平台的地方都只讀 `["platforms"]`。`dict(pdata, default_platform=plat)`(`scripts/lumos:90857`)是淺拷貝,多一個 `derived` 鍵無害。`scripts/test_lumos.py:8197` 的鍵集合斷言只針對 `platforms`,不是最上層。
- 推送前掛鉤:`scripts/hooks/pre-push` 沒有自己讀 `run_cmd`。
- doctor:不讀 `run_cmd`。

## F1 人裁的事前檢查讀平台指令,實際殺傷力卻換成模組指令

severity: major
blocking: 是 — 同一件事「這條指令能不能跑」,事前檢查與實際執行用不同的指令判定,而且表格式的設定會被誤擋。

- spec 段落:〈範圍 5〉適用範圍,以及〈設定鍵的印法〉最後一條。
- 引句:「適用範圍:筆記登記的配方(一般殺傷力驗證)與人裁借它跑的那一筆。」
- 引句:「選擇點與人裁路徑裡的四處留給後半計劃一起換。」
- 問題:spec 讓人裁那一筆在 `cmd_guard_kill` 裡依模組重新分組,所以實際會用模組指令。但人裁進 `cmd_guard_kill` 之前,`_situation_rule_platform_for` 先用平台自己的 `run_cmd` 做三道檢查,spec 全沒提:
  1. 沒有 `run_cmd` 就拒絕。
  2. 指令含 `YOUR_MODULE` 就拒絕。
  3. 用 `_situation_rule_android_cmd_problem` 的 `_gradle_blocked_tasks` 擋 Android 的 `test` 任務。
- 可重現情境:
  - A:平台沒寫 `run_cmd`、只寫表(S3 明確支援這種設定)。人裁一個綁 `moneyOnly` 的規格,事前檢查直接回「專案沒有宣告測試平台(run_cmd),殺傷力驗證跑不起來」。合約測試閘卻會照跑。
  - B:平台 `run_cmd` 還留著 `lumos init` 骨架的 `YOUR_MODULE`、所有模組都已列在表裡。事前檢查擋下,實際上根本不會用到那條指令。
  - C:表裡的某條模組指令是 `:lib:test`(Android 函式庫的頂層 test 任務)。檢查沒看到它,殺傷力才在基準階段 abort。
- 佐證:
  - file: `scripts/lumos:90828-90860` `_situation_rule_platform_for` 讀 `pentry["run_cmd"]`。
  - file: `scripts/lumos:91493-91512` `_situation_rule_android_cmd_problem` 讀 `pentry.get("run_cmd")`。
  - file: `scripts/lumos:91020` 人裁呼叫 `cmd_guard_kill(..., choice_run=True)`,沒帶選擇點來源標記,所以會被重新分組。
- 修法方向:
  1. 人裁事前檢查改成對測試實際會用的每條指令判一次,對 `_module_cmd_targets` 的結果逐項做三道檢查。
  2. 或把人裁整個排除在重新分組之外,留給後半。
- 兩個方向都要在 spec 寫明,並補一列預期值。

## F2 只寫表、不寫 `run_cmd` 時,殺傷力驗證遇到沒列的模組會整次中止

severity: major
blocking: 是 — 照字面實作,S3 所支援的設定會讓一般殺傷力驗證整批丟掉結果。

- spec 段落:〈範圍 5〉分組鍵。
- 引句:「改成先取那個平台,再對配方綁的測試叫共用查法:」
- 問題:S3 支援「平台沒寫 `run_cmd`、只有表」。`cmd_guard_kill` 的分組迴圈對原平台那一組有硬性前置:`run_cmd` 為空就印「擋下」並 `return 2`。這個 return 在 `for plat, plist in groups.items()` 迴圈裡面。
- 可重現情境:同一批配方一條綁 `moneyOnly`(在表裡),一條綁 `appOnly`(app 沒列在表裡)。`appOnly` 會落在原平台那組,原平台沒有指令,整個函式 rc 2 返回。已跑完的衍生平台那組結果與帳本列全部丟掉。
- spec 對這種情形沒有任何規定。S5 只列了「同名多模組」的錯誤列,沒有「沒列又沒預設」。合約測試閘對應的處理是逐支記沒指令、繼續跑別的,殺傷力驗證應比照,改成對那組的配方各記一列 error。
- 佐證:file: `scripts/lumos:31727-31731`(`if not run_cmd: ... return 2`)。

## F3 結果列的平台欄在十幾處寫死 `plat`,spec 卻說不用逐處改

severity: minor
blocking: 否 — 條款 S5 的預期值會抓到,但字面描述會把實作者導向漏改。

- spec 段落:〈範圍 5〉查平台資料那一條。
- 引句:「查平台資料改叫 `_plat_entry`,所以衍生平台的組拿到的是換過指令的那份資料」
- 引句:「不用逐處改。兩處要另外處理:」
- 問題:分組鍵改成衍生平台名之後,迴圈變數 `plat` 就是 `android@core/money`。函式裡寫結果列的地方都是 `{**r, "platform": plat, ...}`,共約 14 處(error、abort、drifted、`_kill_err_all`、skipped 列都有)。`hk.between(r, plat)` 與 `mctx.plat` 也用它。
- 照「不用逐處改」實作,衍生平台名會寫進結果列、帳本與 `--json`。表態背書比的是「平台名相等加測試名相等」,背書就找不到這些列,與〈範圍 5〉「平台欄一律是原平台名」互相打架。
- 佐證:file: `scripts/lumos:31735-31900` 一帶(`"platform": plat` 與 `_kill_err_all(results, plist, plat, …)`)。
- 修法方向:spec 應寫成「迴圈內另取 `base_plat`,所有輸出處改用它」,或在結果列的單一出口統一換成原平台名。

## F4 前後半之間的空窗期:合約測試閘吃模組指令,選擇點仍吃平台指令,兩道判定互相矛盾

severity: major
blocking: 是 — spec 刻意造成這個矛盾,卻沒有任何緩解,錯誤訊息還會把使用者指去改錯的鍵。

- spec 段落:〈不做〉第 4 條,以及 S5 的選擇點那一列。
- 引句:「這份做完之後,選擇點在有表的專案上的行為跟現在一樣(只用平台的 `run_cmd`)」
- 具體情境:專案有表,平台 `run_cmd` 指 `:app:testDemoDebugUnitTest`,表列 `core/money`。
  1. 推送前合約測試閘對 `moneyOnly` 用 money 指令,綠。
  2. 同一次推送的選擇點,對 `core/money` 裡的行用平台指令(app)跑 `moneyOnly`,Gradle 回 `No tests found`。基準非綠,判成 `基準不綠沒跑`(`no_result`)。這一行沒被守住。
  3. 選擇點與 `_choice_guard` 的訊息會講「`platforms.<平台>.run_cmd` 要含 `{method}`」。使用者照訊息去改 `run_cmd`,就會把原本對的平台指令改壞,回頭影響合約測試閘裡沒列在表的模組。
- 這個矛盾在修好前是「全部紅」,修好後變成「閘綠、選擇點沒觀測」。舊的症狀至少一致。現在使用者看到綠,卻不知道選擇點為何不動。
- 佐證:
  - file: `scripts/lumos:93699`:基準非綠回 `no_result`、原因 `_CHOICE_BASE_RED`。
  - file: `scripts/lumos:94013-94018`:`_choice_guard` 以平台 `run_cmd` 判斷,並印出指向 `run_cmd` 的設定鍵。
  - file: `scripts/lumos:31805-31816`:基準非綠記 `abort`。
- ⚠ 交編排者:這個「沒觀測」在推送前判定裡是擋還是只提醒,我沒追完 `choice-kill` 的放行路徑。不論結果,矛盾本身成立。
- 最低限度的緩解:選擇點在平台有表時,基準不綠的訊息要多講「這個專案有 `module_cmds`,選擇點尚未支援,請勿改 `run_cmd`」。或者在 spec 明寫此訊息屬於前半的範圍。

## F5 單平台寫法的 `test.module_cmds` 在多平台設定裡會被靜默忽略

severity: minor
blocking: 否 — 失敗方向是「回到舊的全紅」,不是假綠。

- spec 段落:〈範圍 1〉。
- 引句:「多平台寫在 `platforms.<平台>.module_cmds`,單平台寫法寫在 `test.module_cmds`」
- 問題:設定一旦有 `platforms`,最上層 `test.*` 整段都不生效。這已經咬過人:`Issues/多平台設定下測試指令被默默略過` 是 pos-ios 實際踩到的。那次補的告警 `_config_has_top_run_cmd`(`scripts/lumos:87975`)只檢查 `test.run_cmd`。使用者把 `module_cmds` 寫在 `test` 底下又宣告了 `platforms`,不會有任何提醒,而且模組仍然找不到測試。
- 佐證:file: `scripts/lumos:87975-87981`、`scripts/lumos:31686-31690`。

## F6 成本聲明與實作切法對不上:每個入口各建一份索引

severity: minor
blocking: 否 — 只是效能與文字精度。

- spec 段落:〈實務隱患〉成本。
- 引句:「合約測試閘與殺傷力驗證各多走一遍平台根的測試檔」
- 問題:spec 寫「一次執行一個平台只建一次」。但 `_module_cmd_targets` 的 `cache` 是呼叫端各自建的。推送前一次合約測試閘至少經過 `_bound_tests_split_by_filterable`(低風險路徑)、`_run_bound_tests`、過濾探針三個互不共用 cache 的呼叫端。每個都要重走一遍 `_walk_test_files` 讀所有測試檔(`_platform_name_files`)。大型多模組專案在推送前這會累加三次全測試樹讀取。
- 建議在 spec 寫明由 `_bound_tests_check` 建一份 cache 傳下去,或明寫接受這個重複。
- 佐證:file: `scripts/lumos:34399-34411`(`_platform_name_files` 全樹走訪)。

## F7 筆記與說明同步:範圍 7 的清單漏了會變錯的句子

severity: minor
blocking: 否 — 屬筆記精度。

- spec 段落:〈範圍 7〉。
- 引句:「`README.md` 與 lumos-project-notes skill 講測試指令設定的段落補模組指令表的寫法。」
- 會變成錯的句子:
  - `README.md:361` 與 `README.en.md:361`:「每個平台只能設一條測試指令,別的模組的測試跑不起來」(英文版同句)。做完前半後這句只對選擇點成立。spec 只提 `README.md`,漏了 `README.en.md`。README 裡也沒有「講測試指令設定的段落」。唯一提到測試指令的是這個已知問題條目,它要改寫而不是補寫法。
  - `Systems/bound-tests-gate.md:125`:「去重鍵=完整指令」「用 `.lumos/config.json` 的 run_cmd 真跑」。
  - `Systems/bound-tests-gate.md:45`:沒指令的處理與 `_no_run_cmd_reason` 的描述。
  - `Systems/guard-kill.md:24`:「run_cmd 由 config 宣告」。
  - `Systems/test-profile-multiplatform.md` 與 `Systems/gradle模組認法.md` 目前完全沒提 `run_cmd`/模組選指令。gradle模組認法的結尾已預告「之後依模組選測試任務也用這一支」,要改成現況。
  - `skills/lumos-project-notes/reference.md:530`、`:623`(`run_cmd` 的宣告位置)。
- 沒列到但也在講 `run_cmd` 怎麼設的:
  - `Systems/規格閘.md`(有講 `run_cmd` 與 `compile_check`)。
  - `Issues/人裁run_cmd事前檢查漏擋與測試綁定的邊角.md`:它的 REVISIT 是 2026-12-15(今天),且與 F1 同一段程式。
  - `Issues/多平台設定下測試指令被默默略過.md`(與 F5 相關)。
  - `Projects/Android多模組支援總路線_計劃.md` 第一批那一段(見 F8)。
- 佐證:`grep -rn '每個平台只能設一條測試指令' README.md README.en.md` 兩處;其餘見上列檔案行號。

## F8 與相鄰計劃對不上:總路線對第一批的要求,這份拆半後沒有接起來

severity: minor
blocking: 否 — 規劃與文件層級,但會讓下個接手的人以為前半已盡責。

- spec 段落:〈不做〉最後一條。
- 引句:「不替殺傷力驗證開本機建置快取、不設組數上限」
- 問題:`Android多模組支援總路線_計劃` 的〈成本〉寫「第一批計劃仍要寫明每次最多開幾棵、超過怎麼辦;開快取時測試任務在原始碼沒變的情況下不會真的執行,這條也要在第一批計劃裡處理」。這份計劃明確選了相反的決定(不設上限、不處理快取)。這個決定可以成立,但它沒有回頭改總路線,也沒有說明為什麼不履行那條承諾。
- 總路線第一批還寫:「結果資料夾與覆蓋資料檔的位置改從表的鍵…算,根因三的前兩處一起消掉」。這份只做合約測試閘與一般殺傷力驗證,這一項沒有被分到前半或後半。
- `Issues/多模組專案只能設一條測試指令` 的〈什麼條件算修好〉第三條要求「選擇點與合約測試都跑得到、各自判對」,S8 只更新現況句,沒有說這一條還差哪一半。
- 佐證:file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:91`、`:135`。file: `docs/lumos-toolchain-knowledge/Issues/多模組專案只能設一條測試指令.md` 的〈什麼條件算修好〉。

## 查證後沒有問題的項目

- 掃讀 `run_cmd` 與 `load_platforms(` 的全部呼叫點。除了已在 spec 範圍內的合約測試閘、規格閘、修正關卡、延後判斷、殺傷力驗證與人裁(見 F1),其餘都是選擇點流程,明確留給後半。
- C# 專路徑:`_bound_cs_hints`(`scripts/lumos:88208`)讀原平台的 `run_cmd`,用於 `TreatNoTestsAsError` 提醒。表只認 Gradle 建置檔的模組,C# 平台不會產生衍生平台,所以不會出現不一致。
- `_cs_trx_run` 與判定表以 `profile_name` 查表,衍生平台是原平台的複本,`profile_name` 不變。
- 紅燈版 `_redbase_find_one`(`scripts/lumos:16485`)只用測試名索引,不讀 `run_cmd`。
- 合約測試閘新增的 `ValueError` 路徑與既有 `coverage` 檢查走同一條線,spec 已指明。

最嚴重等級:major,blocking 共 3 條(F1、F2、F4)。
