severity: minor

我只讀了 `r2-repair-code.patch`,以及修後版 `50fe9fdcb` 的 `_choice_shard_parent`、`_ChoiceShardWatch`、`_bt_run_workers`、`_BtProcs`、`_situation_rule_signals`。實跑只做了訊號處理器與登記表那一項,和監看執行緒的 ppid 判斷。管線卡死、記憶體、孤兒程序這幾項都是讀碼推論,沒有實跑。

## S1 監看執行緒的父程序判斷:父程序早於監看建構就死時永不觸發
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_ChoiceShardWatch.__init__` / `gone`(修後版 `_ChoiceShardWatch` 類)
失敗場景:`_ChoiceShardWatch.__init__` 在子程序啟動後才記下 `os.getppid()`。主程序在這之前被 SIGKILL,子程序記到的 ppid 已經是 1,之後 `getppid() != self.ppid` 永遠不成立。SIGKILL 不會跑 finally,所以 RUN 標記與暫存資料夾也都還在,`not os.path.exists(run_path)` 也不成立。這一份就不會停,會跑到自己的 `LUMOS_CHOICE_SHARD_SECS` 時限,期間佔著隔離工作樹與 Gradle。窗口只有子程序從開出到建好監看的啟動時間。
建議改法:主程序把自己的 pid 放進環境變數,子程序拿它和 `getppid()` 比,不要自己在啟動時記。
重現(實跑):
```
w=m._ChoiceShardWatch(st, d+"/RUN", getppid=lambda:1)
w.tick()  # 輸出 False,seen 也是 False
```
歸因:有證據的原有漏查。這段程式修補差異沒動到;修前版 `5c479c7c1` 的監看類與修後版相同,沒有逐版跑。
引句:「(主程序死了、被別的程序接手)。任一成立、還沒觸發過、st.got 也還是空的 → 設 seen(看過停止)」

## 三問的回答

**① 原問題的修復效果有何行為證據?**
- **B1(`_choice_shard_hold_lint_reg` 改走 `_lint_wt_begin(handler=False)`)**
  - claim:登記表建出來了,SIGTERM 處理器沒被換掉,離開後登記清成 `None`。
  - input:先記下 `signal.getsignal(SIGTERM)`,進 `with m._choice_shard_hold_lint_reg():`,再離開。
  - expected:進入中登記表是字典、處理器不變;離開後登記為 `None`。
  - case_source:自己造。
  - before / after:兩版輸出完全一樣,都是 `handler kept True`、離開後 `reg None`。
  - comparison:行為等價,重構沒改行為;「處理器不被蓋掉」本來就成立。
  - 附帶:`_lint_wt_write_pgids()` 在 `pgid_file` 為 None 時直接返回,沒有多出副作用。
  - 引句:「_lint_wt_begin(handler=False)   # 只建登記、不換 SIGTERM 處理器(登記表字典只在 _lint_wt_begin 建;代碼審 r1 B1)」
- **R1(記憶體提醒補一句 cgroup 沒讀)**
  - 這只是字面修改,沒有行為證據,也不需要。
  - 在本機(macOS)上 `SC_PAGE_SIZE` 與 `SC_PHYS_PAGES` 都讀得到:16384 與 2097152,約 32 GB。
  - 門檻 `n * 5GB > 實體記憶體` 與說明文字一致。
  - 這只是提醒,不會擋份數。設定上限 16 份,就是 80 GB 的估計,使用者看提醒自己判斷。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- **`_kill_proc_group` 對不開新 session 的子程序走退回路徑**
  - 這句說明與程式一致,是讀碼推論。
  - 子程序沒開新 session,不是群組領頭。
  - pid 不是群組編號,所以 `killpg` 找不到群組(ProcessLookupError)。
  - 若碰到 EPERM(OSError)也被接住,同樣退回 `proc.kill()`,只殺直接子程序。
  - 說明裡寫的「正常停止不靠它,靠刪 RUN;只有等待本身出錯才 reap」也對得上程式:`settle` 先刪 RUN 再等 `done_ev`,`BaseException` 才走 `procs.reap()`。
- **各條離開路徑**(讀碼推論)
  - 開子程序丟例外:`_BtProcs.launch` 的 finally 會把「正在開」的計數減回去,例外交給 `settle`,其餘各份由 RUN 標記叫停。
  - 轉印出錯:改成丟棄式讀到 EOF,管線不會寫滿卡住,結尾再丟出原例外。
  - 第二個訊號強制離開:`os._exit`,暫存資料夾留給清殘骸,RUN 在第一個訊號時已刪,各份看得到。
  - 監看執行緒是 daemon,不擋程序結束。
  - `settle` 不設期限等子程序,各份不回應時主程序會一直等。第二個訊號強制離開是唯一出口,這是設計取捨,不報。
- **未驗範圍:** 子程序的孫程序若繼承了管線寫端並比子程序活得久(例如沒重導 stdio 的背景程序),`readline` 讀不到 EOF 會一直卡。單份路徑 `_kill_run` 同理。沒找到具體的繼承點,不報。

**③ 新發現的同一案例修前、修後各是什麼結果?**
- S1 兩版相同(同一份監看類程式),不是修補造成,結果見上。
- 其餘主張沒有發現修前與修後行為不同的案例。
- 「`one` 在 RUN 標記存在檢查之後、`settle` 取 `started` 快照之前才開出子程序」這類競態,窗口是微秒級,我給不出可重現場景,所以不標。

已刪除臨時目錄 `/tmp/lumos-seat-work/code-選擇點變異平行/資源-sonnet`。

最嚴重 severity:minor;blocking 共 0 條
