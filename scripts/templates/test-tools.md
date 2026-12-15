# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
<!-- 「寫不出會紅的測試」時的測試基礎設施工具建議(lumos test-tools、choice-kill 結尾與 situation-rule 殺傷力沒過時讀這支)。
     這支是建議內容的唯一來源:工具只照這裡印,不在程式裡另寫工具名或網址。只是建議,工具不擋、不裝、不改專案。
     為什麼選這些、兩個真實專案實際缺什麼、沒查到的事,在 lumos-toolchain 圖譜的 Projects/寫不出測試時的測試基礎設施工具_調研。
     格式:每塊從一行「=== <種類> …」開始,到下一個 === 行為止;塊裡每行「鍵: 值」(第一個半形冒號加空白切開),空行與這段註解不算。
       === meta                      整份的資料:checked(查證日期 YYYY-MM-DD)、note(調研筆記節點)
       === stack <棧>                label(人讀名)、exts(副檔名,空白分隔)、build(認相依用的建置檔:檔名或「*.副檔名」,空白分隔)
       === situation <棧> <情境>      label(人讀名)、when(這支檔內文出現其中任一段字就算這個情境;用「 | 」分隔,比對分大小寫)
       === tool <棧> <情境> <工具>    name、solves(解哪一種寫不出測試)、cost(導入成本)、pitfall(已知的坑)、avoid(什麼情況不該用)、doc(官方文件網址)
                                     選填:have(建置檔裡出現其中任一段字就算專案已經有;用「 | 」分隔,不分大小寫;註解掉的不算)、
                                           install(要另外裝、但建置檔裡認不到的工具,例如命令列工具:寫一句要裝什麼,印在標示的位置;跟 have 擇一)、
                                           version(查證當天的最新版)。have 與 install 都不寫=不用裝的做法
     同一個情境底下的工具照寫的順序印,第一個是優先建議。棧、情境、工具的代號只用小寫英數與連字號。
     格式寫錯時工具回報的「內文第 N 行」,是從這段說明註解之後的第一行起算。
     改完跑 python3.14 scripts/test_lumos.py -k test_tools(格式、必有鍵、網址、每個工具在調研筆記裡有沒有對應段落都會驗)。 -->
=== meta
checked: 2026-12-14
note: Projects/寫不出測試時的測試基礎設施工具_調研

=== stack kotlin
label: Kotlin/Android
exts: .kt
build: build.gradle.kts build.gradle libs.versions.toml

