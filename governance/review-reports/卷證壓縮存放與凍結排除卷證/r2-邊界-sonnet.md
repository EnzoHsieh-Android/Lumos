severity: major

整份快照已逐節讀完,spec 引用的函式與常數也都開檔案對過。`_prov_read`、`_prov_check`、`_replay_git_blob`、`cmd_loop_replay`、`_disposal_security_step`、`_gated_seat_rows`、`_disposal_round_groups`、`_loop_review_row`、`_write_bytes_atomic`、`_write_refusal_reason`、`_spec_freeze_out_path`、`_repo_walk_lstat`、`_codeloop_pass_read_verdict`、`_LOOP_ID_PATH_CHARS`、`_BOOKKEEPING_DIRS`、`_ledger_rel_path` 都存在。我拿 Python 3.14 的 lzma 實際跑了邊界輸入。

### C1 S3 的記憶體條款照字面實作會測不過,而且上限沒有蓋住真正的記憶體風險
severity: major
blocking: 是
引句:「用 tracemalloc 量的配置尖峰應低於上限加兩塊再加 1 MiB」
- 重現:把上限設成 4 MiB,拿 `lzma.compress(b"\0"*64MiB, format=FORMAT_XZ, check=CHECK_CRC64, preset=6)` 的結果,照 spec 寫的方式解壓。解壓器每次吐 1 MiB、累積到單一 bytearray、超過上限就停。`tracemalloc.get_traced_memory()` 的尖峰是 14.04 MiB,門檻是 4+2+1=7 MiB,所以 S3 與預期值表那一列不可能過。
- 原因:preset 6 的字典是 8 MiB。liblzma 的解壓器緩衝走 raw malloc,tracemalloc 會算進去,尖峰裡有一個固定 8 MiB 的字典項,不隨上限縮放。實作者會被迫放寬門檻或換量法,等於條款自己證明不了它想證明的事。
- 更要緊的是字典項不受 512 MiB 上限管。我造了一個 64 位元組的 `.xz`:LZMA2 的 `dict_size` 設成 256 MiB,解壓 5 個位元組的內容,尖峰就是 256.07 MiB。標頭宣告 1.5 GiB 就會配置 1.5 GiB。spec 的資安①只講輸出炸彈,沒講字典炸彈。
- 驗證過的修法:`LZMADecompressor(format=FORMAT_XZ, memlimit=…)` 可用。`memlimit=32<<20` 時同一份檔丟 `LZMAError: Memory usage limit exceeded`,正好落進「解壓器丟的錯誤→讀不到」那條。
- 預期:共用解壓要指定 memlimit(例如 64 MiB,足以涵蓋 preset 6 到 9)。S3 的 tracemalloc 條款要把字典項算進去,或改量累積的 bytearray 長度。

### C2 `_disposal_security_step` 改用已讀位元組,沒寫解碼寬容度與保留方式
severity: minor
blocking: 否
引句:「改成快照那一鍵用 `_prov_read`、留下位元組,取檔名用這一份,不再直接讀檔」
- 現況:`scripts/lumos:41448` 是 `read_text(encoding="utf-8", errors="replace")`,`scripts/lumos:41405` 的判定輪那一處也是。
- 風險一:`_prov_read` 回的是 bytearray。實作者照慣用寫法 `raw.decode("utf-8")` 會讓含非 UTF-8 位元組的快照(二進位 diff、Latin-1 內容)丟 UnicodeDecodeError(ValueError 子類)。這段原本只接 OSError,處置閘會直接崩。spec 要明寫 `errors="replace"`,跟現況一致。
- 風險二:「留下位元組」若放進 `good` 清單,每個資安席帳列的快照會同時留在記憶體。多輪都有資安席時是巢狀快照的總和。應該每筆解碼完取出檔名集合就丟掉位元組,不跨列保留。
- 預期:輸入是含 `\xff` 的 patch → 取檔名成功、不丟例外。

