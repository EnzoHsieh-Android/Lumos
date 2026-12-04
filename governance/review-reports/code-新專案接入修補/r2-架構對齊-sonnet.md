severity: major

1. **第一條 finding(`_nodehome_is_skeleton` 另寫了一套「空前綴」判法)**

severity: major
blocking: 是
引句:「if t and not re.fullmatch(r"[A-Z][A-Z-]*:", t):」
這支新函式判「摘要行是不是冒號後空的佔位行」,用的是自己寫的正規式 `[A-Z][A-Z-]*:`。專案裡已有兩處判同一件事,都走 `SYMBOL_RE.match(line)`(認得的前綴表 `SYMBOL_NAMES`),再看冒號後 `.strip()` 是不是空。
- 這份 diff 自己的另一處改動(`_ns_tag_hints_collect`)也是照「冒號後 strip 為空」的寫法,註解還寫「跟 lint 那條路 context_marker_warnings 同一判法」。同一份 diff 裡就有兩種寫法。
- 新正規式不查前綴認不認得,任何大寫字加冒號都算佔位行(例如 `NOTE:`、`TODO:`),`SYMBOL_RE` 不會放行這些。
- 它把「摘要全是空前綴」也在函式內重寫了一遍,沒有共用既有判法。
file: `scripts/lumos:52583`(新碼)
file: `scripts/lumos:5156-5158`(既有鄰居,`context_marker_warnings` 用 `SYMBOL_RE.match` 加「冒號後無字就跳過」)
file: `scripts/lumos:53692-53695`(既有鄰居,`SYMBOL_RE.match` 取前綴,`body` 為空即 skip)

2. **第二條 finding(`_enforcement_root` 是第二份「從 cwd 往上找 .git」)**

severity: minor
blocking: 否
引句:「for cand in (Path.cwd(), *Path.cwd().parents):」
`enforcement_status` 原本內嵌的逐層找 `.git` 被抽成具名函式 `_enforcement_root`。它的 docstring 自己寫「同 _anchor_repo_root 慣例」,但 `_anchor_repo_root` 已經是這個走法的具名實作。
兩者語意不同:
- `_anchor_repo_root` 找不到時印錯並回 `None`。
- `_enforcement_root` 找不到時退回 cwd。

所以不能直接共用,結構上算又多了一個具名複本。這個複本在抽出前就存在,不是這份 diff 新造的做法,所以只判 minor。
file: `scripts/lumos:41417-41423`(新碼)
file: `scripts/lumos:39502-39516`(既有鄰居,`_anchor_repo_root`)

**三問**

1. **分層與依賴方向。**
   - 新碼都放在 `scripts/lumos` 單一大檔裡既有同類函式附近,沒有跨層直呼。
   - `_project_wire_cmd` 在 install 的 `_install_project_hint` 和 `cmd_enforcement` 兩處都被呼叫。它只依賴 `_vault_in`(`scripts/lumos:39433`),方向跟鄰居一致。
   - `_anchor_files_for` 沿用 `_is_toolchain_repo`(`scripts/lumos:37509`)和 `_VENDORED_ALL`(`scripts/lumos:37423`),沒有另立判斷工具鏈 repo 或清單的方式。
   - `_print_vendored_copy` 從 `_vendor_toolchain` 抽出,`fresh`、`added`、`replaced` 的分法跟 `_preview_vendored`(`scripts/lumos:37765`)的「會換新/會新增」同一個 `exists()` 判準。

2. **命名與錯誤處理。**
   - 私有函式用 `_` 開頭加動詞或名詞;常數 `_LINT_NEW_CLI_NO_CONFIG` 跟同區的 `_LINT_NEW_CLI_RC3` 同款。
   - `⚠` 提醒走 stderr,跟 install 既有的 PATH 提醒同管道。lint-new 的 `no-config` 說明跟緊鄰的「這次沒有檢查,是刻意的」同走 stdout,也一致。
   - `_install_project_hint` 的 `git rev-parse` 用 `errors="strict"`,任何例外回 `None`,跟 `bootstrap` 的非 git 處理(`scripts/lumos:39294`)一樣。它沒有像 deinit 和 teardown(`scripts/lumos:36664`、`36731`)那樣印擋下並回 2。這是刻意的:它只是提示,不是會刪東西的指令。
   - 回傳 `(指令, 原因)` 或 `(None, "")` 的 tuple 寫法,跟專案裡其他回 `(值, 理由)` 的函式一致。
   - 這一問沒有獨立的 finding,除了第二條 minor。

3. **第二種做法。**
   - 第一條 finding 就是:`_nodehome_is_skeleton` 另寫了一套佔位行判法,同一份 diff 的另一處卻用既有判法。
   - 第二條是 `_enforcement_root` 這個重複的往上找 `.git`。
   - 其餘沒有。
     - 副檔名計數沒有另寫計數器,只在 `_stack_ext_counts` 迴圈裡加一個 `endswith(".gradle.kts")` 跳過。這裡沒有沿用 `_STACK_GUESS_SKIP_EXTS`,但它是整副檔名,`.kts` 不能整個排掉,所以不算另一套。
     - 測試現場:新測試用 `_enforcement_fixture`、`_upd_dry_fixture`、`_mk_git_vault`、`_nh_*`、`_ns_repo`。`t_install_hints_init_in_uninit_repo` 自己用 `tempfile.mkdtemp` 加 `git init` 建四個目錄,沒有用 `_mk_git_vault`。它要的是「沒有圖譜的 git repo」,`_mk_git_vault` 本來就帶圖譜,對不上,所以判成合理。
   - 棧別檢核題 0 題觸發。我自己發現的不一致不屬於那幾題的範圍,所以不寫成張力形狀。

不對齊共 2 條,其中 major 1 條。max severity: major。
