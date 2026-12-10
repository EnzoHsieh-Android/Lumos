preflight-4: ran

# r3 收貨紀錄(CSharp架構守衛,設計審第三輪,2026-12-08)

這份記六件事:修前先查世界、每條發現的機械重現、各組修之前列的出處清單、修後的驗證、逐道改壞的結果、鏡像核對。原始輸出另存同目錄 `r3-repro.txt`;腳本在 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold3/`(暫存區,重開機會清,所以輸出與腳本原文都抄進 r3-repro.txt)。

編號照各席報告裡的順序:正確性發現 1–2 記 c1–c2、邊界兩條記 b1–b2、整合 F1–F6 記 i1–i6、資源 Finding 1–2 記 r1–r2、架構對齊五條記 a1–a5(第 2 節命名、第 3 節的 ⚠、第 4 節 lands_in、漏同步 1、漏同步 2 與 3)、回滾三條記 k1–k3。共 20 條(major 2:c1、i1;minor 18)。各席寫 blocking 是的共 2 條(就是那 2 條 major)。

處置:20 條全折。沒有放行的,沒有重現不到的。i1 重現的結果是「席位量的那個現象在現在的工作樹已經不會發生」,折的是把計劃裡過時的描述改成現況。

環境:dotnet 9.0.117、ArchUnitNET 0.13.5、xunit 2.9.3、net9.0;一律帶 `MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`-p:UseSharedCompilation=false`,每次 `dotnet` 用 python 的 subprocess 加 600 秒上限(沒有一次超過)。「修前」是折入前的工作樹(程式、資料檔、測試檔的複本在暫存區 `before/`,計劃的複本是 `plan-before-r3.md`),「修後」是這一輪折完的工作樹(接在主線 36b7ed6c5 之上)。dotnet 情境都跑在 repo 裡的夾具 `governance/fixtures/csharp-ddd-template.json` 展開的臨時專案上。

## 先查世界

網頁內容只當資料。依根因分十組,每組一行;G1 是換了判斷方向的一組,多一行方向。

