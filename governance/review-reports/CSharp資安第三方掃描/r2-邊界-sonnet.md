severity: major

審查範圍:這一席只看極端專案形狀,審的是整份設計加現在落地的技能檔 `SKILL.md` 與範本檔 `test-templates.md`。下面每條都在我的臨時目錄實跑過,實跑環境是 dotnet 9.0.117、osv-scanner 2.5.1、gitleaks 8.30.1。臨時目錄已用字面路徑刪掉。

## Finding 1:OSV-Scanner 連不上漏洞庫時,產出的報告看起來乾淨,資安證據閘也收
severity: major
blocking: 是。照〈相依套件弱點掃描當資安證據〉的指令做,離線或被代理擋住的環境會產出「0 筆結果」的報告,閘判合格。這會做出安靜少掃的證據。

- 段落:〈相依套件弱點掃描當資安證據〉的「怎麼掃」兩道指令與「結束碼」那一條。
- 專案形狀:離線、公司代理擋外連的 CI。
- 實跑:`HTTPS_PROXY=http://127.0.0.1:9 osv-scanner scan source ... -L A/packages.lock.json`。
  - 兩道指令的結束碼都是 127,輸出有 `Error during extraction ... api.osv.dev/v1/querybatch ... connection refused`。
  - SARIF 照樣寫出,`results: []`、`invocations: []`、driver 是 `osv-scanner 2.5.1`。
  - 加 `--all-packages` 的 JSON 照樣寫出,`results[0].packages` 有 14 筆。
  - 我用 `python3.14 -I` 載入 `scripts/lumos`,直接呼叫閘的函式:`_secev_sarif_facts(sarif, {"CVE-2024-43483"})` 回 `({'drivers':[('osv-scanner','2.5.1')],'hits':[]}, None)`,`_secev_coverage_ok("osv_packages", json)` 回 `True`。
- 技能檔只寫「有弱點是 1,乾淨是 0;一個套件都沒有時是 128、而且不產生報告」。沒寫 127(查不到漏洞庫),也沒寫報告檔仍會產出。
  - 跟著做的人腳本只會檢查「非 0 就停」或乾脆只看報告檔,前者會停,後者會當成乾淨。
  - 〈限制〉只寫「離線資料庫模式沒試」,沒寫一般連線失敗的情形。
- 該怎麼補:「結束碼」那條要寫成只有 0 與 1 算掃完,其他碼(含 127)都是沒掃;登記前檢查兩道指令的結束碼。這一條要補測試釘住。
- file: `skills/csharp-idioms/SKILL.md:293` 與 `scripts/lumos:9710`。

## Finding 2:套件稽核的自查指令在三種常見設定下印 `all`,但還原完全沒警告
severity: major
blocking: 是。文件的自查指令是「印 all 就生效」,這句話在下面幾種形狀下是錯的。

- 段落:〈套件弱點稽核〉的「設完在每個專案資料夾自查一次」。
- 專案形狀:專案或 `Directory.Build.props` 已經設了 `<NuGetAudit>false</NuGetAudit>`,或設了 `<NuGetAuditLevel>critical</NuGetAuditLevel>`。
- 實跑:同一個引用 `Microsoft.EntityFrameworkCore 6.0.0` 的專案(帶一則高風險公告,正常會出 NU1903)。
  - 設 `NuGetAudit=false`:還原 0 條警告,`dotnet msbuild -getProperty:NuGetAuditMode` 印 `all`。
  - 設 `NuGetAuditLevel=critical`:還原 0 條警告(NU1903 是高風險,被濾掉),自查同樣印 `all`。
- 技能檔整份沒有提到 `NuGetAudit` 開關和 `NuGetAuditLevel`(我 grep 過)。
- 該怎麼補:自查要多印 `NuGetAudit` 與 `NuGetAuditLevel`,前者要是 true 或空、後者要是 `low` 或空,並照實說「兩個條件任一不符就是沒看」。
- file: `skills/csharp-idioms/SKILL.md:193` 一帶。

## Finding 3:私有或本機套件來源下,文件說「查不到資料而不是報乾淨」,實測是報乾淨
severity: major
blocking: 是。文件的反例句跟實際行為相反,而且沒給偵測辦法。

- 段落:〈套件弱點稽核〉最後一條「用內部套件來源的專案…不然查不到資料而不是報乾淨」。
- 專案形狀:`nuget.config` 用 `<clear/>` 後只留內部或檔案夾來源,例如不提供公告資源的 Nexus、Artifactory、檔案共享。
- 實跑:同一個專案、同樣的套件。
  - 原本還原有一條 NU1903。
  - 換成只留檔案夾來源後,還原 0 警告、結束碼 0。
  - `dotnet list package --vulnerable --include-transitive` 印 `The given project 'A' has no vulnerable packages given the current sources.`,結束碼 0。
  - 補上 `<auditSources><clear/><add key="nuget" value="https://api.nuget.org/v3/index.json"/></auditSources>` 後,NU1903 回來,所以文件說要設 `auditSources` 的方向是對的。
