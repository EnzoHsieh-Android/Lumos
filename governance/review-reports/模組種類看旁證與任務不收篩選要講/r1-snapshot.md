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
- **事前檢查**:`_situation_rule_android_cmd_problem`。跑殺傷力之前看測試指令:還留著骨架的佔位字、或任務清單裡有「擋下的 test 任務」就不跑,印要改哪個設定鍵與正確格式。擋下的 test 任務由 `_gradle_blocked_tasks` 判:沒有模組前綴的 `test`(看整個平台根是不是 Android 專案),或 `<模組>:test`(看那個模組資料夾自己的建置檔)。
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
- PRIOR-ART:查了三件。①Android 官方「從命令列測試」寫只跑一支測試要用帶變體的任務加 `--tests`(https://developer.android.com/studio/test/command-line);Gradle 官方寫 `--tests` 是測試任務類型的命令列選項(https://docs.gradle.org/current/userguide/java_testing.html#test_filtering)——彙總任務沒有這個選項,所以 Gradle 回的那句是確定的訊號,不是猜。採用:認到那句就翻成改法。②靠外掛名字猜(名字裡有 `android` 就算 Android):公開專案 nowinandroid 的 `lint` 模組是純 JVM(`java-library` 加 `kotlin("jvm")`),卻套了名叫 `nowinandroid.android.lint` 的自家外掛(https://raw.githubusercontent.com/android/nowinandroid/main/lint/build.gradle.kts)——照名字猜會擋掉它合法的 `test`。不採。③IDE 與分析工具認模組種類的做法是跑 Gradle 問它的專案模型;事前檢查是在跑測試之前的便宜檢查,為了它先跑一次 Gradle 設定階段(大專案數十秒)不划算。不採。旁證用的三種東西(`src/main/AndroidManifest.xml`、`src/main/res`、`src/androidTest`)是 Android 建置外掛文件寫的預設原始碼集位置(https://developer.android.com/build#sourcesets)。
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

1. 擋 Android 的 `test` 任務時,模組資料夾有 Android 旁證也算 Android;擋下的訊息多一行講判成 Android 看的是什麼。
2. 基準不綠而 Gradle 的輸出是「這個任務不收 `--tests`」時,結果的說明欄接一句:哪個任務、為什麼、改成什麼。
3. 合併快篩因為指令形狀不合併、不是 C# 平台、而測試指令是 Gradle 指令時,那一行接一句講它只認哪種寫法。
4. 版型語料測試那張表改問新的判斷並補列;筆記同步(〈同步清單〉)。

## 做法

### 旁證(範圍 1)

- 新增 `_gradle_android_evidence(mdir)`,放在 `_gradle_blocked_tasks` 前面。回字串(看到的第一種旁證,下面的順序)或 None:
  1. `mdir/src/main/AndroidManifest.xml` 是檔 → `"src/main/AndroidManifest.xml"`。
  2. `mdir/src/main/res` 是資料夾 → `"src/main/res"`。
  3. `mdir/src` 底下有資料夾,名字整個符合裝置測試原始碼集的名字(`_SRCSET_DEVICE_NAME_RE`:`androidTest`、後面接大寫開頭的變體名、以及跨平台 Android 目標的 `androidInstrumentedTest` 等)→ `"src/<那個名字>"`;有好幾個時取名字排序最前面的。
  - `mdir` 是 None、不存在、不是資料夾、讀不了(`OSError`)→ None。跟著符號連結看(Gradle 建置時也跟著)。只看在不在,不讀內容。
- 新增 `_gradle_module_android(mdir)`:那一層建置檔有建置檔字樣(現在的判法,`_android_build_texts(mdir, max_depth=0)`),或 `_gradle_android_evidence(mdir)` 不是 None → True;否則 False。
- `_gradle_blocked_tasks` 判 `<模組>:test` 的那一行改成問 `_gradle_module_android`。頂層 `test` 的判法不動(它看整個平台根,自家外掛的專案在根建置檔、外掛原始碼或版本目錄裡一定有 Android 外掛的字樣)。回傳不變。
- `_situation_rule_android_cmd_problem` 擋下時印的那幾行,在「正確格式」之前多一行固定的字:`判成 Android 看的是:模組的建置檔有 Android 外掛字樣,或模組資料夾有 src/main/AndroidManifest.xml、src/main/res、src/androidTest…;純 JVM 模組被誤判時回報`。只在原因裡有擋下的 test 任務時印(只有佔位字那一種原因時不印)。
- 判不出的情形(建置檔只有自家外掛名、沒有旁證;模組路徑對不到資料夾)照舊不擋、事前不印東西;由範圍 2 在失敗時講。

### 事後翻譯(範圍 2)

- 新增 `_gradle_tests_opt_hint(out)`,放在 `_kill_fail_excerpt` 旁邊。在輸出全文裡找相鄰的兩行:`Problem configuring task <任務> from command line.` 與下一行 `> Unknown command-line option '--tests'.`(行尾可有 `\r`;只認這個形狀,單獨出現第二行不算)。找到就回一句:`Gradle 回報任務 <任務> 不收 --tests:Android 模組的 test 與跨平台模組的彙總測試任務都不收,測試指令的任務名改成帶變體的(Android 是 test<Variant>UnitTest,有 flavor 時 test<Flavor>DebugUnitTest;不確定就跑 ./gradlew tasks --all)`;任務名過 `_kill_esc`、截 60 字。找不到回空字串。輸出裡有好幾組時取第一組。
- 兩處組「基準不綠」結果列的地方,說明欄在原本的字後面接 `;` 加這一句(回空字串時一個字都不多)。其他欄(判定、`tail`、`fail_excerpt`)不動。
- 三條會跑殺傷力的路(`guard kill`、`choice-kill`、`situation-rule`)都走這兩處,不用各自接。

### 合併那一行(範圍 3)

- `_kill_merge_ready` 在指令形狀不支援、不是 C# 平台、而且 `_gradle_task_list` 在測試指令裡找得到 Gradle 段時,交給 `_kill_merge_off` 的補充句是:`合併快篩只認一個帶模組路徑的任務 test 或 test<變體>UnitTest、用 --tests 帶 {method} 的寫法;其他任務名(例:跨平台的 jvmTest)照逐支跑,判定不受影響`。記進 `mg.plats` 的原因字串不變(固定清單)。
- 不是 Gradle 指令的(找不到 Gradle 段)照舊只印原句;C# 平台照舊是它自己那一句。
- `_gradle_unit_test_task`、`_choice_merge_shape` 認的範圍不動。

### 語料與筆記(範圍 4)

- 版型語料測試「模組是不是 Android」那一張表:判斷從直接比建置檔字樣改成 `_gradle_module_android`(每一列在暫存區建一個模組資料夾:建置檔加這一列的旁證);這張表的判斷名(格子的第二格,現在叫「建置檔字樣」)跟著改成「建置檔字樣加旁證」,已知答錯清單裡那兩格的鍵一起改,表名「模組是不是 Android」不變。補四列:自家外掛 id 加清單檔、加資源資料夾、加 `src/androidTest`(三列都該是 Android);自家外掛的純 JVM 模組加 `src/main/resources`(不該是)。已知答錯清單留「自家外掛別名」「自家外掛 id」兩格(沒有旁證、認不出;註解寫明由事後翻譯講);任務名兩格、`:legacy-pay` 一格照舊留著,註解補上不修的理由(跨平台任務名照使用者裁不進合併快篩;模組另外指定資料夾時要寫進模組指令表,沒寫的由事後翻譯講)。格子數的斷言跟著改。

### 同步清單(範圍 4)

- [[Systems/gradle模組認法]]:加一條 WHY(模組是不是 Android 多看旁證、不靠外掛名字猜、判不出不擋);`responsibility` 補上「模組資料夾有沒有 Android 旁證」。
- [[Systems/棧別提問表態閘]]:講情境題人裁事前檢查的那一段補旁證與訊息多的那一行。
- [[Systems/guard-kill]]:基準不綠的說明欄會接 Gradle 那一句的翻譯;合併那一行的補充句。
- [[Projects/Android多模組支援總路線_計劃]]:根因三、根因四的現況標上這份處理了什麼、留下什麼;第五批那一項改成連到這份並寫實際做法;第三批那一項的「跟第五批的模組種類一起看」補上這份的決定。
- [[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]]、[[Projects/Android多模組版型語料與基線_計劃]]:打開確認講擋法與已知清單的句子還成立,不成立才改。
- `README.md`、`README.en.md`、`skills/` 底下講「Android 的 test 任務不收 --tests」的地方:搜一次,有講擋法依據的補旁證。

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

## 驗收條款

- [S1] 當給 `_gradle_android_evidence` 預期值表 S1 各列的資料夾時,它 應 回表列的值(有清單檔、資源資料夾、裝置測試原始碼集時回那一種;都沒有、資料夾不存在、給 None 時回 None;名字相近但不是的資料夾 不應 算) [test:t_gradle_android_evidence] [scope:1]
- [S2] 當問 `_gradle_blocked_tasks` 預期值表 S2 各列的任務與模組時,它 應 照表擋或不擋(自家外掛名加旁證的擋;沒有旁證的、純 JVM 的、資料夾對不到的 不應 擋;給了 `module_dir` 時看的是那個資料夾) [test:t_gradle_android_evidence] [scope:1]
- [S3] 當事前檢查因為擋下的 test 任務而擋時,印出的原因 應 多一行講判成 Android 看的是什麼;只因為佔位字而擋時 不應 有那一行 [test:t_gradle_android_evidence] [scope:1]
- [S4] 當給 `_gradle_tests_opt_hint` 預期值表 S4 各列的輸出時,它 應 回表列的句子或空字串 [test:t_gradle_tests_opt_hint] [scope:2]
- [S5] 當殺傷力驗證的基準不綠、而輸出是預期值表 S5 各列時,結果列的說明欄 應 照表(有那兩行時在原本的字後面接翻譯;沒有時跟改之前逐字相同),兩處組結果列的地方都一樣 [test:t_gradle_tests_opt_hint] [scope:2]
- [S6] 當合併快篩因為指令形狀不合併時,印出的那一行 應 照預期值表 S6(Gradle 指令接補充句;不是 Gradle 的指令與 C# 平台跟改之前相同;記下的原因字串不變) [test:t_kill_merge_gradle_note] [scope:3]
- [S7] 當既有的事前檢查測試各列再跑一次時,擋與不擋的結果 應 跟改之前相同 [test:t_situation_rule_android_run_cmd_check] [keeps] [scope:1]
- [S8] 當既有的 C# 合併訊息測試再跑一次時,三列的結果 應 跟改之前相同 [test:t_csharp_lab_fixes2_merge_msg] [keeps] [scope:3]
- [S9] 當版型語料測試跑的時候,答錯的格子 應 正好等於改過的已知清單(自家外掛加旁證的三列答對、純 JVM 加 `src/main/resources` 那一列答對) [test:t_android_layout_corpus] [scope:4]
- [S10] 當用改之後的工具在多模組實驗專案照預期值表 S10 各列實跑時,結果 應 跟表相同 [manual:照預期值表 S10 各列在多模組實驗專案與它的複本上實跑,結果寫進實作紀錄與一篇 Verification] [scope:2]
- [S11] 當實作完成後逐項打開〈同步清單〉列的各處時,每一處 應 有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 [manual:逐項打開同步清單核對,結果寫進實作紀錄] [scope:4]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 模組資料夾有 `src/main/AndroidManifest.xml`(一般檔) | `src/main/AndroidManifest.xml` | 〈旁證〉第 1 種 |
| S1 | 有 `src/main/res`(資料夾),沒有清單檔 | `src/main/res` | 〈旁證〉第 2 種 |
| S1 | 有 `src/androidTest`(資料夾),前兩種都沒有 | `src/androidTest` | 〈旁證〉第 3 種 |
| S1 | 有 `src/androidTestDemo` 與 `src/androidInstrumentedTest`,前兩種都沒有 | `src/androidInstrumentedTest`(名字排序在前) | 〈旁證〉第 3 種:好幾個取排序最前面 |
| S1 | 三種都有 | `src/main/AndroidManifest.xml`(照順序第一種) | 〈旁證〉順序 |
| S1 | `src/main/AndroidManifest.xml` 是資料夾;`src/main/res` 是一般檔;`src/androidTest` 是一般檔 | None(三個各自一列,各回 None) | 〈旁證〉:清單檔要是檔、另兩種要是資料夾 |
| S1 | 只有 `src/main/resources`、`src/test`、`src/androidtest`(小寫)、`src/androidUnitTest`、`src/main/kotlin` | None | 〈旁證〉第 3 種:名字要整個符合;`src/main/resources` 是純 JVM 的資源資料夾 |
| S1 | 清單檔放在 `src/debug/AndroidManifest.xml` 或模組資料夾最上層,沒有 `src/main` 的 | None | 〈旁證〉第 1 種只看 `src/main` |
| S1 | 模組資料夾不存在;給 None;給的路徑是一般檔 | None | 〈旁證〉第一點末段:不存在、不是資料夾回 None |
| S1 | 模組資料夾是指到真資料夾的符號連結,真資料夾有 `src/main/res` | `src/main/res` | 〈旁證〉:跟著符號連結看 |
| S2 | 平台根底下 `feat/build.gradle.kts` 只有 `id("lab.android.library")`,另有 `feat/src/main/AndroidManifest.xml`;任務 `:feat:test` | 擋(回 `[":feat:test"]`) | 〈旁證〉;〈為什麼〉實跑表第三列加上旁證 |
| S2 | 同上但沒有任何旁證 | 不擋(空清單) | 〈旁證〉末段:判不出不擋;實跑表第三列 |
| S2 | `core/build.gradle.kts` 只有 `id("lab.jvm.library")`,有 `core/src/main/resources` 與 `core/src/test`;任務 `:core:test` | 不擋 | 實跑表第二列;PRIOR-ART ② |
| S2 | `app/build.gradle.kts` 直寫 `com.android.application`,沒有旁證;任務 `:app:test` | 擋(跟改之前相同) | 〈旁證〉:建置檔字樣照舊算 |
| S2 | 模組沒有建置檔、只有 `src/main/res`;任務 `:m:test` | 擋 | 〈旁證〉:`_gradle_module_android` 兩個條件是「或」 |
| S2 | 任務 `:legacy:test`,平台根底下沒有 `legacy` 資料夾(模組另外指定資料夾);沒給 `module_dir` | 不擋 | 〈現況〉;實跑表第四列 |
| S2 | 同上,給 `module_dir` 指到 `payments/legacy-impl`(建置檔只有自家外掛名、有 `src/main/res`) | 擋 | 〈現況〉:給了 `module_dir` 看那個資料夾;〈旁證〉 |
| S2 | 任務 `:feat:testDebugUnitTest`,`feat` 有清單檔 | 不擋(變體任務本來就不擋) | 〈現況〉第一點:只有 `<模組>:test` 形狀才看模組 |
| S2 | 頂層 `test`,平台根的建置檔都沒有 Android 字樣,但 `feat/src/main/AndroidManifest.xml` 存在 | 不擋(頂層的判法不動,不看旁證) | 〈旁證〉第三點 |
| S3 | 測試指令 `./gradlew :feat:test --tests '*{method}'`,`feat` 只有自家外掛名加清單檔 | 回的原因裡有「判成 Android 看的是」那一行,而且排在「正確格式」那一行之前 | 〈旁證〉第四點 |
| S3 | 測試指令 `./gradlew :YOUR_MODULE:testDebugUnitTest --tests '*{method}'`(只有佔位字) | 回的原因裡沒有那一行 | 〈旁證〉第四點 |
| S4 | 輸出含相鄰兩行 `Problem configuring task :feature:checkout:impl:test from command line.`、`> Unknown command-line option '--tests'.` | 回的句子含 `:feature:checkout:impl:test`、「不收 --tests」與 `test<Variant>UnitTest` | 〈事後翻譯〉;〈為什麼〉實跑的原文 |
| S4 | 同上,兩行的行尾都是 `\r\n` | 同上 | 〈事後翻譯〉:行尾可有 `\r` |
| S4 | 只有 `> Unknown command-line option '--tests'.` 一行,前一行是別的字 | 空字串 | 〈事後翻譯〉:只認相鄰兩行 |
| S4 | 兩行之間隔了一個空行 | 空字串 | 〈事後翻譯〉:相鄰 |
| S4 | `> Unknown command-line option '--info2'.`(別的選項) | 空字串 | 〈事後翻譯〉:只認 `--tests` |
| S4 | 一般的測試失敗輸出(`AssertionError`、`BUILD FAILED`);空字串;None | 空字串 | 〈事後翻譯〉 |
| S4 | 任務名長 200 字;任務名裡有終端控制字元 | 句子裡的任務名最多 60 字;控制字元不原樣出現 | 〈事後翻譯〉:過 `_kill_esc`、截 60 字 |
| S4 | 輸出裡有兩組(任務 `:a:test` 在前、`:b:test` 在後) | 句子點名 `:a:test` | 〈事後翻譯〉:取第一組 |
| S5 | 逐支跑:測試指令印出 S4 第一列那兩行、離開碼 1 | 結果列判定 `abort`;說明欄以 `baseline 非綠(rc=1)` 開頭、後面接 `;` 與翻譯句 | 〈事後翻譯〉第二點 |
| S5 | 逐支跑:測試指令印一般的失敗、離開碼 1 | 說明欄跟改之前逐字相同(`baseline 非綠(rc=1)`) | 〈事後翻譯〉第二點 |
| S5 | 合併快篩通過之後交結果列的那一段:某一支的基準輸出是那兩行、離開碼 1 | 那一列說明欄同樣接翻譯句 | 〈事後翻譯〉第二點:兩處 |
| S6 | Kotlin 平台,測試指令 `./gradlew :shared:jvmTest --tests '*{method}'` | 印一行,開頭是「這次不合併(指令形狀不支援),照逐支跑」,後面有「只認一個帶模組路徑的任務 test 或 test<變體>UnitTest」;記下的原因是「指令形狀不支援」 | 〈合併那一行〉 |
| S6 | Kotlin 平台,測試指令 `./gradlew :app:testDebugUnitTest :lib:testDebugUnitTest --tests '*{method}'`(兩個任務) | 同上,有補充句 | 〈合併那一行〉:找得到 Gradle 段就接 |
| S6 | Kotlin 平台,測試指令 `{python} tests/run.py {method}` | 只有原句,沒有補充句 | 〈合併那一行〉第二點 |
| S6 | C# 平台 | 是 C# 那一句(「只認 Gradle」「改 run_cmd 也不會合併」),沒有新的補充句 | 〈合併那一行〉第二點 |
| S9 | 自家外掛 id 加清單檔;加資源資料夾;加 `src/androidTest` | 三列都是 Android | 〈語料與筆記〉 |
| S9 | 自家外掛的純 JVM 模組加 `src/main/resources` | 不是 Android | 〈語料與筆記〉 |
| S9 | 自家外掛別名、自家外掛 id(都沒有旁證) | 答不是(留在已知答錯清單) | 〈語料與筆記〉;〈旁證〉末段 |
| S10 | 實驗專案:對 `:feature:checkout:impl:test` 問事前檢查 | 不擋(沒有旁證) | 〈為什麼〉實跑表 |
| S10 | 實驗專案:測試指令寫成 `./gradlew :feature:checkout:impl:test --tests '*{method}' --offline`,跑一次殺傷力驗證 | 判定 `abort`;說明欄有翻譯句、點名 `:feature:checkout:impl:test` | 〈為什麼〉實跑;〈事後翻譯〉 |
| S10 | 實驗專案的複本:在 `feature/checkout/impl/src/main/` 放一支清單檔,再問事前檢查 | 擋;訊息有「判成 Android 看的是」那一行 | 〈旁證〉第一、四點 |
| S10 | 實驗專案:`:core:money:test` | 事前檢查不擋;殺傷力驗證照常跑完 | 實跑表第二列 |
| S10 | 實驗專案:`:app:test` | 擋(跟改之前相同) | 實跑表第一列 |
| S10 | 實驗專案:`:legacy-pay:test`(不寫模組指令表)跑一次殺傷力驗證 | 事前不擋;判定 `abort`、說明欄有翻譯句 | 實跑表第四列 |
| S11 | 逐項打開〈同步清單〉列的每一處 | 每一處都有對應的改動,或在實作紀錄寫明為什麼不用改 | 〈同步清單〉 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 認到 Gradle 那兩行就講「這個任務不收 `--tests`、改成帶變體的任務」 | Gradle 官方:`--tests` 是測試任務類型的命令列選項;Android 官方:只跑一支測試用帶變體的單元測試任務;2026-12-19 實跑的原文 | https://docs.gradle.org/current/userguide/java_testing.html#test_filtering ;https://developer.android.com/studio/test/command-line ;〈為什麼〉 |
| 旁證用清單檔、資源資料夾、裝置測試原始碼集三種 | Android 官方:這三個是 Android 建置外掛的預設原始碼集位置;純 JVM 的資源資料夾叫 `resources` | https://developer.android.com/build#sourcesets ;https://docs.gradle.org/current/userguide/java_plugin.html#sec:java_project_layout |
| 不靠外掛名字猜 | 公開專案的純 JVM 模組套了名字帶 `android` 的自家外掛 | https://raw.githubusercontent.com/android/nowinandroid/main/lint/build.gradle.kts |
| 判不出時不擋、事前不印,失敗時才講 | 2026-12-19 實跑:建置檔長得一樣的兩個模組一個是 Android、一個是純 JVM;工具既有做法:事前檢查只在確定時擋 | 〈為什麼〉實跑表;[[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]] |
| 翻譯句接在說明欄後面、用分號 | 工具既有做法:選擇點的 C# 跑法在同一欄用分號多接幾句原因 | [[Systems/guard-kill]] |
| 合併那一行接補充句、原因字串不變 | 工具既有做法:C# 平台已經用同一個接法(原因記固定字串,補充只接在印出那行後面) | [[Systems/guard-kill]] |
| 跨平台任務名不進合併快篩 | 使用者裁(總路線〈待使用者裁決〉第一題,照建議) | [[Projects/Android多模組支援總路線_計劃]] |

## 回退

- 怎麼退:整個提交 revert。不改任何帳、紀錄或設定的格式;說明欄多接的那一句是自由文字,舊的讀法照樣讀得了。
- 升版的副作用:建置檔只有自家外掛名、但模組資料夾有旁證的 Android 模組,測試指令寫成 `<模組>:test` 時,從「跑起來才失敗」變成「事前擋下」;基準不綠的說明欄在 Gradle 回那兩行時變長;合併那一行在 Gradle 指令時變長。
- 什麼時候退:純 JVM 模組合法的 `<模組>:test` 被擋;基準不綠的說明欄在沒有那兩行時跟改之前不同;合併快篩原本會合併的指令變成不合併。

## 實務隱患

- 純 JVM 模組剛好有 `src/main/res` 資料夾(有人把資源資料夾取這個名字)會被誤擋,而事前檢查沒有放行的開關;擋下訊息多的那一行就是給這種情形看的(看得出是哪種東西害的)。
- REVISIT:2027-03-31 看有沒有人回報純 JVM 模組被旁證誤擋;有就拿掉害到的那一種旁證。
- 建置檔只有自家外掛名、又沒有任何旁證的 Android 模組(實驗專案那兩個)事前照舊認不出,要跑到 Gradle 設定階段才失敗(小專案一秒,大專案可能數十秒);失敗時有翻譯句。
- 翻譯句靠 Gradle 的英文訊息字樣:Gradle 沒有把這句訊息在地化,但改版可能改字;對不上時退回現在的樣子(只有離開碼與摘錄),不會講錯。S10 的實跑用實驗專案現在的 Gradle 版本驗一次。
- 測試自己的輸出剛好印出那相鄰兩行、而且基準不綠時,說明欄會多接一句不相干的翻譯;判定不受影響。
- 看 `src` 底下有哪些資料夾要列一次 `src`:`src` 底下的資料夾數通常是個位數;事前檢查一次殺傷力驗證只問一次。
- 已排除:金流:只改一道事前檢查的判斷與兩句說明文字,不碰付款或金額的程式。
- 已排除:對外送出:沒有任何對外呼叫或通知。
- 已排除:不可逆:只看檔在不在與印訊息,不寫任何檔。
- 守衛面:碰得到。事前檢查擋的範圍變大(多擋有旁證的模組),不放寬任何既有的擋;說明欄與合併那一行只是多字,判定與離開碼不變。

## 審計修正紀錄

## 實作紀錄
