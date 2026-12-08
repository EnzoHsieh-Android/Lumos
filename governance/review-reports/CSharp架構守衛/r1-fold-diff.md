# r1 折入改了什麼(CSharp架構守衛,2026-12-08;給第二輪看修補範圍用,只列事實)

基準:第一輪凍結的版本(`r1-snapshot.md`、派工單的 spec_commit)。下面是折入後工作樹相對那個版本的改動;沒有提交。

## scripts/lumos

| 位置 | 改了什麼 | 對應發現 |
|---|---|---|
| `_ARCH_TPL_FRAG_RE` | frag 名字的樣式從「大寫字母、數字、底線」改成只收大寫字母與底線 | b2 |
| `_arch_tpl_compose` | frag 內文含佔位字就拒絕 | b2 |
| `_arch_tpl_scope_error` | 多一個參數 `short_hint`(只有一段的範圍怎麼說),預設是 Android 原文 | i4 |
| `_arch_tpl_scopes` | 多收 `short_hint` 並轉交 | i4 |
| `_arch_tpl_root_error`(新) | 查那一列的 `--root` 樣式、保留字集合、長度上限 | b1 |
| `_arch_tpl_args_error` | `--root` 的檢查改叫 `_arch_tpl_root_error` | b1 |
| `_ARCH_TPL_CS_LAYERS`、`_arch_tpl_layers_csharp`(新) | 四支 `<根>.<層>.csproj` 各要剛好一支落在範圍底下;缺的、重複的點名 | c2、i3、b5 |
| `_arch_tpl_scope_fit`(新) | 先硬套防呆,再叫那一列的 `scope_check` | c2、i3、b5 |
| `_arch_tpl_test_where`、`_arch_tpl_test_where_csharp`(新) | 存放說明從 lambda 改具名函式;C# 那支加 `dotnet sln add` 與「測試數不是零」 | a1、i1 |
| `_ARCH_TPL_STACKS` | 兩列各多四欄 `root_reserved`、`root_max`、`scope_short`、`scope_check`;表上方註解寫命名慣例與不重用 `_RG_SRC_EXTS`、`_TG_SRC_EXTS` 的理由 | b1、i4、c2、a1、a3 |
| `cmd_arch_template` | `node` 只有 None 才補預設;範圍檢查改叫 `_arch_tpl_scope_fit`,傳 `root_pkg` | k3、c2 |

## scripts/templates/csharp-arch-target.md

| 位置 | 改了什麼 | 對應發現 |
|---|---|---|
| 檔頭註解 | frag 規則改成跟程式一致;寫明 `events=none` 的定義、規則數 25、22、18、16、逐條寬容的原則、名字比對一律經 `NameEndsWith` | c8、b6、c1、c4 |
| frag `NOT_VALUE`(新) | N04 排除純資料:full 用值物件標記、lite 排除 record | c3 |
| frag `OR_DOMAIN_EVENT`(新) | G03 在 `events=none` 不把領域事件算進去 | b6 |
| frag `LEGACY_PROJECT`(新) | new-only 時專案檔列在舊檔清單上就跳過那一條 | i2 |
| 規則行 A05、A06、P02 | 講明認的是 `FrameworkNamespaces` 清單、專案要自己補 | c7 |
| 規則行 P02、P03 | 講明可以少、不可以多 | c6 |
| 規則行與測試 G07 | 條件從 `ddd=full` 改成 `ddd=full,events=outbox` | b6 |
| 規則行與測試 N02 | 分兩版:outbox 版照舊;none 版只講控制器,測試名 `N02_控制器放在API層的Controllers而且密封` | c3、b6 |
| `Layers.cs`:`WalkScopes`、`ScopeFiles`(新) | 範圍目錄只走一次;跳過 bin、obj、node_modules、點開頭的目錄與連結目錄 | r1 |
| `Layers.cs`:`FrameworkNamespaces` | 四個前綴補到十二個 | c7 |
| `Layers.cs`:`NameEndsWith`(新) | 名字結尾的樣式,讓過反引號加個數的尾巴 | c4 |
| `Layers.cs`:`Anchors` | 各型別的塊照開關條件收(只列用得到的) | c3、b6 |
| `LegacyList.cs` | 重寫型別名抽取:`Token` 正規式加照大括號走的 `NamesIn`(巢狀累加、並列各算、泛型帶個數);判不出來的檔進 `Unresolved`,不丟例外;`IsLegacy` 不再抹掉泛型個數;新檔集合改讀 `Layers.ScopeFiles` | c5、b3、r2、b4、r1 |
| 測試 A00 | 塊條件從 `legacy=new-only` 改成一律收 | c1 |
| 測試 L00(新,new-only) | 判不出來的檔逐檔列出,訊息依在不在舊檔清單上分開講 | c5、b3、r2 |
| 各條規則式 | 主詞是某一類型別的(T03、G01、G02、G06、G07、D01、N01、N02、N03 的 API 那條、N04)直接寫 `.WithoutRequiringPositiveResults()`;主詞是整層的留 `{{LENIENT}}` | c1 |
| 名字比對 | D01、D02、N01、N02、N04 改用 `HaveNameMatching(NameEndsWith(...))` 或 `NotHaveNameMatching`;G04 先去泛型尾巴再比,泛型倉儲介面一律報 | c4 |
| P01–P03 | 找專案檔改讀 `ScopeFiles`;開頭加 `{{LEGACY_PROJECT}}`;P02、P03 的專案參考改成差集比 | r1、i2、c6 |
| 專案檔開頭的註解 | 加進方案檔、中央套件管理時拿掉 Version | i1、i5 |
| G05 的規則行與測試訊息 | 「連動走領域事件」改成「要連動由用例或領域事件協調」(`events=none` 的產出不該叫人走領域事件) | c3、b6 |
| 節點正文 | 多三條:範圍要涵蓋四層、測試專案要加進方案檔、主詞可以合理地空的規則不會因為沒東西可查而紅;「規則認得的型別」那條的舉例從 AggregateRoot 換成 DomainException | c2、i1、c1、c3 |

