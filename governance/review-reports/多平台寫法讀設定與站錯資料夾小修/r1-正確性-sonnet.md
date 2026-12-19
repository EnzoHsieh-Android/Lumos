severity: major

審查範圍:逐節讀完整份 spec,並對 `scripts/lumos` 與 `scripts/test_lumos.py` 查證。〈為什麼〉〈PRIOR-ART〉〈需求原話〉〈不做〉〈回退〉等節已讀,無 finding。三篇問題單與 `Projects/子資料夾裡的Gradle根_計劃`、`Systems/test-profile-multiplatform` 的交叉引用,在會談目錄都找得到。

**1.**
severity: major
blocking: 是 —— 驗收條款 S5 照 spec 的做法達不到,實作完會在 S5 的手動驗證卡住。
引句:「系統應讓 t_kill_log_fail_excerpt 在暫存資料夾放 /private/tmp 底下時全綠」
- 位置:〈範圍〉3、〈驗收條款〉S5、〈為什麼〉第三件。
- 問題:spec 認定紅的原因只有假 Gradle 腳本的路徑寫法,只改腳本就能全綠。我實測:改腳本後,`TMPDIR` 設在 `/private/tmp` 底下,仍有 1 條斷言紅。
- 紅的是 `t_kill_log_fail_excerpt` 裡「S8 ①端到端」那條,它要求 `"/private/" not in r.stderr`。stderr 另外印出 `情境題型錄:LUMOS_KT_CATALOG 指定的 /private/tmp/…/gctl-sitcat-…/checks-catalog.md`,這是測試自己造的暫存路徑,不是工具漏遮。暫存放在 `/private/tmp` 底下時,這條斷言必紅。
- 重現:
  1. `TMPDIR=/private/tmp/<自己的資料夾> python3.14 scripts/test_lumos.py -k t_kill_log_fail_excerpt`,現況回 2 failed。
  2. 把 `_SRA_GRADLE_RUNNER` 的 `lit` 那行改成「先 `realpath(gettempdir())` 換回 `gettempdir()` 字面」。
  3. 同樣設 `TMPDIR` 重跑,回 15 passed、1 failed。
  4. 不設 `TMPDIR` 重跑,16 passed。
- 影響:spec 的〈為什麼〉第三件說「只改測試」也要連這條斷言一起處理,S6 要寫進問題單的「測試的問題、已修」這句也會不成立。
- file: `scripts/test_lumos.py:150793` 起的 `t_kill_log_fail_excerpt`,「人裁 rc2、拒絕訊息印出摘錄」那條斷言。
- file: `scripts/test_lumos.py:150780` 的 `_SRA_GRADLE_RUNNER`。
- 我用的暫存目錄與副本已刪。

**2.**
severity: minor
blocking: 否 —— 只影響顯示的次數,不會判錯過不過;實作時補一句規則就好。
引句:「鏡頭備援對每支測試檔用各平台的測試方法寫法抽名字」
- 位置:〈範圍〉1。
- 問題:檔案對應到哪個平台沒定義。`_lens_fallback` 的測試檔集來自 `base_tree`,路徑是相對 git 根;平台根是設定檔裡的字串。
- 若解讀成「每個平台的 `method_re` 都套到每支檔」:設兩個 Kotlin 平台(`android` 與 `android2`),同一支 `.kt` 測試檔會被抽兩次。結果 `method_total` 與命中次數都翻倍,輸出的「N 次」變兩倍。
- 若解讀成「依平台根前綴分」:spec 沒寫根怎麼從 working tree 換算成 base 樹的路徑,也沒寫不屬於任何平台根的檔怎麼辦。
- file: `scripts/lumos:87445` 起的 `_lens_fallback`(測試檔集那段)。

**3.**
severity: minor
blocking: 否 —— 要有壞平台根的設定才會發生,只是少報、不誤擋。
引句:「修正關卡取各平台測試檔的聯集」
- 位置:〈範圍〉1 與〈實務隱患〉第二條。
- 問題:`_fix_changed_tests` 現在把整個 `try` 包住,改成多平台後仍包整段(spec 要求保留原包法)。
- 某個平台的 `root` 指到被核對的樹之外(例如 `"root": "../x"`)時,`relative_to` 丟 `ValueError`,整個聯集變空集合。其他平台的測試檔也跟著被當成沒改到,不出聲。
- 重現:設兩個平台,一個 `root: "."`,另一個 `root: "../x"`,然後改 `tests/test_x.py`。
- spec 沒說要逐平台各自包 `try`。
- file: `scripts/lumos:29135` 起的 `_fix_changed_tests`。

**4.**
severity: minor
blocking: 否 —— spec 自己已寫「成對放在 git 根」,只是漏了一種情況。
引句:「門檻檔與設定檔一律成對放在 git 根」
- 位置:〈範圍〉2。
- 問題:`_e2e_wrong_root` 只認 git 根有沒有 `.lumos/macrobench.json`。
- 輸入:git 根只有 `macrobench-thresholds.json`、沒有設定檔,站在子資料夾跑 `lumos macrobench --check-config`。不會擋,也找不到門檻檔,結果是安靜通過,跟 spec 想消除的「不出聲」同型。
- 修法:實作時決定要不要連門檻檔一起判,否則 spec 該明寫「不涵蓋」。
- file: `scripts/lumos:59505` 起的 `_e2e_wrong_root`。

**固定席與實務隱患鏡頭(spec 假設逐項查證)**
- 擋 `--repo` 子資料夾會不會擋到現有合法用法:
  - 推送前掛鉤:`scripts/hooks/pre-push` 的 `code-loop check` 沒帶 `--repo`(靠 cwd 往上找 `.git`),安全證據那道帶 `--repo "$REPO_ROOT"`(根)。不受影響。
  - 測試:測試內帶 `--repo` 的呼叫(`scripts/test_lumos.py` 約 880、890、902、7134、13204 行)都是自建的 git 根。若 `TMPDIR` 本身落在某個 git 工作樹裡、而被測資料夾自己沒 `.git`,就會被新擋下誤擋;這是極端環境,⚠ 未實跑。
  - `GIT_DIR`:`_git_toplevel` 的 `_lint_wt_git` 沒清掉 `GIT_DIR`。只設 `GIT_DIR`、沒設 `GIT_WORK_TREE` 時,`show-prefix` 回空,放行方向,與 spec 宣稱相符。⚠ 兩個都設時會回子路徑而擋下,我沒實測,但掛鉤正常不會同時設兩個。
- `_git_toplevel` 問不出來(git 不認資料夾、安全目錄擋)回 `None`,放行。擋下只會多擋明確的子資料夾,不會多擋壞資料夾。
- 其他讀最上層 `test_profile` 的呼叫端:`scripts/lumos` 約 7802、8193、31408、44817 行。
  - 44817 行(doctor)已先分多平台與單平台兩路。
  - 其餘三處的 `profile` 由呼叫端傳入,只在沒傳時才讀最上層。
  - spec 的「不掃」說法屬實。
- 守衛面「只多擋、不少擋」成立,不寫已排除也合理。
- 該節點宣稱的行為或合約:派工鏡頭備援段、代碼審修正關卡、`macrobenchmark-adapter` 沒有被破壞,單平台寫法經 `load_platforms` 回的就是 `load_test_profile` 的結果。「不影響」的理由是 `load_platforms` 的單平台分支原樣呼叫 `load_test_profile`。

總結:最嚴重等級 major,blocking 共 1 條(finding 1);另有 3 條 minor 不阻擋。
