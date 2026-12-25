severity: minor

## F1 不寫點的 `enabled {}`、`disabled {}` 接在冒號、括號、中括號、逗號或 `in` 後面時,這次修補後認不到

severity: minor

blocking: 否(少見寫法;是修補造成的退步)

引句:「_TG_SW_BARE_BRACE = re.compile(r"(?:\A|[{;\n]|\s[?:]|(?<![=!<>])=|\breturn)\s*\Z")」

依據: repro: `python3.14 -B -c "$L;P=lambda x:m._tg_sw_parse('extension Trait where Self == ConditionTrait {\n static var net: Self {\n switch e {\n case .ci: enabled { '+x+' }\n default: enabled { true }\n }\n }\n}\n');D=lambda p:[t for t,_ in m._tg_sw_trait_defs(p['blank'],p['keep'],p['bmap'])];print(D(P('hasNet')),D(P('false')))"`
(F1 到 F5 的 `$L` 都是在 repo 根載入主程式:`import importlib.machinery as M,importlib.util as U;l=M.SourceFileLoader("lm","scripts/lumos");m=U.module_from_spec(U.spec_from_loader("lm",l));l.exec_module(m)`)
```
[] []
修前(a0202087a)同一輸入:
['跳過:.enabled({hasNet)', '跳過:.enabled({true)'] ['跳過:.enabled({false)', '跳過:.enabled({true)']
```

- **走到哪**:`_tg_sw_off_tags` 對沒寫點、接大括號的寫法,要過 `_TG_SW_BARE_BRACE`。`case .ci:` 的冒號前面沒有空白,`\s[?:]` 配不到。
- **壞在哪**:條件改成 `false` 不再列。整支檔比對實跑時,修前有列、修後沒有的還有 `default: disabled {}`、`[enabled { }]`、`wrap(enabled { })`、`{ _ in disabled { } }`。
- **輸入有效**:switch 分支裡的這個寫法,`swiftc -typecheck` 帶 Testing 模組可過(rc=0)。
- **官方事實**:`enabled(_:sourceLocation:_:)`、`disabled(_:sourceLocation:_:)` 是正式的尾隨閉包寫法,它能出現在任何運算式位置。來源:https://developer.apple.com/documentation/testing/conditiontrait
- **改法**:前綴集合補上 `case …:`、`default:`、`(`、`[`、`,`、`in`。或改回排除法,只排除 `if|guard|while|switch` 後面的布林值。

## F2 `switch` 的 `default` 身分沒帶前面各分支,改前面的 case 讓跳過範圍變大也不列

severity: minor

blocking: 否(原本就有;這次新加的條件身分沒收到)

引句:「提早離開與跳過的身分都帶著它:條件拿掉、換成恆成立,次數沒變也看得出來。」

依據: repro: `python3.14 -B -c "$L;H=lambda b:[k[2] for k in m._tg_sw_test_hits(m._tg_sw_parse('import XCTest\nfinal class C: XCTestCase {\n func testA() throws {\n'+b+'\n XCTAssertEqual(a,1)\n }\n}\n'),'T.swift')];S='switch env {\n case %s: break\n default: throw XCTSkip()\n }';print(H(S%'.ci'),H(S%'.nowhere'))"`
```
['跳過:XCTSkip() switchenv default'] ['跳過:XCTSkip() switchenv default']
修前:兩邊都是 ['跳過:XCTSkip()'],同樣不列
```

- **走到哪**:`_tg_sw_when` 只取目前這個分支的標籤。
- **壞在哪**:原本只有 CI 會跑,把 `case .ci` 改成別的值之後,CI 也跳過,但身分沒變。`default: return` 同樣不列。
- **官方事實**:分支依原始碼順序比對,`default` 涵蓋前面沒配到的所有值,所以它的條件就是前面各標籤的反面。來源:https://docs.swift.org/swift-book/documentation/the-swift-programming-language/statements/ (抓取工具沒拿到內文,這句依語言定義)。
- **不一致**:`else` 會「連同前面那幾段」,`default` 沒有。
- **改法**:`default` 的身分串上同一個 `switch` 前面的所有 case 標籤。

## F3 case 標籤在第一個冒號就切斷,帶標籤的樣式改值看不到

severity: minor

blocking: 否(少見寫法)

引句:「c = sb.find(":", a, a + 300)」

依據: repro: `python3.14 -B -c "$L;H=(同 F2);S='switch v {\n case .run(mode: %s): throw XCTSkip()\n default: break\n }';print(H(S%'.ci'),H(S%'.local'))"`
```
['跳過:XCTSkip() switchv case.run(mode'] ['跳過:XCTSkip() switchv case.run(mode']
修前:兩邊都是 ['跳過:XCTSkip()'],同樣不列
```

