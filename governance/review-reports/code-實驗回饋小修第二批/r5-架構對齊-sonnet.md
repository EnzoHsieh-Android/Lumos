severity: clean

三問都答「一致」。第 3 問沒有找到第二種做法或跨層直呼,所以沒有 major,也沒有 minor。

## 1. 分層與依賴方向
結論:一致。
- 修補只動了既有函式內部(`_sc_changed_files`、`_roster_dispatch_entries`、`_seat_check_line`、`cmd_seat_check`)。沒有新增模組,沒有反向呼叫,也沒有跨層直呼。
- `cmd_seat_check` 呼叫 `_json_text_escaped`(`scripts/lumos:24273`)和 `_kill_esc`(`scripts/lumos:27093`)。這兩個是通用工具函式,其他命令層也直接用:
  - `_json_text_escaped(..., indent=None)`:`scripts/lumos:68060`、`scripts/lumos:73591`
  - `indent=1` 和 `indent=2` 的呼叫端:`scripts/lumos:8662`、`scripts/lumos:11942`、`scripts/lumos:78054`
- `_sc_changed_files`(`scripts/lumos:16629` 附近)仍然直接 `subprocess.run` 呼叫 git。這是修補前就有的寫法,這次只把 `text=True` 改成讀位元組再解碼,沒有改層。

## 2. 命名與錯誤處理
結論:一致。
- 材料先判一般檔:`c.is_file()` 搭配 `except OSError` 是全檔通行的寫法,`scripts/lumos` 裡有 122 處 `.is_file()`。`S_ISREG` 另用在需要 stat 的場合(例如 `scripts/lumos:690`、`scripts/lumos:24642`)。這裡只要判斷是不是一般檔,用 `is_file()` 合慣例。
- 出口函式:`_seat_check_line` 改成 `_kill_esc(line, hidden=True, wide=True)`,跟 `scripts/lumos:8511` 和 `scripts/lumos:73923` 的參數相同。
- JSON 出口:`--json` 和越界帳都改成 `_json_text_escaped(out, indent=None)`,帳檔寫入加 `+ "\n"`,每筆一行。這跟 `scripts/lumos:24944` 的帳上跳脫寫法一樣。
- 錯誤處理:仍然是 `rc2` 加 stderr 的 `擋下:` 訊息,印訊息的方式沒變。
- 檔名不 strip、改成 `nfc(path)`:這是 `-z` 模式下路徑要原樣保留的修正,不是新做法。

## 3. 第二種做法
結論:沒有。
- 修補是把原本的 `json.dumps` 預設參數,換成專案既有的 `_json_text_escaped`。這是收斂到既有做法。
- `scripts/lumos:23016` 和 `scripts/lumos:23025` 的 roster 提醒用 `_kill_esc(f.name)`,沒帶 `hidden` 和 `wide`。這跟 seat-check 的出口參數不同,但鄰居也有不帶參數的寫法:`scripts/lumos:2436`、`scripts/lumos:18131`、`scripts/lumos:23107`。這只是跳脫強度的取捨,沒有引入新的跳脫函式。
- git 輸出讀位元組:`scripts/lumos:9818` 的 `raw.decode("utf-8", errors="replace")` 是同樣寫法。

最嚴重 severity:clean;blocking 共 0 條