- 對照:HTTPS 來源連不上時是有警告的(`NU1900: Error occurred while getting package vulnerability data`),`list package` 也會明確報錯。只有「來源本身不提供公告」這一種是無聲乾淨。
- 該怎麼補:這一條要改寫成「沒有任何提示,會印沒有弱點」,附 `auditSources` 的設定片段,並寫一個偵測辦法,例如拿已知有公告的套件版本試一次。
- file: `skills/csharp-idioms/SKILL.md:223`。

## Finding 4:有合併提交的 repo 照〈秘密掃描〉做筆數核對會永遠對不上,而且合併裡才出現的秘密不會被掃
severity: major
blocking: 是。合併提交在一般 repo 與 GitHub 預設合併都很常見,照文件做的核對在這種 repo 一定失敗,而文件給的出口是「算沒掃完」。

- 段落:〈秘密掃描〉的「跑完核對筆數」,以及前面的兩道指令。
- 專案形狀:有合併提交(含 `--no-ff` 合併)、有空提交。
- 實跑:
  - 一條功能分支帶假權杖,合併回主線,共 4 筆提交,其中 1 筆是合併。
    - gitleaks 報 `3 commits scanned`,`git rev-list --count HEAD` 是 4。
    - 帶範圍的那道也對不上:掃到 2 筆,`git rev-list --count 起點..HEAD` 是 3。
  - 另一個 repo:兩邊都改同一檔造衝突,權杖只出現在「解衝突的合併提交」。
    - 預設指令報 `3 commits scanned`、`no leaks found`、結束碼 0。這是安靜少掃。
    - 加 `--log-opts="--all -m"` 後報 `4 commits scanned`、`leaks found: 2`,而且筆數等於 `rev-list --count`。
  - 空提交也會讓筆數少一筆:`git rev-list --no-merges --count` 是 4、掃到 3。這一點只是附帶。
- 文件現在的寫法:核對不對就說「沒掃完」,但沒說合併提交本來就會少。人要不就每次判沒掃完而無法繼續,要不就自己放行這個核對,等於關掉它,連 0 筆的真警報也一起關。
- 該怎麼補:把 `-m` 寫進兩道指令的 `--log-opts`(第一次那道用 `--log-opts="--all -m"`),並說明筆數核對的算法;空提交與合併提交的差額要照實寫出。
- file: `skills/csharp-idioms/SKILL.md:306` 一帶。

## Finding 5:repo 自帶的 `.gitleaks.toml` 沒有 `[extend]` 時,預設規則全消失,而文件只叫人看放行清單
severity: major
blocking: 是。會做出「掃了 N 筆、沒有洩漏」的假乾淨,而且文件只教人檢查 `allowlist`。

- 段落:〈秘密掃描〉的「repo 自帶的 `.gitleaks.toml` 會被自動載入」。
- 專案形狀:專案早就有自己的 `.gitleaks.toml`,只寫了幾條自訂規則、沒寫 `[extend] useDefault = true`。
- 實跑:同一個 repo、同一個 GitHub 權杖。
  - 沒有設定檔:`leaks found: 1`。
  - 放一份只有一條無關自訂規則的 `.gitleaks.toml`:`3 commits scanned`、`no leaks found`、結束碼 0。
- 技能檔只要求看「裡面每一條放行(`allowlist`)」,沒有說自訂設定檔本身會讓預設規則整組消失。
- 該怎麼補:加一條「設定檔要有 `[extend] useDefault = true`,否則算沒檢查」,並要求在沒有設定檔的臨時副本上跑一次對照,比命中數。
- file: `skills/csharp-idioms/SKILL.md:306` 一帶。

## Finding 6:專案自訂驗證處理器時,範本 T2 的六支全部紅,而且在閘裡會被判成「斷言失敗」
severity: minor
blocking: 否。是大聲失敗,不會產生假乾淨,只是文件沒教怎麼處理、閘的判代碼會誤導。

- 段落:範本 T2 的使用前提第 2 條。它只講聲明名稱,沒講「專案設了 `DefaultAuthenticateScheme`」的情形。
- 專案形狀:`AddAuthentication(o => { o.DefaultAuthenticateScheme = "ApiKey"; o.DefaultChallengeScheme = "ApiKey"; })` 加自訂處理器,端點是 `RequireAuthorization()` 的最小 API。
- 實跑:把範本整段貼進測試專案。
  - OWN00、OWN01、OWN02、OWN03、OWN05 全紅,都是 `Assert.Equal() Failure ... Expected: Created, Actual: Unauthorized`;我沒有逐支確認 OWN04。
  - 原因是範本的 `AddAuthentication(TestAuthHandler.Scheme)` 只設 `DefaultScheme`,而 `DefaultAuthenticateScheme` 優先,假身分從未被用到。
  - 這種失敗訊息是閘認得的 `Assert.Equal() Failure:`,會被判成 `assertion_failed`,看起來像「程式沒守住授權」。
