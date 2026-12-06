---
type: project
status: doing
created: 2026-12-05
updated: 2026-12-05
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/kotlin規則包
  - Systems/csharp規則包
  - Systems/guard-kill
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
  - "[[Projects/選擇點存活回指條款_計劃]]"
  - "[[Projects/CSharp誠實層_沒檢查要講_計劃]]"
  - "[[Projects/CSharp檢查閘真的擋_計劃]]"
---
# CSharp選擇點回指_計劃

## 白話

「改動選擇點」這道檢查:改到的每一行,工具挑一個「長得很像、編得過、行為卻不同」的壞寫法換上去(例:`>` 換成 `>=`、`First` 換成 `FirstOrDefault`),跑這次碰到的計劃條款綁的測試。測試紅了,表示有一條需求守住這一行;測試照綠,表示這一行的選擇沒有任何需求在看,推送前要人處置。

這套機制現在只認 Kotlin。這一層讓它也認 C#:

- 工具裡散落各處的「只看 `.kt`」「只認 Kotlin 測試平台」收成一張語言表,Kotlin 一列、C# 一列;Kotlin 那一列的行為與訊息一個字都不變。
- C# 有自己的一張選擇點表(放在 C# 慣例 skill 底下)與一包語法樹規則;第一批收運算子、空值處理、常見的 LINQ 與字串兄弟寫法,每一組都在本機用 .NET 9 實際換過、編過、跑過測試。
- 壞法編不過不算壞法:沿用 Kotlin 已有的「測試前先合批編譯檢查、編不過就換同一行下一個候選」,只是編譯指令與錯誤行的樣式換成 dotnet 的。
- 專案要在設定檔明寫 C# 測試平台才會被要求;沒寫的專案不要求,也照第 0 層([[Projects/CSharp誠實層_沒檢查要講_計劃]])原本的做法不判、不唸。

## 為什麼

總路線第 2 層([[Projects/CSharp後端平移總路線_計劃]])的前半。使用者 2026-12-05 裁定無人值守做完各層(原話:「無人值守，有問題就上網查，直到把所有層全部結束為止」);選擇點回指排在第 2 層是使用者 2026-12-04 同意的(原話:「可以」)。

總路線把「型錄(含後端業務寫法)」與「選擇點回指」寫在同一層。編排者依無人值守授權拆成兩份計劃:這一份只做選擇點回指的引擎與第一批表(運算子、空值、通用兄弟寫法);後端業務寫法(冪等、補償、對帳捨入、訊息重送、快取一致、JWT 驗證)的型錄與業務情境列另開 [[Projects/CSharp型錄與業務選擇點_計劃]]。拆的理由:引擎改動碰推送閘、要高風險審查;型錄是內容,量大而風險型態不同,合在一起一輪審不完。

PRIOR-ART: 差異式變異「改到的每一行挑一個壞法」本工具已有([[Projects/改動選擇點都要有需求守住_計劃]],照 Google〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 );這一層不另立判法,只多一種語言。C# 現成的變異工具是 Stryker.NET(https://stryker-mutator.io/docs/stryker-net/mutations/ ):它把檔內全部壞法一次編進去、用環境變數切換,只看改動的模式以檔為單位(使用者回報改兩支檔要跑一小時,https://github.com/stryker-mutator/stryker-net/discussions/3013 ),跟「一行一個、回指條款」的形狀不合,所以不直接呼叫它;借它的壞法對照表當型錄出處。編不過的壞法事前擋沿用 [[Projects/選擇點存活回指條款_計劃]] 的合批編譯檢查。

RETIRE-IF: C# 選擇點上線後連續兩個月,治理帳裡 C# 檔的壞法事件有超過一半是「跑不出結果」或被放行為「不適用」(表示語法樹加文字替換對 C# 的型別系統太粗),就把 C# 那一列從語言表拿掉、改評估直接接 Stryker.NET;或 Stryker.NET 提供「每行一個壞法、可指定行」的模式時,改接它。

## 實測

2026-12-05 在本機(ast-grep 0.51.2、.NET SDK 9.0.117、M1 Pro)做了四件事(原始紀錄還沒寫進圖譜,實作時整理成 Verification 筆記):

