severity: minor

## 1. 分層與依賴方向:對齊
- 新碼都放在第一批部署驗收的同一個區段,也沒有新增模組或檔案。`_DvRun.spawn` 放在 `scripts/lumos:48143`,`az` 放在 `:48206`,和第一批的 `kubectl`(`:48176`)同層。
- 呼叫方向和第一批一致。`_dv_mgmt_get` 與 Prometheus 判讀都走 `_dv_http_get`。kubectl 和 az 都走 `spawn`,收程序走 `_dv_reap`,再到 `_kill_proc_group`。
- 沒有跨層直呼。`_dv_mgmt_get`(`scripts/lumos:48170`)不再自己開 urllib,改叫共用讀取函式。
- 鉤子 `scripts/hooks/claude/deploy-verify-hook.py` 只改了三句說明文字,沒動結構。
- `forward` 仍用 `subprocess.Popen` 開 port-forward,沒走 `spawn`。這是長駐程序,和一次性呼叫不同,第一批本來就這樣,所以不算不一致。

## 2. 命名與錯誤處理:對齊,有一條 minor
- 命名:`_dv_` 前綴、`_DV_` 常數、`_Dv*` 類別,都延續第一批。
- 錯誤回傳:`_dv_http_get` 回 `(ok|status|fail, 狀態, 本文或說明)`,`_dv_mgmt_get` 翻成 `(ok|notfound|fail, 資料或說明)`。`_dv_queue_numbers` 用 `(結果碼, 說明)`(`:48203` 起)。這幾種都是第一批的寫法。
- `az` 失敗不丟 `_DvAbort`,而是回 `fail` 或 `short`,只讓該觀測項驗不了。docstring(`:48207`)已說明它和 `kubectl` 不同。這是刻意的語意差異,結構沒有偏。
- 給人看的文字消毒:最後輸出統一過 `_kill_esc`(`scripts/lumos:48762`),和第一批一致。`_dv_http_get` 的失敗說明帶 `str(e)[:200]`,這份文字會一路流到最後輸出,所以最後那道會消毒。
- `_queue` 別名:因為 `_dv_mgmt_get` 有參數叫 `queue`,別名是為了避開遮蔽。主程式 `:85035` 的 `import queue as _queue` 也是同樣的寫法,並對齊。
- 逾時判斷:主程式其他地方用 `subprocess.TimeoutExpired`(例如 `:48023`)。`_dv_http_get` 判 `TimeoutError` 或 `e.reason` 是 `TimeoutError`,屬於 urllib 的逾時,沒有鄰居可對。
- 無條件進位:`_dv_wait_left`(`:48290`)用 `math.ceil`,和 `:30940`、`:32515` 一致。
- 只含英文字元的檢查:`_DV_PROM_NUM`(`:47695`)用 `[0-9]` 加 `\Z`,沒有用 `\d`。我只找到這一處實作,沒有同類寫法可比。

### 1. `_dv_http_get` 的背景執行緒交回例外時只放類別名
severity: minor
blocking: 否
引句:「box.put(("fail", None, type(e).__name__))」
file: `scripts/lumos:48161`
- 對照 `scripts/lumos:85052`:工作執行緒裡 `except BaseException as e` 會把整個例外物件存起來,由主流程往外丟。
- 本處只放類別名字串,不重丟,所以 `KeyboardInterrupt` 或 `SystemExit` 在執行緒內會被降成一條 `fail` 說明。
- 同檔 `:48159` 的 `Exception` 分支放「類別名:訊息」,這個 `BaseException` 分支少了訊息,同一函式內的格式略有不同。
- 結構沒有偏,只是格式不統一。標 minor,不擋。

## 3. 第二種做法:沒有 major,有兩處要說明
- **HTTP 取網頁**:主程式其他的 `urllib.request.urlopen(..., timeout=10)`(`scripts/lumos:51411`、`:51440`)只用單次逾時,沒有整段時限、不跟轉址、不走代理,需求不同。`_dv_http_get` 是第一批 `_dv_mgmt_get` 內嵌邏輯(`git show 44174e385` 的 `:47989` 起)抽出來的共用版,並且取代了原本那份。專案裡仍只有一份「帶整段時限、不跟轉址」的做法,不算第二種。
- **背景執行緒加佇列**:主程式 `:85035` 起已有「daemon 執行緒加 `_queue`,並用 `except BaseException` 把錯誤交給主流程」的先例。本輪新加的 `BaseException` 分支與先例同向,只是交回的資訊較少(見 finding 1)。
- **`math.isfinite`**:`scripts/lumos:48558` 對 `base["ts"]` 檢查有限數字,和 `:48367`、`:47898`、`:52013` 的 `math.isfinite` 同寫法。`:47853` 還多排除了 `bool`,這一處沒排除,但這行原本就沒排除,屬本輪之前就有的差異,所以不列。
- **開子程序與收程序**:`spawn` 用 `Popen(..., start_new_session=True)`,逾時走 `_dv_reap`,再到 `_kill_proc_group`。這和第一批的做法一致,而且把 `kubectl` 與 `az` 收成同一份,沒有多出第二套。
- **時間處理**:`_dv_clock`、`time.monotonic` 與 `_DvRun.left` 沿用第一批,沒有另一套。

不對齊共 1 條,其中 major 0 條
總結:最高等級 minor
