severity: major

我照三個月後接手的人去實作,把產生器產出存進 ASP.NET Core 加 xunit 的消費專案,實跑 dotnet 9 和 `lumos`。共 8 條 finding,最嚴重 major,blocking 共 3 條。臨時目錄已刪。

**節點牽連判定:**
- `Systems/android-arch-template`:不影響。我實跑 Android 的 `arch-template`,輸出與 `--help` 行為沒變,`--events` 對 Android 照擋。
- `Issues/架構對齊席與棧別檢核題可能相反`:不影響,審查席與張力表態沒動。
- 我另外掃了 `skills/csharp-idioms/checks-catalog.md`,它的 D-1、D-2、D-8 建議在服務裡直接用 DbContext,跟 A06、T01 可能互相拉扯。我沒有可重現的步驟,所以不列 finding。

## Findings

### F1 採用步驟漏了「把測試專案加進方案」,架構守衛在 CI 靜默不跑
severity: major
blocking: 是。照規格寫文件,採用者會得到一個永遠不執行的守衛。
- spec 位置:範圍 5 與 S26 只列拆檔、移開重複套件、改 `Anchors`、G03–G05 不豁免,沒有「`dotnet sln add`」。產出專案檔的註解也沒提。
- 實跑:方案只含四個 src 專案,新增違規檔 `BadDto.cs`。
  - 根目錄跑 `dotnet test` 回傳 rc 0,沒有任何測試執行。
  - 跑 `dotnet test --filter FullyQualifiedName~D01_ -- RunConfiguration.TreatNoTestsAsError=true` 也回傳 rc 0。
  - 執行 `dotnet sln add tests/Shop.Architecture.Tests` 後,同一份程式 rc 1、紅在 D01。
- 這會讓守衛失效,而且不報錯。

引句:「寫清楚 C# 特有的三步:照檔界標頭拆檔;方案已經用 `Directory.Build.props` 統一掛測試套件時刪掉專案檔裡重複的那幾行」

### F2 P01–P03 不扣舊檔,但專案檔明明列在舊檔清單上;`ddd=lite` 也躲不掉
severity: major
blocking: 是。`legacy=new-only` 的承諾是採用當天不會全紅,這裡做不到,而且沒有開關能避開。
- spec 位置:〈不做〉末段寫「P 組查的是專案檔參考,不涉及型別豁免」。文件步驟與〈實務隱患〉誤報只提 G03–G05。
- 實跑:`Shop.Domain.csproj` 在 `.lumos/arch-legacy.json` 裡,我給它加一個 `PackageReference`,P01 照紅(Assert.Empty 失敗)。
- 影響:舊領域專案掛 MediatR 或 Newtonsoft 很常見。
- 不一致:同一支 csproj 在架構對齊席是「舊檔照鄰居審」,在 ArchUnitNET 測試是「照目標審」。
- 文件只教「有舊帳選 lite」,但 P 組在 lite 也有。
- file: `scripts/templates/csharp-arch-target.md` 產出的 `ArchitectureRules.cs` 裡,`References()` 沒查 `LegacyList`。

引句:「反射類規則(G03–G05)第一版不豁免;P 組查的是專案檔參考,不涉及型別豁免。」

### F3 `--scope` 不必涵蓋四層,產生器收了,但測試恆載四層
severity: major
blocking: 是。S2、S27 自己的範例就只給一個 `--scope src/Shop.Domain`,rc 0,產出的測試採用當天就紅。
- 實跑 `--scope src/Shop.Domain --legacy new-only`:
  - `Layers.cs` 的 `ScopeDirs` 只有 Domain,但四個 `Assembly.Load` 都在。
  - 舊檔清單只含 Domain 的檔。
  - 我在 Application 放一支既有的 `OldThingDto`,D01 紅。
  - P02、P03 也紅,因為 `References()` 只在 `ScopeDirs` 找 csproj,丟出「範圍目錄底下要剛好有一支…找到 0 支」。
- 同時 `arch_targets` 只宣告 Domain,架構對齊席看不到其他三層,兩邊範圍不一致。
- Android 文件有「只想套用在某幾個目錄,就只給那幾個 `--scope`」,照抄到 C# 會誤導。
- spec 位置:範圍 3、`--scope` 的說明、S2。沒有「四層都要給」的檢查或文件。

引句:「[S2] [scope:1] 當跑 `arch-template csharp --root Shop --scope src/Shop.Domain` 並明給四個開關」

### F4 專案放在 repo 根目錄(`Shop.Domain/`)時產生器直接擋下
severity: minor
blocking: 否。擋下有聲有色,不會產出錯東西,只是文件沒說。
- 實跑 `--scope Shop.Domain` 回傳 rc 2,訊息是「--scope 'Shop.Domain' 少於兩段(一段的範圍太寬,寫到模組或套件那層)」。
- 這是 Android 腦袋的措辭。解決方法只能手寫宣告與測試,spec 與〈不做〉都沒提。

