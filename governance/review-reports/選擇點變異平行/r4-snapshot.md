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
  - Systems/棧別提問表態閘
---
# 選擇點變異平行_計劃

## 白話

`lumos choice-kill` 在 Android 專案上一次跑 99 個壞法要 76 分鐘,幾乎全花在「一個壞法接一個壞法」上。這份計劃讓它可以同時開幾份:主程序先照現在的規則挑好要跑的壞法,輪流分成幾疊,每一疊交給一個**子程序**——子程序就是「帶 `--only` 的一次普通 choice-kill」,自己建隔離工作樹、自己量基準、自己記帳。好比原本一個廚師炒 99 盤菜,現在開兩個爐子、兩個廚師各炒一半,各用各的鍋,不共用半成品。

要停的時候,主程序不對子程序送任何訊號,只在共用的暫存資料夾放一張「停止檔」——像廚房門口掛一塊「打烊」牌子,每個廚師炒完手上這盤就看一眼,看到牌子就收工。在終端按 Ctrl-C 時,子程序本來就會直接收到,照單份現行的規則停;牌子只是保證「只對主程序喊停」時子程序也停得下來。

預設關(跟合約測試閘的同時跑一樣,專案在 `.lumos/config.json` 寫 `choice_kill.parallel` 才開);工具再依這台機器可用的 CPU 算出最多能開幾份。10 核的機器算出來是 2 份,預期把 76 分鐘壓到 39 分鐘上下。

WHY:同時跑的每一份是一個子程序,跑的就是帶 `--only` 的現行 choice-kill;主程序挑壞法、分疊、開子程序、轉印輸出,並補上子程序看不到的三種行(不唯一、帶過去、被 `--max-mutants` 截掉)、照單份同一套規則合成整次回傳碼 [出處:2026-12-03 本計劃重寫;[[Verification/2026-12-03_選擇點平行前置量測]];上一版 19 條平行發現;首輪前掃 ④-2] [因:上一版在同一個程序裡開多條執行緒,19 條發現有 12 條出在「多份共用狀態」;改成子程序後每份走的是已上線、已測過的單份路徑,共用的只剩治理帳的追加與覆蓋續跑快取——覆蓋快取是原子寫入;治理帳改成每筆整行編碼後一次 `os.write` 附加寫出(〈範圍〉9),多程序同時追加不交錯在 POSIX 上沒有正式保證、Linux 上實務上常成立(見〈天花板〉),由 S19 用真程序在本機驗] [不選:同一程序多執行緒(見〈不做〉);共用基準表(量測顯示基準加合併基準只 59 秒,同時量只多花 CPU、不加牆上時間);通用動態排程器] [代價:前置檢查與基準每份各做一次;治理帳每份各記一筆 run,讀者要照批次編號合併] [test:t_choice_kill_parallel_matches_single]

WHY:停止用冪等的停止檔,主程序完全不轉送訊號——主程序收到任何中斷訊號只建停止檔(重複建無害),子程序在每個配方之間(含第一個之前)看停止檔,看到就照第一次中斷收尾;訊號經終端或整個群組直接送到子程序時,子程序照單份現行規則(一次停在配方之間、兩次強制結束) [出處:設計審 r3 停止流程那組 21 條;協調者 2026-12-03 查世界後裁定再換形狀,見 `governance/review-reports/選擇點變異平行/r3-intake.md`] [因:前三種形狀(r1 主程序多段停止、r2 照次數轉送、r3 照次數轉送加遮罩)共同的毛病是主程序想靠訊號次數控制子程序,但它分不出訊號是群組一起送的、還是只送給它;世界上的分段關機都把「合作式停止(旗標)」與「強制訊號」分開;Lumos 自己的合併快篩也是在配方之間看 `interrupted` 旗標] [不選:照次數轉送、多段停止(設計審 r1、r2、r3 連三輪被審出 major)] [代價:只對主程序送訊號時,子程序沒收到訊號,正在跑的那次合併快篩不會當場收,要等它跑完才在配方之間看到停止檔;只對主程序送兩次時,子程序不會強制結束(見〈天花板〉)] [test:t_choice_kill_parallel_interrupt]

WHY:份數 = min(設定值, 截斷後的壞法數, CPU 上限),至少 1;CPU 上限 = 行程可用核數(親和性與 cgroup `cpu.max` 取小)÷ 每份峰值核數 [出處:[[Verification/2026-12-03_選擇點平行前置量測]] 單份 CPU 峰值 458%;設計審 r2 G5、B2,r3 B5] [因:每份開頭都會同時冷編譯,峰值會疊在一起;設定檔進版控、同一個專案會在不同機器跑,份數上限要看當下這台;記憶體與磁碟的每份用量沒有單獨量過,用沒量過的數字當門檻比它擋掉的錯還貴] [不選:只看平均 CPU(105%,會算出 9 份,開頭同時編譯時整機卡住);記憶體與磁碟先進公式(每份估計沒量過,先印提醒、量到再加回)] [代價:公式沒扣背景負載——2 份在開頭同時編譯時峰值約 9.2 核,加上其他工作約 2.4 核,會略超過整機 10 核;只在開頭與編譯時發生] [test:t_choice_kill_shares_cap]

PRIOR-ART: Stryker 用 `--concurrency` 開多個工作者「程序」(不是執行緒)、每個工作者帶一個編號環境變數;cosmic-ray 的工作者每個「各有一份受測程式碼」、因為壞法改的是磁碟上的檔;PIT 的 `threads` 建議值介於 1 與 CPU 數之間。停止:AMD Infera 的優雅關機先把工作者移出路由、讓它做完已接的工作再停;NVIDIA Dynamo 用 `shutdown_event` 旗標發起取消、強制離開只當備援——兩者都把合作式停止與強制訊號分開;parallel_tests 記下「父程序再轉送一次,子程序就收到兩次 SIGINT」的坑。本 repo 自己的先例:合約測試閘的 `bound_tests.parallel`(設定旋鈕、daemon 工作執行緒、`_BtProcs` 登記與例外收尾)、全套測試 `--shard` 切片同時跑、合併快篩在配方之間看 `interrupted` 旗標。本案照 Stryker 與 cosmic-ray 用程序隔離、每份一份程式碼(隔離工作樹);旋鈕、等待、登記照合約測試閘那一套;停止照 Infera、Dynamo 與合併快篩:旗標式的停止檔,主程序不轉送訊號。
RETIRE-IF: `gov --stats` 選擇點段的「平行批每壞法淨秒數 vs 單份」那一行(〈範圍〉8),在合格的平行批累計 10 批以上、合格的單份對照有 10 筆以上時,平行批的中位數沒有比單份最近 10 筆的中位數低三成以上,就把專案設定改回 1、回頭檢討這份設計。打開平行前要先備齊 10 筆合格的單份紀錄;不足時那一行印「單份紀錄不足 10 筆,不判」,這條不觸發。

## 為什麼

數字全部來自 [[Verification/2026-12-03_選擇點平行前置量測]](10 核 32GB 機器、實驗專案批 4b)。

- **瓶頸在壞法本身**:整批 99 個壞法 4574 秒,其中量基準加合併基準 59 秒、覆蓋 34 秒,前置合計 93 秒;其餘約 4481 秒(98%)是逐個壞法跑,平均每個約 45 秒。前置只佔 2%,所以「基準共用」最多省 59 秒,不值得為它做共用狀態;要快只能讓壞法同時跑。
- **CPU 有空**:單份平均只用 1.05 核、整機閒置平均 65%(約 3.5 核在忙,扣掉 choice-kill 後其他工作約 2.4 核)。但單份峰值 4.58 核,而每份開頭都要冷編譯,兩份峰值疊起來約 9.2 核、三份約 13.7 核。
- **記憶體看起來夠兩到三份**:量到的 4874MB 是整機所有 Java 程序的合計(含同時開著的別的 Gradle 或 IDE),每份用量沒有單獨量過;照它當每份上界,兩份約 9.7GB、三份約 14.6GB,對 32GB 都放得下。因為沒量過,先不進份數公式,只在份數 ≥ 2 時印一行提醒(〈範圍〉1)。
- **可開份數(這台)**:CPU 上限 = 10 ÷ 每份 5 核 = **2 份**。
- **預期加速**(壞法段平均分給各份,前置各份同時做、不省也不加;「×1.15」是沒有依據的暫定值,只用來標一個區間,S14 不拿它當通過線):

| 份數 | 理想牆上時間 | 加上暫定 ×1.15(無依據) | 省下 |
|---|---|---|---|
| 1(現在) | 4574 秒(76 分) | — | — |
| 2 | 93 + 4481 ÷ 2 ≈ 2334 秒(39 分) | 約 2680 秒(45 分) | 41–49% |
| 3 | 93 + 4481 ÷ 3 ≈ 1587 秒(26 分) | 約 1830 秒(31 分) | 60–65% |
| 4 | 93 + 4481 ÷ 4 ≈ 1213 秒(20 分) | 約 1400 秒(23 分) | 69–73% |

  2 份就拿到 4 份能省的時間的大約三分之二;但要講實話:2 份在開頭同時冷編譯時,峰值(約 9.2 核)加背景負載(約 2.4 核)會略超過整機 10 核,只是這段很短、超出的部分讓編譯變慢而不是出錯。所以設計不做通用排程器,份數只是一個整數,超過 2 的價值要等手動驗收量過再談。分配不均會發生:本 repo CI 全套照名字輪流分片時各台 6.1–14.3 分不等([[Systems/bound-tests-gate]] 那條 WHY),那個落差比 1.15 大,所以 1.15 不能當估計用。

## 用詞

- **沿用的詞**:壞法(一行程式挑一個壞寫法)、配方(一個壞法配一支守它的測試的臨時配方)、跑不出結果(判定 `no_result`)見 [[Projects/改動選擇點都要有需求守住_計劃]];合併基準(乾淨樹上把守的測試合成一次呼叫量的基準)、快篩(每個壞法先跑一次合併呼叫,全部通過才記存活)見 [[Projects/選擇點變異加速_計劃]]。
- **前置**:跑壞法之前、在隔離工作樹裡做的量基準、量合併基準、量覆蓋;量測裡合計 93 秒(59 + 34)。
- **份**:同時跑的一個子程序。第 k 份寫成「k/N」(k 從 1 起)。
- **主程序**:使用者敲的那次 `lumos choice-kill`。設定打開而且算出份數 ≥ 2 時,它只挑壞法、分疊、開子程序、轉印、建停止檔、印合計,本身不建工作樹、不跑測試、不記判定,正常路徑下也不對子程序送任何訊號(只有等待本身出錯時才退回 `_BtProcs.reap()` 收子程序)。
- **子程序**:`<同一個 Python> <同一支 lumos> --vault <同一個圖譜> choice-kill <範圍參數> --only=<檔>:<行> …(這份的每一行各一個,一律連寫) --max-mutants <這份的壞法數> --max-seconds <剩下秒數> --cov-audit <使用者給的 a>`。**沿用**主程序收到的:範圍參數(`--diff` 或 `--branch`)、`--no-merge`、`--no-cov`、`--no-compile-check`。**替換**:使用者原給的 `--only` 不沿用(主程序挑行時已經用過),換成這份的;`--max-mutants`、`--max-seconds`、`--cov-audit` 由主程序重給。`--only` 連寫成一個 argv 項,檔名以 `-` 開頭也不會被當成選項。`--max-seconds` 只當備援(過參數檢查用);實際時限以環境變數 `LUMOS_CHOICE_SHARD_SECS` 為準。環境多四個變數:`LUMOS_CHOICE_SHARD=<k>/<N>:<批次編號>`、`LUMOS_CHOICE_SHARD_OUT=<結果檔路徑>`、`LUMOS_CHOICE_SHARD_SECS=<剩下秒數>`、`PYTHONUNBUFFERED=1`。子程序不開新 session,留在主程序的程序群組。
- **子程序模式**:`LUMOS_CHOICE_SHARD`、`LUMOS_CHOICE_SHARD_OUT`、`LUMOS_CHOICE_SHARD_SECS` 三個都在、都讀得懂(第一個是「正整數/正整數:批次編號」且 k ≤ N;第二個是存在的資料夾裡的路徑;第三個是正數)才成立。只缺或壞其中一部分時,印一行原因、走單份,不套子程序那幾項;防遞迴只看 `LUMOS_CHOICE_SHARD` 在不在(在就一律不再往下開)。
- **批次編號**:主程序產生的 12 碼十六進位亂數;同一次平行呼叫的每份 run 那筆都帶同一個。子程序拿到的不是 12 碼十六進位時,run 那筆不寫 `batch`。
- **結果檔**:子程序正常走完 `cmd_choice_kill` 最後一步時,用 `_write_bytes_atomic` 寫的一份 JSON 物件。**讀得懂**的定義:恰好有 `rc`、`killed`、`survived`、`no_result`、`unrun`(這份沒跑的壞法數)、`wrote_fail`(寫帳失敗筆數)、`interrupted` 七個鍵;前六個 `type(v) is int` 且 ≥ 0;`interrupted` 是 bool。沒有這份檔、讀不了、或不合這個定義 → 這份**異常結束**。Python 未處理的例外也是 rc 1,跟「有存活」的 rc 1 分不開,所以只認結果檔。
- **停止檔**:結果檔所在暫存資料夾裡的 `STOP`(`<暫存資料夾>/STOP`)。主程序用 `os.open(…, O_CREAT | O_WRONLY)` 建、建完就關;已經存在也照樣成功,重複建無害。子程序從 `LUMOS_CHOICE_SHARD_OUT` 所在資料夾推出它的路徑,只看在不在,不讀內容。
- **收過中斷訊號**:主程序收過 SIGINT、SIGHUP 或 SIGTERM 任一個(`st.got` 不是空的)。

