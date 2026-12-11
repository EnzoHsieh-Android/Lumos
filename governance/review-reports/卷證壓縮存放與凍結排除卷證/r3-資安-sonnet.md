severity: minor

整份快照我都讀完了,下面這些都是文件精度或測試強度的問題。照字面實作不會做出會放行錯誤內容的守衛。

先把我實際對過的現況列出來。
- spec 引用的函式與常數都存在:`_prov_read`、`_prov_check`、`_replay_git_blob`、`_gated_seat_rows`、`_report_reader`、`_canary_ledger_scan`、`_disposal_round_groups`、`_loop_review_row`、`_spec_freeze_out_path`、`_repo_walk_lstat`、`_write_refusal_reason`、`_codeloop_pass_read_verdict`、`_retro_read_bytes`、`_NODEHOME_CODE_EXTS`、`_BOOKKEEPING_DIRS`、`_LOOP_ID_PATH_CHARS`、`_vault_repo_root`、`_ledger_rel_path`、`_out_clean`、`_CANARY_SCOPE_SOFT_CAP_LINES`。
- 讀 `snapshot_path` 的程式入口,我 grep 對過一遍,和〈現況〉列的相符,沒有漏網。
- 排除寫法我在臨時 repo 實測過:從子資料夾執行時 `-- ':/' ':(top,exclude)governance/review-reports/'` 排得對,中文檔名也沒被跳脫。

### C1 收尾順序第 ④ 步沒寫「新增 .xz 與刪原檔要一起進提交」
severity: minor
blocking: 否
引句:「④收尾順序第 3 步壓提交(把含原檔的本機暫時提交壓掉,不然歷史裡那個大 blob 照樣會被推)」
- 第 ② 步的暫時提交已含原檔,第 ③ 步壓縮才產生未追蹤的 `.xz`,並在工作樹刪原檔。
- 輸入:照字面做 `git reset --soft <merge-base>` 再 `git commit`。預期:提交帶 `.xz`、不帶原檔。實際:索引還留著原檔,`.xz` 沒進提交。
- 結果是 ⑥ 凍結被「`<p>.xz` 還沒 commit」擋下,或推送時被平台擋。
- 這會被擋下,不會悄悄放行,所以是 minor。
- 技能文件要寫明:壓提交時要把 `.xz` 與原檔的刪除一起暫存,用指名路徑的方式,不要用 `git add -A`。

### C2 S5、S8 的預期沒有「現場成立」的前置斷言
severity: minor
blocking: 否
引句:「兩次 `[disposal]` 各行與離開碼逐字相同、不丟例外」
- 這是附上的〈測試假綠形態〉INVARIANT 對應的洞。
- S5 比的是壓縮前後輸出相同。壓縮若沒真的發生,例如原檔沒被刪,或讀原檔而不是 `.xz`,兩次輸出照樣相同,測試仍綠。
- 把後援拿掉、改成永遠讀原檔,S5 也不會紅,因為原檔還在。
- 要補三個前置斷言:原檔不存在、`.xz` 存在、`_snapshot_read` 回「讀了壓縮檔」為真。
- S8、S19 的「回放不紅」也一樣要補。

### C3 `.gitignore` 加 `*.tmp-wlf` 後,本 repo 的中斷殘檔不再被任何東西提示
severity: minor
blocking: 否
引句:「消費專案的忽略行由 lumos 安裝流程管,這次不補:只有被強制砍掉才會留下暫存檔、`git status` 看得到、記帳時大檔提醒會唸」
- 「`git status` 看得到」只對沒加忽略行的消費專案成立。
- 本 repo 加了 `*.tmp-wlf` 之後,`git status` 看不到殘檔了。
- 記帳提醒只量「正在記的那份檔」,不掃資料夾。
- `_write_bytes_atomic` 也被筆記寫入共用,所以筆記寫入中斷的殘檔,以前在 `git status` 會冒出來,現在也被藏掉。
- 〈實務隱患〉沒有任何一條偵測殘檔的機制。
- 要補一條回頭檢查(例如 doctor 或 REVISIT 掃 `*.tmp-wlf`),或寫明接受這個代價。

