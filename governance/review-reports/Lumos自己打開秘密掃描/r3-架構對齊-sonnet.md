severity: major
claude-sonnet-5-6

## F1 一次性倉庫沿用 `_git_foreign_env()`,用環境變數帶的合併程式照樣會執行

severity: major

blocking: 是,照字面實作會違反 S16(任何方式設定的合併程式都不執行)。

引句:「每一個 git 指令與叫工具那一次,環境都拿掉指到使用者倉庫的變數(名單沿用 `_git_foreign_env()` 問 git 的那一份),並關掉全域與系統的 git 設定。」

file: `scripts/lumos:92553`

- **鄰居與差別**:`_git_foreign_env()` 刻意保留 `GIT_CONFIG_COUNT` 與 `GIT_CONFIG_PARAMETERS`。它的用途是「到別的 repo 抓套件時,認證與代理設定要照樣生效」。一次性倉庫要的相反,是完全隔離。
- **輸入**:使用者用 `git -c merge.default=X -c merge.X.driver=… push`(掛鉤會拿到 `GIT_CONFIG_PARAMETERS`),或 shell、CI 環境裡設了 `GIT_CONFIG_COUNT` 那一組。
- **經過**:實作者呼叫 `_git_foreign_env()`,再加上關掉全域與系統設定。重做合併時跑 `merge-tree`。
- **壞在哪**:我在 git 2.54 用 alternates 裸庫實跑,照上述環境跑 `merge-tree --write-tree`,自訂合併程式的記號檔出現了,離開碼 0。S16 的四種設法都不含環境變數這一種,測試抓不到。
- **怎麼改**:寫明一次性倉庫要拿掉整份 `git rev-parse --local-env-vars`,包含那兩個,不能直接用 `_git_foreign_env()` 的回傳值。S16 加環境變數這一種設法。

## F2 關掉全域設定關不掉使用者的屬性檔,既有的隔離釘法沒有沿用

severity: minor

blocking: 否,只在使用者有預設位置的屬性檔時讓重做結果跟別台機器不同。

引句:「空的裸倉庫,物件格式跟原倉庫相同,用 git 的 alternates 唯讀指到原本的物件庫。原倉庫的設定、屬性檔、掛鉤都不帶」

file: `scripts/lumos:80206`

- **鄰居**:`_NOTE_REREAD_FP_GIT` 遇過同一件事,做法是釘 `core.attributesFile` 指到 `/dev/null`,並把 `attr.tree` 指空樹。
- **差別**:計劃只關全域與系統設定。git 預設仍會讀 `~/.config/git/attributes`(或 `$XDG_CONFIG_HOME` 底下那一份)。
- **實跑**:`GIT_CONFIG_GLOBAL=/dev/null` 時,那份檔寫 `* -merge`,重做合併直接取一邊、沒有衝突。加 `-c core.attributesFile=/dev/null` 才恢復正常三方合併。
- **壞在哪**:推送端與雲端的「底」不一樣,另一邊帶進來的行會被算成合併時手寫的。
- **怎麼改**:一次性倉庫的 git 指令沿用那兩個釘法。

## F3 重做合併另起一套做法,沒交代跟既有 remerge-diff 的關係

severity: minor

blocking: 否,兩套各自能動,問題是之後會各修各的。

引句:「拿它當底、把真正的合併結果疊在上面做成一個普通提交。這個提交的新增行就是合併時手寫的內容。」

file: `scripts/lumos:66694`

- **鄰居**:`_nodehome_merge_own_changes` 回答的是同一個問題,也就是合併提交自己多改了什麼。它用 `git show --remerge-diff`,先查有沒有自訂合併驅動器;章魚合併由呼叫端退回另一條路。
- **差別**:新做法用 `merge-tree --write-tree`,git 版本門檻是 2.38(既有是 2.36),章魚合併改成逐個合。防自訂合併程式的方式也不同:一邊是偵測後退回,一邊是隔離。
- **缺口**:計劃的 `PRIOR-ART` 與〈依據來源〉都沒提這個既有函式。
- **怎麼改**:記一行為什麼不沿用(例如掃描工具需要一對提交、章魚合併不支援),並在兩處的家筆記互相指過去。

## F4 寫物件的做法沒指定,〈依據來源〉說沿用雲端試跑,實際只沿用了一半

