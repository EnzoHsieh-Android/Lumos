severity: major

我審了第 2 輪修補差異,也讀了完整的程式改動。有兩條 major 和兩條 minor。我另外用真的 gitleaks 8.30.1 在臨時 repo 裡重現了 C1。

### C1 補掃遇到超過讀取上限的檔,無聲略過並回「乾淨」
severity: major
blocking: 是
引句:「讀檔讀不到(太大)的那幾支不補。」
file: `scripts/lumos:59520`(`_ss_multiline` 的 `cands` 篩選條件 `blobs["got"].get(o) is not None`)
重現:
- 臨時 repo 裡有一支 `big.pem`,約 2.4MB,超過 `_VAULT_SAFE_FILE_MAX`(2MB)。
- 某筆提交只把檔裡 PEM 私鑰的中間換成另一把真的私鑰,頭尾兩行沒動。
- 對這筆提交跑 `python3.14 scripts/lumos secret-scan --diff <舊>..HEAD --push-remote origin --pushed-ref refs/heads/x`,輸出是「秘密掃描:乾淨——這次要推的 1 筆提交」,離開碼 0。而且沒有任何提醒。
- 對照組:同樣的操作,檔縮到約 1.8MB,同一指令回「擋下:… 1 筆命中」。
- 同一種情況下,UTF-16 與含 NUL 的檔現在會被點名,這一種卻完全不講。
- 讀檔總量 64MB 的上限也一樣:輪到後面的檔讀不到,就整支不補掃,也沒有提示。

歸因:有證據的原有漏查。
- 修前版本(`e54b2e80b`)跑同一組輸入也是「乾淨」,因為當時完全沒有補掃。
- 修後(`9d55dc7bf`)只補到 2MB 以內的檔。
- 計劃的「多行秘密的補掃有上限」那條寫的是文件裡的限制。畫面上沒有講,跟這道閘「證明不了掃完就講沒掃」的原則衝突。

出路:跟 UTF-16、含 NUL 一樣,對「改到、但補掃讀不到內容」的檔印一行提醒;或者把它算成沒掃。

### C2 補掃那次叫工具的記憶體上限沒有測試守著
severity: major
blocking: 是
引句:「rc, _out, err_path = _ss_spawn_wait(argv, tmp, "ml", deadline - time.monotonic(), env_edit, rss=True)」
file: `scripts/test_lumos.py:186933`(`t_secret_scan_tool_memory_cap` 只有提交模式那一條路)
重現:
- 在一份 `9d55dc7bf` 的複本裡,把這行的 `, rss=True` 拿掉。
- 跑 `python3.14 scripts/test_lumos.py -k secret_scan_tool_memory_cap`,結果 3 passed, 0 failed。
- 跑 `-k secret_scan_multiline`,結果 12 passed, 0 failed。
- 也就是補掃那一次的 2GB 記憶體守衛被拿掉,測試全綠。這個守衛正是修補要補的(r1 r3)。
- 提交模式那條(`scan` 那行)的守衛有測試。

歸因:有證據的修復回歸。補掃與它的記憶體守衛都是這次修補新加的,修前版本沒有。

### C3 追蹤分支多的 repo 可能讓叫工具的參數超過長度上限
severity: minor
blocking: 否
引句:「rest = _ss_remote_shas(repo_root, remote, listed, deadline) + extra」
file: `scripts/lumos:59310` 附近(`_ss_scope` 信任遠端追蹤分支時的 `rest`)
- 修前用固定一個字串的 `--remotes=<名>`。修後把這個遠端每條追蹤分支指到的提交都展開成參數,放進 `git rev-list`,也放進交給 gitleaks 的 `--log-opts`。
- 這是單一一個參數,每個提交編號約 41 個字元。Linux 上單一參數上限是 128KB,約 3000 個不同提交就會超過,gitleaks 開不起來,結果是「工具開不起來」,block 模式會擋推送。
- 未能重現:這台是 macOS,總長度上限大約 1MB,我沒造到那個量。
- 歸因:未判定。修前沒有這個行為,但我沒在 Linux 上跑兩版。

### C4 含 NUL 的提醒會被圖片等二進位檔天天觸發
severity: minor
blocking: 否
引句:「含 NUL 位元組(二進位檔,或不帶記號的 UTF-16)」
file: `scripts/lumos:59680` 附近(`_ss_files_line(nul, …)`)
- 任何推送只要改到一支 png 或其他含 NUL 的二進位檔,「乾淨」和「命中」兩條路徑都會多印一行「秘密掃描看不到裡面的字」。
- 沒有任何擋下的決定跟著它,只是每次推送都有這一行,時間久了看的人會習慣性略過,真正要看的提醒也會被忽略。
- 我沒有量噪音比例。
- 歸因:修復新加的行為。

### 三問的回答
1. **原問題的修復效果**
   - 我用 `t_secret_scan_remote_name_with_slash`、`merge_commits_said`、`pem_single_line`、`nul_file`、`push_excludes_remote_commits` 這幾條測試,在 `9d55dc7bf` 的複本上跑,全綠。
   - 用真的 gitleaks 驗證:1.8MB 檔「只換私鑰本體」被擋。
   - `_gate_event_or_warn` 不再被包例外:我把兩本治理帳的路徑換成目錄,記帳失敗只印「telemetry-write-failed」,判定與離開碼不變,沒有 traceback。
2. **修補處的正常、錯誤與相鄰路徑**
   - 一般檔的提交模式命中照舊。
   - 補掃的錯誤路徑(離開碼不是 0 或 7、輸出有錯誤行、檔名對不回去)都走 `_SsNotScanned`。
   - 相鄰的缺口只有 C1 和 C2。
3. **新發現的修前與修後**
   - C1 修前、修後都回「乾淨」。
   - C2 修前沒有這個守衛;修後拿掉它測試照綠。

### 沒驗的範圍
- 沒在 Linux 驗 C3。
- 沒對上千個追蹤分支做效能量測。
- 沒量 `_ss_pem_extend` 在大量 BEGIN 行、都沒有 END 時的二次方成本,gitleaks 的規則要求有 END,我造不出這種輸入。
- `scripts/hooks/pre-push` 這輪修補沒有改動,我沒另外審。
- 計劃、筆記、技能文件的內文,我只對照了補掃與 budget 的敘述。

severity: major
