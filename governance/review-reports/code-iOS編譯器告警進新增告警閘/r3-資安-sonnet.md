severity: clean

資安鏡頭沒有發現這次範圍內可利用的洞，沒有列任何發現。這不代表整體沒有回歸，未驗範圍列在下面。

## 三類逐項

**① 提示注入：已看，無。**
- 編譯器訊息、類別、檔名是程式碼作者可控的文字。它們印出時經過 `_lint_show_item` / `_lint_show`，建置失敗原因經過 `_kill_esc`。
- 我用含換行、`\r`、ESC 序列、U+202E 的訊息與檔名直接呼叫 `_lint_show_item`，全部轉成看得見的寫法，偽造不出另一行。
- 轉接指令單獨執行時，xcodebuild 的原始輸出照印到標準錯誤，跟自己跑 xcodebuild 一樣。

**② 讀寫與執行越界：已看，無。**
- `xcodebuild`、`xcrun`、`swift-demangle` 都用參數清單呼叫，不經 shell。給 demangle 的名稱一律 `$s` 開頭，不會被當成選項。
- 報告資料夾只刪兩個固定檔名；寫檔是暫存檔加 `os.replace`；`rmtree` 只刪自己 `mkdtemp` 出來的目錄。
- 涵蓋清單裡的路徑只拿來比對，不拿來讀寫檔案。
- 收程序樹只從自己開的子程序往下列，停住之後 pid 不會被重用。
- 建置會執行專案自己的腳本與外掛。這是宣告這條命令的本意，計劃〈實務隱患〉有寫。
- 帳本與卷證的新增行沒看到密鑰或信箱（關鍵字比對 0 筆）。

**③ 非刻意一步繞過守衛：已看，無。**
- 建置失敗時涵蓋清單是空的。
- 寫檔順序是先清單後報告。
- 沒交清單的命令照比，方向是多擋。
- 重音檔名有對齊。

**考慮過、不列為發現的一項**：現在留下 `GIT_CONFIG_PARAMETERS`，`git -c …` 帶的設定會傳到抓套件的 git。這跟 git 自己進子專案、以及使用者在同一個 shell 直接建置的行為相同，我寫不出新增的攻擊路徑。

**pitfalls**：整體判 `tier: high`。我用關鍵字篩輸出，沒有看到 infra- 開頭的題；併發類在本 repo 範圍外。

## 修補三問

做法：兩個臨時 clone。「修後」是 `1fa7e94e4`。「修前」是同一份 clone，只把 `scripts/lumos` 換成 `ed143ec64` 版，測試檔仍用修後的。
- 確認載入版本：修前那份的 `shasum` 前 12 碼是 `6bad33b98403`，與 `git show ed143ec64…:scripts/lumos | shasum` 相同；修後是 `0b147846a576`。
- 指令：`env -u FORCE_COLOR python3.14 <clone>/scripts/test_lumos.py -k <關鍵字>`。

| 關鍵字 | 修前（離開碼、結果） | 修後（離開碼、結果） |
|---|---|---|
| `xcodebuild_sarif` | 1；73 過 2 紅 | 0；75 過 |
| `kill_run_tree` | 1；6 過 2 紅 | 0；9 過 |
| `lint_project_uncovered` | 0；5 過 | 0；5 過 |
| `swift_lint_unwired_xcodebuild` | 0；12 過 | 0；12 過 |
| `lint_new_xcodebuild_bridge` | 0；5 過 | 0；5 過 |

**① 原問題的修復效果（repair 案例）**
- **git 設定變數**：有行為證據。`t_xcodebuild_sarif_git_env` 修前紅，子程序拿到的清單缺 `GIT_CONFIG_COUNT` 與 `GIT_CONFIG_PARAMETERS`；修後綠。
- **列程序時被中斷**：有行為證據。`t_kill_run_tree_interrupted_still_kills` 修前只送出 SIGSTOP（pid 70、71），沒有任何 SIGKILL；修後綠。
- **報告資料夾名是拆開寫法**：有行為證據。`t_xcodebuild_sarif_build_dir_paths` 的 NFD 案例修前紅，套件告警帶著建置資料夾路徑漏進報告；修後綠。
- `t_kill_run_tree_freezes_between_rounds` 修前紅，原因是 `_kill_freeze_tree` 簽名不同。這不是行為證據，該案例的修前行為未判定。

