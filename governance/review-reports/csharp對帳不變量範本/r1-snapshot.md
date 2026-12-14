---
type: project
status: doing
created: 2026-12-14
updated: 2026-12-14
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/棧別提問表態閘
  - Systems/csharp規則包
  - Systems/效能檢核目錄
  - Systems/補新語言SOP
  - Systems/每輪修補差異派工
related:
  - "[[Projects/CSharp架構與流程補強_調研]]"
  - "[[Projects/CSharp流程證據門檻_計劃]]"
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Systems/棧別提問表態閘]]"
  - "[[Systems/csharp規則包]]"
---
# CSharp對帳不變量範本_計劃

> 白話:C# 改動寫到「帳本」(入帳、沖正、算餘額)或「對帳」(兩邊資料比對)時,推送前要求附一支性質測試當證據——性質測試是「隨機產生大量操作序列,每一次都檢查同一條規則有沒有破」,比手寫幾個例子更容易撞到重送、沖正、捨入這類邊角。另外在 C# 測試範本檔加一節 T4,給一份可以直接貼的範本(八條性質)與對帳十題設計檢核題。範本本身會被工具鏈用 .NET 真的跑:正確的帳本全綠,故意埋的九種錯各自被對應那條打紅。

調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制與不做清單〉第 4 個的設計。程式還沒寫。

## 摘要

- **做什麼**:
  - C# 題組加兩題,形狀照 [[Projects/CSharp流程證據門檻_計劃]] 的四題(`shape_only`:寫到對應寫法才亮;`test_evidence_only`:證據只收 `test:<名>`):
    - `cs-ledger`:帳本寫入(入帳、沖正、算餘額)要有性質測試。
    - `cs-recon`:對帳比對要先答十題檢核題,並有性質測試。
  - C# 測試範本檔加〈T4 帳本與對帳的性質測試〉:轉接介面兩個、產生器、八條性質(帳本六條 L00–L05、對帳兩條 R01–R02)、對帳十題、使用前提。
  - 測試總檔加三支測試:兩題的觸發與證據限制一支;範本形狀一支;另一支只在設了環境變數才實跑:把 T4 的程式碼原樣抽出來,接一個夾具自帶的正確帳本,跑正確版與九種埋錯版,逐一核對紅綠。
- **不新增旗標、不改表態閘的判斷**:兩題沿用 `shape_only`、`test_evidence_only` 兩個既有旗標;寫側與讀側那支共用判斷不動。

## 為什麼

- 新公司必備技能有「對帳流程的設計與實作」。調研結論(〈五、對帳〉):業界對帳沒有統一框架,工具鏈能做的是「改動金流或對帳程式時,有證據顯示檢核題有答案、不變量有性質測試」。
- 現況:C# 這邊只有金額捨入的選擇點與分攤尾差的參考列(型錄 D-15),**沒有**帳本或對帳的檢查與範本(調研〈起因與現況缺口〉)。
- 調研實跑 E4 與這份動筆前的實跑(見〈依據來源〉末列)都證實:只檢查「每筆借貸加總為零」抓不到「同一筆重送多記一次」——兩邊都多記一次,加總照樣是零。所以範本必須有「重送等同送一次」那條,題目原文也點名這條不能省。
- 這份動筆前的實跑另外發現:帳本「什麼都不記」時,借貸平衡、餘額、只增不改、重送、沖正五條全綠(空的帳本每條都成立)。所以範本多一條 L00「送出的每筆都照原樣進帳」防空轉——同一個坑在架構範本叫「規則空轉」(A00、M00)。

