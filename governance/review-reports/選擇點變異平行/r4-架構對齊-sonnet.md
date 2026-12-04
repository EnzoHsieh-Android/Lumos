severity: major

## A1 停止檔只改 `stop()`,沒接上現有兩處「中斷」旗標,照字面實作會記成沒中斷
severity: major
blocking: 是

- **既有做法在哪**:
  - ``file: `scripts/lumos:82072-82077` ``:`_ChoiceKillRun.stop` 原本只讀 `st.got` 和時限,命中就設 `self.halted`。
  - ``file: `scripts/lumos:82106` ``:`self.interrupted = bool(st.got)`。整次 run 的「中斷」只從訊號清單推出來。
  - ``file: `scripts/lumos:29743-29747` ``:`_kill_signal_marked` 只由訊號回呼 `on_first` 觸發,負責設 `mg.interrupted`。
  - ``file: `scripts/lumos:30899` ``:合併基準被停下時,用 `mg.interrupted` 決定記「中斷」或「時限到」。
  - ``file: `scripts/lumos:83107` ``、``file: `scripts/lumos:83142` ``:run 那筆的 `interrupted` 欄位、「中斷:…」訊息和 rc,都讀 `kr.interrupted`。
- **失敗場景**:只對主程序送一個 SIGTERM(S35、設計表第四列)。子程序沒收到訊號,`st.got` 為空,只有停止檔在。
  - 照〈範圍〉3② 的字面,`stop()` 看到停止檔,於是 `self.halted=True`。
  - run 結束時 `self.interrupted = bool(st.got)` 仍是 False。
  - 結果:
    1. run 那筆 `interrupted:false`,與 S35「各記一筆 interrupted 的 run」矛盾。
    2. 結果檔的 `interrupted` 是 False。
    3. 印的是「還有 N 個沒跑…再跑一次」,不是「中斷:…」。
    4. 淨秒數合格條件「`interrupted` 不是真」會把被停掉的半批算成合格。
  - 合併基準那段若被停止檔停下,會記成「時限到」。
  - 設計只寫了「看到停止檔就跟收到第一個中斷訊號一樣」,沒寫這個等同由哪一行程式達成。實作者只改 `stop()` 就會照字面寫出上述行為。
  - 這等於為「停止」另開第二條路徑,而且不經過既有的單一出口(`st.got` 加 `on_first`)。
- **建議改法**:在 `stop()` 看到停止檔時,把它當成第一個中斷。
  - 對 `st` 做一次等同收到訊號的記錄,例如往 `st.got` 補一個哨兵值。
  - 保證「第一次」只叫一次 `on_first`。
  - 保證 `self.interrupted` 因此為真。
  - 在〈範圍〉3② 明寫這一步,並讓 S36 同時斷言 `interrupted:true`。
  - 若補哨兵值,`len(st.got) >= 2` 的強制結束判斷不能因此被觸發。S36 已有「不走強制結束」的案例,但要指名這個機制。
引句:「多判一件事——停止檔在不在;它本來就在每個配方之間被呼叫」

## A2 `interrupted` 不在 `_gov_row` 的 `ck` 白名單,淨秒數的合格條件讀到的永遠是 None
severity: major
blocking: 是

- **既有做法在哪**:``file: `scripts/lumos:19235-19242` ``。`gov --stats` 讀到的 choice-kill run 欄位,全部要列在 `_gov_row` 的 `ck` 白名單裡。
  - 白名單有 `ran`、`base_secs`、`cov_secs`、`exhausted_n`、`cov_*`。
  - 白名單沒有 `interrupted`。
  - ``file: `scripts/lumos:19123-19130` `` 的型別表有 `interrupted` 是 bool,但那只管讀入時丟壞型別,不管統計列帶哪些欄位。
  - 全檔沒有其他地方從統計列讀 `ck["interrupted"]`。
- **失敗場景**:設計只寫「新欄位 `shard`、`batch` 進型別表與 `_gov_row` 白名單」。
  - 〈範圍〉8 的合格條件卻要求「`interrupted` 不是真」。
  - 照字面實作時,`gov --stats` 從真帳讀到的 `ck.get("interrupted")` 永遠是 None,「不是真」恆成立。
  - 結果:被中斷的平行批與單份,全部算合格,混進「平行批每壞法淨秒數」中位數。RETIRE-IF 讀的就是這一行,中斷批通常 `ran` 少、秒數短,會把中位數往低拉,可能誤判「平行有效」。
  - S33 的「中斷批」案例若直接把列餵給 `_gov_choice_merge_batches`,會繞過白名單而綠燈。真路徑上這個守衛是死的。
- **建議改法**:
  - 把 `interrupted` 也列進白名單。
  - 補一條走真帳經過 `_gov_row` 的案例:寫一行 `interrupted:true` 的帳,由 `gov --stats` 讀回,確認它被排除。
  - 合併函式對 `interrupted` 的處理也要寫明。
  - 批次的 `interrupted` 要取任一份為真,不能照「其餘欄位取第一筆」。
