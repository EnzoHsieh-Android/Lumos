severity: minor

我沒有跑測試,也沒有建任何暫存目錄或實驗 repo,所以沒有東西要刪。證據都來自讀 `r4-pkg-src.patch`、`r4-repair-src.patch`,加上用 grep 和 sed 對照 `/Users/enzo/harness/lumos-evidence-scope6/scripts/lumos`(工作樹 HEAD 是 e7da0695f,不是審查版本 cde8edea)。

## 三問

**1. 分層與依賴方向:對齊,沒有跨層直呼。**
- 證據包的密鑰來源走 `cmd_secret_scan(as_json=True)` 加 `redirect_stdout` 收那一行 JSON,沒有直接讀 gitleaks 輸出。同檔的 pitfalls 來源也是這樣做的,見 `scripts/lumos:84110` 的 `redirect_stdout`,所以不算新做法。
- 讀「分岔點版本」的設定時,`_evidence_pack_config(repo_root, base)` 走 `_trusted_decl_ref` 加 `_lumos_config_at_ref`,跟角色鏡頭、目標架構段、skip_dirs 同一組。對照 `scripts/lumos:74577`、`scripts/lumos:74527`、`scripts/lumos:45289`、`scripts/lumos:89674`。它自己的說明字典 `_TRUSTED_REF_WHY_EVIDENCE` 也是既有的模式,鄰居有 `_TRUSTED_REF_WHY_ROLE`(`scripts/lumos:74547`)和 `_TRUSTED_REF_WHY_SKIP`(`scripts/lumos:89604`)。
- 借子程序登記表改用 `_choice_shard_hold_lint_reg()`(`scripts/lumos:94718`),比修前自己呼叫 `_lint_wt_begin(handler=False)` 加 `_lint_wt_end` 更貼近既有寫法。
- 新的 `_lint_wt_reap_borrowed` 同時給 `_lint_wt_reap` 和 `_evidence_pack_on_force` 用,只有一份,依賴方向沒問題。
- 卷證寫入收成一支 `_review_reports_write`,`_spec_freeze_finish` 與 `_evidence_pack_write` 都呼叫它,原子寫入仍是 `_write_bytes_atomic`。這正是工單 Issues 第 3 項要求的「用既有共用寫法」。

**2. 命名與錯誤處理:大致對齊,有一條 minor。**
- 失敗代碼:`out_too_long` 已加進 `_EVIDENCE_PACK_FAIL_CODES` 和 spec-freeze 的失敗代碼表。`_lens_evidence_fail_text` 現在遇到沒登記的代碼會丟 ValueError,跟 `_dispatch_lens_fail`、`_spec_freeze_fail`(`scripts/lumos:83461`)一致。
- 命名:函式照 `_ss_`、`_evidence_`、`_review_reports_` 前綴走。`_sha256_bytes`(`scripts/lumos:21098`)取代了兩處手寫 `hashlib.sha256`。
- 不對齊處見下方 finding 1 和 2。

**3. 第二種做法:沒有 major 級的。**
- 讀檔防護:`_repo_walk_lstat` 加 `too_long_missing` 旗標是在共用函式上加參數,沒有另寫一套。
- 路徑長度上限 `_PORTABLE_NAME_MAX`、`_PORTABLE_PATH_MAX` 是新常數。我 grep 過 `NAME_MAX`、`PATH_MAX`、`pathconf`、`ENAMETOOLONG`,既有檔裡沒有同功能的上限或預檢,所以不是重複。
- `_lint_spawn_preexec` 接在既有的 `_lint_spawn_mask`、`_lint_spawn_unmask` 旁邊,三個 Popen 呼叫點都改用它,沒有並存兩種遮罩處理。
- 訊號與暫存清理:沿用 `_lint_wt_reap` 與 `_kill_proc_group`。
- 設定讀取:修前自寫的 `.lumos/config.json` 讀法已經被換成共用的。

## Findings

