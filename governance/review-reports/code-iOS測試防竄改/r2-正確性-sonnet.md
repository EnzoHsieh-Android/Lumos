severity: major

## F1 同步換成 await 的正常改寫,只要同一支測試還有 XCTAssertThrowsError 之類的同步閉包,就被列成斷言變弱

severity: major

blocking: 是(新增的「等待拿掉」規則會擋下正確的改寫,而這是 G4 要保留不列的情形)

引句:「return any(closure and not (b[2] == "" and _TG_SW_SYNC_CALL.search(new, max(0, b[0] - 300), b[0])) for b, closure in inner.values())」

依據: repro: `python3.14 -B` 載入 `/Users/enzo/harness/lumos-ios-testguard/scripts/lumos`,切出改動前後兩支函式後呼叫 `m._tg_sw_wait_gone(prev, f)`

```
舊: sut.load { XCTAssertEqual($0, 3); e.fulfill() }; wait(for: [e], timeout: 1); XCTAssertThrowsError(try sut.check(-1)) { err in XCTAssertEqual(err as? E, .bad) }
新: let r = await sut.load(); XCTAssertEqual(r, 3); XCTAssertThrowsError(try sut.check(-1)) { err in XCTAssertEqual(err as? E, .bad) }
F1 True
```

- **位置**:file: `scripts/lumos:77814`(`_tg_sw_wait_gone`)、file: `scripts/lumos:77015`(`_TG_SW_SYNC_CALL`)。
- **原因**:當場就跑完的閉包只認 `forEach` 和 `runActivity`。而 `await sut.load()` 後面沒有 `{` 或 `.value`,不算「還有等待」。
- **同樣誤列的寫法**(端到端兩版比,修前都不列、修後都列 `assert-weakened`):
  - `XCTAssertThrowsError(...) { XCTAssertTrue($0 is E) }`
  - `XCTAssertNoThrow(try withExtendedLifetime(x) { … })`
  - `DispatchQueue.main.sync { XCTAssertEqual(sut.n, 1) }`
  - `r.map { x in XCTUnwrap(x) }`
  - `autoreleasepool { XCTAssertEqual(r, 3) }`
- **對照**:同樣的改寫拿掉那句同步閉包,兩版都不列。
- **改法**:`XCTAssertThrowsError`、`XCTAssertNoThrow` 的閉包,以及 `map`、`filter`、`allSatisfy`、`autoreleasepool`、`withExtendedLifetime`、`.sync` 這類同步呼叫都要算當場跑完。或改成只認已知非同步的形狀。
- **歸因:有證據的修復回歸**。端到端同一對測試檔:修前 `A=[]`,修後 `B=['assert-weakened']`。

## F2 非同步回呼裡再包一層 forEach 或 runActivity,整個拿掉 wait 仍然不列

severity: major

blocking: 是(上一輪要修的「等待整個拿掉」在很常見的寫法上沒修到,閉包裡的斷言可能根本沒跑,測試照綠)

引句:「當場就跑完的閉包(forEach、runActivity)不算。」

依據: repro: 同 F1 的載法,呼叫 `m._tg_sw_wait_gone(prev, f)`

```
舊: sut.load { r in r.forEach { XCTAssertEqual($0, 3) }; e.fulfill() }; wait(for: [e], timeout: 1)
新: sut.load { r in r.forEach { XCTAssertEqual($0, 3) } }
F2 False
```

- **原因**:`_tg_sw_wait_gone` 只看最內層區塊是不是 `forEach` 或 `runActivity`,沒有看它外面還包著非同步閉包。`_tg_sw_inner` 給的「在閉包裡」旗標是真的,但被最內層那個條件蓋掉了。
- **同樣漏掉**:`sut.load { r in XCTContext.runActivity(named: "a") { _ in XCTAssertEqual(r, 3) }; … }`。
- **會列的對照**:斷言直接寫在 `load { }` 裡,或寫在裡面的 `for` 迴圈裡,修後都列。
- **測試缺口**:測試只有反方向的 `l.forEach { x in load { … } }`,沒有這個方向。
- **改法**:沿著區塊往外看,每一層閉包都是同步呼叫才放過。
- **歸因:有證據的原有漏查**(這次修補沒補到)。端到端修前 `A=[]`,修後 `B=[]`。

