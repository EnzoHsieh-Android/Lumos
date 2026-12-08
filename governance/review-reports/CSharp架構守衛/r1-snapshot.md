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
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/DDD目標架構範本_計劃]]"
  - "[[Projects/Android目標架構開關與舊檔畢業_計劃]]"
  - "[[Projects/架構對齊可宣告目標架構_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
  - "[[Projects/CSharp綁定測試讀結果檔_計劃]]"
---
# CSharp架構守衛_計劃(草稿,第 4 層之 3,修訂版四)

> 修訂版四(2026-12-08)改了三件事:
> - **套用編排者三項裁定**(2026-12-07,依使用者「無人值守，你幫我做最佳判斷」代裁,待使用者複核):`--modules single` 第一版不出;硬套防呆只看原始碼副檔名;`Systems/android-arch-template` 的 `responsibility` 更新列入範圍。條款 S3、S4、S5、S20、S25 與預期值表跟著改。
> - **原型補丁在主線 b8434b27a 之上的工作樹重新套用**(三支檔都套得上、沒有衝突),三項裁定的程式改動照測試先行做完,子集與 dotnet 實跑的新數字在〈實測〉第三張表。
> - **首輪前掃修了六句寫得比程式寬的話**(S2 的指令少了開關、S7 的後半、S19 的兩句、S28 的說明字樣、規則分組漏了 D 組;另補 S20 綁的測試原本只數條數),逐條在〈附錄〉E。
>
> 跟地基計劃(「CSharp規則包地基與回合結束檢查_計劃」,第 4 層之 1;還在分支 csharp-l4-rulepack 上、沒合進主線,所以這裡不寫成連結)的關係:**這份不產任何 ast-grep 規則、不往 `configs/ast-grep/` 底下地基計劃新開的 C# 規則包目錄 放檔、不用也不改共用自檢 `configs/ast-grep/kotlin-android/check.py`**,所以地基的規則包規矩(`--alert-pack`、`review-fp-`、規則層 `ignores`、訊息格式、`SGC-` 代號、`cs-` id、三級目錄與「先停放、樣本外誤報低於一成才升」)對這份都不適用。A01、G03、T02、P01、N03 這類是架構規則在目標架構節點裡的編號(出自 C# DDD 範本的 `ArchitectureRules`,見範圍 3),不是規則包的告警代號。兩邊沒有程式相依,合入順序不拘;會撞的只有兩邊都改 `scripts/test_lumos.py`(各自要 `anchor approve`、後合的重對)。
>
> 原草稿的範圍 6(測試方法名樣式)與範圍 7(內建 C# 測試指令)不在這份(著落見〈不做〉第一點)。連帶拿掉:原 S14–S18、預期值表對應五列、〈舊否決比對〉翻案那一列、`Systems/bound-tests-gate` 的落點、xunit v3 那條回頭條件。

## 摘要

- **機制 3 個:**
  1. `arch-template` 產生器按棧別查表,收 `csharp`。
  2. 硬套防呆:範圍裡有別的棧的原始碼檔、卻沒有一支是這個棧的原始碼檔,就擋下並建議改用哪個棧。
  3. C# 資料檔:25 條規則與對應的 ArchUnitNET 測試專案,含舊檔豁免與三個補丁。
- **實測過(工作二十五的原型,基底 51b8c7b11;當時 `--modules` 還收 single):**
  - 補丁 3 檔(+1267 −62)。`-k arch_template` 191 過 0 紅,`-k arch_target_csharp` 3 過 0 紅(過與紅數的是斷言,不是測試支數;`-k arch_target_csharp` 只選到原型的 `t_arch_target_csharp_template_vendored` 一支)。
  - 逐道改壞 58 道(產生器 M01–M36 共 36 道、資料檔 D01–D22 共 22 道),第一輪 56 紅,補兩處測試後全紅。
  - Android 的輸出逐位元組不變(320 份新舊比對全同)。
  - 產出的測試專案在 C# DDD 範本複本上:all 25 過;new-only(清單列全部 56 支)26 過;25 種故意違反在兩種模式都紅在對應規則。
  - 舊檔豁免(列入就綠、拿掉就紅)、partial 新舊各半、「每層不是空的」、清單檔不見,都實跑過。
- **沒實測、是設計:** 範圍 5(文件)、S12、S26、S29。範圍 6(圖譜)2026-12-08 先寫了兩篇 Systems。S13 的行為原草稿 T16 實測過,綁的是主線既有測試(見 S13)。
- **2026-12-08 在主線 b8434b27a 重套重跑(細目在〈實測〉第三張表):**
  - 補丁三支檔都套得上、沒有衝突;照原樣跑 `-k arch_template` 191 過 0 紅、`-k arch_target` 184 過 0 紅(過與紅數的是斷言)。
  - 三項裁定的程式改動測試先行:先改測試看到 13 條斷言紅,再改程式;改完 `-k arch_template` 204 過 0 紅、`-k arch_target` 184 過 0 紅、`-k arch` 617 過 0 紅。
  - 八種開關組合各產出一次、存進 C# DDD 範本複本跑 `dotnet test`,八種都編得過、基線全綠(all:25、23、18、16 過;new-only 各多一支 A00:26、24、19、17 過)。
  - 58 道改壞、320 份新舊比對這次沒重跑(見〈附錄〉D)。
- **拿不準:**
  - 八種開關組合都編過、基線都綠(2026-12-08);但 25 種違反只在 full/outbox 的兩種舊檔模式跑過,其餘六種組合沒有「違反會紅」的證據。
  - 規則要認的 9 個型別名寫死成 C# DDD 範本的命名。
  - 反射類規則(G03–G05)不豁免,有這類舊帳的專案採用當天就紅。
  - partial 補丁只掃範圍目錄,有一個沒補的後門。
  - 專案檔內容(TargetFramework、專案參考路徑)是猜的。
  - 只測了 ArchUnitNET 0.13.5、xunit 2.9.3、net9.0。


## 白話

「架構守衛」是一組會自動跑的測試,規定哪一層可以用哪一層(例如領域層不准碰資料庫)。Android 已經有一台販賣機:回答幾個選項,它印出規則筆記、測試、舊檔清單。這台機器原本只賣 Android 口味,拿 C# 專案去按也照掉 Kotlin 的東西、不吭聲。這份計劃讓它先看你是哪一種專案:不對就擋下並說該按哪一顆;按 C# 會掉出一整個 C# 測試專案。另外解決一件 C# 特有的事:舊檔清單記的是檔案路徑,C# 的架構測試工具只認型別名,中間要有一段轉換。

## 為什麼

- 總路線第 4 層列「ArchUnitNET 目標架構範本」。
- 編排者(派工並抽驗結果的主會談)實跑紀錄顯示:宣告範圍、代碼審附規則這半邊對 `.cs` 已經能用,缺的是產生器與舊檔豁免。
- 沒有舊檔豁免,既有專案一採用就全紅,只能整個不採用。

PRIOR-ART: 產生器形狀、開關、舊檔清單與畢業全部沿用 Android 那套(`cmd_arch_template`、`.lumos/arch-legacy.json`,借 lint baseline 的做法);規則內容借 C# DDD 範本的 25 條(C# 示範方案 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/`,含 README 與 25 條 ArchUnitNET 0.13.5 規則;不是圖譜的 `Projects/DDD目標架構範本_計劃`——那份計劃(`status: done`)交付的是照抄式範本 `skills/lumos-project-notes/commands/target-arch-ddd-template.md`,九條給審查席讀的 RULE 行,2026-12-07 數過);舊檔豁免沿用「主詞扣舊檔、被參照對象照全部算」。

RETIRE-IF: ArchUnitNET 或 NetArchTest 提供依原始檔路徑過濾的官方做法 → 撤掉自寫的路徑轉型別名那段。連續兩季沒有任何專案用 `arch-template csharp` → 資料檔與 csharp 那列移除,只留文件。
- **量法:** 產生器只印不寫、不落帳,沒有帳可數。到期那天人工看消費專案的 `.lumos/config.json` 有沒有 `arch_targets` 指到 C# 目錄。
- **撤除清單(逐檔列;只撤 C#、留查表與硬套防呆):**
  - `scripts/lumos`:`_ARCH_TPL_STACKS` 的 csharp 那一列、`_ARCH_TPL_CSHARP`、`_ARCH_TPL_CS_CONVENTIONS`、`_arch_tpl_legacy_file_csharp`、`_csharp_str_lit`、`_VENDORED_TREE_FILES` 裡 `scripts/templates/csharp-arch-target.md` 那一列、argparse 用途說明裡那句 C# 用法。只對 csharp 有意義的開關 `--events` 跟著 csharp 列走(`_arch_tpl_switch_flags` 取各棧聯集,列拿掉旗標就不見)。
  - 資料檔:`scripts/templates/csharp-arch-target.md`。
  - 文件:`skills/lumos-project-notes/commands/target-arch-csharp-template.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 的 `arch_targets` 那一列裡指到 C# 範本的字、`skills/lumos-project-notes/SKILL.md` 裡指到它的那句。
  - 測試 11 支:`t_arch_template_csharp_basic`、`t_arch_template_csharp_rejects_android_switches`、`t_arch_template_csharp_all_combos`、`t_arch_template_csharp_legacy_shape`、`t_arch_template_csharp_legacy_modes`、`t_arch_template_csharp_doc_matches_switches`、`t_arch_template_csharp_data_file_guards`、`t_arch_template_csharp_doc_adoption_steps`、`t_arch_target_csharp_template_vendored`、`t_arch_target_csharp_template_linked_from_usage`、`t_arch_template_cli_stack_table`(最後一支若同時守 android 的 `--help`,只拿掉 csharp 的斷言)。
  - 圖譜:`Systems/csharp-arch-template` 整篇(本計劃新開的);`Systems/android-arch-template` 加的 SEE 拿掉、`responsibility` 改回只講 android(按棧別查表那行 WHY 留著)。
  - **留著不撤**(Android 也受益):按棧別查表(`_ARCH_TPL_STACKS` 的 android 列、`_arch_tpl_switch_flags`、argparse 改成查表與 `--node` 預設 None、`_arch_tpl_args_error` 的「不收的選項」檢查)、硬套防呆 `_arch_tpl_stack_mismatch`、frag 塊與 `ROOT_RE` 佔位字、守它們的 `t_arch_template_android_output_unchanged`、`t_arch_template_stack_scope_mismatch`。
  - 改到 `scripts/test_lumos.py`,撤除也要 `anchor approve`。跟地基、第 2 層沒有相依,不用照順序。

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

## 範圍

1. **產生器按棧別查表**(`scripts/lumos`)
   - 新常數 `_ARCH_TPL_STACKS`,每棧一列:資料檔、開關表、測試函式樣式、`--root` 樣式與說法、副檔名、預設節點名、舊檔清單收檔函式、字串字面值函式、預覽的存放說明。
   - 原 `_ARCH_TPL_SWITCHES`、`_ARCH_TPL_TEST_FUN_RE`、`_ARCH_TPL_ROOT_RE` 併進 android 那列。
   - `_arch_tpl_args_error` 拿掉寫死的 `stack != "android"`:不認得的棧、給了該棧不收的開關、少給開關、給了該棧不收的選項、`--root` 不合法,全部查表。「不收的選項」是 2026-12-08 加的:指令列每個開關的選項是各棧聯集,某棧只收其中幾個時 argparse 擋不到(例:對 csharp 給 `--modules single`),由這裡回「csharp 的 --modules 只收 multi」。
   - `_arch_tpl_render` 與 `cmd_arch_template` 改吃棧別列;`_arch_tpl_blocks`(開關表)、`_arch_tpl_compose`(測試函式樣式)、`_arch_tpl_legacy`(收檔函式)、`_arch_tpl_print_preview`(存放說明)各多收那一列的一個欄位;`node` 不給時用該棧預設。
   - 新增 `_arch_tpl_switch_flags`:指令列的開關旗標是各棧開關的聯集,哪個棧收哪幾個由參數檢查判。
   - 資料檔格式多一種塊 `=== frag <條件> <大寫名>`(照開關換一段字)。同名各塊條件要互斥:同一組開關有兩塊成立、或名字撞到產生器自己的佔位字,拒絕。資料檔用到的佔位字在某組開關下沒有任何一塊成立時,照「不認得的佔位字」拒絕(沒被用到的名字不查)。用途:規則主詞的「不在舊檔清單上」與「主詞被扣光不算失敗」兩段,不必每條測試為兩種舊檔模式各寫一份。
   - 多一個佔位字 `ROOT_RE`(根命名空間、點號跳脫過)。
   - 新增 `_csharp_str_lit`:C# 字串字面值,另跳脫 U+0085、U+2028、U+2029。這三個字元放在 `--scope` 裡,更前面的 `_arch_tpl_scope_error` 就以「有控制字元」擋下,到不了這裡;函式裡這一段是第二道,測試直接呼叫函式驗。
   - `_VENDORED_TREE_FILES` 登記 C# 資料檔;指令用途說明補一句 C# 用法。
   - **argparse 那段也要改**(主線 `sub.add_parser("arch-template", …)`;原型已改,原稿漏列):
     - 位置參數 `at_stack` 的 `choices=["android"]` 改成 `_ARCH_TPL_STACKS` 的鍵。主線現在 `arch-template csharp` 在進 `cmd_arch_template` 之前就被 argparse 擋下、rc 2(「at_stack 只收這幾個:android」;2026-12-06 對主線複本實跑,輸出 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w47/out/probe-arch-template-csharp-main.txt`)。
     - `--node` 的預設從寫死的 `Systems/Android目標架構` 改成 None,由 `cmd_arch_template` 照棧別列補預設。不改的話派發那段一律傳 `node=args.at_node`,函式參數的預設從指令列永遠用不到,不給 `--node` 的 csharp 會拿到 Android 節點名。
     - 指令說明拿掉「照訪談的六個開關」「目前只有 android」這類只對 Android 成立的字樣(改成「android 是 Konsist、csharp 是 ArchUnitNET」);每個開關旗標的說明寫明哪個棧收,某棧只收其中幾個選項時一併寫明(`--modules` 那行寫「csharp 只收 multi」)。
   - android 的四段輸出逐位元組不變。四段輸出唯一變動的 Android 文字:資料檔作者才會看到的那句「一個 test 塊要剛好一支 @Test 函式」改成通用說法(附樣式原文),新字樣保留「剛好一支」,既有 `t_arch_template_android_rejects_bad_input` 不用改。四段輸出以外,Android 使用者看得到的變動還有:`--help` 多 `--events`、位置參數與開關說明改成各棧通用的寫法、用途說明多一句 C#(Android 那句「問人六個開關」照舊);參數錯誤訊息改成查表,Android 的字樣保留原文(原型測試釘著「少給開關」「`--root` 不合法」兩句不變)。
   - **主線現況(2026-12-08)**:原型補丁在主線 b8434b27a 之上的工作樹套用,三支檔都沒有衝突(〈實測〉R1);上面各點在工作樹裡都已是原型的樣子,另加「不收的選項」那道檢查。
   - **不加它的最小解為什麼不夠(機制 1,按棧別查表)**:最小解是照 android 那套再抄一份 `_arch_tpl_*_csharp` 函式、argparse 多一個選項。不夠:六支函式會各有兩份,開關檢查、佔位字、`--print` 的規矩之後只改一邊就漂;`Systems/android-arch-template` 既有的 WHY 已否決「每個開關組合各放一份範本」這種複製式做法,同一個理由。另一個最小解「只寫文件叫人手抄 25 條」正是 Android 當初從照抄式範本改成產生器的原因(刪了規則忘了刪測試,沒有東西會抓)。
2. **硬套防呆**(新函式 `_arch_tpl_stack_mismatch`)
   - 不寫進 `_arch_tpl_scope_error`:那支只收範圍字串、沒有檔案清單。新函式在 `_arch_tpl_scopes` 算出範圍底下的檔之後叫。
   - **只看原始碼副檔名**(編排者裁定;原型照 `_arch_code_file` 判「程式檔」,2026-12-08 改掉):每棧在 `_ARCH_TPL_STACKS` 登記自己的原始碼副檔名,android 是 `.kt`、`.java`,csharp 是 `.cs`。某個範圍底下有別的棧的原始碼檔、卻沒有一支是這個棧的 → 擋,並建議那個棧。
   - 其他檔一律不算:文件、資源檔(`.xml`、`.png`)、專案檔(`.csproj`、`.props`)、`.kts`、沒有任何棧認得的程式(`.py`)。只有這些檔的範圍放行。
   - 不照 `_arch_code_file` 的原因:它只排除測試路徑與 `.md .txt .rst .json .jsonl .csv .log .lock .svg .html .patch .diff`(`_PITFALL_DIFF_SKIP_EXT`),`.xml`、`.png`、`.csproj` 都算程式檔;照它判,純資源的 Android 模組、只有專案檔的 C# 目錄會被擋下,而且建議不出任何棧(原型實跑的訊息是「裡面的程式檔沒有一種產生器認得」)。
   - 代價:範圍裡完全沒有任何棧的原始碼(只有 `.py` 或只有資源檔)時不擋,照印這個棧的產出。這跟主線現況相同,不是新漏洞。
   - 這個棧的檔全是測試檔也算對得上(看的是「這裡是不是這個棧的專案」)。
   - 兩種原始碼都有的範圍,兩個棧都放行。
   - **沒有 git 已追蹤檔的範圍照既有行為擋**(`_arch_tpl_scopes` 的既有規則,既有測試釘著)。原草稿「空的或還不存在就放行」不採用(要人裁第 1 項)。
   - **不加它的最小解為什麼不夠(機制 2,硬套防呆)**:最小解是不擋、只在文件寫「C# 專案請用 csharp」。不夠:主線現況是拿 `.cs` 範圍跑 `arch-template android` 會 rc 0 印出 Kotlin 的東西、一句提醒都沒有(原草稿沿用的實測;加了 csharp 之後選錯棧只會更常發生),產出的節點與舊檔清單看起來完全正常,錯要到存檔跑測試才發現。
3. **C# 資料檔 `scripts/templates/csharp-arch-target.md`**
   - 25 條 RULE 加 25 支 `[Fact]`,一塊一支測試;`legacy=new-only` 多一支 A00「每一層在未扣舊檔時不是空的」,不對應 RULE 行。
   - 規則內容與編號出自 C# DDD 範本(C# 示範方案 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/`,README 與 `ArchitectureRules` 共 25 條,編號分 A、T、G、D、N、P 六組(6、3、7、2、4、3 條),出自該範本;不是圖譜的 `[[Projects/DDD目標架構範本_計劃]]`)。
   - 四個開關與各自控制的規則:
     - `--modules multi`:第一版只收 multi(一層一個組件;編排者裁定)。開關留著、四個都要明給:節點與測試檔開頭的開關註記照樣寫 `modules=multi`,日後補 single 只是多一個選項。N03(命名空間跟著組件走)與 P01–P03(專案檔參考)掛在 `modules=multi`,第一版每組都有。資料檔裡 `modules=single` 的兩塊(專案參考、層用命名空間切)已拿掉,不留沒驗過的產出。
     - `--legacy all|new-only`
     - `--ddd full|lite`:full 才有 G01–G07。
     - `--events outbox|none`:outbox 才有 T02、T03。**不是原草稿寫的「控制 P 組」**:P 組是專案檔參考,跟 outbox 無關。
     - 合起來八種組合;規則數是 16 條(12 條共通加 multi 的 4 條)、`ddd=full` 加 7、`events=outbox` 加 2:25、23、18、16 四種。
   - android 專屬的 `--usecase`、`--interfaces`、`--ui-state` 對 csharp 不收。
   - `--print test` 印的是整個測試專案的多支檔:專案檔、`Layers.cs`(含 `Anchors`)、`LegacyList.cs`(只有 new-only)、`ArchitectureRules.cs`。每支前面一行檔界標頭 `// ── 檔案:<路徑> ──`,存檔時照它拆開,那一行不存。
   - 層用組件名載入。規則要認的 9 個型別集中在 `Anchors` 用全名找:AggregateRoot、Entity、IValueObject、IDomainEvent、DomainException、IUnitOfWork、IMessagePublisher、IDomainEventHandler、基礎設施的 DependencyInjection。找不到時用到它的規則紅並點名。這等於把 C# DDD 範本的命名寫進目標架構,專案叫別的名字要手改 `Anchors`(要人裁第 2 項)。
   - 專案檔內容是猜的:TargetFramework 寫 net9.0;專案參考猜 `..\..\src\<根>.<層>\`;測試套件版本照範本。產出裡有註解叫人照方案實際樣子改(要人裁第 5 項)。
   - 預設節點名 `Systems/CSharp目標架構`。
   - 產生器照舊只印不寫。
   - **不加它的最小解為什麼不夠(機制 3,C# 資料檔與舊檔豁免)**:最小解是只出 `legacy=all`(不做舊檔豁免)。不夠:沒有豁免,既有專案一採用就全紅,只能整個不採用(〈為什麼〉第三點);而 ArchUnitNET 只認型別名、清單記的是檔案路徑,這段轉換沒有現成的官方做法(RETIRE-IF 第一條就是等它出現)。
4. **C# 舊檔豁免(資料檔裡的測試原文)**
   - 往上找 `.lumos/config.json` 定根;讀 `.lumos/arch-legacy.json` 的逐檔路徑。
   - **清單收哪些檔**(`_arch_tpl_legacy_file_csharp`):架構對齊會審的檔(含專案檔)加範圍內全部 `.cs`,路徑像測試的也收。理由:清單也給架構對齊審查用;而且 ArchUnitNET 讀編好的組件,範圍裡的 `.cs` 不分路徑都編在裡面,不收的話採用當天就被當新檔檢查。原草稿「只列非測試的 `.cs`」不採用。
   - 每支檔去掉註解、一般字串、逐字字串、原始字串、字元字面值之後,抽命名空間與型別宣告,組型別全名。後三種是原型補的:字元字面值的雙引號會吃掉同一行後面的宣告。
   - `delegate` 型別抽不到(已知缺口)。
   - 規則主詞加「不在舊檔清單上」的自訂條件;被相依對象照整層算。
   - 三個補丁:
     - 範圍內不在清單的檔宣告過同名型別,就不算舊。**只掃範圍目錄**:新的那半如果用 `Compile Include` 從範圍外編進來,補丁看不到,是一個沒補的後門(要人裁第 4 項)。
     - `legacy=new-only` 時每條用到清單的規則加 `.WithoutRequiringPositiveResults()`,並多一支 A00 防空轉。
     - 層定義用組件名載入,不用 `typeof`。
   - 清單檔不存在時用到清單的規則紅,訊息帶完整路徑。
   - 清單上的檔有多個命名空間宣告時丟例外讓測試紅,訊息叫人拆檔或移出清單。
   - 反射類規則 G03–G05 不扣舊檔(C3f 實測確認)。後果:有這類舊帳的專案採用當天 G 組就紅,只能選 `ddd=lite`(要人裁第 3 項)。
   - `.lumos/arch-legacy.json` 的格式與 `_arch_legacy_*` 一族都不改。
5. **文件與採用步驟**(原型沒做)
   - 新檔 `skills/lumos-project-notes/commands/target-arch-csharp-template.md`(新增)。入口照現有三份目標架構範本的慣例:`06-代碼審與推送.md` 的 `arch_targets` 那一列與 `SKILL.md` 加指到 C# 範本(現有三份都不在 INDEX.md;比照 `t_arch_target_android_template_linked_from_usage` 補一支同型測試 `t_arch_target_csharp_template_linked_from_usage`)。
   - 寫清楚 C# 特有的三步:照檔界標頭拆檔;方案已經用 `Directory.Build.props` 統一掛測試套件時刪掉專案檔裡重複的那幾行;專案的型別名跟 C# DDD 範本不同時改 `Anchors`。
   - 寫明:TargetFramework 與專案參考路徑是猜的,要照方案改。
   - 寫明:`--modules` 第一版只收 multi;四層放在同一個組件的專案這一版用不了。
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
   - `Systems/android-arch-template`:加 SEE,加一行 WHY(產生器按棧別查表,加一個棧等於加一列加一支資料檔)與一行 WHY(硬套防呆只看原始碼副檔名)。它的 `responsibility` 原本寫「產生器 lumos arch-template android 的設計脈絡」:產生器改成各棧共用後,用 `lumos set` 改成講各棧共用的產生器本體(編排者裁定列入範圍)。
   - 每支新檔的家:`scripts/templates/csharp-arch-target.md` 列進 `Systems/csharp-arch-template` 的 `about_code`(用 `lumos new system … --code`)。技能文件 `target-arch-csharp-template.md` 不掛家:「每支檔有家」只管 `_NODEHOME_CODE_EXTS` 裡的副檔名,`.md` 不在裡面;既有三份 `target-arch-*-template.md` 也沒有列在任何一篇 Systems 的 `about_code`(2026-12-08 在工作樹查過),比照。
   - 2026-12-08 已先做的:新開 `Systems/csharp-arch-template`、`Systems/android-arch-template` 的兩行 WHY、SEE 與 `responsibility`。還沒做的:兩份技能文件的入口(範圍 5 落地時一起)。

## 不做

- **測試方法名樣式(原範圍 6)與內建 C# 測試指令(原範圍 7)不在這份**(2026-12-08 查證):
  - 方法名樣式沒有另一份計劃要等:主線的 `TEST_METHOD_RE` 已認得中段夾中文的方法名(第 2 層 `[[Projects/CSharp選擇點回指_計劃]]` 那批帶進來的;2026-12-08 在工作樹拿 `[Fact] public void A01_領域層不依賴其他層()` 實測比對得到)。
  - 內建指令歸 `[[Projects/CSharp綁定測試讀結果檔_計劃]]`(`status: todo`):它把內建指令改成 `dotnet test --filter FullyQualifiedName~{method}`、拿掉尾巴的 `TreatNoTestsAsError`。主線現在的內建指令還帶那個尾巴。
  - 沒驗的:產出的 RULE 行綁的測試,用內建指令實際跑不跑得到(要在消費專案跑一次綁定測試閘)。
- **`--modules single` 第一版不出**(編排者裁定):專案參考與組件名是猜的,只有手改 6 行後跑過(〈實測〉C7),不手改沒有實測。csharp 給 `--modules single` 以 rc 2 擋下。
- 不讓 bound-tests 的波及計算認 `arch_targets` 範圍。對策:規則只用 RULE 行。
- 不做 C# 的呼叫者反查(要引入 C# 解析,違反零依賴)。
- 不改同名方法兩邊都跑;文件教用類別全名。lint 收不收帶點號的 `[test:]` 沒驗。
- 不擴 `arch_targets` 欄位、不改舊檔清單格式、產生器不寫檔、舊檔清單採用後不重產。
- 不支援 NetArchTest 版產出;不出 F#、VB。
- 不處理一支檔多個命名空間宣告(讀取時紅)。
- 不放行沒有 git 已追蹤檔的範圍。
- 不把 `Anchors` 的型別名、TargetFramework、專案參考路徑做成產生器參數。
- 反射類規則(G03–G05)第一版不豁免;P 組查的是專案檔參考,不涉及型別豁免。
- 不補 partial 補丁對範圍外 `Compile Include` 的後門;不抽 `delegate` 型別。

- 不產 ast-grep 規則、不碰 `configs/ast-grep/`、不改共用自檢(架構規則是 ArchUnitNET 測試,不是規則包的告警;見檔頭)。

REVISIT:2027-01-31 跟 Systems/android-arch-template 那條同日一起看:工具鏈 CI 能不能真的編譯並跑一次產出的 C# 測試(現在只有人工在範本複本跑)。
REVISIT:2027-03-05 查 ArchUnitNET 新版對「主詞為空」的預設行為與官方說法;行為變了就調整 .WithoutRequiringPositiveResults() 的產出。
REVISIT:2027-03-05 看有沒有專案因為 G03–G05 不豁免而只能選 ddd=lite;有就做「反射拿到的全名丟給同一支舊檔判定」並在範本複本驗。
REVISIT:2027-03-05 第一個採用的專案回報後,看有沒有踩到 partial 的 Compile Include 後門或 delegate 型別抽不到;有就補資料檔的掃描範圍與正規式。
REVISIT:2027-02-05 第一個 C# 消費專案採用時記下手改了 Anchors、專案檔幾行;超過 10 行或要改規則本體,就把型別名與路徑做成開關或參數。
REVISIT:2027-03-05 看有沒有四層放在同一個組件的 C# 專案要採用;有就另建單一組件小方案,補資料檔 modules=single 的兩塊、不手改產出跑到基線全綠,再把 single 加回 csharp 那列的選項。

## 實務隱患

- 已排除:金流:產生器只印規則筆記與架構測試原文,不碰任何收付款流程
- 已排除:對外送出:產生器不連網、不呼叫 dotnet,架構測試在消費專案自己的 CI 跑
- 已排除:不可逆:產生器只讀不寫,舊檔清單由人存檔並進版控
- **守衛面(碰得淺,不排除):** 不改任何既有的閘(推送前、回合結束、代碼審的判定都不動)。動到的守衛只有兩樣:①產生器多兩個擋下點——硬套防呆以 rc 2 拒絕「範圍裡有別的棧的原始碼檔、卻沒有一支是這個棧的」(只看原始碼副檔名,資源檔、專案檔不算,所以純資源模組不會被誤擋);選項不在該棧開關表裡也以 rc 2 拒絕(csharp 的 `--modules single`);②產出的 ArchUnitNET 測試是消費專案的架構守衛,它編不編得過、舊檔豁免會不會變成全豁免,工具鏈這邊的測試只比對文字、看不到(下面〈驗證深度〉與 REVISIT 2027-01-31)。
- **資料遷移/相容:**
  - android 輸出逐位元組不變,靠 `t_arch_template_android_output_unchanged`(小資料檔加手寫期望值)與一次性的 320 份新舊比對。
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
- **漏報(少擋):**
  - partial 的新半邊從範圍外 `Compile Include` 進來時漏掉。範本的 `arch-violations` 就是這樣編進去的;這次 25 種違反沒有 partial 所以沒踩到。
  - `delegate` 型別不在舊檔名單也不在新檔名單。
  - 硬套防呆對「完全沒有任何棧原始碼」的範圍不擋(只有 `.py`、只有資源檔):照印這個棧的產出,跟主線現況相同。
  - 型別名抽取用正規式,可能多收不存在的名字;後果只是多豁免一個不存在的型別。
- **驗證深度:**
  - 八種開關組合基線都編過跑過(2026-12-08 R7);「違反會紅」只在 full/outbox 的兩種舊檔模式驗過(工作二十五 C2),其餘六種只有基線。
  - 資料檔那 22 道改壞,lumos 測試多半只能驗字樣與正規式;真正的行為證據是 dotnet 實跑,而且只對 partial 補丁做過「拿掉就漏」的對照。
  - all 模式下「主詞本來就空」(例如專案沒有任何值物件)會不會紅,沒實測。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 產生器只讀不寫、`--print`、舊檔清單與畢業 | 既有設計 | [[Projects/Android目標架構開關與舊檔畢業_計劃]](原草稿作者讀過原文) |
| 主詞扣舊檔、被參照照全部算 | 同上 | [[Projects/Android目標架構開關與舊檔畢業_計劃]] |
| 25 條規則內容 | C# DDD 範本(C# 示範方案,README 與 `ArchitectureRules` 共 25 條,編號 A、T、G、D、N、P 六組出自該範本) | `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/README.md`(工作二十五用它的複本 `/private/tmp/claude-501/s/634972713162/scratchpad/w25/run/ddd`);不是 `[[Projects/DDD目標架構範本_計劃]]`(那篇是九條散文 RULE,沒有 25 條,也沒有這些編號) |
| 按棧別查表 | 最小解在產生器那一層 | `scripts/lumos`(讀碼);實測 2026-12-05:工作二十五原型 `-k arch_template` 191 過,改壞 M01–M07、M21–M36;2026-12-08 在 b8434b27a 重跑 204 過 0 紅 |
| 硬套防呆另開函式 | `_arch_tpl_scope_error` 只收字串 | `scripts/lumos` 的 `_arch_tpl_scope_error` 簽章;實測 2026-12-05:工作二十五報告第八節 1(報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w25/W25-report.md`) |
| 空範圍照擋 | `_arch_tpl_scopes` 既有行為與既有測試 | 實測 2026-12-05:工作二十五第八節 2,既有測試釘著「沒有已追蹤檔一律擋」 |
| `events` 控 T02、T03 | P 組是專案檔參考 | 實測 2026-12-05:工作二十五第八節 3,補丁資料檔的塊條件 |
| `Anchors` 全名錨定 | 產生器不知道專案有哪些型別 | 實測 2026-12-05:工作二十五 C5b,基礎設施層清空時 A03 報錨點型別找不到 |
| 主詞為空會紅與 `.WithoutRequiringPositiveResults()`、A00 | 實測 T6、C5b | 官方文件沒查到;實測 2026-12-05:原草稿 T6 主詞扣光時 ArchUnitNET 0.13.5 預設紅,加 `.WithoutRequiringPositiveResults()` 後綠 |
| 清單收專案檔與全部 `.cs` | ArchUnitNET 讀編好的組件 | 實測 2026-12-05:工作二十五 C1,清單列 56 支(52 支 `.cs` 加 4 支專案檔)new-only 26 過 |
| 去註解正規式補三種 | 字元字面值的雙引號會吃掉同行宣告 | 實測 2026-12-05:工作二十五第八節 8,改壞 D10–D15 |
| ArchUnitNET 只報型別名 | 讀 IL | https://github.com/TNG/ArchUnitNET (專案首頁;沿用第 4 層調研,這次沒重開) |
| 借 baseline 做法處理存量 | 業界慣例 | [[Projects/Android目標架構開關與舊檔畢業_計劃]] 的 PRIOR-ART,沒重查 |
| RETIRE-IF 寫量法與撤除清單 | 設計審席位要求過 | 實測 2026-12-05:工作十六重讀設計審卷證,席位要求 RETIRE-IF 寫量法與撤除清單、回退列齊順序(那份修的是另一份計劃,這裡只借通用教訓) |
| 這份不適用規則包的規矩 | 地基定稿的規矩都掛在 `configs/ast-grep/` 底下地基計劃新開的 C# 規則包目錄 與共用自檢的 `--alert-pack` 上;這份的產物是 ArchUnitNET 測試與目標架構節點 | 地基計劃(「CSharp規則包地基與回合結束檢查_計劃」) 範圍 1、2;實測 2026-12-08:工作樹 `git status` 列出這份改到的檔(`scripts/lumos`、`scripts/test_lumos.py`、`scripts/templates/csharp-arch-target.md` 與圖譜三篇),沒有一支在 `configs/ast-grep/` 底下 |
| 三個機制的最小解 | 複製式做法被否決過;硬套現況不出聲;沒有豁免就全紅 | [[Systems/android-arch-template]] 的 WHY(不選「每個開關組合各放一份範本」;2026-12-07 讀原文);S5 預期值「主線現況是 rc 0 印 Kotlin」;〈為什麼〉第三點 |
| `--modules single` 第一版不出 | 編排者裁定(2026-12-07);不手改沒有實測 | 實測 2026-12-05:工作二十五 C7,手改 6 行專案參考與組件載入後基線 21 過,不手改沒跑;裁定檔 `/private/tmp/claude-501/s/775841488459/scratchpad/l4b/orchestrator-decisions.md`〈架構守衛〉 |
| 硬套防呆只看原始碼副檔名 | 編排者裁定(2026-12-07);照 `_arch_code_file` 會誤擋純資源模組 | 實測 2026-12-08:〈實測〉R3(改測試後 S5 九條紅,其中八條是「只有資源檔、專案檔、`.kts`、`.py` 的範圍被擋」) |
| 選項要在該棧的開關表裡 | argparse 的選項是各棧聯集,擋不到單一棧不收的選項 | 實測 2026-12-08:〈實測〉R3(csharp 給 `--modules single` 原型是 rc 0) |
| 補丁在現主線套得上、數字更新 | 重套重跑 | 實測 2026-12-08:〈實測〉R1–R7 |

