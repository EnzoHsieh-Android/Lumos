severity: minor

沒有 blocker 或 major。改法對症:根因說得對,漏關檔還抓得到。下面兩條是範圍和診斷訊息上的小缺口。

## F1
severity: minor
blocking: 否

同一類的另一處沒一起修。Issue 把觸發條件寫成一整類:

引句:「[觸發:同一個程序內前後相減數檔案描述子、執行緒或子程序的測試]」

`t_evidence_xz_open_uses_regular_own_fd` 一樣在同一個程序裡前後相減 `/dev/fd`,有兩處(第 91–94 行、第 100–102 行),都沒有先等背景執行緒。

失敗情境:前面某支測試留下的列檔執行緒,在取 `n0` 時還開著管線、量完之前收掉,差值就成負數,推送前檢查會紅成和這次一樣的樣子。

依據:file: `scripts/lumos_tests/test_036_evidence_xz.py:91`
repro:在暫存複本的第 91 行 `n0` 之前,起一條開著 `/dev/null` 約 0.02 秒的 daemon 執行緒,在 `n0` 之後 `sleep(0.05)`。再跑 `python3.14 scripts/test_lumos.py -k t_evidence_xz_open_uses_regular_own_fd`,輸出:
```
✗ ⑤重複讀 30 次完好的 .xz → 開過的檔案代號都關掉(不多佔)  -1
5 passed, 1 failed
```
這是人工造出的現場,我沒有觀察到它自然發生。

## F2
severity: minor
blocking: 否

等超過 10 秒時不留任何訊息,直接往下數。每一條沒收完的執行緒,在每次呼叫都各等 10 秒。

引句:「if t.daemon and t is not _th.current_thread():」

失敗情境:
- 有一條長命的背景執行緒握著檔、數到一半才關,測試會再紅成「比起點少」,訊息裡看不出是哪條執行緒。
- 若出現永久存在的 daemon 執行緒,`t_slots_grant_rules` 約呼叫 9 次,一條就多花約 90 秒;兩條會超過每支 180 秒上限,紅成逾時。

依據:file: `scripts/lumos_tests/test_test_slots.py:244`
repro:只載入 `_slot_fds`,另起永遠不結束的 daemon 執行緒後呼叫,輸出:
```
1 永久背景執行緒:數一次花 10.0 秒,回 4 (沒有任何訊息)
2 永久背景執行緒:數一次花 20.0 秒,回 4 (沒有任何訊息)
```
目前我沒找到永久存在的執行緒,所以只列 minor。可以在 `join` 之後看 `is_alive()`,把執行緒名稱放進失敗訊息。

## 必答

**① 會不會等到不該等的**
- 各個 `_slot_fds` 呼叫處,數的當下沒有刻意留著的背景執行緒;`scripts/push_queue.py` 裡搜不到開執行緒的寫法。
- 執行器的逐支逾時用的是 `SIGALRM`,不是執行緒。
- 別支測試確實會留下執行緒。跑 `-k t_deploy_observe` 時,`t_deploy_observe_http_total_deadline` 結束後還活著 1 條讀取執行緒和 2 條 HTTP 處理執行緒。其中一個處理函式會 `sleep(45)`,所以是有限時間。
- 照檔名順序它離 `test_test_slots` 很遠;就算打亂順序排在一起,最多多等幾十秒。
- 我沒有跑整套,不能保證整套裡沒有永久執行緒。

**② 忘了關檔還抓得到嗎**
抓得到。在暫存複本把 `_Line.close` 的 `os.close(self.fd)` 改成 `pass`,`t_slots_line_tickets` 紅了 2 條(`([], 10, 6)`、`(14, 6)`)。超過 10 秒的行為見 F2:不報訊息,紅或綠只看數字。

**③ 新案例有沒有靠運氣**
- 正常程式下看不出會時好時壞:`late.wait` 保證檔已經開了才數,等完之後 `n0 <= was` 成立。
- 拿掉 `join` 的改壞版實跑是紅的,`(6, 5)`。
- 運氣只影響「改壞了會不會紅」:機器停頓超過 0.3 秒,或前一條殘留執行緒剛好在中間收掉,改壞版可能照綠。這不會造成假紅,我不列為發現。

**④ 根因**
說得對。`_list_before` 開 daemon 執行緒跑 `git ls-files`,`close` 不等它;`moved` 只有在排隊超過 1 秒、而且看整個專案時才 `join`。跑 `-k t_slots_` 時,也實際看到第 1 支結束後還留著 `_TestSlot._list_before.<locals>.<lambda>`。那次推送時「前一支」究竟是哪一支,我沒有查證。

## 其他
- **筆記**:「小寫開頭(或底線接小寫)」和 `scripts/test_lumos.py:66` 的比對式相符。`Systems/證據包.md` 的措辭修改,我沒有回頭對程式行為。
- **證據包**:各筆前輪已答,這份材料沒有新增要答的。
- **圖譜固定席筆記**:這份只改一支測試的量法和筆記,沒看到破壞它們合約的地方。
- **實跑**:只在暫存複本跑了上述子集;未改壞時 `-k t_slots_` 為 393 過 0 紅,`-k t_deploy_observe` 為 231 過 0 紅。沒有跑整套。
- **清理**:我這一層暫存目錄已刪,repo 的 `git status` 乾淨。