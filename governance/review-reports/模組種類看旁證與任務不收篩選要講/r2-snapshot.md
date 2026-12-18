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
  - Systems/棧別提問表態閘
  - Systems/guard-kill
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]]"
  - "[[Projects/選擇點與人裁依模組換指令_計劃]]"
---
# 模組種類看旁證與任務不收篩選要講_計劃

白話:Android 模組的 `test` 任務不能只跑一支測試(它不收 `--tests`),工具在跑殺傷力驗證之前有一道檢查會擋下這種寫法、告訴人該改成哪個任務。這道檢查靠建置檔裡的字樣認「這個模組是不是 Android」;大型多模組專案常把外掛包成自家名字,建置檔裡只剩一行 `id("lab.android.library")`,檢查認不出、放行,要等 Gradle 真的跑起來才失敗,失敗的說明只有「基準不綠」。這份計劃做三件事:認 Android 多看模組資料夾裡的旁證;認不出而 Gradle 真的回報「這個任務不收 `--tests`」時,把這句翻成該怎麼改;合併快篩因為任務名不認得而不合併時,講明它只認哪種寫法。這是 [[Projects/Android多模組支援總路線_計劃]] 第五批。總路線把多模組的問題歸成七個根因、分七批做(第零批到第六批);這一批對的是根因四(任務名與模組種類靠形狀或字樣猜)與根因三剩下的兩處(把模組路徑各段直接當資料夾:擋 Android 的 test 任務、錯誤提示裡的模組候選)——前一處改成失敗時講明,後一處確認已經有講、不改(〈不做〉)。

## 名詞

- **殺傷力驗證**:把正式碼故意改壞一處,跑守著它的那支測試,測試翻紅才算這支測試抓得到錯。三條路會跑它:`lumos guard kill`(驗合約筆記綁的測試)、`lumos choice-kill`(**改動選擇點**:推送前對這次改到的每一行正式碼挑一個壞法,看有沒有測試守住)、`lumos situation-rule`(**情境題人裁**:Android 寫法的情境題在規格沒寫時,由人同意把一條新條款寫回計劃,寫回之前先驗綁的測試抓得到錯)。
- **結果列**:殺傷力驗證每跑一條交一筆結果,欄位有判定(`verdict`)、說明(`detail`,自由文字)、輸出的最後一小段(`tail`)、失敗摘錄(`fail_excerpt`,從輸出挑出的錯誤行)。
- **測試指令**:專案在 `.lumos/config.json` 寫的 `run_cmd`,裡面的 `{method}` 會換成測試名。Gradle 專案通常是 `./gradlew :<模組>:<任務> --tests '*{method}'`。多模組專案另有**模組指令表**(`module_cmds`):鍵是模組資料夾、值是那個模組的測試指令;程式裡把表的鍵當參數 `module_dir` 往下傳。
- **平台根**:專案在設定寫的、執行測試指令的那個資料夾(沒寫就是 repo 根)。
- **骨架的佔位字**:`lumos init` 替新專案產生設定骨架時,Android 專案的測試指令裡模組名先寫成 `YOUR_MODULE`,要人換成實際的模組。
- **基準**:改壞之前先照測試指令跑一次那支測試,要是綠的才往下做;不綠就停,結果記「基準不綠」(判定 `abort`,說明欄 `detail` 寫 `baseline 非綠(rc=…)`)。
- **Android 的 `test` 任務**:Android 模組每一種建置組合叫一個變體(建置類型 debug、release,乘上產品風味 flavor);Android 建置外掛替每個變體各建一個單元測試任務(`testDebugUnitTest`、`testFreeDebugUnitTest`),模組的 `test` 只是把它們串起來一起跑的彙總任務,不是 Gradle 的測試任務類型,所以不收 `--tests`。純 JVM 模組的 `test` 是測試任務類型,收。
- **事前檢查**:`_situation_rule_android_cmd_problem`。跑殺傷力之前看測試指令:還留著骨架的佔位字、或任務清單裡有「擋下的 test 任務」就不跑,印要改哪個設定鍵與正確格式。擋下的 test 任務由 `_gradle_blocked_tasks` 判:沒有模組前綴的 `test`(看整個平台根是不是 Android 專案),或 `<模組>:test`(改之前只看那個模組資料夾自己的建置檔字樣;這份改成沒有字樣再看模組資料夾的旁證)。
- **建置檔字樣**:`_KT_BUILD_ANDROID`。剝掉註解的建置檔文字裡有 `com.android.`、有 `libs.plugins.android` 這串字(版本目錄別名以 android 當第一段的)、或有一行以 `android {` 開頭(前面只能有空格或 tab),就認成 Android。
- **事後翻譯**:這份計劃範圍 2 的簡稱——殺傷力驗證的基準跑失敗之後,把 Gradle 印的那句英文接成一句中文的原因與改法。
- **自家外掛名**:專案把「套用 Android 外掛加一串共用設定」包成自己的外掛(convention plugin),模組的建置檔只寫自家的名字(`id("lab.android.library")`、`alias(libs.plugins.nowinandroid.android.library)`)。
- **旁證**:不讀建置檔,看模組資料夾裡有沒有只有 Android 模組才會有的東西(清單檔、資源資料夾、裝置測試的原始碼集)。
- **合併快篩**:`lumos choice-kill` 的加速。同一個模組的多支測試先用一次 Gradle 呼叫一起跑,全部存活就不用逐支跑。只認一種指令寫法,認不得就照逐支跑(慢,判定相同),並印一行「這次不合併(指令形狀不支援),照逐支跑」;不合併的原因另記在這次執行的狀態物件裡(`mg.plats`,每個平台一筆,原因只用一張固定清單裡的字串)。同一條線上另有兩種加速:**覆蓋**(先量每支測試跑到哪些行,只跑碰得到那一行的測試)與**合批編譯**(好幾個壞法一次編譯)。
- **跨平台模組**:Kotlin Multiplatform 模組。測試任務叫 `jvmTest`、`testAndroidHostTest` 這類,不是 `test<變體>UnitTest`。
- **版型語料測試**:`t_android_layout_corpus`。把多模組各種長相丟給每支判斷,答錯的格子要正好等於一張「已知答錯清單」;修掉一格就從清單移走。
- **多模組實驗專案**:這台機器上的 `~/harness/lumos-android-lab-multimodule`,第零批建的對照專案。

## 為什麼

