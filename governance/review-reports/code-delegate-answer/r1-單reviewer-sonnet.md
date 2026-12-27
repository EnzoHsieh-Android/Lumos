severity: major

## F1 `item` 尾端或開頭多一個空白,就跳過工具清單核對,改不回來的題照樣登記成交給 AI
severity: major
blocking: 是
引句:「not item or not _PQ_ITEM_ID_RE.fullmatch(item)」
file: `scripts/lumos:16392`
依據: repro: 在一次性小專案裡跑 `lumos question-set P_計劃 Q3 status=交給AI undo=設定值 "source=先照 A:…;沒選 B:…" "item=v-0bd82484 "`。v-0bd82484 綁的條款有「退款」。實跑輸出:
```
== 正確寫法 rc 2 擋下:item 的 v-0bd82484 那一題有「退款」,可能改不回來;這一題留 待人,附建議答案再問一次,檔案沒動
   檔裡: ['status: doing', 'status: 待人']
== 尾端多一個空白 rc 0 ✓ question-set Projects/P_計劃.md: Q3 改了 status、undo、source、item
   檔裡: ['status: doing', 'status: 交給AI', 'item: v-0bd82484']
   規格閘待決: ['[spec-gate] 待決問題: ✓ — 1 題,沒有擋進實作的', …]
== 清單沒有的題號+空白 rc 0 ✓ …
   檔裡: ['status: doing', 'status: 交給AI', 'item: v-12345678']
   規格閘待決: ['[spec-gate] 待決問題: ✓ — 1 題,沒有擋進實作的', …]
```

**走到哪裡出錯:**
1. `_pq_item_refuse` 拿到的是還沒去空白的原始參數 `"v-0bd82484 "`。
2. `fullmatch` 不過,函式當成「格式不對,留給寫入規則講」直接返回。
3. 寫入時 `_pq_fmt` 做 `v.strip()`,存進檔裡的是合格的 `v-0bd82484`。
4. `_pq_item_problems` 只看格式與重複,所以放行。

**後果:**
- 計劃條款 S2 與〈什麼時候擋〉第 7 條要求回 2、檔案不變,實際寫成功。
- 規格閘印 ✓。
- 「找不到那一題」與「那一題有改不回來的字」兩道都被跳過。
- `spec-origin` 移出名額時還會再查一次字,所以那一題不會從先問的清單消失。但它已經被記成「AI 可以先照做」。

`$(…)` 或複製貼上帶進空白、換行很常見。`question-add --item` 走同一條路。

**建議:** 核對前用跟寫入相同的 `strip` 與 NFC 正規化 `item`。`t_handed_item_refuses` 目前沒有這個輸入,拿掉正規化也照綠,補一列帶空白的案例。

## F2 寫死的值來自預期值表時,那一列的輸入欄不掃,退款列的值仍可交給 AI 並移出先問的題
severity: minor
blocking: 否
引句:「return [*(v["value"] for v in it["values"]), *it["tests"], *([rep["claims"][it["clause"]]["body"]] if it["clause"] else [])]」
file: `scripts/lumos:16383`
依據: rule:Projects/交給AI決定的回答_計劃#S2

**重現:**
- 預期值表列是 `| S2 | 使用者申請退款 | 顯示 3000 筆 | 沒寫 |`。
- 條款 S2 內文是中性的「系統 應 照規定的數量」。
- `question-set … item=<那個 3000 的題號>` 回 0。
- `spec-origin` 把它移出先問的題,印成「工具清單那一題(不另外問):v-0bd82484 「3000」 — 預期值表第 32 行,條款 S2」。整行看不到「退款」。

程式照計劃第 7 條的字面做(只看值、測試名、條款內文)。但這個值的情境明明寫在同一列,改不回來的字卻沒被看到。建議把來源那一列的文字也納入掃描,或在〈已知限制〉寫明這個缺口。

## 固定席逐條判定
- **lumos-cli-read(search 排除 superseded 的合約)**:不影響。這次只多了健檢對交給 AI 題的規則,沒碰 search 濾網。
- **pitfalls-code-loop**:不影響。`_pitfalls_stage` 只把「交給AI」加進還沒結的清單,分級與派席邏輯沒動。
- **bound-tests-gate**:不影響。沒碰 code-loop check 或綁定測試的執行。
- **guard-kill(退出碼優先序、`--json` 單行)**:不影響。diff 沒碰 guard kill。
- **lumos-cli-lifecycle(re-inject 保留 sentinel 之外內容)**:不影響。沒碰注入。
- **測試假綠形態**:不違反。舊版模擬那支有前置斷言,覆蓋缺口只有 F1 那一個輸入。
- **測試執行器**:不影響。新分檔用 `-k t_handed` 能載入並跑到。
- **loop-convergence-recording**:不影響。沒碰審查記帳。
- **其餘超出上限、只列名的節點**:這次沒有逐篇打開。

附的 manifest 沒有隱患題,也沒有角色卡。

## 其他查過的項目
- `python3.14 scripts/test_lumos.py -k t_handed`:114 passed, 0 failed。
- 拿合併前那版 `scripts/lumos` 讀新計劃:
  - 規格閘回 1。
  - 那筆原話列為不算數。
  - 50 不算人說的。
  - `question-set` 拒寫。
- 照規格閘印的救法指令實跑,回 0。
- 原話標頭寫法打錯時(多空格、多句號),那一筆讀不懂、不算數,不會變成同意。
- `choice-points` 那份清單會拿掉移出的決定題,且不另外列出。筆記 `Systems/細節出處檢查` 有寫明這是刻意的,所以不列為發現。
- 併發依派工的威脅模型視為範圍外。

我的實驗目錄 `/tmp/lumos-seat-work/code-delegate-answer/單reviewer-sonnet` 已刪除,repo 內沒有改動任何檔。

最高等級:major(F1,1 條;另有 F2 一條 minor)。
