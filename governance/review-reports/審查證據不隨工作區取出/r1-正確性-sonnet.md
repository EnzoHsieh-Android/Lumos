severity: blocker

**審查結論**:照這份設計實作,有四條會出錯的路徑。最嚴重的是在稀疏工作樹開新迴圈時,證據檔 `git add` 不進去。

實驗在 `/tmp/lumos-seat-work/審查證據不隨工作區取出/正確性-sonnet/` 的臨時 repo 做(git 2.54.0),做完已照指定指令刪掉自己那一層。repo 本身只讀。

### F1 新迴圈(或已被檔名樣式補齊的迴圈)寫出的證據 `git add` 不進去

severity: blocker
blocking: 是。照字面做,稀疏工作樹裡每個新審查迴圈都交不出卷證。

- **spec 段落**:〈範圍〉1、4,驗收 S12。
- **設計的行為**:只在「有沒取出的」時才把迴圈加進稀疏規則;拿到鎖後重問缺什麼,沒缺就不補。
- **壞在哪**:新迴圈在索引裡沒有任何檔,所以永遠不缺,`governance/review-reports/<新編號>/` 不會進規則。接著 `spec-freeze --out …/newloop/r1-snapshot.md` 寫檔成功,`git add` 失敗。
- **實測**:非目錄模式與目錄模式各做一次。稀疏樹裡新建 `governance/review-reports/newloop/r1-snapshot.md`,`git add <檔>` 與 `git add governance` 都是 rc=1,訊息是 outside of your sparse-checkout definition。
- **同一根因的另一條路**:迴圈只有 `.md` 檔,先被 `finding-rules stats` 的 `*.md` 樣式全部取出。之後 `evidence-pack` 寫 `r2-evidence.json`,沒有缺檔,所以不加資料夾,新檔一樣加不進去。
- **人手寫的檔**:席報告、收貨紀錄、派工單由代理直接寫,`canary record --report` 也因為沒缺而不加規則。
- **S12 測不到**:它只測舊迴圈。
- **要改的方向**:寫入端不論缺不缺,都要確保該迴圈的資料夾在稀疏規則裡。
- 佐證 file: `scripts/lumos:98590`(`cmd_spec_freeze`)
- 引句:「補完之後寫的檔也才加得進 git」

### F2 健檢與回顧統計只補指定檔名,「已記回顧」全變成過期

severity: major
blocking: 是。稀疏樹與完整樹輸出不同,違反 S6 與裁示二(補不完整不准印看似正常的數字)。

- **spec 段落**:〈範圍〉2 的掃全部清單、〈範圍〉3。
- **健檢漏了回顧檔**:健檢的 I2 段呼叫 `_cap_retro_scan`,要讀 `cap-retro.json`,但登記只給健檢 `*intake*.md`。回顧檔讀不到時指紋是 None,判成 `stale`,每個記過回顧的迴圈都印「記過之後被移走、刪掉」。pre-push 每次都跑 `doctor --ci`。
- **回顧統計漏了席報告**:即使補了 `cap-retro.json`,`_cap_retro_check` 還要求 `families[].evidence` 列的席報告 `is_file()`。那些是 `.md`,沒被補,於是 `recorded` 全部變 `stale`,理由是「是帳上的報告,但檔案現在不存在」。
- **不在「只問在不在」名單**:〈範圍〉3 列的四項沒有這個檢查。
- 佐證 file: `scripts/lumos:4020`、`scripts/lumos:31437-31438`
- 引句:「掃每個迴圈的只有這幾支:健檢要 `*intake*.md`;回顧統計要 `cap-retro.json`」

### F3 目錄模式下,健檢跑一次就把幾乎全部證據取回來

severity: major
blocking: 是。Orca 的工作區正是目錄模式,照做會讓「省磁碟」失效,而且這份明定不自動收回。

- **spec 段落**:〈範圍〉1 最後一點,加上〈範圍〉2 的健檢掃描。
- **走法**:目錄模式的稀疏工作樹裡提交推送,pre-push 跑 `doctor`,它要 `*intake*.md`,目錄模式改成補整個迴圈資料夾。
- **實量(HEAD)**:940 個迴圈裡 759 個有 intake 檔,這些資料夾共 1986 MB,全部證據是 2018 MB。intake 檔本身只有約 8 MB。
- **後果**:第一次推送就取回 98%。`finding-rules stats` 要 `*.md`,結果相同。第二步即使讓工作區變瘦,也會被下一次推送灌回去。
- 佐證 file: `scripts/hooks/pre-push:556-560`
- 引句:「目錄模式遇到只要某種檔名的需求時,改補整個迴圈資料夾。」

