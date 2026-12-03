---
type: project
status: doing
created: 2026-11-23
updated: 2026-12-03
tags:
  - type/project
  - status/doing
  - scope/guards-gates
related:
  - "[[Projects/選擇點變異加速_計劃]]"
  - "[[Projects/合約測試閘並行執行_計劃]]"
  - "[[Verification/2026-12-03_選擇點平行前置量測]]"
lands_in:
  - Systems/規格閘
  - Systems/bound-tests-gate
  - Systems/guard-kill
  - Systems/reversibility-governance-ledger
---
# 選擇點變異平行_計劃

## 白話

`lumos choice-kill` 在 Android 專案上一次跑 99 個壞法要 76 分鐘,幾乎全花在「一個壞法接一個壞法」上。這份計劃讓它可以同時開幾份:主程序先照現在的規則挑好要跑的壞法,輪流分成幾疊,每一疊交給一個**子程序**——子程序就是「帶 `--only` 的一次普通 choice-kill」,自己建隔離工作樹、自己量基準、自己記帳。好比原本一個廚師炒 99 盤菜,現在開兩個爐子、兩個廚師各炒一半,各用各的鍋,不共用半成品。

預設關(跟合約測試閘的同時跑一樣,專案在 `.lumos/config.json` 寫 `choice_kill.parallel` 才開);工具再依這台機器的 CPU、記憶體、磁碟算出最多能開幾份,以較小者為準。10 核 32GB 的機器算出來是 2 份,預期把 76 分鐘壓到 39–45 分鐘。

WHY:同時跑的每一份是一個子程序,跑的就是帶 `--only` 的現行 choice-kill;主程序挑壞法、分疊、開子程序、轉印輸出、轉送中斷,並補上子程序看不到的三種行(不唯一、帶過去、被 `--max-mutants` 截掉)、照單份同一套規則合成整次回傳碼 [出處:2026-12-03 本計劃重寫;[[Verification/2026-12-03_選擇點平行前置量測]];第一輪設計審 19 條平行發現;首輪前掃 ④-2] [因:上一版在同一個程序裡開多條執行緒,19 條發現有 12 條出在「多份共用狀態」(共用基準表、主程序判定迴圈、行程內程序登記、標準輸出替換、訊號只在主執行緒);改成子程序後每份走的是已上線、已測過的單份路徑,共用的只剩治理帳的追加與覆蓋續跑快取——覆蓋快取是原子寫入;治理帳改成每筆整行編碼後一次 `os.write` 附加寫出(〈範圍〉9),多程序同時追加不交錯在 POSIX 上沒有正式保證、Linux 上實務上常成立(見〈天花板〉),由 S19 用真程序在本機驗] [不選:同一程序多執行緒(見〈不做〉);共用基準表(量測顯示基準加合併基準只 59 秒,同時量只多花 CPU、不加牆上時間);通用動態排程器] [代價:前置檢查與基準每份各做一次;治理帳每份各記一筆 run,讀者要照批次編號合併] [test:t_choice_kill_parallel_matches_single]

WHY:份數 = 設定值、截斷後的壞法數、CPU 上限、記憶體上限、磁碟上限五者取最小,至少 1;CPU 上限用每份峰值核數、記憶體上限用實體(或容器限額)記憶體的一半 [出處:[[Verification/2026-12-03_選擇點平行前置量測]] 單份 CPU 峰值 458%、整機 Java 程序合計記憶體峰值 4874MB] [因:每份開頭都會同時冷編譯,峰值會疊在一起;設定檔進版控、同一個專案會在不同機器跑,份數上限要看當下這台] [不選:只看平均 CPU(105%,會算出 9 份,開頭同時編譯時整機卡住);看可用記憶體(macOS 把檔案快取算已用,開跑當下的快照預測不了後面)] [代價:公式沒扣背景負載——2 份在開頭同時編譯時峰值約 9.2 核,加上其他工作約 2.4 核,會略超過整機 10 核;只在開頭與編譯時發生] [test:t_choice_kill_shares_cap]

PRIOR-ART: Stryker 用 `--concurrency` 開多個工作者「程序」(不是執行緒)、每個工作者帶一個編號環境變數;cosmic-ray 的工作者每個「各有一份受測程式碼」、因為壞法改的是磁碟上的檔;PIT 的 `threads` 建議值介於 1 與 CPU 數之間;procman 與 GitLab runner 的關機流程是先送 TERM、確認程序還活著才升級。本 repo 自己的先例:合約測試閘的 `bound_tests.parallel`(設定旋鈕、daemon 工作執行緒、`_BtProcs` 登記與收尾)、全套測試 `--shard` 切片同時跑、Android 端到端中斷時先送 TERM 等一段再 KILL。本案照 Stryker 與 cosmic-ray 用程序隔離、每份一份程式碼(隔離工作樹);旋鈕、等待、登記照合約測試閘那一套,中斷照端到端與 procman 那一套。
RETIRE-IF: (讀治理帳原始各份的 run 列,不讀 `gov --stats` 合成後的)實際開了 2 份以上(run 那筆 `shard` 的分母 N ≥ 2;設定寫 2 以上但被資源上限壓成 1 份的不算)的呼叫累計 10 批以上,每批「每個壞法的淨秒數」——同批各份 `(secs − base_secs − cov_secs)` 的最大值 ÷ 同批 `ran` 相加,`ran` 相加為 0 的批跳過——的中位數,沒有比同專案最近 10 筆單份呼叫 `(secs − base_secs − cov_secs) ÷ ran`(`ran` 為 0 的跳過)的中位數低三成以上,就把專案設定改回 1、回頭檢討這份設計。

## 為什麼

數字全部來自 [[Verification/2026-12-03_選擇點平行前置量測]](10 核 32GB 機器、實驗專案批 4b)。

- **瓶頸在壞法本身**:整批 99 個壞法 4574 秒,其中量基準加合併基準 59 秒、覆蓋 34 秒,前置合計 93 秒;其餘約 4481 秒(98%)是逐個壞法跑,平均每個約 45 秒。前置只佔 2%,所以「基準共用」最多省 59 秒,不值得為它做共用狀態;要快只能讓壞法同時跑。
- **CPU 有空**:單份平均只用 1.05 核、整機閒置平均 65%(約 3.5 核在忙,扣掉 choice-kill 後其他工作約 2.4 核)。但單份峰值 4.58 核,而每份開頭都要冷編譯,兩份峰值疊起來約 9.2 核、三份約 13.7 核。
- **記憶體夠兩到三份**:量到的 4874MB 是整機所有 Java 程序的合計(含同時開著的別的 Gradle 或 IDE),每份用量沒有單獨量過;照它當每份上界,兩份約 9.7GB、三份約 14.6GB,對 32GB 都放得下。
- **可開份數(這台)**:CPU 上限 = 10 ÷ 每份 5 核 = 2;記憶體上限 = 32768MB ÷ 2 ÷ 5000MB = 3;取小 → **2 份**。
- **預期加速**(壞法段平均分給各份,前置各份同時做、不省也不加):

| 份數 | 理想牆上時間 | 保守估計(×1.15,搶 CPU 與分配不均) | 省下 |
|---|---|---|---|
| 1(現在) | 4574 秒(76 分) | — | — |
| 2 | 93 + 4481 ÷ 2 ≈ 2334 秒(39 分) | 約 2680 秒(45 分) | 41–49% |
| 3 | 93 + 4481 ÷ 3 ≈ 1587 秒(26 分) | 約 1830 秒(31 分) | 60–65% |
| 4 | 93 + 4481 ÷ 4 ≈ 1213 秒(20 分) | 約 1400 秒(23 分) | 69–73% |

  2 份就拿到 4 份能省的時間的大約三分之二;但要講實話:2 份在開頭同時冷編譯時,峰值(約 9.2 核)加背景負載(約 2.4 核)會略超過整機 10 核,只是這段很短、超出的部分讓編譯變慢而不是出錯。所以設計不做通用排程器,份數只是一個整數,超過 2 的價值要等手動驗收量過再談。保守倍數 1.15 是估計:本 repo CI 全套照名字輪流分片時各台 6.1–14.3 分不等([[Systems/bound-tests-gate]] 那條 WHY),分配不均是真的會發生的事。

## 用詞

