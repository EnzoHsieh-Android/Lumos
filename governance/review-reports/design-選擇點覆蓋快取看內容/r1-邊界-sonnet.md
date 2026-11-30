severity: major

## B1 排除路徑以外只要有一個符號連結,整個快取就停用,比現在還差
severity: major
blocking: 是(照計劃字面實作,快取會永遠命中不了,比現狀退步)
引句:「排除路徑以外有非一般檔 → (None, 「有符號連結或子模組,指紋算不出」),這次不沿用也不清快取。」

1. 輸入:被讀版本的樹在排除路徑之外有任一個符號連結。常見例子是根目錄的 `CLAUDE.md -> AGENTS.md`、`gradle.properties` 的連結,或模組之間共用資源的連結。
2. 預期:快取照樣能用。現在用提交編號當資料夾名,這類專案可以續跑。
3. 照計劃會得到:`_choice_cov_key` 回 None,`_choice_cov_dir` 印警告並回 None,`_KillPrep` 的 `cache=None`,每次都整份重量。實驗專案如果樹裡有一個連結,批 4b 那 2259 秒就一秒也省不到,S4 驗收也會失敗。
4. 實測:我在複本建了一個含 `CLAUDE.md` 連結的 repo,呼叫 `_choice_tree_oids(rr, "HEAD")`。回傳的 oids 裡沒有連結那一筆,路徑清單裡有,所以計劃做法 1 的判法會把它當成非一般檔。
5. 這不是「少見輸入」。計劃只擋了 `docs/`、`governance/`、`.lumos/` 底下的連結,其他位置的連結都會觸發。
6. 可行的修法有兩種。一是把連結的物件編號也算進指紋,可以用 `git ls-tree` 已經給的 mode 與 oid,不必特別禁用。二是只對「會影響編譯或測試的路徑」的連結拒用。子模組(160000)的 oid 同樣已在 ls-tree 輸出裡,也能直接算進去。現在的 `_nodehome_list` 沒有把非一般檔的 oid 放進 `oids`,要擴充,或另跑一次 ls-tree。

## B2 指紋的串接格式沒寫,路徑含換行或跨 NFC/NFD 時會撞鍵或漏掉
severity: minor
blocking: 否(只有刻意造的路徑或罕見的混用才觸發)
引句:「所有檔案的 (路徑, 物件編號) 照路徑排序串起來算的雜湊,再接上 `_CHOICE_COV_INIT_VER`。」

1. 計劃沒說分隔符。git 路徑可以含換行與 tab。如果用換行或 tab 串接,一個路徑 `a\nb` 加另一個物件編號,可能跟兩筆正常項目串出同樣的字串。實作要用長度前綴,或一筆一筆餵進 sha。
2. `_choice_tree_oids` 的字典鍵是 NFC 路徑(`_nodehome_list`,`lumos:50390` 起)。樹裡同時存 NFC 與 NFD 兩種寫法的同名檔時,兩筆併成一筆,其中一支改內容指紋不變。在 macOS 的 APFS 上這兩種寫法會合成同一個檔,所以本機難以重現。我沒在 Linux 上實測,只是讀程式的結論。
3. 指紋只含 (路徑, 物件編號),不含檔案模式。`gradlew` 從 100755 改成 100644 時鍵不變,但建置會壞,不會用到過期覆蓋,所以只是 minor。建議把 mode 也算進去,B1 的修法正好需要它。

## B3 排除路徑用「開頭是」比對,但巢狀與整個樹範圍沒寫清楚
severity: minor
blocking: 否(這兩點只會多失效,不會用到錯的覆蓋)
引句:「`.lumos/` 底下除了 `.lumos/config.json` 以外的檔(放行檔 `.lumos/lint-waivers.json` 每次存活處置都會改,算進去快取就永遠命中不了)。」

