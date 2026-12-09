severity: minor

作者的三項宣稱都對得上。這筆修補沒有改變實際送給 git 的參數集合,也沒有發現會做出錯行為的問題。我只找到三條舊有的缺口,以及一條新增旗標沒有守衛。

### F1 批次那一處 `diff-tree` 的 `--no-ext-diff` 拿掉後,守衛與測試都照綠
severity: minor
blocking: 否
引句:「out = _ns_git(repo_root, "diff-tree", "--stdin", "-r", "--no-ext-diff", *args,」
file: `scripts/test_lumos.py:84743`(守衛只認字串 `"diff"`,不認 `"diff-tree"`)
改壞驗證:在複本把 `diff-tree` 那處的旗標拿掉。守衛 `t_lumos_content_diffs_all_disable_external_drivers` 87 條全過,`t_notelines_range_batches_git_calls` 22 條全過。
實測:`diff-tree -p` 與 `diff-tree --stdin -r -p` 在預設下不跑外部差異驅動器。不論是設定檔的 `diff.external`,還是 `.gitattributes` 掛的驅動器,都沒有執行。所以作者說「只是保險」成立,拿掉也不會出錯行為。
風險:筆記把它寫成必要行為,卻沒有任何機械守衛。

### F2 舊有缺口:`git diff` 帶 `--no-ext-diff` 但沒帶 `--no-textconv`,會執行攻擊者設的文字轉換指令
severity: minor
blocking: 否
引句:「_NS_DIFF_ARGS = ("-U0", "-M", "--no-color", "--no-textconv",」
file: `scripts/lumos:58724`(`_lens_git(root, "diff", "-M", "-U0", "--no-color", "--no-ext-diff", start, tip, ...)` 取補丁內容,沒帶 `--no-textconv`)
實測:`git diff --no-ext-diff A B` 在 `.gitattributes` 指到自訂驅動器、並設了 `textconv` 時,標記檔 `MARK_TXT` 被建立,代表轉換指令真的跑了。
這不是這筆修補造成的,守衛也只查 `--no-ext-diff`。以守衛自己的威脅模型(未追蹤的屬性檔指到攻擊者命名的驅動器),這是同一類洞。我判成 minor 的理由是單人自用的威脅模型。

### F3 舊有缺口:`log -S` 與 `log -G` 也會跑 textconv
severity: minor
blocking: 否
引句:「raw = _nodehome_git(repo_root, "log", "--reverse", "--format=%H", f"-S{mark or _NODEHOME_GOLIVE_MARK}",」
file: `scripts/lumos:54807`(`log -S`,路徑限定是 hook 檔)、`scripts/lumos:27397`(`log -G "^status: pass"`)
實測:`git log -S b` 與 `git log -G b` 都讓 `MARK_TXT` 出現,textconv 有跑。兩處都沒有 `--no-textconv`,也不在守衛範圍內。與這筆修補無關。

### F4 舊有缺口:`scripts/hooks/pre-commit` 的 `git diff --cached` 完全沒帶 `--no-ext-diff`
severity: minor
blocking: 否
引句:「polluted="$(git -c core.quotePath=off diff --cached -- "$GRAPH_ROOT" \」
file: `scripts/hooks/pre-commit:178`
實測:一般 `git diff` 會跑外部差異驅動器(`ext=1`)。這支守衛只讀 `scripts/lumos`,不讀 hooks。`scripts/hooks/pre-push` 的 `git diff --quiet` 是安靜模式,我沒實測它會不會跑,但不輸出補丁。

## 1. 全檔掃描(`scripts/lumos`,git 差異與內容呼叫)

我先用實驗 repo 確認各子指令的預設行為,再逐處比對。

| 子指令 | 預設跑外部差異程式? | 預設跑 textconv? |
|---|---|---|
| `diff`(補丁輸出) | 是 | 是 |
| `diff-tree -p`、`diff-index -p`、`format-patch` | 否 | 否(要 `--textconv` 才跑) |
| `show`(補丁輸出)、`log -p` | 否 | 是 |
| `log -S`、`log -G` | 否 | 是 |
| `--name-only`、`--name-status`、`--raw`、`--numstat`、`--quiet` | 否 | 否 |
| `show 版本:路徑`(單一檔案) | 否 | 否 |
| `--ext-diff` 排在 `--no-ext-diff` 之後 | 會跑(後者被蓋掉) | |
| `--no-ext-diff` 排在 `--ext-diff` 之後 | 不跑 | |

這個 `--ext-diff` 排序只影響呼叫者額外帶 `--ext-diff` 的情況。`_ns_diff` 的 6 個呼叫端都沒有帶。

逐處判定,分組如下:

| 行號 | 呼叫 | 帶旗標? | 判定 |
|---|---|---|---|
| 6904、6905、16979、17461、18340、22928、24932、25048、28956 | `diff`(補丁或檔名) | 帶 `--no-ext-diff`,有補丁的另帶 `--no-textconv` | 合格 |
| 44448、44818、44830(經 `_ns_diff`)、48183、52100、52103、52720 | `diff` | 帶 | 合格 |
| 54141、54143、54418、54422、55237、55609、55735、55765、55791 | `diff` | 帶(55609、55735 是這次寫回的) | 合格 |
| 57334、58024、58029、58844、58861、59747、60852、61291 | `diff` | 帶 | 合格 |
| 62179、62267、62394、62573、62972、64652、65556、67057 | `diff` | 帶 | 合格 |
| 68462、69488、69926、69929、70223、70780、71820、71968 | `diff` | 帶 | 合格 |
| 72022、72051、72977、73331、73395 | `diff` | 帶 | 合格 |
| 75380、75663、75698、76702、76917、76957、77072 | `diff` | 帶 | 合格 |
| 81908、82201 | `diff` | 帶 | 合格 |
| 58724 | `diff -M -U0` 取補丁 | 有 `--no-ext-diff`,缺 `--no-textconv` | 見 F2 |
| 54484 | `show --remerge-diff` | 兩個旗標都帶 | 合格 |
| 55626 | `diff-tree --stdin -r` 取補丁 | 這次新加 `--no-ext-diff` | 合格(保險,見 F1) |
| 54494、54654、54669 | `diff-tree --name-status` | 沒帶,沒必要 | 合格 |
| 55231、61161、61225、67293、69687、69817、74250 | `log` 或 `show` 搭 `--name-only` 或 `--name-status` | 沒帶,沒有補丁輸出 | 合格 |
| 27397、54807 | `log -G`、`log -S` | 沒帶 | 見 F3 |
| 2716、14857、14941、92787、66229、79397 | `log --diff-filter` 或 `show -s`,不輸出補丁 | 沒帶 | 合格 |
| 12735、17446、17537、27404、35286、36001、38688、48077、48252、48298、54175、76784、76836、77043、77117、77178、77197、77228、78307、81794、82026 | `show 版本:路徑` 與 `cat-file`,只讀單一檔案內容 | 沒帶 | 合格,實測不跑 textconv(76836 與 71570 另帶 `--no-textconv`) |
| 11569、11987、15959、58405、61773、70078、82093、86340 | `grep` | 沒帶 | 不經差異,不適用 |

`scripts/hooks/pre-commit:178` 見 F4。`scripts/hooks/pre-push:437` 是 `git diff --quiet`,無補丁輸出。

## 2. 其他讀原文的守衛

我挑出讀 `scripts/lumos` 或 `scripts/hooks` 原文、而且比對 git 旗標、呼叫形狀或這條分支動到的函式名的測試,共 38 支。其中 4 支是我另外挑的:`t_clause_bindings_states`、`t_bound_tests_gate`、`t_doctor_lists_stale_rules`、`t_lumos_no_zip_strict_for_py39`。每支都單獨用 `-k` 跑過,通過條數如下。

- 87 條:`t_lumos_content_diffs_all_disable_external_drivers`
- 49 條:`t_clause_bindings_states`
- 40 條:`t_git_path_strip_guard_cases`
- 25 條:`t_ledger_rules_match_reader`
- 22 條:`t_notelines_range_batches_git_calls`
- 21 條:`t_doctor_scans_do_not_grow_with_note_count`
- 20 條:`t_spec_trace_scope_column`
- 16 條:`t_bound_tests_gate`
- 14 條:`t_drift_code_review_r3_regressions`
- 13 條:`t_slots_push_old_lines`
- 12 條:`t_drift_code_review_r2_regressions`
- 11 條:`t_nodehome_diff_route_counts_content_per_commit`
- 10 條:`t_diff_readers_survive_non_utf8_content`
- 9 條:`t_note_versions_stop_at_copy`
- 8 條:`t_doctor_lists_stale_rules`
- 7 條:`t_notes_touched_in_range_shared`、`t_lwt_r3_nofilter_verbatim`、`t_pitfalls_ignores_git_external_diff_env`
- 6 條:`t_ns_append_base_read`
- 5 條:`t_note_lines_scope_rename_and_non_utf8`、`t_note_audit_reread_prepare_prompt_verbatim`
- 4 條:`t_notelines_parse_git_config`
- 3 條:`t_platform_index_consumers_drift_guard`、`t_pitfalls_residual_ask_rows_counted`、`t_reread_fp_ignores_external_diff`、`t_reread_prepare_material_matches_fp`、`t_dispatch_lens_ignores_git_diff_opts`、`t_dispatch_lens_ignores_git_external_diff`、`t_lumos_entry_git_diff_opts_ignored`、`t_lumos_entry_git_external_diff_ignored`、`t_note_shape_test_refs_git_fail_and_guard`、`t_doctor_check_t_cs_dotted_binding`
- 2 條:`t_ns_deleted_lines_diff_flags`、`t_choice_plan_view_body_drops_clause_lines`、`t_choice_layer_side_content`、`t_reread_fp_entry_hides_external_diff_from_children`
- 1 條:`t_lens_warmer_cleanup_runs_once`、`t_lumos_no_zip_strict_for_py39`

38 支全部 0 條失敗,沒有紅的。

## 3. 修補本身

我把修補前後的 `scripts/lumos` 載入成模組,攔截送給 git 的參數。

- `_ns_diff` 逐個問:參數集合相同,順序不同。`--no-ext-diff` 由中間移到緊接 `diff` 之後。
- 批次補丁的 `diff-tree`:參數集合相同,順序不同。`--no-ext-diff` 由中間移到 `-r` 之後。
- 批次改名清單的 `diff-tree`:參數與順序完全相同。
- `_notelines_range_added` 裡的改名呼叫:修補前後的 `diff --no-ext-diff --name-status -z -M a b -- 路徑`,參數與順序完全相同。這一處我只做了文字比對,沒有攔截執行。

順序對行為的影響:`--no-ext-diff` 只跟 `--ext-diff` 的先後有關,`_ns_diff` 的 6 個呼叫端都沒有傳 `--ext-diff`。在 `--` 之前這一點也沒變。
批次與逐個問的輸出是否仍逐位元組相同:`t_notelines_range_batches_git_calls` 22 條全過。

## 4. 改壞驗證

- 拿掉 `_ns_diff` 呼叫的旗標:守衛變紅,列出「沒帶旗標的:55609」,86 通過 1 失敗。
- 拿掉 `_notelines_range_added` 裡改名呼叫的旗標:守衛變紅,列出「沒帶旗標的:55735」,86 通過 1 失敗。
- 拿掉 `diff-tree` 的旗標:守衛不變紅(F1)。

測試紅時留下的暫存現場,我沒有刪:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-edem3hzm`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-_oq5c67y`

## 已驗與未驗

已驗:
- 子指令預設行為,在自建的小 repo 實測。
- 修補前後實際參數集合。
- 38 支測試。
- 兩處改壞後守衛會紅,`diff-tree` 一處則不會。
- 臨時目錄已用 `lsof` 確認無程序後刪除。

未驗:
- 我沒有跑全套測試。
- 我沒有重現線上環境。
- F2、F3、F4 是舊有缺口,我沒有逐一在真實呼叫路徑上重現,只用等價的參數在小 repo 實測。
- 守衛遇到 `_ns_diff` 之外、呼叫端自己傳 `--ext-diff` 的情況,我只做了靜態查看,6 個呼叫端都沒有傳。

共 4 條、最高等級 minor。
