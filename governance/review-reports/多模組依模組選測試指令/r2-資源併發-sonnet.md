severity: minor

我逐條讀了 `scripts/lumos` 的對應程式,並在臨時庫量了 git 列檔的成本(量完已刪)。結論:五個面向都沒有判定錯、資源收不掉或跑不完的問題,只有四條變慢或說明不足的小問題。沒有附加段。

## F1 git 列檔:沒有逾時、沒說濾後結果存不存、失敗時不留說明
severity: minor
blocking: 否
判準:只是變慢與診斷不清,失敗時的後果是偏紅(守衛不放行),不是假綠。

- spec 段落:〈共用查法〉第 3 步。
- 引句:「平台根不是 git 專案或 git 失敗時不濾」
- 問題一,沒有逾時:`git ls-files` 沒給逾時。git 卡住時,推送前的合約測試閘會無限等。同一支檔裡有現成寫法:殺傷力驗證列檔用 `_KILL_GIT_TIMEOUT`(10 秒),`_kill_tree` 還把失敗記住,同一個 repo 不重跑。
- 問題二,cache 沒寫清楚:`cache` 只說存「測試名到測試檔」的索引,沒說 git 清單或濾後索引也存進去。依字面,`_run_bound_tests` 排計劃時每支測試各叫一次 `_module_cmd_targets`,就各跑一次 git。
- 問題三,失敗後果不明:失敗或逾時就不濾。後果是被忽略的副本又被當成同名多模組,每支有副本的測試各多一條找不到測試的指令而判紅。這個紅與 r1 修掉的紅一模一樣,說明文字不會講「沒濾成」。
- 查證,git 成本本身不大:我造了 4 萬個沒被忽略的建置產物檔,`git ls-files -z --cached --others --exclude-standard` 約 0.4 秒、輸出約 9.9MB。這個量不構成風險,風險在重複呼叫與沒有逾時。
- 查證,可以更省:`_walk_test_files` 用 `CODE_SKIP_DIRS` 略過 `build` 等資料夾,`--others` 卻把它們全列出來。現成的 `_lintcheck_smoke_cmd` 用了副檔名 pathspec,spec 沒採用。
- file: `scripts/lumos:29587` 有 `_KILL_GIT_TIMEOUT` 與 `_kill_tree` 的記住失敗寫法。
- file: `scripts/lumos:47712` 的 git 列檔帶副檔名 pathspec。
- file: `scripts/lumos:6601` 是 `CODE_SKIP_DIRS`。

## F2 〈實務隱患〉成本那條的次數,對規格閘與修正關卡寫少了
severity: minor
blocking: 否
判準:只是多建幾次索引的變慢,而且成本條講的是次數,次數寫錯但不影響判定。

- spec 段落:〈外面四處〉的快取段與〈實務隱患〉成本條。
- 引句:「一次合約測試閘最多兩次,規格閘開跑前、修正關卡、殺傷力驗證各一次」
- 一次合約測試閘最多兩次這句是對的:一份 `_run_bound_tests` 自己的索引,加一份 `_bound_tests_check` 裡探針或延後判斷共用的索引。
- 「規格閘、修正關卡各一次」不對。`_run_bound_tests` 簽名不動,每次呼叫都自己建一份索引,所以:
  - 規格閘(`cmd_spec_gate`):開跑前一份,條款跑一份(`_spec_gate_run_clauses`),相依回歸再一份(`_spec_gate_regress`),共 3 份。
  - 修正關卡(`cmd_loop_fix_check`):第 3、4 項前置檢查各一份(用 `_test_cmds` 看有沒有 `{method}`),第 4 項 `_spec_gate_judge_items` 一份,第 5 項 `_bound_tests_check(tree)` 兩份,共 4 份。
  - 低風險推送遇到 tier=high 時,pre-push 會再叫一次 `_bound_tests_check`,又是 2 份。
- 每份索引都要讀完平台根的每支測試檔、剝註解、跑正規式(`_platform_name_files`),比 git 列檔貴得多。
- file: `scripts/lumos:17652`、`scripts/lumos:17657`,規格閘的兩次呼叫。
- file: `scripts/lumos:26377`、`scripts/lumos:26414`,修正關卡。
- file: `scripts/lumos:99598`、`scripts/lumos:99628`,pre-push 的兩次 `_bound_tests_check`。

## F3 同名測試的指令數沒有上限,也沒有整體上限
severity: minor
blocking: 否
判準:這是同名多模組時耗時相加的變慢,設計已選擇每條各自上限,資源收得掉。

- spec 段落:〈合約測試閘〉。
- 引句:「同名測試落在多個模組時每條指令都跑、合成一個判定」
- 清單只依指令去重,沒有項數上限。表有幾個不同的模組,一支同名測試最多就多幾條 Gradle 指令。
- 預設不同時跑,每條各自最多 180 秒(`LUMOS_TEST_TIMEOUT`),所以一支綁定測試最壞是「模組數 × 180 秒」。高風險推送的閘沒有整體時間上限。
- 綁到通用名字時最容易發生,例如 Android 範本每個模組都有同名的範例單元測試。
- spec 只替殺傷力驗證的組數寫了「不設上限」的理由,合約測試閘這一邊沒講。
- file: `scripts/lumos:87669` 起的 `_run_bound_tests` 目前一支測試只排一條工作,每條 `jobs[key]` 各自帶一個 timeout。

## F4 殺傷力驗證每多一組,重複做 git status 與重複印未提交警告
severity: minor
blocking: 否
判準:輸出重複與每組多一次 git status 的變慢,不影響判定,組是依序處理、樹收得掉。

- spec 段落:〈一般殺傷力驗證〉。
- 引句:「每一組一棵隔離工作樹是既有行為;組數變多時依序跑、跑完一組就拆掉那棵樹」
- 這句我驗證屬實:每組是 `with _isolated_worktree(...)` 一棵 `tempfile.mkdtemp` 的新路徑,離開區塊就移除,同時只有一棵。
- 平台根最上層、撞名索引(鍵是平台根加 profile 名)、C# 宣告的快取,鍵都不含樹路徑。它們在同平台多組之間共用,拿到的資料不會過期。
- 但是 `git status --porcelain` 與「repo 有未提交變更」警告寫在組迴圈裡。原本一個平台一組,現在每個模組組都各做一次並各印一次一樣的警告。
- spec 〈實務隱患〉說「開跑前已有提醒」,實際是每組各一次。
- file: `scripts/lumos:31748`、`scripts/lumos:31753`,在組迴圈內。

## 已查、沒有問題
- **(2) 載入設定的檢查**:`load_platforms` 沒有快取,一次推送約幾十次呼叫。每個鍵多做約 8 次 stat,幾百個鍵乘幾十次是毫秒級,沒有「快取住之後檔案系統變了」的問題,因為根本沒有快取。
- **(3) 表有錯時的輸出**:人讀輸出與 `reason` 都只取前 6 條(`red[:6]`),治理帳只記「N 紅/M」。`.kill-log.jsonl` 不寫 `detail`。只有 `--json` 會把全部 red 列出,量級是幾十 KB,不會灌爆。
- **(5) 同時跑**:工作鍵是 `(根, 展開後指令)`,結果由 `_bt_run_workers` 在鎖內放進 `out[k]`,主執行緒等收齊才回填。一支測試多條指令不會有競態。
- **(5) 耗時**:`_bound_tests_check` 的 `secs` 是牆鐘 `_wall`,不是逐項相加。規格閘與其他呼叫端都忽略結果元組的第六格。所以「耗時相加」不會讓治理帳的秒數比牆鐘大。

最嚴重等級 minor;blocking 共 0 條
