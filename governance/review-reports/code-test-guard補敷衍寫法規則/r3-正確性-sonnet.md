severity: major

席名:正確性-sonnet(finding 字母 C)。我沒讀 r1、r2 的席報告。兩版都是從 git 取出 `scripts/lumos`,用 importlib 載入實跑。這份差異以 `scripts/lumos` 為主,沒有碰授權或對外 API,後端卡 be-api-compat、be-authz 都不適用。

## C1 斷言與鏈之間夾註解,合法的 `assertThat(x) // 註 \n .isEqualTo()` 被誤報成 tq/dangling-assert(原有漏查)
severity: major
blocking: 是
引句:「`_tg_call_parts` 拆出的呼叫名是 `assertThat` 或 `assertWithMessage(…).that`、**恰好 1 個引數**、鏈是空的」
引句:「out.append((_tg_ws_keep_strings(rb[m.start():k]), m.start(), k))」

- **根因**:`_tg_statement_spans` 用剝過註解的 `mbody` 找到鏈的終點,所以 span 含鏈。但敘述文字取自帶註解的原文 `rb`,再把空白壓成一行。`//` 之後的整段,包括 `.isEqualTo(1)`,在 `_tg_call_parts` 眼裡都是註解尾巴,鏈因此被判成空的。`/* */` 夾在中間也一樣。
- **失敗場景**:
  - 輸入:`assertThat(r)  // 排序後` 換行 `    .isEqualTo(1)`。
  - 預期:不列。這是完整的合法斷言。
  - 修前(`5545b356`)與修後(`cf21536a`)的結果都是 `['tq/dangling-assert']`。
  - 對照組:不夾註解的版本,和夾在鏈環之間的版本(`.isNotNull() // ok` 換行 `.isEqualTo(1)`),兩版都是 `[]`。
  - 連帶影響:同樣的寫法,`assertThat(x) // same` 換行 `.isEqualTo(x)` 該列的 tq/self-compare 也漏掉了。
- **後果**:新增告警閘會擋下合法的 Kotlin 或 Java 測試,只能靠 `lint-waive` 放行。
- **建議做法**:鏈與引數都改從 `mbody` 取字再拆。
- **歸因:有證據的原有漏查。** 命令:`h.py` 載入兩版,對 `src([fn("c1","assertThat(r)  // 排序後","    .isEqualTo(1)")], IMP)` 各跑一次 `_tg_functions` 加 `_tg_fn_findings`(`t13.py`)。兩版結果相同,所以不是修復造成的回歸。

## C2 `if (…) {`、`for (…) {` 之後的第一句斷言被當成不獨立,漏報 tq/dangling-assert
severity: minor
blocking: 否
引句:「不以 `if`、`for`、`while` 開頭;前一行以 lambda 箭頭 `->` 結尾時算獨立成句」

- **失敗場景**:`if (x) {` 換行 `assertThat(r)` 換行 `}`,兩版都不列。
- **同類**:前一行以 `?` 結尾,例如 `val l: Int?`,也漏報。
- **性質**:屬於規格字面的取捨,只漏不誤。`if (x)` 後的單句在語意上仍是 dangling,所以這是 FN。
- **歸因:有證據的原有漏查。** 兩版結果相同(`t4.py` 的 d3 與 d21)。

## 三問的回答

**① 原問題的修復效果(兩處都有證據)**
- 長條件 `assertFalse((a || … 30000 個 || b) && false)`:
  - 預期:列 tq/self-compare,而且不是平方級。
  - 修前 5.07 秒,修後 0.35 秒,100000 個 `||` 為 1.16 秒。
  - 兩版結果都是 `['tq/self-compare']`。
- 字串裡的 `++`:
  - 輸入:`assertEquals("C++", "C++")`。
  - 預期:列 tq/self-compare。
  - 修前 `[]`,修後 `['tq/self-compare']`。
  - 連帶的 `assertEquals("a--b", "a--b")` 也是修前 `[]`、修後列。
  - `assertEquals(i++, i++)` 兩版都不列,副作用的排除還在。

**② 修補處的正常、錯誤與相鄰呼叫路徑**
- 正常路徑:
  - `assertFalse((a || b) && false)` 兩版都列。
  - `f(a || b) && false` 與 `xs.any { it || y } && false` 也兩版都列。
  - `x || y && false` 與 `a || (b) && false` 兩版都不列。
  - `assertTrue(x || true)` 兩版都列。
- 修後多對的一例:`assertFalse("(" == s || y && false)`,修前 FP 列了,修後 `[]`。這是字串遮罩的效果。
- 修後反而多報的一例:`assertFalse(s == "x || y" && false)`,修前 `[]`,修後列。這是正確的,因為 `||` 在字串裡。
- 隨機差異比對 `_tg_const_cond`,6 萬組:兩版只在括號不平衡的雜訊輸入上不同(22 組),格式正常的寫法沒有差別。
- `_tg_value_end` 與 `_tg_mock_stubs` 隨機差異比對,4 萬組:修前有而修後沒有的 stub 共 0 筆。
- 修後多收的 stub 有三類:
  - 值的括號跨行(`m4`:兩邊都跨行時修前 `[]`,修後列 tq/mock-echo)。
  - 一行裡遇到多出來的 `}`(`m2`:`run { every {…} returns u }`,修前 `[]`,修後列)。
  - 雜訊輸入多收。
- 這些行為變化計劃沒寫明,但方向是補漏而不是新增誤報。
- 相鄰路徑:`_tg_flip_cond` 抽出後 `_tg_const_stmt` 與 self-compare 兩處行為沒變(已跑上面的 assertTrue、assertFalse 案例比對)。
- 子集測試:`python3.14 scripts/test_lumos.py -k tq_guard` 為 524 passed、0 failed,在 `cf21536a` 上跑。

**③ 新發現的同一案例修前修後**
- C1、C2 的修前結果與修後結果相同,所以都不是修復造成的回歸。
- 其餘 `t3` 到 `t6` 探針(mock-echo 15 例、dangling 24 例、not-run 15 例、`h.py` 載入兩版跑):
  - `private` 放在 `@Test` 的前一行不判(計劃天花板 11)。
  - 把既有測試只改成 `private`,不會被判成有變(`_TG_LIMITS` 已寫明)。
  - 兩者都是文件明載的限制,不列 finding。

**未驗範圍**
- 沒有跑 Java 專屬的 `_tg_functions` 樣本。
- 沒有跑 `check.py` 的 `tq_wiring_problems` 與型錄(TEST-39 到 TEST-42)接電。
- 沒有跑端到端的 git repo 新增告警閘,只直接呼叫 `_tg_fn_findings`。
- 單行超長輸入:`_tg_standalone` 在單行 4MB 加 2000 筆 `; assertThat(x)` 時耗時隨本體大小線性成長,6.5 秒對 `_tg_functions` 的 1.09 秒。但 `_tg_has_long_line` 會先擋超長行,實際走不到,所以不報。

最嚴重 severity:major;blocking 共 1 條
