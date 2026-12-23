severity: minor

整份 diff 沒找到會做錯事的重大問題,下面三條都是輕微的。

### F1 指令說明講的離開碼,跟「建置失敗又讀不到結果檔」的實際行為不一致
severity: minor
blocking: 否
引句:「建置失敗也交報告,做不出報告才 rc2)」
file: `scripts/lumos:115254`
依據: file: `scripts/lumos:88579`

- **輸入與路徑**:假 xcodebuild 離開碼 70、沒有結果檔。`_xcb_build` 先照寫一份帶 `LUMOS-BUILD-FAILED` 的報告與空清單,接著回一段理由,`cmd_xcodebuild_sarif` 回 2。
- **不一致處**:這時報告做得出來,離開碼卻是 2,跟「做不出報告才 rc2」相反。計劃 S4 那一列寫的是「寫出報告、離開碼 2」,程式照計劃做,錯的是說明文字。
- **同一句的另一份**:`skills/lumos-project-notes/commands/07-安裝維運.md:16` 寫「建置失敗照樣交報告、rc0」,有一樣的問題。
- **影響**:閘不看離開碼,所以不影響判定。照文件手動跑或寫腳本的人會誤判。
- **歸因:有證據的修復回歸(限指令說明這一句)**。`git show 58baf668d:scripts/lumos | grep 'add_parser("xcodebuild-sarif"'` 修前寫的是「失敗 rc2」,修後改成現在這句。技能檔那一行修前寫什麼我沒查,未判定。

### F2 清環境時把用環境變數帶的 git 設定一起拿掉,跟函式自己寫的「連線設定要留」不符
severity: minor
blocking: 否
引句:「其他照留(連線設定還要用)。」
file: `scripts/lumos:88546`
依據: repro: 在 ed143ec64 的複本載入 scripts/lumos,設好下列變數後呼叫 `_git_foreign_env()`
```
os.environ: GIT_CONFIG_COUNT=1, GIT_CONFIG_KEY_0=url.https://x/.insteadOf, GIT_CONFIG_VALUE_0=git@x:, GIT_SSH_COMMAND=ssh
輸出: {'GIT_CONFIG_COUNT': False, 'GIT_CONFIG_KEY_0': True, 'GIT_SSH_COMMAND': True}
```

- **原因**:`git rev-parse --local-env-vars` 的清單裡有 `GIT_CONFIG_COUNT` 與 `GIT_CONFIG_PARAMETERS`。前者是用環境變數注入 git 設定的開關。
- **失敗情境**:有人靠 `GIT_CONFIG_COUNT` 注入 `insteadOf` 或憑證設定去抓私有 Swift 套件。`KEY_0`、`VALUE_0` 留著,開關被拿掉,設定整組失效。套件抓不到,兩版建置都失敗,閘每次都講沒檢查到。
- **界線**:git 官方文件要求掛鉤清掉整組清單,所以這是照規矩做的副作用。我沒有用真的私有套件跑到建置失敗,只驗到變數被拿掉。
- **歸因:有證據的修復回歸**。修前 58baf668d 沒有 `_git_foreign_env`,xcodebuild 直接繼承整個環境;修後才拿掉。查法是對兩版各跑 `git show <版本>:scripts/lumos | grep -n "def _git_foreign_env"`,只有修後有。

### F3 「任一版交過清單就分流」改壞成只看現在那版,測試照綠
severity: minor
blocking: 否
引句:「mine = skip if any(s["covered"] is not None for s in j["sides"].values() if s) else ()」
file: `scripts/lumos:58672`
依據: repro: 在 ed143ec64 的複本把那一行改成只看 `head` 那一版,再跑 `python3.14 scripts/test_lumos.py -k lint_project_uncovered`
```
M5 mine只看現在那版 rc 0 3 passed, 0 failed
```

- **缺口**:「命令只在改動前那版交過清單」這個情形沒有案例。
- **影響**:現在的程式是對的。兩支轉接指令正常路徑兩版都會寫清單,我想不出常見的觸發情境,所以只是覆蓋面的缺口。
- **歸因:未判定**。同一行在 58baf668d 與 ed143ec64 都有(`git show` 加 grep 確認),修前版我沒跑這個改壞實驗。

### 修補三問

