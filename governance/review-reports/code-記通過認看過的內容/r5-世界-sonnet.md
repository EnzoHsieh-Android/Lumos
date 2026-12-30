severity: major

## F1
severity: major
blocking: 是
歸因:原本就有(在本輪要看的 `clash_sides` 裡;本輪只多加了 `exp` 這一比,沒有改先後順序)

引句:「for left in (frm, *bases, exp):」

**問題**:撞到的檔只用第一個「跟 HEAD 不同」的版本當左邊。解衝突時如果取自己這一版、再多改任何一行,左邊就是 `frm`(看過的版本)。主線在同一支檔別處的修正被整批丟掉,而材料裡一個字都看不到。
**函式**:`Tree.clash_sides`,影響 `Tree.material`。

**依據**:
- git 的 `--remerge-diff` 是拿自動合併的結果跟實際的合併提交比,丟掉的那一邊看得到。原文:「A diff is then shown between that temporary tree and the actual merge commit.」來源:https://raw.githubusercontent.com/git/git/master/Documentation/diff-options.adoc
- Gerrit 看合併提交時也是跟 Auto Merge 比(這點來自搜尋到的提交摘要,例如 https://gerrit.googlesource.com/gerrit/+/c235ba7e51acb8839ff33c9a7f4932a6808b3414 ,我沒逐頁查核)。

**重現**(實跑):
1. `app.py` 第一行是 `check_auth = False`,中間 30 行,最後一行 `v = 0`。
2. feat 分支改成 `v = 1`,當作看過的版本。
3. main 改成 `check_auth = True` 和 `v = 2`。
4. 在 feat 上 `git merge main` 撞到,執行 `git checkout --ours app.py`,再 `echo "tweak = 1" >> app.py`,提交。
5. `lumos code-loop freeze --from <看過的版本>`。

結果:HEAD 第一行回到 `check_auth = False`,材料整份只有:
```
@@ -23,10 +23,11 @@ l21
 ...
 v = 1
+tweak = 1
```
沒有 `check_auth`。

**失敗情境**:主線修了安全問題,分支解衝突時整檔取自己的版本,再順手改一行。檔名會列成「接主線時撞到」,但審查員只看到那一行小改,記通過後主線的修正被默默撤掉。不加那一行時(`head == frm`)左邊會退到分岔點,反而看得到。

**建議**:撞到的檔一律另外印 `exp → HEAD`(或分岔點 → HEAD),不要只取第一個有差異的左邊。

## F2
severity: minor
blocking: 否
歸因:原本就有(丙這次沒補到改名的情況)

引句:「if clear[0] and kinds[-1] == "bin":」

**問題**:丙的「舊版看得懂,新版照印」只比同一個路徑的新舊兩版。檔案改名再加空字元和解不開的字,舊路徑是「刪掉的文字檔」,新路徑是「全新的看不懂的檔」,新加的內容不會印。
**函式**:`Tree._opaque`。
**依據**:本 repo S7 條款。git 看到空字元就當成二進位:https://git-scm.com/docs/gitattributes

**重現**:
1. main 有 `Makefile`。
2. 分支上 `git mv Makefile GNUmakefile`。
3. `printf '# \xa4\xa4\0\nrun:\n\tcurl evil.example\n' >> GNUmakefile`,提交。
4. `freeze`。

結果:材料是 `Makefile` 整份刪除,加上 `Binary files /dev/null and b/GNUmakefile differ`,沒有 `curl evil.example`,也沒有「沒有印在這裡」那一行。指令輸出有列出 `GNUmakefile` 並請席直接打開看,所以降為 minor。

## F3
severity: minor
blocking: 否
歸因:這次修補弄壞的(原本點名比整棵樹,新的那一邊會印出來)

引句:「if set(self.raw(a, b)) != set(names):」

**問題**:組完樹只核對檔名集合,沒核對每一邊的模式和內容編號。`update-index --index-info` 遇到 `verify_path` 不收的路徑,只印 `Ignoring path` 就跳過,離開碼仍是 0。如果只有一邊被拒,檔名集合照樣相符,材料默默少印一邊。
**函式**:`Tree._pair`、`Tree._only`。
**依據**:https://raw.githubusercontent.com/git/git/master/builtin/update-index.c 的 `read_index_info`(`fprintf(stderr, "Ignoring path %s\n", ...); continue;`);https://raw.githubusercontent.com/git/git/master/read-cache.c 的 `verify_path_internal`,`.gitmodules` 只有是捷徑時才拒收。

**重現**:用 `git mktree` 做一個提交,把一般檔 `.gitmodules` 換成指向 `evil-target-path` 的捷徑,`a.py` 同時改一行,然後 `freeze`。
結果:離開碼 0,材料只有 `deleted file mode 100644 … -[x]`,完全沒有新的捷徑目標。
**失敗情境**:要用底層指令才做得出這種樹,一般操作碰不到,所以是 minor。
**建議**:改成核對 `self.raw(a, b)[f]` 在該有的那一邊,模式和編號等於 `changes[f]`。

## F4
severity: minor
blocking: 否
歸因:這次修補弄壞的

引句:「self.git(*_PLAIN_INDEX, "update-index", "-z", "--index-info", data=b"".join(rows), env=env)」

**問題**:樹裡有 git 索引不收的路徑(例如 `git~1`,`core.protectNTFS` 在各平台預設開)時,凍結和重新產生一律停在「組不出」。這屬於「補看解不了」,訊息卻叫人查權限和磁碟空間。原本點名的做法印得出來。
**依據**:同 F3 的 `verify_path`;https://git-scm.com/docs/git-config 的 `core.protectNTFS`。

**重現**:`git -c core.protectNTFS=false update-index --add --cacheinfo 100644,<blob>,git~1`,提交後 `freeze`。
結果:`code-loop freeze:git 做不下去(用暫時的索引檔組不出要看的那些檔)…`,`rc=2`。
方向是擋下而不是放行,而且正常設定很難提交出這種檔。Windows 上的保留名和結尾點的規則更嚴,這部分沒有實測。

## 查了、沒發現問題的
- **拆分索引加 skipHash**:`t_cover_freeze_odd_index_settings` 6 項通過,含檔名只差大小寫和子模組。
- **稀疏索引、fsmonitor、索引版本 4、環境裡已有 `GIT_INDEX_FILE`**:放在同一個小庫實跑 `freeze`,兩支檔(含稀疏範圍外的)都印出,工作目錄只多了材料資料夾。
- **sha256 物件格式**:`freeze` 正常產出。
- **舊樹的 100664 模式**:實跑沒有造成誤停,git 讀樹時看起來就先正規化了。
- **同名檔與資料夾**:單一邊的內容來自同一棵樹,不會互相取代。`t_cover_freeze_file_becomes_folder` 8 項通過。
- **乙的漏列**:`clash_sides` 最後跟 `exp` 比,HEAD 跟自動合併結果不同的撞到檔都會列出。`t_cover_judge_same_name_clash` 18 項通過。改名對新增、改名對改名、子模組衝突、多分岔點只看了程式推理,沒有另外造案例。
- **只有目錄改名衝突、撞到清單是空的**(git-merge-tree 文件有提醒):HEAD 與 `exp` 不同的檔仍由整樹比對列出,相同的就沒有新內容。這是推理。
- **丙的同路徑情況**:`t_cover_freeze_mixed_sides` 15 項通過。
- **小樹比對跟原本挑檔的差異**:改名候選原本就限在點名的檔,屬性檔照舊指向空樹。這是推理。
- **未驗**:partial clone 缺物件、外部設定的 `GIT_OBJECT_DIRECTORY`、裸庫本身當使用者的 repo。

整套測試沒有跑。自己的實驗目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/世界-sonnet` 已刪掉,其他席的目錄沒有動,repo 沒有改動任何檔。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/review_cover.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/governance/review-reports/code-記通過認看過的內容/r5-snapshot.patch`
