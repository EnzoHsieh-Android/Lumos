severity: major

審查範圍:逐節讀完 r2-snapshot.md,把現行規則包補丁套到臨時複本上,用本機 ast-grep 0.51.2 實跑。複本與樣本已按指示刪除。

**已核對、沒問題的**
- CA5404 官方頁(https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5404)的 Cause 只列 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 四個屬性。附錄 F 與範圍 1 的寫法一致。
- `_secev_cov_sarif` 的行為與〈實測〉六的描述相符。這個函式要求至少一筆 `invocations`、每筆 `executionSuccessful is True`、且 `toolExecutionNotifications` 沒有 error 級。
- `_SECEV_ITEM_KEYS` 沒有 `limitations`;`calibration_representative` 在 `_SECEV_JUDGMENTS`,且 `_SECEV_JUDGMENT_FORMATS` 把它對到 `sarif`。範圍 5 的講法對得上。
- 範圍 8 的 `--format` 釘:`--filter` 帶不存在的規則 id 時 ast-grep 結束碼 3 並報錯,不是靜默通過。
- `--globs` 改寫沒有讓明給的檔案被略過。同族改法在這兩條路上沒有新漏。
- 各節沒有其他 finding。

**Finding 1:規則檔副檔名 `.yaml` 的繞過已實跑確認,範圍 7 改法三沒蓋到**

severity: major
blocking: 是。範圍 7 改法三的理由是「掃描工具照載、自檢看不到」。實跑證明 `.yaml` 屬於同一類,依字面實作會留下一條可以繞過全部守衛的路。

- 範圍 7 改法三的理由是:有檔被掃描工具載入、自檢卻讀不到規則,規則就能繞過自檢的每一道檢查。
- 〈實務隱患〉把 `.yaml` 列為補完後仍看不到的,並註明「沒實跑」。我實跑了。
- 我把一份規則複製成 `configs/ast-grep/csharp/rules/cs-yaml-ext.yaml`,用接閘設定 `sgconfig.yml` 掃。ast-grep 照樣載入,並命中 A.cs 第 4 行(`cs-yaml-ext`)。
- 自檢的 `_load_rule_dirs` 只 `glob("*.yml")`,所以這條會擋人的規則完全不經過 `ignores`、檔名等於 id、嚴重度、型錄列、樣本這幾道守衛。
- 改法三的「一條規則蓋四種情況」沒蓋到這一種,修法只需要在目錄裡也找 `*.yaml`。「沒實跑」這個理由現在不成立。
- file: `configs/ast-grep/kotlin-android/check.py:74`(`_load_rule_dirs`,逐檔 glob 只認 `*.yml`)
- 引句:「規則檔副檔名不是 `.yml`(例 `.yaml`)時自檢與三份設定檔載不載」

**Finding 2:SGC-8 規則折行漏報,型錄沒列**

severity: minor
blocking: 否。規則停放、不接閘。但漏報形狀沒進規則檔頭與型錄的「已知漏」,會讓升級量測誤判零命中。

- SGC-8 的規則是 `ServerCertificateCustomValidationCallback\s*=.*=>\s*true$`,`.*` 不跨行。
- 實跑:`h.ServerCertificateCustomValidationCallback =` 換行後接 `(message, cert, chain, errors) => true;` 時零命中。同一個 lambda 寫在一行或帶型別參數都會命中。
- 在 `=` 後折行是 formatter 對長行的常見輸出。規則檔頭列了八種已知漏,沒有這一種。
- 引句:「[SGC-8]伺服器憑證驗證被關掉(回呼一律回 true 或用 DangerousAcceptAny…),中間人攔得到流量」

**Finding 3:SGC-7 的訊息對 `HttpOnly = false` 的建議會誤導**

severity: minor
blocking: 否。

- 實跑:`new CookieOptions { HttpOnly = false, Secure = true }`(防偽造權杖給前端腳本讀的常見寫法,我用的樣本沿用這個形狀)被命中。
- 訊息對所有三個旗標都講「只有開發環境才關」。對 `HttpOnly` 這是錯的修法。規則檔頭的已知誤報只列了 `RequireHttpsMetadata` 開發分支。
- 引句:「把 RequireHttpsMetadata、UsePkce 或 HttpOnly 設成 false 等於關掉一道保護;改成 true,只有開發環境才關」

**Finding 4:SGC-15 把中介軟體分支與 `UseEndpoints` 內的呼叫當成最小 API 端點**

severity: minor
blocking: 否。

- 實跑:`app.Map("/admin", branch => { ... })` 的 `Map` 是中介軟體分支,不是端點,被命中,訊息卻說「最小 API 端點」。
- 同一個樣本裡,`UseEndpoints` lambda 內的 `endpoints.MapGet(...)` 也被命中。
- 規則檔頭的已知誤報只講群組與後備政策兩種。
- 引句:「這支最小 API 端點看不到授權宣告(群組或後備政策掛的看不出來)」

**Finding 5:SGC-18 建議的修法在 `HttpResponse.Redirect` 上用不了**

severity: minor
blocking: 否。

- 實跑:`context.Response.Redirect(returnUrl)` 被命中。規則比的是 `(^|\.)Redirect$`。
- 訊息要人「改用 LocalRedirect」,但 `HttpResponse`(中介軟體、Razor)上沒有這個方法。實作者拿到的是一個做不到的修法。
- 引句:「Redirect 的目的地不是字面字串,可能被帶去外站;改用 LocalRedirect,或先用 Url.IsLocalUrl 檢查」

**Finding 6:SGC-10 的尾端條件有兩種常見寫法會漏,檔頭沒列**

severity: minor
blocking: 否。

- 實跑:`p.AllowAnyMethod().AllowCredentials().SetIsOriginAllowed(_ => true).Build()` 零命中,因為最外層呼叫是 `.Build()`。
- 鏈尾再接 `SetIsOriginAllowedToAllowWildcardSubdomains()`,同樣零命中。
- 檔頭的已知漏沒列這兩種。`new CorsPolicyBuilder()...Build()` 是直接建政策的標準寫法。
- 計劃只說「鏈尾要是政策建構方法」這個條件沒有樣本守,沒提它造成的漏。
- 引句:「只認最外層呼叫、鏈尾要是政策建構方法」

**實務隱患鏡頭(守衛面)**
- 新規則全部停放、不接閘,所以多擋的風險為零。
- 漏擋的風險在自檢:Finding 1 讓一條 `.yaml` 規則放進 `rules/` 會直接擋人,自檢卻完全不經手。
- 其餘風險類(併發、效能、資源釋放、回滾)沒有新發現。範圍 7 的原型沒有引入新的程序或迴圈,回滾步驟只是還原讀檔函式。

**計劃牽連節點**
- slim-install、slim-uninstall、design-loop、lumos-cli-lifecycle、lumos-cli-read 都標為「間接相依」,並用 `governance/anchor-baseline.json` 當連結。本計劃的改動只動 `check.py`、`test_lumos.py` 和 skills 文件,不碰這些節點的合約。判不影響。
- 例外:改 `test_lumos.py` 要 `anchor approve`,計劃已寫明。

最後一行總結:最嚴重為 major,共 1 條 blocking(Finding 1)。
