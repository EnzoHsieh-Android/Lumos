# r2 折入改了什麼(CSharp架構守衛,2026-12-08;給下一輪看修補範圍用,只列事實)

基準:第二輪凍結的版本(`r2-snapshot.md`、派工單的 spec_commit)。下面是折入後工作樹相對那個版本的改動;沒有提交。

## scripts/lumos

| 位置 | 改了什麼 | 對應發現 |
|---|---|---|
| `_arch_tpl_scope_error` | 第二個參數 `short_hint` 不再帶預設值(原本的預設值是第二份 Android 字樣);說明字串跟著改 | a2 |
| `_arch_tpl_root_error` | 超過上限的訊息改成「…會變成測試專案的目錄名與組件名,編譯時產生的檔名會超過檔案系統單段上限」 | b3 |
| `_arch_tpl_test_where_csharp` | 存放說明多一句「產出的是 xunit v2 的寫法,方案用 xunit v3 的話照專案檔開頭註解換四處」 | i2 |
| `_ARCH_TPL_CS_LAYERS` → `_ARCH_TPL_CSHARP_LAYERS` | 改名(三處用到的地方一起) | a1 |
| `_arch_tpl_print_preview` | 舊檔清單那一行從「存成 .lumos/arch-legacy.json(採用之後不要重產)」改成「…(採用之後不要重產;這個檔各棧共用:已經有就把這一段的 files 併進去,不要整份覆蓋)」。兩個棧共用這一行 | i3 |
| `_arch_tpl_targets` | 開頭多一道:節點名是 none(去頭尾空白、不分大小寫)就回原因,不產宣告。兩個棧都走這裡 | b6 |
| `_ARCH_TPL_STACKS` 上方註解 | 命名規矩改寫成三種(產生器自己的函式、別處也用的通用工具、棧專屬常數) | a1 |
| `_ARCH_TPL_STACKS` 的 csharp 列 | `root_reserved` 多 `__arglist`、`__makeref`、`__reftype`、`__refvalue`;`root_max` 從 200 改 194,註解寫真正的算法 | b4、b3 |

## scripts/templates/csharp-arch-target.md

| 位置 | 改了什麼 | 對應發現 |
|---|---|---|
| 檔頭註解 | 多一條規矩「命名空間的比對一律是它或它底下」;最後一句從「要在 DDD 範本的複本上人工跑」改成指到夾具測試的指令 | c1、i1 |
| 節點正文(`=== node *`) | 多三行:舊檔清單各棧共用、命名空間算它或它底下、測試專案是 xunit v2 的寫法 | i3、c1、i2 |
| 專案檔開頭註解 | 多一段:這份是 xunit v2 的寫法;v3 要四處一起換(兩個套件、OutputType、一行 using),不一起換會 CS0433 或 CS0234 | i2 |
| `LegacyList.cs` 類別說明 | 「多收的名字只會多一個對不到型別的名字」改成分兩邊講(清單那邊是多豁免、新檔那邊是多擋);多一句巢狀型別記成外層+內層 | b1、c2 |
| `LegacyList.cs` 的 `Token` | 正規式結尾從 `[{}]` 改成 `[{};]`(多認分號) | b1、c2 |
| `LegacyList.cs` 的 `NamesIn` | 重寫走法:堆疊的每一層記種類(命名空間、型別本體、其他大括號);型別宣告之後的第一個 `{` 算它的本體,裡面的型別全名接上「外層+」;等本體的期間再看到的型別宣告不收;分號、收尾大括號、命名空間宣告結束等待。大括號對不起來時退回扁平的規則不變 | b1、c2 |
| T03 的主詞、D01、N01 實作那條、N02(outbox 版兩處、none 版一處)、N04 的主詞 | 七處 `ResideInNamespace("…")` 改 `ResideInNamespaceOrBelow("…")` | c1 |
| G07 | 樣式從 `^<根>\.Domain\.\w+\.Events$` 改成 `^<根>\.Domain\.(\w+\.)+Events(\.|$)` | c1(同形狀掃到的) |
| `ArchitectureRules.cs` 的 `References` | 從 `.Descendants(kind)` 改成比元素的本地名字;`Include` 用分號拆開、去頭尾空白、濾掉空段 | b2 |

## scripts/test_lumos.py(有改;`anchor approve` 沒做,交編排者)

