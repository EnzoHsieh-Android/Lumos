severity: major

## F1 接在 `#if` 裡的鏈式修飾(SwiftUI 常見寫法)會讓「刪掉呼叫」挑中 `#if`、`#endif` 那幾行,改完編不過

severity: major

blocking: 是(改到指令行就產生必然編不過的壞法,推送被擋、要人放行)

引句:「# 刪掉呼叫陳述(論文表 1 SBR)。命中整句,刪掉後前後兩句原樣留著」

依據: repro: `ast-grep scan --config configs/ast-grep/swift-choice/sgconfig.yml r.swift --json=stream`,再取 ruleId、起始行、命中原文

```
SW-23 2 'v.padding()'
SW-23 3 '#if DEBUG\n        .border()'
SW-23 5 '#endif\n        .opacity()'
```

- **輸入**(`r.swift`):`func g(v: V) {` / `v.padding()` / `#if DEBUG` / `.border()` / `#endif` / `.opacity()` / `}`,原檔 `swiftc -typecheck` 通過(另附 V 的三個方法)。
- **走到哪**:語法樹把後置 `#if`(SE-0308)的鏈拆成幾句獨立的 `call_expression`,其中兩句從 `#if`、`#endif` 起頭。SW-23 照收,錨點就落在指令行上。
- **壞在哪**:用 `_choice_pick_iter` 產出改壞檔再編譯:
  - 刪 `#if DEBUG…` 那一段得 `error: expected '}' at end of brace statement`。
  - 刪 `#endif…` 那一段得 `error: unexpected '}' in conditional compilation block`。
  - 同一支檔的另一個函式裡,鏈首 `v` 那一行的刪除也編不過(`instance member 'opacity' cannot be used on type 'V'`)。
- **後果**:每行浪費一次建置,結果是「壞法編不過」,推送前要人逐行放行。新加一段 `#if os(iOS)` 修飾時,這幾行一定在改到的行裡。
- **怎麼改**:SBR 排除文字以 `#` 開頭的節點;命中範圍含 `#if`、`#endif` 的,或下一句是 `#if` 指令、接續前一個鏈的,一併排除。樣本檔補一組後置 `#if` 的 MISS。

## F2 資料夾名以 `Testing` 結尾的正式碼(例如 A/B 測試模組)被當測試檔,整個不檢查也不提示

severity: major

blocking: 是(正式碼靜默漏檢,推送閘照樣放行)

引句:「_SW_TEST_DIR_RE = re.compile(r"(?:Tests|Tests?(?:Kit|Helpers?|Utils?|Utilities|Support|Foundation)|Testing(?:Support)?)$")」

依據: repro: 載入 `scripts/lumos` 後呼叫 `_choice_is_test(p, ({},{},{},()), extra=_sw_choice_test_name)`

```
Sources/ABTesting/Variant.swift test= True skip_name= False
Sources/ABTest/Variant.swift test= False skip_name= False
```

- **輸入**:`Sources/ABTesting/Variant.swift`;`FirebaseABTesting/Sources/…`、`Features/SpeedTesting/…` 同樣被當測試。
- **走到哪**:`_choice_changed` 的 `elif not _choice_is_test(...)` 直接丟掉,不進任何清單,不印任何一行。
- **壞在哪**:計劃特別為了 `ABTest/` 不被略過而不沿用 C# 的判法,但更常見的 `ABTesting/` 整個沒人看。
- **說明**:計劃的字尾清單確實寫了 `Testing`,所以這是設計本身的洞,不是實作偏離。
- **怎麼改**:`Testing`、`TestingSupport` 改成整段資料夾名相等,或只認 `<X>Testing` 且位在 `Tests/`、`TestSupport` 底下的情形。若保留現狀,至少把略過的檔印出來,並在手冊點名 `ABTesting/`。

## F3 任何資料夾裡叫 `Package.swift` 的正式碼都被當套件清單略過

severity: major

blocking: 是(正式碼靜默漏檢,編不過的判定也跟著漏)

引句:「"skip_name_re": _XCT_MANIFEST_RE,     # 套件清單檔沒有測試守得到」

依據: repro: 同 F2 的載入方式,呼叫 `_choice_skip_name` 與 `_KILL_COMPILE_RE.search`

```
App/Models/Package.swift test= False skip_name= True
False
```

(第二行是拿 `/r/App/Models/Package.swift:3:9: error: cannot convert value` 比對 `_KILL_COMPILE_RE` 的結果。)