- **沿用的詞**:壞法(一行程式挑一個壞寫法)、配方(一個壞法配一支守它的測試的臨時配方)、跑不出結果(判定 `no_result`)見 [[Projects/改動選擇點都要有需求守住_計劃]];合併基準(乾淨樹上把守的測試合成一次呼叫量的基準)、快篩(每個壞法先跑一次合併呼叫,全部通過才記存活)見 [[Projects/選擇點變異加速_計劃]]。
- **前置**:跑壞法之前、在隔離工作樹裡做的量基準、量合併基準、量覆蓋;量測裡合計 93 秒(59 + 34)。
- **份**:同時跑的一個子程序。第 k 份寫成「k/N」(k 從 1 起)。
- **主程序**:使用者敲的那次 `lumos choice-kill`。設定打開而且算出份數 ≥ 2 時,它只挑壞法、分疊、開子程序、轉印、轉送訊號、印合計,本身不建工作樹、不跑測試、不記判定。
- **子程序**:`<同一個 Python> <同一支 lumos> --vault <同一個圖譜> choice-kill <範圍參數> --only=<檔>:<行> …(這份的每一行各一個,一律連寫) --max-mutants <這份的壞法數> --max-seconds <主程序剩下的秒數> --cov-audit <使用者給的 a>`。其中 `--max-seconds` 只當備援(過參數檢查、環境變數讀不懂時用);實際截止時間以 `LUMOS_CHOICE_SHARD_DEADLINE` 為準(〈範圍〉3 的 ②)。**沿用**主程序收到的:範圍參數(`--diff` 或 `--branch`)、`--no-merge`、`--no-cov`、`--no-compile-check`。**替換**:使用者原給的 `--only` 不沿用(主程序挑行時已經用過),換成這份的;`--max-mutants`、`--max-seconds`、`--cov-audit` 由主程序重給。`--only` 連寫成一個 argv 項,檔名以 `-` 開頭也不會被當成選項。環境多四個變數:`LUMOS_CHOICE_SHARD=<k>/<N>:<批次編號>`、`LUMOS_CHOICE_SHARD_OUT=<結果檔路徑>`、`LUMOS_CHOICE_SHARD_DEADLINE=<絕對截止時間,epoch 秒>`、`PYTHONUNBUFFERED=1`。
- **批次編號**:主程序產生的 12 碼十六進位亂數;同一次平行呼叫的每份 run 那筆都帶同一個。
- **就緒標記**:子程序在 `cmd_choice_kill` 裝好延後模式的訊號處理之後,在管線上印的一行固定字面 `LUMOS_SHARD_READY <批次編號>`。主程序認得這行(不轉印),之後才算這份「已就緒」。
- **結果檔**:子程序正常走完 `cmd_choice_kill` 最後一步時,用 `_write_bytes_atomic` 寫的一份 JSON 物件。**讀得懂**的定義:恰好有 `rc`、`killed`、`survived`、`no_result`、`unrun`(這份沒跑的壞法數)、`wrote_fail`(寫帳失敗筆數)、`interrupted` 七個鍵;前六個 `type(v) is int` 且 ≥ 0;`interrupted` 是 bool。沒有這份檔、讀不了、或不合這個定義 → 當這份**異常結束**(整次 rc 2)。Python 未處理的例外也是 rc 1,跟「有存活」的 rc 1 分不開,所以只認結果檔。
- **現場清單**:結果檔旁邊的 `<結果檔>.live`。子程序在平行模式下,每開一支測試程序群組、每建一棵隔離工作樹,就追加一行;那支測試結束、那棵樹收掉時再追加一行結束記號。每行一次 `os.write`(帶 O_APPEND)寫出,內容是 JSON:`{"pg": <群組編號>}`、`{"pg_end": <群組編號>}`、`{"wt": <樹的路徑>, "repo": <建它的 repo>}`、`{"wt_end": <樹的路徑>}`。主程序只收「有開始、沒有結束」的那幾項(結束的群組編號可能已被系統重用,不能拿去 killpg)。
- **停止段數**:主程序替每份記一個整數「已送到第幾段」(0、1、2)。`_BtProcs.send(份, 段)` 是冪等的:只在 這份已就緒、程序還活著(`poll()` 是 None)、而且記的段數小於要送的段 時才送一次 SIGTERM,送完把段數改成那一段。異常收尾與使用者訊號同時發生時,每份最多收到一個第一段。
- **停止流程**:新寫的一段收尾,不是 `_BtProcs.reap`(reap 只等「還在開」的程序開完,接著直接用 SIGKILL 收整個程序群組,不送 TERM、也不等結束)。
  - ①**第一段**:`_BtProcs` 立「停止中」旗標(跟 reap 用的「收尾中」旗標分開),對每份 `send(份, 1)`;子程序照自己現行的第一個訊號處理(停在配方之間、判完的照記、收工作樹、記一筆 interrupted 的 run)。主程序逐份 `wait` 到第一段期限。還沒就緒的份不送 TERM(它還在 Python 啟動,沒建樹也沒開測試):第一段開始時已開完、還沒就緒的,立刻 `_kill_proc_group` 收它的程序群組;第一段開始時 popen 正在進行中的那支,開完照常登記,等它就緒再補送第一段 TERM,第一段期限到了仍沒就緒才收它的程序群組。
  - ②**第二段**:對還活著的 `send(份, 2)`;子程序照自己現行的強制結束(收掉自己的測試程序群組、印留下的工作樹路徑、立刻結束)。主程序等兩件事都成立——那份的轉印執行緒讀到 EOF、子程序已結束——兩件事共用 `_CHOICE_SHARD_FORCE_WAIT`(10 秒)期限。
  - ③**第三段**:還在的用 `_BtProcs.reap()` 收子程序的程序群組;接著照每份的現場清單,`_kill_proc_group` 收「有開始沒結束」的測試程序群組,用 `_isolated_worktree` 收尾同樣的寫法(`git -C <repo> worktree remove --force <樹>` → 刪上層暫存資料夾 → `git -C <repo> worktree prune`)收沒結束的樹。
  - 第一段期限依觸發情境定,見〈範圍〉5、6。

## 範圍

1. **旋鈕與份數上限**([[Systems/規格閘]];解析那支在 [[Systems/bound-tests-gate]]):
   - `.lumos/config.json` 新區塊 `choice_kill`,鍵 `parallel` 照 `bound_tests.parallel` 同一個規則:2–16 的整數才算數;沒寫、1、布林、小數、字串、超出範圍一律當 1;有寫但不合法、或區塊不是物件時印一句提醒、同一個值一個程序只印一次。做法是新增收區塊名的共用函式,**保留** `_bound_tests_parallel(repo_root)` 單參數入口、內部轉呼叫它,合約測試閘與既有測試照舊用單參數、輸出逐字不變;提醒去重表 `_BT_PARALLEL_WARNED` 的鍵加上區塊名(現在是(專案根, 設定值)),兩個區塊寫了同一個錯值時各提醒一次、不互相吞掉;提醒字面裡寫死的 `bound_tests.parallel` 與 `bound_tests` 改成照區塊名組。
   - 同一區塊兩個每份估計:`share_cpus`(預設 5,量到峰值 4.58 核)、`share_mb`(預設 5000,量到整機 Java 合計 4874MB);只收正整數,不合法照用預設並提醒一行(同上那支的提醒慣例)。
   - **`parallel` 解析成 1 時,不讀任何資源、不印任何一行**(也不看 `share_cpus`、`share_mb` 合不合法),直接走單份路徑。
   - 份數 = min(設定值, 截斷後的壞法數 `len(todo[:max_mutants])`, CPU 上限, 記憶體上限, 磁碟上限),至少 1。CPU 上限 = `os.process_cpu_count()`(看得到行程親和性與限額)÷ `share_cpus` 取整;記憶體上限 = 可用的實體記憶體 ÷ 2 ÷ `share_mb` 取整,可用的實體記憶體在 Linux 先讀 cgroup v2 的 `/sys/fs/cgroup/memory.max`(數字才算;`max` 或讀不到就用宿主值),其餘用 `os.sysconf` 頁大小 × 頁數;磁碟上限 = 系統暫存資料夾所在磁碟剩餘空間 ÷ `_CHOICE_SHARD_DISK_MB`(新常數 4096,暫定,見 REVISIT)取整。任一讀不到(Windows 沒有 `os.sysconf`、`process_cpu_count` 回 None、讀數出錯)或在 Windows 上 → 1 份並印一行原因。實際份數小於設定值時印一行「要求 N 份,<哪一項>只夠 M 份(每份估 X,可在 choice_kill.<鍵> 調)」。
   - 讀資源那支 `_choice_shard_resources()` 回(核數, 記憶體 MB, 磁碟 MB);算份數是純函式(輸入:設定值、壞法數、三個讀數、兩個每份估計;輸出:份數與原因),測試直接給數字或換掉讀資源那支。
   - 份數是 1 時走現在的單份路徑,一行都不改;環境已帶 `LUMOS_CHOICE_SHARD`(自己就是子程序)時份數一律 1,不再往下開(防遞迴)。
2. **分配與抽查**([[Systems/規格閘]]):主程序照現行 `cmd_choice_kill` 走到 `_choice_kill_precheck` 為止(參數、範圍、乾淨、掃描、守的測試、帳、挑行、`--only` 指到已放行的提醒),再照 `_choice_kill_add_todo` 同一段字面補印「`--only` 超過 `--max-mutants`、截掉幾個」的警告(抽成小函式共用),把截過的待跑清單依挑出來的順序**輪流**分給各份(清單第 i 個,i 從 0 起,給第 (i mod N) + 1 份);每一行恰好在一份裡。**抽查每份各自照單份規則帶使用者給的 `--cov-audit a`**:每份在自己那疊裡抽 a 行「沒有條款經過」的行與 1 行「有條款經過」的行,各自保留「抽查判錯時這個版本改跑全部」的保護;整批抽查數最多變成 N 倍,方向是多抽、較保守(代價見〈天花板〉)。子程序拿 `--only` 讀同一份帳挑同一批行;各份的行不重疊,彼此寫的帳(以檔與行指紋為鍵)不會改到別份的挑法。
3. **開子程序**([[Systems/規格閘]];現場清單的寫入點在 [[Systems/guard-kill]]):每份一個子程序,開在自己的 session(`start_new_session=True`,跟 `_kill_run` 開測試程序同一個做法),標準輸出與標準錯誤合成一條管線——**這是刻意的行為差異**:平行時原本印到標準錯誤的警告與中斷訊息,全部由主程序轉印到標準輸出(查過沒有程式或 skill 解析 choice-kill 的輸出,也沒有 `--json`);結果檔與現場清單放主程序自己建的暫存資料夾(`tempfile.mkdtemp(prefix="lumos-ckshard-")`),主程序正常收尾時刪掉;強制結束時由 `on_force` 在 `os._exit` 之前用 `shutil.rmtree` 刪(〈範圍〉5);主程序被強殺沒刪到的,由之後的平行呼叫開跑時清舊(下一句)。主程序開跑時順手清超過一天的 `lumos-ckshard-*`:照 `_isolated_worktree_sweep` 的規則(系統暫存資料夾、同前綴、修改時間超過 `_ISOLATED_WT_STALE_SEC`),資料夾裡沒有工作樹,直接刪。
   - **子程序在 `LUMOS_CHOICE_SHARD` 底下多做的事**,其餘照舊:①一進 `cmd_choice_kill` 就在最外層進 `_situation_rule_signals`(延後模式)包住整個呼叫,裝好後印就緒標記——現行要到 `_ChoiceKillRun.run` 才裝,之前(掃描、讀帳、建準備物件)與之後(`_choice_kill_report` 寫 run 那筆)收到 SIGTERM 會照預設直接結束;`_ChoiceKillRun.run` 多一個選用參數 `st`,給了就沿用這個狀態物件(設自己的提示與 `on_first`,設的當下 `st.got` 已經有訊號就立刻叫一次 `on_first`,讓合併快篩與準備物件知道已中斷)、不另裝處理器;進 run 之前已收到訊號 → 停止判斷第一次就停,一條配方都不跑、記 interrupted 的 run、rc 2;寫 run 那筆時收到 → 只記下,那筆照寫。②設 t0 時把 `LUMOS_CHOICE_SHARD_DEADLINE` 換算成自己的 `max_seconds`(截止時間減現在),不用自己前置之後才起算的整段 `--max-seconds`。③run 那筆多帶 `shard`(「k/N」)與 `batch`(批次編號)。④不印「存活與分類」清單、「下一步」、「還有 N 個沒跑」與「統計」行(主程序用整批數字印一次)。⑤每開一支測試程序群組(`_kill_run` 登記 `_KILL_RUN_LIVE` 的同一處)、每建一棵樹(`_isolated_worktree` 登記 `_KILL_WT_LIVE` 的同一處)與它們結束時,追加現場清單。⑥走完最後一步時寫結果檔。不在平行模式的單份呼叫以上都不做,行為不變。
   - **時限**:主程序的截止時間 = 開跑時刻 + `--max-seconds` − `_CHOICE_SHARD_TAIL_SECS`(新常數 30 秒,留給結尾重掃與印合計);做完前置檢查後離截止時間不到 1 秒就不開子程序,照單份「時限到」的說法印「還有 M 個沒跑」、rc 2(傳 0 或負數給子程序會被它的參數檢查擋成 rc 2,訊息不對題)。
