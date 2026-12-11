severity: major

(已讀完整份 spec,並對照 `scripts/lumos` 的相關函式實查。五個重點宣稱中,四個我找不到失敗輸入,第一個不成立。)

## 逐條 finding

1. 〈做法〉第 2 點「沒帶迴圈編號:算數」的前提不成立:有審查帳的消費專案,在乾淨 worktree 或新 clone 裡照流程記通過,會產生無編號紀錄,推送閘照放行。

severity: major
blocking: 是,照 spec 字面實作,high 改動只要在缺本機審查帳的 checkout 記通過,就能不經任何高級審查推上去,洞沒補。

- 引句:「所以照流程產生的無編號通過紀錄只會來自沒有審查帳的專案;推送閘不需要自己去看帳在不在。」
- file: `scripts/lumos:80526-80528`。`_codeloop_pass_verify` 擋 `--loop` 的方式是看 `repo_root/docs/.canary-log.jsonl` 在不在。這檔不在就直接回 `(None, None, "這個專案沒有審查帳,沒有驗")`,`_codeloop_pass_precheck` 的 no-loop 擋下根本不會跑到。判斷的是「這個 checkout 的工作目錄有沒有檔」,不是「專案有沒有審查帳」。
- file: `scripts/lumos:39768`。scaffold 替消費專案寫的 `docs/.gitignore` 把 `.canary-log.jsonl` 列為本機流水、不進版控。〈做法〉第 5 點自己也寫「消費專案的審查帳預設不進版控」。
- 失敗情境:
  - 消費專案的審查帳是 untracked,而全域規則要求每個任務開獨立 `git worktree`。
  - 在新 worktree 或新 clone(或審查實際在原 checkout 跑完)裡,`lumos code-loop pass --note x` 不帶 `--loop` 會走 `scripts/lumos:80528` 的提早返回,rc 0。
  - 本機紀錄檔與治理帳事件都沒有 `loop`(`_codeloop_gov_log` 的 `nodes` 是 `[]`)。
  - 推送閘在 high 改動上依第 2 點「沒帶迴圈編號:算數」放行。
  - 這比原 Issue 更糟:連輕量審查都不用開。
- S5 與預期值表 S5 只測「審查帳存在與不存在各一次」,沒涵蓋「專案有審查帳、但這個 checkout 沒有」。〈不做〉與 REVISIT 把邊界描述成「專案沒有審查帳」,與實況不符。

2. 〈做法〉第 1 點的函式屬性帶值沒講「每次呼叫先清」。現有 `_codeloop_guard_verdict` 靠開頭逐一歸零(`scripts/lumos:92102-92109`)避免殘留,新屬性不在那串裡。

severity: minor
blocking: 否,正式命令列一次只跑一次 pass,只有行程內測試會碰到。

- 引句:「把值帶到寫入的地方,照 `_codeloop_guard_verdict` 的 `last_dispositions` 那種既有的帶值方式(函式屬性),不改 `_codeloop_pass_mech`、`_codeloop_pass_verify`、`_codeloop_pass_gate` 的回傳形狀;屬性讀不到時當成沒有值。」
- 失敗情境:
  - 屬性若掛在 `_codeloop_guard_verdict` 上而沒加進歸零清單,前一次真跑 mech 留下的 `high` 或定錨值會留在行程裡。
  - 後面 `test_lumos.py:158704` 這類把 `_codeloop_pass_mech` 換成回布林替身的行程內測試,pass_verify 會讀到殘留的 `high` 而誤拒。
  - 殘留的定錨值反過來可能被寫進另一個迴圈的紀錄。這是放行方向的錯,只是只在行程內可達。
- spec 說「既有測試的替身不用改」,這句要有「進入前先清」才成立。

3. 〈做法〉第 3 點要用 `ts` 比生效日,但 `_codeloop_pass_verify(repo_root, loop)` 與 `_codeloop_pass_gate(repo_root, loop, head_sha, branch)` 都沒有 `ts` 參數。

severity: minor
blocking: 否,屬實作可執行性的缺口,補參數即可。

