severity: minor

### F1 備援的新讀檔函式用自己的時間預算寫法,沒照鄰居「先算剩餘、不夠就不跑」
severity: minor
blocking: 否
依據: file: `scripts/lumos:98937`、file: `scripts/lumos:98945`、file: `scripts/lumos:2628`
引句:「blobs = _nodehome_cat_blobs(root, [f"{base_sha}:{p}" for p in part], timeout=left() - 1)」

鄰居的做法是先檢查剩餘時間,不夠就不開 git:
- `_ledger_at`(`scripts/lumos:2628-2632`)先判 `left(...) < 1`。
- `_lens_git_dl` 在 `t <= 0` 時直接回 None。
- 同一支 `_lens_fallback` 裡的 `gt` 先判 `left() > 1`。

新碼跟這些有三處不同:
- 整批讀取呼叫前沒有檢查,`left() - 1` 可能是 0 或負數,剩不到 2 秒的檢查在呼叫之後才做。
- 時限沒有上限也沒夾下限。同函式的共改那格寫的是 `max(1, min(20, left() - 1))`。
- 傳的是 `left` 閉包。鏡頭一帶的函式傳的是 `deadline`,再用 `_git_timeout` 或 `_lens_git_dl` 換算;我用正規式掃單行函式簽名,沒看到別支收 `left` 回呼來算時間的。

逐支退回那段直接叫 `_lens_git`,沒走 `gt` 或 `_lens_git_dl`,單次時限是預設的 20 秒。改前的 `gt` 也是吃預設值,而且迴圈裡有 `left() < 2` 擋著,所以行為沒退步,只是寫法不同。

### F2 整批讀取只按支數分批,沒用鄰居「帶位元組上限」的讀法(⚠ 交編排者)
severity: minor
blocking: 否
依據: file: `scripts/lumos:68590`、file: `scripts/lumos:83319`、file: `scripts/lumos:53825`
引句:「_LENS_BASE_BATCH = 200   # 備援讀舊版檔案一批幾支:整批的內容同時在記憶體裡,不能一次全讀」

這裡要控的是記憶體,但控法是「一批 200 支」,呼叫的是沒有大小上限的 `_nodehome_cat_blobs`。

大量讀使用者原始碼的鄰居多走 `_nodehome_cat_blobs_capped`,帶單支與總量上限,例如 `_review_roles`(`scripts/lumos:53825`)。`scripts/lumos:83319` 的說明還記了一次架構對齊審查發現:呼叫沒有上限的版本、又沒有總量上限,後來改走 capped。

不過按支數分批、呼叫無上限版本也有先例:`_DRIFT_BORN_CHUNK`(`scripts/lumos:87434`,讀的是筆記舊版,一批 32)。直接換成 capped 還會讓超過上限的檔被安靜略過,輸出就跟改前不同。所以我判 minor。要不要補位元組上限加逐支退回,交編排者裁。

### 三問

**1. 分層與依賴方向:對齊。**
- `_lens_base_texts` 放在鏡頭備援段,緊鄰 `_lens_fallback`(`scripts/lumos:100601`),只由它呼叫。
- 它往下叫共用的 `_nodehome_cat_blobs`(`scripts/lumos:68624`)與 `_lens_git`(`scripts/lumos:99852`),沒有跨層,也沒有另寫 `cat-file` 解析。

**2. 命名與錯誤處理:大致對齊,時間預算那一處不對齊(F1)。**
- `_lens_*` 與 `_LENS_*_BATCH` 的命名照慣例。
- 整批讀回 None 就退回逐支、讀不到的那支略過,這跟鄰居的回傳約定一致。
- 超時 `raise TimeoutError`、由各格接住,是沿用改前寫法。

**3. 第二種做法:沒有引入新的主要做法。**
- 整批讀取用的是既有函式。
- 「批次讀、讀不到再逐支」在回頭重讀指紋那裡有先例(`scripts/lumos:83319` 一帶)。
- 位元組轉文字並統一換行,專案裡本來就是各處就地寫 `.decode(...).replace("\r\n", "\n").replace("\r", "\n")`,例如 `scripts/lumos:35495`、`scripts/lumos:35719`。我搜了幾個可能的函式名,沒找到現成的共用函式,所以照寫不算自創。
- 分批上限的做法見 F2。

測試檔與筆記這兩塊沒有要列的:
- 測試用 `_load_lumos_inproc`、檔內自寫替換用的情境管理器、`gctl-` 前綴暫存目錄,鄰居測試檔都有同樣做法。
- `派工鏡頭.md` 新增的兩行 `WHY:` 格式跟其他行一致。
- Issue 筆記沒有「什麼條件算修好」一節,但已結案的 Issue 裡本來就有一部分沒有。

不對齊共 2 條,其中 major 0 條。

本次只做靜態比對,沒有跑測試。
