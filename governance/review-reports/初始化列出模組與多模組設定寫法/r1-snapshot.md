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
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/子資料夾裡的Gradle根_計劃]]"
---
# 初始化列出模組與多模組設定寫法_計劃

白話:前面幾批讓工具在多模組的 Android 專案上「跑得對」,但都有一個前提:專案的設定要寫對(每個模組各自的測試指令、平台根指到 Gradle 專案所在的資料夾)。現在 `lumos init` 產生的設定骨架只叫人填一個模組、不知道 Gradle 專案放在子資料夾;設定沒寫對時健檢也不講;手冊裡的範例都是單模組。這份計劃做四件事:初始化時列出專案裡有哪些模組、把「每個模組一條測試指令」那張表的骨架寫好等人填;Gradle 專案在子資料夾時骨架的平台根指過去;健檢對三種常見的沒寫對各講一句;手冊補多模組的寫法。最後在多模組實驗專案上把推送前每一道完整跑一次。這是 [[Projects/Android多模組支援總路線_計劃]] 第六批,也是最後一批。

## 名詞

- **設定骨架**:`lumos init` 在專案還沒有 `.lumos/config.json` 時替它產生的那一份。技術棧是照副檔名猜的,只有一種語言時用單平台寫法(`test_profile` 加 `test.run_cmd`),好幾種語言時用多平台寫法(`platforms.<平台>` 各有 `profile`、`root`、`run_cmd`)。已經有設定檔時 `lumos init` 不碰它。
- **平台根**:執行測試指令的那個資料夾。單平台寫法沒有地方寫它,一律是 repo 根;多平台寫法寫在 `platforms.<平台>.root`。
- **測試指令**:設定裡的 `run_cmd`,`{method}` 會換成測試名。Android 專案的骨架給的是 `./gradlew :YOUR_MODULE:testDebugUnitTest --tests '*{method}'`,`YOUR_MODULE` 是**佔位字**,要人換成實際的模組。
- **模組指令表**:`module_cmds`。鍵是模組資料夾(相對平台根、用 `/` 分隔、資料夾裡直接放著建置檔),值是那個模組的測試指令。單平台寫在 `test.module_cmds`,多平台寫在 `platforms.<平台>.module_cmds`。第一批做的,主說明在 [[Systems/test-profile-multiplatform]]。沒寫表時所有模組的測試都用同一條 `run_cmd` 跑。
- **建置檔**:`build.gradle.kts` 或 `build.gradle`。**設定檔**(這篇專指 Gradle 的):`settings.gradle.kts` 或 `settings.gradle`。
- **建置根**:直接放著 Gradle 設定檔的資料夾(設定檔要是一般檔、不是符號連結;`_gradle_has_settings` 判)。一個 Gradle 專案有一個;專案把建置邏輯拆成獨立的建置(常叫 `build-logic`)時,那個資料夾有自己的設定檔,也是一個建置根。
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
  - 多做「平台根指到子資料夾的建置根」與「健檢講三種沒寫對」:第四批後半留下的兩項。選指令那一處(擋 `test` 任務時頂層的 `test` 看平台根自己的建置)不改:平台根指對之後,它看的就是那個建置根,不需要跟著別的建置根。

## 現況

- `_init_config_skeleton(root)`:已有設定檔就不做事。只有一種語言(或第一名的檔數超過其餘總和三倍)時產單平台寫法,否則每種語言一個平台、`root` 一律 `"."`。測試指令由 `_init_run_cmd` 給:測試平台是 `kotlin-junit` 或 `java-junit` 而且 `_init_android_probe(root)` 說是 Android 專案時給帶佔位字的那一條,否則給 `./gradlew test --tests '*{method}'`。產了帶佔位字的指令時,最上面的說明欄(`_請先確認`)多接一句 `_ANDROID_SKELETON_NOTE`。
- `_init_android_probe(root)`:用 `_android_build_texts(root)` 讀 repo 根往下三層的建置檔文字,有 Android 字樣就算。不帶 `nested_roots`(那個參數只給 Android 現成檢查提醒用)。
- 設定載入 `load_platforms`:單平台寫法的平台根固定是 repo 根;最上層與平台段裡不認得的鍵(例:`_推測`、`_請先確認`)不讀。
- 健檢(程式裡是 `run_doctor`)的軟提醒段:每段一支回「要印的行」的函式(例:`_doctor_plan_sources_lines`),沒有行印綠勾,有行用 `warn_soft` 印、不計入問題數。段裡出例外時各段做法不一:查計劃依據來源那一段(S22)用 `warn_soft` 印例外的類別名與訊息,別的段有的印成綠勾的「跳過」、有的沒有接例外。
- 佔位字在程式裡只有事前檢查會認(〈名詞〉)。

## 範圍

1. 新增一支往下列出建置根與模組資料夾的函式(〈做法〉列模組)。
2. `lumos init` 的骨架:Android 專案而且模組資料夾有兩個以上時,多一個不生效的鍵放模組指令表的骨架,說明欄講怎麼搬、終端另印一行(〈做法〉骨架)。
3. `lumos init` 的骨架:repo 根不是 Gradle 專案、往下正好找到一個建置根時,`kotlin-junit` 與 `java-junit` 平台的平台根指到它,Android 判斷也改看它(〈做法〉平台根)。
4. 健檢多一段只提醒的「Android 測試設定」:佔位字沒換、平台根底下不是 Gradle 專案、多個模組有單元測試卻沒寫模組指令表(〈做法〉健檢)。
5. 手冊補多模組寫法、骨架說明的字、筆記同步(〈同步清單〉)。
6. 在多模組實驗專案的複本上實跑:初始化到健檢、手冊寫的規則檢查多模組寫法、推送前每一道;寫一篇 Verification。
7. 四篇問題單逐篇對〈什麼條件算修好〉,改狀態或補「還差什麼」。

