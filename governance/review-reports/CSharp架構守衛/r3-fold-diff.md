# r3 折入改了什麼(CSharp架構守衛,2026-12-08;只列事實)

基準:第三輪凍結的版本(`r3-snapshot.md`、派工單的 spec_commit;工作樹接在主線 36b7ed6c5 之上)。下面是折入後工作樹相對那個版本的改動;沒有提交。沒有新增、搬移或刪除 repo 裡的檔(新檔只有這一輪的三份卷證 r3-intake.md、r3-fold-diff.md、r3-repro.txt)。

## scripts/lumos

| 位置 | 改了什麼 | 對應發現 |
|---|---|---|
| `_ARCH_TPL_STACKS` 的 csharp 列 `scope_short` | 訊息從「這一版不支援專案目錄直接放在 repo 根;…」改成先講「csharp 的範圍一層一個 --scope,各寫到那一層的專案目錄,例:--scope src/<根>.Domain --scope src/<根>.Application …」,再講 repo 根不支援 | i6 |
| `_ARCH_TPL_STACKS` 上方命名規矩註解 | 第 ③ 點補一句:那條測試只掃這支檔,測試檔自己的輔助沿用 `_ARCH_TPL_CS_`、`_arch_tpl_cs_` 縮寫 | a1 |
| csharp 列 `root_reserved` 上方註解 | 多兩行:跟測試碼用到的名字同名的根不用列在這裡(靠產出的寫法)。保留字集合本身沒動 | b1 |

行為有變的只有 `scope_short` 那一句訊息;沒有新函式、新常數、新旗標。

## scripts/templates/csharp-arch-target.md

| 位置 | 改了什麼 | 對應發現 |
|---|---|---|
| 檔頭註解 | 多一條規矩:每支 .cs 的 using 寫在 namespace 之後、命名空間與內文全名一律帶 `global::` | b1 |
| 節點正文(`=== node *`) | 舉例的命名空間(Api.Contracts.Orders 等三個)拿掉反引號;多一行「改主意(new-only 改成 all):只從 files 拿掉這篇範圍目錄底下的路徑…」 | i2、i3 |
| 專案檔開頭註解(xunit v3 換法第 4 點) | using 的字樣改成帶 `global::` | b1(連帶) |
| `Layers.cs`、`LegacyList.cs`、`ArchitectureRules.cs` 三支的開頭 | using 全部搬到 `namespace …;` 之後,每一行的命名空間帶 `global::`(含 `using static`、別名);各加一段註解講理由 | b1 |
| 三支檔內文 | 寫全名的地方(`ArchUnitNET.Domain.Architecture`、兩處 `System.Text.RegularExpressions.Regex`)加 `global::` | b1 |
| `Layers.WalkScopes` | `bin`、`obj` 只有在那一層有 `.csproj` 時才不進去(多一個區域變數 `projectRoot`);`node_modules`、點開頭、連結目錄照舊不進去。說明註解改寫 | r1 |
| `LegacyList.Token` | 型別名前面可以有一個 `@`(`\s+@?(\w+)`),不收進名字;註解補一句命名空間名裡的 `@` 不認 | b2 |
| G03 的 `IsMutableCollection` | 整段改寫:拿掉「型別名不以 ReadOnly、IReadOnly 開頭」;改成陣列算 → 不是集合或沒有 `ICollection<>`/`IDictionary<,>` 的不算 → 本身是介面就算,否則看公開的 `set_Item` 或回 `void`/`bool` 的 `Add`、`Remove`、`Clear` | c1 |
| G03 失敗訊息 | 建議多一句「或 ImmutableArray 這類不可變集合」 | c1 |

八種組合的規則條數、測試名、產出的檔數都沒變。

## scripts/test_lumos.py(有改;基準檔要重簽,折入者沒簽)

| 位置 | 改了什麼 | 對應發現 |
|---|---|---|
| `t_arch_template_csharp_basic` | 新增 S51:產出的節點存進臨時圖譜後 `lumos doctor` 不報「查無此符號」(另有對照:加回反引號會報);S44 的 using 字樣改成帶 `global::` | i2、b1 |
| `t_arch_template_csharp_scope_layers` | 新增 S30 一條:四層都在 src 底下只給 `--scope src` → 擋,訊息含「一層一個 --scope」與例子 | i6 |
| `t_arch_template_csharp_rule_shapes` | 新增 S48(G03 原文:沒有 `Name.StartsWith(`,有陣列分支、`type.IsInterface \|\|`、`set_Item`、`Add`/`Remove`/`Clear`、回傳型別條件、訊息字樣);新增 S49(三支檔的 using 都在 namespace 之後、每行帶 `global::`、內文全名帶 `global::`;`--root Types`、`Shop.Assert`、`Shop.System` 等照收) | c1、b1 |
| `t_arch_template_csharp_legacy_shape` | S38 改成「bin、obj 只在專案根才剪」;S21 多三個逐字識別字案例(含殘留:`namespace @event.X;` 抽不到命名空間) | r1、b2 |
| `t_arch_template_csharp_legacy_modes` | 新增 S43 兩條:C# 節點正文與 Android 採用文件的「new-only 改成 all」都只拿掉自己那一棧的路徑 | i3 |
| 常數 | 新增 `_ARCH_TPL_CS_IMMUTABLE`、`_ARCH_TPL_CS_MUTABLE`、`_ARCH_TPL_CS_MUTABLE_MEMBERS`(九個成員名) | c1 |
| `_ARCH_TPL_CS_SCENARIOS` | 27 列變 32 列:`s48_immutable_collections_ok`、`s48_mutable_collections_red`、`s49_sibling_namespace_named_types`、`s50_partial_new_half_in_nested_obj`、`s21_verbatim_identifier_listed` | c1、b1、r1、b2 |
| `_arch_tpl_cs_fixture_repo` | 展開或前置步驟失敗時先刪掉自己建的臨時目錄再往外丟 | r2 |
| `t_arch_template_csharp_fixture_scenarios` | 新增 S46 一條(前置步驟套不上時丟例外而且不留暫存目錄);實跑那一半多一條「s48_mutable 九個成員各自被 G03 點名」 | r2、c1 |

