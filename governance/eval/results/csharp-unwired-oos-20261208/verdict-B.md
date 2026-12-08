# C# 未接線規則 B 組逐筆判讀

## cs-auth-read-token-no-validation
| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|

| cs-auth-read-token-no-validation-01 | fullstackhero_dotnet-starter-kit/src/Modules/Identity/Modules.Identity/Features/v1/Tokens/RefreshToken/RefreshTokenCommandHandler.cs:76 | 誤報 | 否 | 刷新流程先用 ValidateRefreshTokenAsync 驗過 refresh token 才走到這;ReadJwtToken 讀的 access token 只拿來比對 subject,不一致才拒絕(只會更嚴),解析失敗只記 debug 並退回只靠 refresh token 驗證。過期的 access token 在刷新場景本來就會來,不能要求驗有效期 |
| cs-auth-read-token-no-validation-02 | fullstackhero_dotnet-starter-kit/src/Tests/Identity.Tests/Services/TokenServiceTests.cs:68 | 誤報 | 是 | 私有輔助 ReadToken(),單元測試解讀被測的 TokenService 自己簽出的權杖來斷言內容 |
| cs-auth-read-token-no-validation-03 | fullstackhero_dotnet-starter-kit/src/Tests/Identity.Tests/Services/TokenServiceTests.cs:111 | 誤報 | 是 | 呼叫上面的輔助,讀 service.IssueAsync 剛簽出的 token 斷言 Issuer/Audiences |
| cs-auth-read-token-no-validation-04 | fullstackhero_dotnet-starter-kit/src/Tests/Identity.Tests/Services/TokenServiceTests.cs:254 | 誤報 | 是 | 同上,讀 IssueAccessOnlyAsync 剛簽出的 token 斷言 NameIdentifier |
| cs-auth-read-token-no-validation-05 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Authentication/TokenExpiryTests.cs:116 | 誤報 | 是 | 整合測試取得根管理員 token 後讀 ValidTo 斷言到期時間範圍,目的就是檢查內容而非授信 |
| cs-auth-read-token-no-validation-06 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Authentication/TokenExpiryTests.cs:129 | 誤報 | 是 | 測試讀原 token 以便與刷新後的 token 比較過期時間 |
| cs-auth-read-token-no-validation-07 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Authentication/TokenExpiryTests.cs:144 | 誤報 | 是 | 讀刷新端點回傳的新 token 斷言 ValidTo 夠新 |
| cs-auth-read-token-no-validation-08 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Authentication/TokenExpiryTests.cs:177 | 誤報 | 是 | 測試自己用 handler.CreateToken 造 token 再讀回,驗近到期判斷邏輯 |
| cs-auth-read-token-no-validation-09 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Authentication/TokenGenerationTests.cs:87 | 誤報 | 是 | 讀自家簽發 token 斷言 Issuer/Audiences |
| cs-auth-read-token-no-validation-10 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Impersonation/ImpersonationTests.cs:115 | 誤報 | 是 | 斷言冒充 token 帶 act_sub/act_tenant 宣告,是檢查內容 |
| cs-auth-read-token-no-validation-11 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Impersonation/ImpersonationTests.cs:296 | 誤報 | 是 | 斷言結束冒充後還原的 token 不含 act_sub |
| cs-auth-read-token-no-validation-12 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Impersonation/ImpersonationTests.cs:618 | 誤報 | 是 | 取 jti 去對授權紀錄,測試取值用 |
| cs-auth-read-token-no-validation-13 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Impersonation/ImpersonationTests.cs:640 | 誤報 | 是 | 取兩個 token 的 jti 斷言不同 |
| cs-auth-read-token-no-validation-14 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Impersonation/ImpersonationTests.cs:641 | 誤報 | 是 | 同 13 |
| cs-auth-read-token-no-validation-15 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Impersonation/ImpersonationTests.cs:660 | 誤報 | 是 | 取要撤銷那個 token 的 jti 找授權紀錄 |
| cs-auth-read-token-no-validation-16 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Impersonation/ImpersonationTests.cs:758 | 誤報 | 是 | 取 jti 找 grantId |
| cs-auth-read-token-no-validation-17 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Impersonation/ImpersonationTests.cs:832 | 誤報 | 是 | 測試輔助 ReadSubject 取 subject |
| cs-auth-read-token-no-validation-18 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Tests/Multitenancy/TenantHeaderOverrideTests.cs:101 | 誤報 | 是 | 測試取根管理員的 userId 去清權限快取 |

### 小結
抽樣 18/18(全判)。真報 0、誤報 18、判不準 0。誤報形狀:
- 測試讀自家剛簽出的 token 斷言內容:17 筆(全在 src/Tests/ 下)。
- 正式碼刷新流程已先驗 refresh token,access token 只做輔助比對 subject:1 筆(01)。

## cs-auth-tvp-literal-signing-key
| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|

| cs-auth-tvp-literal-signing-key-01 | fullstackhero_dotnet-starter-kit/src/Tests/Identity.Tests/Handlers/RefreshTokenCommandHandlerTests.cs:302 | 誤報 | 是 | 在測試輔助 CreateValidJwtToken 內,字面值 "test-signing-key-that-is-at-least-32-bytes-long" 是明顯的測試假金鑰,產 token 給 mock 用 |
| cs-auth-tvp-literal-signing-key-02 | gothinkster_aspnetcore-realworld-example-app/tests/Conduit.IntegrationTests/Features/Users/SigningKeyTests.cs:87 | 誤報 | 是 | 測試刻意用另一把假金鑰偽造 token,斷言驗證失敗回 401(上面 forged 變數,Assert.False(Succeeded)),字面值就是情境所需 |

