severity: major

以下在繁體中文逐條回報。實驗只用臨時 repo,跑完已刪掉自己那一層。

### F1 只登記了「候選」的專案不提醒,而資安證據那一道實際上什麼都沒判

輸入:專案照手冊在計劃階段登記一條 `lifecycle: candidate` 護欄,或只放一塊入口盤點,然後改動 `[Authorize]`。

走到哪:spec 把它算成「有登記」,第 1 種提醒不印。那條護欄的 `about_code` 蓋到的檔,第 2 種提醒也不印。資安證據那一道的必驗集合只收 active(`_secev_active_sec`)。

壞在哪:我在臨時 repo 只放一條候選護欄,跑 `security evidence`,得到「必驗集合(無)」、「放行」、rc=0。`code-loop check` 的放行小結走 `_cl_say_ok_extras`,讀碼會印「安全證據:必驗集合 0 條都 sound 或 excepted」。結果是沒查任何東西,看起來卻像通過,正是本計劃要消掉的狀態。手冊寫「寫計劃時就登記成候選」,所以這是照流程走的專案的常態。

severity: major
blocking: 是。判準:計劃目標(沒查要講)在一條常態路徑上完全落空。
引句:「區塊寫壞也算有登記痕跡(壞掉由資安證據檢查自己擋),候選也算。」
file: `scripts/lumos:13221`、`scripts/lumos:114508`、`skills/lumos-project-notes/commands/10-資安護欄.md:32`

### F2 D-61 到 D-64 只看增行,拿掉防護的改動不會被問

輸入:把 `prompt.authenticate(info, BiometricPrompt.CryptoObject(cipher))` 改成 `prompt.authenticate(info)`;或整行刪掉 `window.setFlags(FLAG_SECURE, FLAG_SECURE)`。

走到哪:情境段由 `_kt_sit_hits` 切,只掃 `hunk[0]`(增行)。刪行只用來略過只改空白的行。

壞在哪:增行 `prompt.authenticate(info)` 不含 BiometricPrompt,也不含 CryptoObject,D-61 不出題。純刪 FLAG_SECURE 沒有增行,D-63 不出題。第一個例子正是 ARCH-91 的壞寫法。spec 範圍 1 特地寫了「拿掉 `[Authorize]` 也算」,範圍 2 沒有對應處理,卻宣稱「每次都問」,生物辨識規則不接閘的理由也靠這句。

severity: major
blocking: 是。判準:宣稱的涵蓋不成立,最危險的退化(拿掉綁定)靜默通過。
引句:「改由 D-61 每次改到生物辨識都問。」
file: `scripts/lumos:51936`

### F3 D-62 的無障礙標記寫法在 Kotlin 裡叫不出自己那一列

輸入:`root.setAccessibilityDataSensitive(View.ACCESSIBILITY_DATA_SENSITIVE_YES)`。

走到哪:觸發字經 `_kt_trigger_re`,分大小寫,前面不准接英數字。我用同一套正規式跑,五個觸發字命中 0 個。

壞在哪:`accessibilityDataSensitive` 被 `set` 前綴與大寫 A 擋掉,`ACCESSIBILITY_DATA_SENSITIVE_YES` 不在觸發字裡。據我對 View API 的理解(這次沒查官方文件),getter 與 setter 型別不同,Kotlin 不能用屬性指派寫法。因此情境表自己列的標準寫法,在 `.kt` 檔裡不出題,S6 的要求對它不成立。

severity: minor
blocking: 否。判準:只影響 View 版的一種寫法,補觸發字即可。
引句:「filterTouchesWhenObscured、setHideOverlayWindows、isSensitiveData、accessibilityDataSensitive、PasswordVisualTransformation」
file: `scripts/lumos:51067`

### F4 D-61 的證據樣式綁在單一行,換行寫法對不上

輸入:格式化工具常見的寫法:`prompt.authenticate(` 一行,`info,` 一行,`BiometricPrompt.CryptoObject(cipher),` 一行。

走到哪:`_kt_sit_row_verdict` 要求第一條樣式落在 evidence 那一行。