## 範圍

1. **旋鈕與份數上限**([[Systems/規格閘]];解析那支在 [[Systems/bound-tests-gate]]):
   - `.lumos/config.json` 新區塊 `choice_kill`,鍵 `parallel` 照 `bound_tests.parallel` 同一個規則:2–16 的整數才算數;沒寫、1、布林、小數、字串、超出範圍一律當 1;有寫但不合法、或區塊不是物件時印一句提醒、同一個值一個程序只印一次。做法是新增收區塊名的共用函式,**保留** `_bound_tests_parallel(repo_root)` 單參數入口、內部轉呼叫它,合約測試閘與既有測試照舊用單參數、輸出逐字不變;提醒去重表 `_BT_PARALLEL_WARNED` 的鍵加上區塊名(現在是(專案根, 設定值)),兩個區塊寫了同一個錯值時各提醒一次、不互相吞掉;提醒字面裡寫死的 `bound_tests.parallel` 與 `bound_tests` 改成照區塊名組。
   - 同一區塊一個每份估計 `share_cpus`(預設 5,量到峰值 4.58 核);只收正整數,不合法照用預設並提醒一行。
   - **`parallel` 解析成 1 時,不讀任何資源、不印任何一行**(也不看 `share_cpus` 合不合法),直接走單份路徑。
   - 份數 = min(設定值, 截斷後的壞法數 `len(todo[:max_mutants])`, CPU 上限),至少 1。CPU 上限 = 可用核數 ÷ `share_cpus` 取整。可用核數 = `os.process_cpu_count()`(只看行程親和性)與 cgroup v2 CPU 限額取小。cgroup 限額:在 Linux 從 `/proc/self/cgroup` 找到自己那一層(`0::/<路徑>`),從那一層沿路徑往上到根,讀每一層的 `/sys/fs/cgroup/<路徑>/cpu.max`,取各層換算值的最小——兩個正整數「配額 週期」換算成 ceil(配額 ÷ 週期);配額是 `max` 算不限;**缺檔算不限**(那一層沒開 CPU 控制器);**內容壞掉**(不是兩個欄位、不是數字、配額或週期是 0 或負數,例:`abc`、`0 100000`、`100000 0`)→ 整次 1 份並印一行原因。`process_cpu_count` 回 None、讀數出錯或在 Windows 上 → 1 份並印一行原因。實際份數小於設定值時印一行「要求 N 份,CPU 只夠 M 份(每份估 X 核,可在 choice_kill.share_cpus 調)」。
   - **記憶體提醒**:份數 ≥ 2 時印一行「同時 N 份,每份估約 5GB 記憶體(量到的是整機 Java 合計,沒單獨量過),可用記憶體 X GB」。可用記憶體在 Linux 先照上面同一套往上找祖先的走法讀 cgroup v2 的 `memory.max`(取各層最小;`max` 或缺檔算不限),讀不到或不限才用實體記憶體(`os.sysconf` 頁大小 × 頁數);兩者都讀不到就寫「讀不到」。N × 5GB 大於可用記憶體時,提醒句改成「同時 N 份可能不夠:每份估約 5GB、可用 X GB」。不進公式;S14 量到每份用量後再決定要不要加回(REVISIT)。
   - **時限太長不開平行**:`--max-seconds` 超過 `_ISOLATED_WT_STALE_SEC − 3600`(留一小時餘量)時,照單份跑並印一行原因(暫存資料夾的清舊以那個時限判定,跑得比它久的批次會被別次呼叫當成殘骸清掉)。
   - 讀資源那支 `_choice_shard_cpus()` 回可用核數;算份數是純函式(輸入:設定值、壞法數、可用核數、`share_cpus`;輸出:份數與原因),測試直接給數字或換掉讀資源那支。
   - 份數是 1 時走現在的單份路徑,一行都不改;環境已帶 `LUMOS_CHOICE_SHARD` 時份數一律 1。
2. **分配與抽查**([[Systems/規格閘]]):主程序照現行 `cmd_choice_kill` 走到 `_choice_kill_precheck` 為止(參數、範圍、乾淨、掃描、守的測試、帳、挑行、`--only` 指到已放行的提醒),再照 `_choice_kill_add_todo` 同一段字面補印「`--only` 超過 `--max-mutants`、截掉幾個」的警告(抽成小函式共用),把截過的待跑清單依挑出來的順序**輪流**分給各份(清單第 i 個,i 從 0 起,給第 (i mod N) + 1 份);每一行恰好在一份裡。分完對每一行驗 `_choice_loc_parse(f"{file}:{line}") == (file, line)`(子程序會用同一支解析 `--only`),有任一行不相等就整次退回單份並印原因。**抽查每份各自照單份規則帶使用者給的 `--cov-audit a`**:每份在自己那疊裡抽 a 行「沒有條款經過」的行與 1 行「有條款經過」的行,各自保留「抽查判錯時這個版本改跑全部」的保護;整批抽查數最多變成 N 倍(代價與判錯不互傳見〈天花板〉)。子程序拿 `--only` 讀同一份帳挑同一批行;各份的行不重疊,彼此寫的帳(以檔與行指紋為鍵)不會改到別份的挑法。
3. **開子程序**([[Systems/規格閘]]):
   - 主程序開每份之前看一次「收過中斷訊號或停止檔在」,有就不開(已開的照常等),沒開的那幾份照「沒跑」算。開子程序的迴圈(`th.start()` 那一段)放在 try 裡,開到一半出錯也走〈範圍〉6 的主程序出錯收尾。
   - 每份一個子程序,**不開新 session**(`start_new_session=False`),留在主程序的程序群組;標準輸出與標準錯誤合成一條管線——**這是刻意的行為差異**:平行時原本印到標準錯誤的警告與中斷訊息,全部由主程序轉印到標準輸出(查過沒有程式或 skill 解析 choice-kill 的輸出,也沒有 `--json`)。結果檔與停止檔放主程序自己建的暫存資料夾(`tempfile.mkdtemp(prefix="lumos-ckshard-")`),主程序正常收尾與出錯收尾(finally)時刪掉;強制結束時不刪,留給之後的平行呼叫清。主程序開跑時直接呼叫 `_isolated_worktree_sweep(<repo>, "lumos-ckshard-")` 清超過一天的,不另寫掃描。
   - **時限**:主程序算 `剩下 = --max-seconds − _CHOICE_SHARD_TAIL_SECS(新常數 30 秒,留給印合計)− 主程序開跑到現在的 monotonic 秒數`;剩不到 1 秒就不開子程序,照單份「時限到」的說法印「還有 M 個沒跑」、rc 2。開每份的當下把那時算出的剩下秒數放進 `LUMOS_CHOICE_SHARD_SECS`;子程序在 `cmd_choice_kill` 一進來就記自己的 monotonic 起點,設 t0 時把 `max_seconds` 換成 `LUMOS_CHOICE_SHARD_SECS −(t0 − 起點)`。全程用 monotonic,系統睡眠的時間不計,跟單份一致。
   - **子程序在子程序模式下多做的事**,其餘照舊:①一進 `cmd_choice_kill` 就在最外層進 `_situation_rule_signals`(延後模式)包住整個呼叫——現行要到 `_ChoiceKillRun.run` 才裝,之前(掃描、讀帳、建準備物件)與之後(`_choice_kill_report` 寫 run 那筆)收到訊號會照預設直接結束;提早裝之後只剩 Python 載入那一小段沒保護,那段還沒建樹也還沒開測試,被預設動作結束也沒有東西要收。`_ChoiceKillRun.run` 多一個選用參數 `st`,給了就沿用這個狀態物件(設自己的提示與 `on_first`,設的當下 `st.got` 已經有訊號就立刻叫一次 `on_first`,讓合併快篩與準備物件知道已中斷)、不另裝處理器;進 run 之前已收到訊號 → 停止判斷第一次就停,一條配方都不跑、記 interrupted 的 run、rc 2;寫 run 那筆時收到 → 只記下,那筆照寫。②**看停止檔**:`_ChoiceKillRun.stop(st)` 多判一件事——停止檔在不在;它本來就在每個配方之間被呼叫,第一個配方之前也呼叫一次(`run` 進 `cmd_guard_kill` 之前)。看到停止檔就跟收到第一個中斷訊號一樣:停在配方之間、判完的照記、收工作樹、記一筆 interrupted 的 run、寫結果檔、rc 2。晚開出來的份在第一次檢查就會看到,不跑任何配方。③時限照上一點換算。④run 那筆多帶 `shard`(「k/N」)與 `batch`(批次編號)。⑤不印「下一步」、「還有 N 個沒跑」、「統計」行,也不印「算不出選擇點」與「守的測試沒查完所在檔」兩種警告(主程序挑行時已印過;它們對 rc 的影響照算進結果檔);**「存活與分類」照單份印**(只列這份的行,經轉印帶份前綴)。⑥走完最後一步時寫結果檔。不在子程序模式的單份呼叫以上都不做,行為不變。
4. **同時跑與等待**([[Systems/bound-tests-gate]]):把合約測試閘 `_run_bound_tests` 裡那段「daemon 工作執行緒自己取工作、主流程逐條等每次最多 0.1 秒、出錯不再派新的」抽成一支共用函式,收「工作清單、工作者數、做一件事的函式、出錯時的收尾函式」,形狀照合約測試閘原本那一套、不加別的參數;合約測試閘傳原本的 `_settle_and_reap`,行為逐字不變。choice-kill 的工作清單是 N 份、工作者數 N:
   - **做一件事的函式**:經由 `_BtProcs.launch(popen)`(單參數,照合約測試閘既有用法)開子程序並登記 → 以位元組逐行讀管線、`decode("utf-8", "replace")`(同 `_kill_run`)、加上「[k/N] 」前綴印到主程序的標準輸出(印字共用一把鎖,一行一次寫出)→ 讀到檔尾後等子程序結束、收它的回傳碼與結果檔。**印字出錯時**(例:主程序的標準輸出管線斷了):這條轉印執行緒記下錯誤、當場建停止檔、改成丟棄式繼續讀到 EOF(不讓子程序寫滿管線卡住),等子程序結束後才把錯誤往外丟。每一條轉印執行緒都照這個規則,不只處理先出錯的那一條。
   - **出錯時的收尾函式**:建停止檔、不設期限等所有還活著的子程序結束(轉印執行緒照讀,印不出去的照上一點改丟棄式)、刪暫存資料夾;等待本身又出錯時才退回 `_BtProcs.reap()` 直接收子程序。
   - `_BtProcs` 不加任何東西。
