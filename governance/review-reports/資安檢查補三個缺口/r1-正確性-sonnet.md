severity: major

最高等級是 major。最嚴重的四處:C# 專案常見的登入呼叫不會提醒;只登記了候選護欄的專案被當成有登記而靜默;C# 規則的「解密金鑰」排除會放掉真的收無簽章權杖;Android 決策表的觸發字叫不出它要問的典型壞寫法。

## F1 登入或權限組分大小寫又只認固定名字,C#、Go、Dart 的登入改動靜默

表頭寫「分大小寫的例外另註」,登入或權限組沒有另註,所以分大小寫,而且呼叫類只認列出的名字。

下列輸入照字面都比不到,專案沒登記時一字不印:
- C# 的 `await HttpContext.SignInAsync(p)`、`_signInManager.PasswordSignInAsync(u, pw, false, false)`、`_userManager.ChangePasswordAsync(u, a, b)`、`CheckPasswordAsync`、`ResetPasswordAsync`、`hasher.HashPassword(u, pw)`。
- Go 的 `VerifyPassword(h, pw)`。
- Dart 的 `signInWithEmailAndPassword(...)`。
- C# 合併屬性列:把 `[HttpDelete, Authorize(Roles="Admin")]` 改成 `[HttpDelete]`。表上只認 `[Authorize`,這行拿掉授權也不提醒;`[HttpPost, AllowAnonymous]` 同樣漏掉。

檔案組的 `download` 開頭比對同樣沒註明不分大小寫,C# 的 `DownloadImageAsync` 也比不到。

