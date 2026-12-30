severity: major

規格逐節讀完。名詞、為什麼、依據來源除下列各條外無 finding;回退節已讀無 finding。

### F1 改到的升級檔沒被任何資料庫物件載入時,會安靜放行
severity: major
blocking: 是
引句:「只看這次新增或改到的升級檔」
- file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:70`(只走 `assembly.Migrations`,沒有回報「要查但沒找到」的類別)
- 輸入:一個資料庫物件配兩個升級檔專案,靠設定切換 SqlServer 或 Sqlite。這是官方寫法:https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/providers
- 錯在哪:Development 預設只載入一邊。另一邊的升級檔刪欄,讀取器完全看不到,欠的操作也只比目前這一邊,結果離開碼 0。啟動專案沒載入的第二個升級檔組件同理。
- 範圍 9 沒有列這一種。
- 改法:每支改到的升級檔都要在結果裡對到一筆(資料庫物件+編號),對不到就判不出、擋下。多提供者要寫明怎麼逐一切換,或明列不支援並擋下。

### F2 「改到的檔」怎麼對到升級檔沒有定義,只用類別名會認錯
severity: major
blocking: 是
引句:「要說明的操作(只看這次新增或改到的升級檔)」
- file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:16`、`:70`(`wanted.Contains(type.Name)`)
- 輸入:兩個資料庫物件,或 SqlServer 與 PostgreSQL 兩組,各有一支 `AddPhone`(兩組通常取同名)。這次只新增其中一組。
- 錯在哪:另一組上主線已久的 `AddPhone` 也被當成這次的,歷史刪欄要補說明,誤擋。檔名跟類別名不一致、或只改 `.Designer.cs` 的情況,規格也沒說怎麼對。
- 改法:用升級檔編號(`[Migration("…")]`)加資料庫物件對應,寫明從檔案取編號的規則。

### F3 沒有 `.Designer.cs` 的升級檔,規格沒說怎麼判
severity: major
blocking: 是
引句:「EF Core 的 migration,一支檔加一支同名的」
- file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:29`(草稿收了 `orphans`,範圍 6、7、9 與條款都沒提)
- 輸入:AI 手寫 `AddPhone.cs` 並改了快照,沒有 `.Designer.cs` 也沒有 `[Migration]`。
- 錯在哪:EF Core 不會執行它。快照已更新,欠的操作是 0,照規格放行,正式資料庫少一欄。這正是「忘了產升級檔」的變形。
- 改法:改到的升級檔類別缺 `[Migration]` 或 `[DbContext]` 就擋下,補一條款與考題。

### F4 沒用 EF Core、只是有 `DbContext` 字樣的專案會被擋死
severity: major
blocking: 是
引句:「沒用 EF Core 的專案只多一次字樣查詢」
- file: `/Users/enzo/orca/workspaces/lumos-toolchain/ef-upgrade-guard/scripts/new_project.py:123`(新專案設定寫入處,本案要在此預設 `block`)
- 輸入:Dapper 專案有 `class DapperDbContext`;或 Entity Framework 6 的舊專案。
- 錯在哪:依範圍 3 字樣命中,依範圍 9「一個資料庫物件都沒找到」或「EF Core 低於 8」擋下。每次改 `.cs` 都擋,跟上面引句和 S8「專案沒用 EF Core 放行」矛盾。實務隱患節只承認「註解」那一種。
- 改法:先看有沒有參考 `Microsoft.EntityFrameworkCore` 套件(含傳遞參考與集中版本),沒有就放行。

### F5 子模組在隔離工作樹裡是空的
severity: major
blocking: 是
引句:「在共用的隔離工作樹取出被推的那一版」
- file: `/Users/enzo/orca/workspaces/lumos-toolchain/ef-upgrade-guard/scripts/lumos:36063`(只做 `worktree add --detach`,沒有初始化子模組)
- 輸入:方案的共用資料層或整個資料專案放在 git 子模組。
- 錯在哪:建置必失敗,每次推送都判不出,只能永久略過或關掉。更新子模組指標時差異裡沒有 `.cs`,依範圍 3 根本不跑,子模組帶進的刪欄放過。
- 改法:在工作樹裡照被推版本的指標初始化子模組,或明寫不支援並給專屬訊息。子模組指標變動要列入觸發條件,並比對子模組內的升級檔差異。

### F6 雲端傳「分支名」會讓主線永遠放行
severity: major
blocking: 是
引句:「帶遠端名 `origin` 與分支名,所以起點跟本機用同一套算法」
- file: `/Users/enzo/orca/workspaces/lumos-toolchain/ef-upgrade-guard/scripts/lumos:97164`(只有 `refs/heads/` 開頭才認得被推分支,才會跳過它自己的追蹤 ref)
- 輸入:實作者照字面傳 `--pushed-ref "$GITHUB_REF_NAME"`(同一範本的代碼審那步就用這個變數),推 main。
- 錯在哪:`origin/main` 已是頂端,沒被跳過,判成「頂端已在主線上就放行」,雲端對 main 什麼都沒查,還是綠的。
- 改法:寫明傳 `"$GITHUB_REF"`(完整 ref),比照存量漂移那一步(`configs/new-project/ci/tail.yml:12`)。S13 加一個主線推送的斷言。

### F7 集中套件版本的專案,讀取器還原會失敗
severity: major
blocking: 是
引句:「自帶空的共用設定檔,不吃專案的」
- file: `/private/tmp/efg-lab/draft/probe.csproj:3`(`PackageReference` 帶 `Version`,沒關集中管理)
- 輸入:根目錄有 `Directory.Packages.props`,`ManagePackageVersionsCentrally=true`。
- 錯在哪:MSBuild 自動吃最近的那一支。讀取器專案帶 `Version` 會在還原時報錯,這類專案每次推送都擋。「共用設定檔」沒說包含哪幾支。依據:https://learn.microsoft.com/en-us/nuget/consume-packages/central-package-management
- 改法:逐一列出要自帶的檔(`Directory.Build.props`、`.targets`、`Directory.Packages.props`),或在讀取器專案設 `ManagePackageVersionsCentrally=false`。考題加一個集中版本專案。

### F8 多目標框架沒有定義挑哪一個
severity: major
blocking: 是
引句:「查出目標框架與 EF Core 版本」
- 輸入:啟動專案是 `TargetFrameworks=net8.0;net9.0`,EF Core 版本按框架條件分開;或資料庫類別庫多目標而啟動專案單目標。
- 錯在哪:兩個框架的 EF Core 版本與模型可以不同,挑哪個會影響答案。這跟範圍 4「不替人猜」矛盾,官方工具也要求指定框架。
- 改法:寫明取值一律用 MSBuild 求值結果(含自訂 `AssemblyName`,不從檔名猜)。多目標要能在設定指定,沒指定就擋下列出。

### F9 整批改命名空間或搬資料夾,所有歷史升級檔都要補說明
severity: major
blocking: 是
引句:「只看這次新增或改到的升級檔」
- 輸入:幾百支升級檔的專案跑一次格式整理,把 `namespace X { }` 改成 `namespace X;`,或搬 `Migrations` 資料夾。
- 錯在哪:每支都算「改到」,歷年的刪欄與改名全部要逐筆寫「搬」或「不要」,又不能整批標。實際結果是略過或照抄。
- 改法:跟基準版比操作,操作內容沒變的升級檔不算。這樣需要讀基準版的操作,要把它的時間算進預算。

### F10 放行指令只拿得到指紋,驗不了「兩個名字一字不差」
severity: minor
blocking: 否
引句:「兩個名字要跟這個操作一字不差。放行指令擋格式不對的」
- file: `/Users/enzo/orca/workspaces/lumos-toolchain/ef-upgrade-guard/scripts/lumos:57045`(放行前檢查只有指紋、理由、規則、檔案)
- 指令端不知道這個指紋是刪欄還是改名,也不知道名字。要寫明指令端只驗開頭三種之一,名字留給推送端驗;或寫明指令端怎麼取得操作內容。
- 冒號要寫明全形半形是否都收,中文輸入法打出來的是全形。

### F11 只刪某一個資料庫物件的快照會放行
severity: minor
blocking: 否
引句:「這次把快照刪光的:擋」
- file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:94`(沒有快照時欠的操作是空清單)
- 輸入:解合併衝突時刪掉快照、升級檔都還在;或兩個資料庫物件只刪一個的快照。
- 錯在哪:「刪光」讀成全部刪掉時,這兩種都是欠 0、放行。要改成逐個資料庫物件判:基準版有快照、被推版沒有就擋。
- 同節另一處要對齊:整個拔掉 EF Core 時,範圍 3「沒有字樣就放行」跟這句互相打架。

