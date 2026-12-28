severity: minor

沒有找到會讓掛鉤做錯事的問題。下面四條都是文件、註解或測試涵蓋面的缺口。

### F1 架構文件還在說硬繞推送會留下紀錄
severity: minor
blocking: 否
引句:「_lumos_block_no_py314 "跳過推送不會留下紀錄"」
依據: file: `ARCHITECTURE.md:181`
敘述:
1. 這次改動讓推送掛鉤明說跳過推送不會留下紀錄。
2. `ARCHITECTURE.md:181` 的推送那一格仍寫「硬繞 --no-verify 會留下紀錄」。
3. `ARCHITECTURE.md:200` 仍寫 git 那兩道關卡用 `--no-verify` 繞過「而且會留下紀錄」。第 174 行講提交那道,也沒帶任何限制。
4. 照這份文件做事的 AI 會以為 `git push --no-verify` 事後查得到,實際上查不到。
5. `README.en.md:598` 寫 post-commit 記下每一次跳過。合併收尾且沒被擋過的那種記不到,屬於同一類說法,可一起改。
6. 這幾行不在本次改動裡,但本次的目的就是讓說法跟實際一致。⚠ 要不要升級交編排者:照字面規則,文件跟合約衝突可以算 major。

### F2 計劃說要改的 Windows 支援筆記沒有改
severity: minor
blocking: 否
引句:「★這支不叫 python★:沒有 3.14 的機器正是最常跳過的機器」
依據: file: `docs/lumos-toolchain-knowledge/Systems/native-windows-support.md:88`
敘述:
1. 計劃〈範圍〉第 7 點列了要同時改 `[[Systems/native-windows-support]]` 的已知限制。
2. 本次改到的 Systems 筆記有七篇,沒有這一篇。
3. 第 88 行的已知限制仍把 post-commit 寫帳列在「hooks 仍需 python on PATH」底下。第 75 行仍說 post-commit 用 `python3 || python` 找直譯器。
4. 下一個處理 Windows 的人會以為沒裝 python 就沒有跳過帳,跟現在的程式相反。

### F3 找 python 那段的新註解描述了已經不存在的呼叫端
severity: minor
blocking: 否
引句:「有的呼叫端直接把程式交給它跑,不經 lumos 驗;設成 /usr/bin/true 會假成功」
依據: file: `scripts/hooks/pre-commit:126`
敘述:
1. 原註解指的是 post-commit,它把內嵌程式直接餵給找到的直譯器。本次拿掉了那段。
2. 我查了七份複本的呼叫端(三支掛鉤與四支安裝腳本),每一處執行 `$_LUMOS_ANY_EXE` 時跑的都是某支 `lumos`,沒有直接交內嵌程式的。
3. 這一句在七份複本裡一起寫錯。後人會拿它當「直譯器驗證不能拿掉」的理由,卻找不到那個呼叫端。驗證本身仍有用,因為假直譯器跑 `lumos` 一樣會假成功,把理由改成這個即可。

### F4 合併收尾那筆帳的欄位形狀沒有測試守
severity: minor
blocking: 否
引句:「if [[ -z "$_merge" ]]; then」
依據: file: `scripts/lumos_tests/test_skip_record.py:197`
敘述:
1. 計劃〈做法〉寫明合併收尾不逐檔算,不寫檔數與檔名兩欄。
2. 把引句那個條件改成恆真,合併那筆會多出 `code_file_count: 0` 與 `code_files: []`。
3. 第 197 行的合併案例只驗多一筆、原因正確,測試照綠。這是讀程式推得的,我沒有實際改壞跑一次。
4. 目前讀取端只看標題與原因,所以影響只限帳的內容不照計劃。

### 查過、沒有問題的部分
- **空陣列**:post-commit 在沒有程式檔時展開 `"${src_files[@]:0:10}"`,用 Mac 的 `/bin/bash` 3.2 加 `set -u` 實跑不會報錯。
- **操作紀錄開頭**:在拋棄式 repo 實跑(git 2.54):
  - `cherry-pick --continue` 是 `commit (cherry-pick)`,`revert --continue` 是 `commit`,`merge --continue` 是 `commit (merge)`,三者都會跑提交前檢查。
  - `rebase --continue` 是 `rebase (continue)`,不跑提交前檢查。
  - 跟「只記 commit 開頭」的判法一致。
- **提交前掛鉤的出口**:所有放行出口都走 `_lumos_pass`,擋下的路徑都不清記號。
- **帳的讀取端**:`cmd_gov` 只多讀 `reason`,型別表裡已登記為字串。
- **測試斷言**:`test_001`、`test_056`、`test_100` 的修改是跟著 post-commit 不叫 python 調整,沒有看到不該放寬的地方。
- 我沒有跑任何 `test_lumos.py` 的測試。實驗資料夾已照指定指令刪掉,repo 沒有動(`git status` 裡未追蹤的審查資料夾開工前就在)。

### 固定席筆記逐篇
- **`code-loop守衛main-direct盲區`**:不影響。推送掛鉤只改一句訊息、一句呼叫參數和註解,守衛判法沒動。
- **`測試執行器`**:不破壞。判紅條件與上限不變,只改訊息。單一程序那條路現在最多列 20 支名字再加總數,原本全列。
- **`reversibility-governance-ledger`(★RISK★)**:帳仍是尾端追加,舊欄位照舊,多一個 `reason`。筆記已同步更新。
- **`測試假綠形態`(★INVARIANT★)**:不破壞。新測試有「★前置★」斷言證明現場成立。
- **`lumos-cli-read`(★INVARIANT★)**:不影響,search 的濾網沒動。
- **`bound-tests-gate`(★INVARIANT★)**:不影響,`code-loop check` 與合約測試的路徑沒動。
- **`pitfalls-code-loop`、`loop-convergence-recording`(★RISK★)**:不影響。`scripts/lumos` 只改 `cmd_gov` 裡跳過帳的說明欄。
- **`提交檢查併跑`**:檢查清單沒動,只把放行出口換成 `_lumos_pass`。
- **`anchor-integrity`**:掛鉤與測試有改,需要重新簽核,流程本身沒動。
- **`lumos-deinit`**:卸載後記號檔可能留在 git 目錄,計劃〈已知限制〉已寫。
- **其餘只列名的節點**(guard-kill、design-loop、各計劃等):不影響,本次沒改到它們描述的判法。
