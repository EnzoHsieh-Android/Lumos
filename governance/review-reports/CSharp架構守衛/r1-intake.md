preflight-4: ran

# r1 收貨紀錄(CSharp架構守衛,設計審第一輪,2026-12-08)

前掃的逐條對照在同目錄 `r1-preflight.md`。這份記四件事:修前先查世界、每條發現的機械重現、各組修之前列的出處清單、這一輪新加的檢查逐道改壞的結果。原始輸出另存同目錄 `r1-repro.txt`;腳本在 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/`(暫存區,重開機會清,所以輸出與腳本原文都抄進 r1-repro.txt)。

編號照各席報告裡的順序:正確性 F1–F9 記 c1–c9、邊界 Finding 1–6 記 b1–b6、整合 F1–F8 記 i1–i8、資源 F1–F5 記 r1–r5、回滾四條記 k1–k4、架構對齊不對齊 1–3 記 a1–a3,共 35 條(major 13、minor 22;各席寫 blocking 是的共 13 條:c1–c7、i1–i3、r1、r2、k1)。

環境:dotnet 9.0.117、ArchUnitNET 0.13.5、xunit 2.9.3、net9.0;一律帶 `MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`-p:UseSharedCompilation=false`。「修前」是折入前的工作樹版本(複本在 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/before/`),「修後」是這一輪折完的工作樹。C# DDD 範本複本每個情境重新複製一份。

## 先查世界

網頁內容只當資料。每組一行,底稿在 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/research.md`(同一批網址)。

PRIOR-ART: G2 主詞為空——ArchUnitNET 0.11.0 起預設要求規則有命中(判法是結果筆數為零),`WithoutRequiringPositiveResults()` 把這個要求關掉;沒有「只對某幾類主詞放寬」的現成開關,所以逐條規則式自己決定帶不帶。採用。來源:https://github.com/TNG/ArchUnitNET/releases/tag/0.11.0 、https://github.com/TNG/ArchUnitNET/pull/201 、https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Fluent/ArchRuleCreator.cs
PRIOR-ART: G4 泛型名字——ArchUnitNET 的 `Name` 取自組件裡的型別名(泛型帶反引號加個數),`HaveNameEndingWith`、`HaveNameMatching` 都比這個名字,`HaveNameMatching` 是不錨定的正規式比對;巢狀型別的全名用 `+` 接。沒有「忽略泛型尾巴」的現成比對,所以改用正規式自己讓過尾巴。採用(正規式那條路);排除:直接用 `HaveNameEndingWith`(原始碼看得出會漏泛型)。來源:https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Loader/DomainResolver.cs 、https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Domain/Extensions/NamingExtensions.cs 、https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Fluent/Syntax/Elements/ObjectConditionsDefinition.cs
PRIOR-ART: G5 命名空間——C# 的區塊命名空間一支檔可以多個、可以巢狀;檔案範圍的寫法一支檔只能一個(CS8954)、不能跟區塊式混用(CS8955)。照大括號深度累加前綴就是語言規格的意思;`#if` 兩邊各開一個宣告是前置處理之後才定得下來的,不解析條件編譯就判不了,所以這種檔報出來讓人拆。採用。來源:https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/namespace
PRIOR-ART: G8 走訪——.NET 的 `SearchOption.AllDirectories` 會跟進目錄連結、連結繞圈時可能列不完(dotnet/runtime#52666 還開著);Unix 上符號連結標成 `ReparsePoint`;.NET SDK 預設不編 `bin`、`obj` 與點開頭的目錄,Web SDK 另排除 `node_modules`。剪枝清單照 SDK 的預設排除。採用。來源:https://github.com/dotnet/runtime/issues/52666 、https://github.com/dotnet/runtime/blob/main/src/libraries/System.Private.CoreLib/src/System/IO/EnumerationOptions.cs 、https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#defaultitemexcludes
PRIOR-ART: G6 專案參考——SDK 樣式的專案參考預設會傳遞(`DisableTransitiveProjectReferences` 才關掉),所以「基礎設施只寫應用專案」是合法寫法,規則改成「只准清單內、可以少」。採用。資料庫驅動沒有查到「所有資料存取套件」的官方清單,只能列常見幾家、講明是清單。來源:https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#disabletransitiveprojectreferences
PRIOR-ART: G7 方案檔與中央套件管理——方案層級的 `dotnet test` 只跑方案裡的測試專案;「方案裡一個測試專案都沒有時回什麼」文件沒有明文,實跑是 rc 0(重現表 i1)。中央套件管理下套件參考帶 Version 是 NU1008,版本要寫在 `Directory.Packages.props`。工具這邊擋不到(產生器不寫檔、不呼叫 dotnet),所以寫進說明、註解與採用文件。採用。來源:https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-vstest 、https://learn.microsoft.com/en-us/nuget/reference/errors-and-warnings/nu1008 、https://learn.microsoft.com/en-us/nuget/consume-packages/central-package-management
PRIOR-ART: G1 範圍涵蓋四層——沒有外部做法可借(這是產生器自己的參數跟產出的測試對不對得上);沿用同一支產生器既有的做法「產出的宣告交給讀宣告的函式再讀一次,對不上就拒絕」的精神:產出的測試會去找什麼,產生器就先確認找得到。來源:本 repo `Systems/android-arch-template` 的〈產生器〉一節
PRIOR-ART: G3 開關拿掉依賴、G9 退路、G10 --node——都是這份設計內部的一致性(開關宣稱跟產出對不上、退路清單跟程式對不上、空字串的舊行為),沒有外部做法可查;以修前的實跑當依據(重現表 c3、b6、k1、k3)。保留字清單照 C# 語言參考的關鍵字第一張表(情境關鍵字不列)。來源:https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/
PRIOR-ART: 存量的另一種官方做法——ArchUnitNET 有 `FreezingArchRule`(存下當下的違規清單、之後只報新增的;NetArchTest 沒有對應功能)。不採用:它記的是違規不是檔案路徑,跟架構對齊共用的 `.lumos/arch-legacy.json` 接不上,自己寫的反射類與專案檔規則它凍不了;沒有實跑過它。計劃裡「沒有現成的官方做法」那句已改成「依檔案路徑豁免沒有現成做法」,並列進要人裁第 16 項。來源:https://github.com/TNG/ArchUnitNET/blob/0.13.5/ArchUnitNET/Fluent/Freeze/FreezingArchRule.cs 、https://github.com/TNG/ArchUnitNET/issues/531

## 重現表

一列一條發現。判定欄:HIT 是照席位說的輸入重現到同一個結果;採信是沒重跑、照席位的實跑結果收(欄裡寫了為什麼沒重跑);沒有 MISS。

| 編號 | 席位原編號 | 嚴重度 | 重現指令 | 修前輸出摘要 | 判定 | 處置 |
|---|---|---|---|---|---|---|
| c1 | 正確性 F1 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c1:RefundPolicy 搬到 Shop.Domain.Policies,all/full/outbox)` | 24 過 1 紅:N04 | HIT | 折:逐條決定哪些規則式不要求有對象、兩種模式一致(範圍 3 逐條表、S37);A00 兩種模式都有。修後 26 過;整層空時 A00 與 N03 紅 |
| c2 | 正確性 F2 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/py_repro.py before;python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c2)` | 產生器 rc 0;存檔後 23 過 2 紅:P02、P03 | HIT | 折:產生器擋:四支層專案檔沒全落在範圍底下就 rc 2 並點名(範圍 2、S30);S2、S27 改四個範圍。修後 rc 2 |
| c3 | 正確性 F3 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c3:四個型別改名,all/lite/none)` | 14 過 2 紅:N02、N04 | HIT | 折:lite 的 N04 改排除 record、none 的 N02 只留控制器、G07 改成要 events=outbox、G03 在 none 不算領域事件;Anchors 只列用得到的(範圍 3、S34)。修後 17 過 |
| c4 | 正確性 F4 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c4_miss:五個帶泛型參數的違規)` | 25 過 0 紅(全漏);另 c4_false:合規的 TierPolicy<T> 讓 N04 誤紅 | HIT | 折:名字比對一律經 NameEndsWith(讓過反引號加個數的尾巴),G04 去尾巴再比(範圍 3、S35)。修後 D01、D02、G04、N01、N02 紅;誤紅那例 26 過 |
| c5 | 正確性 F5 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c5_new:清單外新檔兩個並列的 namespace 區塊)` | 7 過 19 紅 | HIT | 折:照大括號算命名空間(巢狀累加、並列各算),判不出來的逐檔收集、由 L00 一次報(範圍 4、S21)。修後 27 過 |
| c6 | 正確性 F6 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c6:基礎設施專案拿掉對領域專案的直接參考)` | 24 過 1 紅:P03 | HIT | 折:專案參考改成差集比(可以少、不可以多),規則文字照寫(範圍 3、S36)。修後 26 過;對照 c6_extra(多一條清單外的)P02 紅 |
| c7 | 正確性 F7 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c7:應用專案掛 Dapper 並下 SQL)` | 25 過 0 紅(漏) | HIT | 折:前綴清單補到十二個(含 Npgsql、MySqlConnector、MongoDB.Driver、Dapper 等),規則文字與採用文件講明是清單、專案自己補(範圍 3、5,S36)。修後 A06、P02 紅 |
| c8 | 正確性 F8 | minor | `grep -n 剛好有一塊 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/before/scripts/templates/csharp-arch-target.md` | 第 9 行「每組開關都要剛好有一塊成立」 | HIT | 折:資料檔檔頭改成「被用到、卻沒有任何一塊成立才拒絕(沒被用到的名字不查)」 |
| c9 | 正確性 F9 | minor | `讀 scripts/lumos 的 _arch_tpl_legacy_file_csharp(回傳 _arch_code_file(f) or f.endswith(".cs"))` | 收的是架構對齊會審的每支檔,不只專案檔 | HIT | 折:S7、預期值表 S7、範圍 5 改寫成實際收的範圍;收檔行為不改(見 r3) |
| b1 | 邊界 1 | minor | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/py_repro.py before` | --root class、Shop.string、namespace、int、3000 個字都 rc 0 | HIT | 折:csharp 那列加保留字集合與長度上限 200(範圍 1、S31);android 不變。修後都 rc 2 |
| b2 | 邊界 2 | minor | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/py_repro.py before(直接叫 _arch_tpl_compose)` | 名字帶數字、內文有佔位字兩種都收下,{{NEW2}}、{{ROOT}} 原樣漏進產出 | HIT | 折:frag 名字只收大寫字母與底線、內文不得含佔位字(範圍 1、S19)。修後兩種都拒絕 |
| b3 | 邊界 3 | minor | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c5_ifdef_new)` | 7 過 19 紅;訊息含「移出舊檔清單」 | HIT | 折:同 c5;L00 的訊息依在不在清單上分開講 |
| b4 | 邊界 4 | minor | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 b4:清單上 Weight<T> 違規、清單外合規的 Weight<T,TUnit>)` | 25 過 1 紅:G06(舊檔失去豁免) | HIT | 折:跟 c4 同一個修法的另一面:抽型別名時帶個數、判舊檔時不抹掉(範圍 4、S21)。修後 27 過;對照(舊檔移出清單)G06 紅 |
| b5 | 邊界 5 | minor | `同 c2` | 同 c2 | HIT | 折:同 c2 |
| b6 | 邊界 6 | minor | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 c3_full_none:事件相關三個型別改名,all/full/none)` | 20 過 3 紅:G03、G07、N02 | HIT | 折:none 定義成「沒有領域事件機制」寫進範圍 3 與資料檔檔頭;規則數 full/none 改 22。修後 23 過 |
| i1 | 整合 F1 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/i1i5.py` | 方案沒加測試專案:dotnet test rc 0、沒有任何測試結果;加 TreatNoTestsAsError 也 rc 0;dotnet sln add 之後 rc 1、D01 紅 | HIT | 折:存放說明與產出專案檔註解寫明 dotnet sln add 並確認測試數不是零(S33);採用文件要寫(範圍 5、S39) |
| i2 | 整合 F2 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 i2:領域專案檔加套件參考、專案檔在清單上)` | 25 過 1 紅:P01 | HIT | 折:new-only 時專案檔列在舊檔清單上就跳過那一條(範圍 4、S36、S40);〈不做〉那句改掉。修後 27 過;對照(移出清單)P01 紅 |
| i3 | 整合 F3 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 i3:new-only 只給領域層,應用層有既有的 OldThingDto)` | 23 過 3 紅:D01、P02、P03 | HIT | 折:同 c2 |
| i4 | 整合 F4 | minor | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/py_repro.py before` | rc 2「少於兩段(一段的範圍太寬,寫到模組或套件那層)」 | HIT | 折:csharp 的訊息改成「這一版不支援專案目錄直接放在 repo 根…」,寫進〈不做〉與範圍 5;android 字樣不變(S30) |
| i5 | 整合 F5 | minor | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/i1i5.py` | 加 Directory.Packages.props 後還原失敗 NU1008,點名四個套件 | HIT | 折:產出專案檔註解與採用文件寫明拿掉 Version(S33、範圍 5) |
| i6 | 整合 F6 | minor | `沒重跑;讀 scripts/lumos 的 _NODEHOME_CODE_EXTS(含 .cs)` | 採信席位的實跑(lumos home check --staged 報 3 條) | 採信 | 折:採用文件寫明放 tests/ 底下(範圍 5、S39);附錄 D 記這條沒重跑 |
| i7 | 整合 F7 | minor | `grep -c _ARCH_TPL_CS_CONVENTIONS(對 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/before 的兩支檔)` | scripts/lumos 0 筆、test_lumos.py 3 筆 | HIT | 折:撤除清單、〈回退〉、附錄 B 都改成寫在測試檔底下 |
| i8 | 整合 F8 | minor | `grep 三支技能文件(輸出在 out/misc-repro.txt)` | reference.md 第 119 行、06 第 49 行各一處;target-arch-ddd-template.md 提到 C# 的行數 0 | HIT | 折:三處列進範圍 5 的同步清單;預期值表 S3、S5 的來源改寫成「當時的改壞是對舊實作做的、之後沒重跑」 |
| r1 | 資源 F1 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/scen.py before(情境 r1:node_modules 放 24000 個檔加一條指回上層的連結)` | 26 過;測試階段 5 秒 | HIT | 折:WalkScopes 只走一次、跳過 bin/obj/node_modules/點開頭/連結目錄(範圍 3、S38)。修後 27 過;396 毫秒 |
| r2 | 資源 F2 | major | `同 c5、b3` | 同 c5、b3 | HIT | 折:同 c5 |
| r3 | 資源 F3 | minor | `沒重跑 4 萬檔;讀 _ARCH_TPL_PRINTS 的順序與 _arch_tpl_legacy_file_csharp` | 採信席位的數字(4 萬檔預覽 40,573 行) | 採信 | 放行:跟 Android 那列既有行為一致(預覽順序、清單收架構對齊會審的檔),--print <段名> 取單段就繞得過;清單也給架構對齊用,只收 .cs 會讓兩邊不一致。寫進〈不做〉;S7 文字照 c9 改對 |
| r4 | 資源 F4 | minor | `沒重跑 1 萬個違規` | 採信席位的數字(20,038 行、1.27MB) | 採信 | 放行:ArchUnitNET 的行為;截斷要包一層自訂的斷言,是新機制,而最小解(把輸出導到檔案)就夠。寫進〈實務隱患〉誤報那一段 |
| r5 | 資源 F5 | minor | `沒重跑席位的 1.2 萬與 6 萬型別;自己量了 r1 那一段` | 採信席位的數字;自己的數字見 r1 | 採信 | 折:〈驗證深度〉加規模一條(標明哪些是席位的數字、哪些是這次量的),加 REVISIT 2027-03-05 |
| k1 | 回滾 1 | major | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/py_repro.py before(拿掉 csharp 列後直接叫 _arch_tpl_stack_mismatch);python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/k1_retire.py` | 防呆對只有 .cs 的範圍回 None;只撤程式不動測試時 t_arch_template_stack_scope_mismatch 等靠 csharp 列的測試紅 | HIT | 折:撤除清單改寫並在副本實做一次:防呆的測試一起撤、留在程式裡但走不到的幾段明列、加回頭條件(RETIRE-IF、〈回退〉、〈實測〉F9) |
| k2 | 回滾 2 | minor | `grep -c(對 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/before/scripts/lumos)` | _ARCH_TPL_FRAG_RE 2 筆、_ARCH_TPL_NUM 2 筆,修訂版四的清單都沒提 | HIT | 折:〈回退〉改成以反向還原功能提交為主,清單降成核對用並補齊 |
| k3 | 回滾 3 | minor | `python3.14 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/py_repro.py before` | android 與 csharp 的 --node '' 都 rc 0 | HIT | 折:改成只有 None 才補預設(範圍 1、S32),Android 與 C# 各一條測試。修後都 rc 2 |
| k4 | 回滾 4 | minor | `沒重跑` | 採信席位的實跑(重跑 --print legacy 會把畢業的檔放回清單) | 採信 | 放行:主線 Android 那列就是這樣(產生器只印不寫、靠預覽那句「採用之後不要重產」);要擋得讓產生器去讀既有的清單檔,是新機制,兩個棧要一起設計。寫進〈不做〉並加 REVISIT 2027-03-05 |
| a1 | 架構對齊 1 | minor | `讀修前 scripts/lumos 的 _ARCH_TPL_STACKS` | csharp 的 test_where 是 lambda;android 的收檔函式沒有字尾 | HIT | 折:欄位一律放具名函式(_arch_tpl_test_where、_arch_tpl_test_where_csharp);命名慣例寫進表上方註解與範圍 1。Android 既有函式不補字尾(改名動到主線測試與筆記,換不到行為) |
| a2 | 架構對齊 2 | minor | `讀 csharp 那列的開關表` | "modules": ("multi",) | HIT | 放行:編排者已裁(要人裁第 14、15 項):留著只收 multi,日後補 single 時既有指令不用改 |
| a3 | 架構對齊 3 | minor | `讀 _RG_SRC_EXTS、_TG_SRC_EXTS 的用途` | 兩份都是「那道守衛看得懂哪些語言」 | HIT | 放行:語意不同:那兩份日後各自加語言,共用會連帶改到棧別判定。理由寫進表上方註解與範圍 2,不改程式 |

- 折入 30 條:c1、c2、c3、c4、c5、c6、c7、c8、c9、b1、b2、b3、b4、b5、b6、i1、i2、i3、i4、i5、i6、i7、i8、r1、r2、r5、k1、k2、k3、a1。
- 放行 5 條:r3、r4、k4、a2、a3(理由在各列)。
- 重現不到的 0 條。
- 我(作者)跟編排者預設處置不同的:沒有。a1 是「部分折」:lambda 改具名函式、命名慣例寫明,但 Android 既有函式不補字尾。a3 照預設放行,理由是那兩份常數的語意不同(不是「既有常數語意相同」的情形)。

## 各組修之前列的出處清單

同一條規則、同一種說法的每個出處,修的時候一起改;下一輪核對漏網用。

- **G1 範圍涵蓋四層(c2、i3、b5、i4)**:`scripts/lumos` 的 `_arch_tpl_scope_error`(一段範圍的說法)、`_arch_tpl_scopes`(轉交說法)、`cmd_arch_template`(叫新檢查的位置,在算舊檔清單之前所以 `--print legacy` 也擋);計劃 S2、S27 的示範指令、預期值表 S2、S27、範圍 2、範圍 5、〈不做〉;測試輔助 `_arch_tpl_cs_repo`(補三支層專案檔)、`t_arch_template_stack_scope_mismatch`(C# 案例改四層)。反向案例:四層都給 rc 0、多給一個範圍照收、android 單一範圍照收、範圍底下別的專案檔不算。
- **G2 主詞為空(c1)**:資料檔每一條 `.Check(Arch)` 的規則式(26 條左右,逐條歸類在計劃範圍 3)、frag `LENIENT` 的說明、A00 的塊條件;計劃範圍 3、4、S6、S22、S37、〈驗證深度〉那句「沒實測」;`Systems/csharp-arch-template` 的 PITFALL。反向案例:整層主詞在 all 仍要求有對象(改壞 D04)。
- **G3 開關依賴(c3、b6)**:資料檔 N04(值物件標記)、N02(事件處理)、G03(領域事件)、G07(領域事件)、T02、T03、`Anchors` 六個型別的塊條件、N02 與 G07 的規則行;計劃範圍 3 的開關說明與規則數、S20、S34、預期值表 S20、S25;`Systems/csharp-arch-template`〈開關與規則數〉;資料檔檔頭的規則數。
- **G4 泛型(c4、b4)**:資料檔每一處名字比對(D01、D02、N01 兩條、N02 兩條、N04、G04 的反射)、`LegacyList.cs` 的型別宣告正規式與 `IsLegacy`;計劃範圍 3、4、S21、S35。反向案例:`DtoFactory` 不中、同名不同個數移出清單後照紅。
- **G5 命名空間(c5、b3、r2)**:`LegacyList.cs` 的 `TypeNames`(原本丟例外的那段)、`NamesIn`(新)、L00(新);計劃範圍 4、S21、〈不做〉那句、預期值表 S21、`Systems/csharp-arch-template`〈舊檔清單怎麼接〉。反向案例:單一命名空間的檔照舊、檔案範圍寫法照舊。
- **G6 規則文字與測試(c6、c7、i2)**:資料檔 P01–P03 的測試與 P02、P03、A05、A06 的規則行、`FrameworkNamespaces`、frag `LEGACY_PROJECT`;計劃範圍 3、4、〈不做〉「P 組…不涉及型別豁免」那句、S36、S40。反向案例:多一條清單外的專案參考照紅、專案檔移出清單照紅、`Dapperish` 不中。
- **G7 方案檔、中央套件管理、測試專案放哪(i1、i5、i6)**:`scripts/lumos` 的存放說明(原 lambda,改具名函式)、資料檔專案檔開頭的註解;計劃範圍 3、5、S33、S39、〈實務隱患〉漏報。
- **G8 走訪(r1、r5)**:資料檔兩處整棵樹走訪(`LegacyList` 新檔集合用的範圍檔列舉、專案檔規則找專案檔)收成 `WalkScopes` 一處;計劃範圍 3、S38、〈驗證深度〉、REVISIT。
- **G9 退路(k1、k2、i7)**:計劃 RETIRE-IF 的撤除清單、〈回退〉、附錄 B「主線沒有、原型新增」那一行、附錄 B 測試支數那一行。
- **G10 --node(k3)**:`cmd_arch_template` 補預設那一行;計劃範圍 1;兩個棧各一條測試。
- **同族掃過但沒改的**:android 那列的 `--root`(不查保留字,主線既有行為,測試有對照)、android 的一段範圍字樣(不變,測試有對照)、`_arch_tpl_legacy_file_csharp` 收檔範圍(r3 放行)。

## 這一輪新加的東西與最小解

- 範圍涵蓋四層的檢查(`_arch_tpl_layers_csharp`、表欄 `scope_check`):只寫文件不夠,修訂版四自己的示範指令就踩到(重現表 c2)。
- `--root` 保留字與長度(表欄 `root_reserved`、`root_max`):不查的話產出編不過的命名空間、寫不進檔案系統的檔名(重現表 b1)。
- L00 測試:判不出來的檔若默默照新檔檢查,清單上的舊檔悄悄失去豁免(重現表 c5、b3 的修前是更糟的整組紅)。
- 其餘(逐條寬容、開關條件、NameEndsWith、差集比、前綴清單、LEGACY_PROJECT、WalkScopes、frag 兩道、--node)是改既有檢查的寫法或補既有檢查的洞,沒有新旗標、新設定鍵、新帳欄。

## 修後的驗證

- 三個子集(輸出在 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/out/`):`-k arch_template` 544 過 0 紅、`-k arch_target` 184 過 0 紅、`-k arch` 957 過 0 紅。測試先行時先看到 123 條斷言紅(`out/k-arch_template-red.out`)。
- 八種組合基線(`combos.py base`):all 26、23、19、17 過;new-only 27、24、20、18 過;八種都 rc 0。
- 25 種故意違反 × 八種組合(`combos.py viol`,該組合有那條規則才跑):162 次,150 次都紅在對應那一條(142 次只紅那一條;A03 另多紅 A04(8 次));另 12 次是 new-only 的 P01–P03 樣本,改的是列在舊檔清單上的專案檔,照新規則跳過、全綠(把專案檔移出清單後會紅的對照是 F6 那一列)。各組合跑的樣本數:all-full-outbox 25、all-full-none 22、all-lite-outbox 18、all-lite-none 16、new-only-full-outbox 25、new-only-full-none 22、new-only-lite-outbox 18、new-only-lite-none 16。
- 各發現的修後結果(`scen.py after`、`py_repro.py after`):見計劃〈實測〉第四張表 F1–F12;每列的原始輸出在 r1-repro.txt。
- 只撤 C# 實做一次(`k1_retire.py`,在工作樹副本):只撤程式與資料檔、測試不動時 `-k arch_template` 140 過 148 紅、`-k arch_target` 181 過 2 紅(紅的都是靠 csharp 列的測試;單獨跑 `-k arch_template_stack_scope_mismatch` 是 8 過 4 紅,其中一條是整支丟例外);照清單拿掉 21 個名字(測試 10 支加輔助)後 `-k arch_template` 103 過 0 紅、`-k arch_target` 181 過 0 紅;留下的硬套防呆對只有 .cs 的範圍回 None。
- 修完後對大型與深層巢狀輸入量一次(`perf.py`,new-only):基線測試階段 387 毫秒;加一支 150 層巢狀命名空間的檔、一支 2000 個並列命名空間共 20000 個泛型型別的檔、一支單行 300 萬字字串字面值的檔之後,不在清單上與列進清單都是 27 過、測試階段 3 秒,子程序最大常駐記憶體 419MB → 463MB;150 層最深的型別改成違規名並移出清單,D01 紅、訊息是完整的 150 層全名。(300 層時型別全名超過 1024 個字,編譯器自己擋 CS7013,所以量 150 層。)

