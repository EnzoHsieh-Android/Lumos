severity: major

兩條發現:一條是舊樣式認得、新樣式認不得的測試寫法(major),一條是編譯錯誤判定收得太寬(minor)。

### F1 `@Test` 引數裡有多行原始字串時,整支測試認不出來(舊樣式認得)
severity: major
blocking: 是
引句:「_SWIFT_STR = r'"""(?:[^"\\]|\\.|"(?!""))*+"""|\#++"[^\n]{0,1000}?"\#+|"(?:[^"\\\n]|\\.)*+"'」
依據: repro: `cd /Users/enzo/harness/lumos-ios-l7 && python3.14 -B -c 'import runpy,re; m=runpy.run_path("scripts/lumos",run_name="x"); s="@Test(arguments: [#\"\"\"\n{\"a\": 1}\n\"\"\"#])\nfunc parsesJSON(json: String) {}"; old=re.compile(r"(?:@Test\b(?:\([^)]*\))?\s*(?:(?:public|private|internal|fileprivate|static|final|mutating|override|nonisolated)\s+)*func\s+|\bfunc\s+(?=test))([A-Za-z_]\w*)\s*\("); print("old",old.findall(s)); print("new",m["SWIFT_TEST_RE"].findall(s))'`
```
old ['parsesJSON']
new []
```

**輸入**:`@Test(arguments: [#"""` 換行 `{"a": 1}` 換行 `"""#])` 換行 `func parsesJSON(json: String)`。這是解析器測試常見的寫法。

**走到哪裡出錯**:
- 原始字串那一支 `\#++"[^\n]{0,1000}?"\#+` 不准跨行。
- 括號內的 `\#++(?!")` 又不收「後面接引號的 `#`」。
- 所以整對括號比對失敗,`(…)?` 被略過,接著要求 `func` 卻看到 `(`,結果沒認到。

**實測**:我在 macOS 目的地建了一個套件。這支測試編得過,`xcodebuild-test --test parsesJSON` 回 0 並印 `Executed 1 tests`。但 `discover_test_methods` 回空集合;換回舊樣式回 `{'parsesJSON'}`。

**後果**:已經綁了這種測試的既有專案,升級後會被說「不是真的測試」。健檢與推送前的綁定檢查會因此擋下。這和計劃寫的「原本認得的,新樣式一個都沒少」相反,〈不做〉列出的認不得寫法裡也沒有這一種。

**同一族、較少見**:引數裡的正規式字面值含單一引號(如 `[/a"b/]`),舊樣式認得、新樣式不認得。計劃只寫了「含括號的正規式字面值」。

**修法方向**:原始字串補上跨行的 `#"""…"""#` 分支(仍要限長或保證線性),並補一條先紅的案例。

### F2 任何「路徑:行:欄: error:」都算編譯錯誤,測試沒跑也會判紅
severity: minor
blocking: 否
引句:「_XCT_COMPILE_RE = re.compile(r"(.+?):\d+:\d+: (?:fatal )?error:")            # 編譯錯誤一定有欄;XCTest 斷言失敗只有行」
依據: file: `scripts/lumos:89991`

**比對實跑**(直接拿這支正規式比字串,沒有實際跑 SwiftLint):
- `2026-12-24 10:12:33: error: net down` 比中,因為時間被當成「行:欄」。
- `…/x.swift:3:1: error: Line Length` 比中。

**失敗場景**:專案的建置階段跑 SwiftLint,有一條 error 級的違規,列測試那一步就回 65。走 `_xct_run` 的 `listed.compile_err`,原樣回 65,沒有「沒跑成」那一行。規格閘於是把它當成「新行為還沒做」的紅,但測試一支都沒跑。直接寫 `xcodebuild` 的舊設定本來也是這個行為,所以只列 minor。

### 其他查過、沒發現問題的部分

**真 Xcode 實測**(macOS 目的地,沒開模擬器),下列結果都符合設計:

| 輸入 | 結果 |
|---|---|
| 空的 `arguments` | 判跳過,回 2 |
| `withKnownIssue`、`XCTExpectFailure` | 回 2 |
| `fatalError`、測試裡 `exit(0)`(Swift Testing 與 XCTest) | 回 65 |
| 名稱含逗號與冒號的反引號測試 | 跑得到。這支指令收得下,但合約標記本身不收逗號 |
| 路徑含中文的編譯錯誤 | 回 65 |
| 四種打錯的目的地 | 都回 2,原因是「找不到目的地」 |

**其他檢查**:
- 新正規式我試了多種大輸入(沒關的括號與字串、大量 `@Test` 與屬性),每種都在 0.2 秒內。
- `_run_no_result` 的改動只影響 Swift 平台,其他語言的路徑不受影響。
- `{LUMOS}` 與 `swift test` 名稱跳脫,沒找到會改變一般舊設定行為的情況。
- 手冊與 `ARCHITECTURE.md` 的改動,照著寫設定沒看到會做錯的地方。

**圖譜鏡頭與角色鏡頭**:派工附的資料沒有固定席節點(鏡頭計算超時),也沒有角色卡,照派工詞沒有自己補算。

我沒有跑 repo 的測試子集,測試由另一席審。實驗用的暫存資料夾已照指定指令刪掉,repo 裡沒有寫任何檔。