## 做法

### 列模組(範圍 1)

新函式 `_gradle_tree_scan(root, max_depth=6, max_modules=200)`,回一個字典:

- `roots`:建置根的清單,每項是相對 `root` 的路徑(用 `/` 分隔;`root` 自己寫成 `"."`),照字串排序。
- `modules`:字典,鍵是建置根(同上寫法;`root` 自己不是建置根、而它底下有不屬於任何建置根的模組資料夾時,那些模組記在鍵 `"."` 底下),值是屬於它的模組資料夾清單,每項相對那個建置根、用 `/` 分隔、照字串排序。
- `truncated`:布林。模組資料夾總數超過 `max_modules` 時為真,清單只留照(建置根、路徑)排序的前 `max_modules` 個。

規則:

1. 用 `os.walk(root, followlinks=False)` 往下走;不進 `_stack_scan_skip` 認的資料夾(含 `build`、`node_modules`)與名字以 `.` 開頭的資料夾,不跟符號連結進資料夾。離 `root` 的層數到 `max_depth` 就不再往下(`root` 是第 0 層;第 `max_depth` 層的資料夾自己還會被看)。
2. 建置根:`_gradle_has_settings` 說有的資料夾。
3. 模組資料夾:`_gradle_has_build` 說有、自己不是建置根、而且不是 `root` 自己的資料夾(`root` 只有建置檔、沒有設定檔時也不列:它是根專案,不是模組)。它屬於往上最近的那個建置根;往上沒有建置根就屬於 `"."`。
4. 名字正好是 `buildSrc` 的資料夾與它底下全部不列(不當建置根、不當模組、不往下走):Gradle 把它當成特殊的獨立建置,它通常沒有設定檔,不排除的話會被當成一個叫 `buildSrc` 的模組。
5. 讀不了的資料夾(沒有權限)略過,不丟例外(`os.walk` 預設就略過)。`root` 不存在或不是資料夾時回空的結果(`roots` 空、`modules` 空、`truncated` 假)。

這支只看檔在不在,不讀檔的內容。它跟 `_android_build_texts` 是兩回事:那一支讀建置檔的文字來判是不是 Android,這一支列資料夾。

### 平台根(範圍 3)

`_init_config_skeleton` 對 `kotlin-junit`、`java-junit` 平台決定平台根,新函式 `_init_gradle_root(root, scan)` 回相對路徑:

- repo 根自己有設定檔或建置檔 → `"."`(跟現在相同,不看底下)。
- 否則 `scan["roots"]` 正好一個 → 那一個。
- 否則(零個,或兩個以上)→ `"."`。兩個以上時,說明欄多接一句(新常數 `_ANDROID_ROOTS_NOTE`):「往下找到 N 個 Gradle 專案(<候選,照字串排序,用頓號隔開>):工具不挑。要用其中一個,改用多平台寫法(platforms)、把那個平台的 root 指過去。」候選最多列五個,超過五個時在第五個後面接「等 N 個」(N 是總數)。

決定出來的平台根不是 `"."` 時:

- 多平台寫法:那個平台的 `root` 填它。
- 單平台寫法沒有地方寫平台根,所以骨架改用多平台寫法:`default_platform` 是那一個平台、`platforms` 只有它一段(`profile`、`root`、`run_cmd`、`_推測`),最上層照舊有 `symbol_profile`。`_推測` 的字照單平台原本那一句,後面接「;Gradle 專案在 <平台根>,所以用多平台寫法把 root 指過去」。
- Android 判斷改看平台根:`_init_android_probe(repo 根接上平台根)`。平台根是 `"."` 時跟現在逐字相同。

其他技術棧的平台(不是這兩個測試平台的)`root` 照舊是 `"."`。

### 骨架(範圍 2)

平台的測試指令是帶佔位字的那一條(也就是判成 Android)、而且 `scan["modules"]` 裡屬於平台根那個建置根的模組資料夾有兩個以上時:

- 骨架多一個鍵 `_module_cmds_骨架`:單平台寫法放最上層,多平台寫法放那個平台段裡。值是一個字典,鍵是各個模組資料夾(相對平台根,照字串排序),值一律是 `_ANDROID_SKELETON_RUN_CMD`。
- 這個鍵以底線開頭、載入時不讀,所以不生效。
- 說明欄多接一句(新常數 `_ANDROID_MODULES_NOTE`):「這個專案有 N 個模組資料夾,列在 `_module_cmds_骨架`:有測試的模組各搬一列到 `<表的位置>`,把 YOUR_MODULE 換成那個模組的 Gradle 路徑(多半是資料夾各段用冒號接起來,core/money 是 core:money;設定檔改過模組位置的照實際的填),純 Kotlin、Java 的模組任務改成 test;搬完把 `_module_cmds_骨架` 整個刪掉。」`<表的位置>` 單平台是 `test.module_cmds`,多平台是 `platforms.<平台>.module_cmds`。清單被截斷時再接「(模組超過 200 個,只列前 200 個)」。
- 終端在「設定骨架」那一行之後多印一行:`  ⚠ 多模組:找到 N 個模組資料夾,模組指令表的骨架在 <設定檔> 的 _module_cmds_骨架,照 _請先確認 的說明搬`。
- 只有一個模組資料夾、或不是 Android(純 JVM 的多模組專案,頂層的 `./gradlew test --tests` 本來就會跑所有模組)時不加鍵、不印那一行,骨架跟現在相同。

