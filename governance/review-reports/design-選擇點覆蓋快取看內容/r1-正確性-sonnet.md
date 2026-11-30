severity: major

## C1 綠色基準整份跨時沿用,不只秒數;紅掉的測試會讓每個壞法都被判殺死
severity: major
blocking: 是(照計劃實作會多判殺死,而且計劃把風險講小了)
引句:「快取裡 `.base.json` 存的基準秒數(el)會跨提交沿用」

1. 計劃把跨提交沿用的範圍講成只有秒數 `el`。實際上 `_KillCovBase.cached` 取用快取時,會把整組基準 `(rc, tail, el, to, unsure)` 塞進 `c.baselines.setdefault(...)`,見 `scripts/lumos:29758`。`_choice_cov_base_read` 回的是 `(0, tail, el, False, False)`,見 `scripts/lumos:80618`。這表示「這支測試在乾淨樹上是綠的」這個結論也被沿用了,`unsure` 還被固定成 False。
2. 殺傷力流程拿這組基準判斷是否放行。`b_to or b_rc != 0` 才記 abort(baseline 非綠),見 `scripts/lumos:28660`。只要快取裡有舊的綠基準,這道檢查就不會再跑。
3. 舊設計下,資料夾以提交編號命名,基準最多活到同一個提交被重跑。新設計下,指紋只要不變,基準就沿用。`_choice_cov_prune` 只依個數清,沒有時間期限,所以可以沿用數天甚至數週。
4. 失敗情境:
   - 輸入:某支守的測試用 `LocalDate.now()`、依賴本機時區或依賴 JDK/Gradle 快取。上週量到綠,指紋存進快取。今天這支測試在乾淨樹上其實是紅的,指紋沒變。
   - 預期:乾淨樹上基準非綠,整組記 abort,不判殺死。
   - 照計劃:取用舊的綠基準,壞法套上去後測試本來就紅,每個壞法都被判 killed(多判殺死,守衛看起來比實際強)。
   - 計劃的〈實務隱患〉只講「多判存活」的方向,沒有涵蓋這一個方向。
5. 建議:
   - 只沿用覆蓋 `.exec`,基準每次重量(計劃自己量到基準只要 56 秒)。
   - 或者在 `.base.json` 加入存檔時間與環境指紋,過期或對不上就重量。
   - 至少把計劃第 5 點改成如實描述:沿用的是 rc 與 tail,不只秒數。

## C2 符號連結或子模組讓指紋算不出,整個快取關掉,連同一個提交重跑也不再沿用
severity: major
blocking: 是(快取永遠命中不了,比現況退步)
引句:「這次不沿用也不清快取」

1. 計劃〈做法〉1:排除路徑以外只要有一個非一般檔,`_choice_cov_key` 就回 `(None, 原因)`。接著〈做法〉2 讓 `_choice_cov_dir` 回 None,`_choice_prep_attach` 就傳 `cache=None`,見 `scripts/lumos:82391`。`_KillPrep._cache_path` 在 `cache is None` 時回 None,見 `scripts/lumos:29288`。結果是這個專案的逐測試覆蓋完全不續跑。
2. 現行的提交編號資料夾完全不看樹裡有沒有符號連結,所以這是退步。
   - 輸入:專案根目錄有 `AGENTS.md -> CLAUDE.md`、`.claude/skills/x -> ...` 這類符號連結,或有任何 gitlink。
   - 預期:同一個提交重跑照舊沿用快取,也就是不比現在差。
   - 照計劃:指紋 None,連同一個提交重跑 2259 秒也全部重量。
3. 這份計劃預設沒有符號連結,但沒有任何證據,也沒有測量實驗專案有沒有。
4. 不需要放棄。`git ls-tree -r` 對符號連結(blob 內容是連結目標字串)和 gitlink(子模組提交編號)都給出識別碼。只是 `_nodehome_list` 沒把它們填進 `oids`,只填了 `modes`,見 `scripts/lumos:50390`。可以改成:
   - 為指紋另外列一次樹,把 `(路徑, 模式, 編號)` 全部算進去。
   - 或者符號連結與子模組也用 `(路徑, 識別碼)` 算進指紋。
5. 附帶:`_nodehome_list` 預設 20 秒逾時。大樹列不出來也會同樣讓快取靜默失效,只印一行 stderr。

## C3 編譯結果會隨提交變、但樹內容沒變時,指紋相同卻覆蓋對不上類別,多判存活
severity: minor
blocking: 否(要求前提較窄,且有 `--cov-audit` 抽查兜底)
引句:「指紋涵蓋樹裡所有程式內容,樹內的改動不會發生」

