severity: major

## Finding 1:共用自檢會靜默跳過讀得到卻抓不到 `id:` 的規則檔,範圍 7 改的就是這支函式
severity: major
blocking: 是。不改的話,範圍 7 修了讀檔失敗,卻留著更危險的「讀得到、被靜默跳過」,而且那支檔可能在接閘級。
引句:「`_load_rule_dirs` 加選填參數 `errors`(預設 `None`)。有傳清單時」

- 計劃位置:範圍 7 改法二、〈實測〉九。
- 問題:`_load_rule_dirs` 用 `^id:\s*(\S+)` 找規則。找不到就 `continue`,不報任何問題。
- 實跑 1:在 `rules/`(接閘級)放 `cs-zz-bom.yml`,內容是 UTF-8 BOM 加首行 `id: cs-zz-bom`,`severity: error`,沒有 `ignores`、型錄列、樣本。
- 實跑 2:同一處放 `cs-zz-space.yml`,首行是 `id : cs-zz-space`。
- 結果:共用自檢輸出「告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)」,結束碼 0。
- 同一份設定的 `ast-grep scan -c configs/ast-grep/csharp/sgconfig.yml` 照樣載入兩條,印出 `error[cs-zz-bom]` 和 `error[cs-zz-space]`。
- 後果:一條會擋人的規則可以完全繞過自檢所有守衛,包括 `ignores`、檔名等於 id、嚴重度對目錄、型錄列、樣本。
- BOM 是 Windows 編輯器的常見產物,C# 消費專案很容易遇到。
- 另一個樣本:空檔或只有註解的 `.yml` 放進 `rules-unwired/`,自檢一樣通過。
- 建議:在範圍 7 的同一處,把「有 `.yml` 檔卻沒抓到 `id:`」也當成一筆問題,例如 `規則檔沒讀到 id`。這跟 `errors` 清單用同一個出口。
- 補充:BOM 加 `id:` 首行的檔如果在規則包裡已有型錄列,自檢會紅。但訊息是「規則檔裡沒有 `cs-auth-config-flag-false`」,檔明明在。這會誤導 AI 去找不存在的檔。
- file: `configs/ast-grep/kotlin-android/check.py:74-97`(`_load_rule_dirs`)

## Finding 2:`_alert_read` 的 `OSError` 新分支蓋不到「檔存在但上層目錄讀不了」,而且「不在」的訊息說錯原因
severity: minor
blocking: 否。結束碼仍是 1,只是訊息講錯。
引句:「`_alert_read` 多接 `OSError`(`PermissionError` 是它的子類)」

- 計劃位置:範圍 7 改法一。
- 輸入 A:`--catalog` 指到一個目錄(檔名叫 `checks-catalog.md` 的資料夾)。結果訊息是「型錄檔不在」。
- 輸入 B:`--catalog` 指到壞掉的符號連結。結果同樣是「型錄檔不在」,這個符合原意。
- 輸入 C:檔案存在,但上層目錄權限 000。Python 3.14 的 `Path.is_file()` 回 False,`read_text` 卻會丟 `PermissionError`。
- 輸入 C 的結果:會落在「檔不在」,新增的 `OSError` 分支蓋不到,訊息說檔不在,實際是檔在、讀不了。
- 輸入 A 也是同樣的誤報原因。
- 建議:把 `is_file()` 先檢查改成用 `try: read_text` 一次接 `FileNotFoundError`、`IsADirectoryError`、`OSError`、`UnicodeDecodeError`,各給對的訊息。
- 反面確認:型錄是空檔時回「找不到〈告警型錄〉節」,結束碼 1,正確。技能文件是空檔時會逐條報缺標註,也是紅的。
- file: `configs/ast-grep/kotlin-android/check.py:2539-2547`

## Finding 3:`MSG_MAX` 邊界對「跳脫引號」的算法跟 ast-grep 實際輸出的訊息不一致
severity: minor
blocking: 否。只會讓自檢比實際更嚴,不會漏報。
引句:「訊息字數(共用自檢讀到的整句,Python `len`)41 到 87 字」

