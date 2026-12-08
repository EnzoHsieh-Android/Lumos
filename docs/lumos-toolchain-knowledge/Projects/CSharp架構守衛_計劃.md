---
type: project
status: todo
created: 2026-12-05
updated: 2026-12-08
tags:
  - type/project
  - status/todo
  - scope/guards-gates
lands_in:
  - Systems/csharp-arch-template
  - Systems/android-arch-template
  - Systems/arch-alignment-lens
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/DDD目標架構範本_計劃]]"
  - "[[Projects/Android目標架構開關與舊檔畢業_計劃]]"
  - "[[Projects/架構對齊可宣告目標架構_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
  - "[[Projects/CSharp綁定測試讀結果檔_計劃]]"
---
# CSharp架構守衛_計劃(草稿,第 4 層之 3,修訂版七)

> 修訂版七(2026-12-08)折入設計審第三輪六席的 20 條發現(20 條全折,沒有放行、沒有重現不到的;逐條去向在〈審計修正紀錄〉,重現指令與輸出在卷證 `governance/review-reports/CSharp架構守衛/r3-intake.md`):
> - **G03 認可變集合不再看名字**:原本是「實作了 `ICollection<>` 而且型別名不以 ReadOnly 開頭」,`ImmutableArray`、`FrozenSet` 這類不可變集合全被當成可變,乾淨的專案會誤紅。改成看公開面有沒有就地修改的成員(陣列與可變的集合介面照算)。
> - **產出的三支檔 using 寫在 namespace 之後、命名空間一律帶 `global::`**:根命名空間有一段、或專案裡有個命名空間叫 `Types`、`Assert`、`System` 這類名字時,原本整份編不過。不靠擋根名字(名單列不完,專案自己的命名空間也會撞)。
> - **走訪只剪專案根的 `bin`、`obj`**:巢狀的 `Sub/obj` .NET SDK 照編,原本走訪不進去,partial 的新半邊放在裡面就看不到。
> - **「多了架構測試專案,內建綁定測試指令會假紅」接上主線後已不成立**:主線的內建指令已經拿掉那個尾巴、閘改讀結果檔;〈不做〉第一點、要人裁第 11 項、附錄 D 的舊描述改成現況(照席位的步驟重新實跑過)。
> - **其他**:逐字識別字(`class @event`)的型別抽得到;只給 `--scope src` 的訊息先講「一層一個 `--scope`」;產出節點正文舉例的命名空間不加反引號(存進圖譜後 doctor 不再多三條提醒);兩個棧的「new-only 改成 all」都改成只拿掉自己那一棧的路徑;夾具展開失敗時不留暫存目錄;頂層敘述的 `Program` 看不到,寫進〈漏報〉;預期值表、〈回退〉、附錄的舊數字照工作樹用指令重數;〈回退〉補「反向還原衝突時怎麼辦」「兩本帳的追加行保留」。
>
> 修訂版六(2026-12-08)折入設計審第二輪六席的 17 條發現(16 條折、1 條放行;逐條去向在〈審計修正紀錄〉,重現指令與輸出在卷證 `governance/review-reports/CSharp架構守衛/r2-intake.md`):
> - **命名空間一律算「它或它底下」**:D01、N01、N02、N04、T03 原本用整串比對,子資料夾(`Api.Contracts.Orders`)會誤紅、子命名空間裡的違規整批沒查到;G07 的樣式同一個毛病。一條規則掃完全部同形狀的地方,並有測試擋整串比對再出現。
> - **巢狀型別記成「外層+內層」**:原本記成頂層名,清單外新檔裡的巢狀 `Foo` 會讓清單上同命名空間的頂層 `Foo` 失去豁免。
> - **驗證夾具進 repo**:C# DDD 範本的原始碼打成一支資料檔 `governance/fixtures/csharp-ddd-template.json`,manual 條款的情境寫成測試裡的資料表;設了環境變數 `LUMOS_ARCH_DOTNET` 才真的跑 dotnet。
> - **只支援 xunit v2,講明 v3 怎麼換**:產出專案檔的註解與預覽寫明四處要一起換(實跑過);被誤刪的 xunit v3 回頭條件補回。
> - **舊檔清單各棧共用一個檔**:預覽那一行與產出的節點都講明「已經有就併進去,不要整份覆蓋」。這一行是兩個棧共用的,Android 的預覽也跟著多這半句(要人裁第 21 項)。
> - **其他**:專案檔規則認得帶 xmlns 的專案檔與分號列多個的參考;`--root` 上限改成 194、保留字補四個;`--node none` 兩個棧都擋(要人裁第 21 項);S28 補上原本不存在的測試;〈回退〉補消費專案殘留的資料檔;「320 份」補跑了一次。
>
> 修訂版五(2026-12-08)折入設計審第一輪六席的 35 條發現(逐條去向在〈審計修正紀錄〉,重現指令與輸出在卷證 `governance/review-reports/CSharp架構守衛/r1-intake.md`):
> - **產生器**:csharp 的範圍要涵蓋四個層專案(少一層就擋、點名缺哪一層);`--root` 查 C# 保留字與長度;`--node` 給空字串照舊擋下;frag 塊補兩個洞。
> - **資料檔**:哪些規則「沒有對象也算過」改成逐條決定、兩種舊檔模式一致;「每層不是空的」那支兩種模式都有;`ddd=lite` 與 `events=none` 不再要求用不到的型別(規則數改成 25、22、18、16);名字結尾的比對看得到泛型;一支檔多個命名空間照大括號算、判不出來的逐檔彙總;專案參考改成「可以少、不可以多」;專案檔列在舊檔清單上就不查;掃目錄剪枝、不跟連結、只走一次。
> - **文件與回退**:採用文件要寫的事多八項(範圍 5);回退改成以反向還原功能提交為主,「只撤 C#」那條照實做過一次的結果改寫。
>
> 修訂版四(2026-12-08)改了三件事:
> - **套用編排者三項裁定**(2026-12-07,依使用者「無人值守，你幫我做最佳判斷」代裁,待使用者複核):`--modules single` 第一版不出;硬套防呆只看原始碼副檔名;`Systems/android-arch-template` 的 `responsibility` 更新列入範圍。條款 S3、S4、S5、S20、S25 與預期值表跟著改。
> - **原型補丁在主線 b8434b27a 之上的工作樹重新套用**(三支檔都套得上、沒有衝突),三項裁定的程式改動照測試先行做完,子集與 dotnet 實跑的新數字在〈實測〉第三張表。
> - **首輪前掃修了六句寫得比程式寬的話**(S2 的指令少了開關、S7 的後半、S19 的兩句、S28 的說明字樣、規則分組漏了 D 組;另補 S20 綁的測試原本只數條數),逐條在〈附錄〉E。
>
> 跟地基計劃(「CSharp規則包地基與回合結束檢查_計劃」,第 4 層之 1;還在分支 csharp-l4-rulepack 上、沒合進主線,所以這裡不寫成連結)的關係:**這份不產任何 ast-grep 規則、不往 `configs/ast-grep/` 底下地基計劃新開的 C# 規則包目錄 放檔、不用也不改共用自檢 `configs/ast-grep/kotlin-android/check.py`**,所以地基的規則包規矩(`--alert-pack`、`review-fp-`、規則層 `ignores`、訊息格式、`SGC-` 代號、`cs-` id、三級目錄與「先停放、樣本外誤報低於一成才升」)對這份都不適用。A01、G03、T02、P01、N03 這類是架構規則在目標架構節點裡的編號(出自 C# DDD 範本的 `ArchitectureRules`,見範圍 3),不是規則包的告警代號。兩邊沒有程式相依,合入順序不拘;會撞的只有兩邊都改 `scripts/test_lumos.py`(各自要 `anchor approve`、後合的重對)。
>
> 原草稿的範圍 6(測試方法名樣式)與範圍 7(內建 C# 測試指令)不在這份(著落見〈不做〉第一點)。連帶拿掉:原 S14–S18、預期值表對應五列、〈舊否決比對〉翻案那一列、`Systems/bound-tests-gate` 的落點。原本連 xunit v3 那條回頭條件一起拿掉是誤刪(它跟方法名樣式、內建指令無關,講的是產出的測試專案只有 xunit v2 的寫法),第二輪折入補回,在〈不做〉底下。

## 摘要

- **機制 3 個:**
  1. `arch-template` 產生器按棧別查表,收 `csharp`。
  2. 硬套防呆:範圍裡有別的棧的原始碼檔、卻沒有一支是這個棧的原始碼檔,就擋下並建議改用哪個棧。
  3. C# 資料檔:25 條規則與對應的 ArchUnitNET 測試專案,含舊檔豁免與三個補丁。
  - 三輪折入都沒有加第四個機制;第三輪沒有新旗標、新設定鍵、新檔,改的是既有的判斷與文字。第二輪加的東西(驗證夾具與 `LUMOS_ARCH_DOTNET`)是測試那一側的,不是產生器的機制,為什麼不能不加寫在〈審計修正紀錄〉。第一輪:加的檢查都掛在這三個底下(機制 1 多 `--root` 保留字與長度;機制 2 多「範圍要涵蓋四層」;機制 3 多一支 L00 測試與走訪剪枝),各自的最小解寫在〈範圍〉對應那一點。
- **實測過(工作二十五的原型,基底 51b8c7b11;當時 `--modules` 還收 single):**
  - 補丁 3 檔(+1267 −62)。`-k arch_template` 191 過 0 紅,`-k arch_target_csharp` 3 過 0 紅(過與紅數的是斷言,不是測試支數;`-k arch_target_csharp` 只選到原型的 `t_arch_target_csharp_template_vendored` 一支)。
  - 逐道改壞 58 道(產生器 M01–M36 共 36 道、資料檔 D01–D22 共 22 道),第一輪 56 紅,補兩處測試後全紅。
  - Android 的輸出逐位元組不變(320 份新舊比對全同;這是兩輪折入之前、原型當時的量測,第二輪折入後補跑的結果在下面「第二輪折入後」那一段)。
  - 產出的測試專案在 C# DDD 範本複本上:all 25 過;new-only(清單列全部 56 支)26 過;25 種故意違反在兩種模式都紅在對應規則。
  - 舊檔豁免(列入就綠、拿掉就紅)、partial 新舊各半、「每層不是空的」、清單檔不見,都實跑過。
- **範圍 5(文件)與 S12、S26、S29、S39:** 2026-12-08 設計審收尾後補上採用文件、三處入口與三支文件測試,實跑綠、文件逐項改壞十八種各自紅。範圍 6(圖譜)2026-12-08 先寫了兩篇 Systems。S13 的行為原草稿 T16 實測過,綁的是主線既有測試(見 S13)。
- **2026-12-08 在主線 b8434b27a 重套重跑(細目在〈實測〉第三張表):**
  - 補丁三支檔都套得上、沒有衝突;照原樣跑 `-k arch_template` 191 過 0 紅、`-k arch_target` 184 過 0 紅(過與紅數的是斷言)。
  - 三項裁定的程式改動測試先行:先改測試看到 13 條斷言紅,再改程式;改完 `-k arch_template` 204 過 0 紅、`-k arch_target` 184 過 0 紅、`-k arch` 617 過 0 紅。
  - 八種開關組合各產出一次、存進 C# DDD 範本複本跑 `dotnet test`,八種都編得過、基線全綠(all:25、23、18、16 過;new-only 各多一支 A00:26、24、19、17 過)。
  - 58 道改壞、320 份新舊比對這次沒重跑(見〈附錄〉D)。
- **2026-12-08 設計審第一輪折入後(細目在〈實測〉第四張表):**
  - 測試先行:先改測試看到 123 條斷言紅,再改程式與資料檔;改完 `-k arch_template` 544 過 0 紅、`-k arch_target` 184 過 0 紅、`-k arch` 957 過 0 紅(數的是斷言)。
  - 八種開關組合重新產出、在 C# DDD 範本複本跑 `dotnet test`:基線全綠(all:26、23、19、17 過;new-only:27、24、20、18 過)。
  - 25 種故意違反這次八種組合都跑了(該組合有那條規則才跑):162 次,150 次都紅在對應那一條(142 次只紅那一條;A03 另多紅 A04(8 次));另 12 次是 new-only 的 P01–P03 樣本,改的是列在舊檔清單上的專案檔,照新規則跳過、全綠(把專案檔移出清單後會紅的對照是 F6 那一列)。
  - 35 條發現裡重跑了 30 條,修前都重現得到、要改的修後都如預期;另 5 條(i6、r3、r4、r5、k4)沒重跑,照席位的實跑結果收(重現表在卷證 r1-intake.md)。
  - 這一輪新加的檢查逐道改壞 42 道(產生器 14 道、資料檔 28 道;42 道各有對應的斷言翻紅)。
- **2026-12-08 設計審第二輪折入後(細目在〈實測〉第五張表):**
  - 測試先行:先改測試看到 86 條斷言紅,再改程式與資料檔;改完 `-k arch_template` 739 過 0 紅、`-k arch_target` 184 過 0 紅、`-k arch` 1152 過 0 紅(數的是斷言)。
  - 17 條發現裡 5 條 major 與 b2 在修前用 dotnet 重現(子命名空間 4 條誤紅 2 條漏檢、巢狀同名 2 條誤紅、專案檔兩種寫法 2 條漏檢、xunit v3 編不過);b3、b4、b6、i3、i5、a1、a2 用測試在修前跑紅;i4、i6、k1、k2 是文字,照原文核對;b5 重現得到、照席位建議只寫進〈漏報〉;a3 放行。沒有重現不到的。
  - 夾具展開後用 dotnet 實跑:八種組合基線全綠(過數同第一輪),情境表 27 列(第一輪的 21 列加第二輪的 6 列)紅的規則與過數都等於期望值(35 次 `dotnet test`);25 種故意違反乘八種組合:162 次 `dotnet test` 紅的規則全部等於期望值(150 次紅在對應那一條,A03 的樣本另帶紅 A04;new-only 四種組合的 P01–P03 共 12 次照規則跳過、不紅),整支測試 1403 秒。第一次跑有 2 次不對(第一種組合的 A01、A02 編不過):這兩個樣本參考「上一次編好的」dll,而違反那一輪沒有先編基線;測試改成第一個樣本之前先編一次基線後重跑,全對。
  - Android 輸出新舊比對補跑(主線 b8434b27a 對折入後的工作樹,64 種開關組合乘四個 `--print` 加預覽共 320 份):288 份逐位元組相同;32 份不同,全是 `--legacy new-only` 的預覽,差的只有舊檔清單標頭那一行多了「這個檔各棧共用…」半句。
  - 這一輪新加或改動的檢查逐道改壞 43 道,43 道都有對應的斷言翻紅;其中 4 道(資料檔裡清單狀態歸零那四處)第一次沒紅,原因是斷言寫成「至少 4 次」,收緊成「剛好 5 次」後重跑才紅。
- **2026-12-08 設計審第三輪折入後(細目在〈實測〉第六張表):**
  - 測試先行:先改測試看到 43 條斷言紅,再改程式、資料檔與文件;改完 `-k arch_template` 814 過 0 紅、`-k arch_target` 184 過 0 紅、`-k arch` 1227 過 0 紅(數的是斷言)。先紅那一次的 43 條裡有 19 條屬於撞名的第一種修法(把 `System`、`ArchUnitNET`、`Xunit` 加進保留字),那個修法撞到既有的對照斷言(`--root` 有一段叫 `System` 要照收)後換掉,見範圍 3。
  - 20 條發現:c1、c2、b1 用 dotnet 在修前重現(G03 誤紅;頂層敘述漏報;五個根名字與一個同名的兄弟命名空間編不過);r1 用 `dotnet msbuild -getItem:Compile` 重現;b2、i2、i6、r2 用測試或腳本在修前跑紅;i1 照席位的四步在接上主線 36b7ed6c5 的工作樹重跑,**現在不假紅**;其餘 11 條是文字與數字,照工作樹用指令重數後核對。沒有重現不到的,沒有放行的。
  - 夾具展開後用 dotnet 實跑:八種組合基線全綠(過數同第二輪),情境表 32 列(第二輪的 27 列加這一輪的 5 列)紅的規則與過數都等於期望值。25 種故意違反這次只在 all/full/outbox 一種組合各跑一次(三支檔的 using 寫法是共用的,每條規則驗一次「照樣會紅」):25 個樣本各紅在自己那一條、過數都是 25,不符 0 個(244 秒);「乘八種組合」的全量這一輪沒重跑。
  - Android 的輸出這一輪沒有再做 320 份新舊比對:改到 `scripts/lumos` 的只有 csharp 那列的一句訊息與幾行註解,靠 `t_arch_template_android_output_unchanged` 與既有的 Android 測試照綠。
  - 這一輪新加或改動的檢查逐道改壞 28 道(只看產出文字的 21 道、要 dotnet 實跑才看得出來的 7 道),28 道都紅在預期的那條斷言。其中「G03 本身是介面就算」那半句第一次拿掉時實跑沒有紅(內建的 `IList`、`ICollection` 自己就有 `Add`、`Clear`,那半句對它們是多餘的),補了自訂子介面的成員之後才紅。
- **拿不準:**
  - 產出只有 xunit v2 的寫法;v3 的四處換法實跑過(xunit.v3 1.1.0 與 4.0.4),但那是照註解手改,產生器不產 v3 版。
  - 巢狀型別靠大括號配對認外層:大括號對不起來的檔(`#if` 包住半個方法)退回「全部當頂層」,那支檔裡的巢狀型別還是會記成頂層名(第二輪修掉的毛病在這種檔上還在)。
  - 專案檔規則只讀那一支專案檔:`Directory.Build.props`、`Directory.Build.targets` 與匯入檔加進來的參考看不到。
  - 主詞是某一類型別的規則(D01、N01、N02、N04、T03、N03 的 API 那條,G 組的 G01、G02、G06、G07)在專案還沒有那一類型別時不要求有對象:專案把那類型別取了別的名字,規則就一直空轉、不會紅。
  - 資料庫與網頁框架靠一份命名空間前綴清單認(十二個前綴),清單外的存取函式庫不會被抓,要專案自己補。
  - `#if` 兩邊各開一個命名空間、共用一個收尾大括號的檔判不出型別全名,這種檔要拆開(L00 會紅並逐檔列出)。
  - 規則要認的 9 個型別名寫死成 C# DDD 範本的命名。
  - 反射類規則(G03–G05)不豁免,有這類舊帳的專案採用當天就紅。
  - partial 補丁只掃範圍目錄,有一個沒補的後門。
  - 專案檔內容(TargetFramework、專案參考路徑)是猜的。
  - 只測了 ArchUnitNET 0.13.5、xunit 2.9.3、net9.0。
  - G03 的「可變集合」只認陣列與實作了 `ICollection<>` 或 `IDictionary<,>` 的型別:`Queue`、`Stack`、`ConcurrentBag`、非泛型的 `ArrayList` 不在範圍(第三輪之前就是這樣);自訂的集合型別若把修改用的方法全做成明確介面實作,公開面看不到,也不算可變。
  - 頂層敘述的 `Program.cs` 裡的相依,ArchUnitNET 0.13.5 看不到(〈漏報〉);是函式庫內部哪一步略過的沒查到底。
  - 命名空間宣告裡的逐字識別字(`namespace @event.X;`)那支檔的命名空間抽不到(型別名前面的 `@` 第三輪修了);沒遇過、沒修,行為釘在 S21 的案例裡。


## 白話

「架構守衛」是一組會自動跑的測試,規定哪一層可以用哪一層(例如領域層不准碰資料庫)。Android 已經有一台販賣機:回答幾個選項,它印出規則筆記、測試、舊檔清單。這台機器原本只賣 Android 口味,拿 C# 專案去按也照掉 Kotlin 的東西、不吭聲。這份計劃讓它先看你是哪一種專案:不對就擋下並說該按哪一顆;按 C# 會掉出一整個 C# 測試專案。另外解決一件 C# 特有的事:舊檔清單記的是檔案路徑,C# 的架構測試工具只認型別名,中間要有一段轉換。

## 為什麼

- 總路線第 4 層列「ArchUnitNET 目標架構範本」。
- 編排者(派工並抽驗結果的主會談)實跑紀錄顯示:宣告範圍、代碼審附規則這半邊對 `.cs` 已經能用,缺的是產生器與舊檔豁免。
- 沒有舊檔豁免,既有專案一採用就全紅,只能整個不採用。

PRIOR-ART: 產生器形狀、開關、舊檔清單與畢業全部沿用 Android 那套(`cmd_arch_template`、`.lumos/arch-legacy.json`,借 lint baseline 的做法);規則內容借 C# DDD 範本的 25 條(C# 示範方案 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/`,含 README 與 25 條 ArchUnitNET 0.13.5 規則;不是圖譜的 `Projects/DDD目標架構範本_計劃`——那份計劃(`status: done`)交付的是照抄式範本 `skills/lumos-project-notes/commands/target-arch-ddd-template.md`,九條給審查席讀的 RULE 行,2026-12-07 數過);舊檔豁免沿用「主詞扣舊檔、被參照對象照全部算」。

RETIRE-IF: ArchUnitNET 或 NetArchTest 提供依原始檔路徑過濾的官方做法 → 撤掉自寫的路徑轉型別名那段。連續兩季沒有任何專案用 `arch-template csharp` → 資料檔與 csharp 那列移除,只留文件。
- **量法:** 產生器只印不寫、不落帳,沒有帳可數。到期那天人工看消費專案的 `.lumos/config.json` 有沒有 `arch_targets` 指到 C# 目錄。
- **撤除清單(只撤 C#、留按棧別查表;2026-12-08 在工作樹副本照這份做過一次,結果在〈實測〉F9):**
  - `scripts/lumos`:`_ARCH_TPL_STACKS` 的 csharp 那一列,加只有它用的六個名字 `_ARCH_TPL_CSHARP`、`_ARCH_TPL_CSHARP_LAYERS`、`_arch_tpl_layers_csharp`、`_arch_tpl_legacy_file_csharp`、`_csharp_str_lit`、`_arch_tpl_test_where_csharp`;`_VENDORED_TREE_FILES` 裡 `scripts/templates/csharp-arch-target.md` 那一列;argparse 子指令說明、`--root` 的說明、`cmd_arch_template` 說明字串、指令用途說明這四處提到 csharp 的字;棧別表上方註解裡舉的 C# 函式名。只對 csharp 有意義的開關 `--events` 跟著 csharp 列走(`_arch_tpl_switch_flags` 取各棧聯集,列拿掉旗標就不見)。
  - 資料檔:`scripts/templates/csharp-arch-target.md`。
  - 文件:`skills/lumos-project-notes/commands/target-arch-csharp-template.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 的 `arch_targets` 那一列裡指到 C# 範本的字、`skills/lumos-project-notes/SKILL.md` 裡指到它的那句、範圍 5 同步清單列的各處字樣(含 Android 採用文件「new-only 改成 all」那一句裡提到 C# 的例子)。
  - 驗證夾具 `governance/fixtures/csharp-ddd-template.json` 與它的測試(`t_arch_template_csharp_fixture_scenarios`,加輔助 `_ARCH_TPL_CS_FIXTURE`、`_ARCH_TPL_CS_COMBOS`、`_ARCH_TPL_CS_BASELINE`、`_ARCH_TPL_CS_T`、`_ARCH_TPL_CS_SCENARIOS` 與它用的幾段樣本字串(第三輪另加 `_ARCH_TPL_CS_IMMUTABLE`、`_ARCH_TPL_CS_MUTABLE`、`_ARCH_TPL_CS_MUTABLE_MEMBERS`)、`_arch_tpl_cs_fixture_repo`、`_arch_tpl_cs_fixture_steps`、`_arch_tpl_cs_fixture_install`、`_arch_tpl_cs_dotnet_test`;第二輪折入加的,下面「21 個名字」沒把它們算進去。測試檔裡 `_ARCH_TPL_CS_*` 常數現在一共 18 個、`_arch_tpl_cs_*` 函式 10 支,2026-12-08 第三輪用指令數的)。`t_arch_template_cli_stack_table` 兩個棧都驗,只撤 C# 時留著、拿掉講 csharp 的斷言。
  - `scripts/test_lumos.py`(不是 `scripts/lumos`):21 個名字——測試 10 支(`t_arch_target_csharp_template_vendored`、`t_arch_template_csharp_all_combos`、`t_arch_template_csharp_basic`、`t_arch_template_csharp_data_file_guards`、`t_arch_template_csharp_legacy_modes`、`t_arch_template_csharp_legacy_shape`、`t_arch_template_csharp_rejects_android_switches`、`t_arch_template_csharp_rule_shapes`、`t_arch_template_csharp_scope_layers`、`t_arch_template_stack_scope_mismatch`),加測試輔助 `_ARCH_TPL_CS_DEFAULT`、`_ARCH_TPL_CS_SCOPES`、`_ARCH_TPL_CS_CONVENTIONS`、`_ARCH_TPL_CS_LAYERS`、`_ARCH_TPL_CS_FILE_RE`、`_arch_tpl_cs_repo`、`_arch_tpl_cs_call`、`_arch_tpl_cs_funs`、`_arch_tpl_cs_files`、`_arch_tpl_cs_fun_bodies`、`_arch_tpl_cs_names_in`;範圍 5 落地後再加文件那四支(`t_arch_template_csharp_doc_matches_switches`、`t_arch_template_csharp_doc_adoption_steps`、`t_arch_target_csharp_template_linked_from_usage`、`t_arch_template_cli_stack_table` 裡 csharp 的斷言)。Android 的既有測試不用改(F9:這些名字拿掉後照綠)。
  - 圖譜:`Systems/csharp-arch-template` 整篇(本計劃新開的);`Systems/android-arch-template` 加的 SEE 拿掉、`responsibility` 改回只講 android(按棧別查表、舊檔清單各棧共用那兩行 WHY 與 `--node none` 那行 PITFALL 留著,硬套防呆那行 WHY 跟著防呆的去留);`Systems/arch-alignment-lens` 兩處補上的 C# 那一棧拿掉(它們指到 `Systems/csharp-arch-template`,那篇刪了連結就斷)。
  - **硬套防呆跟著失效,它的測試一起拿掉**:`_arch_tpl_stack_mismatch` 靠「別的棧認得這個副檔名」才擋得下來,表上只剩 android 一列時,`.cs` 的範圍找不到任何對得上的棧,函式回 None 放行(F9 實測:`arch-template android` 對只有 `.cs` 的範圍不擋)。所以 `t_arch_template_stack_scope_mismatch` 整支列在上面的撤除名單裡,不是「留著」。
  - **留在程式裡、但撤完之後沒有東西會走到的**:`_arch_tpl_stack_mismatch`、`_arch_tpl_scope_fit` 與 `scope_check` 欄、`_arch_tpl_root_error` 的保留字與長度兩道(android 那列是空集合與 None)、`_arch_tpl_args_error` 的「不收的選項」檢查(android 每個開關收的就是指令列的全部選項)、frag 塊(`_ARCH_TPL_FRAG_RE` 與 `_arch_tpl_compose` 裡那段;Android 資料檔沒有 frag 塊)、`ROOT_RE` 佔位字。留著的理由是下一個棧進來時直接用;代價寫成下面那條回頭條件。
  - **留著而且照樣有測試守的**:按棧別查表本體(`_ARCH_TPL_STACKS` 的 android 列、`_arch_tpl_switch_flags`、argparse 改成查表與 `--node` 預設 None),由 `t_arch_template_android_output_unchanged` 與既有的 Android 測試守(F9:撤完後 `-k arch_template` 103 過 0 紅、`-k arch_target` 181 過 0 紅)。
  - 改到 `scripts/test_lumos.py`,撤除也要 `anchor approve`,`governance/anchor-baseline.json` 跟著更新。跟地基、第 2 層沒有相依,不用照順序。

REVISIT:[when-gone:scripts/templates/csharp-arch-target.md][by:2027-12-31] 只撤 C# 之後,硬套防呆、不收的選項檢查、frag 塊這幾段沒有任何棧會走到、也沒有測試守;撤的那次一併決定是連這幾段一起刪,還是補一張假的第二列讓測試繼續守。

## 實測

**原草稿的實測(`/private/tmp/claude-501/s/634972713162/scratchpad/w9/work/ddd/`,手寫的 `LegacyList.cs`):**

| 編號 | 做了什麼 | 結果 |
|---|---|---|
| T1–T4 | 空清單加違規、列入、不在清單的另一支、刪清單檔 | 紅、綠、照紅、紅並說明清單檔不見 |
| T5 | partial 新舊各半,只列舊半 | 修正前漏;補丁後紅 |
| T6 | 52 支全列入清單 | 主詞被扣光時 ArchUnitNET 0.13.5 預設會紅;加 `.WithoutRequiringPositiveResults()` 後綠 |
| T7 | 用組件名載入取代 `typeof` | 可行;組件名打錯丟例外 |
| T16 | 節點 summary 寫成 YAML 清單 | `lumos lint` 報 1 error;`lumos doctor` 印「沒有有效 RULE 行…會照鄰居」 |

**工作二十五的原型(`/private/tmp/claude-501/s/634972713162/scratchpad/w25/run/ddd`,C# DDD 範本的複本,用產生器的產出):**

| 編號 | 做了什麼 | rc | 結果 |
|---|---|---|---|
| C1 | all 產出後跑 | 0 | 25 過 |
| C1 | new-only 產出,清單列全部 56 支(52 支 `.cs` 加 4 支專案檔) | 0 | 26 過 |
| C2 | 25 種違反 × 兩種模式 | 全 1 | 每種都紅在對應規則;V-A03 另多紅 A04 |
| C3a–c | A04 違反檔不在清單 / 列入 / 拿掉 | 1 / 0 / 1 | 紅 / 26 過 / 紅 |
| C3d–e | G02 違反檔(主詞是屬性成員)不列 / 列 | 1 / 0 | 紅 / 26 過 |
| C3f | G03 違反檔列進清單 | 1 | 照紅(反射類不豁免) |
| C3g | 清單檔移開 | 1 | 19 紅 7 過,訊息含清單檔完整路徑 |
| C3h | 清單上的檔有兩個命名空間宣告 | 1 | 19 紅,訊息叫人拆檔或移出清單 |
| C4a | partial 只列舊半,違規在新半 | 1 | A04 紅 |
| C4b | 兩半都列 | 0 | 26 過 |
| C4c | 對照:手拿掉補丁那半句 | 0 | 26 過(漏掉),證明 C4a 的紅是補丁造成的 |
| C5b | 基礎設施層清空 | 1 | 2 紅:A00(點名基礎設施層)與 A03(錨點型別找不到) |
| C6 | `ddd=lite` 加 `events=none` | 0 | new-only 17 過、all 16 過 |
| C7 | `modules=single`(手改 6 行專案參考與組件載入;第一版不出 single,這列留作日後補的起點) | — | 基線 21 過;22 種程式類違反 21 紅,V-N03 不紅(single 沒有 N03) |

- 編排者抽驗:all 基線 25 過;A04、G03、T03、P02 四種違反各紅在對應那一條;new-only 基線 26 過;清單檔移開 19 紅 7 過。partial、A00、single、lite/none、320 份比對沒抽。
- 環境:dotnet 9.0.117、ArchUnitNET 0.13.5、xunit 2.9.3、net9.0。
- 實跑時把範本原本的 `tests/` 整個移開,因為它的 `Directory.Build.props` 已經掛同一批套件;留著會怎樣沒測。

**2026-12-08 在主線 b8434b27a 之上的工作樹重套重跑(輸出在 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch/`):**

| 編號 | 做了什麼 | 結果 |
|---|---|---|
| R1 | `git apply --3way` 套原型補丁(三支檔) | 都套得上、沒有衝突 |
| R2 | 補丁照原樣,跑 `-k arch_template`、`-k arch_target` | 191 過 0 紅、184 過 0 紅 |
| R3 | 先改測試(裁定一、二):csharp 給 `--modules single` 要擋、資料檔不准有 `modules=single` 的塊、只有資源檔/專案檔/`.kts`/`.py` 的範圍要放行 | 13 條斷言紅(S3 三條、S4 一條、S5 九條) |
| R4 | 再改程式(〈範圍〉1 的選項檢查、〈範圍〉2 的防呆、資料檔拿掉兩塊 single) | 那三支測試 15、6、19 條全過 |
| R5 | `-k arch_template`、`-k arch_target`、`-k arch` | 204 過 0 紅、184 過 0 紅、617 過 0 紅 |
| R6 | S20 的測試補「留下的是哪幾條」;把 N04 改成只在 `events=outbox` 收、T02 改成一律收(條數不變)來驗它 | 未改壞 6 條全過;改壞後 1 條紅(「規則編號對不上:多了 T02、少了 N04」),條數那幾道沒紅;還原後全過 |
| R7 | 八種開關組合各產出一次、存進 C# DDD 範本複本(原 `tests/` 移開)跑 `dotnet test` | 八種都 rc 0。all:full/outbox 25 過、full/none 23、lite/outbox 18、lite/none 16;new-only(清單 56 支):26、24、19、17 |

- R7 的環境:dotnet 9.0.117、ArchUnitNET 0.13.5、xunit 2.9.3、net9.0;帶 `MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`-p:UseSharedCompilation=false`。只跑基線(沒有違反檔);25 種違反、partial、A00、清單檔移開這次沒重跑,沿用上表工作二十五的結果。

**2026-12-08 設計審第一輪折入(工作樹同上;腳本與輸出在 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/`,每列的指令與輸出摘要在卷證 r1-intake.md 的重現表):**

