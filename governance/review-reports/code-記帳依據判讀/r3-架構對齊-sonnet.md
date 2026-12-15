severity: minor

第 3 輪沒有 major。新碼的結構跟鄰居對得上,有 4 條 minor 不一致。我只做靜態對讀(grep、`git show` 兩版、讀鄰居原文),沒跑行為案例(`r3-behavior-cases.json` 沒開、沒跑測試),所以所有「已修復/正常路徑仍成立」的主張都標未判定,見文末。

### F1:`_review_basis_tree` 說不用 `_drift_list` 的理由,有一半不成立
severity: minor
blocking: 否
引句:「它的模組層快取呼叫 _nodehome_list 時不帶逾時(單次固定 20 秒、不看判讀預算),也不填 modes」
依據: file: `scripts/lumos:15671`(`_plan_tree` 用 `_drift_list` 回傳的 `lst[1]` 減 `lst[0]` 就得到「非一般檔」集合,見 15664 與 15671)
- 「不帶逾時」成立。`_drift_list` 呼叫 `_nodehome_list(root, where)` 時沒傳 `timeout`(`scripts/lumos:70791` 附近)。
- 「不填 modes、認不出符號連結與子模組」不成立。`_drift_list` 回傳的 `(files, allp)` 裡,`allp` 有而 `files` 沒有的路徑就是符號連結或子模組,`_plan_tree` 已經這樣用。
- 要預算就只缺一個 timeout 參數(已有 `_nodehome_list` 可用),不必另寫一份列樹。
- 同一件事(HEAD 樹裡驗 `路徑:行號`、行號在檔內)還有兩支既有的:`_plan_src_path_ok`(`scripts/lumos:15778`)和 `_validate_repo_ref(at_sha=)`(`scripts/lumos:45010` 附近)。新碼的 docstring 都沒對照它們。
- 它們確實缺三態(判不了)、32 MB 上限和預算,所以我不判定為 major。這是 `_review_basis_file` 與它們分工的說明缺口,不是已證實可重用。
- 歸因:docstring 這句錯話是修補引入的;結構上自己再列一次樹則是修補前就有。
  - 修前版(`6d8174839`)是 `_review_basis_ls`,每條路徑各 `ls-tree` 一次,理由寫的是「不用 `_e2e_tree_blob`」。
  - 修後版(`f2f7a86df`)換成 `_review_basis_tree`,就是上面這句。
  - 兩版查證命令:`git -C /Users/enzo/harness/lumos-record-basis show "<sha>:scripts/lumos" | grep -n "^def _review_basis_ls\|^def _review_basis_tree\|不用快取版 _drift_list"`。
  - 結果:修前只有 `_review_basis_ls`(21696),修後只有 `_review_basis_tree`(21707)和那句話(21712)。
- ⚠ 交編排者:要不要把「驗 `路徑:行號`」收斂成一個入口,由你裁。我判不準,所以標 minor。

### F2:原因代碼表一半放派工端、一半放記帳端
severity: minor
blocking: 否
引句:「"range_mismatch", "bad_shape", "internal"})   # bad_shape:記帳依據判讀核證據包形狀用(那份計劃範圍 2)」
依據: file: `scripts/lumos:83747`(`_LENS_EVIDENCE_FAIL_CODES` 的註解寫它是派工端用,「證據包讀不到只附一行說明」)
- `bad_shape` 這個證據包層級的代碼被塞進派工端的表,派工端永遠走不到它。
- 同樣是證據包層級的 `git_failed` 和 `budget`(`_review_basis_pack_range` 與 `_review_basis_judge` 產生),卻放在 `_REVIEW_BASIS_REASONS`。
- 記帳端的註解寫「證據包讀不到的代碼另在 _LENS_EVIDENCE_FAIL_CODES,不併進來」,跟實際擺法對不上。
- `_review_basis_after` 得用 `_LENS_EVIDENCE_FAIL_REASONS.get(code) or _REVIEW_BASIS_REASONS.get(code)` 兩表接起來查。
- 歸因:有證據的原有漏查。兩版 grep `"bad_shape"` 都有,修前在 21692 與 83728,修後在 21703 與 83748。

### F3:圍欄「嚴格再退回寬鬆」又寫了一份
severity: minor
blocking: 否
引句:「if unterminated:   # 跟 _visible_lines 同一個退回規則,兩邊看到的圍欄才一樣」
依據: file: `scripts/lumos:5876`(`_visible_lines` 內 `_scan` 的 `strict` 與退回判斷;`_fence_regions` 的 docstring 寫「要不要退回由呼叫端決定」)
- 這個退回規則在 `_visible_lines` 和 `_review_basis_parse` 各有一份,靠註解保證一致。
- 影響只是 3 行重複,尚無行為分歧。`_secinv_blocks`(`scripts/lumos:8129`)是刻意不退回的,不算同類。
- 歸因:有證據的原有漏查(修補沒碰這段;修補差異裡 `_review_basis_parse` 只有一行 import 以外的改動不在這裡)。

### F4:`_review_basis_after` 讀 `evidence_pack` 開關時丟掉警告
severity: minor
blocking: 否
引句:「show = _evidence_pack_config(root, base or None)["mode"] != "off"」
依據: file: `scripts/lumos:83904`(派工端呼叫同一支函式後,逐條把 `cfg["warnings"]` 印成「提醒:…」)
- 記帳端只取 `mode`,`warnings` 整個丟掉。設定檔壞了時,派工端會唸、記帳端靜默用預設。
- 歸因:有證據的原有漏查。修前在 22036 就是同一行,修後在 22056。
- 這條可能是刻意不重複印,但程式和 docstring 都沒說。

