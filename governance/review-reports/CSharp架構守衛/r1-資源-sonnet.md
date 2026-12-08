severity: major

我實跑的規模數字:

- 產生器(Python)7 萬個已追蹤檔、範圍底下 4 萬檔,完整預覽約 1.5 秒。
- `--print test` 在清單 4 萬筆時仍是 488 行、30.8KB,不隨清單變大。
- 1.2 萬個型別的測試跑 4 秒。
- 6 萬個型別、清單 1.2 萬筆時跑 33 秒,測試主機常駐記憶體約 1.25GB,26 條全綠。
- 基線 56 支檔是 0.4 秒。
- 產生器只印不寫,沒有暫存檔要清。

逐節判定:

- 〈摘要〉〈白話〉〈為什麼〉〈依據來源〉〈回退〉〈舊否決比對〉已讀,無 finding。
- 〈範圍〉1、2、5、6 已讀,無資源面 finding。
- 〈範圍〉3、4 與〈實測〉〈實務隱患〉有 F1 到 F5。
- 預檢第 ④ 類的 8 條,資源面沒有牴觸。

### F1 範圍目錄遞迴不剪枝、不防符號連結循環,而且每個測試重走一次

- 位置:〈範圍〉4 舊檔豁免、〈實務隱患〉誤報與漏報。
- 問題:資料檔裡有兩處用 `Directory.EnumerateFiles(…, SearchOption.AllDirectories)` 遞迴走整個範圍目錄。
  - `LegacyList.ScopeFiles` 走一遍,事後才用 `rel.Contains("/bin/")` 過濾,不會在進入前剪枝。
  - `References()` 用 `*.csproj` 走一遍,P01 呼叫 3 次、P02 與 P03 各呼叫數次,合計約 10 次完整走訪。
  - 兩處都不排除 `node_modules`、不跳過連結目錄,也沒有時間上限。
- 實測:
  - `src/Shop.Api/ClientApp/node_modules` 放 9.6 萬個檔、無連結:測試從 0.4 秒變 5 秒。
  - 同一棵樹加一條 `pkg1/loop -> ..`:測試 4 分 14 秒。
  - 2.4 萬個檔加同樣的連結:從 1 秒變 54 秒,約 50 倍。
  - .NET 9 的 `SearchOption.AllDirectories` 會跟進指到上層的目錄連結。自指的 `self -> .` 沒有放大(817 毫秒)。
- 規模不限於 `new-only`:P 組掛在 `modules=multi`,八種組合都有。
- 佐證:file: `scripts/templates/csharp-arch-target.md:285`(`ScopeFiles` 的 `EnumerateFiles`)、file: `scripts/templates/csharp-arch-target.md:617`(`References()` 的 `EnumerateFiles`)。
- 建議:改用 `EnumerationOptions`(`AttributesToSkip` 含 `ReparsePoint`,並剪掉 `bin`、`obj`、`node_modules`、隱藏目錄),或把檔案清單只算一次。
- blocking: 是。不改的話,SPA 範圍或用 pnpm 的 C# 專案,架構守衛會慢到被 CI 逾時砍掉。判準是會做出壞系統。
引句:「ArchUnitNET 讀編好的組件,範圍裡的 `.cs` 不分路徑都編在裡面」
severity: major

### F2 「多個命名空間宣告就丟例外」的範圍比計劃寫的大,訊息還會誤導

- 位置:〈範圍〉4「清單上的檔有多個命名空間宣告時丟例外」、〈不做〉「不處理一支檔多個命名空間宣告(讀取時紅)」。
- 問題:`TypeNames` 也會用在 `NewTypes`(範圍裡不在清單上的每支 `.cs`),所以不在清單上的新檔有兩個命名空間宣告,一樣丟例外。
  - 實測:加一支不在清單的 `Two.cs`(兩個 `namespace X { }`),26 條裡 19 條紅。每條的訊息都是「把檔拆開,或把它移出舊檔清單」,但那支檔本來就不在清單上。
  - 巢狀 `namespace A { namespace B { … } }` 也算 2 個。實測把這種舊檔列入清單,一樣 19 紅。
  - 例外在 `LegacyList` 的靜態初始化裡丟,第一支違規檔就中斷,一次只報一支。有 N 支這種檔就要 N 輪「改檔、編譯、重跑」。
