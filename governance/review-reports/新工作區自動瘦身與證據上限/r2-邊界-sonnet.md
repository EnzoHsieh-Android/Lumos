severity: blocker

## F1 第二步中途被中斷後,證據會以「未提交刪除」留下,永遠不會恢復,下一次 `commit -a` 就把它刪出版本庫

severity: blocker

blocking: 是,違反「不刪任何證據」與 S4,而且沒有任何閘擋得到。

引句:「第二步被中斷或失敗,工作區仍認得出是工具管的,下次切分支會重來」

**問題**
git 2.54 的 `sparse-checkout set` 是先動工作樹,最後才寫索引和規則檔。中途被打斷後:
- 規則檔還是全放版。
- 索引裡那些檔沒有「沒取出」記號。
- 磁碟上的檔已經刪掉。

所以 git 把它們看成使用者刪的,是未提交改動。

**實跑**
949 個迴圈、每個 30 檔,第二步刪到一半時送訊號。
- SIGINT(Ctrl-C)、SIGTERM、SIGKILL 三種都留下約 6,050 個 ` D`,規則檔都只有全放版那 2 行。
- SIGKILL 另外留下 `index.lock` 與 `info/sparse-checkout.lock`,之後 `sparse-checkout add` 與 `commit` 都回 `File exists`,補取也一併壞掉。
- 手動刪鎖後切分支,` D` 仍是 6049 個,分散在 202 個迴圈。
- 接著跑 `git commit -am` 得到 `6049 files changed, 120980 deletions(-)`。
- `git sparse-checkout disable` 與 `reapply` 都救不回,`D` 數量不變。

**為什麼沒有東西接得住**
- 「自己的證據」包含有未提交改動的迴圈,所以這 202 個迴圈從此被排除在名單外,永遠不重收。
- 範圍 7 的提交閘只看「不在取出範圍」的檔。規則還是全放版,這些檔全在範圍內,擋不到。
- 補取的 `hidden()` 只認 `S ` 開頭的檔(`scripts/evidence_sparse.py` 的 `Tree.hidden`)。這些是 `H`,所以要讀證據的指令會安靜地當它不存在。
- 範圍 1 說「套用前先把上一次沒補完的補完」,那份記錄只屬於補取,套用本身沒有任何記錄。
- S4 的預期「git status 沒有少檔」照現在的設計做不出來。

**建議修法**
- 第二步之前先寫「正在收哪些迴圈」的記錄。這些迴圈已確認沒有未提交改動,所以記錄還在時,缺的檔一律可以安全地從索引取回,取回後再重收。
- 這個恢復要放在算「自己的證據」之前,也要放在每支指令入口(同 `recover()`),提交前掛鉤也要看到記錄就擋。
- 明寫殘留的 `index.lock` 與 `sparse-checkout.lock` 怎麼偵測、怎麼告訴人。
- 子程序用獨立的程序群組跑,擋掉 Ctrl-C。這擋不了 `kill -9` 與磁碟滿,所以仍需要上面的記錄。
- S4 的測試要在工作樹開始少檔之後才殺,不能在那之前。

**第一步的斷點**
殺在 0.03 到 0.06 秒時,結果是 `core.sparseCheckout=true`、沒有規則檔、兩個鎖都留下。「當成沒開過」本身可以,但殘鎖會讓之後每次重做都失敗,規格沒提。

## F2 審查複本沒有任何掛鉤,在裡面切到舊提交後證據安靜缺席

severity: major

blocking: 是,證據安靜消失,而且規格自己認定這種狀態要拒絕瘦身。

引句:「後兩種代表切到舊分支時沒有東西會把證據放回來」

**問題**
`slim` 在沒有 `post-checkout` 時拒絕瘦身,`clone` 卻正好做出這種瘦工作區。`git clone` 不會帶來源的 `core.hooksPath`。

**實跑**
- 來源設了 `core.hooksPath`,再 `git clone --shared --no-checkout`。複本裡 `git config core.hooksPath` 回 rc=1,`.git/hooks` 只有 sample 檔。
- 複本套瘦身後 `git checkout HEAD~1`,`S` 仍是 3 個,掛鉤紀錄是空的。

**具體例**
審查員在複本裡 `git checkout <舊基準>` 做前後比較,跑那一版不認得「沒取出」的 lumos,得到少算的結果。範圍 3 的提交前與推送前擋在複本裡也不存在。訊息教的補救指令 `lumos evidence slim`,在複本裡因為沒有掛鉤會拒絕執行。