- **輸入**:`App/Models/Package.swift`,例如包裹追蹤或訂閱方案 App 的 `struct Package` 模型。
- **走到哪**:只比檔名。`_choice_generated_path` 回真,而 `_choice_changed` 對 `skip_name` 的檔連「自動產生」那行也不列。
- **壞在哪**:這支檔改什麼都不挑壞法、不提示。別的檔的壞法讓編譯錯誤落在這支檔時,`_KILL_COMPILE_RE` 的否定前瞻又把它排除,會被判成「殺掉」(這一點是由上面的比對結果推出,沒有整條實跑)。
- **怎麼改**:是清單檔要再加一個條件,例如檔頭第一行是 `// swift-tools-version`,或同層沒有 `.xcodeproj` 而是套件根。編譯錯誤行的排除也照同一判準,或只排除清單檔特有的錯誤訊息。

## F4 同一行兩個呼叫 `a(); b()`,刪第一個得到以分號開頭的行,一定編不過

severity: minor

blocking: 否(寫法少見,只浪費一次建置並要人放行)

引句:「區塊唯一一句(刪了留下空區塊);不數位置」

依據: repro: `swiftc -typecheck s2.swift`(`a(); b()` 經 SW-23 刪掉 `a()` 後的檔)

```
s2.swift:4:5: error: ';' statements are not allowed
```

- **走到哪**:`_choice_edits` 的 `delete` 只刪節點位元組,分號留著,產出 `; b()`。
- **怎麼改**:刪除時一併吃掉節點後面的 `;`。

## F5 便利建構子裡的 `self.init(…)` 被當一般呼叫刪掉,一定編不過

severity: minor

blocking: 否(只浪費一次建置並要人放行)

引句:「super 開頭的(生命週期)、最前面是大寫名稱直接呼叫的(建構、畫面元件」

依據: repro: `swiftc -emit-sil i2.swift -o /dev/null`(`convenience init` 刪掉 `self.init(n: s.count)` 後)

```
i2.swift:6:9: error: 'self' used before 'self.init' call or assignment to 'self'
i2.swift:7:5: error: 'self.init' isn't called on all paths before returning from initializer
```

- **走到哪**:排除樣式只有 `super\s*\.` 與大寫名稱,`self.init` 兩者都不中。`-typecheck` 抓不到這個錯,要到 SIL 階段才報。
- **怎麼改**:排除樣式加 `self\s*\.\s*init\b`。

## 查過沒出問題的部分

- **改壞位置**:`try`、`try?`、`await` 接 `??`、`as?` 接 `??`、串接 `??`、字串插值、泛型 `<`、換行的 `&&`/`||`、`switch`/`if` 表達式、中文識別字,抽樣改完都能 `-typecheck`。例外是 `Set.first`、`Dictionary.first` 換成 `last`,以及字串或陣列的 `+=`,這兩種會編不過;前者屬型別問題,後者手冊已寫明。
- **大檔**:1.4 萬行平鋪檔掃描 0.56 秒、挑壞法 1.15 秒;巢狀 2000 層正常。2000 行的 `||` 長鏈會讓 ast-grep 回 -25,那支檔記成沒檢查到,是各語言共用的輸出上限,沒列為發現。
- **手冊**:設定 JSON 能被 `load_platforms` 與 `_platform_declares` 讀到;`xcodebuild-test`、`lint-waive` 的旗標與實作一致。
- **測試**:`-k t_sw_choice` 152 passed, 0 failed。
- **沒做的**:沒跑 xcodebuild、沒開模擬器;本機工具鏈沒有 `Testing` 模組,`#expect`、`@Test` 只看了語法樹命中,沒編譯。

## 圖譜固定席(逐組一句)

- **guard-kill**:Swift 只多帶跑法參數、壞法時限與結果行判定,其他語言回空字典,我讀到的部分沒看出破壞離開碼優先序或 `--json` 單行輸出。
- **bound-tests-gate**:合約測試閘多帶 `tree` 參數,仍用自己的 `keep_re`,紅燈與懸空照舊擋,沒看出破壞。
- **lumos-cli-read**:沒有動到 search 的過濾。
- **lumos-cli-lifecycle**:沒有動到 re-inject。
- **測試假綠形態**:測試檔不在我這一包,沒判。
- **pitfalls-code-loop、loop-convergence-recording、測試執行器**:沒有合約行,我這一包沒看出影響。
- **超出上限只列名的其他節點**:沒有逐篇判。

最嚴重等級 major,blocking 3 條(F1、F2、F3)。
