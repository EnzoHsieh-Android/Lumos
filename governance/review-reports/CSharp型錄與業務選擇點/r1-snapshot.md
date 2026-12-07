---
type: project
status: todo
created: 2026-12-06
updated: 2026-12-06
tags:
  - type/project
  - status/todo
  - scope/stack-knowledge
lands_in:
  - Systems/csharp規則包
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
  - "[[Projects/選擇點表第三批業務情境寫法_計劃]]"
  - "[[Projects/選擇點表Android業務寫法_計劃]]"
  - "[[Projects/一行多決定漏查量測_計劃]]"
pending_questions:
  - id: Q1
    text: CS-57(拿掉 .RequireAuthorization())撞到 Kotlin 第五批「拿掉權限不是兩邊都合法」與草 76 歸靜態告警的同一把尺:這一版照收(建議),還是整列移去靜態告警?
    class: 需求
    stage: 需求
    status: 已決
    decision: "#d1"
  - id: Q2
    text: 草 48(TransactionScopeAsyncFlowOption.Enabled 換 Suppress)編排方沒有明裁:照工作二十四的建議歸靜態告警(建議),還是另議?
    class: 需求
    stage: 需求
    status: 已決
    decision: "#d2"
decisions:
  - content: CS-57(拿掉 .RequireAuthorization())移去靜態告警、不收,交第 4 層靜態規則包;列號留空號
    id: d1
    context: 第一次定稿照收 CS-57,待決 Q1 問要不要移去靜態告警
    why_chosen: 跟 Kotlin 第五批不收「拿掉權限」同一個概念,且整個 [Authorize] 拿掉已裁歸靜態告警,CS-57 是同一族的最小 API 寫法(對方會談 2026-12-06 裁定)。不選:照收(有實測但等於收故障注入算子)。代價:選擇點不再問端點要不要登入,要等第 4 層的靜態條款
    decided: 2026-12-06
    valid: true
  - content: 草 48(TransactionScopeAsyncFlowOption.Enabled 換 Suppress)歸靜態告警,交第 4 層靜態規則包
    id: d2
    context: 編排方原本沒有明裁,待決 Q2
    why_chosen: 有 await 的交易用 Suppress 連成功路徑都丟例外,沒有合法的另一邊,不是業務選擇(對方會談 2026-12-06 裁定)。不選:收成選擇點、另議。代價:要等第 4 層的靜態條款才有人擋
    decided: 2026-12-06
    valid: true
---
preflight-4: ran
# CSharp型錄與業務選擇點_計劃

## 白話

前半([[Projects/CSharp選擇點回指_計劃]])讓工具對 C# 改到的每一行換上一個壞寫法,看有沒有測試守。第一批表只有運算子、空值、LINQ 與字串這類哪個專案都有的寫法。

後端真正會出事的是另一類:

- 稽核紀錄要不要跟著外層交易回滾。
- 刪主檔時明細跟著刪,還是有明細就擋下。
- POST 能不能自動重試。
- 管理端看不看得到軟刪除的資料。
- 登入但角色不對的人能不能用這個功能。

這些寫法兩邊都編得過,哪邊對要看業務。

這份計劃做四件事:

- **替型錄加 27 列、31 個候選壞法**(`CS-48` 到 `CS-75`,`CS-57` 是空號;型錄從 47 列變 74 列)。每列是一種「語法樹認得出、換一個字就變成另一種業務行為、測試分得出」的寫法,附一句要問作者的業務問題。型錄、規則與樣本以 2026-12-06 第二份可合入差異為準(〈用詞〉w44 差異)。
- **開工前硬門已經過了**:27 列都經工作樹版引擎列出選擇點、實際套上壞法、建置、跑測試(〈開工前硬門〉;收窄規則、撤掉 `CS-57` 之後又重跑一次)。一般寫法 0 個編不過;特殊寫法有四類會編不過,這份對每一類各定一個處理方式。
- **測試總檔兩處寫死 47 列,改成 74**(不改的話合入後必紅)。
- **收一份情境題清單**:機器看長相判不出來的 16 種(存檔放迴圈裡、先刪快取再寫庫、補償順序等)放進 skill 給審查當材料,這一版不接推送閘。

定稿跟草稿不同的地方:

- 草稿寫 29 列、到 `CS-76`(「不是本人就擋」那一列,草案列 77)。實跑的差異沒有那一列,它這一版不收(〈不做〉)。
- 第一次定稿收的 `CS-57`(拿掉 `.RequireAuthorization()`,草 74)2026-12-06 裁定移去靜態告警、交第 4 層靜態規則包(〈不做〉)。列號留空號、後面的列號不往前移(〈用詞〉)。
- 草 48 歸靜態告警、同樣交第 4 層;`ClockSkew` 維持不收。

## 為什麼

總路線第 2 層的後半。前半〈為什麼〉已寫明拆分理由:引擎碰推送閘、要高風險審查;型錄是內容,量大而風險型態不同。前半〈不做〉第一條把業務寫法指到這份計劃。

PRIOR-ART: ①同 repo:Kotlin 型錄第三批定下收列標準(「兩種寫法都合法、編得過、單元測試分得出,哪一個對取決於業務需求,每列寫要詰問作者的那句業務問題;永遠只有一邊對的寫法歸靜態告警,不收」,`skills/kotlin-idioms/checks-catalog.md`〈選擇點表〉第三批那一段),本案照用;「運算元起始」錨點與「(刪掉)」「(拿掉呼叫)」兩個特殊動作是 Kotlin 第一版就有的,「引數」是第二批、「整個呼叫」是第三批加的(查 `check.py` 的提交紀錄:第一版 `8332cc620`、第二批 `a1d222534`、第三批 `4ad615e0e`),詞表兩個語言共用,本案不加新詞。Kotlin 第五批不收 MDroid+ 那類故障注入算子(拿掉權限、塞 null),本案拿它對照授權兩列(〈舊否決比對〉)。②世界解:每列的行為差異出處是微軟官方文件(〈依據來源〉);JWT 驗證旗標已有微軟分析器 CA5404 涵蓋七個裡的四個。編不過的壞法照前半的做法記成狀態交人(Stryker.NET mutant schemata 把編不過的壞法標成建置錯誤狀態),不自動換候選。Stryker.NET 的壞法清單有沒有收這類業務寫法沒查。③一行只挑一個壞法照 Google 差異式變異論文 4.1;同一行先挑兄弟寫法是使用者 2026-11-27 裁的三級挑法,這份不改。

每個機制的撤除條件:

RETIRE-IF:(範圍 1,型錄 27 列)上線滿八週那天(暫填 2027-02-01,合併時核對;推法見〈用詞〉上線日)看治理帳。下面「行數」一律指 choice-kill 壞法事件以(檔, 行指紋)去重後的行數,每行只看最新一筆(同一行沒處置前每趟 choice-kill 都會重跑、多記一筆,不去重會把比例灌大;〈審計修正紀錄〉):某一列去重後 20 行以上、而且超過一半在放行檔標「不適用」或「等價」→ 那一列收窄規則或撤掉;某一列最新一筆是壞法編不過的行數超過那一列行數的三成 → 那一列收窄或撤(`CS-50`、`CS-51`、`CS-67`、`CS-68` 除外:這四列的編不過先走〈不做〉第二條的回頭條件——過一半就評估換候選;評估結論是不做換候選之後,才對它們套這條三成);整批(`CS-48` 起)上線滿八週時去重後少於 5 行 → 整批降成只留情境題清單。

RETIRE-IF:(範圍 2,跟既有列的分工)`CS-15`、`CS-43`、`CS-44` 任何一列被撤或改寫時 → 對應的排除條件(唯一一句、`ToEven` 與 `AwayFromZero`)跟著重看;不重看就會留下沒有任何列管的洞。

RETIRE-IF:(範圍 3,運算式本體排除)C# 有了「編不過自動換同一行下一個候選」之後 → 拿掉 `CS-52`、`CS-55` 的運算式本體與 lambda 本體排除;那時編不過只多花一次建置,不必再用漏挑去換。

RETIRE-IF:(範圍 5,殺傷力紀錄)某一列被撤時,它的探針與輸出一起從驗證筆記移除。

RETIRE-IF:(範圍 6,情境題清單)上線十二週內代碼審的席報告一次都沒引用過 `DS-` 列 → 刪掉那支檔,只在 skill 留一句話。

RETIRE-IF:(範圍 4、7,測試期望與文件同步)對應的機制撤掉時一起撤。

## 用詞

