severity: minor

兩條都是 minor，都出在修補新加的程式上，沒有找到會讓閘擋錯或放錯的 blocker 或 major。

### F1 拿掉 git 變數時連 GIT_CONFIG_COUNT 也拿掉，用環境變數帶的私有套件認證設定失效

severity: minor

blocking: 否

引句:「return {k: v for k, v in os.environ.items() if k not in names}」

file: `scripts/lumos:88554`

依據: repro: 同一支 probe 在修前、修後各載入該版的 `scripts/lumos`。環境設 `GIT_CONFIG_COUNT=1`、`KEY_0=url.https://token@example.invalid/.insteadOf`、`VALUE_0=https://example.invalid/`，修後取 `_git_foreign_env()`（修前沒有這支，用原環境），再跑 `git config --get`。
```
before rc 0 'https://example.invalid/' | COUNT 1 KEY_0 url.https://token@example.invalid/.insteadOf
repo rc 1 '' | COUNT None KEY_0 url.https://token@example.invalid/.insteadOf
```

- **輸入**：CI 或 shell 用 `GIT_CONFIG_COUNT`、`KEY_n`、`VALUE_n`（或 `git -c` 帶出的 `GIT_CONFIG_PARAMETERS`）給私有 SwiftPM 套件的 `insteadOf` 或認證標頭。
- **路徑**：`git rev-parse --local-env-vars` 列出的清單含 `GIT_CONFIG_COUNT` 和 `GIT_CONFIG_PARAMETERS`，所以 `_git_foreign_env` 把它們拿掉，`KEY_n`、`VALUE_n` 留著但沒有作用。
- **壞在哪**：xcodebuild 抓私有套件失敗，兩版都建置失敗，閘只能講沒檢查到。說明文字寫「其他照留(連線設定還要用)」，這類連線設定沒有留到。
- **歸因**：有證據的修復回歸。修前整個環境照傳。
- **驗證範圍**：我沒有用真的私有套件跑建置，「建置失敗」這一步是從 git 設定讀不到推出來的。

### F2 逾時收子孫時，列程序的途中被 Ctrl-C，程序停住後沒人殺

severity: minor

blocking: 否

引句:「kin = _kill_freeze_tree(proc.pid) if getattr(proc, "_lumos_tree", False) else ()」

file: `scripts/lumos:34394`

依據: repro: `_kill_run("sleep 30", "/", 1, nowatch=False, tree=True)`，把 `ps -axo` 換成丟 `KeyboardInterrupt`，再查那個程序的狀態。
```
raised KeyboardInterrupt
state after: Ts
```

- **輸入**：整專案命令逾時，正在停住並列子孫時（`ps` 在高負載下要花一點時間）收到第一個 Ctrl-C 或 SIGTERM。
- **路徑**：這時在 `except subprocess.TimeoutExpired` 分支裡，同一層的 `except KeyboardInterrupt` 接不到它。
- **壞在哪**：`_kill_proc_group` 在 `killpg` 之前就跳出，已經 SIGSTOP 的程序停在那裡，不會被結束。`_kill_freeze_tree` 和 `killpg` 之間沒有 `try/finally`。
- **窗口**：很窄。
- **歸因**：未判定。修前沒有 `tree` 參數，同一案例跑不了。照讀程式，停住這一步是這次修補才加的。

## 修補三問

**1. 原問題的修復有沒有行為證據**

修後那版（`ed143ec64`）的結果：
- `-k xcodebuild_sarif`：71 過 0 紅。
- `-k lint_new_xcodebuild_bridge`：5 過。
- `-k lint_project_uncovered_other`：3 過。
- `-k swift_lint_unwired_xcodebuild`：12 過。
- `-k kill_run_tree`：7 過。

把新版 `test_lumos.py` 搭修前（`58baf668d`）的 `scripts/lumos` 跑：

| 測試 | 修前結果 |
|---|---|
| `name_forms` | 3 紅 |
| `git_env` | 1 紅（`GIT_DIR` 被傳下去） |
| `macro` | 1 紅（重複條數） |
| `lint_new_xcodebuild_bridge` | 1 紅（é 檔名的新告警判成 `clean`） |
| `kill_run_tree` | 2 支例外（沒有該功能） |
| `write_order` | 修前也過 |
| `results` | 修前也過 |

