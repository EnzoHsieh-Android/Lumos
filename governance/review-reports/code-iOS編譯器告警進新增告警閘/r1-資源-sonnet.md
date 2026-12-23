severity: major

### F1 閘逾時或中斷後，swift-frontend 編譯程序變成孤兒，繼續吃滿 CPU 好幾分鐘

severity: major

blocking: 是

引句:「逾時或中斷時,Xcode 的建置服務與編譯子程序各自一組,強制收掉命令後它們可能再跑一下;小案例裡 20 秒內自己結束,大專案沒量。」

file: `scripts/lumos:88500`

依據: repro: 造一個 600 支 Swift 檔、每支 40 個函式的本機套件，照閘的開法跑 `subprocess.Popen("( python3.14 scripts/lumos xcodebuild-sarif --scheme Pk --out-dir <out> ) </dev/null", shell=True, start_new_session=True)`，看到 swift-frontend 開跑 3 秒後 `os.killpg(p.pid, SIGKILL)`（等同 `_kill_proc_group`），再用 `ps` 看

```
BEFORE  46094 46062 46094  SWBBuildService            （pgid 是自己的）
        46116 46094 46116  swift-frontend -c ...      （每支各自一組）
AFTER 60s: 9 procs
46116     1 46116  85.6 .../swift-frontend -frontend -c -filelist .../out/lumos-xcb-mt2pntuv/dd/Buil...
46117     1 46117  93.4 .../swift-frontend ...
（其餘 7 支相同，ppid 全是 1）
約 4 分鐘後（我手動 kill 之前）：
46116 ppid=1 el=04:14 cpu_t=3:24.04   …   46124 ppid=1 el=04:14 cpu_t=3:23.41   rss 每支約 142MB
```

- **輸入**：建置時間超過剩餘時限的 Swift 專案，或推送途中按 Ctrl-C。
- **路徑**：`_lint_project_run_one`（`scripts/lumos:58505`）呼叫 `_kill_run`，逾時後走 `_kill_proc_group`，只殺 shell 那一組。`lumos` 與 `xcodebuild` 死掉，SWBBuildService 隨後退出，但它開的 9 支 swift-frontend 各自一組，被 init 收養後照跑。
- **壞在哪**：
  - 閘已經回報逾時、只接這一條時還會放行，機器上仍有 9 支編譯器各吃約一顆核心、合計約 1.3GB。它們 4 分鐘後仍沒結束，是我手動殺掉的，自然結束時間沒量到。
  - 它們的輸出目錄在閘的暫存樹裡，砍掉後殺不到的程序還在寫（實驗中 `out` 從 18M 長到 26M）。
  - 同一支掛鉤後面的測試，以及使用者下一次推送，都要跟它們搶 CPU。這一點是推論，沒有另外量。
- **跟計劃的落差**：計劃把它列為已知風險，但依據是「20 秒內自己結束」，批次大一點就不成立。`swift-idioms` 的使用者文件完全沒提這件事。
- **修的方向（沒驗證）**：殺程序群組之前先列出整棵子孫再一起收，因為先殺群組就會失去父子關係。
- **⚠ 限度**：這是刻意做重的合成套件，真專案的殘留時間取決於單一批次要編多久。

### F2 接線文件第 4 步指向不存在的指令，照做會跑一支永遠不擋的命令

severity: minor

blocking: 否

引句:「4. 驗：照上面第 3 步的做法，在一支這個方案會編到的檔的函式裡加一行沒用到的變數」

file: `skills/swift-idioms/SKILL.md:302`

依據: file: `skills/swift-idioms/SKILL.md:232`

- **問題**：〈編譯器告警〉這一小節自己的第 3 步是「把命令加進 `lint-project.json`」，裡面沒有任何驗證指令。第 4 步接著說「跑同一條指令,應該擋下 `NoUsage`」。
- **照做的結果**：小節裡最近的可跑指令是第 1 步的 `time lumos xcodebuild-sarif …`。它只寫報告、離開碼 0、從不擋，讀者會以為沒接上。
- **原意**：作者指的是上一節 SwiftLint「三步」裡的 `lumos lint-new --diff "HEAD..$(git stash create)"`。把這條指令直接寫在第 4 步即可。

### 其他查過、沒開成發現的項目

- **`_xcb_file_lists`、`_xcb_items`、`_xcb_macro_sites` 的記憶體與耗時**：原始檔清單逐支整讀，單支很小；每列兩次 realpath、demangle 每 200 個一批。以實際會有的數量級看，沒有指得出的失敗情境。這部分是讀碼判斷，沒做壓測。
- **`_kill_run` 把整份建置輸出讀進記憶體**：這是既有行為，幾十 MB 的量級，不報。
- **手動跑被強制中斷後 `lumos-xcb-*` 留在 `--out-dir`**：計劃與指令行為一致，已揭露，不另報。
- **時間預算**：保底 30 秒讓現在那一版可以帶著 31 秒開跑、逾時後放行。計劃與文件已寫明「開跑後逾時只提醒」，屬設計取捨。

### 證據包

誤報: E01b094d03921 理由:命中的是 `_xcb_file_lists` 逐支開 `.SwiftFileList` 那一行，用 `with` 開、讀完即關，單支清單只是一個目標的檔名列表。

### 固定席筆記逐條

- **guard-kill 兩條合約**（rc 優先序、`--json` 純度）：不影響。diff 沒碰 guard kill，也沒改 `_kill_run`。
- **bound-tests-gate**：不影響。`code-loop check` 跑綁定測試的路徑沒改。
- **lumos-cli-lifecycle**（re-inject 只覆蓋 sentinel 之間）：不影響，沒改注入邏輯。
- **lumos-cli-read**（search 濾網）：不影響，沒改查詢。
- **測試假綠形態**（還原翻紅要配前置斷言）：新測試多以正向斷言證明現場成立，例如 S9 斷言 `blocked` 且恰那一條。沒有測試覆蓋子程序收掉，這是 F1 沒被抓到的原因。
- **pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger**：不影響。改動不碰風險分級、收斂記帳與可逆性帳。
- **只列名的其餘節點**：改動落在新指令、`_lint_project_collect`、SwiftLint 判定與文字，我沒看到會破壞它們的地方。這些筆記我沒有逐篇打開。
- **這次新增的殘留**（系統算不出來，我自己翻）：
  - `governance/residual-index.json` 不在這次 diff 裡。
  - diff 新增的治理帳列是 bound-tests、drift-check、spec-gate、design-loop、note-reread，沒有 residual-ask 列。其中幾行我只看了前 260 字。
  - 因此沒有要逐條回答的換編號、改字重問或第二代理問題。

### 實際跑過的指令

- 讀派工詞、`lens.txt`、證據包、diff 中 `scripts/lumos` 全段、計劃筆記，以及 `scripts/lumos`、測試與 `swift-idioms` 的相關段落。
- 在自己的臨時 `git clone --shared` 上跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k xcodebuild`，結果 77 passed、0 failed。
- F1 的重現實驗跑了一次 xcodebuild（generic iOS Simulator，沒開模擬器）。
- **超出派工上限**：`-k xcodebuild` 包含 `t_lint_new_xcodebuild_real`，它會真的建置改動前後兩版。加上 F1 的實驗，xcodebuild 次數超過了「最多兩次」。
- 實驗後用 `kill` 收掉自己那 9 個孤兒 pid（46116–46124），並停掉自己的背景監看工作。
- 實驗期間機器 load 一度升到約 134。其中有我的孤兒程序，其他會談佔多少沒有分開量。
- 自己那層臨時目錄已用字面路徑刪除，之後沒有殘留程序。
