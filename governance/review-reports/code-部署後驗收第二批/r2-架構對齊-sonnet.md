severity: minor

## 1. 分層與依賴方向:對齊

- 新碼都放在 `scripts/lumos` 的 deploy-verify 區塊,跟第一批同一段,沒有跨層直呼。
- `_DvRun.spawn`(`scripts/lumos:48010`)被 `kubectl`(48031)和 `az`(48053)共用。收程序走既有的 `_kill_proc_group`(30064),經 `_dv_reap`(48112)呼叫,開法跟 `Popen(..., start_new_session=True)`(30108、49635)同一種。
- `_dv_http_get`(48121)取代第一批的 `_dv_mgmt_get` 內部實作。`_dv_mgmt_get`(48171)留作薄包裝,呼叫方向不變。
- `scripts/hooks/claude/deploy-verify-hook.py` 只改了三句說明。

## 2. 命名與錯誤處理:大致對齊,一處不齊

- 命名沿用 `_dv_*` 前綴,跟第一批一致。
- `_DvRun.az`(48053)回 `(分類, 輸出, 說明)`,逾時與失敗不中止,只讓單一觀測項驗不了。`_dv_observe_ai` 回 `(結果碼, 說明)`。這是刻意跟 `kubectl` 的 `_DvAbort` 分開,兩邊的文件字串都寫明了,不算不一致。
- 給人看的外部字串只截 `[:200]`(48158)。錯誤輸出這一類沿用第一批的做法,跟鄰居相同。

### finding 1. 同一條 finish 路徑上「還要等幾秒」有兩種進位寫法
severity: minor
blocking: 否
引句:「print(f"還不能判:觀察時間未到,還要等 {int(observe - age + 0.999)} 秒再跑 finish")」
file: `scripts/lumos:48563`

- 本輪新增的 `_dv_wait_left`(48289)用 `math.ceil(limit - elapsed)`。
- 同一個指令的 finish 路徑(48563)沒動,仍是 `int(x + 0.999)`。該行在 r2-code.patch 第 919 行只是 context。
- 主程式其他地方的無條件進位都是 `math.ceil`(30940、32515、32517、48300、92221)。唯一的 `-(-a // b)` 是整數除法(87396、93429)。
- 結構沒錯,只是新舊寫法不齊。`int(x + 0.999)` 在差值是 0.9995 這類小數時會少算 1 秒。

## 3. 第二種做法:沒有 major,有兩處待編排者裁

先看本輪新增的三處:

- **逾時例外判斷(`scripts/lumos:48156`)**
  - 主程式既有寫法是 `except TimeoutError`(50859)和 `except subprocess.TimeoutExpired`(許多處)。
  - 這裡要同時吃「直接丟 `TimeoutError`」和「被 `urllib` 包成 `URLError.reason`」兩種。既有寫法接不了 `URLError.reason`,所以在寬 `except Exception` 裡用 `isinstance` 判,屬必要的差異。
  - 主程式裡沒有可對的既有寫法,標 ⚠。
- **無條件進位**:`math.ceil` 對齊既有。
- **英文字元檢查(`scripts/lumos:47877`)**:`v.isascii()` 對齊既有。主程式有 1197、6025、24732、35159、58533、71570 等處也用 `isascii()`。

另有一處不算 major,但交編排者:

### finding 2. 取時刻函式是專案裡唯一的另一套時間取得寫法
severity: minor
blocking: 否
引句:「獨立成一支是為了讓測試換成固定時鐘(其他地方照舊直接用 time.time())」
file: `scripts/lumos:48225`

- 主程式約 40 處直接用 `time.time()`,沒有別的 `_now` 或 `_clock` 注入函式。`test_lumos.py:74105` 的測試改用 `mock.patch("time.time")`。
- `_dv_clock` 本身是一行薄包裝,作者在註解裡自承其他地方照舊,屬局部、有理由、有註明的做法。
- 同一個指令內已改用它(48399、48549)。但專案沒有既有的時鐘注入慣例可對,⚠ 不硬判。

另兩項我核對過,不列為不對齊:

- **`_dv_http_get`(48121)與主程式其他 `urllib.request.urlopen(timeout=10)`(51411、51440)並存**
  - 它多了整段時限、不跟轉址、不走代理三項要求,標準的 `timeout` 參數管不到。
  - 另兩處是 lint watch 取網頁,不要求這三項,用途不同。
  - 第一批已有 `_dv_mgmt_get`,這份 diff 是把它收進共用函式,沒有新增第二套。
- **`_DvRun.spawn`(48010)**:開程序與收程序沿用 `start_new_session=True` 加 `_kill_proc_group`,不是第二套寫法。

不對齊共 2 條,其中 major 0 條
總結:最高等級 minor
