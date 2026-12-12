severity: minor

這輪結構大致跟鄰居對齊:新碼沒有跨層直呼,也沒引入新的讀檔、寫檔、消毒或中斷機制。共 3 條 minor,都是命名或重複寫法的小差異,不擋。下面三問先答,再列 finding。

## 三問

**1. 分層與依賴方向:對齊。**
- 掛鉤只把 `LUMOS-EVIDENCE:` 的值包成 `--evidence=<值>` 交給 lumos。讀檔、核對 sha256 和範圍、組字都在 lumos 端。
- 掛鉤沒有讀證據包檔,也沒有自己的原因句表。這跟 `LUMOS-ROLE-CARDS`、`LUMOS-ARCH-TARGET` 同一個形狀。
- 掛鉤的 `_extra_text` 多讀 `evidence_text`,並排在最前面。舊版 lumos 不認旗標時,掛鉤拿掉那個參數重叫一次,跟 `_opt_flags` 既有的退回做法一致。
- lumos 端 `cmd_evidence_pack` 對照 `cmd_spec_freeze`:
  - `--out` 走 `_spec_freeze_out_path`、`_spec_freeze_out_ok`、`_write_bytes_atomic`。
  - 中斷走 `_situation_rule_signals`。
  - 失敗收口 `_evidence_pack_fail` 對照 `_spec_freeze_fail`(`scripts/lumos:81559`,`print(f"spec-freeze:{msg}")` 加 `{"freeze_fail": code}`),只多一個 rc 參數,給 rc4 用。
  - JSON 收法 `redirect_stdout` 對照 `cmd_dispatch_lens_arm`。
- 這輪把 spec-freeze 的讀檔防護抽成共用的 `_repo_file_lstat_why`、`_read_nofollow_capped`、`_review_reports_segs_ok`。spec-freeze 和證據包讀端都叫這幾支,沒有第二套。
- 修補只是把原本散在兩處的寫法收攏,跟專案既有的「抽共用」做法一致,例如 `scripts/lumos:4916` `_doctor_cfg_bytes` 的註解。

**2. 命名與錯誤處理:大致對齊,有兩處小差異。**
- 命名跟鄰居一致:
  - 指令 `cmd_`,內部函式 `_` 開頭。
  - 失敗代碼先登記:`_EVIDENCE_PACK_FAIL_CODES` 對照 `_SPEC_FREEZE_FAIL_CODES`,沒登記就丟 `ValueError`。
  - 欄位 `pack_fail` 對照 `freeze_fail`。
- 讀端失敗不併進 `_LENS_FAIL_CODES`,理由寫在註解,派工照常、rc 不變,這是合理的分離。
- 注入框:`_frame_injected` 加 `_lens_author_name_show` 名字出口,跟鄰居相同。
- 寬接 `Exception` 後在 stderr 印 `提醒:…`,對照 `scripts/lumos:80546` 角色段的寫法。
- 差異在 finding 2 和 3。

**3. 第二種做法:有兩處重複寫法,沒有真正的新機制。**
- 設定讀取(`_evidence_pack_config`)和範圍檢查(`_evidence_pack_range`)各是既有寫法的又一份拷貝。
- 兩處的鄰居本身也各有多份,所以我只判 minor 並標 ⚠。
- 其餘:
  - 讀檔防護:共用。
  - 原子寫入:`_write_bytes_atomic`。
  - JSON 跳脫:`_json_text_escaped`。
  - 中斷:`_situation_rule_signals`。
  - 都沒有重寫。

## 行為證據

- **case_source**:派工詞 `r2-behavior-cases.json` 的 G1 repair 與 preserve,對應 f1。
- **claim**:讀端與 spec-freeze 共用同一支讀檔防護後,對符號連結、不存在、路徑逃逸的判定與修前相同。
- **input**:臨時 repo,含 `governance/review-reports/x/ok.json`、指向它的 `ln.json`、指向 `governance` 的符號連結目錄 `lnk`。
- **命令**:用 `importlib` 載入該版 `scripts/lumos`,呼叫 `_lens_evidence_load` 和 `_spec_freeze_lstat`。修前 clone 在 `51f9d242d`,修後在 `531d1bb39`。
- **結果**:修前與修後完全相同。
  - 一般檔回 `None`。
  - 符號連結檔回 `symlink`。
  - 不存在的檔回 `missing`。
  - `/etc/passwd`、含 `..` 的路徑、含反斜線的路徑都回 `outside`。
  - `_spec_freeze_lstat` 對一般檔回非空,對連結檔和連結目錄回 `None`。
