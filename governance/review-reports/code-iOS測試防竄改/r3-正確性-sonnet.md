severity: major

## F1 通知回呼掛在叫 sync、map、filter 的方法上,拿掉等待後不再列

severity: major

blocking: 是(這次修補造成的漏判,被繞過的是這道檢查本身要擋的寫法)

引句:「_TG_SW_SYNC_NAMES = frozenset("forEach map compactMap filter allSatisfy runActivity autoreleasepool withExtendedLifetime sync performAndWait XCTAssertNoThrow XCTAssertThrowsError confirmation".split())」

依據: repro: `python3.14 -I - <<'EOF'`(腳本如下,兩版主程式用 `git show` 讀進記憶體,不寫檔)

```
import sys, subprocess, types
sys.dont_write_bytecode = True
for label, rev in (("修前", "24bf60a48"), ("修後", "0784ff97b")):
    src = subprocess.check_output(["git","-C","/Users/enzo/harness/lumos-ios-testguard","show",rev+":scripts/lumos"]).decode()
    m = types.ModuleType("l"); m.__file__ = "/Users/enzo/harness/lumos-ios-testguard/scripts/lumos"
    exec(compile(src, m.__file__, "exec"), m.__dict__)
    def fn(b): return next(iter(m._tg_sw_parse("import XCTest\nfinal class A: XCTestCase {\n func testA() {\n"+b+"\n }\n}\n")["fns"].values()))
    def gone(o, n): return m._tg_sw_wait_gone(fn(o+"\nwait(for: [e], timeout: 1)"), fn(n))
    for c in ("sut.load","syncService.sync","sut.map","sut.filter"):
        print(label, c, gone(c+" { r in XCTAssertEqual(r, 3); e.fulfill() }", c+" { r in XCTAssertEqual(r, 3) }"))
    print(label, "helper", gone("let done = { e.fulfill() }\nsut.load { r in XCTAssertEqual(r, 3); done() }", "let done = { }\nsut.load { r in XCTAssertEqual(r, 3); done() }"))
    print(label, "ref", gone("sut.load(onValue: { r in XCTAssertEqual(r, 3) }, onDone: e.fulfill)", "sut.load(onValue: { r in XCTAssertEqual(r, 3) }, onDone: {})"))
    p = m._tg_sw_parse("import Testing\nstruct A {\n @Test(ConditionTrait.disabled()) func a() { #expect(x == 1) }\n}\n")
    print(label, "attr", sorted((k[1], k[2]) for k in m._tg_sw_test_hits(p, "T/A.swift")))
EOF
```
```
修前 sut.load True
修前 syncService.sync True
修前 sut.map True
修前 sut.filter True
修前 helper True
修前 ref True
修前 attr [('a', '跳過:.disabled()')]
修後 sut.load True
修後 syncService.sync False
修後 sut.map False
修後 sut.filter False
修後 helper False
修後 ref False
修後 attr [('a', '跳過:.disabled()'), ('檔:T/A.swift', '跳過:.disabled()')]
```

- **輸入**:舊版 `syncService.sync { r in XCTAssertEqual(r, 3); e.fulfill() }` 加 `wait(for:timeout:)`,新版只刪掉 `wait` 和 `fulfill`。
- **走到哪**:`_tg_sw_notifiers` 最後一行扣掉 `_TG_SW_SYNC_NAMES`(file: `scripts/lumos:77894`)。這一步只比裸函式名,把專案自己的非同步方法 `sync`、`map`、`filter` 也當成「當場跑完」。
- **壞在哪**:回呼還沒跑,測試就結束了,斷言等於沒有,候選卻一條都沒有。一般人寫 `SyncService.sync(completion:)` 這類方法就會碰到。
- **同結果的其他輸入**:`compactMap` 同樣漏。`manager.sync(userId: 1, completion: { … })` 這種具名參數寫法,用完整的 `test-guard --json` 跑過,修前列、修後不列。
- **跟計劃不符**:計劃寫的是「不靠列舉哪些呼叫當場就跑完」,程式仍靠一份清單。「抓不到」清單也沒寫這個洞。
- **測試沒守住**:在複本把清單縮成 `runActivity autoreleasepool confirmation forEach`,`-k t_tq_guard_sw_syntax_callbacks` 仍是 1 passed。另外只拿掉 `compactMap filter allSatisfy` 也一樣全綠。
- **建議改法**:裡面真的有 `fulfill()` 的閉包,不要用裸名扣除。至少從清單拿掉 `sync map filter compactMap allSatisfy`。若要保留 `DispatchQueue.main.sync`,就連接收者一起認。並補一列 `syncService.sync { …; e.fulfill() }` 拿掉等待要列的案例。
- **歸因:有證據的修復回歸**(上面兩版結果,修前 True、修後 False)。

## F2 通知不寫在同一個回呼裡時,拿掉等待不再列

severity: minor

blocking: 否(寫法較少見,且判法本來就設計成只看負責通知的回呼)

引句:「裡面有 fulfill 的閉包、confirmation 裡面的閉包、存進變數的閉包;當場就跑完的呼叫不算。」

依據: repro: 同 F1 的指令,看 `helper`、`ref` 兩組

```
修前 helper True
修前 ref True
修後 helper False
修後 ref False
```

