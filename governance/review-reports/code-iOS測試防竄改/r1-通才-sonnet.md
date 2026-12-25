severity: major

## F1 `#expect`/`XCTAssertTrue` 的條件含 `try?`、`as?` 又帶冒號時被當成三元運算,改預期值不列
severity: major
blocking: 是(改預期值正是這道檢查要抓的事,這裡整條放行)
引句:「if len(hits) != 1 or ("?" in re.sub(r"\?[.\[]|\?\?", "", blank) and ":" in blank):」
依據: repro: `cd /Users/enzo/harness/lumos-ios-testguard && python3.14 -B -c 'from importlib.machinery import SourceFileLoader as L;m=L("lm","scripts/lumos").load_module();W=lambda a:"import Testing\nstruct S {\n @Test func a() throws {\n  "+a+"\n }\n}\n";B=lambda b,h:(lambda t,x,y:[c["rule"] for c in m._tg_text_test_file(m._TG_TEXT_LANGS["swift"],t,x,y,"Tests/T.swift","Tests/T.swift","x",W(b),W(h))+m._tg_test_rules(t,x,y)])([],{},{});print(B("#expect(try? decode(from: data) == nil)","#expect(try? decode(from: data) != nil)"));print(B("#expect(error as? E == .status(code: 404))","#expect(error as? E == .status(code: 500))"));print("對照",B("#expect(decode(from: data) == nil)","#expect(decode(from: data) != nil)"))'`
```
[]
[]
對照 ['tq/expected-changed']
```
- **輸入**:條件裡有 `try?` 或 `as?`,同時任何地方有冒號(參數標籤、列舉關聯值、字典型別)。
- **走到哪**:`_tg_sw_cond` 只先去掉 `?.`、`?[`、`??`,`try?` 與 `as?` 的問號留下。再配上括號裡的標籤冒號,就回傳 `("bool", 整句, "", "true")`。
- **壞在哪**:整句變成「實際值」,改預期值後配對鍵不同,`tq/expected-changed` 不出。`== nil` 翻成 `!= nil` 也不算斷言變弱,結果 0 候選。
- **範圍**:計劃的天花板清單沒寫這種。
- **怎麼改**:只在頂層(跳過括號)找三元的 `?` 與其後的 `:`,並排除 `try?`、`as?` 與 `Int?` 這類型別後綴。

## F2 `XCTAssertThrowsError` 換成 `XCTAssertNoThrow` 不列任何候選
severity: minor
blocking: 否(漏判一種預期反轉,計劃條款沒點名)
引句:「if name in ("XCTAssertNil", "XCTAssertNotNil", "XCTUnwrap") and pos:」
依據: repro: `cd /Users/enzo/harness/lumos-ios-testguard && python3.14 -B -c 'from importlib.machinery import SourceFileLoader as L;m=L("lm","scripts/lumos").load_module();print(m._tg_sw_split("XCTAssertThrowsError(tryf())"),m._tg_sw_split("XCTAssertNoThrow(tryf())"))'`
```
None None
```
- **輸入**:既有測試把「要丟例外」改成「不可丟例外」。
- **走到哪**:`_tg_sw_split` 對這兩個名字都回 None,斷言數、相等數、常值數也都沒變。端對端跑出的候選是空清單。
- **對照**:Swift Testing 的 `#expect(throws: E.bad)` 改成 `Never.self` 有列。
- **怎麼改**:兩個名字拆成 `("throws", 運算式, "", "any" 或 "Never.self")`。