- **壞在哪**:`case .run(mode: .ci)`、`case (os: .iOS, ci: true)` 這類元組樣式的元素標籤本身帶冒號,冒號之後的值全部沒進身分。
- **官方事實**:元組樣式與列舉樣式可以帶元素標籤。來源:https://docs.swift.org/swift-book/documentation/the-swift-programming-language/patterns/ (未抓取內文)。
- **改法**:找分支結尾的冒號時,跳過括號配對裡面的。

## F4 `Task.result` 不算等待,把 `await t.value` 改成 `await t.result` 會被說成「等待拿掉」

severity: minor

blocking: 否(少見寫法;誤報是修補造成的)

引句:「|\bawait\b[^;\n{}]{0,300}(?:\{|\.\s*value\b)")」

依據: repro: `python3.14 -B -c "$L;F=lambda b:list(m._tg_sw_parse('import XCTest\nfinal class C: XCTestCase {\n func testA() async throws {\n'+b+'\n }\n}\n')['fns'].values())[0];T='let t = Task { XCTAssertEqual(a, 1) }\n _ = await t.';print(m._tg_sw_wait_gone(F(T+'value'),F(T+'result')),m._tg_sw_wait_gone(F(T+'result'),F('Task { XCTAssertEqual(a, 1) }')))"`
```
True False
修前:False False
```

- **壞在哪**:第一個 `True` 是誤報,測試其實還在等。第二個 `False` 是漏報,等待真的拿掉了卻不列。
- **官方事實**:`result` 是「`get async`」屬性,任務沒完成時讀它會等到完成。來源:https://developer.apple.com/documentation/swift/task/result
- **改法**:`\.\s*value\b` 改成 `\.\s*(?:value|result)\b`。

## F5 `withKnownIssue` 自己的 `when:`、`matching:` 條件沒進跳過身分

severity: minor

blocking: 否(原本就有;少見寫法)

引句:「跳過與提早離開的身分都帶著外面包的條件」

依據: repro: `python3.14 -B -c "$L;H=(同 F2);S='withKnownIssue {\n f()\n } when: { %s }';print(H(S%'isCI'),H(S%'true'))"`
```
['跳過:withKnownIssue()'] ['跳過:withKnownIssue()']
修前輸出相同
```

- **壞在哪**:`when: { isCI }` 改成 `{ true }` 後,失敗在任何環境都被當成已知問題吞掉,檢查不列。計劃的「抓不到的」沒寫這一項,只寫了「跳過條件裡的變數改了值」。
- **官方事實**:`withKnownIssue` 有帶 `when:`、`matching:` 兩個閉包的簽章。來源:https://developer.apple.com/documentation/testing/withknownissue(_:isintermittent:sourcelocation:_:when:matching:)
- **改法**:把 `when:`、`matching:` 閉包原文併進身分,或寫進「抓不到的」。

## 與官方事實一致的項目(不算發現)

- **接續四個版本**:`withChecked(Throwing)Continuation` 與兩個 Unsafe 版都收在 `_TG_SW_HOLD_NAMES`。帶 `isolation:`、閉包參數標型別的寫法,實跑都有列出「等待拿掉」。
- **號誌與群組**:`semaphore.wait(timeout:)`、`group.wait()` 搭配 `notify` 都認到。
- **條件特徵**:括號裡的位置閉包 `.enabled("n", { … })`、尾隨的 async 閉包、`if:` 形式都認,跟官方五個簽章一致。來源:https://developer.apple.com/documentation/testing/conditiontrait
- **條件結構**:實跑下列改條件都有列出:`guard … else`、`guard case`、`if case`、`for … where`、`while`、`catch`、`if` 與 `switch` 當運算式、`#elseif` 串、`case … where`、`case .a, .b`。
- **`repeat`**:不把 `while` 條件算進身分是合理的,本體第一次一定會執行。
- **跳過 API**:`Test.cancel` 與 `XCTSkip`、`XCTSkipIf`、`XCTSkipUnless` 都在清單裡。`try #require` 失敗是讓測試失敗,不是跳過,沒列是對的。來源:https://forums.swift.org/t/st-0016-test-cancellation/82817

## 其他

- 我自己的暫存目錄 `/tmp/lumos-seat-work/code-iOS測試防竄改/世界-sonnet` 已刪。沒有改動 `/Users/enzo/harness` 下任何 repo。
- 最嚴重等級 minor,blocking 0 條。
