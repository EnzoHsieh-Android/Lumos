severity: clean

沒有找到能寫出「誰、從哪、送什麼、拿到什麼」四件的洞，所以不列任何 finding。

**① 提示注入：已看，無**
- ref 名、閘名和一句原因進 `lumos push-summary` 的輸出前，都會過 `_esc_clean`，控制字元和雙向覆寫字元會被換掉。
- 代碼審那一道的擋下種類只拿去查 `_CL_KIND_SAY`，查不到就用通用句。
- 握手失敗訊息裡回顯的是工作樹那份 lumos 的輸出。能控制它的人本來就能執行程式，沒有多拿到東西。

**② 讀寫與執行越界：已看，無**
- 擋下檔和推送狀態檔都放在 `mktemp -d` 建的私有暫存目錄。
- 握手叫的 `scripts/lumos` 跟改動前一樣，是掛鉤本來就會執行的那支，沒有多一個不可信來源。
- 重查指令裡的遠端名與分支名經 `pp_q` 引號處理。我用 `/bin/bash` 拿含單引號、`$(id)`、分號的字串照抄執行過一次，沒有展開。
- 對整份 patch 的新增行掃過常見金鑰樣式與信箱，沒有命中。
- 這輪修補的 `_hook_flags_missing_in_lumos` 改成讀 argparse 樹，不再開子程序，沒有外部輸入拼命令。

**③ 非刻意就能繞過的守衛：已看，無**
- **握手：** 舊版 lumos 回 2、輸出被污染、版本太小、非零離開碼，一律擋下；被訊號殺掉就照中斷停下。`-k t_prepush_hook_api` 跑出 21 過 0 紅。
- **擋不擋：** 只看記憶體裡的 `_PP_BLOCKED`。`push-summary` 的回傳碼和擋下檔內容改不了擋下的結果；它用 `max(count, 檔裡的 blocked 行數)` 算筆數，檔案寫壞也不會把擋下印成沒擋。
- **拆掉探針：** 原本「舊 lumos 不認得旗標、回 2 被當成放行」的路，現在在開頭就整次擋下。
- **沒有知識庫就不叫 `spec-gate`：** 掛鉤的 `have_vault` 跟 lumos 的 `_vault_in` 判法一致，根目錄型知識庫也涵蓋。`-k t_prepush_standalone_vault` 跑出 8 過 0 紅。

**併發類檢核題（鎖、交易包裹）：** 這個 repo 判範圍外、不審，標誤報。

測試是在我自己臨時目錄的複本（`6647b7c77`）上跑的，只跑了上面兩組 `-k` 子集。臨時目錄 `/tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/資安-sonnet` 已刪除。

被審的檔案：
- `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/hooks/pre-push`
- `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/lumos`
- `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/test_lumos.py`

總結：整份最高嚴重度為 clean