## F3 `#expect(false == x)` 被當成「直接判失敗」,後面插的 `return` 不列
severity: minor
blocking: 否(要「常值寫左邊」這種少見寫法才中)
引句:「XCTAssert(?:True)?\s*\(\s*false\b|#(?:expect|require)\s*\(\s*(?:Bool\s*\(\s*false\s*\)|false\b))")」
依據: repro: `cd /Users/enzo/harness/lumos-ios-testguard && python3.14 -B -c 'from importlib.machinery import SourceFileLoader as L;m=L("lm","scripts/lumos").load_module();X=lambda a:"import XCTest\nclass C: XCTestCase {\n func testA() {\n"+a+"\n }\n}\n";R=lambda b,h:(lambda t,x,y:[c["rule"] for c in m._tg_text_test_file(m._TG_TEXT_LANGS["swift"],t,x,y,"Tests/T.swift","Tests/T.swift","x",X(b),X(h))+m._tg_test_rules(t,x,y)])([],{},{});t="\n XCTAssertEqual(x, 1)\n XCTAssertEqual(y, 2)";print(R(t,"#expect(false == x)\n return"+t),"對照",R(t,"XCTAssertEqual(z, 0)\n return"+t))'`
```
[] 對照 ['tq/skip-added']
```
- **壞在哪**:`false\b` 後面沒要求接 `)` 或 `,`。這個一般比較進了 `_tg_sw_fails`,同一層後面的 `return` 因此被放過。`tq/conditional-assert` 與自己比自己的 bool 那條也會跟著停判。
- **怎麼改**:兩個 `false\b` 後面加 `(?=\s*[,)])`。

## F4 `__Snapshots__` 底下副檔名是 `.swift` 的文字基準,改了不列
severity: minor
blocking: 否(只影響產生 Swift 原始碼的快照)
引句:「return "image" if _tg_sw_snapshot(p) else None」
依據: repro: `cd /Users/enzo/harness/lumos-ios-testguard && python3.14 -B -c 'from importlib.machinery import SourceFileLoader as L;m=L("lm","scripts/lumos").load_module();p="Tests/__Snapshots__/G/testGen.1.swift";print(m._tg_kind(p),m._tg_sw_is_test_text("let a = 1\n",p))'`
```
swift False
```
- **走到哪**:`_tg_kind` 先走語言表回 `swift`,到不了快照那一行。內容沒有測試,就「不比、不列」。
- **壞在哪**:`_tg_sw_snapshot` 的說明寫「圖片與文字都算」,代碼生成器的 `.swift` 基準被改掉卻是 0 候選。`.kt`、`.java`、`.cs` 副檔名同理。
- **怎麼改**:`_tg_kind` 先判 `__Snapshots__`,再走語言表。

## F5 `repeat {} while` 之後的下一個閉包被認成 `while` 區塊
severity: minor
blocking: 否(誤報,可放行)
引句:「for m in re.compile(r"(?<![\w.`#])(?:if|guard|else|for|while|switch|do|catch|repeat|defer)\b(?!\s*:)|[(){}\[\];]").finditer(sb, lo + 1):」
依據: repro: `cd /Users/enzo/harness/lumos-ios-testguard && python3.14 -B -c 'from importlib.machinery import SourceFileLoader as L;m=L("lm","scripts/lumos").load_module();X=lambda a:"import XCTest\nclass C: XCTestCase {\n func testA() {\n"+a+"\n }\n}\n";R=lambda b,h:(lambda t,x,y:[c["rule"] for c in m._tg_text_test_file(m._TG_TEXT_LANGS["swift"],t,x,y,"Tests/T.swift","Tests/T.swift","x",X(b),X(h))+m._tg_test_rules(t,x,y)])([],{},{});t="\n XCTAssertEqual(x, 1)\n XCTAssertEqual(y, 2)";loop=" items.forEach { i in\n  if i.isEmpty { return }\n }";print(R(t,"repeat { n += 1 } while n < 3\n"+loop+t),"對照",R(t,loop+t))'`
```
['tq/skip-added'] 對照 []
```
- **壞在哪**:尾端的 `while` 沒有自己的大括號,換行也不清堆疊。下一個 `{` 就被記成 `while`,閉包裡的 `return` 被當成提早離開。
- **怎麼改**:`repeat` 區塊收掉後,緊接的 `while` 不寫進堆疊。

## F6 拿掉一個原本就停用的測試目標,仍列「目標不見」
severity: minor
blocking: 否(誤報,可放行)
引句:「return [("目標不見", [])]」
依據: repro: `cd /Users/enzo/harness/lumos-ios-testguard && python3.14 -B -c 'from importlib.machinery import SourceFileLoader as L;import json;m=L("lm","scripts/lumos").load_module();p=lambda ts:json.dumps({"testTargets":ts});print([c["rule"] for c in m._tg_plan_cands("a.xctestplan","a.xctestplan","x",p([{"enabled":False,"target":{"name":"A","identifier":"A"}}]),p([]))])'`
```
['tq/skip-added']
```
- **壞在哪**:`was["enabled"]` 是 False 時本來就沒在跑,拿掉它並沒有少跑。
- **怎麼改**:`now is None` 時,`was["enabled"]` 為真才列。

## 固定席逐條
- **guard-kill(兩條合約)**:不影響。這一包沒改 guard kill 的離開碼或 `--json` 輸出。
- **lumos-cli-read(search 排除 superseded)**:不影響。沒改搜尋。
- **pitfalls-code-loop**:只改 `_cl_say_lint_ok` 的放行小結字樣,判定不變。
- **bound-tests-gate**:不影響。沒改合約測試的挑選與執行。
- **測試假綠形態**:這條管修 bug 的翻紅釘要有前置斷言。這一包是主程式,沒有新增釘;測試由別包審。
- **lumos-cli-lifecycle(re-inject)**:不影響。沒改注入。
- **測試執行器**:牽連的是測試檔,不在我這一包。
- **loop-convergence-recording**:不影響。沒改記帳。
- **只列名的其餘節點**:沒有逐篇打開。依 diff 看,改動集中在 `_tg_*`、剝註解入口、沒看檔的訊息與 `test-guard` 說明。
  - 剝註解入口的 `swift=True` 只有 `_tg_sw_strip` 這條路使用。
  - `_tg_cs_ifs` 是 C# 也在用的共用函式,第三個分支起的條件文字會變短。計劃已寫明,我沒看到判定改變。

## 驗證
- 在自己的複本跑 `-k t_tq_guard_sw`:417 passed, 0 failed。沒跑全套。
- 自己那一層暫存已刪,被審 repo 沒有新增改動。
- 重用、效率、慣例三個角度沒有找到值得列的具體代價。

最嚴重等級:major;blocking 1 條(F1),其餘 5 條不擋。
