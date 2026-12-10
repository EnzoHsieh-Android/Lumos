severity: major

(整份我只走了新改的段落、範圍 1 到 3 與 8 到 9、驗收條款、預期值表和回退。範圍 4 到 6 的逐條判法、〈依據來源〉、〈用詞與出處〉、原計劃條款對照和審計修正紀錄,我沒有逐字讀完。)

邊界實驗都用 ast-grep 0.51.2、git 2.39.2 和複製出來的 `_cs_strip_spans`、`_notelines_parse_hunks` 在臨時目錄跑過,臨時目錄已刪。

1. 範圍 8 的「改到」要的增刪行 diff 沒釘定呼叫方式,非 ASCII 或特殊檔名會讓 (a)(b) 靜默失效
severity: major
blocking: 是 — 不改,實作者照字面寫成裸 `git diff -U0`,中文檔名的剖不出測試檔被改了也判成「沒改到」,只報不擋。
引句:「增刪行一律用 `_notelines_parse_hunks`(它帶舊版行號,範圍 8 的 (a)(b) 要用)解析」
- 規格只說「`git diff -U0 <起>..<訖> -- ':(icase)*.cs'`」,沒指定用 `_ns_diff`。
- 我在臨時 repo 重現:預設 `core.quotepath` 下,`測試/c.cs` 的檔頭被 git 加引號,`_notelines_parse_hunks` 回 `(None, None)`,增刪行對不到任何檔。
- 加 `-c core.quotepath=false` 後中文名才正常,但檔名含 `"` 的 `we"ird.cs` 仍回 `None`。
- 結果是兩個漏洞:
  - 這類檔的 (a) 與 (b) 都不會成立。
  - `diff.noprefix` 等本機設定也會讓路徑變 `None`。
- 主線早有現成作法。`_ns_diff` 釘了 `-M`、`--no-ext-diff`、`--no-textconv`、`a/` `b/` 前綴、hunk 切法和 quotepath。`_kt_sit_hunks` 遇到「有增行卻沒路徑」會 raise `_KtSitUnverifiable`。C# 這份兩樣都沒寫。
- S45 只驗中文檔名通過預篩,沒驗中文檔名加剖不出加改到。
- file: `scripts/lumos:54256`(`_ns_diff`)、`scripts/lumos:54175`(`_notelines_parse_hunks` 說明「被 git 加引號的路徑…給 None」)、`scripts/lumos:43945`(`_kt_sit_hunks` 的 raise)。

2. 超長行「抹掉再比」可能讓原本剖得出的檔變成剖不出,跟 S47 的「只報不擋」衝突
severity: minor
blocking: 否 — 誤擋可 `lumos lint-waive` 放行,但條款宣稱的行為跟實際走法對不上。
引句:「單行超過 `_TG_MAX_LINE_CHARS` 照 Kotlin 抹掉再比,但那支檔另列 `unseen` 帶 `cs-too-large`(子類 `line`),只報不擋」
- 輸入:測試方法裡有個跨行逐字字串,字串收尾那一行(含 `";`)超過 2 萬字。
- 原檔:ast-grep 沒有 `syntax-error`。
- 抹成空行後:`@"` 一直吃到下一個 `"`,出現 `syntax-error`,於是 `cs-parse-error`。
- 再加上範圍 8 的 (a),抹掉的版本上有增刪行,就會產生 `tq/unparsable` 候選並擋。
- 規格沒說抹掉後的剖不出要不要豁免。S47 的樣本若剛好是這種字串就會紅。

3. 判有無測試屬性的 Python 正則只定義了「屬性名那一段」,外面的括號與逗號清單怎麼接沒寫
severity: minor
blocking: 否 — 實作者可能寫成只認 `[` 後緊接名字,這種檔會靜默掉出比對;沒有條款抓得到。
引句:「再以 Python 正則判有無測試屬性:呼叫 `_cs_test_attr_pattern()`,用它的選填參數帶入第 1 步找到的」
- 範圍 1 第 3 步的分類只回答「有沒有測試屬性」。判成沒有的 `.cs` 不進 `unseen`,只剩 `_TG_LIMITS` 一句「.cs 正式碼不比」。
- 共用清單那份的 `TEST_METHOD_RE` 有處理逗號合併鏈,這份的外層寫法沒有。
- 失敗輸入:`[Trait("Category","Unit"), Fact]`、`[Category("slow"), Test]`,測試屬性不在清單第一位。
- S41 沒有這種樣本,只有「只掛自訂屬性」和「註解掉的」。