- 輸入:雙引號 YAML 訊息,內含 55 組 `\"`。ast-grep 實際印出的訊息是 69 個字元。
- 結果:自檢報「message 125 字,超過 120」,因為它數的是原始 YAML 文字,把反斜線也算進去。
- 其他邊界都正常:剛好 120 字通過,121 字紅;60 個 emoji 加前後綴(超過 62 個 UTF-16 單位)按碼點算,通過。
- 建議:先判斷是不是雙引號或單引號 YAML 純量並反跳脫,再量長度。做不到就在 `message_problems` 的註解寫明「算的是 YAML 原文字數」。
- file: `configs/ast-grep/kotlin-android/check.py:2056`

## Finding 4:規則檔頭與型錄的「已知漏」清單不完整,有具體壞寫法靜默漏掉
severity: minor
blocking: 否。11 條全部停放級,不擋人。但「已知漏」是讓讀的人判斷零命中代表什麼的唯一依據,漏列的會被當成「查過沒有」。
引句:「11 條的 `rule:` 跟工作九量過樣本外的原型解析後相同」

我對每條規則造了變形,只列規則檔頭和型錄沒寫的。

| 規則 | 輸入 | 結果 |
|---|---|---|
| SGC-13 | `new Microsoft.IdentityModel.Tokens.SymmetricSecurityKey(Encoding.UTF8.GetBytes("abcdefabcdef"))`(全名) | 0 命中。正規式 `^new\s+SymmetricSecurityKey` 要求開頭就是類名。 |
| SGC-13 | `SymmetricSecurityKey b = new(Encoding.UTF8.GetBytes("abcdefabcdef"))`(目標型別 `new(...)`) | 0 命中 |
| SGC-13 | `GetBytes($"abcdef{x}")`(內插字串) | 0 命中。檔頭只列逐字與原始字串。 |
| SGC-14 | `tvp.SignatureValidator = (t, p) => new Microsoft.IdentityModel.JsonWebTokens.JsonWebToken(t)` | 0 命中 |
| SGC-14 | `tvp.SignatureValidator = (t, p) => new(t)` | 0 命中 |
| SGC-12 | `o.Authority = @"http://idp"` | 0 命中 |
| SGC-12 | `o.Authority = "HTTP://idp"` | 0 命中 |
| SGC-12 | `o.Authority = cfg["Authority"] ?? "http://idp"`(`??` 後備) | 0 命中。這是最常見的「讀設定、寫死後備」寫法。 |
| SGC-8 | `h.ServerCertificateCustomValidationCallback = delegate { return true; };`(匿名方法) | 0 命中。檔頭只寫「具名方法或區塊 lambda」。 |
| SGC-8 | `h.ServerCertificateCustomValidationCallback = (m, c, ch, e) => (true)`、`=> !false` | 0 命中(次要) |
| SGC-17 | `app.UseRouting().UseAuthorization();`(鏈式,前面沒有 `UseAuthentication`) | 0 命中。內層是 `invocation_expression`,外層語句的文字雖含 `UseAuthorization`,但要求「前面沒有含 `UseAuthentication` 的語句」。實際沒中的原因,我沒再逐步追查。 |
| SGC-17 | `var other = builder2.Build(); other.UseAuthentication(); app.UseAuthorization();`(別的 app 變數) | 0 命中。規則不比對變數。 |
| SGC-17 | `if (env.IsProduction()) { app.UseAuthentication(); } app.UseAuthorization();` | 0 命中。條件式註冊也算「前面有」。檔頭只提「順序反了」。 |
| SGC-15 | `app.MapGet("/connect/Authorize", () => 1)`、`app.MapGet("/y", AuthorizeHelper.Handle)` | 0 命中。判斷是對整個呼叫文字做子字串比對,路由字串或處理方法名含 `Authorize` 就算有授權。檔頭只提群組與鏈式。 |
| SGC-15 | handler 本體含 `await a.AuthorizeAsync(...)` | 0 命中。這種用命令式授權的端點可說是合理,但規則文字寫的是「沒有字樣」。 |
| SGC-15 | `_ = app.MapGet(...)`(丟棄指定) | 0 命中。檔頭只寫「存進變數」。 |
| SGC-10 | `p.WithOrigins("*").AllowCredentials()` | 0 命中(檔頭已寫「來源清單從設定讀出」,但字面 `"*"` 沒寫) |

