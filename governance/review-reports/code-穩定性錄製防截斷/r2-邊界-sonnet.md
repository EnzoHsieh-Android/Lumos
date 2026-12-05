severity: major

**F1**
severity: major
blocking: 否
引句:「        return None, "量測查詢的輸出看不懂(hex 或數字格式不對)"」
file: `scripts/templates/android-stability-collect.sh:327`(`cycle_numbers` 裡 `try: lost = loss_reason(rows, 5) except ValueError`)
具體失敗場景:量測那段的 `stat` 列只要 hex 或數字壞掉(例如第二欄是 `ZZ`,或值是 `2.500000`),`loss_reason` 就會丟 `ValueError`。`except ValueError` 這個分支把它接住,記成 cycle_trace failed。這個分支沒有任何測試走過。
- 最小重現:我在修後版本(e910e5db)的 `cycle_numbers` 拿掉 `try/except`,改成直接呼叫 `loss_reason(rows, 5)`。跑 `python3.14 scripts/test_lumos.py -k android_memstab`,結果 480 passed, 0 failed,測試照綠。
- 拿掉之後的後果:`cycle_numbers` 的呼叫端(`android-stability-collect.sh` 約 558 行)沒有再包例外處理。一次完整的量測錄製跑完才會走到這裡,例外一丟整支收集腳本崩潰、結果檔不寫。
- 對照:原生配置排行那邊有 hex 壞掉的案例(`scripts/test_lumos.py:19569`),但它餵的是 site 列,不是 stat 列。量測那段沒有對應案例。
- 嚴重度說明:真實 trace_processor 不太會輸出壞 hex,這是「測試守不住的必要行為」,不是已發生的錯誤。
- 歸因:有證據的原有漏查。這個 `try/except` 是修補提交新增的,新增時沒有配測試。修前版本沒有 `loss_reason`,不能算修復造成的回歸。
- 修前/修後命令:修前 `git show 1c82f0b99:scripts/templates/android-stability-collect.sh`,量測路徑直接讀 `cells[0][5:]` 與 `cells[1]`,沒有 int 或 hex 解析,所以沒有這條崩潰路徑。修後見上述變異結果。

**邊界逐項走過,沒發現問題**

用本機 trace_processor v58.3,對真實 `cycle.pftrace`(`/Users/enzo/Citrus_KDS-e2e/.lumos/artifacts/android/e2e-20261027-124046/cycle.pftrace`)跑改過的 `android-stability-cycle.sql`,必要時把 `FROM stats` 換成假資料。

- **正常路徑**:三份真實追蹤檔的 info 級計數(`traced_buf_*`、`ftrace_cpu_*`)只有 `traced_buf_chunks_read` 這類正常計數,沒有 error 或 data_loss 非 0。所以三個遺失名單之外的 info 計數不會被誤判。
- **統計名含逗號或引號**:名字 `a,b"c` 經 `hex()` 輸出後,CSV 逗號切法照樣切對,`loss_reason` 解回 `a,b"c`。
- **同名跨 idx**:`SUM` 加總正確,`traced_buf_chunks_overwritten` 的 50 與 5 合成 55。
- **浮點值**:輸出 `2.500000`,`int()` 丟 `ValueError`,被上述分支接住,所以崩潰風險只在沒被測試釘住這一點上。
- **超大整數**:trace_processor 回「integer overflow」,rc 非 0,走「算不了追蹤檔」。方向正確,訊息有點誤導,不實際。
- **負值**:`value != 0` 會保留負值。error 級統計不會是負的,同名正負相加為 0 時才會輸出一列 `=0` 並不採用,不現實,不報。
- **沒有 stat 列**:查詢輸出只有 cycle 列時回 None 照採。只有 stat 沒有 cycle 列時走「算不了追蹤檔」,方向正確。
- **ORDER BY 1**:`cycle` 排在 `stat` 前,輸出順序與 `any(cells[0]=="cycle")` 的判法一致。
- **max_record_s 邊界**:`scripts/lumos:47905` 限制 1 到 86400,擋掉 NaN、inf 與布林。1 秒取下限 1GiB;86400 秒是 362GB,與設定允許的上限一致,每分鐘 200MB 的實測量也要約 288GB,吻合。
- **`NEWER_CFG` 逐行剔除**:兩個欄位在 `.pbtxt` 裡都是單行 `{ ... }`,剔除後不留殘行。`#` 註解行不受 `re.match` 的行首錨影響。
- **原生配置排行的新舊判定**:該段從只看 error 和 data_loss,變成多算三個 info 級遺失名單。heapprofd 設定是 DISCARD 加 64MB,`traced_buf_chunks_discarded` 非 0 代表真的丟了資料,此行為變更可接受。
- **新舊互讀**:`scripts/templates/android-receipt-rerun.sh` 沒有任何 `stat`、`cycle` 相關處理,不受影響。

**pitfalls manifest(4 條)**
- `android-stability-collect.sh:347` 的 `open(`:誤報。該行是 `open(os.path.join(here, template)).read()`,讀完即由 CPython 回收,這個一次性腳本沒有外洩風險。
- `android-stability-cycle.sql:55` 與 `:57`:誤報。這是單次 SQL 查詢裡的子查詢,不在迴圈內,沒有 N+1。
- `android-stability-native.sql:94`:誤報。理由同上。

**圖譜鏡頭**
LUMOS-LENS 沒附固定席節點,我不補算。這次改動牽連的是「穩定性錄製補叫醒時脈與防截斷」計劃的行為。我沒發現它與其他節點宣稱的合約衝突:兩支 SQL 的 stat 列格式與判定條件一致,`loss_reason` 兩段共用。

**三問答覆**
- ①原問題修復效果:修後路徑上,假資料(sqlite)與真實 trace_processor 都證明 stat 列格式一致、hex 解回正確、跨 idx 加總正確。我只驗了修後行為,沒在實機上驗截斷本身是否消失,實機部分未判定。
- ②修補處正常、錯誤與相鄰路徑:正常 trace 不誤判;`NEWER_CFG` 重試、`stop_record` 拉檔刪半截檔、`record_file_cap` 與驗證範圍都成立。唯一缺口是 F1 的測試覆蓋。
- ③新發現同一案例修前修後:F1 在修前版本沒有該分支,修後有分支但無測試。屬原有漏查,不是回歸。

**範圍外,未判定**
- 沒用真實 perfetto 或實機重跑「舊版 perfetto 拒絕新欄位再重試」。我只讀了程式與假 adb 測試。
- 沒有真實掉資料的追蹤檔,所以 stat 列在真實掉資料時的輸出是用 `FROM stats` 換成假資料模擬的,沒走真實 stats 表。

我已清掉自己的臨時目錄和修前、修後兩個 worktree。