| 編號 | 情境(括號是對應的發現) | 修前 | 修後 |
|---|---|---|---|
| F1 | all:領域服務不放在 `Domain.Services`,那個命名空間是空的(c1) | N04 紅(24 過 1 紅) | 26 過 |
| F1 | all:基礎設施層對不到任何型別 | 只有 N03 紅,沒有任何一條說「整層沒載到」 | A00 與 N03 紅 |
| F2 | 只給 `--scope src/Shop.Domain`(c2、i3、b5) | 產生器 rc 0;存檔後 P02、P03 丟例外(new-only 另多紅 D01) | 產生器 rc 2,點名缺的三支層專案檔 |
| F3 | all/lite/none:值物件標記、事件處理介面、領域事件、訊息發送四個型別都不存在(c3、b6) | N02、N04 紅 | 17 過 |
| F3 | all/full/none:事件相關三個型別都不存在 | G03、G07、N02 紅 | 23 過 |
| F4 | 五個名字帶泛型參數的違規(`PagedResponse<T>` 等;c4) | 25 過(全漏) | D01、D02、G04、N01、N02 紅 |
| F4 | `Services` 裡合規的泛型領域服務 `TierPolicy<T>` | N04 誤紅 | 26 過 |
| F4 | new-only:清單上的 `Weight<T>` 違規,清單外另有合規的 `Weight<T,TUnit>`(b4) | G06 紅(舊檔失去豁免) | 27 過;對照(把舊檔移出清單)G06 紅 |
| F5 | new-only:清單外的新檔有兩個並列的命名空間區塊(c5、b3、r2) | 19 紅 | 27 過 |
| F5 | new-only:清單上的檔有巢狀加並列的命名空間,三個命名空間各一支違反 D01 的型別 | 19 紅 | 27 過;對照(移出清單)只有 D01 紅,三個全名都對 |
| F5 | new-only:`#if` 兩邊各開一個命名空間、共用一個收尾大括號 | 19 紅 | 只有 L00 紅;檔在清單上與不在清單上的訊息各講各的處置 |
| F6 | 基礎設施專案只參考應用專案(領域靠傳遞;c6) | P03 紅 | 26 過;對照(應用專案多一條清單外的參考)P02 紅 |
| F6 | 應用專案掛 Dapper 並在用例裡下 SQL(c7) | 25 過(漏) | A06、P02 紅 |
| F6 | new-only:領域專案檔加套件參考,那支專案檔在舊檔清單上(i2) | P01 紅 | 27 過;對照(移出清單)P01 紅 |
| F7 | 方案檔沒加測試專案,應用層有一支違規(i1) | 方案層級 `dotnet test` rc 0、一支測試都沒跑;加 `TreatNoTestsAsError` 也 rc 0;`dotnet sln add` 之後 rc 1、D01 紅 | 產生器的存放說明與產出專案檔的註解寫明要加進方案檔(行為是 dotnet 的,改不了) |
| F7 | 方案開了中央套件管理(i5) | 還原失敗 NU1008,點名四個套件 | 產出專案檔的註解寫明拿掉 Version |
| F8 | new-only:`src/Shop.Api/ClientApp/node_modules` 放 24000 個檔,另加一條指回上層的連結(r1) | 測試階段 5 秒(資源席在它的環境量到同一個情境 1 秒變 54 秒;差距沒追) | 396 毫秒 |
| F9 | 在工作樹副本照撤除清單只撤 C#(k1) | 修訂版四的清單叫人留著 `t_arch_template_stack_scope_mismatch`,它靠 csharp 列、必紅 | 照新清單撤完:`-k arch_template` 103 過 0 紅、`-k arch_target` 181 過 0 紅;留下的硬套防呆對只有 `.cs` 的範圍回 None(不擋) |
| F10 | Android `--node ''`(k3) | rc 0,靜默改用預設節點 | rc 2(宣告回讀那一步擋下,跟主線一樣) |
| F11 | `--root class`、`Shop.string`、3000 個字(b1) | rc 0,產出編不過的命名空間與超長檔名 | rc 2,點名保留字或說上限 |
| F12 | frag 名字帶數字、frag 內文裡有佔位字(b2) | 佔位字原樣漏進產出 | 兩種都拒絕 |
| F13 | 八種開關組合基線 | — | 八種都 rc 0。all:full/outbox 26 過、full/none 23、lite/outbox 19、lite/none 17;new-only(清單列全部既有檔):27、24、20、18 |
| F14 | 25 種故意違反 × 八種組合(該組合有那條規則才跑) | — | 162 次:150 次都紅在對應那一條(142 次只紅那一條;A03 另多紅 A04(8 次));另 12 次是 new-only 的 P01–P03 樣本,改的是列在舊檔清單上的專案檔,照新規則跳過、全綠(把專案檔移出清單後會紅的對照是 F6 那一列) |
| F16 | new-only:加一支 150 層巢狀命名空間的檔、一支 2000 個並列命名空間共 20000 個泛型型別的檔(約 91 萬字)、一支單行 300 萬字字串字面值的檔 | — | 三支都不在清單上:27 過,測試階段 3 秒(基線 387 毫秒);都列進清單:27 過、3 秒;測試期間子程序最大常駐記憶體 463MB(基線 419MB);把 150 層最深那個型別改成違規名並移出清單,D01 紅、訊息裡是完整的 150 層全名 |
| F15 | 這一輪新加的檢查逐道改壞(工作樹副本,每次清 `__pycache__`) | — | 42 道:產生器 14 道、資料檔 28 道;42 道各有對應的斷言翻紅 |

- 環境同 R7(dotnet 9.0.117、ArchUnitNET 0.13.5、xunit 2.9.3、net9.0,帶同樣三個設定)。F13 對 R7:all 模式多一支 A00、new-only 多一支 L00,所以 full/outbox 與 lite 兩組各多一過;full/none 持平(23、24),因為 G07 在 `events=none` 拿掉了,一增一減。
- 這次沒重跑的:partial 新舊各半(C4)、清單檔移開(C3g)、G03 違反檔列進清單(C3f)。這三段對應的資料檔內容這一輪沒動。

**2026-12-08 設計審第二輪折入(工作樹同上;每列的指令與輸出摘要在卷證 r2-intake.md 的重現表,原始輸出與腳本原文在 r2-repro.txt。dotnet 那幾列跑在 repo 裡的夾具 `governance/fixtures/csharp-ddd-template.json` 展開的專案上):**

| 編號 | 情境(括號是對應的發現) | 修前 | 修後 |
|---|---|---|---|
| H1 | all:六個合規的型別各放在子命名空間——`Api.Contracts.Orders`、`Api.Controllers.V1`、`Infrastructure.Persistence.Repositories`、`Application.EventHandlers.Orders`、`Domain.Services.Pricing`、`Domain.Orders.Events.V2`(c1) | 22 過 4 紅:D01、G07、N01、N02(都是誤紅) | 26 過 |
| H2 | all:`Application.EventHandlers.Orders` 裡一支自己存檔的事件處理、`Domain.Services.Pricing` 裡一個可變的 `OrderHelper`、`Api.ContractsLegacy` 裡一個 `FooRequest`(c1) | 只紅 D01、N02:T03、N04 沒查到(漏),N02 是把合規位置的事件處理誤判成放錯地方 | 紅 T03、N04、D01,23 過 |
| H3 | new-only:清單上有頂層 `LegacyThing`(違反 G01、G02);清單外新檔 `Holder.cs` 有兩個外層各帶一個巢狀的同名型別,其中一個外層帶兩條泛型約束(b1、c2) | 25 過 2 紅:G01、G02(舊型別失去豁免) | 27 過。對照:新檔裡的巢狀型別自己違規 → D01 紅;清單上的檔裡的巢狀型別違規 → 27 過(跟著外層豁免) |
| H4 | all:應用專案檔根元素帶 `xmlns` 並掛 Dapper;基礎設施專案檔一條 `Include` 用分號列 Api 與 Domain 兩個專案(b2) | 26 過(P02、P03 都沒看到) | 紅 P02、P03,24 過 |
| H5 | 把產出存進夾具後改成 xunit v3(i2),三種改法 | 只把 `xunit` 換成 `xunit.v3`:編不過,CS0433(兩套 `Assert` 撞名)。兩個套件都換、using 不動:編不過,CS0234(找不到 `ArchUnitNET.xUnit`)。四處一起換(兩個套件、`OutputType`、using):xunit.v3 1.1.0 與 4.0.4 都 26 過 | 產出不變(仍是 v2 的寫法);專案檔註解、預覽、節點寫明四處 |
| H6 | `--root` 195 個字(b3) | 參數檢查照收(`_arch_tpl_args_error` 回 None) | 擋下「--root 太長(195 個字,上限 194)…」;194 個字照收 |
| H7 | `--root __arglist`、`Shop.__makeref`、`__reftype`、`Shop.__refvalue.X`(b4) | 參數檢查照收 | rc 2,點名那個字 |
| H8 | 兩個棧各給 `--node none`(b6) | rc 0,宣告每條 `"node": "none"` | rc 2「--node 不能叫 none…」;`--node Systems/none` 照收 |
| H9 | 兩個棧的 new-only 預覽,舊檔清單那一行(i3) | 「存成 .lumos/arch-legacy.json(採用之後不要重產)」 | 多「這個檔各棧共用:已經有就把這一段的 files 併進去,不要整份覆蓋」 |
| H10 | Android 輸出新舊比對:主線 b8434b27a 對折入後的工作樹,64 種開關組合乘四個 `--print` 加預覽,共 320 份(k2) | — | 288 份逐位元組相同(含全部四個 `--print` 段的 256 份);32 份不同,全是 `--legacy new-only` 的預覽,差的只有 H9 那一行 |
| H11 | 夾具測試設 `LUMOS_ARCH_DOTNET=1` 全部實跑:八種組合基線加情境表 27 列(第一輪的 21 列加第二輪的 6 列) | — | 35 次 `dotnet test` 紅的規則與過數全部等於期望值;基線過數同 F13(26、23、19、17 與 27、24、20、18);整支測試 337 秒。第一輪沒重跑的 partial 新舊各半、清單檔移開、G03 違反檔列進清單、Anchors 改名都在這 27 列裡 |
| H12 | new-only 加三支大檔:200 層巢狀型別、兩萬個泛型外層各帶一個同名的巢狀型別與一個方法、兩萬個沒有大括號的 record(型別名抽取那一段這一輪改過) | — | 三支大檔約 3.4MB、約六萬個型別。不放大檔的對照:27 過、361 毫秒、子程序最大常駐記憶體 417MB。三支不在舊檔清單上:27 過、18 秒、2049MB。三支都在清單上(型別名抽取要掃它們):27 過、17 秒、1926MB——跟不在清單上差不多,時間與記憶體花在 ArchUnitNET 載入與比對這六萬個型別,不在抽取那一段。把 200 層最深那個型別改成違規名且不在清單:只有 D01 紅,訊息裡的全名帶 200 個 `+` |
| H13 | 25 種故意違反乘八種組合(該組合有那條規則才跑;夾具測試設 `LUMOS_ARCH_DOTNET=viol`) | — | 162 次 `dotnet test` 紅的規則全部等於期望值(150 次紅在對應那一條,A03 的樣本另帶紅 A04;new-only 四種組合的 P01–P03 共 12 次照規則跳過、不紅),整支測試 1403 秒。第一次跑有 2 次不對(第一種組合的 A01、A02 編不過):這兩個樣本參考「上一次編好的」dll,而違反那一輪沒有先編基線;測試改成第一個樣本之前先編一次基線後重跑,全對 |
| H14 | 這一輪新加或改動的檢查逐道改壞(直接改工作樹的檔、跑完還原,每次清 `__pycache__`) | — | 43 道(產生器 11、資料檔文字 25、夾具與環境 3、資料檔改壞後用 dotnet 實跑 4)都有對應的斷言翻紅;4 道第一次沒紅(斷言寫成「至少 4 次」),收緊成「剛好 5 次」後重跑才紅 |

- 環境同 R7(dotnet 9.0.117、ArchUnitNET 0.13.5、xunit 2.9.3、net9.0,帶同樣三個設定)。H5 另用了 xunit.v3 1.1.0 與 4.0.4、TngTech.ArchUnitNET.xUnitV3 0.13.5。
- H6、H7 的「dotnet 編不過」(195 到 200 個字的根、`namespace __arglist.Api;`)是邊界席的實跑,這次沒重跑;這次驗的是產生器修前照收、修後擋下。

**2026-12-08 設計審第三輪折入(工作樹接上主線 36b7ed6c5;每列的指令與輸出摘要在卷證 r3-intake.md 的重現表,原始輸出與腳本原文在 r3-repro.txt。dotnet 那幾列跑在夾具展開的專案上):**

| 編號 | 情境(括號是對應的發現) | 修前 | 修後 |
|---|---|---|---|
| J1 | all:領域層加一個值物件,公開成員是 `ImmutableArray`、`ImmutableList`、`ImmutableHashSet`、`ImmutableDictionary`、`ImmutableSortedSet`、`FrozenSet`、`FrozenDictionary`、`IImmutableList`、`ImmutableQueue`、`ReadOnlyCollection`(c1) | 25 過 1 紅:G03 點名前七種(誤紅);`ReadOnlyCollection` 靠名字開頭逃過 | 26 過 |
| J2 | 對照 all:公開成員是 `List`、陣列、`HashSet`、`Dictionary`、`IList`、`ICollection`(修後的夾具情境另加 `ImmutableList<T>.Builder`、只有索引子 setter 的 `ArraySegment`、自訂的 `IList` 子介面,共九個) | G03 紅,六個成員都點名 | G03 紅、25 過,成員逐一點名 |
| J3 | all:`Program.cs` 是頂層敘述(沒有明寫 `class Program`),裡面 `new Shop.Infrastructure.Persistence.ShopDbContext(null!)`(c2) | 26 過(A03 沒看到) | 26 過:沒修,寫進〈漏報〉。探針:`Program` 這個型別在 ArchUnitNET 載入的架構裡,但它的相依對象不含 `ShopDbContext`;留不留 `partial class Program`、進入點同步或非同步都一樣;同一行放進控制器的方法(同步、非同步各一次)A03 都紅 |
| J4 | `--root` 給 `Types`、`Shop.Types`、`Acme.Classes`、`Acme.Assert`、`Shop.System`(b1) | 產生器 rc 0;存檔後五個都編不過:前三個 CS0118(21、21、8 行),後兩個 CS0234(12、2 行) | 五個都編得過、26 過 |
| J5 | all:根是 `Shop`,領域專案裡有一支檔宣告 `namespace Shop.Types;`(b1 的同形:撞名的是專案自己的命名空間,擋根名字擋不到這種) | 編不過 | 編得過;25 過、只紅 N03(領域專案裡宣告了別的命名空間,該紅) |
| J6 | 型別名抽取:`namespace A; public class @event { } public class Z { }`(b2) | 得到 `A.Z` | `A.event`、`A.Z`。夾具情境(new-only,清單上的 `class @event` 違反 G01、G02):修前紅 G01、G02,修後 27 過 |
| J7 | 照整合席的四步重跑:夾具展開、存進架構測試專案、另建一個單元測試專案、兩個都加進方案檔,在方案根跑內建綁定測試指令綁單元測試那一支(i1) | 席位量到 rc 1(當時工作樹的內建指令帶 `-- RunConfiguration.TreatNoTestsAsError=true`) | 內建指令現在是 `dotnet test --filter FullyQualifiedName~{method}`:rc 0(單元測試專案 1 過;架構測試專案印 No test matches,不算錯)。對照:手動補上舊尾巴 rc 1。合約測試閘 `_run_bound_tests` 綁同一支:green。拿內建指令跑一條架構規則的測試名:rc 0、1 過 |
| J8 | 產出的節點存進一個小圖譜後跑 `lumos doctor`(i2) | 報「`Api.Contracts.Orders`(repo 查無此符號)」 | 不報。對照:同一篇補一個行內程式碼寫的命名空間例子,會報(這項檢查是活的) |
| J9 | 四層都在 `src/` 底下,只給 `--scope src`(i6) | rc 2「…少於兩段(這一版不支援專案目錄直接放在 repo 根;把各層專案放進 src 這類上層目錄,範圍寫成 src/<根>.<層>)」 | rc 2,括號裡先講「csharp 的範圍一層一個 --scope,各寫到那一層的專案目錄,例:--scope src/<根>.Domain --scope src/<根>.Application …」,再講 repo 根不支援 |
| J10 | 領域專案(一般的 SDK)與 API 專案(網頁的 SDK)各放七支探針檔,`dotnet msbuild -getItem:Compile` 看哪幾支會編;七支都 `git add` 後看 `--print legacy`(r1) | 兩種 SDK 都編巢狀的 `Sub/bin`、`Sub/obj`;`node_modules` 一般的 SDK 編、網頁的 SDK 不編;專案根的 `bin`、`obj` 與點開頭的目錄都不編。七支已追蹤的探針檔舊檔清單全收 | 走訪改成只剪專案根的 `bin`、`obj`。夾具情境(partial 的新半邊放在 `Legacy/obj/` 底下):修前 27 過(看不到新半邊),修後紅 G01、G02 |
| J11 | 夾具測試的情境表換成一列錨點不存在的壞情境,數跑完多出來的 `gctl-role-*`(r2) | 多 1 個 | 0 個 |
| J12 | 夾具測試實跑:八種組合基線加情境表 32 列(分六批,每批一支測試程序) | — | 基線八種組合一批,過數同第二輪;舊的 27 列分四批、新的 5 列一批,紅的規則與過數全部等於期望值(每批 87 到 106 秒)。G03 的兩列在樣本補了第九個成員之後又重跑一次,照綠 |
| J13 | 25 種故意違反,只跑 all/full/outbox 一種組合(三支檔的 using 寫法是共用的) | — | 25 個樣本各紅在自己那一條、過數都是 25,不符 0 個(244 秒) |
| J14 | using 改成帶 `global::` 之後,照專案檔註解做 xunit v3 四處換法(xunit.v3 1.1.0、`TngTech.ArchUnitNET.xUnitV3` 0.13.5) | — | 26 過、0 紅(修前第二輪 H5 也是 26 過;換法第 4 點的字樣跟著改成帶 `global::`) |
| J15 | 這一輪新加或改動的檢查逐道改壞(在工作樹的複本上改,每次清 `__pycache__`) | — | 28 道(只看產出文字的 21 道、要 dotnet 實跑才看得出來的 7 道),28 道都紅在預期的那條斷言。其中「G03 本身是介面就算」那半句第一次拿掉時實跑沒有紅(內建的 `IList`、`ICollection` 自己就有 `Add`、`Clear`,那半句對它們是多餘的),補了自訂子介面的成員之後才紅 |

- 環境同 R7(dotnet 9.0.117、ArchUnitNET 0.13.5、xunit 2.9.3、net9.0,帶同樣三個設定)。
- 這一輪沒重跑的:25 種違反乘八種組合的全量(H13);Android 輸出的 320 份新舊比對(H10);大檔的時間與記憶體(H12:型別名抽取只多認一個 `@`,走訪只多一次「這一層有沒有專案檔」的列舉)。

## 範圍

