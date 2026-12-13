---
type: project
status: doing
created: 2026-12-13
updated: 2026-12-13
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/guard-kill
related:
  - "[[Issues/選擇點在Gradle檔案監看開著時把該殺的壞法判成存活]]"
  - "[[Projects/殺傷力驗證編譯快取誤判_計劃]]"
  - "[[Projects/Android流程與搶票功能_調研]]"
---
# 殺傷力驗證Gradle沿用舊編譯_計劃

白話:殺傷力驗證(guard kill)與改動選擇點(choice-kill)在隔離工作樹裡把程式改壞、跑綁定測試,測試沒紅就判「存活」。Gradle 的檔案監看(背景程序靠作業系統通知得知哪些檔改了)偶爾沒察覺壞法那次的寫檔,沿用上一次的編譯結果,跑的其實是原版程式,於是該殺的壞法被判成存活。根因沒查明(見〈問題與最小解〉),所以修法不靠根因:一、工具跑測試時一律關掉 Gradle 檔案監看;二、壞法那次 Gradle 自己說「被改的那個模組的正式碼編譯已是最新」,那次的結果(存活或殺掉)就不採信。

## 名詞

- **壞法、存活、殺掉**:工具把一行程式改壞(壞法),跑綁定在條款上的測試;測試沒紅叫存活,紅了叫殺掉。
- **逐支流程、合併快篩**:選擇點跑測試的兩條路。逐支是每支測試各叫一次 Gradle;合併快篩是一次呼叫跑完全部綁定測試,先篩出「全部綠」的壞法,有任何不乾淨就交回逐支。
- **弱證據**:結果可能不可信(例:修改時間沒錯開)。帶弱證據的存活,選擇點記成「跑不出結果」(程式裡的 `no_result`),要人看,不當真存活;帶弱證據的殺掉不算決定性結果,同組下一支測試照跑。
- **旁路欄**:結果列上以底線開頭、只在程式內部傳遞、輸出 `--json` 前濾掉的欄位(例:`_mtime_unsure`)。
- **Gradle 任務狀態**:主控台每個任務一行 `> Task <路徑>`,後面接狀態字:沒有狀態字=有執行;`UP-TO-DATE`=輸入輸出都沒變、沒執行;`FROM-CACHE`=從建置快取取用輸出;`NO-SOURCE`=沒有輸入檔。**變體**指 Android 的建置變體(`compileDebugKotlin` 的 Debug)。

## 問題與最小解

- 2026-12-11 多模組實驗([[Projects/Android流程與搶票功能_調研]]):純 Kotlin 模組一行 `<=` 改 `<` 被判存活。當時包在 gradlew 外的紀錄顯示,抓得到它的那支測試在「檔案確實是壞法」時 0.7 秒就成功、沒重編;同一行在測試指令外包 `--no-watch-fs` 重跑,有重編、測試紅、判殺掉(開、關各一次)。
- 2026-12-13 重現:最小純 Kotlin 專案開監看約 80 次漏 2 次(都在最早幾輪),關監看 6 次全對;用工具本身在實驗專案複製品上跑 10 次全對。試過並推翻的假設:暫存區路徑是符號連結、建置剛結束就改檔、背景程序閒置後才跑、背景程序剛啟動、同一支檔來回切換十多次。根因未明,Issue 留 open 記這件事。
- 最小解在工具這一層:專案設定(`gradle.properties`)管不到所有消費專案,而且使用者常為了開發速度開著監看;工具自己跑的那幾次關掉就好。