- 2026-12-19 在多模組實驗專案實跑(主線 7b0bb0231 的工具)。四個模組的建置檔與資料夾:

  | 模組 | 建置檔 | 清單檔、資源資料夾、android 區塊 | 事前檢查對 `<模組>:test` | 實際 |
  |---|---|---|---|---|
  | `:app` | 直寫 Android 外掛加 android 區塊 | 有 | 擋 | 該擋 |
  | `:core:money` | 只有 `id("lab.jvm.library")` | 沒有 | 不擋 | 不該擋(純 JVM) |
  | `:feature:checkout:impl` | 只有 `id("lab.android.library")` | 都沒有 | 不擋 | 該擋(Android) |
  | `:legacy-pay`(資料夾另外指定成 `payments/legacy-pay-impl`) | 只有 `id("lab.android.library")` | 都沒有 | 不擋(模組路徑各段接起來對不到資料夾) | 該擋(Android) |

  後兩個真的跑 `./gradlew :feature:checkout:impl:test --tests '…' --offline -q`:一秒內失敗,Gradle 印 `Problem configuring task :feature:checkout:impl:test from command line.` 與 `> Unknown command-line option '--tests'.`。工具把這次記成「基準不綠」,說明欄只有離開碼;要改成哪個任務得自己從摘錄裡的英文推。