- 後果:「採用日綠燈」只能靠改動舊程式碼達成,或把違規檔移出清單,而移出清單後它的型別會被當新檔檢查。預檢已把 S21 標為只涵蓋「清單上的檔」,規模上實際影響的是所有範圍內的 `.cs`。
- 佐證:file: `scripts/templates/csharp-arch-target.md:278`(`NewTypes = TypeNames(ScopeFiles()…)`)、file: `scripts/templates/csharp-arch-target.md:313`(`namespaces.Count > 1` 即丟例外)。
- 建議:把檔案層級的例外改成「這支檔的型別全名不精準」,逐檔略過並彙總報一次;巢狀命名空間要累加前綴,不要拒絕。至少要改正計劃用語與訊息。
- blocking: 是。字面實作會讓大型舊專案無法在採用當天轉綠,訊息還指向錯誤的處置。
引句:「清單上的檔有多個命名空間宣告時丟例外讓測試紅,訊息叫人拆檔或移出清單」
severity: major

### F3 預覽把整份舊檔清單印在測試段之前,輸出量沒有上限

- 位置:〈範圍〉1、S2「不帶 `--print` 時印四段預覽」。
- 問題:`_ARCH_TPL_PRINTS` 的順序是 node、targets、legacy、test,預覽照順序全印,沒有截斷或筆數上限。
- 實測:4 萬檔的範圍,預覽共 40,573 行、1.9MB;`test` 段從第 40,085 行才開始,前面是清單。
- 舊檔清單的收檔條件也太寬:`_arch_tpl_legacy_file_csharp` 回傳 `_arch_code_file(f) or f.endswith(".cs")`,所以 `wwwroot/lib/*.js` 這種檔也進清單。實測 4 萬筆裡 2 萬筆是 `.js`,對 C# 豁免完全無用,因為 `TypeNames` 只讀 `.cs`。
- 另外,`_arch_tpl_legacy` 對有特殊字元的檔名,錯誤訊息逐筆列出,同樣沒有上限。
- 佐證:file: `scripts/lumos:70119`(`_ARCH_TPL_PRINTS`)、file: `scripts/lumos:70312`(`_arch_tpl_legacy_file_csharp`)。
- 建議:預覽對 `legacy` 段只印前 N 筆加總數,或把 `test` 段排在前面;C# 清單的非 `.cs` 檔只收專案檔。
- blocking: 否。使用 `--print <段名>` 就繞得過,Android 預覽的順序也一樣,是既有行為。
引句:「當不帶 `--print` 時 應 印四段預覽,舊檔清單那段標明不產」
severity: minor

### F4 違規很多時,失敗訊息逐筆列出

- 位置:〈實務隱患〉守衛面。
- 實測:Domain 層放 1 萬個違反 D02 的型別,結果只有 D01 與 D02 兩條紅,輸出共 20,038 行、1.27MB。每筆違規約 125 位元組,每條紅規則都列全部。
- 影響:`legacy=all` 的採用日、或舊檔清單漏列時,在對話裡跑這個測試會灌爆輸出。摘要行在最後,中間被截斷時看不出是哪幾條紅。
- 這是 ArchUnitNET 的預設行為,產出的測試沒有任何處理,計劃也沒提。
- blocking: 否。使用者看得到紅燈,只是訊息很長。
引句:「產出的 ArchUnitNET 測試是消費專案的架構守衛」
severity: minor

### F5 計劃的驗證深度完全沒有規模數據

- 位置:〈實測〉C 與 R 系列都是範本複本,共 52 支 `.cs`;〈實務隱患〉驗證深度沒有規模一條。
- 我的實測補在上面:1.2 萬型別 4 秒,6 萬型別 33 秒與約 1.25GB,舊檔清單大小不影響測試檔。
- 建議:把這組數字寫進〈驗證深度〉,並加一條 REVISIT:第一個採用的專案回報測試耗時。
- blocking: 否。數字本身沒有問題,只是計劃現在沒有這一條證據。
引句:「八種開關組合基線都編過跑過(2026-12-08 R7)」
severity: minor

### 守衛面追問:被截斷或逾時,會不會把沒檢查的當成檢查過

- 目前看不到「沒掃到就當綠」的路徑。
  - 逾時或當機會讓測試程序非零退出,結果是紅。
  - `Layers`、`LegacyList` 的靜態初始化出錯,每條相關規則都紅,不會靜默放行。
  - `.WithoutRequiringPositiveResults()` 只在主詞被舊檔清單扣光時才靜默通過,A00 另外擋「未扣舊檔時層本來就空」。
- F1 的連結循環放大了被 CI 逾時砍掉的機率,砍掉的結果是紅,不是靜默綠。
- 產出的測試沒有暫存檔或寫檔行為,清理面無事。

### 計劃牽連的節點

- `Systems/android-arch-template`:不影響。F1 到 F4 都在 C# 資料檔與預覽輸出,Android 輸出經 320 份比對逐位元組不變。
- `Issues/架構對齊席與棧別檢核題可能相反`:不牴觸,這一席沒碰審查席。

最嚴重 major,blocking 共 2 條(F1、F2)。