5. **中斷**([[Systems/guard-kill]] 的訊號處理、[[Systems/規格閘]] 的接法):
   - **主程序**:設定 `parallel` ≥ 2 而且不在子程序模式時,在最外層、前置檢查之前就進 `_situation_rule_signals`,並立刻設 `st.defer = True`;`on_first` 只做一件事:暫存資料夾已經建了就建停止檔(還沒建時只記在 `st.got`,之後開每份之前的檢查會看到)。之後的訊號照現行處理:第二個訊號走 `_situation_rule_force_exit` 直接離開,主程序把那次的 `st.force_msg` 設成多一句「子程序留下的工作樹可用 `git worktree list` 找 `lumos-kill-*`」(子程序那時印的路徑主程序可能來不及轉印)。主程序不轉送任何訊號,不新增 `on_each`、`on_force`。算出份數是 1 時,把這個 `st` 交給 `_ChoiceKillRun.run` 沿用(〈範圍〉3 ① 同一個參數),單份照常跑;設定沒寫或是 1 時不提早進,行為跟現在逐字相同。
   - **子程序**:收到的訊號照單份現行規則——第一次停在配方之間、判完的照記、收工作樹、記 interrupted 的 run;第二次走現行強制結束(收自己的測試程序群組、印留下的工作樹、立刻結束)。停止檔是冪等的,「收到一個訊號」加「看到停止檔」仍只算第一次中斷,不會因此變成強制結束。
   - 各種情況:

     | 情況 | 子程序收到幾個訊號 | 子程序怎麼停 | 主程序 |
     |---|---|---|---|
     | 終端 Ctrl-C 一次(SIGINT 到整個前景群組;SIGHUP 同) | 1 | 停在配方之間(合併快篩當場收),也看到停止檔 | 建停止檔、等各份結束、rc 2 |
     | 終端 Ctrl-C 兩次 | 2 | 強制結束 | 第二次強制離開、印 `git worktree list` 那句 |
     | 對整個群組送 SIGTERM 一次 | 1 | 停在配方之間,不會強制結束 | 同 Ctrl-C 一次 |
     | 只對主程序送 SIGTERM 一次(例:對話工具逾時) | 0 | 跑完正在跑的配方(合併快篩不當場收),在下一個配方之間看到停止檔才停 | 同 Ctrl-C 一次 |
     | 只對主程序送 SIGTERM 兩次 | 0 | 不會強制結束:跑完手上那個壞法、看到停止檔才停 | 第二次強制離開、印那句 |
     | Ctrl-C 一次,再只對主程序送 SIGTERM 一次 | 1 | 停在配方之間,不會強制結束 | 第二個訊號強制離開、印那句 |
     | 停止檔建好之後才開出來的份 | 0 | 第一個配方之前就看到,一條都不跑、記 interrupted 的 run | 主程序這時已不再開新的;已在開的那一份照這列 |

6. **出錯**([[Systems/規格閘]]):
   - **某份異常結束**(結果檔不在或讀不懂、或被 SIGKILL 這類子程序自己收不到尾的訊號結束):主程序印一行「第 k 份異常結束(rc=…):這份判完的已記帳、沒判完的下次照挑」,**其他份照常跑完**,整次 rc 2。主程序已收過中斷訊號後才異常結束的那幾份,算中斷、不印異常那句。異常那份留下的測試程序與工作樹跟單份被 SIGKILL 時一樣,交給既有收尾(測試程序有 `_kill_run` 的逾時;工作樹由之後 choice-kill 開樹時清超過一天的 `lumos-kill-*`)。
   - **異常那份的「沒跑」數**:沒有結果檔的份,`unrun` = 主程序分給它的行數 − 它那幾行這批新增的判定數,結果夾到 0 以上。判定數只數 choice-kill 的判定事件(不數 run、invalid、reach 等其他種類),依(檔, 行指紋)去重。主程序開跑前記下治理帳的長度(位元組),結束後只讀那之後新增的部分;那個偏移超過現在的檔長(帳被改寫或截短)時,這份退回「分到的全部當沒跑」並印一行原因。
   - **主程序出錯**(開子程序就丟例外、轉印出錯、或主程序其他程式丟例外):走〈範圍〉4 的出錯收尾——建停止檔、等各份結束、刪暫存資料夾;共用等待函式之後往外丟的例外由 choice-kill 接住,印一行「平行跑時主程序出錯:<例外類別與訊息前 160 字>」,整次 rc 2。等待本身又出錯時才退回 `_BtProcs.reap()`(子程序不是群組首,`_kill_proc_group` 的 killpg 找不到群組時退回直接收子程序本身),留下的測試程序與工作樹交給既有收尾。
   - **某份的工作樹建不起來**:那份就是一次現行 choice-kill,照現行把那幾個壞法記「跑不出結果:worktree add 失敗」、rc 2;不算異常結束,其餘各份照跑。
   - **各條結束路徑的最壞等待**(主程序從觸發到自己結束;「正在跑的那條配方」最長 = 那份基準 × 5、至少 20 秒;合併快篩一次約 2.5–5 分鐘):

     | 路徑 | 主程序最壞等多久 | 跟 `--max-seconds` 的關係 |
     |---|---|---|
     | Ctrl-C 一次、群組 SIGTERM 一次 | 最慢那份正在跑的那條配方跑完(合併快篩當場收) | 可能超過 `--max-seconds`,跟單份相同 |
     | 只對主程序 SIGTERM 一次、主程序出錯 | 最慢那份正在跑的那條配方或那次合併快篩跑完 | 可能超過,多一次合併快篩的長度 |
     | 任何兩個訊號 | 不等,立刻離開 | 不受影響 |
     | 某份異常結束 | 其餘各份照自己的時限跑完 | 子程序時限已扣 30 秒留給收尾 |
     | 等待本身又出錯 | `reap` 等「還在開」的最多 30 秒 | 不受影響 |
     | 正常跑完 | 各份時限到時正在跑的那條配方跑完 | 同上 |

7. **輸出與合計**([[Systems/規格閘]]):開跑前印一行「choice-kill:M 個壞法,同時 N 份(設定 P;CPU 上限 c),每份一棵隔離工作樹」與記憶體提醒;各份的逐行輸出(含各份自己的「存活與分類」)加前綴轉印;全部結束後主程序:
   - **補印子程序看不到的行**:子程序帶 `--only`,`_choice_kill_pick` 只看那幾行,所以「不唯一」(nu)、「上次存活且守的測試沒變、這次帶過去」(carried)兩種行不在任何一份;被 `--max-mutants` 截掉的(left)也不在。主程序用自己挑行時拿到的這三樣,照 `_choice_kill_report` 同樣的字面印出——把那兩段印字抽成小函式,單份與主程序共用,不另寫一份字面。不另做結尾重掃。
   - **合成回傳碼**:照 `_choice_kill_report` 同一條規則:各份結果檔的 `no_result`、`unrun`、`interrupted`、`wrote_fail` 任一非零,或 nu、left 非空、帶過去的有跑不出結果、掃描有算不出選擇點的檔(unverified)、有份異常結束、有份因停止沒開、主程序出錯 → 2;否則各份有存活或帶過去的有存活 → 1;否則 0。每個壞法的判法不變,改的只是整次 rc 由誰合成。
   - 用整批數字印一次「還有 N 個沒跑」(各份 `unrun` 加 left,說明照單份字面、`--max-mutants` 與 `--max-seconds` 帶使用者原給的值)、「統計(N 份合計):殺掉 x、存活 y、跑不出結果 z、沒跑 w、已有有效處置 d 行、整批牆上 s 秒;各份 rc」與「下一步:提交治理帳」各一次。最後印一行提示「每份留一個 Gradle 背景程序、閒置約 3 小時佔記憶體;要立刻釋放跑 ./gradlew --stop(會停掉同一版 Gradle 的全部背景程序,含 IDE 開的)」,工具不自動停。
8. **帳與統計**([[Systems/規格閘]]):run 那筆新欄位 `shard`(字串)與 `batch`(字串)照既有欄位登記慣例進型別表與 `_gov_row` 白名單。壞型別的整筆事件在讀入層(`_gov_event_types_ok`)就會被丟掉;下面合成函式的型別守衛是第二道。`gov --stats` 選擇點段在交給 `_gov_choice_count_run` 之前,先由新函式 `_gov_choice_merge_batches(rows)` 把同一個批次的多筆 run 合成一筆:
   - 只對 `type(batch) is str` 而且非空的分組;`batch` 不是字串或空字串的列照單筆算。
   - `secs` 取最大;`changed`、`mutant_lines`(整個範圍的值,各份相同)只取一次;`exhausted_n`、`ran`、`base_secs`、`cov_secs`、`cov_skipped`、`cov_full`、`cov_selected` 加總;其餘欄位取第一筆。要加總或取最大的欄位,某一列的值不是 int(`secs` 另收 float)時,那一列不併進批次、照單筆算。
   - 同一支另外算**淨秒數**,只取**合格**的:單份列或批次裡每一份都要 `secs` 是 int 或 float、`base_secs`、`cov_secs`、`ran` 是 int(`type(v) is int`,bool 不算)、`ran > 0`、`interrupted` 不是真、`ran` 不低於 5;批次的淨秒數 = 各份 `secs − base_secs − cov_secs` 取最大 ÷ 各份 `ran` 加總,單份列 = `(secs − base_secs − cov_secs) ÷ ran`。舊帳缺這些欄位、`ran` 是 0 的列直接不合格、不參與,不會當掉。
   - 合成後「choice-kill 呼叫 N 次」那句的 N、各中位數、「沒有可用壞法 N 行(最新一次 run)」都照現行讀法算;沒有 `batch` 的舊帳每筆各算一次。另外多印一行「平行批每壞法淨秒數中位數 X 秒(B 批)vs 單份最近 10 筆 Y 秒(合格樣本 S 筆)」;合格單份不足 10 筆時印「單份紀錄不足 10 筆,不判(合格樣本 S 筆)」。RETIRE-IF 讀這一行。
9. **治理帳單次寫出**([[Systems/reversibility-governance-ledger]]、`_codeloop_gov_append` 那支在 [[Systems/棧別提問表態閘]]):從 `_local_ledger_append` 抽出它「編碼成位元組、用一次 `os.write` 寫到帶 `O_APPEND` 開的檔、核對寫入長度(短寫算寫不進去)」那段成一支共用函式,本機帳照用它;版控帳的四個文字模式寫入器——`_gate_event` 的版控分支、`_append_governance_log` 的版控分支、`_codeloop_gov_log`、`_codeloop_gov_append`——改成先把整行(含補的換行)編碼好再交給這支。開檔旗標各自照現行(本機帳的捷徑與別人的檔那道檢查不搬到版控帳),新建檔的權限用 `0o666`(再經 umask,跟 `_regular_own_fd` 與原本 `open(…, "a")` 建出來的一樣);判斷帳尾有沒有換行的 `_ledger_tail_needs_newline` 照舊。`_drift_ledger_append` 不在清單裡:它真正的追加在 `_jsonl_append_line_verified`,那支已經是位元組單寫加讀回自驗,不動它。

## 不做

