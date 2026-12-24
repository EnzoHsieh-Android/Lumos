---
type: project
status: doing
created: 2026-12-24
updated: 2026-12-24
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/安全證據閘
  - Systems/kotlin規則包
  - Systems/csharp規則包
related:
  - "[[Projects/安全主張驗收閘_計劃]]"
  - "[[Projects/資安風險提問分階段_計劃]]"
  - "[[Projects/資安護欄登記手冊_計劃]]"
  - "[[Projects/Android資安與崩潰靜態檢查補齊_計劃]]"
  - "[[Projects/Android資安靜態檢查補齊第二批_計劃]]"
  - "[[Projects/CSharp資安靜態檢查_計劃]]"
---
# 資安檢查補三個缺口_計劃

> 白話:資安這塊有三個地方是「沒查卻不講」。一、專案沒登記資安護欄時,推送前那道資安證據檢查整個不判,而且一個字都不印。二、Android 的蓋畫面騙點擊、生物辨識、防截圖、裝置真偽,現成工具抓不到,也沒有題目問。三、C# 收下沒簽章的登入權杖,沒有任何檢查認得。這份把第一個改成明講,第二個補成推送前會問的題,第三個寫規則並照既有標準決定接不接。

## 需求原話

- [Q1] 使用者 2026-12-23
  > 有沒有針對這些防護的檢查
- [Q2] 使用者 2026-12-23
  > 好，照建議開新項目

## 用自己的話重述

- 目標:工具沒查到的資安風險要讓人看得到,能機械查的補上檢查;不能機械查的,碰到相關寫法時在推送前問出來。
- 要解決的問題:現在有三處沒查但看起來像通過,人以為有防護。

## 為什麼

- `_secev_evaluate` 對沒有登記痕跡的專案回「沒登記」,`_codeloop_security_step` 就回 None,放行小結對沒登記的專案一字不印。規格閘的資安那一行,計劃連到的節點沒有登記時也直接結束。
- 資安包的 TapjackingVulnerable 只在元件 id 含 enable 或 disable 時才報([[Projects/Android資安與崩潰靜態檢查補齊_計劃]] 反編譯確認),Compose 沒有元件 id。
- C# 實跑(2026-12-24,JsonWebTokenHandler 與 JwtSecurityTokenHandler 8.3.1,兩個結果一樣):`RequireSignedTokens = false` 會收下沒簽章的權杖;`ValidateIssuerSigningKey = false` 跟預設完全一樣,錯的金鑰與沒簽章都照擋。型錄把兩個寫在一起當成「關簽章驗證」,後面那個寫錯了。

PRIOR-ART: 沒檢查要跟檢查過分開講,本專案已有先例(新增告警閘沒宣告檢查工具時印一行「提醒:」,來自 [[Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過]]),照抄那個形狀。Android 四種防護照官方文件的寫法放進既有情境決策表,不新做機制。C# 規則借 Semgrep 的 `unsigned-security-token` 形狀再收窄。
RETIRE-IF: 提醒:到回頭那天有資安改動的真實專案沒有一個去登記,就撤掉推送前那一行、只留計劃階段。決策表新列:連三個月盲判都判不適用就停用那一列。C# 規則:官方分析器開始管 `RequireSignedTokens` 就刪。
REVISIT:2027-03-24 在同一批真實專案重跑唯讀量測(改動碰到幾次)並看各專案 lumos security list 有沒有登記,再看 D-61 到 D-64 的盲判結果,照 RETIRE-IF 決定去留

## 範圍

1. 沒登記資安護欄時明講「這次沒有判」與怎麼登記,只提醒、不擋。[[Systems/安全證據閘]]
2. 情境決策表補四列(生物辨識綁加密物件、蓋畫面與代點、防截圖、裝置真偽由伺服器驗),主表補三列、改寫一列。[[Systems/kotlin規則包]]
3. 新增 C# 規則 `cs-auth-unsigned-token-accepted`,放停放級,並更正型錄對 `ValidateIssuerSigningKey` 的說法。[[Systems/csharp規則包]]

## 做法

### 範圍 1:沒判要講

用詞:**護欄登記**是筆記裡一塊開頭寫 `lumos-security-v1` 的程式碼區塊;**登記節點**是含這種區塊的筆記;**候選**是登記了但還沒生效的護欄。