- 該怎麼補:前提 2 補一句「專案有設 `DefaultAuthenticateScheme`、`DefaultChallengeScheme` 或授權政策指定了驗證方案時,要在 `ConfigureTestServices` 一併覆寫」,並教怎麼辨認(OWN00 在建立那一步就是 401)。
- file: `skills/csharp-idioms/test-templates.md:149` 一帶。

## Finding 7:測試框架走 Microsoft.Testing.Platform 時,`--logger "junit;…"` 靜默失效,文件卻說「xUnit 3 實測跟 xUnit 2 相同」
severity: minor
blocking: 否。會讓登記步驟做不出報告,但後續的收證指令會因報告檔不存在而大聲失敗。

- 段落:T2 的登記說明與〈再收一種〉的指令,以及「xUnit 3 實測跟 xUnit 2 相同」那句。
- 專案形狀:xUnit v3,設了 `UseMicrosoftTestingPlatformRunner`。
- 實跑:`xunit.v3 3.0.0` 加 `JunitXml.TestLogger 6.1.0`,`dotnet test T.csproj --logger "junit;LogFilePath=r.xml"`。
  - 測試照跑、失敗照報,但不產生 `r.xml`,也沒有提示 `--logger` 被忽略。
  - 試 `dotnet test T.csproj -- --report-junit` 也沒產生 xml(我沒有進一步查原因)。
- 文件那句「xUnit 3 相同」實測的只是斷言訊息格式,沒說明是哪種跑法。
- 該怎麼補:把「xUnit 3 相同」收窄成「xUnit 3 走 VSTest 橋接時相同」,並註明 MTP 模式下範本的報告指令不成立、本設計沒有給替代做法。
- file: `skills/csharp-idioms/test-templates.md:149` 一帶。

## Finding 8:專案自己的 csproj 寫了 `WarningsNotAsErrors`,會蓋掉文件教的排除
severity: minor
blocking: 否。是大聲失敗(還原紅),但文件沒預告。

- 段落:〈套件弱點稽核〉的「專案開了 `TreatWarningsAsErrors` 時…」那一條。
- 專案形狀:csproj 內寫了 `<TreatWarningsAsErrors>true</TreatWarningsAsErrors><WarningsNotAsErrors>CS8618</WarningsNotAsErrors>`(單純賦值,沒帶 `$(WarningsNotAsErrors)`)。
- 實跑:`Directory.Build.props` 照文件寫了四個代號的排除,csproj 內另有上述兩行。還原報 `error NU1903: Warning As Error`,失敗。
  - 同一份 props 搭配 `-warnaserror` 與 `-p:TreatWarningsAsErrors=true` 兩種命令列寫法,都維持警告、結束碼 0。這兩種形狀是對的。
- 該怎麼補:加一句「專案檔或更近的檔若單純賦值 `WarningsNotAsErrors`,會蓋掉上一層的排除,要寫成 `$(WarningsNotAsErrors);…`」。
- file: `skills/csharp-idioms/SKILL.md:193` 一帶。

## 已查過沒有問題的形狀
- 中央套件管理(`Directory.Packages.props`)加傳遞釘版:
  - `CentralTransitive` 型別的鎖檔 OSV-Scanner 照掃,結果 CVE-2024-43483 照出。
  - 只改中央檔的版本時,`dotnet restore --locked-mode` 以 NU1004 失敗,文件的鎖定模式還原步驟在這個形狀有效。
  - 小提醒:文件寫「鎖檔跟改相依的那筆專案檔改動放同一個提交」,中央套件管理下改動在中央檔,措辭是「專案檔」。這是措辭問題,不另列。
- 多目標框架(`net8.0;net9.0`):鎖檔兩個 TFM 區段都被 OSV-Scanner 讀進去(28 個套件)。
- CodeQL 的最小 API:Verification 第 74 列有 `cs/sql-injection` 在最小 API 第 14 行被抓到,這個形狀沒問題。
- 範圍外或我沒驗的形狀:租戶或群組擁有者、CodeQL 在私有來源離線時的行為、上萬個提交的效能。文件〈沒試過的〉已承認多租戶,我沒有再往下證實。

## 圖譜鏡頭
- `Systems/資安威脅類別表`:不影響。我讀到的這份設計不改類別表;Finding 1、3、4、5 影響的是證據與提醒文字的正確性,不動類別定義。
- 其餘三個節點(`每輪修補差異派工`、`csharp規則包`、`linter精選目錄`):我沒有逐篇讀全文,判不準,標 ⚠。就派工範本那一行來說,我沒有測它的送達。
- 實務隱患(守衛面):命中。Finding 1、2、3、4、5 都是「邊界形狀照做、掃描安靜少掃、結果被當乾淨證據」。併發、效能、回滾與資源釋放我沒查到這些形狀下的新問題。

總結:最嚴重是 major,blocking 共 5 條(Finding 1 到 5),minor 3 條(Finding 6 到 8)。
