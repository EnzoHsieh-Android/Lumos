---
type: project
status: doing
created: 2026-12-15
updated: 2026-12-15
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/test-profile-multiplatform
  - Systems/bound-tests-gate
  - Systems/guard-kill
  - Systems/gradle模組認法
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Issues/多模組專案只能設一條測試指令]]"
  - "[[Verification/Android多模組實驗專案實跑基線]]"
---
# 多模組依模組選測試指令_計劃

白話:Android 專案拆成多個模組時,每個模組跑測試的 Gradle 任務都不一樣,但工具的設定一個平台只能寫一條跑測試的指令,所以別模組的測試一律「找不到」。這份計劃讓設定可以多寫一張「哪個模組資料夾用哪條指令」的表,工具自己從測試名找到測試檔、認出它在哪個模組、換成那個模組的指令。這是 [[Projects/Android多模組支援總路線_計劃]] 第一批的前半:合約測試閘與一般的殺傷力驗證;選擇點流程是後半,另開一份計劃。

## 名詞

- **平台**:專案設定(`.lumos/config.json`)裡 `platforms` 底下的一項,記這種語言的測試怎麼認、專案根在哪(平台根)、怎麼跑(`run_cmd`,跑測試的指令範本,裡面的 `{method}` 會換成測試名)。只有一種語言的專案可以不寫 `platforms`,改寫最上層的 `test` 物件,下面叫單平台寫法。
- **模組**:平台根底下、自己有 Gradle 建置檔的資料夾;一支檔的模組是從它往上找最近一層有建置檔的資料夾,平台根本身不算([[Systems/gradle模組認法]])。
- **模組指令表**:這份計劃新增的選填設定鍵 `module_cmds`,物件,鍵是模組資料夾(相對平台根),值是那個模組的指令範本。
- **衍生平台**:工具內部替模組指令表的每一列造的一份平台資料,名字是「平台名@模組資料夾」(例 `android@core/money`),內容是原平台的複本、只換指令與跟指令連動的旗標。使用者不能在設定或筆記裡寫這個名字。
- **合約測試閘**:推送前把這次改動碰到的筆記裡綁定的測試(`[test:名字]`)逐支真的跑一次的那道(`_run_bound_tests` 與它外面的 `_bound_tests_check`)。
- **一般殺傷力驗證**:`lumos guard kill`,照筆記裡登記的配方把正式碼改壞一處、跑綁定的測試、看測試會不會紅(`cmd_guard_kill`)。「一般」是相對於選擇點流程借同一支函式跑的臨時配方。
- **過濾探針**:合約測試閘對「看輸出看不出有沒有真的跑到測試」的語言(Kotlin、Java)多做的一步:拿一個不存在的測試名去跑同一條指令,指令要失敗才算它分得出「沒有這支測試」(`_bound_tests_filter_probe`)。

- **判定值**:合約測試閘對每支綁定測試給的結果,四種:綠(跑過且通過)、紅(失敗、逾時,或綁的測試不存在)、證不出(指令回成功但看不出有跑到那支測試)、沒指令(那個平台沒設怎麼跑)。「懸空」是綁的測試名在程式碼裡找不到。
- **撞名檢查**:用測試標題當篩選條件的語言(不含 Kotlin、Java),別的測試標題含這個名字會一起被選中,開跑前先靜態查、撞到就判證不出(`_name_collision_reason`)。
- **配方、壞法、基準**:配方是筆記裡登記的一筆「把哪支檔的哪段字換成什麼、該由哪支測試抓到」;換上去的錯誤寫法叫壞法;量基準是改壞之前先跑一次那支測試,要綠才往下做。
- **殺傷力帳本、表態、背書**:殺傷力帳本是殺傷力驗證每跑一條配方就追加一列的紀錄檔(`.kill-log.jsonl`);表態是推送前作者對檢核題的回答;某些題答「已滿足」時,工具到殺傷力帳本找「這支測試真的殺掉過壞法」的列當佐證,叫背書。
- **合批編譯檢查**:選擇點流程在跑測試之前,先把一批壞法各自編譯一次、編不過的先剔掉的步驟;平台資料裡的 `compile_check` 是它的開關。
- **選擇點流程**:推送前對這次改到的每一行正式碼自動挑一個壞法、跑綁定測試看守不守得住的那一圈(`lumos choice-kill` 與推送前的判定);它借 `cmd_guard_kill` 跑臨時配方。「人裁」是其中由人決定補一條規格並當場驗一次殺傷力的指令(`lumos situation-rule`),同樣借 `cmd_guard_kill`。
- **規格閘、相依回歸、修正關卡、低風險推送的延後判斷**:都是「跑綁定測試」的其他入口,最後都叫 `_run_bound_tests`。規格閘是計劃寫完時跑條款綁的測試看紅綠;相依回歸是規格閘順便跑相鄰計劃的測試;修正關卡是代碼審每輪修完後確認紀錄裡的測試是綠的;低風險推送的延後判斷是推送時把「指令鎖不到單支、只能整套跑」的測試留給 CI。
- **治理帳**:工具每道閘執行後追加一列的總紀錄檔(`docs/.governance-log.jsonl`)。
- **守衛測試**:被筆記的合約行綁定、負責守住那條合約的測試。

## 為什麼

