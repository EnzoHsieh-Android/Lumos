severity: clean

本輪修補沒有發現會讓人照文件做錯的地方,也沒有文件與程式行為不符之處。三個重點逐一查證如下。

## ① 「新建的計劃」對得上程式怎麼判新舊,中英一致
- 程式用 `_plan_sources_is_new` 判新舊,規格閘和推送前都傳 `since=_scope_cover_since()`,預設是 `_SCOPE_COVER_SINCE = "2026-12-15"`。
- 它先看 `created` 欄位是否不早於生效日,不然看「`created` 與第一次進 git 取較晚者」是否不早於生效日;生效日當天也算新。「2026-12-15 起新建的計劃」與此一致。
- `created` 早於生效日、但第一次進 git 晚於生效日的計劃,程式也會判新。「新建」仍可涵蓋這種情形,所以不算錯。
- 規格閘只在「新」且有問題時擋下(`rc=1`)。推送前 `_spec_gate_push_scope` 同樣只對新計劃擋,所以「推送前會對這次改到的計劃再算一次」沒有寫錯。
- 中文 README 和英文 README 的第 162 行都已改成「起新建的計劃 / for plans created from 2026-12-15 on」,兩邊一致。
- 環境變數 `LUMOS_SCOPE_COVER_SINCE` 可以覆寫生效日。這是維運開關,README 不寫也可以。

引句:「2026-12-15 起新建的計劃，範圍裡有哪一項沒有任何條款負責，就擋下」
引句:「for plans created from 2026-12-15 on, if any scope item has no clause covering it, the plan is blocked」
file: `scripts/lumos:15279`
file: `scripts/lumos:15341`

## ② `--check` 跑得過,而且變異會紅
- 在審材目錄原樣跑 `python3 assets/readme-diagrams/generate.py --check`,得到「28 bilingual SVGs: validated…」,結束碼 0。
- 我在臨時複本改產生器、重新產生 SVG、再跑 `--check`。四種改動都在 `validate_choice_gap` 失敗:
  - 把擋下徽章的中英字樣都改成放行、標記不動:斷言失敗,印出三列都是「放行」。
  - 把程式碼卡的 `<` 改成 `<=`:`"it.date < cutoff" in …` 斷言失敗。
  - 只改中文版徽章:斷言失敗。
  - 把擋下徽章改成「放行後擋下」(同時含兩個字樣):斷言失敗,因為第三列變成放行也擋下。
- 改用 `findall(".//s:text",ns)` 後,文字照樣能抓到。程式碼卡的 `&lt;` 取出後是 `<`,比對沒有問題。

引句:`said=["".join(t.text or "" for t in el.findall(".//s:text",ns)) for el in rows]`
引句:`assert "it.date < cutoff" in "".join(t.text or "" for t in code.findall(".//s:text",ns))`

## ③ 修補沒有帶進新的錯,筆記那行仍準確
- 兩處 `iter("{http://...}text")` 換成 `findall(".//s:text",ns)` 是等價改寫,沒有改變行為。
- `Systems/README圖產生器` 那行 WHY 的「因」欄現在寫「手寫 text 元素是第二條產生文字的路,改 text() 時那行不會跟著變;只比對 data 標記時,把擋下徽章改成放行、標記不改,`--check` 照過」。
- 這句與我實驗的結果相符:加了畫面文字比對之後,同一個改動會被抓到。
- 「出處」欄指向 r1-intake.md,「不選」欄沒有變,也沒有過程紀錄殘留。

引句:`[因:手寫 text 元素是第二條產生文字的路,改 text() 時那行不會跟著變;只比對 data 標記時,把擋下徽章改成放行、標記不改,--check 照過]`

臨時目錄已刪除。

最嚴重 severity:clean;blocking 共 0 條