4. 自訂屬性「類別名必須以 `Attribute` 結尾」是多餘的限制,會漏掉合法宣告
severity: minor
blocking: 否 — 這是少見的合法寫法,被漏掉的檔會被判成非測試檔、靜默不比。
引句:「宣告的類別名以 `Attribute` 結尾、而且第一個基底型別過名字化簡函式後是已知測試屬性名」
- C# 的屬性類別名稱字尾只是慣例。`public sealed class SlowTest : TestAttribute {}` 搭配 `[SlowTest]` 是合法的。
- 規格自己說繼承時基底型別一定寫全名帶 `Attribute`,所以「第一個基底型別化簡後是已知名」本身就足以排除 `CoreTest<X>`,類別名限制是多加的。
- 六個語料倉庫裡沒有這種寫法(我只 grep 了 `: …Attribute` 形的宣告)。

5. 「起點是空樹就整段跳過 C#」沒有承載的欄位、原因代碼或條款,誠實層還會把 `.cs` 當成已比過
severity: minor
blocking: 否 — 只影響第一次推送且找不到主線的情境,但結果是 `.cs` 沒比、機器可讀的輸出裡也沒有任何痕跡。
引句:「起點是空樹(`_tg_start` 回 `_EMPTY_TREE_SHA`、找不到主線)時 C# 比對整段跳過、不讀整個 repo」
- 跳過只印一句自由文字,不在 `unseen`,五個原因代碼裡也沒有一個對得上。
- 彙總事件的條件是「有 C# 候選、提醒或 `unseen` 任一筆」,跳過時三樣都空,所以不記事件。
- 範圍 9 說「有 C# 比對結果時」傳聯集給 `_unseen_files`。閘有回結果(`no_baseline` 為真),`.cs` 就被視為已認得,誠實層不唸「沒比過」。
- 驗收條款 S1 到 S49 與預期值表都沒有這個情境。

6. 範圍 1 提到「`_tg_kind` 對 `.cs` 提前分流這一步照留」,但主線沒有這一步;S37 的理由也過時
severity: minor
blocking: 否 — 屬壞引用與理由過時,不影響實作做對,但會讓實作者去找不存在的程式。
引句:「`_tg_kind` 對 `.cs` 提前分流這一步照留」
- 主線 `_tg_kind` 對 `.cs` 沒有任何分支,只有規則包樣本那一個提前回 `None`。
- `.cs` 不在 `_TG_SRC_EXTS` 之後,`_tg_kinds` 對它回 `None`,`_tg_sort_changes` 直接略過,`.cs` 根本到不了 `_tg_read`。
- 所以範圍 8 那句理由也不成立:
引句:「不讓整批讀檔失敗拖垮 Kotlin、Java 那邊(S37)」
- S37 的結論(檔名不合用的 `.cs` 列 `unseen`、Kotlin 與 Java 照比)不受影響,只是原因要改寫。
- file: `scripts/lumos:57597`(`_tg_kind`)、`scripts/lumos:58339` 之後的 `_tg_sort_changes`。

7. 摘要與範圍 1 說 `.cs`「不經 `_unseen_files`」,範圍 9 卻要傳聯集給 `_unseen_files`
severity: minor
blocking: 否 — 兩種讀法最後效果相同,但實作者可能因此刪掉對 `_unseen_files` 的呼叫,改動比必要的大。
引句:「誠實層作弊比對那格的 `.cs` 完全由 C# 比對回報的 `unseen` 提供(範圍 9),不經 `_unseen_files`」
- 範圍 9 的實際做法是:`_unseen_files` 照跑,傳入 `_TG_SRC_EXTS` 加 C# 副檔名常數的聯集,讓 `.cs` 被扣掉。
- 兩處說法要統一,摘要與範圍 1 那兩句應改成「`.cs` 被聯集扣掉」。