4. **同時跑與等待**([[Systems/bound-tests-gate]]):把合約測試閘 `_run_bound_tests` 裡那段「daemon 工作執行緒自己取工作、主流程逐條等每次最多 0.1 秒、出錯不再派新的」抽成一支共用函式,收「工作清單、工作者數、做一件事的函式、出錯時的收尾函式」;合約測試閘傳原本的 `_settle_and_reap`,行為逐字不變。choice-kill 的工作清單是 N 份、工作者數 N,做一件事的函式是:經由 `_BtProcs.launch` 開子程序 → 逐行讀管線、認出就緒標記、其餘加上「[k/N] 」前綴印到主程序的標準輸出(印字共用一把鎖,一行一次寫出)→ 讀到 EOF 後等子程序結束、收它的回傳碼與結果檔。`_BtProcs` 加的東西:
   - 「停止中」旗標(跟 reap 的「收尾中」分開):立了之後 `launch` 不開新的、丟 `_BtStopped`;共用等待函式的工作者接到 `_BtStopped` 時把這份記成「沒開、算中斷」,不往外丟。
   - 立旗標時正在 popen 的那支:開完照常登記,記成「第一段待送」;它就緒時補送第一段 TERM,第一段期限到了還沒就緒就 `_kill_proc_group`(還沒建樹也沒開測試),不走 reap 的 SIGKILL 旗標。立旗標時已開完、還沒就緒的,立刻 `_kill_proc_group`(同〈用詞〉停止流程第一段)。
   - `send(份, 段)` 與每份的停止段數、就緒狀態(見〈用詞〉)。只送給子程序本身(不是程序群組);子程序的測試程序在它自己的群組裡,由子程序自己收,子程序收不了的由第三段照現場清單收。
5. **中斷**([[Systems/guard-kill]] 的訊號處理、[[Systems/規格閘]] 的接法):主程序在 `_situation_rule_signals` 裡等(延後模式,不轉成 KeyboardInterrupt)。第一個訊號的回呼 `on_first` = 停止流程第一段,然後照常等各份結束,第一段不設期限(同單份現行:正在跑的那條配方跑完才停;要更快就再按一次,進第二段)。`_situation_rule_signals` 的狀態物件多一個選用回呼 `on_force`,第二個訊號在 `_situation_rule_force_exit` 收 `_KILL_RUN_LIVE` 之前呼叫一次:主程序在這裡做停止流程第二段與第三段,再用 `shutil.rmtree` 刪掉自己的 `lumos-ckshard-` 暫存資料夾,之後照現行印訊息、`os._exit`。不設 `on_force` 的呼叫端(人裁、單份 choice-kill)行為不變。子程序不登記進主程序的 `_KILL_RUN_LIVE`:強制結束那段若直接收子程序的程序群組,收不到子程序另開 session 的測試程序,也跳過子程序自己的收尾。
6. **出錯**([[Systems/規格閘]]):
   - **某份異常結束**(結果檔不在或讀不懂、或被訊號結束):主程序印一行「第 k 份異常結束(rc=…):其餘各份停在配方之間;這份判完的已記帳、沒判完的下次照挑」,先照那份的現場清單收它留下的測試程序群組與工作樹(停止流程第三段的後半),再對其餘各份做停止流程;第一段期限是離截止時間剩下的秒數、至少 60 秒(子程序自己的總時限到了也會停在配方之間,這是它本來就會停的時刻),過了才進第二段;整次 rc 2。主程序自己已送過中斷訊號後才異常結束的那幾份,算中斷、不印異常那句(現場清單照收)。
   - **開子程序就丟例外**(例:找不到 Python):照合約測試閘「出錯不再派新的、往外丟」:對已開的各份做停止流程、刪暫存資料夾,第一段期限是新常數 `_CHOICE_SHARD_TERM_WAIT`(30 秒;取跟合約測試閘收尾等「還在開」的上限同一個數,意思不同:這裡是等子程序停在配方之間),之後把例外往外丟。
   - **主程序自己丟例外**(含轉印時出錯):收尾同上一條,然後往外丟。
   - 這兩種例外收尾,`lumos-ckshard-` 暫存資料夾都在往外丟之前照刪(放在 finally 裡,跟正常收尾同一處)。
   - **某份的工作樹建不起來**:那份就是一次現行 choice-kill,照現行把那幾個壞法記「跑不出結果:worktree add 失敗」、rc 2;不算異常結束,其餘各份照跑。
7. **輸出與合計**([[Systems/規格閘]]):開跑前印一行「choice-kill:M 個壞法,同時 N 份(設定 P;CPU、記憶體、磁碟上限各 a、b、c),每份一棵隔離工作樹」;各份的逐行輸出加前綴轉印;全部結束後主程序:
   - **補印子程序看不到的行**:子程序帶 `--only`,`_choice_kill_pick` 只看那幾行,所以「不唯一」(nu)、「上次存活且守的測試沒變、這次帶過去」(carried)兩種行不在任何一份;被 `--max-mutants` 截掉的(left)也不在。主程序用自己挑行時拿到的這三樣,照 `_choice_kill_report` 同樣的字面印出——把那兩段印字抽成小函式,單份與主程序共用,不另寫一份字面。
   - **合成回傳碼**:照 `_choice_kill_report` 同一條規則:各份結果檔的 `no_result`、`unrun`、`interrupted`、`wrote_fail` 任一非零,或 nu、left 非空、帶過去的有跑不出結果、掃描有算不出選擇點的檔(unverified)、有份異常結束 → 2;否則各份有存活或帶過去的有存活 → 1;否則 0。每個壞法的判法不變,改的只是整次 rc 由誰合成。
   - 用整批數字印一次「還有 N 個沒跑」(各份 `unrun` 加 left,說明照單份字面、`--max-mutants` 與 `--max-seconds` 帶使用者原給的值)、「統計(N 份合計):殺掉 x、存活 y、跑不出結果 z、沒跑 w、已有有效處置 d 行、整批牆上 s 秒;各份 rc」與「下一步:提交治理帳」各一次。
   - **印「存活與分類」一次**:單份靠 `kr.plan_of` 拿到合批編譯換過的候選,主程序沒有。改成重讀帳算跳過集合(`_choice_skip_read`,各份換候選時記的 invalid 事件就在帳上)、帶這份跳過集合重掃一次,每一行就會落在跟子程序換到的同一個候選,再交 `_choice_kill_survivor_list`。重掃**傳 `only=None`**(不再觸發 `_choice_only_problems`:那支會把這輪用完候選的 `--only` 行判成「跑不了」),走 `_choice_kill_scan` 新加的靜音參數 `quiet=True`(不重印 unverified 警告、不印型錄缺檔提醒;選加參數而不另開入口,掃描只有一支);**重掃回整數(含型錄缺檔回 0)一律不印清單、不改已合成的 rc**。多一次 ast-grep 掃描,約數秒,算在 `_CHOICE_SHARD_TAIL_SECS` 裡。invalid 那筆寫帳失敗的行,清單會顯示換之前的候選——只影響顯示,判定與帳照子程序記的。最後印一行提示「每份留一個 Gradle 背景程序、閒置約 3 小時佔記憶體;要立刻釋放跑 ./gradlew --stop(會停掉同一版 Gradle 的全部背景程序,含 IDE 開的)」,工具不自動停。
8. **帳與統計**([[Systems/規格閘]]):run 那筆新欄位 `shard`(字串)與 `batch`(字串)照既有欄位登記慣例進型別表與 `_gov_row` 白名單。`gov --stats` 選擇點段在交給 `_gov_choice_count_run` 之前,**先把同一個 `batch` 的多筆 run 合成一筆**:`secs` 取最大;`exhausted_n` 加總;`changed`、`mutant_lines`(整個範圍的值,各份相同)只取一次;`ran`、`base_secs`、`cov_secs`、`cov_skipped`、`cov_full`、`cov_selected` 加總;其餘欄位取第一筆(都是各份相同的值,例:`changed`、`tests_sha`)。合成只給 `gov --stats` 用;RETIRE-IF 讀的是原始各份的 run 列、不讀合成後的(它要每份各自的淨秒數)。合成後「choice-kill 呼叫 N 次」那句的 N、各中位數、「沒有可用壞法 N 行(最新一次 run)」都照現行讀法算;沒有 `batch` 的舊帳每筆各算一次。
9. **治理帳單次寫出**([[Systems/reversibility-governance-ledger]]):`_gate_event` 寫版控帳那條分支,從「文字模式 `open(…, "a")` 再 `write`」改成先把整行(含補的換行)編碼成位元組,再用一次 `os.write` 寫到帶 `O_APPEND` 開的檔、核對寫入長度(短寫算寫不進去,同本機帳 `_local_ledger_append` 的判法)。編碼加單次寫出加核長度抽成一支,版控帳與本機帳共用,是寫端的單一路徑、不另開一套;開檔旗標各照現行(本機帳的捷徑與別人的檔那道檢查不搬到版控帳);判斷帳尾有沒有換行的 `_ledger_tail_needs_newline` 照舊。