### 小結
抽樣 2/2。真報 0、誤報 2、判不準 0。誤報形狀:測試程式內的假金鑰(2 筆)。正式碼沒有命中。

## cs-auth-config-flag-false
| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|

| cs-auth-config-flag-false-01 | dotnet_eShop/src/WebApp/Extensions/Extensions.cs:82 | 真報 | 否 | AddOpenIdConnect 內無條件 RequireHttpsMetadata=false,不在 IsDevelopment 之類分支;旁邊還有 ClientSecret="secret" 字面值,Authority 來自 IdentityUrl(AppHost 注入)。是示範專案,但搬到正式環境就會關掉 metadata 的 HTTPS 檢查 |
| cs-auth-config-flag-false-02 | dotnet_eShop/src/WebhookClient/Extensions/Extensions.cs:58 | 真報 | 否 | 同上,無條件關閉,ClientSecret="secret" |
| cs-auth-config-flag-false-03 | dotnet_eShop/src/eShop.ServiceDefaults/AuthenticationExtensions.cs:39 | 真報 | 否 | 共用的 AddJwtBearer 設定無條件 RequireHttpsMetadata=false(#if DEBUG 只包 ValidIssuers 那段,不包這行);註解的 Identity:Url 範例就是 http://identity,同函式還關 ValidateAudience。多半會被要求改成依環境開關 |
| cs-auth-config-flag-false-04 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Middleware.Tests/Infrastructure/MiddlewareWebApplicationFactory.cs:226 | 誤報 | 是 | 測試的 WebApplicationFactory 用 PostConfigure 覆寫 JwtBearerOptions,正式的 ConfigureJwtBearerOptions.cs:54 是 RequireHttpsMetadata = true |
| cs-auth-config-flag-false-05 | fullstackhero_dotnet-starter-kit/src/Tests/Integration.Tests/Infrastructure/FshWebApplicationFactory.cs:248 | 誤報 | 是 | 同 04,測試工廠覆寫,正式設定為 true |
| cs-auth-config-flag-false-06 | kgrzybek_modular-monolith-with-ddd/src/Modules/UserAccess/Infrastructure/Configuration/Identity/IdentityConfiguration.cs:29 | 真報 | 否 | ConfigureIdentityService 由 Startup.cs:59 無條件呼叫,不分環境;Authority 寫死 http://localhost:5000,同檔用 AddDeveloperSigningCredential,明顯是示範用但沒有環境閘 |

### 小結
抽樣 6/6。真報 4、誤報 2、判不準 0。誤報形狀:測試工廠 PostConfigure 覆寫(2 筆,fullstackhero)。真報的 4 筆都是示範專案(eShop、kgrzybek)內無環境條件的關閉,屬「值得看一眼」級別,這類專案當範本被複製才有風險。

## cs-auth-cors-any-origin-with-credentials
| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|

| cs-auth-cors-any-origin-with-credentials-01 | fullstackhero_dotnet-starter-kit/src/BuildingBlocks/Web/Cors/Extensions.cs:43 | 誤報 | 否 | SetIsOriginAllowed(_ => true) 只在 settings.AllowAll 為 true 的分支;appsettings.json 與 appsettings.Production.json 的 AllowAll 皆 false,只有 appsettings.Development.json 為 true(並有註解說明為了 SignalR 帶憑證不能用 *)。注意 CorsOptions.cs 屬性預設是 true,但 IsCorsEnabled 讀設定預設 false,未設時不一致,是小風險 |

### 小結
抽樣 1/1。真報 0、誤報 1、判不準 0。誤報形狀:僅開發環境設定開啟的放行分支(1 筆);附註:類別預設 AllowAll=true 若部署漏設會變寬,可另看一眼。

## cs-auth-http-endpoint-literal
| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|

| cs-auth-http-endpoint-literal-01 | kgrzybek_modular-monolith-with-ddd/src/Modules/UserAccess/Infrastructure/Configuration/Identity/IdentityConfiguration.cs:27 | 誤報 | 否 | http://localhost:5000 是本機開發網址(規則註解已列為已知誤報),與專案 launchSettings 的 applicationUrl 一致,且是自己同一程序內的 IdentityServer;問題主體(關 RequireHttpsMetadata)已由 flag-false-06 抓到。但寫死在程式碼內、不可設定,算次要缺點 |

### 小結
抽樣 1/1。真報 0、誤報 1、判不準 0。誤報形狀:本機 localhost 網址(1 筆)。

## 沒做到的
- 全部 28 筆都打開讀過命中位置上下文;沒有判不準。
- 沒有部署設定可查:eShop 與 kgrzybek 是否會被當正式環境用只能從程式推斷(判真報的依據是無環境閘,而非實際部署)。
- cors-01:沒查正式部署是否真的設 Production 環境或覆寫 AllowAll,只看了倉內三份 appsettings。
- read-token-01:沒追 ValidateRefreshTokenAsync 的實作內部,只依方法名與後續使用判定它驗過 refresh token。
