# C# 資安檢查與個資寫法(csharp-idioms 的參考檔)

接資安檢查、跑掃描、寫端點的回應與請求型別、寫記錄之前讀。掃描的完整指令與排查在同資料夾的 `security-scans.md`,相依掃描、秘密掃描、CodeQL 的硬規則在 `SKILL.md`。

## 目錄

- 資安檢查怎麼接
  - 資安分析器配方
  - 套件弱點稽核
  - 資安自寫規則
- 個資與外洩
  - 回應不多給欄位
  - 請求不直接綁實體
  - 記錄檔遮罩
  - 常見的坑
  - 誠實講的天花板

## 資安檢查怎麼接

### 資安分析器配方

資安檢查裡真正會擋的是要建置的 Roslyn 分析器,走 `SKILL.md`〈檢查閘接法〉那支 `lint-project.json`(推送前只擋這次新增的告警)。接法與接的時候要知道的事([[Projects/CSharp資安靜態檢查_計劃]] 範圍 1):

- 開內建的安全規則:在 `Directory.Build.props` 或專案檔加 `<AnalysisModeSecurity>All</AnalysisModeSecurity>`(SDK 內建,不用加套件)。
- `SonarAnalyzer.CSharp` 不要用:Sonar 的授權(SSAL)不准把它的輸出交給 AI 解讀,而 lumos 的流程就是 AI 讀告警(https://www.sonarsource.com/license/ssal/)。`SecurityCodeScan` 不建議使用:最新版是 2022 年 9 月,之後四年沒有發版(2026-12-08 查)。已經裝了的不必急著移除;要移除就單獨一筆提交,審查時對照移除前後的告警數——拿掉分析器時閘不擋也沒有提醒(見下面「同一批改動」那一條)。
- 宣告照 `SKILL.md`〈檢查閘接法〉的範本:`.lumos/lint-project.json` 寫 `{"cs": ["{LUMOS} dotnet-sarif --project <專案檔> --out-dir {LINT_SARIF_DIR}"]}`。`ErrorLog` 不用自己寫,轉接指令會掛。
- **CA5404 管什麼、不管什麼**:它只管 `TokenValidationParameters` 的 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 四個屬性設成 `false`(`ValidateLifetime` 實跑過會報並擋下,另三個照官方說明)。`RequireSignedTokens`、`ValidateIssuerSigningKey`、`RequireHttpsMetadata` 設成 `false` 沒有任何分析器告警(實跑;其中 `ValidateIssuerSigningKey` 的預設就是 `false`,不是錯法);還有哪些沒人抓,見型錄 `checks-catalog.md`〈資安涵蓋〉節的〈沒檢查的〉。
- **首次開分析器那一筆只改專案檔、單獨提交單獨推**:只改專案檔的推送整道不跑建置,存量告警不會被拿來比;開分析器的同一筆又改到舊的 `.cs` 時,舊檔原有的告警會被當成這次新增而擋下。被擋到就照訊息逐筆放行,或把改動拆成兩筆提交。
- **同一批改動加 `NoWarn` 或拿掉分析器,閘不擋、也沒有提醒**:新的壞寫法跟著被關掉的規則一起看不到,推送照過(實跑)。這是現況;關規則或拿掉分析器的改動要靠審查看專案檔的差異。
- **專案有 `TreatWarningsAsErrors` 時,把新開的規則設成警告級沒有用。** 警告級的告警照樣被當成錯誤,建置紅掉(實測:`.editorconfig` 把 CA5350 設成 `warning`,建置以 `error CA5350` 失敗、結束碼 1)。要先只提醒,把新開的那幾條逐條排除:`<WarningsNotAsErrors>$(WarningsNotAsErrors);CA5350</WarningsNotAsErrors>`(實測:加了之後回到警告、結束碼 0)。專案檔裡的寫法要帶上既有值,理由見 `security-scans.md`〈套件弱點稽核:正向對照、排查與選用寫法〉「單純賦值」那一條。
- **建置慢到逾時時,整道算沒檢查到**:閘要把改動前、現在兩版各建置一次,都算在總預算 `lint_new.budget_sec` 裡;開跑後逾時記成環境類、自動放行並記帳,不擋。開了分析器之後建置會變慢,要拿開了之後的單邊建置秒數,照 `SKILL.md`〈檢查閘接法〉的〈時間預算〉那一條重算要不要調高。放行紀錄裡看到「開跑後逾時」是沒檢查到,不是檢查過。

### 套件弱點稽核

.NET SDK 內建一道套件弱點稽核(NuGetAudit):還原套件時對照公告資料庫,用到有已知弱點的版本就出警告(代號 NU1901 到 NU1904,分別是低、中、高、嚴重)。不用裝任何東西。但預設值有洞,要自己開([[Projects/CSharp資安第三方掃描_計劃]] 範圍 1)。

- **預設只看你直接引用的套件。** 目標框架是 net9.0 以下的專案,別的套件帶進來的間接相依有公告也不報(官方說明:目標 net10.0 以上才預設看全部)。在 `Directory.Build.props` 開全部模式:

```xml
<PropertyGroup>
  <NuGetAuditMode>all</NuGetAuditMode>
</PropertyGroup>
```

- **放在離專案最近的那一份 `Directory.Build.props`。** MSBuild 從專案資料夾往上找,找到第一份就停;根目錄開了全部模式、`src/` 底下另有一份時,`src/` 裡的專案讀不到根目錄那份,而且沒有任何錯誤或警告(實測)。兩種修法在參考檔。
- **設完一定要跑正向對照;沒跑、沒跑完或沒中,都算沒看。** 讀設定值(`dotnet msbuild -getProperty:NuGetAuditMode`)不算數:稽核被關掉、門檻被調高、來源沒有公告資料時它照樣印 `all`(實測)。整段可貼上的對照區塊、怎麼讀、沒中時的排查清單在 [`security-scans.md`](security-scans.md)〈套件弱點稽核:正向對照、排查與選用寫法〉。
- **用 `lumos init --stack csharp` 從空專案開始的,推送前與雲端另有一道會擋的 `lumos vuln-scan`**(設定 `vuln_scan`)。它自己指定官方來源去查,不看這裡的設定,專案關了稽核也查得到;既有專案要自己把 `vuln_scan.gate` 設成 `block`,雲端檢查檔也要加它那一步(lumos 的 `configs/new-project/ci/csharp-starter.yml`):本機沒查到會放行,靠雲端那次擋。下面講的是還原時的稽核。
- **這樣設是只提醒、不擋。** 還原照樣成功、結束碼 0,只多一條警告。警告印在還原的輸出裡,不在編譯器的報告裡,所以推送前的新增告警閘數不到它;沒人看還原輸出就等於沒擋。
- **專案開了 `TreatWarningsAsErrors` 時,上面那句不成立:稽核警告會變成錯誤,還原直接失敗。** 低、中風險的 NU1901、NU1902 也算。開全部模式的同一筆,把四個稽核代號排除,才維持只提醒(只在 Release 開、命令列 `-warnaserror`、專案檔蓋掉排除這三種讀屬性看不到的形狀在參考檔):

```xml
<PropertyGroup>
  <WarningsNotAsErrors>$(WarningsNotAsErrors);NU1901;NU1902;NU1903;NU1904</WarningsNotAsErrors>
</PropertyGroup>
```

- **什麼時候讀參考檔**:要跑對照、或對照沒中;要讓有高風險公告時還原直接失敗(選用的「要擋」寫法);只用內部套件來源;要放行個別公告;要讀弱點清單指令的結果。

### 資安自寫規則

規則包裡另有 12 條自寫的資安規則,全部在停放級:消費專案照 `SKILL.md`〈回合結束檢查〉只宣告 `sgconfig.yml` 時不會載到它們,回合結束與推送前都不擋。它們只看寫法的形狀、分不出對錯的情形多(授權掛在群組、最小主機自動補中介軟體、字面字串其實是設定鍵名),要量過樣本外誤報才會升級;真正會擋的資安檢查是要建置的 Roslyn 分析器(〈資安分析器配方〉的 `lint-project.json` 那條路)。

- 這 12 條:`cs-auth-read-token-no-validation`(型錄代號 SGC-6);`cs-auth-config-flag-false`(型錄代號 SGC-7);`cs-auth-cert-validation-disabled`(型錄代號 SGC-8);`cs-auth-cors-any-origin-with-credentials`(型錄代號 SGC-10);`cs-auth-addauthorization-without-fallbackpolicy`(型錄代號 SGC-11)——清單型,只列出來給人看;`cs-auth-http-endpoint-literal`(型錄代號 SGC-12);`cs-auth-tvp-literal-signing-key`(型錄代號 SGC-13);`cs-auth-signature-validator-returns-token`(型錄代號 SGC-14);`cs-auth-minimal-endpoint-without-authorization`(型錄代號 SGC-15);`cs-auth-useauthorization-without-prior-useauthentication`(型錄代號 SGC-17);`cs-auth-open-redirect-nonliteral`(型錄代號 SGC-18);`cs-auth-unsigned-token-accepted`(型錄代號 SGC-26)。各條抓什麼、已知漏與誤報、出處列在型錄 `checks-catalog.md` 的〈告警型錄〉。
- 關簽章驗證(`RequireSignedTokens = false`)沒有會擋的機檢:分析器 CA5404 不管,自寫規則只有停放級的 `cs-auth-unsigned-token-accepted` 認得。這樣設會收下完全沒簽章的權杖,另設解密金鑰也擋不住;審查看到就要求拿掉那一行。
- `ValidateIssuerSigningKey = false` 不等於關簽章驗證:它就是預設值,錯的金鑰與沒簽章的權杖照樣被擋(實跑)。

## 個資與外洩

每條外洩的路誰在顧,見 `SKILL.md`〈個資與外洩〉的對照表。這裡放寫法、好壞例與實測。

### 回應不多給欄位

- **回應用專用的輸出型別,不直接把資料表實體回出去。** 實體直接序列化,它有什麼欄位就送什麼;日後實體加一個欄位(密碼雜湊、內部備註),所有回它的端點同一天開始外流,沒有任何一行端點程式被改到。
- **輸出型別用「列出要給的」,不用「標掉不給的」。** 在實體上逐個標 `[JsonIgnore]` 是預設全給、漏標就外流;輸出型別是預設不給、漏寫只是少一欄,會有人來問。

```csharp
// 壞例:實體直接回
app.MapGet("/members/{id:int}", (int id, MemberStore store) => store.Find(id));

// 好例:輸出型別只列要給的
public record MemberResponse(int Id, string Name, string Tier)
{
    public static MemberResponse From(Member m) => new(m.Id, m.Name, m.Tier);
}
app.MapGet("/members/{id:int}", (int id, MemberStore store) =>
    store.Find(id) is { } m ? Results.Ok(MemberResponse.From(m)) : Results.NotFound());
```

實測(2026-12-08,.NET SDK 9.0.117,同一筆會員資料用 `System.Text.Json` 序列化):

```text
壞例  {"Id":7,"Name":"王小明","Email":"ming@example.com","Phone":"0912345678","NationalId":"A123456789","Tier":"gold","PasswordHash":"pbkdf2$abc"}
好例  {"Id":7,"Name":"王小明","Tier":"gold"}
```

### 請求不直接綁實體

- **請求用只列可寫欄位的輸入型別,不直接把資料表實體(或跟它同形的型別)當請求內容綁進來。** 綁實體時,實體有什麼欄位、使用者就能寫什麼:甲改自己的資料時多送一個擁有者欄位,這一筆就變成別人的;多送角色或價格欄位同理。程式裡沒有任何危險寫法,掃描工具看不出來。
- **擁有者、角色、價格、狀態這類欄位一律由伺服器填**(從登入身分或既有資料來),不從請求讀。
- 這是微軟最小 API 教程與 OWASP API 安全十大風險 2023 第三項的建議(用輸入型別;不要自動把使用者的輸入綁進內部物件)。

```csharp
// 壞例:請求綁跟實體同形的型別,擁有者欄位跟著進來
public record NoteBody(string Text, string? OwnerId);
g.MapPut("{id:int}", (int id, NoteBody input, ClaimsPrincipal user, NoteStore store) =>
{
    if (store.Find(id) is not { } n || n.OwnerId != Uid(user)) return Results.NotFound();
    store.Set(n with { Text = input.Text, OwnerId = input.OwnerId ?? n.OwnerId });
    return Results.NoContent();
});

// 好例:輸入型別只列可寫的欄位,擁有者不在裡面
public record NoteInput(string Text);
g.MapPut("{id:int}", (int id, NoteInput input, ClaimsPrincipal user, NoteStore store) =>
{
    if (store.Find(id) is not { } n || n.OwnerId != Uid(user)) return Results.NotFound();
    store.Set(n with { Text = input.Text });
    return Results.NoContent();
});
```

實測(2026-12-08,.NET SDK 9.0.117,最小 API 小專案加測試範本 T2):壞例的寫法下(擁有者比對還在),範本的 OWN00 到 OWN04 五支全綠,只有 OWN05 紅;換成好例,六支全綠。**T2 前五支合格不代表欄位層級的授權過關**;OWN05 也只驗擁有者那一個欄位,角色、價格這類欄位要專案照樣自己加。

### 記錄檔遮罩

- **個資欄位標資料分類,記錄走產生器寫法。** 官方套件 `Microsoft.Extensions.Compliance.Redaction`(遮罩)加 `Microsoft.Extensions.Telemetry`(讓記錄器認得分類)。分類是一個專案自訂的屬性,標在型別的屬性或記錄方法的參數上;記錄方法用 `[LoggerMessage]` 產生。
- **兩處設定都要開**:記錄那邊 `EnableRedaction()`,服務那邊 `AddRedaction(...)` 指定每種分類用哪個遮罩器。沒指定的分類用預設的清空遮罩器(官方原文:「The `ErasingRedactor` is the default fallback redactor. If no redactor is configured for a data classification then the data will be erased.」)。

```csharp
public static class PrivacyTaxonomy
{
    public static string Name => "Privacy";
    public static DataClassification Pii => new(Name, nameof(Pii));
}

public sealed class PiiAttribute : DataClassificationAttribute
{
    public PiiAttribute() : base(PrivacyTaxonomy.Pii) { }
}

public record Member(
    int Id,
    [property: Pii] string Name,
    [property: Pii] string Email,
    [property: Pii] string Phone,
    [property: Pii] string NationalId,
    string Tier,
    string PasswordHash);

public static partial class Log
{
    [LoggerMessage(LogLevel.Information, "會員登入 {Email}")]
    public static partial void MemberSignedIn(this ILogger logger, [Pii] string email);

    [LoggerMessage(LogLevel.Information, "讀到會員 {Id} {Name} {Tier}")]
    public static partial void MemberLoaded(this ILogger logger, int id, [Pii] string name, string tier);

    // 壞例用:把整個物件攤開記
    [LoggerMessage(LogLevel.Information, "讀到會員(整個物件)")]
    public static partial void MemberLoadedWhole(this ILogger logger, [LogProperties] Member member);
}

// 啟動時
services.AddLogging(b => b.EnableRedaction());
services.AddRedaction(r => r.SetRedactor<StarRedactor>(new DataClassificationSet(PrivacyTaxonomy.Pii)));
```

`StarRedactor` 是專案要自己寫的,套件沒附(只照抄上面那段會編不過):繼承 `Redactor`,`GetRedactedLength` 回固定長度 3、`Redact` 把三顆星寫進目的緩衝區並回 3。

```csharp
// 壞例:一般的記錄寫法——遮罩開了也管不到
log.LogInformation("會員登入 {Email}", member.Email);
// 壞例:產生器寫法,但把整個物件攤開——沒標分類的密碼雜湊照印
log.MemberLoadedWhole(member);

// 好例:產生器寫法,逐個參數明列、個資參數帶分類
log.MemberSignedIn(member.Email);
log.MemberLoaded(member.Id, member.Name, member.Tier);
```

實測(2026-12-08,.NET SDK 9.0.117;`Microsoft.Extensions.Compliance.Redaction` 9.10.0、`Microsoft.Extensions.Telemetry` 9.10.0;記錄輸出用 JSON 格式的主控台,遮罩器是自己寫的、一律換成三顆星):

- **開了遮罩,產生器寫法、逐個參數明列**(好例):訊息是 `會員登入 ***` 與 `讀到會員 7 *** gold`,結構化欄位 `"Email":"***"`、`"Name":"***"`;記錄裡沒有密碼雜湊。
- **開了遮罩,一般寫法**:訊息與結構化欄位都是原文 `ming@example.com`。**遮罩對一般的記錄呼叫沒有作用。**
- **沒開遮罩,產生器寫法**:標了分類的值沒有印出來——訊息變成 `會員登入 (null)`,狀態裡寫 `Email=<omitted> ([Privacy:Pii])`。忘了開的方向是不印,不是照印。
- **沒標分類的欄位照印**(整個物件攤開的那個壞例):四個標了分類的欄位都是 `***`,但密碼雜湊沒標分類,開不開遮罩都原文印出 `"member.PasswordHash":"pbkdf2$abc"`。
- **在那個欄位標 `[LogPropertyIgnore]`,攤開的寫法就不印它**(實測)。但物件日後加的新欄位仍然是預設照印,所以好例用的是逐個參數明列。

### 常見的坑

- **以為開了遮罩就全部安全。** 遮罩只認「產生器寫法加分類」這一條路;專案裡既有的一般記錄呼叫、字串內插拼出來的訊息、例外訊息裡帶的個資,它都看不到。上面第二筆實測就是這個。
- **`[LogProperties]` 把整個物件攤開記,沒標分類的欄位照印。** 這是預設全給;物件日後加欄位,記錄就多印一欄。敏感型別照上面的好例逐個參數明列;一定要攤開時,每個欄位都要標分類或標 `[LogPropertyIgnore]`。
- **預設的清空遮罩器把值換成空字串**(官方原文:「replaces any input with an empty string」)。排查時分不出「本來就空」與「被遮掉」;要看得出來就自己指定遮罩器:固定記號;要能對帳時用**帶鑰匙的雜湊**(官方的 `SetHmacRedactor`,`Key` 與 `KeyId` 必填,鑰匙放秘密管理、不進原始碼;這裡沒實跑)。**不要用不帶鑰匙的雜湊**(SHA-256 之類):手機、身分證字號這種範圍小的值,整個範圍算一遍就對得回原文,等於沒遮。
- **輸出型別漏一層。** 外層用了輸出型別,裡面的巢狀屬性還是實體(會員回應裡帶整個地址實體),內層照樣全給。
- **個資不放網址路徑與查詢字串。** 信箱、身分證字號、電話放在網址裡(`/members?email=…`)時,框架的請求記錄、反向代理與 CDN 的存取記錄、瀏覽器歷史都會原文記下,這些都不經過上面的遮罩(弱點分類 CWE-598)。實測(`dotnet new web`,.NET SDK 9.0.117):`Microsoft.AspNetCore` 這一類的記錄層級是 `Information` 時,框架自己印一行 `Request starting HTTP/1.1 GET http://127.0.0.1:5077/?email=ming@example.com&nid=A123456789`,完整網址原文。範本附的 `appsettings.json` 把這一類設成 `Warning`,那時這一行不印——但別的環境的設定、前面的代理不歸這一支設定檔管。個資放請求內容,查詢用不透明的編號。
- **不開 EF Core 的敏感資料記錄。** `EnableSensitiveDataLogging()` 會把查詢參數的值(也就是使用者的資料)寫進記錄與例外訊息;官方說明只該在開發時開。正式環境會走到的程式路徑不要呼叫它(這一條照官方文件,這裡沒實跑)。
- **錯誤回應是另一條路。** 例外訊息、模型驗證錯誤把輸入原樣回給對方,或開發用的錯誤頁在正式環境沒關,個資與內部結構從這裡出去;這條不經過輸出型別。

### 誠實講的天花板

- **這一節沒有能當證據的機檢。** 有沒有直接回實體、有沒有用一般寫法記個資,工具鏈沒有接任何分析器;靠審查的人照這一節看,與專案自己的測試。可用 CodeQL 的專案,查詢組裡有一支 `cs/exposure-of-sensitive-information` 會報「名字像個資的變數寫進記錄」,但它只認變數與方法的名字(實測:參數 `email` 報、物件屬性 `m.Phone` 不報),只能當線索,不能當「記錄檔沒有個資」的證據。而且資安席只在風險分級判成高的代碼審才派(見 lumos-code-loop);其餘的推送,沒有哪個審查席會被要求照這一節看。有沒有現成的分析器能抓「端點回傳型別是資料表實體」,沒查。
- **官方文件沒有明寫遮罩只管產生器寫法。** 文件唯一的記錄範例是 `[LoggerMessage]` 加分類參數,沒有一句話說一般寫法不受保護;「不受保護」是這裡實跑量到的,只在上面那兩個套件版本驗過。
- **遮罩管不到框架自己寫的記錄。** 它只作用在你的程式用產生器寫法記的那幾行。ASP.NET Core 的請求記錄是框架自己寫的,網址裡的個資原文照印(〈常見的坑〉那一條實測)。HTTP 用戶端記錄、送去 OpenTelemetry 的記錄各自會不會遮,沒驗過;那些有各自的設定。遮罩那幾筆實測本身是主控台小程式,不是真的網站。
- **只管程式碼這一層。** 資料庫欄位加密、備份、誰能讀正式環境的記錄檔、外洩之後的通報流程都不在這裡。
- **分類標不標靠人。** 沒有東西檢查「這個欄位是個資卻沒標」。
