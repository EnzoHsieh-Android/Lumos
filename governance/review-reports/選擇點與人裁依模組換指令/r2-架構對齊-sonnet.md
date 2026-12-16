severity: major

先講結論：兩處跟既有做法不同。一處是共用樹的「乾淨檢查」自己另寫，同一份計劃對未提交警告已經改用既有函式，這裡卻沒照做。另一處是舊帳另開 `modules` 欄位比對，沒有講為什麼不併進指紋。其餘幾項跟鄰居一致，列在最後。

### F1 共用樹的「乾淨檢查」自己寫一套，沒用既有的 `_dirty_non_bookkeeping`
severity: major
blocking: 是（同一份設計在未提交警告那一處已經因同一理由改用既有函式，這裡又長出第二套寫法）
- spec 段落：〈共用工作樹〉寫法的第二條。
引句:「乾淨的判法:在樹裡跑 `git status --porcelain --untracked-files=no`,輸出是空的才算乾淨」
- 既有做法：`_dirty_non_bookkeeping(rr, untracked=False)` 已經是同一條指令。它走 `_nodehome_git` 加 `status --porcelain -z --untracked-files=no`，用 `_porcelain_z_paths` 解析，git 跑不起來回 None。
- 哪裡不一樣：設計對未提交警告明寫「不另寫比對」「同一個症狀用同一個判法」。但樹乾淨檢查另寫了一個不帶 `-z`、手切字串的 `git status`。
引句:「同一個症狀用同一個判法,不開第二套清單」
- 設計沒講為什麼不能用 `_dirty_non_bookkeeping(樹路徑)`。「git 跑不起來當不乾淨」可以靠 None 對應，簿記檔過濾在臨時樹裡也不會誤放。
- file: `scripts/lumos:27827`（`_dirty_non_bookkeeping`）。
- file: `scripts/lumos:33801`（引擎舊的手寫 `git status --porcelain`，正是設計要拿掉的那種寫法）。

### F2 `ExitStack` 在這支檔裡沒有先例
severity: minor
blocking: 否（用的是標準庫，樹的收尾仍走既有的 `_isolated_worktree`，沒有引入第二套收樹邏輯）
- spec 段落：〈共用工作樹〉寫法的「收樹一定發生」。
引句:「每棵樹各用一個 `contextlib.ExitStack` 包住 `_isolated_worktree`」
- 既有做法：`_isolated_worktree` 的每個呼叫端都是單層 `with`。
  - file: `scripts/lumos:28211`
  - file: `scripts/lumos:33812`
  - file: `scripts/lumos:54423`
- 這支檔 grep `ExitStack` 是 0 筆，`contextlib` 只用在 `redirect_stdout`、`redirect_stderr`、`contextmanager`。
- 哪裡不一樣：「一棵樹跨好幾輪迴圈」是新形狀，設計沒提既有的替代寫法，也沒說明為什麼不改成「平台外層 `with`、組在內層」。
- 理由有可能成立：引擎走訪順序是配方第一次出現的順序，平台之間會交錯。這個理由設計沒寫進去，實作紀錄應補上。

### F3 `_choice_gkeys` 另寫一套「載入設定、吞掉所有例外、接走 stderr」
severity: minor
blocking: 否（它跟引擎同一支 `load_platforms`、同一個根，只是外包裝是第三種）
- spec 段落：〈選擇點端〉取設定。
引句:「取設定:跟引擎用同一支函式、同一個根——`load_platforms(_repo_root_from_env(env))`」
- 既有做法有兩種：
  - `_guard_kill_cfg(env)` 只接 `ValueError`，印 `擋下:` 並回 None。
  - `_kill_cfg_load` 把 stderr 收進緩衝區，接 `Exception`，回 `(None, 原因)`。
  - file: `scripts/lumos:36067`
  - file: `scripts/lumos:31414`
- 哪裡不一樣：設計否決了 `_kill_cfg_load`，理由有寫（壞 JSON 時兩邊不同源）。但它接著寫出第三種外包裝：全吞、不回原因、不印。
- 引擎自己的 `_guard_kill_cfg` 本來就能直接重用，只要把 stderr 接走，設計沒說為什麼不行。