### F12 時間上限沒有任何量測依據
severity: minor
blocking: 否
引句:「一次推送合計上限預設 300 秒」
- 協調者裁示要求「大型專案的時間要補量」。規格只寫了超時怎麼處理,依據來源表沒有時間這一列,也沒有量到的數字。
- 隔離工作樹每次路徑不同,等於整套重建,有欠時要建兩版。請補一次幾百支升級檔、多專案方案的冷建置秒數。

### 尾端圖譜節點
- `Systems/bound-tests-gate`:它的合約是合約綁定測試的紅、懸空判定。本案只在掛鉤加一道並改列舉文字,沒有改那條判定,不破壞。實作時照範圍 11 同步道數即可。
- `Systems/secret-scan`:本案要把它的時間上限預設改成呼叫端可給。只要秘密掃描與介面契約仍傳 60,行為不變。共用讀法的 `budget_sec` 驗證要留著,不破壞。
- `Systems/contract-diff`:放行分類要再加一類。`_lint_waivers_split` 回固定五份,有多處按位置解包(`scripts/lumos` 的該函式、doctor 小結、ack),照範圍 8 全改到就不破壞。

### 實務隱患(風險類)
- 執行程式碼:推送時建置並執行專案進入點。單人威脅模型下可接受,規格已寫。
- 資料遺失:有風險,見 F1、F2、F3、F6、F11。
- 可用性(推送被卡死):有風險,見 F4、F5、F7、F9。
- 秘密與個資:操作文字不含種子資料值。指紋用的內容含值,但只算雜湊,沒有新增外洩點。
- 對外連線:還原套件會連網,沒網路就判不出,規格已寫。
- 併發:推送狀態檔自成一支、放行檔沿用既有上鎖,沒有新風險。
- 付款、權限、上傳:本案不碰,沒有。

我沒有開 dotnet 建置或跑測試,上面的 .NET 行為是讀草稿與官方文件得出的。沒有建立任何臨時目錄,所以沒有要清的。

總結:最嚴重等級 major;blocking 9 條(F1–F9),不擋 3 條(F10–F12)。實際模型編號:claude-sonnet-5-6。
