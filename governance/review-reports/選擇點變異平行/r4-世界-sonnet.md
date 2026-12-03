severity: major

## W1 外部 `timeout` 指令會讓主程序收到兩個訊號,一次正常的停止變成強制離開
severity: major
blocking: 是

白話:`timeout` 到期時先對主程序喊一聲,又對整個群組再喊一聲。設計把第二個訊號當成「使用者再按一次」,主程序就會直接離開。

- **查到的事實**:GNU coreutils 的 `timeout.c` 在到期或收到訊號時,先 `send_sig (monitored_pid, sig)`,再(沒帶 `--foreground` 時)`send_sig (0, sig)` 送給自己的整個程序群組。註解是「The normal case is the job has remained in our newly created process group, so send to all processes in that」。它一開頭就 `setpgid (0, 0)`,把指令和所有子孫放進自己的新群組。
- **主程序**:`timeout N lumos choice-kill` 時,主程序收到兩次 SIGTERM,一次直接送、一次經群組送。
- **子程序**:只經群組收到一次。
- **不確定的地方**:兩個訊號會不會被 Python 合併成一次,看主執行緒多快跑 Python 層處理器。這是競態,我沒實測(本機沒有 `timeout` 也沒有 `gtimeout`)。
- **處理器怎麼數**:`scripts/lumos` 的 `_situation_rule_signals` 裡 `_on` 是每次 Python 層呼叫就 `st.got.append`,`len(st.got) >= 2` 就 `_situation_rule_force_exit`。
- **失敗場景**:
  - 一次逾時的 `timeout` 讓主程序有時照第一次中斷收尾,有時直接 `os._exit` 並印 `git worktree list` 那句。
  - 離開後,子程序(收到一個群組訊號,正常停)印字時管線已斷,走 BrokenPipe 例外,interrupted 那筆 run 可能來不及記。
  - 表格「對整個群組送 SIGTERM 一次」假設主程序收 1 個,跟 `timeout`、`kill -TERM -<pgid>` 的實際行為不同。
  - S7、S8、S35 都只模擬「對群組送一個」或「只對主程序送」,沒有這種「主程序一個直接加一個群組」的組合。
- **建議改法**:
  - 主程序處理器對第二個訊號加去抖。例如第一個訊號後用 monotonic 計時,1 到 2 秒內到的同類訊號只當同一次,過了才算第二個。
  - 補一條測試:同一個訊號對主程序直接送一次、再對群組送一次,間隔幾毫秒,主程序要照第一次處理、不強制離開。
  - 〈範圍〉5 表格加一列「`timeout`:主程序 2(直接加群組)、子程序 1」。
- 網址(實際讀過):https://raw.githubusercontent.com/coreutils/coreutils/master/src/timeout.c
引句:「對整個群組送 SIGTERM 一次 | 1 | 停在配方之間,不會強制結束 | 同 Ctrl-C 一次」

## W2 主程序被 SIGKILL 時沒有人建停止檔,〈實務隱患〉說子程序會看到停止檔
severity: minor
blocking: 否

- **失敗場景**:停止檔只由主程序的 `on_first` 或出錯收尾建。主程序被 SIGKILL(OOM killer、`kill -9`)時兩者都不會跑,所以停止檔不存在,子程序也沒收到任何訊號。
- **實際只剩一個停止機制**:子程序下次印字時管線斷,丟 BrokenPipeError。這個機制設計沒有列為主要依據,也沒有測試,我也沒有確認程式有沒有吞掉這個例外。
- **CI 取消的情況**:官方文件寫 runner 只對步驟的進入程序(`run` 步驟是 bash)送 SIGINT,7500 ms 後送 SIGTERM,再 2500 ms 後殺整個程序樹。典型的 `run:` 步驟下主程序可能完全收不到訊號,整棵樹約 10 秒後被殺,沒有停止檔,表格裡沒有這一列。
- **建議改法**:
  - 子程序的 `stop()` 多檢查「父程序已變」:啟動時記下 `os.getppid()`,之後不同就當第一次中斷。
  - 這是 POSIX 通用的做法,不靠 Linux 的 `PR_SET_PDEATHSIG`,macOS 也能用。
  - 〈實務隱患〉那句改成實際機制,並補一條 SIGKILL 主程序後子程序在一個配方內停下的測試。
- 網址(實際讀過):https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-cancellation
- 我另外搜尋到 pytest-xdist 的 worker 在 execnet 頻道讀到 EOF 時結束,但只讀到搜尋摘要,沒讀原始碼,只能當旁證。
引句:「子程序照樣在下一個配方之間看到停止檔(暫存資料夾沒被刪)或照自己收到的訊號停」

## W3 cgroup 往上找祖先時,「缺檔算不限」把「路徑對不上」和「那層沒開控制器」混在一起
severity: minor
blocking: 否

- **核心文件**:`cpu.max` 只存在於非根 cgroup,而且只有父層在 `cgroup.subtree_control` 開了 cpu,子層才有這個檔。所以某一層缺 `cpu.max` 算不限是對的。
- **混淆的地方**:缺的是整個目錄,例如 `/proc/self/cgroup` 的 `0::/<路徑>` 在 `/sys/fs/cgroup` 底下找不到。這代表路徑和掛載對不上,不是「不限」。
- **OpenJDK 的前例**:OpenJDK 郵件串寫到,容器裡 `/proc/self/cgroup` 與 `/proc/self/mountinfo` 的路徑可能互不相干,組出來的路徑不存在或管不到自己。他們提的退路是找 `tasks` 檔看有沒有自己的 PID。
- **失敗場景**:這種環境下每一層都缺檔,可用核數取小的結果是 `process_cpu_count`(宿主值)。份數會算多,上限等於設定值,也就是只多開份數,不會判錯。
- **建議改法**:
  - 先看自己那層的目錄在不在。不在就退到 `/sys/fs/cgroup/cpu.max`(掛載點本身),還是讀不到就走「讀不到 → 1 份並印原因」。
  - 或沿用既有的「內容壞掉算 1 份」那條路。
  - 補一條「路徑指到不存在的目錄」的測試案例。
