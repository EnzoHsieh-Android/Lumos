# CSharp架構守衛_計劃 首輪前掃(2026-12-08)

對象:`/Users/enzo/harness/lumos-csharp-l4-arch/docs/lumos-toolchain-knowledge/Projects/CSharp架構守衛_計劃.md`
做法:固定四類清單逐條掃;第 ④ 類每句「某函式/機制會做 X」都開檔讀那段碼,能跑的就跑。

## ① 未定義的詞

沒有命中。查過:工作二十五/十六、C# DDD 範本、M01–M36、D01–D22、V-<規則>、C1–C7、R1–R7、T1–T16、A00、Anchors、frag、第八節、要人裁第 N 項、編排者——都在〈為什麼〉、〈範圍〉或〈附錄〉A 有一句定義。

## ② 壞引用(直接修)

| 位置 | 改前 | 改後 |
|---|---|---|
| 檔頭、依據來源、舊否決比對(共 4 處) | `[[Projects/CSharp規則包地基與回合結束檢查_計劃]]` | 不寫成連結,第一次出現註明「還在分支 csharp-l4-rulepack 上、沒合進主線」。這個工作樹(底座主線)沒有那篇,寫成連結是壞連結 |
| 檔頭、不做、依據來源、回退 | `` `configs/ast-grep/csharp/` `` | 「`configs/ast-grep/` 底下地基計劃新開的 C# 規則包目錄」。那個目錄只在地基分支,refcheck 報 missing |
| 範圍 5 | 新檔 `skills/lumos-project-notes/commands/target-arch-csharp-template.md` | 後面加「(新增)」,refcheck 才認得是將新增的檔 |
| 依據來源 | 表中間有一行空白,後三列被切成另一張沒有表頭的表 | 拿掉那行空白 |

其餘查過都在:8 個 `[[連結]]`、13 個暫存區絕對路徑、反引號裡的函式/常數/測試名(不在的只有三個被原型併掉的舊常數與四支還沒寫的測試,稿裡都照實寫了)。

## ③ 範圍自相矛盾(直接修)

| 位置 | 改前 | 改後 |
|---|---|---|
| 依據來源 | 留著「主線現況沒變(補丁要動的地方)…2026-12-07 grep」一列 | 刪掉,換成「補丁在現主線套得上、數字更新」(工作樹已套原型,那一列不再成立) |
| 回退 | 「原草稿範圍 6、7 可各自獨立回退隨另案移走」 | 刪掉(〈不做〉已改寫成查證後的著落,沒有「另案」了) |
| 摘要「沒實測、是設計」 | 列了範圍 6(圖譜) | 改成「範圍 6 已先寫兩篇 Systems」 |
| 預期值表 S8 | 「未實跑,推定(這一列還沒加)」 | 「工作二十五原型;2026-12-08 重跑綠」(工作樹已有那一列與測試) |
| 預期值表 S20、S25 | 留著 single 的三列 | 刪掉;S20 補 full/none 23、lite/outbox 18 兩列 |
| 附錄 B | 標題與細項寫成「2026-12-07 在唯讀工作樹重核」 | 改成對「沒套補丁的主線」的對照,補工作樹已有 9 支、還沒寫 4 支測試 |

## ④ 機械宣稱驗語意(逐條改前→改後)