severity: major
blocking: 是(本工具鏈主要支援的 C# 拿掉授權或改密碼時,這個提醒完全不出現)
引句:「呼叫 `signIn`、`logIn`、`login`、`changePassword`、`resetPassword`、`verifyPassword`、`checkPassword`、`hashPassword` 這幾個名字」
file: `scripts/lumos:89059`(`_pitfall_diff_collect`,比對要接在這裡)

## F2 只有候選、退役或非資安圍欄的專案算「有登記」,證據閘沒判任何東西,提醒也不印

輸入:專案唯一的圍欄是一條 `lifecycle: candidate` 的護欄,`about_code` 含 `src/Auth.cs`,這次改 `src/Auth.cs` 拿掉 `[Authorize]`。

走到的情形:
- 做法把它當有登記,檔案又在清單裡,三種說法都不印。
- 證據閘的必驗集合只收 `active` 且帶 `security` 的條目(`_secev_active_sec`)。
- 候選只列給人看、不擋。

結果是這次什麼都沒驗,也什麼都沒講。只有 `retired` 或 `concerns: ["business"]` 的圍欄結果相同。這正是本計劃要消掉的「沒查但看起來像通過」。第 2 種的判斷應只算 active 資安護欄的節點,其他情況要另講。

severity: major
blocking: 是(需求是沒判要講,這個輸入沒判也沒講)
引句:「區塊寫壞也算有登記痕跡(壞掉由資安證據檢查自己擋),候選也算。」
file: `scripts/lumos:13222`、`scripts/lumos:13710`、`skills/lumos-project-notes/commands/10-資安護欄.md:83`

## F3 「有解密金鑰就不報」放掉真的收無簽章權杖,SAML 整檔排除同樣放掉真問題

我用 .NET 9 加 8.3.1 套件實跑。`RequireSignedTokens = false`,同一個初始化式設了 `TokenDecryptionKey`,送一個 `alg:none` 的三段權杖:
- `JsonWebTokenHandler` 回 `valid=True`。
- `JwtSecurityTokenHandler` 接受,讀出 `sub=attacker`。

解密金鑰只作用在加密權杖上,攻擊者送不加密的權杖就繞過了。這個排除條件照做,規則對上面的設定不報;S7 還會把它釘成好例。

第二個輸入:`Program.cs` 同一支檔有 `Saml2SecurityToken` 的處理,也有 `AddJwtBearer` 設 `RequireSignedTokens = false`。整檔排除讓 JWT 那處不報。排除應限在同一個初始化式,解密金鑰那條應拿掉,或改列成已知誤報。

severity: major
blocking: 是(排除條件把可利用的漏洞判成好寫法)
引句:「同一個初始化式另有 `SignatureValidator` 或解密金鑰的不報,檔裡用 SAML 權杖型別的不報。」
file: `configs/ast-grep/csharp/rules-unwired/cs-auth-config-flag-false.yml:3`(現有規則明寫不涵蓋這個屬性,新規則是唯一會認的)

## F4 觸發字叫不出該列最典型的寫法,跟 S6 互相矛盾

我用 `_kt_trigger_re`(分大小寫、前後要有字界)實測,下列三段都比不到:
- **D-61**:`biometricPrompt.authenticate(promptInfo)`。這就是主表 ARCH-91 的壞寫法原文。小寫開頭的變數名不中 `BiometricPrompt`,`CryptoObject` 在壞寫法裡本來就不會出現。只新增這一行放行錢包時,D-61 不會被問。
- **D-62**:`view.setAccessibilityDataSensitive(View.ACCESSIBILITY_DATA_SENSITIVE_YES)`。這是該列自己標準寫法的 View 版本,卻叫不出該列。
- **D-64**:`if (RootBeer(context).isRooted) finish()`。這是 ARCH-94「在 App 裡自己判」的典型寫法,永遠不會被問。

S6 要求每段都叫得出那一列,照表上的觸發字做不到。實作者只能挑叫得出的壞例讓測試過。

severity: major
blocking: 是(第二項目標是推送前問得出來,典型輸入問不出來)
引句:「觸發字只收這幾種防護的 API 名與密碼欄的遮罩類別 `PasswordVisualTransformation`」
file: `skills/kotlin-idioms/checks-catalog.md:538`、`scripts/lumos:51067`

## F5 證據樣式寫「任一個設定」,分不出開與關

照字面寫成認名字的樣式(`FLAG_SECURE`、`filterTouchesWhenObscured`)時,下列壞寫法都對得上:
- `window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)`
- `view.filterTouchesWhenObscured = false`

表態「照標準寫法」指到這一行,核對會通過,不會進盲判。合法的標準寫法本身也含清除與還原那兩行,所以只認名字一定分不開。spec 要寫明主樣式認 `= true`、`addFlags` 或 `setFlags`、`SecureOn`。S6 的壞寫法樣本也要含「關掉」這一種。

severity: major
blocking: 是(關掉防護的那行被當成做了防護的證據)
引句:「D-62、D-63 主寫認上面列的任一個設定;D-64 主寫認」
file: `skills/kotlin-idioms/checks-catalog.md:742`(對得上即過,對不上才待盲判)

## F6 比對清單有幾處沒定義,做不出來

- 「`jwt.sign(` 等四種」:另外兩種沒寫,我在 `scripts/lumos` 裡也找不到現成清單。`jwt.verify(`、`jwt.decode(` 認不認沒有答案。
- 個資組只說「英文寫法」並給例子:`idNumber`、`socialSecurityNumber`、`creditCardNumber`、`PassportNumber` 算不算沒定。
- 檔案組的「`putObject(` 這類」是開放清單。

severity: minor
blocking: 否(實作時列全即可,不改設計)
引句:「`passport.authenticate(`、`jwt.sign(` 等四種;`login_required`」
file: `scripts/lumos:89059`

## F7 分支刪掉圍欄時,`pitfalls --diff` 仍說整個專案沒登記

輸入:主線有圍欄,分支刪掉它,這次又改到敏感寫法。抑制只寫在 `code-loop check` 那條路,`pitfalls --diff` 照印第 1 種。高風險推送時掛鉤會原樣印出 `pitfalls` 的輸出,使用者先看到「沒有判」,接著被證據閘擋下,兩句矛盾。

severity: minor
blocking: 否(只是訊息不一致,擋下行為不受影響)
引句:「資安證據那一道判有登記(例如主線有、分支刪掉)時,不印第 1 種」
file: `scripts/hooks/pre-push`(高風險分支會另跑一次文字版 `pitfalls --diff`)

## F8 回退寫「還原提交」,跟型錄的列編號規則衝突

型錄規定列編號只准往後加,刪列要標「(停用)」留著。整個還原範圍 2 的提交會把 D-61 到 D-64 移掉。已經寫進表態紀錄與情境段快取的列號就指到不存在的列,之後新列也會重用這些號碼。回退應改成標停用。

severity: minor
blocking: 否(只影響回退時的做法)
引句:「三件各一個提交,還原哪個就回到原本的行為;沒有新格式的資料。」
file: `skills/kotlin-idioms/checks-catalog.md:742`

## F9 改了既有條款的行為,但沒寫要改那一條

[[Projects/安全主張驗收閘_計劃]] 的 S1 寫沒有圍欄時,`code-loop check` 的文字輸出「跟既有判定逐字相同」。本設計讓沒登記的專案在碰到敏感寫法時多印兩行。現有測試 `t_secev_s01_no_registration_unchanged` 走 merge-base 等於 HEAD 的早退路徑,不會轉紅,所以條款會悄悄失效。應在本計劃註明這一條被取代,並改寫原條款。

severity: minor
blocking: 否(判定與離開碼不變,只是條款文字過時)
引句:「`lumos code-loop check` 放行時的小結:它本來就開子程序跑」
file: `docs/lumos-toolchain-knowledge/Projects/安全主張驗收閘_計劃.md:793`、`scripts/test_lumos.py:134194`

## 固定席逐條判
- **[[Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過]]**:不影響。新提醒沿用「提醒:」前綴,不動新增告警閘的判定與它那幾行。
- **[[Systems/安全證據閘]]**:判定、離開碼、治理帳不受影響。輸出不變的條款受影響(F9)。候選語意會讓新提醒靜默(F2)。
- **[[Systems/kotlin規則包]]**:不影響規則分級,`kt-biometric-no-crypto` 維持不接閘。決策表新列有 F4、F5、F8。
- **[[Systems/csharp規則包]]**:停放級不接閘,符合升級那條 RULE。排除條件有 F3。離開停放級要備的已知漏樣本那條,本次不涉及。

## 實務隱患逐類
- **效能**:沒有要擋的發現。沒碰到敏感寫法就不查登記狀態。
- **資源**:沒有發現。
- **回退**:F8。
- **相容**:`--json` 只新增一個鍵,沒有發現。條款文字見 F9。

## 各節
- 需求原話、用自己的話重述、為什麼、不做、依據來源:已讀,無另外的 finding。
- 範圍與做法 1:F1、F2、F6、F7、F9。
- 做法 2:F4、F5。
- 做法 3:F3。
- 驗收條款與預期值表:S6 見 F4、F5;S7 見 F3。
- 實務隱患、回退:F8。

實驗目錄 `/tmp/lumos-seat-work/資安檢查補三個缺口/正確性-sonnet` 已刪,repo 內沒有改任何檔。

最高等級 major;blocking 5 條(F1–F5),minor 4 條(F6–F9)。
