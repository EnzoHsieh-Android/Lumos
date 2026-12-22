severity: minor

照派工詞審完。修補主體(require 不算驗值、check 看條件、expect 要接 `{`、tried 有 → 就只用 → 切)在我試的輸入下都對。我找到兩條行為上的小漏洞和一條測試缺口,都不是 major。

做法:把修前 `2d4de6fa0`、修後 `5ead3df36` 的 `scripts/lumos` 各存成 `lumos.before`、`lumos.after`,用 python3.14 載入實跑。變異另在臨時目錄的副本做,沒動 repo。

### F1 兩引數寫法的 `expect(5, { r.size })` 從「不列」變成「會列」
severity: minor
blocking: 否
引句:「elif name == "expect" and raw[m.start() + end:].lstrip().startswith("{"):」
依據: repro: `python3.14 r.py lumos.after`,r.py 內容是 `m._tg_present_other(m._tg_strip('expect(5, { r.size })'))`
```
'expect(5, { r.size })' False        # 修後
(修前版本同一輸入:regex 命中 expect( → True,整支不列)
```
歸因:有證據的修復回歸。修前 `expect(` 一律放掉,修後只認括號後面接 `{`。
1. 輸入:新測試 `assertNotNull(r)` 加 `expect(5, { r.size })`。這是 kotlin.test `expect(expected, block)` 的括號內傳 lambda 寫法,語法合法但少見。
2. 走到 `_tg_present_other`:`name == "expect"`,`_tg_call_scan` 的鏈尾後面是檔尾或 `}`,`startswith("{")` 為假,迴圈結束回 False。
3. 結果:`_tg_presence_only` 把這支當成只檢查有值,誤報 `tq/presence-only`。因為只提醒、不擋,所以只算 minor。
另外 `expect<Int>(5) { r.size }` 在修前修後都不被認(regex 要 `expect` 後面直接接 `(`),屬原有漏查,未判定為回歸。

### F2 `check` 帶 lambda 訊息時被當成「在比對值」而漏報
severity: minor
blocking: 否
引句:「if not (len(a) == 1 and _tg_present_cond(a[0], True)):」
依據: repro: `m._tg_present_other(m._tg_strip('check(r != null, { "msg" })'))`
```
True    # 修後。修前版本也是 True
```
歸因:有證據的原有漏查。修前本來就把所有 `check(` 放掉,修後這條仍漏,不是修補造成。
1. 輸入:`assertNotNull(r)` 加 `check(r != null, { "msg" })`,或 `check(r != null, lazyMessage = { "m" })`。
2. `_tg_present_args` 只會剝字串常值或 `message =` 當訊息。`{ "" }` 與 `lazyMessage =` 剝不掉,`len(a) == 2`,走到 `return True`。
3. 結果:明明只檢查有值,卻整支不列,該提醒的漏掉。尾隨 lambda 的 `check(r != null) { "msg" }` 是對的(試過,回 False)。

### F3 check 分支「先剝訊息引數」這一步沒有測試守
severity: minor
blocking: 否
引句:「a = _tg_present_args(args)」
依據: repro: 在副本 `s/lumos` 把這一行改成 `a = list(args)`,再跑 `python3.14 s/test_lumos.py -k t_tq_guard_presence_detect`
```
47 passed, 0 failed
```
歸因:未判定,這是這輪修補新加的程式路徑,修前沒有對應行為可比。
1. 改壞後,`check(r != null, "m")` 會變成兩個引數而被當成「在比對值」,被保護的行為是「帶訊息的有值 check 仍列出」。
2. p15 只測了不帶訊息的 `check(r != null)`,沒有任何案例走訊息引數,所以照綠。
3. 其餘我試的變異都有翻紅:expect 不跳空白(M2)、expect 不看 `{`(M3)。

### 已驗、沒問題的部分
- **註解與字串**:`// check(r.size==3)`、`"check(x==1)"` 都不會被當真,吃的是剝過的本體。
- **成員呼叫與 NotNull 版本**:`x.check(...)`、`checkNotNull`、`requireNotNull` 不中。
- **有值 check 與跨行**:`check(r != null)`、`check(r.isNotEmpty())`、`check(!r.isEmpty())`、跨行 `check(\n r != null\n)` 回 False(不當成比對)。比對型的 `check(a != null && a.v == 1)`、`check(r.size > 0)`、`check(r.size == 3,\n "m")` 回 True。
- **expect 寫法**:`expect(5)\n{ r.size }`、`expect(5) { r.size }` 回 True;EasyMock 的 `expect(mock.x()).andReturn(1)` 回 False。
- **括號不配對**:`check(`、`check(((`、`expect(`、3000 層巢狀,都沒丟例外也沒無窮迴圈。
- **效能**:`check(rN != null)` 連續 500 行 0.39 秒、2000 行 7.7 秒、8000 行 44 秒。每個命中都對剩餘本體重剝再建括號表,是二次方。真實測試函式不會有這麼多行,我沒當 finding。
- **tried 切段**:
  - 只用 `->`:`a->b -> x -> x` 退件,訊息帶「改用 →」,改成 `a->b → x → x` 後會收。
  - 訊息能教會:`{ x -> x + 1 } 套在 1 → 2 → 2`、`1 -> 2 -> 2` 都收。
  - 空白夾箭頭、全形 `⟶`、`=>`、`- >` 都退件,`-->` 照舊(修前修後相同)。
  - `None`、非字串項、整份非清單都回錯誤訊息不丟例外。
  - 重交同一筆結果相同,函式純粹。
- **行為改變(已記入計劃第 9 點,非缺陷)**:`1 → 2 -> 2` 這種 → 與 -> 混用,修前收、修後退件。退件訊息教得會(改成 `1 → 2 → 2` 即收)。

### 固定席筆記判定
派工詞說這次沒附固定席節點(鏡頭計算超時),所以不逐條答。我自己翻 diff 判:
- 這份差異沒改任何合約行或 ★INVARIANT★。
- 筆記改動只動計劃第 9、16 點與預期值表,這兩處與程式一致。
- `docs/.governance-log.jsonl` 新增的是 fix-check 與 canary 的 warn、passed 記錄,沒有新增殘留。`governance/residual-index.json` 沒在差異裡。

### 修補三問
1. **原問題的修復效果**
   - 有證據(`python3.14 h.py lumos.after`):`require`、`check(r != null)`、EasyMock 的 `expect(…).andReturn(…)` 不再讓整支漏報;`{ x -> x + 1 } 套在 1 → 2 → 2` 修前退件、修後收。
2. **修補處的正常、錯誤與相鄰路徑**
   - 正常與錯誤路徑成立(見上)。
   - 相鄰路徑有兩處小缺口:F1(兩引數 lambda 的 expect 變誤報)、F2(check 的 lambda 訊息仍漏)。
3. **新發現同一案例的修前、修後**
   - F1:修前不列,修後列。
   - F2:修前、修後都漏。
   - F3:新程式路徑,沒有修前版本可比,未判定。

沒驗的範圍:沒跑完整測試套件(只准 `-k`),只跑了 `t_tq_guard_presence_detect`。`_tg_presence_only` 整條路徑以 `_tg_present_other` 單點加既有測試取代,沒另造 Kotlin 函式走全流程。

總結:最高等級 minor。