引句:「專案檔內容是猜的:TargetFramework 寫 net9.0;專案參考猜 `..\..\src\<根>.<層>\`」

### F5 採用文件只講 `Directory.Build.props`,沒講中央套件管理(`Directory.Packages.props`)
severity: minor
blocking: 否。建置會紅並指名套件,不是靜默。
- 實跑:加上 `ManagePackageVersionsCentrally=true` 的 `Directory.Packages.props` 後,產出的 `Shop.Architecture.Tests.csproj` 報 `NU1008`,點名 `Microsoft.NET.Test.Sdk;xunit;xunit.runner.visualstudio;TngTech.ArchUnitNET.xUnit` 不該帶 `Version`。
- 範圍 5 第二步只處理 `Directory.Build.props`。

引句:「方案已經用 `Directory.Build.props` 統一掛測試套件時刪掉專案檔裡重複的那幾行」

### F6 測試專案若不放在 `tests/` 底下,提交會被「每支檔有家」擋下
severity: minor
blocking: 否。擋下訊息附有解法。
- 實跑:把三支產出的 `.cs` 放在 `src/Shop.Architecture.Tests/`,`lumos home check --staged` 回報 3 條新違規;放在 `tests/Shop.Architecture.Tests/` 則不擋。
- 產出的存放說明寫「位置照方案改」,範圍 5 與 S26 沒提這個後果。要不要把測試掛到 `Systems/csharp-arch-template` 的 `about_code`,或限定放 `tests/`,spec 沒說。

引句:「技能文件 `target-arch-csharp-template.md` 不掛家」

### F7 回退清單把 `_ARCH_TPL_CS_CONVENTIONS` 列在 `scripts/lumos` 底下,但它不在那裡
severity: minor
blocking: 否。只是回退時多找一次。
- spec 位置:RETIRE-IF 的撤除清單與〈回退〉整份回退的 `scripts/lumos` 條目。
- file: `scripts/test_lumos.py:117379`,它只定義在測試檔。我在 `scripts/lumos` 與圖譜節點都 grep 不到。
- 前掃(preflight)說反引號名稱都在,漏掉這個。

引句:「`_ARCH_TPL_STACKS`、`_ARCH_TPL_CSHARP`、`_ARCH_TPL_CS_CONVENTIONS`、`_arch_tpl_stack_mismatch`」

### F8 文件同步清單漏了三處仍寫成 Android 專用的字
severity: minor
blocking: 否。
- file: `skills/lumos-project-notes/reference.md:119`,寫「`arch-template` 照開關組出 Android 目標架構節點與架構測試」。
- file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:49`,同列尾端寫「(Android 產生器的 `--legacy new-only` 會產)」。spec 只說在該列加指到 C# 範本的字,沒說這句要改。
- `commands/target-arch-ddd-template.md` 全文沒提 C#,C# 後端專案讀到它會直接照抄九條散文,不知道有產生器。
- 預期值表 S3、S5 的來源欄引用「改壞 M01–M13」。這些改壞是對舊實作做的,裁定後防呆已改寫成副檔名判斷(附錄 D 自承沒重跑),來源欄的證據強度被高估。

引句:「`06-代碼審與推送.md` 的 `arch_targets` 那一列與 `SKILL.md` 加指到 C# 範本」

## 風險類逐類
- **守衛面(既有 Android、還沒有 `arch_targets` 的 C# 專案、新舊工具混用):**
  - 既有 Android 專案:輸出不變。
  - 沒有 `arch_targets` 的 C# 專案:行為完全沒變,doctor 也不多吐東西。
  - 舊版 `lumos` 對 csharp 回 rc 2「at_stack 只收這幾個:android」,訊息清楚。
  - 新版工具搭舊資料檔:印「找不到這支檔(跑一次 lumos update)」。
  - `_VENDORED_TREE_FILES` 已含 C# 資料檔,`_note_template_fill` 也退回工具安裝樹,安裝與更新沒問題。
- **併發:** 無。範圍外,產生器唯讀。
- **效能:** 無實測證據。`LegacyList` 在測試程序啟動時只掃一次,我讀過正規式沒有歧義分支,沒做大專案壓測。
- **資源釋放:** 無。`JsonDocument` 有 `using`,檔案用 `ReadAllText`。
- **回滾路徑:** 有問題,見 F7。
- **新舊版工具混用與誤報:** 見 F2、F3,這是最大的誤報來源。

## 其他已查、無 finding
- 〈不做〉的著落:
  - 方法名樣式:`doctor` 的 `[test:]` 檢查認得含中文的 C# 測試名。
  - 內建指令:`dotnet test --filter` 搭中文方法名實跑可用,實際歸 `CSharp綁定測試讀結果檔_計劃`。
- 編譯器產生的型別沒踩到 N03:我在 Domain 加了會產生 `<PrivateImplementationDetails>` 的程式,26 條仍全過。
- 規則條數:25、23、18、16 對得上。
- 規則原文最長 119 字,在 200 字上限內,25 條在 30 條上限內。
- 生成的節點通過 `lumos lint`,`doctor` 顯示 4 條宣告命中。
- 預期值表 S5 的八種範圍組合(純 py、資源、專案檔、kts)實跑全 rc 0。

最嚴重 severity:major;blocking 共 3 條(F1、F2、F3)。
