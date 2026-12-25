severity: major

## F1 拿掉 `withCheckedContinuation`(或 `semaphore.wait()`、`group.wait()`)後,回呼裡的斷言沒人等,卻不列

severity: major

blocking: 是,斷言可能完全沒跑而推送照過;這是官方遷移指南教的寫法,計劃和工具印出的「抓不到」都沒寫。

引句:「waits = [m.start() for m in _TG_SW_REAL_WAIT.finditer(sb, lo) if not m.group(0).startswith("await")]」

依據: repro: `python3.14 -I -B -c 'import runpy;m=runpy.run_path("/Users/enzo/harness/lumos-ios-testguard/scripts/lumos",run_name="x");P=m["_tg_sw_parse"];f=lambda b:next(iter(P("import Testing\nstruct A {\n @Test func a() async {\n"+b+"\n }\n}\n")["fns"].values()));C="load { r in #expect(r == 3) }";[print(m["_tg_sw_wait_gone"](f(o),f(C))) for o in ("await withCheckedContinuation { k in load { r in #expect(r == 3); k.resume() } }","load { r in #expect(r == 3); s.signal() }\n s.wait()","load { r in #expect(r == 3); e.fulfill() }\n wait(for: [e], timeout: 1)")]'`

```
False
False
True
```

- **端到端**:在臨時 repo 把 `await withCheckedContinuation { k in sut.load { r in #expect(r == 3); k.resume() } }` 改成只剩 `sut.load { r in #expect(r == 3) }`,跑 `lumos test-guard --diff A..B --json`,結果是 `"candidates": []`。同一次改動裡也含 F2 的那一處,兩處都沒列。
- **世界事實**:Swift Testing 的遷移指南「Validate asynchronous behaviors」一節寫明,收 completion handler 又不用 `await` 的函式,用 continuation 轉成可 `await` 的呼叫。網址:https://raw.githubusercontent.com/swiftlang/swift-testing/main/Sources/Testing/Testing.docc/MigratingFromXCTest.md
- **一般人怎麼碰到**:從 XCTest 搬過來時,把回呼裡的 `e.fulfill()` 換成 `k.resume()`。之後回呼沒被叫到、測試卡住,最省事的「修法」就是拿掉 continuation。斷言條數沒變,別的規則也不會列。
- **走到哪**:`_tg_sw_wait_gone` 的第一個判斷要求舊版有 `_TG_SW_REAL_WAIT` 或 `confirmation`。continuation 和不帶引數的 `.wait()` 兩者都不符,直接回 `False`。
- **和自家說明不一致**:計劃把 `.wait()` 算作一種等待,但只用在新版這一側(`_TG_SW_ANY_WAIT`),舊版這一側不認。
- **怎麼改**:
  - 舊版的等待多認 `withChecked(Throwing)Continuation`、`withUnsafe(Throwing)Continuation` 和 `.wait()`。
  - 找通知點時,把續體的 `.resume(` 和 `.signal()`、`.leave()` 當成 `fulfill()`。
  - 若決定不做,至少寫進工具印的「抓不到」清單和計劃。

## F2 停用條件閉包寫在括號裡面時,身分文字是空的,換掉條件不列

severity: minor

blocking: 否,語法合法但少見,一般人多半寫尾隨閉包。

引句:「conds = [raw[k:e]] if b[k] == "{" else [raw[p:q] for p, q in _tg_cs_split(b, k + 1, e, br) if re.compile(r"\s*if\s*:").match(b, p, q)]」

依據: repro: `python3.14 -I -B -c 'import runpy;m=runpy.run_path("/Users/enzo/harness/lumos-ios-testguard/scripts/lumos",run_name="x");[print(m["_tg_sw_traits"]([s])) for s in ("@Test(.enabled(\"net\", { hasNet }))","@Test(.enabled(\"net\", { false }))","@Test(.enabled(\"net\") { false })")]'`

```
['跳過:.enabled()']
['跳過:.enabled()']
['跳過:.enabled({false)']
```

- **世界事實**:官方簽章是 `enabled(_ comment:, sourceLocation:, _ condition:)`,`disabled` 也有同形的一支。第三個參數沒有標籤,所以可以寫在括號裡。網址:https://raw.githubusercontent.com/swiftlang/swift-testing/main/Sources/Testing/Traits/ConditionTrait.swift
- **編譯查證**:`@Test(.enabled("n", { hasNet }))` 與 `@Test(.disabled("n", { false }))` 用 `swiftc -typecheck` 通過(rc=0)。
- **壞在哪**:`_tg_sw_off_tags` 在括號內只收帶 `if:` 的引數。`{ hasNet }` 改成 `{ false }` 前後身分相同,`@Test` 上和自訂特徵定義裡都一樣。
- **怎麼改**:括號內切出來、開頭是 `{` 的引數也算進 `conds`。

## 做法跟世界一致的項目(不算發現)

- **五支官方簽章**:`disabled(_:)`、`disabled(if:)`、`enabled(if:)` 和尾隨閉包版都認得;在 `extension Trait` 裡省略開頭的點也認得。F2 的括號內閉包除外。網址同 F2。
- **`assumeIsolated`**:官方寫明當場同步執行,列進「一定當場跑完」正確。https://developer.apple.com/documentation/swift/mainactor/assumeisolated(_:file:line:)
- **`performAndWait`**:官方寫明同步執行,正確。https://developer.apple.com/documentation/coredata/nsmanagedobjectcontext/performandwait(_:)-ypye
- **其餘名單**:`forEach`、`runActivity`、`autoreleasepool`、`withExtendedLifetime`、`withLock`、`XCTAssert*Throw` 這次沒有逐一查官方頁。async 版的 `withLock` 前面要寫 `await`,會走另一條「有等待」的判斷。
- **`map`、`filter` 當成歧義名字**:Combine 的 `map` 是每收到一個值才呼叫閉包,所以不能當成當場跑完。通知寫在別處時漏掉它,工具的「抓不到」清單已寫明。https://developer.apple.com/documentation/combine/publisher/map(_:)-99evh
- **通知 handler**:`expectation(forNotification:…handler:)` 沒寫 `fulfill()` 的寫法,實測拿掉等待會列。
- **其他寫法**:`XCTWaiter.wait(for:)` 和回呼裡的 `defer { e.fulfill() }`,實測拿掉等待也會列。
- **同類工具**:`jest/valid-expect-in-promise` 同樣靠語法看,把含斷言、又沒被 `return` 或 `await` 的 promise 列出來,方向一致。https://raw.githubusercontent.com/jest-community/eslint-plugin-jest/main/docs/rules/valid-expect-in-promise.md
  - 追蹤「共用停用條件定義」的現成工具,這次沒有做完整搜尋,不下結論。

臨時目錄 `/tmp/lumos-seat-work/code-iOS測試防竄改/世界-sonnet` 已刪。

總結:最嚴重等級 major,blocking 1 條。