- 實驗專案這兩個模組是刻意做成最難認的樣子:連旁證都沒有(名稱空間由自家外掛算)。公開專案比較常見的長相是自家外掛名加一個 `android { namespace = … }` 區塊(現有字樣已認得),或沒有 android 區塊但有清單檔、資源資料夾。所以旁證補得到一部分,補不到的要靠 Gradle 自己的回報。
- PRIOR-ART:查了三件。①Android 官方「從命令列測試」寫只跑一支測試要用帶變體的任務加 `--tests`(https://developer.android.com/studio/test/command-line);Gradle 官方寫 `--tests` 是測試任務類型的命令列選項(https://docs.gradle.org/current/userguide/java_testing.html#test_filtering)——彙總任務沒有這個選項,所以 Gradle 回的那句是確定的訊號,不是猜。採用:認到那句就翻成改法。②靠外掛名字猜(名字裡有 `android` 就算 Android):公開專案 nowinandroid 的 `lint` 模組是純 JVM(`java-library` 加 `kotlin("jvm")`),卻套了名叫 `nowinandroid.android.lint` 的自家外掛(https://raw.githubusercontent.com/android/nowinandroid/main/lint/build.gradle.kts)——照名字猜會擋掉它合法的 `test`。不採。③IDE 與分析工具認模組種類的做法是跑 Gradle 問它的專案模型;事前檢查是在跑測試之前的便宜檢查,為了它先跑一次 Gradle 設定階段(大專案數十秒)不划算(https://docs.gradle.org/current/userguide/tooling_api.html )。不採。旁證用的三種東西(`src/main/AndroidManifest.xml`、`src/main/res`、`src/androidTest`)照 Android 官方的專案結構頁(模組的 `src/main/` 底下有清單檔與 `res/`;https://developer.android.com/studio/projects )與測試設定頁(裝置測試放 `src/androidTest/`;https://developer.android.com/studio/test/advanced-test-setup )。
- RETIRE-IF:旁證——有人回報純 JVM 模組因為某一種旁證被誤擋,拿掉那一種;三種都拿掉就整支撤。事後翻譯——實跑時 Gradle 回的句子跟認的字樣對不上(Gradle 改了訊息),改字樣;Gradle 改成彙總任務也收 `--tests` 就撤。合併那句補充——合併快篩認得的任務名變多時改寫;合併快篩撤掉時一起撤。

## 需求原話

- 使用者 2026-12-15:「多模組這件事排進項目裡，大型專案應該都是多模組的架構」。
- 總路線第五批(使用者裁:照建議):「判模組種類改用旁證(有清單檔或資源資料夾是 Android、有共用原始碼集是跨平台),判不出時明講、不預設成任何一種;擋 Android 的 test 任務改成判不出時不擋但印出判不出。跨平台任務名要不要讓合併快篩與覆蓋認得,見〈待使用者裁決〉。」待裁決那一題使用者裁照建議:合併快篩、覆蓋、合批編譯對跨平台的任務名不做,退回逐支跑。
- 跟原話的差別(AI 依授權代裁,授權原話:「無人值守，我授權你全權決定，直到這個議題搞定為止」):
  - 「判不出時印出判不出」不在事前檢查那一刻印,改成 Gradle 真的回報這個任務不收 `--tests` 時才講。理由:事前判不出的模組有兩種,實際是 Android(上表後兩列)與實際是純 JVM(`:core:money`,建置檔同樣只有自家外掛名)。事前印的話,後一種每次跑都會多一行對不上事實的提醒(它的 `test` 是對的);前一種緊接著就會失敗,那時 Gradle 的回報是確定的、提醒是多餘的。兩種情形事前那一行都沒有用處,事後那一句兩種都講對(純 JVM 的根本不會出現)。效果相同的部分:不再安靜——認不出而寫錯的,失敗時講明原因與改法。
  - 「有共用原始碼集是跨平台」這個旁證不做:目前沒有哪一道檢查會因為「這個模組是跨平台」而改變行為(合併快篩看的是任務名,不看模組種類),認出來沒有地方用。跨平台模組把測試指令寫成 `<模組>:test --tests` 時,由事後翻譯那一句講(Gradle 回的是同一句)。
  - 模組種類不做成一支回「Android、JVM、跨平台、判不出」的共用函式,只做「有沒有 Android 的證據」這一問:唯一的消費者是擋 `test` 任務,它只需要這一問。
  - 第三批留下的「測試骨架不認 `commonTest`」不做,理由寫在〈不做〉。

## 現況

- `_gradle_blocked_tasks(tasks, proot, module_dir=None)`:頂層的 `test`、`:test` 看 `_android_build_texts(proot)` 讀到的文字有沒有建置檔字樣;`<模組>:test` 看模組資料夾那一層的建置檔(`_android_build_texts(資料夾, max_depth=0)`)有沒有。模組資料夾:呼叫端給了 `module_dir`(模組指令表的鍵)就用它,沒給就把模組路徑各段接在平台根後面。資料夾不存在時讀到空清單、不擋。
- 它只有一個呼叫端 `_situation_rule_android_cmd_problem`,後者被情境題人裁(`_situation_rule_platform_for`)與選擇點(`_choice_kill_precheck`)呼叫;`lumos guard kill` 不經過事前檢查,直接跑基準。
- 基準不綠的結果列在兩處組出來:`cmd_guard_kill` 逐支跑的那一段,與合併快篩通過之後交結果列的那一段(`baseline 非綠(rc=…)`)。兩處都把輸出的失敗摘錄(`_kill_fail_excerpt`,會摘 `* What went wrong:` 那一段)放進 `fail_excerpt` 欄;選擇點的 C# 跑法已經在說明欄用分號多接幾句原因。
- 合併快篩:`_kill_merge_ready` 問 `_choice_merge_shape`,認不得就交 `_kill_merge_off` 記原因「指令形狀不支援」並印一行;C# 平台另接一句補充(合併快篩只認 Gradle、改指令也不會合併)。`_choice_merge_shape` 認的任務名由 `_gradle_unit_test_task` 判:帶模組路徑、最後一段是 `test` 或 `test<變體>UnitTest`。
- 事前檢查擋下時印的「模組候選」那一行已經寫明「從 --file 往上最近一層有 build.gradle(.kts) 的資料夾推的;模組用 projectDir 改過目錄時照實際填」。
- 版型語料測試的已知答錯清單裡,歸這一批的格子:任務名 `jvmTest`、`testAndroidHostTest`(合併快篩不認得);模組是不是 Android 的「自家外掛別名」「自家外掛 id」;模組路徑到資料夾的 `:legacy-pay`。

## 範圍

1. 擋 Android 的 `test` 任務時,模組資料夾有 Android 旁證也算 Android;擋下的訊息點名這次判成 Android 的依據是什麼(建置檔字樣,或看到的那一種旁證)。
2. 基準不綠而 Gradle 的輸出是「這個任務不收 `--tests`」時,結果列的說明欄與失敗摘錄都帶一句:哪個任務、改成什麼。
3. 合併快篩因為指令形狀不合併、不是 C# 平台、而測試指令是 Gradle 指令時,那一行接一句講它只認哪種寫法。
4. 版型語料測試那張表改問新的判斷並補列;筆記同步(〈同步清單〉)。

## 做法

### 旁證(範圍 1)

1. 新增 `_gradle_android_evidence(mdir)`,放在 `_gradle_blocked_tasks` 前面。回字串(看到的第一種旁證,照下面 a、b、c 的順序)或 None:
   - a. `mdir/src/main/AndroidManifest.xml` 是檔 → `"src/main/AndroidManifest.xml"`。
   - b. `mdir/src/main/res` 是資料夾 → `"src/main/res"`。
   - c. `mdir/src` 底下有資料夾,名字交給既有的原始碼集分類 `_srcset_name_kind` 判出來是裝置測試(`androidTest`、後面接大寫開頭的變體名、以及跨平台 Android 目標的 `androidInstrumentedTest` 等)→ `"src/<那個名字>"`;有好幾個時取名字排序最前面的。列 `src` 拿到的是磁碟上實際的名字,大小寫不同的(`androidtest`)不算。
   - `mdir` 是 None、不存在、不是資料夾、讀不了(`OSError`)→ None。跟著符號連結看(Gradle 建置時也跟著)。只看在不在,不讀內容。a、b 兩種是直接問那條路徑在不在,在大小寫不分的檔案系統(macOS 預設)上 `src/main/RES` 也算在——那種檔案系統上 Gradle 自己也讀得到它。
2. 新增 `_gradle_module_android(mdir)`,回「判成 Android 的依據」一句或 None:那一層建置檔有建置檔字樣(現在的判法,`_android_build_texts(mdir, max_depth=0)`)→ `"建置檔有 Android 外掛字樣"`;否則 `_gradle_android_evidence(mdir)` 回了旁證 → `"模組資料夾有 <旁證>"`;都沒有 → None。
3. `_gradle_blocked_tasks` 多一個選填參數 `why=None`(字典;照 `_gradle_args_tasks` 的 `values` 那種「呼叫端給一個字典、函式往裡面填」的既有寫法)。判 `<模組>:test` 的那一行改成問 `_gradle_module_android`,回了依據就擋,`why` 有給時記 `why[任務] = 依據`。頂層的 `test`、`:test` 判法不動(看整個平台根讀到的建置檔字樣,不看旁證),擋下時記 `why[任務] = "平台根的建置檔有 Android 外掛字樣"`(指令用 `-p <資料夾>` 時,函式拿到的「平台根」就是那個資料夾,依據句照樣寫這一句、不另分兩種字)。回傳(擋下的任務清單)不變;不給 `why` 時跟改之前只差多擋有旁證的模組。
4. `_situation_rule_android_cmd_problem` 叫它時給 `why`,每個擋下的任務的原因句在原本的字後面接依據:`任務 <任務> 是 Android 的 test 任務,不收 --tests、也不會只跑那一支(判成 Android 的依據:<依據>)`。原本的字不動(既有測試比對得到),其餘各行不動。
5. 判不出的情形照舊不擋、事前不印東西,由範圍 2 在失敗時講:建置檔只有自家外掛名、沒有旁證;模組路徑對不到資料夾;模組路徑有一段不是英數字、底線、點、連字號(現有的 `_gradle_test_module` 拆不出這種名字,連給了 `module_dir` 也不會進到看模組的那一步);用 `-p <模組資料夾> test` 的寫法(算頂層的 `test`,看的是那個資料夾往下讀到的建置檔字樣,不看旁證)。

### 事後翻譯(範圍 2)

1. 新增 `_kill_gradle_tests_hint(out)`,放在 `_kill_fail_excerpt` 旁邊(名字跟著這一帶的 `_kill_` 開頭)。做法:輸出全文先用既有的 `_ANSI_RE` 剝掉終端色碼(Gradle 的主控台開成色彩模式時,第二行的 `> ` 會被色碼夾住),再照 `_kill_fail_excerpt` 的切法逐行看(用 `\n` 切、行尾的 `\r` 去掉);找相鄰的兩行——前一行整行是 `Problem configuring task <任務> from command line.`(`<任務>` 是中間任何非空的字)、後一行整行正好是 `> Unknown command-line option '--tests'.`。行首行尾多了別的字、兩行之間隔了別的行、單獨出現後一行,都不算。有好幾組時取第一組。逐行整行比對,不對整份輸出跑一條跨行的正則(輸出上限 256KB,整份跑沒錨定的正則在病態輸入上會是二次方)。
2. 找到就回一句,任務名先過 `_kill_esc` 再截 60 字:
   - 任務路徑最後一段正好是 `test`:`Gradle 回報任務 <任務> 不收 --tests:測試指令的任務改成帶變體的單元測試任務(例 test<Variant>UnitTest;有 flavor 時 test<Flavor>DebugUnitTest;./gradlew tasks --all 看實際名稱)`。
   - 其他任務名(`check`、`build`、裝置測試的 `connected…`、跨平台的彙總任務):`Gradle 回報任務 <任務> 不收 --tests:它不是單一的測試任務,測試指令改用收 --tests 的那一個(./gradlew tasks --all 看實際名稱)`。不對這些任務建議 `test<Variant>UnitTest`(對裝置測試是錯的)。
   - 找不到回空字串。兩句連同 60 字的任務名都不到 200 字:失敗摘錄每行截 200 字、情境題人裁印說明欄截 300 字,都放得下。
3. 兩處組「基準不綠」結果列的地方(`cmd_guard_kill` 逐支跑的那一段、`_kill_merge_emit`),回了句子就放兩個欄,照選擇點 C# 跑法在同一處的既有寫法(原因同時進說明欄與失敗摘錄的開頭):說明欄在原本的字後面接 `;` 加這一句;失敗摘錄把這一句放第一行、原本的摘錄接在後面,接好之後整個截 `_KILL_EXCERPT_MAX` 字(原本的摘錄自己已經截在這個上限;接上翻譯句後再截一次,翻譯句在最前面不會被截掉)。回空字串時兩欄跟改之前逐字相同。判定、`tail` 不動。
4. 為什麼兩欄都放:三條路讀的欄不一樣。`lumos guard kill` 印說明欄;情境題人裁先印失敗摘錄(前幾行)再印說明欄;選擇點在某個壞法的測試全部基準不綠時,原因取「失敗摘錄,沒有才退回說明欄」(`_choice_kill_judge`),印出與記帳的都是那一段——只放說明欄的話選擇點看不到。三條路都不用各自再接。

### 合併那一行(範圍 3)

- `_kill_merge_ready` 在指令形狀不支援、不是 C# 平台、而且 `_gradle_task_list` 在測試指令裡找得到 Gradle 段時,交給 `_kill_merge_off` 的補充句是:`合併快篩只認一個帶模組路徑的任務 test 或 test<變體>UnitTest、用 --tests 帶 {method} 的寫法;其他任務名(例:跨平台的 jvmTest)照逐支跑,判定不受影響`。記進 `mg.plats` 的原因字串不變(固定清單)。
- 不是 Gradle 指令的(找不到 Gradle 段)照舊只印原句;C# 平台照舊是它自己那一句。
- `_gradle_unit_test_task`、`_choice_merge_shape` 認的範圍不動。

### 語料與筆記(範圍 4)

- 版型語料測試「模組是不是 Android」那一張表:判斷從直接比建置檔字樣改成 `_gradle_module_android`(每一列在暫存區建一個模組資料夾:建置檔加這一列的旁證);這張表的判斷名(格子的第二格,現在叫「建置檔字樣」)跟著改成「建置檔字樣加旁證」,已知答錯清單裡那兩格的鍵一起改,表名「模組是不是 Android」不變。補四列:自家外掛 id 加清單檔、加資源資料夾、加 `src/androidTest`(三列都該是 Android);自家外掛的純 JVM 模組加 `src/main/resources`(不該是)。已知答錯清單留「自家外掛別名」「自家外掛 id」兩格(沒有旁證、認不出;註解寫明由事後翻譯講);任務名兩格、`:legacy-pay` 一格照舊留著,註解補上不修的理由(跨平台任務名照使用者裁不進合併快篩;模組另外指定資料夾時要寫進模組指令表,沒寫的由事後翻譯講)。格子數的斷言跟著改。

### 同步清單(範圍 4)

- [[Systems/gradle模組認法]]:加一條 WHY(模組是不是 Android 多看旁證、不靠外掛名字猜、判不出不擋);`responsibility` 補上「模組資料夾有沒有 Android 旁證」。
- [[Systems/棧別提問表態閘]]:講「Android 任務檢查讀那個模組資料夾的建置檔」的那一句補上旁證;另新寫一條 WHY 講擋下的 test 任務怎麼判(這篇現在沒有一段講這條規則)與原因句會點名依據。
- [[Systems/guard-kill]]:基準不綠的說明欄與失敗摘錄會帶 Gradle 那一句的翻譯;合併那一行的補充句。
- [[Projects/Android多模組支援總路線_計劃]]:根因三、根因四的現況標上這份處理了什麼、留下什麼;第五批那一項改成連到這份並寫實際做法;第三批那一項的「跟第五批的模組種類一起看」補上這份的決定。
- [[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]]:〈用詞〉「擋下的 test 任務」(b) 寫的「模組資料夾的建置檔剝完註解後認得」要改——補上旁證並連到這份。
- [[Projects/Android多模組版型語料與基線_計劃]]:它的 RETIRE-IF 與一行回頭條件都假設已知答錯清單會清空;這一批之後清單留五格不修(任務名兩格、`:legacy-pay` 一格、自家外掛兩格),把那兩行改成「逐格寫明留著的理由」,理由照〈語料與筆記〉。
- 程式裡的說明:`_gradle_blocked_tasks` 開頭的說明文字寫著模組資料夾「自己的建置檔是 Android」(只讀那一層),補上旁證與 `why`;`_situation_rule_android_cmd_problem` 開頭的說明文字補上原因句會點名依據。
- `README.md`、`README.en.md`、`skills/` 底下:用「不收 --tests」「Android 的 test 任務」「指令形狀不支援」三個詞各搜一次,有講擋法依據或合併那一行的地方補上;搜不到就在實作紀錄寫搜不到。

## 不做

- 不靠外掛名字猜模組種類(理由見〈為什麼〉PRIOR-ART ②)。
- 不解析自家外掛的原始碼(從外掛 id 找到實作類別、再看它套用了什麼):寫法太多(Kotlin 類別、預編譯腳本、Groovy),讀錯一種就誤擋。
- 不為了認模組種類跑 Gradle。
- 事前檢查判不出時不印東西(理由見〈需求原話〉第一個差別)。
- 不認跨平台的旁證、不讓合併快篩與覆蓋認跨平台的任務名(使用者裁;總路線〈待使用者裁決〉第一題)。
- 不改事前檢查「模組候選」那一行(根因三的第四處):它已經寫明候選是從資料夾推的、模組改過資料夾時照實際填(原文見〈現況〉)。
- 不改另外三處用建置檔字樣的地方:代碼審的棧別檢核題與角色鏡頭卡判一支 Kotlin 檔是 Android 還是伺服端(`_kt_build_verdict`;判不出時 Android 題照附,本來就是安全的預設)、`lumos init` 挑骨架(`_init_android_probe`;留給第六批)、Android 現成檢查提醒(`_lint_android_ci_advisories`;它看整個專案讀到的全部建置檔,自家外掛的專案在外掛原始碼或版本目錄裡有 Android 外掛的字樣,第四批後半已處理它讀不讀得到)。
- 測試骨架不認 `commonTest`(第三批留下的那一件):`lumos guard scaffold` 找測試資料夾用的名字由測試平台設定決定,找不到時不會亂放——回報找不到、要人帶 `--out` 指定,是有聲的;跨平台模組的測試該放 `commonTest` 還是某個平台的測試資料夾要看被測的程式在哪個原始碼集,工具猜不準。
- 不翻譯 Gradle 其他的失敗訊息(找不到任務、找不到專案):那些訊息本身已經點名任務或專案,摘錄裡看得到。
- 不讓頂層的 `test`(含 `-p <模組資料夾> test` 的寫法)看旁證、不放寬模組名能用的字元:這兩種寫法事前照舊判不出的,由事後翻譯講。
- 不替事前檢查加放行開關:擋下訊息已點名依據,被旁證誤擋的出口是把那個資料夾改名、或回報(在工具的 repo 開一篇 Issue 筆記)後拿掉害到的那一種旁證(〈實務隱患〉)。

## 驗收條款

- [S1] 當給 `_gradle_android_evidence` 預期值表 S1 各列的資料夾時,它 應 回表列的值(有清單檔、資源資料夾、裝置測試原始碼集時回那一種;都沒有、資料夾不存在、給 None 時回 None;名字相近但不是的資料夾 不應 算) [test:t_gradle_android_evidence] [scope:1]
- [S2] 當問 `_gradle_blocked_tasks` 預期值表 S2 各列的任務與模組時,它 應 照表擋或不擋(自家外掛名加旁證的擋;沒有旁證的、純 JVM 的、資料夾對不到的 不應 擋;給了 `module_dir` 時看的是那個資料夾) [test:t_gradle_android_evidence] [scope:1]
- [S3] 當事前檢查因為擋下的 test 任務而擋時,每個任務的原因句 應 在原本的字後面點名這次的依據(預期值表 S3 各列);只因為佔位字而擋時 不應 出現「判成 Android 的依據」 [test:t_gradle_android_evidence] [scope:1]
- [S4] 當給 `_kill_gradle_tests_hint` 預期值表 S4 各列的輸出時,它 應 回表列的句子或空字串 [test:t_kill_gradle_tests_hint] [scope:2]
- [S5] 當殺傷力驗證的基準不綠、而輸出是預期值表 S5 各列時,結果列的說明欄與失敗摘錄 應 照表(有那兩行時說明欄在原本的字後面接翻譯、失敗摘錄第一行是翻譯;沒有時兩欄跟改之前逐字相同),兩處組結果列的地方都一樣;選擇點對全部基準不綠的壞法取到的失敗摘錄 應 以翻譯句開頭(原因照舊是「基準不綠沒跑」,印出與記帳的是「基準不綠沒跑:」接摘錄) [test:t_kill_gradle_tests_hint] [scope:2]
- [S6] 當合併快篩因為指令形狀不合併時,印出的那一行 應 照預期值表 S6(Gradle 指令接補充句;不是 Gradle 的指令與 C# 平台跟改之前相同;記下的原因字串不變) [test:t_kill_merge_gradle_note] [scope:3]
- [S7] 當既有的事前檢查測試各列再跑一次時,擋與不擋的結果 應 跟改之前相同 [test:t_situation_rule_android_run_cmd_check] [keeps] [scope:1]
- [S8] 當既有的 C# 合併訊息測試再跑一次時,三列的結果 應 跟改之前相同 [test:t_csharp_lab_fixes2_merge_msg] [keeps] [scope:3]
- [S9] 當版型語料測試跑的時候,答錯的格子 應 正好等於改過的已知清單(自家外掛加旁證的三列答對、純 JVM 加 `src/main/resources` 那一列答對) [test:t_android_layout_corpus] [scope:4]
- [S10] 當用改之後的工具照預期值表 S10 的準備步驟備好多模組實驗專案的複本、照表各列實跑時,結果 應 跟表相同 [manual:照預期值表 S10 的準備步驟與各列在實驗專案的複本上實跑,結果寫進實作紀錄與一篇 Verification] [scope:2]
- [S11] 當實作完成後逐項打開〈同步清單〉列的各處時,每一處 應 有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 [manual:逐項打開同步清單核對,結果寫進實作紀錄] [scope:4]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 模組資料夾有 `src/main/AndroidManifest.xml`(一般檔) | `src/main/AndroidManifest.xml` | 〈旁證〉第 1 點 a |
| S1 | 有 `src/main/res`(資料夾),沒有清單檔 | `src/main/res` | 〈旁證〉第 1 點 b |
| S1 | 有 `src/androidTest`(資料夾),前兩種都沒有 | `src/androidTest` | 〈旁證〉第 1 點 c |
| S1 | 有 `src/androidTestDemo` 與 `src/androidInstrumentedTest`,前兩種都沒有 | `src/androidInstrumentedTest`(名字排序在前) | 〈旁證〉第 1 點 c:好幾個取排序最前面 |
| S1 | 三種都有 | `src/main/AndroidManifest.xml`(照順序第一種) | 〈旁證〉第 1 點:照 a、b、c 的順序 |
| S1 | `src/main/AndroidManifest.xml` 是資料夾;`src/main/res` 是一般檔;`src/androidTest` 是一般檔 | None(三個各自一列,各回 None) | 〈旁證〉第 1 點:清單檔要是檔、另兩種要是資料夾 |
| S1 | 只有 `src/main/resources`、`src/test`、`src/androidtest`(小寫)、`src/androidUnitTest`、`src/main/kotlin` | None | 〈旁證〉第 1 點 c:名字要分類成裝置測試、大小寫有別;`src/main/resources` 是純 JVM 的資源資料夾 |
| S1 | 清單檔放在 `src/debug/AndroidManifest.xml` 或模組資料夾最上層,沒有 `src/main` 的 | None | 〈旁證〉第 1 點 a 只看 `src/main` |
| S1 | 模組資料夾不存在;給 None;給的路徑是一般檔 | None | 〈旁證〉第 1 點末段:不存在、不是資料夾回 None |
| S1 | 模組資料夾是指到真資料夾的符號連結,真資料夾有 `src/main/res` | `src/main/res` | 〈旁證〉第 1 點末段:跟著符號連結看 |
| S2 | 平台根底下 `feat/build.gradle.kts` 只有 `id("lab.android.library")`,另有 `feat/src/main/AndroidManifest.xml`;任務 `:feat:test` | 擋(回 `[":feat:test"]`);給了 `why` 時記的依據是「模組資料夾有 src/main/AndroidManifest.xml」 | 〈旁證〉第 2、3 點;〈為什麼〉實跑表第三列加上旁證 |
| S2 | 同上但沒有任何旁證 | 不擋(空清單);`why` 沒被填 | 〈旁證〉第 5 點:判不出不擋;實跑表第三列 |
| S2 | `core/build.gradle.kts` 只有 `id("lab.jvm.library")`,有 `core/src/main/resources` 與 `core/src/test`;任務 `:core:test` | 不擋 | 實跑表第二列;PRIOR-ART ② |
| S2 | `app/build.gradle.kts` 直寫 `com.android.application`,沒有旁證;任務 `:app:test` | 擋(跟改之前相同);依據是「建置檔有 Android 外掛字樣」 | 〈旁證〉第 2 點:建置檔字樣照舊算、排在旁證前面 |
| S2 | `app/build.gradle.kts` 直寫 Android 外掛,同時有 `app/src/main/res`;任務 `:app:test` | 擋;依據是「建置檔有 Android 外掛字樣」(不是旁證) | 〈旁證〉第 2 點:建置檔字樣排在旁證前面 |
| S2 | 模組沒有建置檔、只有 `src/main/res`;任務 `:m:test` | 擋;依據是「模組資料夾有 src/main/res」 | 〈旁證〉第 2 點:沒有建置檔字樣時看旁證 |
| S2 | 任務 `:legacy:test`,平台根底下沒有 `legacy` 資料夾(模組另外指定資料夾);沒給 `module_dir` | 不擋 | 〈現況〉;實跑表第四列 |
| S2 | 同上,給 `module_dir` 指到 `payments/legacy-impl`(建置檔只有自家外掛名、有 `src/main/res`) | 擋 | 〈現況〉第一點:給了 `module_dir` 看那個資料夾;〈旁證〉第 3 點 |
| S2 | 任務 `:feat:testDebugUnitTest`,`feat` 有清單檔 | 不擋(變體任務本來就不擋) | 〈現況〉第一點:只有 `<模組>:test` 形狀才看模組 |
| S2 | 頂層 `test`,平台根的建置檔都沒有 Android 字樣,但 `feat/src/main/AndroidManifest.xml` 存在 | 不擋(頂層的判法不動,不看旁證) | 〈旁證〉第 3 點 |
| S2 | 頂層 `test`,平台根的建置檔直寫 `com.android.application`;給 `why` | 擋;依據是「平台根的建置檔有 Android 外掛字樣」 | 〈旁證〉第 3 點 |
| S2 | 任務 `:模組:test`(模組名是中文)與 `:my mod:test`(有空白),給 `module_dir` 指到有清單檔的資料夾 | 不擋(現有的拆法認不得這種模組名,跟改之前相同) | 〈旁證〉第 5 點 |
| S2 | 測試指令 `./gradlew -p feat test --tests '*{method}'`,`feat` 的建置檔只有自家外掛名、有清單檔 | 事前檢查不擋(算頂層的 test,不看旁證) | 〈旁證〉第 5 點;〈不做〉 |
| S2 | 同一個模組資料夾不給 `why` 與給 `why` 各問一次 | 回的清單相同 | 〈旁證〉第 3 點:`why` 只多記依據 |
| S3 | 測試指令 `./gradlew :feat:test --tests '*{method}'`,`feat` 只有自家外掛名加清單檔 | 原因句是「任務 :feat:test 是 Android 的 test 任務,不收 --tests、也不會只跑那一支(判成 Android 的依據:模組資料夾有 src/main/AndroidManifest.xml)」 | 〈旁證〉第 4 點 |
| S3 | 同上,`feat` 只有自家外掛名加 `src/main/res` | 依據是「模組資料夾有 src/main/res」 | 〈旁證〉第 2、4 點 |
| S3 | 測試指令 `./gradlew :app:test --tests '*{method}'`,`app` 直寫 Android 外掛 | 依據是「建置檔有 Android 外掛字樣」;原因句前半跟改之前逐字相同 | 〈旁證〉第 2、4 點 |
| S3 | 測試指令 `./gradlew test --tests '*{method}'`,平台根是 Android 專案 | 依據是「平台根的建置檔有 Android 外掛字樣」,不提模組資料夾 | 〈旁證〉第 3、4 點 |
| S3 | 測試指令 `./gradlew :YOUR_MODULE:testDebugUnitTest --tests '*{method}'`(只有佔位字) | 回的原因裡沒有「判成 Android 的依據」 | 〈旁證〉第 4 點:只接在擋下的任務那一句 |
| S4 | 輸出含相鄰兩行 `Problem configuring task :feature:checkout:impl:test from command line.`、`> Unknown command-line option '--tests'.` | 回的句子含 `:feature:checkout:impl:test`、「不收 --tests」與 `test<Variant>UnitTest` | 〈事後翻譯〉第 1、2 點;〈為什麼〉實跑的原文 |
| S4 | 同上,兩行的行尾都是 `\r\n` | 同上 | 〈事後翻譯〉第 1 點:行尾的 `\r` 去掉 |
| S4 | 只有 `> Unknown command-line option '--tests'.` 一行,前一行是別的字 | 空字串 | 〈事後翻譯〉第 1 點:只認相鄰兩行 |
| S4 | 兩行之間隔了一個空行 | 空字串 | 〈事後翻譯〉第 1 點:兩行之間隔了別的行不算 |
| S4 | `> Unknown command-line option '--info2'.`(別的選項) | 空字串 | 〈事後翻譯〉第 1 點:後一行要整行相同 |
| S4 | 一般的測試失敗輸出(`AssertionError`、`BUILD FAILED`);空字串;None | 空字串 | 〈事後翻譯〉第 2 點:找不到回空字串 |
| S4 | 任務名長 200 字;任務名裡有終端控制字元 | 句子裡的任務名最多 60 字;控制字元不原樣出現;整句不到 200 字 | 〈事後翻譯〉第 2 點:過 `_kill_esc`、截 60 字 |
| S4 | 輸出裡有兩組(任務 `:a:test` 在前、`:b:test` 在後) | 句子點名 `:a:test` | 〈事後翻譯〉第 1 點:取第一組 |
| S4 | 後一行被終端色碼夾住(色碼、`> `、色碼、`Unknown command-line option '--tests'.`;2026-12-19 審查席用 `--console=rich` 實跑得到的長相) | 認得到,同第一列 | 〈事後翻譯〉第 1 點:先剝色碼 |
| S4 | 前一行前面多了字(`> Problem configuring task :a:test from command line.`);後一行後面多了字 | 空字串(各一列) | 〈事後翻譯〉第 1 點:整行比對 |
| S4 | 任務是 `:app:check`;`:app:connectedDebugAndroidTest` | 句子點名那個任務、寫「它不是單一的測試任務」,不含 `test<Variant>UnitTest` | 〈事後翻譯〉第 2 點第二種 |
| S4 | 任務是 `test`(沒有模組前綴);`:test` | 句子含 `test<Variant>UnitTest`(最後一段是 test) | 〈事後翻譯〉第 2 點第一種 |
| S4 | 256KB、每一行都是 `Problem configuring task ` 開頭但沒有結尾的輸出;256KB 只有一行的同型輸出 | 回空字串,而且各在 2 秒內 | 〈事後翻譯〉第 1 點:逐行整行比對;設計審第一輪邊界席量到沒錨定的跨行正則 11 秒 |
| S5 | 逐支跑:測試指令印出 S4 第一列那兩行、離開碼 1 | 結果列判定 `abort`;說明欄以 `baseline 非綠(rc=1)` 開頭、後面接 `;` 與翻譯句;失敗摘錄第一行是翻譯句、後面接原本的摘錄 | 〈事後翻譯〉第 3 點 |
| S5 | 逐支跑:測試指令印一般的失敗、離開碼 1 | 說明欄(`baseline 非綠(rc=1)`)與失敗摘錄跟改之前逐字相同 | 〈事後翻譯〉第 3 點 |
| S5 | 合併快篩通過之後交結果列的那一段:某一支的基準輸出是那兩行、離開碼 1 | 那一列說明欄同樣接翻譯句、失敗摘錄第一行同樣是翻譯句 | 〈事後翻譯〉第 3 點:兩處 |
| S5 | 把 S5 第一列那種結果列(判定 `abort`)交給 `_choice_kill_judge`,那個壞法只有這一支測試 | 回的判定是跑不出結果、原因是基準不綠那一種,摘錄以翻譯句開頭 | 〈事後翻譯〉第 4 點 |
| S5 | 翻譯句加原本的摘錄超過 `_KILL_EXCERPT_MAX` 字 | 失敗摘錄截在上限,翻譯句完整留著(它在最前面) | 〈事後翻譯〉第 3 點 |
| S6 | Kotlin 平台,測試指令 `./gradlew :shared:jvmTest --tests '*{method}'` | 印一行,開頭是「這次不合併(指令形狀不支援),照逐支跑」,後面有「只認一個帶模組路徑的任務 test 或 test<變體>UnitTest」;記下的原因是「指令形狀不支援」 | 〈合併那一行〉 |
| S6 | Kotlin 平台,測試指令 `./gradlew :app:testDebugUnitTest :lib:testDebugUnitTest --tests '*{method}'`(兩個任務) | 同上,有補充句 | 〈合併那一行〉:找得到 Gradle 段就接 |
| S6 | Kotlin 平台,測試指令 `{python} tests/run.py {method}` | 只有原句,沒有補充句 | 〈合併那一行〉第二點:不是 Gradle 指令照舊 |
| S6 | C# 平台 | 是 C# 那一句(「只認 Gradle」「改 run_cmd 也不會合併」),沒有新的補充句 | 〈合併那一行〉第二點:C# 平台照舊 |
| S9 | 自家外掛 id 加清單檔;加資源資料夾;加 `src/androidTest` | 三列都是 Android | 〈語料與筆記〉 |
| S9 | 自家外掛的純 JVM 模組加 `src/main/resources` | 不是 Android | 〈語料與筆記〉 |
| S9 | 自家外掛別名、自家外掛 id(都沒有旁證) | 答不是(留在已知答錯清單) | 〈語料與筆記〉;〈旁證〉第 5 點 |
| S10 | 準備:把多模組實驗專案 `git clone` 到暫存區(原專案不動);在複本寫 `.lumos/config.json`(一個 `kotlin-junit` 平台,根是 repo 根,`run_cmd` 寫 `./gradlew :feature:checkout:impl:test --tests '*{method}' --offline`);寫一篇合約筆記,登記一條殺傷力配方(改壞 `feature/checkout/impl` 的運費計算、綁那個模組既有的測試 `shippingWaivedWhenSubtotalReachesThreshold`);全部提交 | 準備完成(這一列沒有工具輸出要比) | 設計審第一輪邊界席:原本的步驟缺設定、配方與提交;做法照 [[Verification/選擇點與人裁依模組換指令實驗專案實跑]] 的 D 項 |
| S10 | 複本:`lumos guard kill <那篇筆記> --json`(這條路不經事前檢查) | 那一條判定 `abort`;說明欄有翻譯句、點名 `:feature:checkout:impl:test`;失敗摘錄第一行是翻譯句 | 〈為什麼〉實跑;〈事後翻譯〉第 3 點 |
| S10 | 複本:一小段 Python 載入改之後的工具,用工具自己讀設定的函式讀複本的設定,叫 `_situation_rule_android_cmd_problem`(指令寫進實作紀錄) | 回 None(不擋:沒有旁證) | 〈為什麼〉實跑表第三列;〈旁證〉第 5 點 |
| S10 | 複本:在 `feature/checkout/impl/src/main/` 加一支清單檔並提交,再照上一列問一次 | 擋;原因句的依據是「模組資料夾有 src/main/AndroidManifest.xml」;問完把這個提交退掉 | 〈旁證〉第 1 到 4 點 |
| S10 | 複本:`run_cmd` 改成 `:core:money:test` 並提交,配方換成改壞 `core/money`、綁它的測試,`lumos guard kill` | 事前檢查那支回 None;殺傷力驗證照常跑完、判定 `killed`,說明欄與失敗摘錄沒有翻譯句 | 實跑表第二列 |
| S10 | 複本:`run_cmd` 改成 `:app:test`,照第三列問事前檢查 | 擋;依據是「建置檔有 Android 外掛字樣」 | 實跑表第一列 |
| S10 | 複本:`run_cmd` 改成 `./gradlew :legacy-pay:test --tests '*{method}' --offline`(不寫模組指令表),配方換成改壞 `payments/legacy-pay-impl`、綁它的測試,先問事前檢查、再 `lumos guard kill` | 事前不擋;判定 `abort`,說明欄與失敗摘錄有翻譯句、點名 `:legacy-pay:test` | 實跑表第四列 |
| S10 | 複本(`run_cmd` 回到第一列的寫法):改 `feature/checkout/impl` 一行正式碼並提交、補一份綁那支測試的進行中計劃,跑 `lumos choice-kill` | 那一行判跑不出結果;印出的原因以「基準不綠沒跑」開頭、後面看得到翻譯句 | 〈事後翻譯〉第 4 點;設計審第一輪正確性席與整合席 |
| S11 | 逐項打開〈同步清單〉列的每一處 | 每一處都有對應的改動,或在實作紀錄寫明為什麼不用改 | 〈同步清單〉 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 認到 Gradle 那兩行就講「這個任務不收 `--tests`、改成帶變體的任務」 | Gradle 官方:`--tests` 是測試任務類型的命令列選項;Android 官方:只跑一支測試用帶變體的單元測試任務;2026-12-19 實跑的原文 | https://docs.gradle.org/current/userguide/java_testing.html#test_filtering ;https://developer.android.com/studio/test/command-line ;〈為什麼〉 |
| 旁證用清單檔、資源資料夾、裝置測試原始碼集三種 | Android 官方:專案結構頁列出模組的 `src/main/` 底下有 `AndroidManifest.xml` 與 `res/`;測試設定頁寫裝置測試放 `src/androidTest/`、變體專屬的放 `src/androidTest<變體名>`;純 JVM 的資源資料夾叫 `resources` | https://developer.android.com/studio/projects ;https://developer.android.com/studio/test/advanced-test-setup ;https://docs.gradle.org/current/userguide/java_plugin.html#sec:java_project_layout |
| 不靠外掛名字猜 | 公開專案的純 JVM 模組套了名字帶 `android` 的自家外掛 | https://raw.githubusercontent.com/android/nowinandroid/main/lint/build.gradle.kts |
| 判不出時不擋、事前不印,失敗時才講 | 2026-12-19 實跑:建置檔長得一樣的兩個模組一個是 Android、一個是純 JVM;程式現況:`_gradle_blocked_tasks` 認不出(含資料夾不存在)時本來就不擋 | 實測 2026-12-19:多模組實驗專案四個模組各問一次事前檢查(〈為什麼〉實跑表);`scripts/lumos` 的 `_gradle_blocked_tasks` |
| 翻譯句同時放說明欄(分號接)與失敗摘錄第一行 | 程式現況:選擇點的 C# 跑法在 `cmd_guard_kill` 組基準不綠結果列的同一處,把原因用分號接進說明欄、同時放在失敗摘錄開頭;選擇點取原因先讀失敗摘錄(`_choice_kill_judge`) | `scripts/lumos` 的 `cmd_guard_kill`、`_choice_kill_judge`;卷證 `governance/review-reports/模組種類看旁證與任務不收篩選要講/r1-intake.md` 的逐條重現 |
| 比對前先剝終端色碼 | Gradle 官方:主控台模式 `rich` 不管有沒有接終端都輸出色彩,沒接終端時用 ANSI 控制字元編碼;專案可在 `gradle.properties` 設主控台模式。2026-12-19 審查席用 `--console=rich` 實跑,後一行的 `> ` 被色碼夾住 | https://docs.gradle.org/javadoc/org/gradle/api/logging/configuration/ConsoleOutput.html ;卷證 r1 正確性席、邊界席報告 |
| 找那兩行用逐行整行比對,不對整份輸出跑跨行的正則 | Python 官方正則說明講回溯的代價;設計審第一輪邊界席實量:沒錨定的跨行正則對 256KB 重複字樣 11 秒,逐行比對 0.003 秒 | https://docs.python.org/3/howto/regex.html ;卷證 `governance/review-reports/模組種類看旁證與任務不收篩選要講/r1-intake.md` |
| 擋下訊息點名依據、`why` 用呼叫端給的字典帶出來 | 程式現況:`_gradle_args_tasks` 的 `values` 參數是同一種寫法;設計審第一輪兩席各自點到固定一行字看不出是哪一種旁證 | `scripts/lumos` 的 `_gradle_args_tasks`;卷證 `governance/review-reports/模組種類看旁證與任務不收篩選要講/r1-intake.md` |
| 不為了認模組種類跑 Gradle | Gradle 官方:IDE 取專案模型走 Tooling API,要啟動 Gradle 並跑完設定階段 | https://docs.gradle.org/current/userguide/tooling_api.html |
| 合併那一行接補充句、原因字串不變 | 工具既有做法:C# 平台已經用同一個接法(原因記固定字串,補充只接在印出那行後面) | [[Systems/guard-kill]] |
| 跨平台任務名不進合併快篩 | 使用者裁(總路線〈待使用者裁決〉第一題,照建議) | [[Projects/Android多模組支援總路線_計劃]] |

## 回退

- 怎麼退:整個提交 revert。不改任何帳、紀錄或設定的格式;說明欄多接的那一句是自由文字,舊的讀法照樣讀得了。
- 升版的副作用:建置檔只有自家外掛名、但模組資料夾有旁證的 Android 模組,測試指令寫成 `<模組>:test` 時,從「跑起來才失敗」變成「事前擋下」;事前檢查擋下的原因句後面多了依據;基準不綠的說明欄在 Gradle 回那兩行時變長、失敗摘錄多第一行(選擇點印出與記帳的那一段跟著變成「基準不綠沒跑:」接翻譯句);合併那一行在 Gradle 指令時變長。
- 什麼時候退:純 JVM 模組合法的 `<模組>:test` 被擋;基準不綠的說明欄或失敗摘錄在沒有那兩行時跟改之前不同;合併快篩原本會合併的指令變成不合併。

## 實務隱患

- 純 JVM 模組剛好有 `src/main/res` 資料夾(有人把資源資料夾取這個名字)會被誤擋,而事前檢查沒有放行的開關,選擇點的事前檢查又在推送前那條路上。擋下的原因句會點名依據(例:模組資料夾有 src/main/res),看得出是哪個資料夾害的;出口是把那個資料夾改名,或在工具的 repo 開一篇 Issue 筆記回報、拿掉害到的那一種旁證。不另做放行開關:純 JVM 的資源資料夾官方名字是 `resources`,這種情形預期極少,開關本身又是一個要守的面。
- REVISIT:2027-03-31 看有沒有人回報純 JVM 模組被旁證誤擋;有就拿掉害到的那一種旁證。
- 建置檔只有自家外掛名、又沒有任何旁證的 Android 模組(實驗專案那兩個)事前照舊認不出,要跑到 Gradle 設定階段才失敗(小專案一秒,大專案可能數十秒);失敗時有翻譯句。
- 翻譯句靠 Gradle 的英文訊息字樣:Gradle 沒有把這句訊息在地化,但改版可能改字;對不上時退回現在的樣子(只有離開碼與摘錄),不會講錯。S10 的實跑用實驗專案現在的 Gradle 版本驗一次。終端色碼只剝顏色那一種(`_ANSI_RE` 認的);主控台模式輸出的其他控制序列(游標移動)夾在那兩行裡時認不到,同樣退回現在的樣子。
- 跨平台模組的彙總測試任務會不會回同一句沒有實跑過(實驗專案沒有跨平台模組);回了同一句而任務名不是 `test` 時,給的是「它不是單一的測試任務」那一句,不建議特定任務名。
- 測試自己的輸出剛好印出那相鄰兩行、而且基準不綠時,說明欄與失敗摘錄會多一句不相干的翻譯;判定不受影響。
- 看 `src` 底下有哪些資料夾要列一次 `src`:`src` 底下的資料夾數通常是個位數;事前檢查一次殺傷力驗證只問一次。
- 已排除:金流:只改一道事前檢查的判斷與兩句說明文字,不碰付款或金額的程式。
- 已排除:對外送出:沒有任何對外呼叫或通知。
- 已排除:不可逆:只看檔在不在與印訊息,不寫任何檔。
- 守衛面:碰得到。事前檢查擋的範圍變大(多擋有旁證的模組),不放寬任何既有的擋;說明欄、失敗摘錄與合併那一行只是多字,判定與離開碼不變。選擇點記進治理帳的原因字串在這種情形是「基準不綠沒跑:」接翻譯句(冒號前那一段「基準不綠沒跑」不變,依它統計的讀法不受影響)。選擇點量覆蓋的那條路把基準不綠記成可達原因「基準不綠」、不帶摘錄,翻譯句不經過它;壞法那一行照上面那條路印得到翻譯句,由 S10 選擇點那一列實跑確認。

## 審計修正紀錄

- r1(2026-12-19,4 席):20 條/blocking 4(兩席各自點到同兩件事,合起來兩件)/翻譯句只放說明欄的話選擇點那條路看不到(它先讀失敗摘錄),改成同時放失敗摘錄第一行;擋下訊息原本是固定一行字、看不出是哪一種旁證,改成每個任務的原因句點名這次的依據。其餘 16 條:頂層的 test 與 `-p` 的寫法不看旁證寫明、句子縮到截字上限以內、模組名不是英數的照舊判不出寫明、比對前剝終端色碼、逐行整行比對、任務名不是 test 時換一句、依據來源換成直接支持的頁面、同步清單補漏、手驗步驟寫具體、命名與共用分類照既有做法。全部折入;「誤擋沒有放行開關」這一點寫明出口、不另做開關(理由在〈實務隱患〉)。
- 折入之後另派一個沒看過脈絡的代理只核對「改過的說法其他段落有沒有跟上」:20 條都有對應改動;四處說法沒跟上(選擇點那句把「摘錄以翻譯句開頭」寫成「原因以翻譯句開頭」、一處依據的網址是換掉之前的、名詞一句還是舊判法、同步清單把兩支函式的說明文字寫成同一句)已改,另補一列依據來源與一列預期值。
- 席報告與逐條重現在卷證 `governance/review-reports/模組種類看旁證與任務不收篩選要講/`(`r1-intake.md`)。
- 新增機制(`_gradle_blocked_tasks` 的選填參數 `why`)不加的最小解為什麼不夠:不加就得改回傳形狀(呼叫端與既有測試都要跟著改),或維持固定一行字(兩席點的問題原樣留著)。

## 實作紀錄
