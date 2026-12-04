severity: major

## B1 子程序被強殺或當掉時,它另開 session 的測試程序和隔離工作樹沒人收
severity: major
blocking: 是

照字面實作,平行模式在子程序異常結束(例如被 SIGKILL、被工具強殺、Python 在寫帳途中當掉)時,會留下孤兒測試程序和工作樹。

快照〈範圍〉5 已承認:子程序的測試程序是它自己另開的 session(沿用 `_kill_run` 的 `start_new_session=True`),主程序的 `_BtProcs` 收不到。強制結束那條路靠子程序自己收尾來補。

〈範圍〉6「某份異常結束」這條路的情形不同。
- 子程序已經死了,自己的收尾(`_kill_run` 的程序群組收掉、`_isolated_worktree` 的 finally)全部沒跑。
- 主程序只對**其餘各份**做兩段停止,對死掉那份什麼都不做。
- 〈用詞〉兩段停止第③步的 `_BtProcs.reap()` 殺的是子程序本身的程序群組,碰不到孫輩。

結果:
- 那份正在跑的 Gradle 測試 JVM 會繼續跑到自然結束,吃 CPU 和記憶體(每份峰值約 4.6 核、4.8GB)。
- 它的工作樹要等下一次 choice-kill 的 `sweep_repo` 清殘骸才會收,而那個清理只清超過一天的。
- `file: scripts/lumos:28855` 的 `_isolated_worktree_sweep` 只清 mtime 超過 `_ISOLATED_WT_STALE_SEC` 的資料夾。

S4、S7、S8 都要求「沒有留下工作樹與測試程序」,S9 卻只驗帳,沒有同樣的斷言。這道缺口正好在最可能出事的路徑上:記憶體吃緊時某份被強殺。

建議改法:
- 子程序每開一支測試程序群組,就把群組 pid 追加寫進 `LUMOS_CHOICE_SHARD_OUT` 旁邊的 `.pgids` 檔(原子追加)。
- 主程序在判定某份異常結束時,逐個 `killpg` 那份的 pgid,再 `git worktree remove` 它的工作樹(路徑也記在同一個檔)。
- 或者至少在 S9 加「結束後無殘留」的斷言,並把「子程序被 SIGKILL 時孫輩會成為孤兒」寫進〈實務隱患〉。

引句:「強制結束那段若直接收子程序的程序群組,收不到子程序另開 session 的測試程序,也跳過子程序自己的收尾」

## B2 份數公式的「壞法數」沒說是截斷前還是截斷後,取錯會開出空份
severity: minor
blocking: 否

〈範圍〉1 的份數公式取「這次要跑的壞法數」。〈範圍〉2 又把「`--max-mutants` 截過的待跑清單」輪流分給各份。

字面讀成截斷前:使用者給 `--max-mutants 1`、待跑清單 5 個、設定 `parallel` 為 4,份數會算成 4(資源夠時)。截斷後只剩 1 個壞法,第 2 到 4 份會拿到空的 `--only` 和 `--max-mutants 0`。

`file: scripts/lumos:81073` 的 `_choice_kill_base` 會讓空的 `--only` 或 `--max-mutants < 1` 直接 rc 2(「--only 要寫成…」)。這些份沒有結果檔,主程序會把它們當「異常結束」,整次 rc 2。

建議改法:在〈範圍〉1 寫明壞法數指 `len(todo[:max_mutants])`。S2 加一個「待跑 5 個、`--max-mutants 1`」的案例,預期回 1 份。

引句:「份數 = min(設定值, 這次要跑的壞法數, CPU 上限, 記憶體上限, 磁碟上限),至少 1。」

## B3 CPU 與記憶體上限讀的是宿主值,容器或 cgroup 限額下會多開
severity: minor
blocking: 否

`os.cpu_count()` 和 `os.sysconf` 的頁數在 Docker 或 CI 容器裡回的是宿主機的核數與記憶體,不是 cgroup 配額。設計用「讀不到 → 1 份」處理失敗,但這種「讀得到、值卻是錯的」會多開份數。

多開之後 Gradle 或 JVM 可能被 OOM 殺掉,測試紅。這正是〈實務隱患〉守衛面列的最壞情況:誤判殺掉。

〈實務隱患〉只對「Gradle 家目錄放在網路磁碟或容器裡」提醒不要打開平行,沒有對核數與記憶體上限做同樣處理。

建議改法:Linux 上額外讀 `/sys/fs/cgroup/cpu.max` 與 `memory.max`(讀不到才用宿主值),或用 `os.process_cpu_count()`(Python 3.13 起)。至少在〈實務隱患〉加一句「容器內上限讀的是宿主值,請把 `parallel` 設保守或不開」。

引句:「CPU 上限 = `os.cpu_count()` ÷ `share_cpus` 取整」

## B4 結果檔「讀得懂」沒有定義,型別或欄位不對時主程序會在全部跑完後才丟例外
severity: minor
blocking: 否

設計只說欄位都是整數、`interrupted` 是布林,以及「有沒有這份檔、讀不讀得懂」。字面實作可能讓下列情形都算讀得懂:
- JSON 合法但缺欄位。
- `survived` 寫成 `true`(Python 的 bool 是 int 的子類)。
- 欄位是負數或字串。

主程序合成 rc 時才碰到 KeyError 或 TypeError。這時各份都已跑完、帳已記,主程序走「主程序自己丟例外」收尾再往外丟。結果是:
- 統計與存活清單都不印。
- Python 未處理例外的 rc 是 1,跟「有存活」的 rc 1 分不開(〈用詞〉自己指出過這個混淆)。

另外,公式沒用檔裡的 `rc` 欄位,也沒說它跟子程序實際結束碼不一致時以誰為準。

建議改法:明寫「讀得懂」= 七個鍵全在、整數鍵 `type(v) is int` 且 ≥ 0、`interrupted` 是 `bool`,不合就當異常結束(走〈範圍〉6 那條,rc 2)。S9 加「結果檔壞掉」一案。

引句:「欄位 `rc`(整數)、`killed`、`survived`、`no_result`、`unrun`(這份沒跑的壞法數)、`wrote_fail`(寫帳失敗筆數)都是整數、`interrupted`(布林)」

## B5 強制結束與主程序被強殺時,結果檔暫存資料夾不會被刪,也沒有清殘骸
severity: minor
blocking: 否

結果檔放在 `tempfile.mkdtemp(prefix="lumos-ckshard-")`,設計寫「主程序收尾時刪掉」。

`file: scripts/lumos:79032` 的 `_situation_rule_force_exit` 最後是 `os._exit`,第二個訊號走這條。`on_force` 回呼是在 `os._exit` 之前呼叫的,設計沒說它要不要刪暫存資料夾。主程序被 SIGKILL 時也不會跑收尾。

兩種情形下 `lumos-ckshard-*` 都會永久留在系統暫存目錄。工作樹那邊有 `_isolated_worktree_sweep` 一天後清,這個資料夾沒有對應的清理。

建議改法:
- 在 `on_force` 裡也刪該資料夾,字面絕對路徑可由主程序在 `mkdtemp` 後先記下。
- 或把結果檔放進子程序自己的隔離工作樹的上層 `scratch` 目錄(`_isolated_worktree` 已有 `scratch`、已有一天的清殘骸)。

引句:「結果檔放主程序自己建的暫存資料夾」

最嚴重 severity:major;blocking 共 1 條
