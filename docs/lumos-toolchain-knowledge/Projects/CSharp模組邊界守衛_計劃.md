---
type: project
status: todo
created: 2026-12-13
updated: 2026-12-13
tags:
  - type/project
  - status/todo
  - scope/guards-gates
lands_in:
  - Systems/csharp-arch-template
related:
  - "[[Projects/CSharp架構與流程補強_調研]]"
  - "[[Projects/CSharp架構守衛_計劃]]"
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Systems/csharp-arch-template]]"
---
# CSharp模組邊界守衛_計劃

> 白話:現在的 C# 架構範本只管「層」(領域、應用、基礎設施、API 誰能碰誰),不管「業務模組」——訂單模組的程式可以直接拿付款模組的領域物件來用,沒有任何一條規則會紅。這份計劃讓產生器多收一個參數,宣告專案裡有哪些業務模組;有宣告時,產出的架構測試多三支:模組之間只准碰對方放在 Contracts 的型別、Contracts 自己不准洩漏模組內部型別、宣告的模組名在程式裡真的找得到。沒宣告就不產這三支,節點上明寫「模組之間的相依沒檢查」。

調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制與不做清單〉第 3 個的前半(模組邊界)。後半「以違規為單位的基準線」另開一份計劃,設計前先實測 ArchUnitNET 能不能逐條列出違規的來源與目標型別。程式還沒寫。

PRIOR-ART: Spring Modulith 把主套件底下的直接子套件當模組、別的模組只准碰它的 API 套件(`verify()`);kgrzybek/modular-monolith-with-ddd 用 NetArchTest 逐模組寫「不准相依其他模組的命名空間」、只放行收整合事件的處理器;ArchUnitNET 的 Slices 以葉命名空間切、切不出模組級(調研 E8 實跑),所以照 Spring Modulith 的規則形狀用 ArchUnitNET 的型別規則自己寫,不另裝套件。
RETIRE-IF: 2027-06-30 人裁時,Enzo 手上的 C# 專案沒有任何一個用 `--context` 產過架構測試,就撤掉參數、資料檔的八塊與它們的測試;或採用的專案回報 M01 誤報(合規的寫法被判紅)多過真報。

## 摘要

- **宣告**:`lumos arch-template csharp … --context Orders --context Payments`(可重複,至少兩個)。沒給 `--context` 時產出除了節點多一行「沒宣告業務模組」之外,跟現在逐字相同。
- **模組是誰**:型別的命名空間是 `<根>.<層>.<模組>` 或它底下(層是 Domain、Application、Infrastructure、Api 之一,模組名是根與層之後的那一段、整段相等;根可以帶點號,例如根是 `Shop.Core` 時模組在 `Shop.Core.Domain.<模組>`)。例:`Shop.Domain.Orders.Order`、`Shop.Application.Orders.Handlers.PlaceOrderHandler` 屬 Orders;`Shop.Api.Contracts.Orders.PlaceOrderRequest`、`Shop.Domain.SeedWork.Entity` 不屬任何模組。
- **對外窗口**:模組 X 的 Contracts 是 `<根>.Application.<X>.Contracts` 或它底下。
- **三支測試**:
  - `M00`(慣例,不對應 RULE 行):每個宣告的模組在未扣舊檔時至少有一個型別;打錯字、或模組不在「根與層之後那一段」時紅,點名哪幾個。
  - `M01`:模組 X 的型別不相依別的模組 Y 在 Contracts 以外的型別。
  - `M02`:任何模組的 Contracts 型別不相依任何模組在 Contracts 以外的型別(含自己模組的領域型別)。
- **不屬任何模組的型別不受模組規則管**:共用核心(`Domain.SeedWork`、`Domain.Shared`)、API 層的控制器與 `Api.Contracts`、基礎設施的 `Persistence` 照舊只受層規則管。

## 為什麼

