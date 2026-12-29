severity: clean

沒有發現要折的問題。上一輪四條重大問題和順帶修的那一條,在我驗的範圍內都成立。

## 三問

### ① 原問題的修復有什麼行為證據

**問題一:判定依據兩邊各寫一份**
- `_CHOICE_JUDGE_WEAK` 現在只有 `_choice_judge_weak` 在用,`_choice_kill_judge` 和 `_choice_stale_caused` 都呼叫它。我 grep 過判定值字串,沒看到第三份同一條件。
- 另外兩處相似寫法用途不同:`decisive` 判能否提早收尾,`guard kill` 摘要只算弱證據。
- 兩邊認的是同一列。原因那行字只在 `why` 以 `killed_unattributed` 開頭時才查。走到那一步時,編不過、逾時、模組指令表錯誤都已提早回傳。`order` 裡多出來的 `abort` 列不算弱證據。

**窮舉比對(修前 `ac8a4ae5e`,修後 `55798307a`)**
- 輸入:
  - 判定值:七種,加一個不認得的值。
  - `weak`:缺欄、True、False、空字串、`"x"`、None。
  - `compile_error`:有或無。
  - 列:缺列、None、`{}`,另加帶 `weak_why`、`cs_why`、模組指令表錯誤的列。
  - 組合:一支和兩支測試全組合,三支用縮減集合加所有順序;`whys` 四種。
- 指令:`python3.14 enum.py <我的資料夾>`,兩版 `scripts/lumos` 各載入成一個模組。
- 輸出:
```
judge cases 31278 diff 0
stale cases 125112 diff 0 gated diff 0
```
- 「diff 0」連丟例外的型別也算在內。
- 缺列時兩版都不丟例外。
- 有一點跟派工詞「值是 None 不可丟例外」不符:列的值是 None 時,`_choice_kill_judge` 會丟 `TypeError`,`{}` 會丟 `KeyError`。**修前修後一樣,與這次修補無關。**
- 我看到寫入 `p["rows"]` 的地方寫的是整列字典,沒找到會寫入 None 的路徑,所以不列為發現。

**問題二:看不出路徑在不在的分支沒測試**
- 在複本把整段 `lstat` 換成 `return not os.path.lexists(rdir)`,跑 `-k t_choice_stale_clear_tells`。
- 結果 3 過 1 紅,紅的是 `舊結果 看不出在不在 → 當成沒清乾淨  True`。

**順帶修的:訊號競態測試**
- 在複本把 `_kill_run` 登記後的 `if merge is not None and merge.interrupted:` 改成 `if False:`,跑 `-k t_choice_kill_merge_signal_race`。
- 兩案都紅:合併基準 60.5 秒,合併快篩 62.0 秒。快篩那案現在確實走到被測的那一行。

**新增案例「先判到帶弱證據的存活」**
- 在複本拿掉 `_choice_judge_weak` 的帶弱證據存活那一半,跑 `-k t_choice_stale_reason_same_platform`。
- 結果 7 過 1 紅,紅的正是這條新案例。

**問題三:測試改名**
- `git grep t_stale_results_`(排除審查卷證和帳本)沒有舊名殘留。
- 筆記裡四個 `[test:t_choice_stale_*]` 綁定,在 `test_stale_results.py` 各有剛好一個 `def`。

**問題四:斷路器停用後哪些壞法帶原因**
- 我直接驅動 `_kill_merge_iter`:26 個壞法,清理固定回清不掉,就緒與基準步驟用替身。
- 兩版都是第 1–5 和第 16 個壞法的 `whys` 帶清不掉的原因,第 16 個是停用後的試探快篩。
- 這跟問題筆記「停用後每隔幾個壞法試跑一次快篩,那一個又清不掉時照樣帶」一致。畫面那行字仍另需判定依據是 `killed_unattributed`,筆記前半句有寫。

### ② 修補處的正常、錯誤與相鄰路徑
- 正式程式只改了兩處:抽出共用函式,以及 `_choice_stale_caused` 改呼叫它。窮舉顯示兩個呼叫端的回傳沒有變化。
- `if r and _choice_judge_weak(r)` 對缺列、None、`{}` 仍然跳過,跟原本的 `or {}` 寫法一致。
- `guard-kill` 筆記補的那句「清不掉時記固定原因、不是 classify 的字串」,跟 `_kill_merge_screen` 開頭的寫法一致。
- 派工詞附的固定席筆記:
  - `guard-kill` 的兩條合約(離開碼優先序、`--json` 輸出單行):這次修補沒碰離開碼或輸出路徑,判不影響。
  - 其餘各篇(`search`、`re-inject`、`code-loop`、設計審處置閘、測試假綠形態等):修補沒改到它們管的程式,判不影響。測試假綠那條要求的翻紅驗證,已用上面三次改壞確認。

### ③ 新發現同一案例的修前修後
沒有新發現,所以沒有要歸因的案例。

## 資料狀態五問(只看這次修補)
- **新舊資料互讀:** 不適用,修補沒有新增或改變帳上欄位與原因字串。
- **寫一半:** 不適用,沒有新增寫入。
- **衍生資料:** 兩支測試檔改了,對應的簽章檔也跟著更新。我沒有驗簽章雜湊對不對。
- **時間:** 正式程式不受時間影響。訊號測試靠「30 秒內」對「60 秒掛住」區分,改壞時是 60.5 和 62.0 秒。
- **不可逆:** 不適用,沒有刪除或對外寫入的新行為。

## 沒驗的範圍
- 沒跑整套測試、`test_106` 其他案例、`t_choice_stale_*` 的端到端幾支,也沒跑合約鏡頭列出的綁定測試。
- 沒用真的 Gradle 實跑。
- 沒驗簽章與帳本內容。
- 沒讀第一輪的席報告與紀錄。
- 不對「整體沒有回歸」作保證。

## 清理
我刪了自己那一層 `/private/tmp/lumos-seat-work/code-清不掉的舊結果/正確性-sonnet`。另外刪了我三次翻紅測試在系統暫存留下的 `gctl-run-e108oi0m`、`gctl-run-48r9tsmi`、`gctl-run-xdubobkk`;同層其他 `gctl-run-*` 不是我的,沒動。repo 根目錄沒改任何檔。
