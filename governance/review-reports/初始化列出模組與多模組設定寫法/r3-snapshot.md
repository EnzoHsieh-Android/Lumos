---
type: project
status: doing
created: 2026-12-19
updated: 2026-12-19
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/gradle模組認法
  - Systems/test-profile-multiplatform
  - Systems/lumos-cli-lifecycle
  - Systems/lumos-cli-read
  - Systems/linter精選目錄
  - Systems/lint-declaration-health
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/子資料夾裡的Gradle根_計劃]]"
---
# 初始化列出模組與多模組設定寫法_計劃

白話:前面幾批讓工具在多模組的 Android 專案上「跑得對」,但都有一個前提:專案的設定要寫對(每個模組各自的測試指令、平台根指到 Gradle 專案所在的資料夾)。現在 `lumos init` 產生的設定骨架只叫人填一個模組、不知道 Gradle 專案放在子資料夾;設定沒寫對時健檢也不講;手冊裡的範例都是單模組。這份計劃做四件事:初始化時列出專案裡有哪些模組、把「每個模組一條測試指令」那張表的骨架寫好等人填;Gradle 專案在子資料夾時骨架的平台根指過去;健檢對四種常見的沒寫對各講一句;手冊補多模組的寫法。最後在多模組實驗專案上把推送前每一道完整跑一次。這是 [[Projects/Android多模組支援總路線_計劃]] 第六批,也是最後一批。

## 名詞

- **設定骨架**:`lumos init` 在專案還沒有 `.lumos/config.json` 時替它產生的那一份。技術棧是照副檔名猜的,只有一種語言時用單平台寫法(`test_profile` 加 `test.run_cmd`),好幾種語言時用多平台寫法(`platforms.<平台>` 各有 `profile`、`root`、`run_cmd`)。已經有設定檔時 `lumos init` 不碰它。
- **平台根**:執行測試指令的那個資料夾。單平台寫法沒有地方寫它,一律是 repo 根;多平台寫法寫在 `platforms.<平台>.root`。
- **測試指令**:設定裡的 `run_cmd`,`{method}` 會換成測試名。Android 專案的骨架給的是 `./gradlew :YOUR_MODULE:testDebugUnitTest --tests '*{method}'`,`YOUR_MODULE` 是**佔位字**,要人換成實際的模組。
- **模組指令表**:`module_cmds`。鍵是模組資料夾(相對平台根、用 `/` 分隔、資料夾裡直接放著建置檔),值是那個模組的測試指令。單平台寫在 `test.module_cmds`,多平台寫在 `platforms.<平台>.module_cmds`。第一批做的,主說明在 [[Systems/test-profile-multiplatform]]。沒寫表時所有模組的測試都用同一條 `run_cmd` 跑。
- **建置檔**:`build.gradle.kts` 或 `build.gradle`。**設定檔**(這篇專指 Gradle 的):`settings.gradle.kts` 或 `settings.gradle`。
- **建置根**:直接放著 Gradle 設定檔的資料夾(設定檔要是一般檔、不是符號連結;`_gradle_has_settings` 判)。一個 Gradle 專案有一個;專案把建置邏輯拆成獨立的建置(常叫 `build-logic`)時,那個資料夾有自己的設定檔,也是一個建置根。
- **頂層建置根**:往上沒有別的建置根的建置根。Gradle 專案放在 `android/`、它的建置邏輯放在 `android/build-logic/` 時,兩個都是建置根,只有 `android` 是頂層;數「這個 repo 裡有幾個 Gradle 專案」數的是頂層的。
- **模組資料夾**:直接放著建置檔的資料夾(`_gradle_has_build` 判)。這篇列模組時不算建置根自己(那是根專案)。
- **事前檢查**:`_situation_rule_android_cmd_problem`。跑殺傷力驗證(把正式碼故意改壞一處、看測試會不會紅)之前看測試指令,還留著佔位字就不跑、印該改哪裡。只有選擇點與情境題人裁會經過它。
- **選擇點**、**情境題人裁**:會跑殺傷力驗證的兩條路。選擇點(`lumos choice-kill`)在推送前對這次改到的每一行正式碼挑一個壞法、看有沒有測試守住;情境題人裁(`lumos situation-rule`)是把一條新條款寫回計劃之前,先驗綁的測試抓得到錯。
- **合約測試閘**、**規格閘**:推送前另外兩道會照測試指令跑測試的檢查。合約測試閘跑筆記裡綁成合約的測試;規格閘跑計劃條款綁的測試。這兩道沒有事前檢查。**推送前每一道**:`git push` 時推送前掛鉤依序跑的全部檢查(規則檢查的新增告警、合約測試、表態、選擇點、代碼審留痕、實機驗收紀錄、規格閘等)。
- **載入設定的回傳**:`load_platforms` 回一個字典,這篇用到四格——`multiplatform`(設定是不是多平台寫法)、`default_platform`(預設平台的名字;多平台寫法的設定檔裡也有同名的鍵)、`platforms`(每個平台的資料;表寫錯時那個平台的資料多一格 `module_cmds_error` 放錯誤訊息、表當成沒寫)、`derived`(有平台寫了模組指令表時才有,放每個模組各自的平台資料)。設定檔最上層另有 `symbol_profile`(符號檢查用哪一套語言規則,跟測試指令無關,這篇不動它)。
- **健檢**:`lumos doctor`。每個會談收工都會跑;分很多段,有些段只提醒、不算進問題數(程式裡叫 `warn_soft`)。
- **整專案命令**:`.lumos/lint-project.json` 宣告的規則檢查命令。跑一次看整個專案,報告(SARIF 檔)放進工具給的資料夾 `{LINT_SARIF_DIR}`,工具只留落在這次改到的檔上的告警。對照:`.lumos/lint.json` 的命令是逐檔的,工具把這次改到的檔代進 `{LINT_FILES_CSV}`。
- **多模組實驗專案**:這台機器上的 `~/harness/lumos-android-lab-multimodule`。四個模組:`app`、`core/money`(純 JVM)、`feature/checkout/impl`、`payments/legacy-pay-impl`(Gradle 路徑是 `:legacy-pay`,設定檔改過資料夾位置);另有獨立建置 `build-logic`。

## 為什麼

- 2026-12-19 讀程式確認的現況:
  - 骨架的說明只叫人把 `YOUR_MODULE`「換成測試所在模組」,沒提模組指令表。照做的結果是只有一個模組的測試跑得對,別的模組的測試拿同一條指令去跑、在那個模組裡找不到那支測試。
  - Gradle 專案放在子資料夾(`android/`,跨平台框架的專案常見)時,骨架的平台根是 repo 根,那裡沒有 `gradlew`,測試指令一定跑不起來。判斷「是不是 Android 專案」是從 repo 根往下讀三層的建置檔:`android/app/build.gradle` 這種(第二層)讀得到、判得出 Android,骨架給的是帶佔位字的指令,只有平台根不對;`apps/mobile/android/app/build.gradle` 這種(第四層)讀不到,判不出來,骨架給的是純 JVM 的指令、平台根也不對(2026-12-19 前置檢查實測兩種版型各問一次 `_init_android_probe`)。
  - 佔位字沒換掉時,只有事前檢查會講;合約測試閘與規格閘跑同一條指令時只會看到 Gradle 說找不到專案 `YOUR_MODULE`。健檢完全不看這份設定裡跟 Android 有關的部分。
  - 手冊教規則檢查(detekt、Android Lint)的段落、選擇點略過資料夾、效能結果資料夾、Compose 指標模組清單的範例都只有一個模組。
- 工具裡現有的 Gradle 函式都是「給一支檔、往上找它屬於哪個模組」,沒有一支會往下列出所有模組。

PRIOR-ART:①列模組的兩種做法:執行 Gradle 問它(官方多專案頁說子專案全由設定檔宣告,要拿到準確清單得讓 Gradle 跑完設定階段),或走訪檔案樹比對檔名(Renovate 找 Gradle 檔的做法:預設用檔名樣式比對、明寫不呼叫 Gradle 來取清單)。採用走訪檔案樹:`lumos init` 在使用者還沒裝好開發環境時也要能跑,而且工具既有的模組認法就是「資料夾裡有建置檔」([[Systems/gradle模組認法]]),模組指令表的鍵也是這種資料夾。不解析設定檔的 include(寫法太多,[[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]] 已裁定不做)。②獨立建置有自己的設定檔(Gradle 官方複合建置頁),所以「底下有設定檔的資料夾另算一個建置根、它的模組不列進主專案」有依據。③規則檢查多模組:detekt 官方有現成的合併任務把各模組報告併成一份;基準檔官方預設每模組一份、另給根層共用一份的寫法;Android Lint 官方有「連相依模組一起查」的選項、報告每模組一份。這些只寫進手冊,工具不替專案產生 Gradle 設定。出處見〈依據來源〉。

RETIRE-IF:骨架的模組清單與健檢那一段,連續兩季沒有任何消費專案是多模組 Android(治理帳看不到 `module_cmds` 相關事件、使用者也沒回報)就把健檢那一段拿掉;骨架的清單在 Gradle 提供不必跑完整設定階段就能列模組的官方方法時,改用官方方法。

## 需求原話

- 使用者 2026-12-15:「多模組這件事排進項目裡，大型專案應該都是多模組的架構」。
- 總路線第六批(使用者裁:照建議):「初始化時掃出有建置檔的資料夾、印出第一批那張表的骨架(只列資料夾,任務名留給人填);規則檢查在多模組下每模組設定與基準檔的寫法、整專案命令的報告怎麼集中,寫進 skill;文件與範本裡的單模組範例補上多模組寫法。最後在實驗專案上把推送前每一道完整跑一次,結果寫成驗證紀錄,四篇 Issue 逐篇對〈什麼條件算修好〉。」
- 總路線根因七註記:「`lumos init` 與選指令那兩處照舊,留第六批」;第四批後半留下兩項:初始化的平台根預設與 Android 骨架指令跟平台根對不上、宣告的平台根底下沒有設定檔時健檢要不要講;初始化與選指令的 Android 偵測在子資料夾版型下要不要跟著建置根。
- 跟原話的差別(AI 依授權代裁,授權原話:「無人值守，我授權你全權決定，直到這個議題搞定為止」):
  - 「印出」改成「寫進設定骨架裡一個不生效的鍵,另印一行」。理由:只印在終端,關掉就沒了;寫在設定檔裡,人打開確認骨架時就看得到、照搬即可。不直接寫成生效的表:值還是佔位字,生效的話每個模組的測試都會被佔位字擋下,比沒寫表更糟。
  - 多做「平台根指到子資料夾的建置根」與「健檢講四種沒寫對」:第四批後半留下的兩項。選指令那一處(擋 `test` 任務時頂層的 `test` 看平台根自己的建置)不改:平台根指對之後,它看的就是那個建置根,不需要跟著別的建置根。

