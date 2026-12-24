severity: clean
Claude Sonnet 5.6

沒有發現可利用的洞。這次只讀了 patch 和相關原始碼,外加比對簽名基準的雜湊;沒有跑測試,也沒有建暫存資料夾。

## 三類逐項

**① 提示注入:已看,無。**
- 新的超量提醒(`_affected_keys_for`)只印兩個數字,沒有外來文字。
- 挑測試抽出的名字仍要過 `_KEY_OK_RE`,只剩英數與 `_.-`。
- `push_queue.py` 的 `_holder` 會印鎖檔裡的工作目錄名。它濾掉不可列印字元,並限 300 字。鎖檔在自己家目錄、由自己的程序寫,構不出攻擊路徑。

**② 讀寫與執行越界:已看,無。**
- **鎖檔開法沒有放寬,反而更嚴。** 改用 `_regular_own_fd` 後,仍有 `O_NOFOLLOW`,另加 `O_NONBLOCK`、必須是一般檔、必須是自己的檔。
  - 原本明寫的 `O_CLOEXEC` 拿掉了,但 Python 的 `os.open` 預設就不讓子程序繼承。
  - 目錄逐層檢查用的還是同一支 `_mkdir_trusted_under_home`。
  - 鎖檔本身不查「別人可寫」,`_open_lock` 的說明文字容易讀成有查。父目錄已經擋住別人寫,沒有攻擊路徑。
- **`-c diff.default.xfuncname=...` 不會讓外來 repo 的設定多生效。** 命令列的值蓋過同名的 repo 設定,`--no-ext-diff --no-textconv` 都還在。這個設定只影響差異段落標頭顯示哪一行。
- **掛鉤執行工作樹裡的 `scripts/push_queue.py`,沒有打開新的信任邊界。** 同一支掛鉤本來就會執行工作樹的 `lumos` 與測試檔。
- **新增行裡沒搜到信箱、密鑰樣式或 `/Users/` 路徑。** 證據包寫 secret-scan 是 `off`(沒掃),所以這只是我用樣式搜的結果,不等於跑過掃描器。

**③ 一步就能意外繞過的守衛:已看,無。**
- 簽名清單 `ANCHOR_FILES` 已含 `scripts/push_queue.py`。`governance/anchor-baseline.json` 的 17 筆雜湊與目前檔案全部相符。
- shell 裡殘留 `LUMOS_PUSH_QUEUE_HELD` 只會略過排隊,檢查照跑。
- 關鍵字超量被截掉時會印出來,全套仍由推 main 或 PR 的 CI 跑。

## 圖譜鏡頭(前 8 篇)

| 筆記 | 判斷 |
|---|---|
| `code-loop守衛main-direct盲區` | 掛鉤的改動只在排隊段與輸出句,沒有動 code-loop 的判定與推送 ref 的處理 |
| `bound-tests-gate` | 綁定測試逐支真跑的路徑沒被改;改的是推送前的子集挑選 |
| `pitfalls-code-loop` | `affected_keys` 的內容與上限有變,`autoloop_full` 仍只看程式檔的關鍵字,分級判定不受影響 |
| `lumos-cli-read`、`guard-kill`、`lumos-cli-lifecycle` | 合約講的是 search、guard kill、re-inject,相關程式沒被改 |
| `測試執行器` | 多了排隊與挑測試的順序。我只從資安面看,沒有驗它的行為宣稱 |
| `loop-convergence-recording` | 帳本與收斂判定的程式沒被改 |

這些判斷來自讀 patch,沒有跑綁定的合約測試。

## 範圍外備註(不算發現,請編排者確認)

`governance/anchor-baseline.json` 這次的簽章註記是「AI 代簽,待複核」,依據寫的是「協調者派工單」。代理人的訊息不能代替使用者同意。使用者的記憶檔寫明代簽要那一次的同意,我無法確認這次有沒有。合併前請確認使用者本人授權過,或請使用者補簽。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/wobbegong/scripts/push_queue.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/wobbegong/scripts/hooks/pre-push`
- `/Users/enzo/orca/workspaces/lumos-toolchain/wobbegong/scripts/lumos`
- `/Users/enzo/orca/workspaces/lumos-toolchain/wobbegong/governance/anchor-baseline.json`
