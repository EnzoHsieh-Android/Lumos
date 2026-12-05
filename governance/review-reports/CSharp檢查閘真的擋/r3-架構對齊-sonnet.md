severity: minor

我只對照程式與規格,沒有跑任何實驗,也沒寫任何檔。審的是 r3-snapshot.md 的現行內容,沒讀〈審計修正紀錄〉的結論。結論是沒有 major,有 8 條 minor。其中第 3 條和第 4 條我判不準,標了 ⚠ 交編排者。整體結構跟既有做法一致:隔離工作樹、`_lint_spawn`、`_kill_proc_group`、`_lint_new_out` 的判定骨架、`not-checked` 加 `_LINT_WT_DELIBERATE`、另開宣告檔、語言專屬的轉接指令,都沿用既有的。

## 問 1:分層與依賴方向

**對齊。** 沒有跨層直呼。

- 呼叫層次一致。新函式 `_lint_new_run_projects` 掛在 `_lint_new_tools` 檔案命令跑完之後,跟 `_lint_new_run_cmds` 同一層。file: `scripts/lumos:47225`、`scripts/lumos:47300`
- 隔離工作樹沿用 `_isolated_worktree(…, prefix, sweep_repo=…)`,現有兩個使用者的呼叫形狀相同。file: `scripts/lumos:29003`、`scripts/lumos:24571`、`scripts/lumos:29376`
- 殘骸清掃走 `_isolated_worktree_sweep`,它本來就借 `_lint_new_clean_stale` 的規則。file: `scripts/lumos:29057`
- 中斷處理用 `_situation_rule_signals`。choice-kill 等多處已跨子系統共用它,先例成立。file: `scripts/lumos:80194`、`scripts/lumos:83435`、`scripts/lumos:85114`
- 判定骨架改的是 `_lint_new_out`、`_lint_new_classify`、`_lint_new_wt_json`、`_lint_new_cli_items`、`_lint_new_cli_unchecked`。這些跟 `sep_emptied` 從記錄、判定到印出的路徑完全一致。file: `scripts/lumos:47069`、`scripts/lumos:47054`、`scripts/lumos:44865`、`scripts/lumos:45587`
- 「有沒有宣告」不動 `_lint_new_declared`,只在 `_lint_new_verdict` 與 `_lint_new_tools` 兩處另加 `or`。這會讓同一個判斷出現兩份寫法,但結構沒錯。file: `scripts/lumos:47220`、`scripts/lumos:47116`、`scripts/lumos:47233`

## 問 2:命名與錯誤處理

**大致對齊,有兩處對不上。**

- 沿用既有寫法的地方:
  - `env` / `budget` 兩種沒跑到的記法,跟既有的 `undone` 種類一致。file: `scripts/lumos:47300`
  - 骨架新增的兩個鍵,跟 `sep_emptied` 一樣是列表。file: `scripts/lumos:47069`
  - 事件的種類用連字號,跟 `no-baseline`、`relax-deferred` 同一種命名。file: `scripts/lumos:47164`、`scripts/lumos:47191`
- 對不上的有兩處,見下面第 1 條和第 7 條。

**minor 1:`_lint_shape_advisories(config, proj)` 的簽名跟鄰居不同,N3 照字面做不出來。**

- 鄰居的簽名都是 `(config, repo_root)`。file: `scripts/lumos:44615`、`scripts/lumos:44478`
- N3 要看 `repo_root` 底下的 `scripts/lumos` 內容,但簽名沒有 `repo_root`。
- 鄰居的提醒文字有代號表、有 `_lint_detekt_print` 那種三段式印法。規格沒交代 N2、N3 的文字放哪、誰來印。
- N3 是整個專案層級的提醒,卻沒有鄰居那種 `[CI] T4:` 的標法。
- 建議簽名補上 `repo_root`,並照 `_DETEKT_ADVICE_TEXT` 與 `_lint_detekt_print` 的樣子寫表和印法。
- file: `scripts/lumos:44615`、`scripts/lumos:45669`、`scripts/lumos:4238`
severity: minor
- blocking: 否
- 引句:「新函式 `_lint_shape_advisories(config, proj)`」

**minor 7:新增的兩種事件不進健檢統計。**