PRIOR-ART: 調研查過的世界做法——Square Books、TigerBeetle、Modern Treasury、Stripe Ledger、Uber 稽核把「借貸平衡、只增不改、錯了用沖正分錄、同 id 冪等、對帳可重跑」當帳本要守的規則;性質測試工具選 CsCheck(Apache-2.0,內建反例縮小與可重現種子;調研 E4 實跑過),FsCheck 的 model-based 還在實驗命名空間、Hedgehog .NET 沒寫 stateful,不採。對帳本身是資料核對工具的事(dbt singular test、reladiff),要連真資料庫,不在推送前。本工具內部借既有的棧別檢核題與 `test_evidence_only`(流程證據四題剛建好的通道),不新增機制;範本放法比照既有 T1–T3。

RETIRE-IF: 上線後八週內兩題在所有接入專案合計零觸發,或答 na 的筆數多過 satisfied 加 todo(以「分支 × 題」去重,`--carry` 帶過的同一答案不重複算)→ 攤給人裁要不要撤或改觸發字;T4 範本在 CsCheck 主線停止支援 .NET 9 且接入專案都升到新版時,實跑那支測試改用新版或撤掉;使用者確認不再以 C#/.NET 後端為主 → 停止擴充、只維持不壞。

REVISIT:2027-02-28 數兩題在接入專案的觸發與表態分布(satisfied、na、todo 各幾筆,以分支 × 題去重),照 RETIRE-IF 判

## 用詞

- **棧別檢核題、表態、治理帳、只看形狀(`shape_only`)、證據只收測試(`test_evidence_only`)、`--carry`**:同 [[Projects/CSharp流程證據門檻_計劃]]〈用詞〉;家是 [[Systems/棧別提問表態閘]]。
- **性質測試**(property-based test):不寫固定的輸入與答案,改寫「對任何輸入都該成立的規則」,由工具隨機產生大量輸入(這份每條 2000 次)逐一檢查;找到反例時縮小成較短的反例並印出可重現的種子。
- **轉接層**:範本裡兩個介面 `ILedgerUnderTest`、`IReconcilerUnderTest`。專案把自己的帳本與對帳程式包成這兩個介面,範本的性質就能原樣跑;範本不知道專案的資料庫與類別長怎樣。
- **埋錯版**:夾具帳本照環境變數 `RECON_BUG` 換一種錯的寫法(例:`resend` 是同一個 id 重送時又記一次)。用來證明每條性質真的抓得到它該抓的錯。
- **T4**:C# 測試範本檔 `skills/csharp-idioms/test-templates.md` 的第四節;T1–T3 已存在(端點授權、資源擁有者、查詢預算)。

## 兩題原文

題目原文是這個功能的實質內容,實作照下面逐字寫進 `q`(標點可依既有題目風格微調,語意不改):

- `cs-ledger`:「帳本寫入(入帳、沖正、算餘額):有沒有性質測試(隨機產生大量操作序列、每次都檢查)證明這幾條永遠成立?送出的每筆都照原樣進帳;每筆交易借貸加總為零;任何時刻餘額等於分錄從頭加總;已寫的分錄不被改、錯了另寫沖正分錄;同一筆用同一個 id 重送幾次都等同送一次(借貸加總為零抓不到重送多記一筆,這條不能省);沖正後淨額為零。範本見 csharp-idioms 的 test-templates.md〈T4〉。證據填最直接的一支(test:<名>),其餘寫進 reason。要真資料庫才測得到的答 todo 附 Issue。」
- `cs-recon`:「對帳比對:動手前先答 test-templates.md〈T4〉的對帳十題(誰是準、比對鍵、截止點與時區、差異分類、誰處理、容差、重跑、狀態未知、更正方式、稽核軌跡),答案寫進設計或 reason。有沒有性質測試證明:每一筆差異落在且只落在一類(我有他無、他有我無、金額不符、狀態不符),兩邊一致的不報;同一份輸入重跑,第二次的結果跟第一次一樣?附一支測試(test:<名>)。要真資料庫或對方檔案才測得到的答 todo 附 Issue。」

## 範圍