## 三問

1. **分層與依賴方向:對齊。**
   - 新碼放在 `_finding_seat_write_block`(`scripts/lumos:21386`)和 `cmd_canary` 之間,跟鄰居同一區。
   - 接線在 `cmd_canary` 的 `_finding_seat_write_block` 呼叫(22661)與「代碼審從第一筆就要留痕」檢查之後、`_jsonl_append_verified` 之前(22703)。所有擋人的檢查都過了才判。
   - `_review_basis_since_ok` 的首筆帳取法跟 `_finding_seat_required_block`(21354)一致。不同的是只決定判不判、不擋記帳,這個差異有寫理由,成立。
   - `_ReviewBasisCtx` 跟 `_SecevCtx` 同類。
   - 沒有跨層直呼。
   - `_LENS_EVIDENCE_ID_RE` 為了模組載入順序搬到記帳段,派工端反向依賴它。有註解說明,屬可接受的 minor 取捨,沒單獨列。

2. **命名與錯誤處理:大致對齊,不對齊見 F2、F4。**
   - 事件名 `review-basis-off` 等,格式同 `finding-seat-since-overridden`(21367),`kind` 用 `warned`,尾巴帶 `id=<uuid 前 8 碼>`。
   - 印給人的開頭是「提醒:」。
   - 兩層寬接例外:判讀內層(`_review_basis_judge`)、`cmd_canary` 外層,位置合理。
   - 常數、函式名都用 `_REVIEW_BASIS_*` 與 `_review_basis_*` 前綴。
   - `_review_basis_config` 形狀照 `_note_lint_config`(13578),`_kill_esc(repr(g))[:80]` 同 `_evidence_pack_config`。
   - 不對齊:F2、F4。

3. **有沒有第二種做法:對 docstring 逐條核對如下。**
   - 成立:`_review_basis_since_key` 不叫 `_finding_seat_since_key`。專案裡 `*_since` 讀環境變數的函式都各自寫死變數名,沒有共用版,新碼是遵循鄰居慣例。
   - 成立:`_review_basis_config` 不叫既有設定讀法。`_note_lint_config` 預設是 warn,`_lumos_config_near_vault`(13172)往上找、跟捷徑檔、讀壞靜默回 `{}`。至於讀工作樹而不是可信版本,docstring 自己寫了理由。
   - 成立:`_nodehome_cat_blobs_capped` 對「超過上限」與「物件缺」都回 None(`scripts/lumos:57871` 逐行讀過),所以另用 `_nodehome_cat_sizes` 問大小。
   - 成立:不用 `_drift_vault_of` 算 `kg_rel`。它在 `ValueError` 時退回 `env.vault.name`(`scripts/lumos:74476`)。
   - 成立:不用 `_LENS_SHA_RE`。它收 64 碼(`scripts/lumos:81491`)。
   - 成立:`_lens_git_dl` 沒時間時回 None(`scripts/lumos:81567`)。
   - 部分不成立:不用 `_drift_list`,見 F1。
   - 有重用到的既有函式:
     - `_lens_evidence_doc`(從 `_lens_evidence_read` 抽出共用)
     - `_notelines_parse_hunks`
     - `_ns_diff`(加了 `timeout`)
     - `_repo_ref_line_span`、`_repo_ref_source_line_count`、`_repo_ref_token_unsafe`
     - `_posix_norm`
     - `_clause_rows_noindex`
     - `_report_reader`、`_under_root`
     - `_fix_dispatch_base`
     - `_loop_ts_key`
     - `_sh_quote`
     - `_gate_event_or_warn`
   - 去重鍵 `(auditor, report_sha256, id)` 是 `_review_yield_round` 的 `(auditor, report_sha256)` 再加一層。
   - `_seat_noise_window_start` 加 `days` 參數共用,沒另寫一套。
   - 沒找到另寫的 git 包裝、diff 解析或消毒。

## 文件部分
- `skills/lumos-code-loop/SKILL.md` 第 6 步新增的「依據判讀」段,落在記帳步驟內、格式同鄰近的粗體小段,對齊。
- `skills/lumos-design-loop/templates.md` §3 輸出格式新增一行,落點對齊。
- `skills/lumos-project-notes/commands/06-代碼審與推送.md` 新增一列,四欄俱全,對齊。
- 圖譜摘要行共 5 條,`[出處:]`、`[因:]`、`[test:]` 齊備,跟鄰居的 WHY 寫法一致:
  - `Systems/loop-convergence-recording.md` 4 條。
  - `Systems/reversibility-governance-ledger.md` 1 條。
  - 其中一條出處寫「AI 代裁、待人複核」,跟專案裡既有慣例相容。

## 待驗證(未判定)
這幾項要跑才知道。本席沒跑,證據不足就不寫成「已修復」:
- 修補把 `file:` 改成起訖範圍、NFC 路徑、整樹列表、CR 換行處理。這些的正常路徑和錯誤路徑是否仍成立,未判定。缺的是這一版的行為案例結果。
- 修前版的對照命令我沒跑。

不對齊共 4 條,其中 major 0 條