值不替人猜 Gradle 路徑:實驗專案就有資料夾 `payments/legacy-pay-impl` 而路徑是 `:legacy-pay` 的模組,猜的會錯;佔位字沒換掉時事前檢查與健檢(範圍 4)都會講。

### 健檢(範圍 4)

新的一段(段號用實作當下下一個空號),標題「Android 測試設定(提醒,不擋)」。新函式 `_doctor_android_setup_lines(repo_root)` 回要印的行;沒有行印綠勾「Android 測試設定沒有看到常見的漏寫」;專案沒有 `kotlin-junit`、`java-junit` 平台時整段印「不適用(沒有宣告 Kotlin、Java 的測試平台)」。照既有軟提醒段的寫法:不計入問題數、不寫帳;段裡出例外時照查計劃依據來源那一段(S22)的寫法,用 `warn_soft` 印例外的類別名與訊息(「這段跑到一半出錯,這次沒查完」),不印綠勾。

資料來源:`load_platforms(repo_root)`(丟 `ValueError` 時這段印一行「設定讀不了,這段沒查」、不重複印原因)。對每個測試平台是 `kotlin-junit` 或 `java-junit` 的平台,照下面順序各自判,每種最多一行:

- a. **佔位字沒換**:`run_cmd` 含 `YOUR_MODULE` → 「平台 <平台> 的 run_cmd 還留著 YOUR_MODULE 佔位:換成測試所在模組的 Gradle 路徑(設定鍵 <鍵>)」。模組指令表有值含 `YOUR_MODULE` → 「平台 <平台> 的 module_cmds 有 N 列還留著 YOUR_MODULE 佔位(<前三個鍵>…)」。兩種各一行。表載入有錯(平台資料帶 `module_cmds_error`)時不看表的值(載入時已經印過錯在哪)。
- b. **平台根不是 Gradle 專案**:`run_cmd` 裡有 `gradlew` 這個字、平台根資料夾存在、而平台根既沒有設定檔也沒有名叫 `gradlew` 的檔 → 「平台 <平台> 的根 <平台根> 底下沒有 settings.gradle(.kts) 也沒有 gradlew,測試指令會在這裡執行、跑不起來」;`_gradle_tree_scan(平台根)` 找到建置根時接「;往下找到的 Gradle 專案:<最多三個>,把 <root 的設定鍵> 指過去」。單平台寫法沒有 `root` 可改,接的是「;單平台寫法的平台根固定是專案根,改用多平台寫法(platforms)才能指定 root」。平台根資料夾不存在時不印(載入時已經警告過)。
- c. **多個模組有單元測試卻沒寫表**:b 沒有成立、平台沒有模組指令表也沒有表的載入錯誤、`_init_android_probe(平台根)` 說是 Android、而且 `_gradle_tree_scan(平台根)` 裡屬於平台根這個建置根的模組資料夾中,「`src` 底下有一個資料夾的名字被 `_srcset_name_kind` 分成本機測試」的有兩個以上 → 「平台 <平台> 有 N 個模組有單元測試資料夾(<前三個>…),沒寫 module_cmds:這些模組的測試都會用同一條 run_cmd 跑,指令裡寫的不是它的模組時跑不到;每個模組各寫一列(寫法見 lumos-project-notes 的 07-安裝維運)」。

每一行印之前照既有做法清控制字元、截長(`_esc_clean` 與 `_DOCTOR_LINE_MAX`);平台名、鍵、路徑來自設定檔與資料夾名,都當成外來文字處理。

c 只是提醒:工具不知道那幾個模組的測試會不會被綁成合約、被選擇點用到;專案確定只測一個模組時這一行會一直在。這個代價寫在〈實務隱患〉。

### 同步清單(範圍 5)