- 不在同一個程序裡開多條執行緒各跑一份:同一個程序內有好幾樣全程序共用的狀態——`contextlib.redirect_stdout` 換的是整個程序共用的標準輸出;訊號處理器只能裝在主執行緒;`_KILL_RUN_LIVE`、`_KILL_WT_LIVE` 是全程序一張表,第一個訊號的回呼照這張表收帶合併標記的程序;另外 `_ChoiceKillRun` 一次呼叫只有一份判定狀態與嘗試次數,各份要共用就得加鎖——上一版 19 條發現多半出在這裡。
- **不選「照次數轉送訊號」與「主程序多段停止」**:設計審 r1、r2、r3 連三輪被審出 major(主程序分不出訊號是群組送的還是只送給它;遮罩擋不住主執行緒的 Python 訊號處理器;混合訊號與開子程序空窗會漏送或多送)。改用停止檔。
- **不做比單份更強的收尾保證**:子程序被 SIGKILL 或當掉時,它留下的測試程序與工作樹交給單份既有的收尾(`_kill_run` 的逾時、開樹時清超過一天的殘骸),主程序不另外追蹤或收。不選「主程序編排多段停止」的理由同上一條。
- 不做結尾重掃:各份自己印「存活與分類」,主程序只補三種子程序看不到的行。
- 不共用基準:各份各量(前置量測 59 秒,同時量)。
- 不做動態工作佇列、不做跑到一半依剩餘資源增減份數:`cmd_guard_kill` 一開始就定好配方清單,邊跑邊拿要改它的主迴圈;每個壞法開一棵新樹又踩到既有否決(見〈舊否決比對〉)。
- 不把異常結束那份沒判完的壞法改分給別份:下次呼叫會照常挑到。
- 記憶體與磁碟先不進份數公式(每份用量沒單獨量過),只印記憶體提醒;S14 量到再加回。
- 不往消費專案的 run_cmd 注入 `org.gradle.workers.max` 或 `--no-daemon`:改的是專案自己的建置設定;`--no-daemon` 每個壞法都多付一次 Gradle 啟動。要限每份的工作者數,專案自己寫進 `gradle.properties`。
- 不自動 `./gradlew --stop`(會停到 IDE 的背景程序)。
- `--reach-only` 不平行(只量覆蓋、不跑壞法,另案)。
- Windows 不平行(沒有 `os.killpg`,SIGTERM 是直接結束)。
- 不跨機器分散(cosmic-ray 那種 HTTP 工作者)。
- 不在帳上自動配對「平行判定」與「單份重跑」:要做就得每批自動多跑單份,另案;假判定由 S14 與 REVISIT 的逐筆比對守(見〈天花板〉)。
- 本 repo(沒有 kotlin-junit 平台)不打開這個設定;要不要開由消費專案自己決定。

## 舊否決比對

跑過 `lumos rejections`,跟選擇點、平行、合併、基準、程序有關的逐條按概念比:

- [[Systems/規格閘]] choice-kill 那行的 `[不選:每個壞法一棵工作樹平行跑(論文的做法,本機成本太高)]`:那條否決的是「每個壞法付一次冷編譯」。本案是固定 N 份(這台 2 份),每份一棵樹、依序跑分到的幾十個壞法,冷編譯付 N 次而且同時付;否決理由(冷編譯貴)照樣成立,所以份數設上限、預設關。
- [[Systems/guard-kill]] 的 `[不選:另抽一支共用的殺傷力函式]`:本案不改 `cmd_guard_kill`、`_kill_run`、`_isolated_worktree`;每份走現行的 choice-kill 到 guard kill 那條路,停止檔只在 `_ChoiceKillRun.stop` 多判一件事。
- 上一版的 `[不選:每個壞法一棵工作樹(既有否決,冷編譯成本太高,見舊否決比對);開多個 lumos 程序各跑一片(各自寫帳要跨程序鎖、各自量基準、中斷要逐一送訊號);動態工作佇列(cmd_guard_kill 一開始就把配方清單與平台分組定下來,改成邊跑邊拿要動它的主迴圈)]`(出處:合併版快照 `governance/review-reports/選擇點變異加速/r1-snapshot.md` 那條 WHY,不在現行圖譜)——第一項同上一條規格閘那行的處理;第二項**翻案**,逐條對:①帳:沒有跨程序的鎖,多個會談同時追加本來就是日常;本案把版控帳改成整行一次 `os.write` 附加(〈範圍〉9),並用 S19 的真程序同時追加驗;各份寫的行以檔與行指紋為鍵、互不重疊。②基準:量測後才知道基準加合併基準只 59 秒,各份同時量不加牆上時間。③訊號:不送——終端的 Ctrl-C 直接到每一份,只對主程序喊停時用停止檔(〈範圍〉5)。第三項(動態工作佇列)照舊成立。
- [[Systems/guard-kill]] 的 `[不選:另開一張程序登記表;第一個訊號就收所有測試程序(逐支流程照現在只等一支)]`:子程序登記沿用合約測試閘既有的 `_BtProcs`,不另開表;每份裡的測試程序照舊在那份自己的 `_KILL_RUN_LIVE`,第一個訊號照舊只當場收帶合併標記的那幾支。
- [[Systems/bound-tests-gate]] 的 `[不選:預設就同時跑——消費專案的測試工具可能互搶建置目錄;縮小綁定範圍或因後面跑全套而跳過這道閘——改的是該守什麼或判定語意;ThreadPoolExecutor——工作者不是 daemon,程式結束與 Ctrl-C 都要等已開跑的測試跑完,map 依提交順序取結果讓排在後面的例外晚浮上來;主流程只 join 第一條執行緒——它先收工後變滿速空轉]` 與 `[不選:開程序與登記整段包在同一把鎖——同時跑的開頭會退化成一支一支開]`:除了跟本案無關的「縮小綁定範圍」那句,全部沿用——預設關、自建 daemon 工作執行緒、逐條等、`_BtProcs.launch` 只在計數時拿鎖。
- [[Systems/bound-tests-gate]] 分片的 `[不選:讀表失敗各份自行退回輪流分(各份可能混用兩種分法、聯集出錯)]`:本案由主程序一次分好、用 `--only` 交給各份,各份不自己分。
- [[Projects/選擇點覆蓋快取看內容_計劃]] 的 `[不選:改成只看測試檔內容(正式程式改了、舊覆蓋對不上);開跑前的單支基準先合併跑(量測顯示基準只 56 秒,不是瓶頸;合併跑還會讓逐測試覆蓋分不出是哪一支走過的)]`:同一個「不是瓶頸」的理由,本案不共用基準。
- [[Systems/android-e2e-acceptance]] 的 `[不選:直接 KILL(裝置上的錄製一直錄、驅動變孤兒)]`:本案停止時不 KILL 子程序,讓它照單份現行收自己的測試與工作樹;只有等待本身又出錯時用 `_BtProcs.reap` 直接收(跟合約測試閘相同),留下的交給既有收尾。
- [[Projects/選擇點變異加速第二段_計劃]] 的 `[不選:把預設 --max-seconds 調大(對話裡跑會被工具逾時砍掉)]`:不改總時限;子程序拿主程序剩下的秒數,主程序另外留 30 秒給收尾。
- [[Projects/選擇點變異常駐切換最小實驗_計劃]] 的 mutant schemata 加常駐否決:本案不碰套壞法的方式。

## 實務隱患

