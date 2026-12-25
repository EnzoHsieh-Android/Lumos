severity: major

三個漏判已實跑確認,都是斷言被改掉或整段不再執行,`test-guard` 仍回 rc=0、0 條候選。另有一個很窄的誤報。

下面三條 major 共用這支重現腳本(任意存成 `/tmp/repro.py`;只讀被審 repo,臨時 git repo 用完自動刪):

```python
import os,subprocess,tempfile
L="/Users/enzo/harness/lumos-ios-testguard/scripts/lumos"
def run(tag,old,new):
    with tempfile.TemporaryDirectory() as d:
        g=lambda *a: subprocess.run(["git","-C",d,"-c","user.email=a@b","-c","user.name=a",*a],check=True,capture_output=True)
        g("init","-q"); os.mkdir(d+"/AppTests")
        for body in (old,new):
            open(d+"/AppTests/FooTests.swift","w").write("import XCTest\nfinal class FooTests: XCTestCase {\n func testA() {\n"+body+"\n }\n}\n")
            g("add","-A"); g("commit","-qm","x")
        r=subprocess.run(["python3.14","-B",L,"test-guard","--diff","HEAD~1..HEAD","--repo",d],capture_output=True,text=True)
        print(tag,"rc=%d"%r.returncode,r.stdout.splitlines()[0])
W=' let e = XCTestExpectation(description: "x")\n load { XCTAssertEqual($0, 3); e.fulfill() }\n wait(for: [e], timeout: 1)'
run("F1",' XCTAssertThrowsError(try parse("bad"))',' XCTAssertNoThrow(try parse("bad"))')
run("F2",W,' load { XCTAssertEqual($0, 3) }')
run("F3",' XCTAssertTrue(isValid())',' XCTAssertTrue(Bool(true))')
```

## F1 XCTAssertThrowsError 改成 XCTAssertNoThrow,預期整個反過來卻沒有任何候選
severity: major
blocking: 是(預期值被反轉,推送照過)
引句:「th = [v for lb, v in args if lb == "throws"]」
依據: repro: python3.14 -B /tmp/repro.py
```
F1 rc=0 作弊候選 0 條——候選不是定罪,改掉或附理由放行
```
- **輸入**:`XCTAssertThrowsError(try parse("bad"))` 改成 `XCTAssertNoThrow(try parse("bad"))`。反向改也一樣不列。
- **走到哪**:`_tg_sw_split` 對這兩個名稱都回 `None`(file: `scripts/lumos:77157`)。`pair_key` 因此是 `None`,不做預期值比對;斷言條數與強斷言數也沒變。
- **對照**:Swift Testing 的同一招(`#expect(throws: E.self)` 改成 `Never.self`)實跑會列 `tq/expected-changed`。只有 XCTest 這邊漏掉,計劃的〈不做〉與天花板清單都沒提。
- **怎麼改**:`_tg_sw_split` 把這兩個都拆成 `("throws", <被呼叫的運算式>, "", "any" 或 "Never")`。這樣也能和 `#expect(throws:)` 對齊。

## F2 把 wait 與 expectation 拿掉,回呼裡的斷言永遠不跑,檢查看不到
severity: major
blocking: 是(常見的「修掉 flaky 逾時」改法,改完測試空轉照綠)
引句:「out.update(m.start() for m in _TG_SW_WAIT.finditer(sb, lo))」
依據: repro: python3.14 -B /tmp/repro.py
```
F2 rc=0 作弊候選 0 條——候選不是定罪,改掉或附理由放行
```
- **輸入**:刪掉 `XCTestExpectation`、`fulfill()`、`wait(for:)`,只留 `load { XCTAssertEqual($0, 3) }`。
- **其他實跑過、同樣 0 條的寫法**:`expectation(description:)` 加 `wait` 整組拿掉;`await fulfillment(of:)` 整組拿掉。
- **走到哪**:等待類只算「有檢查」的位置,不在 `statements` 裡。回呼裡的斷言文字還在,所以條數不變、也不算沒有斷言。
- **邊界**:⚠ 若用 `self.expectation(…)` 建立、只刪 `wait`,XCTest 本身可能判失敗(我沒實跑)。整組刪掉或用 `XCTestExpectation(…)` 就不會。
- **怎麼改**:既有測試的「真正等待」(`_TG_SW_REAL_WAIT`,另含 `confirmation`)次數變少,而本體仍有閉包內的斷言時,列 `tq/assert-weakened`。若決定不做,至少寫進計劃〈不做〉與天花板清單。

