---
type: project
status: doing
created: 2026-12-18
updated: 2026-12-18
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/android-e2e-acceptance
  - Systems/gradle模組認法
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/多模組設定漏列模組要講_計劃]]"
  - "[[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]]"
---
# 影響全部的建置檔改了要講_計劃

白話:Android 專案裡有幾支檔不屬於任何一個模組,卻決定每個模組怎麼建出來——根目錄的建置檔、設定檔、版本目錄、共用的建置邏輯。現在改了這些檔,推送前的實機驗收那道判「不用驗」、一個字都不講。這份計劃讓那道在改到這類檔的當下擋下來點名,要人明講「這支檔改了要重驗」或「這支檔不影響 App」。這是 [[Projects/Android多模組支援總路線_計劃]] 第四批的前半(根因六);後半(驗收素材、截圖基準、Android 偵測、版本目錄以哪個根為準,根因七)另開一份。

## 名詞

- **實機驗收那道、e2e 段、app_dirs、non_app_dirs、指紋、分岔點、被推送提交**:照 [[Projects/多模組設定漏列模組要講_計劃]]〈名詞〉。一句話:推送前那道靠 `.lumos/macrobench.json` 的 `e2e.app_dirs` 算內容指紋,指紋跟分岔點一樣就判不用驗;`non_app_dirs` 是「這些不進 App、改了不用驗」的免除清單。
- **模組**:自己有 Gradle 建置檔(`build.gradle.kts` 或 `build.gradle`)的資料夾;一支檔的模組是往上最近一層有建置檔的資料夾,不含 git 根(`_gradle_module_of`,主說明在 [[Systems/gradle模組認法]])。這是全工具共用的認法,這份不改它。
- **模組資料夾(只在實機驗收那道)**:有建置檔的資料夾,加上 git 根以外的每一個建置根。那道算「一支檔歸哪個模組」時用這個比較寬的集合,所以結果欄位 `uncovered_modules` 會出現沒有建置檔的資料夾(`buildSrc`、只有設定檔的 `tools/gen`)。工具別處(新增告警閘的摘要、選指令)照舊只認有建置檔的資料夾,不跟:那些地方是挑指令與報告用的,不是守衛,沒有建置檔的資料夾在那裡本來就沒有指令可挑。
- **建置根**:Gradle 一次建置的最上層資料夾。三種:git 根(一律算);直接放著 `settings.gradle.kts`、`settings.gradle` 的資料夾(Gradle 官方:設定檔所在的資料夾就是一次建置的根;被併入的另一個建置也要有自己的設定檔);名字正好叫 `buildSrc`、上一層是建置根的資料夾(Gradle 官方:建置根底下的 `buildSrc` 由 Gradle 自動當成一個併入的建置)。只看檔在不在、資料夾叫什麼,不讀內容。
- **帶 App 的建置根**:git 根;或 `app_dirs` 有任何一項等於它、在它底下、或包住它的建置根。其餘是**不帶 App 的建置根**(獨立的後端專案、`build-logic`、`buildSrc` 這類)。兩種都是模組資料夾;差別只在「直接歸它的建置類檔」:帶 App 的算全域建置檔(要逐檔歸類),不帶 App 的跟它底下別的檔一樣照模組的規則(資料夾一行就能歸類)。
- **建置類檔名**:只看路徑最後一段與上一層資料夾名,符合下面任一條——結尾是 `.gradle` 或 `.gradle.kts`;正好是 `gradle.properties`;正好是 `gradle-wrapper.properties`;結尾是 `.versions.toml`;副檔名是 `.toml` 而且上一層資料夾正好叫 `gradle`。比對區分大小寫。兩個設定檔名抽成一個常數 `_GRADLE_SETTINGS_NAMES`(放在 `_KT_BUILD_FILES` 旁邊),既有的 `_ANDROID_SCAN_NAMES` 改成從它組出來,這份也用它,不另寫一份名單;守衛測試釘住 `_GRADLE_BUILD_NAMES` 與 `_GRADLE_SETTINGS_NAMES` 的每個名字都被這五條認成建置類。
- **全域建置檔**:檔名是建置類、在被推送提交裡還存在,它最近的建置根是帶 App 的,而且它直接歸那個建置根(用模組資料夾算出來的模組就是那個建置根;建置根是 git 根時則是算不出模組)。例:git 根的 `build.gradle.kts`、`settings.gradle.kts`、`gradle.properties`、`gradle/libs.versions.toml`、`gradle/wrapper/gradle-wrapper.properties`;Gradle 專案放在 `android/`、`app_dirs` 列了 `android/app` 時的 `android/settings.gradle.kts`、`android/gradle/libs.versions.toml`。不是全域建置檔的:模組自己的建置檔(`core/money/build.gradle.kts`,歸那個模組);不帶 App 的建置根裡的建置檔(`build-logic/settings.gradle.kts`、`buildSrc/build.gradle.kts`、`server/gradle.properties`,歸那個建置根這個模組)。
- **判定結果的欄位**:那道的判定結果是一個物件(`_e2e_gate_out` 組的),擋下時帶 `gate_code`(擋下種類的代碼,會寫進治理帳)、`uncovered_modules`(沒涵蓋的模組資料夾清單);這份新增 `uncovered_build_files`(沒涵蓋的全域建置檔清單,完整、排序)與 `gate_classes`(這一擋擋下時一律帶,列出這次擋下的全部類別,單類也帶)。
- **治理帳、實作紀錄**:治理帳是工具自己記事件的檔(`docs/.governance-log.jsonl`),每次擋下記一筆;實作紀錄是這份計劃最後的〈實作紀錄〉節,實作完才寫。
- **buildSrc**:Gradle 固定認的資料夾名,放在建置根底下,裡面的程式會編進每一支建置腳本;它自己的建置檔、設定檔都可有可無。只認路徑裡不是最後一段、正好叫 `buildSrc`(區分大小寫)的那一段。

## 為什麼

多模組專案裡,版本目錄升一個函式庫、根建置檔換一個外掛版本、共用的建置邏輯改一個編譯選項,每個模組編出來的東西都可能不一樣,但這些檔不在任何模組裡。實機驗收那道的指紋只看 `app_dirs`,另一道「改到沒涵蓋的模組就擋」只看屬於某個模組的檔,兩道都碰不到它們,結果是判不用驗([[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]] 留下的那一項;總路線的根因六)。另外兩個相鄰的洞:

- Gradle 專案放在子資料夾(例 `android/`)、而且那一層自己有建置檔時,那一層的設定檔、版本目錄會被當成「模組 `android`」的檔擋下(那一層只有設定檔、沒有建置檔時則是不屬於任何模組、不出聲),而擋下訊息把建置邏輯歸在「不進 App、加進免除清單」那一邊;照做就是把整個建置根的建置檔一次免除。
- `buildSrc` 沒有自己的建置檔時,裡面的程式不屬於任何模組,改了不出聲。