- **開頭同時冷編譯**:兩份開頭同時編譯,CPU 峰值相加約 9.2 核、加背景負載會略超過 10 核,基準量得比單份慢;壞法的逾時上限是「那份自己的基準 × 5、至少 20 秒」,基準變慢上限跟著變寬,不會因此誤判逾時。後面某份編譯時另一份的壞法變慢,仍在 5 倍內。
- **分配不均**:最慢那份決定牆上時間。輪流分讓各份拿到相近數量、挑選順序前段後段都有;合併快篩走得通的壞法快、退回逐支的慢,哪份分到較多慢的事先不知道。手動驗收 S14 記下各份秒數差;差超過三成就回頭考慮依「上次判法」加權分。
- **Gradle 背景程序**:每份一個 Gradle 背景程序(忙的背景程序不能接第二個建置,官方:沒有閒置又相容的就開新的),跑完閒置 3 小時才自己停;收尾印提示(〈範圍〉7)。
- **Gradle 使用者家目錄共用**:官方說依賴快取用檔案鎖,同一台機器上多個 Gradle 程序可以同時用;放在網路磁碟或容器裡的家目錄會鎖逾時——這種環境不要打開平行。各份是不同的專案資料夾,專案層的 `.gradle/` 各一份。
- **容器與限額**:CPU 看行程親和性與 cgroup v2 各層的 `cpu.max`;cgroup v1 或其他限額機制讀不到,會照宿主值算多。記憶體不進公式,提醒句讀 cgroup v2 的 `memory.max`;容器裡記憶體較緊時請把 `share_cpus` 設大(少開份數)或不打開平行。
- **Kotlin 編譯背景程序**:JVM 參數相同時各份共用一個(官方:可被不同 Gradle 背景程序與多個同時的編譯共用);量到的 4874MB 是整機 Java 合計,每份實際用量沒有單獨量過。
- **建置快取**:專案開了 `org.gradle.caching` 時,兩份的乾淨基準輸入相同,後一份可能直接取回前一份的測試結果;結果跟重跑相同,單份時同一份基準也會被後面的呼叫取回,不是新風險。
- **覆蓋續跑快取資料夾共用**:同一個程式內容指紋就是同一個資料夾;每支測試的覆蓋檔用 `_write_bytes_atomic` 原子寫入,兩份同時量同一支只是多量一次,內容相同、後寫的蓋前寫的。
- **治理帳同時追加**:改成整行一次 `os.write` 附加之後,`O_APPEND` 保證每次寫都從當下的檔尾開始,但 POSIX 不保證兩個程序的位元組不交錯(PIPE_BUF 的保證只管管線、不管一般檔);Linux 上實務上常成立,FreeBSD 郵件串則明講 O_APPEND 擋不住交錯(見〈天花板〉),S19 用真程序在本機驗。帳尾換行檢查與寫入之間別份可能插入一行,但每份寫的都是完整的一行(結尾有換行),不會讓檢查看到半行。各份寫的行不重疊。
- **git 工作樹同時建**:各份的工作樹資料夾都叫 `wt`;git 取登記名時用 mkdir 迴圈、撞名就加編號,建立期間在登記資料夾寫 `locked`(內容 initializing)擋同時的 prune。清殘骸:choice-kill 帶臨時配方呼叫 `cmd_guard_kill`,開樹時現行就會清超過一天的 `lumos-kill-*`(`sweep_repo` 在 `recipes_override` 有給時打開);同時開的兄弟份那時只建了幾秒,不會被清。走筆記配方的 guard kill 不清。平行不新增工作樹清掃,只多清自己的 `lumos-ckshard-*`。
- **只對主程序喊停**(對話工具逾時、`kill <主程序>`):子程序沒收到訊號,正在跑的那次合併快篩不會當場收(那是第一個訊號的回呼做的事),要等它跑完、到下一個配方之間看到停止檔才停;最壞多等一次合併快篩的長度。
- **主程序被強制離開**(第二個訊號)或被 SIGKILL:子程序照樣在下一個配方之間看到停止檔(暫存資料夾沒被刪)或照自己收到的訊號停;它之後印字時管線已斷,Python 丟 BrokenPipeError,走例外收尾(工作樹在 `_isolated_worktree` 的 finally 收),已判完的帳照記,interrupted 那筆 run 可能來不及記。`lumos-ckshard-` 暫存資料夾留下,一天後由下一次平行呼叫開跑時清。
- **子程序被 SIGKILL 或當掉**:它自己的收尾不會跑,測試程序跑到 `_kill_run` 的逾時才結束、工作樹等一天後的清殘骸——跟單份被 SIGKILL 時一樣(〈不做〉)。
- **磁碟**:每份一棵工作樹加建置資料夾,磁碟不進份數公式;跑到一半磁碟滿,編譯任務失敗會判「壞法編不過」(跑不出結果),不會判殺掉;測試行程寫檔失敗而紅的,`_kill_attribute` 要在輸出裡對到那支測試的失敗才算殺掉,仍可能誤判——這是單份也有的風險,多份只是放大機率。S14 記下一份的磁碟用量。
- **共用的外部資源**:同一台機器上兩份的測試若都去開同一個本機埠或寫同一個家目錄檔,會互相干擾(Stryker 文件明講沙盒不隔離這種資源、要用工作者編號分開)。子程序的環境帶 `LUMOS_CHOICE_SHARD`,但經 Gradle 背景程序開的測試行程拿不拿得到,看專案的測試設定;本案不保證。專案的測試有這類共用資源時不要打開平行。
- **輸出交錯**:各份的行交錯出現,每行有「[k/N] 」前綴、一行一次寫出,不會半行混在一起;同一份內的順序不變。平行時標準錯誤併進標準輸出,用 `2>` 分流的呼叫端看不到分開的警告。子程序輸出有不合法的 UTF-8 位元組時換成替代字元,不讓轉印出錯。「存活與分類」由各份各印一段,不合成一張。
- 已排除:金流:只在本機跑測試,不碰任何付款或扣款
- 已排除:對外送出:不連網、不寄送,子程序只在本機開
- 已排除:不可逆:只多開子程序與隔離工作樹,各自收尾刪掉;設定改回 1 就回到單份
- **守衛面(碰到)**:choice-kill 的判定是推送前那一道讀的紀錄。每個壞法的判法不變(每份就是現行單份路徑),改的是誰去跑、何時跑,以及整次回傳碼改由主程序照單份同一條規則合成(〈範圍〉7);最壞情況是同時跑造成的干擾讓測試紅、壞法被誤判殺掉,讓一個沒守住的選擇點通過推送閘——帳上讀不出這種錯,只靠 S4 的平行對單份比對(假執行器)、S14 與 REVISIT 的逐筆比對守。
- **併發**:多個程序、各寫不重疊的帳;不支援兩個主程序同時對同一個 repo 跑平行(兩邊會挑到同一批行、各記一筆,下次以最新一筆為準,不壞帳但白跑;單份時也是如此)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 份數用整數旋鈕、建議值介於 1 與 CPU 數之間 | PIT FAQ:多開執行緒加速,最佳值通常介於 1 與 CPU 數 | https://pitest.org/faq/ |
| 每份是一個程序、不是執行緒;沙盒不隔離共用外部資源、工作者帶編號環境變數 | Stryker 平行工作者文件:用 `--concurrency` 開工作者程序;沙盒不隔離測試執行器;`STRYKER_MUTATOR_WORKER` | https://stryker-mutator.io/docs/stryker-js/parallel-workers/ |
| 每份要有自己一份程式碼(隔離工作樹) | cosmic-ray 分散式教學:每個工作者有自己一份受測程式碼,共用一份會讓壞法互相干擾 | https://cosmic-ray.readthedocs.io/en/stable/tutorials/distributed/index.html |
| 隔離沒有 fork 的平台另作處理 | mutmut:fork 隔離只在 POSIX,Windows 每個壞法開新 Python 程序 | https://github.com/boxed/mutmut |
| 停止用旗標、跟強制訊號分開 | AMD Infera 優雅關機:先移出路由、做完已接的工作再停;NVIDIA Dynamo:用 `shutdown_event` 旗標發起取消,強制離開只當備援 | https://rocm.docs.amd.com/projects/infera/en/latest/features/graceful_shutdown.html 、https://docs.nvidia.com/dynamo/v1.0.0/user-guides/fault-tolerance/graceful-shutdown |
| 主程序不轉送 SIGINT | parallel_tests 那次修正:Ctrl-C 時子程序一次從 shell、一次從父程序的處理器收到兩個 SIGINT,會妨礙子程序好好收尾 | https://github.com/grosser/parallel_tests/pull/889 |
| 終端的 Ctrl-C 送給整個前景程序群組 | 哈佛 CS61 shell 中斷講義;Bash 手冊〈Signals〉:限定條件——沒開 job control 時(例:腳本裡),shell 與它跑的指令在同一個程序群組,鍵盤產生的訊號一起收到;開了 job control 時前景工作自成一組 | https://cs61.seas.harvard.edu/site/2022/ShellInt/ 、https://www.gnu.org/software/bash/manual/html_node/Signals.html |
| 子程序與父程序都收到 SIGINT 時各自怎麼處理 | Martin Cracauer〈Proper handling of SIGINT/SIGQUIT〉 | https://people.freebsd.org/~cracauer/homepage-mirror/sigint.html |
| 每份一個 Gradle 背景程序、閒置 3 小時、`--stop` 停同版全部 | Gradle Daemon 文件:沒有閒置相容的就開新的;閒置 3 小時停;`--stop` 停同一版的全部背景程序 | https://docs.gradle.org/current/userguide/gradle_daemon.html |
| 共用 Gradle 使用者家目錄可同時建置(網路磁碟、容器除外) | Gradle 依賴快取文件:檔案鎖讓多個 Gradle 程序可同時使用,前提是程序間能溝通 | https://docs.gradle.org/current/userguide/dependency_caching.html |
| 不注入 `org.gradle.workers.max` | Gradle 建置環境文件:預設等於 CPU 數,寫在專案的 gradle.properties | https://docs.gradle.org/8.2/userguide/build_environment.html |
| Kotlin 編譯背景程序跨建置共用 | Kotlin 編譯與快取文件:預設策略可被不同 Gradle 背景程序與多個同時的編譯共用,JVM 參數不同才另開 | https://kotlinlang.org/docs/gradle-compilation-and-caches.html |
| git 工作樹同時建不撞 | git worktree 文件與 `--lock` 那次改動:add 建立期間持有鎖、寫 initializing 擋 prune | https://git-scm.com/docs/git-worktree 、https://code.googlesource.com/git/+/e31159746e30a24d7064bf30491ccd73444eb00a%5E1..e31159746e30a24d7064bf30491ccd73444eb00a/ |
| 同時寫帳:整行一次 write 附加,POSIX 不保證不交錯 | nullprogram〈Appending to a File from Multiple Processes〉:O_APPEND 讓每次寫從檔尾開始,但兩個程序的位元組「不一定連續」,PIPE_BUF 不適用一般檔、只是在 Linux 上常常成立;FreeBSD 郵件串:O_APPEND 擋不住兩個寫者交錯 | https://nullprogram.com/blog/2016/08/03/ 、https://lists.freebsd.org/pipermail/freebsd-questions/2021-June/294206.html |
| 可用核數只看親和性,要另讀 cgroup 限額 | Python 文件 `os.process_cpu_count()`:回傳目前行程可用的邏輯 CPU 數,可能因 CPU 親和性而小於 `cpu_count()`;文件沒提 cgroup 的 CPU 配額;本機 macOS 實查 `help(os.process_cpu_count)` 就是 `cpu_count` | https://docs.python.org/3/library/os.html#os.process_cpu_count |
| CPU 與記憶體限額讀 cgroup v2,限額可設在祖先 | Linux 核心 cgroup v2 文件:`cpu.max` 是「配額 週期」兩個數、配額為 `max` 表示不限;`memory.max` 是記憶體硬上限、沒設限是 `max`;控制器階層由上往下套用,限額可以設在祖先那層 | https://docs.kernel.org/admin-guide/cgroup-v2.html |
| 份數上限、每份估計、預期加速 | 單份 CPU 平均 105%、峰值 458%、整機 Java 合計記憶體峰值 4874MB、整批 4574 秒中前置 93 秒 | [[Verification/2026-12-03_選擇點平行前置量測]] |
| 旋鈕、等待、程序登記形狀 | 合約測試閘同時跑:`bound_tests.parallel`、daemon 工作執行緒、`_BtProcs` | [[Projects/合約測試閘並行執行_計劃]]、[[Systems/bound-tests-gate]] |
| 分配不均是真的會發生 | 本 repo CI 照名字輪流分片,各台 6.1–14.3 分不等 | [[Systems/bound-tests-gate]] |
| 平行要等量測、拆出另開 | 使用者 2026-11-23 裁定兩個都做、平行拆開另開;「先量現況再設計」 | 使用者 2026-12-03:「先量現況再設計」 |
| 上一版的 19 條發現 | 第一輪設計審各席報告與收貨紀錄 | `governance/review-reports/選擇點變異加速/r1-intake.md` |

## 驗收條款

