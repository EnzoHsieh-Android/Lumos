severity: minor

這輪修補只動 `scripts/lumos` 的 `_evidence_xz_open`。我沒找到第二種做法或跨層直呼。有一條 minor:包檔案物件的寫法跟鄰居不同。

### C1 包檔案物件的方式跟鄰居不同
severity: minor
blocking: 否
引句:「raw = io.FileIO(fd, "rb")」
歸因:未判定(只涉及寫法,不涉及行為)。
- 專案裡把 `_regular_own_fd` 回的代號包成讀取物件,現有做法是 `os.fdopen(fd, "rb")`。例子是 `scripts/lumos:93888` 的 `with os.fdopen(fd, "rb") as stream:`(測試品質配套檔載入)。
- 其他讀者都直接用 `os.read(fd)`,例如 `_read_fd_capped`(`scripts/lumos:2022`)和 `_retro_read_bytes`(`scripts/lumos:25683`)。
- 修後的 `_evidence_xz_open`(`scripts/lumos:41770`)改手寫「`io.FileIO` 加 `io.BufferedReader`,各自 try/except 關閉」兩步。
- 這個寫法行為上等於 `os.fdopen`,只是專案裡沒有第二處這樣寫。
- 兩步包裝是為了讓建物件失敗時不外洩代號,理由站得住。
- 呼叫端需要檔物件才能餵給 lzma,所以不用 `os.read` 也合理。
- 因此只算 minor。鄰居的 `os.fdopen` 本身失敗時會漏代號,所以我判不準哪邊該對齊,交編排者(⚠)。

### 三問

1. **分層與依賴方向:對齊。**
   - 修後 `_evidence_xz_open` 呼叫既有的 `_regular_own_fd`(`scripts/lumos:1996`),是同層、同檔、向下的呼叫,沒有跨層。
   - 被呼叫的地方沒變:`_snapshot_read` 的 `with _evidence_xz_open(xz) as f:`(`scripts/lumos:1786`)和壓縮指令驗既有 .xz(`scripts/lumos:41823`)。
   - 這輪沒有動子指令分派、離開碼或 `--repo` 的處理。
2. **命名與錯誤處理:對齊。**
   - 參數 `require_owner=False, follow=True` 跟鄰居同款,例如 `scripts/lumos:2259`、`scripts/lumos:51372`、`scripts/lumos:93888`。這是只讀、可能由別的帳號 checkout 的卷證,跟 `_retro_read_bytes`(`scripts/lumos:25685`)同理。
   - 錯誤仍是 `OSError`,呼叫端照舊當讀不到。
   - 這支沒有印字,所以沒有去控制字元或放行指令加引號的問題。
3. **第二種做法:這輪沒有新增,而且是移除一個。**
   - 修前自己手寫一套「`O_NONBLOCK` 開檔加 `fstat` 判一般檔」,修後改走既有的 `_regular_own_fd`,不再另寫一套安全開檔。
   - 我沒有往下追完整分支裡的其他讀帳、原子寫入或路徑檢查。

### 行為證據
我拿修前(3cb2877558)和修後(00607b48e)的 `scripts/lumos`,各跑同一支腳本,對 `_evidence_xz_open` 輸入下面五種路徑。

| 輸入 | 修前 | 修後 |
|---|---|---|
| 一般 .xz | 讀得到 | 讀得到 |
| 指到一般檔的符號連結 | 讀得到 | 讀得到 |
| 具名管道(沒有寫入端) | 丟 `OSError`,不卡住 | 丟 `OSError`,不卡住 |
| 資料夾 | 丟 `OSError` | 丟 `OSError` |
| 不存在 | 丟 `OSError` | 丟 `OSError` |

這是只對這一個函式的獨立驗證,不是回放全部案例,也沒跑 `scripts/test_lumos.py`。

未驗範圍:完整分支的其他新碼,例如 `loop evidence-xz` 的參數解析和 `_loop_gov_mark` 用法,以及 `r5-pkg-合約.patch` 裡的測試。我沒有逐段對照,只讀了修補差異。

不對齊共 1 條,其中 major 0 條。

最高等級:minor
