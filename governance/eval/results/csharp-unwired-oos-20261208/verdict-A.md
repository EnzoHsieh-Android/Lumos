# 判讀報告 group-A

判讀方式:每筆打開命中檔,並讀同專案的 Program.cs、Startup.cs、群組定義、擴充方法。

## 規則一 cs-auth-minimal-endpoint-without-authorization

| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|
| cs-auth-minimal-endpoint-without-authorization-01 | dotnet_eShop/src/Ordering.API/Apis/OrdersApi.cs:12 | 誤報 | 否 | line 8 是 app.MapGroup("api/orders"),Ordering.API/Program.cs:21-22 對 MapOrdersApiV1() 回傳的群組呼叫 .RequireAuthorization(),整組端點受保護 |
| cs-auth-minimal-endpoint-without-authorization-02 | dotnet_eShop/src/Ordering.API/Apis/OrdersApi.cs:13 | 誤報 | 否 | 同上,群組層級已掛 RequireAuthorization |
| cs-auth-minimal-endpoint-without-authorization-03 | dotnet_eShop/src/WebhookClient/Endpoints/WebhookEndpoints.cs:16 | 誤報 | 否 | WebhookClient Program.cs 沒有任何授權設定;/check 是供 Webhooks.API 回呼驗證的刻意公開端點,改用 X-eshop-whtoken 標頭比對 token(設定 ValidateToken) |
| cs-auth-minimal-endpoint-without-authorization-04 | dotnet_eShop/src/WebhookClient/Endpoints/WebhookEndpoints.cs:31 | 誤報 | 否 | /webhook-received 是外部 webhook 接收端,刻意不走登入,以共享 token 標頭驗證(ValidateToken 預設可為 false,屬設定問題而非漏掛授權) |
| cs-auth-minimal-endpoint-without-authorization-05 | dotnet_eShop/src/Webhooks.API/Apis/WebHooksApi.cs:20 | 誤報 | 否 | line 11 MapGroup("/api/webhooks"),Webhooks.API/Program.cs:20-21 對 MapWebHooksApiV1() 接 .RequireAuthorization() |
| cs-auth-minimal-endpoint-without-authorization-06 | fullstackhero_dotnet-starter-kit/src/Modules/Multitenancy/Modules.Multitenancy/MultitenancyModule.cs:235 | 誤報 | 否 | 命中的是 ChangeTenantActivationEndpoint.Map(group) 這種靜態擴充方法呼叫,不是端點本身;方法內的 MapXxx 已串 .RequirePermission(Tenants.Update)。RequirePermission 只掛 metadata,但 JwtAuthenticationExtensions.cs 把 DefaultPolicy 與 FallbackPolicy 都設成權限政策,實際會評估 |
| cs-auth-minimal-endpoint-without-authorization-07 | fullstackhero_dotnet-starter-kit/src/Modules/Multitenancy/Modules.Multitenancy/MultitenancyModule.cs:237 | 誤報 | 否 | 命中的是 RenewTenantEndpoint.Map(group) 這種靜態擴充方法呼叫,不是端點本身;方法內的 MapXxx 已串 .RequirePermission(UpgradeSubscription)。RequirePermission 只掛 metadata,但 JwtAuthenticationExtensions.cs 把 DefaultPolicy 與 FallbackPolicy 都設成權限政策,實際會評估 |
| cs-auth-minimal-endpoint-without-authorization-08 | fullstackhero_dotnet-starter-kit/src/Modules/Multitenancy/Modules.Multitenancy/MultitenancyModule.cs:239 | 誤報 | 否 | 命中的是 CreateTenantEndpoint.Map(group) 這種靜態擴充方法呼叫,不是端點本身;方法內的 MapXxx 已串 .RequirePermission(Tenants.Create)。RequirePermission 只掛 metadata,但 JwtAuthenticationExtensions.cs 把 DefaultPolicy 與 FallbackPolicy 都設成權限政策,實際會評估 |
| cs-auth-minimal-endpoint-without-authorization-09 | fullstackhero_dotnet-starter-kit/src/Modules/Multitenancy/Modules.Multitenancy/MultitenancyModule.cs:241 | 誤報 | 否 | 命中的是 GetMyTenantStatusEndpoint.Map(group) 這種靜態擴充方法呼叫,不是端點本身;方法內的 MapXxx 已串 .RequireAuthorization()。RequirePermission 只掛 metadata,但 JwtAuthenticationExtensions.cs 把 DefaultPolicy 與 FallbackPolicy 都設成權限政策,實際會評估 |
| cs-auth-minimal-endpoint-without-authorization-10 | fullstackhero_dotnet-starter-kit/src/Modules/Multitenancy/Modules.Multitenancy/MultitenancyModule.cs:242 | 誤報 | 否 | 命中的是 GetTenantProvisioningStatusEndpoint.Map(group) 這種靜態擴充方法呼叫,不是端點本身;方法內的 MapXxx 已串 .RequirePermission(Tenants.View)。RequirePermission 只掛 metadata,但 JwtAuthenticationExtensions.cs 把 DefaultPolicy 與 FallbackPolicy 都設成權限政策,實際會評估 |
| cs-auth-minimal-endpoint-without-authorization-11 | fullstackhero_dotnet-starter-kit/src/Modules/Multitenancy/Modules.Multitenancy/MultitenancyModule.cs:243 | 誤報 | 否 | 命中的是 RetryTenantProvisioningEndpoint.Map(group) 這種靜態擴充方法呼叫,不是端點本身;方法內的 MapXxx 已串 .RequirePermission(Tenants.Update)。RequirePermission 只掛 metadata,但 JwtAuthenticationExtensions.cs 把 DefaultPolicy 與 FallbackPolicy 都設成權限政策,實際會評估 |
| cs-auth-minimal-endpoint-without-authorization-12 | fullstackhero_dotnet-starter-kit/src/Modules/Multitenancy/Modules.Multitenancy/MultitenancyModule.cs:247 | 誤報 | 否 | 命中的是 GetTenantThemeEndpoint.Map(group) 這種靜態擴充方法呼叫,不是端點本身;方法內的 MapXxx 已串 .RequirePermission(ViewTheme)。RequirePermission 只掛 metadata,但 JwtAuthenticationExtensions.cs 把 DefaultPolicy 與 FallbackPolicy 都設成權限政策,實際會評估 |
| cs-auth-minimal-endpoint-without-authorization-13 | fullstackhero_dotnet-starter-kit/src/Modules/Multitenancy/Modules.Multitenancy/MultitenancyModule.cs:248 | 誤報 | 否 | 命中的是 UpdateTenantThemeEndpoint.Map(group) 這種靜態擴充方法呼叫,不是端點本身;方法內的 MapXxx 已串 .RequirePermission(UpdateTheme)。RequirePermission 只掛 metadata,但 JwtAuthenticationExtensions.cs 把 DefaultPolicy 與 FallbackPolicy 都設成權限政策,實際會評估 |
| cs-auth-minimal-endpoint-without-authorization-14 | jasontaylordev_CleanArchitecture/src/Web/Endpoints/TodoItems.cs:15 | 誤報 | 否 | Map 方法第一行 groupBuilder.RequireAuthorization() 已對整個群組掛授權(同檔 line 13/11);群組由 WebApplicationExtensions.MapEndpoints 建立並傳入 |
| cs-auth-minimal-endpoint-without-authorization-15 | jasontaylordev_CleanArchitecture/src/Web/Endpoints/TodoItems.cs:16 | 誤報 | 否 | Map 方法第一行 groupBuilder.RequireAuthorization() 已對整個群組掛授權(同檔 line 13/11);群組由 WebApplicationExtensions.MapEndpoints 建立並傳入 |
| cs-auth-minimal-endpoint-without-authorization-16 | jasontaylordev_CleanArchitecture/src/Web/Endpoints/TodoItems.cs:18 | 誤報 | 否 | Map 方法第一行 groupBuilder.RequireAuthorization() 已對整個群組掛授權(同檔 line 13/11);群組由 WebApplicationExtensions.MapEndpoints 建立並傳入 |
| cs-auth-minimal-endpoint-without-authorization-17 | jasontaylordev_CleanArchitecture/src/Web/Endpoints/TodoLists.cs:15 | 誤報 | 否 | Map 方法第一行 groupBuilder.RequireAuthorization() 已對整個群組掛授權(同檔 line 13/11);群組由 WebApplicationExtensions.MapEndpoints 建立並傳入 |
| cs-auth-minimal-endpoint-without-authorization-18 | jasontaylordev_CleanArchitecture/src/Web/Endpoints/TodoLists.cs:17 | 誤報 | 否 | Map 方法第一行 groupBuilder.RequireAuthorization() 已對整個群組掛授權(同檔 line 13/11);群組由 WebApplicationExtensions.MapEndpoints 建立並傳入 |
| cs-auth-minimal-endpoint-without-authorization-19 | jasontaylordev_CleanArchitecture/src/Web/Endpoints/TodoLists.cs:18 | 誤報 | 否 | Map 方法第一行 groupBuilder.RequireAuthorization() 已對整個群組掛授權(同檔 line 13/11);群組由 WebApplicationExtensions.MapEndpoints 建立並傳入 |
| cs-auth-minimal-endpoint-without-authorization-20 | jasontaylordev_CleanArchitecture/tests/Application.UnitTests/Common/Mappings/MappingTests.cs:43 | 誤報 | 是 | _mapper.Map(instance, source, destination) 是 AutoMapper 物件對映,不是路由端點,且在單元測試內 |