8. 識別名沒處理方法層級的泛型參數個數,同名同參數的兩個多載會相撞
severity: minor
blocking: 否 — 場景少見,但相撞會讓其中一支靜默從比對掉出。
引句:「多載各自一個識別名;同一支檔在 `#if`/`#else` 兩邊各有一份同名同參數的,加第幾份的序號」
- 類別有加型別參數個數(`` Outer`1 ``),方法沒有。
- C# 允許 `void M(int x)` 與 `void M<T>(int x)` 同類別並存,兩者識別名都是 `C.M(int)`,序號機制只處理 `#if`/`#else`,不處理這種情形。

9. UTF-32 LE 的 BOM 以 UTF-16 LE 的 BOM 開頭,規格沒定檢查順序
severity: minor
blocking: 否 — 場景極少見,但判錯時檔會被靜默丟掉,不進 `unseen`。
引句:「開頭有 UTF-16/32 的 BOM 就照那個編碼解(解不開的換成替代字元)」
- `FF FE 00 00` 是 UTF-32 LE,前兩個位元組同時是 UTF-16 LE 的 BOM。
- 若先照 UTF-16 判,UTF-32 檔會解成字元間夾空字元,判不到測試屬性,於是整支靜默不比。
- 要明寫 UTF-32 先判。S45 只有 UTF-16 的樣本。

10. 範圍 1 新增的兩個反向與邊角規則沒有條款也沒有預期值列
severity: minor
blocking: 否 — 沒有條款綁測試,實作做歪了不會紅。
引句:「照讀舊版位元組、兩版照比(不把整支當新增」
引句:「兩邊都在樣本夾才不比,一邊在就照比」
- 這兩條的範圍 1 文字說是為了避免「新測試一出生就無條件跳過」的誤擋,以及測試檔進出樣本夾時整支消失。
- S43 只涵蓋 `.cs` 改成 `.cs.disabled` 的正向,沒有反方向。
- S1 只涵蓋樣本夾底下的檔不進任何清單,沒涵蓋一邊在、一邊不在。

已讀,無 finding 的部分:
- `git grep` 預篩樣式:POSIX 字元類在 macOS git 2.39.2 上實跑,`-z` 的 `版本:路徑` 前綴、`:(icase)*.cs` 都如規格所述。冒號在行尾、行首、夾註解的宣告都比得中。
- 回傳碼 ≥2 的歸屬、`kind: ERROR` 當唯一剖不出訊號:
  - 實測語法錯誤檔回 0。
  - 含 NUL 的檔會產生 ERROR。
  - 有些語法壞檔只產生 MISSING 節點,不會命中 `kind: ERROR`(例 `x = ;`、`Foo(;`)。規格已明寫「只由 ERROR 節點判」,後果輕,所以不算 finding。
- 語法樹結構:
  - `#elif` 巢在 `#if` 內、`#else` 巢在 `#elif` 內,如規格所述。
  - 方法被 `#if` 切開屬性清單時,方法範圍包含指令行。
  - 不同版本、BOM 和 CRLF 的行號與 git 一致。
- `_cs_strip_spans` 的效能:5MB 的最壞輸入約 2 秒,線性,無事故。
- 規格引用的函式與常數我都開檔驗證過存在,分類如下:
  - 主線已有:`_nodehome_cat_blobs_capped`(有 `sizes` 與 `max_total_bytes` 參數)、`_nodehome_cat_sizes`、`nfc`、`_testmap_ext`、`_tg_start`、`_EMPTY_TREE_SHA`、`_TG_MAX_*`、`_notelines_parse_hunks`、`_lint_new_clean_stale`。
  - 只在選擇點那批:`_cs_strip_spans`、`_choice_decode`、`_choice_binary_changed`、`_choice_scan_one`、多語言的 `_RULEPACK_SAMPLE_RE`。
  - 計劃要新增:`_TG_CS_*` 一族、`_tg_analyze_full`、`_TG_CS_RULE_LEVELS`。

風險類:
- 金流、對外送出、不可逆三類:排除理由成立。比對只讀 git 物件、寫自己的暫存夾。唯一的永久寫入是版控治理帳的彙總事件,只增不刪、有上限。
- 守衛面:這份就是推送前的閘。我找到的是上面的 finding 1(漏擋)與 finding 2(誤擋)。
- 其他已知範圍內的風險我沒有重報,例如舊編碼(Big5)的測試檔會落到 `cs-unreadable` 只報不擋。這是〈要人裁〉第四之二項已裁的取捨。
- 圖譜鏡頭:附上的固定席只有節點清單,沒附節點內容。我只看計劃自己的處理,沒發現計劃改了 `Systems/test-guard` 等節點宣稱的合約,「比對出錯不放行」的偏離計劃本身已列在〈舊否決比對〉。

子一範圍:共用清單已定案的 `TEST_METHOD_RE` 效能形狀,我沒發現新問題。

最嚴重 major,blocking 共 1 條(第 1 條);其餘 9 條 minor、非 blocking。
