severity: major

我對 gitleaks 8.30.1 真跑了這份差異,另外造了約 12 個臨時 repo 逐項重現。最大的洞在放行指紋:兩把不同的私鑰可能得到同一個指紋。

### B1 檔尾沒有換行的多行私鑰,指紋只綁到第 1 行,放行假鑰會一併放行真鑰
severity: major
blocking: 是

引句:「h["key"] = _ss_fp(h["rule"], h["file"], b"\n".join(lines[h["start"] - 1:h["end"]]))」

- **輸入**:同一路徑 `k.pem` 先後放兩把不同的 RSA 私鑰,兩把都是檔尾沒有換行的 14 行 PEM。
- **現象**:gitleaks 對這種檔把 StartLine 和 EndLine 都報成 1。對照組有換行的 k.pem 報 1 到 14。
- **後果**:`_ss_fingerprints` 只雜湊第 1 行,也就是 `-----BEGIN RSA PRIVATE KEY-----`,所以兩把鑰匙的指紋相同。
- **重現**:
  1. 提交私鑰甲、刪掉、再提交私鑰乙。
  2. 分別跑 `lumos secret-scan --diff <甲前>..<甲>` 和 `--diff <乙前>..<乙>`。
  3. 兩次都是 `k.pem 第 1 行 [private-key] … 指紋 secret:4f22c6e032e46aec`。
  4. 所以對甲 `lint-waive` 之後,乙會被放行。
- **衝突的條款**:計劃的 [S10] 和 `t_secret_scan_key_stable_and_content_bound` 要求「同一路徑先後放進兩把不同的多行私鑰,指紋應不同」。這個測試只造得出有換行的檔,抓不到這個形狀。
- **補充**:本機只有一份檔尾沒換行的 PEM 實例,其他規則沒試。

### B2 `budget_sec` 設成很大的整數時,錯誤被誤標成「lumos 內部錯誤」並擋下
severity: minor
blocking: 否

引句:「if "budget_sec" in blk and (type(budget) is not int or budget <= 0):」

- 設定檢查只要求正整數,上限沒擋。
- 重現:`{"secret_scan":{"gate":"block","budget_sec":99999999999}}`,再放一把假 AWS 金鑰跑手動模式。
- 輸出是 `沒掃:lumos 內部錯誤(OverflowError)`,離開碼 1。
- 86400 正常。10 的 18 次方、10 的 29 次方、10 的 400 次方都是同樣結果。
- 會擋是 fail-closed,但訊息指錯方向,不是「budget_sec 太大」。

### B3 tag 指到非提交物件(樹或 blob)時,整道推送被擋,只剩略過環境變數一條出路
severity: minor
blocking: 否

引句:「raise _SsNotScanned("被推的那一筆解不出提交(指到的不是提交,或本機沒有它)")」

- 重現:`git tag -a treetag -m t <樹的 sha>`,再跑 `secret-scan --diff 000..0..<tag sha> --push-remote origin --pushed-ref refs/tags/treetag`。
- 結果是 `擋下:秘密掃描——沒掃:被推的那一筆解不出提交`。
- 專案只要主線開了 block,這個 tag 就被擋。tag 裡沒有提交,實際沒有東西可掃。

### 逐項造輸入的結果(多數沒有問題)

**工具輸出形狀**
- 一位數與兩位數小時的時間前綴都能正確讀出筆數。
- 色碼、`ERR` 與 `FTL` 行都能判成沒掃。
- 路徑類規則(行號 0,例如 .p12)能算出指紋。
- 檔名含換行、tab、雙引號、反斜線、空白、中文都能算出指紋並擋下。
- 檔名含非 UTF-8 位元組時,gitleaks 把它報成 U+FFFD,lumos 對不上檔,所以「算不出指紋」,照擋但不能逐筆放行。這點符合計劃。
- 損壞的物件會被判成「沒掃」,fail-closed。不過訊息裡「git 設定改了 git log 輸出」那句提示對這種情況不準,只是措辭。
- 我試了 26 個會影響 git 輸出的設定(`log.decorate`、`diff.context`、`format.pretty`、`i18n.logOutputEncoding` 等),都沒有改變判定。
- 1 個提交加 6000 檔、343 筆命中,約 4.7 秒,效能正常。
- 掃約 600 筆本工具鏈自己的歷史(每筆都改近 19 萬行的測試檔),60 秒預設上限會逾時並擋下。這符合計劃的設計,逃生口存在,只是大歷史要調 `budget_sec`。