=== situation kotlin ui
label: 畫面層(Compose 畫面、Activity)的判斷沒有自動測試
when: @Composable | setContent | ComponentActivity | AppCompatActivity | : Fragment(

=== tool kotlin ui robolectric-compose
name: Robolectric 加 Compose UI test(在本機 JVM 跑畫面行為測試)
have: org.robolectric:robolectric | robolectric =
version: Robolectric 4.18.1
solves: 「按了按鈕有沒有出提示、欄位空的時候顯示什麼」這類畫面判斷,不用模擬器就能寫成跑得了單支、會紅的測試
cost: 兩個測試相依(robolectric、androidx.compose.ui:ui-test-junit4)加 debug 的 ui-test-manifest;testOptions 開 isIncludeAndroidResources;JDK 17 以上要照官方入門頁加 jvmArgs
pitfall: compileSdk 37 要 4.17 以上;第一次跑會下載對應 Android 版本的執行檔;Hilt 注入的畫面另要 hilt-android-testing;WebView 不支援
avoid: 像素級外觀、系統畫面(edge-to-edge、子母畫面)、WebView 裡的內容——官方說這幾類仍要裝置測試
doc: https://developer.android.com/training/testing/local-tests/robolectric

=== tool kotlin ui maestro
name: Maestro(在模擬器或實機上跑整條操作流程)
install: 要另外裝 Maestro 命令列工具,建置檔裡認不到
version: CLI 2.14.0
solves: WebView、跨畫面流程、系統畫面這些 JVM 測試碰不到的地方;lumos 已能用 [test:<平台>:<flow>] 綁 flow
cost: 要另外裝 Maestro 命令列工具(要 Java 17 以上);要裝置或模擬器、要先建好並安裝 APK;一支 flow 以分鐘計
pitfall: 選擇點的每個壞法都要重建重裝才驗得到,當成寫回要綁的那支測試太慢;文字選擇器吃語系
avoid: 能在 JVM 測到的判斷(先用上一個);沒有裝置的 CI
doc: https://docs.maestro.dev/get-started/supported-platform/android

=== tool kotlin ui roborazzi
name: Roborazzi(在 JVM 上用 Robolectric 截圖比對)
have: io.github.takahirom.roborazzi
version: 1.82.0
solves: 外觀回歸(字級、主題、版面)要有自動比對,而且想留在本機測試任務裡
cost: 先有 Robolectric;加外掛與相依;基準圖要進版控
pitfall: 預設的測試任務不比對,要用 verifyRoborazzi 任務或帶 -Proborazzi.test.verify=true 才會紅——lumos 的跑測試指令沒帶就永遠綠;畫出來的不等於實機
avoid: 要守的是邏輯判斷時(用行為斷言,紅的時候訊息才看得懂);Paparazzi 只能畫不能點;Google 官方的 Compose 預覽截圖測試外掛官方寫明已不再維護(完整的 IDE 整合要 AGP 9.0 以上、只跑 Gradle 任務要 8.5.0 以上;官方建議改用的 AGP 測試套件要 AGP 9.5 以上)
doc: https://github.com/takahirom/roborazzi

=== situation kotlin viewmodel
label: ViewModel、協程與 Flow 的邏輯沒有測試
when: viewModelScope | : ViewModel( | StateFlow< | suspend fun | Flow<

=== tool kotlin viewmodel coroutines-test
name: kotlinx-coroutines-test(runTest、測試用分派器、替換 Main)
have: kotlinx-coroutines-test
version: 1.11.0
solves: ViewModel 裡用 viewModelScope 啟動的工作、有 delay 的流程,能在單元測試裡等它跑完再斷言
cost: 一個測試相依;一條把 Dispatchers.Main 換成測試分派器的 JUnit 規則;程式裡寫死的 Dispatchers.IO 要改成注入
pitfall: 沒換 Main 會在測試裡直接丟例外;寫死的分派器讓 delay 不會被跳過、結果不穩;一支測試只能有一個排程器
avoid: ViewModel 直接拿 Context 或靜態設定物件時,先看「相依寫死」那個情境把它抽出來
doc: https://developer.android.com/kotlin/coroutines/test

=== tool kotlin viewmodel turbine
name: Turbine(逐筆斷言 Flow 送出的值)
have: app.cash.turbine
version: 1.2.1
solves: StateFlow、SharedFlow 一連串狀態(載入中、成功、錯誤)要逐筆對
cost: 一個測試相依;要先有 kotlinx-coroutines-test
pitfall: StateFlow 會合併相同與太快的值,逐筆對中間狀態可能對不到;沒收完的事件會讓測試失敗
avoid: 只看最後狀態時直接讀 value 就夠(官方文件的做法是假實作加直接收集,不需要它)
doc: https://github.com/cashapp/turbine

=== situation kotlin fake-data
label: 相依寫死(Context、SharedPreferences、靜態設定物件),測試裡換不掉
when: getSharedPreferences | android.content.Context | SharedPreferences | DataStore<

=== tool kotlin fake-data hand-fake
name: 抽介面加手寫假實作
solves: 被測的類別直接拿設定物件或儲存層,測試裡沒辦法給它想要的值
cost: 不用裝東西;要改正式碼:抽一個介面、改成從建構子傳進來
pitfall: 假實作也是程式,行為要跟真的對得上;共用的假實作放在測試碼的共用位置,不要每支測試各寫一份
avoid: 類別是第三方的、改不了建構方式時
doc: https://developer.android.com/training/testing/fundamentals/test-doubles

=== tool kotlin fake-data mockk
name: MockK(替換 object、靜態函式與 final 類別)
have: io.mockk:mockk | mockk = | org.mockito
version: 1.14.13
solves: 一時改不了正式碼(object 單例、頂層函式、第三方 final 類別),先把它換成可控的回應
cost: 一個測試相依
pitfall: mockkObject、mockkStatic 改的是整個程序的狀態,每支測試後要 unmockkAll;驗「呼叫過幾次」的斷言容易綁死實作
avoid: 自己的類別能抽介面時(Android 官方建議優先用假實作)
doc: https://mockk.io/

=== situation kotlin http
label: 對外 HTTP(Retrofit、OkHttp、Ktor client)沒有假端點
when: retrofit2. | okhttp3. | io.ktor.client | HttpClient(

=== tool kotlin http mockwebserver
name: OkHttp MockWebServer(本機起一個假的 HTTP 伺服器)
have: mockwebserver
version: mockwebserver3 5.5.x
solves: Retrofit、OkHttp 的請求組法、錯誤碼與逾時處理要有測試,又不能打真的後端
cost: 一個測試相依;被測的 client 要能把 base URL 換成假伺服器的網址
pitfall: 版本要跟專案的 OkHttp 對齊;OkHttp 5 的新套件名是 mockwebserver3(舊的 okhttp3.mockwebserver 還在發但標為過時)
avoid: 只想測 Retrofit 介面後面的邏輯時,直接手寫那個介面的假實作更省
doc: https://github.com/square/okhttp/tree/master/mockwebserver

=== tool kotlin http ktor-mock
name: Ktor MockEngine
have: ktor-client-mock
version: 跟專案的 Ktor 同版
solves: Ktor client 的呼叫要有測試,不連真的端點
cost: 一個測試相依(ktor-client-mock);建 HttpClient 的地方要能換引擎
pitfall: 程式裡寫死引擎(例:HttpClient(CIO))就換不了,要先把建 client 那一段抽出來
avoid: 專案沒用 Ktor client
doc: https://ktor.io/docs/client-testing.html

=== situation kotlin db
label: 本機資料庫(Room、SQLDelight)沒有記憶體版可測
when: @Dao | RoomDatabase | @Entity | SqlDriver

=== tool kotlin db room-inmemory
name: Room 記憶體資料庫(inMemoryDatabaseBuilder)
solves: DAO 的查詢與資料庫轉換邏輯要有測試,每支測試各用一個乾淨的資料庫
cost: 在裝置上跑不用多裝;要在 JVM 跑得用 Room KMP 加 BundledSQLiteDriver
pitfall: 官方明講不建議用 Robolectric 跑 Room 的本機測試;裝置測試慢,不適合當每個壞法都要跑的那一支
avoid: 只是要假資料來源時(改用手寫的假 Repository)
doc: https://developer.android.com/training/data-storage/room/testing-db

=== tool kotlin db sqldelight-jdbc
name: SQLDelight JDBC 記憶體驅動(JdbcSqliteDriver.IN_MEMORY)
have: app.cash.sqldelight:sqlite-driver | sqlite-driver
version: 2.4.x
solves: SQLDelight 的查詢在純 JVM 單元測試裡跑,不用裝置
cost: 一個測試相依(sqlite-driver);測試裡自己建 schema
pitfall: JVM 上的 SQLite 版本跟裝置上的不一定相同
avoid: 專案沒用 SQLDelight
doc: https://sqldelight.github.io/sqldelight/latest/jvm_sqlite/

=== stack csharp
label: C#/.NET
exts: .cs
build: *.csproj Directory.Packages.props Directory.Build.props

=== situation csharp api
label: Controller、端點、中介層與授權的行為沒有測試
when: ControllerBase | [ApiController] | [HttpGet | [HttpPost | [HttpPut | [HttpDelete | MapGet( | MapPost( | IActionResult | ActionResult<

=== tool csharp api webapplicationfactory
name: WebApplicationFactory(在記憶體裡把整個站起起來打)
have: Microsoft.AspNetCore.Mvc.Testing
solves: 路由、模型繫結、狀態碼、授權屬性、中介層這些單元測試碰不到的行為
cost: 測試專案加 Microsoft.AspNetCore.Mvc.Testing(主版號跟目標框架對齊)並參考 Web 專案;頂層敘述的 Program 在 .NET 9 以前要讓測試專案看得到
pitfall: 會跑真的啟動流程:連線字串、背景服務都是真的,要在 ConfigureTestServices 換掉;程式裡直接 new 連線的地方沒有縫可換;要驗授權得自己掛一個測試用的驗證處理器
avoid: 純計算邏輯(直接寫單元測試);啟動時一定要連上真實外部系統、又換不掉的專案
doc: https://learn.microsoft.com/aspnet/core/test/integration-tests

=== situation csharp db
label: 資料庫存取(Dapper、ADO.NET、EF Core)沒有可重複的測試環境
when: SqlConnection | IDbConnection | DbContext | QueryAsync | ExecuteAsync | QueryFirst | ExecuteScalar

=== tool csharp db testcontainers
name: Testcontainers(測試時起一個用完即丟的真資料庫容器)
have: Testcontainers
version: 4.17.0
solves: 手寫 SQL(Dapper)與交易行為要對真的 SQL Server 驗,又不能動共用的測試資料庫
cost: 測試專案加 Testcontainers.MsSql;本機與 CI 都要有 Docker;要有一份能從零建出 schema 的腳本
pitfall: 官方 SQL Server 映像只有 x86-64,Apple 晶片要靠 Docker 的 Rosetta 模擬;容器啟動以十秒計,要用共用 fixture 不要每支測試各起一個;測試之間的資料要自己清(交易回滾或 Respawn)
avoid: CI 沒有 Docker;只是要驗不碰 SQL 的業務計算
doc: https://dotnet.testcontainers.org/modules/mssql/

=== tool csharp db repository-fake
name: 抽資料存取介面加手寫假實作
solves: 業務規則夾在讀寫資料庫中間,想單獨測規則、不想為每支測試準備資料庫
cost: 不用裝東西;要改正式碼:把查詢收進一個介面,服務改成吃介面
pitfall: 假實作驗不到 SQL 本身對不對;官方文件說這是唯一能全面替換資料層的做法,但建置與維護成本高
avoid: 要驗的就是 SQL 或交易本身(用上一個)
doc: https://learn.microsoft.com/ef/core/testing/choosing-a-testing-strategy

=== tool csharp db efcore-sqlite
name: EF Core 接 SQLite 記憶體模式
have: Microsoft.EntityFrameworkCore.Sqlite
solves: 用 EF Core 的專案想要一個不用外部服務、每支測試各自獨立的資料庫
cost: 測試專案加 Microsoft.EntityFrameworkCore.Sqlite;連線要自己開著,不然資料庫會消失
pitfall: SQLite 跟正式資料庫的行為有差(大小寫比較、原生 SQL、部分型別);官方最後建議優先對真資料庫測;EF Core 的 InMemory 提供者官方明寫「非常不建議」拿來當替身
avoid: 專案用 Dapper 或手寫 T-SQL(方言不同,跑不起來);查詢用到資料庫專屬功能
doc: https://learn.microsoft.com/ef/core/testing/choosing-a-testing-strategy

=== situation csharp http
label: 對外 HTTP 呼叫(HttpClient)沒有假端點
when: HttpClient | IHttpClientFactory

=== tool csharp http handler-fake
name: 自訂 HttpMessageHandler(把 HttpClient 的底層換成假的)
solves: 呼叫外部 API 的組法、錯誤碼與重試處理要有測試,不連真的服務
cost: 不用裝東西(內建);HttpClient 要是注入的;走 IHttpClientFactory 的在測試裡換主要處理器
pitfall: 程式裡自己 new HttpClient 的地方沒有縫可換;比對條件一多,手寫的處理器會越長越亂,那時改用 MockHttp(richardszalay.mockhttp)
avoid: client 換不掉、但網址可以設定時(用下一個)
doc: https://learn.microsoft.com/dotnet/fundamentals/networking/http/httpclient-guidelines

=== tool csharp http wiremock-net
name: WireMock.Net(本機起一個假的 HTTP 伺服器)
have: WireMock.Net
version: 2.36.0
solves: 程式沒有縫可以換 HttpClient,但對方的網址是設定值;或要測逾時、斷線這類真的走網路才有的情況
cost: 一個測試相依;測試時把對方網址的設定指到它
pitfall: 真的開埠,平行測試要用動態埠;比換處理器慢
avoid: HttpClient 本來就是注入的(用上一個就夠)
doc: https://wiremock.org/dotnet/

=== situation csharp time
label: 邏輯直接讀現在時間,測試裡控制不了
when: DateTime.Now | DateTime.UtcNow | DateTime.Today | DateTimeOffset.Now | DateTimeOffset.UtcNow

=== tool csharp time timeprovider
name: TimeProvider 加 FakeTimeProvider
have: Microsoft.Extensions.TimeProvider.Testing
solves: 到期日、跨日、時區換算這類跟「現在幾點」有關的判斷,測試裡把時間定在想要的那一刻
cost: 正式碼把讀現在時間的地方改成注入的 TimeProvider(.NET 8 起內建)、註冊 TimeProvider.System;測試專案加 Microsoft.Extensions.TimeProvider.Testing
pitfall: 一次只改被測那條路上的幾處就好,不用全專案一起改;SQL 裡的 GETDATE() 不受它控制;要測當地時間得另外設時區
avoid: 時間只是拿來記錄、不影響判斷的地方
doc: https://learn.microsoft.com/dotnet/core/extensions/timeprovider-testing

=== situation csharp fake-data
label: 相依換不掉、測試資料難造(設定值、其他服務)
when: IOptions< | IConfiguration | IOptionsMonitor<

=== tool csharp fake-data builtin-options
name: 內建的 Options.Create 與記憶體設定來源
solves: 被測類別吃 IOptions 或 IConfiguration,測試裡要給它指定的設定值
cost: 不用裝東西:Options.Create(物件),或 ConfigurationBuilder 加 AddInMemoryCollection
pitfall: IOptionsMonitor 沒有對應的 Create,要手寫一個小的假實作
avoid: 無
doc: https://learn.microsoft.com/dotnet/core/extensions/options

=== tool csharp fake-data nsubstitute
name: NSubstitute(替換介面相依)
have: NSubstitute | Moq | FakeItEasy
version: 6.2.0
solves: 被測類別吃好幾個介面,只想讓其中一兩個回指定的值
cost: 一個測試相依;建議同時加 NSubstitute.Analyzers.CSharp
pitfall: 只能換介面與 virtual 成員;驗「呼叫過幾次」的斷言容易綁死實作
avoid: 相依只有一兩個方法時手寫假實作更清楚;Moq 4.20.0 曾夾帶蒐集開發者信箱雜湊的元件(4.20.2 拿掉),團隊在意就選這個
doc: https://nsubstitute.github.io/help/getting-started/

=== tool csharp fake-data bogus
name: Bogus(產生像真的假資料)
have: Bogus
version: 35.6.5
solves: 測試要一大批像樣的資料(會員、訂單),手寫很煩
cost: 一個測試相依
pitfall: 預設是隨機的,要固定種子不然紅綠不穩;斷言會用到的關鍵值要明寫,不要交給它產生
avoid: 它解的是「造資料麻煩」,不是「寫不出測試」;測試只需要兩三筆資料時不用
doc: https://github.com/bchavez/Bogus