### 小結
抽樣 20 筆(全判):真報 0、誤報 20、判不準 0。誤報形狀:
- 授權掛在 MapGroup 回傳的群組上(eShop 3 筆、CleanArchitecture 6 筆):9 筆。
- 靜態擴充方法 `XxxEndpoint.Map(group)` 被當端點,授權寫在方法內 RequirePermission:8 筆(fullstackhero)。
- 刻意公開的 webhook 接收端,以 token 標頭驗證:2 筆(eShop WebhookClient)。
- 同名物件對映 _mapper.Map(測試):1 筆。

## 規則二 cs-auth-addauthorization-without-fallbackpolicy

| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|
| cs-auth-addauthorization-without-fallbackpolicy-01 | dotnet_eShop/src/WebApp/Extensions/Extensions.cs:65 | 誤報 | 否 | WebApp 是 Blazor 站,需授權的頁面逐頁寫 @attribute [Authorize](Orders、Checkout、CartPage、LogIn),首頁與商品目錄刻意公開;設後備政策會讓公開頁也要登入 |
| cs-auth-addauthorization-without-fallbackpolicy-02 | dotnet_eShop/src/WebhookClient/Extensions/Extensions.cs:34 | 誤報 | 否 | 只有 LogIn.razor 標 [Authorize];/webhook-received 與 /check 必須公開讓外部呼叫,後備政策反而會壞掉 |
| cs-auth-addauthorization-without-fallbackpolicy-03 | dotnet_eShop/src/eShop.ServiceDefaults/AuthenticationExtensions.cs:52 | 誤報 | 否 | 共用 JWT 設定;Ordering.API 與 Webhooks.API 對整個群組 RequireAuthorization,Basket 的 gRPC 有明確 [AllowAnonymous] 標註,每個端點都明講,符合規則允許的「確認每個端點都明講」 |
| cs-auth-addauthorization-without-fallbackpolicy-04 | fullstackhero_dotnet-starter-kit/src/Modules/Identity/Modules.Identity/Authorization/Jwt/JwtAuthenticationExtensions.cs:25 | 誤報 | 否 | line 25 的 AddAuthorizationBuilder().AddRequiredPermissionPolicy() 那一節沒有,但 27-40 行緊接的 services.AddAuthorization(options => … options.FallbackPolicy = …) 設了後備政策(規則已知的「另一個語句」誤報) |
| cs-auth-addauthorization-without-fallbackpolicy-05 | gothinkster_aspnetcore-realworld-example-app/src/Conduit/Program.cs:70 | 誤報 | 否 | 需登入的 action 逐一標 [Authorize(AuthenticationSchemes=…)](Articles、Comments、Favorites、Followers、User 控制器);文章列表、登入、註冊依 RealWorld 規格刻意公開,後備政策會破壞規格 |
| cs-auth-addauthorization-without-fallbackpolicy-06 | jasontaylordev_CleanArchitecture/src/Infrastructure/DependencyInjection.cs:55 | 誤報 | 否 | Web 端 Todo、Weather 群組都 RequireAuthorization;Users.cs 的 MapIdentityApi(登入、註冊)須公開,Logout 另明寫 RequireAuthorization;每個端點都明講。這是範本專案,使用者自行擴充時才可能需要後備政策 |
| cs-auth-addauthorization-without-fallbackpolicy-07 | jasontaylordev_CleanArchitecture/src/Infrastructure/DependencyInjection.cs:70 | 誤報 | 否 | 同 06,是 #if 另一分支(非 API-only)的同款註冊 |
| cs-auth-addauthorization-without-fallbackpolicy-08 | kgrzybek_modular-monolith-with-ddd/src/API/CompanyName.MyMeetings.API/Startup.cs:70 | 誤報 | 否 | 授權走自訂 HasPermission 屬性與政策,控制器方法逐一標 [HasPermission(...)] 或 [NoPermissionRequired]/[AllowAnonymous](Modules/UserAccess、Payments),另有 AuthorizationChecker.cs 檢查每個方法必須二選一,等於專案自建的後備機制 |