### C3 判定輪排除只認現行 verdict.json,封存的 `verdict-<時間>.json` 回放會誤報漂移
severity: minor
blocking: 否
引句:「但判定輪的快照已由壓縮指令拒絕(見〈做法〉「壓縮指令」),所以這一處讀到的永遠是原檔,不需要後援」
- 重凍時舊判定檔會歸檔成 `verdict-<時間>.json`(`scripts/lumos:1276` 一帶),目錄裡已有這類檔(例如 `verdict-2026-10-20-010658.json`)。它的判定輪是舊的第 N 輪。
- 重凍後第 N 輪快照不再是現行判定輪,壓縮指令允許壓它。之後手動 `loop replay --golden verdict-<時間>.json` 會走到 `_disposal_security_step` 判定輪那一處的直接讀檔(`scripts/lumos:41405`),原檔已不在,得到「判定輪的凍結 patch 讀不到」,報成邏輯漂移。
- 「永遠是原檔」的宣稱只對現行 verdict.json 和每週回放成立(每週回放只掃 `verdict.json`)。要嘛寫明封存判定檔不保證可回放,要嘛壓縮指令也掃封存判定檔的判定輪。

### C4 `_prov_read` 的「原檔不存在」判斷,在 prov_path 會 resolve 的呼叫端和 S4 衝突
severity: minor
blocking: 否
引句:「原檔在就只讀原檔、壓縮檔一律不看」
- `_nogo_snapshot_rows` 傳進去的 prov_path 是 `_under_root(root, v).resolve()`(`scripts/lumos:17772`),符號連結在進入 `_prov_read` 之前就被解開。
- 帳上路徑 `p` 是指向不存在目標 `t` 的斷鏈時,resolve 後 `lexists(t)` 為假,後援會去讀 `t.xz`,而不是 `p.xz`。S4 說斷掉的符號連結不退到壓縮檔,在這個呼叫端不成立。
- 影響面小,因為 spec 說輕量審不會遇到壓縮檔。但 `<p>.xz` 要由「帳上路徑」還是「prov_path 回傳值」衍生,得寫清楚。

### C5 帳列路徑含 NUL、`<p>.xz` 是資料夾或讀不了,讀側沒有寫進例外分類
severity: minor
blocking: 否
引句:「解壓器丟的錯誤,一律回讀不到、不丟例外」
- `os.path.lexists("a\0b")` 回 False,不丟 ValueError,實測確認。手改帳含 NUL 的路徑在新判斷下會被當成「原檔不存在」,轉去開 `<p>.xz`,這時才丟 ValueError。
- `<p>.xz` 是資料夾、沒有讀權限時,`open` 丟 IsADirectoryError 或 PermissionError(OSError)。共用解壓的例外清單只列了解壓器的錯誤。
- 要寫明「開檔與讀取的 OSError、ValueError 都包進 unreadable」。現在 `_prov_read` 的 `except (OSError, ValueError)` 只包原檔那一次讀,新增的壓縮檔讀取要放進同一個 try。

### C6 回退腳本的 `.restore-tmp` 殘檔不在 `.gitignore`,重跑會卡死
severity: minor
blocking: 否
引句:「tmp = dst + ".restore-tmp"」
- 腳本中斷(例如磁碟滿)後 `<p>.restore-tmp` 會留在卷證資料夾。再跑一次時 `open(tmp, "xb")` 丟 FileExistsError,而且 `*.tmp-wlf` 規則涵蓋不到這個副檔名,`git add governance` 會把它帶進提交。
- 預期:回退段要寫「先確認並刪除殘留的 restore-tmp」,或改成可重入。

### C7 寫完 `.xz` 到刪原檔之間沒有 fsync,斷電會兩份都丟
severity: minor
blocking: 否
引句:「兩次都過才刪原檔」
- `_write_bytes_atomic` 只做寫入、`os.replace`,沒有 fsync 檔案或資料夾(`scripts/lumos:35041`)。從磁碟讀回的驗證其實讀的是頁面快取。
- 斷電或核心當掉時,刪原檔的中繼資料可能先落盤、`.xz` 的資料區塊沒落盤,留下 0 位元組的 `.xz`、原檔又沒了。spec 的中斷殘檔那段只處理了「暫存檔殘留」。
- 緩解:若原檔已提交過,可從版控取回,但 spec 自己要求壓縮後壓掉暫時提交。要嘛刪原檔前對 `.xz` 做 fsync,要嘛在不可逆那一條寫明這個風險。

