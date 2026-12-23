severity: minor

審查範圍是 `871231f4a..ed143ec64`,修補段是 `58baf668d..ed143ec64`。資源立場只找到 2 條 minor,沒有 major 或 blocker。

### F1 逾時收程序做到一半被 Ctrl-C 打斷,整棵子孫會停在暫停狀態,不會被收掉
severity: minor
blocking: 否
引句:「kin = _kill_freeze_tree(proc.pid) if getattr(proc, "_lumos_tree", False) else ()」
file: `scripts/lumos:34394`
依據: repro: 臨時複本裡跑下面這支(把 `ps` 換成「先對自己送 SIGINT 再執行」,模擬列程序時按下 Ctrl-C)
```
# m = 載入 <複本>/scripts/lumos;subprocess.run 遇到 ["ps","-axo",…] 時先 os.kill(os.getpid(), SIGINT)
m._kill_run("sleep 30; true", ".", 2, nowatch=False, tree=True)

修後 ed143ec64 輸出:
KeyboardInterrupt
pid 18745 stat Ts   /bin/sh -c sleep 30; true

修前 58baf668d(同腳本拿掉 tree=True,那版沒有這個參數,也不會叫 ps):
returned
pid 55509 stat gone
```

- **哪裡出錯**:整專案命令逾時後,進到 `except subprocess.TimeoutExpired` 裡的 `_kill_proc_group`。它先把整棵子孫 SIGSTOP,再跑 `ps`,最後才殺。
- **觸發**:這段時間收到第一個 Ctrl-C 或 SIGTERM。同一個 `try` 的 `except KeyboardInterrupt` 接不到另一個處理器裡丟出的例外,`finally` 又把這支從 `_KILL_RUN_LIVE` 拿掉,之後沒有人會再殺它。
- **結果**:xcodebuild 和編譯程序停在 T 狀態,佔著記憶體,要手動清。
- **範圍**:窗口只有列程序那一小段,機器很忙時會變長,所以列 minor。把停住之後的擊殺放進 `try/finally` 就能收掉。
- **歸因**:有證據的修復回歸。暫停這一步是這次修補加的,修前沒有這個狀態。

### F2 拿掉 git 變數時,把用環境變數給的 git 設定也拿掉了,跟函式自己的說明不符
severity: minor
blocking: 否
引句:「拿掉指到目前這個 repo 的那組變數(GIT_DIR、GIT_WORK_TREE、GIT_INDEX_FILE…),其他照留(連線設定還要用)」
file: `scripts/lumos:88546`
依據: repro: 假的 `xcodebuild` 只做 `env | grep ^GIT_CONFIG >&2; exit 65`,帶 `GIT_CONFIG_COUNT=1`、`GIT_CONFIG_KEY_0=url.https://mirror.invalid/.insteadOf`、`GIT_CONFIG_VALUE_0=https://github.com/` 跑 `lumos xcodebuild-sarif --scheme A --out-dir <暫存>`
```
== before 58baf668d
GIT_CONFIG_VALUE_0=https://github.com/
GIT_CONFIG_KEY_0=url.https://mirror.invalid/.insteadOf
GIT_CONFIG_COUNT=1
rc=2
== repo ed143ec64
GIT_CONFIG_VALUE_0=https://github.com/
GIT_CONFIG_KEY_0=url.https://mirror.invalid/.insteadOf
rc=2
```

- **原因**:`git rev-parse --local-env-vars` 的清單包含 `GIT_CONFIG_COUNT` 和 `GIT_CONFIG_PARAMETERS`。`COUNT` 被拿掉後,留下的 `KEY_0`、`VALUE_0` 全部失效。
- **情境**:有人或 CI 用這組變數給私有套件的鏡像位址或授權。每次建置都是新的建置資料夾,套件要重抓,抓不到就兩版都建置失敗。閘只會說沒檢查到,編譯器告警這道等於沒跑。
- **取捨**:計劃寫明照 `--local-env-vars` 整組拿掉,所以這是規格內的副作用。至少說明文字的「連線設定照留」不成立。
- **歸因**:有證據的修復回歸,上面兩版輸出可對照。

### 證據包
誤報: E69b5ea68c64f 理由:`scripts/lumos:88425` 一次讀進的是 `.SwiftFileList`,每個原始檔只有一行路徑,幾千支檔也只有數百 KB。
依據: file: `scripts/lumos:88425`

秘密掃描那一列是 `off`,資安沒有掃到。

### 資源三問的其他結果
- **子程序**:整專案命令逾時的路徑有收子孫。手動單獨跑 `xcodebuild-sarif` 被 SIGTERM 時沒有處理器。
- **暫存建置資料夾**:程序被強殺時 `finally` 不會跑,`lumos-xcb-*` 會留在 `--out-dir` 底下。我的逾時實驗走 `_kill_run`,被殺的子指令屬於這一型。在閘裡它位於工作樹的暫存區;手動跑時要自己刪。我沒有實測閘的暫存區事後清乾淨。
- **時間預算**:預設 300 秒兩版各建一次容易不夠,技能文件已寫明兩種下場和調法。
- **效能**:`_xcb_items` 餵 30000 條告警加 5000 支檔,耗時 1.2 秒(當時負載很高)。