## F3 沒留空白的比較仍然拆不出預期值(與這次修補無關)

severity: minor

blocking: 否(minor:很少見的排版,漏列一種改預期值)

引句:「Swift 的比較運算子不能連寫(a < b > c 編不過),所以成對的角括號、裡面又只有型別會有的字,就是泛型。」

依據: repro: `m._tg_sw_cond("a<b==c")` 與 `m._tg_sw_cond("a<b==d")`

```
('bool', 'a<b==c', '', 'true') ('bool', 'a<b==d', '', 'true')
```

- `#expect(a<b == c)` 改成 `== d`、`#expect(i<n == true)` 改成 `== false`,兩版都不列。
- 原因是 `<` 和 `==` 被當成兩個比較運算子,整句當一個布林條件。
- **歸因:有證據的原有漏查**。端到端修前 `A=[]`,修後 `B=[]`。

## 其他鏡頭的驗證結果

做法是開修前 `a28847d5`、修後 `24bf60a4` 兩份複本,同一對測試檔丟給兩版比。

- **G1 條件最外層**:
  - 修好:`Dictionary<String, Int>().count`、`!a!` 改預期值,修前不列、修後列。
  - 保留:`try?`、`as?`、`??`、三元、位移、範圍、`!` 與 `== false` 互換寫法,結果合理。
- **G2 丟例外的預期**:
  - 換掉例外型別仍列;`performing:`、`Never.self`、多行閉包表現正常。
  - 反向把 `#expect(throws: E.self)` 改回 `XCTAssertThrowsError` 修後會列,屬於放寬,合理。
- **G5 宣告切割**:
  - 修好:`where T == Int` 的測試被刪,修前不列、修後列 `test-removed`。
  - 修好:`return /a\(/` 一類,修前整支檔判讀不了、修後正常。
  - 保留:預設參數值、除號與修前相同。
  - `@available` 從停用改成 `iOS 17`,修前列、修後不列,與計劃一致。
- **G6、G7 快照與測試計劃檔**:
  - `__Snapshots__` 底下的 `.swift` 改成列 `snapshot-changed`。
  - 拿掉已停用的目標不再列;拿掉啟用中的、停用目標照列。
  - 孤立代理字元、很深的斜線,分析不崩。`--json` 只靠測試套件裡那支測試,我沒另外用指令列實跑。
- **G8 大輸入**:九組形狀放大到 8000,每次都在 1 秒內,超過上限的有列 `tq/too-large`,沒看到平方級。
- **G9 與測試**:
  - 修後 `-k t_tq_guard_sw` 484 過 0 敗,`-k t_tq_guard_cs` 259 過 0 敗。
  - 抽九處改壞,每處都有測試會紅。其中拿掉同步呼叫排除那一處,要跑整組 Swift 測試才紅。
- **既有測試改過的預期**:我看過的幾條方向正確,沒有把對的判定放寬成錯的。
- **文件**:我看到的段落與程式一致。計劃寫的「`forEach`、`runActivity` 當場就跑完」照程式寫,但沒涵蓋 F1、F2。

## 三問

1. **原問題的修復有何行為證據?** 上面 G1、G5、G6 各條的兩版對照(修前不列或判讀不了,修後正確)。G4 的「拿掉 wait 要列」只在斷言直接寫在非同步閉包時成立,見 F2。
2. **修補處的正常、錯誤與相鄰路徑是否仍成立?** C#、Swift 兩組測試全綠,大輸入沒問題。G4 的保留情形不成立,見 F1。Kotlin、Java 的端到端兩版對照我沒跑,未判定。
3. **新發現的同一案例修前、修後結果?**
   - F1:修前不列,修後列。
   - F2:修前不列,修後不列。
   - F3:修前不列,修後不列。

本席暫存資料夾 `/tmp/lumos-seat-work/code-iOS測試防竄改/正確性-sonnet` 已刪除。

總結:最嚴重等級 major,blocking 2 條(F1、F2)。