## 舊否決比對

| 舊否決(出處) | 說什麼 | 本草稿 |
|---|---|---|
| Android 目標架構開關計劃 | 不擴 `arch_targets` 欄位 | 一致 |
| 同上 | 產生器只讀不寫;舊檔清單採用後不重產 | 一致;節點範本裡也寫了「舊檔清單不要重產」 |
| 同上 | 清單檔不存在讓測試紅 | 一致(C3g) |
| 架構對齊可宣告目標架構 | 代碼審只讀起點版宣告;畢業例外同分支生效 | 一致:不動 `_arch_targets_at`、`_arch_legacy_at` |
| `[[Issues/架構對齊席與棧別檢核題可能相反]]` d2(d1「架構對齊優先於棧別檢核題」已被 d2 取代) | 兩席相反時不挑邊,併成一則警告、讓衝突被看見 | 不牴觸:不改審查席 |
| `Systems/android-arch-template` PITFALL | 產出的測試在工具鏈 repo 編不到 | 同樣適用 C#,已列回頭條件與人工驗收 |
| `_arch_tpl_scopes` 的既有測試 | 沒有已追蹤檔的範圍一律擋 | 原草稿牴觸(想放行),這一版改成照擋 |
| 零依賴家規 | 不採用新依賴 | 一致:C# 解析用正規式寫在產出的測試裡;ArchUnitNET 是消費專案的測試依賴 |