- **寫檔順序**：先寫清單、再寫報告在修前就是這樣，這次只是補測試，不能算修復的證據。
- **「有清單沒報告」這個半寫狀態**：我另外做了模擬，改動前那版刪掉 `.sarif`。閘回 `not-checked`，沒有誤擋。原因是清單只在找到對應的 `.sarif` 時才讀。
- **真 Xcode 27.3**：建了一個小套件。檔名含 `#`、`%25`、`?+&`、`[];()`、引號、`$`、反引號、中文加 é，涵蓋清單與報告路徑全部對得回實際檔案。`#Preview` 裡的告警對回原始檔第 3 行。這次清單裡的 é 是合併寫法。這次只在修後那版跑，修前修後的對照未判定。

**2. 正常、錯誤與相鄰路徑是否仍成立**

下面三組在修前、修後各跑一次，結果相同：

| 測試 | 修前 | 修後 |
|---|---|---|
| `cs_gate_dotnet_build_errors` | 55 過 | 55 過 |
| `cs_gate_project_coverage` | 18 過 | 18 過 |
| `kill_run_disables` | 7 過 | 7 過 |

- **版本確認方式**：各自的 clone 用 `git rev-parse` 確認，測試從該 clone 的 `scripts/` 載入。
- **其他呼叫端**：`t_kill_run_tree_kills_other_groups` 的「別的呼叫端只收自己那一組」在修後通過。修前沒有 `tree`，無從對照。
- **未驗**：完整的 `cs_gate` 整組、`t_lint_new_xcodebuild_real`、真專案的逾時收子孫。

**3. 新發現在兩版的結果**

見 F1（兩版都實跑）和 F2（只有修後實跑）。

## 本案鏡頭與 pitfalls

- **①②閘的方向**：涵蓋分流、建置失敗寫空清單、改到的檔沒被編到，都走過案例，沒找到說成乾淨或誤擋的新輸入。
- **③巨集對回原始檔**：同名檔靠模組名分，分不出就不收並在標準錯誤講條數，沒找到會對錯檔的輸入。
- **④兩版身分**：建置資料夾路徑已換成固定字樣，取出樹路徑由閘拿掉。
- **pitfalls E69b5ea68c64f**：誤報: E69b5ea68c64f 理由: `scripts/lumos:88425` 是 `with open(...)`，檔案會關。
- **角色卡**：這次沒有附卡，略過。

## 固定席筆記逐條

- **guard-kill（兩條合約）**：不影響。`_kill_run` 的 `tree` 預設 False，guard kill 不傳，rc 優先序與 `--json` 單行輸出的路徑沒改。
- **pitfalls-code-loop**：閘的順序與擋下訊息沒改。涵蓋分流只往多擋改。
- **bound-tests-gate**：不影響。合約測試閘不傳 `tree`。
- **lumos-cli-lifecycle**：不影響。沒碰 re-inject 與 sentinel。
- **lumos-cli-read**：不影響。沒碰 search。
- **測試假綠形態**：`name_forms` 與 `kill_run_tree` 有前置斷言，`git_env` 有 rc0 與「真的拿到環境」的斷言。修前翻紅情形見上表。
- **loop-convergence-recording**：不影響。沒碰收斂紀錄。
- **測試執行器**：不影響。只新增測試函式。
- **只列名的其餘節點**：我沒有逐篇打開。這次程式改動限於上述函式與新指令。
- **新增殘留**：`governance/residual-index.json` 在這個範圍沒有改動。`docs/.governance-log.jsonl` 多 16 行，裡面沒有 `residual` 字樣。所以沒有新增的殘留問答，也就沒有換編號、改字重問或第二代理的問題。

## 跑過的指令

- 在自己的目錄用 `git clone --shared` 做出修後、修前兩份複本，另做一份「修前程式加新測試」。
- 用 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <上面列的關鍵字>` 跑測試，沒有跑不帶 `-k` 的全套。
- 跑了一次 `lumos xcodebuild-sarif`（真建置一次，只用 iOS Simulator 通用目的地，沒開模擬器）。
- 跑了 `lumos pitfalls --diff`。
- 跑了 F1、F2 的兩支 probe，以及「清單有、報告無」的閘模擬。
- 收尾執行 `rm -rf /tmp/lumos-seat-work/code-iOS編譯器告警進新增告警閘/正確性-sonnet`。沒有動 `/Users/enzo/harness/lumos-ios-l1` 裡的任何檔。

最高等級：minor。