| # | 位置 | 改前 | 改後 | 讀到/跑到什麼 |
|---|---|---|---|---|
| 1 | S2、預期值表 S2 | 「當跑 `arch-template csharp --root Shop --scope src/Shop.Domain` 時,應以 rc 0 印出節點、測試、舊檔清單、宣告四段」 | 指令補四個開關;「`--print node/targets/test` 三段各 rc 0(`--legacy all` 沒有舊檔清單這段);不帶 `--print` 印四段預覽」 | `_arch_tpl_args_error`:少給開關就 rc 2;`--legacy all` 配 `--print legacy` 也是 rc 2。綁的測試 `t_arch_template_csharp_basic` 驗的正是三段 |
| 2 | S7 | 「當棧是 android 時收檔規則應不變」 | 「範圍內路徑像測試的 `.kt` 應不被收進 C# 的清單」 | 綁的測試 `t_arch_template_csharp_legacy_modes` 沒有跑 android;它驗的是 Kotlin 專屬判法沒套到 C#。Android 收檔不變由既有 android 測試與 S1 守 |
| 3 | S19、範圍 1 frag 那點 | 「同名 frag 塊在某組開關下沒有任何一塊成立…應拒絕」「每組開關要剛好一塊成立」 | 「資料檔用到的 frag 佔位字在某組開關下沒有任何一塊成立時拒絕(沒被用到的名字不查)」 | `_arch_tpl_compose`:frag 不成立只是不放進佔位字表;要到 `_arch_tpl_fill` 遇到表外佔位字才拒絕 |
| 4 | S19、範圍 1 `_csharp_str_lit` 那點 | 「當範圍路徑含 U+0085、U+2028、U+2029 時,產出的 C# 字串字面值應把它們跳脫」 | 「當把含這三個字元的文字交給 `_csharp_str_lit` 時應跳脫」;範圍 1 補一句「放在 `--scope` 裡更前面就被擋」 | 實跑 `_arch_tpl_scope_error("src/a<字元>b")` 三個都回「有控制字元」(`_PATH_SPECIAL_CATS` 含 Cc、Zl、Zp);綁的測試是直接呼叫函式 |
| 5 | 範圍 3、依據來源 | 「編號 A/G/T/N/P」 | 「A、T、G、D、N、P 六組(6、3、7、2、4、3 條)」 | 資料檔 25 條 RULE 的 `[test:]` 名有 D01、D02;範本 README〈DTO、命名與命名空間〉也有 D 組 |
| 6 | S28、預期值表 S28 | 「`--help` 的說明應不含『目前只有 android』『六個開關』」 | 「用途說明應同時有 android 與 csharp 兩句用法、不含『目前只有 android』」 | 實跑 `--help`:用途說明(指令索引那段)裡 Android 那句仍是「問人六個開關」,對 Android 是對的;原型拿掉的只是子指令一行說明裡的「照訪談的六個開關」 |
| 7 | 範圍 1 | 「`_arch_tpl_blocks`、`_arch_tpl_compose`、`_arch_tpl_legacy`、`_arch_tpl_render`、`_arch_tpl_print_preview`、`cmd_arch_template` 改吃棧別列」 | 只有 `_arch_tpl_render` 與 `cmd_arch_template` 吃整列;其餘四支各多收那一列的一個欄位 | 讀簽章:`_arch_tpl_blocks(text, switches)`、`_arch_tpl_compose(blocks, sw, slots, fun_re)`、`_arch_tpl_legacy(under, legacy_file)`、`_arch_tpl_print_preview(root, parts, node, test_where, sw_text)` |
| 8 | S20(綁 `t_arch_template_csharp_all_combos`) | 條款說「沒有 T02、T03」「沒有 G01–G07」,測試只照公式數條數 | 測試補逐組比對規則編號集合(不是改計劃,是補測試) | 把 N04 改成只在 outbox 收、T02 改成一律收(條數不變)時,舊斷言照綠 |

另外三個「未實跑,推定」實跑後改成實測(不算命中,只是補證據):S27 的 `swift`(rc 2,argparse 擋)、S28 的 android 預設節點名、S28 的 `--help` 字樣。

讀過、對得上的(沒改):`_arch_tpl_switch_flags` 取各棧聯集;`_arch_tpl_legacy_file_csharp` 是「架構對齊會審的檔或任何 `.cs`」;資料檔的 `Anchors` 是 9 個型別、找不到時訊息點名全名並叫人改 `Layers.cs`;`LegacyList` 的去註解正規式含一般、逐字、原始字串與字元字面值;同名型別那一步只掃 `ScopeDirs`;清單檔不存在與多個命名空間宣告都丟例外、訊息字樣跟預期值表一致;A00 的訊息字樣;`t_arch_target_doctor_soft_warnings` 斷言「沒有有效 RULE」那一行;`t_arch_template_android_output_unchanged` 釘著「少給開關」「`--root` 不合法」兩句原文;主線 `TEST_METHOD_RE` 認得 `A01_領域層不依賴其他層`。

## 動到核心裁定、沒有自己改的(交編排者)

1. **csharp 的 `--modules` 開關是「留著只收 multi」還是「整個拿掉」。** 裁定只說 single 第一版不出。我照「留著」做(四個開關都要明給,補 single 時既有指令不用變),並因此加了一道「選項要在該棧開關表裡」的檢查(argparse 的選項是各棧聯集,擋不到)。另一個做法是 csharp 那列只剩三個開關。寫在計劃要人裁第 14、15 項。
2. **「只看原始碼副檔名」的代價:完全沒有任何棧原始碼的範圍(只有 `.py`、只有資源檔)不擋。** 原型對「只有 `.py`」是擋的(訊息「裡面的程式檔沒有一種產生器認得」),照裁定改成放行,原本那條測試斷言也跟著反過來。這是裁定的直接後果,計劃範圍 2 與實務隱患〈漏報〉寫明了;如果編排者要「沒有任何棧原始碼也擋」,是另一條規則。
3. **硬套防呆留不留在這份(原要人裁第 13 項)。** 裁定裁了它的判法,我當成「留」;沒有明文。
4. **S25 從「三種形狀各跑」改成「八種組合各跑」。** single 拿掉後我把條款改寬並實跑了(八種基線全綠);條款仍標人工驗收。
5. **要人裁第 11 項(跟別份計劃的先後)依查證改寫了建議**:方法名樣式已在主線、不用等;內建指令那半在 `Projects/CSharp綁定測試讀結果檔_計劃`(todo)。「產出的 RULE 綁的測試用內建指令跑不跑得到」沒驗。
6. 要人裁第 1–7、9、10 項原樣保留(都有建議,等設計審或使用者)。
