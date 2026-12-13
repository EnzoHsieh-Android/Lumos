severity: minor

審查範圍:程式包 `r3-pkg-src.patch`(`scripts/lumos`)。我另用 `git show` 對照修前 e583c8c64 與修後 9234b8737 的 `scripts/lumos`。沒有跑任何測試,也沒有建臨時目錄,所以沒有東西要刪。

## 三問

**1. 分層與依賴方向:對齊。**
- 證據包的密鑰來源 `_evidence_secret_source` 走 `cmd_secret_scan(as_json=True)` 加 `redirect_stdout` 收最後一行 JSON,沒有直接讀 gitleaks 輸出。
- 對照 `_evidence_pitfalls_source`(`scripts/lumos:84096-84110`,`cmd_pitfalls(... as_json=True)` 加 `redirect_stdout`),兩者同一寫法。
- 借登記表改用既有的 `_choice_shard_hold_lint_reg`(`scripts/lumos:94713`),已有登記就不動,取代原本自己呼叫 `_lint_wt_begin(handler=False)` 與 `_lint_wt_end`。這是往既有寫法收斂。
- 讀分岔點版本設定改走 `_trusted_decl_ref` 加 `_lumos_config_at_ref`(`scripts/lumos:74526`、`74576`)。同樣的呼叫形狀還在 `scripts/lumos:45289`、`82408`、`89669`。
- 卷證寫入收成 `_review_reports_write`,`spec-freeze` 與 `evidence-pack` 共用,跟 `_spec_freeze_finish` 同一路,不是另寫一套。
- 兩個 `Popen` 都補上子程序側解除訊號遮罩。`_lint_spawn_mask()` 只有 `scripts/lumos:49268`(`_lint_spawn`)與 `61482`(`_ss_touched`)兩處呼叫,兩處都套了 `_lint_spawn_preexec`,沒有漏的。
- 沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,有兩條 minor。**
- 失敗代碼表對齊。
  - `_lens_evidence_fail_text` 現在對未登記代碼丟 `ValueError`,同 `_dispatch_lens_fail`(`scripts/lumos:82460`)與 `_spec_freeze_fail`。
  - `out_too_long` 同時加進 `_SPEC_FREEZE_FAIL_CODES` 與 `_EVIDENCE_PACK_FAIL_CODES`。
- `_SsUnchecked` 與 `_SsNotScanned` 在建構時就定 `kind`,命名同鄰居。
- `hashlib.sha256` 全換成共用的 `_sha256_bytes`(`scripts/lumos:21098`)。
- 寫檔的出錯回傳沿用 `_repo_file_lstat_why` 的字串原因形式。

**3. 第二種做法:沒有 major,有兩條 minor。** 其餘新增沒有跟既有函式重複:
- 原子寫入用 `_write_bytes_atomic`。
- 讀檔防護用 `_repo_walk_lstat`,只加一個參數 `too_long_missing`。
- 路徑切段用 `_spec_freeze_out_parts`。
- 登記表只多一格 `borrowed_dirs`,仍由 `_lint_wt_begin` 建、`_lint_wt_reap` 收。

## Findings

### 1. 靜音用模組層全域旗標 `_SS_QUIET`,鄰居是參數或純函式
severity: minor
blocking: 否
引句:「開關放模組層、由 cmd_secret_scan 進出時設回:寫帳與印字的出口(_ss_say、_ss_say_head、_ss_record*、_ss_state_save)各看一次,」
對照:`_lint_new_verdict` 把判定和寫帳拆開。`_panel_round_conjuncts(quiet=)`(`scripts/lumos:22235`)、`_reinject_all(quiet=)`(`scripts/lumos:38817`)和 `_kill_merge_off(quiet=)`(`scripts/lumos:32508`)都用參數傳靜音。
- `_SS_QUIET` 是檔內唯一用 `global` 切的輸出模式(13 處引用)。結構正確,出口都有守到。
- 之後新增的印字或寫帳出口若沒看這個旗標,`--json` 就會漏字。
- 歸因:有證據的原有。修前 e583c8c64 與修後 9234b8737 的 `_SS_QUIET` 都是 13 處,不是這輪修補造成的。

### 2. 「二分找最多能留幾筆」第二份實作
severity: minor
blocking: 否
引句:「從 group 這個來源的尾端刪到整份剛好放得進 cap:★照筆數二分搜尋、每次量整份實際位元組★」
對照:`_gate_event_fit_drop`(`scripts/lumos:2311`)已有同一套做法,也是 `size()` 回呼加二分,上限寫死 4096。
- 新的 `_evidence_cut_tail` 是第二份,沒有抽出共用的「保留 k 筆放得進」函式。
- 它的函式說明引的是 headson,沒提鄰居。兩份目標不同(證據包按來源群組刪、同時改 `omitted`),差異有理由,所以不判 major。
- 歸因:有證據的原有。修前版本已有 `dump` 參數,這輪沒有新增這份做法。

### 3. 暫存資料夾登記分兩格(單一 `work` 與集合 `borrowed_dirs`)
severity: minor
blocking: 否
引句:「borrowed_dirs 借用者的暫存資料夾(集合;借別人登記表的子命令——證據包裡的秘密掃描——登記自己的暫存資料夾,_ss_tmp_register)」
- 登記表現在有三種暫存槽:`work`、`temps`(只收檔、用 `os.unlink`)、`borrowed_dirs`(只收資料夾、用 `rmtree`)。`_ss_tmp_register` 看 `own` 決定放哪格。
- 說明文字寫清楚了,收尾也共用 `_lint_wt_reap_borrowed`,所以只算 minor。
- 歸因:這項是修補造成的新增。`borrowed_dirs` 與 `_lint_wt_reap_borrowed` 在 `r3-repair-src.patch` 裡。不過它是補掉「借用者暫存沒被收」的問題,不算回歸。

## 佐證

下面這些主張都是看程式、讀 patch 和 `git show` 對照的靜態證據,不是跑測試的結果。

| 主張 | 輸入 | 預期 | 修前 e583c8c64 | 修後 9234b8737 | 結論 |
|---|---|---|---|---|---|
| `_SS_QUIET` 在修前就存在 | `git show <sha>:scripts/lumos`,數 `_SS_QUIET` | 兩版相同 | 13 | 13 | 非修補造成 |
| `_gate_event_fit_drop` 先於本輪存在 | 同上,搜 `def _gate_event_fit_drop` | 兩版都有 | 1 | 1 | 第二份二分是原有 |
| `_lint_spawn_mask()` 的呼叫端都套了 preexec | `grep -n "_lint_spawn_mask()"` | 兩處都有 `_lint_spawn_preexec` | 未驗(只看修後) | `scripts/lumos:49268` 與 `61482` | 正常與相鄰路徑都覆蓋 |

## 未驗與未判定

- 沒有跑守衛測試(`t_evidence_pack_out_too_long`、`t_secret_scan_json_unseen`、`t_lint_wt_reap_borrowed_dirs` 等)。本席只判一不一致,不判行為,所以 repair 與 preserve 的行為證據都是「未判定」,原因是沒跑修前與修後對比。
- 沒有核對 `r3-repair-binding.json` 提到的混合提交歸因界線以外的變動。
- 圖譜鏡頭的固定席節點(guard-kill、bound-tests-gate 等):這次改動沒有動它們的合約行,「不影響」。
- 殘留那一題:答「無」。編排者已確認 `governance/residual-index.json` 在這條分支沒有變動,我沒有另外核對治理帳。

最高嚴重度:minor
