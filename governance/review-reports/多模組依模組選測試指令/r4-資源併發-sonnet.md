severity: minor

附加段判讀:
- bound-tests-gate 的 INVARIANT(紅、懸空、偽證據、證不出一律擋):不影響。表有錯的新「證不出」走原因旁路、仍歸證不出,照擋,沒有開出放行入口。
- guard-kill 的 rc 優先序:不影響。新增的兩種錯誤列是 error 判定,照既有「error 進 rc2」。
- guard-kill 的 `--json` 純度:不影響。未提交提醒在 `--json` 時走標準錯誤,新警告也印標準錯誤。

五個問題的查證結論如下。這份設計還沒實作,所以對照的是既有程式與 spec 的敘述。
- (1) 快取:鍵含平台根與檔名清單,同名測試幾百支時只剩單支的次數成本。
  - 第 8 步的邊界比對每支檔對表鍵掃一次。我造 300 模組、300 支同名檔、300 個表鍵實量,約 5 ms。
  - `_gradle_module_candidate` 抽出後行為與成本不變。既有寫法是逐層 `isfile` 加 `any`,抽出來等價。
- (2) 警告集合:大小只跟「不同的錯」成正比,長程序不會一直長大。`_unseen_decl` 已用 `finally` 還原(`scripts/lumos` 的 `_unseen_decl`,約 99158 到 99164 行)。`_kill_cfg_load` 目前沒有任何還原寫法,見 F2。
- (3) 空窗期成本:index 每次 `cmd_guard_kill` 呼叫最多建一次,不會吃掉選擇點的時間預算。說法有兩處不精確,見 F3。
- (4) 份數:呼叫鏈上的份數大致成立,`--keep-worktree` 的說法成立,但沒人清留下的樹,見 F5。
- (5) 專用組:`_kill_err_all` 加 `continue` 發生在未提交檢查之前,不會讓後面的組少做事。我沒找到會擋的問題。

### F1 同名測試加大表:指令與探針數沒有任何上限
severity: minor
blocking: 否 spec 自己明寫接受這個取捨,量也只隨表的列數線性長,不是無上限地漲。
- spec 段落:〈合約測試閘〉「一支測試對到多項」那條,以及〈外面四處〉「過濾探針的成本」。
- 問題:表有 300 列、每個模組都有一支 `sanityTest`,而且各列指令不同時,一支綁定測試會展成 300 條 Gradle 指令。
  - 每條各給單支上限(預設 180 秒)。
  - Kotlin 和 Java 的綠燈還會對每條不同指令各探一次,探針逾時上限 600 秒。
  - 規格閘約三份、修正關卡約四份,每份都把這批指令再跑一遍。
  - 高風險推送的前置檢查沒有總時限,最糟是數小時,使用者看不出是卡住還是在跑。
- 引句:「不另設條數或整體時間上限:每一條都是被綁的測試,少跑一條就是有一份沒人守」
- 佐證:file: `scripts/lumos:88154` 過濾探針對 `sorted(_pairs)` 逐條呼叫 `_bound_tests_filter_probe`,預設 `timeout=600`(定義在 87441 行)。`_run_bound_tests` 的 `jobs` 只依 `(root, cmd)` 去重,沒有上限。
- 缺的東西:一行「超過 N 條指令時先印預估並提醒」或回頭條件。

### F2 `_kill_cfg_load` 的還原寫法只寫「還原」,沒寫例外與中斷路徑
severity: minor
blocking: 否 成功路徑有預期值表那一列守住,只有例外與中斷路徑沒守,影響限於警告漏印。
- spec 段落:〈設定與載入〉講警告集合的那一條。
- 問題:`_kill_cfg_load` 的結構是 `with redirect_stderr(buf): return load_platforms(...)`,外面是 `except Exception`。
  - 成功路徑直接 return。
  - 照字面在 try 之後「還原」,成功路徑會跳過還原。
  - 必須放進 `finally` 才站得住。spec 對 `_unseen_decl` 說「已經這樣備份還原」,對 `_kill_cfg_load` 卻沒說。
  - 載入中途丟例外(例如兩個平台沒寫預設)或 KeyboardInterrupt 時,警告可能已記進集合但被收掉。同一程序之後的直接載入不再印,被吞的那句就永遠沒人看到。
  - 預期值表只有「先 `_kill_cfg_load` 再直接載入」的成功路徑那一列。
- 引句:「既有兩處會把載入時的標準錯誤收起來的地方都要還原這個新集合,被收掉的那一次才不會算成講過」
- 佐證:file: `scripts/lumos:29473` `_kill_cfg_load` 沒有任何備份或還原。file: `scripts/lumos:99158` `_unseen_decl` 的備份與 `finally` 還原是現成的寫法。
- 缺的東西:寫明用 `finally`,並補一列載入丟例外的預期值。

### F3 空窗期成本那一條的呼叫次數描述與程式不符(說少了成本,實際更便宜)
severity: minor
blocking: 否 說法偏保守,上限仍然成立,只是文件精度問題。
- spec 段落:〈設定鍵的印法與空窗期提示〉「共用查法在這裡丟任何例外都吞掉」那條。
- 問題:一次 `cmd_choice_kill` 只建一個 `_ChoiceKillRun`,node 取 `sorted(...)[0]`,主呼叫只有一次,不是每個計劃節點一次。
  - 感染觀測那次帶 `prep_only=True`,在 `if prep_only: continue` 就離開迴圈,一列都不產生,所以不會建 index。
  - 分片平行時每片是各自的子程序,各跑一次主呼叫。
  - 實際是每片最多建一份,不是「每個計劃節點加感染」。
  - 單份 index 的成本我沒另行實量。spec 引的是 r2 資源席在四萬個檔上量到列檔約 0.4 秒。
