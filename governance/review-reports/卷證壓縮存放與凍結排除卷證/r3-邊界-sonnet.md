severity: major

先講結論:極端輸入這一面,讀側解壓的行為都照 spec 寫的走,沒問題。有問題的是「凍結前人工檢查」,它會漏掉一種檔,算 major。我用 Python 的 lzma 模組和一個臨時 git repo 實際跑過,臨時目錄已刪。

### C1 凍結前檢查的 `--summary` 看不到「模式沒變、內容改了」的既有 100755 或 120000 檔
severity: major
blocking: 是
引句:「看卷證資料夾裡這次新增或改了模式的檔」
- spec 要靠 `git diff --summary` 抓「模式不是 100644」的檔。但 `--summary` 只印新建檔(create mode)和模式變動(mode change)。
- 我在臨時 repo 做了一個實驗,從子資料夾執行,輸入如下:
  - 基底提交裡,卷證資料夾有一支既有的 100755 檔 `run.sh`,另有一個符號連結 `lnk`。
  - 下一個提交把 `run.sh` 追加一行內容,把 `lnk` 改指別處,另新增一般檔 `n.txt`。
- `--summary` 輸出只有 `create mode 100644 …/n.txt`。`run.sh` 和 `lnk` 完全沒出現。
- `--name-only` 會列出它們,但 spec 對名單只比副檔名。`lnk` 沒有副檔名,所以人工步驟照樣放行。
- `--raw` 會印出 `:100755 100755 … M` 和 `:120000 120000 … M`,看得到模式。
- 照字面做,「改了內容的既有可執行檔或符號連結」會被排除出凍結快照,沒人審,也沒被叫停。這正是實務隱患資安⑤宣稱已把關的情形。
- 修法:改用 `--raw` 或 `--name-status` 看每支檔的新舊模式,而不是 `--summary`。

### C2 副檔名比對大小寫敏感,清單也不含常見腳本副檔名
severity: minor
blocking: 否
引句:「副檔名在既有程式檔清單 `_NODEHOME_CODE_EXTS`」
- 判法在 `scripts/lumos:54195-54199`,docstring 明寫「大小寫敏感、看最後一個點之後」。
- 清單(`scripts/lumos:53972`)只有 `.sh`、`.py` 等,沒有 `.bat`、`.cmd`、`.rb`、`.zsh`。
- 輸入 `X.PY` 或 `x.Sh` 這種 100644 檔,預期被叫停,實際放行。
- 這是借用既有清單的取捨。至少該在 spec 裡寫明這個邊界,或比對前先轉小寫。

### C3 回放 ② 「解不出來的列直接略過」沒寫 rows 元素不是字串的情形
severity: minor
blocking: 否
引句:「rows 在這一步解不出來的列直接略過、不另判紅」
- `json.loads(None)` 或 `json.loads(5)` 丟的是 TypeError,不是 ValueError。
- 現行 ③(`scripts/lumos:1514-1519`)只接 ValueError,所以 golden 的 `rows` 含 `null` 時本來就會崩。
- 如果新增的 ② 照抄 `except ValueError`,輸入 `rows:[null]` 會直接丟 traceback,而不是判紅。
- 建議 spec 寫明「型別不對也略過」,並讓 S8 多一列這種輸入。

### C4 fsync 的落盤保證在 Windows 和 macOS 上不成立
severity: minor
blocking: 否
引句:「再開所在資料夾做 `os.fsync`」
- `scripts/lumos` 有 `_IS_WIN` 和 Windows 安裝流程,工具支援 Windows。Windows 上開資料夾做 fsync 會失敗,而 spec 規定失敗就刪掉剛寫的 `.xz` 並回 rc1,壓縮指令在 Windows 上永遠壓不成。
- macOS 上 `os.fsync` 不等於寫到碟片,要 `fcntl.F_FULLFSYNC`。這是開發機平台,spec 引用的「撐過斷電」在這裡只是部分成立。
- 這兩點我只讀了程式碼,沒在 Windows 上實跑,請編排者判斷要不要在 spec 寫明平台範圍,或讓資料夾 fsync 失敗只提醒、不當失敗。

### C5 記憶體尖峰的式子不是上界
severity: minor
blocking: 否
引句:「用 tracemalloc 量的配置尖峰應低於記憶體上限加輸出上限加兩塊再加 1 MiB」
- 我用 `bytearray +=` 累積,每次 1 MiB,在 512 MiB 輸出上限下實測:tracemalloc 尖峰 585 MiB,解碼器字典只有 preset 6 的 8 MiB。
- bytearray 過度配置約 12.5%,所以真實上限情形下,式子 64+512+2 = 578 MiB 會被超過。
- S3 把輸出上限調成 4 MiB 去量,看不出這個比例誤差。這只影響〈資源〉那段的數字準確度,不影響行為,所以是 minor。

### 已讀無發現
我實際跑過的極端輸入,行為都符合 spec:

