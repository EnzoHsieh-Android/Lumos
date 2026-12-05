severity: clean

我沒有找到跟既有做法不一樣的地方。

## 1. 分層與依賴方向:對齊
- 新的輔助函式 `_content_diff_unguarded(src)` 和常數 `_CDIFF_GETTERS` 放在模組層,緊貼在它服務的測試前面(`scripts/test_lumos.py` 約 83776 行起)。
- 它只吃原始碼字串、不呼叫別的輔助,測試用 `Path(GRAPHCTL).read_text` 把原始碼餵進去,沒有跨層直呼。
- 鄰居的放法一樣:`_text_git_calls_missing_errors(src)` 在模組層、吃字串、緊貼自己的測試,`_abs_join_sites(src)` 也是。
  - file: `scripts/test_lumos.py:15548`
  - file: `scripts/test_lumos.py:82391`

## 2. 命名與錯誤處理:對齊
- 底線前綴、函式內 `import ast as _ast`,跟 `_abs_join_sites`(82395 行)和其他測試相同。
- 判斷結果用「回傳清單加 `check(...)` 斷言」,不丟例外,跟鄰居一致。
- 翻紅釘在真實的 `GRAPHCTL` 原始碼上改壞再斷言,跟既有守衛測試做法相同。
- 不涉及日誌。

## 3. 第二種做法:沒有
- 父節點表 `parents = {c: n ...}` 在輔助函式內自己建一份。鄰居 `_text_git_calls_missing_errors` 也是各自內嵌建一份,測試總檔或 `scripts/lumos` 裡沒有共用的找父節點輔助。
  - file: `scripts/test_lumos.py:15557`
  - 所以這不算第二種做法。
- 旗標補法:39 處新增的 `--no-ext-diff` 全部緊接在 `"diff"` 後面。
  - 這跟既有帶旗標的呼叫同形狀,涵蓋 `_nodehome_git`、`_ns_git`、`_lens_git`、`_fix_git_z`、`_testmap_git` 和直接 `subprocess.run`。
  - file: `scripts/lumos:16728`、`scripts/lumos:43483`、`scripts/lumos:71543`、`scripts/lumos:73875`
- 新補的 39 處全是只取檔名、統計、狀態的呼叫,沒有取內容的,所以不補 `--no-textconv`。
  - 既有的 `--no-textconv` 都在會輸出內容的呼叫上,例如 `scripts/lumos:6757`、`scripts/lumos:70238`、`scripts/lumos:73910`。
  - 既有的只取檔名呼叫(`scripts/lumos:17210`、`scripts/lumos:18089`)本來就沒帶,所以這次的做法一致。
- 筆記的作廢行寫法:`[status:superseded] [被取代:[[…]]]` 放在行尾,跟既有同型的 PITFALL 作廢行位置一致。
  - file: `docs/lumos-toolchain-knowledge/Systems/test-guard.md:23`
  - file: `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md:73`
- `[防回歸:無 已作廢]` 符合前綴表「三選一」的要求,既有檔裡也有 `[防回歸:無 …]` 的先例(共 10 筆)。
- 新 Issue 的 `status: resolved` 沒有「✅ 已修正」橫幅。既有的 31 篇 resolved Issue 裡 19 篇沒有、12 篇有,這邊沒有單一慣例可比,所以不列發現。

不對齊共 0 條,其中 major 0 條

## 我在 repo 跑過的 git 指令
- 沒有跑任何 git 指令,只用 Read、grep 和 sed 做唯讀檢查。
- 臨時目錄已用指定的整行指令刪除,上層仍在。