**怎麼驗的**
- 「修後」是 ed143ec64 的複本。
- 「修前」是 58baf668d 的複本,只把修後的 `scripts/test_lumos.py` 蓋過去。用 `git log -1` 確認提交,用 `grep -c _kill_freeze_tree` 確認載入的是舊程式(舊 0、新 2)。
- 指令一律是 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <關鍵字>`。

**① 原問題的修復有沒有行為證據**

| 案例(-k) | 修前 | 修後 | 判定 |
|---|---|---|---|
| `xcodebuild_sarif_name_forms` | rc1,3 紅 | rc0,6 過 | 有證據修好 |
| `lint_new_xcodebuild_bridge` | rc1,「檔名含 é」回 clean | rc0,5 過 | 有證據修好(假 xcodebuild) |
| `xcodebuild_sarif_git_env` | rc1,`GIT_DIR` 傳下去了 | rc0,2 過 | 有證據修好 |
| `xcodebuild_sarif_macro`(對不回去的條數) | rc1,1 紅 | rc0,10 過 | 有證據修好 |
| `xcodebuild_sarif_write_order` | rc0 | rc0 | 修前行為就對,這次只是補測試。修後把寫檔順序對調會 rc1 |
| `kill_run_tree` | rc1,缺 `_kill_freeze_tree` 與 `tree` 參數 | rc0,7 過 | 修前紅是缺符號,不算行為證據,未判定。修後拿掉 `tree=True` 會 rc1 |

**② 正常、錯誤與相鄰路徑**

| 案例(-k) | 修前 | 修後 | 判定 |
|---|---|---|---|
| `xcodebuild_sarif_covered` | rc0 | rc0 | 仍成立 |
| `xcodebuild_sarif_results` | rc0 | rc0 | 仍成立 |
| `xcodebuild_sarif_args` | rc0 | rc0 | 仍成立 |
| `cs_gate_dotnet_build_errors` | rc1(49 過 1 紅,舊程式沒有改名後的 `_lint_build_sarif_doc`) | rc0,55 過 | 修後通過;修前紅來自改名,兩版等值未判定 |

- 修後另跑 `-k xcodebuild_sarif` 全組:71 過 0 紅。
- 另外五個改壞實驗在修後都翻紅:涵蓋清單不排掉建置資料夾、建置資料夾裡的告警照收、整專案命令不收子孫、路徑遮罩拿掉後界、重複參數只擋一個。
- C# 整專案檢查那一整組(`cs_gate`)我只跑了上面那一支。

**③ 新發現在兩版的結果**:見各條的歸因。

### 未驗範圍
- **結果檔的網址編碼**:檔名含 `#`、`%`、`?` 時 Xcode 寫出的位置網址是否有編碼,沒驗到。
  - 第一次真建置因為方案名給錯而失敗。
  - 第二次帶了反斜線與全形空白的檔名,Xcode 自己就編不過(編譯器拿到的路徑被切壞)。
  - 兩次上限用完。兩次裡轉接指令都回 0,寫出 error 級結果與空清單。
- 外部套件的真專案、真的逾時收編譯子程序、Ctrl-C 路徑,都沒有重跑。

### 固定席筆記逐條

- **guard-kill(合約:離開碼優先序、`--json` 只印一行 JSON)**:不影響。`_kill_run` 的 `tree` 預設假,guard kill 沒傳,`_kill_proc_group` 裡 `kin` 是空的。這條路沒有新增輸出。
- **bound-tests-gate(合約:固定席綁的測試真跑,紅或懸空就擋)**:不影響。它同樣走預設的 `tree=False`,判定邏輯沒改。
- **lumos-cli-lifecycle(合約:re-inject 只蓋 sentinel 之間)**:不影響,diff 沒碰注入。
- **lumos-cli-read(合約:search 預設排除 superseded)**:不影響,diff 沒碰 search。
- **測試假綠形態(合約:還原翻紅釘要有前置斷言)**:沒違反。新的拒絕案例帶「★前置★」斷言。`kill_run_tree` 在修前版是因缺符號而紅,見上表。
- **pitfalls-code-loop(RISK)**:閘的步驟順序與擋下訊息沒改。`_lint_project_collect` 的分流是多擋方向。
- **loop-convergence-recording(RISK)**:不影響,diff 沒碰記帳。
- **測試執行器**:只新增測試案例,執行器沒改。
- **超出上限、只列名的其餘節點**:沒有逐篇讀,不做個別保證。改到的兩篇 `lint-declaration-health` 與 `pitfalls-lint-adapter`,我只讀了 diff 段落。
- **新增殘留**:diff 範圍裡 `governance/residual-index.json` 沒有變動。`docs/.governance-log.jsonl` 新增 16 行,其中 `residual-ask` 0 行。新增行裡的 `[residual:` 也是 0。所以沒有換編號或改字重問的殘留,也沒有第二個代理要核。
- **pitfalls manifest**:依派工詞,命中的是整支檔的既有存量,沒有要答的棧別檢核題;我沒另外跑那條指令。併發類題目在本 repo 判範圍外。

### 實際跑過的指令
- `git clone -q --shared` 兩份(修前、修後),`git diff`、`git show`、`git grep`。
- `python3.14 scripts/test_lumos.py -k …`:上面列的關鍵字,加上改壞實驗。
- 真的 `xcodebuild`:`xcodebuild -list` 一次;經 `lumos xcodebuild-sarif` 建置兩次,目的地是預設的通用模擬器,沒開模擬器。
- 直接呼叫 `_git_foreign_env()`。
- 收尾照指定的那一行字面指令刪掉我自己的臨時目錄。

**留給編排者清的東西**:我跑紅的測試(改壞實驗與修前版)在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 留下 `gctl-run-*` 現場。派工詞只准我刪自己那一層,所以沒動。能確認是我產生的有:
- `gctl-run-a75m_pzm`
- `gctl-run-i41orj3c`
- `gctl-run-ru1lonwq`
- `gctl-run-_y5xr3r9`
- `gctl-run-ih_ycm2l`
- `gctl-run-h0rnw64o`

修前版那幾次紅跑的目錄名沒有記到。

最高等級:minor
