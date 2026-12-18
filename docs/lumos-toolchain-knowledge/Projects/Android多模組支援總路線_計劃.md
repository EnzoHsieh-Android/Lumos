---
type: project
status: doing
created: 2026-12-15
updated: 2026-12-15
tags:
  - type/project
  - status/doing
  - scope/guards-gates
related:
  - "[[Issues/多模組專案只能設一條測試指令]]"
  - "[[Issues/設計審鏡頭與接手視圖只認固定開頭的路徑]]"
  - "[[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]]"
  - "[[Issues/選擇點在Gradle檔案監看開著時把該殺的壞法判成存活]]"
  - "[[Projects/多模組設定漏列模組要講_計劃]]"
  - "[[Projects/Android流程與搶票功能_調研]]"
  - "[[Systems/gradle模組認法]]"
lands_in:
  - Systems/gradle模組認法
  - Systems/test-profile-multiplatform
  - Systems/guard-kill
  - Systems/bound-tests-gate
  - Systems/android-e2e-acceptance
  - Systems/派工鏡頭
  - Systems/每支檔有家
  - Systems/kotlin規則包
decisions:
  - content: 〈待使用者裁決〉四件都照建議:①跨平台模組只做到認得它的測試資料夾、測試跑得起來,加速路徑不做,實驗專案先不放跨平台模組;②根目錄的 Gradle 檔與建置邏輯改了預設要求重驗實機,附免除清單;③順序照第零到第六批;④實驗專案由編排者照公開專案的結構自建一個最小的
    id: d1
    context: 總路線計劃列了四件待裁,編排者各附建議
    why_chosen: 使用者 2026-12-15 原話:「照建議，開始工作」
    decided: 2026-12-15
    valid: true
---
# Android多模組支援總路線_計劃

## 白話

Lumos 替 Android 做的每一道機制(規則檢查、選擇點、合約測試、實機驗收、架構對齊、派工鏡頭等),到目前只在「一個 app 加兩個平放模組、程式放 `src/main`、測試放 `src/test`」這一種專案長相上驗過。真實的大型專案不長這樣。這份總路線先把「真實專案有哪些長相」與「Lumos 每一道機制在這些長相下會怎樣」對起來,再把要修的東西依共同根因分成六批,一批一份計劃、各自過審。這篇只管順序與每批的邊界,做法細節寫在各批自己的計劃。

## 為什麼

- 使用者 2026-12-11 指定「多模組這件事排進項目裡，大型專案應該都是多模組的架構」;2026-12-15 進一步要求先上網調研、提出更完整的計劃,讓多模組架構下 Lumos 現有的 Android 機制照樣能用(原話後半被截斷,「現有機制都要能用」是編排者的解讀)。
- 2026-12-11 的逐道實測只用了三個平放模組,立了三篇 Issue。2026-12-15 的調研(三路上網、兩路讀程式)顯示缺口不只那三篇:逐項盤點列出十一處安靜漏掉、十二處大聲失敗,而且多數來自同樣幾個共用判斷寫得太窄。
- 逐篇 Issue 各修各的,會把同一個判斷在好幾處各補一次。先認共同根因、一個根因一支共用判斷,才不會每一道各寫一套。

