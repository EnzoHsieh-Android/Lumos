severity: blocker

## F1 JVM 模組的正式組態叫 runtimeClasspath,照這條判法永遠不算正式
severity: blocker
blocking: 是 — 一般 JVM 與 Spring Boot 專案的漏洞完全擋不到,雲端還會一直紅
引句:「組態名結尾是 RuntimeClasspath、而且名字不是測試用的」

- **問題**:Java/Kotlin JVM 外掛的正式執行組態是全小寫開頭的 `runtimeClasspath`。它不是以大寫 R 的 `RuntimeClasspath` 結尾。
- **失敗情境**:Spring Boot 服務照第 3 節接上鎖定,鎖定檔寫 `org.apache.logging.log4j:log4j-core:2.14.1=compileClasspath,runtimeClasspath`。
  - 閘把它當成只在編譯或測試用,離開碼 0,不擋(違反 S1)。
  - S6 又找不到任何記著正式執行路徑的鎖定檔。本機印「沒查到」,雲端永遠紅,照印出的三步重做也不會好。
- **佐證**:
  - 實跑 `"runtimeClasspath".endswith("RuntimeClasspath")`,結果是 `False`。
  - Gradle 官方文件 https://docs.gradle.org/current/userguide/dependency_locking.html 的鎖定檔範例就是 `...=compileClasspath, runtimeClasspath`。
  - 第 3 節明寫要鎖「一般 JVM 程式、Spring Boot」。
  - 預期值表與 S13 只用了 Android 的組態名,測不出來。
- **建議**:改成「等於 `runtimeClasspath`,或以 `RuntimeClasspath` 結尾」。預期值表補一列 JVM 模組,S13 也加一個 JVM 樣本。

## F2 名字含 Test 的產品風味,出貨版的漏洞不擋
severity: major
blocking: 是 — 出貨的套件有洞卻放行,而且沒有任何提示說它被排除
引句:「不以 test 開頭、也不含 Test」

- **失敗情境**:App 有風味 `abTest` 或 `internalTest`,正式組態是 `abTestReleaseRuntimeClasspath`。只在這個風味帶進的有洞套件,被算進「只在編譯或測試用」,離開碼 0。若整個 App 的風味名都含 Test,S6 還會判成沒有正式執行路徑。
- **佐證**:file: `scripts/lumos:112148` 這段註解已經寫明「產品風味叫 abTest 時它的正式碼會被認成測試」,所以這種名字判法只准用在提問類的檢查。擋人的閘正好相反。
- **建議**:只排除已知的測試元件後綴:`UnitTestRuntimeClasspath`、`AndroidTestRuntimeClasspath`、`TestFixturesRuntimeClasspath`,以及開頭是 `test`、`androidTest` 的組態,再加 KMP 的 `*TestRuntimeClasspath`。分不清時算正式。

## F3 既有專案自己開的「測試檔全部規則」,再跑一次初始化就被縮成一條
severity: major
blocking: 是 — 一道已經在擋的閘被悄悄放鬆
引句:「新 Kotlin 專案初始化寫好這兩格。清單只放這一條」

- **失敗情境**:專案的 `.lumos/config.json` 早就手寫了 `"lint_new": {"include_test_paths": ["kt"]}`,讓 TEST 類規則在 `src/test` 會擋。之後照 S7 帶 `--new --stack kotlin` 跑初始化(已經有程式也會寫)。
  - 合併設定時 `test_path_rules` 是缺的鍵,會被補進去。
  - 從此 `src/test` 只算無障礙那一條,原本的 TEST 規則全部不響。
  - 畫面只印「補上缺的,原本的值沒動」。
- **佐證**:file: `scripts/new_project.py` 的 `_merged` 與 `_put_json` 會遞迴補缺鍵。`_write_config` 寫的就是這支設定檔。這跟預期值表 S11「已經自己打開的專案會少擋」的理由直接衝突。
- **建議**:設定裡已經有 `include_test_paths` 時,不補 `test_path_rules`,只印一句。S7 或 S11 補這個情形的測試。

