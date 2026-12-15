severity: minor

整體來看,結構大致跟著既有做法走。我沒有找到 major,下面三問之後列 4 條 minor。

## 問 1 分層與依賴方向:對齊
- 推送前判定這一帶對得上。`_e2e_gate_changed` 把原本內嵌在 `_e2e_gate_need` 的 `git diff --name-only -z` 搬出來。`_e2e_gate_modules` 由 `_e2e_gate_fps` 呼叫,排在「主線設定不同」那一擋之後。擋下一律走 `_e2e_gate_block`,沒有繞過去直接印字。對照 file: `scripts/lumos:55124`(`_e2e_gate_block`)、file: `scripts/lumos:55110`(`_e2e_gate_out`)。
- 顯示層沒有跨層。`_cl_say_e2e_block`、`_cl_say_e2e_next`、`_cl_say_lint_report_only_note` 只讀 `rep` 或 `lv` 的欄位,不跑 git。git 都在判定層做,即 `_gradle_build_dirs_at` 與 `_lint_new_report_only_modules`。對照 file: `scripts/lumos:98700` 一帶的 `_cl_say_e2e_*`、file: `scripts/lumos:47033`(`_lint_show`)。
- 讀提交樹走既有的 `_ls_tree_items`(file: `scripts/lumos:54095`),沒有另寫 `git ls-tree` 解析。
- 範本腳本的 `gradle_modules()` 讀 settings 檔,這次刪掉了。這是把「第二種認模組的做法」收掉,方向正確。
- 說明落點合理。新的 `Systems/gradle模組認法` 管 `_gradle_*` 三支。實機驗收的擋寫在 `Systems/android-e2e-acceptance`。新增告警閘的兩個結果欄寫在 `Systems/pitfalls-code-loop`,就在既有 `uncovered`、`suppressed_new` 那條 WHY 的旁邊。各篇只用反引號寫自己家的檔,三篇的 about_code 都是 `scripts/lumos`,跟鄰居一樣。

## 問 2 命名與錯誤處理:大致對齊
- 命名沿用 `_e2e_*`、`_gradle_*`、`_lint_new_*`、`_cl_say_*`,常數沿用 `E2E_*_MAX` 的寫法。
- 時間預算一致。判定層用 `_secev_git_left(deadline)`,沒時間就丟逾時例外,跟 `_e2e_gate_need` 同一種寫法。lint 那邊刻意改用 `_git_timeout` 加吞例外,docstring 寫明原因是不能影響判定。這對應 file: `scripts/lumos:80822` 與 `scripts/lumos:51397` 附近既有的 `except Exception` 容錯,我判為合理。
- 輸出消毒走 `_e2e_gate_out` 的 `clean`,模組名由此進 AI 視野前會清。lint 那邊走 `_lint_show`。放行路徑印 stdout、擋下路徑印 stderr,跟 `_cl_say_lint_guard_notes` 與 `_cl_say_lint_block` 原有的分法一致。
- 例外是下面 F4,屬於呼叫端不一致。

## 問 3 第二種做法:沒有 major
`_e2e_cfg_core` 同時進了 `_e2e_canon` 與指紋,寫紀錄前的比對也改走 `_e2e_canon`。我 grep 過,沒有留下直接拿整個 e2e 段比對的地方。下面 F1、F2 是部分重疊,但語意不同,所以只判 minor。