## 逐道改壞(`/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold/mut.py`,在工作樹副本上做、每次清 `__pycache__`;原始輸出在 r1-repro.txt)

42 道:產生器 14 道、資料檔 28 道;42 道各有對應的斷言翻紅

| 改壞 | 結果 | 翻紅的那條斷言 |
|---|---|---|
| M01 frag 名字又收數字 | 紅 1 條(412 passed, 1 failed) | 資料檔:frag 名字帶數字(填字那邊不認) → 拒絕 |
| M02 frag 內文不查佔位字 | 紅 2 條(411 passed, 2 failed) | 資料檔:frag 內文有產生器的佔位字 → 拒絕 |
| M03 一段的範圍不分棧別的說法 | 紅 1 條(412 passed, 1 failed) | S30:範圍只有一段(專案目錄直接放 repo 根)→ 擋,說這一版不支援、不用 Android 的說法 |
| M04 --root 不查長度 | 紅 1 條(412 passed, 1 failed) | S31:--root 201 個字 → 拒絕並說上限 |
| M05 --root 不查保留字 | 紅 5 條(408 passed, 5 failed) | S31:--root 'class' 有一段是 C# 保留字 → 拒絕並點名那個字 |
| M06 保留字只看整串不看每一段 | 紅 2 條(411 passed, 2 failed) | S31:--root 'Shop.string' 有一段是 C# 保留字 → 拒絕並點名那個字 |
| M07 不查缺哪一層 | 紅 8 條(405 passed, 8 failed) | S30:只給領域層一個範圍 → 擋,點名缺的三層,叫人一層一個 --scope |
| M08 缺層時點名全部四層 | 紅 2 條(411 passed, 2 failed) | S30:只缺 API 層 → 只點名那一支 |
| M09 不查重複的層專案檔 | 紅 1 條(412 passed, 1 failed) | S30:同一支層專案檔在範圍底下有兩支 → 擋並說找到幾支 |
| M10 那一列的範圍檢查沒接上 | 紅 9 條(404 passed, 9 failed) | S30:只給領域層一個範圍 → 擋,點名缺的三層,叫人一層一個 --scope |
| M11 專案檔名不跟著 --root | 紅 2 條(411 passed, 2 failed) | S30:--root 換了,要找的專案檔名跟著換(Shop 的四層對不上 Shop.Core) |
| M12 --node 空字串當成沒給 | 紅 1 條(412 passed, 1 failed) | S32:csharp 的 --node 給空字串 → 照舊擋下(不靜默換成預設節點) |
| M12b 同上,看 Android 那支 | 紅 2 條(22 passed, 2 failed) | S32:--node 給空字串 → 照舊擋下,不靜默換成預設節點 |
| M13 存放說明沒寫加進方案檔 | 紅 1 條(412 passed, 1 failed) | S33:預覽的存放說明寫明要 dotnet sln add、並實際跑一次確認測試數不是零 |
| D01 A00 只在 new-only | 紅 7 條(402 passed, 7 failed) | S6:兩種模式都有 A00;new-only 另多一支 L00,all 沒有 |
| D02 N04 在 all 要求有命中 | 紅 4 條(409 passed, 4 failed) | S37:all/full/outbox N04 不要求有命中的規則式 1 條(共 1 條) |
| D03 T03 在 all 要求有命中 | 紅 2 條(411 passed, 2 failed) | S37:all/full/outbox T03 不要求有命中的規則式 1 條(共 1 條) |
| D04 整層主詞的 A01 在 all 也寬容 | 紅 4 條(409 passed, 4 failed) | S37:all/full/outbox A01 不要求有命中的規則式 0 條(共 1 條) |
| D05 lite 的 N04 還用值物件標記 | 紅 8 條(405 passed, 8 failed) | S34:all/lite/outbox 不提值物件標記、實體與聚合根的型別 |
| D06 none 的 N02 還查事件處理 | 紅 11 條(406 passed, 11 failed) | S34:all/full/none 不提事件處理介面、領域事件與訊息發送 |
| D07 G07 不看 events | 紅 5 條(410 passed, 5 failed) | S4:8 種組合都產得出來、規則數與測試名都對得上 |
| D08 G07 的規則行不看 events | 紅 1 條(412 passed, 1 failed) | S4:8 種組合都產得出來、規則數與測試名都對得上 |
| D09 G03 在 none 還看領域事件 | 紅 4 條(409 passed, 4 failed) | S34:all/full/none 不提事件處理介面、領域事件與訊息發送 |
| D10 Anchors 不分開關全列 | 紅 8 條(405 passed, 8 failed) | S34:all/lite/outbox 不提值物件標記、實體與聚合根的型別 |
| D11 D01 直接比名字結尾 | 紅 8 條(405 passed, 8 failed) | S35:all/full/outbox 規則不直接用以名稱結尾的比對(泛型型別會漏) |
| D12 N01 用 HaveNameEndingWith | 紅 8 條(405 passed, 8 failed) | S35:all/full/outbox 規則不直接用以名稱結尾的比對(泛型型別會漏) |
| D13 NameEndsWith 不讓過泛型尾巴 | 紅 3 條(410 passed, 3 failed) | S35:NameEndsWith('Request\|Response\|Dto') 對 'PagedResponse`1' → 中 |
| D14 P03 的專案參考要整份相等 | 紅 8 條(405 passed, 8 failed) | S36:all/full/outbox P03 的專案參考比的是差集(只准清單內、可以少) |
| D15 框架清單少了 Npgsql | 紅 1 條(412 passed, 1 failed) | S36:資料庫與網頁框架的前綴清單認得常見幾家(命名空間與套件名都用這一條) |
| D16 框架清單不錨定結尾 | 紅 1 條(412 passed, 1 failed) | S36:★對照★ 清單外、或只是開頭幾個字相同的不中 |
| D17 new-only 的專案檔規則不看舊檔清單 | 紅 12 條(401 passed, 12 failed) | S36:new-only/full/outbox P01 專案檔在舊檔清單上就跳過 |
| D18 走訪跟進連結目錄 | 紅 2 條(411 passed, 2 failed) | S38:new-only 走訪不進 bin、obj、node_modules、點開頭的目錄與連結目錄 |
| D19 走訪進 node_modules | 紅 2 條(411 passed, 2 failed) | S38:new-only 走訪不進 bin、obj、node_modules、點開頭的目錄與連結目錄 |
| D20 走訪進點開頭的目錄 | 紅 2 條(411 passed, 2 failed) | S38:new-only 走訪不進 bin、obj、node_modules、點開頭的目錄與連結目錄 |
| D21 判舊檔時又抹掉泛型個數 | 紅 1 條(412 passed, 1 failed) | S21:判舊檔時只去掉巢狀型別那段、泛型個數留著比(同名不同個數不互搶豁免) |
| D22 型別宣告不抽泛型參數 | 紅 16 條(397 passed, 16 failed) | S21:型別名抽取——泛型兩個參數、含變異標記;基底是泛型的一般類別不帶個數 |
| D23 命名空間宣告只認區塊式 | 紅 12 條(401 passed, 12 failed) | S21:型別名抽取——檔案範圍命名空間 |
| D24 L00 對清單外的檔也叫人移出清單 | 紅 1 條(412 passed, 1 failed) | S21:L00 依在不在清單上講不同的處置(不在清單上的不叫人「移出清單」) |
| D25 判不出來又整體丟例外 | 紅 1 條(412 passed, 1 failed) | S21:多個命名空間宣告不再整體丟例外;判不出來的檔記進 Unresolved、標在不在清單上 |
| D26 專案檔註解沒寫加進方案檔 | 紅 1 條(412 passed, 1 failed) | S33:產出專案檔的註解寫明加進方案檔、中央套件管理時拿掉 Version |
| D27 A05 的規則文字沒講清單 | 紅 1 條(412 passed, 1 failed) | S36:A05 的規則文字講明認的是一份清單、專案要自己補 |
| D28 專案檔規則自己再走一次目錄 | 紅 4 條(409 passed, 4 failed) | S38:new-only 整份產出不用會跟進連結的整棵樹走訪 |
