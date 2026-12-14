---
type: project
status: done
created: 2026-12-14
updated: 2026-12-14
tags:
  - type/project
  - status/done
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

> 白話:C# 改動寫到「帳本」(入帳、沖正、算餘額)或「對帳」(兩邊資料比對)時,推送前要求附一支性質測試當證據——性質測試是「隨機產生大量操作序列,每一次都檢查同一條規則有沒有破」,比手寫幾個例子更容易撞到重送、沖正、捨入這類邊角。另外在 C# 測試範本檔加一節 T4,給一份可以直接貼的範本(八條性質)與對帳十題設計檢核題。範本本身會被工具鏈用 .NET 真的跑:正確的帳本全綠,故意埋的十二種錯各自被對應那條打紅。

調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制與不做清單〉第 4 個的設計。2026-12-14 已合進主線(PR #323):兩題在 [[Systems/棧別提問表態閘]],T4 範本在 [[Systems/csharp規則包]]。

## 摘要

- **做什麼**:
  - C# 題組加兩題,形狀照 [[Projects/CSharp流程證據門檻_計劃]] 的四題(`shape_only`:寫到對應寫法才亮;`test_evidence_only`:證據只收 `test:<名>`):
    - `cs-ledger`:帳本寫入(入帳、沖正、算餘額)要有性質測試。
    - `cs-recon`:對帳比對要先答十題檢核題,並有性質測試。
  - C# 測試範本檔加〈T4 帳本與對帳的性質測試〉:轉接介面兩個、產生器、八條性質(帳本六條 L00–L05、對帳兩條 R01–R02)、對帳十題、使用前提。
  - 測試總檔加五支測試,另改一支既有的:兩題的觸發、寫側擋、推送前讀側擋各一支(拆法照流程證據四題);範本形狀一支;另一支只在設了環境變數才實跑:把 T4 的程式碼原樣抽出來,接一個夾具自帶的正確帳本與對帳器,跑正確版與十二種埋錯版,逐一核對紅綠。既有的流程證據觸發測試寫死「只有流程四題帶 `test_evidence_only`」,要改成扣掉這兩題。
- **不新增旗標、不改表態閘的判斷**:兩題沿用 `shape_only`、`test_evidence_only` 兩個既有旗標;寫側與讀側那支共用判斷不動。

## 為什麼

- 新公司必備技能有「對帳流程的設計與實作」。調研結論(〈五、對帳〉):業界對帳沒有統一框架,工具鏈能做的是「改動金流或對帳程式時,有證據顯示檢核題有答案、不變量有性質測試」。
- 現況:C# 這邊只有金額捨入的選擇點與分攤尾差的參考列(型錄 D-15),**沒有**帳本或對帳的檢查與範本(調研〈起因與現況缺口〉)。
- 調研實跑 E4 與這份動筆前的實跑(見〈依據來源〉末列)都證實:只檢查「每筆借貸加總為零」抓不到「同一筆重送多記一次」——兩邊都多記一次,加總照樣是零。所以範本必須有「重送等同送一次」那條,題目原文也點名這條不能省。
- 這份動筆前的實跑另外發現:帳本「什麼都不記」時,借貸平衡、餘額、只增不改、重送、沖正五條全綠(空的帳本每條都成立)。所以範本多一條 L00「送出的每筆都照原樣進帳」防空轉——同一個坑在架構範本叫「規則空轉」(A00、M00)。

PRIOR-ART: 調研查過的世界做法——Square Books、TigerBeetle、Modern Treasury、Stripe Ledger、Uber 稽核把「借貸平衡、只增不改、錯了用沖正分錄、同 id 冪等、對帳可重跑」當帳本要守的規則;性質測試工具選 CsCheck(Apache-2.0,內建反例縮小與可重現種子;調研 E4 實跑過),FsCheck 的 model-based 還在實驗命名空間、Hedgehog .NET 沒寫 stateful,不採。對帳本身是資料核對工具的事(dbt singular test、reladiff),要連真資料庫,不在推送前。本工具內部借既有的棧別檢核題與 `test_evidence_only`(流程證據四題剛建好的通道),不新增機制;範本放法比照既有 T1–T3。

RETIRE-IF: 上線後八週內兩題在所有接入專案合計零觸發,或答 na 的筆數多過 satisfied 加 todo(以「分支 × 題」去重,`--carry` 帶過的同一答案不重複算)→ 攤給人裁要不要撤或改觸發字;T4 範本在 CsCheck 主線停止支援 .NET 9 且接入專案都升到新版時,實跑那支測試改用新版或撤掉;使用者確認不再以 C#/.NET 後端為主 → 停止擴充、只維持不壞。

REVISIT:2027-06-30 夾具(測試總檔裡的 C# 字串)若長到兩個類別以上或要第二份夾具,搬成獨立檔並比照 [[Systems/csharp-arch-template]] 另開節點

REVISIT:2027-02-28 數兩題在接入專案的觸發與表態分布(satisfied、na、todo 各幾筆,以分支 × 題去重),照 RETIRE-IF 判

## 用詞

- **棧別檢核題、表態、治理帳、只看形狀(`shape_only`)、證據只收測試(`test_evidence_only`)、`--carry`**:同 [[Projects/CSharp流程證據門檻_計劃]]〈用詞〉;家是 [[Systems/棧別提問表態閘]]。
- **性質測試**(property-based test):不寫固定的輸入與答案,改寫「對任何輸入都該成立的規則」,由工具隨機產生大量輸入(這份每條 2000 次)逐一檢查;找到反例時縮小成較短的反例並印出可重現的種子。
- **轉接層**:範本裡兩個介面 `ILedgerUnderTest`、`IReconcilerUnderTest`。專案把自己的帳本與對帳程式包成這兩個介面,範本的性質就能原樣跑;範本不知道專案的資料庫與類別長怎樣。
- **`UnderTest`**:範本第二段的靜態類別,專案唯一要改的地方:兩個工廠(回傳自己的轉接實作)、沖正編號規則 `ReversalId`、對帳容差 `Tolerance`。
- **埋錯版**:夾具帳本與對帳器照環境變數 `RECON_BUG` 換一種錯的寫法(例:`resend` 是同一個 id 重送時又記一次)。用來證明每條性質真的抓得到它該抓的錯。
- **T4**:C# 測試範本檔 `skills/csharp-idioms/test-templates.md` 的第四節;T1–T3 已存在(端點授權、資源擁有者、查詢預算)。

## 兩題原文

題目原文是這個功能的實質內容,實作照下面逐字寫進 `q`(標點可依既有題目風格微調,語意不改):

- `cs-ledger`:「帳本寫入(入帳、沖正、算餘額):有沒有性質測試(隨機產生大量操作序列、每次都檢查)證明這幾條永遠成立?送出的每筆都照原樣進帳;每筆交易借貸加總為零;任何時刻餘額等於分錄從頭加總;已寫的分錄不被改、錯了另寫沖正分錄;同一筆用同一個 id 重送幾次都等同送一次(借貸加總為零抓不到重送多記一筆,這條不能省);沖正後淨額為零。範本見 csharp-idioms 的 test-templates.md〈T4〉。證據填最直接的一支(test:<名>),其餘寫進 reason。要真資料庫才測得到的答 todo 附 Issue。」
- `cs-recon`:「對帳比對:動手前先答 test-templates.md〈T4〉的對帳十題(誰是準、比對鍵、截止點與時區、差異分類、誰處理、容差、重跑、狀態未知、更正方式、稽核軌跡),答案寫進設計或 reason。有沒有性質測試證明:每一筆差異落在且只落在一類(我有他無、他有我無、金額不符、狀態不符),兩邊一致的不報;同一份輸入重跑,第二次的結果跟第一次一樣?附一支測試(test:<名>)。要真資料庫或對方檔案才測得到的答 todo 附 Issue。」

## 範圍

1. **兩題加進 C# 題組**:`scripts/lumos` 的 `_STACK_QUESTION_SPECS["cs"]` 加 `cs-ledger`、`cs-recon`,都帶 `shape_only: True` 與 `test_evidence_only: True`,排在流程證據四題之後,題目原文照〈兩題原文〉。觸發字(不分大小寫,沿用既有比對,先剝字串與註解):
   - `cs-ledger`:`Ledger`、`JournalEntr`、`AccountingEntr`、`DoubleEntry`、`\bDebit`、`Reversal`。`Ledger` 不加字邊界(`GeneralLedger`、`ILedgerService` 也要亮);`Debit` 只加前邊界,是為了不讓 `IsDebit`、`NonDebit` 這類組合字亮(這是字邊界的副作用,不是在判讀寫:`DebitCard` 一樣會亮)。
   - `cs-recon`:`Reconcil`、`Settlement`、`Discrepanc`。
   - 兩組觸發字照流程四題寫成具名常數 `_CS_LEDGER_WHEN`、`_CS_RECON_WHEN`,題目表引用常數。
   - 不收 `Balance`、`Credit`、`Refund`、`Payment`:太常出現在不是帳本的程式(畫面上的餘額、信用卡、退款流程呼叫第三方),誤亮會讓兩題變噪音;退款與付款流程的重送與補償已由流程證據四題問。
   - 測試照流程證據四題的拆法,另加題號常數 `_CS_LEDGER_RECON_QIDS = ("cs-ledger", "cs-recon")`:
     - `t_cs_ledger_recon_triggers`:逐列餵〈預期值表〉S1 的改動行看兩題亮不亮;兩題都在 cs 題組、帶兩個旗標、題目原文要求 `test:<名>`;觸發字跟本節清單逐字一致(S1)。
     - `t_cs_ledger_recon_test_only_write`:對兩題各送一份 `path:line` 證據與一份 `test:` 證據的表態,看寫側擋與收(S2)。
     - `t_cs_ledger_recon_test_only_check`:治理帳裡已有一筆 `path:line` 證據的 satisfied(模擬舊版寫側寫進去的),推送前 `code-loop check` 要擋(S5)。
   - 既有 `t_cs_flow_evidence_triggers` 的「其他 cs 題不帶 `test_evidence_only`」那一檢查,改成扣掉 `_CS_FLOW_QIDS` 與 `_CS_LEDGER_RECON_QIDS`;不改的話加題後它會紅。
   - 全表 id 守衛 `t_stack_question_triggers` 加兩個 id。
2. **範本 T4**:`skills/csharp-idioms/test-templates.md` 加一節 `## T4 帳本與對帳的性質測試`,排在 T3 之後,內容:
   - 開頭一段:抓什麼、不抓什麼(只驗轉接層看得到的行為;資料庫交易、併發寫入、真實對帳單格式不在這裡)。
   - **對帳十題**(調研〈設計檢核題〉對帳那十題,每題一行、帶出處簡稱);`cs-recon` 題目原文指到這裡。第 4 題(差異分類)與第 6 題(容差)要對應到範本:分類優先序寫在 ③ 的 `ExpectedKind`,容差寫在 ② 的 `Tolerance`。
   - **八條性質**一覽,每條一行講它抓哪一種錯:L00 送出的每筆都照原樣進帳(防空轉)、L01 每筆交易借貸加總為零、L02 餘額等於分錄加總、L03 已寫的分錄不被改、L04 同一筆重送幾次都等同送一次、L05 沖正後淨額為零、R01 每筆差異落在預期的那一類而且只落一類(兩邊一致或差額在容差內的不報)、R02 同一份輸入重跑結果不變。點明 L01 抓不到重送多記。
   - **使用前提**:
     - 目標框架 net8.0 以上(CsCheck 4.9.1 的套件只帶 net8.0 的組件);.NET 9 用 CsCheck 4.9.1(5.x 只支援 .NET 10 以上,調研 E4 實測 NU1202);C# 10 以上(範本用檔案範圍的命名空間)。
     - xUnit v2。
     - 範本 ② 與 ③ 的命名空間要一致;專案改命名空間時兩段一起改。
     - 不靠 ImplicitUsings:③ 自己寫齊 `using System;`、`System.Collections.Generic`、`System.Linq`、`CsCheck`、`Xunit`。
     - 轉接介面是同步的;專案的帳本是非同步(`async`)時,轉接實作在裡面等結果(`.GetAwaiter().GetResult()`),只限測試用。轉接實作的最小範例寫成 ② 圍欄裡的註解,不另開圍欄(T4 固定三個圍欄)。
     - 轉接契約:每呼叫一次工廠就回一個全新、不跟別次共用狀態的實例(不用單例、固定名字的 InMemory 資料庫或靜態欄位);同一個 Id 的 `Post`、同一個沖正編號的 `Reverse` 重送時要等同只做一次,不丟例外;`Balance` 對沒入過帳的帳戶回 0;轉接層引用專案自己的領域型別時用完整名稱(範本在測試命名空間宣告了 `Entry`、`Item`、`Tx`、`Leg`、`DiffKind`,同名的專案型別會被遮住)。
     - 範本每條性質都設 `threads: 1` 依序跑:CsCheck 預設把迭代分到多條執行緒同時跑,轉接層只要碰到任何共用狀態就會偶發誤紅,連縮小出來的反例都被汙染。
     - 每條 2000 次、轉接層打到記憶體裡的實作時一條約一秒內;打到真資料庫會慢很多,這時把 `Iter` 調小並寫進 reason。
     - 不依賴專案的 nullable 設定:③ 開頭寫 `#nullable enable`,關掉 nullable 又把警告當錯誤的專案也編得過。
     - 產生器的假設:帳本每腿金額小數兩位、不為 0;每筆交易各腿帳戶不同;帳戶是 A–D 四個字串;沖正只對已入帳的交易,同一筆可能收到同一個沖正編號重送;對帳兩邊的金額改動後可能是 0 或負數;容差的方向是「差額大於容差才報」,產生器有一種「差額剛好等於容差」的項,專案的方向不同時要連 `ExpectedKind` 與產生器那一種一起改。
   - **程式碼三段**,各一個圍欄:①測試專案要加的套件(```xml)②`UnderTest.cs`:兩個工廠、`ReversalId`、`Tolerance`,加上註解寫的轉接實作最小範例(```csharp,標明「專案改這裡」)③`ReconProperties.cs`:`#nullable enable`、轉接介面、產生器、差異分類規則、八條性質(```csharp)。③原樣貼;唯一的例外是專案的差異分類優先序跟範本不同(範本是金額不符優先於狀態不符),這時改 `ExpectedKind` 那一處。
   - **怎麼證明它有用**:專案貼好之後,把自己帳本的去重拿掉跑一次,L04 要紅;沖正改成直接改原分錄跑一次,L03 要紅——兩個都紅才算接好(比照 T2〈再收一種:破壞測試證據〉的精神,但這份不接資安證據閘、不留報告檔)。
   - 斷言只用 `Assert.Equal`、`Assert.Empty`、`Assert.Contains` 這類一定印出兩邊值的寫法,不用 `Assert.True`、`Assert.False`、`Assert.All`(前兩個紅了只印 false;`Assert.All` 包著 `Assert.True` 也一樣)。跟 T2 同一套;T1 用 `Assert.True` 加訊息參數是另一套,這份不改 T1。
3. **範本真的跑**:測試總檔加一支 `t_csharp_t4_recon_dotnet`,設了 `LUMOS_RECON_DOTNET=1` 才實跑:
   - 沒設時只跑不需 dotnet 的抽取那一半,另外印一行略過說明(新增行為,既有 `LUMOS_ARCH_DOTNET` 那支沒有這行)。
   - 圍欄抽取用既有的 `_csperf_fences`(它認得未閉合的圍欄);跑 dotnet 測試用既有的 `_arch_tpl_cs_dotnet_test`,加兩個參數:專案檔路徑(預設是現在寫死的架構測試專案檔)、額外環境變數(預設不加);`--no-build` 走它既有的 `extra` 參數。預設值就是現在的行為,既有呼叫端與架構那支的子程序環境都不變;docstring 改成不限架構專用。
   - 既有輔助取失敗名已經取最後一段再切編號(`Recon.Tests.LedgerProperties.L04_…` 取得到 `L04`),不改。這支呼叫時從額外環境變數傳 `DOTNET_CLI_UI_LANGUAGE=en`:中文介面下失敗行印「失敗」不是 `Failed`,既有正則抓不到。
   - 新增一個小輔助負責還原與建置兩步(`dotnet restore`,再 `dotnet build --no-restore`),回「成功」「還原失敗」「編譯失敗」三種;任一步逾時或找不到 dotnet 算那一步失敗。
   - 從 T4 的三個圍欄裡抽出①與③兩個:①的套件行原樣放進夾具的測試專案檔;③原樣寫成 `ReconProperties.cs`;②不抽,改用夾具自己的 `UnderTest.cs`(指到夾具帳本與對帳器,`Tolerance` 設 0.05 讓容差那條路有被走到)。夾具專案檔設 `<ImplicitUsings>disable</ImplicitUsings>`、`<Nullable>disable</Nullable>`、`<TreatWarningsAsErrors>true</TreatWarningsAsErrors>`,證明 ③ 不靠專案的隱式 using 與 nullable 設定也編得過。
   - 夾具帳本與對帳器(寫在測試總檔裡的 C# 字串)是正確寫法,讀 `RECON_BUG` 換成十二種錯法之一:`noop`、`dropleg`、`resend`、`edit`、`halfrev`、`round`、`double`、`dropTheirs`、`rerun`、`swapkind`、`swapside`、`notol`(各是什麼見〈預期值表〉)。
   - 先用上面的小輔助還原與建置一次,再用 `dotnet test --no-build` 跑正確版與十二種錯法,每種核對「紅了哪幾條」跟〈預期值表〉完全相同(不是只看有沒有紅)。某一種跑出來過數是空的而且沒抓到任何紅的名稱(逾時、測試主機崩潰),算「跑不起來」、判紅,不拿去跟預期值表比。
   - 設了環境變數卻找不到 dotnet、還原失敗或編譯失敗,一律算紅,跟 `LUMOS_ARCH_DOTNET` 那支一致;訊息分開寫「還原失敗(多半是離線或 NuGet 連不上)」與「編譯失敗」,讓人知道不是範本錯。
   - 跟 `LUMOS_ARCH_DOTNET` 那支一樣只用 PATH 上找到的 `dotnet`,不在測試裡指定版本;跑的人要讓 PATH 上是 .NET 9(例:PATH 前置 dotnet@9 那份;測試本身不設 `DOTNET_ROOT`,要設由跑的人在外面設)——夾具專案的目標框架是 net9.0,PATH 上只有 .NET 10 執行環境時測試主機啟動不了。
   - 測試執行器單支預設 180 秒會砍掉;實跑時要另設 `LUMOS_TEST_TIMEOUT=0`(同 `LUMOS_ARCH_DOTNET` 那支),寫進那支測試的說明。
4. **範本形狀守衛**:測試總檔加 `t_csharp_t4_recon_shape`(不用 dotnet,一般跑都會跑):T4 有三個圍欄且語言標記對;八條性質名稱各在說明與程式碼裡都出現;L04 的說明寫明 L01 抓不到重送;十題都在;程式碼裡沒有 `Assert.True`、`Assert.False`、`Assert.All`;③ 寫齊五個 using、開頭有 `#nullable enable`、八個 `Sample` 呼叫都帶 `threads: 1`;CsCheck 版本是 4.9.1;② 有 `ReversalId`、`Tolerance` 與轉接範例註解。
5. **文件與提示句同步**:[noclause:兩個 id 由 t_stack_question_triggers 全表比對與題號格式守衛守住;文件句子沒有機械守衛,靠實作提交前照本節清單逐處打開確認]
   - [[Systems/棧別提問表態閘]]:〈C# 流程證據四題〉之後加一小節〈C# 對帳兩題〉一兩行;全表題數那句(現為 79 題)照實數改;〈證據怎麼驗〉表那列寫「見下面〈C# 流程證據四題〉」處補上對帳兩題;〈C# 流程證據四題〉裡「這四題目前只帶前者」那句照留(講的是那四題),新小節寫明對帳兩題也只帶 `test_evidence_only`。
   - [[Systems/效能檢核目錄]]:〈題目 id 對照〉加兩列;〈①動手改代碼前〉那列全表題數 cs 從 10 改 12,同一格「cs 另有流程證據四題」那句後面補「另有對帳兩題 `cs-ledger`、`cs-recon`,同樣帶 `shape_only` 與 `test_evidence_only`」;〈③推送前〉那列講帶 `test_evidence_only` 的題時,補上對帳兩題。
   - [[Systems/補新語言SOP]]:題數參考 cs 從 9 改 11(不含外部回應碼題),括號補「含對帳兩題」。
   - `skills/lumos-code-loop/SKILL.md` 那句「目前是 C# 流程證據四題…」改成列六個 id(家是 [[Systems/每輪修補差異派工]]);`reference.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 若有同樣列舉一併改。型錄與技能檔裡講「四題對應 D 列」的句子講的是流程四題與情境決策表的對應,仍然正確,不改。
   - `skills/csharp-idioms/test-templates.md` 開頭段:「目前 T1、T2 是這一類」那段補一句 T4 是哪一類(跟 T3 一樣不是資安範本,由兩題的題目原文指過來)。
   - `skills/csharp-idioms/SKILL.md`:加一行指路(寫帳本或對帳程式前看 test-templates.md〈T4〉);技能檔本體有行數上限,只加一行。
   - [[Systems/csharp規則包]]:responsibility 的測試範本清單補 T4;加一條 WHY 記「範本多一條 L00 防空轉」的理由與實跑出處。新 WHY 帶 `[test:t_csharp_t4_recon_dotnet]`。夾具留在測試總檔字串裡,沒有另開的檔可以掛,所以家放這裡;測試總檔新增的題目測試說明寫進 [[Systems/棧別提問表態閘]] 的新小節,範本測試與 dotnet 輔助的參數說明寫進這裡。
   - `README.md` 的〈C# 收訊息、補償流程與重試的檢核題〉那段後面補一句對帳兩題(碰到帳本或對帳寫法時多兩題,證據同樣只收測試);README 沒有家,靠本清單。
   - [[Projects/CSharp架構與流程補強_調研]]:〈四個機制與不做清單〉第 4 項補指向這份;〈起因與現況缺口〉對帳那行補一句「範本與兩題由這份補上」。總路線沒有列這四個機制,不補。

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
- **專案貼範本那次推送會亮兩題**:專案把 T4 貼進自己的測試專案(例 `X.Tests/ReconProperties.cs`)時,改動行有 `ILedgerUnderTest`、`Reconcile`,兩題都會亮。是否亮取決於路徑:觸發判斷先用 pitfalls 的測試檔判斷把整支檔排除,`tests/`、`test/` 目錄或檔名帶 `_test.`、`test_` 的不進判斷,`X.Tests/` 這類命名不排除。已排除:那次答 satisfied、證據就指剛貼進來的那支性質測試,正好是題目要的;不為這次加測試目錄排除(排除了,之後在測試專案裡改帳本假實作就沒人問)。
- **實跑測試要網路與 .NET 9**:第一次還原要下載 CsCheck;這台機器預設的 dotnet 只有 .NET 10 執行環境,net9.0 的測試主機啟動不了(2026-12-14 模組邊界守衛實跑時遇到)。處理:只在設了環境變數才跑;設了之後還原或編譯失敗算紅(同範圍 3),訊息分開寫還原失敗與編譯失敗;要用哪份 dotnet 由跑的人的 PATH 決定(範圍 3)。
- **範本會不會誤紅合法的實作**:性質只在〈使用前提〉列的產生器假設下成立。會誤紅的合法設計有幾種,處理方式:
  - 同一筆交易同帳戶多腿合併、0 元腿不記:產生器改成每腿不同帳戶、金額不為 0,不產這種輸入。
  - 沖正編號規則、對帳容差各專案不同:搬進 ② 的 `ReversalId`、`Tolerance`,專案改 ②、不改 ③。
  - 差異分類優先序不同(例:狀態不符優先):要改 ③ 的 `ExpectedKind` 一處,範本寫明。
  - 其餘假設(帳戶 A–D、小數兩位、沖正只對已入帳、同一個沖正編號可能重送)不另處理,寫進〈使用前提〉與〈照實講的限制〉。
- **隨機測試會不會偶發紅**:夾具的正確帳本在上面的假設下每條性質對任何輸入都成立,不會偶發紅;埋錯版每條 2000 次,實跑十三種情境連跑兩次都翻到預期那幾條。已排除:若埋錯版某次沒翻紅(機率極低),該次算失敗,要回頭看產生器是不是產不出那種錯(例:`double` 要產生「金額與狀態同時不符」的項,`notol` 要產生「差額剛好等於容差」的項,產生器各有專門那一種)。
- 資安、資料遷移、不可逆操作:不碰(只改題目表、文件、測試;實跑在臨時目錄、跑完刪)。已排除:理由同前。觸發比對沿用既有 `_stack_norm_line`,新觸發字都是字面量或單一 `\b`,沒有巢狀量詞。

## 照實講的限制

- 只證明「有一支這個名字的測試存在」,不證明它是性質測試、不證明它有重送那條;同流程證據四題。
- 範本只驗轉接層看得到的行為:資料庫交易邊界、兩條連線同時寫、真實對帳單的格式與時區都不在範本裡。L04 只驗依序重送。
- 範本假設金額小數兩位且不為 0、每筆交易各腿帳戶不同、帳戶是 A–D 四個字串;專案不同要自己改產生器。沖正編號與容差在 ② 改。
- L05 只驗「沖正一筆已入帳的交易,沖正編號固定由 `ReversalId` 算出」;同一筆被不同沖正編號沖兩次、沖正一筆沒入帳的交易,產生器不產,這兩種錯抓不到(同一個沖正編號重送有產,由 L04 管)。
- 對帳產生器沒有重複鍵(同一邊兩筆同鍵)與時間差類別(截止點兩側各一筆);十題第 3 題(截止點與時區)只問不測。
- 觸發靠字面,自取名字(例 `BookKeeper`、`PostingService`)認不出;只改方法內文不亮。
- 既有比對先剝字串與註解:觸發字只出現在插值字串裡(例 `$"{ledger}"`)、或整行在以 `/*` 開頭的區塊註解裡,不亮。
- 只認 `.cs` 檔的改動行。
- 埋錯版十二種只證明「這十二種錯抓得到」,不證明其他錯抓得到;例如重送時記成不同金額、對帳把兩筆不同鍵配成一對,這份沒埋。

## 舊否決比對

2026-12-14 跑 `lumos rejections` 按概念比對,沒有撞到否決:
- [[Projects/Room資料庫測試守衛_計劃]] 否決過「題組表態(只問不擋)」——那裡程式看得出缺不缺,能真擋;這份要的是重送、沖正、重跑時的行為,程式看不出來,只能要測試證據,而且 `test_evidence_only` 會擋,不是只問。同流程證據四題的判斷。
- [[Systems/csharp規則包]] 否決過「只在技能檔寫壞例好例,不加測試」——一致,這份範本有形狀守衛與實跑測試。
- [[Projects/CSharp架構與流程補強_調研]] 建議第 4 個機制「CsCheck 範本含三條以上性質、必須含重送冪等、要求附變異證據」——一致;變異證據這份做成「工具鏈實跑十二種埋錯」加「範本教專案自己拿掉去重看紅」,不接推送前閘(見〈不做〉)。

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
| R01 用預期分類比對,不只數條數 | 性質測試拿簡化的參考模型當判準(model-based / 參考實作比對);CsCheck 作者把 model-based 列為最划算的一種 | https://anthonylloyd.github.io/blog/2024/07/07/cscheck-happy-state ;https://www.cs.princeton.edu/courses/archive/fall25/cos326/lec/f25-02-property-based-testing.pdf |
| 範本自帶 using、不靠 ImplicitUsings | 隱式 using 是專案層的 MSBuild 設定,沒開的專案不會有 | https://learn.microsoft.com/dotnet/core/project-sdk/overview |
| 性質依序跑(`threads: 1`) | CsCheck `Sample` 預設把迭代分到多條執行緒;r2 兩席各自實測工廠在 4 與 6 條執行緒被呼叫,單例帳本 L00 誤紅 | https://github.com/AnthonyLloyd/CsCheck ;本篇 r2 席報告 |
| dotnet 子程序設 `DOTNET_CLI_UI_LANGUAGE=en` | CLI 介面語言由這個變數決定,.NET 8 起 MSBuild 也跟著它 | https://learn.microsoft.com/dotnet/core/compatibility/sdk/8.0/msbuild-language |

## 驗收條款

- [S1] 當 C# 改動行出現帳本寫法,六個觸發字各一例(`public class GeneralLedger : ILedgerService`、`var e = new JournalEntry(txId, acct, amt);`、`var a = new AccountingEntry(id);`、`services.AddDoubleEntryPosting();`、`public decimal DebitAmount { get; init; }`、`await svc.PostReversal(id);`)時,C# 題組應亮 `cs-ledger`、不亮 `cs-recon`;出現對帳寫法,三個觸發字各一例(`public class SettlementReport`、`var d = Reconcile(ours, theirs);`、`report.Discrepancies.Add(x);`)時應亮 `cs-recon`、不亮 `cs-ledger`;只出現 `var balance = account.Balance;`、`if (card.IsDebit) return;`、`await payments.RefundAsync(id);` 時兩題都不應亮;改動 400 行一般寫法時兩題也不應因行數門檻而亮;兩題都在 cs 題組、帶 `shape_only` 與 `test_evidence_only`、觸發字與範圍 1 清單逐字一致。[scope:1] [test:t_cs_ledger_recon_triggers]
- [S2] 當表態檔裡 `cs-ledger` 或 `cs-recon` 答 satisfied 而證據是 `src/Ledger.cs:12` 時,`lumos code-loop dispositions` 應回 2、不寫入,錯誤句含「這題要指到一支測試」;證據寫 `test:L04_同一筆重送幾次都等同送一次` 時應照常收。[scope:1] [test:t_cs_ledger_recon_test_only_write]
- [S3] 範本檔 `skills/csharp-idioms/test-templates.md` 應有 `## T4 帳本與對帳的性質測試` 一節,節裡有三個圍欄(xml 一個、csharp 兩個)、八條性質名在說明與程式碼都出現、對帳十題都在、寫明 L01 抓不到重送、程式碼不用 `Assert.True`、`Assert.False`、`Assert.All`、第三段寫齊五個 using 並以 `#nullable enable` 開頭、八個 `Sample` 呼叫都帶 `threads: 1`、第二段有 `ReversalId`、`Tolerance` 與轉接範例註解、CsCheck 版本是 4.9.1。[scope:2,4] [test:t_csharp_t4_recon_shape]
- [S4] 設了 `LUMOS_RECON_DOTNET=1` 時,把 T4 第三個圍欄原樣接上夾具帳本與對帳器(夾具專案關掉 ImplicitUsings 與 Nullable、警告當錯誤)建置並跑,正確版應八條全過;十二種埋錯版各自紅的性質應恰好是〈預期值表〉那一列(多紅、少紅都算不符);設了環境變數卻還原失敗、編譯失敗或跑不起來(過數是空的而且沒抓到紅的名稱)應算紅。[scope:3] [test:t_csharp_t4_recon_dotnet]
- [S5] 當治理帳上 `cs-ledger` 或 `cs-recon` 的 satisfied 紀錄證據是 `path:line`(繞過寫側、直接寫帳)時,推送前的 `code-loop check` 應把那一題判成問題並擋下,訊息含「這題要指到一支測試」;證據是存在的 `test:<名>` 時應判過。[scope:1] [test:t_cs_ledger_recon_test_only_check]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 改動行 `public class GeneralLedger : ILedgerService` | 亮 `cs-ledger`、不亮 `cs-recon` | 範圍 1:`Ledger` 不加字邊界 |
| S1 | 改動行 `var e = new JournalEntry(txId, acct, amt);` | 亮 `cs-ledger`、不亮 `cs-recon` | 範圍 1:帳本觸發字 JournalEntr |
| S1 | 改動行 `var a = new AccountingEntry(id);` | 亮 `cs-ledger`、不亮 `cs-recon` | 範圍 1:帳本觸發字 AccountingEntr |
| S1 | 改動行 `services.AddDoubleEntryPosting();` | 亮 `cs-ledger`、不亮 `cs-recon` | 範圍 1:帳本觸發字 DoubleEntry |
| S1 | 改動行 `public decimal DebitAmount { get; init; }` | 亮 `cs-ledger`、不亮 `cs-recon` | 範圍 1:`\bDebit` |
| S1 | 改動行 `await svc.PostReversal(id);` | 亮 `cs-ledger`、不亮 `cs-recon` | 範圍 1:帳本觸發字 Reversal(同行沒有別的觸發字) |
| S1 | 改動行 `public class SettlementReport` | 亮 `cs-recon`、不亮 `cs-ledger` | 範圍 1:對帳觸發字 Settlement |
| S1 | 改動行 `var d = Reconcile(ours, theirs);` | 亮 `cs-recon`、不亮 `cs-ledger` | 範圍 1:對帳觸發字 Reconcil |
| S1 | 改動行 `report.Discrepancies.Add(x);` | 亮 `cs-recon`、不亮 `cs-ledger` | 範圍 1:對帳觸發字 Discrepanc |
| S1 | 改動行 `var balance = account.Balance;`、`if (card.IsDebit) return;`、`await payments.RefundAsync(id);` | 兩題都不亮 | 範圍 1:不收 Balance、Refund;`IsDebit` 沒有前邊界 |
| S1 | 超過行數門檻(預設 300)的 400 行 `var x = 1;` | 兩題都不亮 | 範圍 1:`shape_only` |
| S2 | `cs-ledger` satisfied、evidence `src/Ledger.cs:12` | 回 2、不寫入、含「這題要指到一支測試」 | 範圍 1:沿用 `test_evidence_only` |
| S2 | `cs-recon` satisfied、evidence `src/Recon.cs:3` | 回 2、含「這題要指到一支測試」 | 範圍 1:兩題都帶 test_evidence_only |
| S2 | `cs-ledger` satisfied、evidence `test:L04_同一筆重送幾次都等同送一次` | 收 | 範圍 1:測試證據照收 |
| S3 | 範本檔 | 有 T4、三圍欄、八條性質、十題、L01 抓不到重送那句、沒有 `Assert.True`/`Assert.False`/`Assert.All`、五個 using、`#nullable enable`、八處 `threads: 1`、`ReversalId`、`Tolerance` 與轉接範例註解、CsCheck 4.9.1 | 範圍 2、4 |
| S4 | 正確版 | 八條全過 | 動筆前實跑(r1 折入後重跑) |
| S4 | `noop`(帳本什麼都不記) | 只紅 L00 | 動筆前實跑;L00 防空轉的理由 |
| S4 | `dropleg`(少記最後一腿) | 紅 L00、L01 | 動筆前實跑(r1 折入後重跑) |
| S4 | `resend`(同 id 重送又記一次) | 紅 L00、L04、L05;L01 不紅 | 動筆前實跑;調研 E4 |
| S4 | `edit`(沖正時把原分錄改成 0) | 紅 L00、L03 | 動筆前實跑(r1 折入後重跑) |
| S4 | `halfrev`(沖正只沖一半) | 只紅 L05 | 動筆前實跑(r1 折入後重跑) |
| S4 | `round`(算餘額時每筆四捨五入到整數) | 只紅 L02 | 動筆前實跑(r1 折入後重跑) |
| S4 | `double`(金額與狀態都不符時報兩類) | 只紅 R01 | 動筆前實跑(r1 折入後重跑) |
| S4 | `dropTheirs`(漏報他有我無) | 只紅 R01 | 動筆前實跑(r1 折入後重跑) |
| S4 | `rerun`(第二次跑少一筆) | 只紅 R02 | 動筆前實跑(r1 折入後重跑) |
| S4 | `swapkind`(金額不符報成狀態不符、狀態不符報成金額不符) | 只紅 R01 | 動筆前實跑;r1 審查發現只數條數的 R01 抓不到 |
| S4 | `swapside`(我有他無與他有我無對調) | 只紅 R01 | 動筆前實跑;r1 審查發現 |
| S4 | `notol`(忽略容差,差額剛好等於容差也報金額不符) | 只紅 R01 | 動筆前實跑;證明容差那條路有被走到 |
| S4 | 設了環境變數、還原或編譯失敗 | 算紅,訊息分開寫還原失敗與編譯失敗 | 範圍 3;同 `LUMOS_ARCH_DOTNET` |
| S4 | 設了環境變數、某一種跑出來過數是空的而且沒抓到紅的名稱 | 算紅(跑不起來),不跟預期值表比 | 範圍 3:逾時或測試主機崩潰不能當成全綠 |
| S5 | 治理帳 `cs-ledger` satisfied、evidence `src/Ledger.cs:3`(檔與行都存在) | `code-loop check` 擋、含「這題要指到一支測試」 | 範圍 1:讀側共用判斷 |
| S5 | 治理帳 `cs-recon` satisfied、evidence 存在的 `test:<名>` | 判過 | 範圍 1:測試證據照收 |

動筆前實跑:2026-12-14,.NET SDK 9.0.117、CsCheck 4.9.1、xunit 2.9.3、每條 2000 次,範本草稿與夾具在編排者 scratchpad;r1 折入後(R01 改比類別、產生器修正、`ReversalId` 與 `Tolerance` 搬進 ②、夾具關掉 ImplicitUsings、夾具容差 0.05)重跑十三種情境,連跑兩次都是上表的紅綠;r2 折入後(八條性質加 `threads: 1`、③ 開頭 `#nullable enable`、夾具改成 Nullable 關閉加警告當錯誤)再跑一次,紅綠不變,整套約一分鐘。

## 合約候選

候選不等於已標;蓋章照 `guard scaffold → bind → audit` 走,不確定就不標。

- 範本必須有「同一筆重送等同送一次」(L04)與防空轉(L00):拿掉任一條,實跑那支測試在 `resend`、`noop` 情境會少紅(S4)。
- 兩題都帶 `test_evidence_only`(S2)。

## 回退

- **整包還原**:拿掉兩題、T4 一節、五支新測試、全表 id 守衛的兩個 id、流程證據觸發測試扣掉對帳兩題那處、範圍 5 的文件句子、csharp規則包那條 WHY 與 responsibility 補的 T4、調研補的指向;dotnet 輔助的三個新參數預設值就是舊行為,可留,計劃狀態改回並寫明原因。測試總檔是簽過名的檔,還原要 `lumos anchor approve`。
- **只拿掉題目、留範本**:刪兩題與範圍 5 講題目的句子,T4 與兩支範本測試照留;S1、S2、S5 的三支測試要一起拿掉,流程證據觸發測試扣掉對帳兩題那處改回,測試總檔重簽;T4 開頭與對帳十題裡「由兩題的題目原文指過來」「`cs-recon` 題目原文指到這裡」兩句改成「獨立範本,沒有檢核題指入」,README 補的那句一起拿掉。
- **在途分支**:退掉題目後照常 `--carry` 產樣板;題目表已沒有的 id 不會被帶過來(同流程證據四題〈回退〉)。
- **整包還原後的消費專案**:已用 `lumos update` 收進新版的,要各自再跑一次 `lumos update` 才會退回。
- **殺傷力**:拿掉任一個觸發字,S1 那個字的那一列要紅(每個字各一列,一一對應);把 T4 程式碼裡 L04 或 L00 整條拿掉,S3 與 S4 要紅;把 R01 改回只數條數,S4 的 `swapkind`、`swapside` 兩列要紅;把夾具某種埋錯拿掉(讓它等於正確版),S4 那一列要紅;把讀側共用判斷拿掉,S5 要紅。

## 審計修正紀錄

- r1(2026-12-14,4 席):28 條/blocking 5/R01 只數條數抓不到換類換邊、範本草稿自己違反斷言規則、加題會讓流程證據測試紅、範本在沒開隱式 using 的專案編不過、實跑測試沒重用既有輔助;26 條折入,2 條附理由放行(斷言風格跟 T2、家放 csharp規則包)。席報告與收貨紀錄在 `governance/review-reports/csharp對帳不變量範本/`。
- r1 行為斷言例:R01 改用預期分類比對後,`swapkind`(金額不符報成狀態不符)→ 只紅 R01;舊的只數條數寫法在同一輸入 → 八條全綠(編排者在副本實跑重現)。

- r2(2026-12-14,4 席):20 條/blocking 2/性質測試預設多執行緒跑會讓共用狀態的帳本偶發誤紅、要求附範例卻規定恰好三個圍欄;另有轉接契約沒寫齊、nullable 設定、既有輔助其實不用修、還原建置流程沒定義、同步清單漏 README 與效能檢核目錄子句、命名偏離前例等小問題;20 條全折。席報告與收貨紀錄同目錄。
- r2 行為斷言例:夾具改成 Nullable 關閉加警告當錯誤 → 舊 ③(沒有 `#nullable enable`)建置失敗、出兩個 CS8632;加上後建置成功、十三種情境紅綠不變。

- 代碼審 r1(2026-12-14,2 席):5 條/blocking 0/取 T4 一節自寫了第二套切節寫法,程式碼框裡的井號行會把節截短;另有 dotnet 環境寫兩份、還原失敗沒帶離線提示、形狀測試少五種改壞;4 條折入(切節改用既有函式、抽共用環境、補提示並由 `t_cs_restore_build_hint` 釘住、補五種改壞),夾具內嵌 1 條附理由放行(搬檔時機已有回頭條件)。席報告與收貨紀錄在 `governance/review-reports/code-csharp對帳不變量範本/`。
- 代碼審 r2(2026-12-14,2 席):3 條/blocking 0/還原失敗提示放在輸出開頭、呼叫端只印尾端 800 字會被截掉,找不到 dotnet 與逾時兩條出口沒帶提示;新測試暫改 PATH 沒用既有換環境輔助;3 條全折(提示統一在尾端、每個還原失敗出口都帶,測試改用 `_with_env`)。
- 代碼審 r2 行為斷言例:假 dotnet 還原時吐 3000 字 → 尾端 800 字裡有提示;PATH 裡沒有 dotnet → 判還原失敗且帶提示;編譯失敗不帶。
- 代碼審 r1 行為斷言例:範本 ③ 開頭插一行 `## 圍欄裡的井號行` → 舊切節在那行截斷、形狀檢查報八條性質都不見;改用既有函式後 0 問題。

## 要人裁

- 兩題的觸發字清單、題號、題目原文、八條性質的選法、「不收 Balance/Credit/Refund/Payment」與「寧可多問」的取捨是編排者依使用者「無人值守,你幫我做最佳判斷」代裁,待使用者複核。
- r1 折入的取捨(R01 的分類優先序是金額優先、還原失敗算紅、產生器排除 0 元腿與同帳戶多腿、夾具容差 0.05、多加 `swapkind`、`swapside`、`notol` 三種埋錯、測試拆成三支照流程證據前例)同樣是編排者代裁,待使用者複核。
- r2 折入的取捨(所有性質改單執行緒、轉接範例放進 ② 的註解、還原建置另寫小輔助、測試與常數改名照前例、夾具到兩個類別以上再搬檔)同樣是編排者代裁,待使用者複核。