- 引句:「一次選擇點執行會叫這支函式不只一次(每個計劃節點的主呼叫一次、感染觀測另一次,分片平行時每片各自)」
- 佐證:file: `scripts/lumos:94617` `self.node = sorted({...})[0]`。file: `scripts/lumos:97357` 到 `97372` 只有一個 `kr`、一次 `kr.run`。file: `scripts/lumos:31720` 一帶的 `if prep_only: continue`。

### F4 快取的建立者在兩處外面呼叫端沒交代
severity: minor
blocking: 否 次數差一個量級的實作分歧,但 spec 自己標明只有個位數呼叫次數,且預期值表會抓。
- spec 段落:〈外面四處〉「快取」那一條。
- 問題:`_test_cmds(pdata, plat, method, cache)` 必須收 cache,spec 只寫了 `_bound_tests_check` 與 `_run_bound_tests` 誰建。
  - `_spec_gate_runnable(items, plats, clauses)` 現在沒有任何 repo_root,也沒有快取參數,是對每支 items 迴圈呼叫。
  - `cmd_loop_fix_check` 是逐支迴圈。
  - 兩處若每支測試各自建快取,index 就從每次呼叫一份變成每支測試一份。以 5000 檔樹每份約 0.9 秒計,300 支綁定測試要 270 秒。
- 引句:「快取:`_bound_tests_check` 裡的延後判斷與過濾探針共用它自己建的一份;`_run_bound_tests` 簽名不動、每次被叫自己建一份。」
- 佐證:file: `scripts/lumos:17251` `_spec_gate_runnable` 的簽名與逐支迴圈。file: `scripts/lumos:26414` 修正關卡走 `_bound_tests_check(tree, …)`。

### F5 `--keep-worktree` 留下的樹沒有人清,也不只是磁碟
severity: minor
blocking: 否 是除錯旗標,spec 已寫進說明文件,只缺「誰清」。
- spec 段落:〈一般殺傷力驗證〉講每組一棵隔離工作樹的那一條。
- 問題:留下的樹是整個專案的一份加冷編譯產出,再乘上模組數。
  - 保留標記讓 `_isolated_worktree_sweep` 永遠跳過它。
  - `guard kill` 本來就不清殘骸,因為 `sweep_repo` 只在 `recipes_override` 有值時才給。
  - `.git/worktrees/` 的登記也因 `keep` 而不 remove、不 prune,所以每棵樹都在主 repo 多一筆登記。
  - spec 只寫「寫進說明文件、不另加上限」,沒說誰清、怎麼清(`git worktree remove`)。
- 引句:「寫進說明文件;不為它另加上限或提醒」
- 佐證:file: `scripts/lumos:30891` `_isolated_worktree` 的 `keep` 分支只寫標記並呼叫 `on_keep`,不 remove、不 prune。file: `scripts/lumos:31759` 到 `31761` 的 `sweep_repo=proot if recipes_override is not None else None`。

### F6 每組成本的依據是五模組玩具專案,而且逐組重取 HEAD
severity: minor
blocking: 否 spec 明寫不設上限、依序跑、不疊加資源,屬估計精度。
- spec 段落:〈不做〉「不替殺傷力驗證開本機建置快取、不設組數上限」那一條。
- 問題:「每組半分鐘到一分鐘」是五模組實驗專案的量測。每組一棵全新工作樹等於從零編譯。
  - 真實的 40 模組 Android 專案,每組幾分鐘是常態,總時間可能是數小時。
  - 程式裡 `_situation_rule_kill` 自己就警告「Android 專案的 Gradle 可能十幾分鐘」。
  - 一般 `guard kill` 沒有總時限(`deadline` 只有選擇點的呼叫用)。
  - `ghead` 與 `commit` 是每組各自 `git rev-parse` 取的,組數乘 N 之後,執行中途有人提交就會讓同一平台的各組 `head_sha` 不同,而帳本的 `commit` 欄只記最後一組。
- 引句:「量到的成本是每組多半分鐘到一分鐘」
- 佐證:file: `scripts/lumos:31736` 到 `31742` 的每組 `rev-parse`。file: `scripts/lumos:31630` 起的 `commit` 單一變數。

### F7 載入檢查「毫秒級」低估,鍵多又同層時成本隨鍵數平方成長
severity: minor
blocking: 否 量得到的是幾十毫秒,不會讓流程卡死,只是 spec 的量級說法不準。
- spec 段落:〈實務隱患〉「載入設定時的檢查」那一條。
- 問題:「每一段列一次上層資料夾比大小寫」,K 個鍵共用同一個上層(例如全放在 `modules/`)時,每個鍵都列一次含 K 項的資料夾,合計 K² 項。
  - 我造 300 個模組同層,等價的逐段 `listdir` 加建置檔 `isfile` 實量約 63 ms,不是毫秒級。
  - 1000 個同層模組以此外推約 0.7 秒,這是外推值,我沒造那棵樹。
  - `load_platforms` 有 32 個呼叫處,`_bound_tests_check` 一次就叫約 5 次,每次都重付。
- 引句:「每次都重查(表有幾十列時是幾十到一百多次檔案系統查詢,毫秒級),不另做快取」
- 佐證:實量腳本跑在 `/tmp/lumos-seat-work/多模組依模組選測試指令/資源併發-sonnet/t/`,已按指示刪除。file: `scripts/lumos:88142` 一帶 `_bound_tests_check` 內多次 `load_platforms`。

最嚴重等級 minor,blocking 共 0 條。
