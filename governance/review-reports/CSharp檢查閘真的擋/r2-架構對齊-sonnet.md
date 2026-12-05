severity: major

## 1. 分層與依賴方向:大致對齊,有一條跨進第二套做法(見第 3 問)

對齊的部分:
- `_lint_project_load` 回 `(資料, 錯誤或 None)`,沿用 `_lint_deps_load` 的形狀。file: `scripts/lumos:46547`
- `_lint_new_run_projects` 掛在 `_lint_new_tools` 檔案命令之後,不改 `_lint_new_run_cmds` 的簽名。file: `scripts/lumos:47225`, `scripts/lumos:47300`
- 取出整棵樹用既有的 `_isolated_worktree(..., sweep_repo=...)`,前綴自訂,與修正關卡同樣的叫法。file: `scripts/lumos:24571`, `scripts/lumos:29003`
- 解析抽成共用的 `_lint_sarif_claims`,沒有另寫第二個 SARIF 解析器。file: `scripts/lumos:46251`
- 沒有往上跨層直呼。

不對齊(兩條 minor,另有一條 major 在第 3 問):

- 新佔位符 `{LINT_SARIF_DIR}` 沒有宣告單一辨認處。
  - 既有做法:兩種檔案佔位符的辨認「只在 `_lint_gate_covers` 這一支」,並由常數 `_LINT_NEW_FILES_TOKEN` 與 `_LINT_NEW_FILES_CSV_TOKEN` 承載。file: `scripts/lumos:46432`, `scripts/lumos:46441`
  - 設計:`_lintproject_validate`、`_lintcheck_validate`、`_lint_run_and_parse`、`_lint_shape_advisories` 各自判「含 `{LINT_SARIF_DIR}`」,沒指定常數或辨認函式。
  - 但 `{LINT_SARIF_OUT}` 本來就是各處寫字面字串,有先例。file: `scripts/lumos:44157`, `scripts/lumos:46015`
  - 所以只算 minor。
severity: minor
  - blocking: 否
  - 引句:「`_lint_run_and_parse`(冒煙、規則檢查、風險掃描、回合結束檢查共用的執行入口)遇到含 `{LINT_SARIF_DIR}` 的命令不開程序」

- `_lint_new_run_projects` 把「剩餘預算不足記 `budget`、逾時記 `env`、成功記進 `ran`」在 `_lint_new_run_cmds` 之外又寫了一份。兩者共用同一個 `out["undone"]` 形狀,所以結構沒有分叉,但要手動保持同步。file: `scripts/lumos:47300`
severity: minor
  - blocking: 否
  - 引句:「時間:每一邊開跑前都看剩餘預算,不足 `per_cmd_floor_sec` 就不跑、整條記 `budget`(擋);」

## 2. 命名與錯誤處理:大致對齊,兩處 minor

對齊的部分:
- 宣告檔錯誤走「(結果, 錯誤訊息)」,再交給既有的環境不可用處理。
- `uncovered` 與 `suppressed_new` 照 `sep_emptied` 加進 `_lint_new_out`。
- 判成 `not-checked` 並寫 `_LINT_WT_DELIBERATE`,與 `sep_emptied` 同一格。file: `scripts/lumos:47054`, `scripts/lumos:47069`, `scripts/lumos:45079`
- N2 提醒的標法「[副檔名 第 N 條] N2:…」,與 `_lint_android_ci_advisories` 的「[kt 第 N 條] A3:…」同一寫法。健檢也是另起一則 `warn([], …)`。file: `scripts/lumos:44478`, `scripts/lumos:4238`, `scripts/lumos:4244`

不對齊:

- `lumos dotnet-sarif` 的離開碼與訊息前綴跟 `cmd_dart_sarif` 不同。
  - 既有:「寫不出或讀不懂」一律回 2,stderr 以「擋下:」開頭。file: `scripts/lumos:69904`
  - 設計:一份報告都沒有、或找不到 dotnet 回 1,訊息無「擋下:」前綴;只有 `--out-dir` 含逗號或分號才回 2。
severity: minor
  - blocking: 否
  - 引句:「跑完資料夾裡至少有一份 `*.sarif` → 回 0(不管 `dotnet` 的離開碼,有編譯錯誤照樣有報告);一份都沒有 → 回 1。」

