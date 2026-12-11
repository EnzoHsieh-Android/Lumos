severity: minor

我逐 hunk 讀完程式包(pkgA),並用真檔實量解壓與壓縮兩側。測試包與筆記包只看了與資源有關的部分,沒有逐行讀。沒有找到會讓機器資源失控的洞,只有一條記憶體倍率的 minor 發現。

## 實量結果(本案特定鏡頭 ①②③④)

**① 解壓的兩道上限擋得住**
- **高壓縮比檔**:900MiB 的零壓成約 90KB 的 .xz,`_evidence_xz_decompress` 回 None,耗時 1.5 秒,峰值約 576MiB(基底 61MiB)。輸出一過 512MiB 加一塊 1MiB 就停手,峰值被上限鎖住。
- **剛好 512MiB 的合法檔**:讀得回來,峰值約 584MiB、1.5 秒。
- **大字典檔**:字典 64MiB(preset 9)與 1.5GiB 的 .xz 都回 None,0.0 秒,記憶體峰值沒有跳升。解碼器記憶體上限在配置前就拒絕。
- **串流相接**:3 個 300MiB 串流相接回 None(讀完第一個後 `unused_data` 有剩),0.9 秒。10 萬個 1 位元組串流相接也回 None,0.0 秒。
- **不是 xz、截斷、尾端多餘資料**:這幾種路徑我沒另造檔,只靠讀程式與既有測試判定。

**② 壓縮上百 MB 的記憶體**
- 在乾淨行程裡用 `cmd_loop_evidence_xz` 壓 200MiB 的快照,峰值 706MiB(基底 62MiB),約 3.2 倍原檔大小。耗時 121 秒,單執行緒、沒有進度輸出。
- 同時在記憶體的有三份:原檔 `data`、`lzma.compress` 的結果 `comp`、解回驗證的 `chk`。`chk` 驗完就 `del`,後面落盤讀回那次只剩 data 加 got 兩份。
- 外推到上限 512MiB 約 1.7GiB。

**③ 整本讀進記憶體與二次方工作**
- 審查帳是逐行讀,但 `by_loop` 會把整本帳的列都留在記憶體。這是 `loop next` 本來就有的讀法,不是這份差異新增的。
- 快照解壓後整份留在 bytearray,這是設計。資安席那一步 `decode` 加兩次 `replace`,解壓 512MiB 時峰值約 1054MiB,每列處理完就丟,不跨列累積。
- 參數檔數乘帳列數是線性乘積:2 萬列帳加 100 個檔 1.4 秒,加 400 個檔 4.9 秒,每檔約 12ms。不到失控,不標。

**④ 失敗路徑**
- `_write_bytes_atomic` 的暫存檔在任何 BaseException 都會 unlink。
- `_evidence_xz_sync` 的兩個檔案描述元都在 finally 裡關。
- 落盤或讀回失敗時,剛寫的 .xz 會刪、原檔不動。
- 強制中斷留下的 `*.tmp-wlf` 與 `*.restore-tmp`,新增的 .gitignore 只排除卷證資料夾底下的。

## 發現

### R1 壓縮時記憶體約 3 倍原檔,驗證那一步同時留三份
severity: minor
blocking: 否

引句:「        chk = _evidence_xz_decompress(io.BytesIO(comp))」

走到這一步時,`data`(原檔)、`comp`(壓縮結果)、`chk`(解回的 bytearray)三份同時在記憶體。200MiB 實量峰值 706MiB,若原檔剛好卡在 512MiB 上限,外推約 1.7GiB。

這是峰值偏高,不會出錯。可以只做串流式的指紋驗證,不累積 `chk`。

這條沒有失敗場景,只是峰值偏高,所以我標 minor。

## 圖譜鏡頭(固定席節點)

這份差異有動到 `canary record`(只加提醒印出)、回放的 `_replay_file_integrity`、處置閘資安席那一步與 `_prov_read`。固定席筆記裡的合約我逐一對過,沒有被破壞:
- **`lumos-cli-read` 的 search 不變量**:差異沒碰 search。
- **`design-loop` 處置閘第五步**(設計審審材須為 .md):`_prov_read` 只對 `snapshot_path` 鍵加了後援,報告與審材的判法不變。
- **`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`**:差異沒有碰它們的實作。
- **「這次新增的殘留」段**:派工詞寫明這段算不出來。我沒有去翻殘留索引,所以沒法回答「問答有沒有換編號或改字重問」,這條要編排者另外核。

## 沒做的事
- `lumos pitfalls --diff` 的 claims 逐條判讀(鏡頭 2)我沒跑。
- 我沒帶任何 LUMOS_SKIP_* 環境變數,沒跑不帶 -k 的全套測試。
- 我的臨時目錄已用字面絕對路徑刪除,上層沒動。

severity: minor