- 新公司必備技能有「微服務、DDD、Clean Architecture」;模組化單體的模組邊界是「之後拆成微服務拆不拆得開」的前提,邊界一破就只能整包拆。
- 現在的範本粒度固定是四層,層規則抓不到同一層裡跨模組的相依(調研第 41 行的盤點)。實例:夾具的 `Shop.Domain.Payments.Payment.StartFor` 收一個 `Order` 物件、`Shop.Application.Payments.PayOrderHandler` 注入 `IOrderRepository`,四層規則全綠。
- 模組名只有人知道(程式看不出哪個命名空間是業務模組、哪個是技術分類),所以要宣告;沒宣告就檢查會靜默全綠,違反〈沒檢查要講〉([[Projects/CSharp誠實層_沒檢查要講_計劃]])。

## 用詞

- **層**:Domain、Application、Infrastructure、Api 四個組件,一層一個 `.csproj`(既有範本的 `modules=multi`,開關名 `modules` 已被「層=組件」佔用,所以新參數不叫 modules)。
- **業務模組**:`--context` 宣告的名字;DDD 的限界上下文在模組化單體裡通常一個對一個模組,所以參數叫 context。
- **Contracts**:模組給別的模組用的型別(介面、DTO、整合事件——模組發給別的模組訂閱的事件訊息),放 `<根>.Application.<模組>.Contracts`。跟既有的 `Api.Contracts`(對外 HTTP 的請求與回應型別)是兩回事。
- **舊檔清單**:`.lumos/arch-legacy.json`,`legacy=new-only` 時清單上的檔照舊鄰居審(架構對齊審查席拿同資料夾既有檔當比較基準,不套目標架構規則);模組規則的主詞一樣扣清單上的型別(既有 `{{NEW}}` 片段)。
- **衍生開關**:不是使用者給的開關,是產生器從參數算出來、只給資料檔的條件用的值;這份新增一個 `bizmod`(`on`/`off`),`--context` 有給是 on。

## 範圍

