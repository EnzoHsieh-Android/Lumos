severity: major

已讀無 finding 的節:摘要、白話、為什麼、撤除清單、回退、已裁定、要人裁、舊否決比對、S1 到 S6、S19、S22。S19 的設計我讀過 `_alert_read` 與 `_load_rule_dirs`,沒找到失敗後仍噴 traceback 的路徑。

severity: major
SGC-10 的 `AllowAnyOrigin().AllowCredentials()` 那一支,偵測的是框架啟動就會拒絕的程式碼。
引句:「任何來源都允許又帶憑證的 CORS 設定會被跨站偽造請求利用」
- 位置:範圍 2、附錄 B2 的 SGC-10 訊息、型錄「抓什麼」欄。
- 問題:訊息寫「會被跨站偽造請求利用」,型錄把 `AllowAnyOrigin` 和 `SetIsOriginAllowed(x => true)` 並列。但 `AllowAnyOrigin()` 配 `AllowCredentials()` 在 `CorsPolicyBuilder.Build()` 就丟 `InvalidOperationException`,這種程式碼上不了線。真正有洞的只有 `SetIsOriginAllowed(_ => true)` 那一支。
- 後果:每一處 `AllowAnyOrigin` 命中都是「不可能存在的漏洞」。升級線(判到 10 處、誤報一成以下)若把這類命中當真陽性,量出來的數字是假的。
- 佐證:我在臨時專案實跑:
  - `AllowAnyOrigin+AllowCredentials` 丟 `InvalidOperationException: The CORS protocol does not allow specifying a wildcard (any) origin and credentials at the same time`。
  - `WithOrigins("*")+AllowCredentials` 同樣丟。
  - `SetIsOriginAllowed(_=>true)+AllowCredentials` 正常建起來。
- 另外 `SetIsOriginAllowed((origin) => true)` 用括號的 lambda 規則沒中,型錄「已知漏」只列了區塊 lambda。
- blocking: 是,不改的話實作者會把一條不可能成立的漏洞寫成已驗證的檢查依據。