## 不做

- 不在同一個程序裡開多條執行緒各跑一份:同一個程序內有好幾樣全程序共用的狀態——`contextlib.redirect_stdout` 換的是整個程序共用的標準輸出;訊號處理器只能裝在主執行緒;`_KILL_RUN_LIVE`、`_KILL_WT_LIVE` 是全程序一張表,第一個訊號的回呼照這張表收帶合併標記的程序;另外 `_ChoiceKillRun` 一次呼叫只有一份判定狀態與嘗試次數,各份要共用就得加鎖——上一版 19 條發現多半出在這裡。
- 不共用基準:各份各量(前置量測 59 秒,同時量)。
- 不做動態工作佇列、不做跑到一半依剩餘資源增減份數:`cmd_guard_kill` 一開始就定好配方清單,邊跑邊拿要改它的主迴圈;每個壞法開一棵新樹又踩到既有否決(見〈舊否決比對〉)。
- 不把異常結束那份沒判完的壞法改分給別份:下次呼叫會照常挑到。
- 不往消費專案的 run_cmd 注入 `org.gradle.workers.max` 或 `--no-daemon`:改的是專案自己的建置設定;`--no-daemon` 每個壞法都多付一次 Gradle 啟動。要限每份的工作者數,專案自己寫進 `gradle.properties`。
- 不自動 `./gradlew --stop`(會停到 IDE 的背景程序)。
- `--reach-only` 不平行(只量覆蓋、不跑壞法,另案)。
- Windows 不平行(沒有 `os.killpg`、`start_new_session` 不生效、SIGTERM 是直接結束)。
- 不跨機器分散(cosmic-ray 那種 HTTP 工作者)。
- 跑到一半不監看磁碟與記憶體;開跑前算一次上限。
- 不在帳上自動配對「平行判定」與「單份重跑」:要做就得每批自動多跑單份,另案;假判定由 S14 與 REVISIT 的人工抽查守(見〈天花板〉)。
- 本 repo(沒有 kotlin-junit 平台)不打開這個設定;要不要開由消費專案自己決定。

## 舊否決比對

跑過 `lumos rejections`,跟選擇點、平行、合併、基準、程序有關的逐條按概念比:

- [[Systems/規格閘]] choice-kill 那行的 `[不選:每個壞法一棵工作樹平行跑(論文的做法,本機成本太高)]`:那條否決的是「每個壞法付一次冷編譯」。本案是固定 N 份(這台 2 份),每份一棵樹、依序跑分到的幾十個壞法,冷編譯付 N 次而且同時付;否決理由(冷編譯貴)照樣成立,所以份數設上限、預設關。
- [[Systems/guard-kill]] 的 `[不選:另抽一支共用的殺傷力函式]`:本案不改 `cmd_guard_kill` 的判法;只在 `_kill_run` 與 `_isolated_worktree` 既有的登記處,平行模式下多追加現場清單一行。
- 上一版的 `[不選:每個壞法一棵工作樹(既有否決,冷編譯成本太高,見舊否決比對);開多個 lumos 程序各跑一片(各自寫帳要跨程序鎖、各自量基準、中斷要逐一送訊號);動態工作佇列(cmd_guard_kill 一開始就把配方清單與平台分組定下來,改成邊跑邊拿要動它的主迴圈)]`(出處:合併版快照 `governance/review-reports/選擇點變異加速/r1-snapshot.md` 那條 WHY,不在現行圖譜)——第一項同上一條規格閘那行的處理;第二項**翻案**,逐條對:①帳:沒有跨程序的鎖,多個會談同時追加本來就是日常;本案把版控帳改成整行一次 `os.write` 附加(〈範圍〉9),並用 S19 的真程序同時追加驗;各份寫的行以檔與行指紋為鍵、互不重疊。②基準:量測後才知道基準加合併基準只 59 秒,各份同時量不加牆上時間。③訊號:主程序經由 `_BtProcs` 登記的清單轉送(〈範圍〉4、5)。第三項(動態工作佇列)照舊成立。
- [[Systems/guard-kill]] 的 `[不選:另開一張程序登記表;第一個訊號就收所有測試程序(逐支流程照現在只等一支)]`:子程序登記沿用合約測試閘既有的 `_BtProcs`,不另開表;每份裡的測試程序照舊在那份自己的 `_KILL_RUN_LIVE`,第一個訊號照舊只當場收帶合併標記的那幾支。現場清單是寫給主程序看的檔,不是程序內的第二張表。
- [[Systems/bound-tests-gate]] 的 `[不選:預設就同時跑——消費專案的測試工具可能互搶建置目錄;縮小綁定範圍或因後面跑全套而跳過這道閘——改的是該守什麼或判定語意;ThreadPoolExecutor——工作者不是 daemon,程式結束與 Ctrl-C 都要等已開跑的測試跑完,map 依提交順序取結果讓排在後面的例外晚浮上來;主流程只 join 第一條執行緒——它先收工後變滿速空轉]` 與 `[不選:開程序與登記整段包在同一把鎖——同時跑的開頭會退化成一支一支開]`:除了跟本案無關的「縮小綁定範圍」那句,全部沿用——預設關、自建 daemon 工作執行緒、逐條等、`_BtProcs.launch` 只在計數時拿鎖。
- [[Systems/bound-tests-gate]] 分片的 `[不選:讀表失敗各份自行退回輪流分(各份可能混用兩種分法、聯集出錯)]`:本案由主程序一次分好、用 `--only` 交給各份,各份不自己分。
- [[Projects/選擇點覆蓋快取看內容_計劃]] 的 `[不選:改成只看測試檔內容(正式程式改了、舊覆蓋對不上);開跑前的單支基準先合併跑(量測顯示基準只 56 秒,不是瓶頸;合併跑還會讓逐測試覆蓋分不出是哪一支走過的)]`:同一個「不是瓶頸」的理由,本案不共用基準。
- [[Systems/android-e2e-acceptance]] 的 `[不選:直接 KILL(裝置上的錄製一直錄、驅動變孤兒)]`:照它先送 TERM、等一段再 KILL——子程序自己的測試程序群組與工作樹,活著時只有子程序收得到;子程序死了才由主程序照現場清單收。
- [[Projects/選擇點變異加速第二段_計劃]] 的 `[不選:把預設 --max-seconds 調大(對話裡跑會被工具逾時砍掉)]`:不改總時限;子程序照主程序的絕對截止時間停,主程序另外留 30 秒給收尾。
- [[Projects/選擇點變異常駐切換最小實驗_計劃]] 的 mutant schemata 加常駐否決:本案不碰套壞法的方式。

## 實務隱患