- 引句:「這一步跟推送閘受同一個生效日管(第 4 點),拿來比的時間是即將寫進紀錄的那個 `ts`。」
- file: `scripts/lumos:92839`。`ts` 是 `cmd_code_loop` 裡 `_codeloop_git_ts(repo_root)` 取的 HEAD committer date,pass_gate 與 pass_verify 手上都沒有它。
- file: `scripts/lumos:92867`。呼叫端只傳 4 個參數;`test_lumos.py:158706` 也用 4 個參數直接呼叫 pass_gate。
- spec 沒說 ts 怎麼進去:加參數需要有預設值,否則既有呼叫端會壞;要改成屬性,又得補第 2 條講的歸零。這與「不改回傳形狀、替身不用改」的承諾有張力。

## 五個重點宣稱的逐項結論

- 宣稱一(無編號只來自沒有審查帳的專案):`passed` 紀錄只有 `scripts/lumos:92871` 的 `_codeloop_gov_log` 一個寫入點,`skip` 走 skipped、不在此列,所以沒有別的子指令寫同種紀錄。但「審查帳存在」的判法有洞,見 finding 1。
- 宣稱二(函式屬性):`pass_verify` 的提早返回(沒有審查帳、precheck 拒、帳列讀不到)都不會有 `node`,所以不會寫出有編號卻沒分級的紀錄。有 `node` 的路徑都已讀過 rows,定錨分級手上有。屬性缺值時 fail-closed。殘留值風險見 finding 2。
- 宣稱三(分級比對排在輕量形狀判斷前):不影響原有的擋下。`_codeloop_pass_rows` 的 ledger-unreadable、ledger-bad、no-rows 三種擋下都在 `scripts/lumos:80533-80535` 的 rows 讀完之前,凍結判定在 shape 之後,順序變動不影響它們。
- 宣稱四(合併那一側較新的不算數就試較舊的):較舊那筆要同時滿足「包含主線頂端」與 `_codeloop_record_valid_ex`(祖先加只動簿記),見 `scripts/lumos:82617-82631`。所以版本範圍蓋得住現在的程式碼,不會認到沒審過後來改動的紀錄。分級比對放在逐筆條件裡不破壞這點。已讀,無 finding。
- 宣稱五(生效日):
  - `ts` 取自 `scripts/lumos:80174` 的 `%cI`,是記通過那個提交的 committer date,帶時區。
  - 生效日前的提交在生效日後記通過,走舊規則,與 spec 一致。
  - 生效日後的提交走新規則。
  - 空字串在 `_loop_ts_key` 回 None,spec 判成往擋的方向,與處置閘資安席一致。
  - 我找不到具體失敗輸入。已讀,無 finding。

## 逐節

- 白話、現況、依據來源:已讀,無 finding。
- 〈驗收條款〉S1 到 S16 與〈預期值表〉同編號逐列對:16 列都在,方向一致。交叉引用(第 2、3、4、5 點,S14,〈不做〉,〈回退〉)都指得到、講的是同一件事。已讀,無 finding。
- 〈預期值表〉S5:見 finding 1,審查帳「在不在」的取樣沒涵蓋 untracked 帳在新 checkout 缺席的情況。
- 〈回退〉、〈合約候選〉、〈審計修正紀錄〉:已讀,無 finding。

## 實務隱患鏡頭

- 守衛面:有。除 finding 1 外,誤擋方向已有 S3、S13 與生效日緩衝,我找不到新的具體誤擋輸入。
- 金流、對外送出:無。這份只改紀錄欄位與比對,不碰付款、點數、寄信或外部呼叫。
- 不可逆:無。多寫兩個紀錄欄位與一個生效日,revert 即回到修改前;舊版工具不讀新欄位。
- 資安與個資:無。紀錄上的定錨分級由工具自抄、推送閘照單全收,這屬於〈不做〉已明講的威脅模型取捨。
- 併發:無新增。別的會談同時寫治理帳的風險走既有的帳尾補換行與原子寫入。
- 帳檔相容:`anchor_tier` 只在有值時寫入,省略時位元組與現況相同。r1 列為待查的欄位白名單或漂移守衛,我在 `scripts/lumos` 沒找到會拒絕未知欄位的白名單。

總結:最嚴重的是 finding 1(major,「無編號只來自沒有審查帳的專案」在 untracked 帳加新 worktree 下不成立),blocking 共 1 條。
