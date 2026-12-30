severity: blocker
**審查結果:** 有 2 條 blocker、6 條 major、2 條 minor。行號指凍結稿 `r2-snapshot.md`。實驗用 git 2.54 開小 repo 跑。

## 發現

**1. 沒有遠端、直接在 main 上工作時,審後改動全部判成「看過」**
severity: blocker
blocking: 是。照字面做,審後改的程式會直接記得過。
引句:「現在的分岔點算不出來時(沒有遠端、又直接在主線上工作)」
- 第 109 行規定沒有遠端時分岔點「含本機主線」。實際呼叫 `_lens_default_base(include_local=True)`,在這種 repo 回的是 HEAD 本身,不是「算不出來」,和第 129 行矛盾。
- 重現:main 上提交 R(送審),再提交一行沒審的改動。分岔點 F=HEAD。F 不在 R 裡,於是跑 `merge-tree F R`;R 是 F 的祖先,合出來的樹就是 HEAD 的樹(實跑兩個 tree 編號相同)。結果是「都看過」。
- 紀錄裡的「分岔點到 HEAD」也是空的。
- 有遠端、直接在 main 上工作、改完先 push 再跑 `code-loop pass`,同樣 F=HEAD,一樣放行。標準級與輕量級沒有任何一步會再比。
- S29 的「沒有遠端」情境正是這一型。
- file: `scripts/lumos:97448`、`scripts/lumos:97416`

