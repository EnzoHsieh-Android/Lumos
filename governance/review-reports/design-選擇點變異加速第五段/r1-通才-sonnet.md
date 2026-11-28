severity: major

## G1 移出後通過的路徑漏了「不帶事件腳本」的後續記帳,後面的子集快篩會用錯指令
severity: major
blocking: 是(照計劃字面實作,這條路徑上平台組會被斷路器誤關,或快篩全部沒跑乾淨)
引句:「移出重跑帶不帶事件初始化腳本,照第一次合併基準最後用的那個設定(第一次因帶腳本沒產生結果檔而改不帶的,重跑也不帶)。」

1. 現行 `_kill_merge_base` 在「帶腳本沒產生結果檔、改不帶重跑」之後,只有 `kind == "pass"` 才設 `mg.init_off[c.plat]`,也才印「不帶事件」那行(`/Users/enzo/harness/lumos-t76/scripts/lumos:30008-30016`)。
2. 子集快篩(壞法只守合併道的一部分,`names != lane`)重組指令時,用 `init=None if c.plat in mg.init_off else c.sh.get("init")`(`/Users/enzo/harness/lumos-t76/scripts/lumos:30213-30215`)。所以 `mg.init_off` 沒設,子集快篩就會又帶腳本。
3. 具體情境:
   - 輸入:第一次帶腳本沒產生結果檔,改不帶重跑後變成「有失敗」,再進移出路徑。
   - 計劃的做法:移出重跑不帶腳本、通過,回傳 `lane` 和不帶腳本的 `mcmd`。
   - 結果:`kind` 在重試那一步是 "fail" 不是 "pass",`mg.init_off` 從沒被設。
   - 後續:凡是只守部分合併道的壞法,快篩都用帶腳本的指令,Gradle 照舊拒收、沒有結果檔,記成 unclean。連續幾次後斷路器跳開,整組退回逐支。這正是這份計劃想避免的結果。
   - 另外 run 那筆的 `merge_init_off` 也不會記到。
4. 計劃只說移出重跑「照最後用的設定」,沒說移出後通過時要補做 `mg.init_off` 的記錄與提醒。建議在做法 1 明寫:移出重跑通過、而且最後用的是不帶腳本那份,就照現行寫法補設 `mg.init_off[平台]` 並印那一行。要加一條測試,覆蓋「不帶腳本才有結果檔,而且還有紅的」。

## G2 撤除條件用的數字,治理帳記不出來
severity: minor
blocking: 否(措辭與可驗證性問題,不致讓行為出錯)
引句:「RETIRE-IF:連續一個月治理帳 run 那筆的 `merge_isolated` 每次都超過合併道的一半(移出後合併省不到東西)」

1. 這條要拿「移出支數 ÷ 合併道支數」比,但計劃只新增 `merge_isolated`(名單),沒有記每個平台合併道的大小。
2. 現有 run 事件欄位也沒有合併道大小(見 `/Users/enzo/harness/lumos-t76/scripts/lumos:81963` 前後記的欄位)。所以撤除條件機械算不出來,實務上變成人工數。
3. 建議一併記 `merge_lane`({平台: 支數}),或把條件改成只用名單長度的絕對值。
4. 第二個條件「被逐支補跑殺掉的比例高過一成」可以從 `merge_kind == pass`、`single_runs > 0` 和 `killing_test` 推出來。但被補跑殺掉本身只代表結果正確,不代表效益被吃掉;真正的成本是補跑次數,該量的是 `single_runs`。

## G3 新增的警示行沒寫明走標準錯誤,會碰 guard kill 的 `--json` 純度合約
severity: minor
blocking: 否(現行同類行都走 stderr,實作順手就對;只是計劃字面沒寫)
引句:「印一行「⚠ <平台>:合併基準有 N 支只在一起跑時紅,移出合併道、逐支跑:<名單,最多列 10 支>」,照常合併。」

1. guard-kill 的 ★INVARIANT★ 要求 `--json` 成功時 stdout 恰一行 JSON。
2. 其他同類提示在程式裡都明寫 `file=sys.stderr`(例如 `/Users/enzo/harness/lumos-t76/scripts/lumos:30013-30016`)。
3. 計劃沒寫輸出通道,也沒要求測試斷言這行在 stderr、stdout 保持純。
4. 建議做法 1 加「標準錯誤」三個字,S1 的測試順手斷言 stdout 沒有這行。

## G4 「失敗名單」只對到一部分時,要不要重跑沒定義
severity: minor
blocking: 否(只是多浪費最多 2 次合併基準,不會判錯)
引句:「結果檔的失敗對不到任何合併道的名字時 應 不重跑、不合併」

