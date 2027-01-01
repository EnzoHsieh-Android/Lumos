severity: major

**先講一件我造成、已復原的事。** 我第一次建實驗目錄的指令被掛鉤整條擋掉,下一個指令的 `cd` 因此失敗,git 實驗落在 repo 工作目錄,多出 `src/`、`origin.git/`、`ci/` 三個未追蹤目錄。我確認內容只有自己剛建的 c1–c3、外層 repo 的提交沒動,再用字面絕對路徑刪掉。之後 `git status` 只剩開場就有的三個未追蹤檔。

臨時目錄改用掛鉤指定的 `/tmp/lumos-seat-work/選擇點雲端補查/邊界-sonnet/`,不是派工詞寫的 `r2-邊界`(後者沒建),請收前者。

### F1 主線上的排程或手動觸發,舊值是空的,會從空樹查整個專案
severity: major
blocking: 是
引句:「起點用 `github.event.before` 原樣交(空的換成 40 個 0),自己補 `origin/HEAD`,不靠範本前面任何一步算好的東西。」
file: `scripts/lumos:99789`

證據(實跑):
- 我建了一個仿 CI 取出的小 repo(只有 `origin/main`,有補 `origin/HEAD`),呼叫現成的 `_choice_push_range`。指令是 `python3.14 /tmp/lumos-seat-work/選擇點雲端補查/邊界-sonnet/probe.py <ci> HEAD~1,refs/heads/main 0,refs/heads/main 0,refs/tags/v1`。
- 舊值 `HEAD~1` 時只列出 `['f3']`。
- 舊值為 40 個 0 時,起點是空樹 `4b825dc6…`,列出 `['f1','f2','f3']`,也就是全部檔案。
- 原因:被推的就是主線,所有主線候選都被當成「這次推的那條」跳過,只剩「全 0 從空樹算」這條路。

會怎樣:
- `schedule` 與 `workflow_dispatch` 事件沒有 `before`,在預設分支上跑就是上面這個情況。`pull_request_target` 的 ref 是底分支,也一樣。
- 健檢印給既有專案貼的就是這一步,貼進帶這些觸發的流程很常見。
- 整個專案沒處置的舊行(含啟用前的)全列出來,紅得沒道理。下一步的表叫人逐行處置,等於卡住。
- 這違反範圍 2「主線自己只看新推的那段」。
- 稿子的「不退到從空樹算」只寫給「不是主線」那一條。

最小修法:
- 在〈看哪一段〉寫明:被推的是主線而舊值全 0,且事件不是新建分支(沒有 `before` 可交)時,不從空樹算。可以判不適用並講原因,或者讓流程那一步只在 `push` 與 `pull_request` 事件跑。
- 要保留「主線第一次推送從頭查」的話,用事件名區分,不能只靠全 0。
- S3 加一列「主線、舊值全 0、排程事件」的預期值。

### F2 工具庫是壓縮檔或手動複製裝的,雲端永遠紅,照訊息做也不會綠
severity: major
blocking: 是
引句:「工具庫不是 git 專案、或規則檔有沒提交的改動時記空字串,並印一句雲端會因此紅。」
file: `scripts/lumos:46922`

證據(只讀程式):
- `_pull_source_or_abort` 明寫「手動複製 / slim 安裝出來的來源本就沒有 remote,那是合法的離線情境」,非 git 來源直接回 0。`_toolchain_src_ok` 只看安裝腳本在不在。所以非 git 的工具庫是支援中的安裝方式。
- 稿子另一處寫「`source` 沒有(舊版裝的)或空的:停,講先 `lumos update` 再提交。」

會怎樣:這種安裝 `lumos update` 幾次,`source` 都是空字串。雲端叫人 `lumos update`,做了還是同一句紅,唯一剩下的路是註解掉那一步。這違反範圍 8「每一種雲端紅燈都有走得通的下一步」。新專案範本預設帶這一步,這種使用者第一次推就紅。

最小修法:「空字串」跟「沒有這一格」分開講。空字串時講「這台的工具庫不是乾淨的 git 複本:改用 `git clone` 裝(或把工具庫的改動提交掉),再 `lumos update`、提交」。安裝時印的那一句也帶同樣的下一步。S7 預期值加一列空字串。

### F3 前提沒寫殼層,貼到 Windows 執行器的既有專案會直接語法錯
severity: minor
blocking: 否
引句:「前提只有取出完整歷史與 Python 3.14,寫在註解裡。」
file: `configs/new-project/ci/head.yml:1`

只讀程式,沒在 Windows 實跑。新範本固定 `ubuntu-latest`,但健檢會把同一步給既有的 C# 專案,那些常跑在 `windows-latest`,`run:` 的預設殼是 PowerShell。「空的換成 40 個 0」這類寫法會直接失敗。最小修法:那一步自己寫 `shell: bash`,S7 或 S11 檢查它在。

### F4 主線紅在總時限時,給的下一步做不到
severity: minor
blocking: 否
引句:「把分支拆成幾個合併請求,一次合一部分進主線」
file: `scripts/lumos:118039`

只讀稿子與程式。直接推主線(或合併後主線那一趟)紅在總時限時,那些提交已經在主線上,沒有分支可拆。下一次推送也不再看它們。最小修法:這一列依被推的是不是主線換說法,主線時講「在本機對那一段跑 `choice-points --diff`,分批處置」。

### 看過沒問題的
- 標籤推送:實跑 `0,refs/tags/v1`,標籤指的提交已在遠端時回「不適用」,不會紅。
- 主線一般推送:實跑 `HEAD~1,refs/heads/main`,只看新推的那段。
- 合併請求的合併提交:稿子寫明 `refs/pull/` 走分岔點、不走標籤那條,S3 有 `refs/pull/1/merge` 的案例。只讀程式,沒實跑這一路。
- 雲端沒有本機 `main` 時偵測「平台宣告被拿掉」:`_choice_trusted_ref` 在找不到主線時退回範圍起點,分支場合的起點就是分岔點,讀到的版本相同。只讀程式。
- `LUMOS_HOME` 只取 `configs` 與 `skills`:三個語言的型錄在 `skills/`,規則包與讀表程式在 `configs/ast-grep/`,兩個目錄夠用。消費專案沒有 `skills/lumos-project-notes`,會照 `LUMOS_HOME` 走。只讀程式。
- 雲端不寫帳、不認略過:現成的 `close()` 與 `skip_once` 會寫帳,稿子已點名 ci 場合要分開,S4 有對應條款。
- 淺複製與主線舊值不在:稿子各有擋下規則與案例。只讀稿子。
- 被刪的分支:GitHub 的刪分支不跑 `push` 流程,這一步碰不到(依平台行為,沒實跑)。
- 目錄名含空白、`vendored.json` 壞掉:稿子只要求「停在那裡」,壞掉的檔跑 `lumos update` 會整份重寫,有路可走。沒實跑。

**附帶節點:**
- [[Systems/規格閘]]:沒有合約行。grep 到的三處 `★INVARIANT★` 類字樣都是敘述文字。這份設計把該判定加一個雲端場合,需照 `lands_in` 寫回,不破壞既有合約。
- [[Systems/專案檢查總表]](`lands_in`):只要加一列雲端步驟,我沒看到衝突。
- 事故節點:派工詞沒有另附。