- **開頭同時冷編譯**:兩份開頭同時編譯,CPU 峰值相加約 9.2 核、加背景負載會略超過 10 核,基準量得比單份慢;壞法的逾時上限是「那份自己的基準 × 5、至少 20 秒」,基準變慢上限跟著變寬,不會因此誤判逾時。後面某份編譯時另一份的壞法變慢,仍在 5 倍內。
- **分配不均**:最慢那份決定牆上時間。輪流分讓各份拿到相近數量、挑選順序前段後段都有;合併快篩走得通的壞法快、退回逐支的慢,哪份分到較多慢的事先不知道。手動驗收 S14 記下各份秒數差;差超過三成就回頭考慮依「上次判法」加權分。
- **Gradle 背景程序**:每份一個 Gradle 背景程序(忙的背景程序不能接第二個建置,官方:沒有閒置又相容的就開新的),跑完閒置 3 小時才自己停;收尾印提示(〈範圍〉7)。
- **Gradle 使用者家目錄共用**:官方說依賴快取用檔案鎖,同一台機器上多個 Gradle 程序可以同時用;放在網路磁碟或容器裡的家目錄會鎖逾時——這種環境不要打開平行。各份是不同的專案資料夾,專案層的 `.gradle/` 各一份。
- **容器與限額**:CPU 用 `os.process_cpu_count()`、記憶體在 Linux 先讀 cgroup v2 的 `memory.max`;cgroup v1 或其他限額機制讀不到,會照宿主值算多。在容器裡跑請把 `share_cpus`、`share_mb` 設保守值,或不打開平行。
- **Kotlin 編譯背景程序**:JVM 參數相同時各份共用一個(官方:可被不同 Gradle 背景程序與多個同時的編譯共用);量到的 4874MB 是整機 Java 合計,每份實際用量沒有單獨量過。
- **建置快取**:專案開了 `org.gradle.caching` 時,兩份的乾淨基準輸入相同,後一份可能直接取回前一份的測試結果;結果跟重跑相同,單份時同一份基準也會被後面的呼叫取回,不是新風險。
- **覆蓋續跑快取資料夾共用**:同一個程式內容指紋就是同一個資料夾;每支測試的覆蓋檔用 `_write_bytes_atomic` 原子寫入,兩份同時量同一支只是多量一次,內容相同、後寫的蓋前寫的。
- **治理帳同時追加**:改成整行一次 `os.write` 附加之後,`O_APPEND` 保證每次寫都從當下的檔尾開始,但 POSIX 不保證兩個程序的位元組不交錯(PIPE_BUF 的保證只管管線、不管一般檔);Linux 上實務上常成立,FreeBSD 郵件串則明講 O_APPEND 擋不住交錯(見〈天花板〉),S19 用真程序在本機驗。帳尾換行檢查與寫入之間別份可能插入一行,但每份寫的都是完整的一行(結尾有換行),不會讓檢查看到半行。各份寫的行不重疊。
- **git 工作樹同時建**:各份的工作樹資料夾都叫 `wt`;git 取登記名時用 mkdir 迴圈、撞名就加編號,建立期間在登記資料夾寫 `locked`(內容 initializing)擋同時的 prune。清殘骸:choice-kill 帶臨時配方呼叫 `cmd_guard_kill`,開樹時現行就會清超過一天的 `lumos-kill-*`(`sweep_repo` 在 `recipes_override` 有給時打開);同時開的兄弟份那時只建了幾秒,不會被清。走筆記配方的 guard kill 不清。平行不新增清掃,只多清自己的 `lumos-ckshard-*`。
- **主程序被 SIGKILL**(收不到訊號,例:工具強殺):子程序在自己的 session、不會跟著死;下一次印字時管線已斷,Python 丟 BrokenPipeError,走例外收尾(工作樹在 `_isolated_worktree` 的 finally 收);那時測試已跑完(印字只在判定之後),不留測試程序。已判完的帳照記。`lumos-ckshard-` 暫存資料夾留下,一天後下一次平行呼叫開跑時清。
- **子程序被 SIGKILL 或當掉**:它自己的收尾不會跑,另開 session 的測試程序與工作樹由主程序照現場清單收(〈範圍〉6);現場清單最後一行寫到一半就被殺的,那一項讀不懂就略過,最多留一個測試程序群組或一棵樹給下次清殘骸。
- **磁碟**:每份一棵工作樹加建置資料夾;開跑前用暫定每份 4GB 算上限,沒有實量(見 REVISIT 與 S14)。跑到一半磁碟滿,編譯任務失敗會判「壞法編不過」(跑不出結果),不會判殺掉;測試行程寫檔失敗而紅的,`_kill_attribute` 要在輸出裡對到那支測試的失敗才算殺掉,仍可能誤判——這是單份也有的風險,多份只是放大機率。
- **共用的外部資源**:同一台機器上兩份的測試若都去開同一個本機埠或寫同一個家目錄檔,會互相干擾(Stryker 文件明講沙盒不隔離這種資源、要用工作者編號分開)。子程序的環境帶 `LUMOS_CHOICE_SHARD`,但經 Gradle 背景程序開的測試行程拿不拿得到,看專案的測試設定;本案不保證。專案的測試有這類共用資源時不要打開平行。
- **輸出交錯**:各份的行交錯出現,每行有「[k/N] 」前綴、一行一次寫出,不會半行混在一起;同一份內的順序不變。平行時標準錯誤併進標準輸出,用 `2>` 分流的呼叫端看不到分開的警告。
- 已排除:金流:只在本機跑測試,不碰任何付款或扣款
- 已排除:對外送出:不連網、不寄送,子程序只在本機開
- 已排除:不可逆:只多開子程序與隔離工作樹,各自收尾刪掉;設定改回 1 就回到單份
- **守衛面(碰到)**:choice-kill 的判定是推送前那一道讀的紀錄。每個壞法的判法不變(每份就是現行單份路徑),改的是誰去跑、何時跑,以及整次回傳碼改由主程序照單份同一條規則合成(〈範圍〉7);最壞情況是同時跑造成的干擾讓測試紅、壞法被誤判殺掉,讓一個沒守住的選擇點通過推送閘——帳上讀不出這種錯,只靠 S4 的平行對單份比對(假執行器)、S14 與 REVISIT 的人工抽查重跑守。
- **併發**:多個程序、各寫不重疊的帳;不支援兩個主程序同時對同一個 repo 跑平行(兩邊會挑到同一批行、各記一筆,下次以最新一筆為準,不壞帳但白跑;單份時也是如此)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 份數用整數旋鈕、建議值介於 1 與 CPU 數之間 | PIT FAQ:多開執行緒加速,最佳值通常介於 1 與 CPU 數 | https://pitest.org/faq/ |
| 每份是一個程序、不是執行緒;沙盒不隔離共用外部資源、工作者帶編號環境變數 | Stryker 平行工作者文件:用 `--concurrency` 開工作者程序;沙盒不隔離測試執行器;`STRYKER_MUTATOR_WORKER` | https://stryker-mutator.io/docs/stryker-js/parallel-workers/ |
| 每份要有自己一份程式碼(隔離工作樹) | cosmic-ray 分散式教學:每個工作者有自己一份受測程式碼,共用一份會讓壞法互相干擾 | https://cosmic-ray.readthedocs.io/en/stable/tutorials/distributed/index.html |
| 隔離沒有 fork 的平台另作處理 | mutmut:fork 隔離只在 POSIX,Windows 每個壞法開新 Python 程序 | https://github.com/boxed/mutmut |
| 每份一個 Gradle 背景程序、閒置 3 小時、`--stop` 停同版全部 | Gradle Daemon 文件:沒有閒置相容的就開新的;閒置 3 小時停;`--stop` 停同一版的全部背景程序 | https://docs.gradle.org/current/userguide/gradle_daemon.html |
| 共用 Gradle 使用者家目錄可同時建置(網路磁碟、容器除外) | Gradle 依賴快取文件:檔案鎖讓多個 Gradle 程序可同時使用,前提是程序間能溝通 | https://docs.gradle.org/current/userguide/dependency_caching.html |
| 不注入 `org.gradle.workers.max` | Gradle 建置環境文件:預設等於 CPU 數,寫在專案的 gradle.properties | https://docs.gradle.org/8.2/userguide/build_environment.html |
| Kotlin 編譯背景程序跨建置共用 | Kotlin 編譯與快取文件:預設策略可被不同 Gradle 背景程序與多個同時的編譯共用,JVM 參數不同才另開 | https://kotlinlang.org/docs/gradle-compilation-and-caches.html |
| git 工作樹同時建不撞 | git worktree 文件與 `--lock` 那次改動:add 建立期間持有鎖、寫 initializing 擋 prune | https://git-scm.com/docs/git-worktree 、https://code.googlesource.com/git/+/e31159746e30a24d7064bf30491ccd73444eb00a%5E1..e31159746e30a24d7064bf30491ccd73444eb00a/ |
| 同時寫帳:整行一次 write 附加,POSIX 不保證不交錯 | nullprogram〈Appending to a File from Multiple Processes〉:O_APPEND 讓每次寫從檔尾開始,但兩個程序的位元組「不一定連續」,PIPE_BUF 不適用一般檔、只是在 Linux 上常常成立;FreeBSD 郵件串:O_APPEND 擋不住兩個寫者交錯 | https://nullprogram.com/blog/2016/08/03/ 、https://lists.freebsd.org/pipermail/freebsd-questions/2021-June/294206.html |
| 先 TERM、確認程序還活著再升級 | procman 關機流程與 GitLab runner 停止流程:先送 TERM、等寬限期、確認還活著才升級強制 | https://docs.rs/crate/procman/0.23.1/source/docs/src/shutdown.md 、https://gitlab.com/gitlab-org/gitlab-runner/-/work_items/3376 |
| CPU 上限用行程可用的核數 | Python 文件 `os.process_cpu_count()`:回傳呼叫的執行緒可用的 CPU 數(看得到親和性限制) | https://docs.python.org/3/library/os.html#os.process_cpu_count |
| 容器記憶體限額先讀 cgroup v2 `memory.max` | Linux 核心 cgroup v2 文件:`memory.max` 是記憶體用量的硬上限,沒設限時是 `max` | https://docs.kernel.org/admin-guide/cgroup-v2.html |
| 份數上限、每份估計、預期加速 | 單份 CPU 平均 105%、峰值 458%、整機 Java 合計記憶體峰值 4874MB、整批 4574 秒中前置 93 秒 | [[Verification/2026-12-03_選擇點平行前置量測]] |
| 旋鈕、等待、程序登記形狀 | 合約測試閘同時跑:`bound_tests.parallel`、daemon 工作執行緒、`_BtProcs` | [[Projects/合約測試閘並行執行_計劃]]、[[Systems/bound-tests-gate]] |
| 先送 TERM、等一段再 KILL | 子程序自己的子程序群組只有它收得到 | [[Systems/android-e2e-acceptance]] |
| 分配不均是真的會發生 | 本 repo CI 照名字輪流分片,各台 6.1–14.3 分不等 | [[Systems/bound-tests-gate]] |
| 平行要等量測、拆出另開 | 使用者 2026-11-23 裁定兩個都做、平行拆開另開;「先量現況再設計」 | 使用者 2026-12-03:「先量現況再設計」 |
| 上一版的 19 條發現 | 第一輪設計審各席報告與收貨紀錄 | `governance/review-reports/選擇點變異加速/r1-intake.md` |

## 驗收條款