- [S1] 當 `.lumos/config.json` 的 `choice_kill.parallel` 沒寫、為 1、0、負數、布林、小數、字串或大於 16 時,choice-kill 應 只開一份(走現行單份路徑);當它是不合法的值時 應 在標準錯誤印一行提醒、同一個值同一個程序只印一次;`share_cpus` 不是正整數而 `parallel` ≥ 2 時 應 照預設算並提醒一行;合約測試閘的 `bound_tests.parallel` 在同一組值下的份數與提醒 應 跟改動前逐字相同,`_bound_tests_parallel(repo_root)` 單參數呼叫 應 照舊可用;兩個區塊寫了同一個錯值時 應 各提醒一次、各自點名自己的區塊 [test:t_choice_kill_parallel_config_values] [scope:1]
- [S2] 當份數純函式收到設定 3、壞法 7、可用 10 核、每份 5 核時,它 應 回 2 份並說明 CPU 是瓶頸;可用 16 核時 應 回 3;壞法 1 個時 應 回 1;可用核數讀不到或在 Windows 時 應 回 1 並給出原因;讀資源那支在 `process_cpu_count` 是 10、自己那層 `cpu.max` 是 `400000 100000` 時 應 回 4,是 `max 100000` 時 應 回 10;自己那層缺 `cpu.max`、父層是 `200000 100000` 時 應 回 2,每一層都缺時 應 回 10;`cpu.max` 是 `0 100000`、`abc` 或 `100000 0` 時 應 讓份數變 1 並印原因;份數 ≥ 2 時 應 印一行記憶體提醒,cgroup `memory.max` 是 8GB 而 2 份時 應 印「可能不夠」 [test:t_choice_kill_shares_cap] [scope:1]
- [S3] 當 7 行要分給 3 份、使用者給 `--cov-audit 2` 時,分配 應 照挑出順序輪流(第 1、4、7 行給第 1 份,第 2、5 行給第 2 份,第 3、6 行給第 3 份),每行恰好一次,三份子程序指令 應 都帶 `--cov-audit 2`、每行一個 `--only=<檔>:<行>`,其餘旗標照〈用詞〉的沿用與替換;使用者原給的 `--only` 行 應 不出現在子程序指令裡;另案有一行經 `_choice_loc_parse` 解析回來不等於原本的(檔, 行)時,整次 應 退回單份並印原因 [test:t_choice_kill_shard_slices] [scope:2]
- [S4] 當讀資源那支被換成固定回 10 核,同一組 6 個壞法分別以 `parallel` 1 與 2 跑時,兩次每個壞法的判定與殺掉它的測試 應 相同;平行那次治理帳 應 恰好有 6 筆 choice-kill 判定(行指紋不重複)與 2 筆 run(`shard` 是 1/2 與 2/2、`batch` 相同),執行紀錄 應 有兩個不同的隔離工作樹路徑且時間重疊,結束後 應 沒有留下工作樹、測試程序與 `lumos-ckshard-` 資料夾;另案帳上這個版本有一筆覆蓋抽查判錯時,兩次 應 都改跑全部守的測試、判定相同 [test:t_choice_kill_parallel_matches_single] [scope:3]
- [S5] 當子程序的環境已帶 `LUMOS_CHOICE_SHARD`、而設定 `parallel` 是 4 時,它 應 走單份路徑、不再開任何子程序;另案只帶 `LUMOS_CHOICE_SHARD` 而缺 `LUMOS_CHOICE_SHARD_OUT`(另案 `LUMOS_CHOICE_SHARD_SECS` 是 `abc`)時,它 應 印一行原因、走單份、run 那筆不帶 `shard`、不寫結果檔、也不開子程序;另案批次編號不是 12 碼十六進位時,run 那筆 應 不帶 `batch` [test:t_choice_kill_shard_no_recursion] [scope:3]
- [S6] 當平行跑完時,每份的每一行輸出 應 帶「[k/N] 」前綴出現在主程序的標準輸出,含子程序結束前印的最後一行;各份的「存活與分類」 應 各自帶份前綴出現、只列那份的行;「下一步」與「統計」行 應 各只出現一次而且不帶前綴;統計行的殺掉、存活、跑不出結果數 應 等於各份結果檔相加,而且帶整批牆上秒數;範圍裡有一支算不出選擇點的檔時,那句警告 應 只出現一次(主程序印)、整次 rc 應 是 2;守的測試有一支查不到所在檔時,「守的測試…在測試路徑裡找不到所在檔」那句 應 只出現一次;另案子程序輸出帶不合法的 UTF-8 位元組時,那一行 應 以替代字元轉印、其餘照常 [test:t_choice_kill_parallel_output_relay] [scope:7]
- [S7] 當兩份同在主程序的程序群組、跑到一半對整個群組送一個 SIGINT(模擬終端 Ctrl-C;另案改送 SIGHUP、另案改送 SIGTERM)時,每份 應 恰好收到一個那個訊號、主程序 應 不送任何訊號給子程序、停止檔 應 已建;每份 應 不再開始新的壞法、判完的照記、各記一筆 interrupted 的 run、不走強制結束;主程序 應 rc 2,結束後 應 沒有留下工作樹與測試程序 [test:t_choice_kill_parallel_interrupt] [scope:5]
- [S8] 當對整個群組送兩個 SIGINT 時,每份 應 走強制結束、收掉自己的測試程序群組並印留下的工作樹路徑,主程序 應 在 15 秒內強制離開、印出含 `git worktree list` 那句的訊息、不留測試程序;當先對整個群組送一個 SIGINT、再只對主程序送一個 SIGTERM 時,每份 應 只收到一個訊號、不走強制結束、停在配方之間並記 interrupted 的 run,主程序 應 強制離開並印那句 [test:t_choice_kill_parallel_interrupt] [scope:5]
- [S9] 當第 2 份子程序跑到一半被 SIGKILL(另一案在記完一個壞法後丟未處理的例外)時,主程序 應 印「第 2 份異常結束」、第 1 份 應 沒收到任何訊號而且照常跑完全部分到的壞法、判完的有帳、它的工作樹與測試程序 應 已收掉,第 2 份已記的帳 應 留著、沒判完的 應 沒有任何紀錄(不補缺結果),整次 rc 2 [test:t_choice_kill_parallel_shard_crash] [scope:6]
- [S10] 當開第 2 份子程序就丟例外(另案第 1 份的轉印執行緒寫輸出時出錯)時,停止檔 應 已建、已開的各份 應 沒收到任何訊號而在下一個配方之間停下、記 interrupted 的 run 並正常結束,主程序 應 刪暫存資料夾、印「平行跑時主程序出錯」、整次 rc 2;另案兩條轉印執行緒都寫輸出出錯時,兩條 應 都改丟棄式讀到 EOF、子程序 應 不卡在寫管線上;當某份的工作樹建不起來時,那份的壞法 應 照現行記跑不出結果、其他份 應 照跑完 [test:t_choice_kill_parallel_launch_error] [scope:6]
- [S11] 當合約測試閘的同時跑改用抽出的共用等待函式後,原有的同時跑條款(結果與循序相同、出錯馬上停、中斷不再派新的、等待不空轉、中斷收程序、開得慢的也收掉、設定值、收尾期限不重算、本 repo 設定合法) 應 照綠 [test:t_bound_tests_parallel_matches_sequential] [test:t_bound_tests_parallel_error_stops_fast] [test:t_bound_tests_parallel_interrupt_stops_dispatch] [test:t_bound_tests_parallel_wait_is_quiet] [test:t_bound_tests_parallel_interrupt_reaps] [test:t_bound_tests_parallel_slow_spawn_reaped] [test:t_bound_tests_parallel_config_values] [test:t_bound_tests_reap_deadline_not_reset] [test:t_bound_tests_parallel_repo_config_valid] [scope:4]
- [S12] 當 `_gov_choice_merge_batches` 收到同一個 `batch` 的兩筆 run(secs 300 與 420、`exhausted_n` 1 與 2、`changed` 都是 40、`cov_skipped` 5 與 7、`ran` 3 與 4)和一筆沒有 `batch` 的 run(secs 900、`changed` 20)時,它 應 回兩筆:合成那筆 secs 420、`exhausted_n` 3、`changed` 40、`cov_skipped` 12、`ran` 7,另一筆原樣;`gov --stats` 應 印「choice-kill 呼叫 2 次」、耗時中位數 660、改動行中位數 30;直接把同批一筆 `ran` 是字串 `"4"`(另案 `batch` 是整數 7)的列交給這支函式時,那一筆 應 照單筆算、不併進批次 [test:t_gov_choice_stats_batch] [scope:8]
- [S13] 當專案設定沒有 `choice_kill` 區塊、或 `parallel` 是 1 而另帶不合法的 `share_cpus` 時,choice-kill 的輸出(不多任何一行)、治理帳欄位(run 那筆不出現 `shard`、`batch`)、訊號處理器裝上的時機與子程序數 應 跟改動前相同 [test:t_choice_kill_parallel_default_off] [scope:1]
- [S14] 當在實驗專案設 `choice_kill.parallel: 2` 重跑一批已有單份紀錄的壞法時,整批牆上秒數 應 不超過同一批單份牆上秒數的 70%;整批每一筆判定 應 逐筆對既有單份帳的判定(殺掉它的測試與判法)相同;並記下各份秒數、整機記憶體峰值與有沒有換頁、一份工作樹加建置資料夾的磁碟用量 [manual:在 Android 實驗專案跑 lumos choice-kill(設定 parallel 2),期間每 5 秒記 ps 的 Java 記憶體與 vm_stat 換頁,收尾 du 一份工作樹;讀治理帳同批 run 的 secs、ran,每一筆判定對同一行、同一壞法、同一守的測試雜湊的單份那筆逐筆比對;沒有單份基準的專案才退回抽 10 個 --only 單份重跑(只抓得到高比例的干擾),寫成 Verification] [scope:1]
- [S15] 當平行跑的範圍裡有 1 行不唯一、1 行上次存活而守的測試沒變、`--max-mutants` 截掉 1 個,兩份都 rc 0 時,主程序 應 照單份的字面各印一行、整次 rc 2;只有帶過去的存活、其餘乾淨時 應 rc 1;兩份都 rc 0 而且沒有這三種行時 應 rc 0 [test:t_choice_kill_parallel_rc_merge] [scope:7]
- [S16] 當子程序在掃描中(還沒進 `_ChoiceKillRun.run`)收到 SIGTERM 時,它 應 不跑任何配方、記一筆 interrupted 的 run、rc 2;當它在 `_choice_kill_report` 寫 run 那筆前收到 SIGTERM 時,run 那筆 應 照記、程序正常結束並寫出結果檔 [test:t_choice_kill_shard_early_signal] [scope:3]
- [S17] 當主程序做完前置檢查時剩下秒數(`--max-seconds` 扣掉 30 秒與已花的秒數)不到 1 秒,它 應 不開任何子程序、印「還有 M 個沒跑」、rc 2;當子程序拿到的 `LUMOS_CHOICE_SHARD_SECS` 比它自己前置花掉的秒數少時,它 應 不跑任何配方 [test:t_choice_kill_parallel_no_time_left] [scope:3]
- [S19] 當 3 個真程序同時對同一份治理帳各追加 300 行(其中每程序各 20 行長 4000 位元組、各 10 行長 9000 位元組)時,讀回的帳 應 恰好有 900 行、每行都能解析成 JSON、內容與寫入的逐行相同;另案用 `_gate_event` 與 `_codeloop_gov_append` 兩個寫入器同時寫 `.governance-log.jsonl` 時 應 同樣逐行讀得回來;另案 `_jsonl_append_line_verified` 的呼叫端(例:`_drift_ledger_append`)寫出的位元組與回傳值 應 跟改動前相同 [test:t_gate_event_concurrent_append] [scope:9]
- [S20] 當兩份裡只有第 2 份的抽查判錯時,只有第 2 份 應 在這個版本改跑全部守的測試,第 1 份 應 照依覆蓋選的子集跑 [test:t_choice_kill_parallel_audit_per_shard] [scope:2]
- [S22] 當系統暫存資料夾裡有一個修改時間 25 小時前的 `lumos-ckshard-` 資料夾與一個 1 小時前的時,平行開跑後 應 只剩 1 小時前那個(加上這次自己建的);當 `--max-seconds` 大於 `_ISOLATED_WT_STALE_SEC − 3600` 時,choice-kill 應 照單份跑並印一行原因 [test:t_choice_kill_parallel_sweep_stale] [scope:3]
- [S25] 當壞法 7、`--max-mutants 2`、設定 4、可用核數充足時,開的份數 應 是 2;當設定是 1 時,`_choice_shard_cpus` 應 一次都沒被呼叫 [test:t_choice_kill_parallel_shares_inputs] [scope:1]
- [S26] 當某份的結果檔少了 `unrun`(另案 `killed` 是 -1、另案 `interrupted` 是 0)時,主程序 應 把那份當異常結束、印「第 k 份異常結束」、整次 rc 2 [test:t_choice_kill_parallel_result_file_validity] [scope:6]
- [S27] 當使用者給的 `--only` 有 5 行、`--max-mutants 3`、平行 2 份時,主程序 應 照單份的字面在標準錯誤印「截掉 2 個」那行警告一次,子程序 應 不再各印一次 [test:t_choice_kill_parallel_truncation_warning] [scope:2]
- [S28] 當寫治理帳那次 `os.write` 只寫出一部分(寫入長度小於整行長度)時,`_gate_event` 應 回寫不進去(False),呼叫端 應 照現行印寫不進去的提醒;另案 `_append_governance_log`、另案 `_codeloop_gov_log`、另案 `_codeloop_gov_append`、另案 `_local_ledger_append` 遇到短寫時 應 同樣算寫不進去;另案帳檔不存在時,新寫法建出來的檔 應 跟舊寫法(`open(…, "a")`)在同一個 umask 下權限相同 [test:t_choice_kill_parallel_ledger_short_write] [scope:9]
- [S30] 當主程序開跑後已花 5 秒、`--max-seconds 600` 時開子程序,傳給子程序的 `LUMOS_CHOICE_SHARD_SECS` 應 是 600 − 30 − 5 = 565(容許 1 秒誤差);子程序前置花了 10 秒時,它的 `max_seconds` 應 是 555(容許 1 秒) [test:t_choice_kill_parallel_deadline_env] [scope:3]
- [S32] 當主程序在開第 2 份之前已收到一個只送給它的 SIGTERM 時,它 應 不開第 2 份,第 2 份分到的行 應 算進「沒跑」、整次 rc 2;另案停止檔建好時第 2 份正好剛開出來,它 應 在第一個配方之前就看到停止檔、一條配方都不跑、記一筆 interrupted 的 run;另案主程序在前置檢查期間、暫存資料夾還沒建時收到 SIGINT,它 應 一份都不開、整批算沒跑、rc 2 [test:t_choice_kill_parallel_no_spawn_after_signal] [scope:3]
- [S33] 當治理帳有 10 筆合格的單份 run(淨秒數各 50)與 10 批合格的平行(每批兩份,淨秒數取大後除以合計 ran 各 30)時,`gov --stats` 應 印「平行批每壞法淨秒數中位數 30 秒(10 批)vs 單份最近 10 筆 50 秒(合格樣本 …)」;合格單份只有 9 筆時 應 印「單份紀錄不足 10 筆,不判」;`ran` 是 0、`ran` 是 3(低於 5)、中斷批、缺 `base_secs` 的舊帳列 應 都不算進去而且不讓指令當掉 [test:t_choice_kill_parallel_net_secs_line] [scope:8]
- [S34] 當主程序已收到一個 SIGINT(各份也已直接收到)之後,第 2 份才沒有結果檔就結束時,主程序 應 把它算中斷、不印「第 2 份異常結束」,整次 rc 2 [test:t_choice_kill_parallel_abnormal_after_interrupt] [scope:6]
- [S35] 當只對主程序送一個 SIGTERM 時,每份 應 沒收到任何訊號、在下一個配方之間看到停止檔而停、各記一筆 interrupted 的 run,主程序 應 等各份結束後 rc 2;只對主程序送兩個 SIGTERM 時,主程序 應 強制離開並印 `git worktree list` 那句,每份 應 不走強制結束、跑完手上那個壞法後看到停止檔才停 [test:t_choice_kill_parallel_stop_file_only_parent] [scope:5]
- [S36] 當某份同時收到一個直接送來的 SIGINT、又看到停止檔時,它 應 只當成第一次中斷(停在配方之間、記 interrupted 的 run),不走強制結束;主程序重複建停止檔兩次 應 都成功、不丟例外 [test:t_choice_kill_parallel_stop_file_idempotent] [scope:5]
- [S37] 當某份異常結束、而主程序沒收過中斷訊號時,異常那份的「沒跑」數 應 等於分給它的行數減去它那幾行這批新增的判定事件數(同一行兩筆判定只算一次、run 與 invalid 事件不算、結果不低於 0);主程序開跑時記的偏移大於結束時帳的長度時,那份 應 退回分到的全部當沒跑並印原因 [test:t_choice_kill_parallel_unrun_count] [scope:6]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | parallel 沒寫、1、0、-2、true、2.0、"2"、17;另案 parallel 2 而 share_cpus 0;另案同組值給 bound_tests.parallel;另案兩個區塊都寫 "4" | 一份;不合法值各印一行提醒、同值只一次;每份估計照預設並提醒;合約測試閘份數與提醒逐字不變、`_bound_tests_parallel(root)` 單參數可呼叫;兩區塊各提醒一次;choice_kill 那句含 `choice_kill.parallel`、bound_tests 那句含 `bound_tests.parallel` | [[Projects/合約測試閘並行執行_計劃]] S2 的同一組值 |
| S2 | (3, 7, 10, 5);16 核;壞法 1;核數 None;os.name nt;cpu.max 400000 100000;max 100000;自己那層缺、父層 200000 100000;每層都缺;0 100000;abc;100000 0;memory.max 8GB、2 份 | 2(CPU);3;1;1 附原因;1 附原因;可用 4;可用 10;可用 2;可用 10;1 份附原因(三案);記憶體提醒「可能不夠」 | 量測:峰值 458%;Linux cgroup v2 文件;本計劃〈範圍〉1 |
| S3 | 7 行、3 份、--cov-audit 2、使用者另給 --only;另案一行解析不回原樣 | [1,4,7]、[2,5]、[3,6];三份都帶 --cov-audit 2;每行一個 --only=;使用者原 --only 不出現;另案退回單份、印原因 | 本計劃〈範圍〉2;〈用詞〉子程序 |
| S4 | 讀資源固定 10 核;6 個壞法、假執行器,parallel 1 對 2;另案帳上有覆蓋抽查判錯 | 判定與殺掉的測試逐筆相同;判定 6 筆;run 2 筆 shard 1/2、2/2 同 batch;兩個工作樹時間重疊;無殘留含 lumos-ckshard-;另案兩次都跑全部、判定相同 | 本計劃第一條 WHY |
| S5 | LUMOS_CHOICE_SHARD=1/2:abc、parallel 4;另案缺 OUT;另案 SECS=abc;另案批次編號 xyz | 單份路徑,子程序數 0;另兩案印原因、走單份、無 shard 欄、無結果檔;另案 run 無 batch 欄 | 本計劃〈用詞〉子程序模式 |
| S6 | 2 份,子程序最後一行印完立刻結束;另案範圍有一支算不出選擇點;另案一支守的測試查不到所在檔;另案輸出含位元組 0xff | 每行帶 [k/N];最後一行在;各份存活清單帶前綴各一段;下一步、統計各一次無前綴;統計等於結果檔相加且帶整批秒數;算不出那句只一次、rc 2;找不到所在檔那句只一次;0xff 換成替代字元 | 本計劃〈範圍〉3、4、7 |
| S7 | 對整個群組送 1 個 SIGINT;另案 SIGHUP;另案 SIGTERM | 每份收 1 個;主程序送 0 個;停止檔已建;判完的有帳;各一筆 interrupted run、沒有強制結束;rc 2;無殘留 | Bash 手冊〈Signals〉;本計劃〈範圍〉5 表格 |
| S8 | 對群組送 2 個 SIGINT;另案群組 1 個 SIGINT 再只對主程序 1 個 SIGTERM | 每份強制結束、印工作樹路徑;主程序 15 秒內離開、印 git worktree list 那句;另案每份只收 1 個、不強制結束、記 interrupted run,主程序強制離開並印那句 | 本計劃〈範圍〉5 表格 |
| S9 | 第 2 份被 SIGKILL;另案記完一個壞法後丟例外 | 印第 2 份異常結束;第 1 份沒收到訊號、照常跑完、有帳、無殘留;第 2 份已記留著、沒判完無紀錄;rc 2 | 本計劃〈範圍〉6;協調者 r3 裁定其他份照常跑完 |
| S10 | 開第 2 份時 Popen 丟例外;另案第 1 份轉印出錯;另案兩條轉印都出錯;另案第 2 份 worktree add 失敗 | 停止檔已建;已開的沒收到訊號、在配方之間停、記 interrupted;暫存資料夾刪掉;印主程序出錯;rc 2;兩條都改丟棄式、子程序不卡;另案第 2 份記跑不出結果、第 1 份照跑完 | 本計劃〈範圍〉4、6 |
| S11 | 合約測試閘既有九支同時跑相關測試 | 照綠 | [[Projects/合約測試閘並行執行_計劃]] S1–S7 |
| S12 | 同 batch 兩筆:secs 300、420,exhausted_n 1、2,changed 40、40,cov_skipped 5、7,ran 3、4;無 batch 一筆 secs 900、changed 20;另案直接給函式 ran "4";另案 batch 7 | 合成一筆 secs 420、exhausted_n 3、changed 40、cov_skipped 12、ran 7;呼叫 2 次;耗時中位數 660;改動行中位數 30;壞型別那筆照單筆算 | 本計劃〈範圍〉8 合成規則;`_gov_event_types_ok` 是第一道 |
| S13 | 設定沒有 choice_kill 區塊;另案 parallel 1、share_cpus "x" | 輸出不多一行、帳欄位、處理器裝上時機、子程序數與改動前相同 | 使用者 2026-11-23 裁「預設不改現行為」 |
| S14 | 實驗專案一批已有單份紀錄的壞法、parallel 2 | 整批秒數 ≤ 單份 × 0.7;每筆判定與單份帳相同;記下記憶體、換頁、磁碟 | [[Verification/2026-12-03_選擇點平行前置量測]];設計審 r2 G1、G4 |
| S15 | 1 行不唯一、1 行帶過去存活、截掉 1 個、兩份 rc 0;另案只有帶過去存活;另案都沒有 | 三種行各印一行、rc 2;rc 1;rc 0 | `_choice_kill_report` 的 rc 規則 |
| S16 | 子程序掃描中收到 SIGTERM;另案寫 run 那筆前收到 | 不跑配方、interrupted 的 run、rc 2;另案 run 照記、有結果檔 | 本計劃〈範圍〉3 |
| S17 | 前置檢查後剩下不到 1 秒;另案子程序拿到的秒數比自己前置花的少 | 不開子程序;印還有 M 個沒跑;rc 2;另案不跑配方 | 本計劃〈範圍〉3 時限 |
| S19 | 3 個程序各追加 300 行,各含 20 行 4000 位元組、10 行 9000 位元組;另案 _gate_event 與 _codeloop_gov_append 同時寫;另案 _drift_ledger_append 寫一筆 | 900 行全在、每行可解析、內容逐行相同;另案同樣讀得回;另案位元組與回傳值跟改動前相同 | 本計劃〈範圍〉9;nullprogram 附加寫入文 |
| S20 | 兩份,只有第 2 份抽查判錯 | 第 2 份改跑全部;第 1 份照子集 | 本計劃〈範圍〉2 每份各自抽 |
| S22 | lumos-ckshard- 資料夾 25 小時前一個、1 小時前一個;另案 --max-seconds 大於 `_ISOLATED_WT_STALE_SEC − 3600` | 只刪 25 小時前那個;另案照單份跑、印原因 | `_isolated_worktree_sweep`、`_ISOLATED_WT_STALE_SEC` |
| S25 | 壞法 7、--max-mutants 2、設定 4;另案設定 1 | 2 份;讀資源呼叫 0 次 | 本計劃〈範圍〉1 |
| S26 | 結果檔缺 unrun;另案 killed -1;另案 interrupted 0 | 三案都當異常結束、rc 2 | 本計劃〈用詞〉結果檔讀得懂 |
| S27 | 使用者 --only 5 行、--max-mutants 3、2 份 | 標準錯誤印「截掉 2 個」一次;子程序不印 | `_choice_kill_add_todo` 字面;本計劃〈範圍〉2 |
| S28 | _gate_event 的 os.write 寫出長度小於整行;另案 _append_governance_log、_codeloop_gov_log、_codeloop_gov_append、_local_ledger_append 各自短寫;另案帳檔不存在 | 回 False、印寫不進去;另四案同樣算寫不進去;另案新檔權限與舊寫法相同 | `_local_ledger_append` 核長度判法;`_regular_own_fd` 的 0o666 |
| S30 | 已花 5 秒、--max-seconds 600;子程序前置 10 秒 | SECS = 565(±1);子程序 max_seconds = 555(±1) | 本計劃〈範圍〉3 時限 |
| S32 | 開第 2 份之前主程序已收到 1 個只送給它的 SIGTERM;另案停止檔建好時第 2 份剛開出來;另案前置檢查時收到 SIGINT | 第 2 份不開、它的行算沒跑、rc 2;另案第一個配方前就停、不跑配方、記 interrupted run;另案前置檢查時收到 SIGINT:一份都不開、rc 2 | 本計劃〈範圍〉3、5 |
| S33 | 10 筆合格單份淨秒數 50、10 批合格平行淨秒數 30;另案合格單份 9 筆;另案 ran 0、ran 3、中斷批、缺 base_secs 的列 | 印 30 對 50 那行並附合格樣本數;另案印不足 10 筆不判;另案那幾列不算、指令不當掉 | 本計劃〈範圍〉8;RETIRE-IF |
| S34 | 主程序先收 1 個 SIGINT,之後第 2 份沒有結果檔就結束 | 算中斷;不印異常那句;rc 2 | 本計劃〈範圍〉6 |
| S35 | 只對主程序送 1 個 SIGTERM;另案送 2 個 | 各份收 0 個、看到停止檔停、各記 interrupted run、rc 2;另案主程序強制離開印那句、各份跑完手上那個壞法才停、不強制結束 | 本計劃〈範圍〉5 表格;AMD Infera、NVIDIA Dynamo 旗標式停止 |
| S36 | 某份收到 1 個直接的 SIGINT 又看到停止檔;主程序建停止檔兩次 | 只算第一次中斷、記 interrupted、不強制結束;兩次建都成功 | 本計劃〈用詞〉停止檔 |
| S37 | 第 2 份異常、分到 5 行、帳上新增那幾行判定 3 筆(其中一行兩筆)與 1 筆 invalid;另案偏移大於帳長 | 沒跑數 = 5 − 2 = 3;另案 5、印原因 | 本計劃〈範圍〉6 |

