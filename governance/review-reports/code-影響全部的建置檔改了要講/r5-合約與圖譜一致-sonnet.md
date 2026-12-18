severity: minor

## F1 計劃與系統筆記宣稱「出口移到名單前面就不會被截掉」，但印出來的擋下行（2000 字上限）照樣截掉出口
severity: minor
blocking: 否
判準：筆記講的截斷保護，跟程式實際印出的那一行對不上；補法在「接下來」那一行仍然印得出來，所以不會做出錯誤的行為。

- 計劃〈代碼審第四輪折入〉寫「點名的路徑很長時原因句會被輸出上限截掉尾巴、出口那句讀不到:出口移到名單前面」。
- 程式 `_e2e_gate_uncovered_block` 的順序是：先印整串 `uncovered_build_files` 名單，再印出口，最後才印寫不進清單那幾支。
- 十支各 12 層深的長路徑，`uncovered_build_files` 名單本身就超過 2000 字。
- 我在複本實際叫 `_e2e_gate_uncovered_block`，再走 `_cl_say_e2e_block`：
  - 結果的 `reason` 長 4001，含出口（`_E2E_UNLISTABLE_FIX in r` 為 True）。
  - 印出的「擋下:」那一行長 2004，`_E2E_UNLISTABLE_FIX in line` 與 `"兩張清單都寫不進去" in line` 都是 False，行尾停在第一段名單中間（`…very-long-folder-name…`）。
- 測試 `t_e2e_gate_say_build_files` 的長路徑案例只對 `d["reason"]`（4000 上限）斷言出口還在，沒對 `_cl_say_e2e_block` 印出的那一行（2000 上限）斷言。
- 〈實務隱患〉新加的那條講了兩個上限，沒有誤導；讀者看到的是第四輪折入那段的說法。
- 要嘛把第四輪折入那句改成「結果裡的原因（4000 字）」，要嘛把出口排到第一段名單之前。

file: `scripts/lumos:59690-59702`（`_e2e_gate_uncovered_block` 的 parts 順序）與 `scripts/lumos:105733`（`_say_block` 截 2000 字）。
file: `scripts/test_lumos.py:24549`（`t_e2e_gate_say_build_files`，長路徑案例只查 `d["reason"]`）。

## 其餘逐項核對，無發現
- 計劃〈擋下訊息〉寫不進清單那一句，跟程式實際印的逐字一致。我實際造一次擋下比對過，出口在名單前面，用的是同一個 `_E2E_UNLISTABLE_FIX`。
- 「接下來」那條的說法跟 `_cl_say_e2e_uncovered` 一致：有 `uncovered_build_files` 就印兩種補法與合主線，有 `unlistable_build_files` 才多印出口一行。
- 2000、4000、200 都跟程式常數對得上：
  - 2000 是 `_say_block` 的截斷。
  - 4000 是 `_e2e_gate_out` 走 `_out_clean` 的預設上限。
  - 200 是 `E2E_PATH_LIST_MAX`，對 `app_dirs` 和 `non_app_dirs` 兩個鍵各自套用。
- 第三輪「共 10 條」，是 1+1+1+7。第四輪「共 10 條、9 折 1 放行」，是 1+2+3+4。58 加 6、2、1、1 等於 68。
- 「六條」跟 `_gradle_buildish_name` 的六種條件、`t_gradle_buildish_name` 的測試說明一致。〈名詞〉列的是六條；第五條是「`.toml` 加上一層叫 `gradle`」，所以「同上第五條」的引用也對。
- `Systems/android-e2e-acceptance` 兩條摘要行改得跟程式一致：
  - `t_e2e_gate_uncovered_module` 守「non_app_dirs 的項底下另有模組照樣擋」「項比模組窄不擋」。
  - `t_e2e_gate_buildsrc` 守 buildSrc 有沒有自己的建置檔都擋、android/buildSrc 在 `non_app_dirs` 列 android 時照擋，以及 server、tools/gen、build-logic 各種建置根。
  - 摘要行說 buildSrc 與其他建置根第一次改到會被擋一次，也是有案例的。
- 兩份 README 與 SKILL 補「相依鎖定檔／dependency lock files」，中英文意思一致，跟 `_gradle_buildish_name`（`gradle.lockfile`、`-gradle.lockfile`、`dependency-locks/*.lockfile`）一致。SKILL 的出口敘述跟 `_E2E_UNLISTABLE_FIX` 一致。

引句:「原因句有輸出長度上限(擋下那一行 2000 字、結果裡的原因 4000 字):點名的路徑很長時尾巴會被截掉」
引句:「點名的路徑很長時原因句會被輸出上限截掉尾巴、出口那句讀不到:出口移到名單前面,補一個十支長路徑的案例。」
引句:「修補後把審查員想到的改壞法併進清單(入口傳錯參數 6 處、排序鍵 2 處、出口放回名單後面、點名的預設寫法),整批重跑 68 處:全部翻紅、0 處存活。」

沒有附加段。

複本已刪：照派工詞指定的整行 `rm -rf /tmp/lumos-seat-work/code-影響全部的建置檔改了要講/合約與圖譜一致-sonnet`。上層目錄裡剩的 `正確性-sonnet` 是別席的，沒碰。

最嚴重等級 minor，blocking 共 0 條。
