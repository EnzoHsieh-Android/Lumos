severity: minor

我只審了程式包。程式包沒有第二套讀檔防護、消毒或原子寫入,但有兩處結構一致、只是又抄了一份的寫法(minor)。

## 三問

**1. 分層與依賴方向:對齊。**
- 掛鉤 `scripts/hooks/claude/dispatch-lens-hook.py` 只認 `LUMOS-EVIDENCE:` 標記行,組成一個 `--evidence=<值>` 參數,用 subprocess 交給 `lumos dispatch-lens`。
- 掛鉤不讀證據包檔,也不核對 sha256。讀檔、核對與組字全在 `scripts/lumos`,所以沒有跨層直呼。
- 做法和 `LUMOS-ROLE-CARDS`、`LUMOS-ARCH-TARGET` 一致。
  - 標記行判斷:`ROLE_RE`、`ARCH_RE`、`wants_*`,對照 `dispatch-lens-hook.py:36-62`。
  - NUL 檢查:對照 `dispatch-lens-hook.py:567`。
  - 失敗分支附加文字:`_extra_text` 對照原有的 `role_text`、`arch_text`。
- 舊版 lumos 不認旗標時,新掛鉤拿掉選配旗標重叫一次,也沿用原有的 `_opt_flags` 做法。新增的 `ev_at` 用位置索引刪除,值再怪也不會誤刪別的參數。
- `cmd_evidence_pack` 放在 `cmd_spec_freeze` 之後、`_codeloop_git_head` 之前,和 spec-freeze 家族相鄰。主函式分派在 `args.cmd == "spec-freeze"` 之後。
- 它沒有寫檔以外的跨層動作:
  - 呼叫的 `_lint_new_verdict`、`cmd_pitfalls(no_lint=True)` 都在同一個程序內。
  - 收 JSON 的 `contextlib.redirect_stdout` 寫法,和 `cmd_dispatch_lens_arm`、`_cmd_dispatch_lens_impl` 一樣。
- 中斷處理走 `_situation_rule_signals`,只新增選用回呼 `on_force`。不設回呼時行為不變,對照 `_situation_rule_force_exit` 與既有的 `on_first`。
- `_lint_new_tools` 借用登記表放 `work`,和 `scripts/lumos:47536` 與 `scripts/lumos:61162` 的寫法相同。

**2. 命名與錯誤處理:大致對齊,有兩處小差異。**
- 命名對照 spec-freeze:
  - 失敗代碼表 `_EVIDENCE_PACK_FAIL_CODES` 對 `_SPEC_FREEZE_FAIL_CODES`(`scripts/lumos:81554`)。
  - 失敗函式 `_evidence_pack_fail` 對 `_spec_freeze_fail`(`scripts/lumos:81559`),沒登記的代碼同樣丟 `ValueError`。
  - 欄位 `pack_fail` 對 `freeze_fail`。
  - stderr 訊息前綴和 JSON 輸出形狀相同。
  - 子函式用 `_` 前綴,指令入口用 `cmd_` 前綴。
  - 寫檔依序用 `_spec_freeze_out_path`、`_spec_freeze_out_ok`、`_write_bytes_atomic`。
- `_evidence_pack_fail` 多一個 `rc` 參數(rc4 給 base 不在主線)。這是 dispatch-lens 的語意,不是不一致。
- 證據包失敗代碼故意不併進 `_LENS_FAIL_CODES`,註解寫明了理由,可以接受。
- 注入框與控制字元消毒用既有的 `_lens_author_name_show`、`_frame_injected`、`_lens_visible`、`_json_text_escaped`,沒有自己寫一套。
- 範圍檢查沒有共用函式:
  - `_evidence_pack_range` 照抄 `_dispatch_lens_graph` 的流程(`scripts/lumos:80575-80612`),順序相同:範圍形狀、提交存在、完整編號、主線可達、空範圍。
  - 舊版本來就是把這段直接寫在 `_dispatch_lens_graph` 裡,沒有現成的共用函式可呼叫,所以這是第二份抄本,不算兩種做法(F1)。

