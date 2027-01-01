severity: major

上一輪那條重大已經收掉:三個原案例修前 rc=0、修後 rc=1,訊息含「主線上還有」。但這次修補多了一種誤擋:開發線的分支只要併回過發版分支,就會被發版分支上的舊設定擋住。

### F1 併回發版分支的開發線分支,被發版分支上的舊設定擋住
severity: major
blocking: 是
file: `scripts/lumos:118275`
引句:「seen += r.stdout.split()[:1]」
依據: repro: `python3.14 <修前或修後的 scripts/lumos> choice-ci --diff 0000000000000000000000000000000000000000..<頂端> --push-remote origin --pushed-ref <ref> --repo <複本>`
```
布局:預設分支 develop;master 分出時宣告了 C#;develop 之後收下「拿掉宣告」;master 有一支熱修 .cs
A 功能分支(自 develop)併回 master,開合併請求 refs/pull/1/merge
  修前 rc=0「這次不用處置(C#:沒有宣告 C# 測試平台)」
  修後 rc=1「C# 的測試平台宣告在這次改動裡被拿掉或換掉了,主線上還有」
B develop 併回 master 後直接推 refs/heads/develop
  修前 rc=0;修後 rc=1(同一句)
E develop 後來加了 skip_dirs app/src/dbg(已收下),功能分支併回 master
  (行程內呼叫 _choice_ci_push_range 後叫 _choice_skip_dirs_at)
  ALSO=[master 頂端]
  skip_dirs(修後): []
  清空 ALSO(只看可信版本,同修前): [('app','src','dbg')]
```
- **哪一段壞**:併回之後,頂端跟 `origin/master` 的分岔點就是 master 頂端。它不是可信版本(develop)的祖先,所以被放進 `_ALSO_MAINS`。
- **為什麼錯**:那一版的宣告只是從很早的共同歷史沿用下來的,不是比 develop 新的決定。結果是 develop 已經正式拿掉的宣告又算「被拿掉」(A、B),develop 已經收下的排除資料夾也不生效(E)。
- **後果**:每次把 master 併回 develop 的合併請求都可能紅,直到 master 也做同樣的改動。出路只有先改 master,再併回來。
- **跟要保住的行為衝突**:r7-behavior-cases 寫「預設分支已經收下拿掉宣告之後,分支不會一直被擋」。新考題的對照組只測了沒併回 master 的分支。
- 歸因:這次修補造成。

### F2 「已知限制」沒寫到發版合併請求會一直紅
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/選擇點雲端補查_計劃.md:354`
引句:「那一次可能紅一次(歷史上看不出是同一個改動),下一次推就不會」
依據: repro: 同上指令,ref 用 `refs/pull/2/merge`,頂端是 develop
```
develop 拿掉宣告、改了一支 .cs,開 develop→master 合併請求
修前(origin/HEAD=develop)rc=0「頂端已在主線…不適用」
修後(origin/HEAD=master)  rc=1「…主線上還有」
```
- 這句只講直接推 master「紅一次」。走合併請求發版時,不是下一次就好,要先單獨把「拿掉宣告」進 master、再併回 develop。
- 擋本身符合「跟要進的分支比」的裁定,錯的是說明範圍。
- 歸因:這次修補造成。

### F3 另看版本 git 讀不到就要擋的那幾條,沒有考題
severity: minor
blocking: 否
file: `scripts/lumos:113375`
引句:「但另看的任一版 git 讀不到就整個算讀不到(不當成沒宣告過)」
依據: file: `scripts/lumos_tests/test_choice_cloud.py:519`
- 把 `_choice_told_before` 的 `if mst == "git-failed"` 那兩行拿掉,git 失敗的那一版會回空集合,也就是當成沒宣告過而放行。
- `_choice_ci_seen_mains` 的兩個 `return fail` 也一樣。
- `t_choice_ci_removed_anywhere` 的案例沒有一個讓 git 失敗。`lumos_tests` 裡也沒有任何地方提到這三個新名字。
- 這是讀考題碼推演的,沒有實跑改壞,屬未能重現,所以從 major 降一級。
- 歸因:這次修補造成。

### F4 合併請求改比目標分支後,訊息與說明仍寫「預設分支」
severity: minor
blocking: 否
file: `scripts/lumos:118263`
引句:「跟預設分支沒有共同祖先(或 git 沒跑成),不知道設定該讀哪一版」
依據: file: `scripts/lumos:118268`
- 合併請求開向 master 時,`origin/HEAD` 被設成 master,這句錯誤講的「預設分支」其實是目標分支。
- `_choice_ci_seen_mains` 的說明寫「預設分支後來已經自己收下那次拿掉」,實際比的是可信版本,它可能是沒人保護的目標分支。
- 歸因:這次修補造成。

### 逐項查核
- **上一輪重大**:已修復。合併請求、直接推 master、宣告只在 master 三例,修前 rc=0、修後 rc=1。強制推送那例只讀碼與考題,沒有實跑。
- **重構 `_choice_skip_dirs_ref`、`_srcset_decl_ref`**:讀碼看,`_ALSO_MAINS` 空時迴圈不執行,回傳與警告不變。ok、沒有設定檔、讀不懂、git 失敗四種沒有逐一實跑。
- **全域殘留**:寫入點只有 `cmd_choice_ci`,開頭清空、結束不清。命令列一次一個程序,讀碼沒看到會影響別的檢查。
- **流程那一步**:開向 master 的行為見 F2。開向另一條功能分支的取捨,計劃已寫,不重報。目標分支在複本裡不存在時,讀碼是不改 `origin/HEAD`,沒有實跑。
- **一般專案(預設 main、分支從 main 出去)**:讀碼看分岔點是可信版本的祖先,會被扣掉。沒有實跑,屬未判定。
- **新考題改壞**:只讀碼推演,沒有實跑。

### 固定席與證據包
- **`lumos-cli-lifecycle`(re-inject 合約)、`lumos-cli-read`(search 合約)、`guard-kill`(rc 與 JSON 合約)**:修補沒有碰這些函式,不影響。
- **`bound-tests-gate`**:沒有改合約綁定或 code-loop check,不影響。
- **`pitfalls-code-loop`、`專案檢查總表`、`code-loop守衛main-direct盲區`**:流程範本只改了 `DEFAULT_BRANCH` 的取值與註解,代碼審判定步驟沒動。
- **`測試執行器` 與只列名的其餘節點**:修補只在既有測試分檔加一支考題、改一段說明,沒有改它們描述的行為。只列名的節點我沒有逐篇打開。
- **新增殘留**:沒有新增。新的全域清單 `_ALSO_MAINS` 不是索引或問答列。
- **證據包**:0 筆,沒有要逐條答的。秘密掃描標為部分完成,有 1 支檔沒看到。

臨時目錄已刪,repo 沒有改動。

最高等級:major
