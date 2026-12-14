severity: clean

我沒有找到需要列為 finding 的問題。以下是已驗的正向主張與證據。實驗在 `/tmp/lumos-seat-work/code-多模組設定漏列模組要講/正確性-sonnet/` 下進行,收尾時已用指定的字面指令刪掉。修前 `c7ace67`,修後 `780b064`。

## 已驗主張

### repair-1:資料夾裡有同名建置檔時,上一層不再被誤判成模組
- 輸入:提交樹有 `lib/build.gradle.kts/build.gradle.kts`(外層是資料夾)與 `lib/src/L.kt`,呼叫 `_gradle_build_dirs_at(root,"HEAD",["lib/src/L.kt"],20)`。
- 預期:回空集合(計劃〈做法〉:只認路徑正好等於候選的一般檔)。
- 修前:回 `{'lib/build.gradle.kts'}`。回傳的是不相干的資料夾,不是 `lib`,所以修前的錯誤確實存在。
- 修後:回 `set()`。
- 兩版用同一支探針跑在同一份提交樹上,可以比較。歸因:有證據的修復效果。
- 補充:修前列整棵樹那條路(候選超過 1000 個)也有同樣的錯。我補了一例,輸入是 1001 個 `d{i}/x.kt` 加上 `app`、`money`、`lib`,結果如下。這是上輪 r1 一併被修好的同族缺陷,不是新發現。
  - 修前:`['app','lib/build.gradle.kts','money']`
  - 修後:`['app','money']`

### preserve-1:正常專案的結果不變
- 輸入:`app/build.gradle.kts` 加 `money/build.gradle`。
- 修前與修後都回 `{app, money}`。
- 候選超過上限改列整棵樹時,答案同樣是 app 和 money,與只查候選的結果等價。
- 符號連結與資料夾不算,由 `t_gradle_module_of` 的既有列覆蓋。
- 對關鍵問(a),走法如下:
  - 呼叫端只拿檔的上層資料夾組候選,所以 `want` 涵蓋所有會被查表的資料夾。
  - 列整棵樹多出來的項目只會是候選以外的資料夾,被濾掉不影響 `_gradle_module_of` 的結果。

### preserve-2:`_e2e_gate_modules` 的過濾等價
- (b) 修前用 `_e2e_norm` 後的集合,加上 `_e2e_prefixes(f, 64)` 查表。修後用 `_e2e_scope_hit` 的第一格,它是逐項 `_e2e_under(p, d)`,`apps` 同樣先過 `_e2e_norm`。
  - 結尾斜線與 `./` 開頭兩種寫法,在兩邊都先被 `_e2e_norm` 正規化。
  - 唯一差別是深度。修前只比對前 64 層前綴,修後不限深度。
  - 設定檢查 `_e2e_paths_err` 已擋 `>=64` 個斜線(`scripts/lumos:53690`),所以合法的 `app_dirs` 兩邊結果一樣。
  - app_dirs 為空字串時,`_e2e_under` 不會命中,修前修後都不命中。
- (c) 拿掉 `apps` 之後,函式內沒有殘留引用。我用 grep 對該函式範圍檢查過。
- 判斷式的語意也等價:`app is not None or inside or .lumos or (no_excl and default_excluded)` 涵蓋修前的兩個條件。修前先看 `.lumos` 與 apps 前綴,再看 `inside` 與預設排除,合起來是同一個集合。
- 測試:修後 `t_e2e_gate_uncovered_module` 通過 31 條。
- 變異:把 `app is not None or inside or` 改成 `inside or`,該測試翻紅(30 通過、1 失敗)。測試確實守得住 app_dirs 包住(含被 exclude 扣掉)的那一列。

### preserve-3:`t_gradle_module_of` 改成 `_load_lumos()` 後仍有鑑別力
- 修後 28 條斷言通過。
- 變異:把 `p in want` 還原成 `name in _GRADLE_BUILD_NAMES`,測試翻紅(27 通過、1 失敗)。新增的 lib 那一列真的抓得到修補被拿掉。
- `_load_lumos()` 每次呼叫重新 exec 一份模組(`scripts/test_lumos.py:13267`)。測試內換掉 `_ls_tree_items` 與上限,不會污染共用的 `_load_lumos_inproc` 單例。這修補是對的。
- 變異前我清過 `__pycache__`,翻紅不是因為沒載到新碼。

## 三問
1. 原問題的修復效果:有行為證據。同一支探針在修前回 `{'lib/build.gradle.kts'}`,在修後回 `set()`,兩條路徑(只查候選與列整棵樹)都修好。
2. 修補處的正常、錯誤與相鄰呼叫路徑:正常專案、候選超過上限、`_e2e_gate_modules` 的各種過濾都成立,兩支相關測試修後全綠,並各自經一次變異驗證會翻紅。
3. 新發現的同案例修前與修後:無新發現。唯一額外發現是列整棵樹那條路修前也有同樣的錯,已列在 repair-1 的補充裡。

## 未驗範圍
- 沒跑不帶 `-k` 的全套。
- 沒驗工作樹模式。計劃本身說不做,diff 裡的 `report_only_modules` 註解也如此說明。
- 沒驗 `_gradle_module_candidate` 在檔案系統上的既有行為。它不在這次差異內,既有測試不動。

## 圖譜鏡頭
這次沒有附固定席筆記,LENS 說計算超時。我核對了差異裡的筆記改動:
- 計劃筆記的〈做法〉與〈審計修正紀錄〉兩處新文字,跟程式的現況一致。只認路徑正好等於候選的一般檔,這與 `_gradle_build_dirs_at` 的 `p in want` 相符。
- `_e2e_gate_modules` 步驟 2 寫的是改用 `_e2e_scope_hit`,也與程式一致。
- 沒有發現筆記與程式對不上之處,也沒有新增殘留決策。

引句:「p = os.fsdecode(pb)」
