severity: major

## F1 選擇點那份清單裡,已交給 AI 的決定排在還沒回答的存活前面,占掉前五題

severity: major
blocking: 是
引句:「選擇點那份清單沒有另外算名額:標了的排在還沒回答的題後面」
file: `scripts/lumos:23280`
依據: repro: 臨時腳本直接呼叫 `_sd_merge_asks` 與 `_choice_human_asks`(1 題沒標的決定、5 題標了的決定、1 個存活)
```
before 存活排第 2 / 2
after 存活排第 7 / 7
    第 1 題:d-00000001 〔其他〕情況1
    第 2 題:d-00000002 …(已交給 AI 先做:Q2,還沒有人確認)
    …第 5 題同樣是標了的
    其餘 2 題:…
    第 7 題:存活:退款檢查拿掉測試照綠 — a.kt:1
```
歸因: 有證據的修復回歸(相對 eae5c110)。
- 修前版把標了的題整個拿掉,所以存活排第 2。
- 相對主線沒有變差,因為主線這幾題是沒回答的決定,本來就排在存活前面。
- 兩版的題目清單是我照各版規則手組後餵進去的,沒有經過 `_sd_view`。修後的順序「沒標的前五、標了的接後面」另由讀碼確認。

失敗場景:
- `_sd_merge_asks` 把沒回答的決定排 rank 0、存活排 rank 1,沒有看 `handed`。
- 所以只要沒標的決定不到五題,標了的決定就先占前五,還沒回答的存活(例如退款檢查)掉到「其餘」。
- 標了的是「先不用再問」的題,卻占掉「一次先問前 5 題」的位置。這跟條款 S6「不算進先問的五題」相反。
- 計劃〈已知限制〉只說「排在還沒回答的題後面」,跟實際不符,所以不能當已知限制放過。

存活沒有從清單消失,「其餘」仍逐題列出。

修法方向:併題時讓標了的排在存活與寫死的值之後。現有 `t_handed_item_category_slot` 傳給 `_sd_merge_asks` 的存活是空的,抓不到這件事。

## F2 因為標註而補上來、實際問了的那一題,寫完後沒再列出就整個消失

severity: major
blocking: 是
引句:「先問的是「還沒有人回答的前五題,加上所有標了的」:標了的接在五題後面」
file: `scripts/lumos:22944`
依據: repro: 暫存專案實跑。動工前列 6 個決定,第 6 個是「退貨之後那筆款怎麼辦」;把第 1 個交給 AI;寫完後重列一份不含它的清單,跑 `spec-origin --all`
```
main   動工前先問: 第1–5種情況
main   寫完後有那一題退款嗎: False | 問過沒再列出 5 題
before 動工前先問: 第2–5種情況、退貨之後那筆款怎麼辦
before 寫完後有那一題退款嗎: False | 問過沒再列出 4 題
after  動工前先問: 第2–5種情況、退貨之後那筆款怎麼辦、第1種情況
after  寫完後有那一題退款嗎: False | 問過沒再列出 5 題
```
歸因: 有證據的原有漏查。修前 eae5c110 同樣消失;主線沒問過第 6 題,所以不算同一問題。

失敗場景:
- `_sd_unanswered` 用「動工前全部決定、不看標註」重挑前五,認定那五題才是問過的。
- 實際印給人問的卻是「沒標的前五」,第 6 題就在裡面。
- 沒人回答、寫完後那位 AI 又沒再列出時,第 6 題不在「問過沒人回答」,也不在任何清單。
- 推送前那一行也不數它。
- 改不回來的題(退款)就這樣不見了。
- 手冊「工具只認第一批那五題」在使用者眼裡,第一批就包含它。

修法方向:`_sd_unanswered` 挑題前,用同一份 marks 先把標了的分開,再聯集回來。

## F3 降級的符號題被標註這條路沒有任何測試

severity: minor
blocking: 否
引句:「_so_mark(items, marks)」
file: `scripts/lumos:21854`
依據: `scripts/lumos_tests/test_handed_to_ai.py:152`(整檔只在這個輔助函式讀 `degraded`,沒有一個案例造出降級題)
歸因: 未判定(修前版的降級路徑也沒有對應案例)。

失敗場景:把 `_so_listed` 裡的 `"degraded"` 拿掉,降級題登記 `item` 會被誤擋成「不在工具清單裡」,手改進去的會講「沒有這一題」。讀碼推定測試照綠。改壞試驗未跑,機器讓出中。

我沒有升成 major:現行行為看起來是對的,受影響的是「舊程式出現過的符號」這一小類。

另外,降級題不接在先問的題後面,不帶 `--all` 只印題數。交給 AI 那一段卻寫「照舊列著」,計劃寫「加上所有標了的」。

## F4 新測試 `t_handed_item_never_hides` 離逾時上限很近

severity: minor
blocking: 否
引句:「def t_handed_item_never_hides():」
file: `scripts/lumos_tests/test_handed_to_ai.py:284`
依據: repro: `python3.14 scripts/test_lumos.py -k t_handed_item`
```
147.4s  t_handed_item_never_hides  (餘裕 1x)  ⚠ 餘裕不足 3 倍(上限 180s)
34 passed, 0 failed
```
歸因: 未判定(量的時候機器很忙)。

