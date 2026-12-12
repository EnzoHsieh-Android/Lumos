severity: major

我從資源耗盡的立場審了這份差異。2 MiB、64 MiB 兩道上限、時間預算、訊號與例外時的清理都守得住。沒守住的有一個測試缺口,還有三個較小的資源問題。pitfalls 清單我沒跑。圖譜鏡頭因鏡頭計算超時,派工詞說不用補算。

### R1 工具記憶體上限(rss=True)沒有任何測試守著
severity: major
blocking: 是
引句:「rc, out_path, err_path = _ss_spawn_wait(argv, tmp, "breaking", limit, env_edit, rss=True, cwd=os.path.join(tmp, "cwd"))」

- 計劃寫了「記憶體輪詢上限 2 GB,超過收掉,算沒比到」。程式也接上了這個上限。
- 但 `scripts/test_lumos.py` 的 contract_diff 測試完全沒有檢查它。搜尋「rss」「RSS」「記憶體」「toolong」「nospawn」,在那一段測試裡都是 0 筆。
- 重現:在 `c9df9460` 的乾淨 clone 上,把 `_cd_one` 的 `rss=True` 改成 `rss=False`,再跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k contract_diff`。結果是 `314 passed, 0 failed`,全綠。
- 守衛本身是有效的。我用會一路吃記憶體的假 oasdiff 實測,輸出是 `api/s0.json:工具用的記憶體超過 2048MB,已停掉`,約 4 秒結束。
- 這是防止機器被撐爆的唯一守衛。改壞之後,惡意文件可以讓 oasdiff 吃光記憶體,而測試不會紅。
- 修法:補一條測試。讓假工具吃超過 `_SS_RSS_MAX`(測試裡把該常數調小),斷言結果是「沒比到」、含「記憶體超過」,而且程序已收掉。

### R2 問 oasdiff 版本的時間不算進推送共用預算
severity: minor
blocking: 否
引句:「rc, out_path, _err = _ss_spawn_wait([exe, "--version"], tmp, "version", _SS_VERSION_TIMEOUT, env_edit, cwd=os.path.join(tmp, "cwd"))」

- 每個有文件差異的 ref 都會各問一次版本。這一段發生在 `ctx["t_tool"]` 設定之前,所以記進狀態檔的已用秒數是 0。
- 重現:假 oasdiff 在 `--version` 時睡 100 秒,帶 `--push-remote origin --pushed-ref refs/heads/x --push-state st.json` 跑一次。耗時 12.1 秒,離開碼 3,`st.json` 內容是 `{"tips": [], "used": 0.0, "timed_out": false}`。
- 所以 N 個有文件差異的 ref 最壞要多等約 12N 秒,預算管不到。但結果是「沒檢查」、不擋,所以我只標 minor。

### R3 .lumos/config.json 讀進記憶體沒有大小上限
severity: minor
blocking: 否
引句:「st, raw = _residual_blob_at(repo_root, sha, _CD_CFG_REL, timeout=20)」

- 2 MiB 與 64 MiB 的上限只管 specs 文件,不管設定檔。最多 5 個版本(被推、舊值、主線候選)的設定檔都用 `git show` 整份讀進記憶體,再 strip、decode、`json.loads`。
- 重現:一個 400 MB 的 `.lumos/config.json`(`{"contract_diff":…, "pad":"aaaa…"}`),`lumos contract-diff --diff HEAD~1..HEAD` 的最大常駐記憶體是 2,169,552,896 位元組(約 2.2 GB),耗時 3.97 秒。
- 秘密掃描同樣的輸入是 1,952,186,368 位元組。這是沿用既有的 `_residual_blob_at` 的問題,不是這份差異獨有的。

### R4 specs 指到一個大目錄時,ls-tree 的結果沒有上限
severity: minor
blocking: 否
引句:「bi = _ls_tree_items(repo_root, base, spec=paths, timeout=each)」

- `_cd_spec_bad` 只看副檔名。`d0.yaml` 如果是個裡面有檔案的目錄,`ls-tree -r` 會把底下全部列進記憶體,`_cd_kind` 對每個路徑再掃一遍整份結果。
- 實測:50 個 `dN.yaml` 目錄各 10000 個檔(共 500001 筆),結果是 4.29 秒、最大常駐記憶體約 697 MB,結果是「沒比到 50 支文件」。
- 工作量隨「檔數 × 路徑數」成長。更大的規模我沒量到,⚠ 交編排者決定要不要補上限。

### 其餘逐項結論(判不影響的,各一句理由)

1. **2 MiB 與 64 MiB 上限**:守得住。
   - 50 支各約 1.8 MB 的文件,兩版都改:只讀 18 支,另外 32 支報「合計超過 64 MiB,這支沒讀」。
   - 這一輪的最大常駐記憶體約 680 MB,其中約 456 MB 是 lumos 自己啟動的基線(`gate: off` 空跑也是 456 MB)。
   - 所以讀文件這一段只多約 150 到 220 MB,沒有失控。
2. **時間預算**:管得住。
   - 假工具睡 300 秒,3 支文件各撞每支 20 秒的上限後,總共 62.8 秒,第三支報預算逾時。
   - 假工具在同一程序群組留下孫程序(`sleep 301`)時,逾時後沒有殘留。
   - 暫存資料夾在逾時、SIGTERM 兩條路徑都已刪(用自設的 `TMPDIR` 確認)。
   - 惡意文件:YAML 別名炸彈被 oasdiff 擋下(離開碼 102);40 層 `$ref` 指數展開約 2.8 秒內判乾淨。這兩個案例沒有失控。
3. **二次方工作**:git 子程序數是常數。gate 關掉是 6 次,3 支或 50 支文件都是 12 次。因為用的是 `cat-file --batch`,不隨文件數增加。
4. **訊號與例外路徑**:SIGTERM 之後印出「被中止」,工具程序與暫存都已收掉。其餘例外路徑靠 `finally` 清理,測試 `t_contract_diff_interrupt_cleans_up` 有覆蓋。
5. **推送前掛鉤的額外耗時**:沒開閘的專案,每個 ref 多叫一次 `lumos contract-diff`,實測約 2.2 到 2.6 秒,幾乎全是 lumos 腳本啟動的成本(秘密掃描單獨跑是 2.5 秒)。這是既有的結構,不是本次新增的缺陷,所以不標。
6. **CI 的 sha256**:`bbea2c3c…b4c5` 與官方 `checksums.txt` 裡 `oasdiff_1.43.0_linux_amd64.tar.gz` 的值一致。
7. **未實跑**:`LUMOS_SKIP_CONTRACT_DIFF`(依規定不帶 `LUMOS_SKIP_*` 實跑)。

我的實驗目錄 `/tmp/lumos-seat-work/code-csharp介面契約差異閘/資源-sonnet` 已用派工詞給的字面指令刪除。

最高等級:major