- `skills/kotlin-idioms/SKILL.md` 的 detekt 設定那一節:補「多模組」一段——各模組的報告怎麼併成一份(官方的合併任務)、基準檔兩種放法(每模組一份、根層共用一份)與各自的取捨、Android 模組用帶變體的基準檔任務。
- `skills/lumos-project-notes/commands/07-安裝維運.md`:補模組指令表的最小範例(單平台與多平台各一)、`lumos init` 會列模組;補 Kotlin 的整專案命令寫法(跑合併任務、把併好的報告放進 `{LINT_SARIF_DIR}`),以及 Android Lint 多模組(報告每模組一份、怎麼收進同一個資料夾)。實跑過的寫明哪天在哪個專案跑的;沒實跑成的寫明「沒實跑」。
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`:選擇點略過資料夾的例子補「每個模組的 `src/debug` 各列一項」。
- 效能結果資料夾與 Compose 指標的模組清單:`skills/lumos-android-evidence/SKILL.md` 現在只在講基準比對時提到結果資料夾,Compose 指標的設定寫在 `skills/lumos-project-notes/reference.md`。兩處各新增一小段多模組的設定範例(結果資料夾每個效能測試模組各列一項;Compose 指標每個用 Compose 的模組一筆),不是改既有範例。
- `scripts/lumos` 的 `_ANDROID_SKELETON_NOTE`:補一句「多個模組都有測試時另寫 module_cmds」。
- 圖譜:[[Systems/gradle模組認法]](新函式與它跟既有「往上找」的分工)、[[Systems/test-profile-multiplatform]](骨架會列模組、不生效的鍵)、[[Systems/lumos-cli-lifecycle]](初始化的平台根與骨架、健檢新段)。
- 總路線:根因七與第六批項目補完成說明。
- README 與其他說明檔:搜一次 `YOUR_MODULE`、`testDebugUnitTest`、`app/src`,只有單模組說法、又是在教人怎麼設定的地方補一句;純舉例的不動,實作紀錄逐處寫明。

## 不做

- 不執行 Gradle 來列模組、不解析設定檔的 include(〈為什麼〉PRIOR-ART ①)。
- 不替人填模組的 Gradle 路徑與任務名(〈做法〉骨架末段)。
- 不把骨架的表寫成生效的鍵(〈需求原話〉第一個差別)。
- 已經有設定檔的專案,`lumos init` 照舊不碰;不新增「重新列一次模組」的指令。既有專案由健檢的 c 那一行點名模組,照手冊自己寫表。
- 找到兩個以上建置根時不替人挑平台根。
- 健檢這一段不擋、不算進問題數:a 在真的要跑殺傷力時已經有事前檢查擋;b、c 是推測(專案可能用別的方式跑測試),擋會誤傷。
- 不替專案產生 detekt、Android Lint 的 Gradle 設定,不新增 Kotlin 的「改到的檔有沒有被整專案命令涵蓋」清單(那是 [[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]] 還開著的第三件,留在那篇)。
- 不改擋 `test` 任務時頂層 `test` 看哪裡(〈需求原話〉第二個差別)。
- 不改合約測試閘與規格閘遇到佔位字時的訊息:那兩條路沒有事前檢查,Gradle 的錯誤訊息已點名 `YOUR_MODULE`;健檢的 a 補上「收工時看得到」。
- 純 JVM 的多模組專案不列骨架(〈做法〉骨架)。
- ktlint 的多模組寫法不寫進手冊:官方說明頁這次兩度打不開,沒有核對到的依據。
- 舊否決比對(2026-12-19 讀 `lumos rejections`):兩筆相關,都跟這份一致——「工具推模組與任務名」被否決過(任務每模組、每 flavor 各一條,會猜錯),這份照舊不猜、只列資料夾;「init 自動寫規則檢查的宣告檔」被否決過(工具沒裝時健檢會一直唸),這份只在手冊寫怎麼設定、不替專案寫。

## 驗收條款

- [S1] 當給 `_gradle_tree_scan` 預期值表 S1 各列的資料夾樹時,它 應 回表列的建置根、模組清單與截斷旗標 [test:t_gradle_tree_scan] [scope:1]
- [S2] 當 `lumos init` 在預期值表 S2 各列的專案(還沒有設定檔)產生骨架時,設定檔的內容與終端印的行 應 照表(Android 多模組多出不生效的鍵、說明與一行提示;單一模組、純 JVM 多模組 不應 多出) [test:t_init_android_module_skeleton] [scope:2]
- [S3] 當 `lumos init` 在預期值表 S3 各列的專案產生骨架時,平台根與寫法 應 照表(repo 根是 Gradle 專案時不變;往下正好一個建置根時指過去;零個或多個時是專案根,多個時說明列出候選) [test:t_init_android_module_skeleton] [scope:3]
- [S4] 當用 `load_platforms` 載入 S2、S3 各列產生的骨架時,載入 應 成功,而且帶 `_module_cmds_骨架` 的骨架載入結果 應 跟拿掉那個鍵之後相同(沒有 `module_cmds`、沒有 `derived`、沒有錯誤) [test:t_init_android_module_skeleton] [scope:2,3]
- [S5] 當給 `_doctor_android_setup_lines` 預期值表 S5 各列的專案時,它 應 回表列的行(每種情形各自成立時印、不成立時不印;沒有 Kotlin、Java 測試平台時回不適用的標記) [test:t_doctor_android_setup] [scope:4]
- [S6] 當 `lumos doctor` 在預期值表 S6 的專案跑時,新的那一段 應 印出、有行時 不應 讓問題數增加或離開碼改變 [test:t_doctor_android_setup] [scope:4]
- [S7] 當既有的初始化測試再跑一次時,結果 應 跟改之前相同 [test:t_init_android_run_cmd] [keeps] [scope:2,3]
- [S8] 當既有的設定骨架測試再跑一次時,結果 應 跟改之前相同 [test:t_init_writes_config_skeleton] [keeps] [scope:2,3]
- [S9] 當實作完成後逐項打開〈同步清單〉列的各處時,每一處 應 有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 [manual:逐項打開同步清單核對,結果寫進實作紀錄] [scope:5]
- [S10] 當用改之後的工具照預期值表 S10 各列在多模組實驗專案的複本上實跑時,結果 應 跟表相同 [manual:照預期值表 S10 各列在實驗專案的複本上實跑,結果寫進一篇 Verification] [scope:6]
- [S11] 當四篇問題單逐篇對〈什麼條件算修好〉之後,每篇 應 改成已解決,或在篇內寫明還差哪幾件與回頭條件 [manual:逐篇打開核對,結果寫進實作紀錄] [scope:7]

S1 到 S6 綁的三支測試(`t_gradle_tree_scan`、`t_init_android_module_skeleton`、`t_doctor_android_setup`)都是這次新增的;S7、S8 綁的是既有測試。

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 根有 `settings.gradle.kts` 與 `build.gradle.kts`;`app/build.gradle.kts`、`core/money/build.gradle.kts`、`feature/checkout/impl/build.gradle.kts`;`core/`、`feature/`、`feature/checkout/` 沒有建置檔 | `roots` 是 `["."]`;`modules["."]` 是 `["app", "core/money", "feature/checkout/impl"]`;`truncated` 假 | 〈列模組〉規則 2、3:根是建置根不列成模組;沒有建置檔的中間資料夾不列 |
| S1 | 同上,另有 `build-logic/settings.gradle.kts`、`build-logic/convention/build.gradle.kts` | `roots` 是 `[".", "build-logic"]`;`modules["."]` 不變;`modules["build-logic"]` 是 `["convention"]` | 規則 3:模組屬於往上最近的建置根;〈為什麼〉PRIOR-ART ② |
| S1 | 同第一列,另有 `buildSrc/build.gradle.kts`、`buildSrc/sub/build.gradle.kts` | 跟第一列相同(`buildSrc` 與它底下都不出現) | 〈列模組〉規則 4:buildSrc 整個不列 |
| S1 | 根沒有設定檔也沒有建置檔;`android/settings.gradle`、`android/app/build.gradle`、`android/lib/build.gradle`;`web/package.json` | `roots` 是 `["android"]`;`modules` 是 `{"android": ["app", "lib"]}` | 規則 2、3;模組路徑相對它的建置根 |
| S1 | 根沒有設定檔;`a/build.gradle`、`b/build.gradle`(整棵樹沒有設定檔) | `roots` 空;`modules` 是 `{".": ["a", "b"]}` | 規則 3 末句 |
| S1 | 根有 `build.gradle` 但沒有設定檔;`sub/settings.gradle`、`sub/m/build.gradle`;`x/build.gradle` | `roots` 是 `["sub"]`;`modules` 是 `{".": ["x"], "sub": ["m"]}`(根自己不列成模組) | 〈列模組〉規則 3:`root` 自己不列 |
| S1 | 根有設定檔;`app/build.gradle`;`app/build/x/build.gradle`、`node_modules/m/build.gradle`、`.hidden/build.gradle` | `modules["."]` 是 `["app"]` | 規則 1:不進略過名單與點開頭的資料夾 |
| S1 | 根有設定檔;`real/build.gradle`;`link` 是指到 `real` 的符號連結 | `modules["."]` 是 `["real"]` | 規則 1:不跟符號連結進資料夾 |
| S1 | 根有設定檔;`sub/settings.gradle` 是指到別的檔的符號連結,`sub/build.gradle` 是一般檔 | `roots` 是 `["."]`;`modules["."]` 是 `["sub"]` | 〈名詞〉建置根:設定檔要是一般檔、不是符號連結 |
| S1 | 根有設定檔;`d1/d2/d3/d4/d5/d6/build.gradle` 與 `d1/d2/d3/d4/d5/d6/d7/build.gradle` | `modules["."]` 是 `["d1/d2/d3/d4/d5/d6"]`(第 6 層看、第 7 層不走) | 規則 1:層數上限 |
| S1 | 根有設定檔;`m000` 到 `m204` 共 205 個資料夾各有 `build.gradle`,`max_modules` 用預設 | `modules["."]` 是 `m000` 到 `m199` 共 200 個;`truncated` 真 | 回傳值的 `truncated` |
| S1 | `root` 不存在;`root` 是一般檔 | `roots` 空、`modules` 空、`truncated` 假,不丟例外(各一列) | 〈列模組〉規則 5:不存在或不是資料夾回空的結果 |
| S1 | 根有設定檔;`m/build.gradle` 是資料夾(不是檔) | `modules` 是空字典 | 〈名詞〉模組資料夾:`_gradle_has_build` 要一般檔 |
| S2 | 只有 Kotlin 檔;根有設定檔,根的建置檔含 `com.android.application`;模組資料夾 `app`、`core/money`、`feature/checkout/impl` | 單平台寫法;`test.run_cmd` 是帶佔位字的那一條;最上層多 `_module_cmds_骨架`,鍵依序 `app`、`core/money`、`feature/checkout/impl`,值都是帶佔位字的那一條;`_請先確認` 含「有 3 個模組資料夾」與 `test.module_cmds`;終端多一行含「多模組:找到 3 個模組資料夾」 | 〈骨架〉前四點:多一個鍵、說明欄多一句、終端多一行 |
| S2 | 同上但只有模組資料夾 `app` | 沒有 `_module_cmds_骨架`;`_請先確認` 不含「模組資料夾」;終端沒有「多模組」那一行;其餘跟改之前相同 | 〈骨架〉末點 |
| S2 | 只有 Kotlin 檔;根有設定檔;建置檔都沒有 Android 字樣;模組資料夾 `a`、`b` | `test.run_cmd` 是 `./gradlew test --tests '*{method}'`;沒有 `_module_cmds_骨架` | 〈骨架〉末點:純 JVM 不列 |
| S2 | 同第一列,另有 `build-logic/settings.gradle.kts` 與 `build-logic/convention/build.gradle.kts` | `_module_cmds_骨架` 的鍵跟第一列相同(沒有 `build-logic`、沒有 `convention`) | 〈骨架〉:只列屬於平台根那個建置根的 |
| S2 | Kotlin 檔與 TypeScript 檔數量相近(走多平台寫法);根是 Android 的 Gradle 專案,模組資料夾 `app`、`lib` | `platforms.kotlin` 段裡多 `_module_cmds_骨架`(鍵 `app`、`lib`);最上層沒有這個鍵;`_請先確認` 含 `platforms.kotlin.module_cmds` | 〈骨架〉:多平台寫法放平台段裡 |
| S2 | 第一列的專案,模組資料夾共 205 個 | `_module_cmds_骨架` 有 200 個鍵;`_請先確認` 含「只列前 200 個」 | 〈骨架〉說明欄末句 |
| S2 | 第一列的專案,但已經有 `.lumos/config.json` | 設定檔內容不變、不印「多模組」那一行 | 〈現況〉:已有設定檔不做事;〈不做〉 |
| S3 | 只有 Kotlin 檔;根有設定檔(Android) | 單平台寫法、沒有 `platforms`(跟改之前相同) | 〈平台根〉第一點 |
| S3 | 只有 Kotlin 檔;根沒有設定檔與建置檔;`android/settings.gradle.kts`,`android/app/build.gradle.kts` 含 `com.android.application`,`android/lib/build.gradle.kts` | 多平台寫法(改之前是單平台寫法、測試指令已經是帶佔位字的那一條,只有平台根不對):`default_platform` 是 `kotlin`;`platforms.kotlin.root` 是 `android`、`run_cmd` 是帶佔位字的那一條、`_推測` 含「Gradle 專案在 android」;`platforms.kotlin._module_cmds_骨架` 的鍵是 `app`、`lib`;最上層有 `symbol_profile` | 〈平台根〉第二點與「不是 `.` 時」;Android 判斷改看平台根 |
| S3 | Kotlin 與 TypeScript 檔數量相近;根沒有 Gradle 檔;`apps/mobile/android/settings.gradle` 與 `apps/mobile/android/app/build.gradle`(Android) | `platforms.kotlin.root` 是 `apps/mobile/android`、`run_cmd` 是帶佔位字的那一條(改之前讀不到第四層的建置檔,給的是 `./gradlew test --tests '*{method}'`);TypeScript 那個平台的 `root` 是 `.` | 〈平台根〉;只有一個模組資料夾,不列骨架 |
| S3 | 只有 Kotlin 檔;根沒有 Gradle 檔;`a/settings.gradle`、`b/settings.gradle` 各一個建置根 | 單平台寫法(平台根是專案根);`_請先確認` 含「找到 2 個 Gradle 專案」與 `a`、`b` | 〈平台根〉第三點 |
| S3 | 只有 Kotlin 檔;整個專案沒有任何 Gradle 檔 | 跟改之前相同(單平台、`./gradlew test --tests '*{method}'`) | 〈平台根〉第三點:零個 |
| S3 | 只有 Kotlin 檔;根有建置檔但沒有設定檔;`sub/settings.gradle` | 單平台寫法(根自己有建置檔就不看底下) | 〈平台根〉第一點 |
| S4 | S2 第一列產出的骨架(帶 `_module_cmds_骨架`)與拿掉那個鍵的同一份,各自用 `load_platforms` 載入 | 兩次都不丟例外;兩次回傳的平台資料相同,都沒有 `module_cmds`、`module_cmds_error`,最上層都沒有 `derived` | 〈骨架〉第二點:底線開頭的鍵載入時不讀、不生效 |
| S4 | S3 第二列產出的骨架(多平台寫法、`root` 是 `android`、平台段裡帶 `_module_cmds_骨架`),同上兩次載入 | 兩次都不丟例外、回傳相同;`multiplatform` 為真、Kotlin 平台的根是專案根接上 `android` | 〈平台根〉「不是 `.` 時」;〈骨架〉第二點 |
| S5 | 沒有設定檔;或設定是 C# 單平台 | 不適用的標記 | 〈健檢〉第一段 |
| S5 | 單平台 `kotlin-junit`,`run_cmd` 是帶佔位字的那一條,根有設定檔與 `gradlew`,只有一個模組資料夾 | 一行,含「run_cmd 還留著 YOUR_MODULE 佔位」與 `test.run_cmd` | 〈健檢〉a:run_cmd 含佔位字 |
| S5 | 根有設定檔與 `gradlew`,四個模組資料夾 `app`、`core/money`、`feature/checkout/impl`、`lib` 都有建置檔;`run_cmd` 已填好;`test.module_cmds` 四列(鍵是這四個資料夾)裡 `core/money`、`feature/checkout/impl`、`lib` 三列的值含 `YOUR_MODULE` | 一行,含「module_cmds 有 3 列還留著 YOUR_MODULE 佔位」與照鍵排序的前三個鍵 | 〈健檢〉a:模組指令表的值含佔位字 |
| S5 | 單平台,`run_cmd` 是 `./gradlew :app:testDebugUnitTest --tests '*{method}'`;根沒有設定檔也沒有 `gradlew`;`android/settings.gradle` 存在 | 一行,含「沒有 settings.gradle(.kts) 也沒有 gradlew」「android」「改用多平台寫法」;不印 c | b:單平台;c 的前提是 b 沒成立 |
| S5 | 多平台,`platforms.kotlin.root` 是 `.`,其餘同上 | 一行,含「platforms.kotlin.root」 | b:多平台 |
| S5 | 多平台,`platforms.kotlin.root` 是 `android`(有設定檔與 `gradlew`) | 沒有 b 那一行 | b 不成立 |
| S5 | 平台根有 `gradlew` 但沒有設定檔 | 沒有 b 那一行 | b:兩樣都沒有才印 |
| S5 | `run_cmd` 是 `mvn -q test -Dtest={method}`,根沒有任何 Gradle 檔 | 沒有 b 那一行 | b:指令裡要有 `gradlew` |
| S5 | 單平台、Android、`run_cmd` 已填好、沒有 `module_cmds`;`app/src/test`、`core/money/src/test`、`feature/checkout/impl/src/testDebug` 都是資料夾 | 一行,含「有 3 個模組有單元測試資料夾」與 `app`、`core/money`、`feature/checkout/impl` | 〈健檢〉c:多個模組有單元測試卻沒寫表 |
| S5 | 同上但只有 `app` 有 `src/test`,另兩個只有 `src/main` 與 `src/androidTest` | 沒有 c 那一行 | c:本機測試的資料夾才算,裝置測試不算 |
| S5 | 同 c 成立那一列,但已寫 `test.module_cmds`(一列,合法) | 沒有 c 那一行 | c:有表就不印 |
| S5 | 同 c 成立那一列,但建置檔沒有 Android 字樣(純 JVM) | 沒有 c 那一行 | c:要是 Android |
| S5 | 同 c 成立那一列,`test.module_cmds` 的鍵寫錯(載入記 `module_cmds_error`) | 沒有 c 那一行、也沒有 a 的表那一行 | a、c:表載入有錯時不看 |
| S5 | 設定檔的 `platforms` 缺 `default_platform` 而平台有兩個(`load_platforms` 丟 `ValueError`) | 一行「設定讀不了,這段沒查」 | 〈健檢〉資料來源 |
| S5 | 平台名含終端控制字元(`\x1b[31m`)而且 a 成立 | 印出的行不含 `\x1b` | 〈健檢〉末段:外來文字清控制字元 |
| S6 | S5「c 成立」那個專案,有一個最小的圖譜,跑 `lumos doctor` | 輸出有「Android 測試設定」段與 c 那一行;問題數與離開碼跟「把設定改成有表」之後那次相同 | 〈健檢〉:不計入問題數 |
| S9 | 實作完成後打開〈同步清單〉每一點列的檔或筆記 | 每一點在實作紀錄有一行:改了什麼,或為什麼不用改 | 〈同步清單〉全部各點 |
| S10 | 實驗專案的複本(沒有設定檔)跑 `lumos init` | 單平台寫法;`_module_cmds_骨架` 的鍵正好是 `app`、`core/money`、`feature/checkout/impl`、`payments/legacy-pay-impl`;沒有 `build-logic` 底下的資料夾 | 〈名詞〉多模組實驗專案;S2 |
| S10 | 接著跑 `lumos doctor` | 新段印 a(run_cmd 佔位)與 c(模組數照實驗專案實際有單元測試資料夾的模組數) | 條款 S5 的 a 與 c 在真專案上成立 |
| S10 | 照說明把四個模組搬成 `test.module_cmds`(`:app:testDebugUnitTest`、`:core:money:test`、`:feature:checkout:impl:testDebugUnitTest`、`:legacy-pay:testDebugUnitTest`)、填好 `run_cmd`、刪掉骨架鍵,再跑 `lumos doctor` | 新段印綠勾 | S5;第五批實驗專案實跑用的同一組指令 |
| S10 | 把複本整個放進一個新 git 專案的 `android/` 底下(根另放一支 `.ts` 檔讓它不是單一語言也可以,只放 Kotlin 也可以,兩種各跑一次)跑 `lumos init` | Kotlin 平台的 `root` 是 `android`、測試指令帶佔位字、骨架鍵同第一列 | 條款 S3:往下正好一個建置根時平台根指過去 |
| S10 | 在填好設定的複本上開一條分支,同時改 `core/money` 與 `feature/checkout/impl` 各一支正式碼與測試,接上本機的空白遠端、裝好推送前的掛鉤,照流程推送 | 推送前每一道都有結論(不是因為設定而整道跳過),點名模組的那幾道點到的正好是改到的兩個模組;逐道的結論抄進 Verification | 總路線第六批原話「把推送前每一道完整跑一次」 |
| S10 | 在複本上照手冊新寫的 detekt 多模組寫法設定(合併任務、整專案命令),故意在兩個模組各放一處會被報的寫法,跑 `lumos lint-new` | 兩個模組的告警都被報出來;下載不到外掛而跑不成時,Verification 與手冊寫明「沒實跑」 | 〈同步清單〉第二點;detekt 官方合併任務 |
| S11 | 四篇問題單:〈多模組專案只能設一條測試指令〉〈設計審鏡頭與接手視圖只認固定開頭的路徑〉〈多模組專案設定只列一個模組時別的模組安靜漏掉〉〈模組指令表罕見檔案系統狀態的訊息與索引缺口〉,逐篇打開讀〈什麼條件算修好〉 | 每篇在實作紀錄有一行結論;已全部做到的狀態是已解決,還差的在篇內列出差哪幾件並有帶日期的回頭條件 | 總路線第六批原話:「四篇 Issue 逐篇對〈什麼條件算修好〉」 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 列模組用走訪檔案樹比對檔名,不執行 Gradle | Renovate:預設用檔名樣式找 Gradle 檔,明寫不呼叫 Gradle 來取相依清單;Gradle 官方:子專案由設定檔宣告(要準確清單得跑設定階段) | https://docs.renovatebot.com/modules/manager/gradle/ ;https://docs.gradle.org/current/userguide/multi_project_builds.html |
| 模組=直接放著建置檔的資料夾 | 工具既有的認法(模組指令表的鍵、往上找模組都用它) | [[Systems/gradle模組認法]];`scripts/lumos` 的 `_gradle_has_build` |
| 有自己設定檔的資料夾另算一個建置根,模組不列進主專案 | Gradle 官方:被包含的建置有自己的設定檔、各自獨立設定 | https://docs.gradle.org/current/userguide/composite_builds.html |
| `buildSrc` 整個不列 | Gradle 官方複合建置頁把 `buildSrc` 與被包含的建置邏輯並列為同一種概念;實測待補:實驗專案沒有 `buildSrc`,用假專案測 | https://docs.gradle.org/current/userguide/composite_builds.html ;`scripts/test_lumos.py` 的 `t_gradle_tree_scan`(新增) |
| 骨架的表放不生效的鍵、值留佔位字 | 使用者裁(總路線第六批:只列資料夾,任務名留給人填);實驗專案有資料夾與 Gradle 路徑不同的模組;程式現況:載入時不讀底線開頭的鍵(`_推測`、`_請先確認` 是先例) | [[Projects/Android多模組支援總路線_計劃]];實測 2026-12-19:讀 `~/harness/lumos-android-lab-multimodule` 的 `settings.gradle.kts`(`:legacy-pay` 指到 `payments/legacy-pay-impl`);`scripts/lumos` 的 `_init_config_skeleton` |
| 平台根指到唯一的建置根、要用多平台寫法 | 程式現況:單平台寫法的平台根固定是專案根(`load_platforms`);第四批後半留下的項目 | `scripts/lumos` 的 `load_platforms`;[[Projects/子資料夾裡的Gradle根_計劃]] |
| 健檢新段只提醒、不計入問題數 | 工具既有做法:健檢的軟提醒段(回行的函式加 `warn_soft`) | `scripts/lumos` 的 `_doctor_plan_sources_lines` |
| 健檢 c 用「本機測試的原始碼集資料夾」判模組有沒有單元測試 | 工具既有的分類(第二批統一的原始碼集名字規則) | `scripts/lumos` 的 `_srcset_name_kind`;[[Projects/原始碼集分類統一判測試_計劃]] |
| 手冊:detekt 各模組報告用官方合併任務併成一份 | detekt 官方:機器讀的報告格式支援合併,目前是 Checkstyle 與 SARIF,任務型別 `ReportMergeTask`,要 Gradle 7.4 以上 | https://detekt.dev/docs/introduction/reporting |
| 手冊:基準檔兩種放法 | detekt 官方:基準檔任務每個 Gradle 模組產一份;多模組不想這樣時自己寫一個根層任務共用一份;Android 另有帶變體的基準檔任務 | https://detekt.dev/docs/introduction/baseline ;https://detekt.dev/docs/gettingstarted/gradle |
| 手冊:Android Lint 多模組 | Android 官方:`checkDependencies` 讓 lint 連相依一起查、建議用在 App 帶函式庫相依的專案;報告寫在各模組的建置資料夾;DSL 有 `sarifReport` 與 `sarifOutput` | https://developer.android.com/studio/write/lint ;https://developer.android.com/reference/tools/gradle-api/8.3/com/android/build/api/dsl/Lint |
| 推送前每一道在實驗專案完整跑一次 | 使用者裁(總路線第六批原話) | [[Projects/Android多模組支援總路線_計劃]] |

## 回退

- 怎麼退:整個提交 revert。不改任何帳或紀錄的格式;已經產出的骨架裡多的那個鍵不生效,留著不影響。
- 升版的副作用:新專案第一次 `lumos init` 時,Android 多模組的骨架多一個鍵與一句說明、終端多一行;Gradle 專案在子資料夾的,骨架從單平台寫法變成多平台寫法。既有專案的健檢多一段,設定沒寫對時多一到三行提醒(不影響離開碼)。
- 什麼時候退:骨架載入失敗或載入結果因為新的鍵而不同;repo 根就是 Gradle 專案的骨架跟改之前不同;健檢新段讓問題數或離開碼改變、或在沒有 Kotlin、Java 平台的專案印出提醒。

## 實務隱患

- 健檢的 c 是推測:專案確定只有一個模組的測試會被工具用到時,這一行會一直在、沒有關掉的方法。代價是每次健檢多一行;寫一列模組指令表(那個模組自己的指令)就不再印。
- REVISIT:2027-03-31 看有沒有消費專案回報健檢「Android 測試設定」那一段的 c 是多餘的;有就加免除的寫法或拿掉 c。
- 列模組靠「資料夾裡有建置檔」:設定檔沒有 include 的殘留資料夾(有建置檔但不在專案裡)會被列進骨架。骨架本來就要人逐列確認、不要的刪掉;健檢的 c 另要求那個資料夾有單元測試資料夾。
- 模組用設定檔改過位置時,骨架的鍵(資料夾)是對的,值的 Gradle 路徑要人照實際的填;說明欄有寫。填錯時 Gradle 會回報找不到專案,是有聲的。
- 走訪整棵樹的成本:`lumos init` 本來就為了數副檔名走過一次整棵樹,多一次同量級;健檢只在專案宣告了 Kotlin、Java 測試平台時才走,而且從平台根走、不進 `build` 與 `node_modules`。大型專案(四百個模組)實作時量一次,寫進實作紀錄。
- 層數上限 6 與模組上限 200 是定出來的,不是量出來的:公開的大型多模組專案模組路徑多半在三層以內。超過上限的模組不會出現在骨架(截斷時說明欄會講;超過層數的不講)。
- 手冊的規則檢查多模組寫法依官方文件,但 detekt 的合併任務在 1.x 與 2.x 的套件名不同(官方頁現在寫的是 2.x 的名字);手冊要寫明核對的是哪一版、在實驗專案實跑的是哪一版。
- 已排除:金流:只產生設定骨架、印提醒與改說明文件,不碰付款或金額的程式。
- 已排除:對外送出:沒有任何對外呼叫或通知。
- 已排除:不可逆:只在沒有設定檔時寫一份新的設定骨架(既有行為),健檢只讀。
- 守衛面:不放寬任何既有的擋。骨架多的鍵不生效;健檢新段只提醒。間接影響:平台根指對之後,原本一定跑不起來的測試指令變成跑得起來,合約測試閘與殺傷力驗證在這種專案上從「一律失敗」變成真的會判。

## 審計修正紀錄

## 實作紀錄
