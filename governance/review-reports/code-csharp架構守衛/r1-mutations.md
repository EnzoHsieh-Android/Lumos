# 目標架構產生器(C# 棧)變異檢查

複本:/private/tmp/claude-501/s/775841488459/scratchpad/l4arch-mut/repo(頭 9da1c91af);每處改完用 grep 驗過套上、跑完還原。
總共 30 處:殺掉 20、存活 8、等價 2。
範圍說明:依協調者中途指示縮小。編號 1-6 是第一批,當時的做法是窄關鍵字沒紅就升級跑整組 `arch_template` 再加 `arch_target`。編號 7-30 是第二批,每處只跑一次 `-k arch_template_c`,沒紅就直接記存活,沒有整組複核。
原始輸出在 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-mut/h/logs/。
關鍵字欄:cs=arch_template_csharp;c=arch_template_c;full=arch_template 整組後再 arch_target。

|編號|函式|改壞了什麼(原文→改後)|跑的關鍵字|結果|
|---|---|---|---|---|
|1|_arch_tpl_blocks|`if m.group(2) != "*":` → `== "*":`|cs|殺掉:csharp_all_combos 等 235 項紅|
|2|_arch_tpl_blocks|`if not eq or v not in switches.get(k, ()) or k in cond:` → 拿掉 `or k in cond`|full(cs 沒紅,再 arch_template 沒紅,再 arch_target 沒紅)|存活|
|3|_arch_tpl_blocks|同一行 → 拿掉 `not eq or`|full(同上)|等價:沒有 `=` 時 v 是空字串,不在任何開關選項裡,仍被 `v not in switches` 擋|
|4|_arch_tpl_blocks|同一行 → 拿掉 `v not in switches.get(k, ())`|cs|殺掉:t_arch_template_csharp_data_file_guards 例外 'usecase'|
|5|_arch_tpl_blocks|`bool(m.group(3))` → `False`(非 frag 塊的 convention 旗標)|full|等價:只有 frag 塊的 conv 值被 compose 用,code/test 塊的這格沒人讀|
|6|_arch_tpl_blocks|`if not blocks:` → `if blocks is None:`|full|存活|
|7|_arch_tpl_frag_error|`if name in slots:` → `if False:`|c|殺掉:資料檔:frag 兩塊同時成立 → 拒絕|
|8|_arch_tpl_frag_error|`if inner:` → `if False:`|c|殺掉:資料檔:frag 內文有產生器的佔位字 → 拒絕|
|9|_arch_tpl_scope_fit|`stack_mismatch(...) or (check(...) if check else None)` → 兩個檢查換順序|c|存活|
|10|_arch_tpl_layers_csharp|`names.count(w) == 0` → `<= 1`(缺層判斷)|c|殺掉:csharp_all_combos、S4 組合等 236 項紅|
|11|_arch_tpl_layers_csharp|`if not miss and not dup:` → `if not miss:`|c|殺掉:S30 同一支層專案檔有兩支|
|12|_arch_tpl_layers_csharp|`for f in {f for fs ...}` → `for f in [f for fs ...]`(去重集合改清單)|c|存活|
|13|_arch_tpl_layers_csharp|`_ARCH_TPL_CSHARP_LAYERS` 拿掉 "Api"|c|殺掉:S30 只給領域層 → 點名缺的三層|
|14|_arch_tpl_stack_mismatch|`if any(f.endswith(exts) ...): continue` → `all(`|c|殺掉:csharp_all_combos 等 243 項紅|
|15|_arch_tpl_stack_mismatch|`fit = [... if any(f.endswith(row["exts"]) ...)]` → `all(`|c|存活|
|16|_arch_tpl_stack_mismatch|`if fit:` → `if True:`|c|殺掉:csharp_scope_layers 例外 list index out of range|
|17|_arch_tpl_root_error|`row["root_re"].fullmatch(root_pkg)` → `.match(root_pkg)`|c|殺掉:--root 'Shop..X' 拒絕等 3 項|
|18|_arch_tpl_root_error|`len(root_pkg) > row["root_max"]` → `>=`|c|殺掉:S31 --root 194 個字照收|
|19|_arch_tpl_root_error|`root_pkg.split(".")` → `root_pkg.split(".")[:1]`(只查第一段保留字)|c|殺掉:S31 --root 'Shop.string' 拒絕等 4 項|
|20|_ARCH_TPL_STACKS.csharp|`"root_max": 194` → `193`|c|殺掉:S31 --root 195 個字訊息的上限數字、194 照收|
|21|_arch_tpl_legacy_file_csharp|`_arch_code_file(f) or f.endswith(".cs")` → `and`|c|殺掉:S46 舊檔清單 56 支 等 7 項|
|22|_arch_tpl_legacy_file_csharp|同一行 → 只剩 `_arch_code_file(f)`|c|殺掉:S7 清單含路徑像測試的 .cs|
|23|_csharp_str_lit|`ensure_ascii=False` → `True`|c|殺掉:C# 字面值:$ 與大括號原樣、中文原樣|
|24|_csharp_str_lit|正規式字元類 `[\u0085  ]` → `[\u0085 ]`(拿掉 U+2029)|c|殺掉:U+0085、U+2028、U+2029 跳脫|
|25|_arch_tpl_inputs|`if want_legacy:` → `if True:`|c|殺掉:S2 預覽四段都有標頭(legacy=all 也產出清單段)|
|26|_arch_tpl_scope_error|`if _config_glob_error(scope):` → `if False:`|c|存活|
|27|_arch_tpl_scope_error|`for ch in "*?["` → `"*?"`|c|存活|
|28|_arch_tpl_scope_error|`s in ("", ".", "..")` → `("", ".")`|c|存活|
|29|cmd_arch_template|`switches["legacy"] == "new-only"` → `== "all"`|c|殺掉:S2 預覽四段都有標頭等 3 項|
|30|cmd_arch_template|`node = row["node"] if node is None else node` → `if not node else`|c|殺掉:S32 --node 給空字串 → 照舊擋下|