失敗場景:負載再高一點就逾時翻紅。這支開了 8 個暫存專案,可以拆成兩支。

## 三問

**① 上一輪的猜字漏看與誤擋還在嗎?** 不在了。
- `_PqMoved`、`_pq_plan_read`、`_pq_item_texts` 已刪,`scripts/`、`skills/`、`docs/` 裡沒有殘留呼叫。
- `-k t_handed_item` 是 34 過 0 失敗。其中 `never_hides` 的各種寫法都「標上、一題都沒少」。
- 但「沒有任何題會離開清單」在 F2 的情形不成立。

**② 有沒有弄壞別的行為?**
- F1 是這次修補帶進來的。
- 沒有交給 AI 的題時,跟主線一致。實跑兩版結果:
```
只有寫死的值 () / --json / --all  相同
加決定清單   () / --json / --all  相同
--answer 兩版相同: True
```
- 範圍是有寫死的值與決定、沒有待決問題的計劃。「有待決問題但都不是交給 AI」未跑,機器讓出中。

**③ 同一案例修前、修後:** F1 修前排第 2、修後排第 7;F2 兩版都消失。

## (甲) 刪掉猜字之後的殘留

- **函式還原**:`_so_judge`、`_so_items`、`_so_occs`、`_so_answer_target`、`_sd_points`、`_sd_merge_asks`、`_sd_pick`、`_sd_push_remind` 用 AST 逐行比,跟主線 9870f817 相同。
- **已刪的鍵**:`moved`、`not_moved`、`clauses`、`_tests` 在相關路徑沒有人再讀。
- **文件與說明字串**:`--item` 說明、手冊 05、兩篇 Systems 筆記已改成新行為。
- **計劃裡的舊話**:只剩裁定沿革與〈改掉的裁定〉,屬於歷史敘述。

## (乙) 改不回來的題會不會從清單上消失

除前兩列外都是讀碼判斷,或由上面已跑的測試涵蓋。

| 路徑 | 結論 |
|---|---|
| 動工前問過沒人回答、推送前那一行 | **會,見 F2**(推送前那一行未實跑) |
| `choice-points` | 不消失,但存活被擠出前五,見 F1 |
| 人讀版、`--json`、`--all` | 標了的永遠在 `ask`,不進 `rest`,不會被截掉 |
| 降級的符號題 | 仍在 `degraded`;不帶 `--all` 只印題數,主線也一樣 |
| 同題號既是決定又是寫死的值 | 值併進決定那一組,標註跟著組走 |
| `--answer` 之後改口 | 回過的不再標;另有說法的值仍列著;照這樣的進「去掉」並逐條印 |
| 清單讀不懂 | `marks` 為空,一題都不動,只印讀不懂那一句 |
| 規格閘題數 | 這次修補沒動 |
| 收了寫完後那份,標了的是動工前第 6 題以後且沒再列出 | 工具清單上不見,但交給 AI 那一段仍列這題,並講「沒有這一題」 |

## 未驗範圍與待代跑

以下未跑,機器讓出中:
- `-k t_handed_item` 以外的 `t_handed_*`。指令 `python3.14 scripts/test_lumos.py -k t_handed`,預期全過。
- F3 的改壞試驗:在副本把 `_so_listed` 的 `"ask", "rest", "degraded"` 拿掉 `"degraded"`,跑同一指令,預期全綠,也就是沒有守住。
- 「有待決問題但沒有交給 AI」跟主線的逐字比對:用 `_hd_plan(_hd_q(), quotes=_SO_Q, …)` 建專案,兩版各跑 `spec-origin` 與 `--json`,預期相同。
- 固定席:派工附的參考資料寫鏡頭超時、沒有附節點,我沒有逐條判。

F1、F2 都已實跑,不需代跑。F1 的最小重現如下(`m` 是載入 b6e8298f 版的模組):
```python
dec = lambda i, h: {"id": f"d-0000000{i}", "rows": [{"category": "其他", "situation": f"情況{i}", "now": "做法"}], "val": None, **({"handed": f"Q{i}"} if h else {})}
surv = {"question": "存活", "weak": False, "risk": [], "rows": [({"file": "a.kt", "line": 1, "fp": "x"}, {"pending": False})]}
m._sd_where_text = lambda r: "z"; m._sd_more = lambda *a, **k: []
out = m._sd_merge_asks([surv], [{"plan": "Projects/P_計劃.md", "g": g, "rep": {}, "cover": set(), "said": None} for g in [dec(1, False), *(dec(i, True) for i in range(2, 7))]])[0]
print([a["question"].startswith("存活") for a in out].index(True) + 1)   # 現在印 7;照計劃的說法應為 2
```

## 其他

- 工作區多了一個未追蹤的 `docs/.ledger/governance/20261227T092746728008Z-6408fc99.jsonl`。內容是 `code-delegate-answer r4 沒過:tests-green(488.5s)` 的 fix-check 警告。我沒有跑過 fix-check,所以沒動它,請你確認來源和那個紅燈。
- 我自己的臨時目錄已刪,沒有改 repo 內任何檔。
- 中途有一支比對函式的腳本跑太久,我用 TaskStop 停掉後改寫重跑。

最高等級:major
