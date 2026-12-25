severity: minor

## F1 特徵定義裡的布林值接區塊,仍被當成停用條件

severity: minor

blocking: 否(minor:只多列一筆候選,寫理由就能放行;只有特徵定義裡剛好有名叫 `enabled`/`disabled` 的布林值才會遇到)

引句:「_TG_SW_NOT_CALL = re.compile(r"(?<![\w.`])(?:func|if|guard|while)\s+\Z")」

依據: repro: `python3.14 -B -c 'import importlib.util as u,importlib.machinery as k; l=k.SourceFileLoader("lm","/Users/enzo/harness/lumos-ios-testguard/scripts/lumos"); m=u.module_from_spec(u.spec_from_loader("lm",l)); l.exec_module(m); [print(h,[t for t,_ in m._tg_sw_trait_defs(p["blank"],p["keep"],p["bmap"])]) for h in ("if !enabled","if isCI && enabled","switch enabled") for p in [m._tg_sw_parse("import Testing\nfunc g(_ enabled: Bool) -> ConditionTrait {\n    "+h+" { log(1) }\n    return .enabled(if: enabled)\n}\n")]]'`

```
if !enabled ['跳過:.enabled({log(1))', '跳過:.enabled(if:enabled)']
if isCI && enabled ['跳過:.enabled({log(1))', '跳過:.enabled(if:enabled)']
switch enabled ['跳過:.enabled({log(1))', '跳過:.enabled(if:enabled)']
```

- **輸入**:回傳 `ConditionTrait` 的函式裡寫 `if !enabled { log(1) }`、`if isCI && enabled { … }` 或 `switch enabled { … }`。
- **走到哪**:`_tg_sw_off_tags(bare=True)`。`_TG_SW_NOT_CALL` 只看名字的正前方是不是 `func`、`if`、`guard`、`while`,前面隔著 `!`、`&&`、`,`,或關鍵字是 `switch` 時都漏掉。
- **壞在哪**:整個區塊內容變成停用條件的身分文字。只改區塊裡的一行(`log(1)` 改成 `log(2)`),就會列 `tq/skip-added`,說明是 `跳過:.enabled({log(2))`。
- **跟註解對不上**:修補的註解寫明「if enabled { 是布林值」要排除。
- **怎麼改**:省略開頭的點時只認 `(`,大括號形式仍要求有點;或者前一個非空字元是 `!`、`&`、`|`、`,`,或前一個字是 `switch`、`return` 時不算。
- **歸因:有證據的修復回歸。** 同一對改動前後測試檔丟給兩版的 `_tg_analyze`:
  - `!enabled`:修前 `[]`,修後 `['skip-added:跳過:.enabled({log(2))']`。
  - `switch enabled`:修前 `[]`,修後列一筆 `skip-added`。
  - `isCI && enabled`:修前 `[]`,修後列一筆 `skip-added`。

## 三問

### ① 上一輪重大問題的修復效果

做法:`git clone --shared` 兩份,分別 checkout 修前 `0784ff97` 與修後 `a0202087`。同一對改動前後的 Swift 測試檔丟給兩版的 `_tg_analyze`。

**G1 等待被拿掉,已修好(限下列輸入)**

| 改動(拿掉等待) | 修前 | 修後 |
|---|---|---|
| `sut.map { 斷言; e.fulfill() }` | 不列 | 列 |
| `func done() { e.fulfill() }; load { 斷言; done() }` | 不列 | 列 |
| `let done = { e.fulfill() }; load { 斷言; done() }` | 不列 | 列 |
| `sut.onFinish = { e.fulfill() }; sut.load { 斷言 }` | 不列 | 列 |

**G2 自訂特徵,已修好(限下列輸入)**

| 改動 | 修前 | 修後 |
|---|---|---|
| 省略點的 `enabled(if: a)` 改成 `disabled()` | 不列 | 列 |
| 大括號放下一行,條件換掉 | 不列 | 列 |
| 三元分行,換掉一支 | 不列 | 列 |
| 直接寫 `@Test(ConditionTrait.disabled())` | 列兩筆 | 列一筆 |

### ② 正常、錯誤與相鄰路徑

**兩版結果相同、仍成立**
- **照舊要列**:一般拿掉等待、外層包 `withExtendedLifetime`/`withDependencies`/`assumeIsolated`/`DispatchQueue.main.sync`、Combine `sink`、多個 expectation、`onFinish` 屬性。
- **改寫後不列**:改成 `await load()`(旁邊有 `XCTAssertNoThrow`、`withLock`、`forEach`、`reduce`)、改用 `confirmation`、`withCheckedContinuation`、semaphore、RunLoop。
- **特徵定義**:無關的 `.disabled` 呼叫、`case disabled(...)`、`func enabled()` 宣告都不列。

**不成立的部分**:F1。

**大輸入**:只量修後版的 `_tg_sw_trait_defs`,4000 放大到 16000,耗時約放大 4 到 7 倍,最慢 0.1 秒,沒看到平方級。測的是很多定義、單行很多大括號、長點鏈、很多 `@Test(...)`、單行很多定義、很多 `if enabled {}`。`_tg_sw_holders` 只跑了新增的規模測試(通過),沒有另外量。

**測試有沒有守住**
- 修後版跑 `-k t_tq_guard_sw_syntax`:112 passed、0 failed。
- 逐一改壞 10 處,10 處都轉紅:
  - 歧義名字改取最內層。
  - 有確定名字時仍收歧義名字。
  - 清空歧義名單。
  - 拿掉 `assumeIsolated`、`withLock`。
  - 拿掉 `@Test(...)` 範圍的跳過。
  - 關掉 `_TG_SW_NOT_CALL`。
  - 拿掉 `_TG_SW_GOES_ON`。
  - 拿掉 `where` 接續。
  - 下一行開頭只認 `{`。
  - 關掉省略點的認法。

**文件**:計劃〈做法〉這次改的兩段跟程式一致。手冊的「抓不到」清單不在這次修補裡,未查。

### ③ 新發現同一案例的兩版結果

F1 見上:修前都不列,修後都列。

另一個漏判,修前就有,歸因是原有漏查,未到要修的程度(minor、不擋):
- **案例**:`sut.start { syncService.sync { 斷言; e.fulfill() } }; wait(...)` 改成 `await sut.start(); syncService.sync { 斷言 }`。
- **結果**:修前、修後都不列。
- **原因**:外層有確定名字時,歧義名字 `sync` 不收。這種巢狀寫法少見。

## 清理

- 本席目錄 `/tmp/lumos-seat-work/code-iOS測試防竄改/正確性-sonnet` 已刪。
- 改壞測試轉紅時,測試執行器在系統暫存區留了 10 個 `gctl-run-*` 現場。它們不在本席那一層,依派工規定我沒刪。
- 位置在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/`,其中 9 個是:
  - `gctl-run-wfcogd9z`
  - `gctl-run-4r2ypi26`
  - `gctl-run-z4j41qbc`
  - `gctl-run-ysdeo1on`
  - `gctl-run-vygzi0u9`
  - `gctl-run-3d0qd22_`
  - `gctl-run-gk5fofg1`
  - `gctl-run-zn3h769u`
  - 「下一行開頭只認 `{`」那次的目錄
- 第 10 個(「關掉省略點認法」那次)與上面第 9 個的目錄名被輸出截斷,沒記到。

總結:最嚴重等級 minor,blocking 0 條。
