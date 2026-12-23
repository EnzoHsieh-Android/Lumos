severity: clean

資安鏡頭沒有找到走得通的攻擊路徑,本席零發現。以下是逐類結果、已驗的主張與沒驗到的範圍。

## 逐類看過

**① 提示注入:沒有新的洞。**
- Swift 的 `#warning` 訊息可以帶換行和控制字元。我用真 Xcode 建置確認過,它會原樣進到 SARIF 的訊息欄,其中一種類型還附上原始碼那一行。
- 閘印給人看時走 `_lint_show`、`_lint_project_tail`,兩者都經 `_kill_esc` 消毒。JSON 輸出由編碼器跳脫。
- 這條「編譯器或檢查工具訊息進到 AI 眼前」的路原本就有,這次沒有放寬。
- `swift-demangle` 的參數一律以 `$s` 開頭,不會被當成選項。

**② 讀寫與執行越界:沒有新的洞。**
- 轉接指令只在 `--out-dir` 底下刪固定的兩個檔名,以及自己用 `mkdtemp` 開的建置資料夾。
- 寫檔走 `_write_bytes_atomic`,暫存檔用 `O_EXCL` 建立、再換名,不會順著捷徑寫出去。
- `xcodebuild`、`ps`、`git`、`xcrun` 都用參數陣列呼叫,沒有新的 shell 插值。
- xcodebuild 會執行專案自己的建置腳本。整專案宣告本來就能跑任意命令,這次沒有新增自動寫宣告的路徑。
- diff 新增行掃了信箱、常見金鑰樣式與私鑰標頭,沒有命中。

**③ 非刻意、一步就能繞過的守衛:沒有找到。**
- 真 Xcode 27.3 建置了檔名含 `#`、`?`、`%41`、`+`、空白、分號、中括號的檔,告警位置與涵蓋清單都解得回原檔。
- `_lint_project_collect` 的改動只讓沒交清單的命令多留結果,改動前後兩邊對稱。
- `_git_foreign_env` 用 git 自己列出的清單拿掉變數。在壞的 `GIT_DIR` 下與 repo 外,這個指令照樣列得出來。
- `tree=True` 只在整專案命令打開。正常跑完不會呼叫 `_kill_proc_group`,所以不會對已回收的 pid 去停別人的程序。

## 修補鏡頭三問

修前是 `58baf668d`,修後是 `ed143ec64`。兩版各用一個 `--shared` 複本,跑前以 `git rev-parse` 確認版本。修復案例在修前那版只把 `scripts/test_lumos.py` 換成修後的,被測的 `scripts/lumos` 仍是舊的。指令一律是 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <關鍵字>`。

修後那幾次有接 `| tail`,我只記到總結列,沒有另記離開碼。

### ① 原問題的修復效果

| 案例 | 修前 | 修後 |
|---|---|---|
| `xcodebuild_sarif_name_forms` | rc 1,3 過 3 紅:告警寫成拆開的寫法,巨集對不回 | 含在 `-k xcodebuild_sarif` 的 71 過 0 紅 |
| `xcodebuild_sarif_git_env` | rc 1,`GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE` 傳給了 xcodebuild | 同上,全過 |
| `xcodebuild_sarif_macro` 的條數 | rc 1,9 過 1 紅:「5 條」那一項 | 同上,全過 |
| `t_kill_run_tree` | rc 1,兩支都因函式或參數不存在而例外,這不算行為證據 | 7 過 0 紅 |
| 自寫探針:整專案命令 3 秒逾時,孫程序另開群組 | 孫程序還活著(`ps` 狀態 `Ss`),探針 rc 0 | 孫程序不在了,探針 rc 0 |
| `xcodebuild_sarif_write_order` | rc 0,1 過 | 含在 71 過裡 |

- 寫檔順序那一項修前就是對的,這次只是補了測試,不能算成這次修好的行為。
- 逾時收子孫的行為證據以探針那一列為準。探針直接呼叫 `_lint_project_run_one`,輸出裡印出 `has_tree=False` 與 `True`,可確認載入的是哪一版。

### ② 正常、錯誤與相鄰呼叫路徑

下列同一案例兩版都跑過,修前用修前版自己的測試檔:

| 案例 | 修前 | 修後 |
|---|---|---|
| `t_cs_gate_dotnet_build_errors`(共用函式改名) | 55 過 | 55 過 |
| `t_guard_kill_rc_precedence` | 4 過 | 4 過 |
| `t_xcodebuild_sarif_results`、`_covered`、`_args` | 3、6、3 過 | 含在 71 過裡 |

只在修後跑的,兩版比較是未判定:
- `t_guard_kill_json_purity` 6 過
- `t_reinject_preserves_outside` 3 過
- `t_swift_lint_unwired_xcodebuild_only` 12 過
- `t_lint_new_xcodebuild` 6 過,含真 Xcode 那一支

### ③ 新發現的同一案例

本席沒有新發現,不適用。

## 沒驗到的

- 沒有在真的附加工作樹裡用 `git push` 走完掛鉤。`GIT_DIR` 那項的證據來自假的 xcodebuild。
- 沒有用真 xcodebuild 做逾時收程序。
- 沒有跑全套測試,Windows 沒驗。

## 固定席筆記逐條

- **guard-kill**(rc 優先序、`--json` 純度):不破壞。`_kill_run` 新參數 `tree` 預設為假,沒帶標記的程序走原路。兩支綁定測試通過。
- **lumos-cli-lifecycle**(re-inject 保留區塊外內容):不破壞。這段程式沒改,綁定測試通過。
- **lumos-cli-read**(search 排除 superseded):不破壞。diff 沒碰搜尋。
- **bound-tests-gate**:不破壞。`code-loop check` 的判定沒改,`_kill_run` 的預設行為不變。
- **測試假綠形態**(還原翻紅要配前置斷言):新的逾時、S5、檔名寫法測試都有「★前置★」斷言。S12 用 `got is not None` 確認假 xcodebuild 真的跑到。
- **pitfalls-code-loop、loop-convergence-recording(★RISK★)、測試執行器**:改動沒碰它們管的判定或執行器。
- **超出上限只列名的那些**:diff 的程式改動集中在收程序、整專案比對、Swift 提醒與 xcodebuild 轉接,沒看到碰它們的地方。我沒有逐篇打開讀。
- **殘留問答**:這次範圍沒改 `governance/residual-index.json`,`docs/.governance-log.jsonl` 的新增列裡沒有 `residual-ask`。沒有要比對的殘留,所以換編號或改字重問、第二代理兩問不適用。

## 跑過的指令與偏差

- 讀了派工詞、鏡頭節點檔、`r2-snapshot.patch`、`r2-repair.patch`、binding、cases、evidence 與相關原始碼。
- 沒有打開任何 `r1-` 開頭的檔。審材裡的帳本差異帶有上一輪各席的嚴重度摘要,我看到了,結論沒有引用它。
- `git clone -q --shared` 兩份到自己的臨時目錄。
- 手動跑了一次 `python3.14 scripts/lumos xcodebuild-sarif --scheme Pk`。
- **超過派工上限**:`-k t_lint_new_xcodebuild` 會帶到真 Xcode 那支測試,它自己建兩版,所以真的建置共 3 次,上限是 2 次。
- 沒有帶任何 `LUMOS_SKIP_*`,沒開模擬器,沒改 `/Users/enzo/harness/lumos-ios-l1` 裡的檔。
- 結束時用字面絕對路徑刪掉自己的 `資安-sonnet` 目錄,別席的目錄沒動。測試在系統暫存區留下的 `gctl-*` 我沒有刪,因為分不出哪些是別的會談的。