1. `_choice_merge_classify` 的 `failed` 只收對得到合併道名字的失敗(`/Users/enzo/harness/lumos-t76/scripts/lumos:29118-29121`),對不到的失敗被靜默丟掉。
2. 情境:結果檔有兩筆失敗,一筆是 lane 的 `b`,另一筆是沒有對應方法名的類別層級錯誤(例如初始化錯誤)。
   - 計劃:名單 = [b],非空,所以移出 b、重跑。
   - 結果:類別層級的失敗還在,重跑仍是「有失敗」,再移、再跑,兩次都白費,最後不合併。
3. 「對不到任何」可以讀成「全部都對不到」,也可以讀成「有任一筆對不到」。S3 與做法 1 沒釘死。
4. 建議明定「有任何一筆失敗對不到合併道名字,就判不是『某幾支紅』,不移出」。這需要 `_choice_merge_classify` 多回一個「有對不到的失敗」旗標,計劃也該把這點列進改動。

## G5 放棄移出時 `mg.isolated` 會不會留下半份名單沒規定,名單長度也沒上限
severity: minor
blocking: 否
引句:「被移出的測試記在 `mg.isolated`({平台: [名單]},跨平台組的 `_KillMerge` 上,run 那筆從它取;」

1. 第一輪移出了 b,第二輪還紅、第三輪仍不過,這個平台組最後不合併。
2. 如果實作邊移邊寫 `mg.isolated`,run 那筆會記到 `merge_isolated: {平台: [b, c]}`,同時 `merge_off` 也有這個平台。讀的人會誤以為「有合併、有移出」。
3. S1、S3 只驗通過的情形,沒驗不合併時 `merge_isolated` 該是空。
4. 實測批 4b 守 376 支,名單可能很長。這個欄位進治理帳沒有截斷規則,run 事件同一行還有 `tests` 清單,可能撞到單筆事件大小限制。印出來限 10 支,但帳上沒限。
5. 建議:只在移出重跑通過後才一次寫入 `mg.isolated`,並在 S3 加一句斷言(不合併時空)。帳上名單也要有上限,或比照 `aborted` 走 `_gate_event_fit`。

## G6 快篩通過後的 `m_el` 來源沒指定
severity: minor
blocking: 否
引句:「任一次通過 → `_kill_merge_base` 回傳的合併道是移出後剩下的那份(`_kill_merge_in_lane`、`_kill_merge_subset` 都用它)」

1. `_kill_merge_base` 回傳的第三項(合併基準耗時)會被 `_choice_merge_screen_cap(m_el, ...)` 拿去算每個壞法快篩的逾時上限(`/Users/enzo/harness/lumos-t76/scripts/lumos:30220`)。
2. 計劃只講回傳的合併道,沒說耗時用哪一次的:是通過那次、第一次紅的那次,還是加總。
3. 紅的那次可能比較久(例如逾時邊緣),或因為紅提早結束。用錯會讓後面每個壞法的上限偏大或偏小。
4. 建議寫明「用通過那一次的 `el`」,並在 S4 或新測試帶一個斷言。

## 已讀,無 finding 的部分
1. 否決比對:「用結果檔歸因到哪一支記成殺掉」的否決,與「合併也判殺掉」的否決,跟這份沒有衝突。
   - 這份用合併基準(乾淨樹上、沒套壞法)的結果檔,只決定誰移出合併道。
   - 殺掉與否仍然只由逐支流程判。我讀程式確認:`_kill_merge_emit` 只交 survived,`_choice_kill_judge` 只認逐支 `killed`。
2. 補跑流程在現有程式裡走得通。
   - 補跑列接在 `_kill_merge_iter` 之後,走逐支主迴圈。
   - `hk.between` 與 `hk.stopped` 會正確跳過同組已決定性殺掉的列。
   - 判決是「任一支強 killed → killed,否則每支都是沒有弱證據的 survived 才 survived」,所以不必改。
3. `judged single` 的處理對:`finish` 用 `mg.survived` 判 merged,所以不把有補跑列的壞法放進去,語意才不撞。
4. 舊測試「`__merge__ base: fail` 不合併」在新邏輯下仍預期不合併,只是多跑 1 到 2 次合併基準。若測試有斷言 Gradle 呼叫數,要同步改。計劃已指出這案要註明原因。
5. 沒有更簡單的做法:
   - 「只重跑一次、不移出」不夠,因為只有紅的那幾支知道名字。
   - 二分、找干擾源已被第四段與〈不做〉否決,理由站得住。
   - 最多 2 次重跑,最壞比現況多 2 次合併基準,可接受。
6. 回退與依據來源已讀。
   - `--no-merge` 與 `LUMOS_SKIP_CHOICE_MERGE=1` 的描述與程式一致。
   - 唯一缺的是 G2 指出的撤除條件可算性。

最嚴重:major
blocking 條數:1
