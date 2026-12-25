severity: major

## F1 型別層級的 `@Suite` 特徵只要參數裡有大括號就整組看不到,停用整組測試不會被列

severity: major

blocking: 是(照平常寫法改一行,推送前的跳過檢查就被走過)

引句:「_st, attrs, mods = _tg_sw_head(s, rev, last.start(), seg)」

依據: repro: `env -u FORCE_COLOR python3.14 p.py`(`p.py` 在臨時 git repo 前後各提交一版 `Tests/ATests.swift`,呼叫 `scripts/lumos` 的 `_tg_analyze`。檔案內容是 `import Testing` 加 `<特徵> struct S { @Test func a() { #expect(f() == 1) } }`。臨時目錄已刪。)

```
Suite .disabled() -> [('tq/skip-added', '測試被加了跳過或假設條件,紅的測試會變成「略過」而不是失敗')]
Suite .disabled { true } -> []
Suite .enabled("x") { false } -> []
Suite cond closure changed -> []                  (@Suite(.enabled("x") { hasNet }) 改成 { false })
Suite .disabled("r", {..}) after closure trait -> []   (@Suite(.tags(.x)) 改成 @Suite(.disabled { true }, .serialized))
Suite cond with trailing closure in if: -> []     (.enabled(if: env.contains { $0 == "A" }) 改成 == "ZZ")
--- 修法試驗: _tg_sw_types 不傳 floor
Suite .disabled { true } (fixed) -> [('tq/skip-added', ...)]
```

- **攻擊路徑**
  - 誰:使用者本人或照常操作的 AI。
  - 從哪裡:編輯任一支 Swift Testing 測試檔的型別宣告。
  - 送什麼:`@Suite(.disabled { true })`、`@Suite(.enabled("說明") { false })`,或把既有的大括號條件改成恆假。
  - 拿到什麼:整組測試不跑,`tq/skip-added` 一條都不列,新增告警閘放行。
- **走到哪一段**
  - `_tg_sw_types` 遇到每個 `{`、`}`、`;` 都更新 `seg`,包括屬性參數裡的閉包。
  - 輪到型別本體的 `{` 時,`seg` 停在閉包的 `}` 之後,`_tg_sw_head` 拿它當 `floor`。
  - 往回走先碰到屬性的右括號,跳到對應左括號前面時已經低於 `floor`,讀不到 `Suite` 這個字就停,`attrs` 是空的。
  - 於是 `_tg_sw_test_hits` 裡的 `_tg_sw_traits(c.get("raw", ()))` 什麼都看不到。
- **為什麼不是已接受的漏判**:計劃寫「`@Test` 與 `@Suite` 都看;特徵後面接括號或大括號都認」。現有測試的大括號寫法只測了 `@Test`(函式那條路沒傳 `floor`),所以測試全綠。
- **怎麼改**
  - `_tg_sw_types` 呼叫 `_tg_sw_head` 時不傳 `seg` 當下限。往回走本來就會停在 `{`、`}`、`;`,上面的試驗證實拿掉就抓得到。
  - 或讓 `seg` 只在括號深度為 0 時更新。
  - 補測試:`@Suite(.disabled { true })`、`@Suite(.enabled("x") { … })` 改條件、`if:` 條件裡帶尾隨閉包。

## 三類逐一結論
- **①提示注入:已看,無。** 參數值、`@available` 原文、`return` 前的敘述、快照門檻、測試計劃檔的目標名與略過名,都經 `_tg_cand` 的 `_out_clean` 才進訊息。擋下訊息另過 `_lint_show`,放行指令經 `_lint_waive_cmd` 加引號。
- **②讀寫與執行越界:已看,無。** 新程式只讀 git 物件,不照外來路徑寫檔,不執行被比的內容。JSON 用標準剖析器。帳本與設定裡沒有密鑰或信箱。
- **③非刻意繞過:** F1。
- **併發檢核題:** 範圍外(單人工具),標誤報。

## 圖譜固定席
- `guard-kill`:不影響。diff 沒動 `guard kill` 的結束碼與 JSON 輸出。
- `lumos-cli-read`:不影響。沒動 `search` 的過濾與排序。
- `pitfalls-code-loop`:只改放行小結的語言字樣,擋放邏輯沒動。
- `bound-tests-gate`:不影響。沒動合約測試的挑選與執行。
- `測試假綠形態`:相關。F1 的現有測試只走 `@Test` 那條路,`@Suite` 的大括號寫法沒被執行到。
- `lumos-cli-lifecycle`:不影響。沒動 re-inject。
- `測試執行器`:沒動執行器本體,只多兩支測試分檔並改幾句字樣斷言。
- `loop-convergence-recording`:不影響。diff 只追加帳本與判定檔,沒動記帳程式。
- 超出上限只列名的節點沒有逐篇打開。

最嚴重等級 major,blocking 1 條。