沒有新增 `t_` 測試函式(相對主線仍是 13 支)。

## skills/lumos-project-notes/commands/target-arch-android-template.md

- 〈改主意怎麼做〉「new-only 改成 all」:從「刪掉 `.lumos/arch-legacy.json`」改成「只從 files 拿掉這一棧範圍目錄底下的路徑…沒有別的棧在用才整個刪掉」。(i3)

## docs/lumos-toolchain-knowledge/Systems/csharp-arch-template.md

- 摘要:走訪那一行 PITFALL 的修法改成「只剪專案根的 bin、obj」;新增三行 PITFALL(G03 把不可變集合當成可變、根或專案的命名空間跟測試碼用到的名字同名時編不過、頂層敘述的 Program 看不到)。
- 正文:〈開關與規則數〉多一條 G03 判法;〈測試專案是多支檔〉多一條 using 寫法與理由、xunit v3 的 using 字樣帶 `global::`、範圍「一層給一個」;〈舊檔清單怎麼接〉走訪那一條改對、多一條逐字識別字;〈用 dotnet 實跑的驗證〉補「為什麼不放進設計審的凍結語料目錄」與「展開失敗自己清」。
- 對應:c1、b1、c2、r1、b2、a2、r2、i6。

## docs/lumos-toolchain-knowledge/Systems/android-arch-template.md

- 正文命名規矩那一條補一句:規矩與守它的測試只管產生器那支檔,測試檔的輔助沿用縮寫。(a1)

## docs/lumos-toolchain-knowledge/Projects/CSharp架構守衛_計劃.md

| 節 | 改了什麼 | 對應發現 |
|---|---|---|
| 開頭欄位 | `lands_in` 補 `Systems/arch-alignment-lens`(用 `lumos append` 改的) | a3 |
| 檔頭修訂說明 | 標題改成修訂版七,多「修訂版七(第三輪折入)」一段 | 全部 |
| 〈摘要〉 | 第三輪的 KEY/FACT 行:測試數字、20 條怎麼重現、驗證跑了什麼、逐道改壞、G03 的範圍、頂層敘述漏報;「320 份全同」改成「288 份相同、32 份只差預覽那一行,而且是第二輪折入後量的」 | a4、c1、c2 |
| 〈為什麼〉撤除清單 | 測試輔助的名字與數字照工作樹重數(常數 18 個、函式 10 支);「兩行 WHY」改成三行 WHY 加一行 PITFALL | i5、a5 |
| 〈實測〉 | 新增第六張表 J1–J15(修前修後與對照) | 全部 |
| 〈範圍〉1 | 命名規矩那條訂正成只管 `scripts/lumos`;「跟測試碼用到的名字同名的根不擋」一段 | a1、b1 |
| 〈範圍〉2 | `--scope src` 的訊息 | i6 |
| 〈範圍〉3 | G03 判法一段(修前、修後、為什麼分得開、拿掉的那一道、例、殘留);using 寫法一段 | c1、b1 |
| 〈範圍〉4 | 走訪只剪專案根的 bin、obj;逐字識別字 | r1、b2 |
| 〈範圍〉5、6 | 採用文件同步清單加「改主意只刪自己那一棧」「G03 認什麼」「頂層敘述」;筆記同步清單加第三輪的 PITFALL | i3、c1、c2 |
| 〈不做〉 | 第一點內建指令的描述改成現況(主線已是 `dotnet test --filter FullyQualifiedName~{method}`、不帶尾巴) | i1 |
| 〈實務隱患〉 | 誤報加 G03 偏嚴的情形;漏報的走訪那一條照席位實測改對、加頂層敘述與 G03 看不到的集合;〈驗證深度〉夾具列數 | r1、c2、c1 |
| 〈依據來源〉 | 新增 G03、using 寫法、走訪、逐字識別字、頂層敘述五列 | c1、b1、r1、b2、c2 |
| 〈驗收條款〉 | S48–S51 四條新條款;S21、S30、S38、S43、S44、S46 的句子跟著改 | c1、b1、r1、i2 等 |
| 〈預期值表〉 | S9、S10、S11、S23、S24 改成夾具情境的期望值與來源;新增 S48–S51 的列;S46 列數 | i4 |
| 〈回退〉 | 核對清單補 `Systems/arch-alignment-lens`;數字重數(13 支、18 個、10 支)、函式清單補 `_arch_tpl_targets`;補「反向還原會衝突的情形」「兩本帳的追加行保留」兩段 | k1、i5、a5、k2、k3 |
| 〈附錄〉 | B 的計數重數;D「沒重跑的」加第三輪那一條 | i5 |
| 〈要人裁〉 | 第 11 項(內建指令假紅)改成現況;第 20 項補「為什麼不放 governance/golden」;新增第 24 項(G03 判法)、第 25 項(撞名不擋名字)、第 26 項(走訪照舊不進 node_modules) | i1、a2、c1、b1 |
| 〈審計修正紀錄〉 | r3 固定兩行、「沒有新增機制」一行、20 條逐條去向表 | 全部 |
