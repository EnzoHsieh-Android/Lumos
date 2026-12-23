severity: major

## F1 建置失敗時,沒編到的檔照樣列進涵蓋清單,兩版同錯就回「沒有新增的告警」
severity: major
blocking: 是。照字面實作會把沒檢查到的檔說成乾淨,新告警漏擋。

引句:「一份清單都沒有時寫空檔,讓閘把改到的檔列成沒檢查到」

spec 假設「沒編到」等於「沒有原始檔清單」,實測不成立。原始檔清單在編譯前就寫好了。

實測用兩個模組的套件:`Feature` 依賴 `Core`,跑 `xcodebuild build -scheme Pkg -destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO`。

- **正常建置**:`Feature/F.swift` 的 `unusedFeat` 與 `Core` 另一支檔的 `unusedCoreB` 都報出 NoUsage。
- **在 `Core/A.swift` 放型別錯誤**:rc=65。`unusedFeat` 消失,`Feature.SwiftFileList` 仍存在並列著 `F.swift`。
- **改成宣告層錯誤(找不到型別)**:只剩那 1 條 error,同模組的 `unusedCoreB` 也消失,清單照樣完整。

套到閘上:改動前那版本來就有一條建置錯誤(某依賴模組在這個目的地編不過,或建置腳本階段固定失敗),這次在 `F.swift` 加一個沒用到的變數。

1. 兩版的 error 在 `_lint_project_cross` 互相抵掉。
2. 兩版清單都含 `F.swift`,所以 `uncovered` 是空的。
3. 告警根本沒產生,結果是 `clean`。

只要那條舊錯還在,之後每次推送都是這樣。腳本階段失敗那一種是我由「清單先寫」推得的,沒有另外實測。

圖譜 `Systems/pitfalls-lint-adapter` 的「兩版帶同一條建置錯誤」那條 PITFALL(出處 `Issues/新增告警閘兩版都建置失敗時只說沒檢查到`)靠「沒被涵蓋」才講得出話。這份設計讓它永遠觸發不到,**會破壞該節點的保護**。

file: `scripts/lumos:58595`(`_lint_project_uncovered` 只看清單有沒有列到,`build_failed` 只掛在沒被涵蓋的檔上)

修法方向:建置離開碼不是 0 時寫空的涵蓋清單(或只列確定有編譯產物的檔),並補一條驗收條款:兩版同一條建置錯誤時,改到的檔要列成沒檢查到。

## F2 原始檔清單裡的空白、引號是反斜線跳脫的,spec 沒要求還原
severity: major
blocking: 是。路徑含空白的專案,編譯器新告警整批被丟掉,推送放行。

引句:「把所有原始檔清單解成真實路徑、去重後寫成」

實測 `*.SwiftFileList` 的內容:

- `…/My\ 套件/Sources/Core/中文\ 檔.swift`
- `…/My\ 套件/Sources/Core/Str+Ext\ (a)\'b.swift`

中文不跳脫,空白與 `'` 會跳脫。同一次建置的結果檔網址則是 `%20` 編碼,解開後沒有反斜線。

照字面「一行一個、解真實路徑」寫進 `.covered` 之後:

1. `_lint_rel_to_root` 最後做 `rel.replace("\\", "/")`,`My\ App/A.swift` 變成 `My/ App/A.swift`,永遠對不上。
2. 那支檔被列成沒檢查到。
3. `_lint_project_collect` 把它的 warning 全丟掉,只剩 `not-checked`,不擋。

iOS 專案的資料夾或檔名帶空白很常見(例如 `My App/`)。預期值表只考了報告位置欄的中文與空白(網址編碼),沒考清單。S7 用不含空白的小套件也抓不到。

file: `scripts/lumos:57100`(`_lint_rel_to_root`,結尾把反斜線換成斜線)
file: `scripts/lumos:58458`(`_lint_project_covered` 只做 `strip()`,不解跳脫)

## F3 照建議並列 SwiftLint 時,xcodebuild 在改動前那版逾時會擋下推送
severity: major
blocking: 是。spec 與要寫進技能的文件都說逾時不擋,實際會擋。

引句:「開跑後逾時是記帳後放行、不擋」

