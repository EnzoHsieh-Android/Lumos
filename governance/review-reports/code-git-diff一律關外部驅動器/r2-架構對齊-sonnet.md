severity: clean

我只做了唯讀對照:讀 r2-snapshot.patch 與 r2-repair-review.patch,對照 repo 裡的鄰居檔。沒有實跑測試。

## 修補範圍(歸因基準)
- 修前 30d1d41a6 到修後 1b4373d58 之間只有一個提交。
- 修補內容有四塊:
  - `_content_diff_unguarded` 把 `in` 右邊的清單算成非指令。
  - 範圍改成取最內層清單或呼叫。
  - 新增 `_CDIFF_SEQ_ENDS`,讓旗標在 `--end-of-options` 之後算沒防護。
  - 筆記作廢與說法更新。

## 問 1:分層與依賴方向
**對齊,無跨層直呼。**
- `_content_diff_unguarded(src)` 是模組層的純函式,只吃原始碼字串、回傳 `[(行號, 摘要)]`。呼叫它的只有 `t_lumos_content_diffs_all_disable_external_drivers`。
- 鄰居也是這個形狀:模組層輔助函式搭配吃 `src` 的測試。
  - `_text_git_calls_missing_errors(src)`:`scripts/test_lumos.py:15548`
  - `_abs_join_sites(src)`:`scripts/test_lumos.py:82391`
  - `_cl_reason_kind_sites(src)`:`scripts/test_lumos.py:89012`
- 修補只動這個輔助函式內部和測試的形狀樣本表,沒有新增對 scripts/lumos 的呼叫。scripts/lumos 這次只改了 `_situation_rule_check` 的 docstring,對應 patch 約第 191–217 行。

## 問 2:命名與錯誤處理
**對齊。**
- 命名:
  - 新常數 `_CDIFF_SEQ_ENDS` 與既有的 `_CDIFF_GETTERS` 同前綴、同為底線加大寫,模組層常數寫法跟 `_RC_*`、`_ARCH_*`、`_MB_CFG` 一致(`scripts/test_lumos.py:4558`、`16132`、`17994`)。
  - `import ast as _ast` 寫在函式內,與同檔多數 ast 守衛相同(例如 `scripts/test_lumos.py:1185`、`15658`、`17516`)。
- 錯誤處理:
  - 沒有新增例外處理。
  - 測試斷言走 `check(...)`,和鄰居一致。
  - 翻紅釘沿用原本在真實原始碼上拿掉頭、中、尾各一處旗標的做法。新增的形狀樣本照舊用 `(code, want, label)` 三元組。
- 筆記作廢行用 `[防回歸:無 已作廢] [status:superseded] [被取代:[[Issues/…]]]`,與已存在的寫法同形。
  - 對照 `Systems/guard-kill.md:90`、`:92`,以及 `Systems/android-e2e-acceptance.md` 修前就有的同類行。
  - 作廢 PITFALL 的 `[被取代:]` 有填、`[出處:][根因:]` 沒刪。
- 說明「做法改了」的寫法,修補用「2026-12-05 起…」句式,與同一篇和鄰篇一致。
  - 見 `Systems/hook信任邊界.md` 修補後的兩行。
  - 見 `Systems/規格閘.md` 的 PITFALL 作廢行。

## 問 3:第二種做法
**未發現。**
- **父節點表**:`_content_diff_unguarded` 內建 `parents = {}`,用迴圈填。鄰居 `_text_git_calls_missing_errors` 是 `{c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}`(`scripts/test_lumos.py:15555`)。兩邊寫法不同,但全檔沒有共用的父節點輔助函式可以重用。純風格差異,不列。
- **`--end-of-options` 順序判法**:對照既有用法,scripts/lumos 在 `16728`、`74638`、`77564` 都是把它放在選項之後、位置參數之前。`_CDIFF_SEQ_ENDS` 這條規則與它們同義。全 repo 沒有另一支判旗標順序的共用輔助。
- **39 處 `--no-ext-diff` 補法**:修補沒動這 39 處。現有帶旗標的呼叫(例如 `scripts/lumos:16728`)形狀一致,旗標緊接在 `"diff"` 之後。
- **docstring**:`_situation_rule_check` 的 docstring 從「鍵不叫 diff」改成沿用 `diff_range`。這是文字修正,沒有引入新做法。

## 修補鏡頭三點
1. 修補沒有引入跟既有不一致的寫法。
2. 修補處相鄰的既有寫法仍然一致:筆記作廢行和測試樣本表都延續原格式。
3. 沒有新發現,所以沒有 finding 要附歸因和修前修後對照。

## 我在 repo 跑過的 git 指令
- 在 `/Users/enzo/harness/lumos-scan-literal` 跑了 `git show 1b4373d58 --stat`,唯讀。
- 其餘都是 Read、grep、sed、awk 和 cat,沒有在任何工作樹做 commit、reset、checkout 等寫入。
- 臨時目錄 `/tmp/lumos-seat-work/code-git-diff一律關外部驅動器/架構對齊-sonnet` 已用指定整行指令刪除。

不對齊共 0 條,其中 major 0 條
