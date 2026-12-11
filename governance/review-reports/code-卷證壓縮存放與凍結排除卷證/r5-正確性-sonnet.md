severity: clean

本席沒有找到 finding。這一輪的程式修補只動了 `_evidence_xz_open`:改走既有的 `_regular_own_fd`,不再自己 `os.open`。以下是已驗與未驗的範圍。

## 已驗的主張

**1. 修補的邏輯在錯誤路徑上成立。**
- `_regular_own_fd(path, O_RDONLY, require_owner=False, follow=True)` 的行為跟舊寫法對得上。
  - 一樣是不跟等待地開檔(`O_NONBLOCK`),一樣先開再對開到的檔問型別(`fstat`),一樣跟著符號連結走。
  - 具名管道和資料夾回 `None`,代號已在函式內關掉。
  - 修補把 `None` 轉成 `OSError`,兩個呼叫端(壓縮指令的 `_xz_matches`、`_snapshot_read`)都接得住。
- 新增的一個差異:路徑含 NUL 字元時,`_regular_own_fd` 內部抓 `ValueError` 回 `None`,現在變成 `OSError`。`_snapshot_read` 原本就連 `ValueError` 一起接,兩邊結果相同。
- 包成檔物件的兩步在失敗路徑上不會雙重關閉或漏關。
  - 我實跑 `io.FileIO(fd,"rb")` 開資料夾的代號:丟 `IsADirectoryError`,而且 `FileIO` 失敗後代號仍開著。
  - 所以修補裡 `except BaseException: os.close(fd); raise` 是必要的,而且只關一次。
  - `BufferedReader` 那一步失敗時走 `raw.close()`,只關一次。
- `O_NONBLOCK` 留在一般檔案的代號上沒有影響,一般檔案讀取不會回 `EAGAIN`。

**2. 新測試 `t_evidence_xz_open_uses_regular_own_fd` 抓得到改壞。** 我在 `/repo` 的暫存複本(已刪)上各改壞一次:
- 拿掉建 `FileIO` 失敗時的 `os.close(fd)`:⑥紅(30 次後多佔 30 個代號)。
- `require_owner=False` 改成 `True`:①紅。
- `follow=True` 改成 `False`:①紅,另外 `t_evidence_xz_fifo_not_hang` 的兩條「符號連結指到一般 .xz 照舊讀得到」也紅,所以符號連結行為有獨立的行為測試守著。

**3. 實跑結果。**
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k evidence_xz`,在 repo 原件上:211 案例全過。
- `-k t_evidence_xz_open_uses_regular_own_fd`:6 條斷言全過。

## 三問

- **①原問題的修復效果有何行為證據?** 原問題是 `_evidence_xz_open` 另寫了一套開檔與判型別。行為證據是測試 ①②:把模組的 `_regular_own_fd` 換成替身後,讀到的內容確實來自它回的代號,而且被呼叫時帶的是旁邊那份 `.xz`、`require_owner=False`、`follow=True`。這個測試在修前會紅,因為舊碼不叫那支。修前我沒有另外跑一份舊版對照。
- **②修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 成立。完好的 `.xz` 與唯讀 `.xz` 照常讀得到,具名管道不卡住,符號連結指到一般 `.xz` 照常讀。重複讀 30 次不多佔檔案代號,建檔物件失敗也不洩代號。
- **③新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現,不適用。

## 歸因

- 修補差異:沒有有證據的修復回歸。
- 原有漏查:沒找到。
- 缺修前證據:`r5-behavior-cases.md` 的案例我只當待驗範圍,沒有逐案獨立核對,這部分未判定。

## 未驗範圍

- 沒有逐條走計劃的 [S1]–[S19],也沒有自造審查帳實跑「壓縮後再跑處置閘或回放」。壓縮、處置閘、回放各自有既有測試,已在上面的 211 案例中跑過。
- 沒有逐條判 `lumos pitfalls --diff` 的 claims。
- 沒有判圖譜固定席節點的合約、也沒有判殘留。殘留段寫著「算不出來」,而修補本身沒碰筆記合約行。
- 完整分支的其他 hunk(前幾輪已過)沒有重讀。

最高等級:clean
