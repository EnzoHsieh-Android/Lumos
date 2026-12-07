severity: major

我讀完全部 256 行,並把 `_choice_trx_read` 與 `_choice_cs_no_result` 抄到臨時目錄,用 w17 的 `.trx` 樣本改造輸入真跑了一遍。下面每條都標出是主線有、選擇點那批才有,還是計劃要新增。

1. 結果檔有、但篩選對不到(零筆)這個最常見的情況,沒有對應的原因碼
severity: major
blocking: 是 — 不改,實作者得自己猜這個情況記哪個碼,而到期重看的 `no-trx` 量測會被汙染。
引句:「有結果但綁的那支全是 NotExecuted 記 `not-executed`」
- 〈介面怎麼改〉把 `no-trx` 定義成「一份可讀的結果檔都沒有」,`not-executed` 定義成「有結果但綁的那支全是 NotExecuted」。範圍 1 的事件原因那一條又寫成「有結果但綁的那支沒被執行」,兩處說法不一樣。
- 我實跑確認:w17 的 04 篩不到、以及 S3 要驗的 `#if` 排除,結果夾裡有 1 份以上可解析的 `.trx`,但零筆結果,結束碼 0。這時 `_choice_trx_read` 回 `files>=1, rows=[]`。
- 這個輸入既不符合 `no-trx`(檔數不是 0),也不符合 `not-executed`(沒有 NotExecuted 的列)。「有結果、綁的那支一筆都沒出現、別支有跑」也一樣沒有碼。
- 若實作者順著 `_choice_cs_no_result` 的「零筆就是沒有結果」記成 `no-trx`,RETIRE-IF 第二條就會誤觸發。那一條是「同一個 `root` 在 4 個不同日期都有帶 `no-trx` 的事件」,而且不需要人工確認是不是新測試平台,所以任何一個持續被 `#if` 排除的綁定都會觸發它。
- 其他邊界輸入的結果:
  - 空結果夾:`files=0`,記 `no-trx`。
  - 半份檔、零位元組檔:解析失敗,當作沒有,記 `no-trx`。
  - 帶 DTD、巢狀超過 64 層、9MB 單檔、合計超過 64MB、超過 10 萬筆結果:各自進 `limits`,不當掉。
  - 十億笑聲:0.05 秒內拒收。
  - 帶 BOM、UTF-16 加 BOM:能解析。

2. 結束碼被指令吞掉時,綁的那支 Failed 也會判綠,比現況更弱
severity: major
blocking: 是 — 不改,實作者會做出在 rc 被蓋掉時把失敗判綠的閘。
引句:「綁的那支至少一筆執行過才算跑過」
- 規格把「跑過」定成「不是 NotExecuted」。我實跑 `_choice_cs_no_result`,結果夾有一筆 `outcome=Failed`、名字等於綁定名,回傳空字串(有結果)。`Aborted`、缺 `outcome` 屬性的列也算執行過。
- 使用者的 `run_cmd` 若是 `dotnet test ... | tail`、`| tee` 或 `|| true`,結束碼是 0。於是 Failed 判成綠。
- 現況不會這樣:console 印的是 `Failed: 1, Passed: 0`,`Passed:\s*[1-9]` 對不到,會判 unproven。這是改讀結果檔造成的退步。
- 這也碰到 `Systems/bound-tests-gate` 的 INVARIANT「任一紅或證不出跑過都擋」:紅只由結束碼判,不看結果檔。
- 規格沒寫要不要檢查綁的那支 outcome 是 Passed,也沒寫要不要看 `ResultSummary` 的 outcome。

