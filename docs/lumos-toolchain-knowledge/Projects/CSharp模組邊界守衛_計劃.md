---
type: project
status: done
created: 2026-12-13
updated: 2026-12-14
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/csharp-arch-template
  - Systems/android-arch-template
related:
  - "[[Projects/CSharp架構與流程補強_調研]]"
  - "[[Projects/CSharp架構守衛_計劃]]"
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Systems/csharp-arch-template]]"
---
# CSharp模組邊界守衛_計劃

> 白話:現在的 C# 架構範本只管「層」(領域、應用、基礎設施、API 誰能碰誰),不管「業務模組」——訂單模組的程式可以直接拿付款模組的領域物件來用,沒有任何一條規則會紅。這份計劃讓產生器多收一個參數,宣告專案裡有哪些業務模組;有宣告時,產出的架構測試多三支:模組之間只准碰對方的公開型別(應用層的 Contracts 與領域層的 Events)、公開型別自己不准帶出模組內部型別、宣告的模組名在程式裡真的找得到。沒宣告就不產這三支,節點上明寫「模組之間的相依沒檢查」。有宣告時,節點也逐一列出哪些位置的型別不受模組規則管。

調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制與不做清單〉第 3 個的前半(模組邊界)。後半「以違規為單位的基準線」另開一份計劃,設計前先實測 ArchUnitNET 能不能逐條列出違規的來源與目標型別。前半(模組邊界)2026-12-14 已合進主線(PR #321);後半基準線還沒開計劃,見下面的 REVISIT。

PRIOR-ART: Spring Modulith 把主套件底下的直接子套件當模組、別的模組只准碰它的 API 套件(`verify()`),模組發布的事件也是它的公開介面;kgrzybek/modular-monolith-with-ddd 用 NetArchTest 逐模組寫「不准相依其他模組的命名空間」、只放行收整合事件的處理器;ArchUnitNET 的 Slices 以葉命名空間切、切不出模組級(調研 E8 實跑),所以照 Spring Modulith 的規則形狀用 ArchUnitNET 的型別規則自己寫,不另裝套件。
RETIRE-IF: 2027-06-30 人裁時,Enzo 手上的 C# 專案沒有任何一個用 `--context` 產過架構測試,就撤掉參數、資料檔的八塊與它們的測試;或採用的專案回報 M01 誤報(合規的寫法被判紅)多過真報。

## 摘要

- **宣告**:`lumos arch-template csharp … --context Orders --context Payments`(可重複,至少兩個;產出裡一律照名字排序,跟給的順序無關)。沒給 `--context` 時,產出除了節點多一行「沒宣告業務模組」之外,跟加這個功能之前一樣。
- **模組成員**:型別的命名空間是下面兩種之一(或它底下),就屬模組 X:
  - `<根>.<層>.<X>`:層是 Domain、Application、Infrastructure、Api 之一。例:`Shop.Domain.Orders.Order`、`Shop.Application.Orders.Handlers.PlaceOrderHandler`。
  - `<根>.<層>.<技術段>.<X>`:技術段是範本規則把型別釘住的五個位置——`EventHandlers`(N02 規定事件處理放這裡)、`Services`(N04 規定領域服務放這裡)、`Persistence`(N01 規定倉儲實作放這裡)、`Contracts`(D01 規定 API 請求與回應放 `Api.Contracts`)、`Controllers`(N02 規定控制器放這裡)。例:`Shop.Application.EventHandlers.Orders.PaymentSucceededHandler`、`Shop.Api.Contracts.Orders.PlaceOrderRequest`。
  - 根可以帶點號:根是 `Shop.Core` 時,模組在 `Shop.Core.Domain.<X>`。
- **公開型別**:別的模組可以碰的,只有模組 X 的這兩處(或它底下):
  - `<根>.Application.<X>.Contracts`:給別的模組呼叫的介面與資料型別。名稱不要以 Request、Response、Dto 結尾——D01 規定那三種結尾只能放 `Api.Contracts`;改用 View、Snapshot、Query 這類名字。
  - `<根>.Domain.<X>.Events`:模組發布的領域事件。G07 規定領域事件放在 `Domain.<聚合>.Events`,事件經 outbox 交給別的模組的事件處理,所以事件本身就是模組的公開介面。
- **三支測試**:
  - `M00`(慣例,不對應 RULE 行):每個宣告的模組在未扣舊檔時至少有一個成員型別;名字打錯或放錯位置時紅,點名哪幾個。
  - `M01`:模組 X 的成員型別不相依別的模組 Y 在公開型別以外的成員型別。
  - `M02`:任何模組的公開型別不相依任何模組在公開型別以外的成員型別(含自己模組的)。
- **不受模組規則管的位置**(節點逐一列出,照舊只受層規則管):共用核心(`Domain.SeedWork`、`Domain.Shared` 等不屬任何模組的命名空間);技術段底下沒再分模組的型別(例:`Shop.Application.EventHandlers.PaymentSucceededHandler`、`Shop.Domain.Services.RefundPolicy`)。要讓它們受管,就把它們搬到 `<技術段>.<模組>` 底下。

## 為什麼

- 新公司必備技能有「微服務、DDD、Clean Architecture」;模組化單體的模組邊界是「之後拆成微服務拆不拆得開」的前提,邊界一破就只能整包拆。
- 現在的範本粒度固定是四層,層規則抓不到同一層裡跨模組的相依(調研第 41 行的盤點)。實例:夾具的 `Shop.Domain.Payments.Payment.StartFor` 收一個 `Order` 物件、`Shop.Application.Payments.PayOrderHandler` 注入 `IOrderRepository`,四層規則全綠。
- 模組名只有人知道(程式看不出哪個命名空間是業務模組、哪個是技術分類),所以要宣告;沒宣告就檢查會靜默全綠,違反〈沒檢查要講〉([[Projects/CSharp誠實層_沒檢查要講_計劃]])。
- 技術段要算進成員:範本自己的 N01、N02、N04 把事件處理、倉儲實作、領域服務釘在固定位置;只認「層之後那一段」的話,這些型別永遠不屬任何模組,跨模組牽連最常出現的地方(事件處理同時改兩個模組的聚合)整批看不到(設計審第一輪三席各自指出)。

## 用詞

- **層**:Domain、Application、Infrastructure、Api 四個組件,一層一個 `.csproj`(既有範本的 `modules=multi`,開關名 `modules` 已被「層=組件」佔用,所以新參數不叫 modules)。
- **業務模組**:`--context` 宣告的名字;DDD 的限界上下文在模組化單體裡通常一個對一個模組,所以參數叫 context。
- **技術段**:範本既有規則釘住位置的五個命名空間段:EventHandlers、Services、Persistence、Contracts、Controllers。
- **公開型別**:模組 X 在 `Application.<X>.Contracts` 與 `Domain.<X>.Events` 底下的型別。
- **主詞**:架構規則 `That()` 那一邊選出、被檢查的型別。
- **夾具**:`governance/fixtures/csharp-ddd-template.json`,一份 .NET 9 DDD 示範方案的原始碼快照;測試把它展開成臨時專案再跑產生器。
- **塊**:資料檔裡從一行 `=== <種類> <條件>`(塊頭)到下一個塊頭之間的一段;產生器照開關收或不收。
- **舊檔清單**:`.lumos/arch-legacy.json`,`legacy=new-only` 時清單上的檔照舊鄰居審(架構對齊審查席拿同資料夾既有檔當比較基準,不套目標架構規則);模組規則的主詞一樣扣清單上的型別(既有 `{{NEW}}` 片段)。
- **衍生開關**:不是使用者給的開關,是產生器從參數算出來、只給資料檔的條件用的值;這份新增一個 `bizmod`(`on`/`off`),`--context` 有給是 on。

## 範圍

1. **產生器收 `--context`**(`scripts/lumos`):
   - 指令列:arch-template 子指令加 `--context`(`action="append"`,預設空),比照 `--scope`,不經自動產生開關旗標的那段迴圈;分派端把它傳給 `cmd_arch_template` 新增的參數 `contexts`(預設空 tuple)。`contexts` 不放進 switches 字典。
   - 棧別表兩列都加兩欄(照既有「每列鍵一致、用不到的明填空值」):`derived`(衍生開關表;csharp 是 `{"bizmod": ("on", "off")}`,android 是空 dict)與 `context_reserved`(模組名不准用的名字;csharp 是四個層名、五個技術段、Events、SeedWork、Abstractions,android 是空)。
   - 判錯放在 `_arch_tpl_args_error` 的新參數 `contexts`,接在既有判錯(外來開關、缺開關、選項、根)之後,順序固定:
     1. 這個棧的 `derived` 是空的卻給了 → 「<棧> 不收 --context」(查表,不比棧名)。
     2. 逐個名字照給的順序判:不是單段 C# 識別字(`[A-Za-z_][A-Za-z0-9_]*`)→ 點名「不是單段識別字」;是 C# 保留字(`root_reserved`,大小寫敏感)→ 點名「是保留字」;不分大小寫等於 `context_reserved` 任一個 → 點名「撞到範本固定的命名空間」。第一個壞名字就停。
     3. 不分大小寫重複 → 點名重複的名字。
     4. 少於兩個 → 「至少兩個,一個模組沒有別的模組可以隔開」。
   - 名字一律照序數排序後才用(`sorted`),讓產出跟給的順序無關。
   - `_arch_tpl_render` 對每個棧都把 `row["derived"]` 併進交給 `_arch_tpl_blocks` 驗塊頭的開關表,把算出來的衍生值(csharp 有給 `--context` 是 `bizmod=on`、沒給是 `off`)併進交給 `_arch_tpl_compose` 的開關值;衍生開關不進 `row["switches"]`(那張表的每一格都要使用者明給,且 `t_arch_template_csharp_doc_matches_switches` 要求剛好四個開關)。
   - 開關說明文字(`{{SWITCHES}}`):有給時尾端加「、業務模組=Orders,Payments」(排序後),沒給時不變。
   - 新佔位字:`{{MODULE_LIST}}`(C# 字串清單,用那列的 `str_lit`,同 `{{SCOPE_LIST}}`)、`{{MODULE_TEXT}}`(人讀清單,反引號包,同 `{{SCOPE_TEXT}}`)。沒給時兩個都是空字串。
   - 新常數名照既有規矩以 `_ARCH_TPL_CSHARP` 開頭(測試掃 `dir(m)` 擋 `_ARCH_TPL_CS` 縮寫)。
2. **資料檔加八塊**(`scripts/templates/csharp-arch-target.md`;兩塊 rule、兩塊 node、一塊 code、三塊 test):
   - `rule bizmod=on`:M01、M02 各一行。
   - `node bizmod=on`:一段,寫宣告了哪些模組(`{{MODULE_TEXT}}`)、成員與公開型別的兩種位置、不受模組規則管的位置(逐一列出)、公開型別的命名(避開 Request、Response、Dto 結尾)、改模組時要重跑產生器(或同步手改 Layers.cs 的 `Modules` 與這一段的模組清單與開關說明)。命名空間一律寫成「放在 `Domain`、`Orders` 底下」這種白話,不把帶點號的命名空間寫成行內程式碼(既有 S51:節點存成筆記後 doctor 會報「查無此符號」)。
   - `node bizmod=off`:一行「沒宣告業務模組:模組之間的相依沒檢查;要檢查就用 --context 重跑產生器」。
   - `code bizmod=on`:Layers.cs 加 `Modules` 陣列與兩支回傳正規式字串的函式:`MemberPattern(名字清單)` 回「屬於這些模組」(兩種成員位置)、`PublicPattern(名字清單)` 回「在這些模組的公開型別裡」(兩處公開位置);樣式照既有規矩以 `(\.|$)` 收尾、根命名空間用 `{{ROOT_RE}}`。
   - `test bizmod=on convention` 的 M00、`test bizmod=on` 的 M01、M02。M01 照 N03 的既有寫法:對每個模組依序一條 `.Check(Arch)`(主詞是那個模組的成員、對象是其他模組在公開型別以外的成員),第一個紅的模組就停——跟 N03 一樣,修好一個模組再看下一個。主詞帶 `{{NEW}}` 並一律 `.WithoutRequiringPositiveResults()`(模組可以合理地還沒有某層的型別;空轉由 M00 擋)。
   - 資料檔檔頭說明補新佔位字、衍生開關、技術段清單,以及「有 `--context` 時規則數是 27、24、20、18」。
3. **測試**(`scripts/test_lumos.py`):
   - 新測試 `t_arch_template_csharp_context_rejects`(S1)、`t_arch_template_csharp_context_output`(S2、S3)、`t_arch_template_csharp_context_shapes`(S8)。
   - 測試輔助 `_arch_tpl_call`、`_arch_tpl_cs_call` 加 `contexts` 參數;夾具情境的模組清單放在每列開關改動那個 dict 的 `"contexts"` 鍵,由 `_arch_tpl_cs_fixture_install` 取出後轉交 `contexts`,情境表維持八欄、既有各列不動。
   - `t_arch_template_csharp_rule_shapes` 每組開關另跑一次「宣告兩個模組」,S37 寬鬆次數表補 M01、M02;M00 另記在測試檔的 `_ARCH_TPL_CS_MODULE_CONVENTION`,有 `--context` 的測試把它併進 `_ARCH_TPL_CS_CONVENTIONS` 的慣例集合(既有慣例表也被不給 `--context` 的組合測試整組比對,直接補進去會讓沒給模組時也要求 M00)。
   - 夾具情境(預設只驗步驟套得上與產生器產得出來;設 `LUMOS_ARCH_DOTNET` 時 dotnet 實跑,紅的規則與過數照預期值表):
     - 宣告 Orders、Payments、照夾具原樣 → 只紅 M01,訊息點名 `Shop.Domain.Payments.Payment` 與 `Shop.Application.Payments.PayOrderHandler`。
     - 宣告 Catalog、Orders,另寫 `Shop.Application.Orders.Contracts.IOrderLookup` 與只用它的 `Shop.Application.Catalog.ListCatalog` → 全綠(Payments 沒宣告,不受管)。
     - 上一列再寫一支 `Shop.Application.Orders.Contracts.OrderSnapshot` 帶 `Shop.Domain.Orders.Order` 欄位 → 只紅 M02。
     - 上上列再寫 `Shop.Application.EventHandlers.Catalog.CatalogOrderWatcher`:只帶 `Shop.Domain.Orders.Events.OrderPlaced` 欄位 → 全綠;改成帶 `Shop.Domain.Orders.Order` 欄位 → 只紅 M01(技術段底下的成員受管)。
     - 第二列的 Catalog 改用 `Shop.Application.Orders.ContractsLegacy.LegacyLookup` → 只紅 M01(只是開頭相同的兄弟命名空間不算公開型別)。
     - 宣告 Catalgo、Orders(打錯)→ 只紅 M00,訊息點名 Catalgo;宣告 Order、Payments(少一個 s)→ 只紅 M00,點名 Order。
     - `legacy=new-only`:第二列的 Catalog 多一支直接用 `Shop.Domain.Orders.Order` 的檔,列在舊檔清單上 → 全綠;不列 → 只紅 M01。
4. **文件與節點** [noclause:文件與狀態更正由 lint、spec-trace 與既有文件測試驗;新節字樣由 S8 一併驗]:
   - `skills/lumos-project-notes/commands/target-arch-csharp-template.md`:〈先問人三題〉之後另起一節〈有業務模組時〉(不改原節名與「三題」字樣,`t_arch_template_csharp_doc_adoption_steps` 靠節名找段落);〈採用步驟〉第 1 步加一句「有業務模組先看〈有業務模組時〉」;新節寫要問什麼、成員與公開型別的位置、公開型別的命名、指令範例、有 `--context` 時規則數 27、24、20、18。`--context` 不列進〈開關〉表(那張表是使用者明給的四個開關,`t_arch_template_csharp_doc_matches_switches` 要求剛好四列);新節明寫「`--context` 不是開關,是另外的參數;產出的開關說明會把它一起寫上」。`t_arch_template_csharp_doc_matches_switches` 另加一條斷言:新節有 `--context` 字樣。
   - [[Systems/csharp-arch-template]]:補模板那一半的 WHY(為什麼技術段算成員、事件算公開型別、M00 為什麼是慣例);responsibility 的規則數改寫成「25 條(有業務模組時 27 條)」。
   - [[Systems/android-arch-template]](產生器本體與棧別表的家):補產生器那一半的 WHY(為什麼開衍生開關、`contexts` 為什麼獨立於開關表、棧別表多兩欄)。
   - [[Projects/CSharp架構守衛_計劃]] 的 status 從 todo 更正(它的範圍已隨主線落地,改前先跑 spec-trace 確認)。

## 不做

- **基準線**(以違規為單位凍結既有違規):另開一份計劃。這份的漸進採用照既有舊檔清單(`legacy=new-only`)。
- **模組之間只准走事件**(kgrzybek 的嚴格版:連對方的同步介面都不准碰):Spring Modulith 與多數模組化單體允許同步呼叫對方公開的 API;只准事件會把每個同步查詢都改成最終一致,不是範本該替專案決定的事。
- **模組之間沒有循環**:Spring Modulith 會擋;這份的 M01 已擋掉經由內部型別的循環,只剩經由公開型別的循環(X 用 Y 的 Contracts、Y 用 X 的 Contracts)。
- **強制技術段底下一定要再分模組**:會讓已經把事件處理平放在 `EventHandlers` 的專案(夾具就是)一宣告模組就整批紅;改成節點逐一列出不受管的位置,由人決定搬不搬。
- **一個模組一組專案**(`Orders.Domain.csproj`、`Orders.Contracts.csproj`):既有範本固定四層四支專案檔,不支援;專案參考層級的模組守衛跟著不做。
- **InternalsVisibleTo 後門**:這個範本裡模組共用同一層的組件,模組邊界本來就不靠 `internal`,沒有後門可堵。
- **產生器去檢查模組名在原始碼資料夾裡存在**:資料夾跟命名空間可以不同,改由 M00 在編譯後的型別上判。

REVISIT:2027-03-31 看採用的專案有沒有經由 Contracts 的模組循環;有就補一支 M03(模組之間的相依不成環),沒人採用就照 RETIRE-IF 撤
REVISIT:2027-03-31 問 Enzo 新公司的模組是不是放在「根與層之後那一段」或「技術段之後那一段」;不是就照實際位置改成員樣式(或改成可宣告的段位)
REVISIT:2027-03-31 基準線計劃還沒開就攤給 Enzo 排:調研機制 ③ 的後半(以違規為單位凍結既有違規),設計前先實測 ArchUnitNET 能不能逐條列出違規的來源與目標型別
REVISIT:2027-03-31 看採用的專案技術段底下有多少型別沒再分模組;多數專案都沒分,就考慮加一支慣例測試把它們列出來(只列不紅,或在人裁後改成紅)

## 實務隱患

- **把型別搬出模組命名空間就躲過規則**:規則只管宣告模組的成員。審查時看到「新型別放在共用核心、根命名空間或沒分模組的技術段」要問為什麼。已排除機械擋:哪些型別該屬哪個模組程式看不出,寫成規則會一直誤報。
- **看不到的相依**:反射、DI 字串註冊、動態 SQL、跨模組共用資料表(調研〈一、架構邊界〉同句);另外編譯期會內嵌的值也看不到——別的模組的 `const` 常數、列舉值轉成整數(設計審第一輪兩席用 ArchUnitNET 0.13.5 實跑:只回報相依 `System.Object`、`System.Int32`)。已排除:這是編譯後型別相依的本質,沒有靜態工具看得到;寫進節點的〈不受管〉段。
- **領域層沒有合法的跨模組引用**:A01 不准領域層碰應用層,所以領域層只能碰別的模組的 Events(公開型別)。像 `Payment.StartFor(Order)` 這種寫法的改法是傳編號與需要的值,或把共用的值物件、強型別編號放進共用核心。寫進節點與採用文件。
- **公開型別帶共用核心型別**:`Money` 這類放在 `Domain.Shared` 的值物件可以出現在公開型別(不屬任何模組)。這是刻意的:否則每個模組都要複製一份 Money。
- **宣告成範本固定的名字**:四個層名、五個技術段、Events、SeedWork、Abstractions 一律擋(`context_reserved`),因為宣告了就會跟成員樣式或 Anchors 認型別的位置打架。其他技術分類名(例 `Shared`)不擋:它們在別的專案可能真的是業務模組;宣告錯了 M01 會點名,改宣告即可。
- **效能**:M01 對 n 個模組評 n 次規則;第一輪邊界席實跑 18,001 個型別、30 個模組,30 次評估共 1.5 秒(每次約 50 毫秒),載入 3.3 秒。已排除平方級:對象用一條「其他模組」的樣式,不是逐對評。
- **併發、資安**:不碰。產出是消費專案自己跑的測試碼,產生器只讀不寫;`--context` 的名字限單段 ASCII 識別字,判錯在組產出之前,進 C# 字串與正規式沒有元字元。
已排除:金流:文中的 Payment 是夾具示範專案的模組名,這份不碰任何付款流程
已排除:對外送出:產生器只印到終端,不送任何東西出去;「公開型別」指模組之間的型別可見範圍
已排除:不可逆:產生器只讀不寫,產出由人存檔,刪掉就還原
已排除:守衛面:不改任何推送閘或審查閘,只多產出消費專案自己跑的架構測試

## 照實講的限制

- 模組規則只管宣告過的模組、放在兩種成員位置的型別;技術段底下沒再分模組的型別不受管(節點逐一列出)。
- 模組名改了、新增了模組,要重跑產生器;手改的話要同步三處:Layers.cs 的 `Modules`、節點裡列模組的那一段、節點的開關說明。M00 只抓「宣告了卻找不到」。
- M01 第一個紅的模組就停,跟既有 N03 同樣;修好一個再看下一個。
- 架構測試由消費專案自己 `dotnet test`,工具鏈不跑、不讀結果(既有範本同此)。S4 到 S7 的紅綠只有設 `LUMOS_ARCH_DOTNET` 時實跑,預設的測試只驗產出文字(S8 補了文字層的守衛)。

REVISIT:2027-03-31 看採用的專案有沒有「加了新模組卻沒重跑產生器」;有就補反向檢查:領域層與應用層成員位置的命名空間都要在宣告清單或另列的非模組清單上

## 舊否決比對

2026-12-13 跑 `lumos rejections` 按概念比對:
- [[Systems/csharp-arch-template]]「把九個型別名做成產生器參數」被否決、改成型別名集中在 Anchors 讓專案自己改。這份把模組名做成參數,形狀不同:型別名是「規則永遠要查、只是名字可能不同」,模組名決定「要不要產出模組規則」;做成 Layers.cs 裡預設空的陣列,沒填時三支測試只能靜默全綠或全紅,兩樣都錯。
- [[Systems/csharp-arch-template]]「把 modules 開關從 C# 那一列整個拿掉」被否決——一致,`modules` 照留,新參數另取名。
- [[Systems/android-arch-template]]「每個棧各寫一套產生器函式」被否決——一致,棧別表兩列各加兩欄,產生器本體照查表、不比棧名。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 模組=根底下固定一段、只准碰對方的 API 層;事件是模組的公開介面 | Spring Modulith 模組定義與 verify() | https://docs.spring.io/spring-modulith/reference/verification.html |
| 逐模組寫「不相依其他模組的命名空間」的架構測試 | kgrzybek/modular-monolith-with-ddd 的 ModuleTests | https://github.com/kgrzybek/modular-monolith-with-ddd/blob/master/src/Tests/ArchTests/Modules/ModuleTests.cs |
| 不用 Slices、改寫型別規則 | ArchUnitNET Slices 以葉命名空間切,切不出模組級 | 調研 E8 實跑;https://archunitnet.readthedocs.io/en/stable/guide/ |
| 命名空間比對用樣式並以 `(\.\|$)` 收尾 | `ResideInNamespace` 是全名相等,子命名空間會漏 | [[Projects/CSharp架構守衛_計劃]] 實測 H1、H2;調研 E8 |
| 技術段算成員、事件算公開型別 | 範本 N01、N02、N04、G07 釘住的位置;設計審第一輪三席各自指出 | `governance/review-reports/csharp模組邊界守衛/r1-intake.md` |
| 公開型別不准洩漏內部型別 | 調研第 65 行(推論,不是文獻) | [[Projects/CSharp架構與流程補強_調研]] |
| 宣告的模組要找得到型別 | 空主詞會讓規則空轉照綠;既有 A00 同理 | [[Projects/CSharp架構守衛_計劃]] S22 |
| 沒宣告要講 | 沒檢查要講的誠實層 | [[Projects/CSharp誠實層_沒檢查要講_計劃]] |

## 驗收條款

- [S1] [scope:1] 當 `arch-template csharp` 給的 `--context` 有問題時,產生器 應 rc 2、不印產出,照範圍 1 的固定順序只報第一個問題:單給 `Shop.Orders`、`class`、`Contracts`、`Api`、`EventHandlers` 任一個時報那個名字的問題(不報個數);`Orders` 加 `orders` 時報重複;只給 `Orders` 時報「至少兩個」;`arch-template android … --context Orders --context Payments` 時報「android 不收 --context」。 [test:t_arch_template_csharp_context_rejects]
- [S2] [scope:1] 當 csharp 沒給 `--context` 時,產生器 應 印出跟「把資料檔裡條件含 bizmod 的塊全拿掉之後」完全相同的四段(八種組合各比一次),唯一差別是節點多 `node bizmod=off` 那一行;給了 `--context Payments --context Orders` 時,產生器 應 在節點的開關說明尾端寫「、業務模組=Orders,Payments」、在 Layers.cs 寫 `Modules = { "Orders", "Payments" }`(排序後)。 [test:t_arch_template_csharp_context_output]
- [S3] [scope:2] 當給了 `--context` 時,產生器 應 讓八種開關組合的 RULE 行數都比沒給時多 2(M01、M02)、測試數多 3(M00、M01、M02),RULE 行綁的測試名都在測試檔裡找得到;沒給時規則數 應 照舊是 25、22、18、16。 [test:t_arch_template_csharp_context_output]
- [S4] [scope:3] 當夾具宣告 Orders、Payments 而程式照原樣時,dotnet 實跑 應 只紅 M01,失敗訊息含 `Shop.Domain.Payments.Payment` 與 `Shop.Application.Payments.PayOrderHandler`。 [test:t_arch_template_csharp_fixture_scenarios]
- [S5] [scope:3] 當夾具宣告 Catalog、Orders,Catalog 只用 Orders 公開型別時,dotnet 實跑 應 全綠;公開型別另帶 `Shop.Domain.Orders.Order` 欄位時 應 只紅 M02;Catalog 改用只是開頭相同的 `ContractsLegacy` 兄弟命名空間時 應 只紅 M01;技術段底下的 Catalog 成員帶 Orders 的事件時 應 全綠、帶 `Order` 時 應 只紅 M01。 [test:t_arch_template_csharp_fixture_scenarios]
- [S6] [scope:3] 當宣告的模組名在載入的型別裡一個都對不到(Catalgo,或少一個 s 的 Order)時,dotnet 實跑 應 只紅 M00,訊息點名那個名字。 [test:t_arch_template_csharp_fixture_scenarios]
- [S7] [scope:3] 當 `legacy=new-only` 而違反 M01 的那支檔列在舊檔清單上時,dotnet 實跑 應 全綠,不列時 應 只紅 M01。 [test:t_arch_template_csharp_fixture_scenarios]
- [S8] [scope:2] 當給了 `--context` 時,產出 應 符合文字層的形狀(不需要 dotnet):Layers.cs 兩支樣式函式組出的樣式以 `(\.|$)` 收尾、公開位置的樣式含 `\.Contracts(\.|$)` 與 `\.Events(\.|$)`、成員樣式含五個技術段;new-only 時 M01、M02 的主詞都帶「不在舊檔清單上」的條件;節點存成筆記跑 doctor 沒有「查無此符號」;採用文件的〈有業務模組時〉含 `--context`。 [test:t_arch_template_csharp_context_shapes]

## 預期值表

過數來源:夾具基線過數(`_ARCH_TPL_CS_BASELINE`,all/full/outbox 是 26、new-only/full/outbox 是 27)加 3(M00、M01、M02),再減紅掉的支數。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `--context Shop.Orders`(單給) | rc 2,點名 Shop.Orders 不是單段識別字,不提個數 | 範圍 1 判錯順序第 2 步先於第 4 步 |
| S1 | `--context class`(單給) | rc 2,點名 class 是保留字 | 範圍 1:沿用 root_reserved |
| S1 | `--context Contracts`、`--context Api`、`--context EventHandlers`(各單給) | rc 2,點名撞到範本固定的命名空間 | 範圍 1:context_reserved |
| S1 | `--context Orders --context orders` | rc 2,點名 orders 重複 | 範圍 1:不分大小寫重複當打錯 |
| S1 | `--context Orders`(一個) | rc 2,含「至少兩個」 | 範圍 1:一個模組沒有邊界可守 |
| S1 | `android … --context Orders --context Payments` | rc 2,含「android 不收 --context」 | 範圍 1:查表判斷 |
| S2 | csharp 不給 `--context`(八種組合) | 等於拿掉 bizmod 塊後的產出,只多 `node bizmod=off` 那一行 | 摘要;誠實層 |
| S2 | `--context Payments --context Orders` | 開關說明尾端「、業務模組=Orders,Payments」;Layers.cs 有 `Modules = { "Orders", "Payments" }` | 範圍 1 排序與開關說明 |
| S3 | 八種組合各給兩個模組 | RULE 行各多 2、測試各多 3;規則數 27、24、20、18 | 範圍 2:新增 M01、M02 與 M00 慣例 |
| S4 | all/full/outbox、Orders+Payments | 只紅 M01,點名 Payment、PayOrderHandler;過 28 | 為什麼:夾具實例 |
| S5 | Catalog+Orders、Catalog 只用 Orders.Contracts | 全綠;過 29 | 摘要:只准碰公開型別 |
| S5 | 同上加公開型別帶 Order 欄位 | 只紅 M02;過 28 | 摘要:公開型別不洩漏 |
| S5 | Catalog 改用 Orders.ContractsLegacy | 只紅 M01;過 28 | 範圍 2:樣式以 `(\.\|$)` 收尾 |
| S5 | EventHandlers.Catalog 帶 OrderPlaced / 帶 Order | 全綠過 29 / 只紅 M01 過 28 | 摘要:技術段成員、事件是公開型別 |
| S6 | Catalgo+Orders;Order+Payments | 只紅 M00,點名 Catalgo / Order;過 28 | 依據:空主詞空轉 |
| S7 | new-only、違反檔在清單上 / 不在 | 全綠過 30 / 只紅 M01 過 29 | 用詞〈舊檔清單〉:清單上的檔照舊鄰居審 |
| S8 | 給 `--context` 的產出文字 | 樣式收尾、公開與技術段字樣、new-only 主詞條件、doctor 不報、文件有字樣 | 範圍 2、範圍 4 |

## 合約候選

候選不等於已標;蓋章照 `guard scaffold → bind → audit` 走,不確定就不標。
- 沒給 `--context` 時,產出等於拿掉 bizmod 塊後的產出、只多一行(S2)——消費專案重跑產生器不該因為這個功能多出測試。
- 給了 `--context` 時一定同時產出 M00(S3)——少了它,模組名打錯時 M01、M02 靜默全綠。

## 回退

- **整包還原**:
  - 產生器:拿掉 `--context` 參數與分派、`contexts` 參數與判錯、棧別表兩列的 `derived` 與 `context_reserved` 欄、render 的衍生開關併入、兩個佔位字。
  - 資料檔:拿掉八塊,檔頭說明裡的佔位字、衍生開關、技術段清單與「27、24、20、18」那句。
  - 測試:拿掉三支新測試、兩支輔助函式的 `contexts` 參數、夾具的模組情境、S37 表與慣例表補的項、文件測試加的那條斷言。
  - 文件與節點:採用文件〈有業務模組時〉與採用步驟那一句、兩篇 Systems 補的 WHY 與規則數、這份計劃的條款;計劃狀態改回並寫明原因。
  - 已用 `--context` 產過的消費專案:要自己刪掉三支測試、Layers.cs 的 `Modules` 與兩支樣式函式、節點的兩行 RULE(M01、M02,刪了測試後綁定會懸空)、列模組的那一段與開關說明尾端(產出是專案自己的檔,工具不會替它刪)。
- **殺傷力**(S1 到 S3、S8 在預設測試就會紅;S4 到 S7 要設 `LUMOS_ARCH_DOTNET=1 LUMOS_TEST_TIMEOUT=0` 才會紅,約六分鐘以上,實作時在本機跑):判錯每一類各拿掉一次,S1 對應那列要紅;判錯順序把個數提到最前,S1 第一列要紅;排序拿掉,S2 第二列要紅;M00 整支拿掉,S3 要紅;公開樣式的 `(\.|$)` 拿掉,S8 與 S5 第三列要紅;成員樣式拿掉技術段,S8 與 S5 第四列要紅;M01 的對象拿掉「公開型別以外」那個條件,S5 第一列要紅;M02 整支拿掉,S5 第二列要紅;`{{NEW}}` 從 M01 拿掉,S8 與 S7 第一列要紅。

## 要人裁

- 參數名 `--context`、成員的兩種位置與五個技術段、公開型別是 Contracts 加 Events、採寬版(可碰對方 Contracts 的同步介面)而不是只准事件、不強制技術段再分模組,都是編排者依使用者「無人值守,你幫我做最佳判斷」與「先用你的建議」代裁,待使用者複核。

## 審計修正紀錄

- r1(2026-12-14,4 席:正確性、邊界、整合、架構對齊):major 去重後 8 組 / blocking 依席報告總結句共 12 條(正確性 5、邊界 1、整合 5、架構對齊 1)/ 全部折入:成員加技術段、公開型別加 Events、M01 改照 N03 依序檢查、判錯順序固定、預期值表補過數、S2 改成可驗的比對基準、補文字層守衛 S8、測試接線與文件落點補齊。席報告在 `governance/review-reports/csharp模組邊界守衛/`,逐條處置在 `r1-intake.md`。
  - 例:輸入「宣告 Catalog、Orders,`Shop.Application.EventHandlers.Catalog.CatalogOrderWatcher` 帶 `Order` 欄位」→ 預期只紅 M01(修前這個位置不屬任何模組,全綠)。