### C4 升級順序漏了消費專案「複製進專案」的 lumos
severity: minor
blocking: 否
引句:「CI 與推送前的閘用 repo 內那支 scripts/lumos,不受安裝版影響」
- 在消費專案裡,repo 內那支 `scripts/lumos` 是 init 複製進去的舊版。
- 〈相容〉只寫了「合進主線、各機器跑安裝」,沒寫消費專案要先更新複製的那份。
- 輸入:在工具鏈裝新版,對消費專案壓卷證,而它的 CI 還用舊複製。預期:CI 過。實際:舊版只讀原檔,處置閘在 CI 讀不到,擋下。
- 這會被擋下,不會悄悄放行。
- 要在升級順序補「消費專案先更新複製的 lumos」,並讓壓縮指令對複製版落後的專案印一句提醒。

### C5 回退腳本用 `assert` 做完整性檢查,在 `-O` 或 `PYTHONOPTIMIZE` 下全部失效
severity: minor
blocking: 否
引句:「assert src.endswith(".xz") and not os.path.lexists(dst), "原檔位置已有東西,先確認"」
- 我用 `python3.14 -O` 實測,assert 被剝掉。
- 輸入:環境有 `PYTHONOPTIMIZE=1`。實際:「原檔位置已有東西」、指紋不符、超出輸出上限、不完整串流這幾道檢查全部消失。
- 腳本會照樣 `os.replace(tmp, dst)`,可能蓋掉已有的原檔。
- 改成 `if … : sys.exit(…)`。

### C6 讀側開 `.xz` 與原檔沿用 `read_bytes` / `open`,沒有用 repo 既有的 `_regular_own_fd`
severity: minor
blocking: 否
引句:「`.xz` 本身是符號連結時讀側照讀,內容仍要過帳上指紋,沒有新的洩漏面」
- 沒有洩漏面這句成立:內容要過指紋。
- 但 `<p>.xz` 若是指向 FIFO 或 `/dev/*` 的符號連結,`open` 會阻塞,處置閘或回放就卡住。
- `scripts/lumos:1658` 的 `_regular_own_fd` 用 `O_NONBLOCK` 與開檔後判一般檔來避開這種卡住。
- 原檔的 `Path.read_bytes` 本來就有同樣性質,所以不算新增。
- 照 repo 單人 AI 依序操作的威脅模型是放行等級,只提醒。

### C7 帳上比對沒處理中文迴圈編號的 NFC / NFD
severity: minor
blocking: 否
引句:「片段用 `/` 接成相對路徑,跟帳上字串直接比」
- 本 repo 的迴圈編號常是中文,例如這份計劃自己。
- 圖譜已有 `_drift_c4_dir_key`(NFC 加 casefold)承認 macOS 可能 NFC / NFD 不一致。
- 輸入:使用者給的路徑片段是 NFD,帳上是 NFC。預期:認得是同一份。實際:字串不等,判「沒被記成快照」,誤拒。
- 反方向,同一檔在帳上以不同拼法被另一輪引用時,「最新一輪引用」那條會漏判。
- 比對前雙方都做 `nfc()`。

### C8 解壓後再解碼成文字的記憶體估算只算了 124 MB 那份
severity: minor
blocking: 否
引句:「124 MB 那份位元組加文字最壞約 620 MB」
- 輸出上限是 512 MiB,同公式最壞約 2.5 GiB(位元組 512 MiB 加文字最多四倍)。
- 資安席一步會對判定輪之外每筆資安席帳列解碼。
- 上限內合法的大快照可能讓處置閘吃到 GB 級記憶體。
- 〈資源〉要照上限算一次並寫明,或把輸出上限降到真實需要的量級(例如 256 MiB)。

### C9 凍結前人工檢查蓋不到「改既有可執行檔內容」與「閘讀的 JSON」
severity: minor
blocking: 否
引句:「其中副檔名在既有程式檔清單 `_NODEHOME_CODE_EXTS`(scripts/lumos 裡「改程式要動圖譜」那道閘用的清單)裡、或 `--summary` 印的模式不是 100644」
- `--summary` 只印新增檔與改模式的檔,不印「既有 100755 檔只改內容」。
- 輸入:改既有 `evil.sh.txt`(100755),副檔名不在清單。預期:停下。實際:兩條指令都不報。
- 排除整個資料夾後,`cap-retro.json`、`rN-fix.json`、`rN-dispatch*.json` 這幾種閘會讀的檔,被改了也不再送審。
- 在單人模型下是範圍裁量,但〈要人裁〉只列了「程式副檔名與模式」,沒提這兩種。

