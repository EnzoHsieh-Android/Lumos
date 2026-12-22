severity: major

## F1 取 git 共用資料夾路徑時沒走 `_git_line`,改用 `.strip()`,既有守衛測試因此翻紅
severity: major
blocking: 是
引句:「return ("dir", str((Path(root) / r.stdout.strip()).resolve()))」
依據: file: `scripts/lumos:43272`

**跟既有哪裡不一樣:**
- `_git_line` 的說明寫明,`scripts/lumos` 取 git 路徑一律過這支,只去 git 自己加的那一個換行,不准用 `strip()`。
- 既有同類呼叫都照做,例如 `scripts/lumos:43675`、`scripts/lumos:48510` 取 `--git-common-dir`。
- 新的 `_fr_project_id` 對 `--git-common-dir` 的輸出直接 `.strip()`,等於引入第二種取路徑的寫法。

**實測:** 我在暫存目錄 clone 出 HEAD `969ab2a55`,跑 `python3.14 scripts/test_lumos.py -k t_git_toplevel_keeps_dir_name`,結果 11 過 1 紅。紅的那條斷言點名 `lumos:55870` 與 `lumos:55871` 的 `r.stdout.strip()`。這支守衛過不了,推送前的閘或 CI 會擋。

**建議:** 改成 `_git_line(r.stdout)`;判空也用它的結果。

## F2 另寫了一支「專案身分」函式,檔案裡已有 `_secev_project_id`
severity: major
blocking: 是
引句:「"""專案身分:所有根提交的集合(同一個 repo 的工作樹與各份 clone 都相同)」
依據: file: `scripts/lumos:11460`

**跟既有哪裡不一樣:**
- `_secev_project_id(repo_root, tip)` 已經用根提交當專案識別:跑 `rev-list --max-parents=0`,以 `_LENS_SHA_RE` 過濾,取排序後第一個根。
- 新的 `_fr_project_id` 跑同一道指令,但身分改成「全部根的集合」,另加淺層 clone 與 git 共用資料夾兩層退路。
- 同一個檔案裡「兩個 repo 是不是同一個專案」就有兩套定義,接手的人得猜用哪一套。

**建議:** 抽一支共用的「取根提交清單」,兩邊都用它。淺層 clone 的退路留在 `_fr` 這層包裝。如果「全部根」與「第一個根」的差別是刻意的,在說明裡指向 `_secev_project_id` 並寫明為什麼不沿用。

## F3 帳列時間另寫一支解析,沒用既有的 `_loop_ts_key`
severity: minor
blocking: 否
引句:「"""帳列時間(跨帳排序用);看不懂的排最前面。"""」
依據: file: `scripts/lumos:27141`

**跟既有哪裡不一樣:**
- `_loop_ts_key` 已經是「ISO 時間字串轉可比較秒數」的共用函式,處理 `Z` 結尾,沒帶時區的回 None、不猜。
- 新的 `_fr_row_time` 沒帶時區時照本機時區猜,處理方式相反。
- 檔案裡直接呼叫 `fromisoformat` 的地方本來就多,鄰居不算一致,所以列 minor。

**建議:** 寫成 `_loop_ts_key(str(r.get("ts") or "")) or 0.0`。

## F4 同一本決策帳有兩支讀取函式
severity: minor
blocking: 否
引句:「"""決策帳原樣讀:回 (解析得出來的物件列, 幾行讀不懂)。沒有帳回 ([], 0)。"""」
依據: file: `scripts/lumos:55470`

**跟既有哪裡不一樣:**
- 原有的 `_fr_decisions` 自己判斷檔案在不在、呼叫 `_canary_ledger_rows`、接 `OSError`。
- 新的 `_fr_log_rows` 把同一段再寫一次,只多了壞行計數。
- `cmd_finding_rules_stats` 因此把同一本帳讀兩次,讀檔失敗時兩邊的回報也不同:一邊算 1 行讀不懂,一邊當空帳。

**建議:** 讓 `_fr_decisions` 改吃 `_fr_log_rows` 回的列,讀法只留一處。

## 三問

**1. 分層與依賴方向:大致對齊。**
- 新碼都在 `_fr_*` 與 `cmd_finding_rules_*` 這一層。
- 讀帳走 `_canary_ledger_rows`,寫帳沿用原本的 `_escape_log_guard` 加 `_jsonl_append_verified`(`scripts/lumos:24644`、`scripts/lumos:26436`),抽成 `_fr_log_append`。
- `cmd_code_loop` 通過後呼叫 `_fr_pass_hint`,位置與做法跟鄰居 `_codeloop_print_dirty_bookkeeping`(`scripts/lumos:96840`)一樣。
- git 呼叫走 `_lens_git`,沒有另開子程序。
- 唯一的例外是 F1:繞過了取路徑的共用函式。

**2. 命名與錯誤處理:對齊。**
- `_fr_` 與 `cmd_finding_rules_*` 前綴一致。
- 擋下時用 `_fr_err` 寫 stderr、回 2,跟原本的 `decide` 相同。
- 文字輸出走 `_fr_out` 消毒,JSON 走 `_json_text_escaped`。
- 帳列沿用 `ts`、`token="FR-…"`、`tax_version`。
- 子指令說明靠 `HELP_WHEN`;新的兩支另外寫了 `description=`,`_fill_help_when` 本來就會自動補,但鄰居兩種寫法都有,不算發現。

**3. 第二種做法:不對齊,見 F1 到 F4。**
- 有沿用既有函式的:類別近似名用 `_el_near_name`,讀報告用 `normalize_report_text` 與 `_report_severity_lines`,逐條來源型別用 `_finding_sources_typed`,shell 引號用 `_sh_quote`。
- `_fr_ref_state` 用字串比對 `路徑#序號`,跟 `_mr_refs`(`scripts/lumos:47471`)的拆解寫法不同。合法序號不收前導 0,兩者結果相同,不算發現。
- ⚠ 交編排者:`_FR_LV_*`、`_fr_split_heading_level` 是第二組「標題裡嵌等級」的辨識式,既有的是 `_SEV_HEADING_DECL_RE`(`scripts/lumos:24295`)。新的多認括號與行尾寫法,而且只在記憶體轉舊報告,用途跟給人改格式的 `normalize_report_text` 不同。要不要併成一處,判不準,不列發現。

不對齊共 4 條,其中 major 2 條
===報告結束===

暫存目錄 `/tmp/lumos-seat-work/code-檢查規則收錄條件與通道/架構對齊-sonnet` 已用字面路徑刪掉,上層與別席的資料夾沒動。派工詞提到的鏡頭暖機鎖檔我也沒動。
