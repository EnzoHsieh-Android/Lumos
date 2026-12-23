severity: clean
model: claude-sonnet-5-6

這份修補差異沒有發現跟專案既有做法不一致的地方。

**1. 分層與依賴方向跟鄰居一樣嗎?一樣。**
- 測試取節沿用既有的 `_csperf_skill_section`(`scripts/test_lumos.py:161777`),它底下是 `_cssec_md_section`(`scripts/test_lumos.py:158852`),沒有另寫一支切節的函式。
- 讀 C# 入口頁改用既有的 `_csperf_skill_text`(`scripts/test_lumos.py:161769`)。
- 「直接讀入口頁、不接附檔」符合 `_skill_doc_text` 說明裡寫的分工(`scripts/test_lumos.py:172-176`)。
- `scripts/lumos` 只改了三處註解,依賴方向沒有變。

**2. 命名與錯誤處理跟鄰居一樣嗎?一樣。**
- `(節標題, 整行)` 的常數形狀和整行相等的比法,照 `_CSSECDOC_HARD_RULES`(`scripts/test_lumos.py:162832`,使用處約 `:162920`)。
- 用 `_need_src` 前置、用 `check` 回報、找不到時回空字串讓檢查變紅,都跟既有寫法相同。
- 第一個二級標題之前那段用 `split("\n## ", 1)[0]` 取,同檔多處這樣寫(例如 `scripts/test_lumos.py:16193`、`:121724`)。
- 兩篇系統筆記的 `WHY:` 仍是 `[出處:]`、`[因:]`、`[不選:]`、`[test:]` 的形狀。一行寫兩個 `[不選:]` 在其他幾篇系統筆記已有先例。

**3. 有沒有引入第二種做法,或自創鄰居已有的工具函式?沒有。**
- `_tq_cli_half` 用語法樹列函式,專案既有多處同樣做法(`scripts/test_lumos.py:1223`、`:48741`)。
- 傳給子程序的 `類別.方法` 名稱,以及核對 `Ran N tests`,跟鄰居一致(`scripts/test_lumos.py:122552-122562`、`:122567-122575`)。
- 讀入口頁的 `**參考檔**` 那一行來對照附檔名,既有測試也是就地解析(`scripts/test_lumos.py:162890`、`:211268`)。抽檔名用的正則跟 `_cl_chapters` 同形(`scripts/test_lumos.py` 約 `:160-167`),沒有現成函式可以重用。

我只讀了差異和同層對照程式,沒有跑任何測試,也沒有建立暫存目錄,所以沒有需要清掉的東西。

不對齊共 0 條,其中 major 0 條。