severity: minor

blocking: 否,行為不受影響,是實作時容易長出第二種寫法。

引句:「雲端試跑已經是這樣做:把要掃的內容做成不掛在分支上的提交再掃。」

file: `scripts/cloud_run.py:571`

- **鄰居**:`_scan_commit` 與 spec-freeze 都用 `hash-object -w`、自己的暫存 index、`write-tree`、`commit-tree`,物件寫進使用者的倉庫。
- **差別**:「做成提交」是沿用的。「另開裸庫加 alternates」在 repo 裡沒有前例(`scripts/lumos` 裡查不到 alternates)。原型改用 `fast-import`,repo 裡也沒有前例。
- **怎麼改**:寫明用哪一種寫入方式;若用 `fast-import`,寫一句為什麼不用既有那組指令。

## F5 一次性倉庫本身歸模組還是主程式沒有寫

severity: minor

blocking: 否,判準是歸屬沒寫清楚,還講不出必然做錯的行為。

引句:「窄規則、探針、打開壓縮檔、取出合併時手寫的內容,放進新的獨立模組 `scripts/secret_scan_guard.py`(新增)」

- **缺什麼**:模組清單有四件。開一次性倉庫、環境隔離、把跨行片段做成提交、第二次叫工具與筆數核對,沒有指派給任何一邊。
- **影響**:敏感路徑清單只收模組;S29 的改壞項目只有窄規則、探針、合併提交、壓縮檔的接線與放寬。隔離邏輯若寫在主程式,拿掉它(F1 那類)不會升高風險,只剩 S13、S16 守著。
- **既有做法**:`evidence_sparse.py` 是模組持有流程,主程式注入 git 與開檔函式。
- **怎麼改**:寫一句這幾件歸誰。依鄰居的做法,開倉庫與隔離放模組,開程序由主程式注入。
- **實作時要注意**:`_ss_count`、`_ss_read_blobs`、`_ss_touched` 現在對使用者倉庫下 git,其中 `_ss_touched` 的 `Popen` 沒有環境參數。合成提交要重用它們,得改成能指到一次性倉庫並換環境。

## 其餘各節
- 已讀,無 finding:白話、需求原話、出處舉證、用自己的話重述、為什麼、用詞、範圍。
- 已讀,無 finding:裝法與載入點。比照 `evidence_sparse.py`,安裝清單、防竄改清單、提交前後掛鉤、雲端語法檢查五處都找得到對應列舉。
- 舊路徑刪除:資料夾模式在主程式只有 `_ss_multiline` 一處使用,計劃寫明整條刪掉,沒有殘留的第二條路。`merges` 欄的讀者(證據包、雲端試跑)計劃已列。
- 已讀,無 finding:範圍 1、2、3、4。放行表與前綴表刻意兩份,有 S4 比對。
- 已讀,無 finding:範圍 6(xz 沿用既有函式)、範圍 7(repo 裡沒有既有的 `ls-remote` 做法可比)、範圍 8、9、10、11。
- 已讀,無 finding:既有測試與舊條款、沒改的既有行為、順序、推翻的舊裁定、不做、照實講的限制、驗收條款、預期值表(S16 見 F1)、依據來源、回退、審計修正紀錄。

## 實務隱患
- **認證與敏感資料**:無新的架構對齊問題。
- **並行**:無,每次用自己的暫存資料夾。
- **效能**:無,本鏡頭沒有另外量。
- **資源釋放**:無,沿用既有的暫存登記。
- **回退與遷移順序**:無。
- **供應鏈**:無,不裝新東西。
- **付款、對外寄送、資料庫**:無,不碰。

## 附加節點逐條
- **Systems/secret-scan**:不吃專案工具設定的裁定保留。新模組要列進它的 `about_code`,計劃寫的家就是這篇。
- **Systems/檢查全綠總結**:`all-green` 的名稱與判定不動,不影響。
- **Systems/雲端試跑**:`skipped_name` 不算看不到,計劃已處理,不破壞。
- **Systems/審查證據補取**:只沿用裝法,不改 `evidence_sparse.py`,不影響。
- **Systems/loop-convergence-recording**:只是間接相依,本設計不改它的記帳行為。

實驗目錄已刪。

最嚴重等級 major,blocking 共 1 條(F1)。