1. **產生器收 `--context`**:`scripts/lumos` 的 arch-template 子指令加 `--context`(可重複,預設空)。判錯一律 rc 2、不印產出:
   - 棧不是 csharp 時給了 → 「android 不收 --context」。
   - 名字不是單段 C# 識別字(`[A-Za-z_][A-Za-z0-9_]*`,不收點號)、是 C# 保留字(沿用 csharp 那列的 `root_reserved`)、或不分大小寫等於 Domain、Application、Infrastructure、Api、Contracts → 點名那個名字與原因。
   - 不分大小寫重複 → 點名重複的名字(大小寫不同的兩個命名空間在不分大小寫的檔案系統上同一個資料夾,當成打錯)。
   - 只給一個 → 「至少兩個,一個模組沒有別的模組可以隔開」。
   - 給了 `--context`:棧別表 csharp 那列多一欄衍生開關 `bizmod`(on/off),資料檔的塊頭(每塊開頭那行 `=== <種類> <條件>`)可以寫 `bizmod=on`、`bizmod=off`。`_arch_tpl_render` 把衍生開關併進交給 `_arch_tpl_blocks` 驗塊頭的開關表、也併進交給 `_arch_tpl_compose` 的開關值;衍生開關不進 `row["switches"]`(那張表的每一格都要使用者明給,且文件測試要求剛好四個開關)。`--context` 走 `cmd_arch_template` 的獨立參數 `contexts`(預設空),不放進 switches 字典;android 給了照「android 不收 --context」擋;開關說明文字(`{{SWITCHES}}`)尾端加「、業務模組=Orders,Payments」。沒給時說明文字不變。
   - 新佔位字:`{{MODULE_LIST}}`(C# 字串清單,用那列的 `str_lit`)、`{{MODULE_TEXT}}`(人讀清單,反引號包)。
2. **資料檔加八塊**(兩塊 rule、兩塊 node、一塊 code、三塊 test):`scripts/templates/csharp-arch-target.md` 加:
   - `rule bizmod=on` 兩行(M01、M02)、`node bizmod=on` 一段(宣告了哪些模組、Contracts 在哪、不屬模組的型別不受管、改模組要重跑產生器或同步改 Layers.cs 的 `Modules` 與節點)、`node bizmod=off` 一行(「沒宣告業務模組:模組之間的相依沒檢查;要檢查就用 --context 重跑產生器」)。
   - `code bizmod=on`:Layers.cs 加 `Modules` 陣列與兩支產生正規式字串的函式(傳模組名清單進去,回「屬於這些模組」與「在這些模組的 Contracts 裡」的命名空間樣式),樣式照既有規矩以 `(\.|$)` 收尾、根命名空間用 `{{ROOT_RE}}`。
   - `test bizmod=on convention` 的 M00、`test bizmod=on` 的 M01、M02。M01 逐模組各評一次(主詞是那個模組、對象是其他模組在 Contracts 以外的型別),每次的失敗訊息收齊後一次斷言,不在第一個模組紅就停(寫法:每個模組的 `.Check(Arch)` 包在 try/catch 裡收例外訊息,最後 `Assert.True(訊息清單是空的, 全部訊息)`;不靠模板沒用過的評估 API,實作時用 dotnet 實跑確認訊息有點名違規型別)。主詞:規則 `That()` 那一邊選出的、被檢查的型別。主詞帶 `{{NEW}}` 並一律 `.WithoutRequiringPositiveResults()`(模組可以合理地還沒有某層的型別;空轉由 M00 擋)。
   - 資料檔檔頭說明補新佔位字與衍生開關的寫法。
3. **夾具情境**:測試總檔的 C# 夾具情境表多幾列模組情境(`_ARCH_TPL_CS_SCENARIOS` 每列的開關改動照舊,另在情境列加一個模組清單欄,由 `_arch_tpl_cs_fixture_install` 轉給產生器的 contexts 參數;夾具是 `governance/fixtures/csharp-ddd-template.json`,一份 .NET 9 DDD 示範方案的原始碼快照,測試把它展開成臨時專案再跑產生器),設了 `LUMOS_ARCH_DOTNET` 時用 dotnet 實跑:
   - 宣告 Orders、Payments、照夾具原樣 → 只紅 M01,訊息點名 `Shop.Domain.Payments.Payment` 與 `Shop.Application.Payments.PayOrderHandler`。
   - 宣告 Orders、Catalog,另寫 `Shop.Application.Orders.Contracts.IOrderLookup` 與只用它的 `Shop.Application.Catalog.ListCatalog` → 全綠(Payments 沒宣告,不受管)。
   - 上一列再寫一支 `Shop.Application.Orders.Contracts.OrderSnapshot` 帶 `Shop.Domain.Orders.Order` 欄位 → 只紅 M02。
   - 宣告 Orders、Catalgo(打錯) → 只紅 M00,訊息點名 Catalgo。
   - `legacy=new-only`:第二列的 Catalog 多一支直接用 `Shop.Domain.Orders.Order` 的檔,列在舊檔清單上 → 全綠;不列 → 紅 M01。
4. **文件**:`skills/lumos-project-notes/commands/target-arch-csharp-template.md` 的〈先問人三題〉之後另起一節〈有業務模組時〉(不改原節名與「三題」字樣,`t_arch_template_csharp_doc_adoption_steps` 靠節名找段落),寫「有沒有業務模組、叫什麼」與 Contracts 放哪;`--context` 不列進〈開關〉表(那張表是四個開關,`t_arch_template_csharp_doc_matches_switches` 要求剛好四列),在新節寫指令範例;[[Systems/csharp-arch-template]] 補一行 WHY 與指令範例;[[Projects/CSharp架構守衛_計劃]] 的 status 從 todo 更正(它的範圍已隨主線落地,改前先跑 spec-trace 確認)。[noclause:文件與狀態更正,由 lint 與 spec-trace 驗]

## 不做

- **基準線**(以違規為單位凍結既有違規):另開一份計劃。這份的漸進採用照既有舊檔清單(`legacy=new-only`)。
- **模組之間只准走事件**(kgrzybek 的嚴格版:連對方的同步介面都不准碰):Spring Modulith 與多數模組化單體允許同步呼叫對方公開的 API;只准事件會把每個同步查詢都改成最終一致,不是範本該替專案決定的事。
- **模組之間沒有循環**:Spring Modulith 會擋;這份的 M01 已擋掉經由內部型別的循環,只剩經由 Contracts 的循環(X 用 Y 的 Contracts、Y 用 X 的 Contracts)。
- **模組放在根與層之後那一段以外的位置**(例:技術先分、模組在更深一段的 `Shop.Api.Contracts.Orders`):不屬任何模組,只受層規則管。
- **一個模組一組專案**(`Orders.Domain.csproj`、`Orders.Contracts.csproj`):既有範本固定四層四支專案檔,不支援;專案參考層級的模組守衛(專案參考只准指到對方的 Contracts 專案)跟著不做。
- **InternalsVisibleTo 後門**:這個範本裡模組共用同一層的組件,模組邊界本來就不靠 `internal`,沒有後門可堵。
- **產生器去檢查模組名在原始碼資料夾裡存在**:資料夾跟命名空間可以不同,改由 M00 在編譯後的型別上判。

REVISIT:2027-03-31 看採用的專案有沒有經由 Contracts 的模組循環;有就補一支 M03(模組之間的相依不成環),沒人採用就照 RETIRE-IF 撤
REVISIT:2027-03-31 問 Enzo 新公司的模組是不是放在命名空間「根與層之後那一段」;不是就照實際位置改成員樣式(或改成可宣告的段位)

## 實務隱患

- **把型別搬出模組命名空間就躲過規則**:規則只管宣告模組裡的型別。審查時看到「新型別放在共用核心或根命名空間」要問為什麼。已排除機械擋:哪些型別該屬哪個模組程式看不出,寫成規則會一直誤報。
- **反射、DI 字串註冊、動態 SQL、跨模組共用資料表**:ArchUnitNET 看的是編譯後的型別相依,這些看不到。已排除:調研〈一、架構邊界〉同句(反射、DI 以字串註冊、動態 SQL、跨模組直連同一張表都守不到),沒有靜態工具看得到。
- **Contracts 帶共用核心型別**:`Money` 這類放在 `Domain.Shared` 的值物件可以出現在 Contracts(不屬任何模組)。這是刻意的:否則每個模組都要複製一份 Money。
- **宣告成技術分類名**(`--context Services`、`Shared`、`SeedWork`):會把共用核心或領域服務變成模組,其他模組碰它就紅。不擋:這些名字在別的專案可能真的是業務模組;M01 紅的訊息會點名,改宣告即可。
- **效能**:M01 對 n 個模組評 n 次規則;調研 E8 量到一條規則 100–160 毫秒,10 個模組約 1.5 秒。已排除平方級:對象用一條「其他模組」的樣式,不是逐對評。
- **併發、資安、金流、不可逆**:不碰。產出是消費專案自己跑的測試碼,產生器只讀不寫。
已排除:金流:文中的 Payment 是夾具示範專案的模組名,這份不碰任何付款流程
已排除:對外送出:產生器只印到終端,不送任何東西出去;「對外窗口」指模組之間的公開型別
已排除:不可逆:產生器只讀不寫,產出由人存檔,刪掉就還原
已排除:守衛面:不改任何推送閘或審查閘,只多產出消費專案自己跑的架構測試

## 照實講的限制

- 模組規則只管宣告過、而且在命名空間「根與層之後那一段」的模組。
- 模組名改了、新增了模組,要重跑產生器(或同步手改 Layers.cs 的 `Modules` 與節點的 RULE 行);M00 只抓「宣告了卻找不到」。

REVISIT:2027-03-31 看採用的專案有沒有「加了新模組卻沒重跑產生器」;有就補反向檢查:領域層與應用層「根與層之後那一段」的命名空間都要在宣告清單或另列的非模組清單上
- 架構測試由消費專案自己 `dotnet test`,工具鏈不跑、不讀結果(既有範本同此)。

## 舊否決比對

2026-12-13 跑 `lumos rejections` 按概念比對:
- [[Systems/csharp-arch-template]]「把九個型別名做成產生器參數」被否決、改成型別名集中在 Anchors 讓專案自己改。這份把模組名做成參數,形狀不同:型別名是「規則永遠要查、只是名字可能不同」,模組名決定「要不要產出模組規則」;做成 Layers.cs 裡預設空的陣列,沒填時三支測試只能靜默全綠或全紅,兩樣都錯。
- [[Systems/csharp-arch-template]]「把 modules 開關從 C# 那一列整個拿掉」被否決——一致,`modules` 照留,新參數另取名。
- [[Systems/android-arch-template]]「每個棧各寫一套產生器函式」被否決——一致,只在棧別表 csharp 那列加欄位,產生器本體照查表。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 模組=根底下固定一段、只准碰對方的 API 層 | Spring Modulith 模組定義與 verify() | https://docs.spring.io/spring-modulith/reference/verification.html |
| 逐模組寫「不相依其他模組的命名空間」的架構測試 | kgrzybek/modular-monolith-with-ddd 的 ModuleTests | https://github.com/kgrzybek/modular-monolith-with-ddd/blob/master/src/Tests/ArchTests/Modules/ModuleTests.cs |
| 不用 Slices、改寫型別規則 | ArchUnitNET Slices 以葉命名空間切,切不出模組級 | 調研 E8 實跑;https://archunitnet.readthedocs.io/en/stable/guide/ |
| 命名空間比對用樣式並以 `(\.\|$)` 收尾 | `ResideInNamespace` 是全名相等,子命名空間會漏 | [[Projects/CSharp架構守衛_計劃]] 實測 H1、H2;調研 E8 |
| Contracts 不准洩漏內部型別 | 調研第 65 行(推論,不是文獻) | [[Projects/CSharp架構與流程補強_調研]] |
| 宣告的模組要找得到型別 | 空主詞會讓規則空轉照綠;既有 A00 同理 | [[Projects/CSharp架構守衛_計劃]] S22 |
| 沒宣告要講 | 沒檢查要講的誠實層 | [[Projects/CSharp誠實層_沒檢查要講_計劃]] |

## 驗收條款

- [S1] [scope:1] 當 `arch-template csharp` 給了 `--context Orders` 一個、`--context Orders --context orders`、`--context Shop.Orders`、`--context class`、`--context Contracts`、`--context Api` 其中之一時,應 rc 2、不印產出,訊息點名那個名字與原因;`arch-template android … --context Orders --context Payments` 應 rc 2、訊息含「android 不收 --context」。 [test:t_arch_template_csharp_context_rejects]
- [S2] [scope:1] 當 csharp 沒給 `--context` 時,產生器 應 印出跟加這個功能之前除了節點多一行「沒宣告業務模組」之外逐字相同的四段;給了 `--context Orders --context Payments` 時,產生器 應 在節點的開關說明尾端寫「、業務模組=Orders,Payments」、在 Layers.cs 寫 `Modules = { "Orders", "Payments" }`。 [test:t_arch_template_csharp_context_output]
- [S3] [scope:2] 當給了 `--context` 時,產生器 應 讓八種開關組合的 RULE 行數都比沒給時多 2(M01、M02)、測試數多 3(M00、M01、M02),RULE 行綁的測試名都在測試檔裡找得到;沒給時規則數 應 照舊是 25、22、18、16。 [test:t_arch_template_csharp_context_output]
- [S4] [scope:3] 當夾具宣告 Orders、Payments 而程式照原樣時,dotnet 實跑應只紅 M01,失敗訊息含 `Shop.Domain.Payments.Payment` 與 `Shop.Application.Payments.PayOrderHandler`。 [test:t_arch_template_csharp_fixture_scenarios]
- [S5] [scope:3] 當夾具宣告 Orders、Catalog,Catalog 只用 `Shop.Application.Orders.Contracts` 底下的型別時,應全綠;Contracts 底下另放一個帶 `Shop.Domain.Orders.Order` 欄位的型別時,應只紅 M02。 [test:t_arch_template_csharp_fixture_scenarios]
- [S6] [scope:3] 當宣告的模組名在載入的型別裡一個都對不到(Catalgo)時,應只紅 M00,訊息點名 Catalgo。 [test:t_arch_template_csharp_fixture_scenarios]
- [S7] [scope:3] 當 `legacy=new-only` 而違反 M01 的那支檔列在舊檔清單上時應全綠,不列時應紅 M01。 [test:t_arch_template_csharp_fixture_scenarios]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `--context Orders`(一個) | rc 2,含「至少兩個」 | 範圍 1:一個模組沒有邊界可守 |
| S1 | `--context Orders --context orders` | rc 2,點名 orders 重複 | 範圍 1:不分大小寫重複當打錯 |
| S1 | `--context Shop.Orders` | rc 2,點名 Shop.Orders 不是單段識別字 | 範圍 1:模組是命名空間的一段 |
| S1 | `--context class --context Orders` | rc 2,點名 class 是保留字 | 範圍 1:沿用 root_reserved |
| S1 | `--context Contracts --context Orders`;`--context Api --context Orders` | rc 2,點名撞到層名或 Contracts | 範圍 1:成員樣式會跟層與窗口打架 |
| S1 | `android … --context Orders --context Payments` | rc 2,含「android 不收 --context」 | 範圍 1:只給 csharp |
| S2 | csharp 不給 `--context` | 節點只多一行「沒宣告業務模組」,其餘三段逐字不變 | 摘要;誠實層 |
| S2 | `--context Orders --context Payments` | 開關說明尾端「、業務模組=Orders,Payments」;Layers.cs 有 `Modules = { "Orders", "Payments" }` | 範圍 1 開關說明、範圍 2 的 Modules 陣列 |
| S3 | 八種組合各給兩個模組 | RULE 行各多 2、測試各多 3 | 範圍 2:新增 M01、M02 與 M00 慣例 |
| S4 | 夾具、Orders+Payments | 只紅 M01,點名 Payment、PayOrderHandler | 為什麼:夾具實例 |
| S5 | Orders+Catalog、Catalog 只用 Orders.Contracts | 全綠 | 摘要:只准碰 Contracts |
| S5 | 同上加 Contracts 帶 Order 欄位 | 只紅 M02 | 摘要:Contracts 不洩漏 |
| S6 | Orders+Catalgo | 只紅 M00,點名 Catalgo | 依據:空主詞空轉 |
| S7 | new-only、違反檔在清單上 / 不在 | 全綠 / 紅 M01 | 用詞〈舊檔清單〉:清單上的檔照舊鄰居審 |

## 合約候選

候選不等於已標;蓋章照 `guard scaffold → bind → audit` 走,不確定就不標。
- 沒給 `--context` 時,除了節點那一行,產出逐字不變(S2)——消費專案重跑產生器不該因為這個功能多出測試。
- 給了 `--context` 時一定同時產出 M00(S3)——少了它,模組名打錯時 M01、M02 靜默全綠。

## 回退

- **整包還原**:拿掉 `--context` 參數與判錯、棧別表的衍生開關欄、兩個佔位字、資料檔的八塊與檔頭說明、夾具的模組情境、文件那一題與 Systems 那行、這份計劃的條款與測試;計劃狀態改回並寫明原因。已用 `--context` 產過的消費專案要自己刪掉三支測試與 Layers.cs 的 `Modules`(產出是專案自己的檔,工具不會替它刪)。
- **殺傷力**:判錯每一類各拿掉一次,S1 對應那列要紅;M01 的對象拿掉「Contracts 以外」那個條件,S5 第一列要紅;M02 整支拿掉,S5 第二列要紅;M00 整支拿掉,S3 要紅;`{{NEW}}` 從 M01 拿掉,S7 第一列要紅。

## 要人裁

- 參數名 `--context`、模組放命名空間「根與層之後那一段」、Contracts 只放應用層、採寬版(可碰對方 Contracts 的同步介面)而不是只准事件,都是編排者依使用者「無人值守,你幫我做最佳判斷」與「先用你的建議」代裁,待使用者複核。

## 審計修正紀錄
