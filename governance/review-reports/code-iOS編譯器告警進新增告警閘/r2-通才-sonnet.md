severity: minor

三條發現都是 minor,沒有 major 或 blocker。前兩條是這次修補引入的小回歸,第三條是說明文字不準。

### F1 清 git 變數時,把用環境變數帶的 git 連線改寫設定也一起清掉了
severity: minor
blocking: 否
引句:「return {k: v for k, v in os.environ.items() if k not in names}」
file: `scripts/lumos:88553`
依據: repro: `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.https://mirror.invalid/.insteadOf GIT_CONFIG_VALUE_0=https://example.invalid/`,載入修後的 `scripts/lumos`,分別用原樣環境與 `_git_foreign_env()` 在 `/` 跑 `git config --get-regexp insteadof`
```
before(原樣環境) rc 0 'url.https://mirror.invalid/.insteadof https://example.invalid/' KEY_0 還在: True COUNT 還在: True
after(_git_foreign_env) rc 1 '' KEY_0 還在: True COUNT 還在: False
```
- **哪個輸入**:CI 或使用者用 `GIT_CONFIG_COUNT`、`GIT_CONFIG_KEY_0`、`GIT_CONFIG_VALUE_0` 給私有套件的權杖改寫。
- **走到哪**:`git rev-parse --local-env-vars` 的清單含 `GIT_CONFIG_COUNT` 與 `GIT_CONFIG_PARAMETERS`,所以兩者被拿掉。`KEY_0`、`VALUE_0` 留著也沒作用。
- **壞在哪**:Xcode 抓私有套件失敗,兩版都建置失敗,閘說沒檢查到。函式說明寫「其他照留(連線設定還要用)」,對這種連線設定不成立。
- **程度**:我只驗了環境這一層,沒拿真的私有套件跑 Xcode。這是照 git 官方做法的取捨,觸發面窄。
- **歸因**:有證據的修復回歸。修前呼叫 xcodebuild 沒帶 `env=`(修前版 grep `_git_foreign_env` 是 0 筆),上面的「原樣環境」就是修前拿到的。

### F2 輸出資料夾名是拆開寫法時,建置資料夾裡的相依告警改成漏進報告
severity: minor
blocking: 否
引句:「real = {p: nfc(os.path.realpath(p)) for p in paths}」
file: `scripts/lumos:88469`
依據: repro: 用假的 xcodebuild,告警位置是 `<建置資料夾>/SourcePackages/checkouts/Kit/K.m`(網址用拆開寫法),`--out-dir` 放在名為 `Café-NFD` 或 `Café-NFC` 的資料夾下,兩版各跑一次
```
before out-dir NFD rc 0 dependency warnings kept: 0
before out-dir NFC rc 0 dependency warnings kept: 1
repo out-dir NFD rc 0 dependency warnings kept: 1
repo out-dir NFC rc 0 dependency warnings kept: 0
```
(`repo` 是修後版。)
- **哪個輸入**:手動跑指令,`--out-dir` 的路徑含拆開寫法的字。
- **走到哪**:`_xcb_as_listed` 把不在清單裡的路徑轉成合併寫法,但 `_xcb_items` 拿它跟沒轉的 `str(work)` 比(`scripts/lumos:88493`)。
- **壞在哪**:比對不上,套件或產生檔的告警沒被濾掉。錯誤也會留著每次不同的建置資料夾路徑。比較的兩邊用同一種寫法就能修掉。
- **程度**:閘自己給的暫存資料夾是英數,所以推送閘走不到。合併寫法的資料夾反而由這次修補修好了。
- **歸因**:有證據的修復回歸(只限拆開寫法這一格)。

### F3 指令說明寫「做不出報告才 rc2」,但有一種情況寫了報告也回 2
severity: minor
blocking: 否
引句:「建置失敗也交報告,做不出報告才 rc2」
file: `scripts/lumos:115254`
依據: rule:Projects/iOS編譯器告警進新增告警閘_計劃#S4
- **哪個輸入**:建置離開碼 70,而且沒有結果檔,或結果檔讀不懂。
- **走到哪**:`_xcb_build` 先寫出一條建置失敗的報告與空清單,再回傳理由,指令回 2。
- **壞在哪**:`--help` 與 `skills/lumos-project-notes/commands/07-安裝維運.md:16` 都寫「做不出報告才 rc2」,照這句寫的腳本會把回 2 當成沒有報告。函式說明與 `t_xcodebuild_sarif_build_failure` 講的是對的。
- **歸因**:有證據的修復回歸(文字)。這兩行都是修補差異的新增行。

### 機器清單判定
- `E69b5ea68c64f`(資源,`scripts/lumos:88425`):誤報。那一行是 `with open(...)`,離開區塊就關檔。
- 併發類題目:照派工詞判範圍外。

### 修補三問