- [S1] 當 `.lumos/config.json` 的 `choice_kill.parallel` 沒寫、為 1、0、負數、布林、小數、字串或大於 16 時,choice-kill 應 只開一份(走現行單份路徑);當它是不合法的值時 應 在標準錯誤印一行提醒、同一個值同一個程序只印一次;`share_cpus`、`share_mb` 不是正整數而 `parallel` ≥ 2 時 應 照預設算並提醒一行;合約測試閘的 `bound_tests.parallel` 在同一組值下的份數與提醒 應 跟改動前逐字相同,`_bound_tests_parallel(repo_root)` 單參數呼叫 應 照舊可用;兩個區塊寫了同一個錯值時 應 各提醒一次、各自點名自己的區塊 [test:t_choice_kill_parallel_config_values] [scope:1]
- [S2] 當份數純函式收到設定 3、壞法 7、10 核、32768MB、磁碟足夠、每份 5 核 5000MB 時,它 應 回 2 份並說明 CPU 是瓶頸;16 核時 應 回 3;16384MB 時 應 回 1;8192MB 時 應 回 1 而不是 0;壞法 1 個時 應 回 1;記憶體讀不到或在 Windows 時 應 回 1 並給出原因;讀資源那支在 cgroup `memory.max` 是 8589934592 時 應 回 8192MB、是 `max` 時 應 回宿主值 [test:t_choice_kill_shares_cap] [scope:1]
- [S3] 當 7 行要分給 3 份、使用者給 `--cov-audit 2` 時,分配 應 照挑出順序輪流(第 1、4、7 行給第 1 份,第 2、5 行給第 2 份,第 3、6 行給第 3 份),每行恰好一次,三份子程序指令 應 都帶 `--cov-audit 2`、每行一個 `--only=<檔>:<行>`,其餘旗標照〈用詞〉的沿用與替換;使用者原給的 `--only` 行 應 不出現在子程序指令裡 [test:t_choice_kill_shard_slices] [scope:2]
- [S4] 當讀資源那支被換成固定回 10 核、32768MB、磁碟足夠,同一組 6 個壞法分別以 `parallel` 1 與 2 跑時,兩次每個壞法的判定與殺掉它的測試 應 相同;平行那次治理帳 應 恰好有 6 筆 choice-kill 判定(行指紋不重複)與 2 筆 run(`shard` 是 1/2 與 2/2、`batch` 相同),執行紀錄 應 有兩個不同的隔離工作樹路徑且時間重疊,結束後 應 沒有留下工作樹、測試程序與 `lumos-ckshard-` 資料夾;另案帳上這個版本有一筆覆蓋抽查判錯時,兩次 應 都改跑全部守的測試、判定相同 [test:t_choice_kill_parallel_matches_single] [scope:3]
- [S5] 當子程序的環境已帶 `LUMOS_CHOICE_SHARD`、而設定 `parallel` 是 4 時,它 應 走單份路徑、不再開任何子程序 [test:t_choice_kill_shard_no_recursion] [scope:3]
- [S6] 當平行跑完時,每份的每一行輸出 應 帶「[k/N] 」前綴出現在主程序的標準輸出,含子程序結束前印的最後一行,就緒標記 應 不出現;「存活與分類」清單、「下一步」與「統計」行 應 各只出現一次而且不帶前綴;統計行的殺掉、存活、跑不出結果數 應 等於各份結果檔相加,而且帶整批牆上秒數 [test:t_choice_kill_parallel_output_relay] [scope:7]
- [S7] 當平行跑到一半主程序收到第一個 SIGINT(另一案 SIGTERM)時,每份 應 恰好收到一個轉送的 SIGTERM、不再開始新的壞法、判完的照記、各記一筆 interrupted 的 run;同一時刻另有一份異常結束時,其餘各份 應 仍只收到一個 SIGTERM;主程序 應 rc 2,結束後 應 沒有留下工作樹與測試程序 [test:t_choice_kill_parallel_interrupt] [scope:5]
- [S8] 當主程序接連收到兩個訊號時,每份 應 收到第二個 SIGTERM 並收掉自己的測試程序群組,子程序印的留下工作樹路徑 應 出現在主程序輸出裡,主程序 應 在 15 秒內以 rc 2 結束、不留測試程序、`lumos-ckshard-` 資料夾 應 已刪;第一段開始時已開完、還沒印就緒標記的份 應 不收到 SIGTERM、立刻被收掉程序群組;不設 `on_force` 的人裁 `situation-rule` 強制結束行為 應 不變 [test:t_choice_kill_parallel_interrupt] [scope:5]
- [S9] 當第 2 份子程序跑到一半被 SIGKILL(另一案在記完一個壞法後丟未處理的例外;另一案結果檔的 `killed` 是字串)時,主程序 應 印「第 2 份異常結束」、照第 2 份的現場清單收掉它的測試程序群組與工作樹、對第 1 份送一次 SIGTERM、等它正常結束(第 1 份故意不停時,過了第一段期限 應 再送第二個 SIGTERM),第 1 份判完的 應 有帳,第 2 份已記的帳 應 留著、沒判完的 應 沒有任何紀錄(不補缺結果),整次 rc 2,結束後 應 沒有殘留的工作樹與測試程序 [test:t_choice_kill_parallel_shard_crash] [scope:6]
- [S10] 當開第 2 份子程序就丟例外時,主程序 應 對已開的第 1 份做停止流程、例外 應 往外丟,結束後 應 沒有孤兒程序;當停止中旗標立起時才要開的那份,工作者 應 記成沒開、算中斷而不往外丟;當某份的工作樹建不起來時,那份的壞法 應 照現行記跑不出結果、其他份 應 照跑完 [test:t_choice_kill_parallel_launch_error] [scope:6]
- [S11] 當合約測試閘的同時跑改用抽出的共用等待函式後,原有的同時跑條款(結果與循序相同、出錯馬上停、中斷不再派新的、等待不空轉、中斷收程序、開得慢的也收掉、設定值、收尾期限不重算、本 repo 設定合法) 應 照綠 [test:t_bound_tests_parallel_matches_sequential] [test:t_bound_tests_parallel_error_stops_fast] [test:t_bound_tests_parallel_interrupt_stops_dispatch] [test:t_bound_tests_parallel_wait_is_quiet] [test:t_bound_tests_parallel_interrupt_reaps] [test:t_bound_tests_parallel_slow_spawn_reaped] [test:t_bound_tests_parallel_config_values] [test:t_bound_tests_reap_deadline_not_reset] [test:t_bound_tests_parallel_repo_config_valid] [scope:4]
- [S12] 當治理帳有同一個 `batch` 的兩筆 run(secs 300 與 420、`exhausted_n` 1 與 2、`changed` 都是 40)和一筆沒有 `batch` 的 run(secs 900、`changed` 20)時,`gov --stats` 選擇點段 應 印「choice-kill 呼叫 2 次」、耗時中位數 660 秒、改動行中位數 30(40 只算一次)、同批是最新一次時「沒有可用壞法」應 是 3;同批兩筆 `cov_skipped` 5 與 7 時合成後 應 是 12、`ran` 3 與 4 合成後 應 是 7 [test:t_gov_choice_stats_batch] [scope:8]
- [S13] 當專案設定沒有 `choice_kill` 區塊、或 `parallel` 是 1 而另帶不合法的 `share_cpus` 時,choice-kill 的輸出(不多任何一行)、治理帳欄位(run 那筆不出現 `shard`、`batch`)與子程序數 應 跟改動前相同 [test:t_choice_kill_parallel_default_off] [scope:1]
- [S14] 當在實驗專案設 `choice_kill.parallel: 2` 重跑批 4b 那批壞法時,整批牆上秒數 應 不超過 2680 秒 × 1.2(照壞法數比例換算);並記下各份秒數、整機記憶體峰值與有沒有換頁、一份工作樹加建置資料夾的磁碟用量,跟〈為什麼〉的預期表對照;抽 10 個壞法另用單份重跑,判定 應 相同 [manual:在 Android 實驗專案跑 lumos choice-kill(設定 parallel 2),期間每 5 秒記 ps 的 Java 記憶體與 vm_stat 換頁,收尾 du 一份工作樹;讀治理帳同批 run 的 secs、ran,抽 10 行 --only 單份重跑逐筆比對,寫成 Verification] [scope:1]
- [S15] 當平行跑的範圍裡有 1 行不唯一、1 行上次存活而守的測試沒變、`--max-mutants` 截掉 1 個,兩份都 rc 0 時,主程序 應 照單份的字面各印一行、整次 rc 2;只有帶過去的存活、其餘乾淨時 應 rc 1;兩份都 rc 0 而且沒有這三種行時 應 rc 0 [test:t_choice_kill_parallel_rc_merge] [scope:7]
- [S16] 當子程序在掃描中(還沒進 `_ChoiceKillRun.run`)收到 SIGTERM 時,它 應 不跑任何配方、記一筆 interrupted 的 run、rc 2;當它在 `_choice_kill_report` 寫 run 那筆前收到 SIGTERM 時,run 那筆 應 照記、程序正常結束並寫出結果檔 [test:t_choice_kill_shard_early_signal] [scope:3]
- [S17] 當主程序做完前置檢查時離截止時間(`--max-seconds` 扣掉 30 秒)不到 1 秒,它 應 不開任何子程序、印「還有 M 個沒跑」、rc 2;當子程序拿到的截止時間比自己前置做完的時刻早 10 秒時,它 應 不跑任何配方 [test:t_choice_kill_parallel_no_time_left] [scope:3]
- [S18] 當第 1 份裡有一行在合批編譯時換到第二個候選、換後判存活時,主程序最後印的「存活與分類」那一行 應 顯示換後的壞法,跟單份跑同一批時印的相同;當使用者給的 `--only` 行在這輪把候選用完時,平行與單份的 rc 應 相同,而且主程序 應 不印「--only 有 1 行跑不了」 [test:t_choice_kill_parallel_survivor_swapped] [scope:7]
- [S19] 當 3 個真程序同時對同一份治理帳各追加 300 行(其中每程序各 20 行長 4000 位元組、各 10 行長 9000 位元組)時,讀回的帳 應 恰好有 900 行、每行都能解析成 JSON、內容與寫入的逐行相同 [test:t_gate_event_concurrent_append] [scope:9]
- [S20] 當兩份裡只有第 2 份的抽查判錯時,只有第 2 份 應 在這個版本改跑全部守的測試,第 1 份 應 照依覆蓋選的子集跑 [test:t_choice_kill_parallel_audit_per_shard] [scope:2]
- [S21] 當結尾重掃遇到一支算不出選擇點的檔時,主程序 應 不再印那支檔的 unverified 警告;當重掃回整數(另案型錄缺檔回 0、另案回 2)時,主程序 應 不印「存活與分類」、整次 rc 應 等於重掃前已合成的值 [test:t_choice_kill_parallel_tail_rescan_quiet] [scope:7]
- [S22] 當系統暫存資料夾裡有一個修改時間 25 小時前的 `lumos-ckshard-` 資料夾與一個 1 小時前的時,平行開跑後 應 只剩 1 小時前那個(加上這次自己建的) [test:t_choice_kill_parallel_sweep_stale] [scope:3]
- [S23] 當子程序在平行模式開一支測試、建一棵樹、跑完收掉時,現場清單 應 依序有 `wt`、`pg`、`pg_end`、`wt_end` 四種行;當現場清單有 pg 100(有 pg_end)、pg 200(沒有 pg_end)與最後一行只寫一半時,主程序 應 只對 200 收程序群組、略過寫一半那行而不丟例外 [test:t_choice_kill_parallel_live_list] [scope:6]
- [S24] 當子程序收到第二個 SIGTERM、印完留下的工作樹路徑就立刻 `os._exit` 時,那行路徑 應 出現在主程序的輸出裡(第二段等到轉印讀到 EOF 才結束) [test:t_choice_kill_parallel_force_waits_eof] [scope:5]
- [S25] 當壞法 7、`--max-mutants 2`、設定 4、資源充足時,開的份數 應 是 2;當磁碟剩餘空間是 `_CHOICE_SHARD_DISK_MB` 的 1.5 倍時,份數 應 是 1 而且原因點名磁碟;當設定是 1 時,`_choice_shard_resources` 應 一次都沒被呼叫 [test:t_choice_kill_parallel_shares_inputs] [scope:1]
- [S26] 當某份的結果檔少了 `unrun`(另案 `killed` 是 -1、另案 `interrupted` 是 0)時,主程序 應 把那份當異常結束、印「第 k 份異常結束」、整次 rc 2 [test:t_choice_kill_parallel_result_file_validity] [scope:6]
- [S27] 當使用者給的 `--only` 有 5 行、`--max-mutants 3`、平行 2 份時,主程序 應 照單份的字面在標準錯誤印「截掉 2 個」那行警告一次,子程序 應 不再各印一次 [test:t_choice_kill_parallel_truncation_warning] [scope:2]
- [S28] 當寫治理帳那次 `os.write` 只寫出一部分(寫入長度小於整行長度)時,`_gate_event` 應 回寫不進去(False),呼叫端 應 照現行印寫不進去的提醒 [test:t_choice_kill_parallel_ledger_short_write] [scope:9]
- [S29] 當子程序在平行模式啟動時,就緒標記 應 在 `_situation_rule_signals` 裝好 SIGTERM 處理器之後才印(印的當下 `signal.getsignal(SIGTERM)` 已不是預設) [test:t_choice_kill_parallel_ready_after_handler] [scope:3]
- [S30] 當主程序在時刻 T 開跑、`--max-seconds 600` 時,傳給子程序的 `LUMOS_CHOICE_SHARD_DEADLINE` 應 是 T + 600 − 30(容許 1 秒誤差) [test:t_choice_kill_parallel_deadline_env] [scope:3]
- [S31] 當停止中旗標立起時有一份正在 popen,它開完 應 被登記、不立刻被收;它之後印就緒標記時 應 收到一個補送的 SIGTERM;另案它到第一段期限都沒就緒時 應 被收掉程序群組、不收到 SIGTERM [test:t_choice_kill_parallel_popen_during_stop] [scope:4]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | parallel 沒寫、1、0、-2、true、2.0、"2"、17;另案 parallel 2 而 share_cpus 0、share_mb "x";另案同組值給 bound_tests.parallel;另案兩個區塊都寫 "4" | 一份;不合法值各印一行提醒、同值只一次;每份估計照預設並提醒;合約測試閘份數與提醒逐字不變、`_bound_tests_parallel(root)` 單參數可呼叫;兩區塊各提醒一次;choice_kill 那句含 `choice_kill.parallel`、bound_tests 那句含 `bound_tests.parallel` | [[Projects/合約測試閘並行執行_計劃]] S2 的同一組值 |
| S2 | (3, 7, 10, 32768, 足夠, 5, 5000);16 核;16384MB;8192MB;壞法 1;記憶體 None;os.name nt;memory.max 8589934592;memory.max max | 2(CPU);3;1;1;1;1 附原因;1 附原因;8192MB;宿主值 | 量測:峰值 458%、4874MB;本計劃〈為什麼〉 |
| S3 | 7 行、3 份、--cov-audit 2、使用者另給 --only | [1,4,7]、[2,5]、[3,6];三份都帶 --cov-audit 2;每行一個 --only=;使用者原 --only 不出現 | 本計劃〈範圍〉2;〈用詞〉子程序 |
| S4 | 讀資源固定 10 核、32768MB;6 個壞法、假執行器,parallel 1 對 2;另案帳上有覆蓋抽查判錯 | 判定與殺掉的測試逐筆相同;判定 6 筆;run 2 筆 shard 1/2、2/2 同 batch;兩個工作樹時間重疊;無殘留含 lumos-ckshard-;另案兩次都跑全部、判定相同 | 本計劃第一條 WHY |
| S5 | LUMOS_CHOICE_SHARD=1/2:abc、parallel 4 | 單份路徑,子程序數 0 | 本計劃〈範圍〉1 防遞迴 |
| S6 | 2 份,子程序最後一行印完立刻結束 | 每行帶 [k/N];最後一行在;無就緒標記;存活清單、下一步、統計各一次無前綴;統計等於結果檔相加且帶整批秒數 | 本計劃〈範圍〉7 |
| S7 | 2 份跑到一半送 SIGINT;另案 SIGTERM;另案同時一份異常結束 | 每份收 1 個 SIGTERM;判完的有帳;各一筆 interrupted run;同時異常時其餘仍只收 1 個;rc 2;無殘留 | [[Systems/guard-kill]] 兩段式訊號 WHY;本計劃〈用詞〉停止段數 |
| S8 | 連送兩個訊號;另案一份還沒就緒;另案人裁 situation-rule 連送兩個 | 每份收第二個 SIGTERM;輸出含工作樹路徑;15 秒內 rc 2;lumos-ckshard- 已刪;已開完沒就緒的不收 TERM、群組立刻被收;人裁照舊 | [[Systems/android-e2e-acceptance]] 先 TERM 後 KILL;procman 關機流程 |
| S9 | 第 2 份被 SIGKILL;另案記完一個壞法後丟例外;另案結果檔 killed 是字串;另案第 1 份不理第一個 SIGTERM | 印第 2 份異常結束;第 2 份的測試群組與樹被收;第 1 份收 1 個 SIGTERM 後正常結束有帳;第 2 份已記留著、沒判完無紀錄;rc 2;無殘留;最後一案過期限後收到第二個 SIGTERM | 本計劃〈用詞〉結果檔、現場清單;〈範圍〉6 |
| S10 | 開第 2 份時 Popen 丟例外;另案停止中才要開第 2 份;另案第 2 份 worktree add 失敗 | 第 1 份被停止、例外往外丟、無孤兒;另案記成沒開算中斷、不往外丟;另案第 2 份記跑不出結果、第 1 份照跑完 | [[Projects/合約測試閘並行執行_計劃]] S5;本計劃〈範圍〉4 |
| S11 | 合約測試閘既有九支同時跑相關測試 | 照綠 | [[Projects/合約測試閘並行執行_計劃]] S1–S7 |
| S12 | 同 batch 兩筆 run:secs 300、420,exhausted_n 1、2,changed 40、40,cov_skipped 5、7,ran 3、4;無 batch 一筆 secs 900、changed 20 | 呼叫 2 次;耗時中位數 660;改動行中位數 30;沒有可用壞法 3;cov_skipped 合成 12、ran 合成 7 | 本計劃〈範圍〉8 合成規則 |
| S13 | 設定沒有 choice_kill 區塊;另案 parallel 1、share_cpus "x" | 輸出不多一行、帳欄位、子程序數與改動前相同 | 使用者 2026-11-23 裁「預設不改現行為」 |
| S14 | 實驗專案批 4b、parallel 2 | 整批秒數 ≤ 2680 × 1.2 = 3216 秒(照壞法數比例換算);記下記憶體、換頁、磁碟;10 個抽查判定相同 | [[Verification/2026-12-03_選擇點平行前置量測]];本計劃預期表 |
| S15 | 1 行不唯一、1 行帶過去存活、截掉 1 個、兩份 rc 0;另案只有帶過去存活;另案都沒有 | 三種行各印一行、rc 2;rc 1;rc 0 | `_choice_kill_report` 的 rc 規則 |
| S16 | 子程序掃描中收到 SIGTERM;另案寫 run 那筆前收到 | 不跑配方、interrupted 的 run、rc 2;另案 run 照記、有結果檔 | 本計劃〈範圍〉3 |
| S17 | 前置檢查後離截止時間不到 1 秒;另案子程序截止時間比前置做完早 10 秒 | 不開子程序;印還有 M 個沒跑;rc 2;另案不跑配方 | 本計劃〈範圍〉3 時限 |
| S18 | 第 1 份有一行換到第二個候選、判存活;另案 --only 的行這輪用完候選 | 存活清單那行是換後的壞法,跟單份相同;另案平行與單份 rc 相同、不印跑不了 | 本計劃〈範圍〉7 重掃 |
| S19 | 3 個程序各追加 300 行,各含 20 行 4000 位元組、10 行 9000 位元組 | 900 行全在、每行可解析、內容逐行相同 | 本計劃〈範圍〉9;nullprogram 附加寫入文 |
| S20 | 兩份,只有第 2 份抽查判錯 | 第 2 份改跑全部;第 1 份照子集 | 本計劃〈範圍〉2 每份各自抽 |
| S21 | 重掃遇到算不出的檔;另案重掃回 0;另案回 2 | 不重印 unverified;不印存活清單;rc 等於重掃前合成值 | 本計劃〈範圍〉7 重掃 |
| S22 | lumos-ckshard- 資料夾 25 小時前一個、1 小時前一個 | 只刪 25 小時前那個 | `_isolated_worktree_sweep` 規則、`_ISOLATED_WT_STALE_SEC` |
| S23 | 子程序開一支測試、建一棵樹、跑完;另案清單 pg 100 有結束、pg 200 沒結束、末行寫一半 | 四種行依序 wt、pg、pg_end、wt_end;只收 200、略過半行不丟例外 | 本計劃〈用詞〉現場清單 |
| S24 | 子程序印完工作樹路徑立刻 os._exit | 路徑出現在主程序輸出 | 本計劃〈用詞〉停止流程第二段 |
| S25 | 壞法 7、--max-mutants 2、設定 4;另案磁碟 1.5 × `_CHOICE_SHARD_DISK_MB`;另案設定 1 | 2 份;1 份、原因點名磁碟;讀資源呼叫 0 次 | 本計劃〈範圍〉1 |
| S26 | 結果檔缺 unrun;另案 killed -1;另案 interrupted 0 | 三案都當異常結束、rc 2 | 本計劃〈用詞〉結果檔讀得懂 |
| S27 | 使用者 --only 5 行、--max-mutants 3、2 份 | 標準錯誤印「截掉 2 個」一次;子程序不印 | `_choice_kill_add_todo` 字面;本計劃〈範圍〉2 |
| S28 | os.write 寫出長度小於整行 | 回 False、印寫不進去 | `_local_ledger_append` 核長度判法;本計劃〈範圍〉9 |
| S29 | 子程序平行模式啟動 | 印就緒標記時 SIGTERM 處理器已不是預設 | 本計劃〈用詞〉就緒標記 |
| S30 | 開跑時刻 T、--max-seconds 600 | DEADLINE = T + 570(±1 秒) | 本計劃〈範圍〉3 時限 |
| S31 | 停止中時一份正在 popen;之後就緒;另案到期限都沒就緒 | 開完登記不收;就緒時收 1 個 SIGTERM;另案群組被收、沒收到 SIGTERM | 本計劃〈範圍〉4 |