| 輸入 | 結果 |
|---|---|
| 0 位元組的檔 | 判截斷,讀不到 |
| xz 容器裝空內容 | 解出 0 位元組 |
| 剛好等於上限 | 讀得到 |
| 上限加一 | 讀不到 |
| 上限是 1 MiB 的倍數 | 邊界正確 |
| 檔尾多一個位元組 | 判多餘資料 |
| 檔尾四位元組補零 | 判多餘資料 |
| 兩個串流串接 | 判多餘資料 |
| 多餘資料剛好接在 64 KiB 邊界之後 | 判多餘資料 |
| `.lzma` 改名成 `.xz` | 丟 LZMAError |
| 檔尾被砍掉 | 判截斷 |
| 60 位元組、宣告 256 MiB 字典 | memlimit 64 MiB 下丟「Memory usage limit exceeded」 |
| 同一個檔不設 memlimit | 配置尖峰 256 MiB,與 spec 一致 |
| 1 GiB 全零 | 受輸出上限擋住 |
| 檢查碼設成 none 的 xz | 仍能解,指紋照驗,不影響 |

- preset 7 與 8 在 64 MiB 下仍可讀,preset 9 被拒,與 spec 的說法一致。
- 路徑含 NUL 時,`os.path.lexists` 回 False,`Path.read_bytes` 丟 ValueError,兩條都落在「讀不到、不丟例外」,與 S4 一致。
- 空字串路徑不丟例外。
- 逐節已讀:〈現況〉、〈範圍〉、〈不做〉、〈做法〉、〈條款〉S1–S19、預期值表、〈實務隱患〉、〈回退〉、〈要人裁〉、〈審計修正紀錄〉、〈依據來源〉,除 C1–C5 外無發現。
- 內部交叉引用(〈做法〉各節點名、技能文件第二與第四點、REVISIT、S1–S19 與預期值表)都找得到目標。
- 查證過的函式、常數都存在:`_canary_ledger_scan`、`_spec_freeze_out_path`、`_repo_walk_lstat`、`_write_refusal_reason`、`_LOOP_ID_PATH_CHARS`、`_NODEHOME_CODE_EXTS`、`_out_clean`、`_ledger_rel_path`、`_vault_repo_root`、`_retro_read_bytes`、`_repo_path_unsafe`、`_CANARY_SCOPE_SOFT_CAP_LINES`、`_BOOKKEEPING_DIRS`、`_loop_review_row`、`_disposal_round_groups`、`_codeloop_pass_read_verdict`、`_replay_git_blob`、`_gated_seat_rows`。
- 標「新增」的 `_snapshot_read`、`_EVIDENCE_XZ_*`、`_CANARY_EVIDENCE_SOFT_CAP_BYTES` 在 repo 裡確實還沒有。
- 現況描述也對得上:`_write_bytes_atomic` 的暫存檔名與沒有 fsync、`.gitignore` 沒有 `*.tmp-wlf`、`_retro_read_bytes` 預設 256 KB、資安席一步兩處直接 `read_text`。
- 另外查過 `':/' ':(top,exclude)governance/review-reports/'`:在子資料夾執行,快照只剩 `a.py` 的差異,中文與空白檔名都排除正確。

### 圖譜鏡頭
附上的固定席逐條判斷如下。

| 節點 | 判斷 | 理由 |
|---|---|---|
| 測試假綠形態(★INVARIANT★,還原翻紅釘要配前置斷言) | 不影響 | S3 要求「沒有上限保護時尖峰至少是門檻兩倍」,這就是前置斷言 |
| lumos-cli-read(★INVARIANT★,search 不排除 stale) | 不影響 | 這份設計不碰 search 的濾網 |
| loop-convergence-recording(★RISK★) | 不影響 | 帳格式不變,處置閘判定逐字相同(S5) |
| autonomous-iteration-loop(★RISK★) | 不影響 | 只有每週回放那條要注意,它用 repo 內的 `scripts/lumos`;舊版安裝版讀不到壓縮檔,這點〈相容〉② 已寫 |
| convergence-evidence-gate(★RISK★) | 不影響 | 本設計只改讀卷證的方式,不改閘的合取條件 |
| reversibility-governance-ledger(★RISK★) | 不影響 | 同上,不改既有的 INVARIANT 與 DEBT 家族 |
| 凍結接受非綠判定(Issue) | 不影響 | 本設計沒改「rc1 也能凍」的行為,重凍後 `code-loop pass` 照舊要求判定 rc0 |
| pitfalls-code-loop(整份) | 不影響 | 我只對照了摘要行,沒讀完整個節點 |

固定席的上述判斷我只抽讀摘要行,沒有讀完這些節點的全文。

### 實務隱患逐類
- 效能:最壞約 1.5 秒解 512 MiB(實測),沒問題。
- 資源:解壓邏輯有確定釋放,風險只在 C5 的數字準確度。
- 回退:`.restore-tmp` 先刪再來,可重入,沒問題。
- 不可逆:刪原檔前的流程見 C4。
- 相容:新版讀舊卷證不變,舊版讀新卷證判「讀不到」,〈相容〉已寫。
- 資安、守衛面:有風險,見 C1。

severity: major
blocking 1 條(C1),minor 4 條(C2、C3、C4、C5)。
