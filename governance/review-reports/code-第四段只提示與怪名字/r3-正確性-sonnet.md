severity: clean

沒有發現要列的問題。這次改的那條檢查守得住,相關考題實跑全綠,新寫的筆記和程式對得上。

## 三問

### ① 改過的檢查還守得住嗎

守得住。下表都在複本裡跑,每次先清 `__pycache__`;原樣跑 `-k t_git_toplevel_keeps_dir_name_trailing_newline` 是 12 passed。

| 改壞方式 | 結果 | 翻紅的檢查 |
|---|---|---|
| `cmd_init` 取根改回 `.strip()` | 9 passed, 3 failed | 原始碼掃描守衛、新的「擋下」檢查(rc=0)、「不在旁邊另長一棵」 |
| 拿掉 `_root_name_stop` 擋下那段 | 11 passed, 1 failed | 新的「擋下」檢查 |
| 兩個一起改 | 9 passed, 3 failed | 同第一列 |
| 取根後另外做 `.rstrip()`(不改取根那一行) | 10 passed, 2 failed | 新的「擋下」檢查、「不在旁邊另長一棵」 |
| 擋下那段移到裝工具檔之後 | 本支 12 passed;`-k t_path_show_init_update` 是 24 passed, 1 failed | 由另一支考題抓到(`init --no-pull --force` 那條) |

沒有找到「舊版會紅、新版照綠」的合理改壞:

- 舊檢查靠「圖譜建在對的資料夾」證明取根正確。現在擋下訊息要含 `/i\u000a 裡有換行`,結尾換行少了或多了都對不上。
- 取根失敗時退回目前目錄的那條路,在這個場景下結果一樣,舊版本來也分不出來。

### ② 有沒有弄壞別的行為、夾帶無關改動

- **同一支考題的其他指令**:install 提示、bootstrap、`deinit --dry-run`、teardown 的檢查沒有改動,全綠。
- **其他舊考題**:用語法樹掃過 `scripts/lumos_tests` 裡「用怪字建路徑、又提到 init 或 update」的函式。再帶關鍵字實跑,全部 0 failed:

| `-k` 關鍵字 | 通過數 |
|---|---|
| `trailing_newline` | 26 |
| `t_wire_cmd_edges` | 9 |
| `odd_names` | 14 |
| `t_path_show` | 90 |
| `t_init` | 143 |
| `init` | 361 |
| `update` | 163 |
| `deinit` | 92 |
| `bootstrap` | 36 |
| `teardown` | 42 |

- **沒跑的**:沒有跑整套;上面關鍵字沒涵蓋到的考題沒驗。
- **無關改動**:沒看到。其餘是簽章檔、兩篇筆記和回頭重讀紀錄。
- **簽章**:`_hookshared.py`、`test_032_enforcement_vendored.py`、`test_path_show.py` 三支的 sha256 與簽章檔一致。

### ③ 筆記新寫的句子和程式對得上嗎

| 筆記的說法 | 對照結果 |
|---|---|
| 名字結尾帶換行的資料夾,初始化現在擋下;舊考題改看完整名字、裡外沒長出圖譜 | 和 `cmd_init` 的 `_root_name_stop` 及考題一致 |
| 反安裝等其他指令照舊在這種資料夾裡跑 | 考題實跑通過 |
| 提交前掛鉤把圖譜資料夾名的控制字元換成問號、看不見的字照印,程式檔名用 git 加引號的寫法 | 和 `GRAPH_SAY="${GRAPH_ROOT//[[:cntrl:]]/?}"` 一致;`core.quotePath=off` 下 git 仍會替含控制字元的檔名加引號(這點是讀程式加上 git 的一般行為,沒有另外實跑掛鉤) |
| 收工檢查拿掉看不見的字與連接字元,超過 160 字留頭尾 | 和 `_hookshared.py` 的 `_safe_path` 一致 |
| 很短又帶換行的名字會讓體檢幾行黏在一起、不影響離開碼 | 和 `_odd_names_shown` 一致(只包輸出) |
| 要寫進檔的在入口擋,體檢在輸出層統一換 | 和 `_root_name_stop`、`_slug_of_vault`、`_odd_names_shown` 一致 |

## 固定席與角色鏡頭

- **`lumos-cli-lifecycle` 的合約(重新注入保留區塊外內容)**:這批只改該篇的一行 PITFALL 筆記,沒動注入程式,不受影響。
- **`lumos-cli-read`、`guard-kill`、`bound-tests-gate` 的合約**:r3 這批差異沒有改任何產品程式,不受影響。
- **其餘固定席節點**:同上,只有考題期望、簽章與紀錄的變動。
- **be-api-compat**:具體輸入是名字結尾帶換行的專案跑 `lumos init`,舊行為是建圖譜,新行為是離開碼 2。這是本分支刻意的改變,筆記有寫明。
- **be-authz**:不適用,沒有端點或資料存取權限的改動。

## 清理

- 我的席位目錄 `/tmp/lumos-seat-work/code-第四段只提示與怪名字/正確性r3` 已用指定的字面指令刪除。
- 故意改壞而翻紅的那幾次,測試執行器會在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 下保留現場。它們在席位目錄之外,依派工規定我沒有刪。
  - 確認還在的是 `gctl-run-umavf37j`、`gctl-run-1u_y540m`、`gctl-run-0yqly6_5`。
  - 「拿掉擋下」和「擋下移後」那兩次可能也留了現場,我沒有記到目錄名。
  - 要清的話由編排者處理。
