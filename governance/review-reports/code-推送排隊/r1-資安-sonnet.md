severity: clean
我的模型是 Sonnet 5.6(`claude-sonnet-5-6`)。

**資安席結論:三類都沒找到能被利用的洞。**

全份 patch 對信箱、常見密鑰前綴、私鑰標頭做過正規式掃描,沒有命中。這次只讀程式和比對檔案指紋,沒跑測試、沒做實驗,也沒建 `/tmp` 目錄,所以沒有東西要清。

### 三類逐項

**① 提示注入:已看,無**
- **鎖檔內容印到終端**:`scripts/push_queue.py` 的 `_holder` 會濾掉所有不可印字元(換行、控制碼、雙向控制字元、U+2028 都會拿掉),並截到 300 字。所以造不出假的輸出行。
  - 能放進去的自由文字只剩另一個會談的工作目錄名。它是使用者自己取的路徑,而且不影響任何判定。
  - 依 2026-10-27 那條 `RULE:`,這類外來文字回顯本來就是範圍外。
- **挑測試的關鍵字**:這次新增了資料夾名與技能名,都要過 `_add` 裡的 `_KEY_OK_RE.fullmatch`。只收英數字和 `_.-`,開頭不能是 `-`,進不了空白、引號或旗標。掛鉤以加引號的單一參數傳 `--keys`。
- **「關鍵字子集:」那一行**:掛鉤從第一片的記錄檔抓來印,內容是本 repo 的測試函式名和數字。

**② 讀寫與執行越界:已看,無**
- **打開陌生 repo 時會不會多執行對方的程式**:沒有擴大。
  - 掛鉤在排隊之前,已經執行過同一棵工作樹的 `scripts/lumos`(`python-path`、`hook-api` 握手),之後還會跑 `scripts/test_lumos.py`。
  - `push_queue.py` 只在有 `skills/lumos-project-notes` 目錄而且有這支檔時才跑,能放這支檔的人本來就能改 `scripts/lumos`。
  - `python` 的模組搜尋首項同樣是 `scripts/`,跟既有呼叫一樣。
  - 測試執行器載入的也是自己隔壁那一支。
- **鎖檔**:路徑固定在 `~/.cache/lumos/push-queue.lock`。
  - 目錄沿用 `_mkdir_trusted_under_home`,逐層擋符號連結、非本人擁有、別人可寫。
  - 開檔帶 `O_NOFOLLOW`,權限 0600,截斷和寫入只作用在這個檔。
- **狀態檔**:`queue` 與 `queue.tmp` 都在 `mktemp -d` 建的私有暫存目錄裡,暫存目錄建不出來時掛鉤本來就會擋下。
- **安裝與下載**:沒有新的下載來源,`push_queue.py` 不裝進消費專案。
- **測試檔**:`p.kill()` 只作用在自己開的子程序,排隊測試把 `HOME` 指到假目錄。我只搜了相關呼叫,沒有逐行讀完全部測試。

**③ 一步就能繞過的守衛:已看,無**
- **殘留環境變數**:`LUMOS_PUSH_QUEUE_HELD`、`LUMOS_PUSH_QUEUE_WAIT`、`CI`、`GITHUB_ACTIONS` 在新程式裡只影響排不排、等多久,不會跳過任何檢查。
- **等鎖時按 Ctrl-C**:`INT` 陷阱在 `pp_queue` 之前就裝好了,掛鉤以 130 離開,`EXIT` 陷阱收掉小程序。這是讀程式判斷的,沒有實測。
- **小程序壞掉、舊分支沒有這支檔、平台沒有檔案鎖、鎖檔開不了**:都是印一行原因後照跑全部閘。
- **自主迴圈測試要不要整支跑**:`_affected_keys_for` 仍只用程式檔清單判,關鍵字變多不會讓它少跑。
- **20 分鐘上限**:超過的測試會被略過,但那行輸出會講明略過幾支。過審分支原本一支相關測試都沒跑,現在是多跑。

### 順帶一提(不算發現)
- `governance/anchor-baseline.json` 還沒有 `scripts/push_queue.py`。`cmd_anchor_verify` 逐檔比對時只看基準線裡有的項目,所以簽名之前,改這支檔不會被抓到。
- 同一份基準線裡 `scripts/test_lumos.py` 和 `scripts/hooks/pre-push` 的指紋也跟目前工作樹不同。看起來是 wip 階段還沒跑 `anchor approve`,簽名時 `push_queue.py` 會照 `ANCHOR_FILES` 一起登記。
- 簽完請確認基準線裡真的有這支檔。我沒有實跑 `anchor verify`。

### 圖譜鏡頭(前 8 篇,只從資安面判)
| 筆記 | 判定 |
|---|---|
| `Issues/code-loop守衛main-direct盲區`、`Systems/bound-tests-gate` | 不破壞。排隊排在各道閘之前,任何失敗路徑都照跑,合約測試閘的判定沒改。 |
| `Systems/pitfalls-code-loop` | 不破壞。`suite`、`light_ok`、分級沒變,守衛檔仍判 full,只是多交出檔清單。 |
| `Systems/lumos-cli-read`、`Systems/guard-kill`、`Systems/lumos-cli-lifecycle` | 不影響。search 濾網、guard kill 的回傳碼與 JSON、re-inject 的程式都沒被這份 diff 碰到。`_keys_mentioned` 只多了一步子字串預篩,判定結果不變。 |
| `Systems/測試執行器` | 不破壞。`-k`、`--suite`、`--shard`、`--list` 不排隊,內部標記設在排隊判斷之後。 |
| `Systems/loop-convergence-recording` | 不影響,審查帳寫入路徑沒改。 |

誤報: Efd5da2dd1c6e 理由:`scripts/push_queue.py` 是同步的小程序,沒有 asyncio 事件迴圈。