1. **兩題加進 C# 題組**:`scripts/lumos` 的 `_STACK_QUESTION_SPECS["cs"]` 加 `cs-ledger`、`cs-recon`,都帶 `shape_only: True` 與 `test_evidence_only: True`,排在流程證據四題之後,題目原文照〈兩題原文〉。觸發字(不分大小寫,沿用既有比對,先剝字串與註解):
   - `cs-ledger`:`Ledger`、`JournalEntr`、`AccountingEntr`、`DoubleEntry`、`\bDebit`、`Reversal`。`Ledger` 不加字邊界(`GeneralLedger`、`ILedgerService` 也要亮);`Debit` 只加前邊界(`DebitAmount` 亮、`IsDebit` 不亮——`IsDebit` 這類判斷式多半在讀不在寫)。
   - `cs-recon`:`Reconcil`、`Settlement`、`Discrepanc`。
   - 測試總檔加 `t_cs_recon_triggers`:逐列餵〈預期值表〉S1 的改動行看兩題亮不亮,再對兩題各送一份 `path:line` 證據與一份 `test:` 證據的表態,看寫側擋與收(S1、S2)。
   - 不收 `Balance`、`Credit`、`Refund`、`Payment`:太常出現在不是帳本的程式(畫面上的餘額、信用卡、退款流程呼叫第三方),誤亮會讓兩題變噪音;退款與付款流程的重送與補償已由流程證據四題問。