## 現況

- `_init_config_skeleton(root)`:已有設定檔就不做事。只有一種語言(或第一名的檔數超過其餘總和三倍)時產單平台寫法,否則每種語言一個平台、`root` 一律 `"."`。測試指令由 `_init_run_cmd` 給:測試平台是 `kotlin-junit` 或 `java-junit` 而且 `_init_android_probe(root)` 說是 Android 專案時給帶佔位字的那一條,否則給 `./gradlew test --tests '*{method}'`。產了帶佔位字的指令時,最上面的說明欄(`_請先確認`)多接一句 `_ANDROID_SKELETON_NOTE`。
- `_init_android_probe(root)`:用 `_android_build_texts(root)` 讀 repo 根往下三層的建置檔文字,有 Android 字樣就算。不帶 `nested_roots`(那個參數只給 Android 現成檢查提醒用)。
- 設定載入 `load_platforms`:單平台寫法的平台根固定是 repo 根;最上層與平台段裡不認得的鍵(例:`_推測`、`_請先確認`)不讀。
- 健檢(程式裡是 `run_doctor`)的軟提醒段:每段一支回「要印的行」的函式(例:`_doctor_plan_sources_lines`),沒有行印綠勾,有行用 `warn_soft` 印、不計入問題數。段裡出例外時各段做法不一:查計劃依據來源那一段(S22)用 `warn_soft` 印例外的類別名與訊息,別的段有的印成綠勾的「跳過」、有的沒有接例外。
- 佔位字在程式裡只有事前檢查會認(〈名詞〉)。

## 範圍

1. 新增一支往下列出建置根與模組資料夾的函式(〈做法〉列模組)。
2. `lumos init` 的骨架:Android 專案而且模組資料夾有兩個以上時,多一個不生效的鍵放模組指令表的骨架,說明欄講怎麼搬、終端另印一行(〈做法〉骨架)。
3. `lumos init` 的骨架:repo 根不是 Gradle 專案、往下正好找到一個頂層建置根時,`kotlin-junit` 與 `java-junit` 平台的平台根指到它,Android 判斷也改看它(〈做法〉平台根)。
4. 健檢多一段只提醒的「Android 測試設定」:模組指令表有錯、佔位字沒換、平台根底下沒有 `gradlew`、多個有單元測試的模組沒列進模組指令表(〈做法〉健檢)。
5. 手冊補多模組寫法、筆記同步(〈同步清單〉)。
6. 在多模組實驗專案的複本上實跑:初始化到健檢、手冊寫的規則檢查多模組寫法、推送前每一道;寫一篇 Verification。
7. 四篇問題單逐篇對〈什麼條件算修好〉,改狀態或補「還差什麼」。

## 做法

### 列模組(範圍 1)

新函式 `_gradle_layout_fs(root, max_depth=6, max_modules=200)`(`_fs` 的意思是看工作目錄的檔案系統、不讀提交樹,跟 `_gradle_build_dirs_fs` 同一個用法;初始化與健檢都只看工作目錄,所以沒有讀提交樹的那一版。它是往下列資料夾,跟 `_android_build_texts` 那支讀建置檔內容的走訪各管各的,判建置根與建置檔共用 `_gradle_has_settings`、`_gradle_has_build`),放在主程式 `_gradle_` 開頭那一群函式旁邊。回一個字典:

- `roots`:所有建置根,每項是相對 `root` 的路徑(用 `/` 分隔;`root` 自己寫成空字串,跟既有 `_gradle_root_of` 的寫法一致),照字串排序。
- `tops`:**頂層建置根**——`roots` 裡往上沒有別的建置根的那幾個(`android` 與 `android/build-logic` 都是建置根時,只有 `android` 是頂層),照字串排序。
- `modules`:字典,鍵是建置根(同上寫法),值是屬於它的模組資料夾清單,每項相對那個建置根、用 `/` 分隔、照字串排序。不屬於任何建置根的模組資料夾記在鍵空字串底下(`root` 自己是建置根時,空字串這個鍵就是它的模組)。沒有模組的建置根不出現在這個字典裡。每個清單各自最多 `max_modules` 個(照字串排序取前面的)。
- `truncated`:清單,列出模組數超過 `max_modules` 而被截的建置根,照字串排序;沒有就是空清單。

規則:

1. 用 `os.walk(root, followlinks=False)` 往下走;不進 `_stack_scan_skip` 認的資料夾與名字以 `.` 開頭的資料夾,不跟符號連結進資料夾。離 `root` 的層數到 `max_depth` 就不再往下(`root` 是第 0 層;第 `max_depth` 層的資料夾自己還會被看)。
2. 建置根:`_gradle_has_settings` 說有的資料夾。
3. 模組資料夾:`_gradle_has_build` 說有、自己不是建置根、而且不是 `root` 自己的資料夾(`root` 只有建置檔、沒有設定檔時也不列:它是根專案,不是模組)。它屬於往上最近的那個建置根;往上沒有建置根就屬於空字串那個鍵。
4. 名字正好是 `buildSrc`(照磁碟上的名字逐字比,大小寫有別)的資料夾與它底下全部不列(不當建置根、不當模組、不往下走):Gradle 把它當成特殊的獨立建置,它通常沒有設定檔,不排除的話會被當成一個叫 `buildSrc` 的模組。
5. 讀不了的資料夾(沒有權限)略過,不丟例外(`os.walk` 預設就略過)。`root` 不存在或不是資料夾時回空的結果(三個清單都空、`modules` 是空字典)。

這支只看檔在不在,不讀檔的內容。它是「往下列」的認法,跟既有幾支「給一支檔、往上找」的認法用途不同、範圍也不同(既有的 `_gradle_build_roots` 把 `buildSrc` 當建置根、`_gradle_module_dirs` 把建置根也算進模組,各有各的用途);這個差別寫進 [[Systems/gradle模組認法]],標明這一支只給初始化的骨架與健檢用。

### 平台根(範圍 3)

骨架裡有 `kotlin-junit` 或 `java-junit` 平台時才掃(其他技術棧的專案不多走這一趟;照 `_init_android_probe` 的寫法做成第一次用到才掃、之後沿用的探針)。新函式 `_init_gradle_root(root, layout)` 回相對路徑,`layout` 是 `_gradle_layout_fs(repo 根)` 的結果:

- repo 根自己有設定檔或建置檔 → `"."`(跟現在相同,不看底下)。
- 否則 `layout["tops"]` 裡「路徑過得了 `_e2e_relpath_err`(模組指令表的鍵與驗收設定共用的相對路徑規則)而且能編成 UTF-8」的正好一個 → 那一個。
- 否則 → `"."`。`tops` 不空時(只有一個但過不了上面那條規則,或兩個以上;N 與候選都照過濾之前的 `tops` 算,人要看到全部):說明欄多接一句(新常數 `_ANDROID_ROOTS_NOTE`):「往下找到 N 個 Gradle 專案(<候選>):沒有替你挑平台根(不只一個,或資料夾名字含設定檔路徑不收的字元)。要用哪一個,改用多平台寫法(platforms)、把那個平台的 root 指過去。」候選的列法照 C# 挑不出方案檔那一句(`_init_cs_note`):照字串排序、最多八個、每個名字先過 `_kill_esc` 再截 80 字、用頓號隔開,超過八個時後面接「 等 N 個」;終端另印一行 `  ⚠ 找到 N 個 Gradle 專案,沒有替你挑平台根:看 <設定檔> 的 _請先確認`(C# 那邊同樣在終端多印一行)。

`kotlin-junit` 與 `java-junit` 兩個平台同時存在時(Android 專案同時有 Kotlin 與 Java 檔,現在的骨架就會各產一個平台)用同一個平台根。

決定出來的平台根不是 `"."` 時:

- 多平台寫法:這兩種平台的 `root` 填它。
- 單平台寫法沒有地方寫平台根,所以骨架改用多平台寫法:`default_platform` 是那一個平台、`platforms` 只有它一段(`profile`、`root`、`run_cmd`、`_推測`),最上層照舊有 `symbol_profile`。`_推測` 的字照單平台原本那一句,後面接「;Gradle 專案在 <平台根>,所以用多平台寫法把 root 指過去」。
- Android 判斷改看平台根:`_init_android_probe(repo 根接上平台根)` 回的那個探針(叫它才得到是或不是)。平台根是 `"."` 時跟現在逐字相同。

其他技術棧的平台(不是這兩個測試平台的)`root` 照舊是 `"."`。

### 骨架(範圍 2)