PRIOR-ART: G1 G03 認可變集合(c1)——`ImmutableArray<T>` 實作了 `IList<T>`、`ICollection<T>`,修改用的介面成員是明確實作、呼叫丟 `NotSupportedException`,公開的 `Add` 回新的一份;`FrozenSet<T>` 官方說明是「immutable, read-only」,同樣實作 `ISet<T>`、`ICollection<T>`,公開面沒有 `Add`、`Remove`、`Clear`。.NET 自己的分析器 CA2227(集合屬性應該唯讀)遇到同一個問題的做法是認一張寫死的名單(`IImmutable*` 介面、`ReadOnlyCollection` 等)。ArchUnitNET 沒有現成的「可變集合」條件可借。採用:只採「不看名字」這個方向,不抄名單(名單會漏掉之後才出的型別如 .NET 8 的 `Frozen*` 與自訂型別,漏了就是誤紅,而 G03 不扣舊檔);改成看公開面有沒有就地修改的成員。來源:https://learn.microsoft.com/en-us/dotnet/api/system.collections.immutable.immutablearray-1 、https://learn.microsoft.com/en-us/dotnet/api/system.collections.frozen.frozenset-1 、https://source.dot.net/Microsoft.CodeAnalysis.NetAnalyzers/Microsoft.CodeQuality.Analyzers/ApiDesignGuidelines/CollectionPropertiesShouldBeReadOnly.cs.html (2026-12-08 查)
方向:要換 — 原本的判法是「實作了 ICollection 而且名字不以 ReadOnly 開頭」,名字字首分不出不可變集合;換成看型別的公開面(陣列、本身是介面的集合合約、有公開就地修改成員的型別才算)。兩個來源:https://learn.microsoft.com/en-us/dotnet/api/system.collections.immutable.immutablearray-1 (修改成員是明確介面實作)、https://source.dot.net/Microsoft.CodeAnalysis.NetAnalyzers/Microsoft.CodeQuality.Analyzers/ApiDesignGuidelines/CollectionPropertiesShouldBeReadOnly.cs.html (官方分析器也不靠名字字首)。另一條路(照 CA2227 列名單)列要人裁第 24 項。
PRIOR-ART: G2 根或專案的命名空間跟測試碼用到的名字同名(b1)——C# 語言規格:找名字是從所在的命名空間由內往外逐層找,每一層先看那個命名空間的成員、再看寫在那一層的 using;所以寫在檔頭(全域那一層)的 using 會被外層任何一個同名的命名空間蓋掉。`global::` 一律從全域命名空間起算。採用:using 搬到 namespace 宣告之後、命名空間與內文全名一律帶 `global::`(語言本身的機制,不用名單)。不採用席位的第一個建議(保留字清單再加幾個名字):名單列不完,而且專案自己的命名空間(`Shop.Types`)擋不到。Roslyn 原始碼產生器的手冊查過,沒有把 `global::` 寫成建議,不拿它當依據。來源:https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/language-specification/basic-concepts (7.8 Namespace and type names)、https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/namespace-alias-qualifier 、https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/using-directive (2026-12-08 查)
PRIOR-ART: G3 原始碼這邊看到的跟編進組件的對不上(r1、b2)——.NET SDK 預設排除的是專案資料夾的 `./bin`、`./obj` 與點開頭的資料夾(`DefaultItemExcludes`),不是任何一層同名的目錄;逐字識別字的 `@` 是讓關鍵字能當識別字的前綴,不是名字的一部分。採用:走訪只在專案根剪 `bin`、`obj`(照席位的實測,本機用 `dotnet msbuild -getItem:Compile` 重現);型別名前面的 `@` 不收進名字。`node_modules` 一般的 SDK 照編、網頁的 SDK 不編(本機量到),走訪照舊一律不進去,代價寫進〈漏報〉。來源:https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#defaultitemexcludes 、https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/tokens/verbatim (2026-12-08 查)
PRIOR-ART: G4 頂層敘述的 Program 看不到(c2)——ArchUnitNET 讀編好的組件;官方文件的已知限制只列 Release 組態下三種情形,沒有頂層敘述這一種;搜尋沒找到同類的回報。不修(要修得改函式庫或另寫反射),只寫進〈漏報〉並在採用文件講。十分鐘內查到的範圍見重現表 c2。來源:https://archunitnet.readthedocs.io/en/stable/limitations/debug_artifacts/ (2026-12-08 查)
PRIOR-ART: G5 兩個棧共用的檔只講了一半(i3)——沒查,理由是不改行為:舊檔清單是本工具自己的檔,改的是兩份文件裡的一句話;依據是同 repo 第二輪已定的「這個檔各棧共用」(`Systems/android-arch-template` 摘要的 WHY 行)。
PRIOR-ART: G6 產出的文字放到別的地方會出事或會誤導(i2、i6)——沒查外部,兩條都是本工具內部的行為:doctor 把筆記正文裡反引號包的字當成程式符號去查(`scripts/lumos` 的 doctor 那項檢查,修前實跑會報三條);`--scope src` 的訊息是產生器自己的字樣。i6 只改字樣、不改擋不擋。
PRIOR-ART: G7 沒跟著同步的舊描述與舊數字(i1、i4、i5、a3、a4、a5、k1)——沒查外部,理由是不改行為:全部照現在的工作樹用指令重數、重跑。i1 的事實出處是同 repo 的 `Projects/CSharp綁定測試讀結果檔_計劃`(`status: done`,已在主線)與 `scripts/lumos` 的內建指令表。
PRIOR-ART: G8 說法跟現況對不上(a1、a2)——沒查,理由是不改行為:a1 是命名規矩那句話的範圍沒寫清楚,a2 是夾具放哪的理由沒寫;都只補文字,依據是同 repo 現況(測試檔裡既有的 Android 輔助名、`governance/golden/` 放的是設計審的凍結語料)。
PRIOR-ART: G9 〈回退〉沒講到的兩種情形(k2、k3)——沒查,理由是不改行為:補的是 git 反向還原在本 repo 的操作說明(基準檔每個改測試檔的提交都會動、兩本帳只追加),依據是席位的實跑與 repo 的提交守則。
PRIOR-ART: G10 夾具測試失敗時留下暫存目錄(r2)——沒查,理由是不改產品行為:測試輔助自己建的目錄自己清,比照同一支測試檔裡既有的寫法。

## 重現表

一列一條發現。判定欄:HIT 是照席位說的輸入重現到同一個結果;沒有 MISS。腳本都在暫存區 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold3/`,原文抄在 r3-repro.txt。「紅測試」指先改測試、程式還沒改時跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k arch_template` 看到的紅(43 條,其中 19 條屬於後來換掉的第一種撞名修法)。