PRIOR-ART: 最小解在工具裡既有的那一道「改到沒涵蓋的模組就擋、要人歸到要驗或免除」([[Projects/多模組設定漏列模組要講_計劃]]);這份照同一個形狀多認一類檔,不改指紋格式、不加設定鍵。業界(2026-12-18 查):Dropbox 的受影響模組偵測用兩張專案明列的清單——「改了就算所有模組受影響的路徑」與「忽略的檔」(https://github.com/dropbox/AffectedModuleDetector);Android 官方那一版把對不到任何專案的改動一律當成全部受影響(https://android.googlesource.com/platform/frameworks/support/+/androidx-main/buildSrc/private/src/main/kotlin/androidx/build/dependencyTracker/AffectedModuleDetector.kt)。採 Dropbox 的形狀(兩張明列清單正好對上既有的 `app_dirs` 與 `non_app_dirs`),加上官方版的安全方向(沒列的不放行,擋下要人歸類)。不採「自動把這類檔算進指紋」:指紋範圍的判斷是三處共用、只看路徑的一支函式,要知道一支檔屬不屬於模組得查提交樹,會把樹查詢帶進三處;而且免除清單現在不算進設定比對,前提是它不縮小任何原本要驗的範圍,一旦拿它扣掉隱含範圍這個前提就不成立。不採「所有不屬於模組的檔都擋」:說明檔、文件資料夾每次推送都會被擋。

RETIRE-IF: 連續六個月治理帳裡沒有任何一筆 `gate_classes` 含 `uncovered-build-file` 的紀錄,而且消費專案的 `app_dirs` 都已列了自己的全域建置檔,就把這一類併回既有文件「要人自己列」的做法;或 2027-03-31 那次回頭看(〈實務隱患〉REVISIT)人工抽看消費專案的設定,被擋下的全域建置檔多數最後被寫進免除清單,就重看建置類檔名那張清單(歸類結果帳上不記,只能人工抽看)。

## 需求原話

- 使用者 2026-12-15:「多模組這件事排進項目裡，大型專案應該都是多模組的架構」。
- 總路線〈待使用者裁決〉第 2 件(使用者裁:四件都照建議):「根目錄的 Gradle 檔與建置邏輯改了預設要求重驗實機,附免除清單」。
- 跟原話的差別(AI 依授權代裁,授權原話:「無人值守，我授權你全權決定，直到這個議題搞定為止」):做成「改到就擋下、要人把它列進要驗或免除」,不是「沒列也自動要求重驗」。兩者不完全等價:原話的做法下,一次性的改動只要整套跑過、提交紀錄就能推,不用動設定;這份的做法下,每支新的全域建置檔第一次被改到都得先改 `.lumos/macrobench.json` 把它歸類,列進 `app_dirs` 之後才跟原話一樣每次改都重驗。換來的是指紋與設定比對的規則不用動。理由在上面 PRIOR-ART 的兩個不採。

## 現況

- 推送前判定的順序在 `_e2e_gate_fps`:兩端指紋 → 主線設定不同的那一擋 → `_e2e_gate_modules`(沒涵蓋的模組)→ 指紋相同就判不用驗。
- `_e2e_gate_modules` 先濾掉 `app_dirs` 包住的、驗收素材、`.lumos/` 底下的、預設排除的測試原始碼集(設定沒寫 `exclude` 鍵時才套用),剩下的問 `_gradle_build_dirs_at` 哪些上層資料夾有建置檔,再逐檔用 `_gradle_module_of` 找模組;沒有模組的檔直接略過。git 根的建置檔、設定檔、版本目錄因此判不用驗(既有測試 `t_e2e_gate_uncovered_module` 的「不屬於任何模組的檔」那一列守的是說明檔,沒有一列用全域建置檔;用到建置檔的幾列都是模組自己的建置檔)。
- 擋下訊息(`_e2e_gate_modules` 的原因句、`_cl_say_e2e_next` 的提示)寫「不進 App 的(效能測試、建置邏輯、說明檔)加進 e2e.non_app_dirs」。
- `non_app_dirs` 的一項免除它底下、到下一個建置檔資料夾為止的檔;項目可以是資料夾或單一檔(路徑規則 `_e2e_relpath_err` 不分)。

## 範圍

1. 認建置類檔名:一支純函式,給相對路徑回是不是建置類檔名。
2. 推送前判定多擋一類:這次改到的全域建置檔,沒被 `app_dirs` 包住、也沒在 `non_app_dirs` 逐檔明列,就擋下並點名;`non_app_dirs` 的資料夾項不免除全域建置檔。
3. git 根以外的建置根(含沒有自己建置檔的 `buildSrc`、只有設定檔的資料夾)當成模組資料夾,走既有「沒涵蓋的模組」那一擋。
4. 擋下訊息與「接下來」的提示改寫:建置邏輯不再歸在不用驗那一邊;全域建置檔有自己的一段說法。
5. 筆記與說明同步(〈同步清單〉)。

## 做法

### 建置類檔名(範圍 1)

新增 `_gradle_buildish_name(rel)`(放在 `_gradle_module_of` 旁邊):照〈名詞〉那五條回真假,只做字串比對;設定檔名從 `_GRADLE_SETTINGS_NAMES` 來的那兩個由第一條(結尾 `.gradle`、`.gradle.kts`)涵蓋,守衛測試釘住。

### 推送前判定(範圍 2、3)

改 `_e2e_gate_modules`;呼叫位置、前面的過濾條件、git 失敗就擋都不變。認建置根的函式放認模組那一組(主說明在 [[Systems/gradle模組認法]]),驗收那一組只管「帶不帶 App」與免除。

1. **一次問提交樹**(取代原本那一次,不多問):新的 `_gradle_tree_present(root, rev, paths, timeout)` 給一批路徑,回其中在那個提交裡是一般檔的那些(集合);路徑是空的直接回空集合、不問 git(空清單交給底下的列樹函式會列整棵樹);git 失敗或逾時回 None。`_gradle_build_dirs_at` 裡「候選不多只查候選、太多改列整棵樹(`GRADLE_SPEC_MAX`、`GRADLE_SPEC_BYTES_MAX`)、只收路徑正好是候選的一般檔」那一段搬進它,一般檔的判斷用既有常數 `_CD_REG_MODES`;`_gradle_build_dirs_at` 改成呼叫它,對外行為不變(它自己的「候選是空的不問 git」「資料夾不是空的才收」照留;它的另一個呼叫端是新增告警閘的摘要,不受影響)。新函式不帶「資料夾不是空的才收」:git 根那一層的檔要收得到。問的路徑:過濾後剩下的每支檔的每個上層資料夾(用既有的 `_gradle_dir_prefixes`,只取離根最近的 `E2E_PATH_DEPTH_MAX` 層,跟既有認法同一個截斷)×(`_GRADLE_BUILD_NAMES` 加 `_GRADLE_SETTINGS_NAMES`),再加剩下的檔裡「檔名是建置類」或「路徑有 `buildSrc` 段」的檔自己。很深的檔不另外排除:照既有的截斷規則算,所以模組 `a` 底下 70 層深的檔照舊歸模組 `a`。回 None → 擋,原因句「查不出被推送提交裡哪些資料夾有建置檔或設定檔(git 失敗或逾時)」,帶 `commit=sha`。
2. **分出兩個集合**:有建置檔的資料夾(照舊)、有設定檔的資料夾。
3. **建置根**:新的純函式 `_gradle_build_roots(settings_dirs, files, present)` 回建置根集合(不含 git 根,git 根另外當成永遠的建置根)——有設定檔的資料夾全部;加上 buildSrc 資料夾:對每支在提交裡存在的檔,由外到內看路徑的每一段(最後一段不看),正好叫 `buildSrc` 而且它的上一層是 git 根或已經是建置根,這一段對應的資料夾就是建置根(所以 `buildSrc/buildSrc` 兩層都算;這次整個刪掉的 `buildSrc` 沒有存在的檔,不算)。`_gradle_root_of(roots, rel)` 回一支檔最近的建置根(上層資料夾同樣用 `_gradle_dir_prefixes`),沒有就回空字串(git 根)。buildSrc 的身分只看這次改到、還存在的檔:這次只刪掉 `buildSrc` 裡幾支檔、別的檔還在而且沒改時,那個 `buildSrc` 認不出來(見〈不做〉)。建置根的身分一律用被推送提交判:這次才新增設定檔的資料夾算建置根,這次刪掉設定檔(或換成符號連結)的不算。
4. **帶不帶 App**:新的純函式 `_e2e_root_has_app(r, e2e)`——空字串(git 根)回真;其餘看 `app_dirs` 有沒有任何一項(過 `_e2e_norm`)等於 r、在 r 底下、或包住 r。
5. **模組資料夾** = 有建置檔的資料夾 ∪ 第 3 步的建置根(帶不帶 App 都放進去)。之後算模組一律用這個集合(`_gradle_module_of` 不改);這個聯集寫成認模組那一組的一支小函式 `_gradle_module_dirs(build_dirs, roots)`,主說明寫明它只給實機驗收那道用。
6. **全域建置檔**:新的純函式 `_e2e_uncovered_build_files(files, e2e, mod_dirs, roots, present)` 回(沒涵蓋的全域建置檔清單(排序、完整), 被認成全域建置檔的檔集合(含已免除的))。回傳的形狀跟 `_e2e_uncovered_modules`(回 {模組: 例檔})不同:全域建置檔自己就是檔,不需要例檔;第二個值只給第 7 步扣掉用。一支檔是全域建置檔的條件照〈名詞〉:檔名是建置類;在 present 裡;最近的建置根 R 帶 App;它的模組 m(`_gradle_module_of(mod_dirs, f)`)等於 R(R 是 git 根時是 m 為空)。免除:這支檔的路徑正好等於 `non_app_dirs` 的某一項才免除(清單各項先過 `_e2e_norm`,所以 `./gradle.properties`、`gradle.properties/` 都算同一項);只是包住它的資料夾項不算。這支純函式跟既有的 `_e2e_uncovered_modules` 一樣不碰時間,只做字串比對與集合查表。
7. **模組那一擋**:剩下的檔扣掉第 6 步認成全域建置檔的(含已免除的),交給既有的 `_e2e_uncovered_modules`(不改),模組資料夾用第 5 步那個集合。建置根在集合裡,所以直接歸它的檔照模組的規則擋與免除:`non_app_dirs` 列了那個資料夾就免除,一項只管到下一個模組資料夾為止。例:`non_app_dirs` 列 `server` 免除 `server/settings.gradle.kts`、`server/gradle/libs.versions.toml`,不免除 `server/api/`(自己有建置檔)裡的檔;列 `buildSrc` 免除整個 `buildSrc`(含它自己的建置檔與設定檔);列 `tools` 不免除 `tools/gen/`(自己是建置根)裡的檔。帶 App 的建置根也在集合裡:`app_dirs` 只列了 `buildSrc` 裡一支檔時,`buildSrc` 變成帶 App,它的建置類檔要逐檔歸類,其餘的檔照舊歸模組 `buildSrc`、沒涵蓋就擋——不會因為列了一支檔就整個不出聲。
8. **一次擋**(`_e2e_gate_block`):有沒涵蓋的模組時原因句是模組那一段(措辭見下節),有沒涵蓋的全域建置檔時接一段點名(最多 `E2E_UNCOVERED_SHOW` 支,超過在後面加「(共 N 支)」,同模組那一段的寫法)。檔名不另外清:結果裡的字串與清單由 `_e2e_gate_out` 統一清掉控制字元,這一擋跟模組那一擋一樣不因檔名擋。結果帶 `uncovered_build_files=<完整清單>`(沒有就不帶)。`gate_code`:只有模組是 `uncovered-module`(照舊),只有建置檔是 `uncovered-build-file`,兩類都有時記 `uncovered-module`。這一擋擋下時一律另帶 `gate_classes`(這次擋下的全部類別,單類也帶,例 `["uncovered-build-file"]`);寫治理帳的地方(`_codeloop_e2e_step`)照既有 `accept_classes` 的記法(`gate_code` 記最前面那類、另一欄記全部類別、有才記)把它一起記進去。不共用 `accept_classes` 這個鍵:那個鍵的意思是「整套跑過後新情境不合格的類別」,兩種類別混在同一欄,讀帳的人分不出是哪一道擋的。
9. **刪掉的與換成符號連結的**:這次刪掉的、或從一般檔變成符號連結的建置類檔不在 present 裡,不算全域建置檔,回到第 7 步照模組的規則:它直接歸某個還在的模組資料夾就照模組的擋(例:刪 `android/gradle.properties`、`android` 沒涵蓋 → 擋模組 `android`),歸 git 根就不出聲(例:刪 git 根的 `gradle.properties`)。兩種答案不同是既有規則本來就有的(模組裡刪檔會擋、不屬於任何模組的檔不管),這份不動它。
10. **多擋的一種**:帶 App 的建置根只有設定檔、沒有建置檔時(例 `android/` 只放 `settings.gradle.kts`),它現在也是模組資料夾,直接放在它底下、檔名不是建置類的檔(`android/README.md`)會從不出聲變成照模組的規則擋;出口同模組那一擋。

### 擋下訊息(範圍 4)

- 模組那一段(`_e2e_gate_modules` 的原因句)改成:「會進 App 的把資料夾或檔加進 e2e.app_dirs(加了要重新驗收);不進 App 的(效能測試、說明檔)加進 e2e.non_app_dirs(不用重新驗收);建置邏輯(buildSrc、build-logic 這類)會改變每個模組怎麼建出來,確定不影響 App 才加進 non_app_dirs」;後面照舊接「主線已經把它列進設定的話,先把主線合進來;這一步放行指令放不掉」。
- 全域建置檔那一段:「這幾支建置檔不屬於任何模組、卻會影響整個專案怎麼建出來,驗收設定沒涵蓋:<檔>;要重新驗收的把檔加進 e2e.app_dirs(之後每次改都要整套驗);確定不影響 App 的把這支檔逐一寫進 e2e.non_app_dirs(寫資料夾不算);檔名帶控制字元或看不見的字元時兩張清單都寫不進去,先改檔名再推」;兩段都有時結尾那句「主線已經…放不掉」只印一次。
- `_cl_say_e2e_block` 與 `_cl_say_e2e_next`:
  - 結果帶 `uncovered_build_files` 時,「在意的原因」印「這次改到的建置檔不在驗收設定裡,工具分不出它影不影響 App」,「接下來」印上面兩種補法、改檔名那一句與合主線那一行(既有的「主線已經把它列進設定:git merge <主線>」),不印放行指令(放行指令只在結果帶指紋時印,這一擋的結果照舊不帶)。
  - 結果帶 `uncovered_modules` 時,`_cl_say_e2e_next` 既有那一行「不進 App(效能測試、建置邏輯、說明檔):加進…」也要改成跟原因句同一個說法(括號裡不再有建置邏輯,另起一句講建置邏輯要確定不影響 App 才加)。
  - 兩類都有時兩段都印——現在「在意的原因」與「接下來」各是一串互斥的分支,要改成這兩類可以同時印。

### 不變的幾處

- 指紋的算法、`_e2e_scope_hit`、`--changed`、按功能判、設定檢查(`_e2e_paths_err`)、`non_app_dirs` 不算進設定比對:都不動。設定檢查既有一條「`non_app_dirs` 的項不能在 `app_dirs` 的項底下」,所以同一支檔只能列在兩張清單的其中一張。把全域建置檔列進 `app_dirs` 之後,它照既有規則進指紋;對不到任何功能,所以按功能判時是整套。
- 模組自己的建置檔、被 `app_dirs` 包住的檔、驗收素材、`.lumos/`、預設排除的測試原始碼集:照舊。
- 沒有 e2e 段、整道略過的那幾條路:在這一擋之前就回傳,照舊。
- 既有測試「兩個鍵都包住時 app_dirs 贏」那一列(`android` 有建置檔、沒有設定檔,`non_app_dirs` 列了 `android`,改 `android/gradle.properties`):`android` 不是建置根,那支檔照模組的規則被免除,結果跟改之前相同。
- 既有的 `_e2e_uncovered_modules` 函式本身、它的說明文字裡「一項只管到下一個建置檔資料夾為止」的規則:不動;說明文字補一句「模組資料夾現在包含 git 根以外的建置根,全域建置檔在呼叫前已經扣掉」。
- 既有測試 `t_e2e_gate_uncovered_module`:各列的輸入與預期不改。只有最後一段「查不出建置檔資料夾 → 擋」要跟著改替身的對象——那道不再呼叫 `_gradle_build_dirs_at`,替身改掛在 `_gradle_tree_present`(回 None);斷言照舊(擋下、原因含「建置檔」,新的原因句「…有建置檔或設定檔…」符合)。

### 效能

提交樹照舊只問一次(原本就有的那一次多問兩個設定檔名與候選檔自己),不新增第二次查詢。代價:每個資料夾要問的名字從 2 個變 4 個,只查候選的上限(`GRADLE_SPEC_MAX`、`GRADLE_SPEC_BYTES_MAX`)不調,所以一次推送碰到的資料夾數大約超過 250 個(原本約 500 個)就會改列整棵樹一次;列整棵樹的成本跟專案檔數成正比,受既有的截止時間管,逾時照既有規則擋。逐檔判斷是字串比對與集合查表,跟既有模組那一擋同一個量級;預期值表 S2 有一列大輸入守著(量法:那道裡 `_gradle_tree_present` 只被呼叫一次)。

### 同步清單(範圍 5)

- [[Systems/android-e2e-acceptance]]:講「改到沒涵蓋的模組就擋」那一條 WHY 補全域建置檔與不帶 App 的建置根,綁新測試;那一條「代價」裡 buildSrc 的說法改成現況。
- [[Systems/gradle模組認法]]:補建置根的三種認法、建置類檔名、`_GRADLE_SETTINGS_NAMES`、`_gradle_tree_present`、`_gradle_build_roots`、`_gradle_module_dirs`;抬頭「不解析 settings 檔」那句補成「不讀內容,只看在不在」;既有兩條 WHY 要改——講「凡有建置檔的資料夾都算模組,含 buildSrc」代價的那一條(補:實機驗收那道另把建置根也當模組資料夾,別處不跟,以及為什麼)、講「候選是空的不問 git、超過上限才列整棵樹」的那一條(規則搬到 `_gradle_tree_present`,綁的測試補新函式);寫明建置類檔名那五條是實機驗收那道專用的,只有設定檔名與建置檔名跟別處共用常數,Android 偵測讀版本目錄的寫死路徑、測試守衛判建置腳本的那一段各有各的用途、不跟;寫明這裡的建置根是從提交樹推出來的,跟設定宣告的平台根是兩回事(後半那份計劃要決定兩者怎麼對)。
- [[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]]:「專案根目錄的 Gradle 檔…改了照樣判不用驗」那一項改成現況;新增一項「單支全域建置檔被刪或換成符號連結、沒有建置檔的 `buildSrc` 只刪檔不改檔時不出聲」;那篇的 REVISIT 行提到數 `uncovered-module` 擋下次數的地方補「現在含建置根」。
- [[Projects/Android端到端驗收_計劃]]:〈設定〉講 `non_app_dirs` 鍵的那一句(把建置邏輯列為免除對象、一項管到哪裡)、設定步驟與〈實務隱患〉講根目錄 Gradle 檔要人自己列的那幾句,改成現況;〈實務隱患〉那一句同時講到根目錄的混淆設定,混淆設定那一半照留(這份不管建置類檔名以外的檔)。
- [[Projects/多模組設定漏列模組要講_計劃]]:〈不做〉「不管不屬於任何模組的檔」那一行與〈實務隱患〉守衛面第 ② 項加註「已由這份計劃補上」(照那篇既有「當時的規格,已被放寬」的寫法);兩處「凡是有建置檔的資料夾都算模組」加註「實機驗收那道另把建置根也算進來」;數 `uncovered-module` 筆數的撤除條件加註同上。
- [[Projects/Android多模組支援總路線_計劃]]:第四批拆前後兩半、前半的做法與上面那條代裁;PRIOR-ART「第四批借前者的安全預設」、〈待使用者裁決〉第 2 件、依據表「預設當全部受影響」三處改成實際做法(擋下要人歸類,不是自動重驗)。
- 實機驗收的 skill(`skills/lumos-android-evidence/SKILL.md`)講推送前被擋下的那一段:既有那句括號「(效能測試、建置邏輯)」改掉,補這一種擋下原因的辨識字樣與兩種補法。
- `README.md` 與 `README.en.md`〈已知缺口〉講「還漏的是不屬於任何模組的檔(專案根目錄的 Gradle 檔)」的那一句(兩個語言各一句)改成現況;指令參考裡講這個缺口的句子(實作時搜「根目錄」「non_app_dirs」「建置邏輯」與英文的 project root 逐句核對)。
- `_KT_BUILD_FILES` 與 `_ANDROID_SCAN_NAMES` 所在段落的守檔筆記:實作時查出是哪一篇,補一行「設定檔名現在來自 `_GRADLE_SETTINGS_NAMES`」(`_ANDROID_SCAN_NAMES` 的內容要跟改之前一模一樣,含 `pom.xml`),或在實作紀錄寫明為什麼不用補。

## 不做

- 不改指紋格式、不把沒列的檔自動算進指紋(理由見 PRIOR-ART)。
- 不解析設定檔內容、不跑 Gradle:建置根只看設定檔在不在;被併入的建置實際有沒有被用到不判。
- 不管建置類檔名以外、不屬於任何模組的檔(說明檔、CI 設定、`gradlew` 腳本、相依驗證檔):照舊不出聲。
- 不處理這次被刪掉、或從一般檔換成符號連結的全域建置檔,整個被刪掉的模組或 `buildSrc`(列不進 `app_dirs`:指紋會回「不存在」),以及沒有建置檔的 `buildSrc` 這次只刪檔、沒有改任何還在的檔(認 `buildSrc` 只靠這次改到又還在的檔,多問一次整個資料夾在不在不划算);留在 Issue。
- 不處理「根專案自己就是 App、`src/` 直接放在 git 根」的單專案版型:那些檔不屬於任何模組,照舊靠 `app_dirs` 自己列。
- 不動後半的四處(驗收素材、截圖基準、Android 偵測、版本目錄的根)。
- 不加「這次把幾支建置檔列進免除清單」的推送提醒:免除要逐檔明寫、會出現在這次推送的設定差異裡;要不要再加一行見〈實務隱患〉的回頭條件。

## 驗收條款

- [S1] 當給 `_gradle_buildish_name` 預期值表 S1 的每一條路徑時,它 應 照表回真或假(五種建置類檔名回真;模組程式、說明檔、`gradlew`、大小寫不同的名字回假;`_GRADLE_BUILD_NAMES` 與 `_GRADLE_SETTINGS_NAMES` 的每個名字回真) [test:t_gradle_buildish_name] [scope:1]
- [S2] 當這次推送改到全域建置檔時,實機驗收那道 應 照預期值表 S2 逐列回答(沒涵蓋就擋並在 `uncovered_build_files` 點名、`gate_code` 是 `uncovered-build-file`;列進 `app_dirs` 的不因這一步擋;在 `non_app_dirs` 逐檔明列的不擋;`non_app_dirs` 只列資料夾的照擋;這次刪掉的不算全域建置檔;模組自己的建置檔照舊算模組的;說明檔照舊不擋;擋下時帶 `gate_classes`;提交樹只問一次;很深的檔照既有截斷規則算,原本會擋的照樣擋) [test:t_e2e_gate_build_files] [scope:2]
- [S3] 當這次推送改到 git 根以外的建置根(沒有自己建置檔的 `buildSrc`、自己有設定檔的 `buildSrc` 或 `build-logic`、獨立的 Gradle 專案、只有設定檔的資料夾)底下的檔時,那道 應 照預期值表 S3 逐列回答(不帶 App 的建置根:它自己的建置檔與設定檔也算它的、不進 `uncovered_build_files`,`non_app_dirs` 列了那個資料夾時 不應 擋;帶 App 的建置根:建置類檔算全域建置檔,其餘的檔照模組的規則,`app_dirs` 只列了其中一支檔時別的檔 不應 因此不出聲;`buildSrc` 不在建置根底下、名字大小寫不同、或不是資料夾時 不應 因這一條擋) [test:t_e2e_gate_buildsrc] [scope:3]
- [S4] 當結果帶 `uncovered_build_files` 時,擋下訊息 應 點名檔、寫出兩種補法(加進 `app_dirs`、逐檔寫進 `non_app_dirs`)與「先改檔名」那一句,而且 不應 印放行指令;模組那一段的訊息(原因句與「接下來」那一行)不應 再把建置邏輯跟說明檔並列成不用驗;檔名裡的控制字元 不應 原樣印出 [test:t_e2e_gate_build_files_say] [scope:4]
- [S5] 當實作完成後逐項打開〈同步清單〉列的各處時,每一處 應 有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 [manual:逐項打開同步清單核對,結果寫進實作紀錄] [scope:5]
- [S6] 當這次推送只改到既有測試 `t_e2e_gate_uncovered_module` 各列的檔時,那道回的狀態與 `uncovered_modules` 應 跟改之前相同(含「兩個鍵都包住時 app_dirs 贏」那一列;最後一段的替身改掛新函式,見〈不變的幾處〉) [test:t_e2e_gate_uncovered_module] [keeps] [scope:2]
- [S7] 當在本機的多模組實驗專案(`~/harness/lumos-android-lab-multimodule`,總路線第零批那一個;有 `build-logic/settings.gradle.kts`、`gradle/libs.versions.toml`、`gradle/wrapper/gradle-wrapper.properties`,目前沒有 e2e 設定)的暫時分支上,先提交一份只為這次實跑寫的最小 e2e 設定(`app_dirs` 只列 App 模組、不寫 `non_app_dirs`;其餘必填鍵照實機驗收 skill 的最小範例補到設定檢查合格),再分三次各改一支檔、跑那道的判定時,結果 應 跟預期值表 S7 相同 [manual:在實驗專案的暫時分支上實跑三次 android-e2e check,輸出貼進實作紀錄,跑完刪掉暫時分支] [scope:2]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `build.gradle.kts`、`settings.gradle`、`gradle/plugins/foo.gradle.kts`、`android/build.gradle` | 真 | 〈名詞〉建置類檔名第一條 |
| S1 | `gradle.properties`、`android/gradle.properties` | 真 | 同上第二條 |
| S1 | `gradle/wrapper/gradle-wrapper.properties` | 真 | 同上第三條 |
| S1 | `gradle/libs.versions.toml`、`deps/androidx.versions.toml` | 真 | 同上第四條 |
| S1 | `gradle/extra.toml` | 真 | 同上第五條 |
| S1 | `config/extra.toml`、`gradle/sub/extra.toml` | 假 | 第五條只認上一層正好叫 `gradle` |
| S1 | `app/src/main/A.kt`、`README.md`、`gradlew`、`gradle/wrapper/gradle-wrapper.jar`、`Build.Gradle.kts`、`local.properties`、`gradle.properties.bak` | 假 | 〈名詞〉:區分大小寫、只認那五條 |
| S2 | 只列 `app`;改 git 根的 `settings.gradle.kts` | 擋;`uncovered_build_files` 是 `["settings.gradle.kts"]`;`gate_code` 是 `uncovered-build-file`;`gate_classes` 是 `["uncovered-build-file"]`;`uncovered_modules` 沒有 | 總路線根因六;〈推送前判定〉第 6、8 步 |
| S2 | 只列 `app`;改 `gradle/libs.versions.toml` 與 `gradle.properties` | 擋;兩支都點名(排序) | 〈名詞〉全域建置檔與〈推送前判定〉第 6 步 |
| S2 | `app_dirs` 列了 `app` 與 `gradle/libs.versions.toml`;改那支檔 | 不因這一步擋;狀態是要驗收(指紋變了) | 〈不變的幾處〉:列進 `app_dirs` 就照既有規則進指紋 |
| S2 | `non_app_dirs` 列了 `gradle.properties`;改它 | 不擋,不用驗 | 〈推送前判定〉第 6 步:逐檔明列才免除 |
| S2 | `non_app_dirs` 寫成 `./gradle.properties`;改 `gradle.properties`(另一個專案寫成 `gradle.properties/`,同樣的預期) | 不擋,不用驗 | 〈推送前判定〉第 6 步:各項先正規化 |
| S2 | `non_app_dirs` 列了 `gradle`;改 `gradle/libs.versions.toml` | 擋,點名那支檔 | 〈推送前判定〉第 6 步:資料夾項不算 |
| S2 | 這次刪掉 git 根的 `gradle.properties` | 不因這一步擋 | 〈推送前判定〉第 9 步:刪掉的不算,又不屬於任何模組 |
| S2 | 這次把 git 根的 `gradle.properties` 換成符號連結 | 不因這一步擋 | 〈推送前判定〉第 9 步;〈不做〉 |
| S2 | 改模組 `money` 的 `money/build.gradle.kts`(`money` 沒被涵蓋) | 擋;`uncovered_modules` 是 `["money"]`;`gate_classes` 是 `["uncovered-module"]`;`uncovered_build_files` 沒有 | 〈名詞〉:模組自己的建置檔歸那個模組 |
| S2 | 改 `notes/readme.md` | 不擋,不用驗 | 〈不做〉:建置類以外不管 |
| S2 | Gradle 專案在 `android/`(有設定檔與建置檔),`app_dirs` 列 `android/app`;改 `android/settings.gradle.kts` 與 `android/gradle/libs.versions.toml` | 擋;兩支都在 `uncovered_build_files`;`uncovered_modules` 沒有 | 〈名詞〉帶 App 的建置根與全域建置檔 |
| S2 | Gradle 專案在 `android/`(有設定檔與建置檔),`app_dirs` 列 `android/app`,`non_app_dirs` 列了 `android`;改 `android/gradle.properties` | 擋,點名那支檔 | 〈為什麼〉第一個相鄰的洞;資料夾項不算 |
| S2 | Gradle 專案在 `android/`(有設定檔與建置檔),`app_dirs` 列 `android/app`,沒寫 `non_app_dirs`;改 `android/README.md` | 擋;`uncovered_modules` 是 `["android"]`(照舊) | 既有模組那一擋(`android` 有建置檔) |
| S2 | Gradle 專案在 `android/`(有設定檔與建置檔),`app_dirs` 列 `android/app`,沒寫 `non_app_dirs`;這次刪掉 `android/gradle.properties` | 擋;`uncovered_modules` 是 `["android"]`;`uncovered_build_files` 沒有 | 〈推送前判定〉第 9 步:刪掉的回到既有模組規則 |
| S2 | `android/` 只有設定檔、沒有建置檔,`app_dirs` 列 `android/app`;改 `android/settings.gradle.kts` | 擋,`uncovered_build_files` 點名那支檔 | 〈名詞〉全域建置檔:建置根帶 App、中間沒有模組 |
| S2 | `app_dirs` 列了 `android`(整個建置根);改 `android/settings.gradle.kts` | 不因這一步擋;狀態是要驗收 | 〈現況〉:被 `app_dirs` 包住的先濾掉 |
| S2 | 同時改沒涵蓋的模組 `money` 的程式與 git 根的 `settings.gradle.kts` | 擋一次;兩個清單欄位都有;`gate_code` 是 `uncovered-module`;`gate_classes` 是 `["uncovered-module", "uncovered-build-file"]` | 〈推送前判定〉第 8 步 |
| S2 | 只列 `app`;一次改 git 根底下 12 支 `.gradle` 檔 | 擋;`uncovered_build_files` 有 12 支;原因句點名前 10 支、後面有「(共 12 支)」 | 〈推送前判定〉第 8 步:清單完整、訊息只列前幾支 |
| S2 | 只列 `app`;一次改 1200 個不同資料夾各一支 `x.gradle`(都沒有建置檔)加 git 根的 `settings.gradle.kts` | 擋;`uncovered_build_files` 有 1201 支;那道裡 `_gradle_tree_present` 只被呼叫一次 | 〈效能〉;〈推送前判定〉第 1 步 |
| S2 | `android/` 只有設定檔、沒有建置檔,`app_dirs` 列 `android/app`;改 `android/README.md` | 擋;`uncovered_modules` 是 `["android"]` | 〈推送前判定〉第 10 步 |
| S2 | 模組 `a` 有建置檔、沒涵蓋;改 `a/` 底下 70 層資料夾深的 `X.kt` | 擋;`uncovered_modules` 是 `["a"]`(照舊) | 〈推送前判定〉第 1 步:照既有截斷規則算 |
| S2 | 只列 `app`;改 git 根底下 65 層資料夾深的一支 `x.gradle`(沿路沒有建置檔與設定檔) | 擋;`uncovered_build_files` 點名它 | 〈推送前判定〉第 1、6 步:很深的檔不另外排除 |
| S2 | `server/` 只有設定檔與 `gradle.properties`,`non_app_dirs` 列了 `server`;這次刪掉 `server/settings.gradle` 並改 `server/gradle.properties` | 擋;`uncovered_build_files` 點名 `server/gradle.properties` | 〈推送前判定〉第 3 步:建置根的身分用被推送提交判 |
| S2 | 只列 `app`;這次才新增 `tools/gen/settings.gradle.kts` 與 `tools/gen/gradle.properties` | 擋;`uncovered_modules` 是 `["tools/gen"]`;`uncovered_build_files` 沒有 | 〈推送前判定〉第 3 步:這次才新增設定檔的也算建置根 |
| S2 | 只改 git 根的 `README.md`(沒有任何候選路徑) | 不擋,不用驗;那道沒有列提交樹 | 〈推送前判定〉第 1 步:路徑是空的不問 git |
| S3 | git 根有 `buildSrc/src/main/kotlin/Dep.kt`、`buildSrc` 沒有建置檔;改它 | 擋;`uncovered_modules` 是 `["buildSrc"]` | 〈推送前判定〉第 3、5、7 步 |
| S3 | git 根有 `buildSrc/src/main/kotlin/Dep.kt`、`buildSrc` 沒有建置檔,`non_app_dirs` 列了 `buildSrc`;改它 | 不擋,不用驗 | 〈推送前判定〉第 7 步:照模組的免除規則 |
| S3 | `android/` 是帶 App 的建置根;改 `android/buildSrc/src/main/kotlin/Dep.kt` | 擋;`uncovered_modules` 是 `["android/buildSrc"]` | 〈推送前判定〉第 3 步 buildSrc |
| S3 | `android/` 是帶 App 的建置根、有建置檔,`non_app_dirs` 列了 `android`;改 `android/buildSrc/src/main/kotlin/Dep.kt` | 擋;`uncovered_modules` 是 `["android/buildSrc"]` | 〈推送前判定〉第 7 步:一項只管到下一個模組資料夾 |
| S3 | 改 `buildSrc/conventions.gradle.kts`(`buildSrc` 沒有建置檔) | 擋;`uncovered_modules` 是 `["buildSrc"]`;`uncovered_build_files` 沒有 | 〈名詞〉全域建置檔:最近的建置根不帶 App |
| S3 | `buildSrc` 有自己的設定檔與建置檔;改 `buildSrc/build.gradle.kts`、`buildSrc/settings.gradle.kts` 與 `buildSrc/src/main/kotlin/Dep.kt` | 擋;`uncovered_modules` 是 `["buildSrc"]`;`uncovered_build_files` 沒有 | 〈名詞〉全域建置檔:最近的建置根不帶 App |
| S3 | `buildSrc` 有自己的設定檔與建置檔,`non_app_dirs` 列了 `buildSrc`;改 `buildSrc/build.gradle.kts`、`buildSrc/settings.gradle.kts` 與 `buildSrc/src/main/kotlin/Dep.kt` | 不擋,不用驗 | 〈推送前判定〉第 7 步 |
| S3 | `tools/` 沒有設定檔;改 `tools/buildSrc/X.kt` | 不擋,不用驗 | 〈推送前判定〉第 3 步:上一層要是 git 根或建置根 |
| S3 | 改 `buildSrc/buildSrc/X.kt`(兩層都沒有建置檔) | 擋;`uncovered_modules` 是 `["buildSrc/buildSrc"]` | 〈推送前判定〉第 3 步:由外到內,兩層都是建置根 |
| S3 | 改 `buildsrc/X.kt`(小寫);另一個專案 git 根有一支就叫 `buildSrc` 的檔、改它 | 兩個都不擋,不用驗 | 〈名詞〉buildSrc:區分大小寫、最後一段不看 |
| S3 | `buildSrc` 沒有建置檔;這次把 `buildSrc` 底下的檔全部刪掉 | 不因這一步擋 | 〈推送前判定〉第 3 步:沒有存在的檔就不算 |
| S3 | `buildSrc` 沒有建置檔、有兩支檔;這次只刪其中一支、另一支沒改 | 不因這一步擋 | 〈不做〉:只刪檔不改檔認不出 buildSrc |
| S3 | `buildSrc` 沒有建置檔,`app_dirs` 列了 `app` 與 `buildSrc/conventions.gradle.kts`;改 `buildSrc/src/main/kotlin/Dep.kt` | 擋;`uncovered_modules` 是 `["buildSrc"]` | 〈推送前判定〉第 7 步:帶 App 的建置根也是模組資料夾 |
| S3 | `buildSrc` 沒有建置檔,`app_dirs` 列了 `app` 與 `buildSrc/conventions.gradle.kts`;改 `buildSrc/other.gradle.kts` | 擋;`uncovered_build_files` 點名它;`uncovered_modules` 沒有 | 〈名詞〉全域建置檔:最近的建置根帶 App |
| S3 | `build-logic/` 有設定檔、`build-logic/convention/` 有建置檔;改 `build-logic/settings.gradle.kts` | 擋;`uncovered_modules` 是 `["build-logic"]`;`uncovered_build_files` 沒有 | 〈推送前判定〉第 5、7 步 |
| S3 | `build-logic/` 有設定檔、`build-logic/convention/` 有建置檔;改 `build-logic/convention/src/main/kotlin/P.kt` | 擋;`uncovered_modules` 是 `["build-logic/convention"]`(照舊) | 既有模組那一擋 |
| S3 | `server/` 有設定檔、建置檔、`gradle.properties`、`gradle/libs.versions.toml`,`app_dirs` 只列 `app`,`non_app_dirs` 列了 `server`;改這四支 | 不擋,不用驗 | 〈推送前判定〉第 7 步:不帶 App 的建置根照模組免除 |
| S3 | `server/` 有設定檔、建置檔、`gradle.properties`、`gradle/libs.versions.toml`,`app_dirs` 只列 `app`,沒寫 `non_app_dirs`;改這四支 | 擋;`uncovered_modules` 是 `["server"]`;`uncovered_build_files` 沒有 | 〈推送前判定〉第 5、7 步 |
| S3 | `tools/gen/` 只有設定檔、沒有建置檔,`app_dirs` 只列 `app`;改 `tools/gen/README.md` | 擋;`uncovered_modules` 是 `["tools/gen"]` | 〈推送前判定〉第 5 步:建置根當模組資料夾 |
| S3 | `tools/gen/` 只有設定檔,`app_dirs` 只列 `app`,`non_app_dirs` 列了 `tools`;改 `tools/gen/README.md` | 擋;`uncovered_modules` 是 `["tools/gen"]` | 〈推送前判定〉第 7 步:一項只管到下一個模組資料夾 |
| S3 | `tools/gen/` 只有設定檔,`app_dirs` 只列 `app`,`non_app_dirs` 列了 `tools/gen/`(結尾斜線);改 `tools/gen/README.md` | 不擋,不用驗 | 〈推送前判定〉第 7 步;清單各項先正規化 |
| S3 | `platform/` 有設定檔與建置檔,`platform/clients/android/` 有設定檔,`app_dirs` 列 `platform/clients/android/app`,`non_app_dirs` 列了 `platform`;改 `platform/gradle.properties` | 擋;`uncovered_build_files` 點名它 | 〈名詞〉帶 App 的建置根:有一項在它底下就算(已知多擋,見〈回退〉) |
| S4 | 結果只有 `uncovered_build_files` | 訊息有檔名、有「e2e.app_dirs」與「逐一寫進 e2e.non_app_dirs」與「先改檔名再推」,沒有放行指令那一行 | 〈擋下訊息〉 |
| S4 | 結果只有 `uncovered_modules` | 原因句與「接下來」那一行都沒有「效能測試、建置邏輯、說明檔」這個並列;有「確定不影響 App 才加進 non_app_dirs」;照舊有「先把主線合進來」與「放行指令放不掉」 | 〈擋下訊息〉第一、三點 |
| S4 | 檔名帶控制字元的全域建置檔(例 `a\x1b[31m.gradle`) | 擋下訊息與結果的文字輸出裡沒有原樣的控制字元 | 〈推送前判定〉第 8 步:由 `_e2e_gate_out` 統一清 |
| S4 | 兩類都有(沒涵蓋的模組與全域建置檔) | 「在意的原因」與「接下來」兩段都印;「主線已經…放不掉」只出現一次 | 〈擋下訊息〉第二、三點 |
| S7 | 實驗專案的暫時分支(最小 e2e 設定:`app_dirs` 只列 App 模組、沒寫 `non_app_dirs`):分三次各改 `gradle/libs.versions.toml`、`gradle/wrapper/gradle-wrapper.properties`、`build-logic/settings.gradle.kts` | 前兩次擋、`uncovered_build_files` 點名那支檔;第三次擋、`uncovered_modules` 是 `["build-logic"]` | 總路線第零批:每批做完在實驗專案實跑 |
| S5 | 逐項打開〈同步清單〉列的每一處 | 每一處都有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 | 〈同步清單〉 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 沒列的全域建置檔改了就擋、要人歸到要驗或免除 | 受影響模組偵測的兩張明列清單(影響所有模組的路徑、忽略的檔);官方版把對不到專案的改動當成全部受影響 | https://github.com/dropbox/AffectedModuleDetector ;https://android.googlesource.com/platform/frameworks/support/+/androidx-main/buildSrc/private/src/main/kotlin/androidx/build/dependencyTracker/AffectedModuleDetector.kt |
| 借既有「沒涵蓋的模組就擋」的形狀、不進指紋 | 工具既有做法與當時的裁定(不把沒涵蓋的檔算進指紋,靠擋下逼人列進設定) | [[Projects/多模組設定漏列模組要講_計劃]]〈不做〉 |
| 建置根看設定檔在不在 | Gradle 官方:併入的建置要指到放著設定檔的資料夾;設定檔所在處是一次建置的根 | https://docs.gradle.org/current/userguide/composite_builds.html |
| `buildSrc` 也算建置根;不帶 App 的建置根(buildSrc、併入的建置、獨立專案)整個當一個模組 | Gradle 官方:建置根底下的 buildSrc 由 Gradle 自動當成併入的建置;併入的建置是各自獨立的一次建置;buildSrc 一改整個建置都過期 | https://docs.gradle.org/current/userguide/sharing_build_logic_between_subprojects.html ;https://docs.gradle.org/current/userguide/composite_builds.html ;https://docs.gradle.org/current/userguide/best_practices_structuring_builds.html |
| 建置類檔名的五條 | Gradle 官方的建置環境(`gradle.properties`)、版本目錄預設位置(`gradle/libs.versions.toml`)、包裝器設定檔 | https://docs.gradle.org/current/userguide/build_environment.html ;https://docs.gradle.org/current/userguide/version_catalogs.html ;https://docs.gradle.org/current/userguide/gradle_wrapper.html |
| 帶 App 的建置根的建置檔要逐檔明列才免除 | 資料夾項會把整個建置根的建置檔一次免除(〈為什麼〉第一個相鄰的洞);Dropbox 的忽略清單也是列檔 | https://github.com/dropbox/AffectedModuleDetector |
| 設定檔名共用一個常數、兩類同時擋下另記全部類別 | 工具既有做法:建置檔名單由 `_KT_BUILD_FILES` 一路組出來;多類同時擋下 `gate_code` 記第一類、另一欄記全部 | [[Systems/gradle模組認法]];[[Projects/UI流程驗收句與檢查對照_計劃]]〈做法〉5 |

## 回退

- 怎麼退:整個提交 revert。這份不改任何帳或紀錄的格式、不寫新檔;治理帳裡多出來的擋下代碼 `uncovered-build-file` 退版後沒有程式讀它。
- 升版與退版的副作用:升版後,下面幾種推送會從放行變成「擋下要歸類」——改到沒列的全域建置檔;改到不帶 App 的建置根裡原本不屬於任何模組的檔(沒有建置檔的 `buildSrc`、只有設定檔的獨立專案);把帶 App 的 Gradle 專案放在子資料夾、又把那個資料夾列進 `non_app_dirs` 的專案改到那一層的建置檔;已經把 `android` 列進 `non_app_dirs` 的專案改到 `android/buildSrc` 底下的檔(以前算模組 `android` 被免除,現在 `android/buildSrc` 自己是一個模組資料夾,要另外列)。分支上在升版前就改過、當時放行的這類檔,升版後下一次推送(就算只動別的檔)也會被擋一次,因為判的是整段分岔點到被推送提交的改動。獨立的 Gradle 專案(後端、工具)照舊一行資料夾就能免除——除非它裡面包著帶 App 的建置根(例:後端專案的資料夾底下放著 Android 用戶端),那時外層也算帶 App,外層自己的建置類檔要逐檔列(多擋、有出口)。只有設定檔的帶 App 建置根(`android/` 只放設定檔)底下、檔名不是建置類的檔,也會從不出聲變成照模組的規則擋。退版後變回去。消費專案為了過這一擋加進 `app_dirs`、`non_app_dirs` 的項目退版後照樣合法。沒有要救的資料。
- 什麼時候退:單模組專案或沒有 e2e 段的專案被這一步擋;或只改說明檔的推送被擋。

## 實務隱患

- 免除清單跟要驗清單一樣是被推送提交自己寫的:同一次推送可以把建置檔寫進 `non_app_dirs` 來過這一擋。這跟既有模組那一擋是同一個信任假設(單人、AI 依序操作,不防刻意繞過);免除要逐檔明寫,會出現在那次推送的設定差異裡。
- REVISIT:2027-03-31 數治理帳裡 `gate_classes` 含 `uncovered-build-file` 的擋下筆數,並抽看消費專案的 `non_app_dirs` 有沒有把版本目錄、根建置檔列進去;有就加一行推送提醒(這次把幾支建置檔列為不用驗)或改成讀主線版的免除清單。
- 建置類檔名是一張寫死的清單:用別的檔名放版本目錄(設定檔裡自己指定路徑、又不叫 `.versions.toml`、也不在 `gradle/` 底下)、鎖建置用 JVM 版本的 `gradle/gradle-daemon-jvm.properties`、相依驗證檔認不到,照舊不出聲;回頭看的時間跟上一行同一天。
- 很深的路徑(64 層資料夾以上)與檔名帶控制字元的檔:會照規則被點名,但 `non_app_dirs`、`app_dirs` 都寫不進這麼深或帶這種字元的單一檔;出口是在 `app_dirs` 列一個較淺的上層資料夾,或改檔名、搬淺一點。
- 「帶不帶 App」只看 `app_dirs` 有沒有碰到那個建置根:一個實際會影響 App 的併入建置(例 `build-logic`)被當成模組,資料夾一行就能免除;擋下訊息有提醒「確定不影響 App 才加」,沒有機械把關。回頭條件同上面 REVISIT 那一行(抽看 `non_app_dirs` 時一起看有沒有 `build-logic`、`buildSrc`)。
- 已排除:金流:這份只改推送前要不要求實機驗收的判定,不碰任何付款或金額的程式。
- 已排除:對外送出:沒有任何對外呼叫或通知。
- 已排除:不可逆:只在本機與 CI 判定,不寫正式環境的資料;治理帳只多一種擋下代碼。
- 守衛面:碰得到。這份改的就是一道推送閘的判定;沒有任何一處放寬,全部是多擋。誤擋的出口是把檔列進兩張清單之一,或既有的整道略過。

## 審計修正紀錄

- r1(2026-12-18,4 席:正確性、邊界、整合、架構對齊):23 條/blocking 3/兩位審查員獨立指到「`buildSrc` 或併入的建置自己有設定檔時,它的建置檔被當成全域建置檔、資料夾項免除不了」,另一條是設定檔名另寫一份名單;全部折入。
- 席報告與收貨紀錄:`governance/review-reports/影響全部的建置檔改了要講/`(r1-*.md、r1-intake.md)。
- r1 折入的形狀改動:全域建置檔從「不屬於模組、或模組是建置根」改成「最近的建置根帶 App、中間沒有模組」;不帶 App 的建置根(含 buildSrc)整個當模組資料夾,取代原本單獨的 buildSrc 規則。不加這個區分的最小解(只把 buildSrc 規則放寬)解不了獨立的後端專案與 `build-logic` 的建置檔要逐檔列的問題。
- r1 折入新增一個結果欄位 `gate_classes`:不加的話兩類同時擋下在治理帳上看不出建置檔那一類,撤除條件會少算;照既有「多類同時擋下另記全部類別」的寫法,不另創形狀。
- r1 折入把提交樹查詢併成一次:原設計多問一次,大輸入時會列兩次整棵樹。
- r2(2026-12-18,4 席:正確性、邊界、整合、架構對齊):27 條/blocking 3/上一輪折入帶進三個問題——「帶不帶 App」的判法讓列了一支檔的 `buildSrc` 整個不出聲、很深的檔被寫成不判(其實既有規則會擋)、既有測試一段替身會失效;26 條折入,1 條附理由放行。
- r2 折入的形狀改動:git 根以外的建置根一律當模組資料夾(上一輪只放不帶 App 的);「帶不帶 App」只決定直接歸它的建置類檔要不要逐檔歸類。`gate_classes` 改成這一擋擋下時一律帶,跟既有 `accept_classes` 的記法一致。
- r2 放行一條(正確性席第 2 條):後端建置根裡包著帶 App 的建置根時外層多擋。不加「app_dirs 的項最近的建置根是誰」這個區分的理由:要為 `app_dirs` 的每一項多查一輪設定檔,而這個版型多擋有出口(逐檔列)、沒有漏擋;已寫進〈回退〉與預期值表 S3。