**3. 第二種做法:沒有。**
- 讀檔防護:原本寫在 `_spec_freeze_lstat` 與 spec-freeze 讀檔的邏輯,抽成 `_repo_file_lstat_why`、`_read_nofollow_capped`、`_review_reports_segs_ok`。spec-freeze 和證據包讀取都改呼叫它們,沒有分叉。
- 設定讀取:`_evidence_pack_config` 照抄 `_note_lint_config`(`scripts/lumos:13576`)。專案裡 `_fix_check_config`、`_stack_questions_config`、`_nodehome_config` 等本來就是同一樣板,是專案既有慣例。
- 原子寫入:用 `_write_bytes_atomic`。
- 中斷處理:用 `_situation_rule_signals`、`_lint_wt_begin`、`_lint_wt_end`、`_kill_proc_group`。
- 例外:`_evidence_pack_range` 之外有兩處抄本,見 F1、F2。

## 不對齊的發現

**F1 寫檔區塊與 spec-freeze 逐字重複**
severity: minor
blocking: 否
引句:「outp.parent.resolve().relative_to(Path(root).resolve())」
- 位置是 `_evidence_pack_write`,先 `mkdir`、再 `resolve().relative_to`、再 `_write_bytes_atomic`、再 `except (OSError, ValueError)`,逐字等同 `_spec_freeze_finish` 裡的 `try` 區塊(`scripts/lumos:81746-81752`)。
- 同一個修補輪已經把讀檔防護、路徑段檢查抽成共用函式,唯獨這段留了兩份抄本。
- 歸因:未判定。我只在修後版本核對過這個結構,沒有逐輪比對它是什麼時候出現的。

**F2 手寫登記表進出,和既有的借用寫法重複**
severity: minor
blocking: 否
引句:「_lint_wt_begin(handler=False)   # 借子程序登記表:檢查工具群組與 lintbase 暫存目錄都登記,中斷時 _lint_wt_end 收」
- `_choice_shard_hold_lint_reg`(`scripts/lumos:92318` 起)已是同一件事:用 `_lint_wt_begin(handler=False)` 和 `_lint_wt_end(handler=False)` 成對借用登記表,而且已有登記時不動。
- 證據包手寫了這一對,沒有「已有登記就不動」的判斷。
- 目前的呼叫路徑是指令入口,不會有外層登記,所以不致出錯。
- 該函式名稱綁選擇點,所以我判不準要不要共用。⚠ 交編排者。

**F3 sha256 直接用 hashlib,沒走 `_sha256_bytes`**
severity: minor
blocking: 否
引句:「if _hl.sha256(data).hexdigest() != sha.lower():」
- `scripts/lumos:21052` 有 `_sha256_bytes(raw)`,專為「已讀進來的位元組」寫。
- 新碼有三處直接用 `hashlib.sha256`:`_lens_evidence_read`、`_evidence_pack_write`、`_evidence_pack_hash`(第三處是雜湊字串列,不算)。
- 專案裡 `hashlib.sha256(` 約 59 處、`_sha256_bytes(` 約 22 處,鄰居本身不一致,這條只算輕微。

## 補測試的核對

我另 clone 到暫存目錄,各改壞程式包一處再跑對應子集:
- 拿掉 `sha.lower()` 的 `.lower()`:`t_lens_evidence_pack_missing_note` 轉紅(1 條斷言失敗)。還原後 39 個通過。
- 把空範圍判斷 `if b == h:` 改成 `if False:`:`t_evidence_pack_range_edges` 轉紅(5 條斷言失敗)。
- 其餘三處補案例(六欄去重、名字出口行數、`.lumos` 資料夾為捷徑)沒有逐一改壞驗證,未判定。
- 本席沒有跑修前對照。修補只動測試與文件,程式包兩版相同,所以歸因都標未判定,沒有修復造成回歸的證據。

兩次紅的測試各留下一個 `gctl-run-*` 現場,其中一個的名稱我記下了,已確認不存在。另一個我沒記下名稱,認不出是哪個,所以沒刪,請編排者視需要處理。

不對齊共 3 條,其中 major 0 條。