### F4 截斷提示印到標準錯誤，鄰居的「還有 N 個沒跑」印到標準輸出
severity: minor
blocking: 否（兩個流都在既有的收尾提示裡用過）
- spec 段落：〈選擇點端〉截斷時點名跨組沒到齊的行。
引句:「清單不是空的就往標準錯誤印:第一行 `⚠ 有 <N> 行的守衛測試分在多個組」
- 既有做法：`_choice_kill_unrun_hint` 的兩個分支流向不同。「中斷:…」印 stderr，「還有 N 個沒跑(…),再跑一次」是不帶 `file=` 的 `print`，也就是 stdout。
- file: `scripts/lumos:99140`
- 哪裡不一樣：新提示要接在它後面，卻固定走 stderr。時限到但沒中斷時，使用者會先在 stdout 看到「還有 N 個沒跑」，再在 stderr 看到跨組提示，兩句分在不同的流。
- 呼叫位置跟既有的相同（單份收尾與平行父程序兩處），只有流向不同。

### F5 組標籤的印法跟前半既有的「平台 X 模組 Y」不同
severity: minor
blocking: 否（只是同一個資料兩種排版，消毒函式一致）
- spec 段落：〈組鍵〉`_kill_gkey_label`，與〈選擇點端〉開跑的分組說明。
引句:「往標準輸出印一行 `依模組分組:<組標籤> <N> 支測試;…`」
- 既有做法：前半印模組都是「平台 X 模組 Y(…)」或「模組 Y(檔 …)」，都過 `_module_cmds_show`。
  - file: `scripts/lumos:17585`
  - file: `scripts/lumos:28311`
  - file: `scripts/lumos:31499`
- 哪裡不一樣：新標籤是 `android(模組 core/money)`，括號形式在 repo 裡沒有先例。
- 這個格式只用在新的標籤，沒有跟 `_platform_cmd_key` 的設定鍵印法混用。

### F6 舊帳另開 `modules` 欄位比對，沒講為什麼不併進既有指紋
severity: minor
blocking: 否（理由有一半寫了，另一半沒寫，且只影響存活列的重跑判斷）
- spec 段落：〈選擇點端〉舊帳，與〈狀態逐項去向〉`_choice_tests_sha` 那一列。
引句:「要跟這一行現在的模組清單(`_choice_line_modules`)相同才帶」
- 既有做法：`_choice_kill_pick` 判存活列帶不帶，看的是 `tests_sha`，依覆蓋判的看 `cov_sha`（`cov_sha` 已含設定檔內容）。影響判定的東西一律併進指紋。
  - file: `scripts/lumos:96334`
  - file: `scripts/lumos:96359`
  - file: `scripts/lumos:94162`（`_choice_infect_line` 同樣只看 `tests_sha`）
- 哪裡不一樣：設計新增「帳上 `modules` 欄位 vs 現況」的旁路比對，是第二種判斷過期的機制。
- 狀態表只說 `tests_sha`「回答的是守衛測試有沒有變」。沒有講出真正擋住「併進指紋」的理由，例如：
  - 併進去會讓沒寫表的舊帳全部重跑，破壞 S6。
  - 併進去會讓殺掉列也重跑。
- 後果：感染觀測列只比 `tests_sha`，新機制不會讓它過期。表後來才加時，舊指令量出的感染觀測事實仍會當有效。設計沒討論這一點。

### 判為一致、不列 finding 的項目
- 排序：`_kill_gkey_sort` 回 `(gkey[0], gkey[1] or "")`，跟既有的含 None 排序寫法一樣（`scripts/lumos:20413` 的 `x[0][1] or ""`）。
- 組鍵表示：兩格組鍵跟引擎 `groups` 的 `(plat, gmod)` 一致，哨兵不進組鍵的說明成立。
- 統計排除：`_gov_choice_count_verdict` 用開頭比對 `_MODULE_CMDS_TAG`，跟既有 `startswith((_NAME_COLLISION_TAG, _BOUND_CS_TAG, _MODULE_CMDS_TAG))` 的用法一致。`_CHOICE_BASE_RED` 是用 `split(":")[0]` 整段比對，因為它是整句常數，標記字樣不同所以寫法不同，不算第二種做法。
  - file: `scripts/lumos:17522`
  - file: `scripts/lumos:21466`
- 未提交警告：改用 `_dirty_non_bookkeeping(平台根, untracked=True)` 沒有第二路徑。
  - 選擇點與人裁在開跑前查的是知識庫所在 repo、`untracked=False`，引擎查的是平台根、`untracked=True`，不是同一件事查兩次。
  - 回 None 時引擎不印，既有五個呼叫端各自有顯式處理，但引擎沿用舊行為（S6 要求不變），已寫明。
- 歸屬：S12 與 `t_guard_kill_shared_tree`、lands_in 四篇、同步清單多列 `Systems/代碼審修正關卡`（設計已說明是只多一個呼叫端、不列進 lands_in），歸屬都對得上。

### 附加段的固定席（Systems/guard-kill 兩條 INVARIANT）
- `t_guard_kill_rc_precedence`：不影響。這份設計沒有改 rc 判定順序，臨時配方多出來的模組指令表錯誤列仍是 error 列，沿用 drifted/abort/error 優先於 survived 的既有排序。
- `t_guard_kill_json_purity`：不影響。引擎的未提交警告在 `--json` 時仍走 stderr，新增的分組說明與同名提醒只在 `choice-kill`（不是 `guard kill --json`）印出。

最嚴重 major，blocking 共 1 條（F1）。
