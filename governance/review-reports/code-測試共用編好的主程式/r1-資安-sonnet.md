severity: clean

沒有找到能寫出完整攻擊路徑、或照平常操作會意外繞過守衛的問題。

**三類結論**

- **①提示注入:已看,無。**
  - 新增會進到輸出的文字只有「不共用主程式:原因」這一句。原因來自編譯子程序 stderr 的最後一行,或例外訊息。
  - 這些都來自本機的主程式與暫存路徑,沒有筆記、分支名、帳本欄位這類外部自由文字,也沒有進派工詞或 hook 附加段。
- **②讀寫與執行越界:已看,無。**
  - 寫入只落在這一輪的 `_run_root` 底下。它由 `tempfile.mkdtemp` 建,權限只有自己能進。
  - 實測裡層資料夾是 755、檔案是 644,但外層 700 擋住,其他帳號進不去。
  - 開子程序用清單參數,不經 shell。
  - `marshal.loads` 之前先比對 sha256,期望值放在環境變數。能改這個環境變數的人,本來就能放自己的 `usercustomize` 執行程式,沒有多拿到東西。
  - 掃了整份快照,以及 `f5a32163f..3c6a64159` 的新增行,沒有密鑰或真實信箱,只有測試用的 `lumos-test@example.invalid`。
- **③一步繞過的守衛:已看,無。** 四個指定要想的問題:
  - **正式提交、推送、線上檢查會不會意外讀到共用檔:** `PYTHONUSERBASE` 只設在執行器自己和它的子程序裡,子程序改不到父層 shell。掛鉤、流程檔、主程式裡沒有任何一處設定它。
  - **使用者自己把變數帶出來:** 要手動 `export` 才會發生。即使發生,實測主程式內容改一個字就跑改過的那份;內容相同時跑的是同一份程式。
  - **系統舊版 Python 帶到這個變數:** 實測用 `/usr/bin/python3` 照平常跑,沒有多印字。
  - **測試裡再開的執行器:** 外層的值因上層資料夾名是 `gctl-run-` 開頭而被拿掉,這跟 `_run_root` 的建法一致。
  - **`LUMOS_TEST_SHARED_BUILD` 會不會讓檢查少跑:** 讀 `_share_build`,設成 `0` 只回一句說明、不啟動共用,挑測試與判紅綠的邏輯不受影響。

**另外核對**

- `scripts/shared_build.py`、`scripts/test_lumos.py`、`scripts/lumos_tests/test_shared_build.py` 的 sha256 都與簽章檔一致。
- `shared_build.py` 已加進 `ANCHOR_FILES`。
- 推送前的子集跑法(`--suite`)會用到共用檔,所以放行判定有一部分建立在「內容不同就不用」上。這是計劃〈不做〉寫明的取捨,不算洞。

**沒做的**

- 沒跑任何測試。上面的「實測」是在自己的暫存目錄用一支一行的假主程式做的,做完目錄已刪。
- 被審 repo 沒改;`git status` 裡那兩個未追蹤項目是開工前就有的。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/shared_build.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/test_lumos.py`
