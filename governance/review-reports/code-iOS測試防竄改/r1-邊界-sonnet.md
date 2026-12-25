severity: major

## F1 `#expect` 與 `XCTAssert` 的條件裡有 `try?` 或 `as?`,又帶任何參數標籤時,改預期值完全不列

severity: major

blocking: 是,預期值被改是這道檢查的核心規則,這裡默默放過(rc0)

引句:「if len(hits) != 1 or ("?" in re.sub(r"\?[.\[]|\?\?", "", blank) and ":" in blank):」

依據: repro: `python3.14 -B` 載入 `scripts/lumos`,對兩版敘述呼叫 `_tg_sw_split` 與 `_tg_sw_expected_changed`
```
('bool', '(try?load(id:1))==3', '', 'true') False      # #expect((try? load(id: 1)) == 3) 改成 == 4
```
端到端也一樣,臨時 repo 只把那個數字改掉,跑 `lumos test-guard --diff`:
```
== try_opt: rc=0     # #expect((try? load(id: 1)) == 3) → == 4
== as_opt: rc=0      # #expect((v as? Foo)?.name(of: 1) == "alice") → == "bob"
```

- **輸入**:`try?` 或 `as?` 加上帶標籤的呼叫(`load(id: 1)`),Swift 測試裡很常見。
- **走到哪**:file: `scripts/lumos:77118`(`_tg_sw_cond`)。這行想認三元運算子。
- **壞在哪**:`try?`、`as?`、`Int?` 的問號沒被扣掉,同一敘述裡任何標籤的冒號就湊成「三元」。整句變成 `bool`,期望值固定是 `true`,實際值是整句原文。兩版因此配不起來,預期值被改看不到。
- **怎麼改**:只認頂層(括號外)的三元,並要求問號前後是三元的寫法(例如 `\s\?\s`);`try?`、`as?` 先扣掉。
- 計劃的〈不做〉與天花板清單沒有收這一類。

## F2 實際值那邊在頂層寫了泛型(`Set<String>(…) == […]`)時,改預期值完全不列

severity: major

blocking: 是,同樣是核心規則默默放過

引句:「_TG_SW_CMP = re.compile(r"(?<![=!<>&|+\-*/%.])(===|!==|==|!=|<=|>=|<|>)(?![=<>])")」

依據: repro: 同 F1 的載入方式
```
('bool', 'Set<String>(f())==["a","b"]', '', 'true') False   # 改成 == ["a"]
```
端到端:
```
== generic_eq: rc=0        # #expect(Set<Int>([1]).count == 1) → == 3
== set_generic: rc=0       # #expect(Set<String>(f().map(\.id)) == ["a", "b"]) → == ["a"]
== set_generic_xct: rc=0   # XCTAssert(Set<String>(f()) == ["a", "b"]) → == ["a"]
```

- **走到哪**:file: `scripts/lumos:77091`(`_tg_sw_cond` 收比較運算子那段迴圈)。
- **壞在哪**:泛型的 `<`、`>` 被當成比較運算子,命中變 3 個,整句退成 `bool`。`Set<…>(…)`、`Array<UInt8>(data)` 這種比對很常見。括號裡面的泛型(`decode(Box<Int>.self)`)不受影響,我驗過會列。
- **順帶**:`f() as Array<Int> == [2]` 會被拆成運算子 `<`、期望 `Int>==[2]`。
- **怎麼改**:迴圈遇到緊貼在大寫識別字後的 `<` 時,用既有的 `_tg_cs_angle_end` 整段跳過。

## F3 帶 `where T == Int` 的測試函式整支切不出來,刪掉它也不列

severity: minor

blocking: 否,這種寫法少見

引句:「_TG_SW_BODY = re.compile(r"[^{};@#=]{0,600}?\{")」

依據: repro: `_tg_sw_parse` 餵 `@Test func a<T: P>(v: T) where T == Int { #expect(v == 2) }`
```
[] True            # 沒有任何函式,也沒回報判讀不了
== gen_where_eq_removed: rc=0     # 端到端把這支測試刪掉
```