執行順序是:改動前(SwiftLint、xcodebuild),再來是現在(SwiftLint、xcodebuild)。「SwiftLint 放前面」只排了同一版內的順序。

改動前那版的 xcodebuild 逾時時,它用掉的是全部剩餘時間,只有 xcodebuild 這條被標 dead。輪到現在那版,SwiftLint 還活著,但剩餘時間是 0,被記成 `budget`,而 `budget` 是硬擋。

實測:臨時 repo,`swift` 放兩條假命令(第一條秒回,第二條睡 120 秒),`budget_sec=45`,跑 `lumos lint-new --diff HEAD~1..HEAD`:

```
擋下:…(1 條命令因為時間預算沒跑到)(狀態 blocked)
  - 沒跑到:整專案命令:時間預算剩 0 秒,不足單條保底 30 秒…｜python3 fake.py {LINT_SARIF_DIR} swiftlint
rc=1
```

被擋的是只要幾秒的 SwiftLint,也沒有可放行的指紋。二進位套件下載卡住(spec 自己列的隱患)落在改動前那版時,就是這個結果。〈實務隱患〉只寫了「跑完但剩不到 30 秒」那一支,沒寫「逾時」這一支也會擋。

file: `scripts/lumos:58531`(`_lint_project_side` 兩版共用 `budget_end`,活著的命令不足保底就記 `budget`)
file: `scripts/lumos:58447`(`_lint_project_budget_ok`)

修法方向:要嘛讓短命令兩版都先跑完、再跑建置,要嘛明寫這個行為並改掉「逾時不擋」的說法。前者要改閘,跟〈不做〉第一條衝突,需要表態。

## F4 編譯器告警落在沒改到的檔時,既不擋也不講
severity: minor
blocking: 否。這是閘的既有取捨(C# 計劃有列在不做),屬於本篇沒寫明。

引句:「當整專案宣告寫了這支指令,而這次改動新加一條編譯器告警」

`_lint_project_keep` 只留改到的檔的結果,以及 error 級。在甲檔把函式標成 deprecated,或改了並行標註,告警出在沒改的乙檔,結果是 `clean`。棄用與並行正是〈為什麼〉舉的主要類別,照 S7 的字面會以為擋得住。建議在〈不做〉寫明,並寫進技能那一小節。

file: `scripts/lumos:58467`(`_lint_project_keep`)
file: `docs/lumos-toolchain-knowledge/Projects/CSharp檢查閘真的擋_計劃.md:154`(C# 那篇有明寫不比)

## 各節與節點

- **白話、需求原話、為什麼、PRIOR-ART、RETIRE-IF、依據來源、回退**:已讀,無 finding。
- **實測**:行號從 0 起算、結果檔 JSON 欄位我沒看到矛盾。清單內容是跳脫過的(F2),失敗建置的清單行為沒量(F1)。
- **範圍 1**:F1、F2。
- **範圍 2 與 S9、S11**:已讀,無 finding。
  - 沒交清單的命令改走 `claims`,落在被略過檔上的 error 仍會進比對,只是從 `x*` 移到一般那組。
  - 只有一版建置失敗時,有清單那條仍照聯集判。
  - 改名照 `old2now` 對回。
- **範圍 3、4、不做**:F3、F4。
- **驗收條款與預期值表**:缺「失敗建置的涵蓋清單」與「清單路徑跳脫」兩列(F1、F2)。
- **`Systems/pitfalls-lint-adapter`**:
  - 「兩版同一條建置錯誤」的 PITFALL 會被破壞(F1)。
  - 「一份清單都沒交時不核對涵蓋」不受影響,範圍 2 讓它更符合原意。
  - 「連帶錯誤一律算新增」與「沒被涵蓋檔上的 error 不丟」兩條不受影響,error 仍進比對。
  - 指紋含程式碼片段的那條不受影響,設計沒改身分算法。
- **`Systems/lint-declaration-health`**:不破壞。健檢範本與宣告格式都沒改,只在指令說明表與 swift 建議句增字。

實測都在我的臨時目錄做,做完已刪。repo 沒有改動。

最嚴重等級 major,blocking 3 條(F1、F2、F3),minor 1 條。