- 網址(實際讀過):https://docs.kernel.org/admin-guide/cgroup-v2.html 、https://mail-archive.com/serviceability-dev@openjdk.java.net/msg41308.html
引句:「**缺檔算不限**(那一層沒開 CPU 控制器)」

## W4 `os.process_cpu_count()` 也會被 `PYTHON_CPU_COUNT` 與 `-X cpu_count` 覆蓋,〈依據來源〉那列沒寫
severity: minor
blocking: 否

- **文件原文**:官方文件寫「If `-X cpu_count` is given or `PYTHON_CPU_COUNT` is set, `process_cpu_count()` returns the override value n」,3.13 新增。「calling thread」也是原文用詞。
- **失敗場景**:消費專案的 CI 環境若設了 `PYTHON_CPU_COUNT`,可用核數就是那個值,不再反映親和性。設太高會多開份數,設太低會被誤降成 1 份。
- **建議改法**:
  - 〈範圍〉1 的讀法註明這個覆蓋。
  - 讀到 `PYTHON_CPU_COUNT` 時多印一行「可用核數來自環境覆蓋」。
  - 或改用 `os.sched_getaffinity(0)` 加上 `os.cpu_count()` 的保底。
  - 〈依據來源〉那列補上覆蓋這句。
- 網址(實際讀過):https://docs.python.org/3/library/os.html#os.process_cpu_count
引句:「回傳目前行程可用的邏輯 CPU 數,可能因 CPU 親和性而小於 `cpu_count()`」

## W5 〈依據來源〉的 Dynamo 與 parallel_tests 兩列,引的頁面沒講到設計寫的那句
severity: minor
blocking: 否

- **Dynamo**:
  - 引的 v1.0.0 使用者指南頁沒有出現 `shutdown_event`。那一頁是由訊號處理器呼叫 `graceful_shutdown()`,先取消註冊端點、等寬限期,再關閉。
  - `shutdown_event` 出現在另一頁的架構文件(`.../knowledge-base/concepts/fault-tolerance/graceful-shutdown-architecture`)。那裡的順序是寬限期、排空、回呼,最後才設 `shutdown_event` 發起取消。
  - 所以它是「先合作式排空,最後才用旗標取消」,不是「旗標取代訊號」。
- **Infera**:引的頁面講的是請求排空,會等已接的工作做完、到逾時才切斷,沒有講訊號或旗標。
- **parallel_tests PR 889**:
  - 那份修正的字面是「prevents the shell from sending a SIGINT directly to the subprocesses, leaving only one SIGINT from the interrupt handler」。
  - 也就是讓子程序脫離終端群組、由父程序的處理器當唯一轉送者。這跟本設計「子程序留在群組、主程序不轉送」方向相反。
  - 這一列只能支撐「要避免同一個 SIGINT 收兩次」,支撐不了「主程序不轉送」。
  - parallel_tests 的形狀在 `timeout`、`kill` 這類情況下反而是確定的單份,這也是 W1 的旁證。
- **cs61**:我抓 2022 版連結得到 404,但搜尋結果列出 2022、2023、2024 三版。2024 版的 `/site/2024/ShellInt` 明寫「Control-C 送給目前前景群組的所有成員」,可換成它。
- **建議改法**:
  - Dynamo 列換成架構頁網址,並寫明是「排空之後才設旗標」。
  - Infera 列只主張「先排空再停」。
  - parallel_tests 列改寫成「避免雙重 SIGINT」。
  - cs61 列換成可開的版本。
- 網址(實際讀過):https://github.com/grosser/parallel_tests/pull/889 、https://docs.nvidia.com/dynamo/v1.0.0/user-guides/fault-tolerance/graceful-shutdown 、https://rocm.docs.amd.com/projects/infera/en/latest/features/graceful_shutdown.html
- 搜尋摘要(沒開全文):https://docs.nvidia.com/dynamo/latest/knowledge-base/concepts/fault-tolerance/graceful-shutdown-architecture
引句:「NVIDIA Dynamo:用 `shutdown_event` 旗標發起取消,強制離開只當備援」

## 查過、沒成 finding 的對照(不計入上面的條數)

- **nohup 與背景工作**:
  - `_situation_rule_handlers_install` 對進來前是「忽略」的訊號不動(`scripts/lumos`),子程序也繼承忽略。
  - nohup 下 SIGHUP 整棵樹都不動,與 nohup 的本意一致。背景 `&` 且沒開 job control 時 SIGINT 同理。
  - Bash 手冊寫得出的字面:「When job control is not in effect, asynchronous commands ignore `SIGINT` and `SIGQUIT`」。
  - 「終端或群組直接送到子程序」那個假設在這兩種情況下是「沒人收到」,不是誤收,與設計一致。
- **其他世界工具**:PIT、Stryker、mutmut、cosmic-ray、Gradle `maxParallelForks` 在中斷與父程序被殺時的行為,我這輪沒讀到原始文件,不能下結論,留給另一席。

最嚴重 severity:major;blocking 共 1 條