壞在哪:「authenticate( 那行有加密物件」對正確寫法判對不上;例外樣式(單參數)也沒定義換行時怎麼判。先建好 `val crypto = CryptoObject(cipher)` 再傳 `authenticate(info, crypto)` 的寫法同樣對不上。後果是提醒誤報並轉待盲判,不擋推送。

severity: minor
blocking: 否。判準:只產生提醒噪音。
引句:「D-61 主寫認 `authenticate(` 那行有加密物件、例外認單參數」
file: `scripts/lumos:100586`

### F5 授權寫法的詞表與副檔名有常見漏洞

輸入一:把 C# 的 `[ApiController, Authorize]` 改成 `[ApiController]`。增刪兩行都不含 `[Authorize`,不提醒。
輸入二:Blazor 的 `.razor` 檔刪掉 `@attribute [Authorize]`。副檔名不在清單,不看。

壞在哪:兩者都是「拿掉授權」,S1 的情境下靜默。

severity: minor
blocking: 否。判準:提醒本來就只認字樣,補樣式與副檔名即可。
引句:「只看副檔名是 kt、java、cs、swift、dart、ts、tsx、js、jsx、vue、py、go、rs、php、rb 的檔。」

### F6 沒規定長行上限,天真實作在壓縮過的 js 上是平方時間

輸入:`.js` 裡一條三萬字以上、中間沒有分隔的字串行。

走到哪:「識別字含某詞,後面接呼叫」若寫成不帶字界的 `\w*(詞)\w*\s*[(.<]`。

壞在哪:我實測 2000 字 0.08 秒,8000 字 1.33 秒,32000 字 21 秒。`pitfalls --diff` 在推送前與 `code-loop check` 裡各跑不只一次。同一支程式的外部回應碼樣式為此加了 `^(?=.{0,2000}$)`,本 spec 沒寫要沿用;加字界可避開大部分,但 spec 也沒要求。

severity: minor
blocking: 否。判準:實作時一行可解,但應寫進做法並配長行測試。
引句:「識別字含 refund、stripe、PaymentIntent、chargeCard、creditCard」
file: `scripts/lumos:50679`

### F7 「推標籤不跑風險掃描」與掛鉤現況不符

走到哪:`pre-push` 對每個 ref 都先跑 `pitfalls --diff --json`(第 621 行),分支與標籤的分流在後面。tier high(第 633 行)或標籤路徑有棧別題(約第 793 行)時,還會印文字版輸出。

壞在哪:推標籤在這兩種情況下會印出新提醒,跟「不提醒的路」第一項相反。照這句寫測試會紅,或得另外加判斷。

severity: minor
blocking: 否。判準:只是多印一行,改措辭或加判斷即可。
引句:「不提醒的路:推標籤(不跑風險掃描)」
file: `scripts/hooks/pre-push:621`

### F8 沒有筆記庫的專案,以及放在筆記庫外的計劃,一字不印

輸入:有 lumos 掛鉤但沒有筆記庫的專案改 `[Authorize]`;或有筆記庫的專案,把計劃放在庫外的 `docs/specs/x.md` 跑 `pitfalls`。

壞在哪:前者一定沒有登記,資安證據那一道一定不判,卻走「不印」。後者專案整個沒登記,也因「找不到計劃所在筆記庫」而靜默。改動側用 git 查登記,本來不需要筆記庫,spec 沒分清這句適用哪一側。

severity: minor
blocking: 否。判準:屬邊緣配置,寫明兩側各自的行為即可。
引句:「找不到筆記庫、git 讀不到登記狀態時也不印,不猜。」

### F9 推送被別的閘擋下時不帶提醒,只照抄了先例的一半

輸入:改了 `[AllowAnonymous]`,同一次推送因表態缺漏或新增告警被擋,tier 不是 high。

壞在哪:spec 只接放行小結,這次輸出沒有資安提醒。它宣稱照抄的那張 Issue,修好條件明寫「推送被擋下的那條路也印」。修完再推才看得到,中間走 `--no-verify` 就永遠看不到。

severity: minor
blocking: 否。判準:放行時仍會看到。
引句:「`lumos code-loop check` 放行時的小結:它本來就開子程序跑 `pitfalls --diff --json`」
file: `docs/lumos-toolchain-knowledge/Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過.md`

### 各節結果
- **frontmatter、需求原話、重述、為什麼**:已讀,無 finding。
- **範圍 1**:F1、F5、F6、F7、F8、F9。兩個回傳點、`changed_lines` 含整檔刪除的刪行、放行轉印樣式含「提醒」,查過都屬實。
- **範圍 2**:F2、F3、F4。
- **範圍 3、不做、回退**:已讀,無 finding。SGC-26 沒有被占用。
- **驗收條款、預期值表**:S1、S6 受 F5、F2、F3 影響,其餘無 finding。
- **依據來源、實務隱患**:效能那句見 F6;外部網址與量測數字沒有重驗。既有 golden 走「起點等於終點」或無筆記庫的路,讀碼判斷不受影響,沒有實跑測試。
- **另一點**:`Projects/安全主張驗收閘_計劃` 寫沒登記的專案「文字輸出不加行」,本案改了這個行為,應在新計劃註明取代那一句。

### 固定席逐條判
- **Issues/CSharp測試被動手腳…**:不影響。「沒比過」那幾行的路徑不動;但新提醒沒照它的擋下路徑做法(F9)。
- **Systems/安全證據閘**:判定、離開碼、治理帳不影響,只加輸出。沒登記專案「一字不多」的現況會改變。F1 是新提醒對它「必驗集合只收 active」的誤解,不是改壞它。
- **Systems/kotlin規則包**:不影響既有規則與分級。情境表加列會動到列數與自檢釘值,spec 已列;涵蓋缺口見 F2 到 F4。
- **Systems/csharp規則包**:不影響。新規則放停放級,接閘那一條不動;節點裡「11 條資安規則」的敘述要跟著改,spec 已列文字與測試。

最高等級:major;blocking 2 條(F1、F2)。
