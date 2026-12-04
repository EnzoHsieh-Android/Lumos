severity: minor

**重要事故先講**:我自己的 Bash 在建臨時目錄失敗後,一串 git 指令落在編排者的工作樹 `/Users/enzo/orca/workspaces/lumos-toolchain/shearwater`(分支 `EnzoHsieh-Android/lumos-frontier-research-survey`),動到了它。已還原,但請編排者複驗。

- **動到的東西**:
  - 在該分支上建了 m1 提交。
  - 另開本機分支 `feat`,在上面建 f1、f2、m2 提交。
  - 試著合併 main,停在衝突。
  - 在共用 git 目錄建了 `refs/remotes/origin/{main,feat,HEAD}`(這個 repo 原本沒有 `origin` 遠端)。
  - `docs/.governance-log.jsonl` 的未提交改動被 `commit -a` 收進了 f2。
- **還原做法**:
  - 先 `merge --abort`,再 `reset --hard` 回 `11952c06f`。
  - `docs/.governance-log.jsonl` 從 f2 提交取回,內容是兩行 11952c06f 的紀錄。
  - 刪掉 `feat` 分支與三個 `origin/*` ref。
- **還原後狀態**:`git status` 只剩 ` M docs/.governance-log.jsonl`,HEAD 在 `11952c06f`,跟開場快照一致。stash 沒碰。
- **兩點請複驗**:
  - 那兩行是不是原本就有。判斷依據是它們指向 `11952c06f`,也就是原 HEAD,所以應是原本就在的。
  - 我的提交會觸發提交掛鉤,可能寫了被忽略的本機帳(`GOV_LOCAL_LOG` 之類),我沒去查。

## 審查結果

### F1 作者自報的行為變化屬實:非 main 分支、沒主線也沒遠端時,本機 check 改成從空樹算
severity: minor
blocking: 否
file: `scripts/lumos:86693`(`_codeloop_default_range`),`scripts/lumos:73179`(`_push_range_start` 的 `_push_no_mainline`)
引句:「if start == _EMPTY_TREE_SHA:」
場景:repo 只有 develop、沒有 main/master、沒有遠端時,`_push_range_start` 傳回空樹,範圍變成整個 repo。原本 `_codeloop_default_base` 回 None,走 fail-open 放行。
重現:未能重現,我只讀碼確認了這條路徑。
歸因:未判定(沒跑修前版本)。作者自己已揭露,計劃沒寫。
判定:只會多擋、不會少擋,所以降為 minor。

### 已驗證主張(零 blocker/major)

**① 推送範圍起點(掛鉤 `pp_block_range_for` 加 `push-range`)**

我在臨時 repo 用 `push-range` 逐形狀實跑,另外讀碼確認:

| 形狀 | 結果 |
|---|---|
| 合過主線的一般增量 | 起點是主線分岔點,不含主線帶進來的別人改動 |
| amend 後 force-push,舊值本機找得到 | `舊值..頂端`,跟改動前的範圍一樣 |
| 頂端已在主線上 | `頂端..頂端`,空範圍,沒有新東西可擋 |
| 本機分支推到遠端 main(遠端名吻合) | 目標那條候選被跳過,回遠端舊值 |
| 舊值本機找不到 | 掛鉤有 `git cat-file -e` 早退,仍走空樹,沒變鬆 |
| 推標籤 | 早退,維持原行為 |

- **變窄的部分**:push-range 的起點只會落在主線祖先上,所以範圍只少掉主線提交,沒少分支自己的提交。
- **沒實跑到的形狀**:分離 HEAD(掛鉤讀 stdin 的 ref,不受簽出影響)、一次推多個 ref(各 ref 各自問一次,迴圈讀碼沒找到洞)。
- **效率**:每次推分支都多 fork 一次大型 python 的 push-range,屬於預期成本。

**② 修補(d44baf459 → 8ba106506)**

- **`_codeloop_default_range` 拿掉恆假子句**:等價,因為版本不是 HEAD 時 `branch` 已是 None。
- **盲判樣板讀後備票**:讀碼確認,`--missing` 現在跟 check 讀同一份票。新測試 `③b` 蓋這點。
- **證據平移邊界**:新增的 `④c` 含端點案例涵蓋四個端點。
- **pass 擋下訊息**:不再說範圍一律是主線分岔點。

`python3.14 scripts/test_lumos.py -k finish_order` 在我的副本(8ba106506)11 passed、0 failed。我只跑了這一組,沒跑盲判、證據平移、掛鉤範圍那幾組測試。

**③ 圖譜鏡頭**

- **固定席節點**:鏡頭沒附,我沒讀 `r2-impact.txt` 前 8 篇的合約行,所以不聲稱逐條判過。
- **事故形態**:這份 diff 只動掛鉤範圍起點、過期原因句、盲判票來源,沒碰簿記白名單與 `_BOOKKEEPING_FILES` 的判法。我讀碼的結論是 `_codeloop_record_valid_ex` 的重構行為等價:簿記檔全數時仍走程式檔判斷,判不了仍回「判不了」。
- **未判定**:這條是讀碼,沒用測試對照修前版本。

**④ 其他**

- 我讀到一個極窄邊角:`_codeloop_local_push_old` 用 `endswith("/"+branch)` 取遠端名,在 `push.default=upstream` 且追蹤名跟本機名不同時(例如本機 `b` 追蹤 `origin/a/b`),遠端名會被切成 `origin/a`。未重現,不列為 finding。

**三問答覆**

- **原問題的修復效果行為證據**:`push-range` 實跑加上 `finish_order` 測試,僅限上列形狀。
- **修補處的正常、錯誤、相鄰路徑**:讀碼加那一組測試,沒有別的組。
- **新發現的修前修後結果**:只有 F1,修前未跑,未判定。

總結:整份最高等級 minor