## 回退

- 先關不還原:專案設定拿掉 `choice_kill` 區塊或把 `parallel` 改成 1,行為回到單份(S13 守)。這個設定在消費專案、不在本 repo,改它不動本 repo 的代碼審留痕。
- 還原程式:功能壓成一個提交,單一提交還原即可。`shard`、`batch` 是新欄位,還原後的讀者不認得就忽略;`gov --stats` 的批次合成跟著還原,已寫進帳的平行 run 會逐筆各算:呼叫次數偏多,同批的耗時、`exhausted_n`(只剩最後一份的值)、`changed` 中位數(重複計)、`cov_*` 也各算各的——統計會失真,但帳本身不會壞、不會讓任何指令出錯。
- 合約測試閘那段抽出共用等待函式若出問題,可以單獨還原那一段(S11 是它的守衛),choice-kill 的平行要跟著關。
- 治理帳單次寫出(〈範圍〉9)可以單獨還原回文字模式寫;帳的格式不變,新舊寫法寫出的行一樣。

## 天花板

- 加速上限受最慢那一份與前置 93 秒限制;份數上限受每份 CPU 峰值限制,這台是 2;2 份開頭同時編譯時會略超過整機核數。
- 每份估計(5 核、5000MB)與預期表都來自一個專案、12 個壞法的單份量測,沒有實跑過平行;4874MB 是整機所有 Java 程序的合計,每份用量沒有單獨量過;磁碟每份 4GB 沒有量過。S14 是第一次實量。
- 同時跑能不能保證判定跟單份相同,取決於專案測試會不會共用外部資源;工具不檢查這件事。**假判定在帳上讀不出來**(帳上沒有欄位把平行判定跟單份重跑配對),最危險的方向——干擾讓測試紅、壞法被誤判殺掉——也不會被任何機制自動重跑;只靠 S14 那一次抽查與 REVISIT 的人工抽查守,所以不放進 RETIRE-IF。
- 主程序被強殺時,子程序要到下一次印字才發現,這段期間它仍在跑一個壞法。
- 多份同時寫治理帳不交錯:POSIX 對一般檔的附加寫沒有正式的原子保證,PIPE_BUF 的保證只適用管線;Linux 上實務上常成立(nullprogram);FreeBSD 郵件串說 O_APPEND 只保證從檔尾寫、擋不住兩個寫者交錯;macOS 沒查到文件。所以這是實測撐的、不是規格撐的:S19 在本機驗,換平台或換檔案系統(網路磁碟)要重驗。
- 抽查每份各抽 a 行加 1 行條款行,整批最多抽 N 倍;每支抽到的行要跑全部守的測試,N 份時抽查的額外耗時也最多 N 倍。
- 現場清單在子程序被殺的那一刻寫到一半時,那一項讀不懂就略過,最多漏收一個測試程序群組或一棵樹。