1. 計劃寫「`docs/` 與 `governance/` 開頭的路徑」,所以 `docs/a.md` 排除,`docsx/b.kt` 要算(有 `/` 就分得開)。我的複本實驗確認了這個樹形。但「`.lumos/` 底下」沒說是只算根目錄的,還是也算巢狀的 `.lumos`。巢狀的 `module/.lumos/lint-waivers.json` 如果漏了,指紋每次存活處置都變。
2. 實作寫成 `startswith(".lumos/")` 就只排除根目錄那份。這個語意要明寫進計劃和測試,最好在 S2 補一個巢狀 `.lumos/` 的案例。
3. 指紋涵蓋整個 repo,不限平台根。多平台或 monorepo 的專案(`_choice_plat_prefix` 已有「平台根不在這個 repo 裡」的處理)裡,改別的平台的碼也會讓 Android 覆蓋整份重量。計劃的「不做」只談了「少數檔」。這只是效益上的折損,不會出錯,但值得在 RETIRE-IF 的度量裡說明。

## B4 `_choice_cov_dir` 刪掉 at_sha 格式檢查之後,列樹失敗的原因文字沒有保證
severity: minor
blocking: 否
引句:「原本「at_sha 不是提交編號」那條檢查改成由 `_choice_cov_key` 的列樹失敗涵蓋(測試用 `HEAD` 這類寫法照 `_choice_tree_oids` 現有的非完整提交編號分支列樹)。」

1. 舊的檢查同時守住「資料夾名不能帶路徑片段」。新做法資料夾名是雜湊,這點沒問題。
2. 但 `_choice_tree_oids` 的非完整編號分支會把 at_sha 原樣交給 `git ls-tree`。choice-kill 目前只會傳完整 sha(`_choice_kill_base` 已要求右端等於 HEAD 的完整 sha),所以沒有實際風險。測試或之後的呼叫端如果傳 `--xxx` 形狀的字串,會被 git 當選項。這不是計劃新增的洞,只是舊檢查剛好擋著,刪掉後就沒人擋了。實作時可以保留一個基本的 sha 或 ref 形狀檢查。
3. 另外,非完整寫法不走 `_drift_list` 的記憶。做法 3 的 prune 與做法 2 的 dir 會各列一次樹。這只在測試用 `HEAD` 時發生,對 choice-kill 正式路徑沒影響。

## 已讀,無 finding 的部分
- 空樹或只有排除路徑的樹:`_nodehome_list` 回 `({}, [])`,這個元組是真值。指紋退化成「空清單加 `_CHOICE_COV_INIT_VER`」的常數,資料夾名固定,不會出錯,也不會被誤判成「列不出」。
- 大樹成本:指紋要的列樹本來就被 `_choice_test_blobs` 與 `_choice_changed` 付過一次(完整 sha 走 `_drift_list` 的記憶)。排序加雜湊對幾萬檔是毫秒級。要注意的只有 `_choice_tree_oids` 在 prune 裡沒帶 deadline,非完整寫法預設 `_git_timeout` 為 20 秒,超大樹逾時會變成「列不出」而停用快取。這是效能退化,不是正確性問題。
- 同一份指紋資料夾被兩次呼叫共用:`_KillPrep.store` 走 `_write_bytes_atomic`,`.exec` 與 `.base.json` 都是原子寫入。快取檔名含測試檔物件編號與 `_CHOICE_COV_INIT_VER`,同一個指紋資料夾裡不會把不同測試的覆蓋混在一起。資料夾位置是 `<repo 根>/.lumos/note-audit/choice-cov/`(各工作樹各一份),不會跨工作樹共用。
- `choice-cov/` 不存在或是符號連結:`_note_audit_safe_dir` 與 `_choice_cov_prune` 的 `_repo_path_unsafe` 守衛不變,計劃沒動。
- prune 邏輯:這次指紋那份加最新一份(`_CHOICE_COV_KEEP`=2)。舊的提交編號命名資料夾名是 40 碼、新的是 24 碼,不會撞名。指紋算不出時整個不動,正確。
- 工作目錄乾淨的前提:`_choice_kill_base` 已確認 at_sha 就是 HEAD 的完整 sha、而且除簿記檔外工作目錄乾淨,所以「指紋來自提交樹」跟「實際編的是磁碟上的檔」一致。這個前提計劃沒寫進〈做法〉。如果之後有人放寬「工作目錄要乾淨」的限制,指紋會跟磁碟脫鉤,建議在計劃加一句依賴。

最嚴重:major
blocking 條數:1