3. 借用 `_ChoiceCsRun.run` 的接法有三處對不上
severity: major
blocking: 是 — 不改,平行跑會留孤兒程序,前綴清理會失效。
引句:「整套借選擇點那批的 `_ChoiceCsRun.run`」
- 以下都是選擇點那批的程式碼:`file: `scripts/lumos:29791-29823`(cdd0f361d)`。
- (a) `run(cmd, cwd, timeout)` 呼叫 `_kill_run(..., keep_re=..., extra_env=env)`,沒有 `started` 參數,所以不經 `_BtProcs`。`_one` 現在是 `_kill_run(..., started=procs)`(主線 `scripts/lumos:78729-78731`)。改用 `run` 後,`bound_tests.parallel>=2` 時任一支丟例外或 Ctrl-C,`procs.reap` 收不到 C# 的 testhost,留下孤兒。
- (b) `run` 把前綴寫死成 `"lumos-trx-"`(`mkdtemp(prefix="lumos-trx-")`)。規格要新增 `_BOUND_CS_RESULT_PREFIX`,而且「值不得是別的既有前綴的開頭」。照規格直接借用 `run`,清殘骸的前綴對不上目錄名,SIGKILL 殘骸永遠收不到。
- (c) `_ChoiceCsRun.__init__(row, deadline, scratch, wt)` 要四個參數,規格沒說 `_one` 怎麼建它。
- 另外,範圍 1 說 `_ran_evidence_re` 的 `re` 要保留給 `_kill_run` 的 `keep_re`,但 `run` 用的是語言表的 `keep_re`(`\): error `)。`re` 鍵在這條路徑上沒人讀,是死鍵。
- 這條和前掃紀錄的 ③5 / O1 同屬借用 `run` 的範圍。我的新增處是 (a)(b),O1 的文字沒點到。

4. 結果元組加第 7 欄,規格漏列另一個會爆的拆包點
severity: major
blocking: 是 — 不改,規格閘每次執行都會出現 `ValueError`。
引句:「`_bound_tests_check` 拆元組的幾處一起改」
- 規格只點名 `_bound_tests_check` 要改。
- 主線 `_spec_gate_judge_items` 也寫死六欄拆包:`for node_id, plat, method, verdict, detail, _secs in results:`(`file: `scripts/lumos:16647`)。
- 元組變成七欄,這一行會丟 `ValueError`。規格另一處讀者清單還寫「`_run_bound_tests` 的呼叫端只有 `_spec_gate_judge_items` 與 `_bound_tests_check`」。也就是說它知道有這個呼叫端,卻沒把它列進要改的拆包點。
- 修正關卡 `cmd_loop_fix_check` 與 `code-loop check` 的規格閘路徑都經過這支。

5. 事件的 `root` 與 `reasons` 無法逐根對應
severity: minor
blocking: 否 — 只影響到期重看的量測品質,不會讓閘判錯。
引句:「同一筆有多個 C# 平台根證不出時寫成排好序的清單,量時逐個攤開」
- `reasons` 是整筆事件的單一計數字典,`root` 在多根時是清單。事件裡兩個根,一個 `no-trx`、一個 `not-executed`,攤開後兩個根都會被算進 `no-trx` 的去重。
- RETIRE-IF 的「去重達 2 個 `root`」會因此多算。
- `root` 也有型別不一致(字串或清單),沒說平台根等於 repo 根時寫 `.` 還是空字串。
- 這筆 `unfilterable` 事件由一次 `_bound_tests_check` 寫一筆,同批裡的 Kotlin 或過濾探針失敗也會進同一筆。規格沒說非 C# 的 unproven 與 C# 同批時 `lang` 與 `reasons` 怎麼寫。

6. 結果夾的 `rglob` 會把混進來的 `.trx` 當結果
severity: minor
blocking: 否 — 條件較窄,但發生時會判綠。
引句:「讀資料夾底下所有 `.trx`」
- `_choice_trx_read` 用 `Path(rdir).rglob("*.trx")`,遞迴整個結果夾,不看根元素,也不看檔案是不是這次跑產生的。
- 我實跑:放一份根元素是 junit 的 `.trx`,它被算成 `files=1`,零筆。放進一份含綁定名且 Passed 的 `.trx`,它會被當成本次結果。
- ⚠ MSTest 的 DeploymentItem 預設會把檔案複製進結果夾底下。我推斷若測試專案的 fixture 本身是 `.trx`(例如測 TRX 解析的專案),就會混進來。我沒跑 dotnet,這個複製行為待編排者確認。

7. 新測試平台一律沒證據,但混合方案的原因會講錯
severity: minor
blocking: 否 — 結果仍是擋下,只是診斷與量測會誤導。
引句:「它不寫 VSTest 的結果檔,這份一律判沒證據並講明。」
- 方案同時有 VSTest 專案和 MTP 專案時,VSTest 專案會寫 `.trx`。綁在 MTP 專案的測試走到 `_CHOICE_CS_NOT_RUN` 那條:「結果檔裡沒有綁定的那支;…別支測試跑了不算」。這句話完全沒提新測試平台。
- 原因碼會記 `not-executed`,不是 `no-trx`。RETIRE-IF 以 `no-trx` 偵測新測試平台,這種混合方案永遠量不到。
- w17 的 17 MTP `--report-trx` 另外顯示,它的 `TestMethod name` 是全名(`Mtp.Tests.MtpTests.Static_Skipped`)。使用者若自己把 MTP 的 trx 導到結果夾,`name==bound` 比不中,一樣誤判。

8. S8 的提醒文字沿用的常數,措辭不適合綁定測試閘
severity: minor
blocking: 否 — 不影響判定,只影響提醒是否讀得懂。
引句:「文字重用選擇點那批的 `_CHOICE_TREAT_NO_TESTS_HINT`,不另寫一套」
- 該常數(`file: `scripts/lumos:29578`(cdd0f361d))的內容是「多測試專案的方案帶這個旗標會讓基準變紅…拿掉 TreatNoTestsAsError 再跑」。「基準」、「再跑」是 choice-kill 的語境。
- 綁定測試閘裡沒有「基準」這個詞。這句話在單專案、沒紅的情況下也會印。
- 規格沒說提醒印在哪個通道、印幾次。`cmd_bound_tests --json` 只往 stdout 印 JSON,若這行也走 stdout 會破壞 JSON。規格閘與修正關卡各有自己的印法。

