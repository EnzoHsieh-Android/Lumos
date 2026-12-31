severity: minor

沒有找到可直接執行任意碼、外洩資料或密鑰的洞。有兩條守衛可能被照常操作走過去的地方，都沒能實跑重現（本席不准跑 `dotnet`），照規則降為 minor。

### F1 同名的兩個網站專案，四支守門測試的放行仍共用一把
severity: minor
blocking: 否
引句:「typeof(Program).Assembly.GetName().Name} {string.Join」
file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:81`
依據: file: `docs/lumos-toolchain-knowledge/Projects/CSharp新專案起點就擋得住_計劃.md:210`
歸因: 有證據的原有漏查（修補不完整）。diff 的刪除行顯示修前的端點名只有方法加路徑，任何網站都共用；修後只分得開組件名不同的網站。兩版都沒有實跑。
⚠ **未能重現**：交編排者用 `dotnet` 代跑；重現成立的話，我認為應回到 major。

1. 版本庫有 `services/orders/Api/Api.csproj` 與 `services/users/Api/Api.csproj`，各帶一份守門測試。這是常見的目錄排法。
2. 沒設 `AssemblyName` 時，組件名取專案檔名，兩邊都是 `Api`。所以兩邊的鑰匙都是 `api:公開:Api GET /export`，回應與請求兩類也一樣。
3. 金額與模型兩類的鑰匙只有型別全名（同檔第 84–85 行），連組件名都沒有。兩個服務用相同命名空間時也共用。
4. 計劃的 S9 預期值自己寫了「用專案名當鑰匙」會一起放掉。指令端的 `api:涵蓋:` 因此改用專案檔路徑（`scripts/lumos:76686`），測試端的四類仍用名字。

攻擊路徑：
- **誰**：照常操作的使用者或 AI。
- **從哪**：照貼擋下訊息印的 `lumos lint-waive` 指令。
- **送什麼**：替 orders 的公開端點寫的一筆放行。
- **拿到什麼**：users 那個同路徑、沒登入也打得到的端點，不再被這道守衛擋下。

重現要做的事：開上述兩個 `Api.csproj`，各放一個沒標授權的 `/export`，放行其中一個的鑰匙，再看另一個的守門測試是否轉綠。

### F2 泛型的 DbContext 現在整個略過，它的資料表不再被看
severity: minor
blocking: 否
引句:「t.IsAbstract && !t.ContainsGenericParameters && Bases(t)」
file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:107`
依據: file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:107`
歸因: 未判定（沒跑兩版）。
**未能重現**。

1. 專案只有 `class AppDb<TKey> : DbContext`（非抽象、沒有封閉子類別），用 `AddDbContext<AppDb<Guid>>` 註冊。
2. `GetTypes()` 只列得到開放定義 `AppDb<>`，新條件把它濾掉，封閉型別不會另外被列出來。
3. `Tables()` 因此少了它的所有資料表。端點把整列送出去或直接收進來，兩支測試都是綠的。
4. 讀程式推斷，修前拿開放定義去問服務會拿到空值，報「模型」紅（擋住，可放行）；修後不出聲。

攻擊路徑：
- **誰**：照常開發的使用者或 AI。
- **從哪**：把 DbContext 寫成泛型。
- **送什麼**：回傳實體的端點。
- **拿到什麼**：「整列不准直接送出」的守衛靜默通過，內部欄位可能外流。

### 證據包
誤報: Efe500e101d7f, E002b8c24e55e 理由:`scripts/lumos:76414` 與 `scripts/lumos:76607` 兩處都是 `with open(...)`，離開區塊就關檔。

### 逐類與指定問題（讀碼判定，另有註明的才是實跑）
- **①提示注入**：已看。測試訊息、檔名、放行理由進輸出前都過 `_out_clean`，沒有新缺口。
- **放行指令的外來文字**：實跑了 `_dc_waive`，輸入含反引號、`$()`、分號、換行、單引號與方向覆寫字元。`shlex.split` 後鑰匙都仍是單一參數，切不出第二條指令。
  - 順帶一提（不算資安洞）：路徑含全形空白時，該字元會被濾掉，印出的放行指令對不上原鑰匙，結果是放不掉。
- **②暫存資料夾寫到外面**：`mkdtemp` 開的是全新資料夾，專案預放同名捷徑已接不到。`out`、`err`、`trx` 都寫在工作樹外的暫存區。還原與測試本來就會執行被推版本的程式，刻意惡意的版本庫不屬於這次新增的面。
- **②雲端新步驟**：
  - `gates` 多做三件事：跑本地共用動作裝五支工具、用 `actions/setup-dotnet@v4` 裝 .NET 10、設兩個環境變數跑四支測試（會從 NuGet 還原並執行建置）。
  - 工作流層級權限是 `contents: read`，沒有看到新的密鑰或 `${{ }}` 外來值插進 shell。新增的第三方相依照規定不另審。
- **③例外與略過**：
  - lumos 自己出錯時，本機回 3 放行、`--ci` 回 1，並記帳。
  - 單次略過只認值為 `1`，`--ci` 不吃。
  - 子模組且外層沒有專案時算沒查到。
  - 整條放行帶 `--until` 會拒收。
  - 外層有專案、另一些專案在子模組時，`--ci` 仍可能綠，只印一句「子模組裡的專案沒查」。這是修前就有的行為，與這次改動無關。
- **密鑰與信箱**：材料裡已看的新增內容沒有。

### 圖譜固定席
- **`bound-tests-gate`**：這次只在 `gates` 尾端加步驟，沒有動 `code-loop check` 的綁定測試邏輯。
- **`guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read`、`測試假綠形態`**：它們的合約（離開碼優先序與 JSON 輸出、re-inject 保留區、search 濾網、翻紅釘前置）所在的程式，這次沒有改到。
- **其餘只列名的節點**：沒有逐篇讀。

### 複看輪三問（只答資安面）
1. **上一輪真的修好了嗎？**
   - 暫存資料夾捷徑、子模組假通過、整條放行帶到期日、lumos 出錯記帳：讀碼看起來修好了。
   - 同名網站共用放行：只修了「涵蓋」一類與組件名不同的網站，其餘見 F1。
2. **有沒有弄壞別的或夾帶無關改動？** F2 是可能變鬆的一處。修補綁定檔列的三處附帶修正，沒看到資安影響。
3. **新檔做法一不一樣？** 這批沒有新的程式檔。

### 沒驗的
- 沒跑任何 `dotnet`，也沒跑任何測試（含上述捷徑與子模組的測試）。
- 圖譜筆記與技能文件只抽看相關段落，大段輸出被截斷的部分沒有全讀，沒達到「整份看完」。
- 沒有用 `evidence clone` 開複本，也沒建臨時目錄，所以沒有東西要清。

最高嚴重度：minor。