| 編號 | 席與原條 | 嚴重度 | 命令 | 輸出 | HIT/MISS | 處置 |
|---|---|---|---|---|---|---|
| c1 | 正確性 發現 1 | major | `python3.14 repro_before.py`(情境 c1_immutable:值物件的成員是 `ImmutableArray` 等八種;c1_mutable:對照) | 修前 c1_immutable:25 過、G03 紅,點名 7 個成員;c1_mutable:G03 紅 | HIT | 折:G03 改看公開面(範圍 3、S48、S50)。修後 c1_immutable 26 過、c1_mutable 照紅;夾具情境 s48 兩列 |
| c2 | 正確性 發現 2 | minor | `python3.14 repro_before.py`(情境 c2_toplevel);探針 `c2_cause.py`、`c2_cause2.py` | 修前修後都 26 過(A03 沒紅)。探針:ArchUnitNET 載入後 `Program` 型別在,但它的相依對象不含 `ShopDbContext`;同一行 `new` 搬進控制器的方法(同步、非同步各一)A03 都紅 | HIT | 折(不修):寫進〈漏報〉與〈拿不準〉——頂層敘述的進入點方法本體的相依沒被算進來;函式庫內部哪一步略過的沒查到底。採用文件要講(範圍 5) |
| b1 | 邊界 第 1 條 | minor | `python3.14 repro_before.py`(`--root` 給 `Types`、`Shop.Types`、`Acme.Classes`、`Acme.Assert`、`Shop.System`,夾具整份改根名) | 修前五個都是產生器 rc 0、`dotnet test` 編不過:前三個 CS0118,後兩個 CS0234 | HIT | 折:using 搬到 namespace 之後、一律 `global::`,不擋名字(範圍 1、3,S49、S50)。修後五個都 26 過;另加夾具情境 s49(專案自己有 `Shop.Types` 命名空間) |
| b2 | 邊界 第 2 條 | minor | 紅測試「S21:型別名抽取——逐字識別字的型別名不帶 @」;夾具情境 s21_verbatim_identifier_listed 在修前的資料檔上實跑 | 紅測試:得到 `{'A.Z'}`,期望 `{'A.Z', 'A.event'}`;實跑:25 過、G01 與 G02 紅(清單上的 `@event` 沒受豁免) | HIT | 折(直接修):正規式型別名前可以有一個 `@`(範圍 4、S21、S50)。修後實跑 27 過。殘留:命名空間宣告裡的 `@` 不處理(測試釘住現況) |
| i1 | 整合 F1 | major | `python3.14 i1.py`(照席位四步:夾具展開、存進架構測試專案、另建一個單元測試專案、兩個都加進方案檔,在方案根跑) | 工作樹的內建指令是 `dotnet test --filter FullyQualifiedName~{method}`。A 內建指令綁單元測試那支:rc 0(架構測試專案印「No test matches」但不算錯);B 席位量的舊指令(帶 `-- RunConfiguration.TreatNoTestsAsError=true`):rc 1;C 走合約測試閘 `_run_bound_tests`:green;D 內建指令跑一條架構規則:rc 0 | HIT(席位的現象只在帶舊尾巴時重現;現在的內建指令不會) | 折:接上主線後已不成立,計劃〈不做〉第一點與要人裁第 11 項的舊描述改成現況;採用文件加一句「專案自己把指令改成帶那個尾巴的要拿掉」 |
| i2 | 整合 F2 | minor | 紅測試「S51:節點存進圖譜後 doctor 不報查無此符號」 | 修前 doctor 報三條(`Api.Contracts.Orders`、`Api.Contracts`、`Api.ContractsLegacy`) | HIT | 折:節點正文那三個例子不加反引號;S51 釘住(含對照:加回反引號會報) |
| i3 | 整合 F3 | minor | `zsh textrepro.sh`(HEAD 的 Android 採用文件與 C# 資料檔);紅測試 S43 兩條 | Android 採用文件:「new-only 改成 all:刪掉 `.lumos/arch-legacy.json`」;C# 節點正文沒有「改主意」 | HIT | 折:兩邊都改成只拿掉自己那一棧的路徑(範圍 4、5,S43) |
| i4 | 整合 F4 | minor | `zsh textrepro.sh`(修前計劃預期值表 S10、S11、S24 三列) | 來源欄還寫「第一輪折入後沒重跑」「未實跑,推定」 | HIT | 折:三列改成夾具情境的期望值與來源(第二輪 H11 實跑過);同一類的 S9、S23 一起改 |
| i5 | 整合 F5 | minor | `zsh textrepro.sh`;重數指令(r3-repro.txt「重數」一節) | 修前〈回退〉寫「現有 11 支」「六支函式」;工作樹實際:新增測試 13 支、條款綁 18 支、`_ARCH_TPL_CS_*` 常數 18 個、`_arch_tpl_cs_*` 函式 10 支 | HIT | 折:〈回退〉、附錄 B、撤除清單照重數的結果改,同一數字全文一起改 |
| i6 | 整合 F6 | minor | 紅測試「S30:四層都在 src 底下卻只給 --scope src」 | 修前訊息只講「這一版不支援專案目錄直接放在 repo 根…」 | HIT | 折:訊息先講「一層一個 --scope」並舉例(範圍 2、S30) |
| r1 | 資源 Finding 1 | minor | `python3.14 r1_sdk.py`(領域專案與 API 專案各放七支探針檔,`dotnet msbuild -getItem:Compile`) | 兩種 SDK 都編巢狀的 `Sub/bin`、`Sub/obj`,都不編專案根的 `bin`、`obj` 與點開頭的;`node_modules` 一般的 SDK 編、網頁的 SDK 不編。修前計劃〈漏報〉寫「SDK 預設也不編這些目錄」 | HIT | 折:〈漏報〉那句照實測改對;走訪改成只剪專案根的 `bin`、`obj`(範圍 4、S38),補夾具情境 s50(partial 的新半邊放在巢狀 `obj`:修前 27 過漏掉,修後紅 G01、G02) |
| r2 | 資源 Finding 2 | minor | `python3.14 r2_leak.py`(情境表換成一列錨點不存在的壞情境,數跑完多出來的 `gctl-role-*`) | 修前留 1 個,修後 0 個 | HIT | 折:展開或前置步驟失敗時先清自己建的目錄(S46 多一條) |
| a1 | 架構對齊 第 2 節 | minor | `zsh textrepro.sh`(修前命名規矩那句、HEAD 測試檔裡縮寫名的數量) | 計劃與註解寫「棧專屬的常數…不用縮寫」沒講範圍;測試檔有 25 個 `_ARCH_TPL_CS_`、`_arch_tpl_cs_` 開頭的名字 | HIT | 折(改說法,不改名):規矩與那支測試只管 `scripts/lumos`,寫進範圍 1、產生器註解與 `Systems/android-arch-template` |
| a2 | 架構對齊 第 3 節 ⚠ | minor | `zsh textrepro.sh`(`ls governance/fixtures governance/golden`) | fixtures 只有這一支夾具;golden 有 31 個目錄,都是設計審的凍結語料 | HIT | 折(不搬):golden 的內容不准動,夾具是會跟著範本重打包的測試輸入;理由寫進要人裁第 20 項與 `Systems/csharp-arch-template` |
| a3 | 架構對齊 第 4 節 | minor | `zsh textrepro.sh`(修前 `lands_in`) | 只有 csharp-arch-template、android-arch-template 兩篇 | HIT | 折:`lumos append` 補 `Systems/arch-alignment-lens` |
| a4 | 架構對齊 漏同步 1 | minor | `zsh textrepro.sh`(修前「320 份」各句) | 預期值表 S1 寫「另 320 份主線新舊比對全同」,同一份計劃〈實測〉H10 寫 288 份相同、32 份只差一行 | HIT | 折:S1 與摘要那句標明哪一次量的、補跑的結果是什麼 |
| a5 | 架構對齊 漏同步 2、3 | minor | 同 i5;`zsh textrepro.sh`(修前〈回退〉有沒有 `_arch_tpl_targets`、「兩行 WHY」) | 〈回退〉函式清單沒有 `_arch_tpl_targets`;「兩行 WHY」出現兩處,實際是三行 WHY 加一行 PITFALL | HIT | 折:同 i5 一起改,函式清單補上 |
| k1 | 回滾 第 1 條 | minor | `zsh textrepro.sh`(修前〈回退〉提到 `arch-alignment-lens` 幾次) | 0 次 | HIT | 折:核對清單補這一篇(本計劃在它正文加的那一句) |
| k2 | 回滾 第 2 條 | minor | `zsh textrepro.sh`(修前〈回退〉提到「衝突」幾次) | 0 次;席位的實跑(在副本上還原會在三支檔衝突)沒重跑,照席位收 | HIT | 折:〈回退〉補「反向還原會衝突的情形」——基準檔以還原後的測試檔現況重簽 |
| k3 | 回滾 第 3 條 | minor | `zsh textrepro.sh`(修前〈回退〉提到兩本帳的追加行幾次) | 0 次 | HIT | 折:〈回退〉補「兩本帳的追加行保留、不隨還原退掉」與做法 |

## 各組修之前列的出處清單

每組先列「同一個形狀還有幾處」,一次改完。

- **G1(c1)G03 判法**:資料檔 `ArchitectureRules.cs` 的 `IsMutableCollection` 一處(G03 是唯一用它的規則)、G03 失敗訊息一處;文字:計劃範圍 3、〈誤報〉、〈漏報〉、〈依據來源〉、條款 S48 與 S50、預期值表、採用文件同步清單(範圍 5)、要人裁第 24 項;`Systems/csharp-arch-template` 摘要一行 PITFALL 與正文一條。同形狀掃過:資料檔裡其他 `Name.StartsWith(` 都是比規則自己定的名字結尾或前綴(`NameEndsWith`、`FrameworkNamespaces`),不是拿名字猜型別的性質,不動。
- **G2(b1)名字解析**:資料檔三支 `.cs` 的 using 區塊(`Layers.cs`、`LegacyList.cs`、`ArchitectureRules.cs`)、內文三處全名(`ArchUnitNET.Domain.Architecture` 一處、`System.Text.RegularExpressions.Regex` 兩處)、專案檔註解 xunit v3 換法第 4 點的字樣、檔頭規矩;產生器 `root_reserved` 上方註解;文字:計劃範圍 1 與 3、條款 S44 與 S49、預期值表、〈依據來源〉、要人裁第 25 項;筆記正文一條加一行 PITFALL。
- **G3(r1、b2)原始碼對組件**:資料檔 `Layers.WalkScopes` 一處(舊檔清單讀取、專案檔查找都走它)、說明註解、專案檔找不到時的那句訊息(鏡像核對時才掃到,一起改);`LegacyList.Token` 一處;文字:計劃範圍 4、〈漏報〉走訪那一條、條款 S21 與 S38、預期值表;筆記摘要一行 PITFALL 的修法與正文兩條。產生器那一邊(`--print legacy` 看 git 已追蹤檔、不走目錄)不受影響,實測七支探針檔都進清單。
- **G4(c2)**:計劃〈漏報〉、〈拿不準〉(摘要)、〈依據來源〉、採用文件同步清單;筆記一行 PITFALL。
- **G5(i3)**:Android 採用文件「改主意怎麼做」一句;C# 資料檔節點正文(兩種舊檔模式共用的那一段)一行;計劃範圍 4、5,條款 S43、預期值表。
- **G6(i2、i6)**:資料檔節點正文三個反引號例子(同一行);產生器 csharp 列的 `scope_short` 一句;計劃範圍 2、條款 S30 與 S51、預期值表。Android 那列的 `scope_short` 是原句,不動。
- **G7(i1、i4、i5、a3、a4、a5、k1)**:計劃〈摘要〉、〈為什麼〉撤除清單、〈不做〉第一點、預期值表 S1、S10、S11、S24、〈回退〉、附錄 B、要人裁第 11 項、開頭欄位 `lands_in`。數字一律用指令重數(r3-repro.txt「重數」一節),同一個數字全文 grep 一起改。
- **G8(a1、a2)**:產生器命名規矩註解、計劃範圍 1、`Systems/android-arch-template` 正文一條;計劃要人裁第 20 項、`Systems/csharp-arch-template` 正文一條。
- **G9(k2、k3)**:計劃〈回退〉兩段。
- **G10(r2)**:測試檔 `_arch_tpl_cs_fixture_repo` 一處;同一支測試檔裡其他用到它的地方都經這支函式,不用各自補。

## 這一輪新加的東西與最小解

沒有新增機制:沒有新旗標、新設定鍵、新檔、新帳欄,所以沒有「不加它的最小解為什麼不夠」要寫;計劃〈審計修正紀錄〉有一行講明。加的只有條款 S48–S51 與預期值表的對應列、夾具情境表 5 列、測試裡三個樣本常數。兩個本來可能變成新機制的地方都選了不加:

- 撞名:不加「保留字清單再多一批」。折入時先寫過這一版(把 `System`、`ArchUnitNET`、`Xunit` 等加進保留字),撞到既有的對照斷言(`--root` 有一段叫 `System` 要照收)後換成改產出的寫法。
- G03:不加「不可變型別名單」。折入時先寫過多一道「實作了 `System.Collections.Immutable` 任何一個介面的不算」,準備逐道改壞時發現沒有任何輸入分得出有沒有它,而且它會放過「實作了不可變介面、卻有公開 `void Add` 的自訂型別」,拿掉。

## 修後的驗證

- `-k arch_template`:814 過 0 紅;`-k arch_target`:184 過 0 紅;`-k arch`:1227 過 0 紅(數的是斷言)。先紅那一次:766 過 43 紅。
- 夾具 dotnet 實跑(`run_fixture.py`,分批、每批一支測試程序):八種組合基線一批全綠,過數同第二輪(26、23、19、17 與 27、24、20、18);舊的 27 列分四批、紅的規則與過數全等於期望值;新的 5 列一批全綠。新的 5 列放回修前的產生器與資料檔上跑:4 列紅(s48_immutable 紅 G03、s49 編不過、s50 27 過、s21 紅 G01 與 G02),s48_mutable 照綠(它是對照)。
- 25 種故意違反(`viol_one.py`,只跑 all/full/outbox 一種組合):25 個樣本各紅在自己那一條,不符 0 個,244 秒。「乘八種組合」的全量(第二輪 162 次)這一輪沒重跑:改到的共用部分是三支檔的 using 寫法,每條規則驗一次「照樣會紅」。
- xunit v3 四處換法(`v3.py`,xunit.v3 1.1.0、`TngTech.ArchUnitNET.xUnitV3` 0.13.5):26 過。
- dotnet 次數(粗估,數的是 `dotnet test` 與 `dotnet msbuild`):修前約 26 次(c1 兩次、c2 一次、b1 五次、另兩個根兩次、c2 探針 5 次、i1 四次、r1 兩次、新情境放回修前 5 次),修後約 92 次(重現情境 8、新情境三輪共 12、基線與舊情境 35、違反 25、v3 一次、改壞 11),合計約 118 次。
- 收尾的四道檢查(`fold-check`、`lint`、`refcheck`、`spec-gate`)的結果在本檔最後一節。

## 逐道改壞(`mut.py`:在工作樹的複本 `mut/` 上改,不碰工作樹;每道之前清 `__pycache__`;原始輸出在 r3-repro.txt)

28 道:只看產出文字的 21 道、要 dotnet 實跑才看得出來的 7 道。28 道都紅在預期的那條斷言。X2 第一次沒紅,原因與處理寫在表後。

| 編號 | 改壞什麼 | 跑的子集 | 過與紅 | 翻紅的斷言 | 判定 |
|---|---|---|---|---|---|
| G1 | G03:「本身是介面」那半句拿掉 | rule_shapes | 402 過 4 紅 | S48:G03 判可變集合不比型別名字首… | 紅 |
| G2 | G03:不看索引子 setter | rule_shapes | 402 過 4 紅 | S48(同上) | 紅 |
| G3 | G03:回 bool 的 Add、Remove 不算 | rule_shapes | 402 過 4 紅 | S48(同上) | 紅 |
| G4 | G03:不看 Remove | rule_shapes | 402 過 4 紅 | S48(同上) | 紅 |
| G5 | G03:退回比型別名字首 | rule_shapes | 402 過 4 紅 | S48(同上) | 紅 |
| G6 | G03:訊息不提不可變集合 | rule_shapes | 402 過 4 紅 | S48(同上) | 紅 |
| G7 | G03:陣列那條分支拿掉 | rule_shapes | 402 過 4 紅 | S48(同上) | 紅 |
| U1 | 一行 using 寫回 namespace 之前 | rule_shapes | 398 過 8 紅 | S49:Layers.cs 的 using 都寫在 namespace 那一行之後 | 紅 |
| U2 | 一行 using 不帶 global:: | rule_shapes | 398 過 8 紅 | S49:每一行 using 的命名空間都帶 global:: | 紅 |
| U3 | 內文一處全名不帶 global::(System) | rule_shapes | 402 過 4 紅 | S49:內文寫到的全名都帶 global:: | 紅 |
| U4 | 內文一處全名不帶 global::(ArchUnitNET) | rule_shapes | 398 過 8 紅 | S49(同上) | 紅 |
| U5 | 把撞名的根加進保留字(回到換掉的那種修法) | rule_shapes | 403 過 3 紅 | S49:--root 'Types' 照收 | 紅 |
| W1 | 走訪:凡是叫 bin、obj 的都不進去 | legacy_shape | 62 過 2 紅 | S38:bin 與 obj 只在專案根才不進去 | 紅 |
| W2 | 走訪:不看這一層有沒有專案檔 | legacy_shape | 62 過 2 紅 | S38(同上) | 紅 |
| K1 | 型別名抽取不認 @ | legacy_shape | 62 過 2 紅 | S21:逐字識別字的型別名不帶 @ | 紅 |
| N1 | 節點正文的命名空間例子加回反引號 | basic | 55 過 1 紅 | S51:節點存進圖譜後 doctor 不報查無此符號 | 紅 |
| N2 | 節點正文的改主意改回刪整個檔 | legacy_modes | 7 過 1 紅 | S43:節點正文…只拿掉這篇範圍底下的路徑 | 紅 |
| N3 | xunit v3 換法第 4 點的字樣不帶 global:: | basic | 55 過 1 紅 | S44:專案檔的註解寫明 v3 要換哪四處 | 紅 |
| A1 | Android 採用文件的改主意改回刪整個檔 | legacy_modes | 7 過 1 紅 | S43:Android 採用文件…只拿掉自己那一棧的路徑 | 紅 |
| S1 | --scope src 的訊息改回原句 | scope_layers | 14 過 1 紅 | S30:四層都在 src 底下卻只給 --scope src | 紅 |
| R1 | 夾具展開失敗時不清目錄 | fixture_scenarios | 80 過 1 紅 | S46:前置步驟套不上時…不留暫存目錄 | 紅 |
| X1 | G03:陣列那條分支拿掉(實跑 s48_mutable) | fixture_scenarios+dotnet | 83 過 1 紅 | S48:九個成員各自被 G03 點名,沒被點名 `AnArray` | 紅 |
| X2 | G03:「本身是介面」那半句拿掉(實跑 s48_mutable) | fixture_scenarios+dotnet | 83 過 1 紅 | S48:九個成員各自被 G03 點名,沒被點名 `ADerived` | 紅(補樣本之後) |
| X3 | G03:不看索引子 setter(實跑 s48_mutable) | fixture_scenarios+dotnet | 83 過 1 紅 | S48:九個成員各自被 G03 點名,沒被點名 `ASegment` | 紅 |
| X4 | G03:不看回傳型別(實跑 s48_immutable) | fixture_scenarios+dotnet | 82 過 1 紅 | S48:實跑 s48_immutable_collections_ok | 紅 |
| X5 | 走訪:巢狀的 obj 不進去(實跑 s50) | fixture_scenarios+dotnet | 82 過 1 紅 | S50:實跑 s50_partial_new_half_in_nested_obj(27 過,期望紅 G01、G02) | 紅 |
| X6 | 型別名抽取不認 @(實跑 s21) | fixture_scenarios+dotnet | 82 過 1 紅 | S21:實跑 s21_verbatim_identifier_listed(紅 G01、G02,期望全綠) | 紅 |
| X7 | Layers.cs 的 using 搬回 namespace 之前(實跑 s49) | fixture_scenarios+dotnet | 82 過 1 紅 | S49:實跑 s49_sibling_namespace_named_types(編不過) | 紅 |

- **X2 第一次沒紅**(84 過 0 紅):當時樣本裡的介面成員只有內建的 `IList<string>`、`ICollection<string>`,它們自己就宣告了 `Add`、`Clear`,「本身是介面就算」那半句對它們是多餘的,拿掉也照樣被點名;只有文字斷言 G1 守著。那半句真正管到的是自訂的子介面(`interface ILines : IList<string> { }`,自己沒宣告任何修改成員)。處理:樣本補第九個成員 `ILines ADerived`,重跑 X1–X4 四道,X2 紅在 `ADerived`。兩次的輸出都抄在 r3-repro.txt。
- 文字的 21 道是在補第九個成員之前跑的;補的只有樣本常數與成員名單(實跑那一半才用到),那 21 道守的斷言沒動,沒有重跑。

## 鏡像核對

對著 `git diff --no-ext-diff`(七支檔;`docs/.governance-log.jsonl` 多的一行不是折入造成的,沒碰)逐項查「改掉的舊說法還剩幾處」,用 `mirror.sh` 掃計劃、三篇 Systems 筆記、資料檔、Android 採用文件、產生器(輸出抄在 r3-repro.txt),再人工判每一處是歷史敘述還是漏改。

| 改動 | 計劃各節 | 預期值表 | 〈回退〉 | 附錄 | 資料檔說明 | Systems 筆記 | Android 採用文件 |
|---|---|---|---|---|---|---|---|
| G03 判法 | 範圍 3、誤報、漏報、依據來源、S48、S50、要人裁 24:一致。剩下兩處「名字不以 ReadOnly 開頭」都是講修前 | S48、S50 三列 | 不涉及(沒有新名字要撤) | D 的沒重跑清單有 | 註解與訊息已改 | csharp-arch-template 摘要 PITFALL、正文一條 | 不涉及 |
| using 寫法 | 範圍 1、3,S44、S49,要人裁 25:一致 | S44、S49 兩列、S50 一列 | 不涉及 | — | 檔頭規矩、三支檔註解、v3 換法第 4 點 | csharp-arch-template 正文兩處(using 寫法、v3 字樣) | 不涉及 |
| 走訪只剪專案根 | 範圍 4、漏報、S38:一致 | S38、S50 一列 | 不涉及 | — | `WalkScopes` 註解;**專案檔找不到那句訊息還寫「bin、obj…不找」,這次掃到、已改成「專案根的 bin 與 obj」** | 摘要 PITFALL 的修法、正文一條 | 不涉及 |
| 逐字識別字 | 範圍 4、S21 | S21 一列、S50 一列 | 不涉及 | — | `Token` 註解 | 正文一條 | 不涉及 |
| 改主意只刪自己那一棧 | 範圍 4、5,S43。剩三處「刪掉清單檔」都是引修前的句子 | S43 | 不涉及 | — | 節點正文一行 | android-arch-template 摘要既有的「各棧共用」WHY 不用動 | 已改 |
| `--scope src` 訊息 | 範圍 2、S30。剩兩處舊訊息是〈實測〉J9 與預期值表的「修前」欄 | S30 | 不涉及 | — | 不涉及(字樣在產生器) | csharp-arch-template 正文補「一層給一個」;android-arch-template 講的是「那句說法只存在表裡一份」,不引原文,不用動 | 不涉及 |
| 節點正文不加反引號 | S51 | S51 | 不涉及 | — | 節點正文 | 不涉及 | 不涉及 |
| 內建指令現況 | 不做第一點、範圍 5 採用文件清單、依據來源、要人裁 11。`TreatNoTestsAsError` 剩下的幾處:F7 是第一輪的實測紀錄(講的是方案檔沒加測試專案,另一件事)、J7 與其他是講現況 | 不涉及 | 不涉及 | — | 不涉及 | 不涉及 | 不涉及 |
| 數字重數 | 摘要、撤除清單、範圍 1。剩下的「六支函式」一處(範圍 1 機制 1 的最小解)講的是 Android 那六支 `_arch_tpl_*` 函式,不是這批數字;「兩行 WHY」一處(撤除清單)講的是只撤 C# 時留下的那兩行,是對的 | S46 的列數 32 | 13 支、18 個、10 支、補 `_arch_tpl_targets`、補 arch-alignment-lens | B 的計數 | 不涉及 | 不涉及 | 不涉及 |
| 320 份 | 摘要標明哪一次量的;剩一處「全同」是標明「原型當時」的那句 | S1 | 不涉及 | D | 不涉及 | 不涉及 | 不涉及 |
| 回退兩段 | — | 不涉及 | 已補 | — | 不涉及 | 不涉及 | 不涉及 |
| 命名規矩的範圍 | 範圍 1 | 不涉及 | 不涉及 | — | 不涉及(註解在產生器,已改) | android-arch-template 正文一條已補 | 不涉及 |
| 夾具放哪 | 要人裁 20 | 不涉及 | 不涉及 | — | 不涉及 | csharp-arch-template 正文一條已補 | 不涉及 |

- `Systems/arch-alignment-lens`:這一輪沒有要改它的地方(它講 C# 的只有指路的一句,產生器的開關數與棧名沒變);計劃 `lands_in` 與〈回退〉補列它,是因為本計劃稍早就在它正文加過那一句。
- 情境表列數:計劃裡「27 列」剩四處,兩處是第二輪的紀錄(摘要與 H11),兩處是「第二輪的 27 列加這一輪的 5 列」。
- 掃完沒有剩下的佔位字。

## 沒做與拿不準

- 沒重跑的:25 種違反乘八種組合的全量(只跑一種組合);Android 輸出 320 份新舊比對(改到產生器的只有 csharp 那列的一句訊息與註解,靠既有的 Android 測試照綠);大檔的時間與記憶體;xunit.v3 4.0.4 的換法(只重跑 1.1.0);k2 的「還原會在三支檔衝突」是席位的實跑,沒重做。
- `-k arch` 那一次是在最後幾處文字修改(資料檔兩句註解與訊息、計劃填數字、兩篇筆記正文)之前起跑的;那幾處改完後另跑了 `-k arch_template` 與 `-k arch_target` 確認。
- c2 的原因只查到「頂層敘述的進入點方法本體的相依沒被算進來」,函式庫內部哪一步略過的沒查到底。
- 要人裁新增三項:第 24 項(G03 看公開面,還是照 CA2227 列名單)、第 25 項(撞名靠產出的寫法、不擋名字)、第 26 項(走訪照舊一律不進 `node_modules`,一般的 SDK 其實會編它)。另改寫兩項:第 11 項(內建指令假紅,改成現況)、第 20 項(補為什麼不放 `governance/golden/`)。
- `scripts/test_lumos.py` 有改,基準檔沒簽(交編排者)。
- 整合席報告的〈副作用〉自報在自己的臨時 repo 跑過會寫家目錄的安裝指令;折入沒有處理這件事,交編排者看。
- 沒有新增、搬移或刪除 repo 裡的檔(除了這一輪的三份卷證)。

## 收尾檢查

折完之後在工作樹跑的(輸出抄在 r3-repro.txt):

- `python3.14 scripts/lumos fold-check <計劃>`:rc 1。內容是 75 條「正文提到、摘要沒提」的提醒(路徑與檔名類)加一條鏡像段複查提示(審計修正紀錄),沒有別種問題;上一輪同樣是 rc 1、63 條同型。鏡像段的複查就是上面〈鏡像核對〉那一節。
- `lumos lint`:計劃、`Systems/csharp-arch-template`、`Systems/android-arch-template`、`Systems/arch-alignment-lens` 都是 0 問題。
- `lumos refcheck <計劃> --repo .`:對得上 25、不存在 0、行號超出 0、計劃標了將新增 1(C# 採用文件,實作時才寫)。
- `lumos spec-gate Projects/CSharp架構守衛_計劃`:rc 0、風險高(預期);依據來源 41 列、範圍覆蓋 6 項都有;條款 46 條,綁了測試的 31 條全綠、靠人 11 條、懸空 4 條(S12、S26、S29、S39,綁的三支文件測試是範圍 5 落地時才寫的,這一輪之前就懸空);預期值表 86 列(指紋 585af8107dc9,推送前要簽)。
- 測試子集:`-k arch_template` 814 過 0 紅、`-k arch_target` 184 過 0 紅、`-k arch` 1227 過 0 紅。