## F4 只認名稱以 test 開頭,漏掉 KMP 的電腦測試,又誤擋 testFixtures
severity: major
blocking: 是 — 原話要擋的「電腦上跑」有一整類漏掉,另一類不是電腦測試卻被擋
引句:「原始碼集名稱以 test 開頭的」

- **漏掉**:KMP 的電腦測試原始碼集叫 `src/androidUnitTest`(新的 KMP Android 函式庫外掛叫 `androidHostTest`)。裡面用 Robolectric 呼叫 `enableAccessibilityChecks`,測試照綠、什麼都沒查,規則也不報。第 4 節自己列的盲點只有「包在自己寫的函式裡」和「共用原始碼集」,沒有這一種。
- **誤擋**:`src/testFixtures` 名稱以 test 開頭,但它是裝置測試也能用的共用碼。在那裡放給 `androidTest` 用的無障礙輔助函式會被擋,訊息還叫人搬走。
- **佐證**:file: `configs/ast-grep/kotlin-android/rules-review/testing.yml:5` 的 `**/src/test*/**` 會中 `testFixtures`,而漏掉 `androidUnitTest`。該檔把 `src/*Test/**` 另外列出,不分電腦或裝置,不能直接照抄。
- **建議**:明列 `test*`(排除 `testFixtures`)、`*UnitTest`、`*HostTest`、`jvmTest`、`desktopTest`。S9 各補一個樣本。

## F5 對帳只比數量:BOM 會靜默放過,重複行會永遠「沒查到」
severity: minor
blocking: 否 — 要手改或解衝突才會出現,Gradle 自己寫的檔有註解檔頭
引句:「而且工具列出的套件跟自己讀到的一樣多」

- **BOM**:檔首 BOM 直接接資料行時,工具把套件名讀成 `\ufefforg.apache.logging.log4j:log4j-core`。實跑離開碼 0、0 筆漏洞,數量是 1 對 1,會算「查過、通過」。同一行在 BOM 加註解檔頭之後則正常回 8 筆。
- **重複行**:同一行寫兩次,stderr 印 `found 2 packages`,但 `--all-packages` 的 JSON 只列 1 個。閘若按行數,會一直對不上。同套件兩個版本則正常列 2 個。
- **建議**:比「(群組:名稱, 版本) 的集合」,不比數量。名稱含非法字元就算沒查到。S4 補 BOM、重複行、CRLF 三個樣本(CRLF 實跑正常)。

## F6 資料夾名含冒號時,那份鎖定檔永遠查不了
severity: minor
blocking: 否 — 名字少見,而且會講出「沒查到」,不是靜默放過
引句:「被推那一版裡每一份名叫 `gradle.lockfile` 的檔」

- **實跑**:`-L .../c/a:b/gradle.lockfile` 離開碼 127,訊息是 `failed to resolve path: stat .../b/gradle.lockfile`。冒號前面被當成解析器名稱。空白、中文、方括號、開頭是 `-` 的資料夾都正常。
- **建議**:一律寫成 `-L gradle.lockfile:<路徑>`,或把檔案複製到中性路徑再查。

## F7 Lint 步驟用光工作時限,整次照樣紅
severity: minor
blocking: 否 — 要大專案或多個建置才會撞到,補一行就解
引句:「命中寫成雲端的提示,那一步永遠不讓整次變紅」

- **失敗情境**:整個工作只有 30 分鐘(file: `configs/new-project/ci/head.yml:13`)。三支 `gradlew`、每支照第 5 節的上限 645 秒,光 Lint 就約 32 分鐘,工作被取消。排在它後面的步驟也不會跑。
- **建議**:這一步放最後,設步驟層級的 `timeout-minutes` 加 `continue-on-error`,逾時印「沒檢查到」。S10 補逾時情形。

## F8 同一公告中很多套件、很多份鎖定檔時,清單被截掉
severity: minor
blocking: 否 — 照樣擋、放行指令照印,只是看不全
引句:「列出套件、版本、哪一份鎖定檔、公告編號與放行指令」

- **失敗情境**:一個公告命中多個套件版本,又出現在很多個模組的鎖定檔。現有寫法把它們接成一行,再 `_out_clean(text, 1200)` 截斷(file: `scripts/lumos:76788`)。後面的套件、路徑與排在最後的公告網址會不見,違反 S1 的「列出」。
- **建議**:網址放前面,套件與檔案分行列,超過上限時寫「另有 N 個」。