原草稿「`_SKELETON_RUN_CMD` 旁註解(尾巴不能省),提請翻案」那一列隨範圍 7 拿掉(內建指令的事歸 [[Projects/CSharp綁定測試讀結果檔_計劃]])。

2026-12-08 在工作樹(主線 b8434b27a 的圖譜)重敲:`lumos decisions Systems/android-arch-template` 回「無 decisions」;`lumos contracts Systems/android-arch-template` 回沒有登記合約;跟下面 2026-12-06 的結果相同。地基計劃〈不做〉與〈舊否決比對〉沒有一條講架構產生器或 `arch-template`(2026-12-07 讀定稿),不牴觸。

2026-12-06 在 c555d354e 的圖譜實查:`lumos rejections` 撈到 `Systems/android-arch-template` 的「不選:每個開關組合各放一份範本」——一致,這份照樣用開關資料檔加 frag 塊組出,不放每組開關一份的範本;`lumos decisions Systems/android-arch-template` 無決策紀錄;`lumos contracts` 查同一篇沒有登記合約。沒查出新的牴觸。

## 驗收條款

編號說明:S1–S13 沿用原草稿;原 S14–S18 不在這份(見〈不做〉第一點)。新條款從 S19 起編,免得跟工作二十五報告引用的舊編號混淆。