| 位置 | 改了什麼 | 對應發現 |
|---|---|---|
| `_arch_tpl_cs_names_in` | Python 對照版照新走法重寫(型別層、等本體、分號) | b1、c2 |
| `t_arch_template_csharp_legacy_shape` | 巢狀型別的期望值從頂層名改成「外層+內層」;加七個案例(三層巢狀加泛型外層、同名巢狀、兩條泛型約束、無大括號的 record、介面與結構裡的巢狀、方法大括號之後的巢狀);加「多收的名字不會變頂層」「大括號對不起來退回扁平(殘留)」;兩個大輸入(兩千層巢狀、兩萬個外層各帶一個同名巢狀);C# 字樣五條(型別層、外層接法、等本體不收、四處結束等待、正規式認分號);讀取檔說明那一句 | b1、c2 |
| `t_arch_template_csharp_rule_shapes` | 每組開關:整份產出不出現不帶 OrBelow 的 `ResideInNamespace(`;命名空間樣式一律以 `(\.|$)` 收尾;五條規則的命名空間用 OrBelow 且名字對;`References` 的讀法兩條。另外 G07 樣式七個案例、N03 另三層樣式 | c1、b2 |
| `t_arch_template_csharp_basic` | `--root` 上限 195 拒絕、194 照收、上限加檔名尾巴等於 255;保留字多四個與兩個對照;`--node none` 三種大小寫乘三種輸出;專案檔註解與預覽講 xunit v2 與 v3 的四處、產出的套件與 using 是 v2 那一組 | b3、b4、b6、i2 |
| `t_arch_template_android_output_unchanged` | 預覽期望值裡舊檔清單那一行改成新字樣 | i3 |
| `t_arch_template_android_rejects_bad_input` | 加 `--node none` 擋下、`Systems/none` 照收 | b6 |
| `t_arch_template_csharp_legacy_modes` | 加預覽那一行與節點正文講各棧共用 | i3 |
| `t_arch_template_cli_stack_table`(新) | S28 原本綁的測試:不給 `--node` 時 android 的節點名、`--help` 的位置參數與用途說明、每個開關旗標寫明哪個棧收、棧別表各欄是具名函式、範圍檢查不帶預設說法、常數不用 CS 縮寫 | i5、a1、a2 |
| `t_arch_template_csharp_fixture_scenarios`(新)與輔助(`_ARCH_TPL_CS_FIXTURE`、`_ARCH_TPL_CS_COMBOS`、`_ARCH_TPL_CS_BASELINE`、`_ARCH_TPL_CS_T`、`_ARCH_TPL_CS_SCENARIOS` 與幾段樣本字串、`_arch_tpl_cs_fixture_repo`、`_arch_tpl_cs_fixture_steps`、`_arch_tpl_cs_fixture_install`、`_arch_tpl_cs_dotnet_test`) | 夾具展開、八種組合產得出來、情境表 27 列的步驟套得上;設 `LUMOS_ARCH_DOTNET` 才用 dotnet 實跑並比對期望值;`viol` 那一種在第一個樣本之前先編一次基線(A01、A02 的樣本參考編好的 dll,第一次實跑沒先編、這兩個樣本編不過才補的) | i1 |

## governance/fixtures/csharp-ddd-template.json(新)

C# DDD 範本的原始碼快照:108 支檔(86 支 `.cs`),235,144 位元組,格式 `{"說明", "取自", "files": {相對路徑: [逐行]}}`。沒收 `bin/`、`obj/`、`arch-violations/results/`、兩支 Python 腳本。README 原文裡有兩處當時機器上的絕對路徑,原樣保留。

## 計劃 `Projects/CSharp架構守衛_計劃`(修訂版五 → 六)