- **helper**:`let done = { e.fulfill() }`,回呼裡呼叫 `done()`。名單只收到 `done`,收不到 `load`。
- **ref**:`onDone: e.fulfill` 傳方法參照,認 `fulfill(` 的樣式對不到。
- **同類(用完整的 `test-guard` 跑過,修前列、修後不列)**:
  - 區域函式 `func done()` 版本。
  - `.done { 斷言 }.ensure { e.fulfill() }`。
  - `.handleEvents(…fulfill…).sink { 斷言 }`。
  - `sut.onFinish = { e.fulfill() }` 配 `sut.load { 斷言 }`。
- **建議改法**:修掉,或寫進「抓不到」清單。現在清單只寫了「回呼的函式名一起換掉」。
- **歸因:有證據的修復回歸**。

## F3 屬性上直接寫 ConditionTrait 的停用,現在算兩次

severity: minor

blocking: 否(只是多一條要放行的候選,不會漏)

引句:「add("tq/skip-added", "檔:" + path, t, bisect.bisect_left(parsed["nls"], p) + 1)」

依據: repro: 同 F1 的指令,看 `attr` 那一組

```
修前 attr [('a', '跳過:.disabled()')]
修後 attr [('a', '跳過:.disabled()'), ('檔:T/A.swift', '跳過:.disabled()')]
```

- **原因**:`_TG_SW_TRAIT_DEF` 的 `\bConditionTrait(?=\s*\.)` 分支也比到 `@Test(…)`、`@Suite(…)` 裡面。
- **完整指令的結果**:`@Test(ConditionTrait.enabled(if:))` 換條件、`@Suite` 同樣寫法、新加 `ConditionTrait.disabled()`,三種都是修前 1 條、修後 2 條 `skip-added`。
- **跟預期不符**:配對案例 G2 寫的是「不重複算」。
- **建議改法**:掃定義時跳過 `@Test`、`@Suite` 的引數範圍。
- **歸因:有證據的修復回歸**。

## 其他查過的項目

- **測試**:修後版本 `-k t_tq_guard_sw` 是 517 passed、0 failed。拿掉 `| _TG_SW_ASYNC_NAMES` 會翻紅。
- **舊預期 `forEachAsync`**:那一列換掉符合新設計,因為舊版的通知回呼是 `load`,新版換了函式名。這是清單上寫明的漏判。
- **與這次修補無關**:`withDependencies`、`MainActor.assumeIsolated` 這類外層包裝裡有 `fulfill` 時,改成 `await` 後,留在包裝閉包裡的斷言修前修後都會列(誤報)。
- **未判定**:大輸入我沒有另外量四倍放大的時間,只確認既有的規模測試在 517 條裡通過。`--json` 的欄位與排版只讀了 `_json_text_escaped` 的實作和跑過修後測試,沒有做兩版輸出逐字比對。

## 固定席合約(牽連筆記,逐組一句)

- **guard-kill**:這次沒碰 `guard kill` 的退出碼與 `--json` 路徑。`_json_text_escaped` 是被呼叫,沒有被改。
- **lumos-cli-read**:沒碰 `search`。
- **bound-tests-gate**:沒碰 `code-loop check` 跑綁定測試的路徑。
- **lumos-cli-lifecycle**:沒碰 re-inject 的 sentinel 覆蓋。
- **測試假綠形態**:新測試沒有配到能抓出 F1 的案例,清單多出來的名字刪掉仍是綠的。
- **design-loop**:沒碰處置閘。
- **新增殘留**:`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 在 `d120be4b2..0784ff97b` 沒有任何新增行,所以沒有要逐條答的殘留問答。

## 三問

1. **原問題修好的行為證據**(修前 → 修後):
   - 改成 `await`、旁邊有 `XCTAssertThrowsError { }`:列 → 不列。
   - 回呼裡包 `forEach` 後拿掉等待:不列 → 列。
   - 自訂特徵定義 `.enabled(if: a)` 與 `.disabled()`:抓不到 → 抓得到。
   - UTF-16 LE/BE 的 Swift、Kotlin、C# 檔拿掉斷言:Swift 與 C# 修前什麼都不列、Kotlin 列 `unparsable`;修後都列 `no-assertion` 與 `assert-weakened`。
   - JSON 控制字元:只有修後的測試通過,修前未實跑。
2. **正常、錯誤與相鄰路徑是否仍成立**:
   - 帶 BOM 的 UTF-8 三種語言,兩版結果相同。
   - 壞掉的二進位 `.xctestplan` 兩版都列 `unparsable`。
   - `defer { e.fulfill() }`、`sink` 雙尾隨閉包、跨行鏈式呼叫、`switch` 包在回呼裡,兩版都列。
   - `confirmation` 改成 `await` 後斷言在閉包外,兩版都不列。
   - 不成立的部分是 F1、F2、F3。
3. **新發現的同案例兩版結果**:見上面各條,F1、F2 是修前列、修後不列,F3 是修前 1 條、修後 2 條。

我自己的暫存目錄 `/tmp/lumos-seat-work/code-iOS測試防竄改/正確性-sonnet` 已刪。

總結:最嚴重等級 major,blocking 1 條(F1)。