- [S1] [scope:1] 當以小資料檔加手寫期望值跑 `arch-template android` 時,四段輸出 應 與期望值逐位元組相同。 [test:t_arch_template_android_output_unchanged]
- [S2] [scope:1] 當跑 `arch-template csharp --root Shop --scope src/Shop.Domain` 並明給四個開關(`--modules multi --legacy all --ddd full --events outbox`)時,`--print node`、`--print targets`、`--print test` 三段 應 各以 rc 0 印出(`--legacy all` 沒有舊檔清單這一段),且測試段 應 不含 Kotlin 關鍵字;當不帶 `--print` 時 應 印四段預覽,舊檔清單那段標明不產;當不給 `--node` 時,節點名 應 是 `Systems/CSharp目標架構`。 [test:t_arch_template_csharp_basic]
- [S3] [scope:1] 當對 csharp 給 `--ui-state`、`--usecase` 或 `--interfaces` 時,應 以 rc 2 擋下並列出 csharp 收的開關;當對 android 給 `--events` 時 應 同樣擋下;當對 csharp 給 `--modules single` 時 應 以 rc 2 擋下並說 csharp 的 `--modules` 只收 multi,當對 android 給 `--modules single` 時 應 照收。 [test:t_arch_template_csharp_rejects_android_switches]
- [S4] [scope:3] 當對 8 組 csharp 開關組合逐一產出時,節點的規則數 應 等於測試段扣掉 A00 之後的測試方法數,且每條 RULE 的 `[test:]` 名 應 出現在測試段;資料檔 應 沒有 `modules=single` 的塊。 [test:t_arch_template_csharp_all_combos]
- [S5] [scope:2] 當 `arch-template android` 的範圍底下有 `.cs`、沒有 `.kt` 與 `.java` 時,應 以 rc 2 擋下並建議改用 csharp;當 `arch-template csharp` 的範圍底下有 `.kt`、沒有 `.cs` 時 應 擋下並建議改用 android;當範圍底下只有文件、只有資源檔(`.xml`、`.png`)、只有專案檔(`.csproj`、`.props`)、只有 `.kts` 或只有 `.py` 時,兩個棧 應 都放行;當範圍是 `.java` 檔時 android 應 放行。 [test:t_arch_template_stack_scope_mismatch]
- [S6] [scope:4] 當 `--legacy new-only` 時,測試段每條用到舊檔清單的規則 應 帶 `.WithoutRequiringPositiveResults()`,且 應 多印一支 A00;當 `--legacy all` 時測試段 應 完全不碰舊檔清單。 [test:t_arch_template_csharp_legacy_shape]
- [S7] [scope:4] 當 `--print legacy` 且範圍含 `.cs` 檔時,清單 應 列出範圍內全部 `.cs`(含路徑像測試的)與架構對齊會審的專案檔;範圍內路徑像測試的 `.kt` 應 不被收進 C# 的清單(Kotlin 專屬的判法不套到 C#)。 [test:t_arch_template_csharp_legacy_modes]
- [S8] [scope:1] 當讀安裝清單時,`scripts/templates/csharp-arch-target.md` 應 在 `_VENDORED_TREE_FILES` 裡。 [test:t_arch_target_csharp_template_vendored]
- [S9] [scope:4] 當把 `--legacy new-only` 的產出存進 C# DDD 範本複本、清單列入全部既有檔時,架構測試 應 全綠;當再編入一支不在清單的違規檔時,對應規則 應 紅;當把那支檔列進清單時 應 回到全綠。 [manual:在範本複本(不含 bin/obj、原 tests/ 移開)照文件步驟拆檔存檔後跑 dotnet test,帶三個環境變數;輸出存進 Verification]
- [S10] [scope:4] 當 partial 類別只有舊的那半在清單上、違規在新的那半時,對應規則 應 紅;當兩半都列時 應 綠。 [manual:同上複本,加一支 partial 的新檔]
- [S11] [scope:4] 當移開 `.lumos/arch-legacy.json` 時,用到清單的規則 應 紅並印出清單檔完整路徑。 [manual:同上複本]
- [S12] [scope:5] 當文件列出 csharp 的開關時,它 應 與 `_ARCH_TPL_STACKS` 的 csharp 列一致。 [test:t_arch_template_csharp_doc_matches_switches]
- [S13] [scope:5] 當目標節點 summary 沒有有效 RULE 行時,`lumos doctor` 應 印出照鄰居審的警告(既有行為,主線既有測試已釘住,不另開)。 [test:t_arch_target_doctor_soft_warnings]
- [S19] [scope:1] 當資料檔的同名 frag 塊在某組開關下有兩塊同時成立、或資料檔用到的 frag 佔位字在某組開關下沒有任何一塊成立時,產生器 應 拒絕並說原因;當把含 U+0085、U+2028、U+2029 的文字交給 `_csharp_str_lit` 時,它 應 把這三個字元跳脫成 `\uXXXX`。 [test:t_arch_template_csharp_data_file_guards]
- [S20] [scope:3] 當 `--events none` 時,產出 應 沒有 T02、T03;當 `--ddd lite` 時 應 沒有 G01–G07;八組產出 應 都有 N03 與 P01–P03。 [test:t_arch_template_csharp_all_combos]
- [S21] [scope:4] 當清單上的檔含逐字字串、原始字串或字元字面值、而且同一行後面還有型別宣告時,那個型別 應 被抽到;當清單上的檔有多個命名空間宣告時,讀取 應 丟例外。 [test:t_arch_template_csharp_legacy_shape]
- [S22] [scope:4] 當把某一層的原始檔清空時,A00 應 紅並點名那一層。 [manual:同 S9 複本,專案不編任何原始檔]
- [S23] [scope:4] 當把 G03 的違反檔列進舊檔清單時,G03 應 照紅(反射類不豁免)。 [manual:同 S9 複本]
- [S24] [scope:3] 當 `Anchors` 要找的型別在組件裡不存在時,用到它的規則 應 紅,訊息 應 點名型別全名並叫人改 `Layers.cs` 的 `Anchors`。 [manual:同 S9 複本,把 IUnitOfWork 改名後跑]
- [S25] [scope:3] 當以八種開關組合各產出並存進 C# DDD 範本複本時,基線 應 全綠。 [manual:在範本複本(不含 bin/obj、原 tests/ 移開)八種組合各拆檔存檔後跑 dotnet test,帶三個環境變數;輸出存進 Verification]
- [S26] [scope:5] 當讀 C# 採用文件時,它 應 寫明拆檔、移開重複套件、改 `Anchors` 三個步驟,並 應 寫明 G03–G05 不豁免。 [test:t_arch_template_csharp_doc_adoption_steps]
- [S27] [scope:1] 當從指令列跑 `lumos arch-template csharp --root Shop --scope src/Shop.Domain …` 而不給 `--node` 時,argparse 應 收下 csharp(位置參數的選項來自 `_ARCH_TPL_STACKS`)、以 rc 0 結束,宣告段的節點名 應 是 `Systems/CSharp目標架構`;當棧別不在 `_ARCH_TPL_STACKS` 時 應 以 rc 2 擋下。 [test:t_arch_template_csharp_basic]
- [S28] [scope:1] 當從指令列跑 `lumos arch-template android …` 而不給 `--node` 時,節點名 應 仍是 `Systems/Android目標架構`;當跑 `lumos arch-template --help` 時,位置參數 應 列出 android 與 csharp,用途說明 應 同時有 android 與 csharp 兩句用法、不含「目前只有 android」,每個開關旗標 應 寫明哪個棧收。 [test:t_arch_template_cli_stack_table]
- [S29] [scope:5] 當讀 `06-代碼審與推送.md` 的 `arch_targets` 那一列與 `skills/lumos-project-notes/SKILL.md` 時,它們 應 指到 `commands/target-arch-csharp-template.md`。 [test:t_arch_target_csharp_template_linked_from_usage]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 小資料檔 | 逐位元組相同 | 工作二十五(實作前後都綠);另 320 份主線新舊比對全同(一次性) |
| S2 | `csharp --root Shop --scope src/Shop.Domain` 加四個開關 | 三段各 rc 0 | 工作二十五;2026-12-08 重跑綠。主線現況是 rc 2(argparse 不收 csharp) |
| S3 | `csharp … --ui-state single` | rc 2 | 工作二十五;改壞 M01–M07 |
| S3 | `csharp … --modules single` | rc 2,訊息含「csharp 的 --modules 只收 multi」 | 實測 2026-12-08:改程式前 rc 0(紅),改後綠 |
| S4 | 8 組 | 規則數等於測試數;資料檔沒有 `modules=single` | 工作二十五(16 組時);2026-12-08 改成 8 組重跑綠。改壞 D21、D22 |
| S5 | `android --scope src/Shop.Domain`(有 `.cs`、`.csproj`、`.md`) | rc 2,建議 csharp | 工作二十五;改壞 M08–M13;編排者改壞一道 4 紅。主線現況是 rc 0 印 Kotlin |
| S5 | 兩個棧各對 `tools/gen`(只有 `.py`)、`mobile/res`(`.xml`、`.png`)、`infra/proj`(`.csproj`、`.props`)、`build/logic`(`.kts`) | 八種都 rc 0 | 實測 2026-12-08:原型八種都 rc 2(紅),改後綠 |
| S6 | `--legacy new-only` | 帶 `.WithoutRequiringPositiveResults()` 與 A00 | 工作二十五;改壞 D01–D07、D16、D17 |
| S7 | 範本四個範圍 | 56 支(52 支 `.cs` 加 4 支專案檔) | 工作二十五 C1。原草稿的「兩個範圍 38 支」沒重現同一組輸入,換掉 |
| S8 | 讀 `scripts/lumos` 的 `_VENDORED_TREE_FILES` | 含 `scripts/templates/csharp-arch-target.md` 一列 | 工作二十五原型;2026-12-08 重跑綠 |
| S9 | 56 支全列 | 26 過;A04 違反不列紅、列入 26 過、拿掉又紅 | 工作二十五 C1、C3a–c;編排者抽驗基線與 A04 |
| S10 | partial 只列舊半 / 兩半都列 | A04 紅 / 26 過 | 工作二十五 C4a、C4b;對照 C4c |
| S11 | 清單檔移開 | 19 紅 7 過,訊息「找不到舊檔清單 <完整路徑>」 | 工作二十五 C3g;編排者抽驗一致 |
| S12 | 文件開關表 | 與棧別表一致 | 未實跑,推定(文件還沒寫) |
| S13 | 節點沒有有效 RULE 行(含 summary 寫成 YAML 清單) | doctor 印「沒有有效 RULE 行…會照鄰居」 | 原草稿實測 T16;主線既有 `t_arch_target_doctor_soft_warnings` 斷言這一行,`t_arch_target_rules_shared_parser` 守反例(單行 summary 不准誤報) |
| S19 | frag 兩塊同時成立 / 用到的佔位字沒有成立的塊 | 拒絕 | 工作二十五;改壞 M17–M24、M34 |
| S19 | `_csharp_str_lit("a\u0085b\u2028c\u2029d")` | `"a\u0085b\u2028c\u2029d"`(三個字元都寫成跳脫) | 工作二十五;2026-12-08 重跑綠 |
| S20 | full/outbox | 25 條 | 工作二十五 C1;2026-12-08 R7 |
| S20 | lite/none | 16 條(少 G01–G07、T02、T03) | 工作二十五 C6;2026-12-08 R7 |
| S20 | full/none | 23 條(少 T02、T03) | 實測 2026-12-08:R5、R7 |
| S20 | lite/outbox | 18 條(少 G01–G07) | 實測 2026-12-08:R5、R7 |
| S21 | 字元字面值與宣告同一行 | 抽得到 | 工作二十五;改壞 D10 第一輪沒紅,案例改成同一行後紅 |
| S21 | 兩個命名空間宣告 | 19 紅,訊息「有 2 個 namespace 宣告…把檔拆開,或把它移出舊檔清單」 | 工作二十五 C3h;改壞 D18 補驗後紅 |
| S22 | 基礎設施層清空 | A00 紅「這幾層一個型別都沒載到,規則會空轉:基礎設施層」;A03 也紅 | 工作二十五 C5b |
| S23 | G03 違反檔列進清單 | 照紅 | 工作二十五 C3f |
| S24 | IUnitOfWork 改名 | 用到它的規則紅,訊息含「專案裡叫別的名字就改 Layers.cs 的 Anchors」 | 未實跑,推定(訊息字樣讀補丁;C5b 的 A03 是同一條路徑的旁證) |
| S25 | 八種組合 | 八種都 rc 0;all 是 25、23、18、16 過,new-only 是 26、24、19、17 過 | 實測 2026-12-08:R7 |
| S26 | 採用文件 | 三步驟都在 | 未實跑,推定 |
| S27 | 指令列 `csharp --root Shop --scope src/Shop.Domain`,不給 `--node` | rc 0,宣告段節點名 `Systems/CSharp目標架構` | 工作二十五原型 `t_arch_template_csharp_basic` 的「指令列收 csharp,不給 --node 用 Systems/CSharp目標架構」那條斷言;主線現況 rc 2「at_stack 只收這幾個:android」(2026-12-06 實跑,`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w47/out/probe-arch-template-csharp-main.txt`) |
| S27 | 指令列棧別給 `swift` | rc 2,訊息「at_stack 只收這幾個:android, csharp」 | 實測 2026-12-08:在範本複本實跑(argparse 那層擋);原型的 `swift` 測試案例是直接呼叫函式 |
| S28 | 指令列 `android …` 不給 `--node` | 節點名 `Systems/Android目標架構` | 實測 2026-12-08:在只有一支 `.kt` 的臨時 repo 實跑 `--print targets`;還沒有測試守 |
| S28 | `arch-template --help` | 列出 `{android,csharp}`;用途說明有 android 與 csharp 各一句用法、沒有「目前只有 android」;開關說明帶「android 收」「csharp 收」,`--modules` 那行另有「csharp 只收 multi」 | 實測 2026-12-08:實跑 `--help` 讀輸出;還沒有測試守(最後一項在 S3 的測試裡驗了) |
| S29 | 06 那一列與 `SKILL.md` | 都提到 `target-arch-csharp-template.md` | 未實跑,推定(文件與測試都還沒寫;比照主線 `t_arch_target_android_template_linked_from_usage`) |