兩版指 `58baf668d`(修前)與 `ed143ec64`(修後),各在我自己的複本裡跑,跑前用 `git rev-parse` 確認版本。測試指令是 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <關鍵字>`。標「新測試對舊碼」的,是把修後的 `test_lumos.py` 複製到修前樹再跑。

**① 修復效果的行為證據**

| 案例 | 修前 | 修後 |
|---|---|---|
| 拆開寫法的檔名(`xcodebuild_sarif_name_forms`,新測試對舊碼) | rc1,3 過 3 紅 | 過(含在 `xcodebuild_sarif` 的 71 過 0 紅) |
| git 變數(`xcodebuild_sarif_git_env`,新測試對舊碼) | rc1,`GIT_DIR` 等傳下去了 | 過(同上) |
| 對不回去的條數(`xcodebuild_sarif_macro`,新測試對舊碼) | rc1,9 過 1 紅 | 過(同上) |
| 逾時收子孫(自寫實驗,走 `_lint_project_run_one`) | 有記逾時,孫程序狀態 `Ss`,還活著 | 有記逾時,孫程序不在了 |
| 寫檔順序(`xcodebuild_sarif_write_order`,新測試對舊碼) | rc0,1 過 | 過 |

- 寫檔順序在修前就是對的,這次只是補測試,不能算行為修復。
- `kill_run_tree` 的新測試在舊碼上是因為缺函式與缺參數而失敗,不算行為證據,所以另做了上表的實驗。

**② 正常、錯誤與相鄰路徑**

| 項目 | 修前 | 修後 |
|---|---|---|
| `xcodebuild_sarif`(各自的測試) | 60 過 0 紅 | 71 過 0 紅 |
| `lint_new_xcodebuild_bridge`(各自的測試) | 4 過 0 紅 | 5 過 0 紅 |
| `lint_project_uncovered_other` | 3 過 0 紅 | 3 過 0 紅 |
| `swift_lint_unwired_xcodebuild` | 12 過 0 紅 | 12 過 0 紅 |
| `cs_gate_dotnet_build_errors`(共用函式改名) | 55 過 0 紅 | 55 過 0 紅 |
| `_kill_run` 正常跑完(`echo ok; exit 3`) | `3 ok False` | `3 ok False` |
| `kill_run_tree`(含別的呼叫端只收自己那一組) | 沒有這支 | 7 過 0 紅 |

- `_dotnet_build_sarif_doc` 在修後的程式、文件與技能裡沒有殘留呼叫。
- 例外是 F1(連線設定沒有全部照傳)與 F2(拆開寫法的輸出資料夾)。

**③ 新發現在兩版的結果**
- F1、F2 的兩版輸出見各條。
- F3 的文字只在修後存在;修前 `07-安裝維運.md` 搜不到這句,修前的 `--help` 寫的是「失敗 rc2」。

**沒驗到的範圍**
- **真 Xcode 那支(`t_lint_new_xcodebuild_real`)沒有結果**。我第一批測試的關鍵字會連它一起跑,而且會接著在修前樹再跑一次,會超過兩次 xcodebuild 的上限,所以我停掉了那個背景任務。停的當下看到的是假 xcodebuild 那支;真的那支有沒有已經開跑,我判不出。事後沒有查到殘留程序。
- 沒跑 Ctrl-C 中斷路徑、Linux 的 `ps`、全套測試。
- 我不做整體無回歸的保證。

### 固定席筆記逐條回答
- **guard-kill**(rc 優先序、`--json` 只印一行):不影響。`_kill_run` 新增的 `tree` 預設為假,guard kill 沒傳,走原路。
- **bound-tests-gate**(綁定測試逐支真跑,紅或證不出跑過就擋):不影響。它的呼叫沒傳 `tree`,輸出裁切與離開碼沒改。
- **pitfalls-code-loop**(★RISK★):不破壞。閘的順序與擋下訊息沒改;沒交清單的命令改成多擋,計劃與筆記都有寫。
- **lumos-cli-lifecycle**(重新注入時保留標記外內容):不影響,沒碰那段。
- **lumos-cli-read**(搜尋預設排除 superseded):不影響,沒碰搜尋。
- **測試假綠形態**(修 bug 的翻紅測試要配前置斷言):沒有破壞。收子孫與檔名的新測試有前置斷言;git 變數與寫檔順序的測試也斷言指令真的跑到。
- **loop-convergence-recording**(★RISK★):不影響,沒碰記帳。
- **測試執行器**:只新增測試函式,執行器沒改。
- **只列名的節點**:沒逐篇讀,未判定。這次改到的 `pitfalls-lint-adapter` 與 `lint-declaration-health` 新增行,跟我讀到的程式行為沒有對不上。
- **新增殘留**:沒有。這個範圍沒改 `governance/residual-index.json`;`docs/.governance-log.jsonl` 新增的 16 行裡,`residual-ask` 是 0 筆。所以沒有換編號、改字重問或第二代理要對。

### 實際跑過的指令
- 讀派工詞、`r2-code.patch`、修補差異裡 `scripts/lumos` 那段、binding、cases、evidence、固定席節點檔與計劃筆記。
- 用 `grep` 與 `sed` 查呼叫端、訊號處理與文件。
- `git clone -q --shared` 到我的臨時目錄,再開一個修前版的 worktree。
- 上表列的 `-k` 子集。
- 三個自寫實驗:逾時收子孫、拆開寫法的輸出資料夾、git 環境變數。
- 做完已刪掉我自己那一層 `/tmp/lumos-seat-work/code-iOS編譯器告警進新增告警閘/通才-sonnet`。沒有改 `/Users/enzo/harness/lumos-ios-l1`。

最高等級:minor