**② 正常、錯誤與相鄰路徑（preserve 案例）**
- 指到某個 repo 的 git 變數照樣拿掉、參數順序不變、NFC 與純英數資料夾結果不變：修後全綠；這些斷言在修前那次也沒有紅。
- 沒帶 `tree` 的呼叫端只收自己那一組（`t_kill_run_tree_kills_other_groups`）：兩版都沒有紅。
- 只有一版交清單、SwiftLint 沒接提醒、假 xcodebuild 走整道閘：兩版都全綠。

**③ 新發現在修前修後的結果**：本席沒有新發現，不適用。

**未驗範圍**
- 真的 xcodebuild 一次都沒跑，`t_lint_new_xcodebuild_real` 沒執行。
- 沒跑合約綁定測試（guard kill 等），也沒跑全套。
- Windows 與 Linux 路徑沒驗。
- 閘被 SIGTERM 或 SIGHUP 時是否走到收程序樹，沒驗。

**讀材料的界線**：沒有開 `r1-`、`r2-` 開頭的檔，只在列目錄時看到檔名。審材裡的帳本行與計劃〈審計修正紀錄〉本身帶有前兩輪的摘要，這部分我讀到了。

## 固定席筆記逐條

- **guard-kill（兩條合約：結束碼優先序、`--json` 只印一行）**：讀碼判不破壞。`guard kill` 的結束碼與輸出沒改；它用的 `_kill_run` 新參數 `tree` 預設為假，`_kill_proc_group` 的非 tree 路徑行為相同。
- **bound-tests-gate**：讀碼判不破壞。合約測試的跑法沒改，不帶 `tree`。
- **lumos-cli-lifecycle（re-inject 保留區塊外內容）**：這次沒碰。
- **lumos-cli-read（search 排除 superseded）**：這次沒碰。
- **測試假綠形態（翻紅釘要有前置斷言）**：新增的測試有「★前置★」斷言；git 設定、中斷、NFD 三個案例我實際看到修前紅。
- **pitfalls-code-loop、loop-convergence-recording（RISK）**：相關邏輯沒改，只多了帳本列。
- **測試執行器**：只新增測試，執行器本身沒改。
- **超出上限只列名的那些節點**：對應的程式段沒有改動。唯一相關的是 lint 與健檢那一側的 SwiftLint 判法，只影響提醒。
- **這次新增的殘留**（派工鏡頭沒算出來）：我自己查，答「沒有」。範圍內沒改 `governance/residual-index.json`，`docs/.governance-log.jsonl` 新增行裡沒有 residual 字樣。審材裡的兩處 `residual-ask` 是 `reference.md` 的指令清單。

## 實際跑過的指令

- 讀派工詞、固定席筆記、`r3-code.patch`、`r3-docs.patch`、`r3-repair.patch`、binding、cases、evidence，以及快照裡的帳本與卷證段落。
- `grep` / `sed` 查 `_kill_run`、`_kill_proc_group`、`_lint_show`、`_write_bytes_atomic`、`_lint_project_*`。
- 兩次 `git clone -q --shared`，加一次 `git checkout ed143ec64 -- scripts/lumos`（只在臨時 clone）。
- 上表的五組 `-k` 測試，修前修後各跑一次。
- 一段 Python 直接呼叫 `_lint_show_item`。
- `python3.14 scripts/lumos pitfalls --diff 871231f4a…..1fa7e94e4…`。
- `git status`、`git diff --name-only`。
- 收尾已跑 `rm -rf /tmp/lumos-seat-work/code-iOS編譯器告警進新增告警閘/資安-sonnet`。沒改 `/Users/enzo/harness/lumos-ios-l1` 的任何檔。
