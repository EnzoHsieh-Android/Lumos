severity: clean

三個重點都對齊,沒有 finding。

## 重點① validate_choice_gap 改用 findall(".//s:text",ns)
對齊。改後 `generate.py` 的 choice-gap 檢查跟同檔其他檢查用同一種找元素寫法,沒有第二種做法。
- 同檔通用檢查已經這樣寫:`generate.py` 有一行是 `for el in root.findall(".//s:text",ns):`。
- 別的檢查找元素也都是 `root.findall(".//*[@data-kind=…]")` 搭配 `ns`。
- 改動前用 `iter("{http://www.w3.org/2000/svg}text")` 手寫命名空間,是同檔唯一的例外,現在已去掉。
- 審材引句:「said=["".join(t.text or "" for t in el.findall(".//s:text",ns)) for el in rows]」
- 審材引句:「assert "it.date < cutoff" in "".join(t.text or "" for t in code.findall(".//s:text",ns))」

## 重點② README 修補措辭跟同段一致
對齊。中英文兩版的改法一樣,都是把「2026-12-15 起」改成「起新建的計劃」。
- 中文版沿用同段「規格閘……會兩邊對照:」的句式,只多了「新建的計劃」限定。
- 英文版同樣把 from 改成 for plans created from,同段其他句子沒動。
- 整份 README 只有這一處提到 2026-12-15,沒有別處留著舊說法。
- 審材引句:「2026-12-15 起新建的計劃，範圍裡有哪一項沒有任何條款負責，就擋下」
- 審材引句:「for plans created from 2026-12-15 on, if any scope item has no clause covering it, the plan is blocked」

## 重點③ Systems/README圖產生器 那行 WHY
對齊。修補後這行只留脈絡,寫法跟該篇其他 WHY 行一致。
- 修補刪掉了「代碼審 r1 架構對齊席指出」「正確性席在複本把徽章改……」這類審查過程描述。
- 保留 `[出處:]` `[因:]` `[不選:]` 三格,跟同篇其他 WHY 行的格子一樣。
- 新寫的 `[因:]` 只講程式為什麼要這樣做,不提是哪個審查席發現的。
- 這行的 `[出處:]` 只寫卷證路徑,同篇有些行是「使用者核可 [[…]]」。這屬於寫法偏好,不算第二種做法,所以不列。
- 審材引句:「[因:手寫 text 元素是第二條產生文字的路,改 text() 時那行不會跟著變;只比對 data 標記時,把擋下徽章改成放行、標記不改,--check 照過]」

最嚴重 severity:clean;blocking 共 0 條
