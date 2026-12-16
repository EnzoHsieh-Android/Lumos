severity: major

沒有附加段。固定席節點(`bound-tests-gate`、`guard-kill` 等)的合約,我看不出這份設計會破壞。上面列的「證不出照擋」那條合約也沒被動到。

## F1 「版控看得到的檔」濾網會安靜丟掉真測試,丟掉之後順路回到平台的 `run_cmd`
severity: major
blocking: 是,同名測試的另一份剛好落在 `run_cmd` 涵蓋的模組時,會安靜判綠、漏跑被丟掉的那份,這正是本計劃要補的洞。

- spec 段落:〈共用查法〉第 3 步與第 5 步。
- 引句:「不在這份清單裡的測試檔丟掉;平台根不是 git 專案或 git 失敗時不濾」
- 問題:濾網只丟檔,不分「該丟」和「濾錯」。我在臨時 repo 實跑 `git -C <根> ls-files -z --cached --others --exclude-standard`,三種合法輸入的真測試會被丟掉。
  1. **子模組**:`libsub` 只回一行 `libsub`,裡面的 `lib/T.kt` 一支都沒列。把子模組當 Gradle 模組、又寫進表的專案,表的鍵檢查會過(資料夾有建置檔),但它的測試永遠進不了索引。
  2. **大小寫**:`git mv app/T.kt app/t2.kt` 後在磁碟改成 `T2.kt`(`core.ignorecase=true`,macOS 預設)。索引列 `app/t2.kt`、`os.walk` 走到 `T2.kt`,字串比對不中就被丟。
  3. **整個平台根被忽略**:根在被忽略的資料夾裡時,git 回 rc=0 和空輸出。spec 只把「不是 git 專案或 git 失敗」當不濾,「成功但空」會把全部測試丟光,也沒有任何提示。
- 後果:
  - 被丟的測試走第 5 步 `(None, run_cmd, False)`,於是表被安靜略過。這正是 r1 要擋的「鍵對不到時不能安靜落回 `run_cmd`」。
  - 存在與否由 `_classify_one` 判,它用的是沒濾過的 `_platform_test_index`,所以這支測試仍被判為「真有」,進到執行階段。兩份索引口徑不同,沒有任何一處對帳。
  - 同名測試一份在被丟的模組、一份在 `run_cmd` 指的模組(例如 app)時,只剩 app 那份,判綠,被丟那份沒人跑。
  - 沒有同名時,走 `run_cmd` 多半判紅,屬大聲失敗。
- 佐證:
  - 指令與輸出:子模組情境下 `git ls-files -z --cached --others --exclude-standard` 輸出 `.gitmodules`、`app/T.kt`、`libsub`。
  - 大小寫情境下 `git ls-files` 列 `app/t2.kt`,`ls app` 列 `T2.kt`,`core.ignorecase` 為 true。
  - 被忽略根情境下 `git -C plat/ign ls-files ...` 輸出為空、rc=0。
  - file: `scripts/lumos:7413` 的 `_walk_test_files` 以 `os.walk` 吐磁碟路徑,與 git 的索引路徑是兩套大小寫。
  - file: `scripts/lumos:28097` 的 `_classify_one` 用沒濾過的索引判存在。

## F2 叫 git 的方式沒定:路徑基準、例外、逾時
severity: minor
blocking: 否,git 缺失或工作目錄壞掉時才崩,屬極罕見環境。

- spec 段落:〈共用查法〉第 3 步。
- 引句:「對平台根叫一次 `git ls-files -z --cached --others --exclude-standard`」
- 問題:
  - 沒說 `-C <根>` 還是從專案根叫。從專案根叫、平台根是子資料夾時,回的是相對專案根的路徑,與相對平台根的比對全部錯開,等於全丟(同 F1 第 3 種後果)。
  - 「git 失敗」只涵蓋退出碼非 0。`git` 不在 PATH(`FileNotFoundError`)、逾時(`TimeoutExpired`)、cwd 不存在,這些都是例外,spec 沒說接不接,也沒給逾時。
  - `_run_bound_tests` 只接住 `load_platforms` 的 `ValueError`(`scripts/lumos:87669` 起),新例外會一路往上。
  - 沒說輸出怎麼解碼(非 UTF-8 檔名)。
- 佐證:實跑確認從平台根(子資料夾)叫時輸出是相對平台根的路徑(`core/money/A.kt`),從專案根叫則帶 `plat/` 前綴。

## F3 `module_cmds` 為 null、空字串、0、空清單時的歸類沒定
severity: minor
blocking: 否,結果是表被忽略後回到「別模組找不到」的紅或證不出,不會判綠。