9. 前掃紀錄引用了未定義的 `O1`
severity: minor
blocking: 否 — 只是未定義的詞,對實作沒有影響。
引句:「升成正式題 O1 交第一輪」
- 整份文件裡 `O1` 只在〈審計修正紀錄〉③5 出現一次,沒有任何〈待決〉節或定義。

10. 帶 `reads_trx` 的列、但呼叫端沒傳已解析結果時,行為未定
severity: minor
blocking: 否 — 現有呼叫端都會傳,只是行為沒寫明。
引句:「帶 `reads_trx` 的列改看已解析的結果,其餘語言照舊讀輸出」
- `_ran_evidence_check` 的新參數預設 None。規格沒說 `reads_trx` 的列拿到 None 時要回 `(False, hint)`、`(None, "")`,還是退回去讀輸出。
- 主線只有 `_run_bound_tests` 一個呼叫端(`scripts/lumos:78778`),但測試與日後呼叫端可能直接呼叫。

已讀、無 finding 的部分:
- 交叉引用:〈要人裁〉七、十二、十三、十七、十八的內容與引用相符。〈原計劃條款對照〉與總綱的條款對照相符。兄弟計劃的 S40 與 S29、共用清單的 S1 與 S2 都存在。
- 「88 份」:w17 的 `lib/` 下實數是 88 份 `.trx`。
- 主線與選擇點那批的符號:`_kill_run` 的 `extra_env`、`_ChoiceCsRun`、`_choice_*` 這組在選擇點那批存在;`_isolated_worktree_sweep`、`_ISOLATED_WT_STALE_SEC`(86400 秒)在主線存在。
- 〈實務隱患〉的「已排除」三項:金流、對外送出、不可逆,排除理由成立。
- 風險類:
  - 併發:每個工作一個結果夾,但借用 `run` 的 `started` 沒轉,見第 3 條。
  - 資源:大小、筆數、巢狀深度都有上限,我實測不會爆記憶體。
  - 資安:DTD 與外部實體在解析前就拒收,實測可擋。
  - 磁碟:SIGKILL 殘骸一天後才清。若使用者指令帶 `--blame-crash` 且傾印很大,殘骸會佔空間,我沒量。
- 圖譜節點 `Systems/bound-tests-gate`:INVARIANT「證不出跑過就擋」在設計上保留(unproven 仍走 unfilterable)。例外是第 2 條的紅只由結束碼判。

最嚴重 severity:major,blocking 共 4 條(第 1、2、3、4 條)。

我已依指示刪除自己的臨時目錄。