- 改動側怎樣算碰到:看產品程式檔的增行與刪行(拿掉 `[Authorize]` 也算),比下面五組寫法,列出全部碰到的組。
  - 資料從 `_pitfall_diff_collect` 裡收的 `changed_lines` 取,在那支函式裡算完、放進回傳的新鍵 `security_gap`,兩個回傳點都放。
  - 只看副檔名是 kt、java、cs、swift、dart、ts、tsx、js、jsx、vue、py、go、rs、php、rb 的檔。
  - 測試檔不看:`_scan_test_path`(帶專案宣告的原始碼集)判是的,加上資料夾名或檔名主幹以 Test、Tests 結尾的(C# 的 `A.Tests/`、`LoginTests.cs`,那支認不得)。只有這個提醒這樣放寬,不動 `_scan_test_path`。
  - 整行是註解的不看;行尾註解與字串照看。

| 組 | 認的寫法(分大小寫的例外另註) |
|---|---|
| 登入或權限 | `[Authorize`、`[AllowAnonymous`;`@PreAuthorize`、`@PostAuthorize`、`@Secured`、`@RolesAllowed`、`@PermitAll`;`SecurityFilterChain`;呼叫 `RequireAuthorization`、`AllowAnonymous`、`AddAuthentication`、`AddAuthorization`、`AddJwtBearer`、`UseAuthentication`、`UseAuthorization`;`TokenValidationParameters`、`BiometricPrompt`、`CredentialManager`、`LAContext`;`passport.authenticate(`、`jwt.sign(` 等四種;`login_required`、`permission_required`、`permission_classes`;呼叫 `signIn`、`logIn`、`login`、`changePassword`、`resetPassword`、`verifyPassword`、`checkPassword`、`hashPassword` 這幾個名字 |
| 付款(不分大小寫) | 識別字含 refund、stripe、PaymentIntent、chargeCard、creditCard、capturePayment、createPayment、doPayment、processPayment、payOrder、orderPay、checkoutSession、BillingClient、SKPayment,而且後面接著呼叫、成員或型別參數 |
| 個資(不分大小寫) | 整個識別字是身分證號、護照號、卡號、SSN 的英文寫法(例 `nationalId`、`passport_no`、`cardNumber`、`ssn`);生日不收 |
| 檔案上傳或下載 | `IFormFile`、`MultipartFile`、`MultipartBody`、`UploadFile`、`DownloadManager`、`multipart/form-data`、`multer(`、`PhysicalFile(`、`putObject(` 這類;呼叫 upload 或 download 開頭、接著 File、Image、Photo、Avatar、Attachment、Document、Apk 的名字 |
| 對外通知(不分大小寫) | webhook 開頭的識別字、`SmtpClient`、`MailMessage`、`JavaMailSender`、sendgrid 開頭、`nodemailer`、`smtplib`、`FirebaseMessaging`;呼叫 sendEmail、sendMail、sendSms、sendPush 開頭的名字 |

- 計劃側怎樣算碰到:正文去掉開頭欄位、反引號內文、`## 不做` 整節、寫了「已排除」的行之後,三者任一成立:既有風險面 `verify-sec-evidence` 觸發(要兩個不同的資安詞,沿用原本門檻);金流、付款、退款、扣款、payment、refund 合計出現三次以上;webhook、推播、簡訊、寄信合計出現三次以上。
- 怎樣算有登記:用 `_secinv_blocks` 認區塊。區塊寫壞也算有登記痕跡(壞掉由資安證據檢查自己擋),候選也算。改動側讀範圍終點那一版;終點是工作目錄時讀 HEAD。計劃側讀計劃所在筆記庫的工作目錄。
- 三種說法:
  1. 整個專案沒登記。
  2. 專案有登記,但這次碰到的檔裡有幾支不在任何登記節點的 `about_code`:只點名那幾支(最多三支,其餘講還有幾支);全部都在就不印。節點沒寫 `about_code` 就是一支都沒蓋到。
  3. 專案有登記,但計劃的 `lands_in`、`related` 連到的節點都沒有登記;連到的有一篇有就不印。
- 每一行都以「提醒:」開頭,因為推送前掛鉤放行時只轉印含這種字樣的行。固定兩行:第一行講沒有判、碰到哪幾組、哪支檔;第二行講怎麼登記。檔名印之前照既有的跳脫函式處理。
- 印在五個地方:
  - `lumos pitfalls <計劃> --stage 需求` 與 `--stage 驗證`
  - `lumos pitfalls <計劃>`
  - `lumos pitfalls --diff <範圍>` 的 tier 行後面
  - `lumos spec-gate <計劃>` 通過時資安那一行的位置;相依回歸沒過或風險低沒轉紅而提早結束時不印
  - `lumos code-loop check` 放行時的小結:它本來就開子程序跑 `pitfalls --diff --json`,從那份 JSON 拿 `security_gap`,不另跑一次比對。資安證據那一道判有登記(例如主線有、分支刪掉)時,不印第 1 種
- `--json`:`pitfalls --diff`、`pitfalls <計劃>`、`--stage`、`code-loop check` 都帶 `security_gap`,形狀是 `{"scope": "project" | "files" | "plan", "kinds": [組名…], "files": [檔…]}`;不用提醒時不帶這個鍵。
- 不提醒的路:推標籤(不跑風險掃描)、沒有分岔點、起點等於終點、風險掃描失敗。找不到筆記庫、git 讀不到登記狀態時也不印,不猜。
- `lumos security evidence` 沒登記時,多一行怎麼登記。

### 範圍 2:Android 四列

- 主表:ARCH-75 的標準寫法補 Compose 與 API 31 的藏覆蓋層;新增 ARCH-92(敏感畫面沒防截圖)、ARCH-93(敏感操作沒擋無障礙服務代點)、ARCH-94(裝置真偽在 App 裡自己判),三列都是語意類、走表態與盲判。
- 決策表:D-61 對 ARCH-91,D-62 對 ARCH-75、ARCH-93,D-63 對 ARCH-92,D-64 對 ARCH-94。觸發字只收這幾種防護的 API 名與密碼欄的遮罩類別 `PasswordVisualTransformation`(改到密碼欄時,沒寫防護也會被問 D-62、D-63)。

| 列 | 情境 | 標準寫法 | 不適用時 | 觸發字 |
|---|---|---|---|---|
| D-61 | 用生物辨識放行金鑰、錢包、密碼或個資 | `prompt.authenticate(info, BiometricPrompt.CryptoObject(cipher))`,成功後用解鎖的 cipher 做事 | 只當便利解鎖、後面沒有要保護的金鑰或敏感資料 → 單參數 `authenticate(info)` | BiometricPrompt、CryptoObject |
| D-62 | 登入、付款、顯示個資的畫面,別的 App 蓋上來騙點或用無障礙服務代點 | Compose:`DisposableEffect` 裡設 `LocalView.current.filterTouchesWhenObscured = true`、離開時還原;View:同一個屬性;API 31 起另可 `window.setHideOverlayWindows(true)`(要宣告權限);API 34 起敏感節點標 `isSensitiveData` 或 `ACCESSIBILITY_DATA_SENSITIVE_YES` | 畫面沒有登入、付款、授權或個資 → 不用加 | filterTouchesWhenObscured、setHideOverlayWindows、isSensitiveData、accessibilityDataSensitive、PasswordVisualTransformation |
| D-63 | 畫面顯示密碼、卡號、復原碼這類不該進截圖與最近使用清單的內容 | `window.setFlags(FLAG_SECURE, FLAG_SECURE)` 或 `addFlags`,離開畫面要清掉;Compose 對話框用 `SecureFlagPolicy.SecureOn` | 內容不敏感,或使用者需要截圖(例如取餐號碼) → 不設,寫出為什麼 | FLAG_SECURE、SecureFlagPolicy、PasswordVisualTransformation |
| D-64 | 要知道 App 或裝置是不是真的 | App 只負責拿權杖或憑證鏈、把請求雜湊或伺服器給的挑戰值綁進去,送伺服器驗;root 偵測只當風險訊號 | (無) | IntegrityManagerFactory、StandardIntegrityTokenRequest、IntegrityTokenRequest、setAttestationChallenge |

- 證據樣式:D-61 主寫認 `authenticate(` 那行有加密物件、例外認單參數;D-62、D-63 主寫認上面列的任一個設定;D-64 主寫認 `setRequestHash(`、`setNonce(`、`setAttestationChallenge(`。D-62、D-63、D-64 的例外寫「(無)」,選了交盲判看。
- 一起改:四支情境樣本、〈統計〉的列數、〈叫不出的壞寫法〉、測試總檔裡釘死的總列數;[[Projects/Android資安與崩潰靜態檢查補齊_計劃]] 那條「要不要進情境決策表」的回頭條件收掉那一半。
- 生物辨識規則 `kt-biometric-no-crypto` 維持不接閘:規則包只有「會擋」與「不接」兩種結果,提示級接上一樣會擋;要不要綁加密物件看保護的是什麼,形狀判不出。改由 D-61 每次改到生物辨識都問。
- root 偵測只在 D-64 寫「只當風險訊號」,不列成必備。

### 範圍 3:C# 規則

- 只抓物件初始化式裡的 `RequireSignedTokens = false`;同一個初始化式另有 `SignatureValidator` 或解密金鑰的不報,檔裡用 SAML 權杖型別的不報。
- 量測:形狀先在第一批語料上收窄、凍結,再撈全新的第二批(273 檔、82 個專案有命中)。扣掉 18 個掃描工具自己的規則樣本,64 個專案每個取一處逐筆看,8 處不該報(SAML 設定、自己的中介軟體驗、測試輔助碼兩處、加密外層裡的內層權杖、只給開發環境的登入兩處、另向伺服器查證),誤報 12.5%,超過一成。
- 代號 SGC-26(SGC-19 到 25 是保留號)。停放級也先備好:兩處壞例、四種好例、兩支已知漏樣本、一支已知誤報樣本。
- 一起改:資安規則條數 11 變 12 的各處文字與測試;技能文件原本寫「關簽章驗證沒有任何機檢」,改成「沒有會擋的機檢」。
- 所以放停放級,不接閘。把測試檔與同作者複製品剔掉會落到一成以下,但那是看了答案再挑母體,不採。
- `ValidateIssuerSigningKey = false` 不寫規則:它就是預設值。型錄、技能文件改寫成「不等於關簽章驗證」。

## 不做

- 不因為沒登記就擋推送;不替任何專案登記。
- root 偵測不做成必備檢查。
- 不把 `kt-biometric-no-crypto` 或 C# 新規則接上閘。
- 不寫 FLAG_SECURE 的機械規則:哪些畫面敏感要看業務,形狀判不出(沿用 [[Projects/Android資安與崩潰靜態檢查補齊_計劃]] 的理由)。
- 先指派再改屬性(`p.RequireSignedTokens = false;`)、從設定檔讀進來的值,C# 規則不抓,寫進已知漏。
- 完全沒用到任何一個觸發字的敏感畫面(例如只有一顆付款按鈕)、XML 版面、Java 檔,決策表問不到;寫進 [[Systems/kotlin規則包]] 與型錄那幾列。
- 不做「這個專案不需要登記」的關閉開關:先看會不會太吵再說。

## 驗收條款

- [S1] 當改動碰到五組敏感寫法之一而專案沒有任何資安護欄登記時,`lumos pitfalls --diff` 與 `lumos code-loop check` 的放行小結應印「資安證據檢查這次沒有判」、碰到哪一組、怎麼登記,而且離開碼與分級都不變;小結印的每一行都過得了推送前掛鉤的轉印樣式。[test:t_secgap_diff_unregistered] [scope:1]
- [S2] 當專案有登記、而這次碰到的檔有幾支不在任何登記節點的程式檔清單裡時,系統應只點名那幾支;碰到的檔都在清單裡時應不印。[test:t_secgap_diff_registered_elsewhere] [scope:1]
- [S3] 當改動只動測試檔(含 C# 的 `A.Tests/` 資料夾)、整行註解、文件,或沒碰到五組寫法時,系統應不印,`--json` 也不帶 `security_gap`。[test:t_secgap_diff_quiet] [scope:1]
- [S4] 當計劃提到敏感面而沒有登記時,`lumos pitfalls <計劃>`、`--stage 需求`、`--stage 驗證` 與 `lumos spec-gate` 應印同一句提醒;連到的節點有登記時應不印這句。[test:t_secgap_plan] [scope:1]
- [S5] 當專案沒登記時,`lumos security evidence` 應印怎麼登記,判定與離開碼不變。[test:t_secgap_evidence_howto] [scope:1]
- [S6] 當改動碰到生物辨識、密碼欄遮罩、FLAG_SECURE、Play Integrity 或金鑰證明的寫法時,推送前的情境題應列出 D-61 到 D-64 對應的那一列;標準寫法應對得上證據樣式、壞寫法應對不上。[test:t_kt_security_situation_rows] [scope:2]
- [S7] 規則 `cs-auth-unsigned-token-accepted` 應報壞例的每一處,不報好例與已知漏樣本;拿掉任何一個排除條件,應有好例被誤報。[test:t_csharp_unsigned_token_rule] [scope:3]
- [S8] 型錄與技能文件應寫明 `RequireSignedTokens = false` 只有停放級規則認得、不擋,以及 `ValidateIssuerSigningKey = false` 不等於關簽章驗證。[test:t_csharp_signing_docs_correct] [scope:3]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | C# 檔新增 `[AllowAnonymous]` 一行,專案沒有登記;另一次改成刪掉 `[Authorize]` 一行 | 兩支指令兩次都印「資安證據檢查這次沒有判」與「登入或權限」;離開碼 0;tier 跟提醒加進去之前一樣;`--json` 的 scope 是 project | 派工原文「明講」「先只提示不擋」 |
| S2 | 登記節點的程式檔清單有 `src/A.cs`;只改 A、只改 B、兩支一起改 | 只改 A 不印;另兩種都只點名 `src/B.cs` | 派工原文「或那個入口沒有」 |
| S3 | `src/A.Tests/LoginTests.cs` 加 `[Authorize]`;註解行加 `signIn(`;一般程式行;`birthday` | 都不印 | 觸發語不要寫太寬 |
| S4 | 計劃寫了登入與權限,連到沒登記的節點;再換成連到有登記的節點 | 前者四個入口都印;後者都不印 | 派工原文「改動或計劃」 |
| S5 | 沒有圍欄的專案 | 印手冊位置;離開碼 0 | 派工原文「怎麼登記」 |
| S6 | 每列一段標準寫法、一段壞寫法 | 標準寫法對得上、壞寫法對不上;每段都叫得出那一列 | 官方文件的範例寫法 |
| S7 | 壞例兩處;好例:`true`、有 `SignatureValidator`、有解密金鑰、SAML 檔 | 只報壞例兩處 | 2026-12-24 實跑與語料判讀 |
| S8 | 型錄〈告警型錄〉、〈資安涵蓋〉與技能文件 | 兩件事都寫到;不再把兩個屬性並列成關簽章驗證 | 2026-12-24 實跑 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 沒判時印一行、不擋 | 主人同意的建議;沒登記是合法狀態 | 使用者 2026-12-23:「好，照建議開新項目」;[[Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過]] |
| 改動側五組窄寫法、不比中文、不收生日 | 在 11 個真實專案各取最近 200 個提交唯讀量過,一般詞太吵 | 實測 2026-12-24:1196 個動到程式的提交,第一版詞表提醒 84 次,拿掉只中註解與字串的中文詞剩 73 次,其中 25 次是生日 |
| 付款與通知詞要三次以上 | 計劃常順口提到一次付款 | 實測 2026-12-24:三個真實專案 93 篇計劃,兩次就算有 54 篇會提醒、三次 47 篇;這幾個專案本來就在做付款 |
| 登記節點看 `about_code` | 每支檔有家已經把檔對到節點 | [[Projects/每支檔有家_計劃]] |
| 蓋畫面的防法 | `filterTouchesWhenObscured`;API 31 起可藏別人的覆蓋層;部分遮蓋沒有內建防護 | https://developer.android.com/privacy-and-security/risks/tapjacking |
| Compose 寫法 | 官方範例從 `LocalView.current` 設 | https://android-developers.googleblog.com/2025/12/enhancing-android-security-stop-malware.html |
| 無障礙代點的防法 | API 34 起的敏感資料標記 | https://developer.android.com/reference/android/view/View |
| 防截圖只問、不寫規則 | 官方建議用在敏感畫面;舊版裝置不完全可靠 | https://developer.android.com/security/fraud-prevention/activities |
| 裝置真偽由伺服器驗 | 官方說不要在同一台裝置上驗;`requestHash` 綁請求 | https://developer.android.com/privacy-and-security/security-key-attestation ;https://developer.android.com/google/play/integrity/standard |
| 生物辨識規則不升 | 不為了接上放寬標準 | [[Projects/Android資安靜態檢查補齊第二批_計劃]] |
| C# 只抓 `RequireSignedTokens` | 實跑只有它會收下沒簽章的權杖;另一個的預設就是 false | https://learn.microsoft.com/en-us/dotnet/api/microsoft.identitymodel.tokens.tokenvalidationparameters.requiresignedtokens ;https://learn.microsoft.com/en-us/dotnet/api/microsoft.identitymodel.tokens.tokenvalidationparameters.validateissuersigningkey |
| C# 規則放停放級 | 誤報 12.5%,超過一成 | 實測 2026-12-24:64 個專案各看一處,8 處誤報;[[Systems/csharp規則包]] 的升級 RULE |

## 實務隱患

- 提醒看久了會被忽略:只在碰到敏感寫法時印,固定兩行。
- 效能:沒碰到敏感面就不查登記狀態;碰到才多一次 git 搜尋。
- 觸發字認不出的寫法(自訂名稱的登入函式)不會提醒,所以句子只說「這次沒有判」,沒印不代表安全。
- 已排除:金流:不碰付款流程,只認字樣
- 已排除:對外送出:不連外部服務
- 已排除:不可逆:只加輸出、題目與不接閘的規則

## 回退

三件各一個提交,還原哪個就回到原本的行為;沒有新格式的資料。
