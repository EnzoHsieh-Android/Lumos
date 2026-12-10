severity: minor

這輪我只找到一個問題:`check` 在相關欄位的清單很長時會變慢。程式的其他部分沒找到會做錯的輸入。測試改壞驗證沒做,下面的規格對照與其他項目是靠讀碼和指令對照。

### F1 `correlated_with` 清單很長時 check 變成平方級耗時
severity: minor
blocking: 否
引句:「if not isinstance(back, list) or cname not in back:」
file: `scripts/lumos`(`_pa_validate` 內 correlated_with 迴圈,在 patch 約第 262–267 行)

- **輸入**:同一張表有欄位 a 和欄位 b。a 的 `correlated_with` 是 `["b"]*N`,b 的 `correlated_with` 是 `["x"]*M`(b 沒回指 a)。
- **走到哪裡**:a 清單的每一項都會跑 `cname not in back`,而 `back` 是 b 那份長度 M 的清單,逐項掃一遍都找不到。同時每一項都會新增一則 `correlation-unpaired` 的格式錯。總成本是 N 乘 M。
- **實測**:`correlated_with` 兩邊各 20000 項,`lumos perf-assume check` 要 5.09 秒,輸出 40000 行。換成兩邊 400000 項、檔案 2.5 MB(沒超過 4 MiB 的上限),跑超過 180 秒仍未結束,我停掉了。
- **影響與判斷**:這是自己寫的檔、單人使用的工具,只是單支指令卡住,所以只標 minor。要修的話,對 `correlated_with` 去重,或把 `back` 轉成 set 再比,就能壓回線性。

### `_pa_load` 的 open():誤報
`_pa_load` 用 `with open(path, "rb") as fh`,所有分支(正常、超過上限提早 return、例外)離開時 handle 都確定會關。這條不是真隱患。

### 規格對照
- **跑指令對上的列(約 8 列)**:
  - S6:`profile` 的輪廓 JSON,鍵與值都符合。`requests` 是 15(0.5 乘 30);`errors` 寫成 0.15;`basis` 是 assumed。
  - S7:有宣告 `error_rate` 時 `errors` 有算出來。
  - S28:檔頭有位元組順序記號(BOM)時 `check` 照常讀,回 0。
  - S49:`check --window-seconds 60` 印「擋下:perf-assume check 用不到 --window-seconds」,回 2。
  - S45:位元組順序記號、大小上限和 UTF-8,靠讀碼核對一致。
  - S20、S46:輸出形狀,靠讀碼核對一致。
  - S5、S28 的日期:90 天用 `>` 比,明天和後天用 `today + 1 天` 的界線,靠讀碼核對一致。
- **對不上的列**:沒有。
- **只讀碼走過、沒另外跑指令的項目**:溢位邊界、數字用十進位精確數的處理、日期邊界、同端點多列取最大、說明行不加「提醒:」、`_secinv_json_loads` 新增的 `parse_float` 參數。這些我都沒找到會做錯的輸入。
- **測試品質**:沒有複製 `scripts/` 做改壞驗證,所以測試有沒有守住我沒驗證,也沒有結論。

### 圖譜鏡頭
派工詞說這次沒附固定席筆記,我也沒另外去讀備援檔,所以圖譜這一項沒審。

### 角色鏡頭
派工詞沒附前端卡或後端卡,略過。

共 1 條,最高 minor。臨時目錄已用指定的字面指令刪除。
