severity: major

### F1 變基解過衝突後殘留的 REBASE_HEAD 被當成「還在變基中」,之後的改動會漏推,合併帶進來的也會算錯

severity: major
blocking: 是
依據: repro: 臨時 repo 走「變基衝突 → `git rebase --continue` 完成」,再用 `cf.shoot` 拍快照、改檔、`cf.scan`(git 2.54.0)
```
after finished rebase ops= ['REBASE_HEAD']
write pre-rebase content into g.py -> [] ops= ['REBASE_HEAD']
write pre-rebase content into f.py -> [] ops= ['REBASE_HEAD']
control other content -> [('g.py', 'changed')] ops= ['REBASE_HEAD']
...
conflicted merge (h.py auto-merged) -> [('f.py', 'changed'), ('h.py', 'changed')] ops= ['MERGE_HEAD', 'REBASE_HEAD']
```
引句:「return [n for n in ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply") if (g / n).exists()]」

變基成功結束後,`.git/REBASE_HEAD` 仍然留著,`_ops` 因此一直回報有操作做到一半。兩個後果:

- **漏推**:`_other_sides` 讀 `REBASE_HEAD` 的整棵樹。之後任何檔只要改成那一版的內容,`_judge` 就回「不推」,一個字都不講。例如主線改過 `g.py`,變基完後用指令把它寫回舊內容。
- **算錯**:`state["ops"]` 一直非空,`_judge` 的 `merged` 分支永遠走不到。下次合併衝突時,git 自動合好的 `h.py` 被推成「這條指令期間變了」,而設計是只列檔名。

最小改法:只有 `rebase-merge` 或 `rebase-apply` 資料夾存在時才算 `REBASE_HEAD`。考題補「變基衝突解完之後」這一題。

### F2 查筆記途中被砍,只列名的那些檔既不會推,也不會再被點名

severity: major
blocking: 是
依據: repro: 22 支檔,假 lumos 卡住,`for f in src/f*.py; do echo 2 > $f; done` 後對指令後掛鉤送 SIGKILL,再跑 8 次 `ls`,收集所有輸出
```
✗ PROBE 被砍後每支都有推或點名  (['src/f20.py', 'src/f21.py'], ...)
```
引句:「self.push([r for r in roots if r in self.book.waiting])」

`look` 先把快照往前並存檔,所有只列名的話卻只放在記憶體裡的 `self.say`,要等 `push` 查完筆記才印。超過 20 支而沒排進去的 `f20`、`f21`,快照已經記成看過,被砍後永遠消失。

同一條路上還有:
- 合併帶進來的、太大的、別的會談的、讀不到的(`told` 已存)這幾種名單。
- `take` 裡恢復時的 `lost` 名單(清空後才印)。
- 試了兩次被劃掉的名單。
- `reshot` 的說明(清掉後才印)。

這違反計劃範圍第 5 點「被中途砍掉、一次改太多檔,都要講明白或在下一條指令補推」。S18 只考了待推清單裡的檔。

最小改法:沒印出去的名單存進工作區存檔,`flush` 成功後才清掉。

### F3 平行指令下,存檔裡有待推,時段檔卻記成沒有,之後的指令不會補推

severity: major
blocking: 是
依據: repro: 同一會談開兩個 `Book`。a 存一筆待推;開 b;a 清空待推並存檔;b 再加一筆並存檔;重開一個讀
```
✗ PROBE 待推非空時 waiting 要有這個工作區  (set(), [{'p': 'b.py', ... 'tries': 0, 'rank': 1, 'claim': None}])
```
引句:「if (root in self.waiting) != bool(state["pending"]):」

`self.waiting` 是上次 `reload` 時的舊值,`save` 拿它決定要不要寫「有待推」。指令 B 載入時看到「有」,指令 A 隨後送完、寫了「沒有」,B 再加待推時以為不用寫。之後 `push` 只查 `book.waiting` 裡的工作區,所以沒改檔的指令永遠不會補推。畫面上卻講過「接著的指令會補推」。

重現是直接呼叫 `Book` 做的。⚠ 單一工作區時,真實的時間窗很窄,要落在 B 載入之後、拿到工作區鎖之前;看多個工作區時窗口較寬。我沒有用兩支真的掛鉤程序撞出來。

最小改法:`save` 比對前先在時段檔的鎖裡重讀一次。

### F4 超過 20 MB 的檔,下一條唯讀指令會再報一次「變了」

severity: major
blocking: 是
依據: repro: 一條指令把 `src/big.py` 寫成 21 MB,緊接著跑 `ls`
```
✗ PROBE 唯讀指令不重講太大
第二次(ls)輸出:剛才的指令前後有檔案變了,這則沒有附筆記… 這幾支變了,但太大,沒比對:src/big.py
```
引句:「self.add(p, "big", None)」

剛寫的檔會被 `_racy` 把記下的時間歸零,讓下次重讀內容。一般檔重讀後發現內容相同,不會出聲。大檔沒有內容可比,只要列進候選就直接報一次。結果沒改任何檔的 `ls` 說「剛才的指令前後有檔案變了」,違反「沒改檔的指令不能多話」。

最小改法:大檔不套 `_racy`,或另外記大小、檔案編號與修改時間來比。

### F5 `git am` 套上的改動完全不推

severity: minor
blocking: 否
依據: repro: `git format-patch` 出一個改 `src/f1.py` 的補丁,再用掛鉤包住 `git am -q ../p.patch`
```
✗ PROBE git am 改的檔要推  ('', 'a7c7b9f HEAD@{0}: am: p')
```
引句:「_OWN = ("commit:", "commit (", "cherry-pick:", "revert:", "rebase (continue)", "rebase -i (continue)")」

`am:` 不在清單裡,所以內容等於新的 HEAD 時,被當成合併或切換帶進來的,一字不講。它的性質跟挑選(cherry-pick)一樣,是指令自己套上改動。計劃只列了提交、挑選、撤銷、續行,所以標 minor。改法是加 `"am:"`。

### F6 挑選、撤銷、變基續行算「自己提交」這三項,考題沒守到

severity: major
blocking: 是
依據: repro: 把 `_OWN` 改成 `("commit:", "commit (")`,跑 `-k t_cmdpush_any_way` 與 `-k t_cmdpush_silent_when`
```
36 passed, 0 failed
50 passed, 0 failed
```
引句:「_OWN = ("commit:", "commit (", "cherry-pick:", "revert:", "rebase (continue)", "rebase -i (continue)")」

我只跑了這兩組。另外用 grep 查 `test_command_notes.py`,裡面沒有任何 `cherry-pick`、`revert` 或變基續行的題目,`rebase` 只出現在一題「不推」的案例。改壞之後,同一條指令做的 `git cherry-pick` 或 `git revert` 會安靜不推,而這是計劃〈找變動〉寫明要算的。

最小改法:S1 的寫法清單補這三題。

## 固定席筆記逐條判

以下是依 `scripts/lumos` 的差異與本包內容判的,沒有逐篇打開筆記。

- **有合約行的**(`lumos-cli-lifecycle`、`lumos-cli-read`、`guard-kill`、`bound-tests-gate`):`scripts/lumos` 只動了安裝清單、防護狀態、Codex 重新信任提示、派審附筆記那段。沒碰 re-inject、search、guard kill 與 code-loop check 的邏輯,不影響。
- **`測試假綠形態`**:要求修 bug 的翻紅題帶前置斷言。派審那個修正的考題我沒跑,沒判。
- **`改檔前推播`、`測試執行器`**:判斷函式搬到 `_hookshared.py`,差異上看是原樣搬移。`impact-hook` 的考題我沒跑。
- **其餘只列名的**:本次沒動到它們描述的邏輯路徑,判不影響。

## 角色鏡頭

- **be-api-compat**:舊版 lumos 不認得一次查多支時會退回單支查;`NOTES_API` 不合時講沒推成;存檔欄位不同時重拍並講明。讀碼沒找到問題,混裝情境我沒實跑。
- **be-authz**:沒有新增或改動任何端點,不適用。

## 看過、判為沒問題的

- `scan` 拆成 `_Scan` 幾個步驟,我跟 `5b8dce0c0` 的舊版逐步對過,判斷順序與往前記的順序一致。少掉的那行 `files.pop` 原本就沒有作用。
- 待推清單的認領、重試兩次、序號處理,讀碼沒找到錯。
- 表態記錄裡的兩個 tension 沒有找到能反駁的輸入。
- 這次沒發現要放保密段的資安問題。我沒有專門打 git 防護那一面。

實驗用的臨時目錄已照指定指令刪掉。

總結:6 條,其中 F1、F2、F3、F4、F6 擋,F5 不擋;最該先修的是 F1,只要做過一次有衝突的變基就會長期中招。
