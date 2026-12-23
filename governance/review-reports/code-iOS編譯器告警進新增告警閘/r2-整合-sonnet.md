severity: minor

沒找到 blocker 或 major。三條 minor：一條是修補帶來的行為回歸，兩條是文件跟程式對不上。

### F1 拿掉 git 變數時，連用環境變數帶的連線設定也一起失效
severity: minor
blocking: 否
引句:「拿掉指到目前這個 repo 的那組變數(GIT_DIR、GIT_WORK_TREE、GIT_INDEX_FILE…),其他照留(連線設定還要用)。」
file: `scripts/lumos:88547`
依據: repro: `python3.14 -B p.py`（載入 ed143ec64 的 `scripts/lumos`，設好 GIT_CONFIG_* 後比對 `_git_foreign_env()` 前後的 `git ls-remote --get-url`）
```
kept: ['GIT_CONFIG_KEY_0', 'GIT_CONFIG_VALUE_0', 'GIT_SSH_COMMAND']
orig 0 https://example.invalid/a/b
foreign 0 https://github.com/a/b
```

- **輸入**：CI 或本機用 `GIT_CONFIG_COUNT` 加 `KEY_0`／`VALUE_0`（或 `git -c` 帶來的 `GIT_CONFIG_PARAMETERS`）設 `url.insteadOf`、代理或認證，好讓 Xcode 抓私有套件。
- **路徑**：`_git_foreign_env` 照 `git rev-parse --local-env-vars` 拿掉清單，清單裡有 `GIT_CONFIG_COUNT` 與 `GIT_CONFIG_PARAMETERS`。`_xcb_build` 把這份環境交給 `xcodebuild`。
- **壞在哪**：剩下的 `KEY_0`／`VALUE_0` 沒有 `COUNT` 就失效，抓套件失敗，兩版都建置失敗，閘只說沒檢查到、不擋。
- **範圍**：照 githooks 官方做法本來就會清這組，跟計劃文字一致。不對的是「連線設定還要用、其他照留」這句保證，而技能文件列的建置失敗原因也沒有這一項。

歸因：有證據的修復回歸。同一支 `_xcb_run`，傳入四個 `GIT_CONFIG*` 變數，兩版結束碼都是 0：
- 修前 58baf668d：`xcodebuild` 看到 `COUNT`、`KEY_0`、`PARAMETERS`、`VALUE_0` 四個。
- 修後 ed143ec64：只看到 `KEY_0`、`VALUE_0`。

### F2 安裝維運表寫「做不出報告才 rc2」，實際上寫出報告也會回 2
severity: minor
blocking: 否
引句:「建置失敗照樣交報告、rc0,做不出報告才 rc2」
file: `skills/lumos-project-notes/commands/07-安裝維運.md:16`
依據: repro: `python3.14 -B q.py repo`（`_xcb_run({"rc": 70, "no_bundle": True})`）
```
no bundle rc70 -> exit 2 report: [('error', 'LUMOS-BUILD-FAILED', None, None, 'xcodebuild 建置失敗(離開碼 70),但結果檔裡沒有任何錯誤')]
```

- **輸入**：建置離開碼不是 0，而且結果檔不在或讀不懂。
- **路徑**：`_xcb_build` 先 `_xcb_write` 寫出報告與空清單，再回傳理由，指令因此回 2。
- **壞在哪**：「建置失敗回 0」與「只有做不出報告才回 2」兩半都不成立，跟 S4、計劃〈範圍〉1、函式說明衝突。`scripts/lumos:115254` 的子指令 help 有同樣一句「做不出報告才 rc2」。
- **影響**：閘不看離開碼，所以只影響手動照文件判讀的人。

歸因：有證據的原有漏查。`q.py` 在修前版本被 `tail` 截掉了這一行，我沒有拿到修前的實跑輸出。依 `58baf668d..ed143ec64` 的差異，修前表格寫的是「失敗 rc2」，同樣不精確；這次改寫後仍然不對。

### F3 新增的 `#Preview` 看不到情形寫得比實際窄
severity: minor
blocking: 否
引句:「同一個 `#Preview` 裡消掉一條、又新增一條同類的告警：兩條都算在 `#Preview` 那一行」
file: `skills/swift-idioms/SKILL.md:327`
依據: repro: `python3.14 -B p.py`（直接呼叫 `_lint_new_diff_claims`：同一檔兩個首行相同的 `#Preview {`，第一個的告警消掉、第二個新增一條）
```
two different #Preview blocks, new: ([], 0)
```

- **輸入**：同一支 `.swift` 有兩個 `#Preview {` 區塊。改動消掉第一個區塊的 `NoUsage`，在第二個區塊新增一條。
- **路徑**：`_lint_new_key` 的身分是規則、檔、該行程式片段。兩處片段都是 `#Preview {`，訊息不進身分。
- **壞在哪**：新告警被說成乾淨。文件說限於「同一個 `#Preview`」，實際是同檔內首行相同的所有 `#Preview`。

歸因：未判定是不是回歸。比對行為是既有的，這句不完整的說明是修補新增的。

## pitfalls 與證據包
誤報: E69b5ea68c64f 理由:`_xcb_file_lists` 讀檔就在 `with open(...)` 裡，handle 會關。