- `_lint_spawn` 加 `log_path`,讓開程序多出第三種輸出接法。
  - 既有:docstring 寫明 argv 模式是「stdout 接 `out_path`、stderr 丟掉」,shell 模式是兩邊都丟;並強調「用不用 shell 只有一種傳法」。file: `scripts/lumos:46200`
  - 設計:`log_path` 給了就 stdin 接空裝置、stdout 與 stderr 寫進同一支檔。
  - 這不是新機制,但現有的兩種模式組合變成三種,需要把它寫進 docstring 的組合說明。
severity: minor
  - blocking: 否
  - 引句:「給了就把標準輸入接到空裝置、標準輸出與錯誤輸出寫進那支檔(放在暫存資料夾);沒給時行為不變。」

## 3. 第二種做法:有一條 major

訊號處理引入了第二套做法。
- 專案現有兩套:`_lint_wt_on_term`(SIGTERM,直接離開)與 `_situation_rule_signals`(SIGTERM、SIGHUP、Ctrl-C 的業界兩段式)。file: `scripts/lumos:45260`, `scripts/lumos:80195`, `scripts/lumos:80251`
- `_situation_rule_signals` 的 docstring 說明:第一個訊號轉成 `KeyboardInterrupt`,走 `_isolated_worktree` 的 finally,第二個訊號才強制結束。圖譜也記了這是慣例。file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:46`
- 設計卻另寫一個「SIGTERM、SIGHUP 換成丟例外的處理器、離開時還原、第二次照系統預設結束」。
- 同一個「例外走 finally 收工作樹」的需求已有現成函式(含「不在主執行緒不裝」「進來前是忽略就不動」的判斷)。
- 設計的第二次訊號行為(系統預設)跟既有的 `_situation_rule_force_exit`(先收程序群組再 `os._exit`)也不同。
- 接手的人要在三套處理器之間猜。
- 建議改成直接用 `_situation_rule_signals`。如果非得另寫,至少要在計劃裡說明為何不能重用。
severity: major
- blocking: 是
- 引句:「第二次收到同一個訊號照系統預設結束(不吞訊號)。不在主執行緒時不裝處理器。收程序的保證是整組強殺」

其他「第二種做法」的檢查:
- 另開宣告檔 `.lumos/lint-project.json` 有 `lint-deps.json` 的先例,轉接指令有 `dart-sarif` 與 `sqlfluff-sarif` 的先例。
- 核心裡的 `dotnet build` 正則提醒:Android 的 detekt 提醒本來就在核心裡看指令字面判。file: `scripts/lumos:44615`
- 所以兩者都不算第二種做法。

另一條 minor:`{LUMOS}` 是新佔位符。
- 既有宣告範本寫死 `python3 scripts/lumos …`。file: `scripts/lumos:69795`, `scripts/lumos:69908`
- 但整專案命令的 cwd 是取出的樹,樹裡內附的版本可能很舊。設計明講「用同一支工具」是有理由的。
- 結構上沒有重複機制,但兩種寫法並存,宣告檔寫的人要知道什麼時候用哪一種。⚠ 交編排者:既有做法本身是「cwd 就是工作目錄、用相對路徑」,沒有對照組可直接判。
severity: minor
- blocking: 否
- 引句:「兩邊都用同一支工具,不用那棵樹裡內附的版本。」

## 4. 落點:合理,有一處補充

- `lands_in` 三篇都已存在,各管的檔都是 `scripts/lumos`,三篇掛 0 份計劃。
- `Systems/pitfalls-lint-adapter`:責任欄明寫「讀 .lumos/lint.json 與 lint-deps.json 的宣告、改動前後兩份快照各跑一次、SARIF 解析合併…三支 SARIF 橋接」。整專案宣告檔、涵蓋清單、`dotnet-sarif` 都落在這裡,對齊。file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:7`
- `Systems/lint-declaration-health`:管宣告格式驗證,放兩支宣告檔的驗證與 N2 合理。
- `Systems/pitfalls-code-loop`:已有 16 處講新增告警閘的判定與擋下訊息,放 `uncovered` 與 `suppressed_new` 合理。但它沒有寫負責範圍,建議這次順手補上。
- 補充:若第 3 問的訊號處理照建議改用 `_situation_rule_signals`,沒有新決策需要記錄。若仍另寫,需要把這條 WHY 記進 `Systems/guard-kill`(訊號慣例在那裡)。

不對齊共 6 條,其中 major 1 條