## 回退

- **相依順序**:這份跟地基(第 4 層之 1)、資安(第 4 層之 2)、第 2 層都沒有程式相依,先撤後撤都可以;不依賴 `_RULEPACK_SAMPLE_RE`、`node_home.ignore` 的 `.cs`,也不依賴 `configs/ast-grep/` 底下地基計劃新開的 C# 規則包目錄。唯一的先後:`Systems/android-arch-template` 那篇兩邊共用,整份回退時它最後改回。
- **整份回退(逐檔)**:
  - `scripts/lumos`:還原產生器一族——拿掉 `_ARCH_TPL_STACKS`、`_ARCH_TPL_CSHARP`、`_ARCH_TPL_CS_CONVENTIONS`、`_arch_tpl_stack_mismatch`、`_arch_tpl_legacy_file_csharp`、`_csharp_str_lit`、`_arch_tpl_switch_flags`;`_ARCH_TPL_SWITCHES`、`_ARCH_TPL_TEST_FUN_RE`、`_ARCH_TPL_ROOT_RE` 改回獨立常數;`_arch_tpl_args_error`(含「不收的選項」那道檢查)、`_arch_tpl_blocks`、`_arch_tpl_compose`、`_arch_tpl_legacy`、`_arch_tpl_render`、`_arch_tpl_print_preview`、`cmd_arch_template` 改回只吃 android;argparse 的 `at_stack` 選項改回 `["android"]`、`--node` 預設改回 `Systems/Android目標架構`、用途說明與那句資料檔錯誤訊息改回原文;`_VENDORED_TREE_FILES` 拿掉 C# 資料檔那一列。
  - 刪 `scripts/templates/csharp-arch-target.md`、`skills/lumos-project-notes/commands/target-arch-csharp-template.md`;還原 `06-代碼審與推送.md` 的 `arch_targets` 那一列與 `skills/lumos-project-notes/SKILL.md` 裡指到 C# 範本的那句。
  - `scripts/test_lumos.py`:拿掉 13 支新測試(撤除清單的 11 支,加 `t_arch_template_android_output_unchanged`、`t_arch_template_stack_scope_mismatch`);把 `t_arch_template_android_doc_matches_switches` 改回原樣(主線現在斷言 `len(helped) == 6`)。要 `anchor approve`。
  - 圖譜:刪 `Systems/csharp-arch-template`;`Systems/android-arch-template` 撤掉 SEE 與兩行 WHY(查表、防呆)、`responsibility` 改回原句。