- **草 N**:工作五草案的暫編列號(跳號)。舊報告與輸出檔名用的是這一套。
- **CS-N**:型錄的正式列號,照順序編,跟草 N 不對應(草 54 是 `CS-48`;正式的 `CS-54` 是草 68)。這份一律用正式列號,提到草案時寫「草 N」。
- **空號**:撤掉的列號不補位、後面的列號不往前移。`CS-57` 是空號,寫在型錄〈選擇點表〉說明段的 `已撤列號:CS-57` 那一行,自檢擋它再被用。依據:自檢程式(`configs/ast-grep/kotlin-android/check.py` 的 choice_tables)對選擇點表只查列號格式與重複,不查連號(要求連號的只有 Kotlin 的情境決策表 `D-`);另有「已撤列號、列號不重用」的守衛(第二批計劃範圍 4)。
- **w40 差異**:2026-12-06 第一份可合入差異 `/private/tmp/claude-501/s/634972713162/scratchpad/w40/w40-catalog-29rows.diff`(檔名沿用舊的 29,內容是 28 列、含 `CS-57`):12 支新檔(6 支規則、6 支樣本)加型錄一支修改,增 913 行、刪 1 行。證據在同層 `out/`,探針專案在同層 `work/`。
- **w44 差異**:2026-12-06 第二份可合入差異 `/private/tmp/claude-501/s/634972713162/scratchpad/w44/w44-catalog-27rows.diff`:w40 差異加上運算式本體收窄(範圍 3)、拿掉 `CS-57`(型錄列、規則、樣本標記,撤號行寫 `CS-57`)。這份計劃以它為準。重跑證據在同層 `out/`。
- **探針**:為了實跑自造的最小 C# 專案。auth(授權)、biz(EF Core 與交易、捨入、文化)、biz2(雙候選的另一邊)、cf(把可空警告當錯誤的 biz 變體)、res、res2、res3(外呼韌性與特殊形狀)七個有建置、跑測試;demo、edge 兩個只看引擎挑法、沒編譯。
- **工作樹版引擎**:提交 `61102ad7b` 加上未提交的第 2 層前半引擎改動。`scripts/lumos` 的 sha1 是 `73a776a28e4fe4a3694f7743696db640802aa7f7`(sha256 `40bbf4a349f441ff…`),`scripts/test_lumos.py` 的 sha1 是 `a873d495e529d900a9f57ae526f04e99fdb8541c`;w39 與 wt40 兩個工作樹的這兩支逐位元組相同。`61102ad7b` 本身那份引擎還做不到 C# 的方法名錨點與跑法(方法名定位要求命中以 `.` 開頭、C# 語言表的跑法欄沒有地方讀),w40、w44 的實跑用的都是工作樹版。主線 `c555d354e` 還不含前半(`61102ad7b` 不在它的祖先裡)。
- **w39、wt40**:`/private/tmp/claude-501/s/634972713162/scratchpad/w39/wt` 與 `/private/tmp/claude-501/s/634972713162/scratchpad/w40/wt40`,都是暫存區 `lumos-main` 的工作樹、基底 `61102ad7b`,`scripts/` 兩支是上面那份未提交的引擎。wt40 另放了這份的型錄、規則與樣本改動。
- **編排方(編排者)、對方會談**:編排方是派工給寫稿代理、轉達裁定並抽驗的那個會談;對方會談是負責第 2 層前半與總路線的另一個會談,它的裁定經編排方轉達。這份把對方會談的裁定記成開頭欄位決策(d1、d2);其餘「編排方裁定」指的是派工詞裡寫明的裁定,原文在派工紀錄、不在圖譜。
- **第 4 層靜態規則包**:總路線第 4 層「資安、架構、回合結束檢查」裡的靜態檢查。總路線目前只點名 JWT 等資安靜態檢查;整個 `[Authorize]` 拿掉、`.RequireAuthorization()`、`TransactionScope` 的 `Suppress` 總路線沒寫,要等第 4 層的計劃接收(〈不做〉的回頭條件)。
- **一行只挑一個**:引擎對一行的挑法。先比等級(API 第 1 級;空值與刪陳述第 2 級;運算子第 3 級);同一級裡不同類別用行指紋當種子洗牌;同一類別裡照錨點位置挑最左邊的節點(同一欄時較長的先)。新列都是 API 類或 SBR 類,所以新列跟第一批同屬 API 類時,比的是誰在左邊。
- **類別**:型錄每列「類別」欄的代號,詞表是 `configs/ast-grep/kotlin-android/check.py` 的 `CHOICE_CATEGORIES`、等級在同檔的 `CHOICE_TIERS`(兩個語言共用;C# 型錄說明段「同一行多類可挑時照三級先後挑」那句也列了這三級)。API:兄弟寫法(換成同一個物件上另一個 API,或拿掉呼叫);NUL:空值處理;SBR:刪掉陳述;AOR:算術運算子;ROR:比較運算子;LCR:邏輯連接(`&&`、`||`);UOI:一元運算子(例如拿掉否定 `!`)。
- **上線日、上線滿八週**:這份的型錄列合進主線、開始被 choice-kill 挑到的那天。前半([[Projects/CSharp選擇點回指_計劃]])還沒合併(主線 `c555d354e` 與其後的 `d9cec43ef` 都不含 `61102ad7b`),所以先暫填:C# 生效日照前半的寫法是「前半合進主線的隔天」,引擎目前暫填 `2026-12-07`(m7 的 `_CHOICE_SINCE_CSHARP`),這份最早也要那天才上線,上線日暫填 2026-12-07,滿八週就是 2027-02-01。兩個日期都標「合併時核對」:前半實際合併日或這份實際上線日比暫填晚幾天,撤除條件與回頭條件的日期就一起順延幾天。

## 實測

環境:ast-grep 0.51.2、.NET SDK 9.0.117、net9.0、xunit 2.9.2、EF Core 9 加 SQLite、微軟韌性套件 9.10、ASP.NET Core 測試主機。工作二十四另用 SQL Server 2022 容器。

### 一、三輪探針(實跑前,字串替換換壞法)

| 輪次 | 涵蓋 | 壞法數 | 被殺 | 存活 | 編不過 | 測不了 |
|---|---|---|---|---|---|---|
| 工作五 | 草案 15 列 | 18 | 15 | 2 | 1 | 0 |
| 工作十四 | 工作五沒實測的 18 列 | 38 | 32 | 2 | 3 | 1 |
| 工作二十四 | 剩下 19 列加草 64、收窄後的補測 | 78(彙總表全部) | 66 | 8 | 4 | 0 |

三輪涵蓋的列有重複,所以 15+18+19 不等於 37:工作十四的 18 列(草 54、57、59、60、64、66~71、74~77、79、81、83)加工作二十四的 19 列,兩者不重疊、合起來正好是草 48 到 84 全部 37 列(草 64 兩輪都測,算在工作十四那 18 列裡);工作五那 15 列都在後兩輪重測過的範圍裡面,逐列對應沒核對。

這三輪的壞法都是字串替換換進去的,沒有經過工具自己的挑選與套用;開工前硬門就是為這個設的。

### 二、捨入模式拿掉後的真值表(工作二十四)

`decimal.Round(v, 2, X)` 與 `Math.Round` 的 decimal 多載逐格相同。9 個輸入加 20 萬個隨機三位小數:「不寫模式」跟 `ToEven` 不同的 0 個。所以 `CS-59`、`CS-73` 排除 `ToEven`(等價)與 `AwayFromZero`(拿掉就等於換成 `ToEven`,跟第一批 `CS-44` 的壞法行為完全相同),只收三種無條件模式。

### 三、掃描耗時

只有工作二十一量過 13 條規則(dotnet/eShop 547 支 `.cs`:加規則前中位數 0.113 秒,加後 0.128 秒)。27 條全部加進去之後的耗時放進範圍 5 去量。

## 開工前硬門(已完成)

草稿把「壞法要經過引擎的挑選與套用」定成開工前的硬門。2026-12-06 在工作樹版引擎上走完,**過了**。下面樣本與結果是第一次實跑(w40,當時 28 列、含後來撤掉的 `CS-57`);收窄與撤列之後的重跑見本節最後一小節。

樣本大小:

- 7 個建置跑測試的探針加 2 個只看挑法的探針。
- 壞法事件 77 筆(引擎原始輸出逐筆數),落在 12 支檔(同一支檔在不同探針分開算)、74 行(探針、檔、行三者相同算一行;有 3 行先後跑過兩次,所以 77 筆對 74 行)。舊稿寫的「65 行」對不上原始輸出,不用。
- 衝突掃描:22 支 `.cs`(12 支規則包樣本加 10 支探針原始碼),全部規則命中 791 筆,其中新列 210 筆。
- demo 探針:改到 202 行,其中 53 行有選擇點。

結果:

- **自檢**:整包「選擇點表 75 列、乾節點 3 列、問題 0 個」,離開碼 0;拿 w40 收窄指派左邊與後接 `.Configure` 之前的規則配 w40 樣本報 2 個問題、離開碼 1(證明樣本會咬;`/private/tmp/claude-501/s/634972713162/scratchpad/w40/out/a-selfcheck-oldrules-newsamples.txt`)。編排者在 wt40 親手重跑一致。
- **每列都經引擎**:28 列、32 個候選都由 `choice-points` 列出、`choice-kill` 套上壞法建置跑測試;每個候選至少被一支測試殺掉一次。
- **編不過**:一般寫法以候選計 0/32、以列計 0/28。77 筆事件裡 12 筆是「壞法編不過」,全部落在四類特殊寫法:
  - 可空警告當錯誤的專案(cf 探針):5 行,`CS-50`、`CS-51`、`CS-67`、`CS-68` 四列各有一個候選編不過(CS8619、CS8602)。cf 探針 10 個壞法行裡 8 行編不過,另 3 行是下面兩類。
  - 指派左邊的 `CultureInfo.CurrentCulture = …`(`CS-60`,CS0200)1 行、`AddStandardResilienceHandler()` 後面接 `.Configure`(`CS-55`,CS1929)1 行:w40 已收窄規則,重跑不再命中。
  - switch 運算式分支樣式上的列舉成員(`CS-61`、`CS-62`,CS8510)2 行。
  - 回傳 void 的運算式本體方法或 `Action` lambda(`CS-52` 2 行、`CS-55` 1 行,CS0201)。
- **殺不掉的分類**:存活 7 筆事件。等價 4 行 4 筆(照本節「探針、檔、行三者相同算一行」:`Tx.cs` 最外層 `Required` 換 `RequiresNew` 1 行;`Query.cs` 兩處主鍵查詢 `FirstAsync` 換 `SingleAsync` 3 行,其中一處原始碼在 biz、cf 兩個探針各一行;以原始碼位置算是 3 處);測試太弱 3 行,補了針對性的測試之後都殺掉。
- **衝突**:同一個語法節點被新舊兩列同時命中 0 對,新列彼此 0 對。命中節點從同一行開始的新舊成對 46 種、共 120 對;同一行時照「一行只挑一個」決定誰被挑(〈實務隱患〉)。
- **測試子集**:`-k cs_choice` 570 過 2 紅、`-k catalog` 464 過 1 紅,紅的都是寫死 47 列的兩條(範圍 4);`-k rulepack` 525 過、`-k choice_tables` 21 過。
- **引擎本體不用改**。

逐筆證據:引擎原始輸出 `out/c-<探針>-*.stdout.txt`,彙總 `out/summary.tsv`(有幾筆行號跟原始輸出對不上,以原始輸出為準,見附錄 B)。

### 收窄規則實跑(2026-12-06,定稿時)

運算式本體那一類這次收窄(範圍 3),在 wt40 的規則包複本上實跑:

- 改動存成 `/private/tmp/claude-501/s/634972713162/scratchpad/w42/w42-rule-narrow.diff`(`rs.yml` 兩條規則各多兩道排除、`rs.cs` 多五行樣本)。
- 自檢「75 列(當時還有 `CS-57`)、乾節點 3 列、問題 0 個」,離開碼 0。
- 收窄運算式本體之前的規則(w40 差異版的 `rs.yml`)配 w42 樣本報 3 個問題(三行不該中的被命中),離開碼 1。
- 逐道拿掉:只拿掉運算式本體那道報 2 個問題,只拿掉 lambda 本體那道報 1 個問題。
- 對 9 個探針的原始碼收窄前後各掃一次:只少了 7 筆命中(res3 三筆、edge 四筆),沒有多出來的;原本被殺的 `Rs.cs` 的 `CS-52`、`CS-55` 命中都還在。少掉的 7 筆裡 6 筆是會編不過的形狀,1 筆是回傳值的運算式本體(edge 的 `HttpResponseMessage V09(…) => r.EnsureSuccessStatusCode();`),這一筆本來編得過,是收窄的代價。
- 引擎與建置的重跑見下一小節。

### 收窄與撤 `CS-57` 後重跑(2026-12-06,w44)

在 wt40 套上收窄差異、拿掉 `CS-57`(型錄列、規則、樣本標記,撤號行寫 `CS-57`)之後,用同一份工作樹版引擎重跑。證據在 `/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/`。

- **自檢**:「選擇點表 74 列,乾節點規則 3 列,問題 0 個」,離開碼 0(`selfcheck-new.txt`)。型錄副本把 `CS-57` 列加回時報 5 個問題、其中一個是「已撤、列號不准重用」,離開碼 1(`retired-guard-check.txt`)。
- **兩道排除各改壞一次**:只拿掉運算式本體那道報 2 個問題,只拿掉 lambda 本體那道報 1 個問題,離開碼都是 1;還原後跟改壞前逐位元組相同(`narrow-mutation.txt`)。
- **挑法**:9 個探針重跑 `choice-points`,除了下面 9 行,其餘 242 行挑到的列號、樣板、套完的文字跟 w40 逐字相同,也沒有多挑任何一行(`picks-compare.txt`)。少掉的 9 行:收窄掉的 res3 三行、edge 四行(edge 的 `V09` 是回傳值的運算式本體,收窄的代價);`CS-57` 的 auth 兩行(`Program.cs` 第 15、18 行,現在這兩行沒有選擇點)。
- **全部命中**(不只被挑到的):新舊規則各掃 22 支探針原始碼,少 10 筆、多 0 筆(`hits-scan-diff.txt`)。這 10 筆是上面 9 行加上 demo 的 `app.MapGet("/first", …).RequireAuthorization()`(原本就被 `CS-19` 搶走、沒被挑到)。
- **引擎套用、建置、跑測試**:7 個有建置的探針照 w40 跑過的 74 行用 `--only` 重跑。67 行的判定與殺掉它的測試跟 w40 完全相同(殺掉、存活、編不過都沒變)。其餘 7 行現在沒有選擇點,引擎拒絕跑:`CS-57` 兩行、收窄的 res3 三行,加上 w40 自己先前收窄掉的兩行(cf `Extra.cs` 第 13 行的 `CultureInfo.CurrentCulture = culture;`、res2 `Rs.cs` 第 123 行接 `.Configure` 的那一句;w40 跑那兩個探針時規則還沒收窄,所以原始輸出裡記成編不過)(`rerun-compare.txt`)。
- **測試子集**:`-k cs_choice` 570 過 2 紅、`-k catalog` 464 過 1 紅、`-k rulepack` 525 過、`-k choice_tables` 21 過。紅的就是寫死 47 列的兩條(範圍 4):`t_cs_choice_lang_table` 印出實際 (74, 3);`t_cs_choice_catalog_isolated` 讀表沒有問題、只是列數 74 不等於 47。數字跟 w40 相同,紅的原因只差列數。

## 範圍

前提:第 2 層前半已合併進主線。主線 `c555d354e` 還不含前半;前半合併前這份不動手。合併後先做範圍 8 的開工核對,過了才動範圍 1 到 7。

1. **型錄加 27 列、六支規則檔與六支樣本**(照 w44 差異套用)[[Systems/csharp規則包]]
   - `skills/csharp-idioms/checks-catalog.md`〈選擇點表〉加 `CS-48` 到 `CS-75`(`CS-57` 空號),檔頭列數改 74;說明段的撤號行從 `已撤列號:(無)` 改成 `已撤列號:CS-57`。
   - 規則檔 `configs/ast-grep/csharp-choice/rules-choice/` 底下的 `ef.yml`、`rs.yml`、`au.yml`、`mt.yml`、`tx.yml`、`cc.yml`(新增),`severity` 一律 `hint`;樣本放 `samples/` 同名六支(新增)。`au.yml` 只有 `CS-58` 一條;`au.cs` 的 `RequireAuthorization` 那幾行留著、不帶標記。
   - 條款 S9、S3 的改動行輸入(會進版控,CI 讀得到):從 w40 探針原檔逐位元組複製 8 支到 `configs/ast-grep/csharp-choice/samples/edits/`(新增),檔名寫成「探針-原檔名」:`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)、`configs/ast-grep/csharp-choice/samples/edits/biz-Model.cs`(新增)、`configs/ast-grep/csharp-choice/samples/edits/biz-Money.cs`(新增)、`configs/ast-grep/csharp-choice/samples/edits/biz-Tx.cs`(新增)、`configs/ast-grep/csharp-choice/samples/edits/biz2-Query2.cs`(新增)、`configs/ast-grep/csharp-choice/samples/edits/res-Rs.cs`(新增)、`configs/ast-grep/csharp-choice/samples/edits/auth-ReportsController.cs`(新增)、`configs/ast-grep/csharp-choice/samples/edits/auth-Program.cs`(新增)。行號跟探針原檔相同(〈預期值表〉引的行號 2026-12-06 逐行對過)。這幾支不帶 HIT/MISS 標記;自檢讀標記只看 `samples/` 第一層的 `*.cs`(`check.py` 的 `_choice_sample_marks`),放子目錄不會被當成標記樣本;檔名加探針前綴,不跟六支樣本撞名(掃描結果以檔名比對)。實作時加進去之後自檢仍要 0 問題。
   - 每列「為什麼行為不同」以一句「問」開頭的話寫出要問作者的業務問題。出處欄的「本機 .NET 9 探針實測(草案列 N…)」改成指到這份計劃的〈實測〉〈開工前硬門〉與驗證筆記。
   - 型錄說明段照這次裁定改寫:w40 差異把草 52、72、73、77 寫成「待裁」,改成各自的結論(〈草案 37 列去向〉);「後半批草稿」「第二輪」的分段說法改成「業務寫法 `CS-48` 到 `CS-75` 共 27 列(`CS-57` 空號)」;不出現 `CS-76`。
   - 型錄說明段的錨點清單改成表裡實際用到的七種:第一批的運算子、陳述起始、方法名、條件存取符,加上業務列的整個呼叫、運算元起始、引數(現況寫「五種」卻只列四種,一併改正);候選種類寫成反引號樣板、「(刪掉)」、「(拿掉呼叫)」三種。
   - 型錄〈不收〉那句的理由跟著改到仍成立的說法:`AsNoTracking` 整個呼叫拿掉改成「本案沒收,放情境題 DS-6(計劃〈舊否決比對〉第 10 列)」。`Distinct`、`Trim` 整個呼叫拿掉與 `WhenAll`↔`WhenAny`、`Add`↔`TryAdd` 的原理由是「型別敏感或需要新的錨點種類」:錨點那半在有了「整個呼叫」之後不成立;型別敏感那半沒實測,而且當陳述用時(`await Task.WhenAll(a, b);`、`d.Add(k, v);`)換了推定編得過。仍成立的說法寫不出來,這四項要改成什麼理由或改收,交設計審。
   - 型錄檔頭「後端業務寫法(冪等、補償、對帳捨入規則等)的列另開」那句改成實際收的範圍(〈不做〉偏離總路線那一條)。
   - 型錄說明段寫明三項已知限制與處置:可空警告當錯誤時四列各有一個候選編不過(〈不做〉第二條);列舉成員寫在 switch 標籤或分支樣式上會編不過(〈不做〉第三條);一行只挑一個造成的挑不到與擠掉(〈實務隱患〉)。
2. **跟既有列的分工**(不重疊、不留洞)
   - `CS-53`、`CS-54` 只收大括號區塊裡唯一一句的那種;不是唯一一句的由 `CS-15` 收。
   - `CS-59`、`CS-73` 只收 `ToZero`、`ToNegativeInfinity`、`ToPositiveInfinity`;`ToEven` 與 `AwayFromZero` 互換照舊是 `CS-43`、`CS-44`。
   - `CS-75` 只收不在三個引數的 `decimal.Round`、`Math.Round` 裡的位置。
   - `CS-48`、`CS-64` 排除後面緊接 `ThenInclude` 的;`CS-58` 排除空的 `[Authorize()]`;`CS-60` 排除指派左邊;`CS-55` 排除後面還接別的成員的。
   - 「整個呼叫」的列,呼叫自己是一整句、接收者又不是另一個呼叫時不收(`q.IgnoreQueryFilters();` 拿掉會剩 `q;`)。
   - 不加新類別、新錨點、新特殊動作;第一批 47 列與自檢程式不動;引擎的挑法不動。
3. **收窄 `CS-52`、`CS-55`:運算式本體與 lambda 本體比照「一整句」**
   - 照 `/private/tmp/claude-501/s/634972713162/scratchpad/w42/w42-rule-narrow.diff` 改:呼叫的父節點是運算式本體(`=> …`)或 lambda 的本體、而且接收者不是另一個呼叫時不收;接收者是呼叫(`=> Send().EnsureSuccessStatusCode()`)照收。
   - 樣本 `rs.cs` 加三行不該中、兩行該中。
   - 選這個處理方式的理由見〈不做〉第四條。
4. **測試總檔兩處寫死 47 列改成 74**
   - `scripts/test_lumos.py` 的 `t_cs_choice_lang_table`(「47 列選擇點全是 CS- 開頭」)與 `t_cs_choice_catalog_isolated`(「沒改壞的副本讀得出來(47 列)」)的期望改成 74。兩條都數列數(`len`),空號不影響。
   - 條款 S1–S6、S9、S10、S12、S13 綁的新測試寫在同一支檔。
5. **開工前硬門結果與殺傷力紀錄搬進驗證筆記**
   - 一篇 Verification 筆記:w40 的探針、引擎原始輸出、自檢輸出、衝突統計,與三輪探針的方案和輸出,每列對到它的輸出。
   - 補跑還沒跑的:`CS-58` 的 `AuthenticationSchemes` 引數;27 條規則加進去之後在 dotnet/eShop 上的掃描耗時(照工作二十一的量法);`CS-71` 在 SQL Server 上走一次引擎(w40 只在 SQLite 用預設值加觸發器模擬)。
   - 補跑殺不掉或編不過的形狀:規則排除,或那一列不收。
6. **情境題 16 種收進 skill 當內容**
   - 新增 `skills/csharp-idioms/business-situations.md`(新增),收 `DS-1` 到 `DS-16`(內容照工作五〈只能當情境題的寫法〉)。
   - 四欄:情境、為什麼機器認不出或測試分不出、審查時要看的、出處。
   - 列號對照(一行標題,照工作五草案):DS-1 `SaveChangesAsync` 放在迴圈裡還是迴圈後;DS-2 寫庫又發訊息(outbox 還是存完直接發);DS-3 補償順序;DS-4 開了重試策略時手動交易有沒有包進執行策略;DS-5 交易隔離層級;DS-6 `AsNoTracking()` 要不要加;DS-7 `AsSplitQuery` 與 `AsSingleQuery`;DS-8 讀出來改再存還是資料庫端原子更新;DS-9 先查再寫的去重;DS-10 冪等 key 含不含使用者、同 key 不同內容要不要比雜湊;DS-11 訊息先確認再處理、重複時要不要確認;DS-12 快取先寫庫再失效、防擊穿、滑動過期;DS-13 外呼逾時、退避、斷路門檻的數值;DS-14 自寫重試包住不冪等的呼叫;DS-15 金額分攤最後一筆吃尾差;DS-16「今天」的界線用哪個時區。
   - 不放進型錄檔:型錄檔頭寫明「這支檔只有改動選擇點要讀的兩張表」;放進去又長得像 Kotlin 那張有接閘的情境決策表,會讓人以為有接。
   - 不接推送閘、不出題、不擋。
7. **skill 指路與圖譜寫回**
   - `skills/csharp-idioms/SKILL.md`〈審查鏡頭〉加一段,指到型錄〈選擇點表〉的 `CS-48` 起與情境題那支檔,寫明情境題目前只給審查參考。
   - [[Systems/csharp規則包]] 補:WHY 行(收列標準、每一項不收或緩收的理由、運算式本體收窄);PITFALL 行(可空警告當錯誤的四列、switch 列舉、等價存活);RULE 行(`CS-71` 在 SQLite 要配預設值與觸發器才測得了);新檔的家(含範圍 1 的 `samples/edits/` 8 支)。
8. **前半合併後的開工核對**(開工條件:過了才動範圍 1 到 7)
   - 前半合進主線後,在主線的臨時工作樹套 w44 差異,加上範圍 4 那兩處 47 改 74(試套、不提交),重跑〈開工前硬門〉的挑法比對:9 個探針的 `choice-points`,對照 `/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/picks-compare.txt`(242 行挑法相同、9 行沒有選擇點),再跑自檢與四組子集 `-k cs_choice`、`-k catalog`、`-k rulepack`、`-k choice_tables`。
   - 挑到的列號、樣板、套完的文字任一行不同,或自檢不是「74 列、問題 0 個」,或列出的子集不是 0 紅,就回頭改這份計劃再動手;都相同就把比對輸出存進範圍 5 的驗證筆記。子集的過關數會隨主線新增測試變動,不當開工條件。

## 型錄列一覽

完整列文在 w44 差異的型錄段。這裡只列對照。

| 列號 | 草案列 | 寫法 → 壞法 | 類別/錨點 | 規則檔 |
|---|---|---|---|---|
| CS-48 | 54 | 鏈尾的 `.ThenInclude(…)` → 拿掉呼叫 | API/整個呼叫 | ef.yml |
| CS-49 | 57 | `DeleteBehavior.Restrict` → `Cascade` | API/方法名 | ef.yml |
| CS-50 | 59 | `FirstOrDefaultAsync` → `FirstAsync`、`SingleOrDefaultAsync` | API/方法名 | ef.yml |
| CS-51 | 60 | `SingleAsync` → `SingleOrDefaultAsync`、`FirstAsync` | API/方法名 | ef.yml |
| CS-52 | 66 | 鏈式 `.EnsureSuccessStatusCode()` → 拿掉呼叫 | API/整個呼叫 | rs.yml |
| CS-53 | 67 | 區塊唯一一句 `EnsureSuccessStatusCode();` → 刪掉 | SBR/陳述起始 | rs.yml |
| CS-54 | 68 | 區塊唯一一句 `DisableForUnsafeHttpMethods();` → 刪掉 | SBR/陳述起始 | rs.yml |
| CS-55 | 69 | `.AddStandardResilienceHandler(…)` → 拿掉呼叫 | API/整個呼叫 | rs.yml |
| CS-56 | 71 | `MaxRetryAttempts = N`(N 不是 1)→ `1` | API/運算元起始 | rs.yml |
| CS-57 | 74 | (空號:拿掉 `.RequireAuthorization()`,移去靜態告警) | — | — |
| CS-58 | 75 | `[Authorize(…)]` 的引數 → 刪掉 | API/引數 | au.yml |
| CS-59 | 79 | `decimal.Round(a, b, 三種無條件模式)` → `decimal.Round($A, $B)` | API/運算元起始 | mt.yml |
| CS-60 | 81 | `CultureInfo.CurrentCulture` → `InvariantCulture` | API/方法名 | mt.yml |
| CS-61 | 49 | `TransactionScopeOption.RequiresNew` → `Required` | API/方法名 | tx.yml |
| CS-62 | 50 | `TransactionScopeOption.Required` → `RequiresNew` | API/方法名 | tx.yml |
| CS-63 | 51 | `TransactionScopeOption.Suppress` → `Required` | API/方法名 | tx.yml |
| CS-64 | 53 | `.Include(…)` → 拿掉呼叫 | API/整個呼叫 | ef.yml |
| CS-65 | 55 | `.IgnoreQueryFilters()` → 拿掉呼叫 | API/整個呼叫 | ef.yml |
| CS-66 | 56 | `DeleteBehavior.Cascade` → `Restrict` | API/方法名 | ef.yml |
| CS-67 | 58 | `FirstAsync` → `FirstOrDefaultAsync`、`SingleAsync` | API/方法名 | ef.yml |
| CS-68 | 61 | `SingleOrDefaultAsync` → `SingleAsync`、`FirstOrDefaultAsync` | API/方法名 | ef.yml |
| CS-69 | 62 | `.IsUnique()` → 拿掉呼叫 | API/整個呼叫 | cc.yml |
| CS-70 | 63 | `.IsConcurrencyToken()` → 拿掉呼叫 | API/整個呼叫 | cc.yml |
| CS-71 | 64 | `.IsRowVersion()` → 拿掉呼叫 | API/整個呼叫 | cc.yml |
| CS-72 | 65 | `….OriginalValue = 版本;` → 刪掉 | SBR/陳述起始 | cc.yml |
| CS-73 | 78 | `Math.Round(a, b, 三種無條件模式)` → `Math.Round($A, $B)` | API/運算元起始 | mt.yml |
| CS-74 | 80 | `CultureInfo.InvariantCulture` → `CurrentCulture` | API/方法名 | mt.yml |
| CS-75 | 84 | 三種無條件模式(不在三個引數的 Round 裡)→ `AwayFromZero` | API/方法名 | mt.yml |

27 列,候選 31 個(`CS-50`、`CS-51`、`CS-67`、`CS-68` 各兩個,其餘各一個)。

## 草案 37 列去向

| 去向 | 草案列 | 數量 |
|---|---|---|
| 收 | 49、50、51、53~69、71、75、78~81、84 | 27 |
| 不收 | 52(catch 裡裸 `throw;`)、73(`ClockSkew`) | 2 |
| 這一版不收、另案 | 77(沒有 else 的 `if (…) return Forbid();`) | 1 |
| 歸靜態告警 | 48(`AsyncFlowOption.Enabled` 換 `Suppress`)、72(JWT 七個驗證旗標)、74(拿掉 `.RequireAuthorization()`,第一次定稿的 `CS-57`)、76(整個 `[Authorize]` 拿掉) | 4 |
| 緩收 | 70(取消權杖換 `default`)、82 與 83(`UtcNow` 與 `Now` 互換) | 3 |

## 不做

- **草 77(「不是本人就擋」的 `Forbid`)這一版不收**。草稿判它有合法的另一邊、該收,但 w40 差異沒有它:沒進過規則包、沒經引擎實跑、對第二批的撞點沒量。收進來就是帶著推定上線。判定理由與收窄方式(只認 `Forbid`)留在〈舊否決比對〉第 9 列,另案時照用。

REVISIT:2027-02-05 草 77 另案:用收窄成只認 `Forbid` 的規則進規則包、在工作樹版引擎上走一次 w40 的實跑(含 `TypedResults.Forbid()` 與大括號形狀),過了再開小計劃收成 `CS-76`。

- **C# 編不過時自動換候選:這一版不做**。可空警告當錯誤的專案,`CS-50`、`CS-51`、`CS-67`、`CS-68` 四列各有一個候選會編不過(實測 CS8619、CS8602)。這一版的處理:
  - 四列照樣留在清單,兩個候選都留(拿掉會編不過的那一個,在沒把可空警告當錯誤的專案就少問一題)。
  - 挑到會編不過的那個候選時,那一行記「壞法編不過」(跑不出結果),推送前跟其他跑不出結果一樣要人處置;同一行的另一個候選不會自動補跑(前半〈不做〉:C# 不做合批編譯、不換候選)。
  - 沒處置之前,這一行每趟 choice-kill 都會重跑(跑不出結果一律重跑),挑法用行指紋當種子、每次挑到同一個候選,所以帳上同一行會一直追加同樣的「壞法編不過」事件。下面的回頭條件與撤除條件因此都以(檔, 行指紋)去重後的行數算。
  - 人怎麼處置:讀型錄那一列的業務問題,看另一個候選的行為有沒有測試守(例:`FirstOrDefaultAsync` 換 `FirstAsync` 編不過時,看有沒有「同條件兩筆要報錯」這種守 `SingleOrDefaultAsync` 那一邊的測試)。有就放行,理由寫「不適用:可空警告當錯誤,這個候選編不過;另一個候選由 <測試名> 守」;沒有就補那支測試,或在放行理由寫明沒人守。
  - 型錄說明段寫明這四列與處置方式(範圍 1)。
  - 不做的理由:要換候選得替 C# 做合批編譯或解析並改寫使用者的測試指令,前半設計審在這裡連兩輪被打穿;Kotlin 的換候選是建在 Gradle 能機械推出只編譯指令上。

REVISIT:2027-03-05 讀治理帳 `CS-48` 到 `CS-75` 的 choice-kill 壞法事件,先以(檔, 行指紋)去重、每行只看最新一筆(分母是去重後的行數、扣掉最新一筆是基準不綠沒跑的;分子是最新一筆為壞法編不過的行數):去重後滿 30 行而且比例超過兩成,或 `CS-50`、`CS-51`、`CS-67`、`CS-68` 任一列去重後編不過的行數超過那一列行數的一半,就開計劃評估 C# 編不過自動換同一行下一個候選。

- **列舉成員寫在 switch 上(`CS-61`、`CS-62` 與第一批 `CS-41` 到 `CS-44` 同族):這一版不收窄,寫進已知限制**。`TransactionScopeOption.RequiresNew => …` 換成 `Required => …`,而同一個 switch 已經有 `Required` 那一支時,實測 CS8510(官方訊息:這個樣式到不了,已被 switch 運算式前面的分支處理;〈依據來源〉)。switch 陳述裡重複的 `case` 標籤是另一個錯誤碼,官方文件是 CS0152(這份沒實測)。不收窄的理由:
  - 誤判方向:編不過記成「壞法編不過」交人,不會記成殺掉,也不會記成存活;不會讓人以為有測試守住。
  - 代價:每碰到一次多一次失敗的建置加一次放行。業務程式對交易選項、刪除行為、捨入模式做 switch 的少見(w40 的 9 個探針裡只有 cf 刻意寫的一處)。
  - 收窄得排除「在 case 標籤或分支樣式裡、而且兄弟成員也在同一個 switch」的成員存取,要動同族的第一批 `CS-41` 到 `CS-44`(本計劃範圍 2 寫明第一批不動、條款 S5 守);只收窄新列會讓同族兩套規則。只排除「在 case 標籤或分支樣式裡」比較簡單,但兄弟成員不在同一個 switch 時本來編得過,會白白少挑。
  - 不用改引擎。

REVISIT:2027-03-05 讀治理帳列舉成員列(`CS-41` 到 `CS-44`、`CS-49`、`CS-61` 到 `CS-63`、`CS-66`、`CS-75`)的壞法編不過事件,有任何一筆落在 switch 的標籤或分支樣式上,就開另案把兩批列舉列一起收窄。

- **回傳 void 的運算式本體(`CS-52`、`CS-55`):選收窄,不寫成已知限制**(範圍 3)。理由:
  - 這個形狀跟已經排除的「呼叫自己是一整句」是同一種毛病(拿掉之後剩一個不能當陳述的運算式,CS0201),用同一個判法(接收者不是另一個呼叫)延伸過去,規則多兩道排除就好,不用改引擎、不碰第一批。
  - 誤判方向:少挑。語法樹分不出運算式本體回不回傳值,回傳值的(`HttpResponseMessage V(…) => r.EnsureSuccessStatusCode();`、`Func` 的 lambda)也一起不挑,那些本來編得過、可以問「非成功回應要不要丟出去」。實跑裡這種 1 筆(edge 探針)。
  - 不收窄的代價是每次一個失敗建置加一次放行,而且 `void Check(…) => r.EnsureSuccessStatusCode();` 這種「包一層檢查」的寫法在呼叫外部服務的程式裡常見;寧可少挑一種較少見的回傳值寫法。
- **JWT、整個 `[Authorize]`、`CS-57`、catch 裡裸 `throw;`、`ClockSkew`、草 48**(編排方裁定;`CS-57` 與草 48 是 2026-12-06 對方會談裁的,見開頭欄位決策 d1、d2;理由見〈舊否決比對〉與〈依據來源〉):
  - catch 裡裸 `throw;` 不收:最常見的形狀編不過(try 裡直接 return 時刪掉是 CS0161,工作五、工作二十四兩次實測);壞法留下的是「吞掉例外」,CA1031 把它當缺陷,比較接近只有一邊對。
  - JWT 七個驗證旗標歸靜態告警:把驗證關掉沒有合法的另一邊;CA5404 已涵蓋四個;`ValidateIssuerSigningKey` 關掉後一般測試殺不掉(工作二十四)。
  - `ClockSkew` 不收(2026-12-06 對方會談裁定維持):比照 Kotlin 第五批不收「退避策略與延遲數字(只能讀設定值)」;本案另補理由:連續數值,壞法只能換成另一個任意數字,存活只說明沒有邊界測試,問不出業務題(〈舊否決比對〉第 8 列)。
  - 整個 `[Authorize]` 拿掉歸靜態告警:理由見〈舊否決比對〉第 2 列。
  - `CS-57`(拿掉 `.RequireAuthorization()`,草 74)移去靜態告警、不收,交第 4 層靜態規則包:跟 Kotlin 第五批不收「拿掉權限」是同一個概念,而且整個 `[Authorize]` 拿掉已裁歸靜態告警,`CS-57` 是它在最小 API 的寫法、同一族(〈舊否決比對〉第 3 列)。列號留空號(〈用詞〉)。
  - 草 48(非同步延續 `Enabled` 換 `Suppress`)歸靜態告警,交第 4 層靜態規則包:有 await 的交易用 `Suppress` 連成功路徑都丟例外,不是業務選擇。
  - 這份計劃不建靜態告警條款。四項(JWT、整個 `[Authorize]`、`CS-57`、草 48)交總路線第 4 層的靜態規則包(我在 `skills/csharp-idioms/SKILL.md` 搜 `Authorize`、`JWT`、`TransactionScope`、`CA5404` 都是 0 筆)。

REVISIT:2027-01-31 第 4 層靜態規則包開工時,替歸靜態告警的四項(JWT 驗證旗標、整個 `[Authorize]` 拿掉、拿掉 `.RequireAuthorization()`、非同步延續換 `Suppress`)開條款:JWT 先接 CA5404;另外三項查有沒有現成分析器,沒有就評估用語法樹規則當告警。

- **冪等、補償、訊息重送、快取一致、JWT 不收成選擇點列(明文偏離總路線)**:總路線第 2 層把型錄寫成「含後端業務寫法(冪等、補償、對帳捨入、訊息重送、快取一致、JWT 驗證)」,型錄檔頭也說後端業務寫法(冪等、補償、對帳捨入規則等)另開這份。這份只收了對帳捨入這一類(`CS-59`、`CS-73`、`CS-75` 與文化格式兩列)。其餘幾類是業務規則或設定,不是單行寫法互換挑得出的選擇點,這一批不收:
  - 冪等(DS-10)、補償(DS-3)、訊息重送(DS-11)、快取一致(DS-12):收成情境題給審查看(範圍 6);真要守住靠總路線第 3 層的測試守衛,或之後另開的業務情境列。
  - JWT 驗證旗標:交第 4 層靜態規則包(本節上一條)。
  - 總路線那句由對方會談合第 2 層時一起改;型錄檔頭那句在範圍 1 照這裡改寫。

REVISIT:2027-03-05 總路線第 3 層的測試守衛計劃開好之後,看冪等、補償、訊息重送、快取一致四類有沒有被它接走;沒有就另開計劃,評估這四類改用業務情境列還是測試守衛來收。

- **取消權杖換 `default` 緩收**(編排方裁定):兩個引數的 `GetAsync(…, ct)` 換了編不過(CS0121,工作十四);命中面太廣,會搶走同一行更有價值的列(工作二十一:對 7 列同行);前半〈不做〉也把「`CancellationToken` 換 `None`」列為會掛住。

REVISIT:2027-03-05 取消權杖那一列:看能不能把規則限定在「多載不會撞」的呼叫(三個引數以上、或 EF 的 `…Async(ct)`),而且只在同一行沒有別的 API 類命中時才挑;兩樣都做得到就補測後收。

- **`UtcNow` 與 `Now` 互換緩收**(編排方裁定):機器時區是 UTC 時(多數 CI),四種寫法有三種存活,剩下那種只靠斷言 `Kind` 才殺得掉(工作十四、二十四)。前半〈不做〉已把它列為「看機器時區」。

REVISIT:2027-03-05 `UtcNow` 與 `Now` 互換那兩列:查治理帳裡接入的 C# 專案有幾個在 CI 設了非 UTC 時區,或有沒有辦法只挑回傳 `DateTime` 的位置;有其一就補測後收。

- **情境題 16 種不接推送閘**(編排方裁定):現有情境題整條鏈(題號、讀表、切段)寫死 Kotlin;前半條款還明定改動只有 `.cs` 時情境題段落回空。要接得另做一條鏈。

REVISIT:2027-02-05 數代碼審席報告引用 `DS-` 列的次數;三次以上就另開計劃,評估替 C# 接情境題的閘。

- **不加新錨點、不改引擎、不改挑法**。屬性型的列(`[ConcurrencyCheck]`、`[Timestamp]`、`[Required]`、`[Range]`)語法樹認得出,但四份材料都沒寫規則、沒測。

REVISIT:2027-03-05 屬性型的併發列(`[ConcurrencyCheck]`、`[Timestamp]`):看治理帳 `CS-70`、`CS-71` 有沒有 choice-kill 壞法事件(choice-points 唯讀、不寫帳,只能看 choice-kill);有的話替屬性寫法補規則與探針。

- **不收第三方套件專屬寫法**(FluentValidation、MassTransit、Polly v7)。`CS-56` 的 `MaxRetryAttempts` 是 Polly v8 與微軟韌性套件共用的屬性名,兩邊都實測過,算例外。
- **不收 `(double)` 轉型混進金額計算**:先前調研連中點案例都殺不掉(工作五轉述)。
- **不加乾節點、不重複第一批已有的列**。

## 實務隱患

- **一行只挑一個:新列在某些寫法挑不到、舊列被擠掉**。
  - 規則(〈用詞〉):先比等級;同一級不同類別用行指紋洗牌;同一類別裡挑錨點最左邊的節點。新列多半跟第一批同屬 API 類,同一行時誰在左邊誰被挑。
  - 新列挑不到的實例(w40 demo 探針):`db.Orders.OrderBy(o => o.Seq).FirstOrDefaultAsync(…)` 挑 `CS-27`,`CS-50` 挑不到;`name.ToUpper() + amount.ToString("N2", CultureInfo.CurrentCulture)` 挑 `CS-36`,`CS-60` 挑不到;`…OriginalValue = versions.First();` 挑 `CS-19`(API 第 1 級贏過 SBR 的 `CS-72`);`(await http.SendAsync(req)).EnsureSuccessStatusCode();` 整句只中 `CS-15`。
  - 舊列被擠掉的實例:`db.Orders.Include(o => o.Lines).First(…)` 挑 `CS-64`,`CS-19` 被擠掉;新的 API 列跟 `CS-15`(刪整句)同行時一律新列贏。
  - 代價:被跳過的那一列在那一行沒有被問到;整條鏈寫在同一行時只有最左邊的 API 列會被問。一個方法一行的鏈式寫法各列各自挑得到(w40 biz 探針的 `CS-50` 就是這樣挑到的)。每列在探針裡都至少有一個真命中被挑到,沒有整列永遠挑不到的。
  - 這一版不另案:三級挑法是使用者 2026-11-27 裁的;Kotlin 量過一次,同一行有兩類以上而被藏起來、要多跑才冒出存活的行佔有壞法行數 2.8%,低於 3% 門檻,維持一行一個([[Projects/一行多決定漏查量測_計劃]])。C# 沒量。

REVISIT:2027-03-05 對一個接入的真實 C# 專案照 [[Projects/一行多決定漏查量測_計劃]] 的量法數「`CS-48` 起的列有命中、卻因同類別較左的列被挑走」的行;佔有壞法行數超過 3% 就另開計劃評估同一行的挑法。

- **資料遷移/相容**:純新增列。新列多半是 API 類(第 1 級),同一行原本挑到第一批運算子或刪陳述的,上線後會改挑新列;有效處置以(檔, 行指紋)為鍵:殺掉與放行過的行改挑新列之後照舊算數、不重跑(被問到的業務題換了,舊的殺掉證據照樣沿用);只有存活、而且不是依覆蓋判的,會因為壞法換了而變成沒紀錄、重跑一次(`scripts/lumos` 的 `_choice_disposition` 只在這種情況比壞法;[[Projects/選擇點挑法易混淆寫法優先_計劃]] 的 WHY 不選「殺掉與放行也一起比壞法」)。前半的 C# 生效日是前半合進主線的隔天(程式目前暫填 2026-12-07,合併時照前半範圍 8 核對),這份上線時 C# 的帳應該很少。

REVISIT:2027-03-05 讀治理帳 C# 的殺掉紀錄,數「殺掉時的壞法是第一批的列、現在挑到的是 `CS-48` 起的新列」的行;超過 10 行就開計劃評估要不要讓這類行重問一次新列的業務題。
- **併發**:已排除:不新增共用可變狀態,只加表列、規則檔與文件。
- **外部呼叫**:已排除:不新增外呼,規則由既有的語法樹掃描一起跑。
- **不可逆操作**:已排除:只新增檔與表列,測試期望改兩個數字。
- **資安護欄**:已排除:這份加的是「拿授權寫法當壞法問測試」的型錄列,不實作登入、權限、付款或對外呼叫的功能。
- 已排除:金流:這份不碰任何付款、扣款或退款程式;風險掃描命中的是預期值表 S9 引用的探針測試名 `Tx62_NothingKeptWhenPaymentDeclined`,那是交易選項列 `CS-62` 的樣本測試,用「付款被拒」當情境問巢狀交易要不要一起回滾,沒有真的金流。
- 已排除:對外送出:這份不新增任何送出動作(寄信、推播、外呼都沒有);`CS-52` 到 `CS-56` 是把呼叫外部服務的寫法(檢查回應碼、重試設定)當壞法換掉、問使用者自己的測試殺不殺得掉,choice-kill 跑的是使用者專案原有的測試指令,本計劃沒有寫任何重試或送出的程式路徑,重試風暴與收端去重問題碰不到。
- 已排除:不可逆:還原提交就拿掉新增的型錄列、規則檔、樣本與文件;已經寫進使用者治理帳的 choice-kill 事件是只追加的紀錄,還原後同一行改挑回第一批的列,殺掉與放行照〈資料遷移/相容〉那條的規則沿用、存活重跑一次,不需要人去改帳或改資料庫。風險掃描命中的「遷移」指的是處置紀錄的相容與 EF 的 `Migrations/` 資料夾,不是資料遷移。
- **守衛面(碰到)**:這份新增的列會進 choice-kill 這道推送前的問答,壞法存活或編不過都要人處置才能推;另外改測試總檔 `scripts/test_lumos.py`。處理:誤擋的逃生口是既有的放行,理由照〈不做〉第二條的寫法(「不適用:…由 <測試名> 守」或寫明沒人守);放行與殺掉都以(檔, 行指紋)記進治理帳,繞過有痕;改測試總檔走 anchor approve(使用者簽),見上面「改測試總檔要簽章」那條。這份不改引擎、不改挑法(〈不做〉),守衛的判法本身不動。
- **效能**:新列是加進既有語法樹掃描的規則,choice-kill 每一行仍只挑一個壞法、跑一次使用者的測試,不因列數變多而多跑;多出來的成本是每列多一道語法樹比對。
- **資源**:這份只新增靜態的規則檔、樣本檔與文件,不開連線、不持有檔案或鎖。
- **前半還沒進主線**:主線 `c555d354e` 沒有前半的計劃、`Systems/csharp規則包` 與 C# 語言表;w40 的實跑是在工作樹版引擎上做的。前半合併後先做範圍 8 的開工核對(挑法比對、自檢、列出的四組子集 0 紅),對不上就回頭改這份再動手。
- **改測試總檔要簽章**:`scripts/test_lumos.py` 是錨點檔,改兩處期望與新增測試都要走 anchor approve(使用者簽)。
- **編不過的壞法**:四類特殊寫法的處理見〈不做〉第二到第四條(可空警告當錯誤、switch 列舉、運算式本體)與範圍 2(指派左邊、後接 `.Configure` 已在規則收窄);w40 沒經引擎編譯驗證的兩個邊角:自家同名方法 `repo.FirstAsync(…)` 會被 `CS-67` 命中(換了多半編不過或等價)、`case DeleteBehavior.Cascade:` 換值後可能變重複的 `case` 標籤(官方文件的錯誤碼是 CS0152,沒實測;併在 switch 那條回頭條件)。帳上與印出的原因只有一份「壞法編不過:輸出有編譯錯誤行:…」:前半合併版引擎(m7)在摘錄開頭已經是同一個原因標籤時不再重複(`scripts/lumos` 的 `_choice_kill_reason`、`_choice_cs_judge` 的說明)。
- **等價與存活的處置成本**:`CS-62` 最外層、`CS-67` 與 `CS-50` 的主鍵查詢會讓人放行寫「等價」;`CS-69` 先查再寫的寫法存活到有並行測試為止;`CS-71` 在用 SQLite 跑測試的專案要配預設值與更新觸發器才測得了,沒配就每次都要人處置。
- **授權只剩 `CS-58` 一列**:拿掉 `.RequireAuthorization()` 移去靜態告警之後,選擇點只問「登入就能用,還是要特定角色或政策」(`CS-58`)。

REVISIT:2027-01-31 第 4 層替 `.RequireAuthorization()` 開靜態條款時,一起評估帶政策名的 `.RequireAuthorization("AdminOnly")` 要不要比照 `CS-58` 收成「只拿掉引數」的選擇點(先在探針上實測殺得掉)。

- **遷移檔**:工作二十一在 eShop 上看到 `CS-49` 的 7 筆命中有 6 筆落在 `Migrations/` 的自動產生檔。前半的引擎會排除(遷移資料夾、`.Designer.cs`、`ModelSnapshot.cs`),不會多出要處置的行。

REVISIT:2027-02-01 上線滿八週(上線日暫填 2026-12-07,合併時核對;實際上線晚幾天就順延幾天,推法見〈用詞〉上線日):看治理帳 `CS-48` 起各列 choice-kill 事件以(檔, 行指紋)去重後的行數、其中放行為「等價」「不適用」的比例、最新一筆是壞法編不過的比例,照範圍 1 的撤除條件逐列處理。

## 依據來源

網址沿用工作五、二十四記過的;標「只看摘要」的是它們沒開原頁。這次定稿只為 C# 錯誤碼(CS8510、CS0152)上網開了兩頁微軟官方文件(2026-12-06),其餘沒有重開。

| 機制 | 依據 | 出處 |
|---|---|---|
| 收列標準(兩邊都合法、測試分得出、每列寫業務問題;只有一邊對的歸靜態告警) | Kotlin 第三批定案原文 | `skills/kotlin-idioms/checks-catalog.md`;[[Projects/選擇點表第三批業務情境寫法_計劃]] |
| 故障注入類(拿掉權限)不當選擇點 | Kotlin 第五批不收 MDroid+ 算子 | [[Projects/選擇點表Android業務寫法_計劃]];https://arxiv.org/abs/1801.06267 |
| 收 27 列、31 個候選(開工前硬門的結果) | 每列經工作樹版引擎列出、套用、建置、跑測試,每個候選至少被殺一次 | 實測 2026-12-06:w40 在工作樹版引擎上跑 7 個探針,77 筆壞法事件,證據 `/private/tmp/claude-501/s/634972713162/scratchpad/w40/out/summary.tsv` 與 c-*.stdout.txt;收窄與撤 `CS-57` 後 w44 重跑,證據 `/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/` 的 c-*.stdout.txt 與 rerun-compare.txt |
| CS-61~63 交易 | Required 沿用既有交易、RequiresNew 一律新開、Suppress 不帶交易 | https://learn.microsoft.com/en-us/dotnet/api/system.transactions.transactionscopeoption (工作五開過原頁) |
| CS-65 | 全域篩選用於軟刪除與多租戶,`IgnoreQueryFilters` 對單一查詢關掉 | https://learn.microsoft.com/en-us/ef/core/querying/filters (工作五開過原頁) |
| CS-49、CS-66 | 必要關聯預設 Cascade;其餘丟 `DbUpdateException` | https://learn.microsoft.com/en-us/ef/core/saving/cascade-delete (工作五開過原頁) |
| CS-70、CS-71 | 更新時多帶版本欄,零筆受影響就丟併發例外;SQLite 沒有原生自動更新的版本欄 | https://learn.microsoft.com/en-us/ef/core/saving/concurrency (工作五開過原頁) |
| CS-72 | 官方教學把頁面帶回的版本指派給 `OriginalValue` | https://learn.microsoft.com/en-us/aspnet/core/data/ef-rp/concurrency (只看摘要) |
| CS-54、CS-55 | 標準韌性處理器預設對所有 HTTP 方法重試;`DisableForUnsafeHttpMethods` 關掉 POST 等的重試 | https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience (工作五開過原頁) |
| CS-56 | 合法範圍 1 到 2147483647,預設 3 | https://www.pollydocs.org/strategies/retry (只看摘要);工作十四三條路實跑 |
| `CS-57` 移去靜態告警、不收 | 跟 Kotlin 第五批不收「拿掉權限」同一個概念;整個 `[Authorize]` 拿掉已裁歸靜態告警,同一族 | 2026-12-06 對方會談裁定(開頭欄位決策 d1);[[Projects/選擇點表Android業務寫法_計劃]] |
| `CS-57` 留空號、不重新編號 | 自檢對選擇點表只查列號格式與重複、不查連號;撤號行加列號不重用的守衛 | `configs/ast-grep/kotlin-android/check.py` 的 choice_tables 與 _choice_retired_problems;[[Projects/選擇點表第二批常見誤用寫法_計劃]] 範圍 4;實測 2026-12-06:w44 型錄副本把 `CS-57` 列加回,自檢報「已撤、列號不准重用」,離開碼 1 |
| 草 48 歸靜態告警 | 有 await 的交易用 `Suppress` 連成功路徑都丟例外,沒有合法的另一邊 | 2026-12-06 對方會談裁定(開頭欄位決策 d2);實測 2026-12-05:工作二十四把有 await 的交易換成 `Suppress`,成功路徑也丟例外 |
| CS-59、CS-73、CS-75 排除 ToEven 與 AwayFromZero | 不寫模式等於 `ToEven` | https://learn.microsoft.com/en-us/dotnet/api/system.midpointrounding ;工作二十四真值表實跑 |
| CS-48、CS-50~53、CS-58、CS-60、CS-64、CS-67~69、CS-74 | 沒有專門講這個選擇的官方句子,靠實跑分得出 | 實測 2026-12-06:w40 探針逐列殺掉,見〈預期值表〉S9 各列 |
| 可空警告當錯誤的四列留在清單、編不過記狀態交人 | 前半 C# 不做合批編譯、不換候選;Stryker.NET 把編不過的壞法標成建置錯誤狀態 | [[Projects/CSharp選擇點回指_計劃]];https://stryker-mutator.io/docs/stryker-net/technical-reference/mutant-schemata/ |
| 編不過自動換候選的回頭門檻(去重後滿 30 行、超過兩成) | Kotlin 編不過過三成就重評位元碼層做法([[Systems/規格閘]]);兩成是本案自訂、沒有校準,由回頭條件重看;30 行是讓比例不被三五行左右;以(檔, 行指紋)去重是因為跑不出結果的行每趟都重跑、帳上重複追加 | [[Systems/規格閘]];`scripts/lumos` 的 `_choice_kill_pick`(跑不出結果一律重跑)與 `_choice_pick_iter`(行指紋當種子) |
| switch 列舉寫成已知限制、不收窄 | 編不過記成狀態、不會誤記殺掉;收窄要動第一批同族列 | 實測 2026-12-06:w40 cf 探針 switch 運算式兩行 CS8510;`configs/ast-grep/csharp-choice/rules-choice/api.yml` |
| CS8510 與 CS0152 的語意 | CS8510「The pattern is unreachable. It has already been handled by a previous arm of the switch expression or it is impossible to match.」(switch 運算式);switch 陳述重複的 `case` 標籤是 CS0152「The label 'label' already occurs in this switch statement」;被前面的 `case` 涵蓋、到不了的是 CS8120 | https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/compiler-messages/pattern-matching-warnings ;https://learn.microsoft.com/en-us/dotnet/csharp/misc/cs0152 (2026-12-06 開過原頁;CS0152 沒有本機實測) |
| 運算式本體與 lambda 本體比照「一整句」收窄 | 同一種編不過(CS0201),延伸既有的接收者判法 | 實測 2026-12-06:w42 收窄後自檢 0 問題、收窄前的規則(w40 差異版)配 w42 樣本 3 問題;w44 撤 `CS-57` 後逐道拿掉各自翻紅(2 個、1 個問題),證據 `/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/narrow-mutation.txt` |
| 同一行的挑法不改、不另案 | 三級挑法是使用者裁的;Kotlin 量過被藏起來的行 2.8% 低於 3% | [[Projects/選擇點挑法易混淆寫法優先_計劃]];[[Projects/一行多決定漏查量測_計劃]] |
| 測試總檔兩處 47 改 74 | 合入 27 列後這兩條斷言必紅 | 實測 2026-12-06:w44 子集 `-k cs_choice` 570 過 2 紅、`-k catalog` 464 過 1 紅,紅的就是這兩條(斷言印出實際 (74, 3)) |
| 草 77 這一版不收 | 沒進規則包、沒經引擎實跑 | 實測 2026-12-06:w40、w44 差異都只到 CS-75 |
| 整個 `[Authorize]` 拿掉歸靜態告警 | 「Having authorization required by default is more secure than relying on new controllers and Razor Pages to include the `[Authorize]` attribute」;要公開的端點明寫 `[AllowAnonymous]` | https://learn.microsoft.com/en-us/aspnet/core/security/authorization/secure-data (工作二十九開過原頁) |
| JWT 歸靜態告警 | CA5404 抓把 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 設成 false | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5404 (工作二十四開過原頁) |
| catch 裡裸 `throw;` 不收 | CA1031 修法:「catch a more specific exception, or rethrow the general exception as the last statement in the `catch` block」 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca1031 (工作二十九開過原頁) |
| `ClockSkew` 不收 | 比照 Kotlin 第五批「退避策略與延遲數字(只能讀設定值)」;本案另補:連續數值問不出業務題 | `skills/kotlin-idioms/checks-catalog.md` |
| 取消權杖與 `UtcNow`、`Now` 緩收 | 編不過、命中面太廣、看機器時區 | [[Projects/CSharp選擇點回指_計劃]] |
| 情境題放獨立一支檔、不接閘 | 型錄檔頭寫明只有兩張表;前半條款規定 `.cs` 改動時情境題回空 | `skills/csharp-idioms/checks-catalog.md`;[[Projects/CSharp選擇點回指_計劃]] |
| 撤除門檻(上線滿八週、去重後 20 行、一半、三成、5 行、十二週) | 比照前半「連續兩個月超過一半」的形狀,數字沒校準,由上線滿八週那條回頭條件重看 | [[Projects/CSharp選擇點回指_計劃]] |
| 引擎錨點、套用與挑法 | 錨點與套用函式、三級先後、同類取最左 | `scripts/lumos`;[[Systems/規格閘]] |

沒查到:`EnsureSuccessStatusCode`、`[Authorize]` 引數的專門官方句子;Stryker.NET 壞法清單有沒有這類業務寫法;ast-grep 官方文件(規則寫法都以實掃為準)。

## 舊否決比對

查法(2026-12-06):用工作樹 wt40 的 lumos 對當時的主線 `9ebab289955fc35086fc62b480f5c1e8b7b187aa` 的圖譜跑 `lumos rejections`(539 條 WHY 行裡放棄的方案加其他段)、`lumos decisions`(總路線、選擇點存活回指條款、第三批、挑法、Android 業務、kotlin規則包、改動選擇點母計劃)、`lumos contracts`(總路線、kotlin規則包、規格閘、guard-kill、母計劃)與 10 組 `lumos search`。前半計劃與 [[Systems/csharp規則包]] 主線還沒有,另對 wt40(提交 `61102ad7b`)的圖譜查 decisions 與 contracts:都沒有登記。主線後來前進到 `c555d354e`;它比 `9ebab2899` 多出的 27 行 WHY 與否決(設計審輕量檔、規格閘卡點、C# 檢查閘一類)逐行讀過,跟選擇點型錄無關,沒有新撞點。撞到的逐條:

| # | 舊決定(出處) | 說什麼 | 這份 |
|---|---|---|---|
| 1 | [[Systems/kotlin規則包]] 第三批 WHY:不選「永遠只有一邊對的寫法(歸靜態告警)」 | 沒有合法另一邊的不當選擇點 | 照用。草 48、72、76 歸靜態告警;草 52 不收。 |
| 2 | 同上,套到整個 `[Authorize]` 拿掉(草 76) | 它有合法的另一邊嗎? | 沒有:公開端點在框架裡有明寫的標記 `[AllowAnonymous]`,官方也建議預設全擋,「沒標就是漏」不問業務就能判。歸靜態告警。 |
| 3 | [[Systems/kotlin規則包]] 第五批 WHY:不選 MDroid+ 那類故障注入算子(「拿掉權限、塞 null 不是兩邊都合法的業務選擇」);同一把尺套到 `CS-57` | 拿掉授權呼叫算故障注入嗎? | **撞到,已裁(2026-12-06,決策 d1):`CS-57` 移去靜態告警、不收**,交第 4 層靜態規則包。照第 2 列的尺,它跟草 76 同一族。`CS-58`(刪掉角色或政策引數、留下 `[Authorize]`)不撞:另一邊「登入就能用」是常見的合法設計。`CS-50`、`CS-67` 等改成會回空值的候選不算「塞 null」:兩種查詢都是框架提供、各有合法用途。 |
| 4 | [[Projects/選擇點存活回指條款_計劃]] WHY:否決「編不過記成跑不出結果交人處置」 | Kotlin 編不過要在測試前換候選 | 不重提:C# 這個做法是前半已經重提並代決的(2026-12-05),這份沿用;把「自動換候選」寫進〈不做〉並附回頭條件。 |
| 5 | [[Systems/規格閘]] 與 [[Projects/選擇點挑法易混淆寫法優先_計劃]] WHY:同一行照三級先後挑,否決「各類機會相等」「依歷史存活率排序」「型錄加等級欄」 | 挑法是使用者 2026-11-27 裁的 | 不動挑法;新列不加等級欄;擠掉的代價寫進〈實務隱患〉。 |
| 6 | [[Systems/規格閘]] 選擇點變異回報修補 WHY:否決「讓 ROR 類別提前(動 11-27 使用者裁的三級挑法)」 | 不准為了某類多被挑而改先後 | 不讓新列提前,也不讓被擠掉的舊列提前。 |
| 7 | [[Projects/一行多決定漏查量測_計劃]]:被藏起來的行 2.8% 低於 3%,維持一行一個 | Kotlin 的量測結論 | 照用;C# 沒量,附回頭條件照同一個量法量。 |
| 8 | Kotlin 型錄的時間類:乾節點 A-4「時間長短的壞法多半只讓測試變慢或掛住」;不收清單的論文附錄 A.1.4 時間類;第五批不收「退避策略與延遲數字(只能讀設定值)」 | 時間數值不當選擇點 | `ClockSkew` 比照不收(編排方裁定)。A-4 的理由對它不成立(邊界 token 殺得掉,工作二十四)。比照的是第五批那一條(原文「退避策略與延遲數字(只能讀設定值)」);本案另補理由:連續數值,壞法只能換成另一個任意數字,存活只說明「30 秒到 5 分鐘之間沒有邊界測試」,問不出業務題。逾時、退避、斷路門檻同理,放情境題 `DS-13`。 |
| 9 | 套第 1 列的尺到草 77(「不是本人就擋」) | 它有合法的另一邊嗎? | 有(草稿的判定照留):資料本來就給所有登入者看、擁有者條件寫在查詢裡回 404、交給資源授權處理器,三種設計都不寫這個 if;靜態告警判不了(沒有「這筆資料是私有的」的標記)。只認 `Forbid`,`Unauthorized`、`Challenge` 跟 `[Authorize]` 同一題、沒實測,不收。這一版因為沒實跑而不收(〈不做〉第一條)。 |
| 10 | 前半〈不做〉(wt40 圖譜):`DateTime.Now`↔`UtcNow`、`CancellationToken` 換 `None` 不收;`Distinct`/`Trim`/`AsNoTracking` 整個呼叫拿掉「需要新的錨點種類」;C# 編不過不換候選;後端業務寫法另開 | 第一批的界線 | 不翻案:時間與取消權杖這份寫成緩收、各附回頭條件;「整個呼叫」是 Kotlin 第三批已建、詞表共用,不算新錨點(那三個寫法這份沒收,`AsNoTracking` 放情境題 `DS-6`);後端業務就是這份。 |

`lumos decisions` 只有 [[Projects/改動選擇點都要有需求守住_計劃]] 有兩條(不另做讀 PIT 報告、選擇點用來回指規格),跟這份不衝突。`lumos contracts` 只有 guard-kill 有兩條合約(退出碼優先序、`--json` 只印一行),這份不碰。

## 驗收條款

- [S1] [scope:1] 當讀 C# 型錄〈選擇點表〉時,檔頭列數 應 等於表裡的列數(74);`CS-48` 到 `CS-75` 除了 `CS-57` 每一列 應 在規則包裡有同列號的規則、規則包 不得 有多出的列號;撤號行 應 是 `已撤列號:CS-57`、表與規則包 不得 有 `CS-57`;這 27 列的「為什麼行為不同」欄 應 以「問」開頭、出處欄 應 含至少一個網址或「實測」字樣;型錄全文 不得 出現「待裁」與 `CS-76`;型錄說明段 應 含「可空警告當錯誤」「switch」「最左邊」三組字樣、錨點清單 應 列出表裡實際用到的七種錨點、候選種類 應 含「(拿掉呼叫)」 [test:t_cs_choice_biz_rows_wellformed]
- [S2] [scope:1] 當用真的語法樹工具掃六支新樣本時,每一個標記命中的位置 應 命中標的列號、每一個標記不中的位置 不得 命中;自檢 應 回報 74 列、問題 0 個;把任何一個命中標記改成不中時 應 回報問題而且離開碼不是 0 [test:t_cs_choice_biz_samples]
- [S3] [scope:1] 當掃含 catch 裡的 `throw;`、JWT 驗證旗標設成 true、`ClockSkew` 指派、單獨的 `[Authorize]`、`TransactionScopeAsyncFlowOption.Enabled`、鏈式的 `.RequireAuthorization()`、引數位置的 `ct`、`DateTime.UtcNow` 與 `DateTime.Now`、`if (ownerId != me) return Forbid();` 的樣本時,這些節點 應 沒有 `CS-48` 起的命中 [test:t_cs_choice_biz_excluded_shapes]
- [S4] [scope:2] 當全部規則一起掃樣本時,`CS-48` 起的列跟其他列命中同一個節點的 應 是 0 對;大括號裡不是唯一一句的 `resp.EnsureSuccessStatusCode();` 應 只中 `CS-15`、是唯一一句的 應 只中 `CS-53`;三個引數的 `decimal.Round` 帶 `AwayFromZero` 不得 中 `CS-59` 而成員名 應 中 `CS-44`、帶 `ToZero` 應 中 `CS-59` 而 不得 中 `CS-75`;`q.IgnoreQueryFilters();` 單獨一句 不得 中 `CS-65`;`CultureInfo.CurrentCulture = own;` 不得 中 `CS-60` [test:t_cs_choice_biz_no_same_node]
- [S5] [scope:2] 當讀 `CS-48` 起的列時,類別 應 只有 API、SBR,錨點 應 只有方法名、整個呼叫、陳述起始、運算元起始、引數;自檢程式的錨點詞表、特殊動作表、類別等級表 應 跟改動前相同;第一批 47 列的列文與規則 應 跟改動前逐位元組相同 [test:t_cs_choice_biz_no_new_vocab]
- [S6] [scope:3] 當掃 `void Verify(HttpResponseMessage r) => r.EnsureSuccessStatusCode();`、`Action<HttpResponseMessage> Verifier() => r => r.EnsureSuccessStatusCode();`、`void AddDefaults(IHttpClientBuilder b) => b.AddStandardResilienceHandler();` 時,`CS-52`、`CS-55` 不得 命中;`void Check() => Send().EnsureSuccessStatusCode();` 應 命中 `CS-52`、`void AddPay(IServiceCollection s) => s.AddHttpClient<Pay>().AddStandardResilienceHandler();` 應 命中 `CS-55`;把規則裡運算式本體或 lambda 本體的排除任拿掉一道時,自檢 應 回報問題 [test:t_cs_choice_biz_expr_body]
- [S7] [scope:4] 當用真的 C# 型錄與規則包讀表時,選擇點表 應 是 74 列而且全部以 `CS-` 開頭、乾節點 應 是 3 列而且全部以 `CA-` 開頭 [test:t_cs_choice_lang_table]
- [S8] [scope:4] 當讀表模組讀沒改壞的 C# 型錄副本時,應 讀得出來、選擇點 應 是 74 列;C# 型錄副本改壞時 Kotlin 的讀表結果 不得 改變 [test:t_cs_choice_catalog_isolated]
- [S9] [scope:1] 當把〈預期值表〉S9 各列的改動行交給 `choice-points` 的挑選與套用時,27 列每一列 應 至少產生一個候選、挑到的列號與套完的文字 應 等於〈預期值表〉;換行的鏈式寫法 應 把錨點行算在方法名那一行;呼叫自己是一整句、接收者不是另一個呼叫時 不得 產生候選 [test:t_cs_choice_biz_edits]
- [S10] [scope:2] 當改動行是 `var a = db.Orders.Include(o => o.Lines).First(o => o.Id == id);` 時,列出選擇點 應 挑 `CS-64`、不得 挑 `CS-19`;是 `var a = await db.Orders.OrderBy(o => o.Seq).FirstOrDefaultAsync(o => o.Id == id);` 時 應 挑 `CS-27`;六個入口([[Projects/CSharp選擇點回指_計劃]] S3:列出選擇點、跑壞法、推送前判定、放行、存活判讀材料、人裁指定選擇點)應 挑到同一個壞法;同一份 Kotlin 改動的結果 應 跟改動前相同 [test:t_cs_choice_biz_pick_stable]
- [S11] [scope:5] 當讀驗證筆記時,27 列每一列 應 對得到至少一個「編得過、被測試殺掉」的引擎輸出、〈預期值表〉S9 各列來源欄標「手動(S11)」的殺掉它的測試 應 在驗證筆記對得到;四類編不過的形狀 應 各有一筆輸出與處理方式;`CS-58` 的 `AuthenticationSchemes`、27 條規則的掃描耗時、`CS-71` 在 SQL Server 走引擎 應 各有補跑結果,殺不掉或編不過的形狀 應 已從規則排除或那一列不收 [manual:在暫存區的探針方案補跑這三項,連同 w40 與三輪輸出檔整理進 Verification 筆記]
- [S12] [scope:6] 當讀情境題那支檔時,列編號 應 是 `DS-1` 到 `DS-16` 連號、四欄 應 齊全;改動只有 `.cs` 檔時情境題的段落計算 應 仍然回空;C# 型錄檔 不得 有〈情境決策表〉一節、每列「對應決策表」欄 應 仍是 — [test:t_cs_situations_content_only]
- [S14] [scope:8] 當前半合進主線、在主線上套 w44 差異重跑 9 個探針的 `choice-points` 時,挑到的列號、樣板、套完的文字 應 跟 w44 的比對結果逐行相同、自檢 應 回報 74 列與問題 0 個、範圍 8 列出的四組子集 應 0 紅;有任何一項不符時 不得 動範圍 1 到 7 [manual:前半合併後在主線臨時工作樹套 w44 差異與兩處 47 改 74,重跑 9 個探針的 choice-points、自檢與四組子集,跟 w44 picks-compare 逐行比,結果存進驗證筆記]
- [S13] [scope:7] 當讀 `skills/csharp-idioms/SKILL.md` 時,〈審查鏡頭〉一節 應 指到型錄〈選擇點表〉與情境題那支檔、應 寫明情境題目前只給審查參考;情境題那支檔與六支規則檔、六支樣本、`samples/edits/` 的 8 支改動行輸入 應 都有守檔節點 [test:t_cs_skill_points_to_catalog]

## 預期值表

S9 與 S3 自動測試的輸入一律指會進版控的檔:`configs/ast-grep/csharp-choice/samples/edits/<探針>-<原檔名>`(範圍 1 新增的 8 支,從 w40 探針 `/private/tmp/claude-501/s/634972713162/scratchpad/w40/work/<探針>/src/` 底下的原檔逐位元組複製,行號相同;暫存區探針只當來源)。「樣本」指 w44 差異的六支樣本(實作後在 `configs/ast-grep/csharp-choice/samples/`),以那一行的原文為準。S9 的預期欄只寫自動測試驗得到的部分(挑到的列號與套完的文字);「被哪支測試殺掉」要 .NET SDK 才驗得到(CI 沒有),寫在來源欄、標「手動(S11)」,由 S11 的驗證筆記對;殺掉它的測試與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w40/out/` 的 c-*.stdout.txt。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S9 | 該挑 CS-48:`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 13 行 `.ThenInclude(l => l.Product)`(上一行 `.Include(o => o.Lines)`) | 挑 CS-48、拿掉這一段呼叫 | 手動(S11,CI 驗不到):被 Q48_PrintShowsProductNames 殺掉;型錄 CS-48;c-biz-2.stdout.txt |
| S1 | 讀實作後的 C# 型錄 | 檔頭寫 74 列、表裡 74 列;撤號行寫 `已撤列號:CS-57`,表裡沒有 CS-57;其餘 27 列每列的「為什麼行為不同」以「問」開頭;全文沒有「待裁」也沒有 CS-76 | 本計劃範圍 1(型錄說明段照這次裁定改寫) |
| S1 | w40 差異原樣的型錄 | 不過:說明段還有「待裁」 | 附錄 B 第 7 條;w40 差異型錄段 |
| S5 | 讀 CS-48 起 27 列的類別與錨點 | 類別只有 API、SBR;錨點只有方法名、整個呼叫、陳述起始、運算元起始、引數 | 本計劃範圍 2(不加新類別、新錨點) |
| S5 | 比對第一批 CS-1 到 CS-47 的列文與規則 | 跟改動前逐位元組相同 | 本計劃範圍 2(第一批不動) |
| S13 | 讀 skills/csharp-idioms/SKILL.md〈審查鏡頭〉 | 指到型錄〈選擇點表〉與情境題那支檔,寫明情境題只給審查參考 | 本計劃範圍 7(skill 指路) |
| S13 | 對情境題那支檔、六支規則檔、六支樣本、`samples/edits/` 的 8 支查守檔節點 | 每支都有家(Systems/csharp規則包 的 about_code 列了它) | 本計劃範圍 7;紀律區塊鐵則 5 每支檔有家 |
| S2 | 不該挑 CS-48:樣本 ef.cs 的 `q.ThenInclude(l => l.Product);`(單獨一句、接收者不是呼叫) | CS-48 不中 | 範圍 2「整個呼叫」一整句不收 |
| S9 | 該挑 CS-49:`configs/ast-grep/csharp-choice/samples/edits/biz-Model.cs`(新增)第 45 行 `.OnDelete(DeleteBehavior.Restrict);` | 挑 CS-49、換成 `Cascade` | 手動(S11,CI 驗不到):被 M49_CustomerWithOrdersCannotBeDeleted 殺掉;型錄 CS-49;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-49:樣本 ef.cs 的 `var x = MyMode.Restrict;` | CS-49 不中(自訂列舉的同名成員) | 型錄 CS-49 規則只認 `DeleteBehavior.` |
| S9 | 該挑 CS-50(候選 `FirstAsync`):`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 42 行 `.FirstOrDefaultAsync(c => c.Code == code);`(上一行 `db.Coupons.OrderBy(c => c.Seq)`) | 挑 CS-50 | 手動(S11,CI 驗不到):被 Q50_UnknownCouponIsNull 殺掉;型錄 CS-50;c-biz-2.stdout.txt |
| S9 | 該挑 CS-50(候選 `SingleOrDefaultAsync`):`configs/ast-grep/csharp-choice/samples/edits/biz2-Query2.cs`(新增)第 13 行同一種寫法 | 挑 CS-50 | 手動(S11,CI 驗不到):被 Q50v_ForCart_DuplicateTakesEarliest 殺掉;型錄 CS-50;c-biz2-1.stdout.txt |
| S2 | 不該挑 CS-50:樣本 ef.cs 的 `var h = await FirstOrDefaultAsync(id);`(自家方法、沒有接收者) | CS-50 不中 | 型錄 CS-50 規則只認 `$R.` 與 `$R?.` |
| S9 | 該挑 CS-51(候選 `SingleOrDefaultAsync`):`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 53 行 `.SingleAsync(x => x.ExternalRef == externalRef);` | 挑 CS-51 | 手動(S11,CI 驗不到):被 Q51_UnknownRefThrowsNotFound 殺掉;型錄 CS-51;c-biz-2.stdout.txt |
| S9 | 該挑 CS-51(候選 `FirstAsync`):`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 61 行同一種寫法 | 挑 CS-51 | 手動(S11,CI 驗不到):被 Q51_DuplicateRefThrows 殺掉;型錄 CS-51;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-51:樣本 ef.cs 的 `var k = db.Orders.Single(o => o.Id == id);` | CS-51 不中(同步版歸 CS-21) | 型錄說明段:CS-50、CS-51 是 CS-20、CS-21 的非同步版 |
| S9 | 該挑 CS-52:`configs/ast-grep/csharp-choice/samples/edits/res-Rs.cs`(新增)第 25 行 `.EnsureSuccessStatusCode()`(上一行 `await (await http.GetAsync("/price/" + sku, ct))`) | 挑 CS-52、拿掉呼叫 | 手動(S11,CI 驗不到):被 R52_ChainedCheckThrowsOn500 殺掉;型錄 CS-52;c-res-1.stdout.txt |
| S2 | 不該挑 CS-52:樣本 rs.cs 的 `resp.EnsureSuccessStatusCode();`(一整句) | CS-52 不中(歸 CS-15 或 CS-53) | 本計劃範圍 2(跟既有列的分工) |
| S9 | 該挑 CS-53:`configs/ast-grep/csharp-choice/samples/edits/res-Rs.cs`(新增)第 19 行 lambda 區塊裡唯一一句 `r.EnsureSuccessStatusCode();` | 挑 CS-53、刪掉整句 | 手動(S11,CI 驗不到):被 R53_LambdaBlockThrowsOn404 殺掉;型錄 CS-53;c-res-1.stdout.txt |
| S2 | 不該挑 CS-53:樣本 rs.cs 的 `if (strict) resp.EnsureSuccessStatusCode();`(沒有大括號) | CS-53 不中 | 型錄 CS-53 只收大括號區塊的直接子陳述 |
| S9 | 該挑 CS-54:`configs/ast-grep/csharp-choice/samples/edits/res-Rs.cs`(新增)第 94 行 lambda 區塊裡唯一一句 `options.Retry.DisableForUnsafeHttpMethods();` | 挑 CS-54、刪掉整句 | 手動(S11,CI 驗不到):被 R54_LambdaPostNotResent 殺掉;型錄 CS-54;c-res-1.stdout.txt |
| S2 | 不該挑 CS-54:樣本 rs.cs 的 `o.Retry.DisableForUnsafeHttpMethods();`(同一區塊還有別句) | CS-54 不中(歸 CS-15) | 本計劃範圍 2(跟既有列的分工) |
| S9 | 該挑 CS-55:`configs/ast-grep/csharp-choice/samples/edits/res-Rs.cs`(新增)第 103 行 `.AddStandardResilienceHandler();`(上一行 `.ConfigurePrimaryHttpMessageHandler(primary)`) | 挑 CS-55、拿掉呼叫 | 手動(S11,CI 驗不到):被 R55_Occasional503IsRetried 殺掉;型錄 CS-55;c-res-4-final.stdout.txt |
| S2 | 不該挑 CS-55:樣本 rs.cs 的 `services.AddHttpClient("quote").AddStandardResilienceHandler().Configure(o => { });` | CS-55 不中(後面還接別的成員) | 範圍 2;w40 實測 CS1929 |
| S9 | 該挑 CS-56:`configs/ast-grep/csharp-choice/samples/edits/res-Rs.cs`(新增)第 110 行 `options.Retry.MaxRetryAttempts = 3;` | 挑 CS-56、換成 `1` | 手動(S11,CI 驗不到):被 R56_ThreeFailuresThenSuccess 殺掉;型錄 CS-56;c-res-1.stdout.txt |
| S2 | 不該挑 CS-56:樣本 rs.cs 的 `o.Retry.MaxRetryAttempts = 1;` | CS-56 不中(本來就是 1) | 型錄 CS-56 |
| S3 | `configs/ast-grep/csharp-choice/samples/edits/auth-Program.cs`(新增)第 15 行鏈式的 `.RequireAuthorization();`(上一行是 `app.MapGet("/api/me/orders", …)`) | `CS-48` 起的列都不中;choice-points 這一行沒有選擇點 | 〈不做〉`CS-57` 移去靜態告警;實測 2026-12-06:/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/c-auth.stdout.txt |
| S9 | 該挑 CS-58:`configs/ast-grep/csharp-choice/samples/edits/auth-ReportsController.cs`(新增)第 15 行 `[Authorize(Roles = "Admin")]` | 挑 CS-58、刪掉引數剩 `[Authorize]` | 手動(S11,CI 驗不到):被 A58_NormalUserGets403OnAllReports 殺掉;型錄 CS-58;c-auth-1.stdout.txt |
| S2 | 不該挑 CS-58:樣本 au.cs 的 `[Authorize()]` | CS-58 不中 | 本計劃範圍 2(跟既有列的分工) |
| S9 | 該挑 CS-59:`configs/ast-grep/csharp-choice/samples/edits/biz-Money.cs`(新增)第 8 行 `decimal.Round(amount / 30m, 0, MidpointRounding.ToZero);` | 挑 CS-59、換成 `decimal.Round(amount / 30m, 0)` | 手動(S11,CI 驗不到):被 N59_PointsNeverRoundUp 殺掉;型錄 CS-59;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-59:樣本 mt.cs 的 `var a = decimal.Round(v, 2, MidpointRounding.AwayFromZero);` | CS-59 不中(歸 CS-44) | 〈實測〉二真值表 |
| S9 | 該挑 CS-60:`configs/ast-grep/csharp-choice/samples/edits/biz-Money.cs`(新增)第 32 行 `amount.ToString("N2", CultureInfo.CurrentCulture);` | 挑 CS-60、換成 `InvariantCulture` | 手動(S11,CI 驗不到):被 N60_GermanUserSeesGermanFormat 殺掉;型錄 CS-60;c-biz-4-final.stdout.txt |
| S2 | 不該挑 CS-60:樣本 mt.cs 的 `CultureInfo.CurrentCulture = own;` | CS-60 不中(指派左邊) | 範圍 2;w40 實測 CS0200 |
| S9 | 該挑 CS-61:`configs/ast-grep/csharp-choice/samples/edits/biz-Tx.cs`(新增)第 60 行 `TransactionScopeOption.RequiresNew);` | 挑 CS-61、換成 `Required` | 手動(S11,CI 驗不到):被 Tx61_AuditKeptWhenOrderFails 殺掉;型錄 CS-61;c-biz-tx.stdout.txt |
| S2 | 不該挑 CS-61:樣本 tx.cs 的 `var m1 = MyFlow.RequiresNew;` | CS-61 不中(自訂列舉) | 型錄 CS-61 |
| S9 | 該挑 CS-62:`configs/ast-grep/csharp-choice/samples/edits/biz-Tx.cs`(新增)第 78 行巢狀的 `TransactionScopeOption.Required);` | 挑 CS-62、換成 `RequiresNew` | 手動(S11,CI 驗不到):被 Tx62_NothingKeptWhenPaymentDeclined 殺掉;型錄 CS-62;c-biz-tx.stdout.txt |
| S2 | 不該挑 CS-62:樣本 tx.cs 的 `var own = f.Required;` | CS-62 不中(別的型別的同名成員) | 型錄 CS-62 |
| S9 | 該挑 CS-63:`configs/ast-grep/csharp-choice/samples/edits/biz-Tx.cs`(新增)第 88 行 `TransactionScopeOption.Suppress))` | 挑 CS-63、換成 `Required` | 手動(S11,CI 驗不到):被 Tx63_MetricKeptWhenOrderFails 殺掉;型錄 CS-63;c-biz-tx.stdout.txt |
| S2 | 不該挑 CS-63:樣本 tx.cs 的 `new TransactionScope(TransactionScopeAsyncFlowOption.Suppress)` | CS-63 不中 | 型錄 CS-63;草 48 歸靜態告警 |
| S9 | 該挑 CS-64:`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 25 行 `.Include(o => o.Lines)`(上一行 `db.Orders.AsNoTracking()`) | 挑 CS-64、拿掉呼叫 | 手動(S11,CI 驗不到):被 Q64_DetailShowsTwoLines 殺掉;型錄 CS-64;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-64:樣本 ef.cs 的 `var c = await db.Orders.Include(o => o.Lines).ThenInclude(l => l.Product).ToListAsync(ct);` | CS-64 不中(後面緊接 `ThenInclude`) | 範圍 2;工作二十四實測 CS1061 |
| S9 | 該挑 CS-65:`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 36 行 `.IgnoreQueryFilters()` | 挑 CS-65、拿掉呼叫 | 手動(S11,CI 驗不到):被 Q65_AdminSeesDeletedOrders 殺掉;型錄 CS-65;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-65:樣本 ef.cs 的 `q.IgnoreQueryFilters();` | CS-65 不中(一整句) | 本計劃範圍 2(跟既有列的分工) |
| S9 | 該挑 CS-66:`configs/ast-grep/csharp-choice/samples/edits/biz-Model.cs`(新增)第 42 行 `.OnDelete(DeleteBehavior.Cascade);` | 挑 CS-66、換成 `Restrict` | 手動(S11,CI 驗不到):被 M66_DeletingOrderRemovesItsLines 殺掉;型錄 CS-66;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-66:樣本 ef.cs 的 `….OnDelete(DeleteBehavior.ClientCascade);` | CS-66 不中 | 型錄 CS-66 |
| S9 | 該挑 CS-67(候選 `FirstOrDefaultAsync`):`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 73 行 `.FirstAsync(n => n.CustomerId == customerId);`(上一行 `db.Orders.OrderByDescending(o => o.Id)`) | 挑 CS-67 | 手動(S11,CI 驗不到):被 Q67_MissingOrderThrows 殺掉;型錄 CS-67;c-biz-2.stdout.txt |
| S9 | 該挑 CS-67(候選 `SingleAsync`):`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 78 行同一種寫法 | 挑 CS-67 | 手動(S11,CI 驗不到):被 Q67_LatestOfManyOrders 殺掉;型錄 CS-67;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-67:樣本 ef.cs 的 `var o2 = db.Orders.First(o => o.Id == id);` | CS-67 不中(同步版歸 CS-19) | 型錄說明段 |
| S9 | 該挑 CS-68(候選 `SingleAsync`):`configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs`(新增)第 82 行 `.SingleOrDefaultAsync(a => a.Email == email);` | 挑 CS-68 | 手動(S11,CI 驗不到):被 Q68_UnknownEmailIsNull 殺掉;型錄 CS-68;c-biz-2.stdout.txt |
| S9 | 該挑 CS-68(候選 `FirstOrDefaultAsync`):`configs/ast-grep/csharp-choice/samples/edits/biz2-Query2.cs`(新增)第 48 行同一種寫法 | 挑 CS-68 | 手動(S11,CI 驗不到):被 Q68v_ForCheckout_DuplicateThrows 殺掉;型錄 CS-68;c-biz2-1.stdout.txt |
| S2 | 不該挑 CS-68:樣本 ef.cs 的 `var v = db.Orders.SingleOrDefault(o => o.Id == id);` | CS-68 不中(同步版) | 型錄說明段 |
| S9 | 該挑 CS-69:`configs/ast-grep/csharp-choice/samples/edits/biz-Model.cs`(新增)第 47 行 `.IsUnique();` | 挑 CS-69、拿掉呼叫 | 手動(S11,CI 驗不到):被 M69_SameKeyTwiceKeepsOne 殺掉;型錄 CS-69;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-69:樣本 cc.cs 的 `b.Entity<Payment>().HasIndex(p => p.Key).IsUnique(false);` | CS-69 不中 | 型錄 CS-69 |
| S9 | 該挑 CS-70:`configs/ast-grep/csharp-choice/samples/edits/biz-Model.cs`(新增)第 49 行 `.IsConcurrencyToken();` | 挑 CS-70、拿掉呼叫 | 手動(S11,CI 驗不到):被 M70_SecondEditorIsBlocked 殺掉;型錄 CS-70;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-70:樣本 cc.cs 的 `….IsConcurrencyToken(false);` | CS-70 不中 | 型錄 CS-70 |
| S9 | 該挑 CS-71:`configs/ast-grep/csharp-choice/samples/edits/biz-Model.cs`(新增)第 51 行 `.IsRowVersion()`(版本欄配預設值與更新觸發器) | 挑 CS-71、拿掉呼叫 | 手動(S11,CI 驗不到):被 M71_SecondSheetEditorIsBlocked 殺掉;型錄 CS-71;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-71:樣本 cc.cs 的 `pb.IsRowVersion();` | CS-71 不中(一整句) | 本計劃範圍 2(跟既有列的分工) |
| S9 | 該挑 CS-72:`configs/ast-grep/csharp-choice/samples/edits/biz-Model.cs`(新增)第 98 行 `db.Entry(doc!).Property(d => d.Version).OriginalValue = clientVersion;` | 挑 CS-72、刪掉整句 | 手動(S11,CI 驗不到):被 M72_StaleVersionIsBlocked 殺掉;型錄 CS-72;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-72:樣本 cc.cs 的 `if (strict) db.Entry(doc).Property(d => d.Version).OriginalValue = clientVersion;` | CS-72 不中(沒有大括號) | 型錄 CS-72 |
| S9 | 該挑 CS-73:`configs/ast-grep/csharp-choice/samples/edits/biz-Money.cs`(新增)第 15 行 `Math.Round(amount / 30m, 0, MidpointRounding.ToZero);` | 挑 CS-73、換成 `Math.Round(amount / 30m, 0)` | 手動(S11,CI 驗不到):被 N73_PointsNeverRoundUp 殺掉;型錄 CS-73;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-73:樣本 mt.cs 的 `var g = m.Round(v, 2, MidpointRounding.ToZero);`(自家方法) | CS-73 不中 | 型錄 CS-73 |
| S9 | 該挑 CS-74:`configs/ast-grep/csharp-choice/samples/edits/biz-Money.cs`(新增)第 34 行 `amount.ToString("N2", CultureInfo.InvariantCulture);` | 挑 CS-74、換成 `CurrentCulture` | 手動(S11,CI 驗不到):被 N74_ExportFormatFixedOnGermanMachine 殺掉;型錄 CS-74;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-74:樣本 mt.cs 的 `var own = m.InvariantCulture;` | CS-74 不中 | 型錄 CS-74 |
| S9 | 該挑 CS-75:`configs/ast-grep/csharp-choice/samples/edits/biz-Money.cs`(新增)第 22 行 `Math.Round(units / 12m, MidpointRounding.ToZero);` | 挑 CS-75、換成 `AwayFromZero` | 手動(S11,CI 驗不到):被 N75_BoxesAlmostThree 殺掉;型錄 CS-75;c-biz-2.stdout.txt |
| S2 | 不該挑 CS-75:樣本 mt.cs 的 `var a = Math.Round(v, 2, MidpointRounding.ToZero);`(三個引數) | CS-75 不中(歸 CS-73) | 本計劃範圍 2(跟既有列的分工) |
| S2 | 加上 w44 差異的整包規則與樣本跑自檢 | 「選擇點表 74 列,乾節點規則 3 列,問題 0 個」,離開碼 0 | 實測 2026-12-06:`/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/selfcheck-new.txt` |
| S2 | w44 樣本副本把 mt.cs 第 22 行的 `// HIT CS-60` 改成 `// MISS CS-60`,其餘不動跑自檢 | 報 1 個問題(「CS-60:樣本 mt.cs 第 22 行標 MISS,規則卻有節點從這一行開始」),離開碼 1;沒改的副本 74 列、問題 0 個、離開碼 0 | 實測 2026-12-06:`/private/tmp/claude-501/s/634972713162/scratchpad/w60/out/s2-marker-flip.txt`(自檢指令照 `check.py` 檔頭 C# 的用法,帶四個 `--first`) |
| S3 | `if (ownerId != me) return Forbid();` | `CS-48` 起的列都不中(草 77 這一版不收) | 〈不做〉第一條 |
| S4 | 全部規則掃 22 支 `.cs` | 同一個節點的新舊成對 0、新列彼此 0 | `/private/tmp/claude-501/s/634972713162/scratchpad/w40/out/d-scanall-pairs.txt` |
| S4 | 大括號裡唯一一句 `resp.EnsureSuccessStatusCode();` 與不是唯一一句的同一句 | 前者只中 CS-53,後者只中 CS-15 | 本計劃範圍 2(跟既有列的分工) |
| S6 | `void Verify(HttpResponseMessage r) => r.EnsureSuccessStatusCode();` | CS-52 不中 | 範圍 3;w40 res3 探針實測 CS0201 |
| S6 | `Action<HttpResponseMessage> Verifier() => r => r.EnsureSuccessStatusCode();` | CS-52 不中 | 範圍 3;w40 res3 探針實測 CS0201 |
| S6 | `void AddDefaults(IHttpClientBuilder b) => b.AddStandardResilienceHandler();` | CS-55 不中 | 範圍 3;w40 res3 探針實測 CS0201 |
| S6 | `void Check() => Send().EnsureSuccessStatusCode();` | CS-52 中(接收者是呼叫,拿掉剩 `=> Send()` 編得過) | 本計劃範圍 3(運算式本體收窄) |
| S6 | `void AddPay(IServiceCollection s) => s.AddHttpClient<Pay>().AddStandardResilienceHandler();` | CS-55 中 | 本計劃範圍 3(運算式本體收窄) |
| S6 | 規則拿掉運算式本體那道排除 | 自檢報 2 個問題 | 實測 2026-12-06:`/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/narrow-mutation.txt` |
| S6 | 規則拿掉 lambda 本體那道排除 | 自檢報 1 個問題 | 實測 2026-12-06:`/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/narrow-mutation.txt` |
| S7 | 用真的 C# 型錄與規則包讀表 | 選擇點 74 列全是 `CS-` 開頭、乾節點 3 列全是 `CA-` 開頭 | 範圍 4;實測 2026-12-06:w44 跑 `-k cs_choice` 斷言印出實際 (74, 3) |
| S8 | 讀沒改壞的 C# 型錄副本 | 讀得出來、74 列 | 本計劃範圍 4(測試總檔改 74) |
| S10 | `var a = db.Orders.Include(o => o.Lines).First(o => o.Id == id);` | 挑 CS-64(拿掉 `Include`),不挑 CS-19 | 〈實務隱患〉一行只挑一個;`/private/tmp/claude-501/s/634972713162/scratchpad/w40/out/d-demo-points.txt` |
| S10 | `var a = await db.Orders.OrderBy(o => o.Seq).FirstOrDefaultAsync(o => o.Id == id);` | 挑 CS-27(換成 `OrderByDescending`),CS-50 挑不到 | 〈實務隱患〉一行只挑一個;`/private/tmp/claude-501/s/634972713162/scratchpad/w40/out/d-demo-points.txt` |
| S11 | cf 探針 Query.cs 第 42 行 CS-50 換 `FirstAsync`(可空警告當錯誤) | 跑不出結果,原因壞法編不過(CS8619) | 〈不做〉第二條;c-cf-1.stdout.txt |
| S11 | cf 探針 Extra.cs 第 20 行 CS-61 在 switch 運算式分支 | 跑不出結果,原因壞法編不過(CS8510) | 〈不做〉第三條;c-cf-1.stdout.txt |
| S11 | biz 探針 Tx.cs 第 68 行最外層 `Required` 換 `RequiresNew` | 存活(等價),放行理由寫「等價」 | c-biz-tx.stdout.txt |
| S14 | 前半合進主線後,在主線上重跑 9 個探針的 `choice-points` | 242 行挑法跟 w44 逐字相同、9 行沒有選擇點;自檢 74 列、問題 0 個;`-k cs_choice`、`-k catalog`、`-k rulepack`、`-k choice_tables` 0 紅(過關數不比) | 實測 2026-12-06:`/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/picks-compare.txt` |
| S12 | 改動只有一支 `.cs` | 情境題段落 0 段 | [[Projects/CSharp選擇點回指_計劃]] 條款 S3(既有行為) |

## 回退

- **臨時關**:沿用前半的 `LUMOS_CHOICE_SINCE_CSHARP=9999-12-31`。它會連第一批一起關;這一版沒有「只關業務寫法」的開關。
- **改檔退**:從型錄刪掉 `CS-48` 起的列、六支規則檔、六支樣本與 `samples/edits/` 的 8 支,檔頭列數改回 47,測試總檔那兩處期望改回 47。已寫進治理帳的事件留著(只追加),不影響判定。
- **只退一列**:刪那一列與它的規則、樣本標記,列號加進撤號行(照 `CS-57` 的做法、不補位),檔頭與兩處測試期望跟著減一。退 `CS-53`、`CS-54`、`CS-59`、`CS-73`、`CS-75` 時不用動既有列,它們的排除條件寫在自己的規則裡。
- **只退運算式本體收窄**:`rs.yml` 兩條規則拿掉那兩道排除、樣本拿掉五行;退了就回到 w40 差異的狀態(那三種形狀會挑到、編不過交人)。
- **情境題那支檔**:純內容,留著或刪掉都不影響任何閘。

## 審計修正紀錄

- 定稿前修訂(2026-12-06,編排方派工,沒有席位審):
  - 列數改成 28 列、32 個候選(`CS-48` 到 `CS-75`):草稿的 29 列與 `CS-76` 是誤數,w40 差異沒有那一列;草 77 改成這一版不收、附回頭條件。
  - 「開工前驗證」改成〈開工前硬門〉(已完成),附 w40 的數字與樣本大小;原本的前提「方法名錨點認得識別字本身」在工作樹版引擎上已成立(`61102ad7b` 本身那份還不成立,見〈用詞〉)。
  - 可空警告當錯誤的四列、switch 列舉、運算式本體三類編不過各定處理方式;運算式本體選收窄並在 wt40 規則包複本上實跑。
  - 一行只挑一個的代價寫進〈實務隱患〉。
  - 測試總檔兩處 47 改 75 寫成條款 S7、S8。
  - 舊否決在主線圖譜補查,多撞到一條(Kotlin 第五批不收「拿掉權限」),併進 `CS-57` 的待人裁。
- 第二次定稿(2026-12-06,依對方會談裁定,沒有席位審):
  - 待決問題 Q1、Q2 已裁:`CS-57` 移去靜態告警、草 48 歸靜態告警,兩項都交第 4 層靜態規則包;記成開頭欄位決策 d1、d2,兩題標已決。`ClockSkew` 維持不收。
  - 列數改成 27 列、31 個候選,條款、預期值表、依據來源與「47 改 74」跟著改;`CS-57` 留空號、寫進型錄撤號行,不重新編號(依據見〈用詞〉空號)。
  - 收窄規則與撤列之後重跑自檢、挑法、引擎套用建置與測試子集(〈開工前硬門〉最後一小節)。

- 開審前預讀折回(2026-12-06,依預讀與對方會談裁定,沒有席位審):
  - 引擎說法改成「`61102ad7b` 加未提交的工作樹版引擎」並標明雜湊種類;新增範圍 8 開工核對與條款 S14。
  - 有效處置的沿用規則照程式改正(殺掉與放行不看壞法);C# 生效日改成依前半合併日。
  - 三成撤列與換候選回頭條件排成先後;錨點清單、候選種類與不收理由寫進範圍 1;冪等等四類寫成明文偏離總路線。
  - 補用詞(工作樹版引擎、w39、wt40、編排方、對方會談、第 4 層靜態規則包)、情境題對照、六個入口、工作二十九;改正三處引文;主線編號更新成 `c555d354e`。

- 開審前預讀第二次折回(2026-12-06,依開審前預讀 14 條,沒有席位審;預讀另兩條動到核心裁定,留給設計審首輪,這次沒改):
  - 第 1–3 類(沒定義的詞、壞引用、數字前後不一)直接改稿:〈用詞〉補「類別」與「上線日、上線滿八週」;S9、S3 的自動測試輸入從暫存區探針改成會進版控的 `configs/ast-grep/csharp-choice/samples/edits/`(新增 8 支,範圍 1),殺掉它的測試搬到來源欄、標手動(S11);預期值表 S2 那列換成這次對 w44 樣本副本實跑的「命中標記改成不中」;範圍 8 與 S14 的開工條件改成「列出的子集 0 紅」;等價改成 4 行 4 筆;三輪探針那句改成兩者不重疊;〈實務隱患〉編不過那條補指到範圍 2;撤除條件與最後一條回頭條件對齊上線滿八週(暫填 2027-02-01,合併時核對)。
  - 第 4 類(機械宣稱)逐條對照(程式位置以 m7 引擎 `scripts/lumos`,sha1 `f494779b6a9fc4a8c017353b6b9a29c305ed32ce` 為準,寫函式名不寫行號):
    - 編不過的訊息重複。改之前:「訊息重複『壞法編不過:壞法編不過』是引擎的已知字樣毛病,不在這份修」→ 改之後:帳上與印出的原因只有一份「壞法編不過:輸出有編譯錯誤行:…」。程式位置:`_choice_kill_reason`(摘錄開頭已經是「原因:」時切掉、不重複)、`_choice_cs_judge`(說明以「壞法編不過:」開頭,註明不再重複)。
    - 編不過的比例與「滿 30 筆」。改之前:分母是這些列的壞法事件總數、分子是壞法編不過,「事件滿 30 筆」;撤除條件「被挑到 20 次」「三成」「少於 5 次」也數事件 → 改之後:一律先以(檔, 行指紋)去重、每行只看最新一筆,再算比例與「滿 30 行」「20 行」「三成」「5 行」;〈不做〉第二條補一句同一行會一直追加事件。程式位置:`_choice_kill_pick`(只有放行與殺掉跳過,跑不出結果一律放進重跑;docstring「no_result 一律重跑」)、`_choice_pick_iter`(行指紋當亂數種子,同一行每次挑到同一個候選)、choice-kill 寫帳的事件帶 `file` 與 `fp` 兩欄可去重;choice-points 是唯讀、不寫帳(`cmd_choice_points` 的 docstring),所以「被挑到幾次」只能用 choice-kill 事件數。
    - switch 列舉的錯誤碼。改之前:「實測 CS8510(switch 陳述是重複標籤)」→ 改之後:CS8510 是 switch 運算式「這個樣式到不了,已被前面的分支處理」;switch 陳述重複的 `case` 標籤官方文件是 CS0152(沒實測),被前面的 `case` 涵蓋的是 CS8120;〈實務隱患〉`case DeleteBehavior.Cascade:` 那句同步補 CS0152。程式位置:不涉及引擎,依據是微軟官方錯誤碼頁(〈依據來源〉CS8510 與 CS0152 那列,附網址)。
  - 稿頂加一行 `preflight-4: ran`(放在開頭欄位之後、標題之前)。

### 設計審前機械排乾(2026-12-06)

- refcheck:0 處要改(不存在 0、超出範圍 0;10 支計劃新建的檔已標「(新增)」)。預期值表裡 `configs/ast-grep/csharp-choice/samples/edits/` 各樣本的「第 N 行」指的是這份計劃要新建的樣本裡的位置(預期值的一部分),〈開工前硬門〉的「第 13 行」「第 123 行」指暫存區探針,兩種都不是對既有程式的行號引用,照留。
- prose-lint:0 處要改(沒掃到模糊措辭)。
- pitfalls --check:命中四個風險類(代號見 `pitfalls --check` 輸出);〈實務隱患〉加 6 行:前三類各一行 `已排除:<類>:<理由>`,第四類(守衛面)寫成碰到、附逃生口與留痕,另補效能、資源兩行(通用反問)。

## 附錄

### A. 材料位置

- 工作五草案:`/private/tmp/claude-501/s/634972713162/scratchpad/w14/w5-ref/W5-catalog-plan-draft.md`;規則、樣本、探針在同層的 `work/`。
- 工作十四:`/private/tmp/claude-501/s/634972713162/scratchpad/w14/W14-report.md`;輸出在同層 `out/`,檔名用草案列號。
- 工作二十一、二十四:`/private/tmp/claude-501/s/634972713162/scratchpad/w21/W21-report.md`、`/private/tmp/claude-501/s/634972713162/scratchpad/w24/W24-report.md`。
- 草稿(工作二十九的產出):`/private/tmp/claude-501/s/634972713162/scratchpad/w29/W29-L2b-catalog-plan-draft.md`;工作二十九的報告 `/private/tmp/claude-501/s/634972713162/scratchpad/w29/W29-report.md`(〈依據來源〉說「工作二十九開過原頁」的兩頁就是這份報告開的)。
- w40:`/private/tmp/claude-501/s/634972713162/scratchpad/w40/W40-report.md`、w40 差異、`out/`(證據)、`work/`(探針)。
- 收窄差異:`/private/tmp/claude-501/s/634972713162/scratchpad/w42/w42-rule-narrow.diff`。
- w44(第二次定稿與重跑):w44 差異、`/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/`(重跑證據)、`/private/tmp/claude-501/s/634972713162/scratchpad/w44/work/`(探針複本與工具)。

### B. 材料之間對不上的地方

1. **列數**:派工與草稿寫 29 列(含 `CS-76`),w40 差異是 28 列。
2. **彙總表的行號**:w40 的 `summary.tsv` 有幾筆跟引擎原始輸出對不上(`CS-54` 記成 40 與 94 行,原始輸出是 94 與 117 行;`CS-72` 記成 39 行,原始輸出是 98 行;res2 四筆是問號)。這份的預期值一律引原始輸出。
3. **舊報告說「同屬 API 級會洗牌」**:工作二十一的說法是錯的;引擎同一類別內固定挑最左邊,同一級不同類別才洗牌(讀挑選函式的程式確認)。
4. **列號兩套**:工作十四把草案列號直接寫成 `CS-`(它的 `CS-54` 是 `ThenInclude`);正式的 `CS-54` 是 `DisableForUnsafeHttpMethods`。
5. **工作二十四的壞法數**:開頭寫 54 個,彙總表全部 78 筆,扣法見草稿附錄 B 第 4 條。
6. **`CS-59` 的證據換了手**:工作十四殺掉的是 `AwayFromZero`(現在已排除);現在的證據是工作二十四的真值表與 w40 的 Money.cs 三行。
7. **型錄的說明段**:w40 差異仍把草 52、72、73、77 寫成「待裁」、把列分成「後半批草稿」「第二輪」,跟這份的裁定不一致,實作時改(範圍 1)。

### C. 沒做、沒查到

- `CS-58` 的 `AuthenticationSchemes`、27 條規則的掃描耗時、`CS-71` 在 SQL Server 上走引擎:放進範圍 5。
- C# 的「被藏起來的行」比例沒量(〈實務隱患〉回頭條件)。
- 情境題 16 列的「出處」欄工作五沒有逐列給,落地時要補。
- 這次定稿只開了兩頁 C# 錯誤碼的官方文件(〈依據來源〉CS8510 與 CS0152 那列),其餘頁面沒有重開。
