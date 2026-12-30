severity: major

### F1 「同 repo 的另一個工作區」用第二套判法,而且比現有那套寬
severity: major
blocking: 是 — 照字面實作,別的 repo 的筆記會進對話,違反既有的信任邊界
引句:「同 repo 的工作區清單直接讀 git 資料夾裡記的路徑,不開 git。」
佐證:file: `scripts/hooks/claude/impact-hook.py:786-818`。同一支掛鉤的 `_sibling_worktree_root` 是比對兩邊的 `git rev-parse --path-format=absolute --git-common-dir`,相同才算同一個 repo。主程式讀登記檔的 `_git_linked_dotgits`(`scripts/lumos:51174-51180`)只回「登記過哪些路徑」。
我實驗過:開工作區 `wt`,把它移走,原路徑再 `git init` 一個新 repo。`main/.git/worktrees/wt/gitdir` 仍記著 `…/wt/.git`,新 repo 的共用 git 資料夾卻是它自己的 `wt/.git`。
情境:工作區資料夾被刪掉、還沒 `git worktree prune`,同一路徑後來 clone 了別的 repo,指令文字提到它。清單仍算「同 repo」,掛鉤就用它的圖譜查詢,把對方的筆記推進對話。現有判法會拒絕。
建議:清單只拿來找候選,每個候選再過與 `_sibling_worktree_root` 同一條共用資料夾比對才看。兩處共用一支判斷,並補一題「登記過期、路徑換成別的 repo」的考題。

### F2 新檔沒有指定家,落點筆記的負責範圍裝不下
severity: minor
blocking: 否
引句:「找變動、記時段、判是誰改的,放新檔 `scripts/hooks/claude/_changedfiles.py`(新增)。」
佐證:file: `docs/lumos-toolchain-knowledge/Systems/改檔前推播.md` 的 responsibility 寫「負責 Claude Code 改檔前那支推播鉤子」,`about_code` 只列 `impact-hook.py`。計劃的 `lands_in` 沒有給新檔開節點。
情境:提交新檔時被「每支檔有家」擋下。實作者可能把它塞進「改檔前」那篇,也可能另開一篇,兩個人做法不同。
建議:`lands_in` 新開一篇 Systems 節點管 `_changedfiles.py`(找變動、時段、歸屬、存檔),`改檔前推播` 只改負責範圍,納入「指令後也推」。

### F3 ⚠ 找變動的步驟沒寫哪幾步走現有查法
severity: minor
blocking: 否
引句:「要拿工作樹內容比時,用現有的 `_wt_changed_nofilter`。」
佐證:file: `scripts/hooks/claude/check-graph-sync.py:346` 是現有複本,它的 X、Y、UU 三種狀態已經涵蓋〈找變動〉第 3、4 步的比法。內文第 1 到 4 步卻自己描述「列檔、讀內容、跟上次提交比、比索引與上次提交」。
情境:一人拿候選清單呼叫 `_wt_changed_nofilter(paths=候選)`;另一人照步驟自寫雜湊與索引比對,子模組、符號連結、skip-worktree 的處理就跟收工點名不一樣。
建議:第 3、4 步寫明「跟上次提交、跟索引比,一律讀 `_wt_changed_nofilter(paths=候選)` 的結果」,自寫的部分只剩時間篩選與指紋。

### F4 掛鉤裡第一次用檔案鎖,沒寫沒有鎖的平台怎麼辦
severity: minor
blocking: 否
引句:「同一個會談同時跑兩條指令時用檔案鎖排隊,最多等 1 秒」
佐證:`scripts/hooks/claude/` 裡沒有任何 `fcntl`,掛鉤間互斥用的是 `_claim_mark` 的 O_EXCL(`_hookshared.py:145`)。repo 的鎖先例是匯入包 try、沒有就不鎖:`scripts/push_queue.py:248-260`、`scripts/lumos:2976-2990`。
情境:實作者在新檔模組層 `import fcntl`,Windows 上整支匯入失敗,命令列那條每次都記錯誤。
建議:寫明照 `_ledger_heal_locked` 的做法,沒有 `fcntl` 就不鎖,用非阻塞輪詢實現 1 秒上限。

