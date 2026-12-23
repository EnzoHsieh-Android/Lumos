severity: minor
claude-sonnet-5-6

**三問**

1. **分層與依賴方向:一致。**
   - `check.py` 的 `skill` 參數收窄成只收清單。命令列端本來就把可重複參數收成清單(`configs/ast-grep/kotlin-android/check.py:2668-2671`、`2714-2716`),沒有新增層次或反向依賴。
   - `scripts/lumos` 只改了訊息與註解裡指向技能檔的文字。
   - `_tq_cli_half` 仍是主測試檔開子程序跑別的測試檔,跟鄰居相同(`scripts/test_lumos.py:122537-122547`、`122549-122559`)。

2. **命名與錯誤處理:一致,只有 F1 一處例外。**
   - `_tq_cli_half` 核對 `Ran {len(half)} tests`,做法同 `scripts/test_lumos.py:122556-122559`。
   - `_csskill_args` 回傳 `--skill` 成對清單,命名合於同段的 `_cspack_*` 與 `_cspack_argv`。
   - 三篇筆記新增的 `WHY:` 帶了 `[出處:]` `[因:]`,符合 CLAUDE.md 前綴表。
   - 耗時表新增 `t_test_quality_cli_b` 一列是手填的估值。上次拆測試的提交 `14d6e9004` 也是直接改表,所以不列。

3. **第二種做法或自創工具:沒有達到要列 major 的。**
   - `_skill_doc_text` 是把原函式擴成查 `_SKILL_PARTS` 名單,原本的 `_csskill_text` 已刪,讀「入口頁加附檔」收成一支。
   - 子程序的案例名單改用正則從原檔抽出再分單雙數,鄰居是明寫名單(`scripts/test_lumos.py:122552-122555`)。這是為了讓新案例自動納入,我判不算另一套工具。
   - 整行釘硬規則的比法跟既有做法有落差,見 F1。

### F1 入口頁硬規則的釘法沒有照鄰居綁節標題
severity: minor
blocking: 否
檔案與函式:`scripts/test_lumos.py` 的 `_CSSKILL_ENTRY_RULES`、`t_skill_entry_keeps_hard_rules`
對照:`scripts/test_lumos.py:162829-162833`、`162904-162906`。既有的 `_CSSECDOC_HARD_RULES` 是「(節標題, 整行)」成對,先用 `_csperf_skill_section(h, body)` 取出那一節,再比整行。
說明:新清單只有整行,在整份入口頁上數 `cs.count(line) == 1`。註解寫「做法同」,實際少了節的範圍。某句規則整行搬到入口頁的另一節(例如效能那句搬到不相干的節底下),既有做法會紅,新做法照綠。讀檔也是直接 `read_text`,鄰居讀同一支檔用的是 `_csperf_skill_text()`(`scripts/test_lumos.py:161766-161771`)。
建議:清單改成(節標題, 整行),用 `_csperf_skill_section` 取節後再比。如果本來就只要求「留在入口頁、哪一節不拘」,把註解的「做法同」改成講明差別。
引句:「# 拆檔後刻意留在 C# 入口頁的規則:整行釘死(做法同 _CSSECDOC_HARD_RULES),少一句、改一字都紅;要改規則就連這裡一起改。」
依據: file: `scripts/test_lumos.py:162904`

我沒有跑任何測試,只讀了修補差異(兩份帳本 `.jsonl` 的增行沒細看)和對照的程式。也沒有建立暫存目錄,所以沒有要刪的東西。

不對齊共 1 條,其中 major 0 條