- spec 段落:〈設定與載入〉。
- 引句:「沒寫或是空物件都算沒有表」
- 問題:
  - 只有「沒寫」與 `{}` 算沒有表;「要是物件」又把其他型別算錯。
  - `null`、`""`、`0`、`[]`、`false` 這幾個值歸哪邊沒講。預期值表的 S1 只測「字串、清單」兩列,沒說是不是空的。
  - 實作用 `spec.get("module_cmds")` 加真值判斷時,這些值全被當成沒寫,設定壞了卻不報錯。用 `in spec` 判斷時則全被當成有錯。兩種寫法都符合 spec 文字,但行為相反。
- 佐證:`load_platforms` 現有各鍵一律走 `spec.get(...)`(`scripts/lumos:7034` 起)。

## F4 錯誤訊息帶使用者鍵原文,只有路徑規則那一句有消毒
severity: minor
blocking: 否,只影響終端與帳的顯示,而且使用者只有自己。

- spec 段落:〈設定與載入〉。
- 引句:「任一條不合,這張表就算有錯」
- 問題:
  - 只有 `_e2e_relpath_err` 的訊息會過 `_out_clean`,控制字元、換行、超過 64 層的鍵在那裡被攔下並消毒。
  - 冒號、重複、無建置檔、值不是非空字串這幾句也帶鍵原文,spec 沒說是否過 `_kill_esc` 或 `_out_clean`,也沒說訊息長度上限。
  - 「任一條不合」沒定是第一條就停,還是全部蒐集。蒐集時,含 ESC 序列的鍵會在後面幾條訊息裡原樣印出,再寫進 `module_cmds_error`、判紅說明與治理帳。
  - 5000 字元的單層鍵能過路徑規則(只限 64 層),重複與無建置檔的訊息會整串印出。
- 佐證:
  - 實跑 `_e2e_relpath_err("core/\x1b[31mmoney", ...)` 回消毒過的訊息;5000 字元的鍵回 None,沒有被擋。
  - file: `scripts/lumos:29608` 的 `_kill_esc` 是既有消毒函式,spec 未提。

## F5 大小寫殘留在本機(macOS)會安靜過檢查,後果取決於同名測試與 `run_cmd`
severity: minor
blocking: 否,多數組合是紅或證不出,只有一種組合會綠,而且需要使用者本來就寫錯大小寫。

- spec 段落:〈共用查法〉末段。
- 引句:「認出的模組名對不到鍵,落回 `run_cmd`;這是已知的殘留」
- 問題:這個殘留在使用者的 macOS 上最容易踩到,載入時的建置檔檢查被大小寫不分的檔案系統放行。
  - 回答你問的 `run_cmd` 不含 `{method}` 的情形:Kotlin 靠過濾探針。整套指令對不存在的名字也回 0,所以判證不出、被擋,不是綠。
  - `run_cmd` 含 `{method}` 時多半判紅。
  - 只有同名測試的另一份剛好在 `run_cmd` 涵蓋的模組時,會綠、漏跑鍵寫錯大小寫的那份。
  - Linux 的 CI 會讓同一份設定在載入時就報「沒有建置檔」,本機綠、CI 紅,方向相反。
- 佐證:
  - file: `scripts/lumos:91474` 的 `_gradle_module_candidate` 用 `os.path.isfile` 判建置檔,大小寫不分的檔案系統上對任何大小寫寫法都回真。
  - file: `scripts/lumos:87441` 的 `_bound_tests_filter_probe` 說明了「對任何名字都回 0 就不可信」。

## 其餘項目:查過沒有 finding
- 平台根在 repo 外:`load_platforms` 用 `(repo_root / root_str).resolve()`,絕對路徑與 `..` 都可指到別處,git 在那裡跑,不是 git 專案就不濾,沒有額外問題。
- 路徑含中文或空白:`-z` 免掉 `core.quotePath` 問題。
- 巢狀的另一個 git repo(有自己 `.git`):實跑回 `ex/` 一行,裡面的測試被丟,與設計意圖一致。
- 被忽略但已追蹤的檔:`--cached` 會列出,不丟。
- 稀疏簽出:被略過的檔不在磁碟上,`os.walk` 本來就看不到。
- 修正關卡的樹:它是 `_isolated_worktree` 展開的真工作樹,git 能用。
- 建置檔是資料夾:`isfile` 為假,被擋成錯誤,正確。
- 只有 `settings.gradle` 的資料夾:`_GRADLE_BUILD_NAMES` 只含 `build.gradle*`,被擋成錯誤。
- 值含引號與殼層特殊字元:`_platform_compile_flag` 對未收尾的引號、空字串、非字串、含 `\x00` 的值都回 False,沒有丟例外。
- 同名測試三個模組,其中兩個在表且指令相同:依指令去重後正確留兩項。
- 同一支檔內同名兩次:索引是 set,只有一項。
- 懸空綁定:第 5 步回 `(None, run_cmd, False)`,與舊行為相同。

最嚴重等級:major,blocking 共 1 條。
