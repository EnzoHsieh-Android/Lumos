severity: major

**1. 分層與依賴方向:對齊,無跨層直呼。**
- 掛鉤只認 `LUMOS-EVIDENCE:` 標記行,把值交給 `lumos dispatch-lens --evidence=`。它不讀證據包檔,也不另立原因句表。這跟 `LUMOS-SPEC:` 一樣,是薄殼加 subprocess(`scripts/hooks/claude/dispatch-lens-hook.py:567`,新增段落在 `:608` 附近)。
- 失敗分支的 `_extra_text` 多讀 `evidence_text` 欄位,跟既有的 `role_text`、`arch_text` 是同一種做法(`dispatch-lens-hook.py` 的 `_extra_text`)。
- 在 `scripts/lumos` 裡,`cmd_evidence_pack` 是 `cmd_` 入口,拆成 `_evidence_pack_*` 私有函式。結構同 `cmd_spec_freeze`,它拆成 `_spec_freeze_*`(`scripts/lumos:80298`)。
- 範圍檢查走 `_lens_range_ok`、`_lens_full_sha`、`_mainline_ref`,跟 `dispatch-lens` 同一套。
- `--out` 走 `_spec_freeze_out_path` 和 `_spec_freeze_out_ok`,寫檔走 `_write_bytes_atomic`(`scripts/lumos:35484`)。
- 中斷走 `_situation_rule_signals` 加 `_lint_wt_begin(handler=False)`。這兩個都是既有的借用法,見 `scripts/lumos:80698`、`:90824`。
- pitfalls 來源用 `contextlib.redirect_stdout` 收 JSON,照 `cmd_dispatch_lens_arm`。

**2. 命名與錯誤處理:大致對齊,有兩處小差異。**
- 命名對齊。`_EVIDENCE_PACK_FAIL_CODES` 加 `_evidence_pack_fail`,對應 `_SPEC_FREEZE_FAIL_CODES` 加 `_spec_freeze_fail`(`scripts/lumos:80101`、`:80106`)。
  - 都是登記表式的失敗代碼,沒登記就丟 `ValueError`。
  - 都是 stderr 印一行說明,`--json` 另印 `{"pack_fail": 代碼}`,對應 `freeze_fail`。
  - 讀端的 `_LENS_EVIDENCE_FAIL_CODES` 刻意不併進 `_LENS_FAIL_CODES`,註解有寫理由。
- 注入框和消毒也對齊:外來字串走 `_lens_author_name_show`,段落走 `_frame_injected` 和 `_lens_visible`。
- 差異一(minor):`_evidence_pack_fail` 多了 `rc` 參數,`_spec_freeze_fail` 固定回 2。要回 4 是照 `dispatch-lens` 的 `base_not_mainline`,有理由,但跟 spec-freeze 的簽名不同。
- 差異二(minor):掛鉤舊版 lumos 退回重叫的邏輯,原本用旗標名過濾(`a not in _opt_flags`),新碼多加一條用索引過濾(`i != ev_at`)。同一處出現兩種過濾法。這是因為 `--evidence=` 帶值,也有理由。

**3. 第二種做法:發現一處(major)和一處交編排者判斷。**

**證據包讀檔防護另寫了一份,沒用既有的 `_spec_freeze_lstat`**
severity: major
blocking: 是
引句:「ok, st = _repo_walk_lstat(root, segs)」
- 新的 `_lens_evidence_load` 把「逐段 lstat、擋符號連結、必須是一般檔、`resolve().relative_to(root)`」整段重寫了一遍。
- 既有的 `_spec_freeze_lstat` 已經是同一段(`scripts/lumos:80142-80153`)。
- 新碼的路徑段檢查(`governance/review-reports/` 開頭、擋 `.git`)也重做了一份 `_spec_freeze_out_path` 的判斷(`scripts/lumos:80166-80180`)。
- 計劃寫明「讀檔防護都用既有的,不另寫一套」,但新碼註解說「照 spec-freeze」,實作卻是複製。
- ⚠ 可能的辯護:`_spec_freeze_lstat` 失敗只回 `None`,分不出 symlink 和 missing,而證據包要個別代碼。若是為了代碼粒度才拆開,建議由編排者裁:要嘛讓 `_spec_freeze_lstat` 回原因共用,要嘛在註解寫明為何不用。依派工詞的錨,我先判 major。
- 對照:`scripts/lumos:80142`(`_spec_freeze_lstat`)。`cmd_spec_freeze` 內嵌的 `os.open` 加 `O_NOFOLLOW` 加讀上限多一位元組(`scripts/lumos:80339-80346`)也被新碼逐字重做,但那段在 spec-freeze 裡是內嵌、沒有現成函式可呼叫。

**⚠ 設定讀取 `_evidence_pack_config` 是 `_note_lint_config` 的複本**
引句:「設定檔不在用預設;捷徑檔、讀不了、JSON 壞、整份或 evidence_pack 不是物件 → 用預設並警告;值看不懂 → 當 on 並警告。」
- 結構一樣:`via_link` 判斷、`is_file`、`json.loads`、非 dict 警告。
- 但專案裡本來就有 `_note_lint_config`、`_nodehome_config`、`_fix_check_config`、`_ci_config` 等一堆各自複寫的 `*_config`。這是專案慣例,不是新引入的第二種做法。
- 所以不判不對齊,只標 ⚠。建議編排者確認這個慣例是否算數。小差異:新碼用 `import json as _json`,`_note_lint_config` 用模組級的 `json`。

不對齊共 3 條(其中 2 條是 minor 層級的小差異已寫在第 2 問,不獨立編號),上面獨立列出的 finding 有 1 條,其中 major 1 條。

最後一行:不對齊共 1 條,其中 major 1 條(另有 1 條 ⚠ 交編排者、2 處第 2 問的 minor 小差異)