2. **範本 T4**:`skills/csharp-idioms/test-templates.md` 加一節 `## T4 帳本與對帳的性質測試`,排在 T3 之後,內容:
   - 開頭一段:抓什麼、不抓什麼(只驗轉接層看得到的行為;資料庫交易、併發寫入、真實對帳單格式不在這裡)。
   - **對帳十題**(調研〈設計檢核題〉對帳那十題,每題一行、帶出處簡稱);`cs-recon` 題目原文指到這裡。
   - **八條性質**一覽,每條一行講它抓哪一種錯:L00 送出的每筆都照原樣進帳(防空轉)、L01 每筆交易借貸加總為零、L02 餘額等於分錄加總、L03 已寫的分錄不被改、L04 同一筆重送幾次都等同送一次、L05 沖正後淨額為零、R01 每筆差異只落在一類、R02 同一份輸入重跑結果不變。點明 L01 抓不到重送多記。
   - **使用前提**:目標框架 .NET 9 用 CsCheck 4.9.1(5.x 只支援 .NET 10 以上,調研 E4 實測 NU1202);xUnit v2;專案自己實作兩個轉接介面;沖正的編號規則(範本假設沖正交易 id 是 `r-<原 id>`,專案不同就改 L05 那一行);金額單位(範本產生到小數兩位)。
   - **程式碼三段**,各一個圍欄:①測試專案要加的套件(```xml)②`UnderTest.cs`:專案要改的那兩行工廠(```csharp,標明「專案改這裡」)③`ReconProperties.cs`:轉接介面、產生器、八條性質(```csharp,原樣貼,不用改)。
   - **怎麼證明它有用**:專案貼好之後,把自己帳本的去重拿掉跑一次,L04 要紅;沖正改成直接改原分錄跑一次,L03 要紅——兩個都紅才算接好(比照 T2〈再收一種:破壞測試證據〉的精神,但這份不接資安證據閘、不留報告檔)。
   - 斷言只用 `Assert.Equal`、`Assert.Empty`、`Assert.Contains` 這類一定印出兩邊值的寫法,不用 `Assert.True`(紅了只印 false,看不出差在哪)。
3. **範本真的跑**:測試總檔加一支 `t_cs_recon_template_dotnet`,設了 `LUMOS_RECON_DOTNET=1` 才實跑(比照 `LUMOS_ARCH_DOTNET`:沒設時只跑不需 dotnet 的抽取那一半;另外新增印一行略過說明,既有那支沒有這行):
   - 從 T4 抽出三個圍欄:①的套件行原樣放進夾具的測試專案檔;③原樣寫成 `ReconProperties.cs`;②不用,改用夾具自己的 `UnderTest.cs` 指到夾具帳本。
   - 夾具帳本與對帳器(寫在測試總檔裡的 C# 字串)是正確寫法,讀 `RECON_BUG` 換成九種錯法之一:`noop`、`dropleg`、`resend`、`edit`、`halfrev`、`round`、`double`、`dropTheirs`、`rerun`(各是什麼見〈預期值表〉)。
   - 建置一次,再用 `dotnet test --no-build` 跑正確版與九種錯法,每種核對「紅了哪幾條」跟〈預期值表〉完全相同(不是只看有沒有紅)。
   - 跟 `LUMOS_ARCH_DOTNET` 那支一樣只用 PATH 上找到的 `dotnet`,不在測試裡指定版本;跑的人要讓 PATH 上是 .NET 9(例:PATH 前置 dotnet@9 那份並設 `DOTNET_ROOT`)——夾具專案的目標框架是 net9.0,PATH 上只有 .NET 10 執行環境時測試主機啟動不了;第一次要從 NuGet 下載 CsCheck,離線時照實回報「還原失敗」、不判紅綠。
4. **範本形狀守衛**:測試總檔加 `t_cs_recon_template_shape`(不用 dotnet,一般跑都會跑):T4 有三個圍欄且語言標記對;八條性質名稱各在說明與程式碼裡都出現;L04 的說明寫明 L01 抓不到重送;十題都在;程式碼裡沒有 `Assert.True`、`Assert.False`;CsCheck 版本是 4.9.1。
5. **文件與提示句同步**:[noclause:兩個 id 由 t_stack_question_triggers 全表比對與題號格式守衛守住;文件句子沒有機械守衛,靠實作提交前照本節清單逐處打開確認]
   - [[Systems/棧別提問表態閘]]:〈C# 流程證據四題〉之後加一小節〈C# 對帳兩題〉一兩行;全表題數那句(現為 79 題)照實數改;寫「帶 `test_evidence_only` 的題」處若列舉了四個 id,補上兩個。
   - [[Systems/效能檢核目錄]]:〈題目 id 對照〉加兩列;〈①動手改代碼前〉那列全表題數 cs 從 10 改 12。
   - [[Systems/補新語言SOP]]:題數參考 cs 從 9 改 11(不含外部回應碼題),括號補「含對帳兩題」。
   - `skills/lumos-code-loop/SKILL.md` 那句「目前是 C# 流程證據四題…」改成列六個 id(家是 [[Systems/每輪修補差異派工]]);`reference.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 若有同樣列舉一併改。
   - `skills/csharp-idioms/test-templates.md` 開頭段:「目前 T1、T2 是這一類」那段補一句 T4 是哪一類(跟 T3 一樣不是資安範本,由兩題的題目原文指過來)。
   - `skills/csharp-idioms/SKILL.md`:加一行指路(寫帳本或對帳程式前看 test-templates.md〈T4〉);技能檔本體有行數上限,只加一行。
   - [[Systems/csharp規則包]]:responsibility 的測試範本清單補 T4;加一條 WHY 記「範本多一條 L00 防空轉」的理由與實跑出處。
   - [[Projects/CSharp後端平移總路線_計劃]]、[[Projects/CSharp架構與流程補強_調研]]:第 4 個機制那句補指向這份。
   - 測試總檔全表 id 守衛 `t_stack_question_triggers` 加兩個 id。

## 不做

- **不判測試寫得對不對**:只要求指到一支存在的測試;那支測試是不是真的隨機產生、真的有重送那條,交給代碼審的審查席判。要機械驗得做「破壞測試背書」(`needs_backing`),這一版不加:C# 還沒有對應的破壞配方(同流程證據四題)。
- **不提供對帳框架或資料核對工具**:比對正式資料(dbt、reladiff 類)要連真資料庫、排程跑,不在推送前(調研〈五、對帳〉)。
- **不出容差數字**:調研沒查到任何業界公開的容差;十題第 6 題只要求答出來與理由。
- **不接資安證據閘、不留報告檔**:T4 的「把去重拿掉看 L04 紅」是給專案自己確認接好了,不是推送前會核的證據。
- **不收 `Balance`、`Credit`、`Refund`、`Payment` 當觸發字**:見範圍 1。
- **不做併發性質**:同一筆同時送兩次(兩條連線)要真資料庫,流程證據 `cs-dedupe` 已問,範本只做依序重送。CsCheck 的 `SampleParallel` 沒實跑過,不放進範本。
- **不支援 .NET 10 的 CsCheck 5.x 實跑**:本機與夾具都是 .NET 9;範本寫明 5.x 的條件,沒驗。
- **不加 D 列**:型錄〈情境決策表〉沒有帳本或對帳的列,這份不補;兩題直接指向 T4。

## 實務隱患

- **觸發字誤觸發**:`Ledger`、`Reversal`、`Settlement` 不加字邊界,識別字裡出現就亮(例 `LedgerViewModel`、`SettlementDate` 欄位);`\bDebit` 會讓 `DebitCard` 亮。已排除:只看形狀的題誤亮代價是多答一題(可答 na 附理由),漏亮代價是沒人問;寧可多問,同流程證據四題的取捨。
- **觸發字漏觸發**:只看改動行;只改帳本方法內文(例:拿掉去重那一行)、類別宣告不在差異裡就不亮——拿掉去重那一刻最需要問,反而不會亮。照實寫進〈照實講的限制〉,同流程證據四題。
- **刪除行也亮**:拿掉帳本類別那次也會被問。已排除:答 na 附理由即可。
- **AI 逃題**:na、tension 選 existing 不需要測試,同所有檢核題。已排除:同流程證據四題〈實務隱患〉AI 逃題那條,tension 印成 ⚠ 攤人、表態附進派工鏡頭。
- **既有在途分支**:加題後,已表態但碰到新觸發字的分支推送時要補答;為了答 satisfied 新增測試檔會讓代碼審留痕失效。已排除:題目表改動本來就這樣,同流程證據四題。
- **寫側與讀側版本錯開**:舊版寫側回「不是題目表裡的 id」、舊版讀側不問新題。已排除:[[Systems/棧別提問表態閘]] 已有 RULE(新增檢核題上主線後寫表態的 lumos 要跟推送閘同版本),這份沿用,不另寫。
- **工具鏈自己的檔會觸發**:測試總檔裡的夾具帳本 C# 字串含 `Ledger`、`Reconcil`,但它在 `.py` 檔裡,只認 `.cs` 改動行,不亮;範本檔是 `.md`,也不亮。已排除:既有比對只看 `.cs`。
- **實跑測試要網路與 .NET 9**:第一次還原要下載 CsCheck;這台機器預設的 dotnet 只有 .NET 10 執行環境,net9.0 的測試主機啟動不了(2026-12-14 模組邊界守衛實跑時遇到)。處理:只在設了環境變數才跑,還原失敗照實回報不判紅綠;要用哪份 dotnet 由跑的人的 PATH 決定(範圍 3)。
- **隨機測試會不會偶發紅**:正確帳本每條性質對任何輸入都成立,不會偶發紅;埋錯版每條 2000 次,實跑十種情境都穩定翻到預期那幾條。已排除:若埋錯版某次沒翻紅(機率極低),該次算失敗,要回頭看產生器是不是產不出那種錯(例:`double` 要產生「金額與狀態同時不符」的項,產生器有專門那一種)。
- 資安、資料遷移、不可逆操作:不碰(只改題目表、文件、測試;實跑在臨時目錄、跑完刪)。已排除:理由同前。觸發比對沿用既有 `_stack_norm_line`,新觸發字都是字面量或單一 `\b`,沒有巢狀量詞。

## 照實講的限制

- 只證明「有一支這個名字的測試存在」,不證明它是性質測試、不證明它有重送那條;同流程證據四題。
- 範本只驗轉接層看得到的行為:資料庫交易邊界、兩條連線同時寫、真實對帳單的格式與時區都不在範本裡。L04 只驗依序重送。
- 範本假設金額小數兩位、帳戶是字串、沖正 id 是 `r-<原 id>`;專案不同要自己改產生器與 L05。
- 觸發靠字面,自取名字(例 `BookKeeper`、`PostingService`)認不出;只改方法內文不亮。
- 只認 `.cs` 檔的改動行。
- 埋錯版九種只證明「這九種錯抓得到」,不證明其他錯抓得到;例如重送時記成不同金額、對帳把兩筆不同鍵配成一對,這份沒埋。

## 舊否決比對

2026-12-14 跑 `lumos rejections` 按概念比對,沒有撞到否決:
- [[Projects/Room資料庫測試守衛_計劃]] 否決過「題組表態(只問不擋)」——那裡程式看得出缺不缺,能真擋;這份要的是重送、沖正、重跑時的行為,程式看不出來,只能要測試證據,而且 `test_evidence_only` 會擋,不是只問。同流程證據四題的判斷。
- [[Systems/csharp規則包]] 否決過「只在技能檔寫壞例好例,不加測試」——一致,這份範本有形狀守衛與實跑測試。
- [[Projects/CSharp架構與流程補強_調研]] 建議第 4 個機制「CsCheck 範本含三條以上性質、必須含重送冪等、要求附變異證據」——一致;變異證據這份做成「工具鏈實跑九種埋錯」加「範本教專案自己拿掉去重看紅」,不接推送前閘(見〈不做〉)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 帳本規則:借貸平衡、只增不改、錯了用沖正 | Square Books 不可變複式帳本;TigerBeetle 借貸與反向 transfer;Fowler Accounting Transaction | https://developer.squareup.com/blog/books-an-immutable-double-entry-accounting-database-service/ ;https://docs.tigerbeetle.com/concepts/debit-credit/ ;https://martinfowler.com/eaaDev/AccountingTransaction.html |
| 餘額由分錄推出 | Modern Treasury Accounting for Developers | https://www.moderntreasury.com/journal/accounting-for-developers-part-i |
| 同 id 重送等同送一次 | TigerBeetle 的 id 冪等;Shopify 冪等鍵 | https://docs.tigerbeetle.com/concepts/debit-credit/ ;https://shopify.engineering/building-resilient-payment-systems |
| 對帳差異分類、重跑穩定 | Stripe Ledger(每個 id 都有對應事件);Uber 稽核框架(重算可重跑);Modern Treasury 人工對帳 | https://stripe.dev/blog/ledger-stripe-system-for-tracking-and-validating-money-movement ;https://www.uber.com/ch/en/blog/automated-audit-framework-for-internet-scale-financial-transactions/ ;https://docs.moderntreasury.com/payments/docs/exception-handling-manual-reconciliation |
| 對帳十題 | 調研〈設計檢核題〉對帳那十題(各題出處在調研) | [[Projects/CSharp架構與流程補強_調研]] |
| 性質測試工具選 CsCheck、版本 4.9.1 | CsCheck README(Apache-2.0,反例縮小、種子重現);調研 E4 實測 5.0.2 在 net9.0 NU1202 | https://github.com/AnthonyLloyd/CsCheck ;[[Projects/CSharp架構與流程補強_調研]]〈實跑印證〉E4 |
| 性質測試有效但性質難寫,所以給範本 | Goldstein 等 ICSE 2024 訪談;Ravi 與 Coblenz OOPSLA 2025 | https://cis.upenn.edu/~bcpierce/papers/icse24-pbt-in-practice.pdf ;https://2025.splashcon.org/details/OOPSLA/102 |
| 借貸加總為零抓不到重送、要另一條 | 調研 E4 實跑;本份動筆前實跑 `resend` 情境 L01 仍綠 | [[Projects/CSharp架構與流程補強_調研]]〈實跑印證〉E4;本篇〈預期值表〉 |
| L00 防空轉 | 本份動筆前實跑:`noop` 情境下 L01–L05 全綠、只有 L00 紅;同一個坑在架構範本是 A00、M00 | 本篇〈預期值表〉;[[Systems/csharp-arch-template]] |
| 只在設了環境變數才實跑 dotnet | 既有 `LUMOS_ARCH_DOTNET` 先例 | [[Systems/csharp-arch-template]] |

## 驗收條款

- [S1] 當 C# 改動行出現帳本寫法(例 `public class GeneralLedger : ILedgerService`、`var e = new JournalEntry(txId, acct, amt);`、`ledger.PostReversal(txId);`、`public decimal DebitAmount { get; init; }`)時,C# 題組應亮 `cs-ledger`;出現對帳寫法(例 `public class SettlementReconciler`、`var d = Reconcile(ours, theirs);`、`report.Discrepancies.Add(x);`)時應亮 `cs-recon`;只出現 `var balance = account.Balance;`、`if (card.IsDebit) return;`、`await payments.RefundAsync(id);` 時兩題都不應亮;改動 400 行一般寫法時兩題也不應因行數門檻而亮。[scope:1] [test:t_cs_recon_triggers]
- [S2] 當表態檔裡 `cs-ledger` 或 `cs-recon` 答 satisfied 而證據是 `src/Ledger.cs:12` 時,`lumos code-loop dispositions` 應回 2、不寫入,錯誤句含「這題要指到一支測試」;證據寫 `test:L04_同一筆重送幾次都等同送一次` 時應照常收。[scope:1] [test:t_cs_recon_triggers]
- [S3] 範本檔 `skills/csharp-idioms/test-templates.md` 應有 `## T4 帳本與對帳的性質測試` 一節,節裡有三個圍欄(xml 一個、csharp 兩個)、八條性質名在說明與程式碼都出現、對帳十題都在、寫明 L01 抓不到重送、程式碼不用 `Assert.True` 與 `Assert.False`、CsCheck 版本是 4.9.1。[scope:2,4] [test:t_cs_recon_template_shape]
- [S4] 設了 `LUMOS_RECON_DOTNET=1` 時,把 T4 第三個圍欄原樣接上夾具帳本建置並跑,正確版應八條全過;九種埋錯版各自紅的性質應恰好是〈預期值表〉那一列(多紅、少紅都算不符)。[scope:3] [test:t_cs_recon_template_dotnet]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 改動行 `public class GeneralLedger : ILedgerService` | 亮 `cs-ledger` | 範圍 1:`Ledger` 不加字邊界 |
| S1 | 改動行 `var e = new JournalEntry(txId, acct, amt);` | 亮 `cs-ledger` | 範圍 1:帳本觸發字 JournalEntr |
| S1 | 改動行 `ledger.PostReversal(txId);` | 亮 `cs-ledger` | 範圍 1:`Reversal`(同行也有 `ledger`) |
| S1 | 改動行 `public decimal DebitAmount { get; init; }` | 亮 `cs-ledger` | 範圍 1:`\bDebit` |
| S1 | 改動行 `public class SettlementReconciler` | 亮 `cs-recon` | 範圍 1:對帳觸發字 Settlement |
| S1 | 改動行 `var d = Reconcile(ours, theirs);` | 亮 `cs-recon` | 範圍 1:對帳觸發字 Reconcil |
| S1 | 改動行 `report.Discrepancies.Add(x);` | 亮 `cs-recon` | 範圍 1:對帳觸發字 Discrepanc |
| S1 | 改動行 `var balance = account.Balance;`、`if (card.IsDebit) return;`、`await payments.RefundAsync(id);` | 兩題都不亮 | 範圍 1:不收 Balance、Refund;`IsDebit` 沒有前邊界 |
| S1 | 超過行數門檻(預設 300)的 400 行 `var x = 1;` | 兩題都不亮 | 範圍 1:`shape_only` |
| S2 | `cs-ledger` satisfied、evidence `src/Ledger.cs:12` | 回 2、不寫入、含「這題要指到一支測試」 | 範圍 1:沿用 `test_evidence_only` |
| S2 | `cs-recon` satisfied、evidence `src/Recon.cs:3` | 回 2、含「這題要指到一支測試」 | 範圍 1:兩題都帶 test_evidence_only |
| S2 | `cs-ledger` satisfied、evidence `test:L04_同一筆重送幾次都等同送一次` | 收 | 範圍 1:測試證據照收 |
| S3 | 範本檔 | 有 T4、三圍欄、八條性質、十題、L01 抓不到重送那句、沒有 `Assert.True`/`Assert.False`、CsCheck 4.9.1 | 範圍 2、4 |
| S4 | 正確版 | 八條全過 | 本份動筆前實跑 |
| S4 | `noop`(帳本什麼都不記) | 只紅 L00 | 本份動筆前實跑;L00 防空轉的理由 |
| S4 | `dropleg`(少記最後一腿) | 紅 L00、L01 | 本份動筆前實跑 |
| S4 | `resend`(同 id 重送又記一次) | 紅 L00、L04、L05;L01 不紅 | 本份動筆前實跑;調研 E4 |
| S4 | `edit`(沖正時把原分錄改成 0) | 紅 L00、L03 | 本份動筆前實跑 |
| S4 | `halfrev`(沖正只沖一半) | 只紅 L05 | 本份動筆前實跑 |
| S4 | `round`(算餘額時每筆四捨五入到整數) | 只紅 L02 | 本份動筆前實跑 |
| S4 | `double`(金額與狀態都不符時報兩類) | 只紅 R01 | 本份動筆前實跑 |
| S4 | `dropTheirs`(漏報他有我無) | 只紅 R01 | 本份動筆前實跑 |
| S4 | `rerun`(第二次跑少一筆) | 只紅 R02 | 本份動筆前實跑 |

本份動筆前實跑:2026-12-14,.NET SDK 9.0.117、CsCheck 4.9.1、xunit 2.9.3、每條 2000 次,範本草稿與夾具帳本在編排者 scratchpad;十種情境的紅綠就是上表。

## 合約候選

候選不等於已標;蓋章照 `guard scaffold → bind → audit` 走,不確定就不標。

- 範本必須有「同一筆重送等同送一次」(L04)與防空轉(L00):拿掉任一條,實跑那支測試在 `resend`、`noop` 情境會少紅(S4)。
- 兩題都帶 `test_evidence_only`(S2)。

## 回退

- **整包還原**:拿掉兩題、T4 一節、三支新測試與全表 id 守衛的兩個 id、範圍 5 的文件句子、csharp規則包那條 WHY 與 responsibility 補的 T4、總路線與調研補的指向,計劃狀態改回並寫明原因。測試總檔是簽過名的檔,還原要 `lumos anchor approve`。
- **只拿掉題目、留範本**:刪兩題與範圍 5 講題目的句子,T4 與兩支範本測試照留;S1、S2 的測試要一起拿掉,測試總檔重簽。
- **在途分支**:退掉題目後照常 `--carry` 產樣板;題目表已沒有的 id 不會被帶過來(同流程證據四題〈回退〉)。
- **整包還原後的消費專案**:已用 `lumos update` 收進新版的,要各自再跑一次 `lumos update` 才會退回。
- **殺傷力**:拿掉每一題的觸發字各一次,S1 對應那列要紅;把 T4 程式碼裡 L04 或 L00 整條拿掉,S3 與 S4 要紅;把夾具某種埋錯拿掉(讓它等於正確版),S4 那一列要紅。

## 要人裁

- 兩題的觸發字清單、題號、題目原文、八條性質的選法、「不收 Balance/Credit/Refund/Payment」與「寧可多問」的取捨是編排者依使用者「無人值守,你幫我做最佳判斷」代裁,待使用者複核。