## F9 只還原程式,留下的設定會讓舊版對測試檔全部規則都算
severity: minor
blocking: 否 — 只在回退或用舊版工具時發生
引句:「還原程式提交即可。已經寫進專案的鎖定設定與鎖定檔留著照常能用」

- **失敗情境**:新專案的設定裡留著 `include_test_paths: ["kt"]` 和 `test_path_rules`。舊版只認得前者,於是新增的長行等全部會擋,正是第 4 節量到的 995 筆那種。
- **建議**:〈回退〉補一句「同時刪掉 `lint_new` 這兩格」。

## F10 debug 版的組態也算正式執行路徑
severity: minor
blocking: 否 — 只會多擋,而且初始化腳本鎖哪些組態由實作決定
引句:「只在編譯或測試用的,講一句有幾個、不擋」

- **失敗情境**:既有鎖定檔鎖了全部組態,只用 `debugImplementation` 帶進的套件記在 `debugRuntimeClasspath`。它不隨 App 出去,照判法卻會擋,跟「只擋正式」不符。
- **建議**:寫明 debug、benchmark 算不算,預期值表補一列。

## 逐節結果
- **已讀,無 finding**:白話、需求原話、重述、為什麼、範圍、不做、依據來源。
- **做法**:第 1 節見 F1、F2、F5、F6、F8、F10;第 3 節見 F3;第 4 節見 F3、F4;第 5 節見 F7。
- **第 2 節**:沒有另列。舊式 `gradle/dependency-locks/` 與自訂鎖定檔名會落到「沒查到」,不是靜默放過,但印出的訊息沒提舊格式。
- **工具行為實跑(osv-scanner 2.5.1)**:
  - 空檔或只有註解的檔回 128,跟 spec「0 個套件不叫工具」的做法相容。
  - 版本含 `+`、`-SNAPSHOT` 正常。
  - 單行超過 64KB 回 127(`token too long`),會算沒查到;要約三千個風味才到,不列。

## 風險類逐類
- **效能**:單份約 1.0–1.6 秒(機器負載約 76 時量的)。逐份呼叫時耗時隨份數線性增加,幾十份模組會逼近 120 秒上限;spec 的「約 3 秒」只適用少量鎖定檔。
- **併發**:共用快取寫壞會算沒查到,不會誤放。
- **資源釋放**:沿用既有隔離工作樹,無 finding。
- **回滾**:見 F9。
- **外部呼叫失敗**:本機放行並講、雲端紅,無 finding。
- **安全**:只讀文字,無 finding;BOM 那條見 F5。
- **資料一致性**:無新增 finding。
- **相容**:見 F3;已開閘又含 Gradle 的專案變紅,spec 已寫明。
- **金流、個資、不可逆、使用者介面**:不涉及。

## 相關節點
- **`Systems/gradle模組認法`**:不破壞。這份只借「看設定檔在不在」,要不要鎖定檔由閘另定,不改分類函式。
- **`Systems/套件漏洞閘`**:行為會擴大。它的 responsibility 寫「不負責 .NET 以外的語言」,實作時要改;「離開碼 0 卻沒查成」那條教訓有用對帳承接,缺口見 F5。
- **`Systems/專案檢查總表`**:不破壞。帳分兩邊各記,符合「沒真的看過不算跑過」。
- **`Systems/kotlin規則包`**:路徑錨法要照它的 `**/src/test*/**` 寫法,名單缺口見 F4;「誤報超過一成就降級」不受影響。
- **`Systems/pitfalls-code-loop`**:`_stack_changed_ok` 的其他呼叫端不受影響;新增告警閘的放鬆見 F3。
- **`Systems/linter精選目錄`**:不破壞。detekt 宣告照舊,只多過濾結果。

沒有跑 repo 的測試套件,也沒有改 repo 內任何檔;我的臨時目錄已刪除。

最嚴重等級 blocker;blocking 4 條(F1–F4),不擋 6 條(F5–F10)。