## 回退

- 先關不還原:專案設定拿掉 `choice_kill` 區塊或把 `parallel` 改成 1,行為回到單份(S13 守)。這個設定在消費專案、不在本 repo,改它不動本 repo 的代碼審留痕。
- 還原程式:功能壓成一個提交,單一提交還原即可。`shard`、`batch` 是新欄位,還原後的讀者不認得就忽略;`gov --stats` 的批次合成跟著還原,已寫進帳的平行 run 會逐筆各算:呼叫次數偏多,同批的耗時、`exhausted_n`(只剩最後一份的值)、`changed` 中位數(重複計)、`cov_*` 也各算各的——統計會失真,但帳本身不會壞、不會讓任何指令出錯。
- 合約測試閘那段抽出共用等待函式若出問題,可以單獨還原那一段(S11 是它的守衛),choice-kill 的平行要跟著關。
- 治理帳單次寫出(〈範圍〉9)可以單獨還原回文字模式寫;帳的格式不變,新舊寫法寫出的行一樣。

## 天花板

- 加速上限受最慢那一份與前置 93 秒限制;份數上限受每份 CPU 峰值限制,這台是 2;2 份開頭同時編譯時會略超過整機核數。
- 每份估計(5 核)與預期表都來自一個專案、12 個壞法的單份量測,沒有實跑過平行;4874MB 是整機所有 Java 程序的合計,每份用量沒有單獨量過,記憶體與磁碟都沒進份數公式。S14 是第一次實量。
- **不做比單份更強的收尾保證**:子程序被 SIGKILL 或當掉時,測試程序跑到 `_kill_run` 的逾時才結束、工作樹等一天後的清殘骸;同時開 N 份時,這種殘留最多是單份的 N 倍。
- **主程序被強制離開時**(第二個訊號),子程序那時印的留下工作樹路徑可能來不及被轉印;主程序離開前印一行「子程序留下的工作樹可用 `git worktree list` 找 `lumos-kill-*`」代替。
- **只對主程序送了兩次訊號時**,子程序沒收到任何訊號,不會強制結束:它跑完手上那個壞法(最多一個壞法的逾時上限,或一次合併快篩的長度)、在下一個配方之間看到停止檔才停;主程序那時已經離開,子程序之後印字會因管線斷掉丟例外,interrupted 那筆 run 可能來不及記。
- 同時跑能不能保證判定跟單份相同,取決於專案測試會不會共用外部資源;工具不檢查這件事。**假判定在帳上讀不出來**(帳上沒有欄位把平行判定跟單份重跑配對),最危險的方向——干擾讓測試紅、壞法被誤判殺掉——也不會被任何機制自動重跑;只靠 S14 與 REVISIT 的逐筆比對守,所以不放進 RETIRE-IF。沒有單份基準的專案只能抽 10 個,只抓得到高比例的干擾。
- 多份同時寫治理帳不交錯:POSIX 對一般檔的附加寫沒有正式的原子保證,PIPE_BUF 的保證只適用管線;Linux 上實務上常成立(nullprogram);FreeBSD 郵件串說 O_APPEND 只保證從檔尾寫、擋不住兩個寫者交錯;macOS 沒查到文件。所以這是實測撐的、不是規格撐的:S19 在本機驗,換平台或換檔案系統(網路磁碟)要重驗。
- 抽查每份各抽 a 行加 1 行條款行,整批最多抽 N 倍;每支抽到的行要跑全部守的測試,N 份時抽查的額外耗時也最多 N 倍。**抽查判錯只影響當份**:同批別份照依覆蓋選的子集跑,判錯的消息要到下一次呼叫才全面生效;方向是多報存活(少跑測試的那份可能把該殺掉的判成存活),不會多報殺掉。