這筆命中在本次新增的程式上，不是舊存量。併發類題目依指示判範圍外。秘密掃描在證據包裡是 `not_checked`（off），我沒有補做。

## 修補鏡頭三問

兩版都用 `git clone --shared` 的複本，修前切到 58baf668d。修後版的測試檔複製到修前複本執行，載入的是該複本自己的 `scripts/lumos`。指令一律是 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <名>`。

**① 原問題有沒有行為證據（repair）**

| 案例 | 修前 | 修後 |
|---|---|---|
| 檔名寫法 `xcodebuild_sarif_name_forms` | 3 過 3 紅（é、韓文、濁音照拆開寫法寫出，巨集對不回） | 通過 |
| 閘擋 é 檔名 `lint_new_xcodebuild_bridge` | 4 過 1 紅 | 通過 |
| git 變數 `xcodebuild_sarif_git_env` | 1 過 1 紅（`GIT_DIR` 傳下去） | 2 過 0 紅 |
| 收子孫 `kill_run_tree` | 2 紅，但原因是函式與 `tree` 參數不存在，不是行為對照 | 7 過 0 紅 |
| 對不回去的條數 `xcodebuild_sarif_macro` | 9 過 1 紅 | 通過 |
| 寫檔順序 `xcodebuild_sarif_write_order` | 1 過（行為本來就對，這輪只補了測試） | 通過 |

- 修後另用真 Xcode 跑了一次：自造 Swift 套件，路徑含空白，`Sources/App/Café.swift` 加一行沒用到的變數，跑 `lint-new --diff "HEAD..$(git stash create)"`，結果是 blocked、1 條新增告警，花 17 秒。修前版沒用真 Xcode 對照。
- 收子孫的修前行為沒有做成可比的實跑，這一項的對照判未判定。

**② 正常、錯誤與相鄰路徑（preserve）**

| 案例 | 修前 | 修後 |
|---|---|---|
| `xcodebuild_sarif_results`／`args`／`covered` | 3／3／6 過 | 通過 |
| C# 報告 `cs_gate_dotnet_build_errors`（各用自己那版的測試檔） | 55 過 | 55 過 |
| `lint_project_uncovered_other_command`、`cs_gate_project_coverage` | 未跑 | 3 過、18 過 |

- `_kill_run` 其他呼叫端只收自己那一組，修後由 `kill_run_tree` 的斷言覆蓋。
- 不成立的一項是「連線設定照傳」，見 F1。

**③ 新發現在兩版的結果**：F1 修前正常、修後失效。F2 是原有漏查（修前只有文字差異證據）。F3 未判定。

## 固定席筆記逐條

| 節點 | 判定 |
|---|---|
| guard-kill（兩條 INVARIANT） | 不影響。改到共用的 `_kill_run`／`_kill_proc_group`，但 `tree` 預設關，沒帶標記時 `kin=()`，rc 優先序與 `--json` 輸出沒碰。guard kill 的測試我沒跑 |
| bound-tests-gate | 不影響。走 `_kill_run` 預設值，收程序行為同前 |
| pitfalls-code-loop | 不影響。pitfalls 掃描與 code-loop 判定沒有改 |
| lumos-cli-lifecycle | 不影響。沒碰 re-inject 與 sentinel 區塊 |
| lumos-cli-read | 不影響。沒碰 search 的濾網 |
| 測試假綠形態 | 符合。收子孫與檔名寫法的測試有 `★前置★` 斷言證明現場成立 |
| loop-convergence-recording | 不影響。沒改收斂紀錄的程式 |
| 測試執行器 | 不影響。`test_lumos.py` 只加改測試與假工具，沒改執行器 |

超出上限只列名的節點沒有逐篇讀。pitfalls-lint-adapter 與 lint-declaration-health 兩篇的新增句子跟程式對得上。

**新增殘留**：`governance/residual-index.json` 在本範圍沒有差異，`docs/.governance-log.jsonl` 的新增列裡沒有 `residual` 字樣。所以沒有要逐條答的殘留問答，這是翻差異得出的。

## 實際跑過的指令與要交代的事
- 修後複本：`-k xcodebuild`（89 過）、`kill_run_tree`、`docs_enumeration`（17 過）、`cs_gate_dotnet_build_errors`、`lint_project_uncovered_other`、`cs_gate_project_coverage`、`xcodebuild_sarif_git_env`。
- 修前複本：上面兩張表列出的那幾個 `-k`。
- 另跑 `p.py`、`q.py`、`lumos pitfalls --diff … --no-lint`、`lumos --help`。
- **超出 xcodebuild 次數上限**：我自己的 `lint-new` 建了兩版，但 `-k xcodebuild` 也選中了 `t_lint_new_xcodebuild_real`，它又跑了真的 xcodebuild，合計超過「最多兩次」。沒有開模擬器。
- 沒跑全套，沒帶任何 `LUMOS_SKIP_` 變數，沒改 `/Users/enzo/harness/lumos-ios-l1` 的檔。該處兩個已修改的檔在我開始時就是那樣。
- 我的臨時目錄已用指定的那行 `rm -rf` 刪掉。測試框架與 `q.py` 在系統暫存區建的 `gctl-*` 資料夾沒有清。

最高等級：minor