- **壞在哪**:`)` 到 `{` 之間不准出現 `=`,有同型別限制的函式被當成沒有本體。同檔的斷言輔助函式若寫成這樣,也認不成輔助函式,呼叫它的測試會被說沒有斷言。
- **怎麼改**:有 `where` 時放行 `==`。

## F4 `return /…/` 這種合法的正規式不認,整支檔判不了

severity: minor

blocking: 否,會列出來要人看,不是默默放過

引句:「_SW_REGEX_PREV = "(,=:[{!&|?;"」

依據: repro: 臨時 repo 的測試檔含 `func g() -> Regex<Substring> { return /a\(/ }`,只改另一支測試的預期值(`swiftc -typecheck -swift-version 6` 對這行 rc=0)
```
== ret_regex: rc=1
   tq/unparsable  這支檔的內容判讀不了,沒有比對(剝完字串與註解後括號配不平或含 NUL)
```

- **壞在哪**:前一個字是 `return` 的 `n`,不在清單裡,正規式裡的 `\(` 讓括號配不平。這支檔的逐測試比對全部停掉。
- **怎麼改**:`return`、`in`、`try`、`await` 之後也當正規式。

## F5 測試計劃檔裡的孤立代理字元讓 `test-guard` 直接當掉

severity: minor

blocking: 否,Xcode 不會寫出這種內容,只有手改才會碰到

引句:「j = _json.loads(text.lstrip("\ufeff"))」

依據: repro: `.xctestplan` 的 `skippedTests` 寫成 `["A/test\ud800"]`,跑 `lumos test-guard --diff … --json`
```
UnicodeEncodeError: 'utf-8' codec can't encode character '\ud800' in position 381: surrogates not allowed
```

- **怎麼改**:`_tg_plan_tests` 回傳前把字串用 `errors="replace"` 轉一次。
- 文字輸出與推送閘那條路我沒試。

## 餵過、沒問題的
- **檔案形狀**:空檔、只有註解、沒收尾的字串與大括號(會列)、CRLF、BOM、非 UTF-8、UTF-16(列判讀不了)、檔名帶空白與中文。
- **函式與斷言寫法**:反引號中文名、多行 `@Test`、資料列刪減、`#if`/`#else` 切開大括號、一行兩支、`Task` 加 `MainActor.run`、`try await #require`、同名多載、測試搬型別。行號與函式名都對得上。
- **測試計劃檔**:型別錯、空清單、`null`、BOM、深巢狀,除 F5 外沒有當掉。
- **效能**:8000 支函式、3000 層巢狀、2 萬個 `#elseif`、5 萬個斜線,各在 1 秒內。
- 只用 `\r` 換行的檔,改預期值不會列。這種 Swift 檔幾乎不存在,不列為發現。

## 固定席逐條
- **guard-kill**:不影響。主程式包沒有動 `guard kill` 的離開碼或 JSON 輸出。
- **lumos-cli-read**:不影響。`search` 排除 superseded 的邏輯不在改動內。
- **pitfalls-code-loop**:只改到 guard 格的提示字句與 `_tg_cs_compared` 扣掉比過的檔,放行判斷沒變。
- **bound-tests-gate**:不影響。合約測試的挑法與執行沒有改。
- **測試假綠形態**:它的合約管修 bug 的翻紅釘,主程式包不涉及。測試那一包不在我手上,沒有查。
- **lumos-cli-lifecycle**:不影響。沒有動 re-inject 或 sentinel。
- **測試執行器**:牽連的是測試檔,不在我這一包。
- **loop-convergence-recording**:不影響。記帳與收斂判定沒有改。
- **只列名的其他節點**:共用的 `_strip_c_comments` 新增的 `swift` 參數預設 False,既有呼叫端行為不變。`_tg_cs_ifs` 的改寫 C# 也會走到,我只讀過程式,沒有另外跑 C# 測試。

我只在自己的臨時複本裡實驗,做完已刪掉 `/tmp/lumos-seat-work/code-iOS測試防竄改/邊界-sonnet`。原 repo 只做過唯讀查證。

總結:最嚴重等級 major,blocking 2 條(F1、F2)。
