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
  - Systems/規格閘
related:
  - "[[Issues/選擇點在Gradle檔案監看開著時把該殺的壞法判成存活]]"
  - "[[Projects/殺傷力驗證編譯快取誤判_計劃]]"
  - "[[Projects/Android流程與搶票功能_調研]]"
---
# 殺傷力驗證Gradle沿用舊編譯_計劃

白話:殺傷力驗證(guard kill)與改動選擇點(choice-kill)在隔離工作樹裡把程式改壞、跑綁定測試,測試沒紅就判「存活」。Gradle 的檔案監看(背景程序靠作業系統通知得知哪些檔改了)偶爾沒察覺壞法那次的寫檔,沿用上一次的編譯結果,跑的其實是原版程式,於是該殺的壞法被判成存活。根因沒查明(見〈問題與最小解〉),所以修法不靠根因:殺傷力驗證自己在隔離工作樹裡跑測試的那幾處,一律關掉 Gradle 檔案監看;測試指令自己硬開監看、工具關不掉時,不跑、記錯誤並講原因。

## 名詞

- **壞法、存活、殺掉**:工具把一行程式改壞(壞法),跑綁定在條款上的測試;測試沒紅叫存活,紅了叫殺掉。
- **逐支流程、合併快篩、合批編譯、覆蓋基準、感染觀測**:選擇點跑測試的幾條路。逐支是每支測試各叫一次 Gradle;合併快篩是一次呼叫跑完全部綁定測試,先篩出「全部綠」的壞法;合批編譯是先一次編譯多個壞法、挑掉編不過的;覆蓋基準是跑原版程式量每支測試碰到哪些行;感染觀測是套上壞法後看程式狀態有沒有被改變。全部在殺傷力驗證建的隔離工作樹裡、殺傷力驗證那一趟執行期間跑。
- **硬開監看**:測試指令自己帶 `--watch-fs` 旗標,或帶 `-Dorg.gradle.vfs.watch=true` 屬性。Gradle 的命令列優先於環境變數,工具從環境關不掉。

## 問題與最小解

- 2026-12-11 多模組實驗([[Projects/Android流程與搶票功能_調研]]):純 Kotlin 模組一行 `<=` 改 `<` 被判存活。當時包在 gradlew 外的紀錄顯示,抓得到它的那支測試在「檔案確實是壞法」時 0.7 秒就成功、沒重編;同一行在測試指令外包 `--no-watch-fs` 重跑,有重編、測試紅、判殺掉(開、關各一次)。
- 2026-12-13 重現:最小純 Kotlin 專案開監看約 80 次漏 2 次(都在最早幾輪),關監看 6 次全對;用工具本身在實驗專案複製品上跑 10 次全對。試過並推翻的假設:暫存區路徑是符號連結、建置剛結束就改檔、背景程序閒置後才跑、背景程序剛啟動、同一支檔來回切換十多次。根因未明,Issue 留 open 記這件事。
- 最小解在工具這一層:專案設定(`gradle.properties`)管不到所有消費專案,而且使用者常為了開發速度開著監看;工具自己改壞程式再跑的那幾次關掉就好。合約測試閘、程式檢查、冒煙探針跑的是沒改壞的程式,沒有「改了檔 Gradle 沒察覺」這個情境,不動它們([[Projects/殺傷力驗證編譯快取誤判_計劃]] 的「不改合約測試閘與其他呼叫 `_kill_run` 的地方」照舊成立)。
- 原本另有第二層「Gradle 說被改模組的編譯已是最新就不採信」,設計審第一輪拿掉:同一個壞法跑第二支測試、或合併快篩交回逐支重跑時,編譯已是最新是合法的(壞法上一次已編好),照那條會把大量真結果降成跑不出結果;只看任務名也分不出多變體、KMP、Android 的 Java 任務。