- 既有慣例是每種寫進治理帳的種類都列在 `_LINT_NEW_COUNTED_KINDS`,健檢逐項數。`_lint_new_autopass_count` 的註解寫明「沒有人去數,承認風險那句話就只是空頭支票」。
- 規格刻意不把 `uncovered`、`suppressed-new` 放進去。
- 回頭看這兩種只靠 REVISIT 手動去搜帳。
- 這是結構性的選擇,所以不判 major。
- file: `scripts/lumos:47392`、`scripts/lumos:4259`
severity: minor
- blocking: 否
- 引句:「兩種都不加進擋放統計用的 `_LINT_NEW_COUNTED_KINDS`」

## 問 3:第二種做法

**沒有 major。** 有四個疑似第二種做法的地方,判成 minor 或 ⚠。

**minor 2:副檔名對應另寫一份的風險。**

- 既有做法是共用 `_lint_stacks_for_diff` 與 `_lint_file_ext`(認 shebang)。`_lint_new_cmd_targets` 的註解寫明「自己再寫一份等於同一件事兩套實作」。`_unseen_lint_seen` 也明寫沿用它。
- 整專案宣告檔的形狀剛好是 `{副檔名: [命令]}`,可以直接餵 `_lint_new_cmd_targets`。
- 規格只說「要掃的檔裡有它那個副檔名」,又說上下文帶 `head_files`,沒指定用哪一支比對。照字面最容易又寫一份 `Path.suffix`。
- 第 9 項的 `_unseen_lint_seen` 也是同一個問題。
- file: `scripts/lumos:46598`、`scripts/lumos:44116`、`scripts/lumos:46568`、`scripts/lumos:86745`
severity: minor
- blocking: 否
- 引句:「一條整專案命令只在要掃的檔裡有它那個副檔名時才跑。」

**minor 3 ⚠:`{LUMOS}` 是呼叫轉接指令的第二種寫法。**

- 既有宣告都寫 `python3 scripts/lumos dart-sarif`,用專案內附的那份。file: `scripts/lumos:69908`、`scripts/lumos:69795`、`scripts/lumos:69829`
- 規格新增 `{LUMOS}` 佔位符,理由是兩邊(改動前、現在)要用同一支工具,不能用舊樹裡內附的舊版。這個理由站得住,而且 N3 有補償。
- 但專案裡從此有兩種「宣告怎麼叫 lumos」。
- 我判不準這算不算第二種做法,因為舊樹缺轉接指令是真實限制,交編排者。
severity: minor
- blocking: 否
- 引句:「兩邊都用同一支工具,不用那棵樹裡內附的版本。」

**minor 4 ⚠:佔位符的替換與辨認,跟既有的機械守衛不同。**

- 既有做法有兩種並存。
  - 檔案佔位符走 `_lint_cmd_with_files` 的一次掃描替換,並由 AST 白名單測試釘住:名單外的函式只要提到 `{LINT_FILES}` 或 `{LINT_FILES_CSV}` 就紅,而且只准一處做替換。file: `scripts/lumos:46474`、`scripts/test_lumos.py:17501`
  - `{LINT_SARIF_OUT}` 則是 `cmd.replace(…)`,沒有守衛。file: `scripts/lumos:46288`
- 規格選了後者的做法(「照檔案命令換 `{LINT_SARIF_OUT}` 的同一種做法」),又宣稱辨認「只由 `_lint_is_project_cmd` 一支回答」,卻沒有對應的機械守衛。
- `lint-declaration-health` 記過同一件事的教訓:第一版只在註解寫「唯一實作」,被打臉後才改成機械保證。
- 另一個具體後果:規格要 `_lintproject_validate` 拒絕檔案佔位符。照字面在函式裡寫 `{LINT_FILES}` 字面或用 `_LINT_NEW_FILES_TOKEN`,會讓白名單測試 `t_lint_files_substitution_has_one_implementation` 紅。該呼叫共用的 `_lint_gate_covers(cmd)`。
- 既有做法本身就有兩種風格,所以標 ⚠。
- file: `scripts/lumos:46441`、`scripts/test_lumos.py:17501`
severity: minor
- blocking: 否
- 引句:「辨認與替換照檔案命令換 `{LINT_SARIF_OUT}` 的同一種做法(字面替換加 shell 引號),不另寫解析器。」

**minor 5:`keep_suppressed` 傳不到,而規格又不准改 `_lint_new_run_cmds` 的簽名。**