- **comparison / attribution**:兩版結果一致。這支探針只證明這幾個輸入的行為沒變(preserve),不是對整個修補的因果證明。
- **未驗範圍**:
  - 沒有逐案重跑 `-k spec_freeze` 的 126 案和 `-k evidence_pack`。
  - 沒有驗截斷順序、lint 沒跑到的原因判斷、SIGTERM 收子程序。
  - 這些都不屬於本席「一不一致」的鏡頭。
- **派工鏡頭殘留段**:編排者附上的是「這次新增的殘留算不出來」。我沒有逐條答殘留合約。本輪 diff 沒動殘留索引,也沒改問答編號或判定,但這只是範圍判斷,沒有跑帳。

## Finding

### 1. 設定讀取又多一份同形狀的拷貝(⚠ 鄰居自己不一致)
severity: minor
blocking: 否
引句:「    p = Path(repo_root) / ".lumos" / "config.json"」
- 這是 `_evidence_pack_config` 整段逐項照抄 `_note_lint_config`:捷徑檔判斷、非物件警告、值看不懂就當預設。
- 對照 `scripts/lumos:13576`(`_note_lint_config`)和 `scripts/lumos:54729`(`_nodehome_config`),這個形狀已有兩份。
- `scripts/lumos:4916` `_doctor_cfg_bytes` 的註解寫明「原本各抄一份,要第四份時抽成這一支」。現在已有 `_note_lint_config`、`_nodehome_config`、`_evidence_pack_config` 三份,再加 `_doctor_cfg_bytes` 的使用者(`scripts/lumos:5222`、`58460`、`71291`、`71896`)。
- 計劃明寫要「照 `_note_lint_config`」,所以不判 major。但接手的人要在三份拷貝和 `_doctor_cfg_bytes` 之間猜。
- 歸因:未判定,修前版就有這份拷貝(r2 修補沒動它),不是修補回歸。我沒有跑兩版比對。

### 2. `_evidence_pack_range` 重抄 `_dispatch_lens_graph` 開頭的範圍檢查,失敗代碼名跟著分歧
severity: minor
blocking: 否
引句:「    ml = _mainline_ref(root)
    anc = _lens_git(root, "merge-base", "--is-ancestor", b, ml[1]) if ml is not None else None」
- 對照 `scripts/lumos:80575` 起的 `_dispatch_lens_graph`:同一串檢查(`_lens_range_ok`、`_git_commit_exists`、`_lens_full_sha`、`_mainline_ref`、`merge-base --is-ancestor`、`b == h`)寫在函式內,沒有抽成共用函式。
- 證據包的版本把代碼收斂得不一樣:
  - `commit_missing`、`sha_unresolved` 在證據包裡併成 `git_failed`。
  - `no_mainline` 併進 `base_not_mainline`。
  - 範圍格式錯另立 `bad_range`,dispatch-lens 這一步沒有代碼。
- 結構上跟鄰居一樣,沒有新機制。但同一個「範圍不合」在兩個指令回不同代碼,之後要改範圍規則得改兩處。
- 歸因:未判定。`bad_range` 是這輪才加的(`git_failed` 改 `bad_range`),屬修補;其餘代碼分歧是修前就有的。我沒有跑兩版指令比對。

### 3. 強制結束回呼自己遍歷登記表,沒叫既有的收尾函式
severity: minor
blocking: 否
引句:「    reg = _LINT_WT_REG
    for proc in list((reg or {}).get("procs", {}).values()):
        _kill_proc_group(proc)」
- 對照 `scripts/lumos:47313` 的 `_lint_wt_on_term` 和 `_lint_wt_reap`:這兩支已經在做「收登記表裡的檢查工具群組」,`_lint_wt_reap` 還會刪暫存。
- 註解說「暫存目錄留給 `_lint_new_clean_stale`」,是有意只做前半。
- 但這是拿 `_lint_wt_reap` 的前半重寫一次,而且直接讀全域 `_LINT_WT_REG`。
- 結構仍在既有機制內(`_kill_proc_group`、登記表、`_situation_rule_signals` 的 `on_force`),所以只判 minor。
- 歸因:未判定。這支回呼是第一版就有,r2 修補沒動它。

不對齊共 3 條,其中 major 0 條

另有兩點我判為純風格或合理分離,沒列 finding:
- 掛鉤的 `_evidence_arg_ok` 是獨立小函式,而 NUL 檢查在 `scripts/hooks/claude/dispatch-lens-hook.py:567` 是行內寫法。
- `_lens_emit_with_extra` 的 `prefix` 用三元組,`parts` 用二元組。

我的臨時目錄已刪除。