### F5 事件帳名稱、健檢列與失敗字樣仍是「改檔前」那一套
severity: minor
blocking: 否
引句:「裝到一半、新檔不在時:編輯工具那條路照常,命令列那條安靜結束並記一筆錯誤。」
佐證:
- `impact-hook.py:1135` 把事件名寫死成 `pretooluse-impact-hook`,指令後跑的也會記在這個名下。鄰居 `deploy-verify-hook` 跨事件用的是不帶事件名的名字。
- `scripts/lumos` 的 `enforcement_status`(約 51325-51360 行)只把指令字串收成一包,比檔名子字串,分不出事件與 matcher。
- `impact-hook.py:834` 的 `FAIL_NOTE` 寫「改檔前的筆記推播這次沒跑成」。
情境:命令列三筆註冊全掉了,健檢照舊因為編輯工具那筆顯示生效;指令後查詢失敗時,訊息卻說是改檔前。
建議:寫明健檢按「事件 + matcher」查、多出的列叫什麼(含 Codex 那列)、指令後用哪個事件帳名稱,以及失敗字樣改成不含「改檔前」。

### F6 新模組開 git 的逾時沒有說從哪來
severity: minor
blocking: 否
引句:「開 git 時另帶 `GIT_OPTIONAL_LOCKS=0`」
佐證:鄰居的做法是內層逾時一律從外層上限算,`check-graph-sync.py` 的 `_git` 用 `timeout=_inner_budget(default=20)`;單源在 [[Systems/hook逾時預算]]。`_changedfiles.py` 是模組,拿不到掛鉤裡那份。
情境:一人寫死逾時秒數,一人把 `_inner_budget` 再抄一份進新檔。前者與掃描後的查詢加起來可能超過外層 30 秒,整支被砍,失敗訊息出不來。
建議:寫明 `_changedfiles` 的入口收一個由 `impact-hook` 算好的期限,不自己算、不寫死。

## 四問

**1. 分層與依賴方向:大致一致。**
- `_changedfiles.py` 只回資料、不印字,由 `impact-hook.py` 叫它;它再叫 `_hookshared`。這跟 `check-graph-sync.py:46` 引共用模組同方向,沒有跨層直呼。
- 查詢仍走子程序叫 lumos(`impact-hook.py:1094`)。
- 同一支掛鉤掛指令前、指令後、失敗三種事件,有先例:`deploy-verify-hook.py` 掛 PostToolUse 與 PostToolUseFailure(`merge-claude-settings.py` 的 `HOOK_ENTRIES`)。
- 新檔進 `_GLOBAL_CLAUDE_HOOKS`(`scripts/lumos:47699`)、`_VENDORED_TREE_FILES`(`:45941`)、`ANCHOR_FILES`(`:48831`),與鄰居一致。

**2. 命名、錯誤處理、事件帳、離開碼、存檔:多數一致。**
- 一致的部分:失敗放行、離開碼 0、同原因只講一次(`impact-hook.py:865`)、暫存檔再 `os.replace`(`stop-lint-hook.py:264-270`)、快取目錄走 `_cache_dir_under_home`(`_hookshared.py:27`)。
- 不一致或沒寫清的:F4、F5、F6。

**3. 有沒有第二種做法:**
- 同 repo 判定是第二套,見 F1。
- 找改動有分岔風險,見 F3。
- 鎖是掛鉤裡的新手段,但 repo 有先例,見 F4。
- 清過期沿用 7 天與共用清理(`_hookshared.py:50-57`)。
- 逐字複本照 [[Systems/hook信任邊界]] 放第三份,守衛在 `scripts/lumos_tests/test_100_lwt_r3.py`,符合既有分工。
- 冷卻沿用 `_ttl_should_inject`(`impact-hook.py:223`)。

**4. 落點筆記:** `改檔前推播` 裝得下「指令後推」這半段,裝不下找變動與判是誰改的,應另開一篇(F2)。`codex-harness` 的 `about_code` 已列 `impact-hook.py`,寫 Codex 註冊差異放那裡合理。`hook信任邊界` 只需記第三份複本。

## 共同要求另外要答的
- 附上的合約:
  - `lumos-cli-lifecycle` 的 re-inject:本案不碰 CLAUDE.md 注入,不破壞。
  - `design-loop` 處置閘:不碰,不破壞。
  - `bound-tests-gate`:不改閘邏輯,不破壞。
  - `slim-install` 三條:不碰精簡版安裝器,不破壞。
- 風險類:
  - 併發:有時段檔與存檔併寫,鎖的平台行為見 F4。
  - 效能:每條指令多兩次掛鉤啟動,有 S11 守次數。
  - 資源釋放:鎖與暫存檔要在例外路徑收掉,內文沒寫,照鄰居寫法即可。
  - 回退:要手動刪註冊,內文已寫明。
  - 資安:跨 repo 邊界見 F1。

實驗目錄已刪除。blocking 共 1 條(F1)。