**建議修法**
二選一:
- `clone` 在複本的 `.git/hooks` 放一支指向來源工具的 `post-checkout`,並補一條「複本切到舊提交後證據全在」的條款。
- 來源歷史裡存在沒開開關的提交時,複本給全放版,或明寫接受這個缺口。全放版會違反 300 MB 目標,所以建議前者。

## F3 有衝突的合併與變基之後都不會重算,S3 照字面做不到

severity: major

blocking: 是,驗收條款與目標「併了主線之後也不會長回去」在兩條常見路徑上不成立。

引句:「當併主線帶進新迴圈,系統應在併完後把它們收起來」

**實跑**(掛上 post-checkout、post-merge、post-rewrite、post-commit 記錄)

| 操作 | 觸發的掛鉤 |
|---|---|
| 乾淨合併 | `post-merge` |
| 衝突合併 | 沒有任何掛鉤 |
| 衝突解完 `git commit` | 只有 `post-commit` |
| 變基,含快轉 | `post-checkout` 時 `rebase-*` 目錄已在,照規格跳過;之後只有 `post-commit` 與 `post-rewrite` |

所以用 `git pull --rebase` 的工作區,併多少次主線都不會重收,要等下一次切分支。

**建議修法**
- 加 `post-rewrite`(參數是 `rebase` 時重算)。快轉變基沒有 `post-rewrite`,要實測另找掛點。
- 衝突合併用 `post-commit` 看是不是合併提交再重算。這個 repo 已經有 `post-commit`。
- 做不到的路徑要在 S3 與實務隱患明寫。

## F4 `clone` 的目的地可以在來源工作區裡面

severity: minor

blocking: 否,不會弄丟證據,只是留下容易誤提交的資料夾。

引句:「目的地已經存在、提交找不到,就擋下、不建任何資料夾」

實跑 `git clone --shared --no-checkout swt swt/inner` 成功,來源的 `git status` 出現 `?? inner/`,`git add -A` 會把它記成內嵌版本庫。目的地是相對路徑、又從子目錄叫時,以哪裡為基準也沒寫。

建議:目的地落在任何工作樹或 `.git` 裡就擋;相對路徑以呼叫者的目前目錄為準。

## F5 提交閘沒說被 git 忽略的檔算不算

severity: minor

blocking: 否,屬規格精度,照錯做只會多擋,不會放鬆。

引句:「新檔與改寫既有檔都算:這兩種 `git add` 都會拒絕」

「自己的證據」明寫忽略檔不算,範圍 7 沒寫。若算進去,沒取出的迴圈裡一個 `.DS_Store` 就會擋住提交,而印出的 `git add` 對忽略檔也加不進去。建議明寫忽略檔不算。

已實跑確認範圍 7 的前提成立:範圍外的改寫,`git add -A` 與 `git commit -a` 都回 0 卻沒收進去;只改權限位元同樣被拒。

## 各節

- 白話、需求原話、重述、為什麼、名詞、協調者裁示:已讀,除上述外無 finding。
- 範圍 1、2、6、7:見 F1 到 F5。
- 範圍 3、4、5、9、10:已讀,無另外 finding。
- 範圍 8:已讀,無 finding。實跑確認併進來、主線之後又刪掉的大檔不會算在分支頭上;CI 是 `fetch-depth: 0`。
- 驗收條款與預期值表:S3、S4 見 F3、F1。
- 不做、依據來源:已讀,無 finding。
- 實務隱患:沒列出套用中途被殺(F1)。
- 回退:`git sparse-checkout disable` 對 F1 的半套狀態無效。

## 風險類

- **併發、中斷**:見 F1。
- **效能**:28k 檔的小檔 repo,第二步約 2 秒多就開始刪檔;沒有另外量 2 GB 的情況。
- **資源**:沒有實際模擬磁碟滿。展開中途被殺我試了一次大檔,沒重現出半截檔,不列為 finding。
- **回退**:見 F1。
- **資安**:沒發現新問題。
- **個資、金流、對外呼叫**:無,只動本機工作樹與 git 設定。

## 附掛筆記

- **`Systems/審查證據補取`**:F1 的狀態會破壞「證據缺了會補回或擋下」,因為缺檔是 `H` 加刪除,補取看不到。
- **`Systems/loop-convergence-recording`**:間接受 F1 影響,記帳或判定可能讀到缺檔;閘本身邏輯沒改。
- **`Issues/git-hooks路徑指向樹內_checkout即執行分支碼`**:不影響,新掛鉤不裝到別的專案。

我在 repo 裡只做讀取;實驗目錄 `/tmp/lumos-seat-work/新工作區自動瘦身與證據上限/邊界-sonnet` 已刪。

總結:最嚴重等級 blocker;blocking 共 3 條(F1、F2、F3),minor 2 條。