佔位字抽成常數 `_ANDROID_SKELETON_PLACEHOLDER = "YOUR_MODULE"`(C# 已有同款的 `_CS_SKELETON_PLACEHOLDER`),骨架指令、事前檢查、健檢三處共用;事前檢查的行為不變。

模組清單:`_gradle_layout_fs(平台根)` 的 `modules` 裡空字串那個鍵的清單(平台根是 `"."` 而 repo 根已經掃過時沿用那一次的結果)。層數與個數上限都從平台根起算。清單裡每個資料夾先問一次 `_module_cmds_key_issue({資料夾: 骨架指令}, 資料夾, 平台根)`——模組指令表載入時檢查鍵的同一支——過不了的不列(名字含萬用字元、冒號、看不見的字元、不能編成 UTF-8 等);沒列的個數記成 M。

每個 `kotlin-junit`、`java-junit` 平台,測試指令是帶佔位字的那一條(也就是判成 Android)、而且過濾後的模組資料夾有兩個以上時:

- 骨架多一個鍵 `_module_cmds_骨架`:單平台寫法放最上層,多平台寫法放那個平台段裡(兩種平台都成立時各放一份,內容相同)。值是一個字典,鍵是各個模組資料夾(相對平台根,照字串排序),值一律是 `_ANDROID_SKELETON_RUN_CMD`。
- 這個鍵以底線開頭、載入時不讀,所以不生效。
- 下面說明句與終端那一行的 N 是同一個數:列進 `_module_cmds_骨架` 的個數(過濾之後、截斷之後),不含被濾掉的 M 個。
- 說明欄多接一句(新常數 `_ANDROID_MODULES_NOTE`,整份骨架只接一次):「這個專案有 N 個模組資料夾,列在 `_module_cmds_骨架`:run_cmd 是沒列進表的模組用的指令,先把它的 YOUR_MODULE 換成最主要那個模組的 Gradle 路徑(通常是 app);其他有測試的模組各搬一列到 `<表的位置>`,YOUR_MODULE 換成那個模組的 Gradle 路徑(多半是資料夾各段用冒號接起來,core/money 是 core:money;設定檔改過模組位置的照實際的填),純 Kotlin、Java 的模組任務改成 test;搬完把 `_module_cmds_骨架` 整個刪掉。」`<表的位置>` 單平台是 `test.module_cmds`,多平台是 `platforms.<平台>.module_cmds`(兩種平台都有時兩個都寫、用頓號隔開)。清單被截斷時開頭那半句改成「這個專案的模組資料夾超過 200 個,只看了照名字排序的前 200 個,列在 `_module_cmds_骨架`」;M 大於零時句尾再接「(另有 M 個資料夾的名字含模組指令表不收的字元,沒列)」。
- 終端在「設定骨架」那一行之後多印一行(整份只印一次):`  ⚠ 多模組:找到 N 個模組資料夾,模組指令表的骨架在 <設定檔> 的 _module_cmds_骨架,照 _請先確認 的說明搬`(N 是列出來的個數)。
- 只有一個模組資料夾、或不是 Android(純 JVM 的多模組專案,頂層的 `./gradlew test --tests` 本來就會跑所有模組)時不加鍵、不接那一句、不印那一行。

既有的那一句 `_ANDROID_SKELETON_NOTE` 不改:它每個 Android 骨架都會接,改了單模組的骨架也跟著變。

值不替人猜 Gradle 路徑:實驗專案就有資料夾 `payments/legacy-pay-impl` 而路徑是 `:legacy-pay` 的模組,猜的會錯;佔位字沒換掉時事前檢查與健檢(範圍 4)都會講。

### 健檢(範圍 4)

新的一段,段號 `S23`,標題「Android 測試設定(提醒,不擋)」,緊接在查計劃依據來源那一段(S22)之後、每支檔有家那一段(S8)之前——跟 S22 同一個位置。新函式 `_doctor_android_setup_lines(repo_root)`:

- 回 `None`:這段不適用,印「不適用(沒有宣告 Kotlin、Java 的測試平台)」。回清單:要印的行(下面「回一行」的都是回只有那一行的清單)。先照順序判適不適用,「有沒有宣告」不看 `load_platforms` 的回傳(設定檔是壞 JSON、profile 名字打錯時它退回 C# 預設,看起來像沒宣告),照既有的讀法問 `_platform_decl_cfg(repo_root)`(設定檔讀一次;測試平台的宣告成立——最外層是物件、每個 profile 名字都認得——回那份物件,否則回 `None`)與 `_platform_declares`:
  1. `repo_root` 是空的(圖譜不在 git 專案裡;同段位的 `_profile_stack_mismatch` 也是先擋這個)→ `None`。
  2. 沒有設定檔 → `None`。
  3. 有設定檔而 `_platform_decl_cfg` 丟例外(`ValueError`、`OSError`、`TypeError`、`RecursionError`,跟 `_platform_declares` 接的同一組)→ 回一行「設定讀不了(<例外類別名>),這段沒查」。這時分不出專案有沒有 Kotlin、Java 平台,所以不分技術棧都印(印綠勾或「不適用」都等於替一份沒讀到的設定報平安)。
  4. 有設定檔而它回 `None`:設定檔最外層是物件、`platforms` 沒寫或是空的、`test_profile` 也沒寫(或是 null)→ `None`(只放別的設定、沒宣告測試平台的專案,工具照 C# 預設走,不是寫錯);其餘(最外層不是物件、profile 名字不認得或不是字串、平台那一格不是物件)→ 回一行「設定檔的測試平台宣告不成立(最外層不是物件,或 profile 名字不認得),這段沒查」。
  5. 宣告成立而 `kotlin-junit`、`java-junit` 兩種都沒有宣告 → `None`。
- 清單是空的印綠勾「Android 測試設定沒有看到常見的漏寫」;有行用 `warn_soft` 印。

照既有軟提醒段的寫法:不計入問題數、不寫帳、一段預設最多印三行(其餘 `lumos doctor --verbose` 看);段裡出例外時照 S22 的寫法,用 `warn_soft` 印例外的類別名與訊息(「這段跑到一半出錯,這次沒查完」),不印綠勾。

宣告成立而且有這兩種平台之後,資料來源是 `load_platforms(repo_root)`。它丟 `ValueError` 或 `TypeError` 時(後者是 `root` 寫成數字這類)回一行「設定讀不了(<例外類別名>),這段沒查」(走到這裡已經知道專案有這兩種平台)。

行的順序:先照種類(表有錯、a、b、c),同一種裡照平台名排序——最多只印三行時,先看到的是最確定的。對每個測試平台是 `kotlin-junit` 或 `java-junit` 的平台:

- **表有錯**:平台資料帶 `module_cmds_error` → 那一行是 `_module_cmds_error_why(pdata, 平台名, cache)` 回的那一句(「模組指令表:平台 <平台> 的 module_cmds 有錯——<載入時那句>;修好設定之前這個平台的綁定測試都判證不出」;殺傷力驗證、人裁、選擇點三處已經共用它,措辭只有那一個出處,健檢不自己組句)。第一個參數 `pdata` 是 `load_platforms` 的整個回傳,不是單一平台那一格(傳錯會印出「模組指令表:None」);`cache` 給一個空字典(表有錯時函式用不到它)。這個平台接下來不看表的值、也不判 c。
- a. **佔位字沒換**:`run_cmd` 是字串而且含佔位字 → 「平台 <平台> 的 run_cmd 還留著 YOUR_MODULE 佔位:換成沒列進 module_cmds 的模組用的指令(通常是 app 那個模組的;設定鍵 <鍵>)」。模組指令表(沒錯的)有字串值含佔位字 → 「平台 <平台> 的 module_cmds 有 N 列還留著 YOUR_MODULE 佔位(<照鍵排序的前三個鍵>…)」。兩種各一行。`run_cmd` 沒寫或不是字串(載入時不驗它的型別,只掃測試、不跑測試的平台可以不寫)時當成沒有指令,a 的前半與 b 都不判。
- b. **平台根沒有 gradlew**:`run_cmd` 是字串、去掉前後的空白後正好是 `./gradlew`、或以 `./gradlew` 接一個空白字元(`str.isspace()`,tab 也算)開頭、平台根資料夾存在、而平台根底下沒有叫 `gradlew` 的東西(`os.path.lexists`,符號連結也算有)→ 「平台 <平台> 的 run_cmd 以 ./gradlew 開頭,但平台根 <平台根> 底下沒有 gradlew,指令在這裡執行會找不到它」;後面再接兩段:①`_gradle_layout_fs(平台根)` 的 `tops` 去掉空字串(平台根自己;它自己有設定檔、只是少了 `gradlew` 時 `tops` 就是它,那不是往下找到的)之後不空時接「;往下找到的 Gradle 專案:<最多三個>」(候選寫成從 repo 根算起的路徑:平台根不是 `.` 時前面接上平台根,因為 `root` 這個設定是從 repo 根寫起的);②多平台寫法接「;把 <root 的設定鍵> 指過去」(①沒接時改成「;<root 的設定鍵> 要指到有 gradlew 的資料夾」),單平台寫法沒有 `root` 可改,不管①有沒有接都接「;單平台寫法的平台根固定是專案根,改用多平台寫法(platforms)才能指定 root」。只認這一種開頭:`cd android && ./gradlew …`、`./android/gradlew -p android …`、`gradlew -p …` 這些自己會換位置的寫法都能跑,不判。這裡刻意不用工具拆指令的那一套(`_detekt_walk_segments` 加 `_is_gradle_head`):那一套會認出 `cd android && ./gradlew …` 後半段的 `./gradlew`,而那一段的執行位置已經不是平台根,拿來判會誤報;b 只要最單純的那一種。
- c. **多個有單元測試的模組沒列進表**:這個平台的 `run_cmd` 是非空字串(沒有 `run_cmd` 時模組指令表不能寫,載入會記成表有錯,這時叫人列表是錯的建議)、b 沒有成立、表沒有錯、平台根是 Android(`any(_KT_BUILD_ANDROID.search(b) for b in _android_build_texts(平台根))`,跟擋 `test` 任務那一處同一種寫法;先判這個、是 Android 才往下掃)、而且 `_gradle_layout_fs(平台根)` 的 `modules` 裡空字串那個鍵的模組資料夾中,「有單元測試資料夾、又不是模組指令表的鍵」的有兩個以上(沒寫表就是每個都不是)→ 「平台 <平台> 有 N 個有單元測試資料夾的模組沒列進 module_cmds(<前三個>…):它們的測試都用同一條 run_cmd 跑,指令裡寫的不是它的模組時跑不到;每個模組各寫一列(寫法見 lumos-project-notes 的 reference〈多模組專案依模組選測試指令〉)」。只剩一個沒列時不印:那一個可以就是 `run_cmd` 服務的模組。
  - 「有單元測試資料夾」由新函式 `_gradle_module_unit_test_dir(模組資料夾)` 判,放在 `_gradle_android_evidence` 旁邊(那一支用同樣的方式列 `src` 找裝置測試):`src` 底下有一個資料夾,名字在既有的原始碼集分類上再收窄、不另寫正規式:`_srcset_name_kind(名字)` 回本機測試、`_SRCSET_SURE_TEST_NAME_RE` 整個符合(`test` 或 `test` 接大寫字母開頭:`test`、`testDebug`、`testFreeDebug`)、而且不是以 `testFixtures` 開頭的名字(`testFixtures`、`testFixturesDebug`;那是共用測試輔助碼的原始碼集,不是測試)。回找到的第一個名字(照字串排序)或 `None`;`src` 不存在、讀不了回 `None`。單用 `_srcset_name_kind` 的「本機測試」不夠:它連 `integrationTest`、`commonTest`、`testFixtures` 都算,這裡要的是「Android 的單元測試任務會跑的那些」。

每一行印之前照既有做法清控制字元、截長(`_esc_clean` 與 `_DOCTOR_LINE_MAX`);平台名、鍵、路徑、錯誤訊息來自設定檔與資料夾名,都當成外來文字處理。

c 只是提醒:工具不知道那幾個模組的測試會不會被綁成合約、被選擇點用到;專案確定只測一個模組時這一行會一直在。這個代價寫在〈實務隱患〉。

### 同步清單(範圍 5)

- `skills/kotlin-idioms/SKILL.md` 的 detekt 設定那一節:補「多模組」一段——各模組的報告怎麼併成一份(官方的合併任務)、基準檔兩種放法(每模組一份、根層共用一份)與各自的取捨、Android 模組用帶變體的基準檔任務。
- [[Systems/linter精選目錄]]:規則檢查接法範本的正本(detekt 的基準檔與 `detekt<變體>` 步驟、Android Lint 的基準檔都寫在這篇,手冊與程式的提示都指到它),現在是單模組寫法。在同一篇補多模組的寫法,跟手冊同一套說法;手冊那一段指回這篇,不各寫一份。
- `skills/lumos-project-notes/reference.md` 的〈多模組專案依模組選測試指令〉:模組指令表的寫法與範例已經在這一節,補「`lumos init` 會列出模組、骨架放在不生效的鍵」「`run_cmd` 是沒列進表的模組用的」「模組指令表的鍵相對平台根,而實機驗收的 `app_dirs`、效能結果資料夾、選擇點略過資料夾都從 git 根寫起——平台根在子資料夾時兩種寫法差一層」。不在 07-安裝維運另寫一份範例。
- `skills/lumos-project-notes/commands/07-安裝維運.md`:補 Kotlin 的整專案命令寫法(跑合併任務、把併好的報告放進 `{LINT_SARIF_DIR}`),以及 Android Lint 多模組(報告每模組一份、怎麼收進同一個資料夾);健檢新段一句。實跑過的寫明哪天在哪個專案跑的;沒實跑成的寫明「沒實跑」。
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`:選擇點略過資料夾的例子補「每個模組的 `src/debug` 各列一項」。
- 效能結果資料夾與 Compose 指標的模組清單:`skills/lumos-android-evidence/SKILL.md`(講基準比對與 Compose 報告位置的兩處)與 `skills/lumos-project-notes/reference.md`(Compose 指標的設定)各新增一小段多模組的設定範例(結果資料夾每個效能測試模組各列一項;Compose 指標每個用 Compose 的模組一筆)。
- `README.md` 講 Kotlin 多模組「已知問題」那一段:補「`lumos init` 會列出模組」與健檢新段,其餘說法照舊。
- 圖譜:
  - [[Systems/gradle模組認法]]:新函式、它跟既有「往上找」幾支的差別與用途、`_gradle_module_unit_test_dir`;responsibility 補「往下列出」;另寫明往下列資料夾的這一支跟讀建置檔內容的那一支走訪各管各的、共用判建置根與建置檔的兩支小函式。
  - [[Systems/test-profile-multiplatform]]:只寫載入端的事實(底線開頭的鍵不讀、骨架鍵不生效);骨架怎麼產的寫在下一篇。
  - [[Systems/lumos-cli-lifecycle]]:初始化的平台根與骨架。
  - [[Systems/lumos-cli-read]]:健檢新段(健檢主體的家)。
  - [[Systems/lint-declaration-health]]:它有一條 WHY 寫「lumos init 挑骨架與選指令擋 test 任務那兩處維持從給的資料夾起算三層」;只改挑骨架那一半(改成從平台根起算三層,指到這份計劃),選指令擋 test 任務那一處照舊不動(見〈不做〉)。
  - [[Projects/子資料夾裡的Gradle根_計劃]]:它寫的「init 與選指令維持原樣」補一句註記:init 那一半由這份計劃處理。
- 開一篇問題單:多平台寫法下,代碼審修正關卡與設計審派工鏡頭備援兩處仍讀最上層 `test_profile`、把專案當成 C#(〈實務隱患〉)。
- 總路線:根因七與第六批項目補完成說明。
- 其他說明檔:搜一次 `YOUR_MODULE`、`testDebugUnitTest`、`app/src`,只有單模組說法、又是在教人怎麼設定的地方補一句;純舉例的不動,實作紀錄逐處寫明。

## 不做

- 不執行 Gradle 來列模組、不解析設定檔的 include(〈為什麼〉PRIOR-ART ①)。
- 不替人填模組的 Gradle 路徑與任務名(〈做法〉骨架末段)。
- 不把骨架的表寫成生效的鍵(〈需求原話〉第一個差別)。
- 已經有設定檔的專案,`lumos init` 照舊不碰;不新增「重新列一次模組」的指令。既有專案由健檢的 c 那一行點名模組,照手冊自己寫表。
- 找到兩個以上頂層建置根時不替人挑平台根。
- 健檢這一段不擋、不算進問題數:a 在真的要跑殺傷力時已經有事前檢查擋;表有錯在載入時與各道閘都會講;b、c 是從設定字面推的,擋會誤傷。
- 不改既有的 `_ANDROID_SKELETON_NOTE`(〈做法〉骨架)。
- 不替專案產生 detekt、Android Lint 的 Gradle 設定,不新增 Kotlin 的「改到的檔有沒有被整專案命令涵蓋」清單(那是 [[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]] 還開著的第三件,留在那篇)。
- 不改擋 `test` 任務時頂層 `test` 看哪裡(〈需求原話〉第二個差別)。
- 不改合約測試閘與規格閘遇到佔位字時的訊息:那兩條路沒有事前檢查,Gradle 的錯誤訊息已點名 `YOUR_MODULE`;健檢的 a 補上「收工時看得到」。
- 純 JVM 的多模組專案不列骨架(〈做法〉骨架)。
- ktlint 的多模組寫法不寫進手冊:官方說明頁這次兩度打不開,沒有核對到的依據。
- 不處理名字大小寫寫歪的情形(`BuildSrc`、`Settings.gradle`):一律照磁碟上的名字逐字比;在不分大小寫的檔案系統上 Gradle 可能認它而工具不認,結果是骨架多列或少列一個資料夾,骨架本來就要人確認(〈實務隱患〉)。
- 舊否決比對(2026-12-19 讀 `lumos rejections`):兩筆相關,都跟這份一致——「工具推模組與任務名」被否決過(任務每模組、每 flavor 各一條,會猜錯),這份照舊不猜、只列資料夾;「init 自動寫規則檢查的宣告檔」被否決過(工具沒裝時健檢會一直唸),這份只在手冊寫怎麼設定、不替專案寫。

## 驗收條款

- [S1] 當給 `_gradle_layout_fs` 預期值表 S1 各列的資料夾樹時,它 應 回表列的建置根、頂層建置根、模組清單與被截的建置根 [test:t_gradle_layout_fs] [scope:1]
- [S2] 當 `lumos init` 在預期值表 S2 各列的專案(還沒有設定檔)產生骨架時,設定檔的內容與終端印的行 應 照表(Android 多模組多出不生效的鍵、說明與一行提示;單一模組、純 JVM 多模組 不應 多出) [test:t_init_android_module_skeleton] [scope:2]
- [S3] 當 `lumos init` 在預期值表 S3 各列的專案產生骨架時,平台根與寫法 應 照表(repo 根是 Gradle 專案時不變;往下正好一個頂層建置根時指過去;零個或多個時是專案根,多個時說明列出候選、終端多一行) [test:t_init_android_module_skeleton] [scope:3]
- [S4] 當用 `load_platforms` 載入 S2、S3 各列產生的骨架時,載入 應 成功,而且帶 `_module_cmds_骨架` 的骨架載入結果 應 跟拿掉那個鍵之後相同(沒有 `module_cmds`、沒有 `derived`、沒有錯誤) [test:t_init_android_module_skeleton] [scope:2,3]
- [S5] 當給 `_doctor_android_setup_lines` 預期值表 S5 各列的專案時,它 應 回表列的行(每種情形各自成立時印、不成立時不印;不適用時回 `None`) [test:t_doctor_android_setup] [scope:4]
- [S6] 當 `lumos doctor` 在預期值表 S6 的專案跑時,新的那一段 應 印出、有行時 不應 讓問題數增加或離開碼改變 [test:t_doctor_android_setup] [scope:4]
- [S7] 當既有的初始化測試再跑一次時,結果 應 跟改之前相同 [test:t_init_android_run_cmd] [keeps] [scope:2,3]
- [S8] 當既有的設定骨架測試再跑一次時,結果 應 跟改之前相同 [test:t_init_writes_config_skeleton] [keeps] [scope:2,3]
- [S9] 當實作完成後逐項打開〈同步清單〉列的各處時,每一處 應 有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 [manual:逐項打開同步清單核對,結果寫進實作紀錄] [scope:5]
- [S10] 當用改之後的工具照預期值表 S10 各列在多模組實驗專案的複本上實跑時,結果 應 跟表相同 [manual:照預期值表 S10 各列在實驗專案的複本上實跑,結果寫進一篇 Verification] [scope:6]
- [S11] 當四篇問題單逐篇對〈什麼條件算修好〉之後,每篇 應 改成已解決,或在篇內寫明還差哪幾件與回頭條件 [manual:逐篇打開核對,結果寫進實作紀錄] [scope:7]
- [S12] 當既有的健檢軟提醒截斷測試再跑一次時,結果 應 跟改之前相同(新段的位置沒有落進那支測試數的窗口) [test:t_doctor_soft_sections_truncate_by_default] [keeps] [scope:4]
- [S13] 當既有的事前檢查測試各列再跑一次時,擋與不擋的結果 應 跟改之前相同 [test:t_situation_rule_android_run_cmd_check] [keeps] [scope:2]

S1 到 S6 綁的三支測試(`t_gradle_layout_fs`、`t_init_android_module_skeleton`、`t_doctor_android_setup`)都是這次新增的;S7、S8、S12、S13 綁的是既有測試。

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 根有 `settings.gradle.kts` 與 `build.gradle.kts`;`app/build.gradle.kts`、`core/money/build.gradle.kts`、`feature/checkout/impl/build.gradle.kts`;`core/`、`feature/`、`feature/checkout/` 沒有建置檔 | `roots` 與 `tops` 都是 `[""]`;`modules` 是 `{"": ["app", "core/money", "feature/checkout/impl"]}`;`truncated` 是空清單 | 〈列模組〉規則 2、3:根是建置根不列成模組;沒有建置檔的中間資料夾不列 |
| S1 | 同上,另有 `build-logic/settings.gradle.kts`、`build-logic/convention/build.gradle.kts` | `roots` 是 `["", "build-logic"]`;`tops` 是 `[""]`;`modules[""]` 不變;`modules["build-logic"]` 是 `["convention"]` | 規則 3:模組屬於往上最近的建置根;回傳值 `tops`:往上沒有別的建置根的才算頂層 |
| S1 | 同第一列,另有 `buildSrc/build.gradle.kts`、`buildSrc/sub/build.gradle.kts` | 跟第一列相同(`buildSrc` 與它底下都不出現) | 〈列模組〉規則 4:buildSrc 整個不列 |
| S1 | 根沒有設定檔也沒有建置檔;`android/settings.gradle`、`android/app/build.gradle`、`android/lib/build.gradle`、`android/build-logic/settings.gradle`、`android/build-logic/convention/build.gradle`;`web/package.json` | `roots` 是 `["android", "android/build-logic"]`;`tops` 是 `["android"]`;`modules` 是 `{"android": ["app", "lib"], "android/build-logic": ["convention"]}` | 規則 2、3;回傳值 `tops`;模組路徑相對它的建置根 |
| S1 | 根沒有設定檔;`a/build.gradle`、`b/build.gradle`(整棵樹沒有設定檔) | `roots`、`tops` 都空;`modules` 是 `{"": ["a", "b"]}` | 規則 3 末句:往上沒有建置根就屬於空字串那個鍵 |
| S1 | 根有 `build.gradle` 但沒有設定檔;`sub/settings.gradle`、`sub/m/build.gradle`;`x/build.gradle` | `roots` 與 `tops` 都是 `["sub"]`;`modules` 是 `{"": ["x"], "sub": ["m"]}`(根自己不列成模組) | 〈列模組〉規則 3:`root` 自己不列 |
| S1 | 根有設定檔;`app/build.gradle`;`app/build/x/build.gradle`、`node_modules/m/build.gradle`、`.hidden/build.gradle` | `modules[""]` 是 `["app"]` | 規則 1:不進略過名單與點開頭的資料夾 |
| S1 | 根有設定檔;`real/build.gradle`;`link` 是指到 `real` 的符號連結 | `modules[""]` 是 `["real"]` | 規則 1:不跟符號連結進資料夾 |
| S1 | 根有設定檔;`sub/settings.gradle` 是指到別的檔的符號連結,`sub/build.gradle` 是一般檔 | `roots` 是 `[""]`;`modules[""]` 是 `["sub"]` | 〈名詞〉建置根:設定檔要是一般檔、不是符號連結 |
| S1 | 根有設定檔;`d1/d2/d3/d4/d5/d6/build.gradle` 與 `d1/d2/d3/d4/d5/d6/d7/build.gradle` | `modules[""]` 是 `["d1/d2/d3/d4/d5/d6"]`(第 6 層看、第 7 層不走) | 規則 1:層數上限 |
| S1 | 根有設定檔;`m000` 到 `m199` 共 200 個資料夾各有 `build.gradle`,`max_modules` 用預設 | `modules[""]` 有 200 個;`truncated` 是空清單 | 回傳值:超過 `max_modules` 才截(正好等於不截) |
| S1 | 同上但到 `m200`,共 201 個 | `modules[""]` 是 `m000` 到 `m199` 共 200 個;`truncated` 是 `[""]` | 回傳值 `truncated` 與「照字串排序取前面的」 |
| S1 | 根有設定檔與 3 個模組;`inc/settings.gradle` 底下有 5 個模組;`max_modules=4` | `modules[""]` 有 3 個、`modules["inc"]` 有 4 個;`truncated` 是 `["inc"]` | 回傳值:每個清單各自算上限 |
| S1 | `root` 不存在;`root` 是一般檔 | `roots`、`tops`、`truncated` 都空、`modules` 是空字典,不丟例外(各一列) | 〈列模組〉規則 5:不存在或不是資料夾回空的結果 |
| S1 | 根有設定檔;`m/build.gradle` 是資料夾(不是檔) | `modules` 是空字典 | 〈名詞〉模組資料夾:`_gradle_has_build` 要一般檔;回傳值:沒有模組的建置根不出現 |
| S2 | 只有 Kotlin 檔;根有設定檔,根的建置檔含 `com.android.application`;模組資料夾 `app`、`core/money`、`feature/checkout/impl` | 單平台寫法;`test.run_cmd` 是帶佔位字的那一條;最上層多 `_module_cmds_骨架`,鍵依序 `app`、`core/money`、`feature/checkout/impl`,值都是帶佔位字的那一條;`_請先確認` 含「這個專案有 3 個模組資料夾」「run_cmd 是沒列進表的模組用的指令」與 `test.module_cmds`;終端多一行含「多模組:找到 3 個模組資料夾」 | 〈骨架〉:多一個鍵、說明欄多一句、終端多一行 |
| S2 | 同上但只有模組資料夾 `app` | 沒有 `_module_cmds_骨架`;終端沒有「多模組」那一行;整份設定檔的內容跟改之前的工具對同一個專案產出的逐字相同 | 〈骨架〉末點;既有的 `_ANDROID_SKELETON_NOTE` 不改 |
| S2 | 只有 Kotlin 檔;根有設定檔;建置檔都沒有 Android 字樣;模組資料夾 `a`、`b` | `test.run_cmd` 是 `./gradlew test --tests '*{method}'`;沒有 `_module_cmds_骨架`;整份跟改之前逐字相同 | 〈骨架〉末點:純 JVM 不列 |
| S2 | 同第一列,另有 `build-logic/settings.gradle.kts` 與 `build-logic/convention/build.gradle.kts` | `_module_cmds_骨架` 的鍵跟第一列相同(沒有 `build-logic`、沒有 `convention`) | 〈骨架〉模組清單:只取平台根自己那個鍵的 |
| S2 | Kotlin 檔與 TypeScript 檔數量相近(走多平台寫法);根是 Android 的 Gradle 專案,模組資料夾 `app`、`lib` | `platforms.kotlin` 段裡多 `_module_cmds_骨架`(鍵 `app`、`lib`);最上層沒有這個鍵;`_請先確認` 含 `platforms.kotlin.module_cmds` | 〈骨架〉:多平台寫法放平台段裡 |
| S2 | Android 專案同時有 6 支 Kotlin 檔與 4 支 Java 檔(現在的骨架會產 `kotlin`、`java` 兩個平台,指令都帶佔位字);模組資料夾 `app`、`lib` | 兩個平台段各有一份相同的 `_module_cmds_骨架`;`_請先確認` 裡「這個專案有 2 個模組資料夾」只出現一次,同一句含 `platforms.kotlin.module_cmds` 與 `platforms.java.module_cmds`;終端「多模組」那一行只印一次 | 〈骨架〉:兩種平台都成立時各放一份、說明與終端各只一次;2026-12-19 實測現有骨架對這種專案產兩個平台 |
| S2 | 第一列的專案,模組資料夾共 201 個 | `_module_cmds_骨架` 有 200 個鍵;`_請先確認` 含「超過 200 個,只看了照名字排序的前 200 個」、不含「這個專案有」 | 〈骨架〉說明欄:截斷時開頭那半句換掉 |
| S2 | 第一列的專案,另有模組資料夾 `we*ird`、`a:b` 與一個名字含不能編成 UTF-8 的位元組的(最後一個只在檔案系統收這種名字時測) | `_module_cmds_骨架` 的鍵跟第一列相同;`_請先確認` 「這個專案有 N 個模組資料夾」的 N 跟第一列相同(不含濾掉的);含「另有 3 個資料夾的名字含模組指令表不收的字元,沒列」(只測前兩個時是 2);寫檔不丟例外 | 〈骨架〉模組清單:過不了載入檢查的鍵不列;設計審第一輪邊界席實測壞名字會讓寫檔丟例外 |
| S2 | 第一列的專案,但已經有 `.lumos/config.json` | 設定檔內容不變、不印「多模組」那一行 | 〈現況〉:已有設定檔不做事;〈不做〉 |
| S2 | 只有 Python 檔的專案,樹裡另有幾個放著 `build.gradle` 的資料夾 | 骨架跟改之前逐字相同;`_gradle_layout_fs` 一次都沒被叫 | 〈平台根〉第一句:有這兩種測試平台時才掃 |
| S3 | 只有 Kotlin 檔;根有設定檔(Android);一個模組資料夾 | 單平台寫法、沒有 `platforms`;整份跟改之前逐字相同 | 〈平台根〉第一點 |
| S3 | 只有 Kotlin 檔;根沒有設定檔與建置檔;`android/settings.gradle.kts`,`android/app/build.gradle.kts` 含 `com.android.application`,`android/lib/build.gradle.kts` | 多平台寫法(改之前是單平台寫法、測試指令已經是帶佔位字的那一條,只有平台根不對):`default_platform` 是 `kotlin`;`platforms.kotlin.root` 是 `android`、`run_cmd` 是帶佔位字的那一條、`_推測` 含「Gradle 專案在 android」;`platforms.kotlin._module_cmds_骨架` 的鍵是 `app`、`lib`;最上層有 `symbol_profile` | 〈平台根〉第二點與「不是 `.` 時」;Android 判斷改看平台根 |
| S3 | 同上,另有 `android/build-logic/settings.gradle.kts` 與 `android/build-logic/convention/build.gradle.kts` | 跟上一列相同(平台根是 `android`;骨架鍵沒有 `build-logic` 底下的;說明欄沒有「找到 2 個 Gradle 專案」) | 〈平台根〉第二點:只數頂層建置根 |
| S3 | Kotlin 與 TypeScript 檔數量相近;根沒有 Gradle 檔;`apps/mobile/android/settings.gradle` 與 `apps/mobile/android/app/build.gradle`(Android) | `platforms.kotlin.root` 是 `apps/mobile/android`、`run_cmd` 是帶佔位字的那一條(改之前讀不到第四層的建置檔,給的是 `./gradlew test --tests '*{method}'`);TypeScript 那個平台的 `root` 是 `.` | 〈平台根〉;只有一個模組資料夾,不列骨架 |
| S3 | 同上一列,另有 `apps/mobile/android/f/g/h/i/x/build.gradle`(離平台根 5 層、離 repo 根 8 層)與 `apps/mobile/android/lib/build.gradle` | `platforms.kotlin._module_cmds_骨架` 的鍵是 `app`、`f/g/h/i/x`、`lib` | 〈骨架〉模組清單:層數從平台根起算 |
| S3 | Android 專案同時有 Kotlin 與 Java 檔;Gradle 專案在 `android/` | `platforms.kotlin.root` 與 `platforms.java.root` 都是 `android` | 〈平台根〉:兩種平台用同一個平台根 |
| S3 | 只有 Kotlin 檔;根沒有 Gradle 檔;`a/settings.gradle`、`b/settings.gradle` 各一個建置根 | 單平台寫法(平台根是專案根);`_請先確認` 含「往下找到 2 個 Gradle 專案(a、b)」;終端多一行含「找到 2 個 Gradle 專案,沒有替你挑平台根」 | 〈平台根〉第三點 |
| S3 | 同上但有九個頂層建置根 `r1` 到 `r9` | `_請先確認` 含 `r1` 到 `r8` 與「 等 9 個」、不含 `r9` | 〈平台根〉第三點:候選的列法照 `_init_cs_note` |
| S3 | 只有 Kotlin 檔;根沒有 Gradle 檔;`android/settings.gradle` 與 `we*ird/settings.gradle` 各一個建置根 | 多平台寫法,`platforms.kotlin.root` 是 `android`;`_請先確認` 不含「往下找到 2 個 Gradle 專案」 | 〈平台根〉第二點:候選先過相對路徑規則,過得了的正好一個就用它 |
| S3 | 只有 Kotlin 檔;根沒有 Gradle 檔;只有 `we*ird/settings.gradle` 一個建置根 | 單平台寫法(平台根是專案根);`_請先確認` 含「往下找到 1 個 Gradle 專案」 | 〈平台根〉第三點:唯一的候選過不了相對路徑規則時不挑,但照樣講找到了什麼 |
| S3 | 只有 Kotlin 檔;整個專案沒有任何 Gradle 檔 | 整份跟改之前逐字相同(單平台、`./gradlew test --tests '*{method}'`) | 〈平台根〉第三點:零個 |
| S3 | 只有 Kotlin 檔;根有建置檔但沒有設定檔;`sub/settings.gradle` | 單平台寫法(根自己有建置檔就不看底下) | 〈平台根〉第一點 |
| S4 | S2 第一列產出的骨架(帶 `_module_cmds_骨架`)與拿掉那個鍵的同一份,各自用 `load_platforms` 載入 | 兩次都不丟例外;兩次回傳的平台資料相同,都沒有 `module_cmds`、`module_cmds_error`,最上層都沒有 `derived` | 〈骨架〉第二點:底線開頭的鍵載入時不讀、不生效 |
| S4 | S3 第二列產出的骨架(多平台寫法、`root` 是 `android`、平台段裡帶 `_module_cmds_骨架`),同上兩次載入 | 兩次都不丟例外、回傳相同;`multiplatform` 為真、Kotlin 平台的根是專案根接上 `android` | 〈平台根〉「不是 `.` 時」;〈骨架〉第二點 |
| S5 | `repo_root` 給 `None`;沒有設定檔;設定是 C# 單平台;設定檔是 `{}`;設定檔只有 `{"symbol_profile": "x"}`;`platforms` 有兩個 `csharp-xunit` 平台而缺 `default_platform`(各一列) | 六列都是 `None` | 〈健檢〉回 `None` 那一點的第 1、2、4、5 項:沒宣告測試平台的設定不是寫錯;沒有這兩種平台時不去載入 |
| S5 | 單平台 `kotlin-junit`,`run_cmd` 是帶佔位字的那一條,根有設定檔與 `gradlew`,只有一個模組資料夾 | 一行,含「run_cmd 還留著 YOUR_MODULE 佔位」「通常是 app 那個模組的」與 `test.run_cmd` | 〈健檢〉a:run_cmd 含佔位字 |
| S5 | 根有設定檔與 `gradlew`,四個模組資料夾 `app`、`core/money`、`feature/checkout/impl`、`lib` 都有建置檔;`run_cmd` 已填好;`test.module_cmds` 四列(鍵是這四個資料夾)裡 `core/money`、`feature/checkout/impl`、`lib` 三列的值含 `YOUR_MODULE` | 一行,含「module_cmds 有 3 列還留著 YOUR_MODULE 佔位」與 `core/money`、`feature/checkout/impl`、`lib` | 〈健檢〉a:模組指令表的值含佔位字 |
| S5 | 同上一列,但 `run_cmd` 也是帶佔位字的那一條 | 兩行,先 run_cmd 那一行、再 module_cmds 那一行 | 〈健檢〉a:兩種各一行 |
| S5 | 多平台,Kotlin 平台沒寫 `run_cmd`;同一個設定把它寫成 `123`;寫成 `["YOUR_MODULE"]`(各一列;專案是 Android、有三個有 `src/test` 的模組、沒有 `gradlew`) | 空清單,不丟例外 | 〈健檢〉a:`run_cmd` 沒寫或不是字串時 a 前半與 b 都不判,c 也要 `run_cmd` 是非空字串;設計審第一輪邊界席實測載入時不驗型別 |
| S5 | 多平台,Kotlin 平台的 `root` 寫成數字 5 | 一行「設定讀不了(TypeError),這段沒查」 | 〈健檢〉資料來源:`TypeError` 也接 |
| S5 | 設定檔內容是 `{bad`(不是合法 JSON) | 一行「設定讀不了(JSONDecodeError),這段沒查」 | 〈健檢〉回 `None` 那一點:有設定檔而讀宣告丟例外;設計審第二輪邊界、正確性兩席實測 `load_platforms` 這時退回 C# 預設 |
| S5 | 設定檔的 `test_profile` 寫成 `kotlin`(不認得的名字);另一列最外層是 `[]` | 兩列都是一行,含「測試平台宣告不成立」 | 〈健檢〉回 `None` 那一點:有設定檔而宣告不成立 |
| S5 | 設定檔的 `platforms` 有 `kotlin`(`kotlin-junit`)與 `web`(`playwright`)兩個平台、缺 `default_platform`(`load_platforms` 丟 `ValueError`) | 一行「設定讀不了(ValueError),這段沒查」 | 〈健檢〉資料來源 |
| S5 | 單平台、Android、根有設定檔與 `gradlew`、`run_cmd` 已填好;`test.module_cmds` 的鍵寫成 `:core:money`(載入記 `module_cmds_error`);另有三個模組都有 `src/test` | 一行,含「module_cmds 有錯」與載入時那句錯誤訊息裡的「含冒號」,整行等於 `_module_cmds_error_why` 對同一份平台資料回的那一句(清控制字元、截長之後);沒有 c 那一行 | 〈健檢〉表有錯:用共用的那一句,這個平台不看表的值、不判 c |
| S5 | 單平台,`run_cmd` 是 `./gradlew :app:testDebugUnitTest --tests '*{method}'`;根沒有 `gradlew`;`android/settings.gradle` 存在 | 一行,含「以 ./gradlew 開頭」「沒有 gradlew」「android」「改用多平台寫法」;不印 c | 〈健檢〉b:單平台;c 的前提是 b 沒成立 |
| S5 | 多平台,`platforms.kotlin.root` 是 `.`,其餘同上 | 一行,含「platforms.kotlin.root」 | 〈健檢〉b:多平台 |
| S5 | 多平台,`platforms.kotlin.root` 是 `android`(那裡有 `gradlew`) | 沒有 b 那一行 | 〈健檢〉b 不成立 |
| S5 | 平台根的 `gradlew` 是符號連結(指到存在的檔;另一列指到不存在的檔) | 兩列都沒有 b 那一行 | 〈健檢〉b:用 `os.path.lexists`,符號連結也算有 |
| S5 | 多平台,`platforms.kotlin.root` 是 `nowhere`(資料夾不存在),`run_cmd` 以 `./gradlew` 接空白開頭 | 沒有 b 那一行,不丟例外 | 〈健檢〉b:要平台根資料夾存在才判 |
| S5 | 多平台,`platforms.kotlin.root` 是 `apps`;`apps` 底下沒有 `gradlew`,`apps/android/settings.gradle` 存在;`run_cmd` 以 `./gradlew` 接空白開頭 | 一行,含「往下找到的 Gradle 專案:apps/android」 | 〈健檢〉b 後綴①:候選寫成從 repo 根算起的路徑 |
| S5 | 單平台,根沒有 `gradlew`;`run_cmd` 分別是 `./gradlew`(後面沒有東西)與 `./gradlew` 接 tab 再接任務(各一列) | 兩列都有 b 那一行 | 〈健檢〉b:正好是 `./gradlew` 或接任一空白字元 |
| S5 | 多平台,`platforms.kotlin.root` 是 `.`;根自己有設定檔、沒有 `gradlew`,底下沒有別的建置根;`run_cmd` 以 `./gradlew` 接空白開頭 | 一行,含「沒有 gradlew」「platforms.kotlin.root 要指到有 gradlew 的資料夾」、不含「往下找到的 Gradle 專案」 | 〈健檢〉b 後綴①:`tops` 去掉平台根自己之後是空的就不接 |
| S5 | 根沒有 `gradlew`;`run_cmd` 分別是 `cd android && ./gradlew :app:testDebugUnitTest --tests '*{method}'`、`./android/gradlew -p android :app:testDebugUnitTest --tests '*{method}'`、`gradlew -p android test --tests '*{method}'`、`mvn -q test -Dtest={method}`(各一列) | 四列都沒有 b 那一行 | 〈健檢〉b:只認 `./gradlew` 接空白開頭;設計審第一輪三席各自點到會換位置的寫法被誤報 |
| S5 | 單平台、Android、根有設定檔與 `gradlew`、`run_cmd` 已填好、沒有 `module_cmds`;`app/src/test`、`core/money/src/test`、`feature/checkout/impl/src/testDebug` 都是資料夾 | 一行,含「有 3 個有單元測試資料夾的模組沒列進 module_cmds」與 `app`、`core/money`、`feature/checkout/impl` | 〈健檢〉c:沒寫表就是每個都沒列 |
| S5 | 同上但只有 `app` 有 `src/test`,另兩個只有 `src/main`、`src/androidTest`、`src/testFixtures`、`src/testFixturesDebug`、`src/integrationTest` | 沒有 c 那一行 | 〈健檢〉c:`_gradle_module_unit_test_dir` 只認 `test` 與 `test` 接大寫開頭、不認 `testFixtures` 開頭的名字 |
| S5 | c 成立那一列,但已寫 `test.module_cmds` 一列(鍵 `core/money`,合法) | 一行,含「有 2 個有單元測試資料夾的模組沒列進 module_cmds」與 `app`、`feature/checkout/impl` | 〈健檢〉c:只搬一列時其餘沒列的照樣點名;設計審第一輪正確性、邊界兩席 |
| S5 | c 成立那一列,但 `test.module_cmds` 有兩列(`core/money`、`feature/checkout/impl`,合法) | 沒有 c 那一行(只剩 `app` 沒列) | 〈健檢〉c:只剩一個沒列時不印 |
| S5 | c 成立那一列,但建置檔沒有 Android 字樣(純 JVM) | 沒有 c 那一行 | 〈健檢〉c:要是 Android |
| S5 | 多平台,`kotlin` 與 `java` 兩個平台都是帶佔位字的 `run_cmd`,而且兩個平台 c 都成立 | 四行,順序是 a(java)、a(kotlin)、c(java)、c(kotlin) | 〈健檢〉行的順序:先種類、再平台名 |
| S5 | 平台名含終端控制字元(`\x1b[31m`)而且 a 成立 | 印出的行不含 `\x1b` | 〈健檢〉末段:外來文字清控制字元 |
| S5 | 模組指令表有一列的鍵長 400 個字(合法字元)而且值含佔位字 | 印出的那一行結尾是「…」、長度是 `_DOCTOR_LINE_MAX` 加 1(`_esc_clean` 截到上限再接一個省略號) | 〈健檢〉末段:每一行截長 |
| S6 | S5「c 成立」那個專案,有一個最小的圖譜,跑 `lumos doctor` | 輸出有 `S23`「Android 測試設定」段與 c 那一行;問題數與離開碼跟「把設定改成表列了兩個模組」之後那次相同 | 〈健檢〉:不計入問題數 |
| S6 | 同上一列,但把 `_doctor_android_setup_lines` 換成一支會丟 `RuntimeError("boom")` 的函式再跑 `lumos doctor` | `S23` 段印出含 `RuntimeError` 與「這段跑到一半出錯」的一行、沒有這一段的綠勾;健檢照常跑完,問題數與離開碼不變 | 〈健檢〉:段裡出例外照 S22 的寫法用軟提醒印、不印綠勾 |
| S6 | 這個工具自己的 repo(沒有 Kotlin、Java 平台)跑 `lumos doctor` | `S23` 段印「不適用」;問題數不變 | 〈健檢〉:回 `None` 時印不適用 |
| S9 | 實作完成後打開〈同步清單〉每一點列的檔或筆記 | 每一點在實作紀錄有一行:改了什麼,或為什麼不用改 | 〈同步清單〉全部各點 |
| S10 | 實驗專案的複本(沒有設定檔)跑 `lumos init` | 單平台寫法;`_module_cmds_骨架` 的鍵正好是 `app`、`core/money`、`feature/checkout/impl`、`payments/legacy-pay-impl`;沒有 `build-logic` 底下的資料夾 | 〈名詞〉多模組實驗專案;條款 S2 |
| S10 | 接著跑 `lumos doctor` | `S23` 段印 a(run_cmd 佔位)與 c(模組數照實驗專案實際有單元測試資料夾的模組數) | 條款 S5 的 a 與 c 在真專案上成立 |
| S10 | 照說明填:`run_cmd` 是 `./gradlew :app:testDebugUnitTest --tests '*{method}'`;`test.module_cmds` 三列——`core/money` 用 `:core:money:test`、`feature/checkout/impl` 用 `:feature:checkout:impl:testDebugUnitTest`、`payments/legacy-pay-impl` 用 `:legacy-pay:testDebugUnitTest`;刪掉骨架鍵,再跑 `lumos doctor` | `S23` 段印綠勾 | 條款 S5:只剩 `app` 沒列時不印 c;第五批實驗專案實跑用的同一組指令 |
| S10 | 把複本整個放進一個新 git 專案的 `android/` 底下(只放 Kotlin 一次、根另放幾支 `.ts` 檔一次)跑 `lumos init` | 兩次 Kotlin 平台的 `root` 都是 `android`、測試指令帶佔位字、骨架鍵同第一列(實驗專案有 `build-logic`,它是巢狀的建置根、不影響) | 條款 S3:往下正好一個頂層建置根時平台根指過去 |
| S10 | 在填好測試設定的複本上,另寫好推送前各道要的設定(實機驗收的 `app_dirs` 列四個模組資料夾、規則檢查的宣告檔、選擇點設定照手冊),開一條分支同時改 `core/money` 與 `feature/checkout/impl` 各一支正式碼與測試,接上本機的空白遠端、裝好推送前的掛鉤,照流程推送 | 推送前每一道都有結論;點名模組的那幾道點到的正好是改到的兩個模組;因為缺設定或環境(例:隔離工作樹裡沒有 `local.properties`、沒接實機)而沒真的跑的那一道,照實記是哪一道、缺什麼。逐道的結論抄進 Verification | 總路線第六批原話「把推送前每一道完整跑一次」;設計審第一輪整合席點到要先寫的設定 |
| S10 | 在複本上照手冊新寫的 detekt 多模組寫法設定(合併任務、整專案命令),故意在兩個模組各放一處會被報的寫法,跑 `lumos lint-new` | 兩個模組的告警都被報出來;下載不到外掛、或整專案命令在隔離工作樹裡因為缺 `local.properties` 而跑不成時,Verification 與手冊寫明「沒實跑」與原因 | 〈同步清單〉07-安裝維運那一點;detekt 官方合併任務 |
| S11 | 四篇問題單:〈多模組專案只能設一條測試指令〉〈設計審鏡頭與接手視圖只認固定開頭的路徑〉〈多模組專案設定只列一個模組時別的模組安靜漏掉〉〈模組指令表罕見檔案系統狀態的訊息與索引缺口〉,逐篇打開讀〈什麼條件算修好〉 | 每篇在實作紀錄有一行結論;已全部做到的狀態是已解決,還差的在篇內列出差哪幾件並有帶日期的回頭條件 | 總路線第六批原話:「四篇 Issue 逐篇對〈什麼條件算修好〉」 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 列模組用走訪檔案樹比對檔名,不執行 Gradle | Renovate:預設用檔名樣式找 Gradle 檔,明寫不呼叫 Gradle 來取相依清單;Gradle 官方:子專案由設定檔宣告(要準確清單得跑設定階段) | https://docs.renovatebot.com/modules/manager/gradle/ ;https://docs.gradle.org/current/userguide/multi_project_builds.html |
| 模組資料夾=直接放著建置檔的資料夾;這一支另排掉根自己、`buildSrc`、別的建置根底下的 | 工具既有的認法(模組指令表的鍵、往上找模組都用「資料夾裡有建置檔」);既有幾支各有各的範圍(`_gradle_module_dirs` 的說明自己標了只給一道用),這一支是往下列的那一種 | [[Systems/gradle模組認法]];`scripts/lumos` 的 `_gradle_has_build`、`_gradle_module_dirs` |
| 有自己設定檔的資料夾另算一個建置根;數「幾個 Gradle 專案」只數頂層的 | Gradle 官方:被包含的建置有自己的設定檔、各自獨立設定;設計審第一輪正確性、整合兩席:`android/build-logic` 這種巢狀的建置根會讓「正好一個」落空 | https://docs.gradle.org/current/userguide/composite_builds.html ;卷證 `governance/review-reports/初始化列出模組與多模組設定寫法/r1-intake.md` |
| `buildSrc` 整個不列 | Gradle 官方複合建置頁把 `buildSrc` 與被包含的建置邏輯並列為同一種概念;實驗專案沒有 `buildSrc`,用假專案測 | https://docs.gradle.org/current/userguide/composite_builds.html ;`scripts/test_lumos.py` 的 `t_gradle_layout_fs`(新增) |
| 骨架的表放不生效的鍵、值留佔位字 | 使用者裁(總路線第六批:只列資料夾,任務名留給人填);實驗專案有資料夾與 Gradle 路徑不同的模組;程式現況:載入時不讀底線開頭的鍵(`_推測`、`_請先確認` 是先例) | [[Projects/Android多模組支援總路線_計劃]];實測 2026-12-19:讀 `~/harness/lumos-android-lab-multimodule` 的 `settings.gradle.kts`(`:legacy-pay` 指到 `payments/legacy-pay-impl`);`scripts/lumos` 的 `_init_config_skeleton` |
| 骨架只列過得了模組指令表載入檢查的資料夾 | 程式現況:表裡一個鍵不合,整張表都不生效;設計審第一輪邊界席實測名字含不能編成 UTF-8 的位元組時寫設定檔會丟例外 | `scripts/lumos` 的 `_module_cmds_key_issue`;卷證 `governance/review-reports/初始化列出模組與多模組設定寫法/r1-intake.md` |
| 平台根指到唯一的頂層建置根、要用多平台寫法 | 程式現況:單平台寫法的平台根固定是專案根(`load_platforms`);第四批後半留下的項目 | `scripts/lumos` 的 `load_platforms`;[[Projects/子資料夾裡的Gradle根_計劃]] |
| 挑不出平台根時說明列候選、終端多印一行 | 工具既有做法:C# 挑不出方案檔時同樣留說明、列候選(最多八個、名字先跳脫再截長)、終端印一行 | `scripts/lumos` 的 `_init_cs_note`、`_init_cs_warn` |
| 健檢新段只提醒、不計入問題數、不寫帳 | 工具既有做法:健檢 S17 到 S22 的軟提醒段。同樣讀設定檔與檔案樹的還有技術棧對照那一段(S3),不併進去:S3 是「設定的技術棧跟程式對不對得上」,會寫治理帳、另有自己的列法;這一段是 Android 專屬、只提醒 | `scripts/lumos` 的 `_doctor_plan_sources_lines`、`_profile_stack_mismatch` |
| 健檢 b 只認 `./gradlew` 開頭、只看平台根有沒有 `gradlew` | 程式現況:測試指令交給 shell 在平台根執行,`./gradlew` 找的就是那個資料夾裡的檔;其他寫法(先 `cd`、帶路徑、`-p`)能跑,工具的任務清單解析也認 `-p` | `scripts/lumos` 的 `_gradle_task_list`;卷證 r1 正確性、邊界、整合三席報告 |
| 健檢判「有沒有宣告 Kotlin、Java 平台」用 `_platform_decl_cfg` 與 `_platform_declares`,不看 `load_platforms` 的回傳 | 程式現況:`_platform_decl_cfg` 的說明寫明 `load_platforms` 在沒設定、打錯 profile 名時退回 C# 預設,有沒有宣告不能看它的回傳;誠實層與選擇點已經共用這一支 | `scripts/lumos` 的 `_platform_decl_cfg`;卷證 r2 邊界、正確性兩席報告 |
| 健檢「表有錯」那一行用 `_module_cmds_error_why`、單元測試資料夾的判法疊在 `_srcset_name_kind` 上 | 程式現況:前者的說明寫明措辭只有一個出處、三處共用;後者是圖譜〈gradle模組認法〉「由一支只看名字形狀的共用分類回答,不各自寫名單」那條決定,有守衛測試 `t_srcset_single_source` | `scripts/lumos` 的 `_module_cmds_error_why`、`_srcset_name_kind`;卷證 r2 架構對齊席報告 |
| 健檢 c 用「`test` 或 `test` 接大寫開頭的原始碼集資料夾、排除 `testFixtures` 開頭的名字」判模組有沒有單元測試 | Android 官方:本機單元測試放 `src/test/`,變體專屬的放 `src/test<變體名>`;Gradle 官方:`testFixtures` 是共用測試輔助碼的原始碼集 | https://developer.android.com/studio/test/advanced-test-setup ;https://docs.gradle.org/current/userguide/java_testing.html#sec:java_test_fixtures |
| 手冊:detekt 各模組報告用官方合併任務併成一份 | detekt 官方:機器讀的報告格式支援合併,目前是 Checkstyle 與 SARIF,任務型別 `ReportMergeTask`,要 Gradle 7.4 以上 | https://detekt.dev/docs/introduction/reporting |
| 手冊:基準檔兩種放法 | detekt 官方:基準檔任務每個 Gradle 模組產一份;多模組不想這樣時自己寫一個根層任務共用一份;Android 另有帶變體的基準檔任務 | https://detekt.dev/docs/introduction/baseline ;https://detekt.dev/docs/gettingstarted/gradle |
| 手冊:Android Lint 多模組 | Android 官方:`checkDependencies` 讓 lint 連相依一起查、建議用在 App 帶函式庫相依的專案;報告寫在各模組的建置資料夾;DSL 有 `sarifReport` 與 `sarifOutput` | https://developer.android.com/studio/write/lint ;https://developer.android.com/reference/tools/gradle-api/8.3/com/android/build/api/dsl/Lint |
| 推送前每一道在實驗專案完整跑一次 | 使用者裁(總路線第六批原話) | [[Projects/Android多模組支援總路線_計劃]] |

## 回退

- 怎麼退:整個提交 revert。不改任何帳或紀錄的格式;已經產出的骨架裡多的那個鍵不生效,留著不影響。
- 升版的副作用:新專案第一次 `lumos init` 時,Android 多模組的骨架多一個鍵與一句說明、終端多一行;Gradle 專案在子資料夾的,骨架從單平台寫法變成多平台寫法、平台根指到那個資料夾;往下找到兩個以上 Gradle 專案的(不限 Android),說明多一句、終端多一行。既有專案的健檢多一段 `S23`,設定沒寫對時多幾行提醒(不影響離開碼)。
- 什麼時候退:骨架載入失敗或載入結果因為新的鍵而不同;repo 根就是 Gradle 專案、只有一個模組的骨架跟改之前不是逐字相同;健檢新段讓問題數或離開碼改變、或在設定讀得了、沒有 Kotlin、Java 平台的專案印出提醒;事前檢查擋與不擋的結果改變。

## 實務隱患

- 健檢的 c 是推測:專案確定只有一個模組的測試會被工具用到時,這一行會一直在、沒有關掉的方法。代價是每次健檢多一行;把其他模組列進模組指令表(各自的指令)到只剩一個沒列,就不再印。
- REVISIT:2027-03-31 看有沒有消費專案回報健檢「Android 測試設定」那一段的 c 是多餘的;有就加免除的寫法或拿掉 c。
- 健檢一段預設只印三行:兩個平台同時有好幾種漏寫時,後面的要 `lumos doctor --verbose` 才看得到;順序把最確定的(表有錯、佔位字)排前面。
- 列模組靠「資料夾裡有建置檔」:設定檔沒有 include 的殘留資料夾(有建置檔但不在專案裡)會被列進骨架。骨架本來就要人逐列確認、不要的刪掉;健檢的 c 另要求那個資料夾有單元測試資料夾。
- 走訪時不進工具共用的略過名單(`build`、`node_modules` 之外還有 `vendor`、`target`、`dist`、`Pods`、`governance` 與名字以 `-knowledge` 結尾的):模組資料夾剛好叫這些名字時不會出現在骨架、也不算進健檢 c。跟工具其他走訪整棵樹的地方(數副檔名、讀建置檔判 Android)用同一張名單;這種名字的 Gradle 模組預期極少,人照手冊自己寫那一列照樣生效。
- 名字大小寫寫歪的(`BuildSrc`、`Settings.gradle`)照磁碟名字逐字比,不分大小寫的檔案系統上 Gradle 認而工具不認:骨架可能多列一個 `BuildSrc`、或少認一個建置根。
- 模組用設定檔改過位置時,骨架的鍵(資料夾)是對的,值的 Gradle 路徑要人照實際的填;說明欄有寫。填錯時 Gradle 會回報找不到專案,是有聲的。
- 走訪整棵樹的成本:`lumos init` 本來就為了數副檔名走過一次整棵樹,多一到兩次同量級(repo 根一次;平台根在子資料夾時那裡再一次);健檢只在專案宣告了 Kotlin、Java 測試平台時才走,從平台根走、b 成立或是 Android 才走。走訪沒有「看過幾個資料夾」的上限,只有層數上限:設計審第一輪邊界席照規則寫了一支對照的走訪,四萬個資料夾約三秒。
- REVISIT:[when-symbol:scripts/lumos::_gradle_layout_fs][by:2027-01-31] 用四萬個資料夾的樹量一次走訪時間寫進實作紀錄,超過五秒就加資料夾數上限;量完刪掉這一行
- 層數上限 6 與模組上限 200 是定出來的,不是量出來的:公開的大型多模組專案模組路徑多半在三層以內。超過上限的模組不會出現在骨架(截斷時說明欄會講;超過層數的不講)。
- 平台根在子資料夾時,模組指令表的鍵相對平台根,實機驗收、效能、選擇點那幾個設定的路徑從 git 根寫起,兩種差一層;手冊補一句(〈同步清單〉),工具不轉換。
- 手冊的規則檢查多模組寫法依官方文件,但 detekt 的合併任務在 1.x 與 2.x 的套件名不同(官方頁現在寫的是 2.x 的名字);手冊要寫明核對的是哪一版、在實驗專案實跑的是哪一版。整專案命令在工具另開的隔離工作樹裡跑,那裡沒有被版控忽略的 `local.properties`,Android 模組可能因為找不到 SDK 而跑不成;S10 實跑時確認,跑不成就照實寫進手冊。
- 單平台改成多平台寫法之後,工具裡有兩處直接讀最上層 `test_profile`、不走平台資料的程式(代碼審修正關卡判「這輪有沒有改到測試檔」、設計審派工鏡頭找受影響測試的備援)會把這種專案當成 C#,安靜地少一句提示或找不到測試。這是多平台寫法既有的限制,這份計劃讓更多單語言專案走到這個寫法;實作時開一篇問題單記下這兩處(〈同步清單〉),這份不修。
- 已排除:金流:只產生設定骨架、印提醒與改說明文件,不碰付款或金額的程式。
- 已排除:對外送出:沒有任何對外呼叫或通知。
- 已排除:不可逆:只在沒有設定檔時寫一份新的設定骨架(既有行為),健檢只讀。
- 守衛面:不放寬任何既有的擋。骨架多的鍵不生效;健檢新段只提醒;事前檢查只是把佔位字換成常數、行為不變(S13 守)。間接影響:平台根指對之後,原本一定跑不起來的測試指令變成跑得起來,合約測試閘與殺傷力驗證在這種專案上從「一律失敗」變成真的會判。

## 審計修正紀錄

- r1(2026-12-19,四席):37 條/blocking 11/全部折入,沒有放行也沒有重現不到的。會做錯東西的 11 條歸成九組:巢狀的獨立建置被算成第二個 Gradle 專案;Kotlin 加 Java 的專案有兩個平台沒規定;健檢 b 誤報會換位置的指令;只搬一列表時健檢報平安;測試指令不是字串時健檢整段出錯;資料夾名含壞字元時寫設定檔失敗;表寫錯時健檢印綠勾;改既有說明句卻宣稱骨架不變;沒講搬完表之後預設指令填什麼、同步清單漏了規則檢查範本的正本。
- 席報告與逐條重現:`governance/review-reports/初始化列出模組與多模組設定寫法/`(`r1-intake.md`)。
- r2(2026-12-19,四席,全新席審修訂版):13 條/blocking 4/全部折入。會做錯東西的 4 條:設定檔是壞 JSON 或 profile 名字打錯時健檢印「不適用」;健檢建議的 Gradle 專案路徑少了平台根那一段;單元測試資料夾另寫一條名字規則(專案已有共用分類);「表有錯」那一行自己組句(專案已有共用的那一句)。這輪沒有新增機制,都是改用既有函式或把規則講清楚。
- 席報告與逐條重現:同一個資料夾(`r2-intake.md`)。

## 實作紀錄
