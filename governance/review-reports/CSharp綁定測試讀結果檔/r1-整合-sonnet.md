severity: major

審稿範圍:整合與證據鏡頭。已讀完 256 行,主線(`/Users/enzo/harness/lumos-csharp-l3`)與選擇點那批(`csharp-l2b` 的 cdd0f361d)的對應函式都開檔核過。逐節結論附在最後。

1. 結果元組加第 7 欄,但規格閘判斷 `_spec_gate_judge_items` 也用 6 個變數拆元組,計劃沒列
severity: major
blocking: 是 — 照字面做,規格閘與修正關卡第 4 項對任何平台都會丟 ValueError,實作者必須自己發現這一處
引句:「加在最後成為第 7 欄(非 C# 或判綠的列放 None;`_bound_tests_check` 拆元組的幾處一起改)」
file: `scripts/lumos:16648`
- `_spec_gate_judge_items` 寫的是 `for node_id, plat, method, verdict, detail, _secs in results:`,正好 6 個變數。
- 它有四個呼叫端:`scripts/lumos:16663`(規格閘跑條款)、`:16695`(相依回歸)、`:17833`、`:24800`(修正關卡第 4 項,在隔離工作樹裡)。第 7 欄一加,四條都在拆元組時崩。
- 計劃只寫了 `_bound_tests_check` 要改,〈讀者清單〉沒把「拆元組的讀者」列出來。
- 同一個函式裡 `results.append((node, plat, method, how[0], how[1], 0.0))`(`:78760`)產生非跑測試列,也得補第 7 欄,計劃沒提。
- 現有測試靠 `r[:5]` 切片,不會抓到這一處崩潰。
- 另一種做法是仿 `tails` 用旁路字典帶 `reason`,不動元組形狀;不管選哪種,讀者清單要把所有拆元組處列齊,並在條款裡寫一支規格閘跑 C# 的測試。

2. 原因碼沒涵蓋「有結果檔但零筆」,而這正是篩選對不到(代表性的假綠)的形狀;分類邏輯還分在兩處
severity: major
blocking: 是 — 實作者得自己猜歸類,猜錯會讓 RETIRE-IF 的 `no-trx` 計數失真
引句:「四個原因:`no-trx`(一份可讀的結果檔都沒有)、`over-limit`(碰到上限)、`not-executed`(有結果但綁的那支沒被執行)、`no-reader`(讀取配套沒部署)」
file: `governance/review-reports/CSharp測試守衛/evidence/w17/files/W17-report.md:48`、`:125`
- 篩選對不到時,離開碼 0、兩份 trx 都是 0 筆、`Completed`。`_choice_trx_read` 會回 `files=2, rows=[], ran=0`。S3 的 `#if` 排除例就是這一型。
- `no-trx` 定義為「一份可讀的結果檔都沒有」,這一型不屬於它。
- `not-executed` 定義為「有結果但綁的那支沒被執行」,零筆也談不上有結果。所以 `files>0 且 ran==0`(零筆或全 NotExecuted)沒有歸屬。
- 真正的新測試平台(MTP)是零份 trx(w17 17 兩個環境變數的那兩列)。若實作者把零筆歸 `no-trx`,RETIRE-IF 會把一般篩選打錯算成新測試平台訊號,誤開專屬指令計劃。
- 分類分散在兩處:
  - 文字由 `_choice_cs_no_result` 選,它用 `ran<=0` 當第一分支。
  - 原因碼由「讀完結果的那一層」產生。
  - `_ran_evidence_check` 回傳形狀不變(`(bool, 說明)`),沒有地方帶 `reason`。
  - 兩處的判準沒有統一寫在一處,會分岔。
- 另外,`reads_trx` 列在 `parsed=None` 時回什麼,計劃沒定義;`no-reader` 時沒有 `res`。
- 建議:在計劃裡寫一張 `(files, rows, ran, limits, 綁定命中)` 對 `reason` 與說明文字的單一判定表,零筆明確歸屬,並加一條預期值列。

3. O1 借 `_ChoiceCsRun.run` 與本篇其他規定打架:判給「不借 `run`」
severity: major
blocking: 是 — 兩條路都寫在計劃裡且互斥,實作者必須選一邊;選錯(照字面借)會丟掉 `started` 收尾保證
引句:「`_run_bound_tests` 的 `_one` 工作者建結果夾(整套借選擇點那批的 `_ChoiceCsRun.run`),跑完在刪夾之前用 `_choice_trx_read` 讀一次」
file: `scripts/lumos:78747-78750`(主線 `_one` 與 `_BtProcs`)、選擇點那批 `scripts/lumos:29791-29820`(`_ChoiceCsRun` 與 `run`)

我選 B:不借 `run`,只借語言表的 `run_env` 與讀結果、比對那幾支函式,`_one` 自己用 `_kill_run(extra_env=…)` 與自己的前綴建夾。

理由:
- `run` 的 `_kill_run` 呼叫沒有 `started=`。`_BtProcs.reap` 靠它在並行出錯時收整批程序群組,借 `run` 原樣會讓 `t_bound_tests_parallel_*` 守的「不留孤兒」失效。
- `run` 寫死前綴 `lumos-trx-`,與本篇「值不得是別的既有前綴的開頭」衝突。
- `run` 的 `keep_re` 取語言表值(`\): error `),不是 `_ran_evidence_re`。
- `run` 的建構要 `(row, deadline, scratch, wt)`。後三個是 choice-kill 的隔離工作樹概念,綁定測試閘沒有。
- 若選 A,要補 `started`、前綴、`keep_re` 三個選填參數。這會改選擇點那批自己的函式,依賴從純粹借用變成要改別人的程式,後續 choice-kill 改 `run` 也會牽動閘。
- 總綱〈要人裁〉第十二項代裁的清單是 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`,不含 `_ChoiceCsRun`。B 與它相容,A 超出代裁,屬「寫法跟代裁項對不上」。
- 兄弟比對計劃第 284 行寫 `_ChoiceCsRun` 屬本篇、不是比對那份的依賴;選 B 後本篇〈依賴項〉要刪掉它(連同 `_choice_run_row`)。

選 B 要動的清單:
- `_run_bound_tests`:
  - `jobs[key]` 的值加一個 C# 旗標或語言表那列。
  - `_one` 在非逾時、`rc==0` 時才讀結果夾;`rc!=0` 照條款先判紅,可省一次解析。
  - `seen[key]` 加第 5 個值(`res`)。
  - 開頭呼叫 `_isolated_worktree_sweep`。
  - 結果元組加 `reason`。
- `_kill_run`:`extra_env`(依賴項已列)。
- 語言表 C# 那列:取 `_CHOICE_LANGS["csharp"]["run_env"]`,把值為 `None` 的 `VSTestResultsDirectory` 填成這次結果夾。
- 新增 `_BOUND_CS_RESULT_PREFIX`。
- 不可用 `_choice_run_row`:它要 `_platform_declares`(設定檔明寫),綁定測試的 C# 判定是 `pentry["profile_name"] == "csharp-xunit"`,含舊式預設,兩者不同。
- 計劃要補:範圍 1 的 `run` 一句改寫,〈依賴項〉刪 `_ChoiceCsRun`,S6 的敘述同步。

4. S6 預期值列自相矛盾:逾時與丟例外的工作不會呼叫 `_choice_trx_read`
severity: minor
blocking: 否 — 只影響這一支測試怎麼寫,不影響設計方向,實作者看得出來
引句:「共用的兩條只跑一次、同一個結果夾,`_choice_trx_read` 被呼叫的次數等於不重複的 `(root, cmd)` 數;逾時、例外那兩次結果夾在 `finally` 被刪」
file: 選擇點那批 `scripts/lumos:29819`、主線 `scripts/lumos:78800-78808`
- 該列輸入是 3 個不重複 `(root, cmd)`:共用整套、逾時、丟例外。
- 逾時那支依選擇點那批的寫法不讀結果(`None if to`)。
- 丟例外那支在 `_kill_run` 就已丟出。`_bt_run_workers` 會再把 `errs[0]` 往外丟,整個 `_run_bound_tests` 沒有回傳,測試也拿不到「兩條只跑一次」的結果。
- 所以呼叫次數是 1,不是 3,與預期的「等於不重複數」矛盾。
- 要拆成:
  - 一支測試只驗「共用只讀一次」。
  - 另兩支驗「逾時、例外後結果夾被刪」。
  - 把「rc 非 0 要不要讀」寫進預期。

5. S8 的提醒送不到使用者,而且那段文字是 choice-kill 的措辭
severity: minor
blocking: 否 — 只是提醒沒送到,閘的判定不受影響
引句:「綁定測試閘印一行提醒(這個尾巴在多專案方案會假紅、建議拿掉),文字重用選擇點那批的 `_CHOICE_TREAT_NO_TESTS_HINT`,不另寫一套;不擋、不替人改指令(S8)」
file: `scripts/hooks/pre-push:36`、`:709`;選擇點那批 `scripts/lumos:29578`
- 推送放行(rc 0)時,pre-push 只轉印符合 `提醒|受波及合約測試|表態閘|安全證據` 的行。
- `_CHOICE_TREAT_NO_TESTS_HINT` 的字面是「多測試專案的方案帶這個旗標會讓基準變紅(…),拿掉 TreatNoTestsAsError 再跑」,四個詞都不含,在最常見的綠燈放行路徑上會被濾掉。
- 字面講「基準」,是 choice-kill 基準,綁定測試閘使用者看不懂。
- 計劃沒寫提醒印在哪:`_bound_tests_check` 回字典,三個呼叫端(`cmd_bound_tests`、`cmd_code_loop` 的 `_cl_say_tail`、修正關卡)各自印,沒指定誰印、怎麼進 `reason`。
- S8 的測試只驗閘輸出,抓不到 pre-push 濾掉的情形。
- 要補:加「提醒:」前綴,或寫明從哪一個印出點出去,並加一條經 pre-push 轉印樣式的測試。

6. 到期重看與 RETIRE-IF 的量法沒說量哪本帳,`root` 當去重鍵跨專案會合併
severity: minor
blocking: 否 — 只影響回頭條件何時、怎麼觸發,不影響閘本身
引句:「帶 `no-trx` 的事件依頂層 `root` 去重達 2 個,而且人工確認那兩個是新測試平台 → 開計劃替它寫專屬內建指令」
file: `scripts/lumos:1638`、`:78248-78262`
- 治理帳是每個 repo 一本(`docs/.governance-log.jsonl`)。`unfilterable` 事件的 `hard` 為 false,但 `("bound-tests","unfilterable")` 不在 `_GOV_LOCAL_PAIRS`,仍寫進該專案的版控帳。
- 這份 REVISIT 綁的是工具鏈 repo 的測試 `t_bound_tests_cs_trx_evidence`,可是 C# 綁定測試的事件在各消費專案的帳裡。計劃沒寫「量哪些專案的帳」。對照:共用清單那份寫的是「接上的 C# 專案治理帳」。
- `root` 是「相對 repo 的路徑」。多數單專案 C# repo 是 `.`,跨專案去重時「達 2 個」幾乎不可能,「同一 root 4 個不同日期」變成「一個專案推四天」。
- 多平台證不出時 `root` 是排序清單,`reasons` 是整筆合計,分不出哪個 root 對應 `no-trx`,與「依 `root` 去重」互相咬不上。
- `_codeloop_guard_verdict` 在低風險轉高風險時會重跑 `_bound_tests_check`(`scripts/lumos:88620`),同一次推送可能記兩筆,`reasons` 次數會膨脹。

7. 文件同步清單漏了 `Systems/測試假綠形態`,它還把 C# 的跑過證據寫成 `Passed: 1`
severity: minor
blocking: 否 — 只是文字漏改,不影響行為
引句:「`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處」
file: `docs/lumos-toolchain-knowledge/Systems/測試假綠形態.md:528`、`:534`
- 反向型四(第 528 行)把 C# 的證據列為 `Passed: 1`。
- 同一節「天花板」那條(第 534 行)寫「它證的是有東西跑過,不是跑的是你要的那一支」。
- C# 改比對方法名與類別後,這兩句對 C# 都不成立。單源也指回 `[[Systems/bound-tests-gate]]`。
- 範圍 2 的清單沒列這一篇。
- 另外 `_RAN_EVIDENCE["csharp-xunit"]["re"]` 保留但「不再算證據」,只留給 `keep_re`。清單沒要求在那列註明它不是證據來源,日後讀者可能誤用。

8. 規格閘與修正關卡第 4 項會把 C# 的結果檔原因全部蓋成一句「一支都沒跑到(匯入錯…)」,列印範本也沒跟著改
severity: minor
blocking: 否 — 這兩條路徑的判定(綠或非綠)不變,只是原因字樣不對
引句:「`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`」
file: `scripts/lumos:16597-16600`、`:79224-79226`
- `_spec_gate_verdict` 遇到 `unproven` 一律回固定字串「弱證據:一支都沒跑到(匯入錯、檔名錯、環境缺?)」,把 `detail` 丟掉。
- 結果檔版的 `no-reader`、`over-limit`、自帶 `--results-directory`、新測試平台、容器遠端這些原因,在規格閘與修正關卡第 4 項都看不到,也沒條款或測試守。
- `cmd_bound_tests` 與 `cmd_code_loop` 的 `unfilterable` 通用範本寫「證不出它真的跑過任何一支測試」並叫人去改 `test.run_cmd`。對 `over-limit`(該收窄篩選)與 `no-reader`(該 `lumos update`)是錯指引。計劃只說替換 `_bound_tests_check` 裡那一句。

其他已查、不成立的:
- 讀者清單的主體正確:
  - `_ran_evidence_check` 只有 `:78778` 一處呼叫。
  - `_ran_count` 只讀 `count_re`,C# 列沒有該鍵,不受影響。
  - `guard kill` 走 `_kill_run`,不經 `_run_bound_tests`。
  - `_RAN_EVIDENCE.get(profile)` 決定跳過冒煙測試,保留該列就保持原行為。
- 〈不做〉對 `guard kill` 的描述屬實:主線沒有任何地方對 C# 做證據檢查,拿掉尾巴後篩選對不到會是基準 rc 0。
- `_isolated_worktree_sweep(rr, "lumos-ckshard-")`(`scripts/lumos:86568`)是主線先例。以 `_FIX_CHECK_PREFIX` 的形狀自訂前綴的做法與它相容,現有前綴沒有互為前綴的衝突。
- 與兄弟計劃、選擇點那批的依賴與落地順序一致:共用清單的〈落地順序〉、比對計劃第 290 行、本篇〈落地順序〉都寫「選擇點那批 → 共用清單 → 本篇與比對」。比對那份仍寫本篇擴 `_lint_new_clean_stale`,屬編排者說過不報的過期處。

子一範圍:無。我沒有發現需要動 `TEST_METHOD_RE`、`_cs_test_attr_pattern()` 的問題。

逐節:
- 摘要、白話、為什麼:已讀,無 finding。
- 現況:已讀,表中函式、常數我逐一核過存在。分「主線有」與「選擇點那批有」也正確,例如 `_kill_run` 的 `extra_env`、`_test_ref_method`、`_choice_*` 只在選擇點那批。
- 範圍 1:見第 1、2、3、5、8 條。
- 範圍 2:見第 7 條。
- 落地順序、〈不做〉、〈回退〉:已讀,無 finding。
- 到期重看、RETIRE-IF:見第 6 條。
- 實務隱患:逐類判斷如下。
  - 金流、對外送出:本篇確無新增。`dotnet test` 還原連網是既有行為,不是本篇新增。
  - 不可逆:新增的刪除只是 `shutil.rmtree` 掉系統暫存區同前綴、超過一天的目錄;`_isolated_worktree_sweep` 對 `wt` 子目錄才做 `worktree remove`,結果夾沒有 `wt`,影響面小。排除理由成立。
  - 併發:每個工作各一個結果夾,與並行路徑相容;選 B 並補 `started` 後,收尾仍成立(見第 3 條)。
  - 資安:`.trx` 來自受測專案,`_choice_trx_read` 已拒收 DTD 並設大小、深度、筆數上限,沿用即可。
  - 相容:舊設定帶尾巴的專案由 S8 提醒(見第 5 條)。
- 介面與證據的條款與預期值表:S1 到 S9 已讀。有問題的在第 2、4、5 條,其餘無 finding。

圖譜鏡頭:`Systems/bound-tests-gate` 的 `★INVARIANT★`(證不出跑過一律擋、`[test:t_bound_tests_g…]`)這份設計不破壞。`unfilterable` 仍擋,只是 C# 證據來源從主控台文字換成結果檔。同節另有三行 KEY(第 27、29、33 行)對 C# 會變成不實,範圍 2 已列,但還漏了 `Systems/測試假綠形態`(第 7 條)。

最嚴重 severity:major;blocking 共 3 條(第 1、2、3 條)。