### C10 「只會更嚴」那句漏了 `fails` 由可省略變必填
severity: minor
blocking: 否
引句:「`code-loop pass` 讀判定檔改叫共用輔助,合法定義多驗 rows 是字串清單,只會更嚴」
- 現行 `scripts/lumos:79841` 對 `fails` 用 `res.get("fails", [])`,可以省略。
- spec 的合法定義要求「verdict.fails 是清單」。
- 方向確實更嚴,但除了 rows,`fails` 也多了一條。

### C11 壓縮指令的 I/O 應明寫「一律用驗證過的正規化路徑」
severity: minor
blocking: 否
引句:「路徑照字面接上執行目錄,用 `spec-freeze --out` 同一支 `_spec_freeze_out_path` 判位置」
- `_spec_freeze_out_path` 用 `os.path.normpath` 做字面折疊,`a/link/../b` 會折成 `a/b`。
- 若實作拿使用者原字串去開檔,實際走到的檔會是 `link` 之外的另一個檔,和檢查的不是同一個。
- 要寫明後續所有開檔、`lexists`、`_write_refusal_reason` 與刪除,都只用它回傳的那條路徑。

### 逐節與固定席

已讀、無發現的節:
- 名詞、現況、範圍、不做。
- 做法的共用讀法、快照純讀、`_prov_read`、讀側入口、凍結判定、壓縮指令(位置、讀帳、判定檔、指紋、順序、離開碼)、記帳提醒、技能文件。
- 條款 S1 到 S19(C2 除外)、預期值表、依據來源、審計修正紀錄、要人裁。

三個攻擊者角度的結論:
- **完整性守衛(一)**:原檔與 `.xz` 並存時,快照純讀與回放都只讀原檔,並用帳上指紋(回放用 golden 的指紋)驗,沒有繞過路徑。
- **資源與越界(二)**:輸出上限邊解邊數,記憶體上限在配置前拒絕。壓縮與寫檔的位置限在 repo 根以下的卷證資料夾,逐段 lstat 不收符號連結。
- **照平常操作意外走過的守衛(三)**:壓了沒提交就凍結,會被 `_replay_git_blob` 擋。寫入順序是記憶體驗、原子寫入、fsync、讀回驗、才刪原檔,中途中斷不會只剩半份。

附上的固定席:
- 〈測試假綠形態〉INVARIANT:不影響守衛行為,但 S5、S8 有前置斷言缺口,見 C2。
- 〈lumos-cli-read〉INVARIANT(search 預設排除 superseded):不影響,這份設計不碰 search 與 superseded 濾網。
- loop-convergence-recording、autonomous-iteration-loop、reversibility-governance-ledger、convergence-evidence-gate:這四篇節點的 RISK 行我在目錄裡沒 grep 到內文,判不出牽連。
  - 理由是這份設計不改帳格式、不新增跳過閘的旗標,也不動 `replay_weekly.py`。
  - 它只讀 `*/verdict.json`,每週補凍的 `--freeze` 會自己處理 `.xz`。
  - 這部分標 ⚠ 交編排者看節點全文確認。
- Issues/凍結接受非綠判定:這份設計不影響。收尾順序第 ② 步的重凍會把 rc1 的判定寫成標準答案,但第 ⑥ 步會再凍一次覆蓋。

### 實務隱患逐類
- **效能**:解壓與解碼是一次性。處置閘讀舊輪資安席快照時,上限內的最壞記憶體見 C8。
- **資源**:`with` 開檔例外時會關,暫存檔由 `_write_bytes_atomic` 清。殘檔不可見的問題見 C3。
- **回退**:腳本可重入。C5 是 `assert` 的問題。
- **不可逆(刪原檔)**:前置檢查與落盤順序足夠。macOS 上 `os.fsync` 不保證寫到媒體,spec 的「斷電時不會只剩一份空的壓縮檔」嚴格說只對有 `F_FULLFSYNC` 的情形成立。我沒能確認 Python 3.14 在 macOS 上的實際行為,標 ⚠。
- **相容**:舊版讀新卷證會被擋下,方向正確。消費專案的複製版見 C4。
- **碰到的風險類**:守衛面、不可逆、資安(解壓炸彈、符號連結、秘密掃描不透明)、相容、資源。秘密掃描不透明已列在〈要人裁〉。主線沒有內建秘密掃描這點我查證屬實。

我交回的最高等級是 minor,共 11 條,blocking 0 條。
