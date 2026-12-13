severity: minor

本輪修補的行為都站得住。S10 L、S10 M 和 S2 D 的三個新案例,我用 `scripts/test_lumos.py -k` 子集在副本裡跑過。唯一新發現是 finish 讀基準時,整數時刻大到轉不成浮點數會讓 finish 當掉。

## 發現

1. 基準時刻是超大整數時,有限數字檢查本身會丟例外
severity: minor
blocking: 否
引句:「or not isinstance(base.get("ts"), (int, float)) or not math.isfinite(base["ts"]):」
file: `scripts/lumos:48558`
歸因:未判定。修補前後都會當掉,看起來是原有漏查,不是修補造成的回歸。
1. 輸入:基準檔的 `ts` 是 400 位的 JSON 整數。`json.loads` 會把它解成 `int`,所以 `isinstance(..., (int, float))` 通過。接著 `math.isfinite(10**400)` 丟出 `OverflowError: int too large to convert to float`,finish 不會印「沒有基準,先跑 start」、也不會回 3。
2. 兩版查證:我在副本把 S2 D 的 `bad` 改成 `10**400`。
   - 修後版(11ae6394):`t_deploy_observe_two_phase` 紅,`EXCEPTION: int too large to convert to float`。
   - 修前版(2d8ecdf2,只換 `scripts/lumos`):同樣紅、同樣訊息。我沒定位修前版是在哪一行丟的,⚠。
3. 影響:只有手動改壞基準檔才會碰到,單人自用工具的風險低。S2 D 驗的是「基準時刻不是有限數字就當沒有基準」,這個超大整數是同一條合約沒擋到的一個形狀。
4. 修法:先判 `isinstance(ts, int)` 且位數在合理範圍,或用 `try: math.isfinite(float(ts))` 包住 `OverflowError`。

## manifest 判定

- 第 48138 行的 `open(`:誤報。這是 `build_opener(...).open(req)`,不是檔案 handle,而且已在 `with` 裡。
- 第 48156 行的 `threading.`:併發類,這個 repo 判範圍外,標誤報。補充:這條背景執行緒只透過 `SimpleQueue` 交回結果,沒有共享可變狀態。

## 圖譜鏡頭

- 這份 diff 沒有動 `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop` 的合約內容。它們各自的檔案牽連只有 `scripts/lumos` 和 `scripts/test_lumos.py`,而這次動的是 `_dv_http_get` 和 `cmd_deploy_verify`,跟那些合約所在的函式無關。
- 這份 diff 沒有動 `pitfalls-code-loop` 的 ★RISK★ 所在的程式。
- 守家節點 `部署後驗收`:程式與筆記同步。筆記新增的半句(背景執行緒接住結束程序類例外)對得上 `except BaseException`。筆記裡的兩條外部事實 FACT(鉤子的 session_id 行為、systemMessage 顯示)與本次改動無關。
- 檔尾「這次新增的殘留」那題:我跑了 `git diff 44174e38..11ae6394 --stat -- governance/residual-index.json`,輸出是空的,所以這條分支沒有動 `governance/residual-index.json`,沒有換編號或改字重問的殘留。治理帳 `docs/.governance-log.jsonl` 我沒另外核對。

## 三問回答

1. 修復效果:S10 M 在修前版紅,`took=3.0`、回「逾時(超過 3 秒…)」,也就是乾等到上限。修後版綠,1 秒內回 `SystemExit`。S2 D 的 inf、-inf、nan 在修後版綠。S10 L 兩版都綠:修前本來就收得下,所以它是保留行為的案例,不是修復證據。
2. 修補處的相鄰路徑:
   - 一般例外、底層逾時、`HTTPError`、本文過大、整段上限都沒變。整份 `t_deploy_observe_http_total_deadline` 在修後版 18 項全綠(跑了約 14 秒)。
   - `except Exception` 排在 `except BaseException` 之前,所以分支順序正確。
   - `KeyboardInterrupt` 不會送進非主執行緒,所以不會被這個分支誤接。
3. 新發現的同一案例,修前和修後都是 `OverflowError`(見發現 1)。

## 本案特定鏡頭

1. 8 個觀測項都卡到單次逾時時,整段會不會超過 90 秒:
   - 每次開新呼叫前都先檢查剩餘時間要有 5 秒以上。
   - HTTP 讀取的上限是 `min(10, 剩餘)`,az 的上限是 `min(單次上限, 剩餘)`。
   - 最壞情況是最後一次在剩 5 秒時開始,收尾再多 `_dv_reap` 的 2 秒。整段只會略超 90 秒,不會被 8 項疊乘,但嚴格說「不超過 90 秒」只在不算收尾時成立。
2. 接住 `BaseException` 之後會不會殘留:
   - 被放棄的讀取執行緒最多活到 `socket timeout`(約 `total`)加上最後一次讀取結束,而且是 daemon。
   - 一個目標最多 8 項,所以執行緒數有上限,指令結束時跟著結束。
   - 佇列是區域變數,執行緒結束就釋放。
   - 沒有發現卡住或無限殘留。
3. 新測試在忙碌機器上會不會不穩、會不會拖慢整支測試:
   - S10 L 要求 `1.4 <= took < 3`,伺服器是 1.5 秒後才回,餘裕約 1.5 秒,機器極忙時有輕微偶發紅的風險。
   - S10 M 要求 `took < 1`,實際接近 0 秒,穩。
   - 整支 `t_deploy_observe_http_total_deadline` 約 14 秒,跟修前的總時間差不多,可接受。
4. Ctrl-C 與 SIGTERM 打在中途時:
   - az 呼叫:`spawn` 的 `except BaseException` 會先 `_dv_reap` 再重丟,收得掉。
   - HTTP 讀取:主執行緒卡在 `box.get(timeout)`,信號處理常式在主執行緒丟 `KeyboardInterrupt` 或 `SystemExit(143)`,穿過函式後由 `finally` 關掉 port-forward。
   - port-forward 與 az 都是 `start_new_session` 自成程序群組,所以不靠終端的 SIGINT,由程式自己收。我只讀程式判斷,沒在真環境打信號驗證。
5. S10 L 換掉 `threading.Thread` 的兩個方法後,例外時有沒有換回:
   - 實際上這輪測試換的是 `urllib.request.OpenerDirector.open`(K 迴圈與 M 各一處),不是 `threading.Thread`。
   - K 用 `try/finally` 還原,M 也用 `try/finally` 還原。L 本身沒有替換任何東西。
   - 兩處在例外路徑上都確實換回。派工詞講的「S10 L 換掉 Thread 方法」跟現況不符,以程式為準。

總結:最高等級 minor

我已刪除自己建的暫存(`rm -rf /tmp/lumos-seat-work/code-部署後驗收第二批/資源-sonnet` 與兩個 `gctl-run-*` 現場)。