### 1. `--json` 靜音開關用模組層全域旗標,出口各自判斷
severity: minor
blocking: 否
引句:「prev, _SS_QUIET = _SS_QUIET, True」
- 說明:`ctx` 已經是呼叫端傳進 `_ss_main` 的狀態載體,而且 `ctx["status"]` 就是用它傳 `--json` 的結果。靜音卻另走一個模組層全域 `_SS_QUIET`。檢查它的地方至少有 `_ss_say`、`_ss_say_head`、`_ss_record`、`_ss_record_unchecked`、`_ss_record_passed` 和狀態檔寫入,共 6 處。
- 對照:同檔「檢查本身不寫帳」的鄰居 `_lint_new_verdict`(`scripts/lumos:50393`)是把判定拆成獨立函式,不靠全域開關。同檔的 `global` 用法(`_LINT_WT_REG`、各種快取)是資源登記表或快取,沒有「輸出模式」型的旗標。
- 結構是對的,所以只算 minor。一個全域旗標管 6 個出口,以後有人新增出口漏判,會寫帳或印句子。
- 歸因:未判定。這是原本就有的 `--json` 設計,不是第四輪修補造成的。
- 查證:`grep -n '_SS_QUIET' scripts/lumos` 在工作樹有 10 筆,全在 secret-scan 區。「修前」沒有這個符號(新增)。我沒跑修前與修後的行為比對。

### 2. `secret-scan --json` 用法錯只印 stderr、不印 JSON 失敗物件
severity: minor
blocking: 否
引句:「離開碼 0,任何路徑都不寫治理帳與狀態檔、不印人讀的句子(_SS_QUIET);用法錯照舊印一行說明、回 2、不印物件。」
- 說明:同檔帶 `--json` 的指令失敗時都印 `{"<指令>_fail": 代碼}`。對照 `_spec_freeze_fail`(`scripts/lumos:83461`,`freeze_fail`)、`_evidence_pack_fail`(`pack_fail`)、`_dispatch_lens_fail`(`scripts/lumos:82454`)。只有 `secret-scan --json` 的用法錯不印物件,而且成功路徑一律 rc 0 加 `status` 欄。
- 這是計劃範圍 6 明寫的設計,而且有測試 `t_secret_scan_json_usage_errors`(`scripts/test_lumos.py:194309`)。呼叫端只有證據包,它吞例外並回「沒檢查」。所以只算命名和錯誤處理跟鄰居不一致,沒有結構問題。
- 歸因:未判定,是原有設計。
- 查證:我沒有另跑修前與修後的指令。

## 修補範圍(r4-repair-src.patch)的架構對齊結果

- `_evidence_sort_key` 多一欄「放行優先層」:兩道截斷共用同一個排序,沒有另外寫第二套截斷邏輯,對齊。
- `_lint_wt_reap` 改成先收工具群組再刪暫存,順序跟 `_evidence_pack_on_force` 一致,對齊。
- `HELP_WHEN` 和 `evidence-pack` 的 help 句子更新,格式跟鄰居一樣。

**證據(同一案例):**
- claim:修補沒有引入第二種做法。
- input:`r4-repair-src.patch` 157 行,逐 hunk 讀過。
- expected:只動排序鍵、收尾順序、說明文字,不新增平行機制。
- case_source:作者列的守衛測試 `t_evidence_pack_cut_waived_first`、`t_lint_wt_reap_kill_before_borrowed` 等,我都沒跑。
- 修前與修後命令:未跑。
- 歸因:未判定。
- 沒驗的範圍:行為面(排序是否真讓放行項先被刪、收尾順序是否真改變)我沒有實跑,只確認了結構與既有寫法一致。

## 圖譜固定席與派工掛鉤的逐條答覆

- `guard-kill`:不影響。diff 沒碰 guard kill 的 rc 優先序和 `--json` 純度,只改 secret-scan 與證據包。
- `pitfalls-code-loop`:不影響。`_evidence_pitfalls_source` 只讀、沒動判分。
- `lumos-cli-read` 的 search 不變量:不影響。
- `bound-tests-gate` 的合約綁定測試:不影響。diff 沒動綁定測試的篩選邏輯。
- `lumos-cli-lifecycle`:不影響。沒碰 re-inject。
- `測試假綠形態`:不影響。這份 diff 是程式包,我也沒碰測試包。
- 殘留:無新增殘留。`governance/residual-index.json` 在這條分支沒有差異(編排者已查)。同一條分支上的問答沒有換編號或改字重問,所以不需要判「第二個代理是不是另一個代理」。

最高嚴重度:minor