PRIOR-ART:Gradle 官方文件把 `org.gradle.vfs.watch=false` 與 `--no-watch-fs` 列為關掉檔案監看的方法,關掉之後每次建置結束丟掉檔案狀態、下一次重新掃(https://docs.gradle.org/current/userguide/file_system_watching.html);`GRADLE_OPTS` 帶 `-D` 設 Gradle 屬性是官方在 CI 關背景程序的同一種寫法(https://docs.gradle.org/current/userguide/gradle_daemon.html);屬性的優先順序官方寫在 https://docs.gradle.org/current/userguide/build_environment.html ,本機實測結果見〈依據來源〉。Kotlin 社群在 macOS 回報過「改了程式沒生效、關監看就好」(https://slack-chats.kotlinlang.org/t/468540/hey-i-noticed-something-really-strange-today-i-m-not-sure-bu?t=v2),沒有根因。PIT、Stryker 這類突變工具在記憶體裡換掉位元組碼或每個突變重新編譯,不靠建置工具的增量判斷,所以沒有這個問題;本工具是在工作樹裡改原始碼再叫專案自己的測試指令,只能在呼叫那一端補。借用:`_kill_run` 的 `run_env`(已經在那裡剔協調變數、蓋 `extra_env`)、`cmd_guard_kill` 對整個平台組記錯誤的 `_kill_err_all`;自建:一個「殺傷力驗證進行中」的計數、一支判硬開監看的小函式。

RETIRE-IF:Gradle 的版本說明列出修掉 macOS 檔案監看漏事件、而且最低支援的 Gradle 版本已含修正時,這條可以拿掉;guard kill 改成每個壞法一份全新工作樹或在記憶體裡換掉程式時,這條可以拿掉;有消費專案反映關監看拖慢太多時,在那個專案開、關監看各跑同一批選擇點至少 50 個壞法,開監看那批零漏抓才改成可關。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 用 `GRADLE_OPTS` 的 `-Dorg.gradle.vfs.watch=false` 關監看 | Gradle 官方說明關監看的屬性;本機 Gradle 8.13 實跑印「Watching the file system is configured to be disabled」、沿用同一個背景程序 | https://docs.gradle.org/current/userguide/file_system_watching.html ;實測 2026-12-13:在 Android 實驗專案以 `GRADLE_OPTS` 帶與不帶該屬性各跑 `./gradlew -i help` 比對監看狀態 |
| 專案或使用者家目錄設定寫 `true` 時環境變數仍壓得過 | 實測:專案 `gradle.properties` 寫 `org.gradle.vfs.watch=true`、或 Gradle 使用者家目錄的 `gradle.properties` 寫 `true`,帶環境變數時兩者都印 disabled(網路上第三方說家目錄設定會壓過環境變數,實測不是) | 實測 2026-12-13 同上,三種設定位置各跑一次;https://docs.gradle.org/current/userguide/build_environment.html |
| 指令自己帶 `--watch-fs` 時關不掉,改記錯誤 | 實測:指令帶 `--watch-fs` 時環境變數壓不過,監看照開;偷偷放行等於回到會誤判的狀態 | 實測 2026-12-13:同一個 Android 實驗專案,`GRADLE_OPTS` 帶關監看屬性、指令另帶 `--watch-fs` 跑 `./gradlew -i help`,印出監看已開 |
| 只在殺傷力驗證那一趟執行期間生效 | 誤判只發生在「改了檔再跑」;合約測試閘與程式檢查跑沒改過的程式,改它們只多成本 | [[Projects/殺傷力驗證編譯快取誤判_計劃]] 的不做;設計審第一輪整合席 |
| 用「殺傷力驗證進行中」一個開關,不逐個呼叫端加參數、也不看工作目錄 | 逐個呼叫端加參數,設計審第一輪的鏡像核對就發現漏了兩處(合批編譯、感染觀測),新呼叫端也會漏;隔離工作樹也被修正關卡與程式檢查拿來跑,看目錄會連帶改到它們 | `scripts/lumos`(`_isolated_worktree` 的三個呼叫端:殺傷力驗證、修正關卡、專案層程式檢查) |

## 做法

- **殺傷力驗證進行中就關監看**:新增模組層計數 `_KILL_NOWATCH`(整數,初值 0)。`cmd_guard_kill` 開始跑平台組之前加一、整段結束(含例外)在 finally 減一。`_kill_run` 在 `run_env` 組好(含 `extra_env` 蓋上去之後)時,計數大於 0 就把 `GRADLE_OPTS` 設成原值後面接一個空白與 `-Dorg.gradle.vfs.watch=false`(原值沒有或是空字串就只放這一段)。`extra_env` 給的 `GRADLE_OPTS` 照字典覆蓋規則取代環境原值,再照同樣規則接上。JVM 同名系統屬性後者為準,所以使用者在 `GRADLE_OPTS` 寫的 `true` 會被蓋掉。計數為 0 時環境與改動前相同。這個變數也會傳給不是 Gradle 的指令(Python、npm、dotnet),它們不讀,行為不變。
- **因此吃到的呼叫端**(現在九處,之後新加在殺傷力驗證裡的也自動吃到):逐支流程的基準與壞法那次(`cmd_guard_kill` 兩處)、覆蓋分析(`_KillPrep._analyze`)、合批編譯(`_KillCompileCore.compile`)、感染觀測(`_InfectPrep._call`)、覆蓋紅之後不掛再跑一次(`_KillCovBase.red_rerun`)、量單支基準(`_kill_merge_base_run`、`_kill_measure_singles`)、合併那次(`_kill_merge_screen`);C# 結果檔跑法(`_cs_trx_run`)也在期間內,收到變數但不讀。合約測試閘、專案層程式檢查(含另一條自己開程序的 `_lint_spawn`)、冒煙探針、修正關卡不在殺傷力驗證期間內,不受影響。
- **硬開監看就不跑**:新增 `_kill_forced_watch(run_cmd)` → 理由字串或空字串。在 `run_cmd` 整串字面(含引號裡,例如 `sh -c "./gradlew --watch-fs test"`)找 `--watch-fs`(前後不接英數或連字號,所以 `--no-watch-fs` 不算)或 `-Dorg.gradle.vfs.watch=true`(後面不接英數),找到就回「測試指令自己打開了 Gradle 檔案監看(<那一段>),工具關不掉,壞法可能沿用舊編譯;拿掉它再跑」。`cmd_guard_kill` 拿到平台的 `run_cmd` 之後、建工作樹之前判,有理由就照平台不在設定裡那條路 `_kill_err_all` 把這組配方全記錯誤、換下一個平台。選擇點吃到錯誤列,照既有判法記成跑不出結果、原因帶這句。
- **同步舊句**:[[Systems/guard-kill]] 那條「一般的破壞測試指令與 Kotlin 平台除了兩處共用改動之外不變」改成也列出關監看;[[Projects/殺傷力驗證編譯快取誤判_計劃]] 的「不改合約測試閘與其他呼叫 `_kill_run` 的地方」旁補一句:殺傷力驗證自己的呼叫從本計劃起關監看,合約測試閘照舊不動;[[Systems/規格閘]] 寫 `_kill_run` 環境一律用 `_choice_shard_scrub_env` 的那條旁邊補一句指向 guard-kill 的關監看,只放指向不複寫。實作時寫。

## 不做

- 不追根因(使用者 2026-12-13 裁「先修再說」);Issue 保持 open,寫明這次封住的方式。
- 不讀 Gradle 輸出判「編譯已是最新」(設計審第一輪拿掉,理由見〈問題與最小解〉)。
- 不改測試指令字串(不在 `run_cmd` 裡插 `--no-watch-fs`):拆指令要處理包裝腳本、多段指令、引號,環境變數一處就蓋到。
- 不改合約測試閘、專案層程式檢查、冒煙探針、修正關卡跑測試的環境。
- 不處理 Maven、Bazel 等其他建置工具。

## 驗收條款

- [S1] 當殺傷力驗證跑測試指令而環境裡原本沒有 GRADLE_OPTS 時,子程序看到的 GRADLE_OPTS 應 恰好是 -Dorg.gradle.vfs.watch=false;同一支函式不打開這個選項時,子程序看到的 GRADLE_OPTS 應 跟環境原值相同 [test:t_kill_run_disables_gradle_watch]
- [S2] 當環境裡原本的 GRADLE_OPTS 是 -Xmx1g 時,子程序看到的值 應 是原值後面接一個空白與 -Dorg.gradle.vfs.watch=false;呼叫端額外給的 GRADLE_OPTS 應 取代環境原值後照同樣規則接上 [test:t_kill_run_disables_gradle_watch]
- [S3] 當殺傷力驗證跑一條配方時,基準那次與壞法那次的子程序 應 都看到關監看的 GRADLE_OPTS;選擇點打開合併快篩、合批編譯與覆蓋時,每一次測試指令的子程序也 應 都看到;殺傷力驗證結束後(含丟例外結束)再叫跑測試的函式、以及合約測試閘跑綁定測試時 不應 看到 [test:t_kill_nowatch_only_kill_sites]
- [S4] 當平台的測試指令含 --watch-fs 或 -Dorg.gradle.vfs.watch=true 一段時,殺傷力驗證 應 不跑那組配方、每條記 error,detail 含「工具關不掉」;含 --no-watch-fs 或 -Dorg.gradle.vfs.watch=false 時 應 照常跑 [test:t_kill_forced_watch_is_error]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 環境沒有 GRADLE_OPTS,打開選項 | 子程序的 GRADLE_OPTS 是 `-Dorg.gradle.vfs.watch=false` | Gradle 官方檔案監看文件的屬性名 |
| S1 | 環境 GRADLE_OPTS 是 `-Xmx1g`,不打開選項 | 子程序的 GRADLE_OPTS 是 `-Xmx1g` | 合約測試閘等呼叫端不受影響 |
| S2 | 環境 GRADLE_OPTS 是 `-Xmx1g`,打開選項 | `-Xmx1g -Dorg.gradle.vfs.watch=false` | 原值保留、JVM 同名屬性後者為準 |
| S2 | 環境 GRADLE_OPTS 是 `-Xmx1g`,呼叫端額外給 `-Xmx2g`,打開選項 | `-Xmx2g -Dorg.gradle.vfs.watch=false` | 額外變數以呼叫端為準 |
| S3 | 一條配方,測試指令把 GRADLE_OPTS 寫進檔 | 基準與壞法兩次寫下的值都含 `vfs.watch=false` | 實測 2026-12-11 誤判發生在壞法那次 |
| S3 | 選擇點跑一個有兩支綁定測試的壞法,合併快篩、合批編譯、覆蓋都開,測試指令每次把 GRADLE_OPTS 寫一行進檔 | 檔裡每一行都含 `vfs.watch=false` | 本計劃〈做法〉:殺傷力驗證期間全部吃到 |
| S3 | 殺傷力驗證丟例外結束後,再叫跑測試的函式 | 子程序的 GRADLE_OPTS 不含 `vfs.watch` | 計數在 finally 減回 |
| S3 | 合約測試閘跑一支綁定測試,測試指令把 GRADLE_OPTS 寫進檔 | 寫下的值不含 `vfs.watch` | 本計劃〈不做〉 |
| S4 | 測試指令 `./gradlew --watch-fs test --tests {method}` | 每條配方 error,detail 含「工具關不掉」,測試沒跑 | 實測 2026-12-13:命令列旗標壓過環境變數 |
| S4 | 測試指令 `GRADLE_OPTS=x ./gradlew -Dorg.gradle.vfs.watch=true test` | 每條配方 error,detail 含「工具關不掉」,測試沒跑 | 命令列的 `-D` 屬性壓過 `GRADLE_OPTS`,同一次實測 |
| S4 | 測試指令 `sh -c "./gradlew --watch-fs test"` | 每條配方 error,detail 含「工具關不掉」 | 字面在引號裡也算 |
| S4 | 測試指令 `./gradlew --no-watch-fs test --tests {method}` | 照常跑 | 關監看不是硬開 |

## 回退

- revert 實作提交:工具跑 Gradle 回到沿用專案的監看設定、硬開監看不再記錯誤;舊的偶發誤判會回來,筆記與帳不受影響。
- revert 之後本計劃條款綁的 `[test:]` 會懸空,status 改 superseded 或在〈實作紀錄〉記一句「已撤回」。

## 實務隱患

- 關監看讓每次建置多一次掃檔;大型專案一次多幾秒,選擇點一行跑多支測試時會累加。
- 硬開監看的判斷只看指令字面(引號裡也看):寫在包裝腳本檔裡、或經由變數展開組出來的硬開,工具看不到,只剩環境變數那一道;實測環境變數壓得過專案與使用者家目錄的設定檔,壓不過的只有命令列。
REVISIT:2027-03-13 看選擇點與殺傷力在消費專案的耗時:關監看後平均每次測試呼叫多幾秒、有沒有人反映慢,照 RETIRE-IF 判要不要在那個專案做開關監看對照

## 審計修正紀錄

- r1(2026-12-13,4 席):24 條/blocking 4/第二層「編譯已是最新」會把合法的重跑降級,整層拿掉;第一層從共用函式改成只在殺傷力驗證那一趟期間生效(鏡像核對發現逐處加參數漏兩處,改成一個開關);測試指令硬開監看改記錯誤。
- 卷證:`governance/review-reports/殺傷力驗證Gradle沿用舊編譯/`