**設定檔形狀**
- 空檔、只有空白、沒有 `secret_scan` 鍵,都判成沒開。
- 最外層是清單、null、字串,或 `secret_scan` 是 null,都判成讀不懂。
- `gate` 大小寫不對,或是 null,都判成讀不懂。
- `budget_sec` 是布林、小數、負數,都判成讀不懂。
- NaN、`1e400`、深層巢狀的 JSON 都判成讀不懂。
- UTF-16 編碼的設定檔判成讀不懂。
- 有 BOM 的 UTF-8 能正常開。
- 重複鍵取最後一個。
- 「被推那一版壞掉就擋」計劃的〈設定〉與〈照實講的限制〉裡有寫(代價丙)。

**ref 形狀**
- 全零舊值、同一次推多個 ref、annotated tag 指到已在遠端的提交,都符合預期。
- 遠端名含 `"`、`%`、中文也能正常排除遠端已有的提交。
- 遠端名空字串或直接給網址,會掃整段歷史。
- `refs/heads` 刪除在掛鉤迴圈開頭就跳過。

**中斷與訊號**
- 對手動模式送 SIGINT,會印 traceback、離開碼 -2,工具程序和暫存資料夾都有收乾淨。掛鉤會把它當成被中斷並停下。

**其他**
- gitleaks 在 repo 內(例如 repo 根是家目錄、工具裝在 `~/go/bin`)時會判成「沒檢查」,訊息有講原因,這是刻意的安全設計。
- 合併提交解衝突時新寫進去的秘密看不到,計劃已寫明接受。
- `_lint_waivers_split` 改成回四份,其他呼叫端都已更新。
- `_choice_sg_run` 改走 `_lint_wait` 後,行為對得上。

### 鏡頭 2:pitfalls 清單
`pitfalls --diff` 的 4306 筆 claims 裡,4300 筆是整支 `scripts/lumos` 既有的 ruff 雜訊,沒有逐條判。其中落在新程式範圍的只有 C901 複雜度四筆(`_ss_count`、`_ss_fingerprints`、`_ss_main`、`_ss_scan`),差異已附放行。

6 筆 pitfalls-builtin 都是「檔案 handle 有沒有 with/確定 close?」,全判誤報:
- 47599 行:`efh` 在 `finally` 關閉。
- 59382、59468、59491、59514 行:都是 `with` 區塊。
- 59859 行:`open(...,"wb")` 放在 `with` 裡建空忽略檔。

### 鏡頭 3:圖譜固定席
我沒逐篇讀固定席節點的全文,以下是從差異與實跑得到的判斷。
- **`bound-tests-gate`、`guard-kill`、`測試假綠形態`、`lumos-cli-read`、`lumos-cli-lifecycle` 的 INVARIANT**:不影響。差異沒碰這些合約講的行為。
- **`測試假綠形態`**:我沒動手改壞測試做翻紅驗證,只看了「SIGTERM 與 SIGHUP」那支測試有前置斷言。
- **`code-loop守衛main-direct盲區`**:不影響。掛鉤新增段落放在 Room 守衛之後,沒碰 code-loop 的判斷。
- **「這次新增的殘留」段**:派工鏡頭逾時沒算出來,我也沒有自己翻 `governance/residual-index.json` 與治理帳,所以這一項沒有逐條答。

### 總結
severity: major
(B1 一條;B2、B3 為 minor)

我的臨時 repo 已用編排者給的那一行刪掉了。