## scripts/test_lumos.py

- 常數與輔助:`_ARCH_TPL_CS_CONVENTIONS` 改成兩種舊檔模式各一組;新 `_ARCH_TPL_CS_LAYERS`;`_arch_tpl_cs_repo` 補三支層專案檔與 `alt/Shop.Core.<層>/`;新 `_arch_tpl_cs_fun_bodies`、`_arch_tpl_cs_names_in`。
- 新測試:`t_arch_template_csharp_scope_layers`(S30)、`t_arch_template_csharp_rule_shapes`(S34–S37)。
- 重寫:`t_arch_template_csharp_legacy_shape`(S6、S21、S38)。
- 改:`t_arch_template_csharp_basic`(四個範圍;S31、S32、S33)、`t_arch_template_csharp_rejects_android_switches`(四個範圍)、`t_arch_template_csharp_all_combos`(規則數公式、G07、N02 兩版)、`t_arch_template_stack_scope_mismatch`(C# 案例改四層、多給一個範圍)、`t_arch_template_csharp_legacy_modes`(四個範圍)、`t_arch_template_csharp_data_file_guards`(frag 兩個洞)、`t_arch_template_android_rejects_bad_input`(S32 `--node ''`、S30 一段範圍字樣不變的對照)。
- 沒動:`t_arch_template_android_output_unchanged` 與其餘 Android 測試。
- 測試檔改了,`anchor approve` 沒做(留給編排者)。

## 計劃 `Projects/CSharp架構守衛_計劃`(修訂版四 → 五)

| 段 | 改了什麼 |
|---|---|
| 檔頭 | 加修訂版五的說明 |
| 〈摘要〉 | 加「第一輪折入後」一組數字;「拿不準」拿掉已驗的一條、加三條 |
| RETIRE-IF 的撤除清單 | 整段改寫(只撤 C# 實做一次的結果);加一條 `when-gone` 的回頭條件 |
| 〈實測〉 | 加第四張表 F1–F16 |
| 範圍 1 | 表欄清單、命名慣例、`--node` 空字串、`--root` 保留字與長度(含最小解)、frag 兩道 |
| 範圍 2 | 不重用副檔名常數的理由、csharp 的範圍要涵蓋四層(含最小解與例)、只有一段的範圍不支援 |
| 範圍 3 | A00 與 L00、`ddd=lite` 與 `events=none` 的定義、規則數 25、22、18、16、`Anchors` 照開關、逐條寬容表、泛型名字、前綴清單、專案參考可以少、走訪剪枝、存放說明;「沒有現成官方做法」那句改寫 |
| 範圍 4 | 命名空間照大括號算與 L00(含最小解)、泛型個數、補丁第二條改寫、專案檔規則看舊檔清單;拿掉「多個命名空間宣告時丟例外」 |
| 範圍 5 | 加八項要寫明的事、清單收什麼、另外三處同步 |
| 〈不做〉 | 改兩句(多命名空間、P 組)、加三句(repo 根與專案檔命名、有事件不走 outbox、不防重產與預覽不截斷);加四條 REVISIT |
| 〈實務隱患〉 | 守衛面的擋下點、誤報加兩條、漏報加四條、〈驗證深度〉改寫並加規模 |
| 〈依據來源〉 | 「主詞為空」那列改寫(官方來源);加八列;「ArchUnitNET 只報型別名」那列補一句 |
| 條款 | 改 S2、S4、S6、S7、S19、S20、S21、S22、S27;加 S30–S41 |
| 預期值表 | 改 S2、S3、S4、S5、S6、S7、S9、S10、S11、S20、S21、S22、S25、S27 各列;S19 加一列;加 S30–S41 的列 |
| 〈回退〉 | 整份回退改成以反向還原功能提交為主、清單降成核對用並補齊;只撤 C# 那句改寫 |
| 附錄 B、D | 新增的名字、測試支數、沒重跑的項目 |
| 〈要人裁〉 | 加第 16、17、18、19 項;第 2、12 項補一句 |
| 〈審計修正紀錄〉(新) | r1 兩行加逐條去向 |

## 圖譜筆記

- `Systems/csharp-arch-template`:摘要行與正文照折入後的行為更新(見檔案差異)。
- `Systems/android-arch-template`:〈各棧共用的部分〉補表欄與 frag 兩道限制。

## 沒有改的

- 六份席報告、`r1-snapshot.md`、`r1-dispatch.json`、`r1-preflight.md`。
- `scripts/templates/android-arch-target.md`(零差異)。
- 技能文件(`skills/lumos-project-notes/` 底下):範圍 5 還沒落地,這一輪只把要寫的事加進計劃。
- `governance/anchor-baseline.json`。

## 這一輪另存的卷證

- `r1-intake.md`、`r1-fold-diff.md`(這份)、`r1-repro.txt`。