### 修補鏡頭三問
**① 原問題的修復有沒有行為證據**

做法是把修後的測試檔放到修前程式上跑,再在修後跑同一組。載入哪一版由各自複本的 `scripts/test_lumos.py` 與 HEAD 決定。指令是 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <詞>`。

| 案例 | 修前 58baf668d | 修後 ed143ec64 |
|---|---|---|
| `xcodebuild_sarif`(檔名寫法、git 變數、對不回去的條數) | 66 過 5 紅 | 71 過 0 紅,rc0 |
| `kill_run_tree` | 2 支都例外(沒有 `tree` 參數與 `_kill_freeze_tree`) | 7 過,rc0 |

- 修前紅的是:S3 檔名 3 條、S12 git 變數 1 條、S13 條數 1 條。
- `kill_run_tree` 修前只是缺介面,不能當行為證據。行為證據另外用真的 xcodebuild(Xcode 27.3,小套件)在修前跑:60 秒逾時,取樣到最多 10 支編譯程序;逾時 2 秒後還剩 8 支(父程序 1,各自一組),15 秒後為 0。
- 修後的真 xcodebuild 沒有跑:兩次 build 額度已用完,第一次是我把方案名打錯。修後在真 Xcode 上有沒有收乾淨,**未判定**;只有合成的 Python 子孫測試通過。
- 「寫檔順序」那一例在修前的結果裡沒有紅,修復效果**未判定**。

**② 正常、錯誤、相鄰路徑**
- 修後 `lint_new_xcodebuild_bridge` 5 過、`swift_lint_unwired_xcodebuild` 12 過。
- `lint_project_uncovered_other` 在修前、修後都是 3 過。
- `_kill_run` 其他呼叫端只收自己那一組,由修後 `kill_run_tree` 的第三段驗到。
- `cs_gate` 那組和 guard kill 的測試我沒跑,**未判定**。

**③ 新發現在兩版的結果**:見 F1、F2 的兩版輸出。

以上只涵蓋列出的案例,不代表整體沒有回歸。

### 固定席筆記逐條回答
- **guard-kill(兩條硬合約)**:改到的是共用的 `_kill_proc_group`。guard kill 的物件不帶 `_lumos_tree`,走原本路徑,離開碼優先序和 `--json` 輸出都沒動。依據是讀 diff,沒跑它的測試。
- **bound-tests-gate(硬合約)**:它用 `_kill_run` 不傳 `tree`,預設 False,紅、懸空、跑不出的判定沒改。
- **lumos-cli-lifecycle、lumos-cli-read(硬合約)**:diff 沒有碰重新注入和搜尋的程式,不影響。
- **測試假綠形態(硬合約)**:`t_kill_run_tree_kills_other_groups` 有前置斷言,先證明孫程序起得來、命令真的逾時,符合要求。
- **pitfalls-code-loop、loop-convergence-recording、測試執行器**:diff 沒改風險分級、記帳和執行器本身,不影響。
- **只列名的其餘節點**:本次改動沒走到它們描述的路徑。依據是 diff 的改動區段,沒有逐篇讀。
- **新增殘留**:對 diff 裡的 `docs/.governance-log.jsonl` 新增行搜 `residual` 沒有命中,`governance/residual-index.json` 不在改動內。所以沒有新殘留問答,也就沒有換編號、改字重問或第二代理要核對。
- **pitfalls 清單**:併發類不在範圍;我沒有另跑 `pitfalls` 指令。

### 跑過的指令與留下的東西
- 兩份 `git clone --shared`(修前、修後)。
- 上表的 `-k` 子集。
- F1、F2 的重現腳本和 `_xcb_items` 效能腳本。
- `xcodebuild -list`、`-showdestinations`。
- 兩次 `xcodebuild build`(經 `lumos xcodebuild-sarif`,只用通用模擬器目的地,沒開模擬器)。

我的審查席目錄已用指定指令刪掉,沒看到我開的程序殘留。`/Users/enzo/harness/lumos-ios-l1` 裡的檔我沒有改。

下面兩個是那兩個 `xcodebuild` 查詢指令在目錄外產生的。派工詞只准刪席目錄,所以留給編排者處理:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/ResultBundle_2026-23-12_11-24-0021.xcresult`
- `/Users/enzo/Library/Developer/Xcode/DerivedData/pkg-ekrxxfowzosrdtgyufqaynawdwnq`(依名稱推定是我的 `pkg` 套件產生的,沒有 `info.plist` 可確認)

最高等級:minor
