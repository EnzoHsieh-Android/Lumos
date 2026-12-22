severity: major

### F1 照文件「做成 git 追蹤得到的檔」去共用設定,閘照樣安靜放過

severity: major
blocking: 是,照文件做會做出「閘說乾淨、該抓的沒抓」的接法
引句:「要共用設定就把那一份複製進 repo 提交，或做成 git 追蹤得到的檔。」
依據: repro: 臨時 repo 裡放一條指到 repo 外共用設定的 symlink `base.yml`(git 以 mode 120000 追蹤並提交),`.swiftlint.yml` 寫 `parent_config: base.yml`,共用設定開 `force_unwrapping`;加一個強制解包後分別直接跑 `swiftlint lint --quiet` 與 `lumos lint-new --diff "HEAD..$(git stash create)"`。submodule 版同樣做法,`parent_config: cfg/base.yml`。
```
120000 1130c134… 0	base.yml
== K direct
…/K/Sources/App/App.swift:4:21: warning: Force Unwrapping Violation … (force_unwrapping)
== K gate
✓ HEAD..096b1c3a… 沒有新增的告警(狀態 clean)   rc=0
== L direct (submodule)
…/L/Sources/App/App.swift:4:21: warning: Force Unwrapping Violation … (force_unwrapping)
== L gate
✓ HEAD..f8089491… 沒有新增的告警(狀態 clean)   rc=0
```
歸因:有證據的修復回歸(錯的補救建議是這次新增的)。修前的文件沒有 `parent_config` 這一段,查法是看修補差異的 `SKILL.md` hunk;閘漏掉它的行為修前就有。修後用上面的重現確認照新建議做仍然漏。

失敗場景:團隊用 git submodule 或 symlink 放共用的 SwiftLint 設定,這兩種都是「git 追蹤得到」,也符合上一句「在這個 repo 裡、而且提交過」。照第 3 步驗,加 `try!` 是預設規則,會被擋,使用者以為接好了。之後共用設定開的規則全部不生效。

建議:改成「一定要是這個 repo 裡提交的一般檔案;symlink 與 submodule 都不行」。若要保留別的做法,先實跑證明。

### F2 「這次沒有檢查」不只代表沒改到 .swift 檔

severity: minor
blocking: 否,輸出同一行帶有真正原因
引句:「它不收還沒加進 git 的新檔，所以要改既有的檔。跑出來說」
依據: repro: 宣告檔存錯名字(`.lumos/lint_project.json`),改一支已提交的 `.swift`,照第 3 步跑。
```
這次沒有檢查,是刻意的:這個專案沒有宣告任何檢查工具(…)(狀態 no-config)
rc=0
```
歸因:有證據的修復回歸。這句解釋是本次新增的,修前沒有。

第一次接最容易犯的錯是宣告檔放錯位置或名字,文件卻叫人去查有沒有改到 `.swift`。`no-config` 的訊息也只提 `lint.json` 與 `lint-deps.json`。建議寫成「看冒號後面的原因:no-files 是沒改到已提交的檔,no-config 是宣告檔沒放對」。

### F3 第 3 步若挑到測試目錄的檔,會得到「乾淨」

severity: minor
blocking: 否,要剛好挑到測試檔才會遇到,而且是閘的既有行為
引句:「在一支已經提交過的 `.swift` 檔加一個 `try!`，**不要提交**」
依據: repro: 在 `Tests/AppTests/AppTests.swift` 加 `try!` 後照第 3 步跑。
```
✓ HEAD..eff51401… 沒有新增的告警(狀態 clean)   rc=0
```
歸因:有證據的原有漏查。修前的驗法(提交後 `--diff HEAD~1..HEAD`)在同一種檔上實跑也是 `clean rc=0`。

使用者會以為沒接好。文件〈已知的洞〉與「改到的檔新增的告警不分等級都擋」也沒提測試路徑的檔預設不擋。建議第 3 步寫「挑一支不在測試目錄的檔」,並在已知的洞補一句。

### F4 驗法照過,但抓不到內附的舊工具,SKILL 的順序還把更新排在後面

severity: minor
blocking: 否,印出的建議把更新放在第一步,照那份做不會踩到
引句:「**先更新專案內附的工具**：專案裡有自己的 `scripts/lumos` 時，推送前跑的是那一份。」
依據: repro: 用 `6ce56aafa^` 版的 lumos 與現版各跑第 3 步。
```
舊版:✓ HEAD..96368eca… 沒有新增的告警(狀態 clean)  rc=0
現版:擋下 … [force_try]                            rc=1
```
歸因:有證據的修復回歸,只限文件順序。這段是本次新增的,放在三步之後;舊版漏報本身修前就有。

`SKILL.md` 照 1、2、3 讀下來,第 3 步用的是 PATH 上的 `lumos`,會看到「擋下」。推送時跑的卻是內附舊版,一直說乾淨。建議把更新提到三步之前;內附工具的專案,第 3 步改跑 `python3.14 scripts/lumos lint-new …`,驗到的才是推送用的那一份。

