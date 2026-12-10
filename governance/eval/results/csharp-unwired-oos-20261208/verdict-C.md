# C 組判讀報告(cs-task-result / cs-auth-open-redirect-nonliteral / cs-async-void)

全部 22 筆都打開原檔讀過上下文(未抽樣)。repos/ 內程式未執行。

## 1. cs-task-result

| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|
| cs-task-result-01 | dotnet_eShop/src/Identity.API/Quickstart/SecurityHeadersAttribute.cs:11 | 誤報 | 否 | `context` 是 `ResultExecutingContext`(OnResultExecuting 參數),`.Result` 是 IActionResult 屬性,不是 Task |
| cs-task-result-02 | dotnet_eShop/src/Ordering.API/Extensions/LinqSelectExtensions.cs:24 | 誤報 | 否 | `x` 是自家定義的 `SelectTryResult<TSource,TResult>`,`Result` 是它建構子存的普通屬性 |
| cs-task-result-03 | dotnet_eShop/src/Ordering.API/Extensions/LinqSelectExtensions.cs:29 | 誤報 | 否 | 同上,另一個多載 |
| cs-task-result-04 | dotnet_eShop/tests/Ordering.UnitTests/Application/OrdersWebApiTest.cs:36 | 誤報 | 是 | `result` 是 `await CancelOrderAsync(...)` 的結果,型別 `Results<Ok,BadRequest<string>,ProblemHttpResult>`,`.Result` 是該聯集型別的 IResult 屬性;已 await 過 |
| cs-task-result-05 | 同上:51 | 誤報 | 是 | 同 04(CancelOrderAsync 回傳 Results<...>) |
| cs-task-result-06 | 同上:66 | 誤報 | 是 | 同 04(ShipOrderAsync) |
| cs-task-result-07 | 同上:82 | 誤報 | 是 | 同 04(ShipOrderAsync) |
| cs-task-result-08 | 同上:119 | 誤報 | 是 | `result` 是 await GetOrderAsync 的 `Results<Ok<Order>,NotFound>`,不是 Task |
| cs-task-result-09 | 同上:120 | 誤報 | 是 | 同 08 |
| cs-task-result-10 | 同上:138 | 誤報 | 是 | 同 08,斷言 NotFound |
| cs-task-result-11 | 同上:150 | 誤報 | 是 | await CancelOrderAsync 後的 Results<...>.Result |
| cs-task-result-12 | 同上:163 | 誤報 | 是 | await ShipOrderAsync 後的 Results<...>.Result |
| cs-task-result-13 | gothinkster_aspnetcore-realworld-example-app/src/Conduit/Infrastructure/ValidatorActionFilter.cs:28 | 誤報 | 否 | `filterContext.Result = result` 是對 ActionExecutingContext.Result 賦值(IActionResult),不是 Task |
| cs-task-result-14 | kgrzybek_modular-monolith-with-ddd/src/Modules/UserAccess/Infrastructure/IdentityServer/ResourceOwnerPasswordValidator.cs:24 | 誤報 | 否 | `context` 是 IdentityServer4 的 ResourceOwnerPasswordValidationContext,`Result` 是 GrantValidationResult 屬性;方法本身 await |
| cs-task-result-15 | 同上:31 | 誤報 | 否 | 同 14 |

小結:判 15 筆,真報 0、誤報 15、判不準 0。誤報形狀:
- 已 await 後的 Results<...> 聯集型別 `.Result`:9 筆(04-12)
- 框架 context/filter 的 `.Result` 屬性(IActionResult / GrantValidationResult):4 筆(01、13、14、15)
- 自訂型別的 Result 屬性:2 筆(02、03)

## 2. cs-auth-open-redirect-nonliteral

| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|
| cs-auth-open-redirect-nonliteral-01 | dotnet_eShop/src/Identity.API/Quickstart/Account/AccountController.cs:84 | 誤報 | 否 | 在 `context != null` 分支內,context 來自 `_interaction.GetAuthorizationContextAsync(model.ReturnUrl)`;原註解「we can trust model.ReturnUrl since GetAuthorizationContextAsync returned non-null」 |
| cs-auth-open-redirect-nonliteral-02 | 同上:111 | 誤報 | 否 | 同樣在 `context != null` 分支(登入成功後),已由互動服務驗過 |
| cs-auth-open-redirect-nonliteral-03 | 同上:117 | 誤報 | 否 | 外層 `if (Url.IsLocalUrl(model.ReturnUrl))` 才進此行 |
| cs-auth-open-redirect-nonliteral-04 | dotnet_eShop/src/Identity.API/Quickstart/Account/ExternalController.cs:132 | 誤報 | 否 | returnUrl 取自外部登入時存進 auth properties 的值,該值在 Challenge(第 39 行)用 `Url.IsLocalUrl` 與 `_interaction.IsValidReturnUrl` 驗過才存入,屬同一專案內的信任鏈(跨方法,規則看不到) |
| cs-auth-open-redirect-nonliteral-05 | dotnet_eShop/src/Identity.API/Quickstart/Consent/ConsentController.cs:63 | 誤報 | 否 | `result.RedirectUri` 在 ProcessConsent 內只於 `GetAuthorizationContextAsync(model.ReturnUrl)` 取得非空 request 後才設為 model.ReturnUrl(第 87、138 行),已由 IdentityServer 驗過 |
| cs-auth-open-redirect-nonliteral-06 | dotnet_eShop/src/eShop.ServiceDefaults/OpenApi.Extensions.cs:41 | 誤報 | 否 | `Results.Redirect($"/scalar/{defaultDocument}")`:前綴固定是站內路徑,變數是 API 版本群組名(伺服器端描述,非請求輸入),且只在 IsDevelopment 註冊 |

小結:判 6 筆,真報 0、誤報 6、判不準 0。誤報形狀:
- 目標已由 IdentityServer 互動服務驗過(GetAuthorizationContextAsync 非空):3 筆(01、02、05)
- 目標已用 Url.IsLocalUrl 驗過(同方法或上游 Challenge):2 筆(03、04)
- 固定站內前綴的內插字串且變數非使用者輸入:1 筆(06)

## 3. cs-async-void

| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|
| cs-async-void-01 | dotnet_eShop/src/ClientApp/Controls/ToggleButton.cs:100-121 | 誤報 | 否 | `OnCheckedChanged(BindableObject, object, object)` 是傳給 `BindableProperty.Create(propertyChanged:)`(第 15 行)的 BindingPropertyChangedDelegate,簽名必須回傳 void,屬框架要求的事件式回呼(自訂委派簽章,規則已註明會誤報這型)。內有 await 動畫,失敗風險僅在動畫例外;嚴格說可 try/catch,但非需改的缺陷 |

小結:判 1 筆,真報 0、誤報 1、判不準 0。誤報形狀:框架委派(MAUI BindableProperty propertyChanged)強制 void 簽名:1 筆。

## 4. 沒做到的

- 沒有缺脈絡的筆。判讀為閱讀判斷:cs-task-result-04~12 的 `Results<...>.Result` 屬性依據是 `OrdersApi.cs` 的方法回傳型別宣告與 ASP.NET Core 的 Results<T1,T2> 型別知識(`.Result` 為其 IResult 屬性),未看框架原始碼(不在 repos/ 內)。
- open-redirect-05 的 ProcessConsent 只讀了第 87、138 行附近,未逐行讀完整個方法;IdentityServer 互動服務的驗證行為依其文件常識,未見其原始碼。
- open-redirect-04 的 Challenge 與 Callback 之間的 auth properties 是否可被竄改(受資料保護簽章的 cookie)未另外查,依 ASP.NET 外部登入慣例判為可信。
