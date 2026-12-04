severity: major

注意:我讀的 repo 工作樹已含這個功能的提交(51c9ab21e),所以下面 file: 行號對的是現況。引句取自 r1-snapshot.patch。

## 問 1:分層與依賴方向

大致一致,只有一處繞過既有入口。

- **放置位置**:新函式都放在 `scripts/lumos` 的 `_codeloop_*` 區段旁。`last_unseen` 的清空、讀取、放行小結印法,都照 `last_arch`、`last_lint_new` 的既有套路。
  - 清空:file: `scripts/lumos:86780`(`last_lint_new = None`),`last_unseen = None` 比照放在同一處。
  - 放行小結讀取:file: `scripts/lumos:87873`(`last_arch` 的印法),`_cl_say_unseen()` 排在 `_cl_say_lint_ok` 之後。
  - 時間預算:file: `scripts/lumos:77887`(`_DISP_BUDGET`)。`_UNSEEN_BUDGET` 與 `deadline=` 的寫法跟它一致。
  - 改動清單:`_sc_changed_files` 新增 `deadline=None`,既有兩個呼叫端不受影響,這點與規格一致。
  - 副檔名:`_KT_SIT_EXTS`、`_TG_SRC_EXTS` 抽成常數,對應規格的「副檔名單一來源」。
  - 測試檔判法:呼叫的是既有的 `_choice_is_test`。
- **繞過既有入口(finding 1)**:列終點檔案清單時,新碼自己跑 `git ls-tree`,又自己做了一個記憶體快取,沒走既有的 `_drift_list` / `_nodehome_list`。

## 問 2:命名與錯誤處理

大致一致,有兩處小偏差。

- **命名**:`_unseen_*`、`_UNSEEN_*` 前綴自成一族。這與 `_choice_*`、`_tg_*` 等的前綴命名一致。掛鉤變數 `_cl_ok_forward_re` 沿用 `_cl_ks`、`_cl_out` 的 `_cl_` 前綴。
- **錯誤處理**:`_codeloop_unseen_step` 用 `except Exception` 把例外記成「算不出來」文字,不寫帳、不改 rc,跟 `last_arch` 一致。
  - file: `scripts/lumos:86901-86903`(`last_arch` 的 try/except)。
- **文字跳脫**:檔名與副檔名都經 `_kill_esc`,與鄰居一致。
- **測試**:造 repo 與跑指令都用既有輔助函式(`_sit_repo`、`_tqg_gate_repo`、`_load_lumos_inproc`、`_tqg_say`),沒有自創另一套。
- **偏差**:選擇點那格讀 skip_dirs 的路徑跟 `choice-points` 的不同(finding 2);test-guard 內還有字面副檔名沒改用常數(finding 3)。

## 問 3:第二種做法

- **新增檔案清單讀法**:`_unseen_lists` 自己做 ls-tree 加快取,是 finding 1,判 major。
- **選擇點 skip_dirs 的讀法**:是 finding 2,判 minor。
- **⚠ 交編排者(不計入)**:`_CodeloopKg` 新增 `on_ok` 收尾掛勾與 `arm_unseen`,讓 `last_unseen` 在 `fin` 裡算;鄰居 `last_arch`、`last_lint_new` 都是在判定函式裡某一步直接算。
  - 規格要求所有放行早退都要覆蓋,掛在唯一收尾 `fin` 上有它的道理,也有測試釘住「pitfalls 早退那條」。
  - 但 `_CodeloopKg` 的原註解是「只管收集模式分流」,現在多了生命週期回呼,算新機制。專案裡沒有可對照的既有做法,我不硬判。
- **模組層狀態**:`_UNSEEN_MEMO` 是「平時 None、算三格那段才換成 dict、finally 還原」的開關式全域,而 `_DRIFT_LS_CACHE` 等是常駐字典。
  - `_LINT_WT_REG`(`scripts/lumos:45125-45160`)有同樣的開關式先例,所以這個寫法本身不算新。問題在它的用途(見 finding 1)。
