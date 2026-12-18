severity: major

沒有附加段。

修補本身沒有帶進新錯。(1)(2)(3)(4)都查過。需要處理的只有一件事:`_detect_test_dir_srcset` 的挑候選行為變了,而且守它的測試抓不到。

## F1 同模組同名字有兩個候選時,「不用再排序」的說法不成立,測試也沒守
severity: major
blocking: 是。「測試抓不住某個具體的錯(改壞、測試照綠)」算 major。

- 位置:`scripts/lumos` 的 `_srcset_test_dir_cands` 與 `_detect_test_dir_srcset._first`。
- 修補前,`_first` 是 `sorted(..., key=(順位, str(資料夾)))`,依字串排序。修補後改成取清單第一個,清單由 `sorted(repo_root.rglob(name))` 產生,依 Path 排序。
- 投稿者說「同一個模組每個名字最多一個資料夾」。這句不成立。模組取自符號連結解析後的路徑,資料夾卻是未解析的那個。兩個不同的資料夾因此可以落在同一個模組、同一個名字。
- 重現。佈局是 `app/src/test`(真資料夾)、`core/src/test`、`app-x/src/test`(符號連結指到 `app/src/test`),列管的檔是 `app/src/main/java/A.kt`。我用 `_detect_test_dir_srcset(base, ["test","androidTest"], near)` 分別跑修補前後的版本:
  - 修補前回 `app-x/src/test`。
  - 修補後回 `app/src/test`。
- 差別出在 Path 排序把 `app` 排在 `app-x` 前面,字串排序則相反。修補後的結果比較合理,但這是行為變了,不是「改了也一樣」。
- 測試缺口:我把 `for d in sorted(repo_root.rglob(name)):` 的 `sorted` 拿掉,再改成 `reverse=True`,`t_guard_scaffold_module_dir` 都 41 passed、0 failed,照綠。沒有任何案例在同模組同名字有兩個候選的佈局下比較結果。拿掉 `sorted` 後,選哪個會隨檔案系統列舉順序變。
- 文件:`_srcset_test_dir_cands` 的說明寫「同名字照路徑排」,這個承諾沒有測試守。
- 佐證:file: `scripts/lumos:30909` 是 `_srcset_test_dir_cands`,`scripts/lumos:30968` 起是挑候選的 `_first`。
引句:「for d in sorted(repo_root.rglob(name)):」
引句:「清單已照名字順序排,第一個就是」

## F2 訊息整行比 `_SPEC_PATH_LINE_MAX` 長約 15 字,上限說法沒講清楚
severity: minor
blocking: 否。只是文字上的出入,行為沒有錯。

- `_spec_path_said` 只拿「開頭加名字」去對 1500 字,行尾的「…(只列前 k 支)」是在判斷之後才接上。
- 實測整行最長 1424、1479 字,名字很寬時會到約 1514 字。測試用 `<=1530`,所以沒抓到。
- 常數註解與計劃寫的是「開頭加名字」,措辭正確;只是「整行上限」這個叫法容易讓人以為連尾巴也算進去。

## 逐項查證結果

**(1) 修補鏡頭**
- `_spec_path_said`、`_spec_path_over_line`、`_spec_path_unknown_line` 我用 0、1、19、20、21、22、200 個名字跑過,名字有短的、含 ESC 控制字元的、非基本平面字元的、300 字長的、含 NUL 的;另外試了開頭長 2000 字。
  - 每個尺寸的列出數都符合預期:19 與 20 全列,21 以上列 20 個並寫「只列前 20 支」。
  - 行首的總數(「共 N 支」、「另有 N 支」)與行尾的「只列前 k 支」沒有矛盾。
  - k 從不為 0。名字為空時沒有尾註。k 也不會大於實際列出的數。
  - `more` 為真時有印「至少」。
  - 開頭本身超過 1500 字時仍列第一個名字,尾註是「只列前 1 支」。
- `_srcset_near_mods` 與 `_srcset_no_pick_why` 全 repo 各只有一個呼叫端。呼叫端已經把「正好一個模組」處理掉,所以 `near_mods` 要嘛是空的、要嘛有兩個以上,`if near_mods` 與修補前的 `len>1` 等價。
- `_lens_spec_notes` 全 repo 只有一個呼叫端,三個參數都用關鍵字傳,拿掉預設值沒有漏傳的地方。
- `cmd_dispatch_lens_spec` 的條件式 `dirs = _spec_path_dirs(root) if dirs is None else dirs`,語意與修補前的 `if dirs is None:` 完全相同。空清單與 None 的差別沒變。
引句:「dirs = _spec_path_dirs(root) if dirs is None else dirs」

**(2) 逐處改壞**
我在複本裡各跑一次對應的單一測試,共 34 處。

- 已翻紅的 31 處:
  - 門檻與尾註:`min(...)` 拿掉、改成 19、改成 21;`k>1` 改成 `k>0` 與 `k>2`;`>` 改成 `>=`;`k<len` 改成 `<=`;`k-=1` 改成 `k-=2`;去掉「開頭」的字數;尾註的 k 換成 len,換成 20;行首總數拿掉,或被 `min` 截成 20;「至少」拿掉;`_SPEC_PATH_LINE_MAX` 改成 1600 與 1400;第一個名字不強制列。
  - 測試骨架那一側:`any_in` 的初值與賦值改壞;`if near_mods` 改成 `if not near_mods`;`near and not any_in` 改成 `near and any_in`;`cm == mod` 改成 `!=`;`next(…)` 改成取最後一個;兩處 `continue` 改成 `break`;名字順序反轉;條件式兩邊對調;`dirs` 一律重算。
- 照綠的 3 處:
  - `sorted(...)` 拿掉:F1。
  - `sorted(..., reverse=True)`:F1。
  - `dirs = dirs or _spec_path_dirs(root)`:等價,`_spec_path_dirs` 永遠回至少固定六種,不會是空清單。
- 另一個照綠的是 `max(1, min(...))`,名字為空時輸出也一樣,屬等價。

引句:「k = min(len(names), _LENS_SPEC_MAX_NAMED)」

**(3) 回歸**
被改掉的既有斷言都是行為真的變了:尾註從「後面 N 支沒列」改成「只列前 k 支」,認不得那行的開頭加上總數。沒有為了讓測試過而放寬。

**(4) 文件與程式**
- 預期值表 19、20、21、22 支那幾列,和我實際叫函式的結果一致。
- 25 支加 110 個 ESC 那一列也一致:行尾 k 小於 20,整行沒有「20」。
- `Systems/派工鏡頭.md` 與計劃〈做法〉兩行訊息的句子,和程式一致。
- 唯一不一致是 F1 的「同名字照路徑排」,以及 F2 的「整行上限」叫法。

最嚴重等級:major,blocking 共 1 條。
