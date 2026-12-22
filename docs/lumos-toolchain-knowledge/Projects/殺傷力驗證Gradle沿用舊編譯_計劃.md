---
type: project
status: done
created: 2026-12-13
updated: 2026-12-13
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/guard-kill
  - Systems/規格閘
  - Systems/bound-tests-gate
related:
  - "[[Issues/選擇點在Gradle檔案監看開著時把該殺的壞法判成存活]]"
  - "[[Projects/殺傷力驗證編譯快取誤判_計劃]]"
  - "[[Projects/Android流程與搶票功能_調研]]"
---
# 殺傷力驗證Gradle沿用舊編譯_計劃

白話:殺傷力驗證(guard kill)與改動選擇點(choice-kill)在隔離工作樹裡把程式改壞、跑綁定測試,測試沒紅就判「存活」。Gradle 的檔案監看(背景程序靠作業系統通知得知哪些檔改了)偶爾沒察覺壞法那次的寫檔,沿用上一次的編譯結果,跑的其實是原版程式,於是該殺的壞法被判成存活。做這份計劃時根因還沒查明(2026-12-22 重現並查到,見 [[Verification/Gradle檔案監看漏判根因重現_2026-12-22]]),所以修法不靠根因:工具自己跑測試時,在兩個 Gradle 啟動時都會讀的環境變數裡關掉檔案監看;只有合約測試閘(含它的 C# 跑法)、程式檢查、冒煙探針這幾處跑沒改壞程式的呼叫明講不關。測試指令自己硬開監看、或把兩個環境變數都改寫掉、工具關不掉時,不跑、記錯誤並講原因。

## 名詞

- **壞法、存活、殺掉**:工具把一行程式改壞(壞法),跑綁定在條款上的測試;測試沒紅叫存活,紅了叫殺掉。
- **逐支流程、合併快篩、合批編譯、覆蓋基準、感染觀測**:選擇點跑測試的幾條路。逐支是每支測試各叫一次 Gradle;合併快篩是一次呼叫跑完全部綁定測試,先篩出「全部綠」的壞法;合批編譯是先一次編譯多個壞法、挑掉編不過的;覆蓋基準是跑原版程式量每支測試碰到哪些行;感染觀測是套上壞法後看程式狀態有沒有被改變。全部在殺傷力驗證建的隔離工作樹裡跑。
- **兩道環境變數**:Gradle 的啟動腳本(`gradlew` 與安裝版 `gradle`)把 `JAVA_OPTS` 與 `GRADLE_OPTS` 依序接在用戶端 JVM 的參數裡,兩個都能帶 `-D` 系統屬性;同名屬性後面的為準,所以 `GRADLE_OPTS` 的值壓過 `JAVA_OPTS`。
- **硬開監看**:測試指令字面帶 `--watch-fs` 旗標,或帶值不是 false 的 `org.gradle.vfs.watch` 屬性(Gradle 不分大小寫,`TRUE` 也算開)。命令列優先於環境變數,工具從環境關不掉。

## 問題與最小解

- 2026-12-11 多模組實驗([[Projects/Android流程與搶票功能_調研]]):純 Kotlin 模組一個邊界比較少了等號的壞法被判存活(原始現場已刪,確切寫法以 Issue 為準)。當時包在 gradlew 外的紀錄顯示,抓得到它的那支測試在「檔案確實是壞法」時 0.7 秒就成功、沒重編;同一行在測試指令外包 `--no-watch-fs` 重跑,有重編、測試紅、判殺掉(開、關各一次)。
- 2026-12-13 重現:最小純 Kotlin 專案開監看約 80 次漏 2 次(都在最早幾輪),關監看 6 次全對;用工具本身在實驗專案複製品上跑 10 次全對。試過並推翻的假設:暫存區路徑是符號連結、建置剛結束就改檔、背景程序閒置後才跑、背景程序剛啟動、同一支檔來回切換十多次。兩天的觀察都在同一台 macOS 機器上。當時根因未明、Issue 留 open;2026-12-22 重現後已結案。關監看 6 次全對證不出關監看有效(漏抓率約 2.5% 時 6 次全對本來就有約 86% 的機率),S5 只是實作後的冒煙確認(80 次全對在修法無效時仍有約 13% 機率),證不了有效;有效性要靠 RETIRE-IF 那種開關對照。
- 最小解在工具這一層:專案設定(`gradle.properties`)管不到所有消費專案,而且使用者常為了開發速度開著監看;工具自己改壞程式再跑的那幾次關掉就好。合約測試閘、程式檢查、冒煙探針跑的是沒改壞的程式,不動它們。例外是修正關卡借合約測試閘在新建的隔離樹裡把檔換回修正前再跑(「紅樹」);那棵樹剛建、沒先建置過,沿用舊編譯的機會小,而且就算中了,症狀是紅樹被判綠、誤擋,不是漏放行,所以也不關([[Projects/殺傷力驗證編譯快取誤判_計劃]] 的「不改合約測試閘與其他呼叫 `_kill_run` 的地方」對合約測試閘、程式檢查、冒煙探針照舊成立)。
- 原本另有第二層「Gradle 說被改模組的編譯已是最新就不採信」,設計審第一輪拿掉:同一個壞法跑第二支測試、或合併快篩交回逐支重跑時,編譯已是最新是合法的(壞法上一次已編好),照那條會把大量真結果降成跑不出結果;只看任務名也分不出多變體、KMP、Android 的 Java 任務。

PRIOR-ART:Gradle 官方文件把 `org.gradle.vfs.watch=false` 與 `--no-watch-fs` 列為關掉檔案監看的方法,關掉之後每次建置結束丟掉檔案狀態、下一次重新掃(https://docs.gradle.org/current/userguide/file_system_watching.html);官方說 `JAVA_OPTS` 與 `GRADLE_OPTS` 給 Gradle 用戶端讀、`-D` 帶系統屬性,並在背景程序文件用同一種寫法設別的屬性(https://docs.gradle.org/current/userguide/build_environment.html 、https://docs.gradle.org/current/userguide/gradle_daemon.html);官方沒有一頁明寫「環境變數帶 `org.gradle.vfs.watch` 有效」,這一點靠〈依據來源〉的本機實測。PIT、Stryker 這類突變工具在記憶體裡換掉位元組碼或每個突變重新編譯,不靠建置工具的增量判斷,所以沒有這個問題;本工具是在工作樹裡改原始碼再叫專案自己的測試指令,只能在呼叫那一端補。借用:`_kill_run` 的 `run_env`(已經在那裡剔協調變數、蓋 `extra_env`)、`cmd_guard_kill` 對整個平台組記錯誤的 `_kill_err_all`、C# 開跑前檢查認選項整詞的邊界 `_CHOICE_CS_OPT_L`/`_CHOICE_CS_OPT_R`(不切詞;在字面看得到的寫法上判錯只多擋);自建:`_kill_run` 一個預設開著的參數、一支判工具關不掉的小函式。

RETIRE-IF:Gradle 的版本說明列出修掉檔案監看漏事件(目前只在一台 macOS 機器上觀察過)、而且人工查過各消費專案 `gradle/wrapper/gradle-wrapper.properties` 的版本都已含修正時,這條可以拿掉(工具不記 Gradle 版本,只能人工查);guard kill 改成每個壞法一份全新工作樹或在記憶體裡換掉程式時,這條可以拿掉;有消費專案反映關監看拖慢太多時,在那個專案用不經工具的手動腳本(套壞法、跑測試、還原,同 2026-12-13 最小專案的做法),開、關監看各跑同一批至少 200 個會被殺的壞法,以關監看那批當正確答案,兩批判定逐筆相同(漏抓率 2.5% 時 200 筆全同的機率不到 1%)才把這條整個拿掉(工具沒有逐專案的開關;只想對單一專案關,要另開計劃加開關)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 用環境變數帶 `-Dorg.gradle.vfs.watch=false` 關監看 | Gradle 官方說明關監看的屬性;本機 Gradle 8.13 實跑印「Watching the file system is configured to be disabled」、沿用同一個背景程序 | https://docs.gradle.org/current/userguide/file_system_watching.html ;實測 2026-12-13:在 Android 實驗專案以 `GRADLE_OPTS` 帶與不帶該屬性各跑 `./gradlew -i help` 比對監看狀態 |
| 專案或使用者家目錄設定寫 `true` 時環境變數仍壓得過 | 實測:專案 `gradle.properties` 寫 `org.gradle.vfs.watch=true`、或 Gradle 使用者家目錄的 `gradle.properties` 寫 `true`,帶環境變數時兩者都印 disabled;官方優先順序把 `-D` 系統屬性排在 Gradle 屬性檔之前 | 實測 2026-12-13 同上,三種設定位置各跑一次;https://docs.gradle.org/current/userguide/build_environment.html |
| 同時放進 `JAVA_OPTS` 與 `GRADLE_OPTS` | 測試指令自己寫 `GRADLE_OPTS=-Xmx2g ./gradlew …` 會在 shell 裡整個換掉 `GRADLE_OPTS`;啟動腳本兩個都讀,`JAVA_OPTS` 那道還在 | 實測 2026-12-13:`JAVA_OPTS` 帶關監看、`GRADLE_OPTS=-Xmx1g` 跑 `./gradlew -i help` 印 disabled;`JAVA_OPTS` 空、`GRADLE_OPTS=-Xmx1g` 印 enabled;實驗專案 `gradlew` 的 `eval set --` 那行依序接 `$JAVA_OPTS $GRADLE_OPTS` |
| 指令硬開監看或兩道都改寫時記錯誤 | 實測:指令帶 `--watch-fs`、或帶 `-Dorg.gradle.vfs.watch=TRUE`(大寫),環境變數都壓不過,監看照開;偷偷放行等於回到會誤判的狀態 | 實測 2026-12-13:`JAVA_OPTS` 帶關監看,指令另帶 `--watch-fs` 或 `-Dorg.gradle.vfs.watch=TRUE` 跑 `./gradlew -i help`,兩次都印 enabled |
| 參數預設開、四處沒改壞程式的呼叫明講關 | 誤判只發生在「改了檔再跑」;第一輪鏡像核對發現逐處打開會漏(漏了合批編譯、感染觀測),預設開讓新呼叫端忘了也是安全的那邊(多一次掃檔);沿用 `_kill_run` 既有的參數傳法,不另立模組層狀態 | [[Projects/殺傷力驗證編譯快取誤判_計劃]] 的不做;設計審第二輪架構對齊席;`scripts/lumos`(`_kill_run` 的 `extra_env` 參數) |

## 做法

- **`_kill_run` 加參數 `nowatch=True`**(這是它第一個預設就改變行為的參數,docstring 寫明方向跟其他選填參數相反):為真時,在 `run_env` 組好(含 `extra_env` 蓋上去之後)把 `JAVA_OPTS` 與 `GRADLE_OPTS` 各自設成原值後面接一個空白與 `-Dorg.gradle.vfs.watch=false`;原值沒有、或去掉空白後是空字串,就只放這一段(原值以反斜線結尾這類本身就壞的值照接,結果跟原值一樣壞)。`extra_env` 給的同名變數(值是字串;是 None 時當成原值沒有)照字典覆蓋規則取代環境原值,再照同樣規則接上。JVM 同名系統屬性後者為準,所以使用者在環境變數寫的 `true` 會被蓋掉。為假時環境與改動前相同。這兩個變數也會傳給不是 Gradle 的指令:Python、npm、dotnet 不讀;sbt 這類也讀 `JAVA_OPTS` 的工具多收到一個它不認得的系統屬性,不影響行為。
- **傳 `nowatch=False` 的四處**(跑的是沒改壞的程式):專案層程式檢查(`_lint_project_run_one`)、冒煙探針(`_bound_tests_filter_probe`)、合約測試閘(`_run_bound_tests` 裡跑每支測試的兩條路:一般指令直接叫 `_kill_run`,C# 經 `_cs_trx_run`)。`_cs_trx_run` 加同名參數 `nowatch=True`,照它轉 `started` 的既有寫法:只有為假時才放進轉給 `_kill_run` 的關鍵字參數,為真時不傳(讓 `_kill_run` 用預設);合約測試閘那次呼叫傳 False,選擇點的 C# 跑法吃預設。所有吃預設的呼叫端一律不寫這個參數,只有傳 False 的四處明寫——既有測試換掉 `_kill_run` 的替身多半不收這個參數,預設時不傳才不會讓替身收到沒宣告的關鍵字。其餘全部吃預設,目前是殺傷力驗證與選擇點的九處:逐支流程的基準與壞法那次(`cmd_guard_kill` 兩處)、覆蓋分析(`_KillPrep._analyze`)、合批編譯(`_KillCompileCore.compile`,經 `self.runner`)、感染觀測(`_InfectPrep._call`,經 `self.runner`)、覆蓋紅之後不掛再跑一次(`_KillCovBase.red_rerun`)、量單支基準(`_kill_merge_base_run`、`_kill_measure_singles`)、合併那次(`_kill_merge_screen`);選擇點的 C# 結果檔跑法(`_cs_trx_run`)也吃預設,dotnet 不讀。專案層程式檢查另一條自己開程序的路(`_lint_spawn`)不經過 `_kill_run`,不受影響。
- **工具關不掉就不跑**:新增 `_kill_nowatch_problem(run_cmd)` → 理由字串或 None(同 `*_problem` 鄰居的慣例);`run_cmd` 是空的回 None(既有的「沒設 run_cmd 就回 2」會先擋下);不是字串(例如清單)也回 None,照今天的行為往下跑,不新增例外。在 `run_cmd` 原始字串上找(不切詞、不解析 shell,跟 C# 開跑前檢查同一套整詞邊界 `_CHOICE_CS_OPT_L`/`_CHOICE_CS_OPT_R`,不分大小寫,引號裡、註解裡、echo 字串裡出現也算):①整詞 `--watch-fs`;②`org.gradle.vfs.watch` 後面接 `=` 或 `:`,值不是 `false`(值的切法:跳過緊接的一個單引號或雙引號,取接著一串英數、底線、連字號;取到 `false` 而且後面緊接的字元不是英數、底線、連字號才算 false,所以 `"false"` 放行、`falsex` 與空值擋;不分大小寫;這個屬性名只套後界、不套前界,因為最常見的寫法 `-Dorg.gradle.vfs.watch=…` 裡屬性名前面緊接字母 D,套前界會永遠比對不到;屬性名夠特殊,不套前界只會多擋);③整詞 `JAVA_OPTS` 與整詞 `GRADLE_OPTS` 都出現(兩道都可能被改寫)。任一命中就回「測試指令<哪一種>,工具關不掉 Gradle 檔案監看,壞法可能沿用舊編譯;拿掉它再跑」。`cmd_guard_kill` 在既有「沒設 run_cmd 就回 2」那段之後、建工作樹之前判,有理由就照平台不在設定裡那條路 `_kill_err_all` 把這組配方全記錯誤、換下一個平台。不學選擇點 C# 開跑前檢查那種「印出原因、整趟不跑、不記帳」:那一道只在選擇點入口,這裡要連一般的 `guard kill` 指令也擋,而 guard kill 的結果靠每條配方一列、error 照既有回傳碼優先順序回 2,不新增回傳碼也不用新的合約行。在字面看得到的寫法上,判錯的方向只會是多擋:`--watch-fs` 後面又接 `--no-watch-fs`(Gradle 以後者為準)、或 echo 字串裡寫到 `--watch-fs`,也會擋。選擇點吃到錯誤列,照既有判法記成跑不出結果;原因的統計鍵是 `error`,這句在摘錄裡。
- **同步舊句**:[[Systems/guard-kill]] 那條「一般的破壞測試指令與 Kotlin 平台除了兩處共用改動之外不變」改成也列出關監看,並在它的「不選:依平台名一律套用」旁寫明關監看為什麼不同(它不分平台,靠的是只有 Gradle 讀的屬性,其他工具不讀);掛的測試 `t_cs_choice_run_env` 的說明文字同步改;[[Projects/殺傷力驗證編譯快取誤判_計劃]] 的「不改合約測試閘與其他呼叫 `_kill_run` 的地方」旁補一句:殺傷力驗證自己的呼叫從本計劃起關監看,合約測試閘、程式檢查、冒煙探針照舊不動;[[Systems/規格閘]] 寫 `_kill_run` 環境一律用 `_choice_shard_scrub_env` 的那條旁邊補一句指向 guard-kill 的關監看,只放指向不複寫;[[Systems/bound-tests-gate]] 寫逐支真跑用 `_kill_run`「同 kill」的那句改成「同 kill,但傳 `nowatch=False`」,寫 C# 跑法「兩邊的差異全部是參數」那句補上 nowatch,另加一條 WHY:合約測試閘為什麼不關監看(跑沒改壞的程式;修正關卡的紅樹見本計劃〈問題與最小解〉);[[Issues/選擇點在Gradle檔案監看開著時把該殺的壞法判成存活]] 的〈現在怎麼繞〉改成「工具已自己關監看」,〈什麼條件算修好〉逐條註明:第二條由本計劃與 S1–S4 滿足,第一條(根因)與第三條(Android library、app 兩個模組:多模組實驗現場已刪,實驗專案現在只有 app 一個模組,另外兩個模組的選擇點又受「一個平台只有一條測試指令」所限)都還沒做,所以 Issue 保持 open。實作時寫。

## 不做

- 不追根因(使用者 2026-12-13 裁「先修再說」);Issue 當時保持 open、寫明這次封住的方式,2026-12-22 查到根因後結案。
- 不讀 Gradle 輸出判「編譯已是最新」(設計審第一輪拿掉,理由見〈問題與最小解〉)。
- 不改測試指令字串(不在 `run_cmd` 裡插 `--no-watch-fs`):拆指令要處理包裝腳本、多段指令、引號,環境變數一處就蓋到。
- 不改合約測試閘、專案層程式檢查、冒煙探針、修正關卡跑測試的環境。
- 不處理 Maven、Bazel 等其他建置工具。

## 驗收條款

- [S1] 當 nowatch 為真而環境裡原本沒有 JAVA_OPTS 與 GRADLE_OPTS(或只有空白)時,子程序看到的兩個變數 應 都恰好是 -Dorg.gradle.vfs.watch=false;nowatch 為假時,子程序看到的兩個變數 應 跟環境原值相同 [test:t_kill_run_disables_gradle_watch]
- [S2] 當 nowatch 為真、環境裡原本的 GRADLE_OPTS 是 -Xmx1g 時,子程序看到的值 應 是原值後面接一個空白與 -Dorg.gradle.vfs.watch=false;呼叫端額外給的 GRADLE_OPTS 應 取代環境原值後照同樣規則接上 [test:t_kill_run_disables_gradle_watch]
- [S3] 當殺傷力驗證跑一條配方時,基準那次與壞法那次的子程序 應 都看到關監看的兩個變數;換掉 `_kill_run` 的替身不收 nowatch 參數時,選擇點的 C# 跑法 應 照常跑完不丟例外;選擇點打開合併快篩、合批編譯與覆蓋時,每一次測試指令的子程序也 應 都看到;合約測試閘跑綁定測試(一般與 C# 兩條路)、專案層程式檢查跑檢查指令、冒煙探針跑指令時 不應 看到。這條測試打真的 `_kill_run`、不換成假函式 [test:t_kill_nowatch_only_kill_sites]
- [S4] 當平台的測試指令含整詞 --watch-fs、含值不是 false 的 org.gradle.vfs.watch 屬性(含大寫 TRUE、空值、falsex;值前後的引號不算進值)、或同時寫到 JAVA_OPTS 與 GRADLE_OPTS 時,殺傷力驗證 應 不跑那組配方、每條記 error,detail 含「工具關不掉」;只含 --no-watch-fs、org.gradle.vfs.watch=false、或只寫到其中一個環境變數時 應 照常跑 [test:t_kill_nowatch_problem_is_error]
- [S5] 實作後的冒煙確認:專案設定開著監看,用工具本身跑同一個會被殺的壞法,最小純 Kotlin 專案至少 80 次、實驗專案複製品重建純 Kotlin 模組(同 2026-12-13 做法)的同類壞法至少 10 次,全部 應 判殺掉 [manual:實作後用 guard kill 單條配方照這兩組次數實跑(不走選擇點整道,避開量基準逾時),次數與結果記進本計劃實作紀錄;這只是冒煙,不當有效性證明]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 環境沒有 `JAVA_OPTS`、`GRADLE_OPTS`,nowatch 為真 | 兩個都是 `-Dorg.gradle.vfs.watch=false` | Gradle 官方檔案監看文件的屬性名 |
| S1 | 環境 `GRADLE_OPTS` 是三個空白,nowatch 為真 | `GRADLE_OPTS` 是 `-Dorg.gradle.vfs.watch=false`,前面沒有空白 | 原值去掉空白後是空字串就只放這一段 |
| S1 | 環境 `GRADLE_OPTS` 是 `-Xmx1g`,nowatch 為假 | 子程序的 `GRADLE_OPTS` 是 `-Xmx1g` | 合約測試閘等四處不受影響 |
| S2 | 環境 `GRADLE_OPTS` 是 `-Xmx1g`,nowatch 為真 | `-Xmx1g -Dorg.gradle.vfs.watch=false` | 原值保留、JVM 同名屬性後者為準 |
| S2 | 環境 `GRADLE_OPTS` 是 `-Xmx1g`,呼叫端額外給 `-Xmx2g`,nowatch 為真 | `-Xmx2g -Dorg.gradle.vfs.watch=false` | 額外變數以呼叫端為準 |
| S3 | 一條配方,測試指令把兩個變數寫進檔 | 基準與壞法兩次寫下的值都含 `vfs.watch=false` | 實測 2026-12-11 誤判發生在壞法那次 |
| S3 | 選擇點跑一個有兩支綁定測試的壞法,合併快篩、合批編譯、覆蓋都開,測試指令每次把 `GRADLE_OPTS` 寫一行進檔 | 檔裡每一行都含 `vfs.watch=false` | 本計劃〈做法〉:預設開,九處全部吃到 |
| S3 | 選擇點的 C# 跑法,`_kill_run` 換成簽名只有 `(cmd, cwd, timeout, keep_re=None, extra_env=None)` 的替身 | 照常跑完、不丟例外 | 既有測試替身不收新參數;吃預設時不傳 |
| S3 | 合約測試閘跑一支綁定測試,測試指令把 `GRADLE_OPTS` 寫進檔 | 寫下的值不含 `vfs.watch` | 本計劃〈不做〉 |
| S3 | 合約測試閘經 C# 跑法跑一支綁定測試,測試指令把 `GRADLE_OPTS` 寫進檔 | 寫下的值不含 `vfs.watch` | 本計劃〈不做〉;C# 跑法是合約測試閘的第二條路 |
| S3 | 專案層程式檢查跑一條檢查指令、冒煙探針跑一條指令,各把 `GRADLE_OPTS` 寫進檔 | 兩份寫下的值都不含 `vfs.watch` | 本計劃〈不做〉 |
| S4 | 測試指令 `./gradlew --watch-fs test --tests {method}` | 每條配方 error,detail 含「工具關不掉」,測試沒跑 | 實測 2026-12-13:命令列旗標壓過環境變數 |
| S4 | 測試指令 `./gradlew -Dorg.gradle.vfs.watch=TRUE test` | 每條配方 error,detail 含「工具關不掉」 | 實測 2026-12-13:大寫 TRUE 也打開監看 |
| S4 | 測試指令 `JAVA_OPTS=-Xmx1g GRADLE_OPTS=-Xmx1g ./gradlew test` | 每條配方 error,detail 含「工具關不掉」 | 兩道都被 shell 改寫,工具加的屬性全沒了 |
| S4 | 測試指令 `sh -c "./gradlew --watch-fs test"` | 每條配方 error,detail 含「工具關不掉」 | 原始字串上找,引號裡也算 |
| S4 | 測試指令 `GRADLE_OPTS=-Xmx2g ./gradlew --no-watch-fs test --tests {method}` | 照常跑 | 實測 2026-12-13:只改寫一道時 `JAVA_OPTS` 那道還在 |
| S4 | 測試指令 `./gradlew -Dorg.gradle.vfs.watch=false test` | 照常跑 | 寫明關監看不是硬開 |
| S4 | 測試指令 `sh -c "./gradlew -Dorg.gradle.vfs.watch='false' test"` | 照常跑 | 值前後的引號不算進值 |
| S4 | 測試指令 `JAVA_OPTS=-Xmx1g ./gradlew test` | 照常跑 | 只改寫一道時 `GRADLE_OPTS` 那道還在 |
| S4 | 測試指令 `./gradlew -Dorg.gradle.vfs.watch= test` | 每條配方 error,detail 含「工具關不掉」 | 空值不是 false 就擋 |
| S4 | 測試指令 `./gradlew -Dorg.gradle.vfs.watch=falsex test` | 每條配方 error,detail 含「工具關不掉」 | 值不是 false 就擋 |
| S5 | 最小純 Kotlin 專案,專案設定開監看,同一個壞法 80 次 | 80 次都判殺掉 | 實測 2026-12-13 開監看 80 次漏 2 次 |
| S5 | 實驗專案複製品重建純 Kotlin 模組,邊界比較少了等號的壞法,10 次 | 10 次都判殺掉 | 實測 2026-12-11 開監看兩次都判存活 |

## 回退

- revert 實作提交:工具跑 Gradle 回到沿用專案的監看設定、工具關不掉的指令不再記錯誤;舊的偶發誤判會回來,筆記與帳不受影響。
- revert 之後本計劃條款綁的 `[test:]` 會懸空,status 改 superseded 或在〈實作紀錄〉記一句「已撤回」。

## 實務隱患

- 關監看讓每次建置多一次掃檔;大型專案一次多幾秒,選擇點一行跑多支測試時會累加。
- 判工具關不掉只看指令原始字串:寫在包裝腳本檔裡、經由變數展開組出來、或用引號拆開的寫法(例如 `--wat""ch-fs`),工具看不到;包裝腳本裡 `export` 改寫兩道環境變數、或 `env -i` 一次清掉所有環境變數(字面不出現兩個變數名),也看不到。沒被改寫時兩道環境變數實測壓得過專案與使用者家目錄的設定檔,壓不過的只有命令列。
- 判錯的方向是多擋:已經在測試指令寫 `--watch-fs` 的消費專案,升級後選擇點那組全記跑不出結果、推送前會擋,要照訊息拿掉旗標;同時寫 `JAVA_OPTS` 與 `GRADLE_OPTS` 的也一樣。
- 選擇點跑的時候使用者若同時在用同一個 Gradle 背景程序做互動式建置,背景程序看到監看被關,使用者那邊下一次建置多掃一次檔,只是變慢、不會錯。
- 環境變數帶這個屬性有效這件事只在 Gradle 8.13 實測過,官方文件沒明寫;檔案監看從 Gradle 6.5 起才有(7.0 起預設開),更舊的版本不讀這個屬性、沒有影響;6.5 到 8.12 與 9.x 沒測過,由下面的 REVISIT 補。
REVISIT:[when-status:Issues/多模組專案只能設一條測試指令=done][by:2027-03-13] 在實驗專案重建三模組,Android library 與 app 模組各跑一次 guard kill 冒煙,補 Issue〈什麼條件算修好〉第三條 [closed:2026-12-22 兩個模組都跑過,沒有同樣的誤判]
REVISIT:2027-03-13 在當時最新的 Gradle 主版本重跑〈依據來源〉那幾項實測(環境變數壓過設定檔、`JAVA_OPTS` 那道、命令列壓過環境變數);並看選擇點與殺傷力在消費專案的耗時與有沒有人反映慢,照 RETIRE-IF 判要不要做開關監看對照

## 實作紀錄

- 2026-12-13 實作照〈做法〉:`_kill_run` 加 `nowatch` 參數(預設真)、四處明寫 False、`_cs_trx_run` 只在 False 時轉傳、`cmd_guard_kill` 開跑前用 `_kill_nowatch_problem` 檢查測試指令;條款一到四的三支綁定測試先紅後綠。
- 變異檢查:新判斷與四處 False 逐道改壞 18 處(預設值、兩個環境變數、去空白、C# 轉傳兩向、四處 False、三條規則的拿掉與放寬、非字串判斷、guard kill 不擋),每一處新測試都紅。
- S5 冒煙(Gradle 8.13,同一台 macOS,專案設定開著監看,壞法都是邊界比較的「大於等於」改成「大於」,用 guard kill 單條配方):最小純 Kotlin 專案 80 次全判 killed;實驗專案複製品重建純 Kotlin 模組(同 2026-12-13 做法)10 次全判 killed。只是冒煙,不證明有效(理由見〈問題與最小解〉)。
- 冒煙探針那一行加 `nowatch=False` 時,原本就沒用到的回傳值變數被新增告警閘算成這次新增,順手改成底線開頭的名字。

## 審計修正紀錄

- r1(2026-12-13,4 席):24 條/blocking 4/第二層「編譯已是最新」會把合法的重跑降級,整層拿掉;第一層從共用函式改成只在殺傷力驗證那一趟期間生效(鏡像核對發現逐處加參數漏兩處,改成一個開關);測試指令硬開監看改記錯誤。
- r2(2026-12-13,4 席):20 條/blocking 7/三席獨立指出測試指令自己寫 `GRADLE_OPTS=` 會整個換掉工具加的屬性,改成同時放進 `JAVA_OPTS`(實測有效)並把兩道都改寫判成關不掉;模組層計數改成 `_kill_run` 預設開的參數、四處明講關;字面判斷沿用 C# 開跑前檢查的整詞邊界(屬性名只套後界)、不分大小寫;合約測試閘的 C# 跑法也明講不關;補 S5 實跑驗收。
- r3(2026-12-13,4 席):19 條/blocking 3/新參數照字面全傳會讓既有測試替身丟例外,改成照 `started` 的寫法只在為假時傳;S5 的兩個 Android 模組現場已刪做不到,縮成兩組冒煙並明寫不是有效性證明;合約測試閘那篇補進落點;值的切法與工具看不到的寫法寫清楚。
- 卷證:`governance/review-reports/殺傷力驗證Gradle沿用舊編譯/`
- 代碼審 r1(2026-12-13,2 席):5 條/blocking 0/規則二認得 `sh -c "…"` 裡跳脫的引號;「只有四處不關監看」的測試改用語法樹找,換行寫法與包一層的寫法都抓得到;新測試結束刪自己的暫存;架構對齊兩條(參數預設方向相反、回單一理由字串)附理由放行。
- 代碼審 r2(2026-12-13,2 席,修訂輪):2 條/blocking 0/審查席查證三處修補修前修後都對,沒有新發現;架構對齊兩條(測試輔助函式前綴、回單一理由字串)附理由放行,處置閘過。
- 代碼審卷證:`governance/review-reports/code-殺傷力驗證Gradle沿用舊編譯/`
