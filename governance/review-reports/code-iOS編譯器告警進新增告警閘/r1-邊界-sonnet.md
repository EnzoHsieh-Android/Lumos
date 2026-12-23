severity: major

### F1 檔名含可分解字元(é、日文濁音、韓文)時,編譯器新告警被丟掉,閘回報 clean
severity: major
blocking: 是
引句:「path = real.setdefault(path, os.path.realpath(path))」
file: `scripts/lumos:88440`
依據: repro: 暫存 git repo 裡放假的 `xcodebuild`、`xcrun`(清單寫磁碟上的 NFC 路徑,位置網址寫 NFD 路徑,照我用真 Xcode 27.3 量到的形狀),宣告 `{"swift": ["{LUMOS} xcodebuild-sarif --scheme App --out-dir {LINT_SARIF_DIR}"]}`,在 `App/Café.swift` 加一條告警後跑 `python3.14 scripts/lumos lint-new --diff HEAD~1..HEAD`;再對 `App/Plain.swift` 做同樣的事當對照
```
✓ HEAD~1..HEAD 沒有新增的告警(狀態 clean)
rc=0
---對照 ASCII 檔名
擋下:HEAD~1..HEAD 帶進了新的問題(1 條新增告警)(狀態 blocked)
  - App/Plain.swift:1 [NoUsage] never used
rc=1
```
真 Xcode 的形狀另外量過。自造小套件,目錄名帶中文、空白、括號,跑 `lumos xcodebuild-sarif` 建一次,同一支 `café—「x」😀.swift` 的三處寫法是:
```
disk NFC
covered NFC
sarif NFD
```

- **哪個輸入**:檔名或資料夾名含可分解字元,例如 `Café.swift`、`ビュー.swift` 或韓文檔名;git 與磁碟上是合併寫法(NFC)。
- **走到哪一段**:`_xcb_issue_loc` 解出 NFD 路徑,`_xcb_items` 的 `os.path.realpath` 不改寫法,報告照寫 NFD。涵蓋清單走 `_xcb_file_lists`,是 NFC。
- **壞在哪**:閘的 `_lint_project_keep` 比 `now in job["scan"]`。NFD 對不上 git 給的 NFC,warning 級直接 `continue` 丟掉。涵蓋清單卻對得上,那支檔算「檢查過」,結果是 clean,也沒有任何「沒檢查到」的提示。
- **影響**:正是這支指令要擋的東西靜默放行,破壞 S7,也不在計劃列的「說乾淨但其實看不到」清單裡。資料夾名可分解時,底下所有檔一起中。
- **同一形狀的其他位置**:錯誤走連帶編譯錯誤那一路,仍會進比對,但掛在 NFD 檔名上。現有測試的中文檔名不會分解,所以全綠。
- **修的方向**:報告路徑與涵蓋清單要收斂成同一種寫法,例如用原始檔清單的鍵做 NFC 比對後取清單那一份。測試要用可分解字元的檔名。

### pitfalls 清單與證據包
- **誤報: E01b094d03921** 理由:該處是 `_xcb_file_lists` 的 `with open(...)`,離開區塊即關檔,沒有資源外洩。
- 併發類(鎖、交易)照本案威脅模型屬範圍外。其餘 pitfalls 命中是整支檔的既有存量,我沒有另跑那道指令逐條看。

### 其他邊界(走過、沒有要報的)
- **清單跳脫**:真 Xcode 建置下,帶空白、`'`、`+`、`$`、`&`、`[]`、`;`、`#`、`%`、全形引號、emoji 的檔名,`shlex` 都解得對。
- **網址編碼**:同一批字元在位置網址裡解得回來。問題只在 F1 的組合寫法。
- **巨集展開**:`預覽 畫面+v2.swift` 裡 `#Preview` 的告警正確改寫回原檔第 5 行。
- **結果檔缺欄位、空清單、沒有位置**:讀程式走過,沒看到會出錯的常見輸入。
- **報告資料夾**:是檔案時會回 2。有舊報告時會先刪。唯讀且有舊報告時刪不掉,回 2;閘每次用新資料夾,不受影響。
- **並列命令的涵蓋分流**:讀 `_lint_project_collect`,沒交清單的命令照收,有清單的照舊,跟計劃〈範圍〉2 一致。

### 固定席筆記逐條回答
- **pitfalls-code-loop ★RISK★**:不影響。這次沒改風險分級或審查迴圈的程式。
- **guard-kill ★INVARIANT★**(rc 優先序、`--json` 純淨):不影響。diff 沒碰 `guard kill` 的路徑。
- **bound-tests-gate ★INVARIANT★**:不影響。`code-loop check` 跑合約測試的邏輯沒改。
- **lumos-cli-lifecycle ★INVARIANT★**(re-inject 只改標記之間):不影響。沒碰注入邏輯。
- **lumos-cli-read ★INVARIANT★**(search 濾網):不影響。沒碰 search。
- **測試假綠形態 ★INVARIANT★**:本次是新功能,不是修 bug 的還原翻紅釘,不觸發。但 F1 是假 xcodebuild 與真工具形狀不一致造成的盲區。
- **loop-convergence-recording、reversibility-governance-ledger ★RISK★**:不影響。沒改記帳或可逆性的程式。
- **只列名的其餘節點**:從 diff 看只新增一支子指令,並改了閘的涵蓋分流、SwiftLint 判定、建議文字與 `_dotnet_build_sarif_doc` 的預設參數。C# 那邊輸出不變。我沒有逐篇打開那些筆記。
- **新增殘留**:沒有。這次範圍內 `governance/residual-index.json` 沒有改動,`docs/.governance-log.jsonl` 新增列裡沒有任何含 residual 的字樣。因此沒有要逐條答的換號重問或第二代理問題。

### 實際跑過的指令
- 讀派工詞、鏡頭檔、證據包、計劃筆記、`scripts/lumos` 與 `scripts/test_lumos.py` 的 diff 及相關函式。`test_lumos.py` 的 diff 只看到開頭的預覽。
- `git clone -q --shared` 到自己的臨時目錄。
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k xcodebuild_sarif`:60 passed, 0 failed。
- 真 `xcodebuild`(經 `lumos xcodebuild-sarif`,通用模擬器目的地)1 次,rc 0。
- 假 `xcodebuild` 跑 `lumos lint-new --diff` 2 次,輸出見 F1。
- 沒做改壞程式的實驗,也沒開模擬器。自己的臨時目錄已刪。

最高等級:major