| 節 | 改了什麼 | 對應發現 |
|---|---|---|
| 檔頭 | 修訂版六的說明;xunit v3 回頭條件那句改成「誤刪、已補回」 | 全部、i2 |
| 摘要 | 加「第二輪折入後」一段與三條拿不準;「320 份」標明是折入前 | k2、i2、b1、b2 |
| RETIRE-IF 撤除清單 | 常數改名;加夾具與它的測試、`t_arch_template_cli_stack_table` | a1、i1、i5 |
| 實測 | 加第五張表 H1–H14 | 全部 |
| 範圍 1 | 命名規矩三種;`_arch_tpl_scope_error` 不帶預設值;上限 194 與保留字四個;`--node none`;預覽舊檔清單那一行與最小解的取捨 | a1、a2、b3、b4、b6、i3 |
| 範圍 2 | 「只看有沒有一支對得上」的代價 | b5 |
| 範圍 3 | 命名空間一律它或它底下(出處、理由、例子、防再犯);讀專案檔的讀法;xunit v2 與 v3 四處換法 | c1、b2、i2 |
| 範圍 4 | 巢狀型別記成外層+內層(含殘留);舊檔清單各棧共用 | b1、c2、i3 |
| 範圍 5 | 採用文件多五項;同步清單三處改四處 | i2、i3、c1、b2、b6、i4 |
| 不做 | 原本互相矛盾的兩句合成一句;加三條不做;REVISIT 2027-01-31 改寫;加兩條 REVISIT 2027-03-05(xunit v3、型別名抽取換語法樹) | i6、i2、b1、i1 |
| 實務隱患 | 相容(兩處 Android 看得到的變動、清單共用)、誤報兩條、漏報兩條、驗證深度(夾具) | i3、b6、b1、b5、b2、i1 |
| 依據來源 | 加七列 | 各組 |
| 驗收條款 | S9–S11、S22–S25、S40、S41 的 manual 改成指到夾具測試的指令;S31、S32、S36 擴充;新增 S42–S47 | i1、b3、b4、b6、b2、c1、i3、i2、b1 |
| 預期值表 | S31 兩列改寫、S32 與 S36 各加一列、S42–S47 共十三列 | 同上 |
| 回退 | 核對清單加夾具;加消費專案殘留的資料檔怎麼辦;加第二輪 Android 兩處會一起還原 | k1、i1 |
| 附錄 D | 320 份補跑;重跑一律從夾具起;第二輪沒重跑的三項 | k2、i1 |
| 要人裁 | 第 19 項補一句;加第 20–23 項(夾具放法、兩處改到 Android、型別名要不要換語法樹、dotnet 實跑進不進 CI) | a3、i1、i3、b6、b1 |
| 審計修正紀錄 | r2 兩行、新增的東西各自為什麼不能不加、放行一條、逐條去向表 | 全部 |

## 圖譜筆記

- `Systems/csharp-arch-template`:摘要加四條 PITFALL(子資料夾誤紅與漏檢、巢狀同名、xunit v3、專案檔兩種寫法),最後一條 PITFALL 的根因與重現改成夾具測試;正文加命名空間、讀專案檔、xunit、巢狀型別、清單共用、「用 dotnet 實跑的驗證」一節;REVISIT 2027-01-31 改寫、加 REVISIT 2027-03-05。
- `Systems/android-arch-template`:摘要加一條 WHY(預覽講清單各棧共用)與一條 PITFALL(`--node none`);正文上限 200 改 194,加兩個棧一起變的兩處與命名規矩。
- `Systems/arch-alignment-lens`:兩處只講 Android 產生器的句子補上 C#。

## 技能文件

- `skills/lumos-project-notes/commands/target-arch-android-template.md`:`--print legacy` 那一步加一句「這個檔各棧共用,已經有就併進去」(跟預覽那一行同步)。
- C# 的採用文件 `target-arch-csharp-template.md` 還沒有(範圍 5 落地時寫),這一輪該寫進去的五項列在計劃範圍 5。

## 沒有改的

- `.lumos/arch-legacy.json` 的格式、`_arch_legacy_*` 一族、讀宣告的函式。
- Android 的資料檔 `scripts/templates/android-arch-target.md`;Android 四個 `--print` 段的輸出(320 份比對:288 份相同,不同的 32 份全是 new-only 預覽的那一行)。
- 硬套防呆的判法(b5 只補文字)。
- G04 的 `repo.Namespace == root.Namespace`(兩個型別互比,不是跟寫死的名字比)。
- 各棧共用脈絡放在哪一篇筆記(a3 放行)。
- 席報告、`r2-snapshot.md`、`r2-dispatch.json`。

## 這一輪另存的卷證

- `r2-intake.md`:先查世界、重現表、出處清單、新加的東西與最小解、修後的驗證、逐道改壞表。
- `r2-repro.txt`:修前修後的原始輸出與腳本原文(腳本在暫存區 `/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-fold2/`,重開機會清,所以抄進來)。