REVISIT:2027-02-28 照 S14 在實驗專案量到的數字改 `share_cpus` 的預設值,依量到的每份記憶體與磁碟用量決定要不要把它們加回份數公式,並把〈為什麼〉的預期表改成實測值;各份秒數差超過三成就評估依上次判法加權分配;把那一批平行判定逐筆對同一批的單份帳(殺掉它的測試與判法),有任何一筆不同就把專案設定改回 1

## 前一版發現的處置

上一版是拆開前的合併版快照(同一程序多執行緒、共用基準表、`--jobs`);卷證在 `governance/review-reports/選擇點變異加速/`。代號是第一輪各席的發現編號:rs=資源席、i=整合席、a=架構對齊席、b=邊界席、c=正確性席、rb=回滾席,原文在同資料夾的 `r1-<席>-sonnet.md`,收貨分組在 `r1-intake.md`。

- rs1:主程序沒有判定迴圈,只轉印與等待;主程序出錯時建停止檔、等各份停在配方之間再往外丟,每份的測試程序群組與工作樹由那份自己的現行收尾收;等待本身又出錯才用 `_BtProcs.reap`,被收掉的那份留下的交給單份既有的收尾(S10)。
- rs2:不再適用——工作樹建不起來時那份照現行記「跑不出結果」、rc 2,本來就不是「那份當掉」;其他份照跑(S10)。
- rs3:不再適用——沒有「先等第一份量好基準」;各份同時開跑、各量各的,中斷時各份照自己的第一個訊號或停止檔處理。
- rs6:不再適用——不再比對登記中的路徑;choice-kill 開樹時現行的清殘骸只清超過一天的,同時開的兄弟份那時只建了幾秒。
- rs7:主程序不判定;每份的讀取執行緒讀到檔尾才結束、主程序等全部讀取執行緒結束才印合計,最後一行不會漏(S6)。
- rs8:記憶體與磁碟先不進份數公式(每份用量沒單獨量過),份數只看 CPU;份數 ≥ 2 時印記憶體提醒,S14 量到再決定加回(REVISIT)。
- i6:不再適用——每份自己量基準,基準含那份的冷編譯,逾時照現行「基準 × 5、至少 20 秒」。
- i8:改用 `_BtProcs` 開子程序並在等待出錯時收;每份裡的測試程序照舊登記在那份自己的 `_KILL_RUN_LIVE`,中斷時由那份自己收。
- i9:份數上限寫成純函式,測試直接給核數(S2);整合測試換掉讀資源那支、固定回 10 核,真開 2 份(S4);每份估計只收正整數,其他照預設並提醒(S1)。
- i12:不再適用——沒有共用基準表;各份的基準輸出遮的是各份自己的工作樹路徑。
- a3:旋鈕改成 `.lumos/config.json` 的 `choice_kill.parallel`,跟 `bound_tests.parallel` 同一支解析、同一個範圍(2–16)、同一個不合法處理(當 1、提醒一行);不再有 `--jobs` 與環境變數旋鈕(S1)。
- a4:子程序登記用 `_BtProcs`;等待用從合約測試閘抽出的同一支(daemon 工作執行緒、主流程逐條等 0.1 秒、出錯不再派新的);主程序自己出錯時建停止檔、各份停在配方之間,等於「不再派新的壞法」(S10、S11)。跟它不同的兩點:①分配是一次切好、不是邊跑邊取——`cmd_guard_kill` 的配方清單開跑就定,邊跑邊取等於每取一個開一棵新樹(既有否決),理由寫在〈不做〉;②某份異常結束時其他份照常跑完(各份的帳互不相依,某份異常不影響別份的判定;協調者 r3 裁定)。
- b1:份數至少 1(1 就是現行單份路徑),壞法 1 個也只開 1 份;Windows 與讀不到核數一律 1 份並印原因(S2)。
- b2:不再適用——沒有共用基準表;合併基準在每份自己的 `_KillMerge` 裡照現行以平台為鍵。
- b8:不再適用——每份的逾時都照自己的基準,只剩一種說法。
- b10:不再適用——每份就是現行 choice-kill;全部沒有配方的壞法在 `_ChoiceKillRun.run` 直接判、不呼叫 `cmd_guard_kill`,不會印擋下回 2。
- c8:每份照現行:決定性的列當場記帳;那份正常結束時照現行補記缺結果;那份異常結束時已記的留著、沒判完的不補(跟現在單份被殺一樣,S9)。
- rb6:同 c8 的處置,S9 兩案都驗。
- rb7:不再適用——沒有「基準量好了」的旗號,各份不互等。
- 主程序只用停止檔、不送訊號也不收群組,第二輪 C5「被主程序自己收掉、沒收到 TERM 的份被當成異常」這類情形自然消失。

## 審計修正紀錄

- r1(2026-12-03):設計審第一輪 6 席共 30 條、blocking 11;改了抽查(每份各帶原本的 `--cov-audit`)、結尾重掃(`only=None`、靜音、整數回傳不改 rc)、停止流程(段數冪等、就緒標記、停止中旗標、第二段等 EOF 與結束、現場清單收孤兒)、暫存資料夾收尾、治理帳統計先合成同批、治理帳整行一次 `os.write`、RETIRE-IF 拿掉讀不到的假判定條件、份數讀數(截斷後壞法數、`process_cpu_count`、cgroup)、結果檔讀得懂的定義、相容與輸出、絕對截止時間與子程序旗標;卷證 `governance/review-reports/選擇點變異平行/`。
- r2(2026-12-03):設計審第二輪 6 席共 28 條、blocking 8;**停止流程換形狀**——連兩輪 major(本輪 C1、C2、C3、R1、A3)後,子程序改成不開新 session、留在主程序的程序群組,終端 Ctrl-C 直接到每一份、照單份現行處理,主程序只照次數轉送外部 SIGTERM;整塊拿掉就緒標記、`.live` 現場清單、已送段數與 `send(份, 段)`、`_BtProcs` 停止中旗標、第二段等 EOF、第三段收樹、`on_force`、`_CHOICE_SHARD_TERM_WAIT`、`_CHOICE_SHARD_FORCE_WAIT`。因換形狀而撤的條款:S23(現場清單)、S24(第二段等 EOF)、S29(就緒標記)、S31(popen 中補送);照新形狀改寫的條款:S7、S8、S9、S10(另新增 S32 收過訊號不開、S33 淨秒數那行)。其餘:五個版控帳寫入器共用單次寫出並照舊權限、清舊直接呼叫 `_isolated_worktree_sweep`、時限太長不開平行、S14 改逐筆比對與 70% 通過線、1.15 標無依據、記憶體與磁碟拿出公式(撤 S25 的磁碟案與 `_CHOICE_SHARD_DISK_MB`)、CPU 另讀 cgroup `cpu.max`、分疊後驗 `--only` 解析回原樣、子程序模式三個環境變數都要讀得懂、時限改用 monotonic 剩下秒數、各結束路徑的最壞等待表、異常那份的沒跑數、子程序不重印兩種警告、重掃靜音蓋到「擋下:」、轉印以位元組解碼、同批合成函式點名並處理壞型別。
- r3(2026-12-03):設計審第三輪 6 席共 32 條、blocking 19;**再換停止形狀:冪等停止檔**——停止流程連三輪 major(本輪 21 條,含三席實跑確認 `pthread_sigmask` 擋不住主執行緒的 Python 訊號處理器),主程序最外層就設延後模式、收到任何中斷訊號只建停止檔、完全不轉送訊號,子程序在每個配方之間(含第一個之前)看停止檔;拿掉轉送計數 e、a、d 與目標段、`on_each`、`pthread_sigmask`、某份異常代送(其他份照常跑完)、每圈檢查;主程序出錯改成建停止檔、所有轉印執行緒印字出錯都改丟棄式讀到 EOF;強制離開時印 `git worktree list` 那句。因換形狀而撤的:結尾重掃連帶 `quiet` 參數與 S18、S21;照新形狀改寫的:S7、S8、S9、S10、S32、S34;新增 S35(只對主程序喊停)、S36(停止檔冪等)、S37(異常那份的沒跑數)。其餘:寫帳清單拿掉 `_drift_ledger_append`、共用函式從 `_local_ledger_append` 抽出、S19 改配對 `_gate_event` 與 `_codeloop_gov_append`;淨秒數只取合格列並附樣本數;讀入層先丟壞型別;`unrun` 只數判定事件、依行去重、夾 0、偏移失效退回全部;cgroup 缺檔往上找祖先、內容壞掉算 1 份;記憶體提醒讀 `memory.max`;平行門檻改一天減一小時;CS61 連結換 2022 版、Bash 手冊寫明限定條件。編排者依使用者 2026-12-03「無人值守,你接手吧」破例開 r4(加世界鏡頭席)。卷證 `governance/review-reports/選擇點變異平行/r3-intake.md`。