PRIOR-ART:Android 官方的受影響模組偵測把「不屬於任何模組的檔、建置邏輯」一改就當成全部受影響(https://android.googlesource.com/platform/frameworks/support/+/androidx-main/buildSrc/private/src/main/kotlin/androidx/build/dependencyTracker/AffectedModuleDetector.kt),Dropbox 的版本要專案明列這類路徑(https://github.com/dropbox/AffectedModuleDetector)——第四批借前者的安全預設。Gradle 官方討論與文件:從根目錄廣播測試篩選,沒有那支測試的模組會失敗,解法是帶模組路徑指名任務(https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835 、https://docs.gradle.org/current/userguide/multi_project_builds_intermediate.html)——第二批照這個方向,不採「關掉找不到就失敗」(測試名打錯會安靜通過)。變異測試工具預設只用同模組的測試,跨模組要明確開(https://mutants.rs/workspaces.html 、https://gradle-pitest-plugin.solidsoft.info/);Lumos 的選擇點用計劃綁定的測試、本來就可能跨模組,所以每支測試要用它自己所在模組的指令跑。Google 的差異式變異測試只變異改動行、用覆蓋挑測試(https://arxiv.org/abs/2102.11378),既有做法不變。

RETIRE-IF:六批都完成、而且第零批的版型語料連續 12 週沒有新增「認不得」的列時,這篇改 done;某一批做到一半發現它要修的缺口在消費專案 12 週內零觸發(治理帳與 Issue 都沒有紀錄),那一批可以縮成只留語料裡的對照列、不做機制。

## 調研結論(2026-12-15)

### 真實專案的長相

實際打開七個公開專案的設定檔與目錄(Now in Android、Tivi、Pocket Casts、DuckDuckGo、Signal、Element X、Bitwarden),六個超出我們驗過的那一種。會讓靠路徑判斷的工具出錯的長相:

| 長相 | 實例 | 工具會踩的坑 |
|---|---|---|
| 巢狀兩到三層(`feature/search/impl`) | Now in Android、Pocket Casts | 拿第一段路徑當模組;固定開頭清單認不得 |
| 模組名不等於資料夾(另外指定了資料夾) | DuckDuckGo:資料夾 `autofill/autofill-impl`,模組名 `:autofill-impl` | 把模組路徑各段當資料夾用的地方找錯位置 |
| 設定檔裡沒有靜態的模組清單(用迴圈或遞迴掃目錄產生) | Element X、DuckDuckGo | 讀設定檔的 include 清單得到零個(上一份計劃已決定不讀) |
| Gradle 專案根不在 git 根(`android/`) | React Native 官方要求的版型 | 只看 git 根的素材資料夾、只往下探三層的偵測 |
| 外掛包成自家名字 | Now in Android、Signal、Element X、Tivi:模組建置檔只剩自訂外掛名 | 靠建置檔字樣判「是不是 Android 模組」落空 |
| 產品風味讓任務名各模組不同 | Now in Android(demo、prod)、Bitwarden | 寫死 `testDebugUnitTest` 任務不存在;純 Kotlin 模組是 `test` |
| 跨平台模組的原始碼集 | Tivi;官方文件的 `commonTest`、`androidUnitTest`、新外掛的 `androidHostTest`、`androidDeviceTest` | 只認 `src/test` 會把這些測試當正式碼 |
| 測試專用模組 | 效能基準、基準設定檔模組(測試碼放 `src/main`) | 被當成正式碼 |
| 建置邏輯獨立成一包 | `build-logic`(根目錄或 `gradle/` 底下)、`buildSrc` | 換了資料夾名就被當成正式碼 |
| 模組數量級 | 公開專案十到數十個;Square 公開過超過 3,500 個 | 逐模組開工作樹、整棵樹走檔的成本 |

### Lumos 各機制在這些長相下的現況

逐項盤點(讀程式,少數標推論)的結果,依共同根因歸成七組:

- **根因一:一個平台只有一條跑測試的指令。**選擇點、殺傷力驗證、合約測試三處共用,別模組的測試找不到(2026-12-11 實測 33 支有 28 支跑不了)。這是唯一讓多模組專案「整道不能用」的缺口。
- **根因二:「這支檔是不是測試」有兩套判法,而且互相打架。**寬的一套認得 `src/` 底下名字以 Test 結尾或 test 開頭的資料夾(選擇點、測試防竄改用);窄的一套只認路徑裡有 `test` 一段、或 `src/test` 與 `src/androidTest`(新增告警與風險掃描的測試排除、情境題、架構對齊、測試地圖、每支檔有家、實機驗收的預設排除用)。跨平台模組與產品風味的測試集在窄的那套裡全部被當成正式碼:有的地方因此多擋多問(情境題、有家閘、實機驗收過嚴),有的地方因此安靜不查(只看測試碼的規則包規則、測試地圖、影響分析)。
- **根因三:把模組路徑各段直接當資料夾。**合併快篩的結果資料夾、逐測試覆蓋的資料檔位置、擋 Android 的 test 任務、錯誤提示裡的模組候選,四處。模組名不等於資料夾時,前兩處安靜退回慢路(不會判錯),第三處晚一步才失敗。(2026-12-16 註記:前兩處——結果資料夾、覆蓋資料檔——表內模組已修,改用表的鍵當資料夾,見 [[Projects/選擇點與人裁依模組換指令_計劃]];沒寫表的模組另外指定資料夾時仍在。)
- **根因四:任務名與模組種類靠形狀或字樣猜。**認得的單元測試任務名只有 `test` 與 `test<變體>UnitTest`;跨平台的任務名不認得(只影響加速,退回逐支跑)。判模組是不是 Android 靠建置檔字樣,外掛包成自家名字時判不出。
- **根因五:寫死的路徑開頭與相對位置。**設計審鏡頭與接手視圖只認六種開頭;重讀筆記補測試檔時要求測試與被改檔在同一層資料夾(Gradle 版型一律補不到,單模組也中);測試骨架挑字母序第一個 `src/test`。
- **根因六:不屬於任何模組、卻影響全部的檔沒人管。**根目錄的建置檔、設定檔、版本目錄、建置邏輯改了,實機驗收照舊判不用驗(上一份計劃已列為已知漏擋)。
- **根因七:假設 Gradle 專案根就是 git 根。**驗收素材與截圖基準只認 git 根的素材資料夾;Android 偵測只往下探三層、版本目錄只讀根目錄那一份。

另有一批不是程式缺口、是「要專案端把設定寫對」的地方(每個模組的規則檢查設定與基準檔、選擇點的略過資料夾、效能結果資料夾、Compose 指標的模組清單),以及文件與範本裡寫死單模組範例的地方。這兩類放第六批。

盤點時確認照常運作、不必動的:測試檔的發現(不看路徑、所有模組都掃得到)、用檔案清單佔位的規則檢查、回合結束檢查、情境題的切段、風險關鍵字、每支檔有家的反查、測試防竄改。

## 分批順序

每批一份自己的計劃、各自跑規格閘與審查;下面只寫每批的邊界與它消掉哪個根因。順序的理由:先有量尺(第零批),再修讓整道不能用的(第一批),再修波及最多道的(第二批),其餘依「安靜漏掉先於多擋」排。

0. **版型語料與實跑基線。**把上表每一種長相做成測試用的假專案樹(路徑取自公開專案的實際結構),加一張「每支共用判斷 × 每種長相 → 預期答案」的對照表,現在答錯的列先標成已知缺口、之後每批修掉就翻成必須通過。另建一個真的編得過的多模組實驗專案(巢狀、一個改過資料夾的模組、一個自家外掛名的模組、一個有產品風味的模組、一個純 Kotlin 模組;跨平台模組見〈待使用者裁決〉),每批做完在上面實跑那一批的機制。先有這把量尺,後面每批才講得出「修好了」是對著什麼。
1. **依模組選測試指令**(根因一、三;[[Issues/多模組專案只能設一條測試指令]])。平台設定多一張選填的「模組資料夾 → 測試指令」表,沒列到的照舊用原本那條;工具用測試名找到測試檔、用 [[Systems/gradle模組認法]] 認出模組、查表。任務名不自動拼:純 Kotlin、Android、有風味、跨平台模組的任務名各不相同,從資料夾推不出來。這一批拆成前後兩半,各一份計劃:
   - **前半:合約測試閘與一般殺傷力驗證**([[Projects/多模組依模組選測試指令_計劃]];表的寫法與共用查法的主說明在 [[Systems/test-profile-multiplatform]])。表的每一列在工具內部是一份「模組平台資料」:它沒有自己的平台名,只能用「平台名加模組資料夾」兩格查到,結果列與帳本的平台欄照舊是原平台名、另加一欄模組;殺傷力驗證依這兩格分組。原本寫的「每個模組成為一個有自己名字的衍生平台」不採:平台名與資料夾名都沒有禁用的字元,合成名字會撞;有名字就能被配方的平台欄或 `--platform` 手寫出來、繞過分組;而且放進平台清單會被十幾處當成使用者宣告的平台。
   - **後半:選擇點流程與情境題人裁**(已完成,2026-12-16:計劃 [[Projects/選擇點與人裁依模組換指令_計劃]],實驗專案實跑 [[Verification/選擇點與人裁依模組換指令實驗專案實跑]];下面是開這一半時寫的邊界,留作紀錄)。後半守「選擇點依模組換指令」的測試固定取名 t_choice_kill_module_cmd(放在測試總檔):有四行回頭條件綁著「這個測試名出現」([[Systems/test-profile-multiplatform]]、[[Systems/guard-kill]]、[[Systems/棧別提問表態閘]]、[[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] 各一行,到期日 2027-01-31;2026-12-16 後半做完,四行都已結案),後半實作時照這個名字取,要換名字就同一次把那四行一起改。原本想綁後半計劃的狀態,但回頭條件不收還不存在的筆記,而綁總路線的狀態要等六批全做完才會成立。選擇點流程裡十幾處依平台名記的狀態(到齊判定、覆蓋快取、斷路器、換候選時的配方過濾)在同一個平台名拆成多組時會互相蓋掉(2026-12-15 讀程式確認),前半既然不給模組名字,這些狀態怎麼分開由後半計劃決定。結果資料夾與覆蓋資料檔的位置改從表的鍵(本來就是資料夾)算、不再把模組路徑當資料夾(根因三的前兩處),也歸後半——那兩處都在選擇點的覆蓋流程裡。人裁進殺傷力驗證之前那兩道只讀平台指令的事前檢查,要跟執行一起換。後半做完之前,這兩條路在有表的專案上只用平台那一條指令(2026-12-16 起已照模組換)。
2. **測試判法統一**(根因二)。兩套判法併成一支共用的原始碼集分類:給一支檔的路徑,回正式碼、本機測試、裝置測試三者之一,名單照 Android、Kotlin 跨平台官方文件的原始碼集命名(含新外掛改的名字與變體後綴);各道閘改呼叫它,原本各自的差異(例如測試防竄改另認檔名)留在呼叫端。規則包裡只看測試碼的規則,檔案樣式一起改寬。測試專用模組(測試碼在 `src/main`)靠專案宣告。這一批拆成前後兩半,各一份計劃(上面是開這一批時寫的邊界,留作紀錄;「名單」實際做成名字形狀——官方預設名有固定前綴、變體名是專案自己取的,名單列不完,理由與查到的做法見 [[Projects/原始碼集分類統一判測試_計劃]] 的 PRIOR-ART):
   - **前一半:共用的原始碼集分類與各道閘改接**(已完成,2026-12-17:計劃 [[Projects/原始碼集分類統一判測試_計劃]];規則的主說明在 [[Systems/gradle模組認法]])。做了:一支只看名字形狀的分類(正式碼、本機測試、裝置測試);風險掃描的提問類(棧別題、情境題、決策列、角色、不可逆提示)、每支檔有家、選擇點改問它;實機驗收預設排除只用其中有官方保證的那一半(`test`、`androidTest` 開頭)。沒做的見下一項。
   - **後一半:專案宣告**(已完成,2026-12-17:計劃 [[Projects/原始碼集專案宣告_計劃]];規則的主說明在 [[Systems/gradle模組認法]]〈專案宣告〉)。做了:專案在主線設定的 `source_sets` 明寫某個資料夾是測試或正式碼,蓋在名字規則上面;風險掃描的提問類(健檢的不可逆提示除外)、情境段、角色鏡頭、每支檔有家、選擇點照宣告回答;宣告一律讀主線可信版本。開這一半之前列的其他項目逐項的去向:測試地圖不改;架構對齊與舊檔清單不跟;測試原始碼集裡的風險型樣照掃、照算分級,也不讀宣告;測試防竄改、Room 守衛、選擇點算覆蓋三支寬判法不併;規則包的檔案樣式不改、新增告警閘照舊只把字面樣式當測試;實機驗收預設排除不變、也不讀宣告(用它自己的 `exclude`);測試專用模組、名字以 Test 結尾的正式碼、自訂測試套件名用宣告處理;舊跨平台版面不用處理(只分測試與正式碼時沒有差別);版型語料留下的「測試輔助模組」可以宣告成測試,「建置邏輯」照舊當正式碼。每一項的理由在那份計劃的〈不做〉。開這一半之前寫的清單留作紀錄:測試地圖改不改問共用分類;架構對齊與舊檔清單要不要跟;測試原始碼集裡的風險型樣要不要跳過(前一半刻意照掃、照算分級);測試防竄改、Room 守衛、選擇點算覆蓋三支寬判法要不要併進共用分類;規則包裡只看測試碼的規則的檔案樣式改寬,連同新增告警閘與風險掃描對這些檔答案不一致的收尾;專案宣告——測試專用模組、名字以 Test 結尾的正式碼(例:產品風味 abTest)、自訂測試套件名、舊跨平台版面(`androidTest` 指本機測試),而且宣告要讀主線那一版的設定;實機驗收預設排除要不要連以 Test 結尾的測試原始碼集(`commonTest`、`androidUnitTest` 這類)一起排除——前一半只排除 `test`、`androidTest` 開頭的,因為以 Test 結尾的沒有官方保證不是產品風味,這要靠專案宣告才分得出來;[[Projects/Android多模組版型語料與基線_計劃]] 留給第二批裁的「測試輔助模組、建置邏輯」兩類。
3. **路徑開頭與相對位置**(根因五;[[Issues/設計審鏡頭與接手視圖只認固定開頭的路徑]])。鏡頭與接手視圖改認專案實際有的頂層資料夾(工具裡改檔前推筆記已有同一種做法),略過了幾支、是哪幾支要印出來;重讀筆記補測試檔改用「同模組、同套件路徑、不同原始碼集」對應;測試骨架找目錄改成從被測檔所在模組找。(已完成,2026-12-17:計劃 [[Projects/路徑開頭與測試對應跟著模組走_計劃]],實驗專案實跑 [[Verification/2026-12-17_路徑開頭與測試骨架跟著模組走_實跑]]。沒做的一件:測試骨架不認 `commonTest` 這類跨平台與變體的測試資料夾,要找哪些名字是測試平台設定決定的,跟第五批的模組種類一起看。)
4. **影響全部的檔與子資料夾裡的 Gradle 根**(根因六、七)。實機驗收對「不屬於任何模組的 Gradle 檔與建置邏輯」的改動預設要求重驗(借 Android 官方受影響模組偵測的安全預設),留一個明列的免除清單;驗收素材、截圖基準、Android 偵測、版本目錄改成以平台根為準。「Gradle 專案根在子資料夾」這個版型,第一批前半的共用查法已經照它處理:認模組從平台根往下認,模組指令表的鍵從平台根寫起(例 `android/core/money`),這一批不用再為選指令做事。
5. **模組種類與任務名**(根因四、根因三的後兩處)。判模組種類改用旁證(有清單檔或資源資料夾是 Android、有共用原始碼集是跨平台),判不出時明講、不預設成任何一種;擋 Android 的 test 任務改成判不出時不擋但印出判不出。跨平台任務名要不要讓合併快篩與覆蓋認得,見〈待使用者裁決〉。
6. **設定產生、文件與範本。**初始化時掃出有建置檔的資料夾、印出第一批那張表的骨架(只列資料夾,任務名留給人填);規則檢查在多模組下每模組設定與基準檔的寫法、整專案命令的報告怎麼集中,寫進 skill;文件與範本裡的單模組範例補上多模組寫法。最後在實驗專案上把推送前每一道完整跑一次,結果寫成驗證紀錄,四篇 Issue 逐篇對〈什麼條件算修好〉。

## 不做

- 不解析設定檔的模組清單、不在推送前跑 Gradle 取專案模型(上一份計劃的裁定:[[Systems/gradle模組認法]];調研再次確認有專案的設定檔裡根本沒有靜態清單)。
- 不自動產生或改寫測試任務名。
- 不做「改了 library 模組就沿依賴圖找出受影響的 App」:官方沒有判準,取得依賴圖要跑 Gradle;照舊由專案明列哪些資料夾會進 App。
- 不替 Maven、Bazel 或其他建置工具認模組。
- 不保證加速路徑(合併快篩、逐測試覆蓋、合批編譯)在每一種長相都開得起來:認不得時退回逐支跑是對的,只要求它退回時講得出原因。

## 待使用者裁決

1. **跨平台模組(Kotlin Multiplatform)做到哪裡。**建議:第二批的測試判法認得它的原始碼集(一張名單,便宜,而且不認的後果是安靜漏查;2026-12-17 註:實際做成名字形狀、不是名單,理由見 [[Projects/原始碼集分類統一判測試_計劃]] 的 PRIOR-ART);第一批的指令表本來就讓人明寫任務名,所以跑得起來;合併快篩、覆蓋、合批編譯對它的任務名不做,退回逐支跑。實驗專案先不放跨平台模組,等有消費專案真的用到再補。另一個選項是一次做到加速路徑都支援,代價是第零批的實驗專案與第五批都明顯變大。
2. **根目錄的 Gradle 檔改了要不要預設要求重驗實機。**建議要(第四批):這是業界共同的安全預設,不要的話要寫理由。代價是升版本目錄這類常見改動每次都要重驗,所以要有免除清單。
3. **順序。**建議照上面零到六;如果有消費專案正卡在某一道,那一批可以提前,但第零批要先做。
4. **實驗專案誰建。**建議由編排者照公開專案的結構自建一個最小的(不含任何業務碼),放在既有實驗專案旁邊。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 先建版型語料再修(第零批) | 七個公開專案有六個超出已驗過的長相;[[Systems/診斷迴圈先行]] 要求先有會翻紅的指令 | https://raw.githubusercontent.com/android/nowinandroid/main/settings.gradle.kts ;https://raw.githubusercontent.com/duckduckgo/Android/develop/settings.gradle ;https://raw.githubusercontent.com/element-hq/element-x-android/develop/settings.gradle.kts ;https://raw.githubusercontent.com/Automattic/pocket-casts-android/main/settings.gradle.kts |
| 每個模組各有自己的測試指令、帶模組路徑指名(第一批) | 從根目錄廣播測試篩選,沒有那支測試的模組會失敗;不帶路徑的任務名會在往下所有有該任務的專案執行 | https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835 ;https://docs.gradle.org/current/userguide/multi_project_builds_intermediate.html |
| 不關「找不到就失敗」 | 那個開關預設開;關掉之後測試名打錯會安靜通過(後半是推論,官方沒寫) | https://docs.gradle.org/current/javadoc/org/gradle/api/tasks/testing/TestFilter.html |
| 任務名不自動拼 | Android 是 `test<變體>UnitTest`、頂層 test 會跑每個變體;跨平台是另一組名字;新外掛又不同 | https://developer.android.com/studio/test/command-line ;https://kotlinlang.org/docs/multiplatform/multiplatform-run-tests.html ;https://developer.android.com/kotlin/multiplatform/plugin |
| 表的鍵用資料夾、不用模組路徑 | 模組路徑預設對到資料夾,但可另外指定;實際專案有這樣做的 | https://docs.gradle.org/current/dsl/org.gradle.api.initialization.Settings.html ;https://raw.githubusercontent.com/duckduckgo/Android/develop/settings.gradle |
| 沒有名字的模組平台資料(用平台名加模組資料夾兩格查)、殺傷力驗證依平台加模組分組(第一批前半;原本寫的有名字的衍生平台不採) | 合成的平台名會撞名、能被配方的平台欄或 `--platform` 手寫出來,放進平台清單會被當成使用者宣告的平台;選擇點流程依平台名記的狀態在同名拆組後會互蓋,這一點留給後半計劃處理 | [[Projects/多模組依模組選測試指令_計劃]]〈設定與載入〉〈一般殺傷力驗證〉;2026-12-15 讀程式:`scripts/lumos` 的合併快篩、準備物件、選擇點執行物件 |
| 每支測試用它所在模組的指令 | 變異測試工具預設只用同模組測試、跨模組要明確開;Lumos 用計劃綁定的測試,可能跨模組 | https://mutants.rs/workspaces.html ;https://gradle-pitest-plugin.solidsoft.info/ |
| 原始碼集名單(第二批;前一半實際做成名字形狀) | 官方對本機測試、裝置測試原始碼集的命名;新外掛改名;跨平台舊版型同名不同義;逐條機制的依據在 [[Projects/原始碼集分類統一判測試_計劃]]〈依據來源〉 | https://developer.android.com/studio/test/test-in-android-studio ;https://developer.android.com/build/build-variants ;https://developer.android.com/kotlin/multiplatform/plugin ;https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html ;https://developer.android.com/studio/preview/compose-screenshot-testing |
| 不屬於任何模組的檔預設當全部受影響(第四批) | Android 官方的受影響模組偵測這樣做;Dropbox 版要專案明列 | https://android.googlesource.com/platform/frameworks/support/+/androidx-main/buildSrc/private/src/main/kotlin/androidx/build/dependencyTracker/AffectedModuleDetector.kt ;https://github.com/dropbox/AffectedModuleDetector |
| Gradle 根在子資料夾要支援 | React Native 官方要求把 Android 專案放進 `android` 子資料夾 | https://reactnative.dev/docs/integration-with-existing-apps |
| 模組種類用旁證、判不出要講(第五批) | 四個公開專案的模組建置檔只有自家外掛名 | https://raw.githubusercontent.com/android/nowinandroid/main/core/data/build.gradle.kts ;https://raw.githubusercontent.com/signalapp/Signal-Android/main/core/util/build.gradle.kts |
| 規則檢查每模組的設定與型別資訊寫進說明(第六批) | detekt 沒有類別路徑時需要型別的規則不跑;基準檔依來源集命名 | https://detekt.dev/docs/gettingstarted/type-resolution/ ;https://detekt.dev/docs/gettingstarted/gradle/ |
| 多開工作樹的成本可靠本機建置快取降低(2026-12-15 實測約省一半,見 [[Verification/Android多模組實驗專案實跑基線]]);第一批前半的決定是不替殺傷力驗證開快取、不設組數上限,理由見〈實務隱患〉成本那一條 | 官方:本機建置快取可重用本機任何位置先前建置的輸出,預設沒開,輸入要可搬移 | https://docs.gradle.org/current/userguide/build_cache.html ;https://docs.gradle.org/current/userguide/build_cache_concepts.html |

## 實務隱患

- 範圍:這篇只排順序,不改程式;每批的風險在各批計劃裡逐類答。
- 調研的限制:上網那三路有幾條只看到搜尋摘要沒開原頁(合併報告格式、只重查改動模組會漏下游、Android 的含依賴統一覆蓋報告等),各批用到時要重查原頁;逐項盤點裡標推論的幾項(子資料夾素材、架構測試建議位置、Compose 提醒)要在第零批的實驗專案上實跑確認。
- 成本:第一批讓每個有自己指令的模組各開一棵隔離工作樹,模組多時 Gradle 多編幾次。2026-12-15 在實驗專案量到:全新工作樹第一次跑一支測試約 34 到 52 秒,開本機建置快取降到約 16 到 27 秒(每格只量一次,只能支持「約省一半」;[[Verification/Android多模組實驗專案實跑基線]])。第一批前半的決定是不設組數上限、也不替殺傷力驗證開建置快取([[Projects/多模組依模組選測試指令_計劃]]〈不做〉):在五個模組的實驗專案上量到每組多半分鐘到一分鐘,各組依序跑、跑完一組就拆掉那棵樹,不疊加資源,只會跑得久;(2026-12-16 註記:後半改成同一個平台的各組共用一棵樹,見 [[Projects/選擇點與人裁依模組換指令_計劃]]〈共用工作樹〉;小型實驗專案上換模組多付約 0 到 1.5 秒,見 [[Verification/選擇點與人裁依模組換指令實驗專案實跑]],大專案沒量過。)每一組都是使用者自己列進表的模組,少跑一組就是有配方沒驗。使用者要快取可以自己把 `--build-cache` 寫進指令(開快取時,輸入沒變的測試任務會直接取快取而不執行;壞法改了原始碼、輸入有變,那一次照樣會跑)。幾十個模組的真實專案每組從零編譯要多久沒有量過。
- 已排除:金流:只改工具怎麼認檔與選指令,不碰金額與交易。
- 已排除:對外送出:不送出任何東西。
- 已排除:不可逆:不改資料;每批都能 revert。
REVISIT:2027-01-15 第零批的語料與實驗專案建好了沒;沒有的話在這裡寫明卡在哪
REVISIT:2027-03-15 六批各自的狀態;還沒開工的批,對著治理帳與 Issue 看它要修的缺口有沒有人踩到,照 RETIRE-IF 判要不要縮
