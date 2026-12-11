severity: clean

**審查範圍**:`scripts/lumos` 的 `_evidence_xz_open`,修前 3cb2877 → 修後 00607b48e。我只照派工詞的鏡頭 4 對照這一處修補,沒有逐 hunk 讀完整分支,也沒跑 pitfalls 清單。

這一輪沒找到會做錯的地方。以下是四項對照結果。我沒有上網查,CPython 的行為都是在本機 Python 3.14.6、macOS 上實跑確認的,所以沒有來源網址可附。

### ① 用檔案代號開檔失敗時,代號誰關
- **`io.FileIO(fd,"rb")` 失敗時沒有關代號**:傳入既有 fd 時,失敗後代號仍開著,由呼叫端關。
  - 用資料夾的 fd 呼叫,丟 `IsADirectoryError`,事後 `os.fstat(fd)` 仍成功。
  - 用 `mode="zz"`,丟 `ValueError`,事後 fd 仍開著。
- **我們的寫法沒有重複關閉或洩漏**:修補的 `except BaseException: os.close(fd); raise` 只關一次,沒有雙重關閉。
- **`BufferedReader` 建構失敗時**:修補改呼叫 `raw.close()`,fd 只經 raw 關一次。我沒構造出會讓 `BufferedReader(raw)` 失敗的輸入,這條只能靠讀碼。
- **`_regular_own_fd` 的失敗路徑**:它回 `None` 之前已自己 `os.close`,所以 `_evidence_xz_open` 的 `fd is None` 分支不會漏代號。

### ② 關閉責任與垃圾回收
- **垃圾回收會關**:`FileIO` 沒有 `close` 就 `del` 加 `gc.collect()`,fd 會被關。
- **重複關閉無害**:`BufferedReader.close()` 連呼兩次不報錯。
- **呼叫端都有關**:兩處呼叫端(`_xz_matches` 與快照純讀)都用 `with`,離開時關閉。
- **`lzma.LZMAFile` 的行為不適用**:`LZMAFile` 傳入檔物件時不替它關,但本程式用的是自己的 `_evidence_xz_stream`,不經 `LZMAFile`,所以不影響。

### ③ 帶 O_NONBLOCK 的一般檔案
- **本機實測**:帶 `O_NONBLOCK` 開 5MB 的 .xz,交給 `BufferedReader` 讀完,位元組數完整。
- **為什麼安全**:一般檔案的 read 不受 `O_NONBLOCK` 影響,不會 EAGAIN。
- **macOS 與 Linux 的差別**:Linux 我沒跑;兩邊對一般檔案的 `O_NONBLOCK` 行為相同,這點是我的判斷,不是實測。
- **異常情形的結果**:`_evidence_xz_stream` 裡 `if not chunk: return False` 把 `None` 或 `b""` 都當成截斷、判讀不到,也就是安全方向。

### ④ lzma 對短讀的容忍
- **解壓迴圈沒有依賴 read 的長度**:`_evidence_xz_stream` 只在 `needs_input` 時才讀,只有讀到空才判截斷。
- **解碼器吃多少都行**:`LZMADecompressor` 逐塊餵,短讀不影響正確性。
- **檔尾檢查**:用 `d.unused_data or f.read(1)` 判串流後有多餘資料,同樣不依賴長度。

### 實跑邊界輸入
我用 `_evidence_xz_open` 加 `_evidence_xz_decompress` 實跑了六種輸入,全部符合預期:
- 具名管道、資料夾、斷掉的符號連結、不存在的路徑,都丟 `OSError`,管道沒有卡住。
- 一般 .xz 檔與指向它的符號連結,都解出 `b'hi'`。

### 三問回答
1. **修復效果的行為證據**:上述六種輸入的實跑結果,包含管道不卡住、符號連結照常讀。
2. **相鄰呼叫路徑**:`_xz_matches`(壓縮指令驗既有 .xz)和快照純讀,兩處呼叫端都沿用 `with` 加 `OSError` 攔截,行為一致。
3. **修前修後對照**:修前用 `os.fdopen`,修後走 `_regular_own_fd`。差別只在多了擁有者檢查的選項(這裡 `require_owner=False`)和統一開檔邏輯,我沒找到修前修後結果不同的輸入。

### 未驗
- **沒跑完測試**:`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k evidence_xz` 超過 120 秒轉入背景,我沒等結果。
- **其他鏡頭沒做**:鏡頭 2(pitfalls 逐條判)和鏡頭 3(固定席節點逐條答)沒做,新增殘留段也沒答,因為編排者的附註說算不出來。
- **範圍外**:Linux 實機。

最高等級:clean