### F5 新斷言守不住「不要提交」

severity: minor
blocking: 否,退回舊的 `HEAD~1` 驗法仍會被抓到
引句:「for where, txt in (("建議文字", m._swift_lint_advice()), ("技能文件", sect)):」
依據: repro: 在臨時複本把建議文字的「不要提交,」改成「提交後,」,把 `SKILL.md` 的「**不要提交**」改成「**然後提交**」,跑 `-k t_swift_lint_template_valid`。
```
9 passed, 0 failed
```
歸因:有證據的原有漏查不適用,這是本次新增斷言的缺口,歸為未判定(修前沒有這條斷言可比)。

提交之後 `git stash create` 印空字串,範圍變成 `HEAD..`,實跑只會回「這次沒有檢查」。S4 寫的是「兩處教的驗法都不用提交」,斷言只檢查指令字串與沒有 `HEAD~1`、`reset --hard`。建議加驗兩處都含「不要提交」。

### F6 C# 那節仍教開分支再提交的驗法

severity: minor
blocking: 否,不在這次修補的檔案裡
引句:「C# 那節教的開分支也過不了同一道掛鉤」
依據: file: `skills/csharp-idioms/SKILL.md:182`
歸因:有證據的原有漏查。該行修前修後相同,本次修補差異沒有碰它。

計劃自己寫明這個教法在初始化過的專案走不通,技能文件仍寫「開一個分支加一條沒用到的變數,跑 `lumos lint-new --diff main..HEAD`」,也沒看到掛帳。這一點我只依據計劃的說法,沒有自己裝掛鉤實跑。建議一併改,或立一篇 Issue。

## 驗過成立

**第 3 步照抄實跑**(自造小 repo,swiftlint 0.65.1)
- 宣告檔沒提交:擋下。工作目錄、提交歷史、暫存清單沒有變。
- bash 與 zsh 引號都可用;在子資料夾執行也擋下。
- 沒有任何改動:`no-files`。
- 新檔未 `git add`:`no-files`,與文件說的一致;`git add` 後擋下。
- 第一個提交還沒有:`env-unavailable`,rc=3。
- 合併衝突中:`git stash create` 失敗,結果是 rc=3,沒有假裝乾淨。
- 沒追蹤的 `.swiftlint.yml` 停用 `force_try`:閘仍用預設規則擋下,與「沒提交的設定檔不生效」一致。

**其他文件宣稱**
- `parent_config` 指到 repo 外:該抓的放過、該關的反而擋,屬實。`child_config` 指到被忽略的檔:漏抓屬實。
- 舊版內附工具一直說乾淨:屬實(F4 的輸出)。
- `lumos update` 會更新專案的 `scripts/lumos`:讀 `cmd_update`、`_vendor_toolchain`、`_vendored_pending` 確認,來源與專案內容不同就 `copy2` 覆蓋。沒有實跑。

**測試**
- `t_swift_lint_template_valid`、`t_init_kotlin_lint_hint`、`t_init_swift_lint_hint` 全過(9、10、9 條)。
- 測試骨架抽共用後,Kotlin 那支的檔案內容、暫存目錄前綴、`git init` 與覆蓋順序都沒變。

**沒做的事**
- 全套測試、真的推送、pre-push 掛鉤都沒跑。
- 派工單寫明鏡頭計算超時、沒附固定席筆記,所以沒有逐條判。修補差異裡的程式改動只有建議文字一段字串,閘的判定邏輯沒動。
- `LUMOS-ROLE-CARDS: on` 但我沒收到任何角色卡內容,沒有做角色鏡頭。

**修補三問**
1. 原問題的修復效果:新驗法實跑能擋下,宣告檔不再跟著實驗提交被退掉。舊版工具與 repo 外上層設定兩項提醒的描述屬實。
2. 正常、錯誤與相鄰路徑:正常路徑與錯誤路徑成立,例外是 F1 的補救建議、F2 的解釋、F3 的測試檔。
3. 修前修後:F3 兩版都是 `clean`。F1 的漏報兩版都有,錯誤建議是修後才有。F2、F4 的文字是修後新增。

臨時目錄 `/tmp/lumos-seat-work/code-iOS新增告警接SwiftLint/正確性-sonnet` 已刪。repo 裡沒有寫任何檔;`git status` 顯示的帳本改動在我開始時就存在。

相關檔案:
- `/Users/enzo/harness/lumos-ios-l1/skills/swift-idioms/SKILL.md`
- `/Users/enzo/harness/lumos-ios-l1/scripts/lumos`
- `/Users/enzo/harness/lumos-ios-l1/scripts/test_lumos.py`
- `/Users/enzo/harness/lumos-ios-l1/skills/csharp-idioms/SKILL.md`
