severity: major

## 1. 分層與依賴方向

對得上,沒有發現。

- 新模組不匯入主程式,git 包裝、開鎖檔、讀審查帳都由主程式傳進去,依賴只有「主程式 → 模組」一個方向,跟 `test_quality.py` 配套一樣。
- 要傳的三支都已存在:`_lens_git`(`scripts/lumos:95134`)、`_regular_own_fd`(`scripts/lumos:2882`)、`_canary_ledger_rows`(`scripts/lumos:29709`)。
- `push_queue.py` 反過來載入主程式(`_load_lumos`)。它是掛鉤直接起的獨立程序,情境不同,不能當反例。
- 載入沿用對指紋那套並抽成共用(`scripts/lumos:116955`、`116974`),沒有另寫一套。

## 2. 命名與錯誤處理

- 檔名 `evidence_sparse.py` 跟 `push_queue.py`、`test_quality.py` 同一形狀。
- 離開碼沿用「1 擋下、2 工具或參數錯」,按呼叫者分配,跟推送掛鉤的讀法一致。
- 缺模組時叫人 `lumos update`,跟 `scripts/lumos:117011` 一帶的部署不完整訊息一致。
- 登記表的鍵有一處不對齊,見 F2。

### F2 登記表的鍵「比照指令說明表」,但那張表允許只用末層名退回,跟「末層子指令各自登記」對不上

severity: minor

blocking: 否

佐證:
file: `scripts/lumos:116909`

說明表的查法是 `HELP_WHEN.get(f"{parent} {name}".strip()) or HELP_WHEN.get(name)`。很多鍵是不帶父層的單名(`"status"`、`"record"`、`"next"`),只有撞名時才寫「父 子」。照這個寫法做登記表,同名的末層子指令可能共用一筆,「沒登記就擋」便不會觸發。計劃要寫明鍵一律是完整指令路徑,不做單名退回;這是刻意跟說明表不同的地方。

引句:「登記表放主程式、緊鄰既有的指令說明表,鍵的寫法比照它。」

## 3. 第二種做法

有一處,見 F1。

### F1 清掉掛鉤帶來的 git 環境變數,另外手列了三個名字

severity: major

blocking: 是

佐證:
file: `scripts/lumos:90858`

主程式已有兩支做這件事的函式:

- `_git_foreign_env()`(`scripts/lumos:90858`)用 `git rev-parse --local-env-vars` 問 git 哪些要拿掉,說明明寫「有哪些由 git 自己講,不寫死」,並保留帶 git 設定的兩個變數。
- `_ledger_inherited(root)`(`scripts/lumos:2071`)建在它上面,回傳可直接餵給 `_lens_git(..., unset=)` 的名單,說明寫「不另列一份」。它還處理一個例外:專案靠環境變數指到儲存庫、根目錄沒有 `.git` 時,只拿掉臨時索引。

計劃寫死三個名字,是同一件事的第二種做法,也沒有那個例外。計劃本來就由主程式把 git 包裝傳進模組,建議一併傳入 `_ledger_inherited`,或在包裝裡先綁好 `unset`。

引句:「叫 git 時拿掉掛鉤留在環境裡的 `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE`,不然問到的是別的工作樹。」

其他檢查過、不列為發現的:

- **檔案鎖**:用 flock、當掉自動放,跟 `push_queue.py` 的 `_flock_fn` 同一寫法。主程式另有 `_vault_write_lock`(`scripts/lumos:41900`,獨佔建鎖檔),但 [[Systems/推送排隊]] 已記過不重用它的理由。
- **帶上限的等待迴圈**:`push_queue.py` 不安裝進消費專案,新模組沒辦法直接借它的 `_wait_lock`。
- ⚠ **缺模組時的偵測**:主程式要自己問 git「有沒有證據沒取出」,等於模組那段偵測在主程式再有一份小的。模組缺了本來就只能這樣,我不計為發現。實作時這段同樣該走 F1 的既有函式。

## 4. 落點

對得上,沒有發現。

- `lands_in: Systems/審查證據補取` 新開一篇是對的。這是一支新程式檔,需要自己的家,先例是 `push_queue.py` → [[Systems/推送排隊]](`docs/lumos-toolchain-knowledge/Systems/推送排隊.md` 的 `about_code`)。
- 既有節點沒有合適的併入處:[[Systems/證據包]] 管的是 `evidence-pack` 產生與派工注入;[[Systems/loop-convergence-recording]] 管審查記帳。兩者的職責都不含「工作樹取出範圍」。
- 入口把關那段寫在 `scripts/lumos`,計劃第 8 項已把它併入新節點的範圍。

不對齊共 2 條,其中 major 1 條。

(本席只讀,沒有寫任何檔,也沒有建臨時目錄。)