- 另有不在檔頭的誤報:SGC-18 的 `Redirect(@"/home")`、`Redirect("/home", true)` 會中。原因是正規式要求單一個 `"..."` 引數,逐字字串或多引數都落到「非字面」。
- 另一個 SGC-18 誤報輸入是 `Redirect(u: "x")`,具名引數用字面也會中。
- 檔頭也只寫「`Response.Redirect` 以外自己寫 Location 標頭」。`new RedirectResult(u)` 與 `RedirectPreserveMethod(u)` 都是 0 命中,沒列。
- SGC-6 另有誤報:`lexer.ReadToken()` 與 `sqlParser.ReadToken()`(分詞器)會中,因為只比方法名。檔頭只說誤報是「權杖已被驗過」。
- 建議:這一版「規則本體不動」的前提不變,只把上面的輸入補進各規則檔頭和型錄「漏」欄,並可各留一支好例或壞例當證據。
- file: `configs/ast-grep/csharp/rules-unwired/`(補丁內的 11 支規則檔)、`skills/csharp-idioms/checks-catalog.md`(SGC-6 到 SGC-18 的「漏」欄)

## Finding 5:規則的升級量測只量誤報,對漏報零約束,零命中可能被讀成「安全」
severity: minor
blocking: 否。目前全部停放,沒有東西依賴它。
引句:「升級線跟規則包同一條:樣本外判到 10 處以上、誤報一成以下才升(裁定)。」

- 計劃位置:範圍 2「升級線」、〈撤除清單〉機制 2。
- 問題:升級條件只寫「判到 10 處以上、誤報一成以下」。Finding 4 的任一寫法被漏,規則仍可能達標並升級。
- 後果:升到接閘級後,回合結束只掃改動檔。一條只認某一種寫法的規則,在多寫法的程式碼庫裡零命中,AI 與人都會把它讀成「沒有這個問題」。
- 建議:升級時要求樣本內「已知漏」清單每項至少一支壞例,證明漏報是被明講的。
- file: 無程式碼對應,屬設計層。

## 已讀、無 finding
- 範圍 1、3、4、5。〈實測〉二到五是 dotnet 與資安證據閘的陳述,不在我這個鏡頭,我沒重跑。
- 範圍 8(`--format sarif` 釘):邊界上我沒找到新漏洞。範本必須恰好一條命令,斷言又針對切詞後的值,現有測試結構夠承載。
- 範圍 9:作者自己已寫明「同子句接反話」擋不到,沒有新增。
- 「`ignores` 只用檔名」、`#if/#else` 兩側、CRLF、BOM(在 `.cs` 檔)、`partial`、檔案範圍命名空間:實跑都與預期一致。
  - 例如 `#if DEBUG ... #else ... #endif` 兩側的 `ReadJwtToken`、`MapGet` 都被掃到。
  - BOM 加 CRLF 的 `.cs` 檔,`UseAuthorization()` 與 `MapGet` 都命中。

## 實務隱患(逐類)
- 守衛面(邊界寫法靜默漏報、自檢該紅不紅):命中。即 Finding 1,以及 Finding 4 與 5。
- 併發:無。單人、依序操作,並在派工詞範圍外。
- 效能:無。我造的小樣本沒有量到問題,也沒做大型輸入量測。
- 資源釋放:無。規則檔與樣本讀取都是整檔 `read_text`,沒有長期握著的資源。
- 回滾路徑:範圍 7 的 `errors` 預設 `None`,不傳時行為與現況相同,可用還原函式簽名回退。我沒發現新問題。

## 計劃牽連節點逐條判定
- `Systems/bound-tests-gate`(★INVARIANT★ 綁定測試逐支真跑):不影響。這份設計只新增測試與改 `t_csharp_idioms_stop_recipe_allowed` 的斷言,沒動閘本身。
- `Systems/lumos-cli-lifecycle`、`Systems/slim-install-安裝器`、`Systems/slim-uninstall-一行卸載`、`Systems/guard-kill`:不影響。這些節點的合約講 CLAUDE.md 注入、卸載、`guard kill` 的結束碼,計劃沒碰它們的程式。
- `anchor-baseline.json`:計劃改 `scripts/test_lumos.py`,撤除也要 `anchor approve`,計劃已寫明。這個重簽我沒驗,但看不出會破壞節點宣稱的行為。

總結:最嚴重的是 major,共 1 條 blocking(Finding 1)。其餘 4 條是 minor,blocking: 否。