1. **產生器按棧別查表**(`scripts/lumos`)
   - 新常數 `_ARCH_TPL_STACKS`,每棧一列:資料檔、開關表、測試函式樣式、`--root` 樣式與說法、副檔名、預設節點名、舊檔清單收檔函式、字串字面值函式、預覽的存放說明;第一輪折入多四欄:`--root` 的保留字集合與長度上限、只有一段的範圍怎麼說、這個棧自己的範圍檢查(見範圍 2)。
   - 表裡各欄指到的函式一律是具名函式、不放 lambda;主線既有的 Android 函式不改名(`_arch_tpl_legacy_file`、`_kotlin_str_lit`),新棧的同類函式帶棧名字尾(`_arch_tpl_legacy_file_csharp`、`_arch_tpl_test_where_csharp`)。Android 那幾支不補字尾:改名會動到主線既有的測試與筆記,換不到行為。
     - 第二輪訂正(架構對齊席:原本那句「一律帶棧名字尾」跟表裡實際的名字對不上):規矩分三種寫明在棧別表上方的註解——產生器自己的函式(`_arch_tpl_` 開頭)新棧在後面加棧名;別處也在用的通用工具照它自己那一族的名字、棧名在前(`_kotlin_str_lit`、`_csharp_str_lit`);棧專屬的常數一律 `_ARCH_TPL_<棧名全寫>` 開頭,所以 `_ARCH_TPL_CS_LAYERS` 改名 `_ARCH_TPL_CSHARP_LAYERS`(有測試擋 `scripts/lumos` 裡 `_ARCH_TPL_CS` 開頭的名字)。
     - 第三輪訂正(架構對齊席:這條規矩讀起來像全 repo 都管,測試檔自己卻有一批縮寫的名字):這條規矩與那支測試**只管 `scripts/lumos`**。測試檔 `scripts/test_lumos.py` 的輔助沿用縮寫(`_ARCH_TPL_CS_*` 常數 18 個、`_arch_tpl_cs_*` 函式 10 支),不改名:它們不在棧別表裡、沒有「查表時要認得出是哪個棧」的需要;Android 那邊的測試輔助連棧名都沒帶(`_ARCH_TPL_DEFAULT`、`_arch_tpl_call`);改名只是把二十幾個名字連同引用一起換掉,換不到行為。棧別表上方的註解補了這一句。
     - 第二輪另改:`_arch_tpl_scope_error` 的第二個參數不再帶預設值。原本的預設值是第二份 Android 字樣(「一段的範圍太寬,寫到模組或套件那層」),改表時不會跟著變;現在那句只存在棧別表一份,由呼叫端帶進來。
   - 原 `_ARCH_TPL_SWITCHES`、`_ARCH_TPL_TEST_FUN_RE`、`_ARCH_TPL_ROOT_RE` 併進 android 那列。
   - `_arch_tpl_args_error` 拿掉寫死的 `stack != "android"`:不認得的棧、給了該棧不收的開關、少給開關、給了該棧不收的選項、`--root` 不合法,全部查表。「不收的選項」是 2026-12-08 加的:指令列每個開關的選項是各棧聯集,某棧只收其中幾個時 argparse 擋不到(例:對 csharp 給 `--modules single`),由這裡回「csharp 的 --modules 只收 multi」。
   - `_arch_tpl_render` 與 `cmd_arch_template` 改吃棧別列;`_arch_tpl_blocks`(開關表)、`_arch_tpl_compose`(測試函式樣式)、`_arch_tpl_legacy`(收檔函式)、`_arch_tpl_print_preview`(存放說明)各多收那一列的一個欄位;`node` 沒給(None)時用該棧預設,給了空字串不算沒給、照舊走到宣告回讀那一步被擋下(主線對 `--node ''` 就是 rc 2;原型寫成 `node or 預設` 會把空字串靜默換成預設節點,第一輪折入改回)。
   - **`--node none` 兩個棧都擋**(第二輪折入;`_arch_tpl_targets` 開頭,不分大小寫):宣告裡 `node` 寫 `none` 的意思是「這些路徑不套目標架構」,讀宣告的函式照收;拿它當節點名,產出的是一份把整個範圍關掉的宣告配一篇叫 none 的節點,預覽看起來完全正常。訊息講明 none 是什麼意思、叫人給 `Systems/<名>`。這是主線 Android 就有的行為,擋下它是 Android 使用者看得到的變動(要人裁第 21 項);`Systems/none` 這種名字照收。
   - **預覽裡舊檔清單那一行講明各棧共用**(第二輪折入;`_arch_tpl_print_preview`):`.lumos/arch-legacy.json` 只有一個檔、讀它的那一邊不分棧,同一個 repo 先採用一個棧、再照另一個棧的預覽「存成」,前一個棧的清單整份消失、那些舊檔當天全部照新檔審。那一行改成「存成 .lumos/arch-legacy.json(採用之後不要重產;這個檔各棧共用:已經有就把這一段的 files 併進去,不要整份覆蓋)」。
     - 最小解的取捨:分檔(每棧一個清單檔)要改讀清單的 `_arch_legacy_*` 一族、doctor 的提醒與畢業流程,而且已採用 Android 的專案要搬檔;讓產生器自己去讀既有清單再印合併結果,是「產生器讀既有清單」那個新機制(第一輪 k4 放行時已寫明兩個棧要一起設計,回頭條件 2027-03-05)。改一行說明不加任何機制,所以選它。代價:這一行兩個棧共用,Android 的預覽也多這半句(要人裁第 21 項);合併是人照說明做,沒有機械防線(同一條回頭條件)。
   - `--root` 另查兩件(新函式 `_arch_tpl_root_error`,查那一列的保留字集合與長度上限):任何一段是 C# 保留關鍵字(`class`、`string`、`namespace` 這類;情境關鍵字如 `record`、`var` 可以當識別字,不列)就拒絕並點名那個字;超過 194 個字拒絕。android 那列是空集合與不設上限,行為不變。
     - **跟測試碼用到的名字同名的根不擋**(第三輪折入,邊界席):`--root Types`、`Shop.Types`、`Acme.Classes`、`Acme.Assert`、`Shop.System` 修前產生器 rc 0、產出編不過(〈實測〉J4)。不把這些名字加進保留字:名單列不完(測試碼匯入的每個命名空間的每一段、每個靜態匯入的方法名都算,套件改版還會變),而且撞名的不只根——專案自己有個 `Shop.Types` 命名空間一樣撞(J5),擋根名字擋不到。改的是產出的寫法(範圍 3「using 寫在 namespace 之後」那一點),這些根照收、有測試釘著照收。
     - 第二輪訂正兩處(邊界席實跑):①上限原本寫 200、理由只算到專案檔名(`<根>.Architecture.Tests.csproj`,多 26 個字);實際上編譯時 `obj/` 底下最長的檔名是 `<組件名>.GeneratedMSBuildEditorConfig.editorconfig`,組件名是 `<根>.Architecture.Tests`,合計比根多 61 個字,單段上限 255,所以根最多 194。195 到 200 個字修前產生器放行、dotnet 編不過。②保留字補四個 `__arglist`、`__makeref`、`__reftype`、`__refvalue`:語言參考那張表沒列,但編譯器照樣當關鍵字。
     - **不加它的最小解為什麼不夠**:最小解是不查、在文件寫「別用保留字」。不夠:`--root class` 修前 rc 0,產出 `namespace class.Architecture.Tests`,錯要到存檔編譯才出現(〈實測〉F11);3000 個字的 `--root` 會變成寫不進檔案系統的檔名。兩道都只是多兩個表欄位,沒有新旗標。
   - 新增 `_arch_tpl_switch_flags`:指令列的開關旗標是各棧開關的聯集,哪個棧收哪幾個由參數檢查判。
   - 資料檔格式多一種塊 `=== frag <條件> <大寫名>`(照開關換一段字)。同名各塊條件要互斥:同一組開關有兩塊成立、或名字撞到產生器自己的佔位字,拒絕。名字只收大寫字母與底線(填字那一步的佔位字樣式不認數字,帶數字的 frag 名字換不進去、會原樣漏進產出);內文裡不能再放佔位字(frag 換進去之後不會再掃一次)。這兩種資料檔寫法產生器都拒絕。資料檔用到的佔位字在某組開關下沒有任何一塊成立時,照「不認得的佔位字」拒絕(沒被用到的名字不查)。用途:規則主詞的「不在舊檔清單上」與「主詞被扣光不算失敗」兩段,不必每條測試為兩種舊檔模式各寫一份。
   - 多一個佔位字 `ROOT_RE`(根命名空間、點號跳脫過)。
   - 新增 `_csharp_str_lit`:C# 字串字面值,另跳脫 U+0085、U+2028、U+2029。這三個字元放在 `--scope` 裡,更前面的 `_arch_tpl_scope_error` 就以「有控制字元」擋下,到不了這裡;函式裡這一段是第二道,測試直接呼叫函式驗。
   - `_VENDORED_TREE_FILES` 登記 C# 資料檔;指令用途說明補一句 C# 用法。
   - **argparse 那段也要改**(主線 `sub.add_parser("arch-template", …)`;原型已改,原稿漏列):
     - 位置參數 `at_stack` 的 `choices=["android"]` 改成 `_ARCH_TPL_STACKS` 的鍵。主線現在 `arch-template csharp` 在進 `cmd_arch_template` 之前就被 argparse 擋下、rc 2(「at_stack 只收這幾個:android」;2026-12-06 對主線複本實跑,輸出 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w47/out/probe-arch-template-csharp-main.txt`)。
     - `--node` 的預設從寫死的 `Systems/Android目標架構` 改成 None,由 `cmd_arch_template` 照棧別列補預設。不改的話派發那段一律傳 `node=args.at_node`,函式參數的預設從指令列永遠用不到,不給 `--node` 的 csharp 會拿到 Android 節點名。
     - 指令說明拿掉「照訪談的六個開關」「目前只有 android」這類只對 Android 成立的字樣(改成「android 是 Konsist、csharp 是 ArchUnitNET」);每個開關旗標的說明寫明哪個棧收,某棧只收其中幾個選項時一併寫明(`--modules` 那行寫「csharp 只收 multi」)。
   - android 的四段輸出逐位元組不變(第二輪折入後補跑過 320 份比對,見〈實測〉H10;不帶 `--print` 的預覽在 `--legacy new-only` 時多了上面那半句)。四段輸出唯一變動的 Android 文字:資料檔作者才會看到的那句「一個 test 塊要剛好一支 @Test 函式」改成通用說法(附樣式原文),新字樣保留「剛好一支」,既有 `t_arch_template_android_rejects_bad_input` 不用改。四段輸出以外,Android 使用者看得到的變動還有:`--help` 多 `--events`、位置參數與開關說明改成各棧通用的寫法、用途說明多一句 C#(Android 那句「問人六個開關」照舊);參數錯誤訊息改成查表,Android 的字樣保留原文(原型測試釘著「少給開關」「`--root` 不合法」兩句不變)。
   - **主線現況(2026-12-08)**:原型補丁在主線 b8434b27a 之上的工作樹套用,三支檔都沒有衝突(〈實測〉R1);上面各點在工作樹裡都已是原型的樣子,另加「不收的選項」那道檢查。
   - **不加它的最小解為什麼不夠(機制 1,按棧別查表)**:最小解是照 android 那套再抄一份 `_arch_tpl_*_csharp` 函式、argparse 多一個選項。不夠:六支函式會各有兩份,開關檢查、佔位字、`--print` 的規矩之後只改一邊就漂;`Systems/android-arch-template` 既有的 WHY 已否決「每個開關組合各放一份範本」這種複製式做法,同一個理由。另一個最小解「只寫文件叫人手抄 25 條」正是 Android 當初從照抄式範本改成產生器的原因(刪了規則忘了刪測試,沒有東西會抓)。
2. **硬套防呆**(新函式 `_arch_tpl_stack_mismatch`)
   - 不寫進 `_arch_tpl_scope_error`:那支只收範圍字串、沒有檔案清單。新函式在 `_arch_tpl_scopes` 算出範圍底下的檔之後叫。
   - **只看原始碼副檔名**(編排者裁定;原型照 `_arch_code_file` 判「程式檔」,2026-12-08 改掉):每棧在 `_ARCH_TPL_STACKS` 登記自己的原始碼副檔名,android 是 `.kt`、`.java`,csharp 是 `.cs`。某個範圍底下有別的棧的原始碼檔、卻沒有一支是這個棧的 → 擋,並建議那個棧。
   - 其他檔一律不算:文件、資源檔(`.xml`、`.png`)、專案檔(`.csproj`、`.props`)、`.kts`、沒有任何棧認得的程式(`.py`)。只有這些檔的範圍放行。
   - 不照 `_arch_code_file` 的原因:它只排除測試路徑與 `.md .txt .rst .json .jsonl .csv .log .lock .svg .html .patch .diff`(`_PITFALL_DIFF_SKIP_EXT`),`.xml`、`.png`、`.csproj` 都算程式檔;照它判,純資源的 Android 模組、只有專案檔的 C# 目錄會被擋下,而且建議不出任何棧(原型實跑的訊息是「裡面的程式檔沒有一種產生器認得」)。
   - 代價:範圍裡完全沒有任何棧的原始碼(只有 `.py` 或只有資源檔)時這道防呆不擋。android 照印產出,跟主線現況相同;csharp 接著還要過「範圍涵蓋四層」那道(S30),只給這種範圍會在那裡以 rc 2 擋下。
   - 這個棧的檔全是測試檔也算對得上(看的是「這裡是不是這個棧的專案」)。
   - 兩種原始碼都有的範圍,兩個棧都放行。代價(第二輪邊界席實跑):`.cs` 的範圍裡只要混進一支 `.java`,`arch-template android` 就照印 Konsist 的產出;這道防呆擋的是「整個範圍沒有一支對得上」,不是「多數對不上」。不改成看多數:混合語言的模組(Android 專案裡的 Java 舊碼配 Kotlin)是正常長相,比例門檻沒有依據。寫進〈漏報〉。
   - **不重用既有的副檔名常數**:`scripts/lumos` 另有 `_RG_SRC_EXTS`、`_TG_SRC_EXTS` 兩份也含 `.kt`、`.java`,但那兩份是「那道守衛看得懂哪些語言」(日後各自加語言),這裡是「這個棧的專案長什麼樣」;共用一份的話,那邊加一種語言會連帶改到硬套防呆的判定。棧別表上方的註解寫了這句。
   - **csharp 的範圍要涵蓋四個層專案**(第一輪折入;新函式 `_arch_tpl_layers_csharp`,掛在 csharp 那列的「這個棧自己的範圍檢查」欄,由 `_arch_tpl_scope_fit` 在硬套防呆之後叫):
     - 產出的架構測試固定載入四個組件、P01–P03 固定去範圍底下找三支專案檔。所以 `<根>.Domain.csproj`、`<根>.Application.csproj`、`<根>.Infrastructure.csproj`、`<根>.Api.csproj` 四支都要剛好一支落在給的範圍底下(git 已追蹤)。
     - 少了哪一層:rc 2,點名缺的專案檔,叫人一層一個 `--scope`。同一支有兩份:rc 2,說找到幾支。四層之外多給範圍照收。
     - 例:`arch-template csharp --root Shop --scope src/Shop.Domain`(只給一層)→ rc 2「這幾個層專案的專案檔不在給的 --scope 底下:Shop.Application.csproj、Shop.Infrastructure.csproj、Shop.Api.csproj。一層一個 --scope…」。
     - **不加它的最小解為什麼不夠**:最小解是只在採用文件寫「四層都要給」。不夠:修訂版四自己的 S2、S27 示範指令就只給了一層,產生器 rc 0,照做的人存檔後 P02、P03 直接丟例外、new-only 還會把沒列進清單的另外三層當新檔檢查(〈實測〉F2);三席各自踩到同一件事。
   - **只有一段的範圍(專案目錄直接放在 repo 根,例 `Shop.Domain/`)這一版不支援**:範圍至少兩段是 `_arch_tpl_scope_error` 的既有規則(宣告的樣式比對需要)。csharp 的擋下訊息不用 Android 的「寫到模組或套件那層」;Android 的字樣不變。
     - 第三輪改寫訊息的順序(整合席):最常走到這條訊息的人其實是「四層都在 `src/` 底下、隨手給了 `--scope src`」,原訊息只講「不支援專案目錄直接放在 repo 根;把各層專案放進 src 這類上層目錄」,跟他的處境對不上。現在先講「csharp 的範圍一層一個 --scope,各寫到那一層的專案目錄,例:--scope src/<根>.Domain --scope src/<根>.Application …,也就是 src/<根>.<層>」,再講「專案目錄直接放在 repo 根這一版不支援,要放進 src 這類上層目錄」。這句只存在棧別表 csharp 那列的 `scope_short` 一份。
   - **沒有 git 已追蹤檔的範圍照既有行為擋**(`_arch_tpl_scopes` 的既有規則,既有測試釘著)。原草稿「空的或還不存在就放行」不採用(要人裁第 1 項)。
   - **不加它的最小解為什麼不夠(機制 2,硬套防呆)**:最小解是不擋、只在文件寫「C# 專案請用 csharp」。不夠:主線現況是拿 `.cs` 範圍跑 `arch-template android` 會 rc 0 印出 Kotlin 的東西、一句提醒都沒有(原草稿沿用的實測;加了 csharp 之後選錯棧只會更常發生),產出的節點與舊檔清單看起來完全正常,錯要到存檔跑測試才發現。
3. **C# 資料檔 `scripts/templates/csharp-arch-target.md`**
   - 25 條 RULE 加 25 支 `[Fact]`,一塊一支測試。另有兩支不對應 RULE 行的測試:A00「每一層在未扣舊檔時不是空的」兩種舊檔模式都有;L00「範圍內每支檔的型別全名都判得出來」只有 `legacy=new-only` 有(見範圍 4)。
   - 規則內容與編號出自 C# DDD 範本(C# 示範方案 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/`,README 與 `ArchitectureRules` 共 25 條,編號分 A、T、G、D、N、P 六組(6、3、7、2、4、3 條),出自該範本;不是圖譜的 `[[Projects/DDD目標架構範本_計劃]]`)。
   - 四個開關與各自控制的規則:
     - `--modules multi`:第一版只收 multi(一層一個組件;編排者裁定)。開關留著、四個都要明給:節點與測試檔開頭的開關註記照樣寫 `modules=multi`,日後補 single 只是多一個選項。N03(命名空間跟著組件走)與 P01–P03(專案檔參考)掛在 `modules=multi`,第一版每組都有。資料檔裡 `modules=single` 的兩塊(專案參考、層用命名空間切)已拿掉,不留沒驗過的產出。
     - `--legacy all|new-only`
     - `--ddd full|lite`:full 才有 G 組。lite 的意思是「不做聚合、實體、值物件這套」:lite 的產出不提 `AggregateRoot`、`Entity`、`IValueObject` 三個型別(N04 把純資料排除在領域服務之外,full 用值物件標記,lite 改排除 record)。
     - `--events outbox|none`:**none 的意思是「這個專案沒有領域事件機制」**,不是「有事件但不走 outbox」。none 的產出不提 `IDomainEvent`、`IDomainEventHandler`、`IMessagePublisher` 三個型別:沒有 T02、T03、G07,N02 只留控制器那半(測試名也換成 `N02_控制器放在API層的Controllers而且密封`),G03 不把領域事件算進去。有事件但不走 outbox 的專案這一版沒有對應的選項,選 outbox 後自己拿掉 T02、T03。**不是原草稿寫的「控制 P 組」**:P 組是專案檔參考,跟 outbox 無關。
     - 合起來八種組合;規則數是 16 條(12 條共通加 multi 的 4 條)、`ddd=full` 加 6(G01–G06)、`events=outbox` 加 2(T02、T03)、兩個都成立再加 1(G07):full/outbox 25、full/none 22、lite/outbox 18、lite/none 16。修訂版四的 full/none 是 23(G07 當時不看 `events`)。
     - `Anchors` 只列這組開關的規則用得到的型別:一律有 DomainException、IUnitOfWork、DependencyInjection;`ddd=full` 多 AggregateRoot、Entity、IValueObject;`events=outbox` 多 IMessagePublisher、IDomainEventHandler;兩個都成立多 IDomainEvent。
   - **哪些規則沒有對象也算過(逐條;兩種舊檔模式一致,只有「整層」那類在 new-only 多放寬)**:ArchUnitNET 從 0.11.0 起預設把「主詞一個都沒有」當失敗。
     - 主詞是整層或整層扣掉幾個型別的規則式(A01–A06、T01、T02、D02、N03 的領域、應用、基礎設施三條):`legacy=all` 要求有對象(層是空的就紅);`legacy=new-only` 不要求(整層都在舊檔清單上是採用當天的正常狀態)。
     - 主詞是「某一類型別」的規則式,兩種模式都不要求有對象,因為專案可以合理地還沒有那一類:T03(事件處理類別)、G01 與 G02(實體)、G06(值物件)、G07(領域事件)、D01(名字以 Request、Response、Dto 結尾的)、N01 的兩條(倉儲介面、倉儲實作)、N02 的兩條(控制器、事件處理)、N03 的 API 那條(API 層扣掉 Program 可能就空了)、N04(`Domain.Services` 底下的類別)。
     - G03–G05 與 P01–P03 是自己寫的檢查(反射、讀專案檔),不經過 ArchUnitNET 的這個預設。
     - 「整層沒載到卻全綠」由 A00 擋:四層各自至少要載到一個型別,兩種模式都有。
     - 例:專案的領域服務放在 `Shop.Domain.Policies`、沒有 `Shop.Domain.Services` → all 模式 N04 過(修前紅);把基礎設施層的定義改成對不到任何型別 → A00 紅並點名基礎設施層。
     - 代價:第二類規則在專案把那類型別取了別的名字時一直空轉(〈實務隱患〉漏報)。
   - **名字結尾的比對看得到泛型**:泛型型別在組件裡的名字帶個數尾巴(`PagedResponse<T>` 叫 `` PagedResponse`1 ``),直接比「以 Response 結尾」比不到。規則一律寫 `HaveNameMatching(NameEndsWith("A|B"))`,`NameEndsWith` 產出的樣式是「A 或 B,後面可以接一個反引號加數字,然後結尾」;G04 的反射那段先去掉尾巴再比,泛型的倉儲介面一律報(一個聚合根一個倉儲,泛型倉儲對不到哪一個聚合根)。
   - **命名空間的比對一律是「它或它底下」**(第二輪折入):規則講「放在某個命名空間」「某個命名空間裡的型別」時,子命名空間算在內;只是開頭幾個字相同的兄弟命名空間不算。
     - 寫死名字的七處(T03 的主詞、D01、N01 的實作那條、N02 的控制器與事件處理、`events=none` 那一版的 N02、N04 的主詞)用 ArchUnitNET 的 `ResideInNamespaceOrBelow("X.Y")`;用樣式的(G07、N03 四條、`DomainNamespace`)一律以 `(\.|$)` 收尾。G07 的樣式改成 `^<根>\.Domain\.(\w+\.)+Events(\.|$)`:聚合可以放在兩層以上的命名空間(`Domain.Sales.Orders.Events`),`Events` 底下可以再分(`Events.V2`)。
     - 為什麼:ArchUnitNET 的 `ResideInNamespace("X.Y")` 是全名相等。放在「應該」那一邊,`Api/Contracts/Orders/` 這種子資料夾裡合規的型別會紅(D01、N01、N02、G07);放在「主詞」那一邊,`Application.EventHandlers.Orders`、`Domain.Services.Pricing` 裡的型別整批沒被查(T03、N04)。修前兩種都重現得到(〈實測〉H1、H2)。
     - 同一形狀全部掃過,不只席位點名的三條:G04 的 `repo.Namespace == root.Namespace` 是兩個型別互比(倉儲介面要跟它的聚合根同一個命名空間),不是跟寫死的名字比,不改。
     - 例:`Shop.Api.Contracts.Orders.PlaceOrderRequest` → D01 過(修前紅);`Shop.Api.ContractsLegacy.FooRequest` → D01 紅;`Shop.Application.EventHandlers.Orders` 裡自己存檔的事件處理 → T03 紅(修前沒查到)。
     - 防再犯:測試擋產出裡出現不帶 OrBelow 的 `ResideInNamespace(`、擋不以 `(\.|$)` 收尾的命名空間樣式;資料檔檔頭寫了這條規矩。
   - **G03 認可變集合不看型別名字**(第三輪折入;`ArchitectureRules.cs` 的 `IsMutableCollection`):
     - 修前的判法是「型別或它實作的介面有 `ICollection<>` 或 `IDictionary<,>`,而且型別名不以 `ReadOnly`、`IReadOnly` 開頭」。`ImmutableArray<T>`、`ImmutableList<T>`、`ImmutableHashSet<T>`、`ImmutableDictionary<,>`、`ImmutableSortedSet<T>`、`FrozenSet<T>`、`FrozenDictionary<,>` 都實作了 `IList<T>`、`ISet<T>` 或 `IDictionary<,>`,名字又不是那個開頭,全被當成可變(〈實測〉J1);G03 不扣舊檔,誤紅的專案只能改程式或選 `ddd=lite`。
     - 修後依序判:①陣列一律算可變;②不是集合(字串、沒實作 `IEnumerable`)或沒有 `ICollection<>`、`IDictionary<,>` 這兩種合約的不算;③剩下的,型別本身是介面就算(`IList<>`、`ICollection<>`、`ISet<>`、`IDictionary<,>` 本來就是可變的合約;這半句真正管到的是自訂的子介面 `interface ILines : IList<string> { }`——它自己沒宣告任何修改成員,只看公開方法會漏。逐道改壞時第一次拿掉這半句沒有測試紅,因為那四個內建介面自己就有 `Add`、`Clear`;補了子介面這個成員之後才紅,J15),不是介面就看公開面有沒有就地修改的成員——回 `void` 或 `bool` 的公開 `Add`、`Remove`、`Clear`,或公開的索引子 setter。
     - 為什麼這樣分得開:不可變與唯讀的集合把修改用的介面成員做成明確實作(呼叫就丟例外),公開面沒有就地修改的方法;`ImmutableList<T>.Add` 回的是新的一份,不是 `void`。`ReadOnlyCollection`、`ReadOnlyDictionary` 也是這樣分出來的,不再靠名字。
     - 折入時先寫過一版多一道「實作了 `System.Collections.Immutable` 任何一個介面的不算」(比照 .NET 分析器 CA2227 認的那組介面),準備逐道改壞時發現沒有任何輸入分得出有沒有它:拿掉之後夾具上十一種不可變與唯讀的型別照樣不紅(實跑過,公開面那一道已經分得開),而且它會放過「實作了不可變介面、卻有公開 `void Add` 的自訂型別」,所以拿掉、只留公開面這一道。
     - 例:`public sealed record Tags(ImmutableArray<string> Items) : IValueObject;` → G03 過(修前紅);`List<string>`、`string[]`、`HashSet<int>`、`Dictionary<,>`、`IList<string>`、`ICollection<string>`、`ImmutableList<string>.Builder`、`ArraySegment<string>`、自訂的 `ILines : IList<string>` → G03 紅並逐一點名。失敗訊息的建議多一句「或 ImmutableArray 這類不可變集合」。
     - 殘留:自訂的集合型別若把修改用的方法全做成明確介面實作,這裡看不到(〈漏報〉);`Queue`、`Stack` 這類沒實作 `ICollection<>` 的本來就不在 G03 的範圍。換過方向的依據在〈依據來源〉與卷證 r3-intake.md〈先查世界〉;另一種做法(只列一張不可變型別的名單)列要人裁第 24 項。
   - **產出的三支 `.cs` 檔 using 寫在 namespace 那一行之後、命名空間一律帶 `global::`**(第三輪折入):
     - C# 找一個名字是由內往外一層一層找,每一層先看那個命名空間自己的成員、再看寫在那一層的 using。寫在檔頭的 using 屬於最外層,排在每一層外層命名空間的成員之後:測試專案的命名空間是 `<根>.Architecture.Tests`,根是 `Shop.Types` 時,`Types()` 這個靜態匯入的方法名會先被 `Shop` 底下的命名空間 `Types` 蓋掉(CS0118);根有一段叫 `Assert`、`System` 時,`Assert.True`、`System.Text…` 會先對到專案自己的命名空間(CS0234)。
     - 修法兩件一起:①三支檔都先寫 `namespace <根>.Architecture.Tests;`、using 接在後面(匯入的名字先於任何外層命名空間);②每一行 using 的命名空間與內文裡寫到的全名都帶 `global::`(根有一段叫 `System` 時,不帶的 `using System.Linq;` 自己就會指到 `Shop.System.Linq`)。
     - 例:`--root Shop.Types` 的產出修前編不過(21 行 CS0118),修後 26 過;專案自己有 `namespace Shop.Types;` 的檔,修後照樣編得過(〈實測〉J4、J5)。
     - 防再犯:測試擋產出裡出現寫在 namespace 之前的 using、不帶 `global::` 的 using、不帶 `global::` 的全名;資料檔檔頭寫了這條規矩。xunit v3 的換法第 4 點跟著改成換 `using global::ArchUnitNET.xUnit;` 那一行(重跑過,J14)。
   - **資料庫與網頁框架靠一份前綴清單認**(`Layers.cs` 的 `FrameworkNamespaces`,A05、A06 比命名空間、P02 比套件名都用它):Microsoft.EntityFrameworkCore、Microsoft.AspNetCore、Microsoft.Data.Sqlite、Microsoft.Data.SqlClient(以上四個是修訂版四就有的)、System.Data.SqlClient、Npgsql、MySql.Data、MySqlConnector、Oracle.ManagedDataAccess、MongoDB.Driver、Pomelo.EntityFrameworkCore、Dapper(以點號或結尾為界,`Dapperish` 不中)。A05、A06、P02 的規則文字講明認的是這份清單、專案用別家要自己補。
   - **專案參考是「只准清單內的、可以少」**:P02 准應用專案參考領域專案;P03 准基礎設施專案參考應用與領域專案。少參考不算違規(SDK 樣式的專案參考預設會傳遞,基礎設施只寫應用專案一樣編得過);多一條清單外的就紅。P02、P03 的規則文字照這個寫。
   - **讀專案檔的參考只比元素名字、分號列多個時逐個算**(第二輪折入;`ArchitectureRules.cs` 的 `References`):舊式專案檔的根元素帶 `xmlns`,照名字連 XML 命名空間一起比會一條都找不到,P01–P03 靜默全過;一條 `Include` 用分號列兩個專案時原本當成一個名字、對不上清單也不紅。改成比元素的本地名字、`Include` 用分號拆開逐個算(〈實測〉H4)。`Directory.Build.props`、`Directory.Build.targets` 與匯入檔加進來的參考這裡看不到(要讀就得解讀 MSBuild 的匯入與條件,等於在產出的測試裡寫一段 MSBuild);寫進〈漏報〉與採用文件。
   - **掃範圍目錄只走一次、會剪枝**(`Layers.cs` 的 `WalkScopes`,結果放靜態欄位 `ScopeFiles`,舊檔清單與專案檔規則都從它找):不進專案根的 `bin` 與 `obj`、`node_modules`、點開頭的目錄,不跟進連結目錄(.NET 的整棵樹走訪會跟進目錄連結,連結指回上層就繞圈)。
     - **`bin`、`obj` 只在專案根才剪**(第三輪折入,資源席實測):.NET SDK 預設排除的是專案根的 `bin/**`、`obj/**` 與點開頭的目錄;巢狀的 `Sub/bin`、`Sub/obj` 照編(〈實測〉J10)。修前走訪凡是叫 `bin`、`obj` 的目錄都不進去,新檔放在巢狀的這種目錄裡就不進新檔名單——partial 的新半邊放在那裡,清單上的舊半邊保住豁免、新半邊的違規不紅。改成「那一層目錄裡有 `.csproj` 才算專案根」,巢狀的照走。
     - `node_modules` 照舊一律不進去:網頁的 SDK 預設不編它,一般的 SDK 照編;但裡面動輒上萬支不相干的檔(第一輪資源席的 major 就是它),代價是一般專案放在 `node_modules` 裡的 `.cs` 這裡看不到(〈漏報〉,要人裁第 26 項)。
     - 這不是新機制的最小解:修前是兩處各自整棵走(舊檔清單的新檔集合一次、專案檔規則每條找專案檔時各一次),改成一處、只走一次。〈實測〉F8。
   - android 專屬的 `--usecase`、`--interfaces`、`--ui-state` 對 csharp 不收。
   - `--print test` 印的是整個測試專案的多支檔:專案檔、`Layers.cs`(含 `Anchors`)、`LegacyList.cs`(只有 new-only)、`ArchitectureRules.cs`。每支前面一行檔界標頭 `// ── 檔案:<路徑> ──`,存檔時照它拆開,那一行不存。
   - 層用組件名載入。規則要認的型別(full/outbox 是 9 個,其他組合照上面那一點少幾個)集中在 `Anchors` 用全名找:AggregateRoot、Entity、IValueObject、IDomainEvent、DomainException、IUnitOfWork、IMessagePublisher、IDomainEventHandler、基礎設施的 DependencyInjection。找不到時用到它的規則紅並點名。這等於把 C# DDD 範本的命名寫進目標架構,專案叫別的名字要手改 `Anchors`(要人裁第 2 項)。
   - 專案檔內容是猜的:TargetFramework 寫 net9.0;專案參考猜 `..\..\src\<根>.<層>\`;測試套件版本照範本。產出裡有註解叫人照方案實際樣子改(要人裁第 5 項)。
   - 預設節點名 `Systems/CSharp目標架構`。
   - 產生器照舊只印不寫。
   - 預覽裡架構測試那段的存放說明(具名函式 `_arch_tpl_test_where_csharp`)與產出專案檔開頭的註解都寫明:存完要 `dotnet sln add` 把測試專案加進方案檔,再跑一次 `dotnet test` 確認這個專案的測試數不是零;方案開了中央套件管理時拿掉套件參考上的 Version。
   - **產出是 xunit v2 的寫法,v3 不產、講明怎麼換**(第二輪折入):套件是 `xunit` 2.9.3 配 `TngTech.ArchUnitNET.xUnit`。方案統一掛 xunit v3 時,照原本的註解「刪掉重複那幾行」會留下 v2 版的 ArchUnitNET 擴充,它把 xunit v2 的 `Assert` 帶進來跟 v3 撞名,編不過(CS0433;〈實測〉H5)。產出專案檔的註解、預覽的存放說明、產出的節點都寫明:v3 要四處一起換——套件 `xunit` 換 `xunit.v3`、套件 `TngTech.ArchUnitNET.xUnit` 換 `TngTech.ArchUnitNET.xUnitV3`(同版號)、專案檔加 `OutputType` 設成 `Exe`、`ArchitectureRules.cs` 的 `using global::ArchUnitNET.xUnit;` 換 `using global::ArchUnitNET.xUnitV3;`(第三輪 using 改成帶 `global::`,這一行的字樣跟著改)。四處一起換在 xunit.v3 1.1.0 與 4.0.4 上各實跑過,26 支全過;第三輪改完 using 的寫法後用 1.1.0 重跑一次(〈實測〉J14)。
     - 不加 v3 開關的理由:多一個開關等於八種組合變十六種、每種都要 dotnet 實跑才算驗過,而要換的只有四行固定的字;最小解(只產 v2、註解講明四處)夠用。回頭條件在〈不做〉底下(2027-03-05 那條 xunit)。
   - **不加它的最小解為什麼不夠(機制 3,C# 資料檔與舊檔豁免)**:最小解是只出 `legacy=all`(不做舊檔豁免)。不夠:沒有豁免,既有專案一採用就全紅,只能整個不採用(〈為什麼〉第三點);而 ArchUnitNET 只認型別名、清單記的是檔案路徑,依檔案路徑豁免沒有現成的官方做法(RETIRE-IF 第一條就是等它出現)。ArchUnitNET 自己有另一種處理存量的做法 `FreezingArchRule`(把當下的違規存成清單、之後只報新增的),這份不採用,理由在〈依據來源〉與要人裁第 16 項。
4. **C# 舊檔豁免(資料檔裡的測試原文)**
   - 往上找 `.lumos/config.json` 定根;讀 `.lumos/arch-legacy.json` 的逐檔路徑。
   - **清單收哪些檔**(`_arch_tpl_legacy_file_csharp`):架構對齊會審的檔(含專案檔)加範圍內全部 `.cs`,路徑像測試的也收。理由:清單也給架構對齊審查用;而且 ArchUnitNET 讀編好的組件,範圍裡的 `.cs` 不分路徑都編在裡面,不收的話採用當天就被當新檔檢查。原草稿「只列非測試的 `.cs`」不採用。
   - 每支檔去掉註解、一般字串、逐字字串、原始字串、字元字面值之後,照大括號走一遍、抽命名空間與型別宣告,組型別全名(`LegacyList.cs` 的 `NamesIn`)。後三種字面值是原型補的:字元字面值的雙引號會吃掉同一行後面的宣告。
     - 巢狀的命名空間區塊累加前綴;並列的各算各的;檔案範圍的寫法(`namespace X;`)整支檔一個。例:`namespace Shop.Application { namespace Old { class ADto {} } class BDto {} } namespace Shop.Application.Other { class CDto {} }` → `Shop.Application.Old.ADto`、`Shop.Application.BDto`、`Shop.Application.Other.CDto`。
     - 泛型型別的名字帶個數尾巴(`class Weight<T>` 記成 `` Weight`1 ``),跟組件裡的名字一致;判舊檔時只去掉巢狀型別的 `+` 之後那段、不抹掉個數。所以同名不同泛型個數的兩個型別(`Weight<T>` 與 `Weight<T,TUnit>`)各算各的,不互搶豁免。
     - **巢狀型別記成「外層+內層」**(第二輪折入):型別宣告之後的第一個 `{` 是它的本體,裡面再宣告的型別記成 `外層+內層`(多層 `A+B+C`,外層是泛型照樣帶個數),跟組件裡巢狀型別的全名一致。修前巢狀型別記成頂層名:清單外的新檔 `Holder.cs` 裡有 `class Holder { class LegacyThing {} }`,新檔名單就多一個 `…Legacy.LegacyThing`,清單上真正的頂層 `LegacyThing` 被當成「新檔也宣告過」、失去豁免(〈實測〉H3)。判舊檔照舊只看最外層,所以新檔裡的巢狀型別跟著外層照查、清單上的檔裡的巢狀型別跟著外層豁免。
       - 型別宣告到它的 `{` 或 `;` 之間不會再有型別宣告,這段期間再看到的不收(`where T : class where U : struct` 的「class where」不是型別);沒有本體的宣告(`record A(int X);`)到分號為止。所以掃宣告的正規式多認一種分號。
       - 殘留:大括號對不起來、只有一個命名空間宣告的檔照第一輪的規則退回「整支檔都算那個命名空間」,這時看不出誰包誰,那支檔的巢狀型別仍記成頂層名(〈實務隱患〉誤報)。正規式多收的名字(`foreach (var record in xs)` 的 `in`)落在型別本體裡,現在記成巢狀名、不再是頂層名;落在頂層敘述的檔裡才會是頂層名。
       - 這條跟第一輪的泛型個數、命名空間大括號是同一類問題第三次出現(用正規式從原始碼猜組件裡的型別全名)。換成語法樹的方向查過、這一輪不換,理由與回頭條件在要人裁第 22 項。
     - **判不出來的檔不丟例外、逐檔收集**:有兩個以上命名空間宣告、而且大括號對不起來(典型是 `#if` 兩邊各開一個命名空間、共用一個收尾大括號;或兩個檔案範圍宣告、檔案範圍與區塊混用這種編不過的寫法)。只有一個命名空間宣告的檔大括號對不起來時(去字面值的正規式有沒涵蓋的寫法),退回「整支檔都算那個命名空間」。
     - 判不出來的檔由 L00 一次報完(只有 new-only 有這支):在舊檔清單上的講「拆開,或移出舊檔清單」,不在清單上的講「拆開」(它本來就不在清單上,叫人移出清單是做不到的事)。其他規則照常跑:那些檔裡的型別兩邊名單都不進,等於照新檔檢查。
     - **不加它(L00 這支測試)的最小解為什麼不夠**:最小解是判不出來就照新檔檢查、不另外報。不夠:清單上的舊檔會悄悄失去豁免,人看到的是一串不相干的規則紅,不知道原因是那支檔的寫法;修前更糟,是整個清單初始化丟例外、19 條一起紅,而且對不在清單上的檔叫人「移出舊檔清單」(〈實測〉F5)。
   - **逐字識別字的型別抽得到**(第三輪折入,邊界席):`class @event` 在組件裡的名字是 `event`,掃宣告的正規式原本不認 `@`、整個型別抽不到——清單上的這種型別不進舊型別名單、採用當天不受豁免。改成型別名前面可以有一個 `@`、不收進名字(〈實測〉J6)。命名空間宣告裡的 `@`(`namespace @event.X;`)沒有一起修:那支檔的命名空間抽不到,寫進〈拿不準〉、行為釘在 S21 的案例裡。
   - `delegate` 型別抽不到(已知缺口)。
   - 規則主詞加「不在舊檔清單上」的自訂條件;被相依對象照整層算。
   - 三個補丁:
     - 範圍內不在清單的檔宣告過同名型別,就不算舊。**只掃範圍目錄**:新的那半如果用 `Compile Include` 從範圍外編進來,補丁看不到,是一個沒補的後門(要人裁第 4 項)。範圍裡巢狀的 `bin`、`obj` 第三輪起照走(範圍 3 走訪那一點),放在 `node_modules`、點開頭的目錄與連結目錄底下的仍看不到。
     - 主詞是整層的規則式在 `legacy=new-only` 時加 `.WithoutRequiringPositiveResults()`(主詞被扣光不算失敗);主詞是某一類型別的規則式兩種模式都帶(範圍 3 的逐條表)。A00 防空轉,兩種模式都有。
     - 層定義用組件名載入,不用 `typeof`。
   - 清單檔不存在時用到清單的規則紅,訊息帶完整路徑。
   - **專案檔規則也看舊檔清單**(第一輪折入):清單本來就收專案檔(上面「清單收哪些檔」),架構對齊對清單上的檔也照鄰居審;P01–P03 在 `legacy=new-only` 時,那支專案檔列在舊檔清單上就跳過那一條,移出清單才查。`legacy=all` 不看清單。代價:new-only 剛採用時四支層專案檔都在清單上,P01–P03 等於還沒開,要把專案檔移出清單才開始查(〈實測〉F14 的 new-only 那幾次就是這樣全綠)。
   - 反射類規則 G03–G05 不扣舊檔(C3f 實測確認)。後果:有這類舊帳的專案採用當天 G 組就紅,只能選 `ddd=lite`(要人裁第 3 項)。
   - `.lumos/arch-legacy.json` 的格式與 `_arch_legacy_*` 一族都不改。這個檔各棧共用一份(讀它的那一邊不分棧);C# 產出的讀取只把其中的 `.cs` 轉成型別名、專案檔規則只查自己那幾支專案檔,別的棧的路徑放在同一個 `files` 裡不影響。採用時要併、不要整份覆蓋(範圍 1 預覽那一點;產出的節點正文也寫了)。
   - **改主意(new-only 改成 all)也只動自己那一棧**(第三輪折入,整合席):Android 採用文件原本寫「刪掉 `.lumos/arch-legacy.json`」;同一個 repo 的 C# 也在用這個檔時,整個刪掉會讓 C# 的清單讀取丟「找不到舊檔清單」、用到清單的規則全紅。產出的 C# 節點正文與 Android 採用文件都改成:只從 `files` 拿掉這一棧範圍目錄底下的路徑,別的棧的路徑留著;沒有別的棧在用才整個刪。
5. **文件與採用步驟**(原型沒做)
   - 新檔 `skills/lumos-project-notes/commands/target-arch-csharp-template.md`(新增)。入口照現有三份目標架構範本的慣例:`06-代碼審與推送.md` 的 `arch_targets` 那一列與 `SKILL.md` 加指到 C# 範本(現有三份都不在 INDEX.md;比照 `t_arch_target_android_template_linked_from_usage` 補一支同型測試 `t_arch_target_csharp_template_linked_from_usage`)。
   - 寫清楚 C# 特有的三步:照檔界標頭拆檔;方案已經用 `Directory.Build.props` 統一掛測試套件時刪掉專案檔裡重複的那幾行;專案的型別名跟 C# DDD 範本不同時改 `Anchors`。
   - 寫明:TargetFramework 與專案參考路徑是猜的,要照方案改。
   - 寫明:`--modules` 第一版只收 multi;四層放在同一個組件的專案這一版用不了。
   - 寫明(第一輪折入,以下八項):
     - 範圍一層給一個 `--scope`,四層都要給;層專案的專案檔要叫 `<根>.<層>.csproj`。專案目錄直接放在 repo 根(`Shop.Domain/`)這一版不支援,要嘛搬進 `src/` 這類上層目錄,要嘛手寫宣告與測試。
     - 測試專案存完要 `dotnet sln add` 加進方案檔,並在方案層級跑一次 `dotnet test`、看到這個專案的測試數不是零。沒加的話 `dotnet test` 回 0、一支都沒跑、也不報錯(〈實測〉F7)。
     - 方案開了中央套件管理(`Directory.Packages.props` 的 `ManagePackageVersionsCentrally`)時,拿掉產出專案檔裡套件參考的 Version、把版本寫進 `Directory.Packages.props`;不改會還原失敗 NU1008。
     - 測試專案放在 `tests/` 底下。消費專案有開「每支檔有家」時,放在 `src/` 底下的三支 `.cs` 提交會被擋(整合席實跑:`lumos home check --staged` 報 3 條;放 `tests/` 不擋。這次沒重跑,讀碼確認 `.cs` 在 `_NODEHOME_CODE_EXTS` 裡)。
     - 資料庫與網頁框架靠 `Layers.cs` 的 `FrameworkNamespaces` 清單認,專案用清單外的存取函式庫要自己補一個前綴。
     - 名字結尾類的規則在專案沒有那類型別時不會紅;專案的倉儲、控制器若不照範本命名,這幾條等於沒開,要改規則裡的名字。領域服務那條(N04)挑對象看的是命名空間(領域層的 `Services`)、事件處理看的是介面,放在別處或沒實作介面時同樣查不到。
     - `legacy=new-only` 時 L00 紅代表有檔的型別全名判不出來(一支檔兩個檔案範圍的命名空間、檔案範圍與區塊式混用,或 `#if` 兩邊各開一個命名空間宣告),照訊息拆檔。
     - `--events none` 是「沒有領域事件機制」。有領域事件但不走 outbox 的專案選 `--events outbox`,再自己拿掉 T02、T03 兩條規則與對應的測試(要人裁 17)。
   - 清單(`--print legacy`)收的不只專案檔:範圍內架構對齊會審的每支檔都收(不是文件副檔名、路徑不像測試的,例如 `.json` 以外的設定檔、圖片、前端的 `.js`),加全部 `.cs`。對 C# 的豁免只有 `.cs` 與專案檔有作用,其餘是給架構對齊審查用的。
   - 寫明(第二輪折入,以下五項):
     - 產出是 xunit v2 的寫法;方案用 xunit v3 時四處一起換(兩個套件、`OutputType`、一行 using),只刪重複的套件行會編不過。
     - `.lumos/arch-legacy.json` 各棧共用:同一個 repo 已經有這個檔(別的棧先採用過)就把新產的 `files` 併進去,不要整份覆蓋。
     - 規則裡的命名空間一律算它或它底下;子資料夾不用另外設定。
     - 專案檔規則只讀那一支專案檔:參考寫在 `Directory.Build.props`、`Directory.Build.targets` 或匯入檔裡的,P01–P03 看不到,要自己看。
     - `--node` 不能給 none(那是宣告裡「不套目標架構」的寫法)。
   - 寫明(第三輪折入,以下五項):
     - 改主意(new-only 改成 all):只從 `.lumos/arch-legacy.json` 的 `files` 拿掉 C# 範圍目錄底下的路徑,別的棧的路徑留著;沒有別的棧在用才整個刪。
     - G03 認的可變集合:陣列、可變的集合介面(`IList`、`ICollection`、`ISet`、`IDictionary`)、公開面有就地修改成員的型別;`ImmutableArray`、`FrozenSet`、`ReadOnlyCollection` 這類不算。自訂集合型別被誤判時怎麼看(看它有沒有公開的 `Add`、`Remove`、`Clear` 或索引子 setter)。
     - `Program.cs` 用頂層敘述時,裡面直接建基礎設施型別 A03 看不到;組裝根要自己看,或把那段搬進一個具名類別的方法。
     - 根命名空間或專案自己的命名空間可以有一段叫 `Types`、`Assert`、`System`(產出的 using 寫在 namespace 之後、帶 `global::`);自己往產出的檔裡加 using 或全名時照同樣的寫法。
     - 綁定測試閘的內建 C# 指令(`dotnet test --filter FullyQualifiedName~{method}`)在多了架構測試專案的方案上照常能用(對不到篩選的那個專案不算錯);專案自己把指令改成帶 `TreatNoTestsAsError` 的,要拿掉。
   - 另外五處同步(整合席三輪點出的;第四處是第二輪補的、第五處是第三輪補的,2026-12-08 都已先改):`skills/lumos-project-notes/commands/target-arch-android-template.md` 的「改主意怎麼做」裡「new-only 改成 all」那一句,從「刪掉 `.lumos/arch-legacy.json`」改成只拿掉這一棧的路徑(有測試釘著)。`docs/lumos-toolchain-knowledge/Systems/arch-alignment-lens.md` 裡講「Android 專案的目標節點…由產生器 `lumos arch-template android` 照六個開關組出」的兩處補上 C# 那一棧。其餘三處:`skills/lumos-project-notes/reference.md` 裡「`arch-template` 照開關組出 Android 目標架構節點與架構測試」改成各棧通用;`06-代碼審與推送.md` 同一列尾端「(Android 產生器的 `--legacy new-only` 會產)」改成兩個棧都會產;`commands/target-arch-ddd-template.md` 開頭加一句「C# 後端專案改用產生器,見 C# 範本」。
   - 寫明:節點存檔後跑 `lumos lint <節點>` 與 `lumos doctor`,看到「沒有有效 RULE 行」就是 summary 寫法錯。
   - 寫明:架構規則只用 RULE 行綁 `[test:]`,不升合約行。
   - 寫明:partial 的另一半寫在清單外,整個型別就不算舊,可能一次冒出舊半邊的違規。
   - 寫明:G03–G05 不豁免,有舊帳就選 `ddd=lite`。
   - 既有測試 `t_arch_template_android_doc_matches_switches` 原型已改成只取說明文字寫明 android 收的開關(主線還沒改;加 `--events` 後主線原斷言 `len(helped) == 6` 必紅)。
6. **圖譜** [noclause:寫回圖譜是文件工作,收工由 lumos lint 與 doctor 把關,沒有可綁測試的程式行為]
   - 新開 `Systems/csharp-arch-template`(管資料檔):
     - WHY:型別用全名錨定而不是 typeof。
     - PITFALL:主詞被扣光會紅。
     - PITFALL:partial 補丁只掃範圍目錄。
     - 一行回頭條件:產出的 C# 本機與 CI 都編不到。
   - `Systems/android-arch-template`:加 SEE,加一行 WHY(產生器按棧別查表,加一個棧等於加一列加一支資料檔)與一行 WHY(硬套防呆只看原始碼副檔名);第二輪折入再加一行 WHY(預覽講明舊檔清單各棧共用)與一行 PITFALL(`--node none`)。合計屬於本計劃的是三行 WHY、一行 PITFALL、SEE 裡的 C# 連結(2026-12-08 第三輪照那篇的摘要重數)。它的 `responsibility` 原本寫「產生器 lumos arch-template android 的設計脈絡」:產生器改成各棧共用後,用 `lumos set` 改成講各棧共用的產生器本體(編排者裁定列入範圍)。
   - 每支新檔的家:`scripts/templates/csharp-arch-target.md` 列進 `Systems/csharp-arch-template` 的 `about_code`(用 `lumos new system … --code`)。技能文件 `target-arch-csharp-template.md` 不掛家:「每支檔有家」只管 `_NODEHOME_CODE_EXTS` 裡的副檔名,`.md` 不在裡面;既有三份 `target-arch-*-template.md` 也沒有列在任何一篇 Systems 的 `about_code`(2026-12-08 在工作樹查過),比照。
   - `Systems/arch-alignment-lens`:講「Android 專案的目標節點由產生器組出」的兩處補上 C# 那一棧(範圍 5 的同步清單;第二輪已改)。這篇也是落點,`lands_in` 第三輪補上(架構對齊席)。
   - `Systems/csharp-arch-template` 第三輪多三行 PITFALL(G03 把不可變集合當成可變、根或專案的命名空間跟測試碼用到的名字同名時編不過、頂層敘述的 Program 看不到),走訪那一行的修法改成「只剪專案根的 bin、obj」。
   - 2026-12-08 已先做的:新開 `Systems/csharp-arch-template`、`Systems/android-arch-template` 的三行 WHY、一行 PITFALL、SEE 與 `responsibility`、`Systems/arch-alignment-lens` 的兩處。還沒做的:C# 採用文件與兩份技能文件的入口(範圍 5 落地時一起)。

## 不做

- **測試方法名樣式(原範圍 6)與內建 C# 測試指令(原範圍 7)不在這份**(2026-12-08 查證):
  - 方法名樣式沒有另一份計劃要等:主線的 `TEST_METHOD_RE` 已認得中段夾中文的方法名(第 2 層 `[[Projects/CSharp選擇點回指_計劃]]` 那批帶進來的;2026-12-08 在工作樹拿 `[Fact] public void A01_領域層不依賴其他層()` 實測比對得到)。
  - 內建指令歸 `[[Projects/CSharp綁定測試讀結果檔_計劃]]`(2026-12-08 第三輪查:`status: done`,已合進主線):主線 36b7ed6c5 的內建指令已經是 `dotnet test --filter FullyQualifiedName~{method}`,沒有尾巴的 `TreatNoTestsAsError`;閘改成讀結果檔判那一支有沒有跑到。
  - 產出的 RULE 行的 `[test:]` 不經綁定測試閘的波及計算(下面「不讓 bound-tests 的波及計算認 `arch_targets` 範圍」那一條),所以不用另外在消費專案跑一次閘來驗;架構測試由消費專案自己的 `dotnet test` 與 CI 跑。**多了架構測試專案不會讓內建指令假紅**(第三輪整合席提的 major,接上主線後已不成立;2026-12-08 照席位的四步在工作樹重跑,〈實測〉J7):方案裡有架構測試與單元測試兩個測試專案時,內建指令綁單元測試那一支 rc 0(對不到篩選的架構測試專案只印 No test matches),合約測試閘判 green;拿內建指令跑架構規則的測試名也 rc 0。會假紅的是舊尾巴 `-- RunConfiguration.TreatNoTestsAsError=true`(對照實跑 rc 1):消費專案若在自己的設定裡把指令覆寫成帶這個尾巴的,採用後要拿掉(範圍 5 寫進採用文件)。(沿革:第二輪這一句寫的是「主線現在的內建指令會假紅,等那份計劃合了尾巴才拿掉」,那是分支還沒接上主線時的現況。)
- **`--modules single` 第一版不出**(編排者裁定):專案參考與組件名是猜的,只有手改 6 行後跑過(〈實測〉C7),不手改沒有實測。csharp 給 `--modules single` 以 rc 2 擋下。
- 不讓 bound-tests 的波及計算認 `arch_targets` 範圍。對策:規則只用 RULE 行。
- 不產 xunit v3 版的測試專案:只產 v2,v3 的四處換法寫在產出的註解與採用文件(範圍 3)。
- 不解讀 `Directory.Build.props`、`Directory.Build.targets` 與匯入檔裡的參考(範圍 3 讀專案檔那一點)。
- 不把驗證夾具放成一棵 `.cs` 的樹(打成一支資料檔,理由在〈審計修正紀錄〉與要人裁第 20 項);dotnet 實跑不進預設的測試與 CI(要設 `LUMOS_ARCH_DOTNET`,回頭條件 2027-01-31 那條)。
- 不做 C# 的呼叫者反查(要引入 C# 解析,違反零依賴)。
- 不改同名方法兩邊都跑;文件教用類別全名。lint 收不收帶點號的 `[test:]` 沒驗。
- 不擴 `arch_targets` 欄位、不改舊檔清單格式、產生器不寫檔、舊檔清單採用後不重產。
- 不支援 NetArchTest 版產出;不出 F#、VB。
- 不處理型別全名判不出來的檔(`#if` 兩邊各開一個命名空間、共用收尾大括號這類):L00 紅並逐檔列出,由人拆檔。巢狀與並列的命名空間區塊判得出來,不在這條。
- 不支援層專案目錄直接放在 repo 根(範圍只有一段);不支援層專案不叫 `<根>.<層>.csproj` 的方案。兩種都在產生器擋下。
- 不支援「有領域事件但不走 outbox」當成一個選項(`events` 只有 outbox 與 none)。
- 產生器不防重產、產出不帶版本註記(主線 Android 那列就是這樣;回頭條件在下面)。預覽不截斷、舊檔清單照收非 `.cs` 的檔(跟 Android 那列一致,用 `--print <段名>` 取單段)。
- 不放行沒有 git 已追蹤檔的範圍。
- 不把 `Anchors` 的型別名、TargetFramework、專案參考路徑做成產生器參數。
- 反射類規則(G03–G05)第一版不豁免。P 組查的是專案檔,豁免看的是那支專案檔在不在舊檔清單上(範圍 4),不是型別。
- 不補 partial 補丁對範圍外 `Compile Include` 的後門;不抽 `delegate` 型別。
- 第三輪折入不做的四件:不把跟測試碼撞名的名字加進 `--root` 的保留字(改產出的寫法,範圍 1);G03 不列不可變型別的名單(改看公開面,範圍 3、要人裁第 24 項);頂層敘述的 `Program` 漏報不修(只寫進〈漏報〉);命名空間宣告裡的 `@` 不處理(範圍 4)。

- 不產 ast-grep 規則、不碰 `configs/ast-grep/`、不改共用自檢(架構規則是 ArchUnitNET 測試,不是規則包的告警;見檔頭)。

REVISIT:2027-01-31 跟 Systems/android-arch-template 那條同日一起看:工具鏈 CI 能不能裝 .NET SDK、把 LUMOS_ARCH_DOTNET=1 LUMOS_TEST_TIMEOUT=0 python3.14 scripts/test_lumos.py -k arch_template_csharp_fixture 排進去(夾具與情境表已在 repo,現在要人在裝了 SDK 的機器上手動設環境變數才跑)。
REVISIT:2027-03-05 查 ArchUnitNET 的 xunit v3 擴充(TngTech.ArchUnitNET.xUnitV3)與 xunit.v3 的現況,並看有沒有採用的專案回報方案用 xunit v3;有就在夾具上把四處換法重跑一次,手改的人多就補一個 v3 的產出(開關或自動偵測)並八種組合實跑。
REVISIT:2027-03-05 看有沒有採用的專案回報舊檔的型別名又判錯(巢狀、泛型、前處理指令這一類);有第四次就把 LegacyList 的型別名抽取換成語法樹(Microsoft.CodeAnalysis.CSharp),不再補正規式。
REVISIT:2027-03-05 查 ArchUnitNET 新版對「主詞為空」的預設行為與官方說法;行為變了就調整 .WithoutRequiringPositiveResults() 的產出。
REVISIT:2027-03-05 看有沒有專案因為 G03–G05 不豁免而只能選 ddd=lite;有就做「反射拿到的全名丟給同一支舊檔判定」並在範本複本驗。
REVISIT:2027-03-05 第一個採用的專案回報後,看有沒有踩到 partial 的 Compile Include 後門或 delegate 型別抽不到;有就補資料檔的掃描範圍與正規式。
REVISIT:2027-02-05 第一個 C# 消費專案採用時記下手改了 Anchors、專案檔幾行;超過 10 行或要改規則本體,就把型別名與路徑做成開關或參數。
REVISIT:2027-03-05 第一個採用的專案回報架構測試跑多久、範圍底下有幾支檔;測試階段超過 30 秒就量是載入組件慢還是掃目錄慢,再決定要不要動。
REVISIT:2027-03-05 看有沒有專案在採用後重跑 --print legacy 把畢業的檔放回清單,或想升級規則卻不知道手上的測試是哪一版產的;有就讓產生器在 .lumos/arch-legacy.json 已存在時警告、產出加一行資料檔版本註記。
REVISIT:2027-03-05 看有沒有層專案放在 repo 根、或有事件但不走 outbox 的 C# 專案要採用;有就各補一個做法並在範本複本驗。
REVISIT:2027-03-05 看第一個採用的專案有沒有名字結尾類規則空轉(專案沒有任何以 Repository、Controller、Policy、Service 結尾的型別);有就把那幾個名字做成 Layers.cs 裡的常數並在採用文件加一步核對。
REVISIT:2027-03-05 看有沒有四層放在同一個組件的 C# 專案要採用;有就另建單一組件小方案,補資料檔 modules=single 的兩塊、不手改產出跑到基線全綠,再把 single 加回 csharp 那列的選項。

## 實務隱患

- 已排除:金流:產生器只印規則筆記與架構測試原文,不碰任何收付款流程
- 已排除:對外送出:產生器不連網、不呼叫 dotnet,架構測試在消費專案自己的 CI 跑
- 已排除:不可逆:產生器只讀不寫,舊檔清單由人存檔並進版控
- **守衛面(碰得淺,不排除):** 不改任何既有的閘(推送前、回合結束、代碼審的判定都不動)。動到的守衛只有兩樣:①產生器多幾個擋下點,都是 rc 2——硬套防呆拒絕「範圍裡有別的棧的原始碼檔、卻沒有一支是這個棧的」(只看原始碼副檔名,資源檔、專案檔不算,所以純資源模組不會被誤擋);選項不在該棧開關表裡(csharp 的 `--modules single`);csharp 的範圍沒涵蓋四個層專案;csharp 的 `--root` 有保留字或太長。後兩樣只掛在 csharp 那列,Android 不受影響(測試有對照);②產出的 ArchUnitNET 測試是消費專案的架構守衛,它編不編得過、舊檔豁免會不會變成全豁免,工具鏈這邊預設的測試只比對文字、看不到;要設 `LUMOS_ARCH_DOTNET` 跑夾具測試的 dotnet 那一半才看得到(下面〈驗證深度〉與 REVISIT 2027-01-31)。動到的守衛第二輪多一樣:`--node none` 兩個棧都擋(rc 2)。
- **資料遷移/相容:**
  - android 輸出逐位元組不變,靠 `t_arch_template_android_output_unchanged`(小資料檔加手寫期望值)與兩次 320 份新舊比對(原型當時一次、兩輪折入之前;第二輪折入後補跑一次,〈實測〉H10)。第二輪折入刻意改了兩處 Android 看得到的:new-only 預覽的舊檔清單標頭多半句、`--node none` 擋下。
  - 舊檔清單各棧共用一個檔:第二個棧採用時要併不要蓋,靠預覽那一行與節點正文講,沒有機械防線(回頭條件 2027-03-05「產生器在清單檔已存在時警告」那條)。
  - 硬套防呆可能擋到拿純 Java 範圍來產的 android 使用者,所以副檔名含 `.java`(改壞 M12 釘著)。只有 `.kts` 或只有資源檔的範圍放行(S5)。
  - `--help` 多了 `--events`;對 android 給它會被參數檢查擋下。
- **併發:** 已排除。產生器唯讀;舊檔清單讀取在測試行程內。
- **外部呼叫:** 已排除。產生器不呼叫 dotnet;架構測試在專案自己的 CI 跑。
- **不可逆操作:** 已排除。產生器不寫檔。舊檔畢業會改清單檔,是既有機制且進 git。
- **誤報(多擋):**
  - 範本原本的測試設定已掛同一批套件時,照產出存檔可能重複掛套件;實跑是把原 `tests/` 移開才過的。
  - 專案型別名跟 C# DDD 範本不同時,用到 `Anchors` 的規則一採用就紅(訊息會點名)。
  - partial 補丁會讓「新檔擴充舊型別」整個型別失去豁免。這是刻意的。
  - G03–G05 不豁免。
  - 大括號對不起來、只有一個命名空間宣告的檔(`#if` 包住半個方法),裡面的巢狀型別記成頂層名:清單外這種檔的巢狀 `Foo` 仍會讓清單上同命名空間的頂層 `Foo` 失去豁免(偏嚴,不會少查)。大括號對得起來的檔第二輪已修。
  - 新檔那一邊正規式多收的名字若落在頂層(頂層敘述的檔裡的 `foreach (var record in xs)`),又剛好跟清單上某個頂層型別同名同命名空間,那個舊型別會被照查。
  - G03:自訂的集合型別只要公開面有回 `void` 或 `bool` 的 `Add`、`Remove`、`Clear` 或索引子 setter 就算可變,不管它實際上會不會丟例外(例:自己寫的唯讀包裝把 `Add` 做成公開方法、裡面丟 `NotSupportedException`)。偏嚴;這種型別改成明確介面實作就不算。第三輪之前靠名字開頭 `ReadOnly` 逃過的自訂型別(名字這樣取、實際上改得動)現在會紅,這是對的。
  - 泛型的倉儲介面(`IRepository<T>`)G04 一律報。這是刻意的(一個聚合根一個倉儲);用泛型倉儲的專案要選 `ddd=lite` 或改規則。
  - 違規很多時 ArchUnitNET 每條紅規則逐筆列出全部違規,輸出很長(資源席實測:領域層 1 萬個違反 D02 的型別,輸出 20,038 行、1.27MB,摘要行在最後)。`legacy=all` 的採用日或清單漏列時會遇到;在對話裡跑要把輸出導到檔案再看結尾。這是 ArchUnitNET 的行為,產出的測試不處理。
- **漏報(少擋):**
  - partial 的新半邊從範圍外 `Compile Include` 進來時漏掉。範本的 `arch-violations` 就是這樣編進去的;這次 25 種違反沒有 partial 所以沒踩到。
  - `delegate` 型別不在舊檔名單也不在新檔名單。
  - 硬套防呆對「完全沒有任何棧原始碼」的範圍不擋(只有 `.py`、只有資源檔):android 照印產出,跟主線現況相同;csharp 會被範圍涵蓋四層那道(S30)擋下。
  - 型別名抽取用正規式,可能多收不存在的名字;多收在清單那一邊,後果只是多豁免一個不存在的型別(多收在新檔那一邊是多擋,見〈誤報〉)。
  - 硬套防呆只看「有沒有一支對得上」:`.cs` 的範圍混進一支 `.java`,拿去跑 `arch-template android` 照樣 rc 0 印 Konsist 的產出(第二輪邊界席實跑;範圍 2)。
  - 專案檔規則只讀那一支專案檔:`Directory.Build.props`、`Directory.Build.targets`、匯入檔加進來的套件與專案參考,P01–P03 看不到。
  - 名字結尾類與「某一類型別」的規則不要求有對象(範圍 3 的逐條表):專案把那類型別取了別的名字、或放在別的命名空間,規則空轉不紅。
  - 資料庫與網頁框架只認清單上的前綴;清單外的存取函式庫漏掉,直到專案自己補。
  - 走訪不進去的目錄(第三輪照資源席的實測改對;〈實測〉J10):
    - 專案根的 `bin`、`obj` 與任何一層點開頭的目錄:.NET SDK 預設不編,走訪也不進去,兩邊一致。用 `Compile Include` 硬編進來的跟上面 partial 那條是同一個後門。
    - 巢狀的 `bin`、`obj`(`src/X/Sub/obj`):SDK 照編,第三輪起走訪照走,不再是洞。
    - `node_modules`:網頁的 SDK 不編、一般的 SDK 照編,走訪一律不進去。所以一般專案放在 `node_modules` 裡的新 `.cs`,走訪看不到——裡面若是 partial 的新半邊,清單上的舊半邊保住豁免。連結目錄同理。
    - 這幾種目錄裡**已經被 git 追蹤**的 `.cs`,產生器照樣收進舊檔清單(產生器看的是 git 已追蹤檔,不走目錄);清單上列著而走訪看不到的檔,對 C# 的豁免沒有作用(型別名抽取只讀走訪到的檔),只是清單裡多幾行。修訂版六那句「不進舊檔名單也不進新檔名單」「SDK 預設也不編這些目錄」兩個前提都不對,已改。
  - **頂層敘述的 `Program.cs` 看不到**(第三輪正確性席;〈實測〉J3):`Program.cs` 用頂層敘述、裡面直接建基礎設施型別(`new ShopDbContext(…)`)時 A03 不紅。查到的範圍:ArchUnitNET 0.13.5 載入後 `Program` 這個型別在,但頂層敘述編成的那支進入點方法的本體相依沒算進來——留不留 `partial class Program`、進入點同步或非同步都一樣;同一行放進控制器的方法就看得到。函式庫內部是哪一步略過的沒查到底(十分鐘內查不完;官方文件的已知限制只列了 Release 組態下的三種情形,沒有這一種)。組裝根是 API 層最容易越層的地方,採用文件要講(範圍 5)。
  - G03 看不到的可變集合:沒實作 `ICollection<>` 的(`Queue`、`Stack`、`ConcurrentBag`、非泛型的 `ArrayList`、`Span`);自訂型別把修改用的方法全做成明確介面實作的。前一類第三輪之前就是這樣。
  - 方案檔沒加測試專案時整份架構測試不跑、`dotnet test` 照樣回 0(〈實測〉F7);產生器只能在說明與註解裡講,擋不到。
- **驗證深度:**
  - 八種開關組合基線都編過跑過,「違反會紅」八種組合都驗過(2026-12-08,〈實測〉F13、F14;第二輪折入後在夾具上重跑,H11)。
  - 驗證夾具在 repo 裡(`governance/fixtures/csharp-ddd-template.json`,C# DDD 範本的原始碼快照 108 支檔),情境寫成 `t_arch_template_csharp_fixture_scenarios` 的資料表(第三輪後 32 列)。預設的測試只驗夾具展得開、每個情境的步驟套得上、產生器產得出來;dotnet 實跑那一半要設 `LUMOS_ARCH_DOTNET`,預設的測試與 CI 不跑(CI 沒有 .NET SDK)。所以資料檔改壞行為、文字斷言又沒釘到的地方,要有人手動跑那一半才看得到。
  - 資料檔的改壞,lumos 測試多半只能驗字樣與正規式(命名空間與型別抽取那段例外:測試把產出的正規式抽出來、在 Python 照同一個算法走,逐案比對全名);真正的行為證據是 dotnet 實跑,〈實測〉第四張表每組各有修前修後與對照。
  - 第三輪新加或改動的四個判斷(G03 認可變集合、using 的寫法、走訪剪哪些目錄、逐字識別字)各有夾具情境用 dotnet 實跑過(〈實測〉J12),也各自改壞過、實跑會紅(J15)。這一輪沒重跑的列在〈實測〉第六張表下面。
  - all 模式下主詞本來就空的情形實測過一種(沒有 `Domain.Services`,F1);逐條表裡其他幾條「可以空」的規則式靠測試驗寫法、沒有各自造一個空的專案去跑。
  - **規模**:範本複本只有 52 支 `.cs`。資源席在第一輪量過(修前的版本,這次沒重跑):1.2 萬個型別約 4 秒,6 萬個型別約 33 秒、記憶體約 1.25GB,舊檔清單大小不影響。這次量的是掃目錄那一段:範圍底下 24000 個不相干的檔加一條繞圈的連結,測試階段從 5 秒降到 396 毫秒(F8)。修完後另量了型別名抽取那一段(F16):2 萬個型別加一行 300 萬字的檔,測試階段 3 秒、記憶體多約 40MB。大型方案的整體耗時沒有採用者的實際數字,回頭條件在〈不做〉底下(2027-03-05 那條)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 產生器只讀不寫、`--print`、舊檔清單與畢業 | 既有設計 | [[Projects/Android目標架構開關與舊檔畢業_計劃]](原草稿作者讀過原文) |
| 主詞扣舊檔、被參照照全部算 | 同上 | [[Projects/Android目標架構開關與舊檔畢業_計劃]] |
| 25 條規則內容 | C# DDD 範本(C# 示範方案,README 與 `ArchitectureRules` 共 25 條,編號 A、T、G、D、N、P 六組出自該範本) | `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/README.md`(工作二十五用它的複本 `/private/tmp/claude-501/s/634972713162/scratchpad/w25/run/ddd`);不是 `[[Projects/DDD目標架構範本_計劃]]`(那篇是九條散文 RULE,沒有 25 條,也沒有這些編號) |
| 按棧別查表 | 最小解在產生器那一層 | `scripts/lumos`(讀碼);實測 2026-12-05:工作二十五原型 `-k arch_template` 191 過,改壞 M01–M07、M21–M36;2026-12-08 在 b8434b27a 重跑 204 過 0 紅 |
| 硬套防呆另開函式 | `_arch_tpl_scope_error` 只收字串 | `scripts/lumos` 的 `_arch_tpl_scope_error` 簽章;實測 2026-12-05:工作二十五報告第八節 1(報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w25/W25-report.md`) |
| 空範圍照擋 | `_arch_tpl_scopes` 既有行為與既有測試 | 實測 2026-12-05:工作二十五第八節 2,既有測試釘著「沒有已追蹤檔一律擋」 |
| `events` 控 T02、T03(第一輪折入後另控 G07 與 N02 的事件處理那半、G03 算不算領域事件) | P 組是專案檔參考;none 定義成沒有領域事件機制 | 實測 2026-12-05:工作二十五第八節 3,補丁資料檔的塊條件 |
| `Anchors` 全名錨定 | 產生器不知道專案有哪些型別 | 實測 2026-12-05:工作二十五 C5b,基礎設施層清空時 A03 報錨點型別找不到 |
| 主詞為空會紅與 `.WithoutRequiringPositiveResults()`、A00 | ArchUnitNET 0.11.0 起預設要求規則有命中(判法是結果筆數為零),`WithoutRequiringPositiveResults()` 關掉 | https://github.com/TNG/ArchUnitNET/pull/201 與 https://github.com/TNG/ArchUnitNET/releases/tag/0.11.0 (2026-12-08 查);實測 2026-12-05:原草稿 T6;實測 2026-12-08:〈實測〉F1 |
| 哪些規則不要求有對象(逐條) | 主詞是某一類型別的規則在乾淨專案上本來就可能沒有對象 | 實測 2026-12-08:〈實測〉F1(沒有 `Domain.Services` 時 N04 修前紅);正確性席 r1 報告 F1 |
| 名字比對要讓過泛型的個數尾巴 | 組件裡泛型型別的名字帶反引號加個數;ArchUnitNET 的名字比對比的是這個名字、正規式不錨定 | ArchUnitNET 0.13.5 原始碼 https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Loader/DomainResolver.cs 與 https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Domain/Extensions/NamingExtensions.cs (2026-12-08 查,細目在卷證 r1-intake.md〈先查世界〉);實測 2026-12-08:〈實測〉F4 |
| 命名空間照大括號算、判不出來逐檔報 | C# 的區塊命名空間可以巢狀與並列,檔案範圍的一支檔只能一個、不能跟區塊混用(CS8954、CS8955) | https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/namespace (2026-12-08 查);實測 2026-12-08:〈實測〉F5 |
| 專案參考「可以少、不可以多」 | SDK 樣式的專案參考預設會傳遞 | https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#disabletransitiveprojectreferences (2026-12-08 查);實測 2026-12-08:〈實測〉F6 |
| 走訪不跟連結、跳過專案根的 bin 與 obj、node_modules 與點開頭的目錄 | .NET 的整棵樹走訪會跟進目錄連結;SDK 預設不編專案根的 bin、obj 與點開頭的目錄(第三輪訂正:巢狀的 bin、obj 照編,見下面「走訪只剪專案根的 bin、obj」那一列),Web SDK 另排除 node_modules | https://github.com/dotnet/runtime/issues/52666 與 https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#defaultitemexcludes (2026-12-08 查);實測 2026-12-08:〈實測〉F8 |
| 測試專案要加進方案檔、中央套件管理 | 方案層級的 `dotnet test` 只跑方案裡的專案;中央套件管理下套件參考帶版本是 NU1008 | https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-vstest 與 https://learn.microsoft.com/en-us/nuget/reference/errors-and-warnings/nu1008 (2026-12-08 查;「方案裡沒有測試專案時回 0」文件沒有明文,是實跑的結果);實測 2026-12-08:〈實測〉F7 |
| 範圍要涵蓋四個層專案 | 產出的測試固定載入四個組件、固定找三支專案檔 | 實測 2026-12-08:〈實測〉F2;正確性席 F2、整合席 F3、邊界席 Finding 5 |
| 不採用 ArchUnitNET 的 `FreezingArchRule` | 它凍的是「當下的違規清單」、存成它自己的 JSON 或 XML;這份要的是依檔案路徑豁免,而且跟架構對齊共用同一份 `.lumos/arch-legacy.json`(畢業也是改這一份);自己寫的反射類與專案檔規則它凍不了 | https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Fluent/Freeze/FreezingArchRule.cs 與 https://github.com/TNG/ArchUnitNET/issues/531 (2026-12-08 查);沒有實跑過它,列要人裁第 16 項 |
| 清單收專案檔與全部 `.cs` | ArchUnitNET 讀編好的組件 | 實測 2026-12-05:工作二十五 C1,清單列 56 支(52 支 `.cs` 加 4 支專案檔)new-only 26 過 |
| 去註解正規式補三種 | 字元字面值的雙引號會吃掉同行宣告 | 實測 2026-12-05:工作二十五第八節 8,改壞 D10–D15 |
| ArchUnitNET 只報型別名 | 讀 IL | https://github.com/TNG/ArchUnitNET (專案首頁;沿用第 4 層調研;2026-12-08 重查,NetArchTest 也沒有依檔案路徑過濾的做法) |
| 借 baseline 做法處理存量 | 業界慣例 | [[Projects/Android目標架構開關與舊檔畢業_計劃]] 的 PRIOR-ART,沒重查 |
| RETIRE-IF 寫量法與撤除清單 | 設計審席位要求過 | 實測 2026-12-05:工作十六重讀設計審卷證,席位要求 RETIRE-IF 寫量法與撤除清單、回退列齊順序(那份修的是另一份計劃,這裡只借通用教訓) |
| 這份不適用規則包的規矩 | 地基定稿的規矩都掛在 `configs/ast-grep/` 底下地基計劃新開的 C# 規則包目錄 與共用自檢的 `--alert-pack` 上;這份的產物是 ArchUnitNET 測試與目標架構節點 | 地基計劃(「CSharp規則包地基與回合結束檢查_計劃」) 範圍 1、2;實測 2026-12-08:工作樹 `git status` 列出這份改到的檔(`scripts/lumos`、`scripts/test_lumos.py`、`scripts/templates/csharp-arch-target.md` 與圖譜三篇),沒有一支在 `configs/ast-grep/` 底下 |
| 三個機制的最小解 | 複製式做法被否決過;硬套現況不出聲;沒有豁免就全紅 | [[Systems/android-arch-template]] 的 WHY(不選「每個開關組合各放一份範本」;2026-12-07 讀原文);S5 預期值「主線現況是 rc 0 印 Kotlin」;〈為什麼〉第三點 |
| `--modules single` 第一版不出 | 編排者裁定(2026-12-07);不手改沒有實測 | 實測 2026-12-05:工作二十五 C7,手改 6 行專案參考與組件載入後基線 21 過,不手改沒跑;裁定檔 `/private/tmp/claude-501/s/775841488459/scratchpad/l4b/orchestrator-decisions.md`〈架構守衛〉 |
| 硬套防呆只看原始碼副檔名 | 編排者裁定(2026-12-07);照 `_arch_code_file` 會誤擋純資源模組 | 實測 2026-12-08:〈實測〉R3(改測試後 S5 九條紅,其中八條是「只有資源檔、專案檔、`.kts`、`.py` 的範圍被擋」) |
| 選項要在該棧的開關表裡 | argparse 的選項是各棧聯集,擋不到單一棧不收的選項 | 實測 2026-12-08:〈實測〉R3(csharp 給 `--modules single` 原型是 rc 0) |
| 補丁在現主線套得上、數字更新 | 重套重跑 | 實測 2026-12-08:〈實測〉R1–R7 |
| 命名空間比對用「它或它底下」 | ArchUnitNET 0.13.5 的 `ResideInNamespace` 是全名相等,另有 `ResideInNamespaceOrBelow`(相等或以「名字加點號」開頭);ArchUnit(Java)同樣分開:寫死的套件名只精確比,`..` 才含子套件 | https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Domain/Extensions/TypeExtensions.cs 、https://www.archunit.org/userguide/html/000_Index.html (2026-12-08 查);實測 2026-12-08:〈實測〉H1、H2 |
| 巢狀型別記成 `外層+內層` | .NET 的型別全名:巢狀型別用 `+` 接在外層後面,泛型帶反引號加個數 | https://learn.microsoft.com/en-us/dotnet/api/system.type.fullname (2026-12-08 查);實測 2026-12-08:〈實測〉H3(組件裡的名字是 `Shop.Domain.Legacy.Holder+LegacyThing`) |
| 只產 xunit v2、註解講 v3 四處換法 | xunit v3 的套件改名 `xunit.v3`、測試專案是可執行檔;ArchUnitNET 另出 `TngTech.ArchUnitNET.xUnitV3`(0.13.5 相依 xunit.v3.assert 1.1.0),命名空間 `ArchUnitNET.xUnitV3` | https://xunit.net/docs/getting-started/v3/migration 、https://api.nuget.org/v3-flatcontainer/tngtech.archunitnet.xunitv3/0.13.5/tngtech.archunitnet.xunitv3.nuspec (2026-12-08 查);實測 2026-12-08:〈實測〉H5 |
| 讀專案檔只比元素本地名字 | MSBuild 專案檔根元素的 `xmlns` 是選填(舊式專案檔有、SDK 樣式通常沒有);`Include` 可以用分號列多個 | https://learn.microsoft.com/en-us/visualstudio/msbuild/project-element-msbuild 、https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-items (2026-12-08 查);實測 2026-12-08:〈實測〉H4 |
| 舊檔清單各棧共用、採用時要併 | `.lumos/arch-legacy.json` 只有一個路徑常數、讀它的函式不分棧 | `scripts/lumos` 的 `_ARCH_LEGACY_REL` 與 `_arch_legacy_*` 一族(2026-12-08 讀碼);整合席第二輪在同一個 repo 先後採用兩個棧實跑 |
| 驗證夾具打成一支資料檔 | 本 repo 放樣本原始碼的既有慣例是 `configs/ast-grep/<包>/samples/` 加 `node_home.ignore`,那是規則包專用(風險分級與棧別題只豁免那個路徑);`scripts/templates/` 整目錄會裝進消費專案 | `scripts/lumos` 的 `_RULEPACK_SAMPLE_RE`、`_NODEHOME_CODE_EXTS`、`_VENDORED_TREE_DIRS`(2026-12-08 讀碼) |
| dotnet 實跑要設環境變數才跑 | 本 repo 既有先例:Android 那邊「機器上有 java 才實跑」的測試;這裡多一步要人明講,因為一輪要五分鐘、而且設了卻找不到 dotnet 要算紅 | `scripts/test_lumos.py` 的 `_arch_tpl_java_legacy_read`(2026-12-08 讀碼) |
| G03 認可變集合看公開面、不看名字 | 不可變與唯讀的集合把修改用的介面成員做成明確實作(呼叫丟 `NotSupportedException`),公開的 `Add` 回新的一份;`FrozenSet` 是「immutable, read-only」、沒有公開的 `Add`、`Remove`、`Clear`。.NET 分析器 CA2227 的做法是認一張寫死的名單(`IImmutable*` 介面、`ReadOnlyCollection` 等),這份不抄名單(名單會漏掉之後才出的型別與自訂型別) | https://learn.microsoft.com/en-us/dotnet/api/system.collections.immutable.immutablearray-1 、https://learn.microsoft.com/en-us/dotnet/api/system.collections.frozen.frozenset-1 、https://source.dot.net/Microsoft.CodeAnalysis.NetAnalyzers/Microsoft.CodeQuality.Analyzers/ApiDesignGuidelines/CollectionPropertiesShouldBeReadOnly.cs.html (2026-12-08 查;細目在卷證 r3-intake.md〈先查世界〉);實測 2026-12-08:〈實測〉J1、J2 |
| using 寫在 namespace 之後、命名空間帶 `global::` | C# 找名字是從所在的命名空間由內往外逐層找,每一層先看那個命名空間的成員、再看寫在那一層的 using;`global::` 一律從全域命名空間起算,不受同名的命名空間影響 | https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/language-specification/basic-concepts (7.8 Namespace and type names)、https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/namespace-alias-qualifier 、https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/using-directive (2026-12-08 查);實測 2026-12-08:〈實測〉J4、J5 |
| 走訪只剪專案根的 bin、obj | SDK 預設排除的是專案資料夾的 `./bin`、`./obj` 與專案資料夾裡點開頭的資料夾,不是任何一層同名的目錄 | https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#defaultitemexcludes (2026-12-08 重查);實測 2026-12-08:〈實測〉J10(`dotnet msbuild -getItem:Compile`) |
| 逐字識別字的型別名不帶 `@` | `@` 是讓關鍵字能當識別字用的前綴,不是名字的一部分 | https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/tokens/verbatim (2026-12-08 查);實測 2026-12-08:〈實測〉J6(修後的夾具情境清單上的 `@event` 受豁免,代表組件裡的名字是 `event`) |
| 頂層敘述的 `Program` 看不到,只寫進〈漏報〉 | ArchUnitNET 讀編好的組件;官方文件的已知限制只列 Release 組態下三種情形,沒有頂層敘述這一種,也沒查到同類的回報 | https://archunitnet.readthedocs.io/en/stable/limitations/debug_artifacts/ (2026-12-08 查);實測 2026-12-08:〈實測〉J3 |
| 多了架構測試專案不會讓內建綁定測試指令假紅 | 主線的內建指令已拿掉 `TreatNoTestsAsError` 的尾巴、閘改讀結果檔 | `scripts/lumos` 內建指令表的 csharp-xunit 那一列與 `_run_bound_tests`(2026-12-08 讀碼);[[Projects/CSharp綁定測試讀結果檔_計劃]](`status: done`);實測 2026-12-08:〈實測〉J7 |

## 舊否決比對

| 舊否決(出處) | 說什麼 | 本草稿 |
|---|---|---|
| Android 目標架構開關計劃 | 不擴 `arch_targets` 欄位 | 一致 |
| 同上 | 產生器只讀不寫;舊檔清單採用後不重產 | 一致;節點範本裡也寫了「舊檔清單不要重產」 |
| 同上 | 清單檔不存在讓測試紅 | 一致(C3g) |
| 架構對齊可宣告目標架構 | 代碼審只讀起點版宣告;畢業例外同分支生效 | 一致:不動 `_arch_targets_at`、`_arch_legacy_at` |
| `[[Issues/架構對齊席與棧別檢核題可能相反]]` d2(d1「架構對齊優先於棧別檢核題」已被 d2 取代) | 兩席相反時不挑邊,併成一則警告、讓衝突被看見 | 不牴觸:不改審查席 |
| `Systems/android-arch-template` PITFALL | 產出的測試在工具鏈 repo 編不到 | 同樣適用 C#,已列回頭條件;第二輪折入後有夾具測試可以在裝了 .NET SDK 的機器上實跑(預設不跑) |
| `_arch_tpl_scopes` 的既有測試 | 沒有已追蹤檔的範圍一律擋 | 原草稿牴觸(想放行),這一版改成照擋 |
| 零依賴家規 | 不採用新依賴 | 一致:C# 解析用正規式寫在產出的測試裡;ArchUnitNET 是消費專案的測試依賴 |

原草稿「`_SKELETON_RUN_CMD` 旁註解(尾巴不能省),提請翻案」那一列隨範圍 7 拿掉(內建指令的事歸 [[Projects/CSharp綁定測試讀結果檔_計劃]])。

2026-12-08 在工作樹(主線 b8434b27a 的圖譜)重敲:`lumos decisions Systems/android-arch-template` 回「無 decisions」;`lumos contracts Systems/android-arch-template` 回沒有登記合約;跟下面 2026-12-06 的結果相同。地基計劃〈不做〉與〈舊否決比對〉沒有一條講架構產生器或 `arch-template`(2026-12-07 讀定稿),不牴觸。

2026-12-06 在 c555d354e 的圖譜實查:`lumos rejections` 撈到 `Systems/android-arch-template` 的「不選:每個開關組合各放一份範本」——一致,這份照樣用開關資料檔加 frag 塊組出,不放每組開關一份的範本;`lumos decisions Systems/android-arch-template` 無決策紀錄;`lumos contracts` 查同一篇沒有登記合約。沒查出新的牴觸。

## 驗收條款

編號說明:S1–S13 沿用原草稿;原 S14–S18 不在這份(見〈不做〉第一點)。新條款從 S19 起編,免得跟工作二十五報告引用的舊編號混淆。

- [S1] [scope:1] 當以小資料檔加手寫期望值跑 `arch-template android` 時,四段輸出 應 與期望值逐位元組相同。 [test:t_arch_template_android_output_unchanged]
- [S2] [scope:1] 當跑 `arch-template csharp --root Shop --scope src/Shop.Domain --scope src/Shop.Application --scope src/Shop.Infrastructure --scope src/Shop.Api`(四層各一個範圍)並明給四個開關(`--modules multi --legacy all --ddd full --events outbox`)時,`--print node`、`--print targets`、`--print test` 三段 應 各以 rc 0 印出(`--legacy all` 沒有舊檔清單這一段),且測試段 應 不含 Kotlin 關鍵字;當不帶 `--print` 時 應 印四段預覽,舊檔清單那段標明不產;當不給 `--node` 時,節點名 應 是 `Systems/CSharp目標架構`。 [test:t_arch_template_csharp_basic]
- [S3] [scope:1] 當對 csharp 給 `--ui-state`、`--usecase` 或 `--interfaces` 時,應 以 rc 2 擋下並列出 csharp 收的開關;當對 android 給 `--events` 時 應 同樣擋下;當對 csharp 給 `--modules single` 時 應 以 rc 2 擋下並說 csharp 的 `--modules` 只收 multi,當對 android 給 `--modules single` 時 應 照收。 [test:t_arch_template_csharp_rejects_android_switches]
- [S4] [scope:3] 當對 8 組 csharp 開關組合逐一產出時,節點的規則數 應 等於測試段扣掉不對應規則的那幾支(A00,new-only 另有 L00)之後的測試方法數,且每條 RULE 的 `[test:]` 名 應 出現在測試段;資料檔 應 沒有 `modules=single` 的塊。 [test:t_arch_template_csharp_all_combos]
- [S5] [scope:2] 當 `arch-template android` 的範圍底下有 `.cs`、沒有 `.kt` 與 `.java` 時,應 以 rc 2 擋下並建議改用 csharp;當 `arch-template csharp` 的範圍底下有 `.kt`、沒有 `.cs` 時 應 擋下並建議改用 android;當範圍底下只有文件、只有資源檔(`.xml`、`.png`)、只有專案檔(`.csproj`、`.props`)、只有 `.kts` 或只有 `.py` 時,兩個棧的硬套防呆 應 都放行(csharp 走指令時另要給齊四層,那是 S30);當範圍是 `.java` 檔時 android 應 放行。 [test:t_arch_template_stack_scope_mismatch]
- [S6] [scope:4] 當 `--legacy new-only` 時,測試段每條交給 ArchUnitNET 的規則式 應 主詞帶「不在舊檔清單上」的條件、並帶 `.WithoutRequiringPositiveResults()`,且 應 多印 `LegacyList.cs` 與 L00;當 `--legacy all` 時測試段 應 完全不碰舊檔清單(沒有 `LegacyList`、沒有 L00);兩種模式 應 都有 A00。 [test:t_arch_template_csharp_legacy_shape]
- [S7] [scope:4] 當 `--print legacy` 且範圍含 `.cs` 檔時,清單 應 列出範圍內全部 `.cs`(含路徑像測試的)與架構對齊會審的每支檔(專案檔在內;不是文件副檔名、路徑不像測試的檔都算,不只專案檔);範圍內路徑像測試的 `.kt` 應 不被收進 C# 的清單(Kotlin 專屬的判法不套到 C#)。 [test:t_arch_template_csharp_legacy_modes]
- [S8] [scope:1] 當讀安裝清單時,`scripts/templates/csharp-arch-target.md` 應 在 `_VENDORED_TREE_FILES` 裡。 [test:t_arch_target_csharp_template_vendored]
- [S9] [scope:4] 當把 `--legacy new-only` 的產出存進 C# DDD 範本複本、清單列入全部既有檔時,架構測試 應 全綠;當再編入一支不在清單的違規檔時,對應規則 應 紅;當把那支檔列進清單時 應 回到全綠。 [manual:在裝了 .NET SDK 的機器跑 LUMOS_ARCH_DOTNET=s9 LUMOS_TEST_TIMEOUT=0 python3.14 scripts/test_lumos.py -k arch_template_csharp_fixture;夾具 governance/fixtures/csharp-ddd-template.json 展開、照文件步驟拆檔存檔後跑 dotnet test;輸出存進 Verification]
- [S10] [scope:4] 當 partial 類別只有舊的那半在清單上、違規在新的那半時,對應規則 應 紅;當兩半都列時 應 綠。 [manual:同 S9,環境變數的值換成 s10]
- [S11] [scope:4] 當移開 `.lumos/arch-legacy.json` 時,用到清單的規則 應 紅並印出清單檔完整路徑。 [manual:同 S9,環境變數的值換成 s11]
- [S12] [scope:5] 當文件列出 csharp 的開關時,它 應 與 `_ARCH_TPL_STACKS` 的 csharp 列一致。 [test:t_arch_template_csharp_doc_matches_switches]
- [S13] [scope:5] 當目標節點 summary 沒有有效 RULE 行時,`lumos doctor` 應 印出照鄰居審的警告(既有行為,主線既有測試已釘住,不另開)。 [test:t_arch_target_doctor_soft_warnings]
- [S19] [scope:1] 當資料檔的同名 frag 塊在某組開關下有兩塊同時成立、或資料檔用到的 frag 佔位字在某組開關下沒有任何一塊成立時,產生器 應 拒絕並說原因;當 frag 的名字帶數字、或 frag 的內文裡還有佔位字時,產生器 應 同樣拒絕;當把含 U+0085、U+2028、U+2029 的文字交給 `_csharp_str_lit` 時,它 應 把這三個字元跳脫成 `\uXXXX`。 [test:t_arch_template_csharp_data_file_guards]
- [S20] [scope:3] 當 `--events none` 時,產出 應 沒有 T02、T03、G07;當 `--ddd lite` 時 應 沒有 G01–G07;八組產出 應 都有 N03 與 P01–P03。 [test:t_arch_template_csharp_all_combos]
- [S21] [scope:4] 當清單上的檔含逐字字串、原始字串或字元字面值、而且同一行後面還有型別宣告時,那個型別 應 被抽到;當一支檔有巢狀或並列的命名空間區塊時,每個型別 應 各自算出正確的全名(巢狀累加前綴),泛型型別的名字 應 帶個數尾巴;當一支檔的型別全名判不出來(兩個以上命名空間宣告而且大括號對不起來)時,讀取 應 不丟例外、把那支檔收進判不出來的清單,L00 的訊息 應 依那支檔在不在舊檔清單上講不同的處置;當型別用逐字識別字宣告(`class @event`)時,抽出的名字 應 不帶 `@`。 [test:t_arch_template_csharp_legacy_shape]
- [S22] [scope:4] 當某一層一個型別都沒載到時,兩種舊檔模式的 A00 都 應 紅並點名那一層。 [manual:同 S9,環境變數的值換成 s22(情境表目前只有 all 那一次;new-only 那一次是第一輪 F13 的結果)]
- [S23] [scope:4] 當把 G03 的違反檔列進舊檔清單時,G03 應 照紅(反射類不豁免)。 [manual:同 S9,環境變數的值換成 s23]
- [S24] [scope:3] 當 `Anchors` 要找的型別在組件裡不存在時,用到它的規則 應 紅,訊息 應 點名型別全名並叫人改 `Layers.cs` 的 `Anchors`。 [manual:同 S9,環境變數的值換成 s24]
- [S25] [scope:3] 當以八種開關組合各產出並存進 C# DDD 範本複本時,基線 應 全綠。 [manual:同 S9,環境變數的值換成 base(八種組合各一次)]
- [S26] [scope:5] 當讀 C# 採用文件時,它 應 寫明拆檔、移開重複套件、改 `Anchors` 三個步驟,並 應 寫明 G03–G05 不豁免。 [test:t_arch_template_csharp_doc_adoption_steps]
- [S27] [scope:1] 當從指令列跑 `lumos arch-template csharp --root Shop` 加四層各一個 `--scope`(同 S2)而不給 `--node` 時,argparse 應 收下 csharp(位置參數的選項來自 `_ARCH_TPL_STACKS`)、以 rc 0 結束,宣告段的節點名 應 是 `Systems/CSharp目標架構`;當棧別不在 `_ARCH_TPL_STACKS` 時 應 以 rc 2 擋下。 [test:t_arch_template_csharp_basic]
- [S28] [scope:1] 當從指令列跑 `lumos arch-template android …` 而不給 `--node` 時,節點名 應 仍是 `Systems/Android目標架構`;當跑 `lumos arch-template --help` 時,位置參數 應 列出 android 與 csharp,用途說明 應 同時有 android 與 csharp 兩句用法、不含「目前只有 android」,每個開關旗標 應 寫明哪個棧收。 [test:t_arch_template_cli_stack_table]
- [S29] [scope:5] 當讀 `06-代碼審與推送.md` 的 `arch_targets` 那一列與 `skills/lumos-project-notes/SKILL.md` 時,它們 應 指到 `commands/target-arch-csharp-template.md`。 [test:t_arch_target_csharp_template_linked_from_usage]
- [S30] [scope:2] 當 `arch-template csharp` 給的範圍底下少了任何一支層專案檔(`<根>.Domain.csproj`、`<根>.Application.csproj`、`<根>.Infrastructure.csproj`、`<根>.Api.csproj`)時,應 以 rc 2 擋下、點名缺的那幾支並叫人一層一個 `--scope`(`--print legacy` 與預覽也擋);當同一支層專案檔在範圍底下有兩支時 應 擋下並說找到幾支;當四層之外多給範圍時 應 照收;當範圍只有一段時,csharp 應 擋下,訊息 應 先講一層一個 `--scope`(舉 `src/<根>.<層>` 為例)、再講專案目錄直接放在 repo 根這一版不支援;android 應 不受這道檢查影響(單一範圍照收)。 [test:t_arch_template_csharp_scope_layers]
- [S31] [scope:1] 當 csharp 的 `--root` 有任何一段是 C# 保留關鍵字時,應 以 rc 2 擋下並點名那個字;當 `--root` 超過 194 個字時 應 擋下並說上限;當 `--root` 的任何一段是 `__arglist`、`__makeref`、`__reftype`、`__refvalue` 時 應 同樣擋下並點名;當 android 的 `--root` 是 `com.class.string` 這類時 應 照舊收下。 [test:t_arch_template_csharp_basic]
- [S32] [scope:1] 當 `--node` 給空字串時,兩個棧 應 都以 rc 2 擋下,不靜默換成預設節點;當 `--node` 給 none(不分大小寫)時,兩個棧 應 都以 rc 2 擋下並說 none 在宣告裡是「不套目標架構」;當 `--node` 給 `Systems/none` 時 應 照收。 [test:t_arch_template_android_rejects_bad_input,t_arch_template_csharp_basic]
- [S33] [scope:3] 當印 csharp 的預覽時,架構測試那段的存放說明 應 寫明 `dotnet sln add` 與「確認測試數不是零」;產出專案檔的註解 應 寫明加進方案檔、中央套件管理時拿掉 Version。 [test:t_arch_template_csharp_basic]
- [S34] [scope:3] 當 `--ddd lite` 時,產出 應 不提 AggregateRoot、Entity、IValueObject;當 `--events none` 時,產出 應 不提 IDomainEvent、IDomainEventHandler、IMessagePublisher,節點的規則行 應 不講事件處理與 outbox;每組產出的 `Anchors` 定義的名字 應 剛好是那組規則用到的那幾個。 [test:t_arch_template_csharp_rule_shapes]
- [S35] [scope:3] 當規則比對名字結尾時,產出 應 一律經過 `NameEndsWith`、不直接用以名稱結尾的比對;`NameEndsWith("Request|Response|Dto")` 的樣式 應 比中 `` PagedResponse`1 `` 與 `OrderDto`、不中 `DtoFactory`。 [test:t_arch_template_csharp_rule_shapes]
- [S36] [scope:3] 當產出 P02、P03 時,專案參考 應 以差集比(只准清單內的、可以少),規則文字 應 講明可以少不可以多;框架前綴清單 應 比中 `Npgsql`、`Dapper`、`MongoDB.Driver` 這類、不中 `Dapperish`,A05、A06、P02 的規則文字 應 講明認的是清單、專案要自己補;當 `--legacy new-only` 時 P01–P03 應 在專案檔列在舊檔清單上時跳過,`--legacy all` 時 應 不看清單;讀專案檔參考的那段 應 只比元素的本地名字(不看 XML 命名空間)、把一條 `Include` 用分號拆開逐個算。 [test:t_arch_template_csharp_rule_shapes]
- [S37] [scope:3] 當產出各條規則時,主詞是某一類型別的規則式(T03、G01、G02、G06、G07、D01、N01、N02、N03 的 API 那條、N04)兩種舊檔模式 應 都帶 `.WithoutRequiringPositiveResults()`;主詞是整層的規則式(A01–A06、T01、T02、D02、N03 其餘三條)應 只在 `--legacy new-only` 帶;兩種模式 應 都有 A00。 [test:t_arch_template_csharp_rule_shapes]
- [S38] [scope:3] 當產出掃範圍目錄的程式時,它 應 不用會跟進連結的整棵樹走訪、應 跳過專案根(那一層放著 `.csproj`)的 `bin` 與 `obj`、`node_modules`、點開頭的目錄與連結目錄,巢狀的 `bin`、`obj` 應 照走,範圍 應 只走一次、專案檔規則與舊檔清單 應 都從那一份結果找。 [test:t_arch_template_csharp_legacy_shape]
- [S39] [scope:5] 當讀 C# 採用文件時,它 應 寫明範圍 5 第一輪折入的八項(四層各一個範圍與不支援 repo 根、加進方案檔並確認測試數不是零、中央套件管理、測試專案放 `tests/`、框架前綴清單自己補、名字結尾類規則會空轉、L00 紅怎麼處理、有事件不走 outbox 時選 outbox 再拿掉 T02 與 T03)。 [test:t_arch_template_csharp_doc_adoption_steps]
- [S40] [scope:4] 當把 `--legacy new-only` 的產出存進 C# DDD 範本複本、而且清單上的專案檔加了套件參考時,P01 應 綠,把那支專案檔移出清單後 應 紅;當清單上的泛型型別違規、清單外另有同名不同泛型個數的型別時,架構測試 應 全綠;當清單上的檔有巢狀加並列的命名空間時,架構測試 應 全綠,移出清單後 應 只紅對應那條;當有檔用 `#if` 包兩個命名空間宣告時,應 只有 L00 紅。 [manual:同 S9,環境變數的值換成 s40]
- [S41] [scope:3] 當把 `--legacy all` 的產出存進 C# DDD 範本複本、而且專案沒有 `Domain.Services` 命名空間時,架構測試 應 全綠;當有名字帶泛型參數的違規時,應 紅在對應規則;當基礎設施專案只參考應用專案時,P03 應 綠,應用專案多一條清單外的參考時 應 紅;當應用專案掛 Dapper 時,A06 與 P02 應 紅;當開關是 lite 加 none 而專案沒有值物件標記與事件型別時,架構測試 應 全綠。 [manual:同 S9,環境變數的值換成 s41]
- [S42] [scope:3] 當產出規則時,整份產出 應 不出現不帶 OrBelow 的 `ResideInNamespace(`,D01、N01、N02、N04、T03 寫死的命名空間 應 一律用 `ResideInNamespaceOrBelow`,用樣式比命名空間的 應 一律以 `(\.|$)` 收尾;G07 的樣式 應 比中 `Shop.Domain.Orders.Events`、`Shop.Domain.Orders.Events.V2`、`Shop.Domain.Sales.Orders.Events`,不中 `Shop.Domain.Events`、`Shop.Domain.Orders.EventsOld`。 [test:t_arch_template_csharp_rule_shapes]
- [S43] [scope:1] 當印不帶 `--print` 的預覽而且有舊檔清單那一段時,兩個棧的那一行存放說明 應 都講明這個檔各棧共用、已經有就併進去、不要整份覆蓋;csharp 產出的節點正文 應 也講各棧共用;當讀 csharp 產出的節點正文與 Android 採用文件裡「new-only 改成 all」那一句時,兩處 應 都寫只拿掉自己那一棧的路徑、別的棧的留著,不叫人刪掉整個檔。 [test:t_arch_template_android_output_unchanged,t_arch_template_csharp_legacy_modes]
- [S44] [scope:3] 當印 csharp 的產出時,專案檔的註解 應 寫明這份是 xunit v2 的寫法與 v3 要換的四處(`xunit.v3`、`TngTech.ArchUnitNET.xUnitV3`、`OutputType`、`using global::ArchUnitNET.xUnitV3;`)與不一起換會報的 CS0433,預覽的存放說明 應 講明是 xunit v2、v3 見專案檔註解;產出的套件與 using 應 是 v2 那一組。 [test:t_arch_template_csharp_basic]
- [S45] [scope:4] 當一支檔有巢狀型別時,抽出的全名 應 是 `外層+內層`(多層逐層接、泛型外層帶個數),不產生頂層的那個名字;當型別宣告帶兩條泛型約束(`where T : class where U : struct`)時,約束裡的字 應 不被當成型別;當沒有大括號的 record 後面接別的型別時,後面那個 應 不算它的巢狀;當檔的大括號對不起來而且只有一個命名空間宣告時,應 退回全部當頂層(已知殘留)。 [test:t_arch_template_csharp_legacy_shape]
- [S46] [scope:3] 當讀 repo 裡的驗證夾具時,它 應 展得開(108 支檔、四個層專案檔都在、不帶建置產物),八種開關組合在它上面 應 都產得出來、測試數等於基線過數、new-only 的舊檔清單是 56 支;情境表每一列的步驟 應 套得上夾具、期望紅的規則 應 是那組開關有的規則;當設了 `LUMOS_ARCH_DOTNET` 卻找不到 dotnet 時 應 紅;當夾具展開的前置步驟套不上時,應 丟例外而且不留暫存目錄。 [test:t_arch_template_csharp_fixture_scenarios]
- [S47] [scope:3] 當把產出存進夾具展開的專案、而且合規的型別放在子命名空間(`Api.Contracts.Orders`、`Api.Controllers.V1`、`Infrastructure.Persistence.Repositories`、`Application.EventHandlers.Orders`、`Domain.Services.Pricing`、`Domain.Orders.Events.V2`)時,架構測試 應 全綠;當子命名空間裡有違規(`EventHandlers.Orders` 裡自己存檔的事件處理、`Services.Pricing` 裡可變的類別)時 應 紅在 T03、N04,`Api.ContractsLegacy` 裡的 Request 應 紅在 D01;當清單外新檔的巢狀型別跟清單上的頂層舊型別同名時 應 全綠;當應用專案檔帶 `xmlns` 並掛 Dapper、基礎設施專案檔一條 `Include` 用分號列 Api 與 Domain 時,P02、P03 應 紅。 [manual:同 S9,環境變數的值換成 s42,s45,s36]
- [S48] [scope:3] 當產出 G03 時,可變集合的判法 應 不比型別名字首:陣列與本身是介面的集合合約 應 算可變,其餘 應 看公開面有沒有就地修改的成員(回 void 或 bool 的 `Add`、`Remove`、`Clear`,或索引子 setter);失敗訊息 應 提到可以改用不可變集合。 [test:t_arch_template_csharp_rule_shapes]
- [S49] [scope:3] 當產出測試專案的每支 `.cs` 檔時,using 應 都寫在 namespace 那一行之後,每一行 using 的命名空間與內文寫到的全名 應 都帶 `global::`;當 `--root` 是 `Types`、`Shop.Types`、`Acme.Assert`、`Shop.System` 這類跟測試碼用到的名字同名的根時,產生器 應 照收。 [test:t_arch_template_csharp_rule_shapes]
- [S50] [scope:3] 當把產出存進夾具展開的專案、而且領域層值物件的公開成員是 `ImmutableArray`、`FrozenSet`、`ReadOnlyCollection` 這類不可變或唯讀的集合時,G03 應 不紅;當公開成員是 `List`、陣列、`HashSet`、`Dictionary`、`IList`、`ICollection`、`ImmutableList<T>.Builder`、`ArraySegment`、自訂的 `IList` 子介面時,G03 應 紅並逐一點名;當專案自己有一個叫 `Shop.Types` 的命名空間時,架構測試 應 編得過;當 partial 的新半邊放在巢狀的 `obj` 目錄時,整個型別 應 不算舊;當清單上的舊型別用逐字識別字宣告時,它 應 照樣豁免。 [manual:同 S9,環境變數的值換成 s48,s49,s50,s21]
- [S51] [scope:3] 當把 csharp 產出的節點存進圖譜後跑 `lumos doctor` 時,它 應 不報正文裡舉例的命名空間「查無此符號」。 [test:t_arch_template_csharp_basic]
- [S52] [scope:3] 當專案的實體與聚合根基底型別是泛型(`Entity<TId>`、`AggregateRoot<TId>`)、而且 `Anchors` 寫成帶反引號加個數的全名時,合規的專案 應 全綠(合規的倉儲介面不被 G04 點名);當聚合根露出 `List`、持有別的聚合根、或有人替聚合內實體開倉儲時,G03、G04、G05 應 各自紅。 [test:t_arch_template_csharp_fixture_scenarios]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 小資料檔 | 逐位元組相同 | 工作二十五(實作前後都綠);另 320 份主線新舊比對(一次性):原型當時全同;第二輪折入後補跑是 288 份相同、32 份只差 `--legacy new-only` 預覽裡舊檔清單那一行(〈實測〉H10),四個 `--print` 段全同 |
| S2 | `csharp --root Shop` 加四層各一個 `--scope`、四個開關 | 三段各 rc 0 | 實測 2026-12-08:第一輪折入後 `t_arch_template_csharp_basic` 綠(修訂版四的單一範圍指令現在 rc 2,見 S30)。主線現況是 rc 2(argparse 不收 csharp) |
| S3 | `csharp … --ui-state single` | rc 2 | 工作二十五(當時改壞 M01–M07 是對舊實作做的,之後沒重跑);2026-12-08 第一輪折入後 `t_arch_template_csharp_rejects_android_switches` 綠 |
| S3 | `csharp … --modules single` | rc 2,訊息含「csharp 的 --modules 只收 multi」 | 實測 2026-12-08:改程式前 rc 0(紅),改後綠 |
| S4 | 8 組 | 規則數等於測試數扣掉 A00(new-only 再扣 L00);資料檔沒有 `modules=single` | 實測 2026-12-08:第一輪折入後重跑綠(公式改了) |
| S5 | `android --scope src/Shop.Domain`(有 `.cs`、`.csproj`、`.md`) | rc 2,建議 csharp | 工作二十五(當時的改壞 M08–M13 是對改成副檔名判斷之前的實作做的,之後沒重跑);2026-12-08 第一輪折入後 `t_arch_template_stack_scope_mismatch` 綠。主線現況是 rc 0 印 Kotlin |
| S5 | 兩個棧各對 `tools/gen`(只有 `.py`)、`mobile/res`(`.xml`、`.png`)、`infra/proj`(`.csproj`、`.props`)、`build/logic`(`.kts`):直接呼叫 `_arch_tpl_stack_mismatch` 只給那一個範圍;走指令時 android 單給那個範圍、csharp 給四層加那個範圍 | 防呆八種都回放行;指令八種都 rc 0 | 實測 2026-12-08:原型八種都 rc 2(紅),改後綠 |
| S6 | `--legacy new-only` | 每條規則式的主詞帶「不在舊檔清單上」、帶 `.WithoutRequiringPositiveResults()`;多 `LegacyList.cs` 與 L00;A00 兩種模式都有 | 實測 2026-12-08:第一輪折入後重跑綠;第一輪折入的逐道改壞(卷證 r1-intake.md 末段) |
| S7 | 範本四個範圍 | 56 支(52 支 `.cs` 加 4 支專案檔;範本只有這兩種檔,別的專案的清單還會有架構對齊會審的其他檔) | 工作二十五 C1。原草稿的「兩個範圍 38 支」沒重現同一組輸入,換掉 |
| S8 | 讀 `scripts/lumos` 的 `_VENDORED_TREE_FILES` | 含 `scripts/templates/csharp-arch-target.md` 一列 | 工作二十五原型;2026-12-08 重跑綠 |
| S9 | 56 支全列 | 27 過(25 條加 A00、L00);違反檔不列進清單時紅在對應規則(情境:清單外的新檔違反 D01 → D01 紅、26 過);同一種違反的檔列在清單上 → 27 過 | 實測 2026-12-08:〈實測〉F13、F14;夾具情境 `s9_violation_unlisted`、`s9_violation_listed`(第二輪 H11、第三輪 J12 都跑過) |
| S10 | partial 只列舊半 / 兩半都列 | 紅 G01、G02(25 過) / 27 過 | 實測 2026-12-08:夾具情境 `s10_partial_old_half_only`、`s10_partial_both_listed`(第二輪 H11、第三輪 J12 都跑過)。工作二十五 C4a 當時用的是另一支樣本、紅在 A04;夾具情境的舊半邊是一個帶公開 set 與公開方法的實體,所以整個型別不算舊之後紅的是 G02、G01 |
| S11 | 清單檔移開 | 用到清單的規則紅,訊息含「找不到舊檔清單 <完整路徑>」(紅哪幾條不釘) | 實測 2026-12-08:夾具情境 `s11_list_file_missing`(第二輪 H11、第三輪 J12 都跑過)。工作二十五 C3g 當時是 19 紅 7 過;之後多了 L00、P01–P03 也讀清單,紅與過的數字不同,情境只看訊息 |
| S12 | 文件開關表 | 與棧別表一致 | 2026-12-08 實跑綠;文件逐項改壞各自紅 |
| S13 | 節點沒有有效 RULE 行(含 summary 寫成 YAML 清單) | doctor 印「沒有有效 RULE 行…會照鄰居」 | 原草稿實測 T16;主線既有 `t_arch_target_doctor_soft_warnings` 斷言這一行,`t_arch_target_rules_shared_parser` 守反例(單行 summary 不准誤報) |
| S19 | frag 兩塊同時成立 / 用到的佔位字沒有成立的塊 | 拒絕 | 工作二十五;改壞 M17–M24、M34 |
| S19 | frag 名字 `TAIL2`;frag 內文是產生器的佔位字或另一個 frag 的佔位字 | 都拒絕(塊頭看不懂;內文裡還有佔位字) | 實測 2026-12-08:修前兩種都收下、佔位字原樣漏進產出;〈實測〉F12 |
| S19 | `_csharp_str_lit("a\u0085b\u2028c\u2029d")` | `"a\u0085b\u2028c\u2029d"`(三個字元都寫成跳脫) | 工作二十五;2026-12-08 重跑綠 |
| S20 | full/outbox | 25 條 | 工作二十五 C1;2026-12-08 R7 |
| S20 | lite/none | 16 條(少 G01–G07、T02、T03) | 工作二十五 C6;2026-12-08 R7 |
| S20 | full/none | 22 條(少 T02、T03、G07) | 實測 2026-12-08:〈實測〉F13(修訂版四是 23 條,G07 當時不看 `events`) |
| S20 | lite/outbox | 18 條(少 G01–G07) | 實測 2026-12-08:R5、R7 |
| S21 | 字元字面值與宣告同一行 | 抽得到 | 工作二十五;改壞 D10 第一輪沒紅,案例改成同一行後紅 |
| S21 | `namespace Shop.Application { namespace Old { class ADto {} } class BDto {} } namespace Shop.Application.Other { class CDto {} }` | `Shop.Application.Old.ADto`、`Shop.Application.BDto`、`Shop.Application.Other.CDto` | 實測 2026-12-08:這列是 dotnet 那邊的輸入(〈實測〉F5 的對照,移出清單後 D01 的訊息列出這三個全名);測試用同一個形狀的 `A`、`B`、`C.D` 案例,把產出的正規式抽出來在 Python 照同一個算法走 |
| S21 | `interface IMap<in TKey, out TValue>`;`class Order`、`class Order<T>`、`class Order<T, U>` | `` IMap`2 ``;`Order`、`` Order`1 ``、`` Order`2 `` 三個名字 | 實測 2026-12-08:同上;第一輪折入的逐道改壞(卷證 r1-intake.md 末段) |
| S21 | `#if A` `namespace X {` `#else` `namespace Y {` `#endif` `class C {} }` | 判不出來(不丟例外),L00 紅;在清單上的訊息含「移出舊檔清單」,不在清單上的不含 | 實測 2026-12-08:〈實測〉F5(修前 19 紅);測試用同形的 `One`、`Two` 案例驗「判不出來」 |
| S21 | `namespace A; public class @event { } public class Z { }` / `namespace A; class Outer { struct @struct<T> { } }` | `A.event`、`A.Z` / `A.Outer`、`` A.Outer+struct`1 `` | 實測 2026-12-08:修前只得到 `A.Z` / `A.Outer`;〈實測〉J6 |
| S21 | `namespace @event.X; class C { }`(命名空間宣告裡的逐字識別字) | `C`(命名空間抽不到;已知殘留,釘住現況) | 實測 2026-12-08 |
| S22 | 基礎設施層的定義改成對不到任何型別,`legacy=all` | A00 紅並點名基礎設施層;N03 也紅 | 實測 2026-12-08:〈實測〉F1(修前只有 N03 紅)。new-only 是工作二十五 C5b(A00 與 A03 紅),這次沒重跑 |
| S23 | G03 違反檔列進清單 | 照紅(G03 紅、26 過) | 工作二十五 C3f;夾具情境 `s23_g03_listed_still_red`(第二輪 H11、第三輪 J12 都跑過) |
| S24 | IUnitOfWork 改名 | 用到它的規則紅,訊息含「專案裡叫別的名字就改 Layers.cs 的 Anchors」(紅哪幾條不釘) | 實測 2026-12-08:夾具情境 `s24_anchor_renamed`(第二輪 H11、第三輪 J12 都跑過) |
| S25 | 八種組合 | 八種都 rc 0;all 是 26、23、19、17 過,new-only 是 27、24、20、18 過 | 實測 2026-12-08:〈實測〉F13(R7 的數字是折入前的) |
| S26 | 採用文件 | 三步驟都在 | 2026-12-08 實跑綠;文件逐項改壞各自紅 |
| S27 | 指令列 `csharp --root Shop` 加四層各一個 `--scope`,不給 `--node` | rc 0,宣告段節點名 `Systems/CSharp目標架構` | 工作二十五原型 `t_arch_template_csharp_basic` 的「指令列收 csharp,不給 --node 用 Systems/CSharp目標架構」那條斷言;主線現況 rc 2「at_stack 只收這幾個:android」(2026-12-06 實跑,`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w47/out/probe-arch-template-csharp-main.txt`) |
| S27 | 指令列棧別給 `swift` | rc 2,訊息「at_stack 只收這幾個:android, csharp」 | 實測 2026-12-08:在範本複本實跑(argparse 那層擋);原型的 `swift` 測試案例是直接呼叫函式 |
| S28 | 指令列 `android …` 不給 `--node` | 節點名 `Systems/Android目標架構` | 實測 2026-12-08:在只有一支 `.kt` 的臨時 repo 實跑 `--print targets`;第二輪折入補上測試 `t_arch_template_cli_stack_table` |
| S28 | `arch-template --help` | 列出 `{android,csharp}`;用途說明有 android 與 csharp 各一句用法、沒有「目前只有 android」;開關說明帶「android 收」「csharp 收」,`--modules` 那行另有「csharp 只收 multi」 | 實測 2026-12-08:實跑 `--help` 讀輸出;第二輪折入補上測試 `t_arch_template_cli_stack_table`(每個開關哪個棧收是從各棧實際收的開關算出來比的) |
| S29 | 06 那一列與 `SKILL.md` | 都提到 `target-arch-csharp-template.md` | 2026-12-08 實跑綠;文件逐項改壞各自紅 |
| S30 | `csharp --root Shop --scope src/Shop.Domain` | rc 2,訊息點名 `Shop.Application.csproj`、`Shop.Infrastructure.csproj`、`Shop.Api.csproj`,含「一層一個 --scope」 | 實測 2026-12-08:修前 rc 0(紅),修後綠;〈實測〉F2 |
| S30 | 四層都給,另加 `tools/gen` | rc 0,宣告多一條 `tools/gen/**` | 實測 2026-12-08 |
| S30 | 三層加 `infra/proj`(裡面只有 `Shop.Empty.csproj`) | rc 2,點名 `Shop.Api.csproj` | 實測 2026-12-08 |
| S30 | `csharp --scope Shop.Domain`(一段) | rc 2,訊息含「少於兩段」「repo 根」「不支援」、不含「模組或套件」 | 實測 2026-12-08:第一輪修前訊息是 Android 的說法;第三輪改了語序(下一列) |
| S30 | 四層都在 `src/` 底下,`csharp --scope src` | rc 2,訊息含「少於兩段」「一層一個 --scope」「src/<根>.<層>」,而且「一層一個 --scope」排在「repo 根」之前 | 實測 2026-12-08:修前訊息只講「這一版不支援專案目錄直接放在 repo 根;把各層專案放進 src 這類上層目錄…」;〈實測〉J9 |
| S30 | `android --scope app`(一段);android 給一個兩段的範圍 | 前者 rc 2,訊息含「一段的範圍太寬,寫到模組或套件那層」(不變;這條斷言在 `t_arch_template_android_rejects_bad_input`);後者 rc 0 | 實測 2026-12-08 |
| S31 | `--root class`、`--root Shop.string` | 擋下,「--root 有一段是保留字…「class」」「…「string」」(測試直接呼叫 `_arch_tpl_args_error` 看訊息;走指令是 rc 2) | 實測 2026-12-08:修前 rc 0;〈實測〉F11 |
| S31 | `--root` 195 個字 / 194 個字 | 擋下並說上限 194 / 照收(同上,直接呼叫);上限加上最長那個檔名的尾巴剛好 255 個位元組 | 實測 2026-12-08:修前 195 個字照收;dotnet 那邊「194 可、196 不可」是第二輪邊界席的實跑,這次沒重跑 |
| S31 | `--root __arglist`、`Shop.__makeref`、`__reftype`、`Shop.__refvalue.X` / `__arglistx`、`Shop.__foo` | 擋下並點名那個字 / 照收 | 實測 2026-12-08:修前四個都照收;編不過(CS1001)是第二輪邊界席的實跑 |
| S31 | android `--root com.class.string`、300 個字的 `--root` | 照收(不變) | 實測 2026-12-08 |
| S32 | 兩個棧各給 `--node ''` | rc 2 | 實測 2026-12-08:修前 rc 0 印預設節點;主線是 rc 2;〈實測〉F10 |
| S32 | 兩個棧各給 `--node none`(csharp 另試 `None`、`NONE`,三種 `--print` 與預覽)/ android 給 `--node Systems/none` | rc 2,訊息含「不套目標架構」 / rc 0,宣告的節點名是 `Systems/none` | 實測 2026-12-08:修前 `none` rc 0、宣告每條 `"node": "none"`;`None`、`NONE` 修前就 rc 2(讀宣告的函式擋),訊息沒講原因 |
| S33 | csharp 預覽 | 存放說明含「dotnet sln add」「測試數不是零」;專案檔註解含「dotnet sln add」「測試數不是零」「Directory.Packages.props」與其後的「Version」 | 實測 2026-12-08;為什麼要寫見〈實測〉F7 |
| S34 | lite/none 的產出 | 不含 `AggregateRoot`、`Entity`、`IValueObject`、`IDomainEvent`、`IDomainEventHandler`、`IMessagePublisher` | 實測 2026-12-08:修前 N02、N04 仍引用;〈實測〉F3 |
| S35 | `NameEndsWith("Request\|Response\|Dto")` 對 `` PagedResponse`1 ``、`OrderDto`、`DtoFactory` | 中、中、不中 | 實測 2026-12-08;dotnet 那邊是〈實測〉F4 |
| S36 | 前綴清單對 `Npgsql`、`Dapper`、`MongoDB.Driver`、`Dapperish` | 中、中、中、不中 | 實測 2026-12-08;dotnet 那邊是〈實測〉F6 |
| S36 | P03 的專案參考是 `{Shop.Application}`(少一條) / 多一條 `Shop.Api` | 過 / 紅 | 實測 2026-12-08:〈實測〉F6 |
| S36 | 應用專案檔根元素帶 `xmlns` 並掛 Dapper;基礎設施專案檔一條 `Include="..\Shop.Api\Shop.Api.csproj;..\Shop.Domain\Shop.Domain.csproj"` | P02、P03 紅,24 過 | 實測 2026-12-08:修前 26 過(兩條都漏);〈實測〉H4 |
| S37 | all 模式的產出 | T03、G01、G02、G06、G07、D01、N01(2 條)、N02(2 條)、N03 的 API 那條、N04 帶 `.WithoutRequiringPositiveResults()`;A01–A06、T01、T02、D02、N03 另三條不帶 | 實測 2026-12-08:修前 all 一條都不帶;〈實測〉F1 |
| S38 | 產出的 `Layers.cs`、`LegacyList.cs`、`ArchitectureRules.cs` | 整份沒有 `SearchOption.AllDirectories`;`WalkScopes` 判 `node_modules`、點開頭與 `ReparsePoint`;`bin`、`obj` 只在那一層有 `.csproj` 時才不進去(`((name == "bin" \|\| name == "obj") && projectRoot)`,各只出現一次) | 實測 2026-12-08;dotnet 那邊是〈實測〉F8(5 秒 → 396 毫秒)與 J10(巢狀 `obj` 裡的 partial 新半邊修前看不到) |
| S39 | 採用文件 | 八項都在 | 2026-12-08 實跑綠;文件逐項改壞各自紅 |
| S40 | 清單上的專案檔加套件參考 / 移出清單 | 27 過 / P01 紅 | 實測 2026-12-08:〈實測〉F6 |
| S40 | 清單上的 `Weight<T>` 違規、清單外有 `Weight<T,TUnit>` / 把舊檔移出清單 | 27 過 / G06 紅 | 實測 2026-12-08:〈實測〉F4 |
| S41 | all:沒有 `Domain.Services` | 26 過 | 實測 2026-12-08:〈實測〉F1 |
| S41 | all:五個帶泛型參數的違規 | D01、D02、G04、N01、N02 紅 | 實測 2026-12-08:〈實測〉F4 |
| S42 | G07 的樣式對 `Shop.Domain.Orders.Events`、`…Orders.Events.V2`、`Shop.Domain.Sales.Orders.Events` / `Shop.Domain.Events`、`…Orders.EventsOld`、`Shop.Domain.Orders`、`Shop.DomainX.Orders.Events` | 中、中、中 / 不中、不中、不中、不中 | 實測 2026-12-08(測試把樣式從產出抽出來逐案比) |
| S42 | full/outbox 的產出裡 D01、N01、N04、N02、T03 的命名空間 | `ResideInNamespaceOrBelow("Shop.Api.Contracts")`、`("Shop.Infrastructure.Persistence")`、`("Shop.Domain.Services")`、`("Shop.Api.Controllers")` 與 `("Shop.Application.EventHandlers")`、`("Shop.Application.EventHandlers")` | 實測 2026-12-08:修前都是 `ResideInNamespace(` |
| S43 | csharp 產出的節點正文「改主意(new-only 改成 all)」那一行;Android 採用文件「new-only 改成 all」那一句 | 前者含「只從 files 拿掉」「別的棧的路徑留著」「沒有別的棧用它時才刪」;後者含「只從」「拿掉」「各棧共用」「沒有別的棧」,而且不含「刪掉 `.lumos/arch-legacy.json`,」 | 實測 2026-12-08:修前節點正文沒有這一行、Android 文件寫的是「刪掉 `.lumos/arch-legacy.json`,用 `--legacy all` 重產架構測試」 |
| S43 | android、csharp 的 new-only 預覽 | 舊檔清單那一行是「存成 .lumos/arch-legacy.json(採用之後不要重產;這個檔各棧共用:已經有就把這一段的 files 併進去,不要整份覆蓋)」 | 實測 2026-12-08:修前是「…(採用之後不要重產)」;320 份比對裡不同的 32 份就是這一行(〈實測〉H10) |
| S44 | csharp 產出的專案檔註解 | 含「xunit v2」「xunit.v3」「TngTech.ArchUnitNET.xUnitV3」「OutputType」「using global::ArchUnitNET.xUnitV3;」「CS0433」 | 實測 2026-12-08;照這四處換在 xunit.v3 1.1.0 與 4.0.4 各 26 過(〈實測〉H5);第三輪 using 改成帶 `global::` 後用 1.1.0 重跑一次,26 過(J14) |
| S45 | `namespace N; class Outer<T> { class Inner { struct Deep<U, V> { } } enum Kind { A } } class After { }` | `` N.Outer`1 ``、`` N.Outer`1+Inner ``、`` N.Outer`1+Inner+Deep`2 ``、`` N.Outer`1+Kind ``、`N.After` | 實測 2026-12-08(Python 對照版逐案比;C# 那邊是〈實測〉H3) |
| S45 | `namespace Shop.Domain.Legacy; public sealed class Holder { private sealed class LegacyThing { } }` | `Shop.Domain.Legacy.Holder`、`Shop.Domain.Legacy.Holder+LegacyThing`(沒有 `Shop.Domain.Legacy.LegacyThing`) | 實測 2026-12-08:修前多一個頂層的 `…LegacyThing` |
| S45 | `namespace N; class Box<T, U> where T : class where U : struct { class Inner { } }` / `namespace N; public record A(int X); public class B { class C { } }` | `` N.Box`2 ``、`` N.Box`2+Inner `` / `N.A`、`N.B`、`N.B+C` | 實測 2026-12-08 |
| S45 | 大括號對不起來(`#if` 兩邊各開一個 `if (…) {`、共用收尾)、一個命名空間 `N`、類別 `X` 裡有巢狀 `Inner` | `N.X`、`N.Inner`(退回全部當頂層;已知殘留) | 實測 2026-12-08 |
| S46 | 夾具 | 108 支檔;八種組合的測試數 26、23、19、17(all)與 27、24、20、18(new-only);new-only 清單 56 支;故意違反樣本 25 個、編號等於 full/outbox 的 25 條;情境表 32 列 | 實測 2026-12-08;基線過數的來源是 S25(第一輪 F13 實跑) |
| S46 | 叫夾具展開做一個錨點不存在的換字步驟 | 丟 `AssertionError`;它建的那一個暫存目錄已經不在 | 實測 2026-12-08:修前留 1 個 `gctl-role-*`;〈實測〉J11 |
| S47 | 六個合規型別各放在子命名空間 | 26 過 | 實測 2026-12-08:修前 22 過、D01、G07、N01、N02 紅;〈實測〉H1 |
| S47 | 子命名空間裡的兩個違規加 `Api.ContractsLegacy.FooRequest` | T03、N04、D01 紅,23 過 | 實測 2026-12-08:修前只紅 D01、N02(T03、N04 沒查到,N02 是誤紅);〈實測〉H2 |
| S47 | new-only:清單上有頂層 `LegacyThing`(違反 G01、G02),清單外新檔 `Holder.cs` 有巢狀的同名型別 | 27 過 | 實測 2026-12-08:修前 25 過、G01、G02 紅;〈實測〉H3 |
| S48 | full 四種組合的 G03 測試原文 | 沒有 `Name.StartsWith(`;有 `if (type.IsArray)`、`type.IsInterface \|\|`、`method.Name == "set_Item"`、`method.Name == "Add"`/`"Remove"`/`"Clear"`、`method.ReturnType == typeof(void) \|\| method.ReturnType == typeof(bool)`;訊息含「ImmutableArray」 | 實測 2026-12-08:修前是 `!type.Name.StartsWith("ReadOnly"…)` |
| S49 | 八種組合產出的每支 `.cs`(all 兩支、new-only 三支) | 第一個 using 在 `namespace Shop.Architecture.Tests;` 那一行之後;每一行 using 的命名空間都以 `global::` 開頭;去掉註解與字串後沒有不帶 `global::` 的 `System.…`、`ArchUnitNET.…`、`Xunit.…`、`Shop.…` 全名 | 實測 2026-12-08:修前 using 在檔頭、不帶 `global::` |
| S49 | `--root` 給 `Types`、`Shop.Types`、`Acme.Assert`、`Shop.File`、`Shop.System`、`Xunit.Shop` | 參數檢查都照收 | 實測 2026-12-08;dotnet 那邊是〈實測〉J4(五個根名字修前編不過、修後 26 過) |
| S50 | all:值物件 `Tags(ImmutableArray<string> Items)` 與 `Tags2`(`ImmutableList`、`ImmutableHashSet`、`ImmutableDictionary`、`ImmutableSortedSet`、`FrozenSet`、`FrozenDictionary`、`IImmutableList`、`ReadOnlyCollection`、`ReadOnlyDictionary`、`IReadOnlyList`、`IReadOnlyDictionary`) | 26 過 | 實測 2026-12-08:修前 25 過、G03 紅;〈實測〉J1 |
| S50 | all:值物件 `Bad`(`List`、陣列、`HashSet`、`Dictionary`、`IList`、`ICollection`、`ImmutableList<string>.Builder`、`System.ArraySegment<string>`、自訂的 `ILines : IList<string>`) | G03 紅、25 過,訊息裡 `Shop.Domain.Adv.Bad.` 接九個成員名各出現 | 實測 2026-12-08;〈實測〉J2 |
| S50 | all:領域專案裡一支檔宣告 `namespace Shop.Types;` | 編得過;只紅 N03、25 過 | 實測 2026-12-08:修前編不過;〈實測〉J5 |
| S50 | new-only:清單上有 partial 的 `LegacyThing`(違反 G01、G02),清單外的新半邊放在 `src/Shop.Domain/Legacy/obj/LegacyThing.More.cs` | 紅 G01、G02,25 過(整個型別不算舊) | 實測 2026-12-08:修前 27 過(走訪不進 `obj`);〈實測〉J10 |
| S50 | new-only:清單上的舊型別宣告成 `class @event`(違反 G01、G02) | 27 過 | 實測 2026-12-08:修前紅 G01、G02;〈實測〉J6 |
| S51 | csharp 產出的節點存成 `Systems/CSharp目標架構.md` 後跑 `lumos doctor` / 同一篇補一句行內程式碼寫的 `Api.Contracts.Orders` | 沒有「查無此符號」那一行 / 有 | 實測 2026-12-08:修前報 `Api.Contracts.Orders`(repo 查無此符號);〈實測〉J8 |
| S52 | all:夾具的 `Entity`、`AggregateRoot` 改成泛型(`Order : AggregateRoot<Guid>`、`OrderLine : Entity<Guid>`),`Anchors` 兩個名字改成 `` AggregateRoot`1 ``、`` Entity`1 `` | 26 過 | 實測 2026-12-08:修前 25 過、G04 誤點合規的 `IOrderRepository`(來源:照採用文件實走的對照實驗,泛型與非泛型各一份同樣六處違規) |
| S52 | 同上,再加聚合根 `Invoice`(公開 `List<string> Notes`、私有欄位持有 `Order`)與 `IOrderLineRepository` | 紅 G03、G04、G05,23 過;G04 的訊息點 `IOrderLineRepository`、不點 `IOrderRepository` | 實測 2026-12-08:修前只紅 G04(25 過),G03、G05 靜默漏報 |
| S52 | all:領域層加一支抽象的實體基底 `AbsHolder : Entity`,私有欄位持有 `Payment` | 紅 G05,25 過 | 實測 2026-12-08:修前 G05 不紅(G05 跳過抽象類別、衍生類別又只看自己宣告的欄位;代碼審第一輪找問題席) |

## 回退

- **相依順序**:這份跟地基(第 4 層之 1)、資安(第 4 層之 2)、第 2 層都沒有程式相依,先撤後撤都可以;不依賴 `_RULEPACK_SAMPLE_RE`、`node_home.ignore` 的 `.cs`,也不依賴 `configs/ast-grep/` 底下地基計劃新開的 C# 規則包目錄。唯一的先後:`Systems/android-arch-template` 那篇兩邊共用,整份回退時它最後改回。
- **整份回退:以反向還原那個功能提交為主**(`git revert <功能提交>`,帳本提交一併還原)。功能提交把程式、資料檔、測試、圖譜、`governance/anchor-baseline.json` 放在一起,反向還原一次到位;還原後要重新 `anchor approve`(測試檔變了)。下面的清單是還原後拿來核對有沒有殘留用的,不是照著手改的步驟:
  - **反向還原會衝突的情形**(第三輪回滾席):「一次到位」只在功能提交是最後一個動這幾支檔的提交時成立。上線後只要有別的提交再改過 `scripts/lumos`、`scripts/test_lumos.py` 或 `governance/anchor-baseline.json`(每個改測試檔的功能提交都會改基準檔裡測試檔那一筆),`git revert` 就會在這幾支檔上衝突。處理:程式與測試的衝突照下面的清單逐項解(留下別人後來的改動、只拿掉本計劃加的);**基準檔不要信還原帶回的那一筆**(那是功能提交之前的雜湊,對不上現在的測試檔),以還原並解完衝突之後的測試檔現況重新 `anchor approve`。簽這一筆跟平常一樣要使用者當次的核可。
  - **兩本帳的追加行保留、不隨還原退掉**(第三輪回滾席):功能提交裡有 `docs/.canary-log.jsonl` 與 `docs/.governance-log.jsonl` 的追加行(這個功能的審查帳;這兩本帳只追加)。反向還原會把這些行當成功能的一部分一起退掉,帳上就看不出這個功能審過;之後有別的提交追加過的話還會衝突。處理:還原時這兩支檔保留現況(`git revert --no-commit <功能提交>` 之後對這兩支檔 `git checkout HEAD -- docs/.canary-log.jsonl docs/.governance-log.jsonl`,再提交),審查卷證目錄 `governance/review-reports/CSharp架構守衛/` 同樣留著。
  - `scripts/lumos`:產生器一族回到主線的樣子——沒有 `_ARCH_TPL_STACKS`、`_ARCH_TPL_CSHARP`、`_ARCH_TPL_FRAG_RE`、`_ARCH_TPL_NUM`、`_ARCH_TPL_CSHARP_LAYERS`、`_arch_tpl_stack_mismatch`、`_arch_tpl_scope_fit`、`_arch_tpl_layers_csharp`、`_arch_tpl_root_error`、`_arch_tpl_test_where`、`_arch_tpl_test_where_csharp`、`_arch_tpl_legacy_file_csharp`、`_csharp_str_lit`、`_arch_tpl_switch_flags`、`_arch_tpl_frag_error`、`_arch_tpl_inputs`;`_ARCH_TPL_SWITCHES`、`_ARCH_TPL_TEST_FUN_RE`、`_ARCH_TPL_ROOT_RE` 是獨立常數;`_arch_tpl_args_error`、`_arch_tpl_blocks`(沒有 frag 塊頭的解析)、`_arch_tpl_compose`、`_arch_tpl_scope_error`(沒有第二個參數)、`_arch_tpl_scopes`、`_arch_tpl_legacy`、`_arch_tpl_render`(沒有 `ROOT_RE` 佔位字與字串字面值欄)、`_arch_tpl_print_preview`(舊檔清單那一行沒有「各棧共用」半句)、`_arch_tpl_targets`(沒有 `--node none` 那道檢查)、`cmd_arch_template` 只吃 android;argparse 的 `at_stack` 選項是 `["android"]`、`--node` 預設是 `Systems/Android目標架構`,子指令說明、`--root` 與每個開關旗標的說明、用途說明、那句資料檔錯誤訊息都是原文;`_VENDORED_TREE_FILES` 沒有 C# 資料檔那一列。
  - 沒有 `scripts/templates/csharp-arch-target.md`、`skills/lumos-project-notes/commands/target-arch-csharp-template.md`、驗證夾具 `governance/fixtures/csharp-ddd-template.json`;`06-代碼審與推送.md` 的 `arch_targets` 那一列、`skills/lumos-project-notes/SKILL.md`、範圍 5 同步清單列的各處文件是原文(含 `commands/target-arch-android-template.md`:`--print legacy` 那一行與「new-only 改成 all」那一句都回到原句)。
  - `scripts/test_lumos.py`:沒有本計劃加的測試(工作樹現有 13 支:撤除清單那 10 支加 `t_arch_template_android_output_unchanged`、`t_arch_template_cli_stack_table`、`t_arch_template_csharp_fixture_scenarios`;範圍 5 落地後另有三支文件測試 `t_arch_target_csharp_template_linked_from_usage`、`t_arch_template_csharp_doc_matches_switches`、`t_arch_template_csharp_doc_adoption_steps`;代碼審第一輪再加 `t_arch_template_stack_guard_edges`,合計 17 支)與測試輔助(文件測試共用的 `_arch_doc_section`、`_arch_doc_switch_table`、常數 `_CSHARP_ARCH_DOC`——主線既有的 `t_arch_template_android_doc_matches_switches` 已改成呼叫 `_arch_doc_switch_table`,只撤輔助不還原那支測試會壞,要用 `git revert` 一起還原;泛型與抽象基底情境用的 `_ARCH_TPL_CS_GENERIC_PRE`、`_ARCH_TPL_CS_GENERIC_POST`、`_ARCH_TPL_CS_GENERIC_BAD`;`_ARCH_TPL_CS_*` 常數 18 個——`_ARCH_TPL_CS_CONVENTIONS` 在這支測試檔裡、不在 `scripts/lumos`——`_arch_tpl_cs_*` 函式 10 支、`_arch_tpl_fake_android_data`;2026-12-08 第三輪對主線 36b7ed6c5 用指令數的,指令與輸出在卷證 r3-repro.txt);`_arch_tpl_call` 沒有 `stack=` 參數;`t_arch_template_android_doc_matches_switches` 是原樣(主線斷言 `len(helped) == 6`);`t_arch_template_android_rejects_bad_input` 沒有 S30、S32 那三條斷言(S32 兩條、S30 對照一條)。
  - `governance/anchor-baseline.json` 回到還原前那一筆(反向還原會帶回;之後重新 `anchor approve`)。
  - 圖譜:沒有 `Systems/csharp-arch-template`;`Systems/android-arch-template` 沒有 SEE 裡的 C# 連結、三行 WHY(查表、防呆、舊檔清單各棧共用)與一行 PITFALL(`--node none`),`responsibility` 是原句;`Systems/arch-alignment-lens` 沒有那兩處指到 `[[Systems/csharp-arch-template]]` 的句子(留著的話連結指到已經不存在的節點)。
- **消費專案那一側會留一份資料檔**(第二輪回滾席):跑過 `lumos update` 的消費專案手上有一份 `scripts/templates/csharp-arch-target.md` 的複本。反向還原只改工具鏈 repo;退版後這支檔不在安裝清單上,`update` 只比對清單上有的檔、不會刪它,它在消費專案裡變成沒人管的孤檔。不影響執行(退版後沒有任何程式讀它)。處理:不自動刪(安裝清單沒有「刪除已撤檔」這個動作,為一支檔加是新機制);回退的公告裡寫一句「消費專案手動刪 `scripts/templates/csharp-arch-target.md`」,消費專案有開「每支檔有家」也不受影響(`.md` 不在它管的副檔名裡)。
- 第二輪折入後 Android 看得到的兩處(new-only 預覽多半句、`--node none` 擋下)跟著功能提交一起還原,還原後回到主線的字樣與行為。
- 已採用的專案手上的測試專案與舊檔清單是它自己的檔,不受影響、照常能跑(回滾席實測:新版產出的節點、宣告、舊檔清單交給主線版的 `lumos lint` 與 `lumos doctor` 都讀得懂)。
- 只想撤 C#、留按棧別查表:照 RETIRE-IF 的撤除清單做。那份清單 2026-12-08 在工作樹副本實做過一次(〈實測〉F9):撤完硬套防呆不再擋任何東西、它的測試要一起拿掉,這兩點寫在清單裡。

## 附錄

**A. 原型位置**
- 補丁:`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w25/w25-csharp-arch-guard.patch`(1519 行;基底 51b8c7b11。2026-12-08 在主線 b8434b27a 之上的工作樹 `git apply --3way` 套用 rc 0、沒有衝突,裁定的改動疊在上面)
- 工作二十五報告:`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w25/W25-report.md`(第八節 = 原草稿不成立或沒講清楚的 13 點,附錄 C 逐點列著落)。工作 N = 編排者第 N 次派工的原型實驗,產物在 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w<N>/`;工作十六 = 重讀另一份計劃的設計審卷證(`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w16/`)。
- C# DDD 範本:`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/`(.NET 9 示範方案,含 README、`arch-violations/` 與原本的 `tests/`;不是 git repo、沒有版本號)。
- 代號:M01–M36 = 產生器(`scripts/lumos`)改壞、D01–D22 = 資料檔改壞,合計 58 道,見 `mut.out`;V-<規則> = C# DDD 範本 `arch-violations/` 裡故意違反那條規則的樣本(例:V-A03、V-N03);C1–C7 = 工作二十五在範本複本的實跑步驟(報告第五節)。
- 實跑輸出:`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w25/out/`(129 個檔)
- 改壞:`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w25/mut.py`、`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w25/mut.out`
- 原草稿附錄 A 的手寫 `LegacyList.cs` 由資料檔裡的版本取代;差別是去註解正規式多三種。
- 2026-12-08 的輸出:`/private/tmp/claude-501/s/775841488459/scratchpad/l4arch/`(三個子集的輸出 `k-arch_template.out`、`k-arch_target.out`、`k-arch.out`;dotnet 八種組合在 `dotnet/`;改測試、改程式、組這份稿的腳本 `edit_tests.py`、`edit_code.py`、`mk_plan.py`)。

**B. 對主線的對照(主線 = b8434b27a;工作樹已套原型,下面「主線已有/沒有」講的是沒套補丁的主線)**
- 2026-12-08 第三輪折入時工作樹已接上主線 36b7ed6c5。b8434b27a 到 36b7ed6c5 之間主線沒有動產生器這一族(`_arch_tpl_*`、`cmd_arch_template`)與 Android 資料檔,下面的對照照舊成立;這段期間跟這份有關的主線變動只有一件:內建的 C# 綁定測試指令拿掉了尾巴(〈不做〉第一點)。
- 主線已有:`_ARCH_TPL_ANDROID`、`_ARCH_TPL_SWITCHES`、`_ARCH_TPL_TEST_FUN_RE`、`_ARCH_TPL_ROOT_RE`、`_arch_tpl_blocks`、`_arch_tpl_fill`、`_arch_tpl_compose`、`_arch_tpl_scope_error(scope)`、`_arch_tpl_test_path`、`_arch_tpl_args_error`、`_arch_tpl_scopes`、`_arch_tpl_konsist_test`、`_arch_tpl_legacy_file`、`_arch_tpl_legacy`、`_arch_tpl_print_preview`、`_kotlin_str_lit`、`_arch_tpl_render`、`cmd_arch_template`(`node` 預設寫死 `Systems/Android目標架構`)、`_arch_code_file`、`_VENDORED_TREE_FILES`;argparse 的 `arch-template` 段也寫死兩處:`at_stack` 的 `choices=["android"]`、`--node` 的 `default="Systems/Android目標架構"`(派發一律傳 `node=args.at_node`)。
- 主線沒有、原型新增(`scripts/lumos`):`_ARCH_TPL_STACKS`、`_ARCH_TPL_CSHARP`、`_ARCH_TPL_FRAG_RE`、`_ARCH_TPL_NUM`、`_arch_tpl_stack_mismatch`、`_arch_tpl_legacy_file_csharp`、`_csharp_str_lit`、`_arch_tpl_switch_flags`、`_arch_tpl_frag_error`、`_arch_tpl_inputs`;第一輪折入再加 `_ARCH_TPL_CS_LAYERS`、`_arch_tpl_layers_csharp`、`_arch_tpl_scope_fit`、`_arch_tpl_root_error`、`_arch_tpl_test_where`、`_arch_tpl_test_where_csharp`。`_ARCH_TPL_CS_CONVENTIONS` 是測試檔 `scripts/test_lumos.py` 裡的常數(修訂版四誤列在這裡)。
- 原草稿說要改名或加參數的 `_arch_tpl_konsist_test`、`_arch_tpl_test_path`:原型沒改名,留給 android 那列用。
- 細項:「主線已有」那 20 個名字在主線 `scripts/lumos` 各有一個定義(`cmd_arch_template` 的簽章是 `node="Systems/Android目標架構"`);「主線沒有」那幾個名字主線零筆(修訂版四查的是其中 7 個)。`_arch_code_file` 是「不是測試路徑、有副檔名、不在 `_PITFALL_DIFF_SKIP_EXT`」。`_arch_tpl_scopes` 對沒有已追蹤檔的範圍回「底下沒有任何 git 已追蹤的檔」。主線 `_VENDORED_TREE_FILES` 只有 `scripts/templates/android-arch-target.md` 一列。
- 測試:主線已有 `t_arch_target_doctor_soft_warnings`、`t_arch_target_rules_shared_parser`、`t_arch_target_android_template_linked_from_usage`、`t_arch_template_android_doc_matches_switches`(主線斷言 `len(doc) == 6 and len(helped) == 6`)、`t_arch_template_android_rejects_bad_input`(比對「剛好一支」)。本計劃的條款一共綁 18 支測試(2026-12-08 第三輪用指令數的):2 支是主線既有的(`t_arch_target_doctor_soft_warnings`、`t_arch_template_android_rejects_bad_input`),16 支是新的——工作樹已有 13 支(原型帶的 7 支 C# 加 `t_arch_template_android_output_unchanged`、`t_arch_template_stack_scope_mismatch`,第一輪折入加 `t_arch_template_csharp_scope_layers`、`t_arch_template_csharp_rule_shapes`,第二輪折入加 `t_arch_template_cli_stack_table`、`t_arch_template_csharp_fixture_scenarios`);還沒寫的 3 支是 `t_arch_template_csharp_doc_matches_switches`、`t_arch_template_csharp_doc_adoption_steps`、`t_arch_target_csharp_template_linked_from_usage`(文件那半,範圍 5 落地時寫)。
- 文件:`06-代碼審與推送.md` 的 `arch_targets` 那一列與 `skills/lumos-project-notes/SKILL.md` 都指到現有三份範本(`target-arch-ddd-template.md`、`target-arch-android-template.md`、前端那份),`INDEX.md` 沒有;`commands/` 底下沒有 `target-arch-csharp-template.md`。
- 圖譜:`Systems/android-arch-template` 在(有稿裡引的 WHY 與 PITFALL、`REVISIT:2027-01-31`);`Systems/csharp-arch-template` 2026-12-08 在工作樹新開;`Issues/架構對齊席與棧別檢核題可能相反`、`Projects/DDD目標架構範本_計劃`、`Projects/CSharp選擇點回指_計劃` 都在。
- 跟地基實作中的改動有沒有撞:地基的工作樹沒改 `scripts/lumos`、沒改 `skills/lumos-project-notes/` 底下任何檔(2026-12-07 `git status`);兩邊共同會改的只有 `scripts/test_lumos.py`。

**C. 工作二十五第八節 13 點的著落**

| 點 | 改草稿哪一句 | 改成什麼 |
|---|---|---|
| 1 | 範圍 2 標題「硬套防呆(`_arch_tpl_scope_error`)」 | 另開 `_arch_tpl_stack_mismatch`,在算出範圍底下的檔之後叫 |
| 2 | 範圍 2「範圍是空的或還不存在 → 放行」;S5 後半「範圍為空目錄時應放行」 | 照既有行為擋;S5 改驗「只有文件的範圍放行」。列要人裁第 1 項 |
| 3 | 範圍 3「`--events outbox\|none`:控制 P 組」 | `events` 控 T02、T03;P01–P03 與 N03 掛 `modules=multi`。新增 S20 |
| 4 | 範圍 4「層定義用組件名載入,不用 `typeof`」 | 補寫 9 個型別集中在 `Anchors` 用全名找;新增 S24。列要人裁第 2 項 |
| 5 | 範圍 3「`--print test` 印整個測試專案的多支檔」 | 補寫專案檔內容是猜的;範圍 5 加「移開重複套件」步驟;實務隱患加一條。列要人裁第 5 項 |
| 6 | S7「清單應只列範圍內非測試的 `.cs` 路徑」;預期值「38 支」 | 列全部 `.cs` 加專案檔;預期值換成四個範圍 56 支 |
| 7 | 範圍 4 第一個補丁;實務隱患 partial 那條 | 補寫「只掃範圍目錄」與 `Compile Include` 後門;加回頭條件。列要人裁第 4 項 |
| 8 | 範圍 4「每支檔去註解與字串後抽…」;附錄 A 的正規式 | 補逐字字串、原始字串、字元字面值;寫明 `delegate` 抽不到;新增 S21 |
| 9 | 〈不做〉「反射類規則…不豁免(沒實測怎麼接)」 | 改成實測確認(C3f)並寫後果;新增 S23 與回頭條件。列要人裁第 3 項 |
| 10 | S1「任一組合法開關…與改動前逐位元組相同」;實務隱患「加一支新舊輸出比對」 | 改成小資料檔加手寫期望值;320 份比對列為一次性證據 |
| 11 | 範圍 1 欄位清單;範圍 3 | 補 frag 塊、`ROOT_RE`、預設節點名 `Systems/CSharp目標架構`;新增 S19。節點名列要人裁第 6 項 |
| 12 | 範圍 1「android 的輸出逐位元組不變」 | 補一句唯一變動的 Android 錯誤訊息。列要人裁第 7 項 |
| 13 | 範圍 3 `--modules single` | 原補寫「專案參考與組件名是猜的、S25 要求不手改重跑」;2026-12-08 照編排者裁定改成第一版不出 |

**D. 沒做、沒查到**
- 範圍 5 與 S12、S26、S29、S39 沒有原型(2026-12-08 設計審後直接實作,三支文件測試已寫);S13 綁主線既有測試;S28 的 android 預設節點與 `--help` 字樣沒有原型測試(`--help` 的 modules 那行 2026-12-08 在 S3 的測試裡驗了「csharp 只收 multi」);第二輪折入補上了 `t_arch_template_cli_stack_table`。
- 工作二十五的 58 道改壞(M01–M36、D01–D22)與 320 份 Android 新舊比對沒重跑;裁定改到的兩處(防呆、選項檢查)只各做了「先紅後綠」。第一輪折入新加的檢查另外逐道改壞了 42 道(〈實測〉F15;代號跟工作二十五的 M、D 重複,指的是 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/mut.py` 裡那一份)。
- 25 種違反第一輪折入後八種組合都重跑了(〈實測〉F14);partial(S10)、清單檔移開(S11)、G03 違反檔列進清單(S23)、Anchors 改名(S24)沒重跑,是工作二十五在 51b8c7b11 的結果或推定。
- 整合席的「測試專案放 `src/` 底下會被每支檔有家擋」(i6)這次沒重跑,照席位的實跑結果寫進範圍 5。
- ArchUnitNET 的 `FreezingArchRule` 只讀了官方文件,沒有實跑。
- 回滾席比過的 Android 輸出(七組開關、錯誤訊息、範圍放行)第一輪折入後沒有再跟主線逐一比;靠 `t_arch_template_android_output_unchanged` 與既有 Android 測試照綠。第二輪折入後補跑了 320 份(〈實測〉H10),錯誤訊息與範圍放行那幾組沒有另外逐一比(回滾席第二輪比過 59 組錯誤路徑全同,那是折入前)。
- C# 畢業流程(舊檔改到符合後從清單移除)沒實跑。
- 範本原 `tests/` 留著時重複掛套件會怎樣沒測。
- 產出的 RULE 行綁的測試用內建指令跑不跑得到:第三輪驗了(〈實測〉J7)。主線的內建指令現在是 `dotnet test --filter FullyQualifiedName~{method}`(沒有尾巴),在有架構測試與單元測試兩個測試專案的方案上,綁單元測試那一支 rc 0、合約測試閘判 green,拿它跑一條架構規則的測試名也 rc 0。這一行原本寫的是帶尾巴的舊指令、「沒驗」。
- 工作二十五的範本複本 `/private/tmp/claude-501/s/634972713162/scratchpad/w25/run/ddd` 只在舊暫存區還有(重開機會清);要重建複本從 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/` 起(2026-12-08 的 R7 就是這樣重建的)。第二輪折入後不必再靠暫存區:範本的原始碼快照在 repo 的 `governance/fixtures/csharp-ddd-template.json`,`t_arch_template_csharp_fixture_scenarios` 會把它展開(本檔其他地方寫的暫存區路徑只是當時的出處,重跑一律從夾具起)。
- 第二輪折入沒重跑的:`--root` 194 個字可、196 個字不可的 dotnet 實跑(照邊界席的結果收,另用算式核對);`namespace __arglist.Api;` 編不過(照邊界席);同一個 repo 先後採用兩個棧的實跑(照整合席,這次只驗了預覽文字);partial 新舊各半、清單檔移開、G03 違反檔列進清單、Anchors 改名這四段第一輪沒重跑的,這次在夾具上都跑了(H11)。
- 第三輪折入沒重跑的:25 種違反乘八種組合的全量(只在 all/full/outbox 各跑一次,J13);Android 輸出 320 份新舊比對;大檔的時間與記憶體;xunit.v3 4.0.4 的換法(只重跑 1.1.0,J14);`--root` 撞名只實跑了五個名字(`Types`、`Shop.Types`、`Acme.Classes`、`Acme.Assert`、`Shop.System`),`Interfaces`、`Attributes`、`File`、`Xunit` 這些照同一個機制推、沒各自編譯。頂層敘述那條的原因只查到「進入點方法的本體相依沒算進來」,沒讀 ArchUnitNET 的原始碼確認是哪一步。
- 整合席第三輪自報的副作用(它在臨時專案跑過 `lumos init --force --no-pull`,會把全域的掛鉤與設定同步到使用者家目錄)這次沒有去比對家目錄的內容有沒有變,交編排者。
- 改到 `scripts/test_lumos.py`,`anchor approve` 沒處理(編排者做)。

**E. 首輪前掃(2026-12-08)改掉的六句**

| 位置 | 改前 | 改後 | 讀到什麼 |
|---|---|---|---|
| S2 | 指令只寫 `--root` 與 `--scope`、說「印出四段」 | 明給四個開關;三段各 rc 0,預覽才是四段 | `_arch_tpl_args_error` 少給開關就 rc 2;`--legacy all` 時 `--print legacy` 也是 rc 2 |
| S7 | 「當棧是 android 時收檔規則應不變」 | 「路徑像測試的 `.kt` 不被收進 C# 的清單」 | 綁的測試 `t_arch_template_csharp_legacy_modes` 沒有跑 android;它驗的是 Kotlin 的判法沒套到 C# |
| S19、範圍 1 | 「同名 frag 沒有任何一塊成立就拒絕」 | 「資料檔用到的佔位字沒有任何一塊成立才拒絕」 | `_arch_tpl_compose` 只在填佔位字時發現表外名字;沒被用到的 frag 名字不查 |
| S19、範圍 1 | 「範圍路徑含 U+0085 等字元時字面值要跳脫」 | 「交給 `_csharp_str_lit` 時要跳脫」 | 這三個字元在 `_arch_tpl_scope_error` 就以「有控制字元」擋下(2026-12-08 實跑三個都擋) |
| 範圍 3、依據來源 | 「編號 A/G/T/N/P」 | 「A、T、G、D、N、P 六組」 | 資料檔 25 條 RULE 的 `[test:]` 名有 D01、D02;範本 README 也有 D 組 |

| S28 | 「`--help` 的說明不含『六個開關』」 | 「用途說明同時有 android 與 csharp 兩句用法、不含『目前只有 android』」 | 實跑 `--help`:用途說明裡 Android 那句仍是「問人六個開關」(對 Android 是對的);拿掉的只是子指令那一行說明裡的「照訪談的六個開關」 |

另:S20 綁的 `t_arch_template_csharp_all_combos` 原本只照公式數條數,數不出「少的是不是 T02、T03」;2026-12-08 補了逐組比對規則編號的斷言(〈實測〉R6)。

## 要人裁

1. **沒有已追蹤檔的範圍要不要放行(第八節 2)。** 建議不放行。既有測試釘著「一律擋」,放行等於翻既有行為;新專案先建第一支檔並 `git add` 再跑產生器,成本很低。
2. **`Anchors` 的型別名(最多 9 個,第一輪折入後按開關只列用得到的)要不要做成參數(第八節 4)。** 建議第一版不做:9 個參數會讓指令很難用,而且還沒有第二個命名風格的樣本。靠訊息點名加文件步驟,由 2027-02-05 那條回頭條件看實際手改量。
3. **G03–G05 第一版要不要接舊檔豁免(第八節 9)。** 建議不接、文件明寫「有舊帳選 `ddd=lite`」。接法看起來不難,但沒做、沒驗;沒驗的豁免比沒有豁免危險(可能變成全豁免)。
4. **partial 補丁的 `Compile Include` 後門(第八節 7)。** 建議第一版記成 PITFALL 不補。要補得讀專案檔的編譯項目,等於在產出的測試裡再寫一段 MSBuild 解析。
5. **專案檔內容用猜的(第八節 5、13)。** 建議維持猜測加註解加文件步驟,不加參數。single 那一半已照裁定不出。
6. **C# 預設節點名 `Systems/CSharp目標架構`(第八節 11)。** 建議照用,跟 Android 那篇對稱。
7. **那句 Android 錯誤訊息改成通用說法(第八節 12)。** 建議接受。只有改資料檔的人看得到,四段輸出不含它。
8. **開關維持四個。** 已裁(編排者 2026-12-07):`modules=single` 第一版不出。`events` 的意義已經改正。
9. **舊檔清單收專案檔與路徑像測試的 `.cs`(第八節 6)。** 建議照原型。請設計審確認跟 Android 那列的教訓是同一件事。
10. **條款編號從 S19 起跳。** 建議落地時看條款 lint 要不要連號;要的話重編,附新舊對照。
11. **跟別份計劃的先後(2026-12-08 第三輪照現況改寫)。** 已經沒有先後問題:方法名樣式在主線;內建指令那半的 `[[Projects/CSharp綁定測試讀結果檔_計劃]]` 已合進主線(`status: done`),內建指令沒有 `TreatNoTestsAsError` 尾巴了。第三輪整合席擔心的「採用後原有的綁定測試被判假紅」在接上主線的工作樹重跑不成立(〈實測〉J7)。採用文件要寫的從「還沒驗」改成「內建指令照常能用;自己把指令覆寫成帶那個尾巴的專案要拿掉」(範圍 5)。這一項不用裁,留著是為了交代第 11 項原本的建議已經過時。
12. **硬套防呆的「程式檔」怎麼判。** 已裁(編排者 2026-12-07):只看原始碼副檔名。代價寫在範圍 2:完全沒有任何棧原始碼的範圍這道防呆不擋(csharp 第一輪折入後另有 S30 的四層檢查會擋)。
13. **硬套防呆留不留在這份。** 它是新的擋下點、跟「平移 C#」不是同一件事;留在這份的理由是加了 csharp 之後選錯棧才變成常見錯誤。編排者裁了它的判法(第 12 項),本稿照留。
14. **csharp 的 `--modules` 開關留著只收 multi,還是整個拿掉(2026-12-08 實作裁定時冒出來的)。** 本稿照「留著」做:四個開關都要明給、節點上的開關註記照寫 `modules=multi`,日後補 single 不用改既有指令。另一個做法是 csharp 這一列先不要 `modules`(三個開關),補 single 時再加;好處是不用回答一題只有一個答案的問題,壞處是日後加開關會讓既有指令少給一個開關而被擋。
15. **「不收的選項」那道檢查留不留(2026-12-08)。** 它是照第 14 項「留著」才需要的;對 Android 沒有行為變動(android 每個開關收的就是指令列的全部選項)。第 14 項改成「拿掉」的話這道檢查可以不加。
16. **存量要不要改用 ArchUnitNET 自己的 `FreezingArchRule`(第一輪修前查世界時查到的)。** 建議不改。它把當下的違規存成自己的清單、之後只報新增的,是官方做法;但它記的是違規、不是檔案路徑,跟架構對齊共用的 `.lumos/arch-legacy.json` 接不上(同一支舊檔兩邊要各記一次,畢業也要改兩處),自己寫的反射類與專案檔規則它也凍不了。沒有實跑過它。
17. **有事件但不走 outbox 的專案怎麼辦(第一輪把 `events=none` 定義成「沒有領域事件機制」之後冒出來的)。** 本稿不加第三個選項,文件教人選 outbox 後自己拿掉 T02、T03。加選項要多一組沒有樣本可驗的產出。
18. **只撤 C# 之後留在程式裡、沒有東西會走到的那幾段(硬套防呆、不收的選項、frag 塊)要不要一起撤。** 本稿留著、寫了回頭條件(RETIRE-IF 底下那條)。一起撤的話撤除清單更長,但不留沒有測試守的程式。
19. **各棧共用的產生器脈絡放在名字叫 android 的那篇筆記裡,要不要另抽一篇或改名(架構對齊席第一輪標「交編排者」,不在它的三條發現裡)。** 本稿不動:另開一篇會把同一支 `scripts/lumos` 的家拆成兩半,改名要動到所有指到它的連結;現在靠那篇的 `responsibility` 講明共用部分在它那裡。第三個棧要來時再裁。(第二輪架構對齊席又標了一次、放行:搬家牽動 Android 既有筆記與連結,已列在這一項。)
20. **驗證夾具打成一支資料檔(`governance/fixtures/csharp-ddd-template.json`),不放成一棵 `.cs` 的樹(第二輪折入時定的)。** 放成真檔的話,範本的 86 支 `.cs`(含 25 個故意違反架構的樣本)會被「每支檔有家」要求各有一篇 Systems、被推送閘當成新寫的 C# 產品碼算風險與棧別題;現有的豁免只認 `configs/ast-grep/<包>/samples/`(規則包專用)與卷證目錄,`scripts/templates/` 則會整目錄裝進消費專案。打成資料檔不用動任何守則。代價:夾具不能直接用編輯器開成專案、改一支檔要重打包(來源在暫存區,重打包的腳本抄在卷證 r2-repro.txt);檔案 235KB、一行一個字串,差異還讀得動。**為什麼不放進既有的 `governance/golden/`**(第三輪架構對齊席問這算不算第二個放資料的地方):`governance/golden/` 放的是設計審的凍結語料(每題一份當時的 spec 加一份已知發現,給審查評測比對用,內容不准動);這支夾具是測試的輸入(一份 C# 專案的原始碼快照,範本改版時要跟著重打包),誰讀它、什麼時候改都不一樣,放在一起會讓「golden 底下的東西不准改」這條規矩多一個例外。所以分開放,不搬。另一個做法:真檔樹放 `governance/fixtures/` 底下,`node_home.ignore` 加一條、風險分級與棧別題的樣本豁免各擴一條——那是改三道守則換一個比較好開的夾具,請裁要不要。
21. **第二輪有兩處改到 Android 使用者看得到的東西。** ①`--legacy new-only` 的預覽,舊檔清單那一行多了「這個檔各棧共用:已經有就把這一段的 files 併進去,不要整份覆蓋」(那一行是兩個棧共用的程式;只改 C# 的話要把這句做成棧別表的一欄,而 Android 先採用、C# 後採用與反過來都會蓋到對方,兩邊都該講)。②`--node none` 擋下(主線 Android 本來照收,產出一份把範圍關掉的宣告)。兩處都跟「Android 輸出不變」那條有出入:四個 `--print` 段仍然逐位元組不變,變的是預覽的一行說明與一個原本就不該收的輸入。建議接受;不接受的話①改成只有 csharp 那列帶這句、②只在 csharp 那列擋。
22. **舊檔的型別名要不要改用語法樹抽(同一類問題第三次出現:第一輪的泛型個數與命名空間大括號、第二輪的巢狀型別)。** 方向查過(Roslyn 的 `Microsoft.CodeAnalysis.CSharp` 可以直接從語法樹拿到命名空間、巢狀關係與泛型個數,不用猜),判不準、這一輪不換:①產出的測試專案要多掛一個大套件(消費專案的測試相依變重、版本要跟 SDK 對);②工具鏈這邊的測試現在靠「把產出的正規式抽出來、在 Python 照同一個算法走」逐案比,換成語法樹後這一層鏡像沒了,只剩 dotnet 實跑守,而 dotnet 實跑不在 CI;③這一輪的修法把已知的三種寫法都收了,剩下的殘留只在大括號對不起來的檔。回頭條件寫了(〈不做〉底下 2027-03-05:有第四次就換)。請裁要不要現在就換。
23. **dotnet 實跑要不要進 CI。** 現在要人設 `LUMOS_ARCH_DOTNET` 才跑(全部跑一次約六分鐘,超過測試執行器單支 180 秒的上限,所以要連 `LUMOS_TEST_TIMEOUT=0` 一起設;要 .NET 9 SDK 與連得到 NuGet)。CI 裝 SDK 是另一件事(回頭條件 2027-01-31);在那之前改資料檔的人要自己記得跑,資料檔檔頭寫了指令。
24. **G03 認可變集合的判法(第三輪換過方向)。** 現在是「陣列與可變的集合介面照算,其餘看公開面有沒有就地修改的成員」,不列名單。另一個做法是照 .NET 分析器 CA2227 那樣列一張不可變與唯讀型別的名單:好處是行為一眼看得懂;壞處是名單會漏(`Frozen*` 是 .NET 8 才有的,自訂的不可變型別永遠不在名單上),漏了就是誤紅,而 G03 不扣舊檔。本稿選看公開面;代價是自訂型別把修改方法做成明確介面實作時看不到(〈漏報〉)。請裁。
25. **根或專案的命名空間跟測試碼用到的名字同名時,靠產出的寫法、不擋名字(第三輪)。** 邊界席的兩個建議是「保留字清單再加這幾個名字」或「改成全限定寫法」。本稿選後者的加強版(using 搬到 namespace 之後、一律 `global::`):前者名單列不完,而且專案自己有個 `Shop.Types` 命名空間時擋根名字也沒用。代價:產出的 using 區塊跟一般人手寫的 C# 長得不一樣(每行都帶 `global::`),採用者自己往裡面加程式時要照同樣的寫法(採用文件要講)。建議接受。
26. **走訪照舊一律不進 `node_modules`(第三輪)。** 一般的 SDK 其實會編 `node_modules` 裡的 `.cs`(只有網頁的 SDK 不編),所以這是一個已知的漏看;不改的理由是第一輪資源席的 major 就是 `node_modules` 裡兩萬多個檔把測試拖慢。要做到跟 SDK 完全一致得讀專案檔判是哪一種 SDK。建議維持,寫在〈漏報〉。

## 審計修正紀錄

- 首輪前掃(2026-12-08,一席):改掉六句寫得比程式寬的話,逐條在〈附錄〉E 與卷證 `governance/review-reports/CSharp架構守衛/r1-preflight.md`。
- r1(2026-12-08,六席):35 條/blocking 13/30 條折入、5 條放行,沒有重現不到的(30 條重跑過、5 條照席位的實跑結果收)。設計只在範本複本那一種專案長相上成立:乾淨專案缺一類型別就紅、範圍少給一層就紅、泛型名字漏報、一支檔兩個命名空間整組紅、沒加進方案檔整份不跑;另有一條做不到的退路。折法:產生器在 csharp 那列多兩道檢查(範圍涵蓋四層、`--root` 保留字與長度),兩個棧共用的部分補 frag 兩個洞(名字帶數字、內文還有佔位字)並把 `--node ''` 改回照擋;資料檔逐條決定哪些規則不要求有對象、開關拿掉用不到的型別、名字比對讓過泛型尾巴、命名空間照大括號算、專案參考改成可以少不可以多、專案檔看舊檔清單、掃目錄剪枝;〈回退〉與撤除清單改寫。行為例子(輸入→預期)在預期值表 S30–S41 與〈實測〉第四張表。
- r1 卷證:`governance/review-reports/CSharp架構守衛/`(六份席報告 `r1-<席名>-sonnet.md`、`r1-intake.md`(先查世界、重現表、出處清單)、`r1-fold-diff.md`(這一輪改了哪些段、函式、測試)、`r1-repro.txt`(重現與改壞的原始輸出)、`r1-snapshot.md`、`r1-preflight.md`)。
- r2(2026-12-08,六席):17 條/blocking 5/16 條折入、1 條放行,沒有重現不到的(5 條 major 與 b2 用 dotnet 在修前重現;b3、b4、b6、i3、i5、a1、a2 用測試在修前跑紅;i4、i6、k1、k2 是文字,照原文核對;b5 重現得到、只補〈漏報〉)。第一輪修完的設計在「專案長得跟範本不完全一樣」的三個方向又被打穿:命名空間有子資料夾(誤紅加漏檢)、巢狀型別跟舊型別同名(誤紅)、方案用 xunit v3(編不過);另外驗證靠的範本複本只在暫存區、兩個棧共用的舊檔清單會被第二個棧的預覽叫人蓋掉。折法:命名空間一條規則「它或它底下」掃完七處寫死的名字與 G07 的樣式,並用測試擋整串比對再出現;型別名抽取累加外層型別;範本打成資料檔進 repo、情境寫成測試的資料表;產出講明只支援 xunit v2 與 v3 的四處換法,補回誤刪的回頭條件;預覽與節點講明舊檔清單各棧共用。行為例子(輸入→預期)在預期值表 S31、S32、S36、S42–S47 與〈實測〉第五張表。
- r2 卷證:`governance/review-reports/CSharp架構守衛/`(六份席報告 `r2-<席名>-sonnet.md`、`r2-intake.md`(先查世界、重現表、出處清單、逐道改壞表)、`r2-fold-diff.md`、`r2-repro.txt`、`r2-snapshot.md`)。
- r3(2026-12-08,六席):20 條/blocking 2/20 條全折,沒有放行、沒有重現不到的。兩條 blocking 一條成立一條過時:G03 靠型別名字首認可變集合,把 `ImmutableArray` 這類不可變集合報成違規(成立,換成看公開面);「多了架構測試專案後內建綁定測試指令假紅」在接上主線後重跑不成立(主線已拿掉那個尾巴),折成把計劃裡的舊描述改成現況。其餘 18 條 minor:三條是產出在「專案長得跟範本不完全一樣」時的殘餘(根或命名空間撞名編不過、逐字識別字、巢狀 `obj`),一條漏報(頂層敘述)只寫明不修,其他是文字、訊息與沒跟著同步的舊數字。行為例子(輸入→預期)在預期值表 S21、S30、S38、S43、S44、S46、S48–S51 與〈實測〉第六張表。
- r3 卷證:`governance/review-reports/CSharp架構守衛/`(六份席報告 `r3-<席名>-sonnet.md`、`r3-intake.md`(先查世界、重現表、出處清單、逐道改壞表、鏡像核對)、`r3-fold-diff.md`、`r3-repro.txt`、`r3-snapshot.md`)。
- r3 沒有新增機制:沒有新旗標、新設定鍵、新檔、新帳欄。加的只有條款 S48–S51 與預期值表對應列(新行為要有條款綁測試)、夾具情境表 5 列與測試裡的三個樣本常數(兩段樣本原始碼、一份成員名單)。兩個本來可能變成新機制的地方都選了不加:撞名不加「保留字清單再多一批」(改產出的寫法);G03 不加「不可變型別名單」(改看公開面,而且折入中途把多寫的一道介面檢查拿掉)。
- r3 逐條去向(編號照各席報告裡的順序:正確性 c、邊界 b、整合 i、資源 r、架構對齊 a、回滾 k):

| 編號 | 席與原條 | 嚴重度 | 去向 | 落在哪 |
|---|---|---|---|---|
| c1 | 正確性 1 | major | 折 | G03 不看型別名字首,改看公開面(範圍 3、S48、S50)。修前 `ImmutableArray` 等七種誤紅,修後 26 過;`List`、陣列等九種照紅並逐一點名(J1、J2) |
| c2 | 正確性 2 | minor | 折 | 寫進〈漏報〉與〈拿不準〉:頂層敘述的進入點方法本體相依 ArchUnitNET 沒算進來(探針查到的範圍,J3);採用文件要講(範圍 5)。不修 |
| b1 | 邊界 1 | minor | 折 | 產出的 using 寫在 namespace 之後、一律 `global::`(範圍 3、S49、S50);不加保留字(範圍 1)。五個根名字與一個同名的兄弟命名空間修前編不過、修後都過(J4、J5) |
| b2 | 邊界 2 | minor | 折 | 直接修:型別名前面的 `@` 認得、不收進名字(範圍 4、S21、S50)。命名空間宣告裡的 `@` 沒修,寫進〈拿不準〉並釘住現況 |
| i1 | 整合 F1 | major | 折 | 接上主線後已不成立(J7:內建指令 rc 0、閘判 green;對照舊尾巴 rc 1)。〈不做〉第一點、要人裁第 11 項、附錄 D 的舊描述改成現況;採用文件多一項(範圍 5) |
| i2 | 整合 F2 | minor | 折 | 產出節點正文舉例的命名空間不加反引號;補測試把節點存進圖譜跑 doctor(S51,含會報的對照) |
| i3 | 整合 F3 | minor | 折 | Android 採用文件與 C# 節點正文的「new-only 改成 all」都改成只拿掉自己那一棧的路徑(範圍 4、S43);C# 採用文件要寫、同步清單多一處(範圍 5) |
| i4 | 整合 F4 | minor | 折 | 預期值表 S10、S11、S24 改成夾具情境的期望值與來源;同一類的 S9、S23 一起改 |
| i5 | 整合 F5 | minor | 折 | 〈回退〉、附錄 B、撤除清單的數字照工作樹用指令重數:新增測試 13 支、條款綁 18 支(16 新、其中 3 支還沒寫)、測試輔助常數 18 個與函式 10 支 |
| i6 | 整合 F6 | minor | 折 | 只有一段的範圍那句訊息先講「一層一個 --scope」並舉例,再講 repo 根不支援(範圍 2、S30) |
| r1 | 資源 1 | minor | 折 | 〈漏報〉那句照席位的實測改對;走訪改成只剪專案根的 `bin`、`obj`(範圍 3、S38、S50),補情境(巢狀 `obj` 裡的 partial 新半邊)。`node_modules` 照剪,列要人裁 26 |
| r2 | 資源 2 | minor | 折 | 夾具展開在前置步驟失敗時自己刪掉暫存目錄再往外丟,補測試(S46) |
| a1 | 架構對齊 第 2 節(命名) | minor | 折 | 改說法不改名:那條規矩與測試只管 `scripts/lumos`,測試檔的輔助沿用縮寫(範圍 1、棧別表上方註解) |
| a2 | 架構對齊 第 3 節 ⚠(夾具放哪) | minor | 折 | 不搬:`governance/golden/` 是設計審的凍結語料、不准改,夾具是會跟著範本重打包的測試輸入;理由寫進要人裁第 20 項 |
| a3 | 架構對齊 第 4 節(落點) | minor | 折 | `lands_in` 補 `Systems/arch-alignment-lens`;範圍 6 補這一篇 |
| a4 | 架構對齊 漏同步 1 | minor | 折 | 預期值表 S1 的「320 份全同」改成「原型當時全同;第二輪補跑 288 份相同、32 份只差預覽那一行」 |
| a5 | 架構對齊 漏同步 2、3 | minor | 折 | 〈回退〉的 11 支改 13 支、五個常數六支函式改成 18 個與 10 支、函式清單補 `_arch_tpl_targets`;「兩行 WHY」改成三行 WHY 加一行 PITFALL(〈回退〉、範圍 6、撤除清單) |
| k1 | 回滾 1 | minor | 折 | 〈回退〉圖譜那一條與撤除清單補 `Systems/arch-alignment-lens` 的兩處 |
| k2 | 回滾 2 | minor | 折 | 〈回退〉補:別的提交改過同幾支檔時反向還原會衝突;基準檔以還原後的測試檔現況重簽,不信還原帶回的那一筆 |
| k3 | 回滾 3 | minor | 折 | 〈回退〉補:兩本帳的追加行保留、不隨還原退掉,附做法 |
- r2 新增的東西各自為什麼不能不加:
  - 驗證夾具 `governance/fixtures/csharp-ddd-template.json`(新檔)與它的測試:不加的最小解是照舊把範本留在暫存區、條款寫 manual。不夠:九條 manual 條款與三條回頭條件都靠那份複本,它只在暫存區(〈附錄〉D 自己寫著原型的複本只剩舊暫存區有、重開機會清),三個月後接手的人一條都重跑不了;整合席點的就是 repo 裡找不到它。
  - 環境變數 `LUMOS_ARCH_DOTNET`(新設定):不加的最小解有兩個。①機器上有 dotnet 就自動跑(比照 Android「有 java 才實跑」):不夠,全部情境一次約六分鐘(超過測試執行器單支 180 秒的上限),有裝 SDK 的人每次跑 `-k arch` 子集都會逾時紅,而且沒裝的機器靜默跳過、看不出沒跑。②完全不跑、只留資料表:不夠,資料表的期望值沒有東西會去對,等於又是 manual。設了才跑、設了卻找不到 dotnet 算紅,兩頭都看得到。
  - `--node none` 的檢查:不加的最小解是只在文件寫「別給 none」。不夠:給了之後 rc 0、預覽完全正常,產出的宣告把整個範圍的架構審關掉,錯只有等到發現審查沒照目標審才看得出來;一行判斷、沒有新旗標。
  - 條款 S42–S47 與預期值表對應列:新行為要有條款綁測試。
  - 其餘(命名空間、巢狀型別、讀專案檔、長度上限、保留字、預覽與註解的字)都是改既有的檢查或文字,沒有新旗標、新設定鍵、新帳欄。
- r2 放行的 1 條與理由:a3(架構對齊 ⚠):各棧共用的產生器脈絡放在名字帶 android 的筆記。搬家牽動 Android 既有筆記與連結,已列人裁(要人裁第 19 項)。
- r2 逐條去向:

| 編號 | 席與原條 | 嚴重度 | 去向 | 落在哪 |
|---|---|---|---|---|
| c1 | 正確性 1 | major | 折 | 命名空間一律「它或它底下」:七處寫死的名字改 `ResideInNamespaceOrBelow`、G07 樣式改寫(範圍 3、S42、S47)。修後 H1 26 過、H2 紅 T03、N04、D01 |
| c2 | 正確性 2 | minor | 折 | 同 b1(同一根因) |
| b1 | 邊界 1 | major | 折 | 型別名抽取累加外層型別,巢狀記成 `外層+內層`(範圍 4、S45、S47)。修後 H3 27 過;大括號對不起來的檔是殘留(〈誤報〉、要人裁 22) |
| b2 | 邊界 2 | minor | 折 | 讀專案檔只比元素本地名字、分號拆開(範圍 3、S36、S47)。修後 H4 紅 P02、P03。`Directory.Build.props` 注入的看不到:寫進〈漏報〉、〈不做〉與採用文件 |
| b3 | 邊界 3 | minor | 折 | `--root` 上限 200 改 194、理由改對(範圍 1、S31) |
| b4 | 邊界 4 | minor | 折 | 保留字補四個 `__` 開頭的(範圍 1、S31) |
| b5 | 邊界 5 | minor | 折 | 照席位第一個建議把代價寫進範圍 2 與〈漏報〉;不改成看多數(混合語言的模組是正常長相,比例門檻沒有依據) |
| b6 | 邊界 6 | minor | 折 | `--node none` 兩個棧都擋(範圍 1、S32);改到 Android,列要人裁 21 |
| i1 | 整合 1 | major | 折 | 範本打成資料檔進 repo、情境寫成測試的資料表、dotnet 那一半設環境變數才跑(S46、S47;manual 條款改指到它);放法列要人裁 20 |
| i2 | 整合 2 | major | 折 | 只產 xunit v2,註解、預覽、節點講明 v3 四處換法(實跑過);補回誤刪的回頭條件(範圍 3、S44、〈不做〉REVISIT 2027-03-05) |
| i3 | 整合 3 | major | 折 | 預覽那一行與節點正文講明各棧共用、要併不要蓋(範圍 1、範圍 4、S43);那一行兩個棧共用,列要人裁 21 |
| i4 | 整合 4 | minor | 折 | `Systems/arch-alignment-lens.md` 兩處補上 C#(已改);範圍 5 的同步清單改成四處 |
| i5 | 整合 5 | minor | 折 | 補上 `t_arch_template_cli_stack_table`(S28 原本綁的測試不存在)。席位說「Android 預設節點名那半沒有任何測試守」不完全對:`t_arch_template_android_output_unchanged` 已有一條走指令列的斷言;新測試把 `--help` 那幾句也一起釘住 |
| i6 | 整合 6 | minor | 折 | 〈不做〉那兩句合成一句:RULE 的 `[test:]` 不經綁定測試閘,並寫明內建指令在多測試專案方案會假紅(指到那份計劃) |
| a1 | 架構對齊 A | minor | 折 | 命名規矩分三種寫明(棧別表上方註解、範圍 1);`_ARCH_TPL_CS_LAYERS` 改名 `_ARCH_TPL_CSHARP_LAYERS`,有測試擋 |
| a2 | 架構對齊 B | minor | 折 | `_arch_tpl_scope_error` 拿掉預設參數,那句話只存在棧別表一份(S28 的測試驗) |
| a3 | 架構對齊 ⚠ | minor | 放行 | 搬家牽動 Android 既有筆記與連結,已列人裁(第 19 項) |
| k1 | 回滾 1 | minor | 折 | 〈回退〉補消費專案殘留那份資料檔:不自動刪、公告裡叫人手動刪 |
| k2 | 回滾 2 | minor | 折 | 「320 份」那句標明是折入前的量測,並補跑一次(〈實測〉H10:288 份相同、32 份只差預覽那一行) |
- r1 新增的東西各自為什麼不能不加(細節在〈範圍〉對應那一點):範圍涵蓋四層的檢查(只寫文件的話,修訂版四自己的示範指令就踩到,存檔後兩條規則丟例外);`--root` 保留字與長度(不查的話產出編不過的命名空間,錯要到存檔編譯才出現);L00 這支測試(判不出來的檔若只是默默照新檔檢查,清單上的舊檔悄悄失去豁免、人看不出原因)。其餘折入都是改既有的檢查或文字,沒有新旗標、新設定鍵、新帳欄。
- r1 放行的 5 條與理由:
  - r3(資源 F3):預覽不截斷;清單收到非 C# 的檔。跟 Android 那列既有行為一致(預覽順序、清單收架構對齊會審的檔),--print <段名> 取單段就繞得過;清單也給架構對齊用,只收 .cs 會讓兩邊不一致。寫進〈不做〉;S7 文字照 c9 改對。
  - r4(資源 F4):違規很多時失敗訊息逐筆列出。ArchUnitNET 的行為;截斷要包一層自訂的斷言,是新機制,而最小解(把輸出導到檔案)就夠。寫進〈實務隱患〉誤報那一段。
  - k4(回滾 4):重產沒有機械防線、產出沒有版本註記。主線 Android 那列就是這樣(產生器只印不寫、靠預覽那句「採用之後不要重產」);要擋得讓產生器去讀既有的清單檔,是新機制,兩個棧要一起設計。寫進〈不做〉並加 REVISIT 2027-03-05。
  - a2(架構對齊 2):--modules 在 csharp 只收一個選項卻要明給。編排者已裁(要人裁第 14、15 項):留著只收 multi,日後補 single 時既有指令不用改。
  - a3(架構對齊 3):硬套防呆的副檔名沒有重用既有常數。語意不同:那兩份日後各自加語言,共用會連帶改到棧別判定。理由寫進表上方註解與範圍 2,不改程式。
- r1 逐條去向(編號照各席報告裡的順序:正確性 c、邊界 b、整合 i、資源 r、回滾 k、架構對齊 a):

| 編號 | 席位原編號 | 嚴重度 | 去向 | 一句 |
|---|---|---|---|---|
| c1 | 正確性 F1 | major | 折 | 逐條決定哪些規則式不要求有對象、兩種模式一致(範圍 3 逐條表、S37);A00 兩種模式都有。修後 26 過;整層空時 A00 與 N03 紅 |
| c2 | 正確性 F2 | major | 折 | 產生器擋:四支層專案檔沒全落在範圍底下就 rc 2 並點名(範圍 2、S30);S2、S27 改四個範圍。修後 rc 2 |
| c3 | 正確性 F3 | major | 折 | lite 的 N04 改排除 record、none 的 N02 只留控制器、G07 改成要 events=outbox、G03 在 none 不算領域事件;Anchors 只列用得到的(範圍 3、S34)。修後 17 過 |
| c4 | 正確性 F4 | major | 折 | 名字比對一律經 NameEndsWith(讓過反引號加個數的尾巴),G04 去尾巴再比(範圍 3、S35)。修後 D01、D02、G04、N01、N02 紅;誤紅那例 26 過 |
| c5 | 正確性 F5 | major | 折 | 照大括號算命名空間(巢狀累加、並列各算),判不出來的逐檔收集、由 L00 一次報(範圍 4、S21)。修後 27 過 |
| c6 | 正確性 F6 | major | 折 | 專案參考改成差集比(可以少、不可以多),規則文字照寫(範圍 3、S36)。修後 26 過;對照 c6_extra(多一條清單外的)P02 紅 |
| c7 | 正確性 F7 | major | 折 | 前綴清單補到十二個(含 Npgsql、MySqlConnector、MongoDB.Driver、Dapper 等),規則文字與採用文件講明是清單、專案自己補(範圍 3、5,S36)。修後 A06、P02 紅 |
| c8 | 正確性 F8 | minor | 折 | 資料檔檔頭改成「被用到、卻沒有任何一塊成立才拒絕(沒被用到的名字不查)」 |
| c9 | 正確性 F9 | minor | 折 | S7、預期值表 S7、範圍 5 改寫成實際收的範圍;收檔行為不改(見 r3) |
| b1 | 邊界 1 | minor | 折 | csharp 那列加保留字集合與長度上限 200(範圍 1、S31);android 不變。修後都 rc 2 |
| b2 | 邊界 2 | minor | 折 | frag 名字只收大寫字母與底線、內文不得含佔位字(範圍 1、S19)。修後兩種都拒絕 |
| b3 | 邊界 3 | minor | 折 | 同 c5;L00 的訊息依在不在清單上分開講 |
| b4 | 邊界 4 | minor | 折 | 跟 c4 同一個修法的另一面:抽型別名時帶個數、判舊檔時不抹掉(範圍 4、S21)。修後 27 過;對照(舊檔移出清單)G06 紅 |
| b5 | 邊界 5 | minor | 折 | 同 c2 |
| b6 | 邊界 6 | minor | 折 | none 定義成「沒有領域事件機制」寫進範圍 3 與資料檔檔頭;規則數 full/none 改 22。修後 23 過 |
| i1 | 整合 F1 | major | 折 | 存放說明與產出專案檔註解寫明 dotnet sln add 並確認測試數不是零(S33);採用文件要寫(範圍 5、S39) |
| i2 | 整合 F2 | major | 折 | new-only 時專案檔列在舊檔清單上就跳過那一條(範圍 4、S36、S40);〈不做〉那句改掉。修後 27 過;對照(移出清單)P01 紅 |
| i3 | 整合 F3 | major | 折 | 同 c2 |
| i4 | 整合 F4 | minor | 折 | csharp 的訊息改成「這一版不支援專案目錄直接放在 repo 根…」,寫進〈不做〉與範圍 5;android 字樣不變(S30) |
| i5 | 整合 F5 | minor | 折 | 產出專案檔註解與採用文件寫明拿掉 Version(S33、範圍 5) |
| i6 | 整合 F6 | minor | 折 | 採用文件寫明放 tests/ 底下(範圍 5、S39);附錄 D 記這條沒重跑 |
| i7 | 整合 F7 | minor | 折 | 撤除清單、〈回退〉、附錄 B 都改成寫在測試檔底下 |
| i8 | 整合 F8 | minor | 折 | 三處列進範圍 5 的同步清單;預期值表 S3、S5 的來源改寫成「當時的改壞是對舊實作做的、之後沒重跑」 |
| r1 | 資源 F1 | major | 折 | WalkScopes 只走一次、跳過 bin/obj/node_modules/點開頭/連結目錄(範圍 3、S38)。修後 27 過;396 毫秒 |
| r2 | 資源 F2 | major | 折 | 同 c5 |
| r3 | 資源 F3 | minor | 放行 | 跟 Android 那列既有行為一致(預覽順序、清單收架構對齊會審的檔),--print <段名> 取單段就繞得過;清單也給架構對齊用,只收 .cs 會讓兩邊不一致。寫進〈不做〉;S7 文字照 c9 改對 |
| r4 | 資源 F4 | minor | 放行 | ArchUnitNET 的行為;截斷要包一層自訂的斷言,是新機制,而最小解(把輸出導到檔案)就夠。寫進〈實務隱患〉誤報那一段 |
| r5 | 資源 F5 | minor | 折 | 〈驗證深度〉加規模一條(標明哪些是席位的數字、哪些是這次量的),加 REVISIT 2027-03-05 |
| k1 | 回滾 1 | major | 折 | 撤除清單改寫並在副本實做一次:防呆的測試一起撤、留在程式裡但走不到的幾段明列、加回頭條件(RETIRE-IF、〈回退〉、〈實測〉F9) |
| k2 | 回滾 2 | minor | 折 | 〈回退〉改成以反向還原功能提交為主,清單降成核對用並補齊 |
| k3 | 回滾 3 | minor | 折 | 改成只有 None 才補預設(範圍 1、S32),Android 與 C# 各一條測試。修後都 rc 2 |
| k4 | 回滾 4 | minor | 放行 | 主線 Android 那列就是這樣(產生器只印不寫、靠預覽那句「採用之後不要重產」);要擋得讓產生器去讀既有的清單檔,是新機制,兩個棧要一起設計。寫進〈不做〉並加 REVISIT 2027-03-05 |
| a1 | 架構對齊 1 | minor | 折 | 席位講兩點、只折後一點:欄位一律放具名函式(_arch_tpl_test_where、_arch_tpl_test_where_csharp);命名慣例寫進表上方註解與範圍 1。Android 既有函式不補字尾(改名動到主線測試與筆記,換不到行為) |
| a2 | 架構對齊 2 | minor | 放行 | 編排者已裁(要人裁第 14、15 項):留著只收 multi,日後補 single 時既有指令不用改 |
| a3 | 架構對齊 3 | minor | 放行 | 語意不同:那兩份日後各自加語言,共用會連帶改到棧別判定。理由寫進表上方註解與範圍 2,不改程式 |


- 設計審收尾後、派代碼審前的機械檢查(2026-12-08):新增告警那道報產生器兩支函式的分支數各超標一點(組塊那支與指令入口那支)。各拆出一支小函式(frag 收不收得進佔位字表的判斷、動手組之前從專案讀範圍與宣告與舊檔清單的那一串),行為與訊息不變;〈回退〉與附錄的函式清單補上這兩個名字。
- 設計審收尾後補範圍 5(2026-12-08):採用文件、06 那一列、技能首頁、技能參考頁與 DDD 範本開頭的入口、三支文件測試。寫文件時對照範本發現兩句設計寫得跟範本不一樣,照範本改:領域服務那條挑對象看命名空間、事件處理看介面,不是看名字結尾;L00 判不出來的寫法有三種,不只 `#if`。
- 設計審收尾後修一個範本缺陷(2026-12-08,來源:照採用文件實走):實體與聚合根的基底是泛型時,反射類三條規則拿開放泛型的錨點呼叫 `IsAssignableFrom`,一律回否——G03、G05 靜默漏報、G04 連合規的倉儲也報。資料檔加一支判斷函式 `Anchors.IsA`(錨點是開放泛型時沿基底鏈與介面比泛型定義),五處改走它;新增條款 S52、夾具兩個情境與一條不需要 dotnet 的原文檢查。修前的資料檔跑這兩個情境會紅(實跑確認)。採用文件同一天照兩次實走補了十處字(拆檔做法、Anchors 全對不上的樣子、泛型全名寫法、xunit v3 版號、重複套件只有警告、清單 JSON 壞掉的樣子、範圍擋下時先查三件事等)。
- 代碼審 r1(2026-12-08,兩席):3 條/blocking 0/全折。G05 也查抽象的實體基底;三處原文形狀斷言補到分得出方向;文件測試的取節與讀開關表收成共用函式。派審前逐條改壞產生器 30 處,存活裡五處補了邊界測試。卷證 `governance/review-reports/code-csharp架構守衛/`。
- 代碼審 r2(2026-12-08,兩席,只審第一輪的修補差異):2 條/blocking 0/全折(兩席點的是同一件事)。〈回退〉的殘留核對清單補上三支文件測試的名字、第一輪新增的邊界測試與共用的文件測試輔助,並寫明 Android 那支既有文件測試已改呼叫共用輔助、要一起還原。三條修補兩席都實跑確認修好、沒有帶進新問題。