REVISIT:2027-02-28 照 S14 在實驗專案量到的數字改 `share_cpus`、`share_mb` 的預設值、磁碟每份 4GB 暫定值與記憶體取一半的比例,並把〈為什麼〉的預期表改成實測值;各份秒數差超過三成就評估依上次判法加權分配;抽 10 個平行判殺掉的壞法用單份重跑,有任何一個判定不同就把專案設定改回 1

## 前一版發現的處置

上一版是拆開前的合併版快照(同一程序多執行緒、共用基準表、`--jobs`);卷證在 `governance/review-reports/選擇點變異加速/`。代號是第一輪各席的發現編號:rs=資源席、i=整合席、a=架構對齊席、b=邊界席、c=正確性席、rb=回滾席,原文在同資料夾的 `r1-<席>-sonnet.md`,收貨分組在 `r1-intake.md`。

- rs1:主程序沒有判定迴圈,只轉印與等待;主程序任何例外走〈範圍〉6 的停止流程再往外丟,每份活著時的測試程序群組與工作樹由那份自己的現行收尾收,死掉的由主程序照現場清單收(S9、S10)。
- rs2:不再適用——工作樹建不起來時那份照現行記「跑不出結果」、rc 2,本來就不是「那份當掉」;其他份照跑(S10 第三案)。
- rs3:不再適用——沒有「先等第一份量好基準」;各份同時開跑、各量各的,中斷時各份照自己的第一個訊號處理。
- rs6:不再適用——不再比對登記中的路徑;choice-kill 開樹時現行的清殘骸只清超過一天的,同時開的兄弟份那時只建了幾秒。
- rs7:主程序不判定;每份的讀取執行緒讀到 EOF 才結束、主程序等全部讀取執行緒結束才印合計,最後一行不會漏(S6)。
- rs8:記憶體上限改用實體(或 cgroup 限額)記憶體的一半,另加 CPU 峰值上限與磁碟剩餘空間上限;不看可用記憶體的理由寫在第二條 WHY;磁碟每份暫定值由 S14 實量、REVISIT 改。
- i6:不再適用——每份自己量基準,基準含那份的冷編譯,逾時照現行「基準 × 5、至少 20 秒」。
- i8:改用 `_BtProcs` 開子程序(正在開的有計數、停止中旗標下開完登記後補送第一段);每份裡的測試程序照舊登記在那份自己的 `_KILL_RUN_LIVE`,另外追加現場清單給主程序收。
- i9:份數上限寫成純函式,測試直接給 32GB、16GB、8GB 的數字(S2);整合測試換掉讀資源那支、固定回 10 核 32GB,真開 2 份(S4);每份估計只收正整數,其他照預設並提醒(S1)。
- i12:不再適用——沒有共用基準表;各份的基準輸出遮的是各份自己的工作樹路徑。
- a3:旋鈕改成 `.lumos/config.json` 的 `choice_kill.parallel`,跟 `bound_tests.parallel` 同一支解析、同一個範圍(2–16)、同一個不合法處理(當 1、提醒一行);不再有 `--jobs` 與環境變數旋鈕(S1)。
- a4:子程序登記用 `_BtProcs`;等待用從合約測試閘抽出的同一支(daemon 工作執行緒、主流程逐條等 0.1 秒、出錯不再派新的);某份異常時對其他份送第一段、停在配方之間,等於「不再派新的壞法」(S9、S11)。跟它不同的一點:分配是一次切好、不是邊跑邊取——`cmd_guard_kill` 的配方清單開跑就定,邊跑邊取等於每取一個開一棵新樹(既有否決),理由寫在〈不做〉。
- b1:份數至少 1(1 就是現行單份路徑),壞法 1 個也只開 1 份;Windows 與讀不到資源一律 1 份並印原因(S2)。
- b2:不再適用——沒有共用基準表;合併基準在每份自己的 `_KillMerge` 裡照現行以平台為鍵。
- b8:不再適用——每份的逾時都照自己的基準,只剩一種說法。
- b10:不再適用——每份就是現行 choice-kill;全部沒有配方的壞法在 `_ChoiceKillRun.run` 直接判、不呼叫 `cmd_guard_kill`,不會印擋下回 2。
- c8:每份照現行:決定性的列當場記帳;那份正常結束時照現行補記缺結果;那份異常結束時已記的留著、沒判完的不補(跟現在單份被殺一樣,S9)。
- rb6:同 c8 的處置,S9 各案都驗。
- rb7:不再適用——沒有「基準量好了」的旗號,各份不互等。

## 審計修正紀錄

- r1(2026-12-03):設計審第一輪 6 席共 30 條、blocking 11;改了抽查(每份各帶原本的 `--cov-audit`)、結尾重掃(`only=None`、靜音、整數回傳不改 rc)、停止流程(段數冪等、就緒標記、停止中旗標、第二段等 EOF 與結束、現場清單收孤兒)、暫存資料夾收尾、治理帳統計先合成同批、治理帳整行一次 `os.write`、RETIRE-IF 拿掉讀不到的假判定條件、份數讀數(截斷後壞法數、`process_cpu_count`、cgroup)、結果檔讀得懂的定義、相容與輸出、絕對截止時間與子程序旗標;卷證 `governance/review-reports/選擇點變異平行/`。