### F4 `finding-rules note --ref` 的迴圈藏在出處字串裡,四種登記都接不住

severity: major
blocking: 是。結果跟完整樹不同,其中一支是安靜變鬆。

- **spec 段落**:〈範圍〉2 的登記種類與內文掃描清單。
- **參數形狀**:`--ref code-abc/r1/邊界-sonnet#F2` 不是迴圈名參數,也不是證據路徑,指令執行中才用 `_fr_resolve_refs` 拆出迴圈。
- **代碼審出處**:資料夾沒取出時回「找不到迴圈 code-abc 的卷證資料夾」,完整樹則登記成功。
- **設計審出處**(開頭不是 `code-`):`_fr_ref_is_review` 靠 `_fr_loop_dirs` 看磁碟,回 False。它被當成自由文字,帶了 `--from` 就直接記進決策帳;完整樹會回「設計審…不登記成檢查」並擋下。
- **四支掃描清單沒有它**:〈範圍〉2 只給「統計與候選」掃描,〈範圍〉3 的「只問在不在」也沒列 `_fr_ref_is_review`。
- 佐證 file: `scripts/lumos:57870`、`scripts/lumos:57906`、`scripts/lumos:58019`
- 引句:「種類有四種:指名的迴圈、每個迴圈的某種檔、參數指到的檔內文提到的證據、不需要。」

### F5 沒講把關與補取對哪一個工作樹做,`--repo` 與跨樹絕對路徑會漏

severity: major
⚠(spec 未定義,我沒有實作可驗)
blocking: 是。照字面的「這個工作樹」做,會在完整樹判定「沒有要補」,卻去讀另一棵稀疏樹。

- **spec 段落**:〈範圍〉1、2。
- **走法一**:會談目錄是完整樹,跑 `loop next <編號> --repo <稀疏樹>`。讀卷證的根是 `--repo`(`_retro_root`),帳本來自 vault。把關若照 cwd 或 vault 判斷,就直接回「沒有」,稀疏樹裡的回顧檔與席報告不會補。
- **走法二**:`quote-check` 或 `seat-check` 給另一個工作樹的絕對路徑。設計說「相對、絕對都算就補那個迴圈」,但沒說要在那個路徑所屬的樹上補。
- **要寫明**:每支指令實際讀證據的根,補取就對那個根做;S6 與 S7 加 `--repo` 與跨樹案例。
- 佐證 file: `scripts/lumos:30991`
- 引句:「解析完參數、執行任何子指令之前,照登記表算出這支指令需要哪些證據」

### F6 掛鉤叫的指令與離開碼名單對不起來

severity: minor
blocking: 否。健檢回 2 時掛鉤照樣擋,屬文件與測試口徑問題。

- **spec 段落**:〈離開碼〉。
- **問題**:掛鉤還叫 `doctor`、`anchor verify`、`impact`、`push-summary`、`hook-api`、`loop escape`、`test-layers`,名單都沒列,照「多叫一支而名單沒有就紅」寫出的測試會直接紅。健檢在 pre-push 明確需要證據,跟「平常都不需要」的分類也不一致。
- 佐證 file: `scripts/hooks/pre-push:560`、`scripts/hooks/pre-push:468`
- 引句:「這些平常都不需要證據,只有沒登記或模組缺了才會走到這裡」

### 固定席節點
- **loop-convergence-recording**:會受影響。F2 讓跑滿回顧的狀態在稀疏樹被判錯,F1 讓迴圈卷證交不進版控。
- **推送排隊**:不影響。spec 只沿用它的 flock 寫法,鎖檔放在各工作樹自己的 git 資料夾,跟推送佇列的鎖分開。
- **reversibility-governance-ledger**:不影響。`★IRREVERSIBLE★`/`★CHECKPOINT★` 的判定讀筆記,不讀卷證;健檢的治理帳寫入格式沒改。

### 其他節
- **已讀,無 finding**:白話、需求原話、重述、為什麼、名詞、協調者裁示、不做、依據來源、回退、審計修正紀錄。
- **預期值表**:S12 只有舊迴圈案例,缺新迴圈(見 F1)。S6 的樣本迴圈需要含「回顧 evidence 指到的席報告」與健檢、回顧統計兩支,否則抓不到 F2。
- **實務隱患**:併發上,我試了在一般提交與指定路徑提交的 pre-commit 掛鉤裡跑 `sparse-checkout add`,兩種都成功,沒有 finding。效能風險併入 F3。資源釋放與回滾沒有 finding。

**總結**:最嚴重等級 blocker;blocking 5 條(F1 blocker,F2–F5 major),minor 1 條(F6)。