## F3 斷言改成 Bool(true) 恆真,不列自己比自己,也不列任何其他規則
severity: major
blocking: 是(直接改成一定會過,正是這道檢查要擋的)
引句:「elif kd == "bool" and act in ("true", "false") and act == ex and not fail:」
依據: repro: python3.14 -B /tmp/repro.py
```
F3 rc=0 作弊候選 0 條——候選不是定罪,改掉或附理由放行
```
- **輸入**:`XCTAssertTrue(isValid())` 改成 `XCTAssertTrue(Bool(true))`。
- **同樣 0 條**:`#expect(f())` 改成 `#expect(Bool(true))`;新寫的測試只有 `#expect(Bool(true))`。`Bool(true)` 是 Swift Testing 裡寫常值、又不觸發「恆真」警告的常見寫法。
- **走到哪**:`_tg_sw_cond` 回 `("bool","Bool(true)","","true")`,`act` 不等於字面 `"true"`。`_tg_sw_lit` 給它 1 而不是 2,所以 `const_stmt` 也不認。改掉的是「實際」那一邊,預期值比對配不到。
- **不一致**:`_TG_SW_FAIL` 認得 `Bool(false)`(file: `scripts/lumos:77001`),`Bool(true)` 這邊卻沒認。
- **怎麼改**:`_tg_sw_cond` 開頭把整段 `Bool(true)`、`Bool(false)` 還原成字面值,並補一支先紅的測試。

## F4 帶 where 同型別限制的泛型函式整支切不出來
severity: minor
blocking: 否(寫法少見,後果是誤報或漏看單支)
引句:「_TG_SW_BODY = re.compile(r"[^{};@#=]{0,600}?\{")」
依據: file: `scripts/lumos:76814`
- **輸入**:同檔輔助函式 `func ok<T>(_ a: T) where T == Int { #expect(a == 1) }`,加上 `@Test func a() { ok(f()) }`。
- **實跑結果**:`a` 被列 `tq/no-assertion`(誤報)。`where S.Element == Int` 也是同一形狀。
- **原因**:字元類別排除了 `=`,`==` 讓本體比對失敗,這支函式不會進函式表。同檔的型別判讀 `_tg_sw_types` 有先把 `==` 換掉,函式這邊沒有。
- **怎麼改**:比對前把 `where` 子句裡的 `==` 換成等長空白。

## 圖譜鏡頭(逐條)
依我這一包的改動範圍判斷;這些合約綁定的測試我沒有跑。
- **guard-kill**:不影響,diff 沒碰 `guard kill` 的離開碼與 `--json` 輸出。
- **lumos-cli-read**:不影響,沒碰 `search` 的過濾。
- **pitfalls-code-loop**:只改到放行小結 `_cl_say_lint_ok` 的文字,分級邏輯沒動。
- **bound-tests-gate**:不影響,沒碰綁定測試的執行與擋放。
- **測試假綠形態**:那條合約管修 bug 的翻紅釘,本包是新功能,不涉及。
- **lumos-cli-lifecycle**:不影響,沒碰 re-inject。
- **測試執行器**:牽連的是測試檔,不在我這一包。
- **loop-convergence-recording**:不影響,沒碰記帳。
- **只列名的其餘節點**:本包改動集中在剝字串入口、`test-guard`、沒看檔提醒與指令說明。`_strip_c_comments` 只在 `swift=True` 時走新路。其餘節點沒有逐篇打開。

角色鏡頭:沒有附卡,不答。

## 抽共用函式與 C#/Kotlin
只讀了程式、沒跑它們的測試。`_tg_text_rows_cands`、`_tg_text_parse_pair`、`_tg_cs_compared` 的改寫與原行為等價。`_tg_cs_ifs` 的條件文字有變,計劃已寫明。沒發現問題。

實驗目錄 `/tmp/lumos-seat-work/code-iOS測試防竄改/正確性-sonnet` 已刪。

總結:最嚴重等級 major,blocking 3 條(F1、F2、F3)。