- 呼叫鏈是 `_lint_new_tools` → `_lint_new_run_cmds` → `_lint_new_run_one` → `_lint_run_and_parse`。
- 規格說 `_lint_new_run_cmds` 簽名不動,又說只有 `_lint_new_tools` 那條路傳 `True`,中間一層接不起來。
- 既有做法是走 `cfg`:例如 `wcfg = dict(cfg, …, wt_argv=True)`,再由 `cfg.get("wt_argv")` 往下傳。規格沒指這條路,實作者很可能改簽名。
- file: `scripts/lumos:47300`、`scripts/lumos:47332`、`scripts/lumos:45563`
severity: minor
- blocking: 否
- 引句:「`_lint_new_run_cmds` 的簽名與回合結束檢查那個呼叫端都不動」

**minor 6:新開的程序沒登進既有的登記表。**

- `_situation_rule_force_exit`(第二個訊號)只收 `_KILL_RUN_LIVE` 登記的程序群組。`_kill_run` 開的程序會登記。file: `scripts/lumos:80176`、`scripts/lumos:29126`
- 規格用 `_lint_spawn` 開的整專案命令程序,沒有登記進去。
- 第一個訊號走 finally 整組強殺沒問題。但兩個訊號極近、第一個的 finally 還沒跑到時,強制結束收不到這支程序,建置程序群組會變孤兒。
- 這跟規格宣稱的「收程序的保證是整組強殺」有落差,建議照 `_kill_run` 登記進 `_KILL_RUN_LIVE`。
- file: `scripts/lumos:80176`、`scripts/lumos:29126`
severity: minor
- blocking: 否
- 引句:「收程序的保證是整組強殺,不靠命令自己關常駐程序」

**其餘是對齊的。**

- 隔離工作樹在暫存區建整棵樹,跟 `.lumos/lintbase-` 快照並存。兩者用途不同:快照是為了讓工具找得到專案設定,整棵樹是為了整專案編譯。它們各有各的殘骸清掃,清掃規則也借用。
- `_lint_spawn` 加 `log_path` 是在同一支函式上擴充,規格也寫進說明文字。file: `scripts/lumos:46200`
- 把 `_lint_run_and_parse` 的解析段抽成共用的 `_lint_sarif_claims`,是對的做法。file: `scripts/lumos:46251`
- dotnet 的字面判斷放在核心(`_lint_shape_advisories` 的 `dotnet build|msbuild` 正則),跟 detekt 的提醒一樣放在核心,不是新做法。file: `scripts/lumos:44615`
- 轉接指令照 `cmd_dart_sarif` 的離開碼慣例。file: `scripts/lumos:69904`

## 問 4:落點

**大致合理,有一處沒交代清楚。**

- 驗證與提醒落到 `lint-declaration-health`,宣告檔、報告資料夾、轉接指令落到 `pitfalls-lint-adapter`,判定與輸出落到 `pitfalls-code-loop`。
- 這跟現況一致:`_lint_new_classify`、`not-checked` 的說明在 `Systems/pitfalls-code-loop.md`,`pitfalls-lint-adapter` 的 responsibility 也明寫不負責擋下訊息的組法。上一層「誠實層」的「沒看的檔」也落在 `pitfalls-code-loop`。
- 三篇都管同一支 `scripts/lumos`、都沒掛計劃,所以光看「管幾支檔」分不出誰更合適,我是靠 responsibility 文字與既有內容判的。

**minor 8:lands_in 沒交代三件事該寫進哪一篇。**

- 第 8 項的併發型樣、第 9 項的 `_unseen_lint_seen`,以及補強 `_isolated_worktree` 的那段(它被 guard-kill 與修正關卡共用),都沒說寫進哪一篇。
- `pitfalls-lint-adapter` 的 responsibility 目前寫「讀 lint.json 與 lint-deps.json 的宣告」「三支 SARIF 橋接」。多一支宣告檔和第四個橋接之後,這句會過期,規格沒提要改。
- `pitfalls-code-loop` 是 355 行、沒寫負責範圍的大節點。上一層「誠實層」已經寫進去,這次再加只會更肥。
- 現有三篇都能放,不需要另開一篇。
- file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:6`
severity: minor
- blocking: 否
- 引句:「lands_in 三篇:[[Systems/pitfalls-lint-adapter]]」

不對齊共 8 條,其中 major 0 條

暫存清理:我沒有建立 `/tmp/lumos-seat-work/CSharp檢查閘真的擋/架構對齊-sonnet`,已照派工詞跑過那行 `rm -rf`,該目錄本來就不存在。
