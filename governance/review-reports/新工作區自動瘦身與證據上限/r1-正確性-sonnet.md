severity: major

先說明:我的實驗都在自己那層臨時目錄的小 repo 跑,跑完已照指定指令刪掉,repo 本身沒有改動。F1、F2、F4 有實跑重現。F3 一部分有實跑,另一部分是讀碼推論,下面分開標明。

## F1 審查複本照字面做永遠瘦不下來,因為複本裡找不到主線
severity: major

blocking: 是,指定的審查複本入口在本 repo 的實際用法下做不到瘦身(範圍 6、S9)。

引句:「主線用主程式既有的 `_mainline_ref` 找(遠端主線優先,沒有才用本機的 main 或 master);找不到主線就不瘦身」

- `_mainline_ref`(`scripts/lumos:96866`)只試 `main@{upstream}`、`master@{upstream}`、`main`、`master`。
- `git clone --shared --no-checkout` 出來的複本只有一條本機分支,就是來源當下所在的分支。
- 實跑:來源停在 `feat` 分支時複製,四個候選全部是 `NONE`。複本裡只有 `refs/heads/feat` 和 `refs/remotes/origin/{HEAD,feat,main,oldbr,w1}`。
- 所以從任何功能分支工作區開複本,都會「找不到主線、不瘦身」。在 `--no-checkout` 的複本上,「維持原狀」是什麼狀態也沒定義。
- 就算改用 `origin/main`,那指的是來源的**本機** main,不是遠端主線。本 repo 現在本機 `main` 落後 `Lumos/main` 35 個提交,而裁示 B 說主目錄不動。
- S9 的測試如果從停在 main 的小 repo 複製,會是綠的。

建議:`clone` 在開複本之前,於**來源** repo 算好主線提交編號再傳進去(遠端名不一定是 origin,本 repo 叫 `Lumos`)。S9 加一列「來源在功能分支、本機 main 過期」。

## F2 從瘦的工作區開舊分支的新工作區,舊證據仍然沒取出,掛鉤直接結束
severity: major

blocking: 是,違反範圍 3 自己要防的「舊程式安靜給錯答案」。

引句:「切分支與併主線看記號,新工作區看切出來那個提交的 `.lumos/config.json` 有沒有出現 `review_evidence` 這個字。都沒有就結束」

- git 開工作區時會先抄稀疏規則與 `config.worktree`,再照抄來的規則取出檔案。
- 實跑:先把工作區設成稀疏並寫 `lumos.evidenceTree=slim`,再 `git worktree add from_slim oldbr`,而 `oldbr` 的設定是 `{}`。結果 `governance/` 整個不存在,`git ls-files -t` 兩份都是 `S`,記號是 `slim`。
- 照規格,新工作區只看設定裡有沒有那個字;沒有就結束,不會還原。
- 舊分支的 `lumos` 不認得「沒取出」,正是範圍 3 描述的後果。
- S5 只測「切分支」,沒測這條路。

建議:新工作區的前置判斷改成「記號是 `slim`/`full`,**或**提交有那個字」任一成立就叫主程式;抄來 `slim` 而提交沒開開關時就還原。驗收加這一列。

## F3 切到舊提交不一定會還原;「掛鉤出錯不會給錯答案」在還原方向不成立
severity: major

blocking: 是,有三條路會讓舊程式在瘦工作區裡執行,而且沒有任何東西擋住。

引句:「失敗:掛鉤出錯只會讓工作區留著證據,不會給錯答案。」

1. **`git reset` 到沒開開關的提交**。實跑:在瘦工作區 `git reset --hard oldbr`,設定變成 `{}`,兩份證據仍是 `S`,post-checkout 沒有被叫。規格只把不叫掛鉤的後果寫成「新迴圈晚一點收」、「只是暫時大一點」,漏了舊提交這個方向。
2. **掛鉤路徑是相對路徑的專案**。`lumos init` 就是設成 `core.hooksPath scripts/hooks`(`scripts/lumos` 的 `_set_hooks_path`)。切到舊分支時,跑的是舊分支樹裡的掛鉤目錄,裡面沒有 `post-checkout`,所以不會還原。「掛鉤執行的是掛鉤旁邊那一份」只在本機的絕對路徑設定下成立。這條是讀碼推論,沒有另外實跑。
3. **還原本身失敗**。還原要寫回約 2 GB,磁碟滿、`index.lock` 被編輯器占住、找不到 Python 3.14 都會讓它失敗,而掛鉤離開碼恆為 0。實跑:持有 `index.lock` 時 `git sparse-checkout disable` 回 128,檔案仍是 `S`。這時舊程式就在缺證據的樹上跑。

S4 只要求「證據不少」,涵蓋不到還原失敗。

建議:
- 把「舊程式遇到瘦工作區」的保護放在不依賴舊分支掛鉤的地方。例如共用的提交前與推送前掛鉤發現「稀疏、記號 `slim`、本提交沒開開關」就擋,並印還原指令。
- 相對掛鉤路徑的專案,拒絕啟用瘦身。
- 還原失敗要大聲講「舊分支不可用」,不能沿用「只是比較大」的說法。
- 把 `reset`、`rebase` 列為已知缺口。

## F4 沒取出的既有證據檔被改寫後,`git add` 拒收、提交安靜少掉改動
severity: major

blocking: 是,證據安靜消失在提交之外,提交前的新檢查也不涵蓋。