1. **語法樹規則**:裸樣式 `$A > $B` 放進規則檔會被 `ast-grep scan` 拒收(C# 的裸運算式不是合法的頂層程式);要寫成「節點種類 `binary_expression` 加運算子欄位的正則」或「帶外框程式的樣式加選擇器」,兩種寫法在樣本上逐筆命中相同。泛型 `List<int>`、lambda 的 `=>`、`s!` 都不會被當成比較或否定。兩種形狀語法樹會剖錯而漏掉:`F(a < b, b > c)`(被當成泛型宣告)與 `(a) - b`(被當成轉型)。兩邊都是識別字的字串串接 `s + a` 語法樹上跟數字加法分不出來。
2. **壞法候選**:建一個類別庫加 xunit 測試的小方案,換了 91 筆壞法:測試殺得掉 75 筆、編不過 10 筆、測試分不出 4 筆、掛住 2 筆。編不過的集中在型別敏感的互換(取結果的 `WhenAll`、回傳值被用的 `TryAdd`、字串的 `+` 換 `-`、可空值型別的 `??` 換 `!`)。
3. **dotnet 的三個陷阱**:編不過、測試紅、掛住的離開碼都是 1,只能比對輸出的 `error CS`;`dotnet test` 自己建置失敗時輸出沒有 `Build FAILED` 字樣;編不過之後帶 `--no-build` 再跑會拿上一次的舊 dll 跑出綠燈、離開碼 0。
4. **成本**:290 行的小方案,改一行後逐支跑一次約 1.2 秒;真實專案的建置時間沒量,實機驗收時在 LandmarkMember(使用者的 C# 後端專案;只在它的唯讀複本上跑)補量。
5. **掛住**:迴圈條件換成 `true`、無限等待換掉取消權杖會掛住;`dotnet test` 加 `--blame-hang-timeout <秒數>` 擋得住,但不加 `--blame-hang-dump-type none` 會留下傾印檔(實測一次 5.7GB)。

## 用詞

- **語言表**:工具裡一張以語言為鍵的表,每列寫這個語言的副檔名、測試平台 profile 名、型錄檔、規則包、列號前綴、生效日、文字編輯用的語法參數、合批編譯的指令推法與錯誤行樣式。選擇點這條鏈上所有「只看某語言」的判斷都查這張表。
- **語法樹工具**:ast-grep。一次呼叫只能帶一份規則包設定檔。
- **情境題**:另一個只對 Kotlin 的機制(表態題 `kt-situation`),拿改到的段落去對 Kotlin 型錄的情境決策表;跟選擇點共用「取改動段落」的函式與副檔名常數。
- **宣告了 C# 測試平台**:照第 0 層判「有沒有宣告測試平台」的同一支函式讀工作目錄的 `.lumos/config.json` 一次(最外層是物件;`platforms` 非空時每個平台的 profile 名都是工具認得的;沒有 `platforms` 時 `test_profile` 是工具認得的名字),成立之後再看有沒有平台的 profile 是 `csharp-xunit`。沒有設定檔、沒寫、單平台的 profile 名打錯時,工具內部會退回 `csharp-xunit` 預設值——那種不算宣告。`platforms` 裡有平台的 profile 名打錯時也不算宣告(讀平台設定本來就會報設定錯誤,照現在那條路)。設定讀的是工作目錄那一份,跟 Kotlin 路徑現在讀 `run_cmd` 的來源相同。
- **同語言平台**:某支檔的語言,跟某個測試平台的 profile 在語言表裡屬於同一列。
- **合批編譯檢查**、**無效壞法**(帳上的 `invalid` 事件)、**跳過集合**、**沒有可用壞法**(一行的候選全都編不過,狀態 `exhausted`):照 [[Projects/選擇點存活回指條款_計劃]]〈用詞〉,這一層不改定義。
- **選擇點表**、**乾節點規則**、**錨點**、**型別前提**、**列號**、**行指紋**、**壞法身分**(帳上的 `new_sha`:套上壞法後那幾行的雜湊)、**守的測試**、**碰到的計劃**、**生效日**:照 [[Projects/改動選擇點都要有需求守住_計劃]]〈用詞〉。
- **跑不出結果**:一個壞法的判定既不是殺掉也不是存活(帳上 `no_result`),推送前要人處置。**同組停**:同一個壞法守的測試裡,有一支出了決定性結果(殺掉、編不過、逾時)就不再跑其餘的。
- **合併快篩**:把守的測試合成一次 Gradle 呼叫、只用來確認「全部存活」([[Projects/選擇點變異加速_計劃]])。**逐測試覆蓋**:用 JaCoCo 量每支測試經過哪幾行、只跑經過那一行的測試。**感染觀測**:壞法存活後插一段觀測式,看壞法有沒有真的改變值。三者都照 Gradle 寫。

## 範圍

1. **語言表**。在選擇點程式旁新增一張語言表,兩列:`kotlin`、`csharp`。欄位:副檔名、屬於這個語言的測試平台 profile 名、訊息裡的語言名、型錄檔路徑、規則包設定檔路徑、選擇點列號前綴與乾節點列號前綴、掃描暫存檔的副檔名、剝註解的做法、不算改到的行首樣式、測試檔的額外判法、生效日與它的環境變數名、型錄覆寫的環境變數名、文字編輯的語法參數(見範圍 5)、合批編譯的預設開關、指令推法、錯誤行樣式與輸出被截斷時要留下的行樣式(見範圍 6)。Kotlin 那一列的值就是現在散在各常數與字面值裡的值,搬進表、不改值;Kotlin 路徑印出的每一句訊息與現在逐字相同。

2. **依檔案的語言分流**。選擇點的六個入口(列出選擇點、跑壞法、推送前判定、存活判讀材料、放行、人裁補條款時指定選擇點)共用同一組讀表與計算函式;分流做在這組共用函式裡,不做在各入口。改到的檔依副檔名歸到語言表的某一列,各語言各自讀自己的型錄、各自呼叫一次語法樹工具(一次呼叫只帶一個規則包)、結果併成同一份清單。同一行在六個入口挑到的壞法相同。取改動段落的那支共用函式加一個副檔名參數,預設值是情境題現在用的副檔名常數(只有 `.kt`):情境題的呼叫不傳參數、行為不變,選擇點傳語言表的副檔名;情境題的副檔名常數本身不動,所以 C# 檔不會被拿去對 Kotlin 的情境決策表。某個語言的型錄或規則包壞了:只有在這次改到那個語言的正式碼而且要求時才讀它的表;讀了發現表壞,推送前照現在「表壞」那條路擋下(Kotlin 現在就是擋),另一個語言的檔照常算。

3. **要不要求,逐語言判**。
   - 推送前那一道對某個語言「要求」的條件:專案宣告了那個語言的測試平台,而且改到的行裡有那個語言的正式碼,而且碰到的進行中計劃日期不早於那個語言的生效日。Kotlin 的條件照現在(看 `load_platforms` 回傳有沒有 `kotlin-junit`);C# 用〈用詞〉的「宣告了 C# 測試平台」,不看退回的預設值。
   - 守某一行的測試只取同語言平台的:C# 檔的壞法不拿去跑 Kotlin 平台的測試,反之亦然。
   - 改到的行裡沒有某個語言的正式碼(只改到它的測試檔、註解、匯入行)時,那個語言不要求;C# 的原因字樣是「改到的行沒有 C# 正式碼」。
   - 生效日逐語言:Kotlin 照舊(`LUMOS_CHOICE_SINCE`);C# 的生效日是 2026-12-08,環境變數 `LUMOS_CHOICE_SINCE_CSHARP` 可覆寫。推送那一圈最前面的總開關現在只看 Kotlin 的生效日(晚於今天就整圈不跑):改成每個語言各看自己的,所有語言的生效日都晚於今天才整圈不跑;「被環境變數關掉」那行提醒照舊只在 Kotlin 的變數把 Kotlin 關掉、專案有 Kotlin 平台時印,字樣不變。
   - 跑壞法的指令(choice-kill)對 C# 平台多兩道開跑前檢查:`run_cmd` 含 `--no-build` 就擋下不跑(舊 dll 會讓編不過的壞法看起來像沒殺掉);`run_cmd` 沒有帶 `TreatNoTestsAsError=true` 就擋下不跑(對不到測試時離開碼是 0,會被記成沒殺掉)。
   - C# 平台手寫 `coverage: true` 時,逐測試覆蓋那一段不做(它是 Gradle 專屬的),印一行提醒說這個平台不支援,其餘照跑。

4. **C# 選擇點表與規則包**。
   - 型錄檔 `skills/csharp-idioms/checks-catalog.md`(新增):檔頭一行「選擇點表:N 列;乾節點規則:M 列」(格式同 Kotlin 型錄的那一行,自檢時重數核對),加〈選擇點表〉〈乾節點規則〉兩節,欄位與 Kotlin 那張相同;列號前綴 `CS-`(選擇點)、`CA-`(乾節點),跟 Kotlin 的 `C-`、`A-` 不重疊,治理帳依列號的統計不會混。
   - 規則包 `configs/ast-grep/csharp-choice/`(新增):設定檔、選擇點規則、乾節點規則、語法錯誤規則、樣本;規則一律用「節點種類加正則」或「帶外框的樣式」寫法。語法錯誤規則另收〈實測〉1 的兩種剖錯形狀,命中範圍重疊的選擇點略過。
   - 第一批的列(每組都在〈實測〉2 實際換過;列號以型錄檔為準):
     - 比較 `>`、`<`、`>=`、`<=`(互換與 `true`、`false`,邊界互換排第一)、`==`↔`!=`(運算元有 `null` 字面值不收)。
     - 邏輯 `&&`↔`||`(另含只留一邊、`true`、`false`);一元 `!x` 拿掉 `!`。
     - 算術 `+ - * / %` 互換與只留一邊(運算元是字串不收)。
     - 刪掉呼叫陳述:大括號裡、不是區塊唯一一句的呼叫陳述(含 `await` 開頭的);沒大括號的 `if`/`for` 本體不收。
     - 空值:`a ?? b` 換成 `a!` 或 `b`;`a?.M` 換成 `a!.M`;`??=` 換成 `=`。
     - LINQ:`First`↔`FirstOrDefault`、`First`→`Single`、`Single`↔`SingleOrDefault`、`Single`→`First`、`Any`↔`All`(帶條件的)、`Skip`↔`Take`、`OrderBy`↔`OrderByDescending`、`Min`↔`Max`、`Union`↔`Concat`。
     - 字串:`StartsWith`↔`EndsWith`、`ToLower`↔`ToUpper`、`ToLowerInvariant`↔`ToUpperInvariant`、`IsNullOrEmpty`↔`IsNullOrWhiteSpace`、`StringComparison.Ordinal`↔`OrdinalIgnoreCase`。
     - 數值與時間:`MidpointRounding.ToEven`↔`AwayFromZero`、`Floor`↔`Ceiling`、`AddDays`→`AddHours`。
   - 新開守檔筆記 `Systems/csharp規則包`(管 C# 型錄的選擇點兩節與 `configs/ast-grep/csharp-choice/` 底下的檔)。
   - 乾節點第一批:記錄用的呼叫(`ILogger` 的 `Log*`、`Console.Write*`、`Debug.*`、`Trace.*`)、引數檢查的丟例外輔助(`ArgumentNullException.ThrowIfNull` 這一類 `Throw*` 靜態方法)、`nameof(…)`。
   - 型錄自檢程式(現在跟 Kotlin 規則包放在一起的那一支)的讀表函式加語言參數:列號前綴、規則包位置、樣本副檔名、「哪幾列的哪個候選排第一」的對照表由參數決定(Kotlin 那張對照表的鍵是 Kotlin 的列號,對 C# 的列號不生效,所以 C# 要自己一份;C# 的比較列在對照表裡沒有項目時,讀表回報問題);類別、錨點、型別前提的詞表兩種語言共用。C# 的表有問題只回報 C# 的問題,不影響 Kotlin 的讀表結果;模組載入時不對 C# 的表做任何檢查(載入時出錯會連情境題一起壞)。

5. **C# 的壞法文字編輯**。沿用現有的編輯函式,語法差異由語言表帶參數:
   - 空值合併的運算子字面是 `??`;安全呼叫 `?.` 的壞法是換成 `!.`;非空斷言樣板是 `$A!`(不是單一記號時先包括號)。
   - 方法名與列舉成員名的列:規則命中的節點就是那個識別字本身,壞法是把整個識別字換成樣板。
   - 放回原處要不要加括號:C# 換行不結束陳述,所以 Kotlin「隔了換行就不用加」那一條在 C# 不套用;判不準一律加括號。
   - 型別前提「運算元是字串」:運算元以 `"`、`$"`、`@"`、`$@"`、`@$"`、`"""` 開頭都算;字元字面值 `'c'` 不算字串。算頂層運算子時跳過字元字面值與帶跳脫的字串。
   - 不算改到的行:`using 命名空間;`、`using static …;`、`global using …;`、`using 別名 = …;`、`namespace …` 開頭的行。`using var …` 與 `using (…)` 是陳述,照算。
   - 「需補的 import」欄 C# 一律寫 `(無)`(第一批的兄弟寫法都在同一個命名空間);自檢程式對 C# 的表擋下這一欄不是 `(無)` 的列。

6. **編不過的壞法**。
   - 合批編譯檢查對 C# 平台預設開:平台設定沒寫 `compile_check` 時的預設值現在只對 Android 的兩個 profile 為真,改成查語言表(C# 平台而且推得出編譯指令時為真)。編譯指令的推法依平台的語言分流:Kotlin 照現在(Gradle 任務改名);C# 是 `run_cmd` 為 `dotnet test …` 形狀時,推成同一段參數的 `dotnet build`(拿掉 `--filter` 與它的值、拿掉 `--` 之後的執行設定);推不出來就不做(照現在交給測試階段)。
   - 錯誤行樣式依語言:C# 是 `<路徑>.cs(<行>,<欄>): error CS<數字>`(行首可以有空白);編譯輸出超過上限被截斷時,中段要留下的行樣式也依語言(Kotlin 是 `e: ` 開頭的行,C# 是含 `): error CS` 的行);對回工作樹、找嫌疑、單獨確認、換候選、跳過集合、沒有可用壞法的行比照乾節點不擋,全部沿用現有流程與失效開放的規則。
   - 逐支跑階段的保底:C# 平台的壞版輸出含 `error CS<數字>` 或 `error MSB<數字>` 時判「壞法編不過」(不算殺掉、同組停),不靠 `Build FAILED` 字樣。Kotlin 與其他平台用的判法不動。

7. **誠實層接上**。第 0 層([[Projects/CSharp誠實層_沒檢查要講_計劃]])在專案宣告了測試平台、改到的檔的副檔名屬於宣告的語言、而選擇點沒看它時,把那支檔列出來:列出選擇點的指令印一行「選擇點只看 Kotlin」加檔名,推送判定小結印「這個分支改到、沒被看過的檔」裡的選擇點支數。這一層之後:專案宣告了 C# 測試平台時,`.cs` 正式碼已經被選擇點看了,兩處都不再列它。沒宣告任何平台的專案照第 0 層原本的做法:不判、不唸(這一層不改)。

8. **文件與實機驗收**。C# 慣例 skill 加一節〈選擇點〉(怎麼宣告平台、`run_cmd` 怎麼寫、兩個開跑前檢查、掛住時建議加 `--blame-hang-timeout <秒數> --blame-hang-dump-type none`、不加後者會留下很大的傾印檔);`skills/lumos-code-loop/SKILL.md` 與 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 裡寫「Kotlin 專案」才做選擇點的三處改成列出支援的語言;在真的 .NET 9 小方案上從頭跑一次(列出選擇點 → 跑壞法 → 殺掉、存活、編不過換候選各至少一筆 → 推送前判定),並在 LandmarkMember 的複本量一次基準耗時,寫進 Verification。

## 不做

- 後端業務寫法的型錄與業務情境列:另開 [[Projects/CSharp型錄與業務選擇點_計劃]]。
- 合併快篩、逐測試覆蓋選測試、感染觀測:這三個加速與觀測機制是照 Gradle 寫的,C# 第一版不做。合併快篩與感染觀測對非 Gradle 指令本來就會自己退回,但不是安靜退回:合併快篩每個平台每次印一行「這次不合併」,感染觀測替每個存活記一筆沒觀測的事件(原因是平台不支援);這兩種雜訊這一版照留。逐測試覆蓋見範圍 3 最後一項。合併快篩的回頭條件見〈實務隱患〉的 REVISIT;逐測試覆蓋與感染觀測是替 Gradle 上跑得慢、存活難判的情況做的,C# 有沒有同樣的痛點要等上線後的資料,併在同一條 REVISIT 看。
- 補 `using`:C# 第一批的列不需要;之後有列需要時再設計。
- 樣式比對的 `is > 3`、`and`/`or` 樣式、`is`↔`is not`、`checked` 拿掉、轉型拿掉、`await` 拿掉、`Distinct`/`Trim`/`AsNoTracking` 整個呼叫拿掉、`WhenAll`↔`WhenAny`、`Add`↔`TryAdd`:規則打得到,但要嘛型別敏感(〈實測〉2 編不過)、要嘛需要新的錨點種類;留給第二批。
- `Count() > 0`↔`Any()`、`ConfigureAwait(false)` 拿掉、`s!` 拿掉、`DateTime.Now`↔`UtcNow`、`CancellationToken` 換 `None`:實測測試分不出、看機器時區、或會掛住,不收。
- C# 的邊界值提示(比較運算存活時建議補哪個邊界值的那行提示):現在的提示照 Kotlin 的列號與整數字面值寫法做,只影響顯示、不影響判定,C# 這一版不出。
- 迴圈條件換成 `true` 會掛住:跟 Kotlin 現況相同(逾時後記「跑不出結果」),不另加前提。
- `#if DEBUG` 區塊裡的行:C# 沒有對應 Kotlin 除錯版資料夾的排除設定;這一版照挑,存活時用放行處置。
- 測試檔判法的洞(不在頂層的測試專案資料夾裡、檔名又不以 `Tests` 結尾的輔助檔會被當正式碼):留給第 3 層「認 C# 測試專案」一起修,這一層照現有判法。
- NUnit、MSTest 的測試平台:工具目前只有 `csharp-xunit` 這個 C# profile。
- 不呼叫 Stryker.NET(理由見 PRIOR-ART)。

## 實務隱患

- **資料遷移／相容**:治理帳的判定鍵是(檔, 行指紋),跟語言無關,舊帳不用搬;C# 用新的列號前綴,依列號的統計不會跟 Kotlin 混。語言表把 Kotlin 的值原封搬進去,既有 Kotlin 專案的行為不變——由現有全部選擇點測試不改斷言照綠來守。
- **併發**:已排除:這一層不新增任何共用可變狀態;跑壞法照舊在隔離工作樹裡依序跑。
- **外部呼叫**:多呼叫 `dotnet build`(合批編譯)與使用者設定的 `dotnet test`;沿用現有的逾時、程序群組收尾與輸出上限。dotnet 的常駐建置伺服器不在程序群組裡、收不到:只影響殘留程序,不影響判定;文件講明可設 `MSBUILDDISABLENODEREUSE=1` 與 `-p:UseSharedCompilation=false`。
- **不可逆操作**:已排除:壞法只寫在隔離工作樹,還原沿用現有的 try/finally 與內容比對。
- **權限／資安**:`run_cmd` 是專案自己設定的指令,讀工作目錄的 `.lumos/config.json`(跟 Kotlin 路徑現在相同,這一層不改信賴邊界);型錄與規則包來自工具鏈自己的目錄。新加的編譯指令是從 `run_cmd` 推出來的,不接受額外輸入;外來文字(編譯錯誤訊息)印出前照現有的控制字元轉寫。
- **效能**:每個語言各呼叫一次語法樹工具;只有改動同時含兩種語言時才多一次。C# 冷建置比逐支跑慢得多(隔離工作樹沒有 `bin/`、`obj/`),基準那一次會吃掉;真實專案的數字在實機驗收量。
- **判讀錯的方向**:編不過誤判成殺掉是最壞的方向(假裝有需求守住)。兩道防:合批編譯事前擋,逐支階段再用 `error CS` 保底;兩道都是「編不過優先於殺掉」。語法樹剖錯的兩種形狀只會漏挑(少檢查),不會挑錯。
- REVISIT:2027-02-08 看治理帳 C# 壞法事件裡「跑不出結果」與放行「不適用」的比例,過半就照 RETIRE-IF 處理;同時看 C# 專案一次 choice-kill 的耗時,決定要不要做合併快篩、逐測試覆蓋、感染觀測的 dotnet 版(三個一起看)。
- REVISIT:[when-status:Projects/CSharp型錄與業務選擇點_計劃=done][by:2027-01-31] 業務情境列上線後回頭看第一批「不做」清單裡留給第二批的項目,排進下一批或寫明永久不收。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 改到的每一行挑一個壞法、編不過的事前擋 | Google 差異式變異測試 2.2、3.2.1、4.1 | https://arxiv.org/pdf/2102.11378 |
| 合批編譯檢查、換候選、跳過集合 | 本工具既有決策 | [[Projects/選擇點存活回指條款_計劃]] |
| C# 壞法對照(運算子、LINQ、字串方法、空值合併、陳述刪除) | Stryker.NET 官方壞法清單 | https://stryker-mutator.io/docs/stryker-net/mutations/ |
| 不直接用 Stryker.NET | 只看改動的模式以檔為單位、使用者回報耗時 | https://stryker-mutator.io/blog/use-git-to-select-files/ 、https://github.com/stryker-mutator/stryker-net/discussions/3013 |
| `First`、`Single`、`SingleOrDefault` 的行為差異 | 微軟官方 API 文件 | https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.first 、https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.single 、https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.singleordefault |
| 捨入模式 | 微軟官方 API 文件 | https://learn.microsoft.com/en-us/dotnet/api/system.midpointrounding 、https://learn.microsoft.com/en-us/dotnet/api/system.math.round |
| 字串比較與大小寫 | 微軟官方最佳做法 | https://learn.microsoft.com/en-us/dotnet/standard/base-types/best-practices-strings |
| 規則寫法(節點種類加正則)、兩種剖錯形狀、各壞法編不編得過與殺不殺得掉、dotnet 三個陷阱 | 本機實測(ast-grep 0.51.2、.NET SDK 9.0.117) | 實測 2026-12-05:寫 C# 規則掃樣本檔核對命中位置,並在類別庫加 xunit 的小方案把 91 筆壞法逐一換上、建置、跑測試(細節見〈實測〉) |
| 沒宣告平台不看預設值 | 本工具既有做法(第 0 層的平台宣告判法) | [[Projects/CSharp誠實層_沒檢查要講_計劃]] |
| 對不到測試要當錯誤 | 微軟 `dotnet test` 文件的執行設定;本工具 C# 骨架指令既有寫法 | https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test |

## 舊否決比對

- [[Projects/選擇點存活回指條款_計劃]] 否決過「編不過記成跑不出結果交人處置」「跑完測試才換候選」:這一層照它的定案(測試前合批編譯就換),沒有重提。逐支階段的 `error CS` 判法只是保底(合批編譯推不出指令或超過預算時),結果仍是「跑不出結果、原因壞法編不過」(Kotlin 逐支階段現在就是這樣),不是新的換候選路徑。
- [[Projects/選擇點變異加速_計劃]] 否決過「新增平台欄位寫合併用的指令範本」:這一層的編譯指令從 `run_cmd` 推,不新增平台欄位。
- [[Projects/選擇點存活處置提速_計劃]] 否決過「工具自己猜除錯版資料夾」:這一層不替 `#if DEBUG` 做任何猜測(見〈不做〉)。

## 驗收條款

- [S1] [scope:1] 當語言表載入後,`kotlin` 那一列的副檔名、平台 profile 名、型錄路徑、規則包路徑、列號前綴、生效日環境變數 應 等於改動前各常數的值;既有的選擇點測試(函式名以 `t_choice_` 開頭的)應 不改斷言全數通過 [test:t_cs_choice_lang_table]
- [S2] [scope:2] 當一次改動同時改到一支 `.kt` 與一支 `.cs`、專案兩種平台都有宣告時,列出選擇點 應 兩支檔各自列出自己型錄的列號(`.kt` 是 `C-` 開頭、`.cs` 是 `CS-` 開頭),語法樹工具 應 被呼叫兩次、每次只帶一個規則包;C# 型錄檔壞掉時 `.kt` 那支的結果 應 跟型錄沒壞時相同,`.cs` 那支 應 回報表壞 [test:t_cs_choice_mixed_langs]
- [S3] [scope:2] 當改動只有 `.cs` 檔時,情境題的段落計算 應 回空(C# 檔不對 Kotlin 情境決策表);改動只有 `.kt` 檔時情境題的段落計算 應 跟取改動段落的函式沒加參數前相同;列出選擇點、跑壞法、推送前判定、放行、存活判讀材料、人裁指定選擇點 六個入口對同一行 C# 應 挑到同一個壞法(同一個 `new_sha`) [test:t_cs_choice_same_pick_all_entries]
- [S4] [scope:3] 當專案沒有設定檔、或設定檔沒寫 `test_profile` 與 `platforms`、或 profile 名打錯時,推送前判定對 `.cs` 改動 應 不要求(原因含「沒有宣告 C# 測試平台」);明寫 `test_profile: csharp-xunit` 或 `platforms` 裡有 `csharp-xunit` 平台時 應 要求;只改到 C# 測試檔時 應 不要求(原因含「改到的行沒有 C# 正式碼」);計劃日期早於 C# 生效日時 應 不要求;`LUMOS_CHOICE_SINCE_CSHARP` 應 只改 C# 的生效日、不改 Kotlin 的;Kotlin 的生效日設在未來而 C# 的已到時,推送那一圈 應 照跑並要求 C# 改動 [test:t_cs_choice_requirement]
- [S5] [scope:3] 當專案同時有 Kotlin 與 C# 平台、條款各綁一支 Kotlin 測試與一支 C# 測試時,`.cs` 檔的壞法 應 只跑 C# 平台那支測試,`.kt` 檔的壞法 應 只跑 Kotlin 平台那支 [test:t_cs_choice_guard_same_lang]
- [S6] [scope:3] 當 C# 平台的 `run_cmd` 含 `--no-build`、或沒有 `TreatNoTestsAsError=true` 時,跑壞法的指令 應 擋下不跑、離開碼 2、訊息各自講出缺的是哪一樣;C# 平台設 `coverage: true` 時 應 照跑、不做逐測試覆蓋、印一行不支援的提醒;Kotlin 平台的 `run_cmd` 不受這兩道檢查影響 [test:t_cs_choice_run_cmd_guards]
- [S7] [scope:4] 當用真的語法樹工具掃 C# 規則包的樣本時,每一個標記命中的位置 應 命中標的列號、每一個標記不中的位置 應 不中;C# 型錄的每一列 應 有同列號的規則、規則包裡 應 沒有多出的列號;型錄檔頭的列數 應 等於表裡的列數;C# 的每一個比較列 應 在「排第一」對照表裡有項目 [test:t_cs_choice_catalog_selfcheck]
- [S8] [scope:4] 當 C# 型錄有一列「需補的 import」不是 `(無)`、或列號用了 `C-` 前綴、或錨點不在共用詞表時,C# 的讀表 應 回報問題而且整張 C# 表不用;同一時間 Kotlin 的讀表結果 應 不變;自檢模組載入時 應 不讀 C# 型錄(把 C# 型錄檔換成壞內容後載入模組、讀 Kotlin 的表與情境決策表 應 照常) [test:t_cs_choice_catalog_isolated]
- [S9] [scope:5] 當對 C# 原始碼套壞法時:`a > b` 的第一個候選 應 是 `a >= b`;`x = a ?? b;` 換非空斷言 應 是 `x = a!;`;`x = F() ?? b;` 應 是 `x = (F())!;`;`a?.M()` 應 是 `a!.M()`;`xs.First()` 應 是 `xs.FirstOrDefault()`(只換識別字,前後字元不動);`StringComparison.Ordinal` 應 是 `StringComparison.OrdinalIgnoreCase`;`var ok = a * b\n    is int;` 的 `*` 換成 `+` 應 加括號成 `(a + b)`(Kotlin 的規則會因為隔了換行而不加);大括號裡三句中間那句呼叫陳述刪掉後 應 其餘兩句不動 [test:t_cs_choice_edits]
- [S10] [scope:5] 當運算元以 `$"`、`@"`、`"""` 開頭時,算術列 應 不挑這一行的 `+`;運算元是 `'c'` 時 應 照挑;改到的行是 `using System.Linq;`、`global using X;`、`namespace A.B;` 時 應 不算改到;`using var s = Open();` 與 `using (var s = Open())` 應 照算;註解裡與字串裡的運算子 應 不被挑 [test:t_cs_choice_changed_lines]
- [S11] [scope:6] 當 C# 平台某行候選 1 編不過(假建置工具印 `<工作樹>/src/App/Vm.cs(5,20): error CS0019: …`、單獨編也紅)、候選 2 編得過時,應 記一筆 invalid、交給測試階段的是候選 2、帳上壞法事件的 `new_sha` 是候選 2 的;全部候選都編不過時那一行 應 是沒有可用壞法、推送前不擋;C# 平台沒寫 `compile_check` 時 應 預設做合批編譯;編譯輸出被截斷時中段的 `error CS` 行 應 被留下、照樣對得回嫌疑;`run_cmd` 是 `dotnet test App.Tests --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` 時推出的編譯指令 應 是 `dotnet build App.Tests`;`run_cmd` 不是 `dotnet test` 形狀時 應 不做合批編譯 [test:t_cs_choice_compile_batch]
- [S12] [scope:6] 當合批編譯沒做(`--no-compile-check`)而壞版的測試輸出只有一行 `…Vm.cs(5,20): error CS0019: …`(沒有 `Build FAILED`)、離開碼 1 時,那個壞法 應 記「跑不出結果」、原因是壞法編不過、同組其餘測試不再跑;輸出同時含測試方法名與 `error CS` 時 應 仍是壞法編不過、不是殺掉;Kotlin 平台的輸出含字樣 `error CS1234` 時 應 照 Kotlin 原本的判法(不因此判成編不過) [test:t_cs_choice_compile_fallback]
- [S13] [scope:7] 當專案宣告了 C# 測試平台、改到 `.cs` 時,推送判定小結與列出選擇點 應 不把那支檔列為選擇點沒看的檔;只宣告 Kotlin 平台或沒宣告任何平台時,這兩處的輸出 應 跟改動前相同 [test:t_cs_choice_honest_layer]
- [S14] [scope:8] 當在真的 .NET 9 小方案上從頭跑一次時,應 至少各有一筆殺掉、存活、編不過換候選,推送前判定 應 擋下存活那一行 [manual:照 Verification 筆記的步驟在本機 .NET 9 真跑一次並貼輸出,另貼 LandmarkMember 複本的基準耗時;CI 沒有 .NET SDK 所以不綁自動測試;skill 與手冊的改字由代碼審核對]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 語言表 `kotlin` 列的副檔名 | `(".kt",)` | 本計劃範圍 1(改動前的常數值) |
| S1 | 語言表 `kotlin` 列的平台 profile 名 | 只有 `kotlin-junit` | 本計劃範圍 1(改動前三處字面值) |
| S1 | 語言表 `csharp` 列的列號前綴 | 選擇點 `CS-`、乾節點 `CA-` | 本計劃範圍 4 |
| S2 | 同一次改動改 `app/src/main/java/x/Vm.kt` 與 `src/App/Vm.cs` 各一行比較運算 | `.kt` 那行列號 `C-` 開頭、`.cs` 那行列號 `CS-` 開頭;語法樹工具呼叫 2 次 | 本計劃範圍 2 |
| S2 | 同上,C# 型錄檔內容換成一行亂字 | `.kt` 那行結果不變;`.cs` 那支回報表壞 | 本計劃範圍 2 |
| S3 | 只改一支 `.cs` | 情境題段落 0 段 | 本計劃範圍 2(情境題與選擇點共用取改動段落的函式,預設副檔名只有 `.kt`) |
| S3 | 只改一支 `.kt`(既有情境題測試的輸入) | 情境題段落與改動前相同 | 本計劃範圍 2(共用函式加參數後預設行為不變) |
| S3 | 同一行 C#,六個入口各算一次 | 六次的 `new_sha` 相同 | 既有規格「各入口挑到同一個候選」([[Projects/選擇點存活回指條款_計劃]]) |
| S4 | 沒有 `.lumos/config.json`,改 `.cs` | 不要求;原因含「沒有宣告 C# 測試平台」 | 本計劃範圍 3;工具對沒設定的專案退回 `csharp-xunit` 預設 |
| S4 | `{"test_profile": "csharp-xunt"}`(打錯) | 不要求 | 本計劃範圍 3;工具對沒設定的專案退回 `csharp-xunit` 預設 |
| S4 | `{"test_profile": "csharp-xunit", "test": {"run_cmd": …}}` | 要求 | 本計劃範圍 3 |
| S4 | 宣告了 C# 平台,只改 `App.Tests/VmTests.cs` | 不要求;原因含「改到的行沒有 C# 正式碼」 | 本計劃範圍 3 |
| S4 | 計劃日期 2026-12-07、C# 生效日 2026-12-08 | 不要求 | 本計劃範圍 3 |
| S4 | `LUMOS_CHOICE_SINCE=9999-12-31`、`LUMOS_CHOICE_SINCE_CSHARP=2026-12-01`,改 `.cs` 正式碼 | 推送那一圈照跑;C# 要求 | 本計劃範圍 3(總開關改成逐語言) |
| S4 | `LUMOS_CHOICE_SINCE_CSHARP=2026-12-01`、計劃日期 2026-12-07 | C# 要求;Kotlin 的生效日仍是原值 | 本計劃範圍 3 |
| S5 | 兩平台、條款綁 `android:alphaCase` 與 `api:bravoCase`,改 `.cs` 一行 | 只跑 `api:bravoCase` | 本計劃範圍 3(現在守的測試只留 Kotlin 平台的;改成同語言平台,否則拿別語言的測試跑一定存活) |
| S6 | C# 平台 `run_cmd` 是 `dotnet test --no-build --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 離開碼 2;訊息含 `--no-build` | 實測 2026-12-05:編不過後帶 `--no-build` 拿舊 dll 跑出綠、離開碼 0 |
| S6 | C# 平台 `run_cmd` 是 `dotnet test --filter FullyQualifiedName~{method}` | 離開碼 2;訊息含 `TreatNoTestsAsError` | 實測 2026-12-05:對不到測試時離開碼 0 |
| S6 | C# 平台設 `coverage: true`,`run_cmd` 合規 | 照跑;標準錯誤含一行不支援逐測試覆蓋的提醒 | 本計劃範圍 3(逐測試覆蓋靠 Gradle 的啟動腳本與 JaCoCo) |
| S7 | 樣本 `G(a < b > (c))`、`new List<int>()`、`x => x > 0` 的 `=>`、`s!` | 泛型與 `=>` 與 `s!` 不中;`x > 0` 中比較那一列 | 實測 2026-12-05 語法樹規則 |
| S7 | 樣本 `F(a < b, b > c)`、`(a) - b` | 命中語法錯誤規則;範圍內不產生選擇點 | 實測 2026-12-05 兩種剖錯形狀 |
| S8 | C# 型錄某列「需補的 import」寫 `` `System.Linq` `` | C# 讀表回報問題、整張不用;Kotlin 讀表結果不變 | 本計劃範圍 5 |
| S8 | C# 型錄檔換成壞內容後重新載入自檢模組 | 載入成功;Kotlin 選擇點表與情境決策表照常讀出 | 本計劃範圍 4(情境決策表在工具載入時就經這支自檢模組讀出,載入失敗兩個機制一起壞) |
| S9 | `if (a > b) {` | 第一個候選 `if (a >= b) {` | 本計劃範圍 4(邊界互換排第一,沿用 Kotlin 做法) |
| S9 | `x = a ?? b;` | `x = a!;` 與 `x = b;` 兩個候選 | 實測 2026-12-05 空值類 |
| S9 | `x = F() ?? b;` 換非空斷言 | `x = (F())!;` | 本計劃範圍 5(不是單一記號先包括號) |
| S9 | `var n = a?.M();` | `var n = a!.M();` | 實測 2026-12-05 空值類 |
| S9 | `var v = xs.First();` | `var v = xs.FirstOrDefault();` | 微軟 `Enumerable.First` 文件;實測 2026-12-05 |
| S9 | `s.Equals(t, StringComparison.Ordinal)` | `s.Equals(t, StringComparison.OrdinalIgnoreCase)` | 微軟字串比較最佳做法;實測 2026-12-05 |
| S9 | 兩行 `var ok = a * b` 換行 `is int;`,把 `*` 換成 `+` | 第一行變成 `var ok = (a + b)` | 本計劃範圍 5(C# 換行不結束陳述,不套用換行免括號) |
| S9 | `{ A(); B(); C(); }` 刪 `B();` | `A();` 與 `C();` 原樣留著 | 實測 2026-12-05 陳述刪除 |
| S10 | `var t = $"a{x}" + y;` | 算術列不挑 | 本計劃範圍 5;實測:字串的 `+` 換 `-` 編不過 CS0019 |
| S10 | `var t = 'a' + y;` | 算術列照挑 | 本計劃範圍 5(字元加整數是合法算術) |
| S10 | 改到的行 `using System.Linq;` | 不算改到 | 本計劃範圍 5 |
| S10 | 改到的行 `using var s = Open();` | 算改到 | 本計劃範圍 5(是陳述不是匯入) |
| S10 | `// a > b` 與 `var s = "a > b";` | 不挑 | 既有行為(註解與字串不挑),C# 沿用 |
| S11 | 候選 1 編不過(`Vm.cs(5,20): error CS0019`)、候選 2 編得過 | invalid 1 筆;帳上 `new_sha` 是候選 2 | [[Projects/選擇點存活回指條款_計劃]] S17 的 C# 版 |
| S11 | 全部候選都編不過 | 那一行沒有可用壞法;推送前不擋 | [[Projects/選擇點存活回指條款_計劃]] S17 的 C# 版 |
| S11 | `run_cmd` 為 `dotnet test App.Tests --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 編譯指令 `dotnet build App.Tests` | 本計劃範圍 6 |
| S11 | `run_cmd` 為 `{python} tests/run.py {method}` 且平台是 C# | 不做合批編譯 | 本計劃範圍 6(推不出就不做) |
| S11 | C# 平台設定沒寫 `compile_check`,`run_cmd` 是 `dotnet test` 形狀 | 做合批編譯 | 本計劃範圍 6(預設值改查語言表) |
| S11 | 編譯輸出超過上限、`error CS` 行在被截掉的中段 | 那一行被留下;嫌疑照樣找得到 | 本計劃範圍 6(截斷時留下的行樣式依語言) |
| S7 | C# 型錄的比較列 `CS-1` 在「排第一」對照表裡沒有項目 | 讀表回報問題 | 本計劃範圍 4(Kotlin 的對照表以 Kotlin 列號為鍵,對 C# 不生效) |
| S12 | 壞版輸出只有 `/w/src/App/Vm.cs(5,20): error CS0019: Operator '-' …`、離開碼 1 | 跑不出結果;原因「壞法編不過」;同組停 | 實測 2026-12-05:`dotnet test` 建置失敗沒有 `Build FAILED` 字樣 |
| S12 | 壞版輸出含 `Failed alphaCase` 與 `error CS0019` | 壞法編不過(不是殺掉) | 本計劃〈實務隱患〉判讀錯的方向 |
| S12 | Kotlin 平台壞版輸出含 `error CS1234`、離開碼 1 | 照 Kotlin 原判法,不是編不過 | 本計劃範圍 6(Kotlin 判法不動) |
| S13 | 宣告了 C# 平台,改 `src/App/Vm.cs` | 沒看的檔清單不含它 | 本計劃範圍 7 |
| S13 | 只宣告 Kotlin 平台,改 `src/App/Vm.cs` | 兩處輸出與改動前相同(不列) | 本計劃範圍 7;第 0 層既有行為(副檔名不屬於宣告的語言就不列) |
| S13 | 沒有設定檔,改 `src/App/Vm.cs` | 兩處都沒有沒看的提醒 | 本計劃範圍 7;第 0 層既有行為(沒宣告不判、不唸) |
| S14 | 真的 .NET 9 小方案 | 殺掉、存活、換候選各至少 1 筆;推送前擋存活那行 | 本計劃範圍 8 |

## 回退

語言表的 `csharp` 那一列拿掉(或把 C# 生效日設成很遠的未來:`LUMOS_CHOICE_SINCE_CSHARP=9999-12-31`),C# 檔就回到第 0 層的「沒檢查、有講」;Kotlin 路徑不受影響。已寫進治理帳的 C# 壞法事件留著不刪(只追加帳),沒有讀者會因為它們出錯:判定鍵含檔名,檔不再被掃就不會被查。型錄檔與規則包是新增的檔,留著無害。

## 審計修正紀錄

- 首輪前掃(2026-12-05,一席):①未定義的詞 7、②壞引用 4、③範圍矛盾 6、④現況宣稱不成立或只對一半 9,全部改進本文;另 17 條現況宣稱核對成立。改到核心內容的幾條:第 0 層對沒宣告平台的專案是不判不唸(原稿寫成照列);取改動段落的共用函式要加副檔名參數(原稿寫不動);「排第一」對照表以 Kotlin 列號為鍵、C# 要自己一份;推送那一圈的總開關只看 Kotlin 生效日、要改成逐語言;合批編譯的預設值與截斷時留下的行樣式要一起分語言;括號條款的例子換成改動前會錯的那種。逐條對照在卷證 `governance/review-reports/CSharp選擇點回指/r1-intake.md`。
