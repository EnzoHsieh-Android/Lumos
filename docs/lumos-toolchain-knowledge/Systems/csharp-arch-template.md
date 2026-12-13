---
type: system
status: doing
created: 2026-12-08
updated: 2026-12-14
responsibility: C# 目標架構的開關資料檔(25 條規則,有業務模組時 27 條,與 ArchUnitNET 架構測試專案的唯一來源)為什麼長這樣:型別怎麼認、舊檔清單怎麼從路徑轉成型別名、業務模組的成員與公開型別怎麼認;不管產生器本體與各棧共用的查表(那在 android-arch-template),也不管舊檔清單與畢業的判定(那是架構對齊鏡頭的事)
aliases: []
about_code:
  - scripts/templates/csharp-arch-target.md
tags:
  - type/system
  - status/doing
  - scope/stack-knowledge
summary: |-
  WHY:層用組件名載入、規則要認的型別(最多九個,照開關只列用得到的)集中在 Anchors 用全名找,不用 typeof [出處:[[Projects/CSharp架構守衛_計劃]]] [因:產生器不知道專案裡有哪些型別,typeof 寫死的名字對不上整份就編不過;用全名找,找不到時只有用到它的規則紅並點名型別全名] [不選:把九個型別名做成產生器參數] [代價:專案的命名跟 C# DDD 範本不同時要手改 Anchors] [test:t_arch_template_csharp_basic]
  WHY:第一版只出 modules=multi,開關留著、只收這一個選項 [出處:[[Projects/CSharp架構守衛_計劃]] 編排者 2026-12-07 裁定] [因:四層同一個組件時的專案參考與組件名是猜的,只有手改六行後跑過] [不選:把 modules 開關從 C# 那一列整個拿掉] [代價:四層放在同一個組件的專案這一版用不了] [test:t_arch_template_csharp_rejects_android_switches]
  WHY:events=none 的意思定成「專案沒有領域事件機制」,產出不提領域事件、事件處理介面與訊息發送三個型別;ddd=lite 同理不提聚合根、實體、值物件標記 [出處:[[Projects/CSharp架構守衛_計劃]] 設計審第一輪] [因:開關宣稱不用的東西,規則卻還要求它的型別存在,沒有那些型別的專案選了也紅] [不選:none 只拿掉 outbox 兩條、其餘照舊要求事件型別] [代價:有事件但不走 outbox 的專案沒有對應選項,要選 outbox 後自己拿掉兩條] [test:t_arch_template_csharp_rule_shapes]
  PITFALL:new-only 剛採用那天每支檔都在舊檔清單上,規則主詞被扣光,整份架構測試全紅 [出處:2026-12-05 原型在 C# DDD 範本複本實跑] [根因:ArchUnitNET 0.13.5 預設把主詞為空當失敗] [修法:主詞是整層的規則式在 new-only 加 .WithoutRequiringPositiveResults();A00 確認每一層在未扣舊檔時不是空的,兩種舊檔模式都有] [test:t_arch_template_csharp_legacy_shape]
  PITFALL:legacy=all 的乾淨專案缺一類型別(例:沒有 Domain.Services 命名空間)時,對應的規則紅 [出處:2026-12-08 設計審第一輪,正確性席] [根因:ArchUnitNET 0.11.0 起預設把規則沒有任何對象當失敗,跟舊檔模式無關] [修法:主詞是某一類型別的規則式兩種模式都帶 .WithoutRequiringPositiveResults(),主詞是整層的才要求有對象] [test:t_arch_template_csharp_rule_shapes]
  PITFALL:名字帶泛型參數的型別(例 PagedResponse 加一個型別參數)躲過所有「名稱以某字結尾」的規則 [出處:2026-12-08 設計審第一輪,正確性席] [根因:泛型型別在組件裡的名字帶反引號加個數的尾巴,以名稱結尾的比對比不到] [修法:名字比對一律經 Layers.cs 的 NameEndsWith,樣式讓過那段尾巴;舊檔清單抽型別名時也帶個數] [test:t_arch_template_csharp_rule_shapes]
  PITFALL:範圍裡任何一支檔有兩個命名空間宣告,整份架構測試十九條一起紅,訊息還叫人把不在清單上的檔移出清單 [出處:2026-12-08 設計審第一輪,正確性、邊界、資源三席] [根因:舊檔清單讀取在靜態初始化時對這種檔整體丟例外] [修法:照大括號走、巢狀累加前綴、並列各算;判不出來的逐檔收集,由 L00 一次報] [test:t_arch_template_csharp_legacy_shape]
  PITFALL:型別放在子資料夾(例 Api.Contracts.Orders)時,合規的型別被「要放在某個命名空間」的規則打紅,子命名空間裡的違規則整批沒被查到 [出處:2026-12-08 設計審第二輪,正確性席] [根因:ArchUnitNET 的 ResideInNamespace 是全名相等,不含子命名空間] [修法:寫死名字的一律用 ResideInNamespaceOrBelow,用樣式的以「點號或結尾」收尾;資料檔檔頭寫了這條規矩] [test:t_arch_template_csharp_rule_shapes]
  PITFALL:清單外新檔裡的巢狀型別跟清單上的頂層舊型別同名時,舊型別失去豁免、舊帳一起紅 [出處:2026-12-08 設計審第二輪,邊界、正確性兩席] [根因:型別名抽取把巢狀型別記成頂層名,新檔名單多出一個跟舊型別一樣的全名] [修法:型別宣告後的第一個大括號算它的本體,裡面的型別記成「外層+內層」;大括號對不起來的檔退回全部當頂層,是已知殘留] [test:t_arch_template_csharp_legacy_shape]
  PITFALL:只給一層的範圍,產生器照收,存檔後專案檔規則丟例外、另外三層被當成新檔檢查 [出處:2026-12-08 設計審第一輪,正確性、整合、邊界三席] [根因:產出的測試固定載入四個組件、固定找三支專案檔,產生器沒確認範圍裡找得到] [修法:產生器先確認四支層專案檔都落在範圍底下,少了就擋並點名] [test:t_arch_template_csharp_scope_layers]
  PITFALL:測試專案沒加進方案檔時,方案層級的 dotnet test 回 0、一支架構測試都沒跑,也不報錯 [出處:2026-12-08 設計審第一輪,整合席;同日在範本複本重現] [根因:方案層級只跑方案檔裡列的專案] [repro:在 C# DDD 範本複本存進產出的測試專案、不跑 dotnet sln add,加一支違規檔後在方案層級跑 dotnet test] [修法:預覽的存放說明與產出專案檔的註解都寫明要加進方案檔並確認測試數不是零]
  PITFALL:方案統一掛 xunit v3 時照產出存檔會編不過(兩套 Assert 撞名,CS0433) [出處:2026-12-08 設計審第二輪,整合席;同日在夾具重現] [根因:產出只有 xunit v2 的寫法,v2 版的 ArchUnitNET 擴充會把 xunit v2 的斷言帶進來] [修法:產出專案檔的註解、預覽與節點寫明 v3 要四處一起換(兩個套件、OutputType、一行 using)] [test:t_arch_template_csharp_basic]
  PITFALL:專案檔根元素帶 xmlns、或一條 Include 用分號列多個參考時,專案檔規則一條都讀不到、靜默全過 [出處:2026-12-08 設計審第二輪,邊界席] [根因:照元素名字連 XML 命名空間一起找,而且把整條 Include 當成一個名字] [修法:只比元素的本地名字、Include 用分號拆開逐個算;Directory.Build.props 與匯入檔加進來的參考仍然看不到] [test:t_arch_template_csharp_rule_shapes]
  PITFALL:值物件的公開成員用 ImmutableArray、FrozenSet 這類不可變集合的乾淨專案,G03 把它們當成可變集合報出來 [出處:2026-12-08 設計審第三輪,正確性席;同日在夾具重現] [根因:判法是「實作了 ICollection 而且型別名不以 ReadOnly 開頭」,不可變集合也實作那個介面、名字又不是那個開頭] [修法:不看名字——陣列與可變的集合介面(IList、ICollection 這類)照算;其餘看公開面有沒有就地修改的成員(回 void 或 bool 的 Add、Remove、Clear,或索引子 setter)。不可變與唯讀的集合把修改成員做成明確介面實作,公開面沒有] [test:t_arch_template_csharp_rule_shapes]
  PITFALL:根命名空間有一段、或專案裡有個命名空間跟測試碼用到的名字同名(Types、Shop.Types、Shop.Assert、Shop.System)時,產出的測試專案編不過 [出處:2026-12-08 設計審第三輪,邊界席;同日在夾具重現 CS0118、CS0234] [根因:寫在檔頭的 using 排在外層命名空間之後才被找到,不帶 global:: 的全名會先對到專案自己的命名空間] [修法:每支檔的 using 寫在 namespace 那一行之後、命名空間一律帶 global::,內文的全名也帶;不靠擋根名字] [test:t_arch_template_csharp_rule_shapes]
  PITFALL:範圍底下有 node_modules 這類大目錄或指回上層的連結時,架構測試光掃目錄就要好幾秒,連結繞圈時可能跑不完 [出處:2026-12-08 設計審第一輪,資源席] [根因:.NET 的整棵樹走訪會跟進目錄連結,而且原本三處各走一次] [修法:範圍只走一次,跳過專案根的 bin 與 obj、node_modules、點開頭的目錄與連結目錄;巢狀的 bin、obj 照走(SDK 照編,設計審第三輪資源席實測)] [test:t_arch_template_csharp_legacy_shape]
  PITFALL:partial 型別的新半邊從範圍外用 Compile Include 編進來時,新半邊的違規被當成舊檔放過 [出處:2026-12-05 原型實跑後讀產出] [根因:「同名型別在清單外也宣告過就不算舊」那一步只掃 ScopeDirs 底下的檔] [repro:在 C# DDD 範本複本把 partial 的新半邊放在範圍外、專案檔用 Compile Include 編入、只把舊半邊列進清單後跑 dotnet test]
  PITFALL:Program.cs 用頂層敘述、在裡面直接建基礎設施型別(例:new 一個 DbContext),A03 不紅 [出處:2026-12-08 設計審第三輪,正確性席;同日用探針查] [根因:ArchUnitNET 0.13.5 載入後 Program 這個型別在,但頂層敘述編成的那支進入點方法的本體相依沒算進來(同步、非同步都一樣;控制器的方法本體看得到);函式庫內部哪一步略過沒查] [repro:在夾具展開的專案把 src/Shop.Api/Program.cs 的頂層敘述加一行 new Shop.Infrastructure.Persistence.ShopDbContext(null!) 後跑架構測試,26 過]
  PITFALL:產出的 ArchUnitNET 測試專案在工具鏈 repo 裡編譯不到,C# 寫錯或 ArchUnitNET API 用錯,這裡的測試全綠也看不出來 [出處:2026-12-08 實作] [根因:預設的測試只比對產出文字;用 dotnet 實跑的那一半要設環境變數才跑,CI 不跑] [repro:LUMOS_ARCH_DOTNET=1 LUMOS_TEST_TIMEOUT=0 python3.14 scripts/test_lumos.py -k arch_template_csharp_fixture]
  SEE:[[Systems/android-arch-template]] [[Systems/arch-alignment-lens]]
  PITFALL:實體與聚合根的基底是泛型的專案,G03 與 G05 靜默漏報、G04 連合規的倉儲也報,測試數不是零也沒有警告 [出處:2026-12-08 照採用文件實走的對照實驗] [根因:反射的 IsAssignableFrom 對開放泛型一律回否,聚合根名單變空、G03 的對象被篩光] [修法:認實體與聚合根一律走 Anchors.IsA,錨點是開放泛型時沿基底鏈與介面比泛型定義] [test:t_arch_template_csharp_fixture_scenarios]
  WHY:框架前綴收 MongoDB.Bson(與 Driver 同列) [出處:2026-12-10 C# 實驗小修第一批 C] [因:Mongo 專案最常見的領域層污染是實體掛 BsonId、BsonElement,這些型別在 MongoDB.Bson 底下,只收 Driver 時 A05、A06 抓不到] [不選:只寫進文件請專案自己加] [test:t_csharp_lab_fixes_batch1]
  WHY:業務模組的成員除了「某一層底下以模組名開頭」,也算「某一層的技術段(EventHandlers、Services、Persistence、Contracts、Controllers)底下以模組名開頭」;公開型別是應用層的 <模組>.Contracts 加領域層的 <模組>.Events [出處:[[Projects/CSharp模組邊界守衛_計劃]] 編排者代裁] [因:既有範本把事件處理、領域服務、倉儲實作、API 合約放在技術段底下,只認第一種的話模組在這些地方的相依整批沒查;事件是模組之間本來就該用的溝通方式] [不選:只准事件、不准碰對方的同步介面;強制技術段底下再分模組] [代價:直接放在技術段底下、沒再分模組的型別不受管] [test:t_arch_template_csharp_context_shapes]
  WHY:給了業務模組就一定同時產出防空轉的 M00,不綁 RULE 行(同 A00) [出處:[[Projects/CSharp模組邊界守衛_計劃]] 設計審第一輪] [因:M01、M02 的主詞可以合理地空,模組名打錯時兩條都靜默全綠] [不選:在 M01 裡要求有命中(模組可以合理地還沒有某一層的型別)] [test:t_arch_template_csharp_context_output]
---
# csharp-arch-template

> 白話:C# 後端專案採用「分層加 DDD」目標架構時,用產生器 `lumos arch-template csharp` 照四個開關組出規則節點、`arch_targets` 宣告、舊檔清單與一整個 ArchUnitNET 測試專案。規則與測試的原文都放在 `scripts/templates/csharp-arch-target.md` 這支開關資料檔裡;這篇講這支檔為什麼長這樣。產生器本體、各棧共用的查表與硬套防呆在 [[Systems/android-arch-template]],宣告、舊檔清單與畢業怎麼判在 [[Systems/arch-alignment-lens]]。設計全文在 [[Projects/CSharp架構守衛_計劃]]。

## 開關與規則數

- 四個開關:`modules`(第一版只收 multi)、`legacy`(all、new-only)、`ddd`(full、lite)、`events`(outbox、none),合起來八種組合。
- 規則 25 條分六組(A 相依方向 6、T 交易與訊息 3、G 聚合 7、D 資料傳輸物件 2、N 命名與命名空間 4、P 專案檔 3)。12 條共通;`modules=multi` 多 N03 與 P01–P03;`ddd=full` 多 G01–G06;`events=outbox` 多 T02、T03;兩個都成立再多 G07。四種規則數:full/outbox 25、full/none 22、lite/outbox 18、lite/none 16。
- `ddd=lite` 是「不做聚合、實體、值物件這套」,`events=none` 是「沒有領域事件機制」:產出不提用不到的型別(N04 在 lite 改用「不是 record」排除純資料;N02 在 none 只留控制器那半、測試名也不同)。
- 不對應規則行的測試:A00「每一層在未扣舊檔時不是空的」兩種舊檔模式都有;L00「範圍內每支檔的型別全名都判得出來」只有 `legacy=new-only` 有;M00「每個宣告的業務模組在未扣舊檔時至少有一個型別」只在給了 `--context` 時有。
- 哪些規則式沒有對象也算過是逐條決定的:主詞是整層的(A 組、T01、T02、D02、N03 前三條)在 all 要求有對象、new-only 不要求;主詞是某一類型別的(T03、G01、G02、G06、G07、D01、N01、N02、N03 的 API 那條、N04)兩種模式都不要求。代價是後一類在專案把那類型別取了別的名字時一直空轉。
- 名字結尾的比對一律經 `Layers.cs` 的 `NameEndsWith`;資料庫與網頁框架靠 `FrameworkNamespaces` 一份前綴清單認(命名空間與套件名共用),清單外的專案要自己補。
- 專案參考的規則是「只准清單內的、可以少」:SDK 樣式的專案參考會傳遞,少寫一條是合法的。讀專案檔時只比元素的本地名字(舊式專案檔帶 xmlns)、一條 Include 用分號列多個時逐個算;只讀那一支專案檔,`Directory.Build.props` 與匯入檔加進來的參考看不到。
- 命名空間的比對一律是「它或它底下」(2026-12-08 設計審第二輪起):寫死名字的用 `ResideInNamespaceOrBelow`,用樣式的以「點號或結尾」收尾;子資料夾算在內,只是開頭幾個字相同的兄弟命名空間不算。資料檔不准再出現不帶 OrBelow 的 `ResideInNamespace(`(有測試擋)。
- G03 的「可變集合」不看型別名字(2026-12-08 設計審第三輪起):陣列算;沒有 `ICollection<>`、`IDictionary<,>` 合約的不算;剩下的,本身是介面就算(自訂的 `IList<>` 子介面自己沒宣告修改成員,要靠這句),不是介面就看公開面有沒有回 `void` 或 `bool` 的 `Add`、`Remove`、`Clear` 或索引子 setter。`ImmutableArray`、`FrozenSet`、`ReadOnlyCollection` 這類把修改成員做成明確介面實作,所以不算。不列不可變型別的名單:名單會漏掉之後才出的與自訂的型別,漏了就是誤紅,而 G03 不扣舊檔。
- 資料檔比 Android 那支多一種塊 `=== frag <條件> <大寫名>`:照開關換一段字的佔位字。「主詞不在舊檔清單上」與「主詞被扣光不算失敗」兩段用它,不必每支測試為兩種舊檔模式各寫一份。

## 測試專案是多支檔

- `--print test` 印的是專案檔、`Layers.cs`、`LegacyList.cs`(只有 new-only)、`ArchitectureRules.cs`,每支前面一行 `// ── 檔案:<路徑> ──`;存檔時照它拆開,那一行不存。
- 專案檔的 TargetFramework 與專案參考路徑是照 C# DDD 範本猜的,產出裡有註解叫人照方案實際樣子改;同一段註解也寫了要加進方案檔、中央套件管理時拿掉套件參考上的 Version。
- 產出只有 xunit v2 的寫法(`xunit` 2.x 配 `TngTech.ArchUnitNET.xUnit`)。方案用 xunit v3 時要四處一起換:兩個套件換成 `xunit.v3` 與 `TngTech.ArchUnitNET.xUnitV3`、專案檔加 `OutputType` 設成 `Exe`、規則檔的 using 換成 `global::ArchUnitNET.xUnitV3`;註解、預覽與產出的節點都寫了。不做成開關:八種組合會變十六種,每種都要用 dotnet 實跑才算驗過,而要換的只有固定的四行。
- 產出的 `.cs` 檔把 using 寫在 namespace 宣告之後,匯入的命名空間與內文寫全名的地方一律帶 `global::`(2026-12-08 設計審第三輪起)。C# 找名字是由內往外一層一層找、每一層先看命名空間的成員再看那一層的 using:using 寫在檔頭時,根命名空間的任何一段、或專案裡任何一個跟測試碼用到的名字同名的命名空間(`Types`、`Assert`、`System`)會先被找到,整份編不過。不靠擋 `--root` 的名字:名單列不完,而且專案自己的命名空間(`Shop.Types`)擋不到。
- 產生器會先確認四支層專案檔(根命名空間加 .Domain、.Application、.Infrastructure、.Api 的專案檔)都落在給的範圍底下;範圍要一層給一個(各寫到那一層的專案目錄);範圍只有一段(專案目錄直接放 repo 根)這一版不支援。這兩道檢查在產生器那邊,見 [[Systems/android-arch-template]]〈各棧共用的部分〉。

## 舊檔清單怎麼接

- 清單記的是檔案路徑,ArchUnitNET 讀編好的組件、只認型別名。`LegacyList.cs` 把清單上每支檔去掉註解與各種字串、字元字面值後,照大括號走一遍抽出命名空間與型別宣告,組成型別全名(巢狀的命名空間累加前綴、並列的各算各的、泛型型別帶個數尾巴、巢狀型別記成「外層+內層」);規則主詞加「不在舊檔清單上」的條件,被相依的對象照整層算。
- 清單收範圍內架構對齊會審的檔(含專案檔)加全部 `.cs`,路徑像測試的也收:範圍裡的 `.cs` 不分路徑都編在組件裡,不收的話採用當天就被當新檔檢查。
- 判舊檔只看最外層型別:新檔裡的巢狀型別跟著外層照查,清單上的檔裡的巢狀型別跟著外層豁免。巢狀關係靠大括號配對認;大括號對不起來、只有一個命名空間宣告的檔退回「全部當頂層」,那種檔裡的巢狀型別仍會記成頂層名(偏嚴:可能讓同名的舊型別失去豁免,不會少查)。
- `.lumos/arch-legacy.json` 各棧共用一個檔:別的棧的路徑放在同一個 files 裡不影響 C# 這邊(只把其中的 `.cs` 轉成型別名);採用時已經有這個檔就併進去,不要整份覆蓋。
- 清單檔不存在時用到清單的規則紅並說明,不靜默當成空清單。型別全名判不出來的檔(兩個以上命名空間宣告而且大括號對不起來,典型是 `#if` 兩邊各開一個)不丟例外:逐檔收集、由 L00 一次報,訊息依那支檔在不在清單上講不同的處置。
- 專案檔規則 P01–P03 在 `legacy=new-only` 時也看清單:那支專案檔列在清單上就跳過那一條。
- 掃範圍目錄只走一次,不進 node_modules、點開頭的目錄,不跟進連結目錄;`bin`、`obj` 只有在專案根(那一層有專案檔)才不進去,巢狀的照走——.NET SDK 預設只排除專案根的那兩個,巢狀的 `Sub/obj` 底下的 `.cs` 照樣編進組件。
- 逐字識別字宣告的型別(`class @event`)抽得到,名字不帶 `@`(組件裡的名字就沒有)。命名空間宣告裡的 `@` 不處理。
- 反射類規則 G03–G05 不扣舊檔;有這類舊帳的專案只能先選 `ddd=lite`。`delegate` 型別抽不到。

## 用 dotnet 實跑的驗證

- C# DDD 範本的原始碼快照打成一支資料檔放在 `governance/fixtures/csharp-ddd-template.json`(路徑對逐行內容,108 支檔,不含建置產物)。不放成一棵 `.cs` 的樹:那樣範本裡故意違反架構的樣本會被推送閘當成新寫的產品碼,每支檔還要各有一個家。也不放進設計審的凍結語料目錄(governance 底下的 golden):那裡的內容不准動,這支夾具是會跟著範本重打包的測試輸入。
- 測試 `t_arch_template_csharp_fixture_scenarios` 把它展開成臨時專案。一律跑的那一半只驗夾具展得開、八種組合產得出來、情境表每一列的步驟套得上;設了環境變數 `LUMOS_ARCH_DOTNET` 才真的對每個情境跑 `dotnet test`,紅的規則與過數要等於表上的期望值(值是 1 跑全部,其他值當情境名開頭的清單;設了卻找不到 dotnet 算紅)。全部跑一次超過測試執行器單支 180 秒的上限,要連 `LUMOS_TEST_TIMEOUT=0` 一起設。
- 夾具展開失敗時測試自己把臨時目錄清掉,不留現場。
- 改了資料檔裡會影響行為的地方(規則式、舊檔清單讀取、專案檔讀取),要在裝了 .NET SDK 的機器上跑那一半;預設的測試與 CI 看不到 C# 編不編得過。

REVISIT:2027-01-31 跟 android-arch-template 那條同一天看:工具鏈 CI 能不能裝 .NET SDK、把 LUMOS_ARCH_DOTNET=1 的那一半排進去;做不到就由人在裝了 SDK 的機器上跑一次並把輸出存進 Verification
REVISIT:2027-03-05 看有沒有採用的專案回報舊檔的型別名又判錯(巢狀、泛型、前處理指令這一類);有第四次就把型別名抽取換成語法樹,不再補正規式