引句:「提交前掛鉤:稀疏的工作區裡,證據資料夾有「不在取出範圍、又沒進版本庫」的檔就擋下」

- 這個條件只抓新檔。改寫版本庫裡**已有**、但沒取出的檔(例如重寫舊迴圈的某份報告),一樣加不進去。
- 實跑:`echo REPLACED > governance/review-reports/a/r.md`,`git status` 顯示 ` M`;`git add` 回 1(outside of your sparse-checkout definition)。
- 接著 `git add y && git commit` 回 0,提交裡只有 `y`。
- `git commit -am` 同樣不收這份改動,它仍停在 ` M`。

建議:條件改成「工作樹或未追蹤中,有任何路徑落在取出範圍外而與索引不同」。可以用 `git sparse-checkout check-rules` 判斷,不要看 skip 記號,因為檔在磁碟上時那個記號會被 git 清掉(實跑看到變成 `H`)。S11 加「改寫既有檔」一列。

## F5 大小上限有兩個沒定義的判法,標籤推送也沒提
severity: minor

blocking: 否,屬規格缺口,補幾句定義即可。

引句:「工作區 250 MB:被推的那個提交,證據以外的檔加起來超過 250 MB,而且比主線大,就擋。」

- `_push_mainlines` 回的是**全部**候選(`scripts/lumos:96243`),沒說跟哪一個比「大」。取最大的那個會變鬆。
- 完全沒有主線時,只定義了新證據「全部算新的」,沒定義 250 MB 這條怎麼判。
- 推標籤走另一條路,掛鉤只跑安全證據;CI 的 tag 事件只跑 `security_tag`。規格沒說第 13 道管不管標籤,大檔可以經標籤進遠端。

建議:寫明取最近分岔點那個(或最小值);沒有主線時只看 250 MB 絕對值;明寫標籤查或不查,以及理由。

## F6 新檔沒登記進工具檔分發清單
severity: minor

blocking: 否,本 repo 不受影響,只影響之後自己開開關的專案。

引句:「這個 repo 打開開關;別的專案要自己開。」

- `scripts/evidence_sparse.py` 登記在 `scripts/lumos` 的兩份分發清單(約 45519、48238 行附近),提交前與提交後掛鉤的檔名清單也列了它。
- 規格沒說 `evidence_slim.py` 要登記進這些清單,兩支新掛鉤怎麼分發到別的專案也沒寫。

建議:在範圍裡列出要登記的清單。

## F7 既有訊息教人用 `sparse-checkout disable` 全取回,瘦身後下次切分支又會收掉
severity: minor

blocking: 否,不掉資料,只是讓使用者困惑。

引句:「記號是 `slim` 的工作區,切分支與併主線之後重算名單。」

- `scripts/evidence_sparse.py` 的 `_why` 印的全取回指令是 `git sparse-checkout disable`,`Systems/審查證據補取` 的「要整個退回」也是這句。
- 照做之後記號仍是 `slim`,下一次切分支又瘦回去。
- 使用者在瘦工作區自己改過稀疏規則,也會被重算蓋掉。

建議:兩處改指向 `lumos evidence full`;重算前發現稀疏已被關掉或規則不是工具寫的,就不動。

## 各節結論
- 白話、需求原話、用自己的話重述、為什麼:已讀,無 finding。
- 名詞:已讀,問題併入 F2、F4。
- 協調者裁示:已讀,無 finding。
- 範圍 1、2、3、6、7、8、9:見 F1–F7。
- 範圍 4、5:已讀,除 F2 外無 finding。
- 驗收條款與預期值表:S5、S9、S11 漏了上述情境;其餘已讀,無 finding。
- 不做、依據來源:已讀,無 finding。
- 實務隱患:「失敗」一條不成立(F3)。
  - 併發:併主線時收檔與讀檔相撞,規格已承認。
  - 效能:2 至 3 秒的數字我沒有重量。
  - 資安、個資、金流、對外寄送、不可逆:無新增,掛鉤只讀一個布林值。
- 回退:`Systems/審查證據補取` 的退回法與新記號的交互見 F7,其餘無 finding。
- 連結的 `Systems/工作區瘦身與證據上限` 是要新建的節點,目前不存在。

## 附加圖譜節點判定
- `Systems/審查證據補取`:共用鎖與「先補完上一次」的設計不破壞它的合約。但 F1 的複本、F2/F3 的舊分支會出現「沒取出卻沒有補取入口」的情形,超出它原本的保護範圍。
- `Systems/loop-convergence-recording`:記帳與 `evidence-xz` 行為不受影響,因為瘦身只動磁碟、不改帳與索引。上限的擋下訊息引用 `evidence-xz`,與它「最新一輪不壓」的限制一致。
- `Issues/git-hooks路徑指向樹內_checkout即執行分支碼`:執行分支程式的風險沒有改變;相對路徑另外帶出 F3 第 2 點。

總結:最高等級 major;blocking 共 4 條(F1–F4),另有 3 條 minor。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/slim-workspace/governance/review-reports/新工作區自動瘦身與證據上限/r1-snapshot.md`
- `/Users/enzo/orca/workspaces/lumos-toolchain/slim-workspace/scripts/lumos`
- `/Users/enzo/orca/workspaces/lumos-toolchain/slim-workspace/scripts/evidence_sparse.py`
