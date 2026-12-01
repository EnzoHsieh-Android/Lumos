severity: clean

這一輪從正確性鏡頭沒找到 blocker、major 或 minor,所以沒有按 `C<編號>` 格式列的 finding。核心修補我都實跑過,並且拿「預設修補有錯」的立場去攻。

驗證範圍
- `_json_text_escaped(…, indent=None)` 對巢狀容器、非字串值、鍵含危險字元、孤立代理字元、U+2028/2029、U+0085、零寬與雙向字元、`\x1b`、`\x7f` 的輸出,都是單行,`splitlines()` 恰好一行,讀回後與 `json.loads(json.dumps(v))` 相等。超出基本平面的 U+E0001 轉成合法的代理對 `\udb40\udc01`。
- 實跑 `seat-check --json` 與 `--ledger`(舊帳混新帳):
  - 派工單的 `seat` 帶 `\u2028\u200b\ud800` 時,stdout 與帳檔每筆都是單行 JSON,讀回值相同。
  - 舊帳那行 `ensure_ascii` 寫法的 `\u00e9` 與新寫的中文原樣行互相讀得回來,帳檔 splitlines 一行一筆。
  - 把 `seat` 與 `lens` 換成 3000 層巢狀,`--json` 照常輸出、不崩。
- G3,材料是 FIFO、符號連結、懸空符號連結、目錄:
  - FIFO、目錄、懸空連結都不卡住,記成 unreadable 並觸發「不判出界」。
  - 指向一般檔的符號連結因為 `is_file()` 會跟進連結,所以讀得到,記在 `resolved`。
- G4,`_sc_changed_files`:在 `git -z` 的臨時 repo 裡對檔名前置空白、含 `\r`、改名(舊名 `old.py`、新名 `new name .py`)、二進位檔(`True` 旗標)實跑,都原樣保留、不改寫。
  - 另一個呼叫端 `_choice_push_files` 只看 `f[0]`、`f[1]`、`f[3]`,不受影響。
  - 非 UTF-8 檔名在這台 macOS 的 APFS 上建不出來(Errno 92),所以只能從程式碼確認:`decode(errors="replace")` 與修補前的行為相同,不算回歸。
- 子集測試:`-k seat_check` 229 個案例全過。背景那個 `-k small_change_skips_vendored` 與 `-k roster_flat` 的輸出檔也顯示 229 passed、0 failed,我沒有分開看這兩個關鍵字各自的通過數。
- G5,roster 的 `_kill_esc(f.name)` 只是補上跳脫,沒有改變判斷。

一件觀察,不構成 finding:U+FFFE、U+FFFF 這類非字元不在 `_PATH_SPECIAL_CATS` 裡,所以在 JSON 輸出中會原樣出現。它們不是換行或控制字元,不影響單行性與讀回相等,我給不出具體失敗場景,所以不標。

臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r5-正確性-sonnet` 已用字面路徑刪除,也沒有背景程序殘留。

最嚴重 severity:clean;blocking 共 0 條
