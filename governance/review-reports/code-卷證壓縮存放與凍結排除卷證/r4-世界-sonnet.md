severity: minor

本輪三件修補沒找到會做出錯行為的洞。唯一的發現是第二套寫法,算 minor。

### C1 `_evidence_xz_open` 是第二套「開檔後 fstat 判一般檔」的寫法
severity: minor
blocking: 否

引句:「fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))」

repo 裡已經有 `_regular_own_fd`(`scripts/lumos:1994` 起)做同一件事。它同樣帶 O_NONBLOCK,開檔後 fstat 判 S_ISREG,不是就關掉描述元回 None。它的 `require_owner=False, follow=True` 組合剛好等於新函式要的行為。新函式另寫一份,而且多了一個差異:fdopen 例外時的 `os.close(fd)`。

- 維護風險:兩份將來可能各自改。例如有人給 `_regular_own_fd` 加了新防護,新函式不會跟著有。
- 這不是行為錯誤。兩者在本案輸入上結果一致,所以只標 minor。
- 歸因:有證據的修復回歸,但只是架構重複,不是行為回歸。新函式是本輪新增(`r4-repair-程式.patch`),`_regular_own_fd` 修前就存在。

### 已驗主張(都在修後版本 `3cb287755` 實跑)

**① 開壓縮檔前的型別檢查**
`_evidence_xz_open` 的結果,在 macOS 上跑出來如下:
- 具名管道(沒有寫入端,以及已有 O_RDWR 寫入端兩種)、資料夾、指到具名管道的符號連結、指到 `/dev/zero` 的符號連結,都在 5 秒內丟 OSError,沒有卡住。
- 指到一般 .xz 的符號連結和一般檔都能照常讀到內容。
- 不存在的檔丟 FileNotFoundError(OSError 子類),呼叫端三處(`_xz_matches`、`_snapshot_read`、loop next 的 `except Exception`)都接得住。
- 描述元沒外洩:開成功的走 `with` 關閉,fstat 判斷失敗與 fdopen 例外都會 `os.close`,os.open 預設不可繼承。
- O_NONBLOCK 留在一般檔案的描述元上,不影響後續 read,因為一般檔不會有 EAGAIN。
- Windows 沒有 O_NONBLOCK,`getattr(..., 0)` 退成 0,不會出錯。

沒驗到的範圍:
- Linux 上的行為差異。
- NFS 等網路檔案系統。
- 我沒有上網抓 POSIX、CERT 的規格原文,只做了實測。
- fdopen 因 MemoryError 失敗時,fdopen 自己已關描述元、helper 再 `os.close` 一次的雙關閉。這只會多一個 EBADF 的 OSError,同樣被當成讀不到,我講不出會做錯什麼,所以沒報。

**② 邊解邊算指紋與整份解完再算**
`_evidence_xz_sha256` 和 `_evidence_xz_decompress` 都走同一個核心 `_evidence_xz_stream`。我拿一個約 18KB 的 xz 做兩種檢查,結果都和整份解完再驗的參考實作一致,差異 0 筆:
- 逐位元組截斷,每個長度都試。
- 每個位元組各翻一次位元。
- 補四位元組零、補八位元組零、補 1 位元組垃圾、補第二個串流,全部判讀不到。
- 空內容的 xz,指紋等於空字串的 sha256。
- 輸出上限:實測 999 與 1000 位元組讀得到,1001 位元組判讀不到。
- 256MiB 字典的檔頭被 64MiB 記憶體上限擋下。
- 所有輸入都沒有無限迴圈,每次呼叫都在 5 秒內回來。

**③ 帳上指紋欄只收非空字串、恰好一種**
指紋由 `_sha256_bytes` 寫成小寫十六進位,而讀側本來就是字串逐字比對。我沒找到會讓判法出錯的慣例差異。
- 大小寫:手改帳寫成大寫會判 mismatch,但原檔那條路也是同樣行為,沒有新的不一致。
- loop next 與壓縮指令的口徑不同:同一路徑兩列分別是空字串和一個正常指紋時,loop next 只取非空那列,壓縮指令(`_evidence_xz_scope`)算成兩種而拒收。這只影響只讀的提示文字,不會做出錯的動作,所以沒報。

**鏡頭 2 的 pitfalls claims**
- 共 4328 條,其中 4324 條是 `lint:ruff`(複雜度、全形字、`datetime.now` 這類既有雜訊),`pitfalls-builtin` 只有 4 條,問的是「檔案 handle 有沒有 with 或確定 close」。
- `scripts/lumos:41776`(os.open):真隱患已處理。fdopen 前有 try、失敗會關描述元,成功交給呼叫端的 `with`。判誤報。
- `scripts/lumos:1644`、`1651`:這兩處是既有的 `_flush`,有 `try/finally` 關閉。判誤報。
- `scripts/lumos:1812`:`open(p,"rb")` 在 `with` 裡。判誤報。不過它開的是原檔,沒有走新函式的 O_NONBLOCK 加 fstat。前面 `_write_refusal_reason` 先用 lstat 擋掉非一般檔,所以只有檢查與開檔之間被換成具名管道的 TOCTOU 窗口。在這個單人、AI 依序操作的威脅模型下,我講不出實際會發生的失敗,不報。
- 併發類題目依規定判範圍外。

**鏡頭 3 圖譜固定席**
- 沒有碰到:guard-kill、lumos-cli-read、lumos-cli-lifecycle、測試假綠形態、bound-tests-gate 這幾個合約節點(`KEY:★INVARIANT★` 行)。差異只動 evidence-xz 一族和 `loop next` 的 reviewed_spec 小段。
- 沒有實跑這些節點的綁定測試,只對照差異範圍判斷。
- 殘留段寫「算不出來」,我沒翻 `governance/residual-index.json`,也沒有逐條答「問答有沒有換編號或改字重問」,這部分留給編排者。

**執行驗證:** `-k evidence_xz` 共 205 個通過、0 失敗。

**三問回答**
1. 原問題的修復效果:具名管道不卡、loop next 不再另寫一套解壓、指紋欄形狀。這三件都有上面的實跑與測試證據,修後成立。
2. 修補處的正常、錯誤與相鄰呼叫路徑:一般檔、符號連結、截斷、字典炸彈、檔尾多餘資料、loop next 的各種指紋形狀都仍成立。壓縮指令的原檔讀取是相鄰路徑,沒走新函式,見上面 1812 的分析。
3. 新發現同一案例在修前、修後各是什麼結果:C1 是新函式的重複,修前版本沒有這支函式。上面實測沒有任何修前對修後的行為差異可報,修前版本我沒有另外跑,所以這項標未判定。

severity: minor