- **redirect_stderr**:`_unseen_decl_exts` 用 `redirect_stderr` 吞掉 `load_platforms` 的警告,並手動還原 `_PLATFORM_ROOT_WARNED`。`redirect_stderr` 在檔內有先例(`scripts/lumos:17613`、`:26256`),規格也已採納這個做法,不列。

## Findings

1. 終點檔案清單自己跑 ls-tree 又自帶快取,沒走既有的 `_drift_list`
severity: major
blocking: 是(第二種做法:同一件事有兩套讀法與兩套快取,接手的人要猜該用哪套)
`_unseen_lists` 用 `subprocess.run(["git","-C",…,"ls-tree","-r","--name-only","-z",end,"--"], timeout=left)` 自己取樹,再 `frozenset(nfc(...))`,並用 `_UNSEEN_MEMO` 另做一份快取。
- `_choice_changed` 要同一棵樹時走 `_drift_list(repo_root, at_sha)`;`_nodehome_list` 已有 `timeout` 參數,可以直接塞剩餘預算,不用另寫 subprocess。
- `_drift_list` 的註解就是專為「別再多一份 ls-tree 解碼」而設。`_PLAN_TREE_CACHE` 旁的註解寫著「原本這裡是專案第四份 ls-tree 解碼」,架構席在更早的審查已為此抓過一次。
- 這次又多一份,而且 `_unseen_lists` 的 ls-tree 讀的是路徑清單,`_nodehome_list` 回傳的 `(一般檔, 所有路徑)` 已經包含這個。
- 規格沒有授權另做這一份,規格計劃筆記找不到相關字句。

引句:「        r = subprocess.run(["git", "-C", str(rr), "ls-tree", "-r", "--name-only", "-z", end, "--"], capture_output=True, timeout=left)」
file: `scripts/lumos:62681`(`_drift_list`,含快取與上限)
file: `scripts/lumos:51732`(`_nodehome_list(..., timeout=20)`)
file: `scripts/lumos:80890`附近 `_choice_changed` 內的 `lst = _drift_list(repo_root, at_sha)` 與 `_nodehome_layout(lst[1])`

2. 選擇點那格另寫一條讀 `choice.skip_dirs` 的路徑,沒走 `_choice_skip_dirs_at`
severity: minor
blocking: 否(結構對:解析仍呼叫既有的 `_choice_skip_dirs_config` 與 `_choice_skip_hit`,只有「從哪讀」不同,且規格有交代理由)
⚠ 交編排者:規格最後一段說明「宣告讀工作目錄、不讀被推送版本,因為只提醒、沒有繞過動機」,並把選擇點讀起點版本與這裡對照。理由站得住,但 skip_dirs 的讀取現在有兩條:`choice-points` 的「可信版本」與這裡的「工作目錄」,同一份設定在同一次推送裡可能得出不同的「略過哪些資料夾」。
引句:「        cfg = json.loads((Path(rr) / ".lumos" / "config.json").read_text(encoding="utf-8"))」
file: `scripts/lumos:80851`(`_choice_skip_dirs_at`,讀範圍起點與主線分叉點那一版)
file: `scripts/lumos:80877`(`_choice_skip_hit`)

3. 副檔名單一來源不完整:test-guard 內還有字面 `.kt`/`.java` 沒改用常數
severity: minor
blocking: 否(命名/一致性問題,結構對;`_tg_kind` 已改用 `_TG_SRC_EXTS`)
規格要求「副檔名單一來源」,而 `_TG_SRC_EXTS` 只改了 `_tg_kind` 一處。同一個 test-guard 區段的內嵌測試檔路徑檢查仍寫死副檔名。測試那條「把 `_TG_SRC_EXTS` 換成含 .cs」只驗得到 `_tg_kind` 與「沒看的檔」這條路。
引句:「+_TG_SRC_EXTS = (".kt", ".java")   # 作弊比對認得的副檔名(誠實層讀同一個常數判「沒看的檔」」
file: `scripts/lumos:58058`(`tpath.endswith((".kt", ".java"))`,仍是字面)
file: `scripts/lumos:56232`(`_rg_hunks` 的 `"*.kt", "*.java"` pathspec;屬 rulepack 的 `_RG_SRC_EXTS` 範圍,不算本題)

不對齊共 3 條,其中 major 1 條
