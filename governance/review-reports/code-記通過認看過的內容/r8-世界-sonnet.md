severity: major

## F1 凍結會順手把原專案裡暫時不在的其他工作區登記刪掉

severity: major
blocking: 是

引句:「_isolated_worktree_sweep(root, _REVIEW_COVER_BOX)」

依據:
- 官方文件 https://git-scm.com/docs/git-worktree 說 `prune` 會移除「工作目錄不見了」的工作區管理資料;放在不一定掛著的隨身碟或網路磁碟上的工作區,要靠 `lock` 保護。
- 我們的函式:`_ReviewCoverBox.__init__` 呼叫 `_isolated_worktree_sweep`。只要清到任何一個殘骸,後者就在原專案跑 `git worktree prune`,沒帶 `--expire`。
- 舊版 3635fc65 的 `scripts/lumos` 搜不到這行呼叫。

重現(在自己造的小專案):
1. `git worktree add ../wt-side side`,在裡面 `git add g.py`,先不提交。
2. `mv wt-side wt-side-away`,模擬隨身碟沒掛上。
3. 在 TMPDIR 放一個舊的 `lumos-cover-old` 目錄(mtime 設成 2026-01-01)。
4. 在主工作區跑 `lumos code-loop freeze --out governance/review-reports/code-x/m.txt --repo <專案>`。

實跑輸出(路徑已縮短):
```
== 凍結前
…/wt      3e7a5a7 [feat]
…/wt-side 5d28361 [side] prunable
wt-side                                  ← .git/worktrees 的內容
材料寫好了:governance/review-reports/code-x/m.txt(10 行,…)
== 凍結後
…/wt 3e7a5a7 [feat]
ls: …/wt/.git/worktrees: No such file or directory
fatal: not a git repository: (null)      ← 目錄搬回原位後跑 git status
```

失敗情境:
- 前提有兩個。一是暫存區有超過一天的 `lumos-cover-*` 殘骸:被強殺時收尾不執行,`weakref.finalize` 遇到預設的 SIGTERM 也不會跑(這句是依 Python 行為推斷,未實測),而且殘骸可以來自別的專案。二是某個工作區暫時不在。
- 兩個都成立時,只是凍一份材料(記通過、`loop next` 會建隔離環境時走同一段,這兩條路未實跑),那個工作區的索引(含已 add 未提交的內容)、HEAD 與操作紀錄就被刪掉。
- 如果它停在游離 HEAD,那些提交之後可能被 gc 清掉。
- 這也違反計劃寫的「原專案的物件庫、參照、設定、索引都不寫」,以及 S44 的「原專案的 `.git` 應一個檔都沒變」。

建議:盒子底下沒有 `wt`,清盒子時不該碰 `git worktree prune`。可以讓清掃只在真的處理過 `wt` 時才 prune,或盒子另寫一支只刪目錄的清掃。

歸因:這次修補弄壞的。清掃函式是既有的,但把它接到凍結與判定上是這次新增。

## F2 原專案借用鏈在第 6 層時,git 本身能用,隔離環境卻判不出

severity: minor
blocking: 否

引句:「(top / "objects" / "info" / "alternates").write_bytes(b'"' + where + b'"\n')」

依據:
- git v2.54.0 的 `odb.c`(https://raw.githubusercontent.com/git/git/v2.54.0/odb.c):`if (sources.nr && depth + 1 > 5)` 就印 `ignoring alternate object stores, nesting too deep`。
- 隔離環境借原專案的物件庫,等於在原有的借用鏈上多加一層。
- 重現:`git clone --shared` 一路串下去。第 6 個複本裡 `git log --oneline -2` 正常,跑 `code-loop freeze` 則得到:

```
code-loop freeze:git 做不下去(git merge-base:error: …/c1/.git/objects: ignoring alternate object stores, nesting too deep
fatal: Not a valid commit name 2fb670b7…)。照 git 的訊息修好(權限、磁碟空間、壞掉的物件)再跑一次
```

失敗情境:方向是擋下,不會漏看。但正常可用的專案記不了通過,提示的修法(權限、磁碟、壞物件)也不對。這種深度很少見。

歸因:這次修補弄壞的(舊版直接在原專案跑)。

## 查過、沒發現問題的

以下除註明外都是在自建小專案實跑,比對材料的 sha256。這個小專案只有一支文字檔改一行,覆蓋面有限。

- **系統設定**:Apple git 有一份 Xcode 內建設定(`credential.helper`、`init.defaultbranch`)。帶 `GIT_CONFIG_NOSYSTEM=1` 後 `git config --list` 是空的,沒有穿透。
- **環境變數**:`LANG`、`LC_ALL`、`LANGUAGE`、`TZ`、`COLUMNS`、`NO_COLOR`、`EDITOR`、`PAGER`、`GIT_DIFF_OPTS`、`GIT_EXEC_PATH`、`DEVELOPER_DIR` 各換過,材料都是同一個值。
- **git 版本**:本機兩個 git 都是 2.54.0,跨版本的預設值差異**未能實測**。
- **commit-graph、multi-pack-index、repack**:材料不變。
- **本機 `info/attributes`**:寫入 `-diff merge=union eol=crlf working-tree-encoding`,材料不變。
- **同時 gc**:我們不往原專案寫物件,盒子只活一次指令。官方警告的情況是來源清掉被借的物件,缺了會走判不出。這條只讀程式,未實跑併發。
- **路徑含特殊字元**:寫法是 C 式引號跳脫。含中文的路徑實跑正常;引號與換行由 S44 的測試涵蓋,我沒重跑。
- **部分複製**:`blob:none` 與 `tree:0` 兩種複本各缺 2 個物件,補抓後材料與完整複本逐位元組相同。多加一個空的 promisor 遠端也照樣成功,但沒驗證它排第一時的情形。
- **補抓失敗**(只讀程式):遠端拒收、斷線、逾時時,`_have` 會再查一次大小,缺就丟 `lost`,不會少一塊卻放行。物件分散在兩個遠端時會判不出,方向偏擋。
- **提交進專案的屬性檔**(只讀程式,未實跑):
  - `merge=union` 或 `merge=ours`:盒子的自動合併跟真實合併不同,檔案會多列。
  - `-merge`:盒子能乾淨合出、人手解的結果又剛好相同時不列,內容仍是兩邊的機械組合。
  - 換行與工作樹編碼:比的是庫裡的內容,不受影響。
  - LFS 與子模組:只看得到指標或提交編號,跟舊版一樣。
- **同類工具**:
  - GitHub 在共同起點帶進新變更時也會作廢核可(https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches),比我們嚴。我們只接主線就沿用,是計劃裡的明確取捨,語意衝突不在這道檢查的範圍。
  - GitLab 用 patch-id 判斷(https://docs.gitlab.com/user/project/merge_requests/approvals/settings/,這頁我只看了搜尋摘要),上下文行變動會誤作廢(https://gitlab.com/gitlab-org/gitlab/-/issues/435870)。我們比整棵樹,沒有這個問題。
  - Gerrit、range-diff、Phabricator 這次沒另外查。

沒跑任何測試。我自己那一層暫存目錄已用指定的字面指令刪掉。

Sources:
- [git-worktree](https://git-scm.com/docs/git-worktree)
- [git v2.54.0 odb.c](https://raw.githubusercontent.com/git/git/v2.54.0/odb.c)
- [GitHub protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- [GitLab approval settings](https://docs.gitlab.com/user/project/merge_requests/approvals/settings/)
- [GitLab issue 435870](https://gitlab.com/gitlab-org/gitlab/-/issues/435870)