### C8 「秘密掃描本來就排除卷證資料夾」我查不到出處
severity: minor
blocking: 否
引句:「秘密掃描本來就排除卷證資料夾,卷證快照裡的程式差異也在分支的程式碼裡被掃過」
- 在 `scripts/lumos` 搜 `review-reports` 搭配 secret、掃描、exclude,沒有找到對應的排除設定。`_BOOKKEEPING_DIRS` 是另一回事,管的是審查豁免與 `pitfalls`。
- ⚠ 交編排者:這句如果有出處(CI 設定、外部掃描器設定),要寫進〈依據來源〉;沒有的話,資安②的理由要改寫。

### C9 其餘小項:兩處 spec 沒定義的字面輸入
severity: minor
blocking: 否
引句:「引用它的帳列(四個路徑欄任一)全部要帶輪次,有不帶輪次的舊式帳列就拒絕」
- 規格閘留痕(kind 為 spec-gate)與結局帳沒有輪次。「引用它的帳列」是先過 `_loop_review_row` 篩,還是用全帳,spec 沒說。照全帳字面實作,任何被規格閘留痕引用的路徑都被拒。
- 帳列只用 `spec_path` 引用、沒有 `snapshot_sha256` 時(`result_sha256` 才是 spec 的指紋),「等於每筆引用它的帳列記的 snapshot_sha256」會比到 None 而拒絕。結果偏保守,但訊息會講成「指紋不符」,實際是帳列欄位不同。

### 各節與鏡頭答覆

- 〈名詞〉〈現況〉〈範圍〉〈不做〉:已讀,無新發現。「讀舊輪快照只有兩處」的宣稱,我找到的直接讀取點只有 `scripts/lumos:41405` 與 `scripts/lumos:41448`,吻合。
- 引用的函式與常數:全數存在,沒有壞交叉引用。〈依據來源〉的 `[[...]]` 連結我沒逐一驗,只核對了程式碼面。
- 技能文件排除寫法:已實測。在子資料夾執行 `git diff main..HEAD -U10 -- ':/' ':(top,exclude)governance/review-reports/'`,只剩 `scripts/a.py`;`--name-only` 與 `--summary` 能抓到 `100755` 的可執行檔。無發現。
- 壓縮指令的位置、連結、符號連結、`.xz` 結尾、同路徑多帳列指紋不同的拒絕條件:已讀,條款與預期值一致。
- 極端輸入實測(用上限 1 MiB 的縮小版跑,回傳值依序是長度、over、extra、trunc):
  - 0 位元組的 `.xz` 輸入判截斷。
  - 內容為空的合法 xz(32 位元組)解出 0 位元組。
  - 內容恰等於上限讀得完,上限加一判超限。
  - 後接四個零位元組、後接垃圾、第二個串流,都落在 `unused_data` 或剩餘輸入,判多餘資料。
  - 舊式 .lzma 改名 `.xz` 的結果,我沒有另外造檔實跑。
  - 這幾項與 S3、S14 的預期一致。

風險類逐類:
- 效能與資源:C1(字典項不受上限管)、C2(多列位元組同時留存)。檔案控制代碼走 with 開檔,spec 已寫。
- 回退:C6。壓到一半中斷的暫存檔,`.gitignore` 與 `lsof` 的處理已寫明。
- 不可逆:C7。
- 相容:舊版工具讀新卷證的升級順序已寫(〈相容〉②)。C3 是封存判定檔的回放相容缺口。每週回放只掃現行 `verdict.json`,不受影響。
- 資安:C1(字典炸彈)、C8。符號連結與路徑逃逸的處理,我實測 `normpath` 後逐段 lstat 的邏輯與現有 `_spec_freeze_out_path` 一致,無新洞。
- 金流與對外送出:同意 spec 的排除,無新增。

總結:最高等級 major,blocking 共 1 條(C1),其餘 8 條為 minor。