- 2026-12-11 在三模組專案實測:指令指向 app 時,金額模組與結帳模組的測試全部找不到;改指另一個模組後,33 支守衛測試有 28 支量基準就不綠([[Issues/多模組專案只能設一條測試指令]])。
- 2026-12-15 在五種長相的實驗專案重現並記下原文([[Verification/Android多模組實驗專案實跑基線]]):拿別模組的測試名去跑,Gradle 回 `No tests found for given includes`;從根目錄廣播也失敗,而且失敗有兩種長相;只有每個模組用自己的任務才全過。
- 繞法(每個模組設成一個平台)程式上走得通,但每一個 `[test:]` 都要人手寫是哪個模組,寫錯時工具照樣判「測試存在」然後用錯指令跑;模組數十個的專案不可行。
- 同名測試在兩個模組各有一支時(實驗專案就有一組),現況只跑到平台指令指的那個模組的那一支,另一支安靜沒跑,沒有任何提醒。

PRIOR-ART:Gradle 官方的做法就是帶模組路徑指名任務(`:模組:任務 --tests`,https://docs.gradle.org/current/userguide/multi_project_builds_intermediate.html);從根目錄廣播篩選會讓沒有那支測試的模組失敗,官方論壇的解法同樣是逐模組指名(https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835)。變異測試工具對多模組的處理:cargo-mutants 預設只跑被改檔所在套件的測試(https://mutants.rs/workspaces.html),PIT 的 Gradle 外掛是每個模組各自設定、跨模組要明寫(https://gradle-pitest-plugin.solidsoft.info/)——都是「一個模組一份設定」。借用這個形狀;不借「從模組推任務名」:任務名因模組種類、產品風味、外掛而異,工具先前已否決過猜任務名([[Systems/lumos-cli-lifecycle]] 摘要裡的一行 WHY,不選「工具推模組與任務名」;它是線索不是決策紀錄,這裡是因為實驗專案實測到四個模組三種任務名才採同一個結論)。

RETIRE-IF:模組指令表在所有消費專案連續兩季沒有人寫(治理帳裡合約測試閘與殺傷力驗證的執行紀錄沒有一筆帶模組資料夾),或 Gradle 提供「一條指令依測試名自動找模組、找不到的模組不算失敗」的官方開關時,這張表與衍生平台可以拿掉,回到一平台一指令。

## 範圍

1. 設定:平台多一個選填鍵 `module_cmds`(多平台寫在 `platforms.<平台>.module_cmds`,單平台寫法寫在 `test.module_cmds`)。`load_platforms` 讀它、檢查格式、把每個平台的表(鍵已正規化)放進那個平台的資料,並另外回一張衍生平台表(新的最上層鍵 `derived`,不放進 `platforms`)。
2. 共用查法:一支函式回答「這支測試該用哪幾條指令」——測試名 → 測試檔 → 模組 → 查表;查不到表的照舊用平台的 `run_cmd`。另把「在檔案系統上查哪些資料夾有建置檔」從 `_gradle_module_candidate` 抽成獨立函式供它用。
3. 跑綁定測試的共用函式:`_run_bound_tests` 每支測試改用共用查法的指令(經它跑的入口——合約測試閘、規格閘、相依回歸、修正關卡——一起生效);同名測試落在多個模組時每條指令都跑、合成一個判定。函式簽名不動。
4. 合約測試閘外面四處「先看平台指令再決定」的判斷跟著改用共用查法:過濾探針(`_bound_tests_check`)、規格閘開跑前(`_spec_gate_runnable`)、修正關卡(`cmd_loop_fix_check`)、低風險推送的延後判斷(`_bound_tests_split_by_filterable`)。
5. 一般殺傷力驗證:`cmd_guard_kill` 分組時,配方綁的測試落在有自己指令的模組就分到那個衍生平台的組;查平台資料時認得衍生平台;寫進殺傷力帳本(`.kill-log.jsonl`)的平台欄一律寫原平台名。
6. 印給人看的設定鍵:一支共用函式把平台名(含衍生平台)換成「要去改設定檔的哪個鍵」,取代散在各處自己拼的字串。
7. 筆記與說明:[[Issues/多模組專案只能設一條測試指令]] 更新現況;[[Systems/test-profile-multiplatform]]、[[Systems/bound-tests-gate]]、[[Systems/guard-kill]]、[[Systems/gradle模組認法]] 各補摘要行;`README.md` 與 lumos-project-notes skill 講測試指令設定的段落補模組指令表的寫法。
8. 實跑:在實驗專案寫好模組指令表,跑合約測試閘與一般殺傷力驗證,結果寫成驗證紀錄。

## 做法

### 設定與載入(範圍 1)

- 寫法例(多平台):

```json
{"platforms": {"android": {"profile": "kotlin-junit", "root": ".",
  "run_cmd": "./gradlew :app:testDemoDebugUnitTest --tests '*{method}'",
  "module_cmds": {
    "core/money": "./gradlew :core:money:test --tests '*{method}'",
    "payments/legacy-pay-impl": "./gradlew :legacy-pay:testDebugUnitTest --tests '*{method}'"}}}}
```

- 鍵是資料夾、不是 Gradle 模組路徑:模組路徑可以另外指定資料夾(實驗專案的 `:legacy-pay` 在 payments/legacy-pay-impl),而工具認模組靠的是資料夾。
- 格式檢查(不合就丟 `ValueError`,跟 `coverage` 寫錯同一條路,各入口照「設定錯誤」處理):
  - `module_cmds` 要是物件;沒寫或是空物件都算沒有表。
  - 每個鍵過既有的相對路徑規則(`_e2e_relpath_err`:非空、相對、不含 `..`、不是平台根本身、寫法正規、不含萬用字元與看不見的字元),再用 `_e2e_norm` 正規化(去掉頭尾空白、結尾斜線與開頭的 `./`);正規化後兩個鍵相同就報錯。這支檢查原本的說明寫「相對專案根」,這裡拿來檢查相對平台根的路徑,規則相同;它另有 64 層的上限,照樣適用。
  - 鍵含冒號就報錯,訊息講「這裡要寫資料夾,例 core/money,不是 Gradle 模組路徑」:冒號不是路徑規則擋的字元,不擋的話 `:core:money` 會被當成一個永遠對不到的資料夾名。
  - 每個值要是非空字串。值裡沒有 `{method}` 不報錯(平台的 `run_cmd` 本來就允許不帶,代表整套跑),各道閘對「鎖不到單支」的既有處理照舊套在這條指令上。
- 平台根本身不能當鍵:平台根的建置檔不算模組,不屬於任何模組的測試本來就用 `run_cmd`。
- 回傳:每個平台的資料多一格 `module_cmds`(正規化後的表,沒有就是空物件)。最上層多一格 `derived`:衍生平台名 → 資料。衍生平台的資料 = 原平台資料的複本,改三格、加兩格:
  - `run_cmd` 換成表裡那條。
  - `compile_check`(合批編譯檢查的開關)用這條指令重算(`_platform_compile_flag`,帶原平台的設定物件與原平台的位置字串,使用者有明寫就照明寫;位置字串沿用原平台的,因為「明寫了但這種語言不支援」的提醒是用它記的,要指回使用者真的寫的那個鍵):預設值是從指令推的,沿用原平台的值會在「原平台是純 Kotlin 任務、模組是 Android 任務」時把檢查安靜關掉。
  - `module_cmds` 清成空物件(衍生平台不再往下衍生)。
  - 加 `base`(原平台名)、`module`(模組資料夾)。
- 衍生平台不放進 `platforms` 的理由:`platforms` 在十三處被原樣當成「筆記裡 `[test:平台:名字]` 可以寫的前綴表」,放進去衍生名就變成使用者可寫的前綴;另有一處靠「平台數等於一」做判斷(`cmd_guard_scaffold`)、三處走訪全部平台、一處查「名字在不在 `platforms`」,放進去都會把衍生平台當成使用者宣告的平台。
- 一支小函式 `_plat_entry(pdata, 名字)`:先查 `platforms`、再查 `derived`、都沒有回 None。要認衍生平台的地方都叫它。

### 共用查法(範圍 2)

- `_gradle_build_dirs_fs(root, rels)`:在檔案系統上,rels 這幾支檔的上層資料夾哪些有建置檔 → 資料夾集合。從 `_gradle_module_candidate` 內嵌的那一段抽出,`_gradle_module_candidate` 改叫它,行為不變。
- `_module_cmd_targets(pdata, plat, method, cache)` → 清單,每項四格 `(衍生平台名或原平台名, 指令, 認出的模組資料夾或 None, 這個模組在不在表裡)`:
  1. 平台沒有表:回一項 `(plat, 平台的 run_cmd, None, False)`。這條路不讀任何檔,跟現況的成本一樣。
  2. 有表:用 cache(一個平台只建一次)取「測試名 → 測試檔」索引(`_platform_name_files`);查的名字先過 `_test_ref_method`(綁定寫成 `類別.方法` 時取方法那一段;用跟合約測試閘判測試存不存在時相同的呼叫法)。
  3. 名字不在索引裡:回一項 `(plat, run_cmd, None, False)`(存在與否由既有的判定管,這裡不重判)。
  4. 每支測試檔取相對平台根的路徑,用 `_gradle_build_dirs_fs` 與 `_gradle_module_of` 認模組。
  5. 模組在表裡:那一項是 `(平台@模組, 表裡的指令, 模組, True)`;模組不在表裡:`(plat, run_cmd, 模組, False)`;檔不屬於任何模組:`(plat, run_cmd, None, False)`。
  6. 依指令去重(同一條指令只留一項,留排序在前的那一項),排序:原平台的項在前、衍生平台的項在後,各自依模組資料夾字母序(沒有模組的排最前)。
- 先認出真正的模組再查表,不拿表的鍵當「有建置檔的資料夾」:巢狀模組(core/money/internal 自己有建置檔但沒列)要落到平台的 `run_cmd`,不能被往上歸到 core/money 用錯指令。
- 認模組讀的是那個平台資料裡的平台根所在的檔案系統:呼叫端給哪個專案根載入設定,就讀哪一棵樹(合約測試閘是工作目錄;修正關卡是它自己展開的那棵提交樹)。殺傷力驗證在分組時用工作目錄的平台根認模組、之後在 HEAD 的隔離樹跑;兩邊不一致的情形見〈實務隱患〉。

### 合約測試閘(範圍 3)

- `_run_bound_tests` 排計劃的迴圈裡,原本「取平台的 `run_cmd`」那一行改成取 `_module_cmd_targets` 的清單,每一項各自走原本的流程(判有沒有指令、判整套或單支、撞名檢查、展開、依「平台根加展開後的指令」去重成工作)。
- 一支測試對到多項(同名測試在多個模組):每項都跑,合成一個判定,取最差的:紅 > 證不出 > 沒指令 > 綠。說明文字列出每個模組各自的結果;耗時相加。結果元組的形狀、平台欄(原平台名)都不變。
- 一支測試只對到一項而且那一項來自表:說明文字多一句「模組 <資料夾>」。
- 「全部都沒指令」的整體判斷照舊,但原因句改用範圍 6 的共用函式,平台只寫了表、沒寫 `run_cmd` 而測試落在沒列的模組時,要講「這個模組沒列在表裡,平台也沒有預設指令」。
- 旁路(`tails`、`reasons`,以及 `tails` 上的 `noresult`、`cs_ran` 兩本)都是一支測試一格:多項時填最差那一項的。
- `_no_run_cmd_reason` 現在只收平台名集合;多收一個選填參數帶「哪些模組沒列在表裡」,兩個呼叫端都傳。

### 外面四處(範圍 4)

- 一支小函式 `_test_cmds(pdata, plat, method, cache)` 回這支測試的指令清單(共用查法的第二格),四處都叫它:
  - 過濾探針:原本對每個綠的結果取平台的 `run_cmd`、依「平台根加指令」去重後各探一次;改成對每個綠的結果取這支測試的每條指令,同樣去重後各探一次(探針自己的快取鍵含指令原文,每條各自快取)。任一條探不過時的處理照舊:整批改判成「分不出測試不存在」、不算有跑過,原因列出探不過的那條指令。
  - 規格閘開跑前(`_spec_gate_runnable`):原本是「這一批裡任一個平台的指令沒有 `{method}` 就整批不跑」;改成「這一批裡任一支測試的任一條指令沒有 `{method}` 就整批不跑」(整批不跑的口徑不變,只是看的指令換成每支測試實際會用的)。這支函式現在只收 `platforms` 那張表,多收一個選填參數帶整份載入結果;提示字串裡寫死的設定鍵改用範圍 6 的共用函式。
  - 修正關卡(`cmd_loop_fix_check`):原本逐支看平台指令有沒有 `{method}`,沒有就記失敗;改成逐支看這支測試的每條指令,有任一條沒有 `{method}` 就記失敗。
  - 低風險推送的延後判斷(`_bound_tests_split_by_filterable`):原本逐支看平台指令,「有 `{method}` 或沒設指令」就留下、「有設但沒有 `{method}`」才延後;改成逐支看這支測試的每條指令,每一條都符合「有 `{method}` 或沒設」才留下,有任一條「有設但沒有 `{method}`」就延後。

### 一般殺傷力驗證(範圍 5)

- 適用範圍:筆記登記的配方(一般殺傷力驗證)與人裁借它跑的那一筆。選擇點流程借它跑臨時配方時(呼叫時帶選擇點的來源標記)不做下面的重新分組,分組與指令都跟現在一樣;選擇點要怎麼分,留給後半計劃。
- 分組鍵:原本是配方的平台(或指定的平台、預設平台)。改成先取那個平台,再對配方綁的測試叫共用查法:
  - 正好一項、而且是衍生平台:分到那個衍生平台的組。
  - 正好一項、是原平台:照舊。
  - 多項(同名測試在多個模組,而且它們用的指令不同):這條配方不跑,記一列錯誤,訊息列出每一項認出的模組資料夾(不屬於任何模組的寫「平台根」),並說明殺傷力驗證要一支明確的測試、請把其中一支改名。不替它挑一個跑:挑錯就是拿不相干的測試替合約背書。
  - 配方的平台欄寫的不是設定裡的平台(含有人手寫了衍生平台名):照現況的「平台不在設定裡」處理。
- 查平台資料改叫 `_plat_entry`,所以衍生平台的組拿到的是換過指令的那份資料;函式裡讀「這一組的指令」的地方都從這份資料取,不用逐處改。兩處要另外處理:判「這個平台的測試容易不穩」時比的平台名改用原平台名;「沒設定指令」的訊息改用範圍 6 的共用函式。
- 每一組一棵隔離工作樹是既有行為;組數變多時依序跑、跑完一組就拆掉那棵樹,同時存在的樹數不變。
- 結果列:平台欄一律是原平台名(衍生平台資料的 `base`),落在衍生平台組的列另加一欄 `module` 記模組資料夾。殺傷力帳本與 `--json` 輸出都是從同一份結果列產生(`--json` 是結果列去掉底線開頭的內部欄位後直接印),所以兩處一致。表態算背書時比的是「平台名相等加測試名相等」,平台欄維持原平台名,帳本對既有讀者不變。
- 沒有表的專案,結果列、帳本列、`--json` 輸出一個位元都不變(不會多出 `module` 欄)。

### 設定鍵的印法(範圍 6)

- `_plat_cmd_key(pdata, 名字)` → 字串:衍生平台回 `platforms.<原平台>.module_cmds["<模組>"]`(單平台寫法回 `test.module_cmds["<模組>"]`);原平台照舊回 `platforms.<平台>.run_cmd` 或 `test.run_cmd`。
- 這份計劃只換掉合約測試閘與 `cmd_guard_kill` 裡的拼法(`_no_run_cmd_reason`、`cmd_guard_kill` 的「沒設定指令」);選擇點與人裁路徑裡的四處留給後半計劃一起換。

## 不做

- 不自動拼任務名、不從資料夾推 Gradle 模組路徑:任務名因模組種類與風味而異(實驗專案四個模組就有三種),猜錯比不猜糟。
- 不檢查「表的鍵跟指令裡的模組路徑對不對得上」:模組可以另外指定資料夾,對不上是合法的;寫錯的結果是那條指令找不到測試,合約測試閘會判紅或證不出,不會安靜過。
- 不對設定檔加鍵名白名單(`module_cmds` 打錯字不會被提醒):現況所有鍵都沒有白名單,加了會動到每個專案;留給第六批「設定產生」一起看。
- 不動選擇點流程(`_choice_guard`、合併快篩、覆蓋、推送前選擇點那一道):後半計劃。這份做完之後,選擇點在有表的專案上的行為跟現在一樣(只用平台的 `run_cmd`);`cmd_guard_kill` 的重新分組對選擇點的呼叫不生效,有一列預期值釘住。
- 不讓綁定用類別名分辨同名測試:測試名索引不記類別,要改索引的形狀,另案。
- 不替殺傷力驗證開本機建置快取、不設組數上限:量到的成本是每組多半分鐘到一分鐘([[Verification/Android多模組實驗專案實跑基線]]),依序跑不疊加資源;使用者要快取可以自己把 `--build-cache` 寫進指令。

## 驗收條款

- [S1] 當設定寫了 `module_cmds` 時,`load_platforms` 應 把正規化後的表放進那個平台的資料、把每一列造成衍生平台放進 `derived`(名字是平台名加 @ 加模組資料夾,帶 `base`、`module`,`run_cmd` 是表裡那條,`compile_check` 用那條指令重算),而且 `platforms` 的鍵 應 跟沒寫表時相同;表不是物件、鍵不合路徑規則、含冒號或正規化後重複、值不是非空字串時 應 丟設定錯誤並點名那個鍵;單平台寫法的 `test.module_cmds` 應 同樣生效 [test:t_module_cmds_config] [scope:1]
- [S2] 當平台有表時,共用查法 應 依測試檔所在的模組回對應的指令:模組在表裡回衍生平台與表裡的指令,模組不在表裡、檔不屬於任何模組、或測試名找不到時回原平台與 `run_cmd`,同名測試在多個模組時每個模組各一項並依指令去重,每一項都帶認出的模組資料夾與它在不在表裡;平台沒有表時 應 只回原平台那一項而且不讀任何測試檔;`_gradle_module_candidate` 對既有輸入的回傳 應 跟改之前相同 [test:t_module_cmd_targets] [scope:2]
- [S3] 當綁定的測試落在有自己指令的模組時,跑綁定測試的共用函式 應 用那條指令跑、結果的平台欄仍是原平台名、說明含模組資料夾;同名測試在兩個模組時 應 兩條指令都跑、有一條紅就判紅、都綠才綠;平台沒寫 `run_cmd` 但測試所在模組在表裡時 應 照跑不記成沒指令 [test:t_bound_tests_module_cmd] [scope:3]
- [S4] 當測試落在有自己指令的模組而且結果是綠時,過濾探針 應 拿那條模組指令去探(它分不出不存在的測試名時,照既有處理整批改判成分不出、不算有跑過);當那條模組指令有 `{method}` 而平台的 `run_cmd` 沒有時,規格閘開跑前、修正關卡、低風險推送的延後判斷 應 都當成鎖得到單支;反過來模組指令沒有 `{method}` 時 應 當成鎖不到;同名測試的兩條指令一條有 `{method}`、一條有設但沒有時 應 當成鎖不到 [test:t_bound_prechecks_module_cmd] [scope:4]
- [S5] 當配方綁的測試落在有自己指令的模組時,一般殺傷力驗證 應 用那條指令量基準與跑壞法,寫進殺傷力帳本與 `--json` 的列平台欄 應 是原平台名、另帶 `module`;綁的測試同名落在多個模組時那條配方 應 記成錯誤、訊息列出模組資料夾,其他配方照跑;選擇點借這支函式跑臨時配方時 不應 依模組重新分組 [test:t_guard_kill_module_cmd] [scope:5]
- [S6] 當要印「去改哪個設定鍵」時,共用函式 應 對衍生平台回指向模組指令表那一列的寫法、對原平台回原本的寫法,單平台寫法與多平台寫法各自正確;合約測試閘「全部沒指令」的原因句與殺傷力驗證「沒設定指令」的訊息 應 用它 [test:t_plat_cmd_key] [scope:6]
- [S7] 當設定沒有 `module_cmds` 時,經 `_run_bound_tests` 跑的每個入口與一般殺傷力驗證的判定、輸出、帳本列 應 跟改之前相同 [test:t_bound_tests_module_cmd] [keeps] [scope:3]
- [S8] 當實作完成時,範圍 7 列的 Issue、四篇 Systems、README 與 skill 應 都寫到模組指令表 [manual:實作後逐處打開核對,結果記進本計劃實作紀錄] [scope:7]
- [S9] 當實驗專案寫好模組指令表時,合約測試閘對四個模組各一支綁定測試 應 全綠,一般殺傷力驗證對純 Kotlin 模組的邊界配方 應 判殺掉 [manual:在實驗專案實跑兩道指令,輸出重點寫成驗證紀錄並用 plan_refs 連回本計劃] [scope:8]

## 預期值表

設定例(下面叫「例設定」):平台 `android`,平台根是專案根,`run_cmd` 是 `RUN app {method}`,表是 {`core/money`: `RUN money {method}`, `payments/legacy-pay-impl`: `RUN legacy {method}`}。專案樹:`app`、`core/money`、`core/money/internal`、`payments/legacy-pay-impl`、`feature/checkout/impl` 各有建置檔;測試 `appOnly` 在 app、`moneyOnly` 在 core/money、`legacyOnly` 在 payments/legacy-pay-impl、`checkoutOnly` 在 feature/checkout/impl、`innerOnly` 在 core/money/internal、`zeroIsRejected` 同時在 core/money 與 feature/checkout/impl、`rootLevel` 在平台根的 `src/test`(不屬於任何模組)。指令用假的字串代表,測試裡用會印出自己參數的小腳本。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 例設定 | `platforms` 的鍵只有 `android`;`derived` 的鍵是 `android@core/money`、`android@payments/legacy-pay-impl`;前者 `run_cmd` 是 `RUN money {method}`、`base` 是 `android`、`module` 是 `core/money`、`module_cmds` 是空物件 | 本計劃〈設定與載入〉;使用者 2026-12-15「照建議，開始工作」(總路線第一批:表的鍵是資料夾、衍生平台) |
| S1 | 表的鍵寫成 `./core/money/` | 正規化成 `core/money`,其餘同上 | 沿用實機驗收設定的路徑正規化(`_e2e_norm`) |
| S1 | 表同時有 `core/money` 與 `core/money/` | 設定錯誤,訊息含 `module_cmds` 與 `core/money` | 正規化後重複的鍵沒有確定的意思 |
| S1 | 表的鍵是 `../x`、`/abs`、`.`、空字串、`core/*` 各一次 | 各自設定錯誤,訊息含 `module_cmds` | 既有相對路徑規則(`_e2e_relpath_err`) |
| S1 | 表的鍵是 `:core:money`、`core:money` 各一次 | 設定錯誤,訊息含「資料夾」與那個鍵 | 使用者最可能的誤寫(把 Gradle 模組路徑當鍵);不擋就永遠對不到 |
| S1 | `module_cmds` 是字串、是清單各一次 | 設定錯誤,訊息含 `module_cmds` | 同 `coverage` 的型別檢查口徑 |
| S1 | 表的值是空字串、是數字各一次 | 設定錯誤,訊息點名那個鍵 | 指令要是非空字串 |
| S1 | 原平台 `run_cmd` 是純 Kotlin 任務 `./gradlew :core:money:test --tests '*{method}'`、沒明寫 `compile_check`,表裡 `app` 的指令是 `./gradlew :app:testDebugUnitTest --tests '*{method}'` | 衍生平台 `android@app` 的 `compile_check` 等於「拿 app 那條指令單獨當平台指令時」算出的值 | 預設值從指令推(`_platform_compile_flag`);盤點發現沿用原值會關掉檢查 |
| S1 | 同上但使用者明寫 `compile_check: false` | 衍生平台也是 false | 明寫優先 |
| S1 | 單平台寫法:`test.run_cmd` 與 `test.module_cmds`(一列 `core/money`) | `derived` 有一項,名字是「預設平台名@core/money」 | 單平台寫法與多平台同一套 |
| S1 | 例設定,筆記寫 `[test:android@core/money:moneyOnly]` | 不被當成平台前綴(整串當測試名,判懸空) | 衍生名不是使用者可寫的前綴 |
| S2 | 例設定,`moneyOnly` | 一項:(`android@core/money`, `RUN money {method}`, `core/money`, 在表裡) | 測試檔在表裡的模組 |
| S2 | 例設定,`legacyOnly` | 一項:(`android@payments/legacy-pay-impl`, `RUN legacy {method}`, `payments/legacy-pay-impl`, 在表裡) | 鍵是資料夾(模組路徑另外指定資料夾的情形) |
| S2 | 例設定,`appOnly` | 一項:(`android`, `RUN app {method}`, `app`, 不在表裡) | app 沒列在表裡,用平台指令 |
| S2 | 例設定,`checkoutOnly` | 一項:(`android`, `RUN app {method}`, `feature/checkout/impl`, 不在表裡) | 沒列到的模組照舊用 `run_cmd` |
| S2 | 例設定,`innerOnly` | 一項:(`android`, `RUN app {method}`, `core/money/internal`, 不在表裡) | 巢狀模組沒列,不往上歸到 core/money |
| S2 | 例設定,`rootLevel` | 一項:(`android`, `RUN app {method}`, None, 不在表裡) | 不屬於任何模組 |
| S2 | 例設定,`zeroIsRejected` | 兩項,依序:(`android`, `RUN app {method}`, `feature/checkout/impl`, 不在表裡)、(`android@core/money`, `RUN money {method}`, `core/money`, 在表裡) | 同名在兩個模組;原平台那項在前 |
| S2 | 例設定,`noSuchTest` | 一項:(`android`, `RUN app {method}`, None, 不在表裡) | 找不到時不重判存在與否 |
| S2 | 例設定,綁定寫成 `MoneyTest.moneyOnly` | 同 `moneyOnly` | 取方法段(`_test_ref_method`) |
| S2 | 表裡 `core/money` 與 `feature/checkout/impl` 兩列寫同一條指令,`zeroIsRejected` | 一項(依指令去重) | 同一條指令不必跑兩次 |
| S2 | 沒有表的設定,任何測試名;把讀測試檔的函式換成一呼叫就丟例外 | 一項 (平台, `run_cmd`, None, 不在表裡),沒有丟例外 | 沒有表時成本與現況相同 |
| S3 | 例設定(指令是印出參數後回 0 的腳本),綁定 `moneyOnly` | 綠;跑的指令含 money 與 moneyOnly;結果平台欄是 `android`;說明含 `core/money` | 本計劃〈合約測試閘〉 |
| S3 | 同上,`RUN money` 換成回 1 的腳本 | 紅 | 模組指令的結果就是這支測試的結果 |
| S3 | 例設定,綁定 `zeroIsRejected`,app 那條回 0、money 那條回 1 | 紅;兩條指令都有跑;說明列出兩邊各自的結果 | 合成取最差 |
| S3 | 同上,兩條都回 0 | 綠 | 都綠才綠 |
| S3 | 平台沒寫 `run_cmd`、表有 `core/money`,綁定 `moneyOnly` | 綠(照跑) | 查表排在「沒指令」判斷之前 |
| S3 | 同上,綁定 `appOnly` | 沒指令;原因句講這個模組沒列在表裡、平台也沒有預設指令 | 沒列到又沒有預設就是沒指令 |
| S4 | 例設定(Kotlin 平台),綁定 `moneyOnly` 綠;money 那條指令對不存在的測試名也回 0 | 探針探的是 money 那條;整批改判成分不出、不算有跑過,原因含 money 那條指令(同既有探針不過時的處理) | Kotlin 的綠靠探針把關(盤點:平台指令沒被探到是假綠入口) |
| S4 | 同上,money 那條對不存在的測試名回非 0 | 維持綠 | 探針通過 |
| S4 | 平台 `run_cmd` 沒有 `{method}`、表裡 money 那條有,測試 `moneyOnly` | 規格閘開跑前判可跑;修正關卡不因「鎖不到單支」記失敗;低風險推送留下不延後 | 依這支測試實際用的指令判 |
| S4 | 平台 `run_cmd` 有 `{method}`、表裡 money 那條沒有,測試 `moneyOnly` | 三處都當成鎖不到單支 | 同上,反方向 |
| S5 | 例設定,配方綁 `moneyOnly`、把 core/money 的一行改壞;money 那條指令在改壞後回 1、改壞前回 0 | 判殺掉;帳本列與 `--json` 列的平台欄是 `android`、`module` 是 `core/money` | 本計劃〈一般殺傷力驗證〉 |
| S5 | 同上,但配方綁 `zeroIsRejected` | 這條記錯誤,訊息含 `core/money` 與 `feature/checkout/impl`(後者沒列在表裡,資料夾名來自共用查法的第三格);同批另一條綁 `moneyOnly` 的配方照跑 | 不替使用者挑一支 |
| S5 | 例設定,帶選擇點來源標記呼叫、臨時配方綁 `moneyOnly` | 這條配方留在 `android` 那一組、用 `RUN app {method}` 跑(跟改之前一樣) | 選擇點的分組留給後半計劃 |
| S5 | 例設定,配方的平台欄手寫 `android@core/money` | 記錯誤「平台不在設定裡」(跟改之前對未知平台名的處理一樣) | 衍生名不是使用者可寫的 |
| S4 | 例設定,`zeroIsRejected`,app 那條有 `{method}`、money 那條改成有設但沒有 `{method}` | 規格閘開跑前整批不跑;修正關卡記失敗;低風險推送延後 | 任一條鎖不到單支就算鎖不到 |
| S4 | 平台沒寫 `run_cmd`、表裡 money 那條有 `{method}`,測試 `appOnly`(指令沒設) | 低風險推送留下(沒設指令照既有口徑留下) | 既有口徑:沒設指令的不延後 |
| S5 | 沒有表的設定,配方綁 `appOnly` | 帳本列沒有 `module` 欄;其餘欄位與改之前相同 | 沒有表時行為不變 |
| S8 | 實作完成後打開 Issue、四篇 Systems、README、skill | 每一處都講到模組指令表的鍵名、寫在哪、鍵是資料夾;Issue 的現況改成「合約測試閘與一般殺傷力驗證已可依模組選指令,選擇點待後半」 | 本計劃範圍 7 |
| S9 | 實驗專案設定:平台指令指 app 的 demo 變體任務,表列 `core/money`、`feature/checkout/impl`、`payments/legacy-pay-impl` 各自的任務;筆記綁四支測試(每個模組一支) | 合約測試閘四支全綠 | [[Verification/Android多模組實驗專案實跑基線]] 的 B 組:各模組用自己的任務都成功 |
| S9 | 同上設定;一條配方把純 Kotlin 模組免運門檻的大於等於改成大於、綁那支邊界測試 | 判殺掉;帳本列平台欄是原平台名、`module` 是 `core/money` | 同一篇驗證紀錄的量測二:這個改壞會讓那支測試紅 |
| S6 | 多平台,名字 `android@core/money` | `platforms.android.module_cmds["core/money"]` | 要改的是表的那一列 |
| S6 | 多平台,名字 `android` | `platforms.android.run_cmd` | 既有寫法 |
| S6 | 單平台寫法,衍生平台 | `test.module_cmds["core/money"]` | 單平台寫法的鍵在 `test` 底下 |
| S6 | 單平台寫法,原平台 | `test.run_cmd` | 既有寫法 |

維持既有行為的 S7 不進上表(規格閘的規定);它要守住的兩個情形寫在這裡,測試照做:沒有表的設定下,綁定 `appOnly`、指令回成功時判綠、說明文字不含「模組」、跑的指令與改之前相同;規格閘與修正關卡各跑一支綁定測試時判定與說明文字跟改之前相同。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 每個模組各有自己的測試指令 | Gradle 帶模組路徑指名任務;根目錄廣播篩選會失敗;2026-12-15 實測五組指令 | https://docs.gradle.org/current/userguide/multi_project_builds_intermediate.html ;https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835 ;[[Verification/Android多模組實驗專案實跑基線]] |
| 表的鍵用資料夾 | 模組路徑可另外指定資料夾;工具認模組靠建置檔所在資料夾 | https://docs.gradle.org/current/dsl/org.gradle.api.initialization.Settings.html ;[[Systems/gradle模組認法]] |
| 鍵的格式沿用既有相對路徑規則 | 實機驗收設定的資料夾清單已用同一支檢查與正規化 | `scripts/lumos`(`_e2e_relpath_err`、`_e2e_norm`) |
| 任務名不自動拼 | Android 是 test 加變體加 UnitTest、純 Kotlin 是 test、有風味的沒有 testDebugUnitTest;先前 init 骨架也選了不推任務名(摘要的 WHY 行) | https://developer.android.com/studio/test/command-line ;[[Systems/lumos-cli-lifecycle]];[[Verification/Android多模組實驗專案實跑基線]] |
| 衍生平台放在 `platforms` 以外 | `platforms` 被當成筆記前綴表(十三處)、平台數判斷(一處)、走訪全部平台(三處) | 2026-12-15 讀程式盤點:`scripts/lumos`(`_split_test_ref_ex` 的呼叫端、`cmd_guard_scaffold`、`load_platforms`) |
| 衍生平台的 `compile_check` 重算 | 預設值從指令推、回傳不留有沒有明寫 | `scripts/lumos`(`_platform_compile_flag`) |
| 先認模組再查表,不拿表的鍵當建置檔資料夾 | 巢狀模組沒列時會被歸到上層用錯指令;Bazel 的套件同樣不含自己有建置檔的子資料夾 | https://bazel.build/versions/7.0.0/concepts/build-ref ;[[Projects/多模組設定漏列模組要講_計劃]] |
| 同名測試在多個模組:合約測試閘全跑取最差 | 綁定寫的是名字,名字指到的每一支都是被綁的;只跑一支等於另一支沒人守(現況的安靜漏跑) | `scripts/lumos`(`_run_bound_tests` 現況一支測試只跑平台那一條指令);[[Verification/Android多模組實驗專案實跑基線]](實驗專案有一組同名測試);使用者 2026-12-15:「無人值守，我授權你全權決定，直到這個議題搞定為止」(這條取捨由我代裁) |
| 同名測試在多個模組:殺傷力驗證不跑、報錯 | 殺傷力配方要證明「這一支測試抓得到這個壞法」,挑錯一支就是假背書;變異測試工具同樣要求測試可定位(PIT 以類別全名指定) | https://pitest.org/quickstart/commandline/ (targetTests 用類別全名);本計劃設計時自裁 |
| 過濾探針跟著換指令 | Kotlin、Java 的綠燈靠探針證明指令分得出不存在的測試 | `scripts/lumos`(`_bound_tests_check`、`_RAN_EVIDENCE`);[[Systems/bound-tests-gate]] |
| 帳本列寫原平台名 | 表態算背書時比原平台名加測試名 | `scripts/lumos`(`_contract_backing_one`) |
| 不開建置快取、不設組數上限 | 實測每組多半分鐘到一分鐘、依序跑;開快取時原始碼沒變的測試任務不會真的執行 | [[Verification/Android多模組實驗專案實跑基線]];https://docs.gradle.org/current/userguide/build_cache.html |

## 回退

- revert 實作提交:工具回到一平台一指令。設定裡留著的 `module_cmds` 會被舊版忽略(舊版對不認得的鍵不報錯),有表的專案回到「別模組的測試找不到」的現況,不會壞別的東西。
- 殺傷力帳本裡已經寫入、帶 `module` 欄的列:舊版讀帳本時多一欄不影響(讀者只取自己認得的欄;實作時用一列帶 `module` 的假帳本跑舊版的背書比對確認,結果記進實作紀錄)。
- revert 之後本計劃條款綁的 `[test:]` 會懸空,status 改 superseded 或在實作紀錄記一句「已撤回」。

## 實務隱患

- 守衛面:這份計劃改合約測試閘與殺傷力驗證兩道守衛的執行路徑,風險高,走完整設計審與代碼審。最要緊的是不能開出假綠的入口:過濾探針、同名測試、沒列到的模組三處都在預期值表裡有列。
- 已排除:金流:不碰任何算錢或記點數的程式;改的是「跑哪條測試指令」。
- 已排除:對外送出:不呼叫外部服務、不寄送;指令是使用者自己寫在設定裡、本機執行的。
- 不可逆:殺傷力帳本是只增不改的檔,這次多寫一欄 `module`。寫進去的列撤不回,但多一欄不改既有欄位的意思;回退節已寫舊版讀到這一欄的處理。
- 成本:有表的平台,合約測試閘與殺傷力驗證各多走一遍平台根的測試檔(建「測試名 → 測試檔」索引),一次執行一個平台只建一次;沒有表的平台不付這個成本。殺傷力驗證每多一個衍生平台的組多一棵隔離工作樹與一次冷編譯。
- 使用者把表的鍵寫成 Gradle 模組路徑(`:core:money`)而不是資料夾:冒號不是路徑規則擋的字元,會被當成一個叫 `:core:money` 的資料夾、永遠對不到。格式檢查時鍵以冒號開頭或含冒號就報錯,訊息講「這裡要寫資料夾,例 core/money」。
- 認模組讀工作目錄、跑測試在 HEAD 的隔離樹:工作目錄有未提交的搬檔時兩邊會不一致。殺傷力驗證開跑前已有「有未提交變更」的提醒;合約測試閘在工作目錄跑,兩邊一致。
- 另一個會談正在改選擇點流程的幾支函式(`_choice_kill_guard` 等);這份計劃不碰那幾支,`cmd_guard_kill` 與 `_run_bound_tests` 對方沒有改(2026-12-15 對方回覆)。

REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 回頭看有表的專案裡「同名測試在多個模組、殺傷力配方被拒」出現過幾次;多就做「用類別名分辨」。
