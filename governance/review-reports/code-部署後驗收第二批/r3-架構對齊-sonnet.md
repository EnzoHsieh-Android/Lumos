severity: minor

## 1. 分層與依賴方向

對齊。

- `_dv_http_get` 在 `scripts/lumos:48121`,和 `_dv_mgmt_get`(48169)、`_dv_reap`(48112)同在第一批的 `_dv_*` 區段。
- 呼叫方向沒變:`_dv_mgmt_get` 是翻譯層,呼叫共用讀取函式(48185);Prometheus 的判讀也呼叫它。沒有跨層直呼。
- 本輪把觀察時間未到的進位改呼叫 `_dv_wait_left`(48561)。這支函式在 48287,同檔已有另外兩個呼叫端(48311、48413)。
- 鉤子 `scripts/hooks/claude/deploy-verify-hook.py` 只改三句說明文字,沒動結構。

## 2. 命名與錯誤處理

大致對齊,有一處命名不一致(finding 1)。

- 分類碼用 `ok`、`status`、`fail`,說明字串用「逾時」「過大」開頭、其餘用類別名開頭。對照 `_dv_mgmt_get`(48169)翻成 `ok|notfound|fail`,和第一批「(結果碼, 說明)」的做法同形。
- 背景執行緒把例外全部接住、交回主執行緒,不另外丟例外。這和 `_dv_reap`(48112)的「盡力而為」精神一致,也和 `_DvAbort` 不衝突,因為這裡沒有中止整段的需要。
- 逾時判斷 `isinstance(e, TimeoutError)`(48156)。主程式其他地方的逾時例外是 `subprocess.TimeoutExpired`(例如 48023)和 `TimeoutError`(例如 50857)。這裡處理的是 urllib 的逾時,而 urllib 的逾時就是 `TimeoutError`,所以沒有不一致。
- 例外說明用 `str(e)[:200]` 截斷,對照 50857 附近的 `str(e)[:80]`,同樣是截斷,長度不同,不列。
- 進位用 `math.ceil`(48290),對照 32517、30940 等處,一致。本輪把原本手寫的 `int(observe - age + 0.999)` 換成它,是在往既有寫法收斂。

## 3. 第二種做法

沒有引入新的第二種做法。但有一處可以順手對齊(finding 1),另有一處需要編排者判斷(⚠)。

- HTTP client:仍用 `urllib.request`,跟 51409、51438 的 `urlopen` 同一套。`build_opener` 是為了不跟轉址、可指定不走代理,計劃筆記已說明既有兩支取網頁函式做不到。
- 背景執行緒:`threading.Thread(daemon=True)` 跟 85057、93632 一致。
- 用佇列交回結果:`queue.SimpleQueue` 全檔只有這一處。85033 用的是 `queue.Queue`,而且是 `import queue as _queue`。兩者同屬標準函式庫的 `queue` 模組,不算另一套機制,這個點只在命名上有差(finding 1)。
- 開程序與收程序群組:本 diff 沒有新增,仍走既有的 `_dv_reap`。
- 時間處理:`time.monotonic()` 和 `time.time()` 各有各的用途(整段時限對應觀察窗時刻)。`_dv_clock`(48223)的註解說明它只給觀察窗起訖用,不給整段時限用,不衝突。

⚠ 交編排者:`_dv_http_get` 的「背景執行緒加整段等待」是專案裡唯一的整段時限寫法。48 到 51 萬行區的其他 `urlopen` 呼叫(51409、51438)只用單次 `timeout=10`,沒有整段時限。計劃筆記已把理由寫成文件,並說明既有兩支不能直接用,所以我判為有意的差異,不列 finding。若編排者要求日後把那兩支也收進共用函式,那是另一個範圍。

---

### 1. `import queue` 沒照既有別名慣例,且和同區段的參數名 `queue` 撞名

severity: minor
blocking: 否
引句:「import queue, threading, urllib.request, urllib.error」
file: `scripts/lumos:48127`

- 對照 `scripts/lumos:85033-85034`:既有寫法是 `import queue as _queue` 加 `import threading as _threading`,別名都加底線前綴。
- 同區段 `_dv_mgmt_get(port, user, password, vhost, queue)`(48169)的參數就叫 `queue`,而且 48173 起在同檔既有的 `_dv_queue_numbers(run, q)` 附近也大量用 `queue` 當變數名。
- 現在 `_dv_http_get` 內部把 `queue` 當模組名,同區段別的函式把 `queue` 當字串變數名,讀者要靠函式邊界才分得出來。
- 結構沒問題,所以只算命名不一致。
- 對照做法:改成 `import queue as _queue`(連 `_queue.SimpleQueue`、`_queue.Empty` 一起改)。

不對齊共 1 條,其中 major 0 條
總結:最高等級 minor