severity: major
SGC-7 的 `HttpOnly` 依據 CA5396 搬錯了範圍,附錄 C 又把 CA5382、CA5383 講成會抓 SameSite。
引句:「Cookie 關 `Secure`、`SameSite` 設成 None(分析器 CA5382、CA5383 開了會報」
- 位置:附錄 B 的 SGC-7 依據欄、型錄 SGC-7 出處欄、範圍 4 總表「誰抓」欄、附錄 C 末段。
- 問題一:CA5396 只管 `System.Web.HttpCookie.HttpOnly`,也就是舊的 ASP.NET Framework。規則抓的是 ASP.NET Core 的 `CookieBuilder.HttpOnly = false`,CA5396 不涵蓋。總表若照寫「HttpOnly:CA5396 抓」就是錯的。
- 問題二:CA5382、CA5383 只看 `IResponseCookies.Append` 搭配 `CookieOptions.Secure`,而且目前只看內部類別 `ResponseCookies`。兩條都不涉及 SameSite,附錄 C 這句後半是錯的。
  - Cookie 驗證設定的 `options.Cookie.SecurePolicy` 也不在涵蓋範圍。
- 問題三:這兩處違反計劃自己範圍 4 的規矩(只核過代號與標題的寫「可能,沒實跑」)。
- 佐證:
  - https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5396
  - https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5382
  - https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5383
- 對照:CA5404 那條跟計劃一致(只管四個屬性)。ASP0001 只管 `UseAuthorization` 排在 `UseRouting` 前面,「SGC-16 不入包」的理由成立。
- blocking: 是,〈沒檢查的〉清單會讓使用者誤以為這些寫法有分析器擋。

severity: minor
SGC-15 抓不到串接 `.WithName(...)`、`.WithTags(...)` 之類的端點,壞例沒有這種形狀。
引句:「SGC-15(授權掛群組或後備政策)、SGC-17(最小主機自動補)是天生誤報」
- 位置:範圍 2 的 SGC-15 規則、S2 預期值表。
- 問題:規則要求 `MapGet` 那個呼叫的「直接父節點」是 expression_statement。後面一接別的呼叫鏈,`MapGet` 的父節點就變成 member_access,規則整個不中。
- 佐證:`app.MapGet("/t", () => 1).WithName("x");` 與 `app.MapGet("/h", ...).WithTags("t");` 都沒命中。壞例只有裸的 `MapGet`。
- 型錄只寫「漏:後面接了別的鏈式呼叫」,是已知限制,所以我只給 minor。後果是真實專案多半會串 `.WithName/.WithOpenApi`,這條規則在量樣本外時會接近 0 命中。計劃的升級量測會因此看不到它。
- blocking: 否,停放級、不擋人,而且型錄有誠實寫漏。

severity: minor
型錄「已知漏與誤報」欄有一處寫錯、數處漏列。
引句:「當只有 `UseAuthorization()` 時 應 命中一次」
- SGC-17 那列寫「漏:`UseAuthentication` 寫在後面(順序反了)」。實跑這種寫法會被命中:
  - 臨時探針 `app.UseAuthorization(); app.UseAuthentication();` 被報在 `UseAuthorization` 那行。
  - 壞例 `Startup.cs` 本身的 `UseRouting` 後只有 `UseAuthorization` 也是靠同一機制命中。
  - 所以這句講反了。
  - 真正的漏是 `app.UseRouting().UseAuthorization()` 鏈式寫法(`[\w\.]*` 跨不過 `()`)。
- 實跑另外發現的漏或誤報,型錄沒列:
  - SGC-8:匿名委派 `delegate { return true; }` 沒中,型錄只列「區塊 lambda」。
  - SGC-13:`new(...)` 目標型別推斷、`Microsoft.IdentityModel.Tokens.SymmetricSecurityKey` 全名寫法、`$"{x}abc"` 內插字串都沒中。`Environment.GetEnvironmentVariable("JWT_KEY")` 會誤報,跟設定鍵名是同一類。
  - SGC-18:`new RedirectResult(u)` 沒中;`Redirect("/x?u=" + u)` 以固定的站內路徑開頭,卻被報。
  - SGC-6:任何叫 `ReadToken` 的方法都會中,例如詞法分析器的 `lexer.ReadToken()`。型錄的誤報欄只寫「權杖已被驗證過」。
- blocking: 否,文件精度。

severity: minor
範圍 8、S20 的 `--format sarif` 釘擋不到同族的其他改法。
引句:「範本命令切詞後 `--format` 的下一個詞恰好是 `sarif`」
- 位置:範圍 8、S20、〈實務隱患〉。
- 問題:`_lint_wt_allow` 另外放行 `--json`(含 `--json=值`)和重複的 `--format`。實跑 ast-grep 0.51.2:
  - `--format sarif --json` 報 `cannot be used with '--json'`。
  - 兩個 `--format` 報 `cannot be used multiple times`。
  - 兩種都直接失敗,回合結束照樣變成「沒檢查到、自動放行」。
- S20 只釘「`--format` 後一個詞是 `sarif`」,這兩種改法釘照綠。
- 建議:釘要加「命令裡沒有 `--json`、`--format` 恰好一個」,或在〈實務隱患〉明寫擋不到。
- blocking: 否,釘的範圍只比宣稱窄。

守衛面逐類結論:
- **併發**:無,不加寫入點。
- **效能與資源釋放**:無。規則包只多 11 條,共用自檢 `_alert_scan` 掃樣本沒有新資源。
- **回滾**:無,撤除清單逐檔列得清楚。
- **升級後擋停**:SGC-10 的 `AllowAnyOrigin` 支和 SGC-15 的串接漏,會讓升級線量到不準的數字,見上面兩條 finding。
- **自檢與測試釘會不會放過壞規則**:自檢不看「規則抓的是不是真漏洞」,只看形狀、壞例命中、好例不命中。SGC-10 的 `AllowAnyOrigin` 壞例、SGC-17 的型錄寫反,自檢都放得過。

牽連節點逐條判:
- `bound-tests-gate`、`design-loop`、`guard-kill`、`lumos-cli-lifecycle`、`slim-install-安裝器`、`slim-uninstall-一行卸載`:不影響。設計只加文件、規則檔、樣本和測試期望,不碰 `_secev_*` 判定、`_lint_wt_allow`、各合約綁的測試或 CLAUDE.md 注入。唯一接觸點是 `governance/anchor-baseline.json`,而範圍 2 到 9 已寫要 `anchor approve`。
- `csharp規則包`、`kotlin規則包`:計劃要改的內容跟它們一致。範圍 7 的選填參數 `errors` 預設不傳,Kotlin 整套自檢行為不變。我讀 `load_rules` 與 `alert_load_rules` 的呼叫端確認過。
- `安全證據閘`、`linter精選目錄`、`資安威脅類別表`:不影響。

總結:最嚴重是 major,blocking 共 2 條(SGC-10 的 `AllowAnyOrigin` 判定、CA5396/CA5382/5383 的涵蓋範圍誤述)。
