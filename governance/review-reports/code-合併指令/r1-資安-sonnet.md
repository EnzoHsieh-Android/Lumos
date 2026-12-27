severity: major

# 資安審查報告:code-合併指令 r1(資安-sonnet)

### S1 在帶 `GIT_DIR` 的環境跑這支(例如從附加工作樹的 git alias),本該在暫存複本上做的 git 動作全打到使用者的真 repo
severity: major
blocking: 是
引句:「git(room.origin, "fetch", "-q", "--force", url, "+refs/heads/*:refs/heads/*", "+refs/tags/*:refs/tags/*", f"+refs/pull/{number}/head:refs/pr/head")」
file: `scripts/merge_pr.py:505`
依據: file: `scripts/merge_pr.py:296`、`scripts/merge_pr.py:301`、`scripts/cloud_run.py:82`,以及下面的 repro
敘述:

攻擊路徑四件:
- **誰**:使用者本人,或照常操作的 AI。
- **從哪**:任何帶 `GIT_DIR` 的環境。我實測的是在附加工作樹裡用 `!` 開頭的 git alias 呼叫;git 掛鉤裡也會帶。這個使用者平常就在附加工作樹裡工作。
- **送什麼**:合併指令本身,只加 `--check` 也一樣。
- **拿到什麼**:「不動使用者的工作區與參照」這道守衛被走過。
  - 本機未推送的提交被遠端版本強制蓋掉。
  - 本機 `main` 被移到含未合併分支程式的「試算」提交。
  - 目前工作樹的 HEAD 從 `task` 跳到 `main`,工作目錄狀態也被弄亂。
  - 工具照樣印「可以合」,回傳 rc 0。

原因:`merge_pr.py` 的 git 呼叫只靠 `-C <暫存複本>` 指定對象,而 `GIT_DIR` 的優先序高於 `-C`,整支沒有把這組變數拿掉。主程式早就有 `_git_foreign_env`,註解寫的正是「附加工作樹裡掛鉤帶著 `GIT_DIR`,git 會跑到使用者的 repo」,這支沒有沿用。

影響範圍:如果主線分支剛好被某個工作樹取出,而遠端有新內容,`git fetch` 會拒絕,離開碼 2,不會造成破壞。主工作區停在別的本機分支時就沒有這層巧合。

修法方向:`main()` 開頭把 `git rev-parse --local-env-vars` 列出的變數從 `os.environ` 拿掉(`_git_foreign_env` 的做法),再補一支帶 `GIT_DIR` 的測試。

repro: 在自造的小 repo 加附加工作樹 `wt`(分支 `task`);主工作區停在只在本機的分支;`wip` 有一個未推送的提交;遠端用 `git clone --bare` 建。執行 `git config alias.mpr '!python3.14 drive.py'`,再在 `wt` 裡跑 `git mpr`。`drive.py` 只 import 複本的 `merge_pr`,把 `cloud_run._gh_json` 換成固定回應,然後呼叫 `main(["1","--check"])`。
```
== before
refs/heads/local-only 3aeba1a base
refs/heads/main 3aeba1a base
refs/heads/pr 4844cec pr
refs/heads/task 3aeba1a base
refs/heads/wip a32a2b4 UNPUSHED-work
wt HEAD: refs/heads/task
== git mpr
提醒:主線 3aeba1a6f 還沒有檢查結果,不影響這次判斷
試算:主線 3aeba1a6f 加上第 1 號 4844cecdc
  過 ok(0 秒)
可以合(這次只判,沒有合)
rc=0
== after
refs/heads/local-only 3aeba1a base
refs/heads/main 75003fc 試算
refs/heads/pr 4844cec pr
refs/heads/task 3aeba1a base
refs/heads/wip 3aeba1a base
refs/pr/head 4844cec pr
wt HEAD: refs/heads/main
== status
 D x
== reflog wip
3aeba1a wip@{0}: fetch -q --force .../remote.git +refs/heads/*:refs/heads/* ... : forced-update
a32a2b4 wip@{1}: commit: UNPUSHED-work
```

嚴重度說明:派工的錨點把 major 定在執行任意碼、資料外洩、繞過權限、密鑰外露,這條不屬於其中任何一種。我仍給 major,因為它是非刻意、一個指令就走過明列的必守項,而且會蓋掉本機成果(reflog 還救得回來)。

## 逐類結果

**①提示注入**:除上述外沒有發現。
- 會印給 AI 看的外來文字有檢查輸出尾巴、主線提交標題、兩邊都改的檔名、檢查名稱,都經 `_out_clean` 清過。
- 能寫這些內容的只有本倉庫分支的作者,我寫不出成立的攻擊路徑。

**②讀寫與執行越界**:沒有發現可列的洞。
- **在本機執行分支程式**:外來 fork 在抓取與執行之前就被 `isCrossRepository` 擋下;抓回來的頭提交還要等於查到的 `headRefOid`。本倉庫分支的程式以使用者身分執行,沒有沙箱,讀得到絕對路徑的檔;這是計劃寫明的取捨,不另報。
- **環境變數**:跑流程檔步驟時環境從零組起,權杖不會直接傳進去。
- **shell 插值**:`${{ }}` 代入的值是提交編號、主線名、數字和固定字串 `pr`,分支名與標題進不了 shell。
- **合併提交內文**:標題以參數陣列傳給 `--body`,不經 shell。
- **裝工具步驟**:`only:` 受 `[a-z0-9-]+` 限制。它會以使用者的完整環境執行 PATH 上同名程式的 `version`,但我寫不出超出「分支程式本來就會執行」的危害,不列。
- **暫存與捷徑**:`_empty` 對子資料夾改權限前先排除捷徑。
- **密鑰與信箱**:用樣式搜過整份 patch,沒有命中。

**③一步繞過守衛**:只有 S1。流程檔讀取器遇到認不得的鍵、寫法、運算式都判不出,讀碼沒有找到安靜漏掉檢查的寫法。

## 證據包判讀
- E359a4dfc557b(併發):依派工屬範圍外,標誤報。
- E2731d5a88ad1、Ea79c33f8e3c9、Ec0304f39a6e8 與各棧別題:是資源與效能類,跟資安無關。
- 表態記錄裡的 `py-external satisfied`、`py-memory satisfied`:不涵蓋 S1。
- 秘密掃描這次沒跑,我只做了上述的樣式搜尋。

## 限制與清理
- 我沒有跑測試總檔,沒有對真的合併請求跑指令,也沒有推送。
- 有一次實驗指令因為含 `gh` 字樣被審查席守衛整條擋下。我改用 import 模組、替換查詢函式的方式重現,沒有建立任何假的外部程式。
- 臨時目錄 `/tmp/lumos-seat-work/code-合併指令/資安-sonnet` 已用指定的字面指令刪除。
- repo 根只讀。`git status` 裡的兩個未追蹤項目(`docs/.ledger/governance/…ca683bca.jsonl`、`governance/review-reports/code-合併指令/`)在開場快照就有。