引句:「run 那筆新欄位 `shard`(字串)與 `batch`(字串)照既有欄位登記慣例進型別表與 `_gov_row` 白名單」

## A3 整次回傳碼的合成規則在主程序重寫一份,沒有像印字那樣抽共用
severity: major
blocking: 是

- **既有做法在哪**:``file: `scripts/lumos:83154` ``。`_choice_kill_report` 末行是唯一一處回傳碼公式:
  - `return 2 if (nores or nu or unrun or kr.interrupted or kr.wrote_fail or res.get("unverified")) else (1 if surv else 0)`
  - 其中 `nores` 與 `surv` 還含「帶過去」的判定。
  - ``file: `scripts/lumos:83365-83369` `` 的 `_choice_reach_only` 另有一條 rc 規則,說明這個公式已經散過一次。
- **失敗場景**:設計對印字有抽小函式、「不另寫一份字面」。回傳碼卻是在主程序用文字描述再寫一遍:「各份結果檔的 `no_result`、`unrun`、`interrupted`、`wrote_fail` 任一非零,或 nu、left 非空…→ 2」。
  - 這是推送閘讀的治理判定旁邊的另一條回傳碼規則,日後單份那條改了(例如新增 `unverified` 類條件),平行那條不會跟著動。
  - S15 只釘當前三種情形,抓不到之後的漂移。
  - 條件清單也已經跟既有公式有細微差:主程序多了「有份異常結束、有份因停止沒開、主程序出錯」,但既有公式的 `unverified` 在平行下要靠主程序自己的掃描結果。實作者得逐項對照,容易漏。
- **建議改法**:把 `_choice_kill_report` 末行抽成純函式,例如 `_choice_kill_rc(nores, nu, unrun, interrupted, wrote_fail, unverified, surv)`。單份與主程序都呼叫它,主程序只多補自己才有的三個旗標(異常結束、沒開、主程序出錯)進 `unrun` 或 `interrupted`。S15 另加一條「單份與平行對同一組輸入 rc 相同」的對照案例。
引句:「照 `_choice_kill_report` 同一條規則:各份結果檔的 `no_result`、`unrun`、`interrupted`、`wrote_fail` 任一非零」

## 對照紀錄(不是發現)

以下各項核對過,沿用既有做法,沒有引入第二種做法或跨層直呼:

- **共用單次寫出**
  - 從 `_local_ledger_append` 抽出(``file: `scripts/lumos:1698-1710` ``)符合它自己「三支寫入器共用」的定位。
  - 版控帳四個寫入器目前確實各自用文字模式 `open(path, "a")`(``file: `scripts/lumos:1853-1859` ``、``file: `scripts/lumos:1980-1991` ``),收斂是同方向。
  - 既有的 `_ledger_append`(``file: `scripts/lumos:34914` ``)有 4KB 上限、不帶 `O_CREAT`,和 S19 的 9000 位元組行不相容。不重用它有理由,不算第二種做法。
- **共用等待函式**
  - 抽出的形狀與 ``file: `scripts/lumos:76393-76440` `` 一致(daemon 工作執行緒、逐條 `join(0.1)`、`errs`)。
  - 出錯收尾函式改成參數,bound-tests 傳原本的 `_settle_and_reap`。
  - choice-kill 傳「建停止檔加等待」,不是 `reap`。這是設計寫明的差異,有出處。
- **其他沿用既有 helper**
  - `_BtProcs.launch(popen)` 單參數用法沿用(``file: `scripts/lumos:76480-76500` ``)。
  - 結果檔用 `_write_bytes_atomic`(``file: `scripts/lumos:33457` ``)。
  - 暫存資料夾清舊直接呼叫 `_isolated_worktree_sweep`(``file: `scripts/lumos:28855` ``),函式本身就以前綴加 mtime 判斷,可套用到沒有 `wt` 的資料夾。
- **訊號與 `force_msg`**
  - `st.force_msg` 由呼叫端依進度改寫是既有做法(``file: `scripts/lumos:79221` ``、``file: `scripts/lumos:79266-79273` ``),設計多一句符合。
  - `run` 多收選用 `st`,並在設定當下補叫 `on_first`,補上了 ``file: `scripts/lumos:82094` `` 註解擔心的空窗。
- **cgroup 讀數**:全檔沒有既有 cgroup 或 `process_cpu_count` 讀取,是新增能力,沒有可對照的「既有第二種做法」。
- **子程序模式環境變數**:既有的單變數守衛慣例是只認 1(``file: `scripts/lumos:46364` ``)和重啟守衛(``file: `scripts/lumos:251-260` ``)。三個變數都要讀得懂才成立,比既有嚴格,屬風格差異,不列。

最嚴重 severity:major;blocking 共 3 條