### F1 模組檢查自己拼了一次「在不在驗收範圍」
severity: minor
blocking: 否
引句:「if _e2e_under(f, ".lumos") or any(d in apps for d in _e2e_prefixes(f, E2E_PATH_DEPTH_MAX)):」
對照: file: `scripts/lumos:54051`(`_e2e_scope_hit` 的 docstring 寫明算指紋、`--changed`、推送前判定共用這一支,避免「三處各寫一套範圍」)。
為什麼不一致:`_e2e_gate_modules` 先自己用前綴查集合判「在 app_dirs 底下」。接著又呼叫 `_e2e_scope_hit(...)[1]`,再自己拼 `no_excl and _e2e_default_excluded(f)`。`_e2e_scope_hit` 的第一個回傳值本來就是「包住它的 app_dirs 項」,等於已經在判這件事。
建議對齊:用 `app, _ = _e2e_scope_hit(f, e2e, dirs)`,以 `app is not None` 取代 `apps` 集合與前綴查表。若是為了效能才另寫,在註解說明。「不在 app_dirs 底下的單元測試目錄也免驗」是新語意,也值得寫進 `_e2e_scope_hit` 或它的 docstring 旁。

### F2 提交樹查建置檔的候選路徑,跟既有的 `_kt_build_candidates` 做同一類事
severity: minor
blocking: 否
引句:「cands = [f"{d}/{n}" for d in dirs for n in _GRADLE_BUILD_NAMES]」
對照: file: `scripts/lumos:45167`(`_kt_build_candidates`:從檔往上每一層、配 `_KT_BUILD_FILES` 產生建置檔相對路徑)。
為什麼不一致:兩邊都是「祖先資料夾 × 建置檔名」。新碼多了不含根、不含 `pom.xml`、深度上限 `E2E_PATH_DEPTH_MAX`,所以不是同一支就能取代。但接手的人會看到兩套往上走的寫法。
建議對齊:
- 先確認 `_gradle_dir_prefixes` 能不能當 `_kt_build_candidates` 的底層。
- 不行的話,在 `_gradle_dir_prefixes` 的 docstring 寫「跟 `_kt_build_candidates` 差在哪」。
- ⚠ 兩邊語意確有差別,交編排者裁。

### F3 測試改了快取單例卻沒還原
severity: minor
blocking: 否
引句:「m._ls_tree_items = lambda *a, **k: None」
對照: file: `scripts/test_lumos.py:277`(`_load_lumos_inproc` 是快取單例)。file: `scripts/test_lumos.py:13267`(`_load_lumos`)與 `scripts/test_lumos.py:21969` 的 `_e2eg_eval` 註解說「`_load_lumos` 每次載入新的一份」,專門給要替換函式的測試用。file: `scripts/test_lumos.py:10111-10115` 的 `_vault_write_lock` 改了之後會在 finally 還原。
為什麼不一致:`t_gradle_module_of` 用 `_load_lumos_inproc()` 把 `_ls_tree_items` 換成 spy 與 `lambda ...: None`,結尾沒還原。同檔後面的測試若也用單例並走 `_ls_tree_items`,會拿到被換掉的版本。同一組新測試的另外五支都用 `_load_lumos()` 或 `_lng_module()` 取新的一份。
建議對齊:改用 `_load_lumos()` 取新的一份,或用 try/finally 還原。

### F4 `_lint_new_run_cmds` 有兩個呼叫端,只有一個補了模組
severity: minor
blocking: 否
引句:「_lint_new_report_only_modules(repo_root, head_ref, out, deadline)」
對照: file: `scripts/lumos:51275`(`_lint_new_tools` 內的呼叫,新碼補在這裡)。file: `scripts/lumos:47812`(工作樹模式的 `_lint_new_wt_verdict` 路徑也呼叫 `_lint_new_run_cmds`)。file: `scripts/lumos:51022` 一帶的 `_lint_new_out` 註解寫明兩種模式共用骨架。
為什麼不一致:工作樹那條路會把 `report_only_files` 填起來,卻不會算 `report_only_modules`。兩個欄位在兩種模式下的填法不對稱。目前只有推送路徑印這行提醒,所以不是 bug,但之後有人在工作樹模式也印提醒時,模組會是空的。
建議對齊:把補模組的動作放進兩個呼叫端共用的位置,或在 `_lint_new_out` 旁註明「工作樹模式不補模組」。

不對齊共 4 條,其中 major 0 條