PRIOR-ART:Gradle 官方文件把 `org.gradle.vfs.watch=false` 與 `--no-watch-fs` 列為關掉檔案監看的方法,關掉之後每次建置結束丟掉檔案狀態、下一次重新掃(https://docs.gradle.org/current/userguide/file_system_watching.html);`GRADLE_OPTS` 帶 `-D` 設 Gradle 屬性是官方在 CI 關背景程序的同一種寫法(https://docs.gradle.org/current/userguide/gradle_daemon.html)。Kotlin 社群在 macOS 回報過「改了程式沒生效、關監看就好」(https://slack-chats.kotlinlang.org/t/468540/hey-i-noticed-something-really-strange-today-i-m-not-sure-bu?t=v2),沒有根因。PIT、Stryker 這類突變工具在記憶體裡換掉位元組碼或每個突變重新編譯,不靠建置工具的增量判斷,所以沒有這個問題;本工具是在工作樹裡改原始碼再叫專案自己的測試指令,只能在呼叫與判讀兩端補。借用:`_kill_run` 的 `run_env`(已經在那裡剔協調變數)、「修改時間沒錯開」的弱證據路徑(`_mtime_unsure` → `weak` → choice-kill 記跑不出結果,[[Projects/殺傷力驗證編譯快取誤判_計劃]])、`_gradle_module_candidate`、`_gradle_task_list`;自建:讀 Gradle 任務行判「正式碼編譯已是最新」。

RETIRE-IF:Gradle 官方修掉 macOS 檔案監看漏事件的問題、而且最低支援的 Gradle 版本已含修正時,第一層可以拿掉;guard kill 改成每個壞法一份全新工作樹或在記憶體裡換掉程式時,兩層都可以拿掉;連續 90 天治理帳的選擇點與殺傷力紀錄裡沒有一筆原因是「編譯已是最新」而且有專案反映關監看拖慢太多時,第一層改成可關。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 用 `GRADLE_OPTS` 的 `-Dorg.gradle.vfs.watch=false` 關監看 | Gradle 官方說明關監看的屬性;本機 Gradle 8.13 實跑印「configured to be disabled」、沿用同一個背景程序,專案 `gradle.properties` 寫 `true` 時仍被壓過 | https://docs.gradle.org/current/userguide/file_system_watching.html ;實測 2026-12-13:在 Android 實驗專案以 `GRADLE_OPTS` 帶與不帶該屬性各跑 `./gradlew -i help` 比對監看狀態 |
| 加在 `_kill_run` 一處、所有呼叫端都吃到 | 吃到舊編譯結果在殺傷力、選擇點、合約測試閘、程式檢查都會誤判,一條規則全部蓋到 | [[Systems/guard-kill]] |
| 不採信「編譯已是最新」那次的結果 | 誤判那次 Gradle 沒重編;建置工具自己的任務結果比修改時間更直接 | 實測 2026-12-11:多模組實驗在 gradlew 外包記錄腳本,誤判那次壞法呼叫 0.7 秒成功;見 [[Projects/Android流程與搶票功能_調研]] |
| 只認 UP-TO-DATE、不認 FROM-CACHE | 建置快取的鍵由輸入內容雜湊算出,壞法以前編過、從快取取用是合法的 | https://docs.gradle.org/current/userguide/build_cache.html |
| 合併快篩遇到就交逐支流程 | 快篩只是加速,逐支那邊已有第一層,重跑多半得到真結果 | [[Projects/選擇點變異加速_計劃]] |

## 做法

- **第一層(`_kill_run`)**:組子程序環境(`run_env`,含呼叫端 `extra_env` 蓋上去之後)時,`GRADLE_OPTS` 原本的值保留,後面接一個空白與 `-Dorg.gradle.vfs.watch=false`(原本沒有或是空字串就只放這一段)。`extra_env` 給的 `GRADLE_OPTS` 照字典覆蓋規則取代環境原值,再照同樣規則接上。JVM 同名系統屬性後者為準,所以使用者在 `GRADLE_OPTS` 寫的 `true` 會被蓋掉;測試指令自己帶 `--watch-fs` 時以指令為準(Gradle 的命令列旗標優先),由第二層兜底。這個變數也會傳給不是 Gradle 的指令(Python、npm、dotnet),它們不讀,行為不變。
- **第二層(判讀)**:新增 `_kill_gradle_stale(tail, target, run_dir, cmd)` → True / False。`cmd` 是那一次實際跑的指令(逐支是展開後的那一條,合併快篩是合併指令):
  - `_gradle_task_list(cmd)` 回空清單(不是 Gradle 指令或切不了)→ False。
  - 對每個 Gradle 段:`-p` 值空 → 根 = `run_dir`;否則根 = `_under_root(run_dir, -p 值)`(跟 `_situation_rule_android_cmd_problem` 同一種解法)。
  - 模組路徑:`_gradle_module_candidate(根, target)` 有值就用;回 None 時,從被改檔所在資料夾往上到根(不含根)有任何一層有 `build.gradle*` → 名字不合規、判不了,這一段 False;都沒有 → 根專案,模組路徑是空字串。
  - 語言:被改檔 `.kt` 看 `Kotlin`、`.java` 看 `Java`,其餘副檔名整個回 False。
  - 輸出任何一行(去掉行尾空白)完全等於 `> Task <模組路徑>:compile<變體><語言> UP-TO-DATE`,而且變體只由英數組成、不含 `Test`(排除 `compileTestKotlin`、`compileDebugUnitTestKotlin`、`compileDebugAndroidTestKotlin`、`compileTestFixturesKotlin`)→ True。
  - 已知看不到的情形:專案在 settings 裡把模組的 `projectDir` 指到別處、或指令帶 `-q` 不印任務行時,判不出來、回 False;這兩種只剩第一層。
- **接上逐支流程**:`cmd_guard_kill` 壞法那次沒逾時、而且 `_kill_gradle_stale` 為真 → 結果列記旁路欄 `_build_stale=True`,不論判成存活或殺掉(沒重編時,紅也不是壞法造成的)。同一次只在標準錯誤印一行提醒。
- **弱證據理由抽成一支**:現在「這列有哪些弱證據理由」在兩處各寫一份——`cmd_guard_kill` 收尾蓋章(餵 `result_out` 與殺傷力帳本)與 `_KillHooks.flush`(餵 choice-kill 的 `on_row`)。抽成 `_kill_weak_whys(mk, node_dirty, res)` 兩處共用,新增一項「建置工具說編譯已是最新(可能沿用舊的編譯結果)」對應 `_build_stale`。`--json` 輸出前的旁路欄濾除清單加 `_build_stale`。choice-kill 既有的 `_choice_kill_judge` 已會把帶弱證據的存活判成跑不出結果、把帶弱證據的殺掉當非決定性,不改。
- **接上合併快篩**:`_kill_merge_screen` 裡 `_choice_merge_classify` 回 `pass` 之後、記 `mg.kinds` 之前,用合併指令與它的輸出判 `_kill_gradle_stale`;為真 → 改成 `unclean`、原因「編譯已是最新」,照既有沒跑乾淨的路走(記原因、照事件行排逐支順序、斷路器照沒跑乾淨計數、回 `"single"` 交逐支流程),不交合併判的存活列。

## 不做

- 不追根因(使用者 2026-12-13 裁「先修再說」);Issue 保持 open,寫明這次封住的方式。
- 不改測試指令字串(不在 `run_cmd` 裡插 `--no-watch-fs`):拆指令要處理包裝腳本、多段指令、引號,環境變數一處就蓋到。
- 不處理 Maven、Bazel 等其他建置工具;C# 跑法與其他非 Gradle 指令收到 `GRADLE_OPTS` 但不讀,行為不變。
- 不把 FROM-CACHE 當沒重編。

## 驗收條款

- [S1] 當殺傷力驗證跑測試指令而環境裡原本沒有 GRADLE_OPTS 時,子程序看到的 GRADLE_OPTS 應 恰好是 -Dorg.gradle.vfs.watch=false [test:t_kill_run_disables_gradle_watch]
- [S2] 當環境裡原本的 GRADLE_OPTS 是 -Xmx1g 時,子程序看到的值 應 是原值後面接一個空白與 -Dorg.gradle.vfs.watch=false;呼叫端額外給的 GRADLE_OPTS 應 取代環境原值後照同樣規則接上 [test:t_kill_run_disables_gradle_watch]
- [S3] 當被改檔是 Kotlin 或 Java、指令是 Gradle、輸出有被改檔所屬模組(或根專案)的正式碼編譯任務是 UP-TO-DATE 時,判讀 應 回真;-p 給相對路徑時 應 相對執行目錄解析模組 [test:t_kill_gradle_stale_detects]
- [S4] 當 UP-TO-DATE 的只有別的模組的編譯、只有測試碼的編譯(compileTestKotlin、compileDebugUnitTestKotlin)、編譯是 FROM-CACHE 或有執行、語言對不上(Kotlin 檔只有 compileJava UP-TO-DATE)、被改檔是其他副檔名、指令不是 Gradle、或模組資料夾名字不合規時,判讀 應 回假 [test:t_kill_gradle_stale_detects]
- [S5] 當殺傷力驗證壞法那次測試全綠而判讀回真時,這一列 應 判 survived 且 weak 為 true,result_out 與 on_row 的 weak_why 都 應 含「編譯已是最新」,--json 不應 出現 _build_stale 欄;壞法那次紅了而判讀回真時,on_row 的 weak 應 為 true [test:t_kill_gradle_stale_compile_is_weak]
- [S6] 當選擇點合併快篩那次全綠而判讀回真時,這個壞法 應 交逐支流程重跑、不應 交出合併判的存活列,帳上快篩結果 應 記沒跑乾淨、原因含「編譯已是最新」 [test:t_choice_merge_stale_compile_goes_single]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 環境沒有 GRADLE_OPTS | 子程序的 GRADLE_OPTS 是 `-Dorg.gradle.vfs.watch=false` | Gradle 官方檔案監看文件的屬性名 |
| S2 | 環境 GRADLE_OPTS 是 `-Xmx1g` | `-Xmx1g -Dorg.gradle.vfs.watch=false` | 原值保留、JVM 同名屬性後者為準 |
| S3 | 被改檔 `core/money/src/main/kotlin/M.kt`(`core/money` 有建置檔),指令 `./gradlew :core:money:test`,輸出有 `> Task :core:money:compileKotlin UP-TO-DATE` | 真 | 實測 2026-12-11 誤判那次 Gradle 沒重編 |
| S3 | 被改檔在根專案 `src/main/java/A.java`,輸出有 `> Task :compileJava UP-TO-DATE` | 真 | 同上,根專案任務路徑以 `:` 開頭 |
| S3 | 指令 `./gradlew -p sub :m:test`,被改檔 `sub/m/src/main/kotlin/M.kt`(`sub/m` 有建置檔),輸出有 `> Task :m:compileDebugKotlin UP-TO-DATE` | 真 | Gradle `-p` 讓 `sub` 成為根專案 |
| S4 | 同第一列 S3,但 UP-TO-DATE 的是 `:app:compileDebugKotlin`、或 `:core:money:compileTestKotlin`、或 `:core:money:compileKotlin FROM-CACHE`、或 `:core:money:compileKotlin`(沒有狀態字)、或只有 `:core:money:compileJava UP-TO-DATE` | 假 | Gradle 建置快取文件:快取鍵由輸入內容算出;測試碼編譯不含被改檔 |
| S4 | 被改檔 `.py`、或指令是 `python3 -m pytest`、或模組資料夾名有空白 | 假 | 本計劃〈做法〉第二層 |
| S5 | 逐支流程,壞法那次 rc 0、判讀為真 | survived、weak 真、weak_why 含「編譯已是最新」 | 實測 2026-12-11 |
| S5 | 逐支流程,壞法那次 rc 1、判讀為真 | on_row 的 weak 真 | 沒重編時紅不是壞法造成的 |
| S6 | 合併快篩那次全綠、判讀為真 | 交逐支流程;快篩結果記沒跑乾淨、原因含「編譯已是最新」 | 本計劃〈做法〉接上合併快篩 |

## 回退

- revert 實作提交:兩層都拿掉,工具跑 Gradle 回到沿用專案的監看設定;舊的偶發誤判會回來,筆記與帳不受影響。
- revert 之後本計劃條款綁的 `[test:]` 會懸空,status 改 superseded 或在〈實作紀錄〉記一句「已撤回」。

## 實務隱患

- 關監看讓每次建置多一次掃檔;大型專案一次多幾秒,選擇點一行跑多支測試時會累加。
REVISIT:2027-03-13 看選擇點與殺傷力在消費專案的耗時與治理帳原因欄:有沒有「編譯已是最新」記錄、關監看後平均每次測試呼叫多幾秒,照 RETIRE-IF 判要不要改可關