### 小結
抽樣 8 筆(全判):真報 0、誤報 8、判不準 0。誤報形狀:
- 專案刻意逐頁、逐端點、逐群組明寫授權,同時有必須公開的端點(eShop 3、Conduit 1、CleanArchitecture 2、kgrzybek 1 自建檢查器):7 筆。
- 後備政策在隔壁語句設定(fullstackhero):1 筆。
- 此規則為清單型(info),本組全部是「看完不會改」的類型;若要提高精準度,宜只在專案有任一端點未標授權時才報。

## 規則三 cs-auth-useauthorization-without-prior-useauthentication

| id | 檔案:行 | 判定 | 測試路徑 | 理由 |
|---|---|---|---|---|
| cs-auth-useauthorization-without-prior-useauthentication-01 | dotnet_eShop/src/Identity.API/Program.cs:53 | 誤報 | 否 | line 52 app.UseIdentityServer() 在 UseAuthorization 前;UseIdentityServer 內部會加入驗證中介軟體(IdentityServer 的標準做法);Identity.API 控制器靠 cookie 驗證 [Authorize]。註:這是我依 IdentityServer 的已知行為判斷,未能讀到套件原始碼 |
| cs-auth-useauthorization-without-prior-useauthentication-02 | kgrzybek_modular-monolith-with-ddd/src/API/CompanyName.MyMeetings.API/Startup.cs:121 | 誤報 | 否 | line 118 的 // app.UseAuthentication() 被註解掉,但 line 104 app.AddIdentityService() 的本體(UserAccess/Infrastructure/Configuration/Identity/IdentityConfiguration.cs:37)是 app.UseIdentityServer(),它帶入驗證;另外授權政策 AddAuthenticationSchemes("Bearer") 讓授權中介軟體自行做驗證。這是認證註冊包在擴充方法裡的已知誤報。註:同樣依 IdentityServer 已知行為,未讀套件原始碼 |

### 小結
抽樣 2 筆(全判):真報 0、誤報 2、判不準 0。誤報形狀:
- UseIdentityServer() 隱含驗證中介軟體(其中 kgrzybek 那筆 UseIdentityServer 包在自家擴充方法裡):2 筆。
- kgrzybek 的註解掉 UseAuthentication 值得人看一眼,但實際不構成漏洞。

## 沒做到的
- 規則三兩筆對 UseIdentityServer() 隱含 UseAuthentication 的判斷,依 Duende/IdentityServer 的已知行為,repos 內沒有該套件原始碼可驗證。
- 規則一 03/04 的 WebhookClient 端點是否在部署時實際開 ValidateToken 取決於設定值,未查部署設定。
- 規則二 08(kgrzybek)的 AuthorizationChecker 是否真的每個控制器方法都強制,我只讀到其中的 NoPermissionRequired 判斷,沒有逐一核對所有控制器。
- 規則一 06-13 的 RequirePermission 只掛 metadata,是否真被評估,我靠 JwtAuthenticationExtensions 的 DefaultPolicy/FallbackPolicy 與整合測試註解推斷,未讀 RequiredPermission 政策處理器本體。