**2. 材料含非 UTF-8 位元組時,帶處置清單的那筆帳記不進去,沒有出口**
severity: blocker
blocking: 是。S7 自己舉的 UTF-16 `.cs` 就會走到死路。
引句:「而且兩版都不超過 1 MiB 的檔(例如 UTF-16 存的」
- UTF-16 檔用 `--text` 印出來,含 `FF FE`。實跑解碼:`'utf-8' codec can't decode byte 0xff`。
- Big5 的原始檔不需要第二段,git 本來就當文字,第一段就含非 UTF-8 位元組(實跑確認)。
- `canary record` 帶 `--findings-set` 與 `--snapshot` 時,解不開 UTF-8 就回 2。`quote-check` 也一樣。
- 材料要跟重新產生的逐位元組相同(第 123 行),人不能手改。只要那一輪有發現,補看輪就永遠記不了。
- file: `scripts/lumos:27267-27276`、`scripts/lumos:50207-50212`

**3. 沿用的那組全域參數含 `--literal-pathspecs`,排除卷證資料夾的寫法失效**
severity: major
blocking: 是。照字面做,材料是空的或混進整個卷證資料夾,而且 git 回 0 不報錯。
引句:「第一段是整個 repo、排除卷證資料夾。」
- `_NOTE_REREAD_FP_GIT` 第一項就是 `--literal-pathspecs`,`_note_reread_git` 固定帶上。
- 實跑 `-- ':(exclude)governance/review-reports'`:輸出空,rc=0。
- 實跑 `-- . ':(exclude)governance/review-reports'`:卷證檔照樣全部列出。
- 凍結和判定走同一支,兩邊一起錯,「一字不差」那一步抓不到。
- 拿掉該旗標後,第二段的路徑要逐支加 `:(literal)`,否則 `[id].tsx` 這類檔名會被當成萬用字元。計劃沒交代。
- `merge-tree --write-tree` 配 `--bare` 與這組參數,實跑可用。
- file: `scripts/lumos:80727`、`scripts/lumos:80947`

**4. 沒有 `@@` 的改動不算「一段」,涵蓋核對直接跳過**
severity: major
blocking: 是。沒人拿到的權限變更、改名、空檔新增會算看完整。
引句:「這一輪算人數的席合起來拿到材料的每一段」
- 實跑:`chmod +x a.sh`、100% 改名、新增空的 `empty.py`,三者的差異都只有檔頭,沒有任何 `@@`。
- 定義是「檔頭加一個 `@@` 段落算一段」,這三種是零段。拆席時把它們整個漏掉,仍然「看完整」。
- 整份材料只有權限變更時,任何快照(甚至只有第一行)都算涵蓋。
- 這種檔要定義成「檔頭本身算一段」。

**5. 有一批程式與設定檔,內容從不給席看,卻算看過**
severity: major
blocking: 是。一個空字元或 UTF-16 存檔就讓改動免審。
引句:「凍結與記通過都會列出檔名,算看過,不擋。」
- 第二段只收「副檔名是程式或 `#!`」的檔。`_NODEHOME_CODE_EXTS` 沒有 `.dart`、`.razor`、`.cshtml`、`.csproj`、`.xaml`、`.gradle`、`.psm1`、`.yml`、`.json`。
- 實跑:在 `m.dart` 裡改一行並塞一個 `\0`,差異只剩 `Binary files a/m.dart and b/m.dart differ`。
- 目標專案是 C# 後端加 Kotlin App,UTF-16 的 `.csproj` 或 `.cshtml` 很常見。
- 〈天花板〉只寫了圖片、超過 1 MiB 的程式檔和子模組,沒有揭露這一批。
- file: `scripts/lumos:66366`

**6. 子模組只有未追蹤檔時,永遠停在「還沒提交」**
severity: major
blocking: 是。照字面做,叫人提交,但提交不了。
引句:「工作目錄有還沒提交的已追蹤檔(略過的檔不算)」
- 實跑:`vendor/sub` 裡放一個沒被忽略的 `build.out`,外層 `git status --porcelain --untracked-files=no --ignore-submodules=none` 顯示 ` M vendor/sub`。
- `git add -A && git commit` 回 rc=1,狀態不變。
- 出口其實是清掉或忽略子模組裡的檔,訊息只會說「先提交」。
- 子模組的未追蹤內容應比照「沒追蹤的檔只提醒」。

**7. 分岔點算不出來或用 `root` 時,第 4、5 步和紀錄格沒有定義**
severity: major
blocking: 是。有的照做會壞,有的沒寫。
引句:「材料的起點要是現在分岔點的祖先或同一個。」
- `--base root` 的起點是空樹,不是提交。有遠端時跑 `git merge-base --is-ancestor 4b825dc… HEAD`,回 rc=128(`is a tree, not a commit`)。實作者會落到「git 失敗」或「中間沒審」,而 `root` 是最完整的範圍。
- 有遠端但主線叫 `trunk` 或 `develop`、又沒有 `origin/HEAD`(`git init` 後 `remote add` 就是這樣),分岔點算不出來。第 129 行只講了第 4 步:
  - 第 5 步的「應有的內容」沒有定義。實作者用看過的版本頂替的話,接一次主線就整批列成沒人看過,違反 S4。
  - 通過紀錄的 `base` 和 `content` 沒有值可填。高風險推送檢查要「用 `base` 重算」,缺了或不是提交就擋。
- file: `scripts/lumos:96815-96850`

**8. 有兩個分岔點時只取一個,只接主線也會被擋**
severity: major
⚠(依程式推得,未實跑)
blocking: 是。違反 S4「只接了主線應回都看過」。
引句:「現在的分岔點已經在看過的版本裡時,應有的內容就是看過的版本。」
- `_lens_default_base` 把所有主線候選丟給 `merge-base --all`,有多個結果時由 `_push_pick_base` 只取歷史最長的那一個。
- 例:git-flow 專案,審完後 feature 分支依序併了 `develop` 和 `main` 的熱修,兩個分岔點彼此不是祖先。
- 合併只做「其中一個分岔點 + 看過的版本」,另一條主線帶來的檔全部列成沒人看過。
- 補看一輪可以解開,但這就是裁定說不該逼的重審。
- 第 125 行的「好幾個共同起點時也對」講的是 `merge-tree` 內部,不是這裡的多個分岔點。
- file: `scripts/lumos:97373-97395`、`scripts/lumos:97448`

**9. 沿用的參數組沒有釘住全部差異設定**
severity: minor
blocking: 否。只在凍結與判定之間設定改變時才誤報「判不出」。
引句:「使用者的 git 設定與屬性檔不同、或物件庫變大之後重新產生時,應逐位元組相同。」
- 實跑:`diff.orderFile` 改變檔案順序,雜湊不同。
- 開了改名偵測後,`diff.renameLimit=1` 讓 3 個改名變成 0 個。原參數組用 `--no-renames`,所以沒釘過這一項。
- 要加 `-l<固定值>` 和固定的 `diff.orderFile`;S1 的預期值表也要列這兩項。
- file: `scripts/lumos:80719-80732`

**10. 過渡截止前後的 `at` 取哪個時刻沒講**
severity: minor
blocking: 否。重新補看一輪走得出去。
引句:「過渡只在三個條件都成立時給:迴圈在生效日前開始、現在(機器時鐘)還沒過生效日加 7 天」
- 判定最多跑 180 秒。截止前 1 秒開始判為 `grace`,`at` 依第 180 行是「寫入當下」,會落在截止後。本機記得過,推送檢查卻擋。
- `not-judged` 在生效日那一刻有同樣問題。
- 要寫明判定和 `at` 用同一次讀到的時間,並寫明剛好那一秒算不算在內。

## 固定席節點
- **`Systems/pitfalls-code-loop`**
  - 資安席必派(d6):不影響,高風險補看兩席仍含資安。
  - 簿記豁免:不影響,只是多核一格。
  - 兩條鏡頭範圍 RULE:不影響,計劃沒改席位的審查範圍。
  - 卷證排除掃描:不影響 `pitfalls`。
- **`Systems/loop-convergence-recording`**
  - 寫側引句硬擋:會撞到第 2 條,非 UTF-8 材料過不了。
  - 處置閘九步:不影響,只換提示。
  - 引句判準章 RULE:不影響,沒改判準。
- **`Systems/審過的內容`**:檔案還不存在,是本案要新開的,沒有合約可違反。

## 逐節
- 〈為什麼〉、〈用詞〉、〈需求原話〉、〈重述〉、〈推翻的舊裁定〉、〈不做〉:已讀,無 finding。實測數字與外部網址沒有重驗。
- 〈範圍〉、〈依據來源〉、〈回退〉:已讀,無 finding。
- 〈做法〉:第 1–8 條。
- 〈驗收條款〉與〈預期值表〉:S1 見第 9 條,S4 見第 7、8 條,S7 見第 2、5 條,S8 見第 4 條,S29 見第 1、7 條。
- 〈天花板〉:見第 5 條。
- 〈審計修正紀錄〉、〈驗收方式〉:已讀,無 finding。

## 風險類
| 類別 | 判斷 |
|---|---|
| 併發 | 多會談寫入在範圍外;`merge-tree` 只寫懸空物件,無 finding |
| 效能 | 有整體 180 秒與推送 30 秒上限;大材料耗時沒有重量 |
| 資源釋放 | 不寫新狀態檔,無 finding |
| 回退 | 還原單一提交可行,無 finding |
| 遷移 | 過渡邊界見第 10 條 |

## 清理
我自己那層 `邊界-sonnet/` 已刪。有一個實驗檔寫到了上一層:`/tmp/lumos-seat-work/記通過認看過的內容/u.patch`。派工規定只准刪自己那一層,所以沒動,請編排者收掉。

**總結:最嚴重等級 blocker;blocking 共 8 條(第 1–8 條)。**