- 已採用的專案手上的測試專案與舊檔清單是它自己的檔,不受影響、照常能跑。
- 只想撤 C#、留查表:照 RETIRE-IF 的撤除清單做。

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
- 主線已有:`_ARCH_TPL_ANDROID`、`_ARCH_TPL_SWITCHES`、`_ARCH_TPL_TEST_FUN_RE`、`_ARCH_TPL_ROOT_RE`、`_arch_tpl_blocks`、`_arch_tpl_fill`、`_arch_tpl_compose`、`_arch_tpl_scope_error(scope)`、`_arch_tpl_test_path`、`_arch_tpl_args_error`、`_arch_tpl_scopes`、`_arch_tpl_konsist_test`、`_arch_tpl_legacy_file`、`_arch_tpl_legacy`、`_arch_tpl_print_preview`、`_kotlin_str_lit`、`_arch_tpl_render`、`cmd_arch_template`(`node` 預設寫死 `Systems/Android目標架構`)、`_arch_code_file`、`_VENDORED_TREE_FILES`;argparse 的 `arch-template` 段也寫死兩處:`at_stack` 的 `choices=["android"]`、`--node` 的 `default="Systems/Android目標架構"`(派發一律傳 `node=args.at_node`)。
- 主線沒有、原型新增:`_ARCH_TPL_STACKS`、`_ARCH_TPL_CSHARP`、`_arch_tpl_stack_mismatch`、`_arch_tpl_legacy_file_csharp`、`_csharp_str_lit`、`_arch_tpl_switch_flags`、`_ARCH_TPL_CS_CONVENTIONS`。
- 原草稿說要改名或加參數的 `_arch_tpl_konsist_test`、`_arch_tpl_test_path`:原型沒改名,留給 android 那列用。
- 細項:「主線已有」那 20 個名字在主線 `scripts/lumos` 各有一個定義(`cmd_arch_template` 的簽章是 `node="Systems/Android目標架構"`);「主線沒有」那 7 個名字主線零筆。`_arch_code_file` 是「不是測試路徑、有副檔名、不在 `_PITFALL_DIFF_SKIP_EXT`」。`_arch_tpl_scopes` 對沒有已追蹤檔的範圍回「底下沒有任何 git 已追蹤的檔」。主線 `_VENDORED_TREE_FILES` 只有 `scripts/templates/android-arch-target.md` 一列。
- 測試:主線已有 `t_arch_target_doctor_soft_warnings`、`t_arch_target_rules_shared_parser`、`t_arch_target_android_template_linked_from_usage`、`t_arch_template_android_doc_matches_switches`(主線斷言 `len(doc) == 6 and len(helped) == 6`)、`t_arch_template_android_rejects_bad_input`(比對「剛好一支」)。本計劃綁的 13 支新測試:工作樹已有 9 支(原型帶的 7 支 C# 加 `t_arch_template_android_output_unchanged`、`t_arch_template_stack_scope_mismatch`);還沒寫的 4 支是 `t_arch_template_csharp_doc_matches_switches`、`t_arch_template_csharp_doc_adoption_steps`、`t_arch_target_csharp_template_linked_from_usage`、`t_arch_template_cli_stack_table`(文件與 `--help` 那半,範圍 5 落地時寫)。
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
- 範圍 5 與 S12、S26、S29 沒有原型;S13 綁主線既有測試;S28 的 android 預設節點與 `--help` 字樣沒有原型測試(`--help` 的 modules 那行 2026-12-08 在 S3 的測試裡驗了「csharp 只收 multi」)。
- 58 道改壞(M01–M36、D01–D22)與 320 份 Android 新舊比對這次沒重跑;裁定改到的兩處(防呆、選項檢查)只各做了「先紅後綠」,沒有逐道改壞。
- 25 種違反、partial、A00、清單檔移開(S9–S11、S22–S24)這次沒重跑,是工作二十五在 51b8c7b11 的結果;資料檔這次只拿掉 `modules=single` 的兩塊。
- C# 畢業流程(舊檔改到符合後從清單移除)沒實跑。
- 範本原 `tests/` 留著時重複掛套件會怎樣沒測。
- ArchUnitNET 對主詞為空的官方說明沒查到。
- 產出的 RULE 行綁的測試,用主線內建指令(`dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true`)跑不跑得到,沒驗。
- 工作二十五的範本複本 `/private/tmp/claude-501/s/634972713162/scratchpad/w25/run/ddd` 只在舊暫存區還有(重開機會清);要重建複本從 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/` 起(2026-12-08 的 R7 就是這樣重建的)。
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
2. **`Anchors` 的 9 個型別名要不要做成參數(第八節 4)。** 建議第一版不做:9 個參數會讓指令很難用,而且還沒有第二個命名風格的樣本。靠訊息點名加文件步驟,由 2027-02-05 那條回頭條件看實際手改量。
3. **G03–G05 第一版要不要接舊檔豁免(第八節 9)。** 建議不接、文件明寫「有舊帳選 `ddd=lite`」。接法看起來不難,但沒做、沒驗;沒驗的豁免比沒有豁免危險(可能變成全豁免)。
4. **partial 補丁的 `Compile Include` 後門(第八節 7)。** 建議第一版記成 PITFALL 不補。要補得讀專案檔的編譯項目,等於在產出的測試裡再寫一段 MSBuild 解析。
5. **專案檔內容用猜的(第八節 5、13)。** 建議維持猜測加註解加文件步驟,不加參數。single 那一半已照裁定不出。
6. **C# 預設節點名 `Systems/CSharp目標架構`(第八節 11)。** 建議照用,跟 Android 那篇對稱。
7. **那句 Android 錯誤訊息改成通用說法(第八節 12)。** 建議接受。只有改資料檔的人看得到,四段輸出不含它。
8. **開關維持四個。** 已裁(編排者 2026-12-07):`modules=single` 第一版不出。`events` 的意義已經改正。
9. **舊檔清單收專案檔與路徑像測試的 `.cs`(第八節 6)。** 建議照原型。請設計審確認跟 Android 那列的教訓是同一件事。
10. **條款編號從 S19 起跳。** 建議落地時看條款 lint 要不要連號;要的話重編,附新舊對照。
11. **跟別份計劃的先後(2026-12-08 查證後改寫)。** 方法名樣式已在主線,不用等。內建指令那半在 `[[Projects/CSharp綁定測試讀結果檔_計劃]]`(`status: todo`),它沒合之前內建指令還帶 `TreatNoTestsAsError` 尾巴。建議本計劃先合(產生器只印不寫),採用文件寫明「綁定測試閘跑不跑得到這批測試還沒驗」。
12. **硬套防呆的「程式檔」怎麼判。** 已裁(編排者 2026-12-07):只看原始碼副檔名。代價寫在範圍 2:完全沒有任何棧原始碼的範圍不擋。
13. **硬套防呆留不留在這份。** 它是新的擋下點、跟「平移 C#」不是同一件事;留在這份的理由是加了 csharp 之後選錯棧才變成常見錯誤。編排者裁了它的判法(第 12 項),本稿照留。
14. **csharp 的 `--modules` 開關留著只收 multi,還是整個拿掉(2026-12-08 實作裁定時冒出來的)。** 本稿照「留著」做:四個開關都要明給、節點上的開關註記照寫 `modules=multi`,日後補 single 不用改既有指令。另一個做法是 csharp 這一列先不要 `modules`(三個開關),補 single 時再加;好處是不用回答一題只有一個答案的問題,壞處是日後加開關會讓既有指令少給一個開關而被擋。
15. **「不收的選項」那道檢查留不留(2026-12-08)。** 它是照第 14 項「留著」才需要的;對 Android 沒有行為變動(android 每個開關收的就是指令列的全部選項)。第 14 項改成「拿掉」的話這道檢查可以不加。