1. 計劃〈實務隱患〉斷言樹內的改動不會讓覆蓋對不上類別。這句只有在「編出來的位元組只由樹內容決定」時才成立。
2. 反例:Android 專案常見 `versionName`、`versionCode` 或 `BuildConfig.GIT_SHA` 由 `git describe`、`rev-list --count` 算出,Kotlin 的 `const val` 會把它內嵌進使用它的類別。
   - 輸入:純文件提交,樹內容指紋不變,但提交計數與提交編號變了。
   - 結果:`BuildConfig` 與內嵌那個常數的類別位元組變了,JaCoCo 類別識別碼對不上舊 `.exec`。`ExecutionDataStore` 查不到,整支類別記成沒經過。分析腳本裡 `total>0 且 covered=0`,所以是「看見但沒經過」,判成 none,該類別裡的壞法直接記存活,不跑測試。
3. 影響面窄(只限這幾個類別),且 `--cov-audit` 會抽查。但計劃寫的「不會發生」是錯的,至少改成條件式的說明。

## C4 排除清單與簿記清單綁在一起,清單將來被加項目時快取指紋會無聲改變
severity: minor
blocking: 否
引句:「排除路徑沿用簿記清單」

1. `_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS` 的用途是「提交它不該讓代碼審留痕失效」,見 `scripts/lumos:42560`、`scripts/lumos:42581`。計劃拿它當「覆蓋不會變」的判準,兩者並不等價。
2. 之後有人為代碼審的理由加一個建置會讀的路徑進簿記清單,覆蓋快取就無聲地開始用過期覆蓋。現行簿記項目都在 `docs/`、`governance/` 底下,又被前綴規則涵蓋,所以現在無害。
3. 建議:
   - 指紋的排除清單自己開一個常數,不重用。
   - 加一支測試,斷言排除項沒有碰到平台根底下的路徑。

## C5 命中率比 S4 實測假設的低:根目錄文件與工作流程設定都會讓快取失效
severity: minor
blocking: 否(只多重量,不用錯覆蓋;計劃已知並接受)
引句:「其餘(正式程式、測試、資源含 `.md`、建置檔、`.lumos/config.json`)一律算進指紋」

1. 實測那一次只改了 `governance/review-reports/` 與 `docs/.governance-log.jsonl`,所以命中。真正的流程常常還會改:
   - 根目錄的 `README.md`
   - `.github/` 工作流程設定
   - `.lumos/config.json`,裡面還放了 `choice.skip_dirs` 這類跟覆蓋無關的設定
2. 這些都會讓快取整份失效。RETIRE-IF 的第一條(連續一個月 `cov_secs` 沒減半)會自己抓到,但設計階段至少該列為已知。

## C6 沿用路徑只有人工驗收,沒有自動測試守住端到端命中
severity: minor
blocking: 否
引句:「[S4] 當在實驗專案只提交審查卷證後重跑同一批壞法時」

1. S1 到 S3 只驗 `_choice_cov_key`、`_choice_cov_dir` 與 `_choice_cov_prune` 的函式輸出。真正決定「該量的有沒有量、該沿用的有沒有沿用」的是 `cmd_choice_kill` → `_choice_prep_attach` → `_KillCovBase.cached` 這條線。
2. 現有測試工具 `_ckc_repo`、`_ck_run` 的假專案可以做:提交一份 docs 後重跑,數覆蓋量測呼叫次數(`runlog`),斷言第二次為 0。沒有這一支,有人把 `_choice_prep_attach` 的 `cache=` 接錯,S1 到 S3 照綠。

## 已讀,無 finding
- **舊資料夾共存(prune)**:`t_choice_cov_prune_keep` 用 `aaaaaaa1` 這類 7 碼舊資料夾。新設計「保留這次那一份加最新的一份」與 `_CHOICE_COV_KEEP = 2` 一致。以提交編號命名的舊資料夾(40 碼)與新資料夾(24 碼)名稱不會撞,舊資料夾當一般舊資料夾清即可。
- **寫一半的快取檔**:`store` 用 `_write_bytes_atomic`。`.exec` 寫完、`.base.json` 沒寫的情形,`cached()` 會判基準為 None 並刪掉重量。`_choice_cov_exec_classes(data) is not None` 擋截斷檔。這部分沒有因跨提交沿用而新增風險。
- **cov_sha 與指紋的關係**:`_choice_cov_sha` 只取 `(守的測試雜湊, 壞法所在檔 blob, new_sha, INIT_VER)`,與快取資料夾名無關。計劃第 6 點說的「不改」成立。
- **at_sha 與 worktree 版本**:`cmd_choice_kill` 要求 at_sha 等於 HEAD 且工作目錄乾淨,殺傷力的 worktree 也從同一個 HEAD 建。指紋看的樹與實際編的樹同一版。
- **平台根不在本 repo**:`blob_of` 是 unknown,`_cache_path` 回 None,不會用到快取。
- **實驗**:沒有建任何複本,沒有可刪的暫存。

最嚴重:major
blocking 條數:2
