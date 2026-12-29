severity: minor
**第 1 問:分層與依賴方向 — 對齊**

- `scripts/review_cover.py` 照審查證據補取模組的載法:先比內容指紋再 exec,git 和讀檔能力由主程式交進去,模組不回頭載主程式。對照 `scripts/lumos:119804`(`_evidence_module`)和同檔的 `_evidence_tree`。
- 「要不要再看」仍只由一支決定,判定結果當參數傳進去,符合 `scripts/lumos:25593`(`_fix_recheck_decide`)。
- 凍結掛在 `code-loop` 子指令群(`scripts/lumos:121572`),記通過、派工、問閘三處都走同一支,沒有跨層直呼。

**第 2 問:命名與錯誤處理 — 大致對齊,1 條不一致**

這幾項跟鄰居一致:
- 生效日常數、環境變數、推遲提醒:對照 `scripts/lumos:101634`。
- 擋下三段式:對照 `scripts/lumos:101859`。
- `written_at` 欄名:對照 `scripts/lumos:24837`。
- 凍結拒絕時離開碼 2:對照 `scripts/lumos:100848`。

1. 凍結指令用 `--head` 指定版本,同一群的 `code-loop` 子指令一律用 `--at-sha` 表示「哪個版本」。對照 `scripts/lumos:121589`、`scripts/lumos:121602`、`scripts/lumos:121623`。

severity: minor
blocking: 否
引句:「[--head <提交>] [--base <提交>|root]」

**第 3 問:第二種做法 — 沒有引入重複功能,4 條 minor**

下列都點名沿用既有件,對齊:`_note_reread_git`(`scripts/lumos:80947`)、`_lens_default_base`(`scripts/lumos:97448`)、`_codeloop_raw_changes`(`scripts/lumos:105028`)、`_dirty_non_bookkeeping`(`scripts/lumos:30557`)、`_auditor_matches_slot`(`scripts/lumos:49076`)、`_diff_git_starts`、`_patch_file_changes`、`_snapshot_read`、`_lens_git_dl`。切包目前沒有既有工具,手冊是手動拆(`skills/lumos-code-loop/reference.md:39`),由工具切不算第二套。

2. 增量材料翻掉一條有記錄的決定,但〈推翻的舊裁定〉表沒列。舊決定是複看的材料照舊凍整條分支,不另發明只有修補的快照,理由是資安涵蓋比對與判定回放認整份快照。出處是 `docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md:36` 和 `docs/lumos-toolchain-knowledge/Projects/末輪修補複看_計劃.md:117`。處置閘資安席那一步仍照整份快照寫(`scripts/lumos:49442`,擋下訊息也寫「整條分支」)。分段凍結本來就有,所以不算第二套做法;要補的是那張表的一列和舊筆記的指路。

severity: minor
blocking: 否
引句:「補看與複看都用這種,超大改動也可以分段一輪一輪審。」

3. `--out` 的長度、位置、內容衝突三道檢查已經有 `_spec_freeze_check_out`(`scripts/lumos:100848`)。計劃只點名寫檔那支,沒寫出相反做法,但實作時容易再寫一套檢查。

severity: minor
blocking: 否
引句:「寫檔、失敗代碼與 `--json` 都照 `lumos spec-freeze`,共用 `_review_reports_write`。」

4. 固定作者建無名提交已有現成做法:`_SPEC_FREEZE_ENV` 加 `commit-tree --no-gpg-sign`(`scripts/lumos:100644`、`scripts/lumos:100822`)。計劃沒點名要沿用。

severity: minor
blocking: 否
引句:「接著還有下一個時用固定作者與時間做一個沒有名字的提交當中間結果。」

5. ⚠ 判淺複本已有 `_git_is_shallow`(`scripts/lumos:14629`),另有幾處各自寫(例如 `scripts/lumos:71664`),鄰居本身就不一致。計劃沒點名用哪一支。

severity: minor
blocking: 否
引句:「查的時候 git 失敗、逾時,或淺複本」

**第 4 問:落點 — 對齊**

- 新模組另開 `Systems/審過的內容`,合乎「每支程式檔要有一篇管它的節點」。建立時要用 `--code scripts/review_cover.py`,並寫明負責範圍。
- 記通過與推送檢查寫進 `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:435` 一帶,那裡已有末輪修補複看那節。
- 派工、記帳拒收、收斂記號寫進 `docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md:35`,那裡已是 `_fix_recheck_decide` 的現況;同篇第 36 行要跟第 2 條一起改。

不對齊共 5 條,其中 major 0 條

(本席只讀了程式與筆記,沒有建臨時目錄、沒有改任何檔。)