(編號是本表的流水號;對應 /private/tmp/claude-501/s/775841488459/scratchpad/l4arch-mut/h/muts.py 的原始編號:1-6→1-6、7→7、8→8、9→34、10→29、11→31、12→32、13→33、14→26、15→27、16→28、17→22、18→23、19→24、20→57、21→41、22→42、23→46、24→70、25→52、26→16、27→19、28→20、29→53、30→54。logs 檔名用原始編號:前六處是 m<n>_cs / m<n>_full,後面是 n<n>_c。)

## 存活與等價的判斷

### 等價
- 3:`not eq` 拿掉不改行為。沒有 `=` 時 partition 回的 v 是空字串,開關選項裡沒有空字串,照樣被擋。
- 5:`bool(m.group(3))` 只在 code/test/rule/node 塊上填第三格,compose 只讀 frag 塊的這一格;換成 False 沒有任何輸出差異。這一格對非 frag 塊是死值。

### 存活(8 處)
- 2 `_arch_tpl_blocks` 去掉 `k in cond`:**測試缺口**,資料檔裡的邏輯碰得到。
  - 補:t_arch_template_csharp_data_file_guards 再加一例,塊頭寫 `=== node x modules=multi,modules=multi`(同一開關寫兩次),預期 `_arch_tpl_blocks` 回 `(None, "塊頭的條件寫錯:…")`。
  - 現有測試只守「寫錯字、別棧的開關」。
- 6 `if not blocks` 改成 `is None`:**測試缺口**。
  - 補:同一支 data_file_guards,直接呼叫 `m._arch_tpl_blocks("只有散文沒有塊頭", {"modules": ("multi",)})`,預期 `(None, "沒有任何塊")`。
  - 現在的版本空塊回 `([], None)`,compose 會產出空節點與空測試,不報錯。
- 9 `_arch_tpl_scope_fit` 兩個檢查換順序:**測試缺口**,兩個檢查同時不成立才看得出差別。
  - 補:t_arch_template_stack_scope_mismatch 加一例,csharp 只給一個範圍,底下只有 .kt 檔,不帶四個層專案檔。
  - 預期訊息以「這些 --scope 底下有別的棧的原始碼檔」開頭,不是「四層」那句。
  - 或直接呼叫 `m._arch_tpl_scope_fit("csharp", "Shop", {"src/Shop.Domain": ["src/Shop.Domain/A.kt"]})`,斷言含「看起來是 android」。
- 12 `names` 的去重集合改清單:**測試缺口**,真的有行為差異。
  - 補:t_arch_template_csharp_scope_layers 加一例,兩個重疊的範圍(例如 `src/app` 與 `src/app/Shop.Api`),四個層專案檔各只被 git 追蹤一支,Api 那支同時落在兩個範圍底下。
  - 預期放行(rc 0)。改壞版本會誤報「Shop.Api.csproj(2 支)不只一支」。
- 15 `fit` 的 `any` 改 `all`:**測試缺口**,而且是硬套防呆的真退化。
  - 補:t_arch_template_stack_scope_mismatch 加一例,csharp 的範圍底下是 `A.kt` 加 `README.md`(或 .xml)。
  - 預期擋下並建議 `lumos arch-template android`。改壞版本 fit 變空,整段不報,靜默放行。
  - 現有例子的範圍裡都只有同一棧的檔。
- 26 去掉 `_config_glob_error`:**近等價、只差訊息**。後面的段檢查與 git ls-files 照樣擋下(rc 2,「沒有任何 git 已追蹤的檔」)。
  - 補:t_arch_template_android_scope_and_print 或 csharp 版加斷言:scope `src\Shop.Domain/x`、`" src/x"`、`/abs/x` 各自的 stderr 含「反斜線」或「以 ./ 或 / 開頭」。
- 27 `*?[` 去掉 `[`:**近等價、只差訊息**。`src/[ab]` 沒有對應的已追蹤檔,仍被擋。
  - 補:scope `src/[ab]` 預期 stderr 含「有萬用字元」。
- 28 `..` 段去掉:**近等價、只差訊息**。`src/../x` 沒有已追蹤檔,仍被擋。
  - 補:scope `src/../Shop.Domain` 預期 stderr 含「有空段、. 段或 .. 段」。

## 觀察
- 26、27、28 有一個共同結構:最終的「底下沒有已追蹤檔」會兜底,所以這幾道前置檢查的每一道單獨拿掉都不會讓壞輸入通過,只會讓訊息變。要殺它們必須斷言訊息文字。
- 這 24 處第二批的結果,只是各跑一次 `arch_template_c`(csharp 加 cli 兩組)。沒有用整組 `arch_template` 與 `arch_target` 複核;存活的 8 處裡,只有編號 2、6 做過複核。
- 這批以外沒變異:`_arch_tpl_compose`、`_arch_tpl_scopes`、`_arch_tpl_legacy`、`_arch_tpl_switch_flags`、`_arch_tpl_render`、`_arch_tpl_test_where_csharp` 與 STACKS 的其他列(保留字集合、正規式、exts、modules/events、scope_check、legacy_file)。這些我在 muts.py 擬了變異但被縮減範圍後沒跑。
