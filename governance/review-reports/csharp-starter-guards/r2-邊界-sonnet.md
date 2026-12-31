severity: major

### F1. 專案自己清掉稽核來源,或指定自己的設定檔時,有洞的套件會被判成「查過、沒有漏洞」

severity: major

blocking: 是 — 照字面做會漏報卻說乾淨,本機與雲端都放行,S3 不成立。

段落:〈做法 1〉第 2 步與第 4 步、S3、〈依據來源〉「在上一層放稽核來源設定」列。

引句:「專案自己把稽核來源清掉的話照它的,但沒資料時工具會明講。」

引句:「或只用沒有漏洞資料的自家來源,系統應照樣查得到。」

問題:

- 「工具會明講」不成立。專案寫 `<auditSources><clear/></auditSources>` 而不加任何稽核來源時,工具完全不講話。
- `Directory.Build.props` 設了 `RestoreConfigFile` 時,上一層那份設定根本不會被讀,同樣不講話。
- 兩種情況的結果檔都是「稽核有開、最低等級、全部套件、沒有任何錯誤或警告」,符合第 4 步「真的查過」的全部條件。
- 只有「清掉之後又加了一個沒資料的來源」才會出 NU1905。

實跑(SDK 10.0.405;上一層放 spec 說的稽核來源設定;套件 Newtonsoft.Json 12.0.1,套件來源是沒有漏洞資料的本機資料夾):

```
dotnet restore P.csproj -p:NuGetAudit=true -p:NuGetAuditMode=all -p:NuGetAuditLevel=low -p:TreatWarningsAsErrors=false

ctl(只換套件來源)        → warning NU1903 ... GHSA-5crp-9r3c-p9vr
clr(加 auditSources clear)→ rc=0;{'enableAudit':'true','auditLevel':'low','auditMode':'all'};logs=None
rcf(props 設 RestoreConfigFile)→ rc=0;同上;logs=None
own(clear 後加沒資料的來源)→ warning NU1905: Audit source 'mine' did not provide any vulnerability data.
```

建議:

- 結果檔的 `configFilePaths` 必須含我們上一層那份,否則算沒查到。這擋得住 `rcf`。
- 這招擋不住 `clr`,因為它的 `configFilePaths` 仍列出上一層那份。要另外解析專案那幾份設定裡有沒有 `auditSources` 的 `clear`,或在每個專案旁放一個「一定有洞」的對照專案,沒中就算沒查到。
- S3 的測試補這兩個情境。

### F2. 之後新增第二個網站專案,四條守門測試不會看它,也不會有任何提示

severity: minor

blocking: 否 — 起點本身不受影響,屬於往後擴充時的涵蓋缺口。

段落:〈做法 3〉、S8。

引句:「一支測試檔,四支測試,各看一件事,那個名字就是放行鑰匙裡的檢查名」

問題:

- 原型用 `WebApplicationFactory<Program>`,只啟動 `src/App` 這一個入口。
- 之後加 `src/Admin` 之類的第二個 API,它的端點沒人列。
- 四支測試照樣各跑到一次,指令的支數核對會過,推送看起來是綠的。
- 必中的壞程式有逐專案放,守門測試沒有對應的核對。

佐證:file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-20-lab/starter/tests/App.Tests/ApiGuardTests.cs:19`。這條是讀碼推得的,沒有另外建第二個專案實跑。

建議:指令核對「每個非測試的網站專案都有守門測試涵蓋」,沒有就列成沒查到。至少要寫進總表的「抓不到」。

### F3. 隔離工作樹的路徑經過符號連結時,經專案引用帶進來的漏洞會從引用端的結果檔消失

severity: minor

blocking: 否 — 被引用的 `.csproj` 自己會各自還原,聯集通常仍抓得到;只有被引用的不是 `.csproj` 時會漏。

段落:〈做法 1〉第 1、3、4 步、S1。

引句:「用既有的隔離工作樹取出被推的那一版。」

問題:

- macOS 的暫存資料夾是符號連結。`_isolated_worktree` 用 `tempfile.mkdtemp`,沒有取真實路徑(file: `scripts/lumos:37158`)。
- 用 `/tmp/...`(連到 `/private/tmp/...`)還原時,引用端的結果檔不列被引用專案帶進來的套件,也沒有 NU1903。
- 改用真實路徑就正常。
- `App.csproj` 引用 `Lib.fsproj` 的情況下,漏洞只寫在 `Lib.fsproj` 的結果檔。閘只讀 `.csproj` 的結果,於是整體判乾淨。

實跑:

```
/tmp 路徑:   App None []                       Lib [NU1903]
/private/tmp: App/App ['NU1903'] [..., 'Lib/1.0.0']
A→Mid→Lib 在 /tmp 路徑下,10 支 A* 的結果檔 logs 全空;換真實路徑後 A4 有 NU1903
```

建議:spec 寫明工作樹路徑先取真實路徑再交給建置工具,S1 加一個「洞經專案引用帶進來」的案例。

### 固定席節點逐條

- **contract-diff**:不影響。只照抄它的掛鉤接法與 0/3 離開碼,不改它的行為。
- **secret-scan**:不影響。只沿用它的設定讀法;放行檔多兩類,spec 已要求分開計數。
- **pitfalls-lint-adapter**:不影響。不帶新旗標時 `dotnet-sarif` 行為不變,SARIF 解析沒動;`api-check` 要排除在「建置失敗」的說法之外,spec 已寫。
- **linter精選目錄**:有意修改(Sonar 改成不要用),spec 列在推翻舊裁定,不算破壞。
- **csharp規則包**:不影響它的 RULE 行(ast-grep 規則升降級),這份設計沒動那些規則;套件弱點「只提醒」改成會擋,已列在推翻舊裁定。

### 各節結果

- **白話、需求原話、為什麼、範圍、不做、回退**:已讀,無 finding。
- **起始檔**:已讀,無 finding。把原型起始檔加現有分析器設定在 .NET 10 還原並測試,四支全過;建置是否 0 警告沒有核對。
- **守門測試**:除 F2 外無 finding。「整站政策需要 HttpContext」與「啟動要連資料庫或缺設定」只讀碼判斷,沒實跑。啟動失敗依 spec 會列成沒查到、雲端紅,不會安靜通過。
- **必中的壞程式**:已讀,無 finding。沒有原型,自訂 Compile 萬用字元、`Directory.Build.props` 特殊屬性、私有套件這幾種沒有實跑。
- **漏洞閘的其他邊界**:12 個互相引用的專案並行還原跑了 6 次,結果檔沒有寫壞。鎖定模式、`global.json` 指到沒裝的 SDK、自訂 obj 位置沒有實跑。
- **其他、驗收條款、預期值表、依據來源、實務隱患**:除上述外無 finding。

我的臨時目錄 `/tmp/lumos-seat-work/csharp-starter-guards/邊界-sonnet` 已刪。

最嚴重等級:major;blocking 1 條(F1),另有 minor 2 條。
