severity: minor

**一、分層與依賴方向:對齊**
- 掛鉤 `scripts/hooks/claude/dispatch-lens-hook.py` 只多做三件事:認 `LUMOS-EVIDENCE:` 標記、組成 `--evidence=<值>` 一個參數、用 `evidence_text` 欄位附回。
- 掛鉤不讀證據包檔,也不重算 sha256。讀檔、核對、組字都在 `scripts/lumos` 的 `_dispatch_lens_evidence`。這跟既有的 `--arch-target` 與 `--role-cards` 一樣,不是掛鉤直接讀檔的跨層呼叫。
- 掛鉤的舊版 lumos 降級照抄 `_opt_flags` 那一段,只多拿掉 `ev_at` 那個元素。對照:掛鉤的 `wants_arch_target`、`wants_role_cards`、`_extra_text`,以及 `scripts/lumos` 的 `cmd_dispatch_lens_arm`。
- `cmd_evidence_pack` 的結構照 `cmd_spec_freeze`:`_evidence_pack_run` 依序做範圍檢查、`--out` 檢查、產生、寫檔。寫檔走 `_spec_freeze_out_path`、`_spec_freeze_out_ok`、`_write_bytes_atomic`。
- 讀端共用函式是從 `_spec_freeze_lstat` 抽出來的:`_repo_file_lstat_why`、`_read_nofollow_capped`、`_review_reports_segs_ok`。`cmd_spec_freeze` 也改成呼叫它們,所以是同一套,不是複製。
- `_spec_freeze_lstat` 保留成只看成敗的薄包裝,對外行為不變。
- 範圍檢查(base 不在主線回 rc4、base 等於 head 回 rc2)照抄 dispatch-lens 的語意。
- 外來字串過 `_lens_author_name_show` 與 `_frame_injected`,用的是派工鏡頭既有的注入框與跳脫出口。
- 附加段的串接把 `_lens_emit_with_extra` 加一個 `prefix=` 參數,沒有另寫一支。人讀與 JSON 兩半拆成 `_lens_emit_human`、`_lens_merge_prefix`。

**二、命名與錯誤處理:大致對齊,有一條 minor**
- 命名:`cmd_evidence_pack`、`_evidence_*` 前綴都是 `cmd_` 加底線私有的慣例。
- 失敗代碼:`_EVIDENCE_PACK_FAIL_CODES` 加 `_evidence_pack_fail`,跟 `_SPEC_FREEZE_FAIL_CODES` 加 `_spec_freeze_fail` 同形。沒登記的代碼丟 `ValueError`,stderr 印 `evidence-pack:` 前綴,`--json` 印 `{"pack_fail": 代碼}`。
- 差別是 `_evidence_pack_fail` 多了 `rc` 參數,rc4 用在 base 不在主線。這對應 dispatch-lens 的 rc4,有理由。
- 讀端的 `_LENS_EVIDENCE_FAIL_CODES` 刻意不併進 `_LENS_FAIL_CODES`(證據包讀不到只附一行說明,rc 不變),註解有寫明並有測試守。
- 中斷:兩段式用既有的 `_situation_rule_signals`,另外加 `st.on_force` 回呼。`_situation_rule_force_exit` 的 docstring 已補這個欄位。
- `_lint_spawn_mask` 是原地擴充共用函式,不是另寫一支。

**三、第二種做法:沒有 major,有一條 minor**
- 讀檔防護、`--out` 路徑限制、原子寫入、JSON 跳脫、注入框消毒,都重用 `scripts/lumos` 既有函式,沒有自寫一套。
- 設定讀取:`_evidence_pack_config` 是 `_note_lint_config` 的逐行改寫,不是共用函式。
- 但現有的 `_note_lint_config`、`_lint_new_config`、`_fix_check_config`、`_nodehome_config`、`_impact_load_config` 本來就各抄一份,沒有「讀 `.lumos/config.json` 某一節」的共用函式。所以這是跟著現有慣例多抄一份,不是新引入做法。
- 最接近的鄰居 `_note_lint_config` 本身就帶「捷徑檔不跟、整份不是物件、節不是物件」三道警告,新函式照做,對齊。判成 minor,不是 major。

**Finding 1:`_evidence_pack_config` 又多抄一份設定讀取**
severity: minor
blocking: 否
引句:「def _evidence_pack_config(repo_root):」
對照:`scripts/lumos:13576`(`_note_lint_config`)、`scripts/lumos:49829`(`_lint_new_config`)、`scripts/lumos:24916`(`_fix_check_config`)。
⚠ 鄰居本身不一致(各抄各的),沒有既有共用函式可對。交編排者決定要不要另開題抽共用,本輪不必擋。
歸因:未判定(新增程式,修前不存在;原有漏查性質)。

**修補核對(`_lint_spawn_mask` 加擋 SIGINT、SIGHUP)**
- 做法:把新測試檔放進修前版本(1a5a96ad)跑,再跑修後版本(0cdf553f)。
- claim:開檢查工具到登記完成之間收到 SIGINT、SIGHUP、SIGTERM,收尾後那支工具程序都不在。
- input:`python3.14 scripts/test_lumos.py -k t_evidence_pack_spawn_window_signals`。
- case_source:r5-behavior-cases.json 的 G1 repair。
- 修前:4 passed、2 failed。SIGHUP 那條是「收尾後那支檢查工具程序不在了 RESULT ki 1 alive」,SIGINT 那條同理,SIGTERM 兩條綠。
- 修後:6 passed、0 failed。
- attribution:有證據的修復(同一支測試,修前紅、修後綠)。
- 未驗範圍:G1 preserve 的三支舊 SIGTERM 測試只在修前版本看到同檔其他條仍綠,沒有逐支在兩版各跑。G2 之後的案例(`t_lens_evidence_pack_gate_off` 等)沒跑。「改壞那一處測試會不會紅」只由修前紅這一組證明,沒有另外逐道變異。
- 相鄰路徑:`_lint_spawn_mask` 的新迴圈對其他共用呼叫端(`_lint_spawn`、`_ss_touched`)也多擋 SIGINT。解除時機沒變,屬於對共用函式的原地延伸,不是第二種做法。`hup_prev` 那一行與新迴圈都可能加 SIGHUP,是重複但無害的寫法。

**殘留段**:「這次新增的殘留算不出來」那段,diff 的程式包裡沒有 `residual-index.json` 或治理帳的內容,沒翻到。架構對齊這一席判不了,交編排者。

**暫存清理**:我建的 clone 與 gctl 現場都已用字面絕對路徑刪除。

不對齊共 1 條,其中 major 0 條
