severity: major

後端卡 be-api-compat 與 be-authz 兩題都不適用:這批改動只有推送閘的判讀,沒有對外 API 或端點。

兩版比對用 `git show <提交>:scripts/lumos` 取出修前(87d6989b)與修後(5545b356)兩份,以 importlib 載入,對同一份 Kotlin 測試原文跑 `_tg_functions` 加 `_tg_fn_findings`。`python3.14 scripts/test_lumos.py -k tq_guard` 結果是 521 passed、0 failed,但這些測試抓不到下面兩條。

## C1 `_tg_const_cond` 的括號深度計算是平方級,大條件式會卡住推送閘
severity: major
blocking: 是
歸因:有證據的修復回歸(這次修補新增的碼;修前同輸入線性)
引句:「return name == "assertTrue" or not any(c.startswith("||", i) and not _tg_depth(c, i) for i in range(m.start()))」
引句:「return sum(c[:pos].count(x) for x in "([{") - sum(c[:pos].count(x) for x in ")]}")」

- **場景**:`assertFalse((a || a || … || a) && false)`,括號裡有大量 `||`。每遇到一個 `||` 就從頭數一次括號深度,整體是平方級。
- **輸入 1(單行)**:`"(" + " || ".join(["a"]*n) + ") && false"` 放進 `assertFalse(...)`。
- **輸入 2(多行,每行 24 字、不觸發 2 萬字行限制)**:`assertFalse((` 換行,接 30000 行 `    a ||`,再接 `    b) && false)`,共 510KB。
- **預期**:合約 S11 要求耗時不超過 `_tg_functions` 的 3 倍(另有 0.5 秒下限),而且不卡住。
- **命令**:`from h import *; hits(B, s); hits(A, s)`(`h.py` 載入兩版;`t2.py` 單行、`t5.py` 多行)。

| 輸入 | 修前 | 修後 | `_tg_functions` 基準 |
|---|---|---|---|
| 單行 n=2000(10KB) | 0.01s | 0.03s | — |
| 單行 n=8000(40KB) | 0.04s | 0.38s | — |
| 單行 n=32000(160KB) | 0.15s | 5.57s | 0.05s |
| 多行 30000 行(510KB) | 0.35s | 5.22s | 0.11s |

- 四倍輸入換來約十五倍耗時,是平方級。外推到 S11 用的 4MB 本體要數十分鐘。
- 兩版都回 `['tq/self-compare']`,結果相同,只差耗時。
- S11 的測試用的是 `assertThat`,沒涵蓋 `assertFalse` 條件式,所以抓不到。
- 建議改成掃一遍、邊走邊記深度。

## C2 `++`/`--` 排除連字串裡的 `++`、`--` 也算,「比自己」漏判
severity: minor
blocking: 否
歸因:有證據的修復回歸(這次修補新增;修前會列)
引句:「if sides and sides[0] == sides[1] and _tg_no_call(sides[0]) and not re.search(r"\+\+|--", sides[0]):」

- **場景**:原文比對保留字串內容,所以字串字面值裡的 `++`、`--` 也被當成有副作用。
- **輸入**:`assertEquals("C++", "C++")` 與 `assertEquals("--help", "--help")`,放在 `@Test fun a1()`、`a2()`。
- **預期**:列 `tq/self-compare`,計劃表說兩邊相同且不含呼叫括號就列,只有 `i++` 這類有副作用的才不判。
- **修前**:兩個都列 `tq/self-compare`。
- **修後**:兩個都是 `[]`。三種 import(無、kotlin.test、JUnit5)下結果一致。
- **命令**:`t1.py` 的 a1、a2。
- **影響**:漏判一條真正的比自己,範圍窄,所以只算 minor。
- **建議**:先剝字串再判,或只在字串外找 `++`、`--`。

## 三問的回答

**① 原問題的修復效果,行為證據(修前 → 修後)**

| 案例 | 修前 | 修後 |
|---|---|---|
| `list.forEach { item ->` 換行 `assertThat(item)` | `[]` | 列 `tq/dangling-assert` |
| `assertFalse(a \|\| b && false)` | 列(誤報) | `[]` |
| `assertFalse(a \|\| b && c && false)` | 列(誤報) | `[]` |
| `assertEquals(i++, i++)` | 列(誤報) | `[]` |
| JUnit4 `assertEquals("m", x, x, 0.0)` | `[]`(漏判) | 列 |
| kotlin.test `assertEquals(1.0, 1.0, 0.1, "m")` | `[]`(漏判) | 列 |
| `import org.assertj.core.api.Assertions.*` | `assertj` 判成假 | 判成真 |

- 前五列由 `t1.py`、`t3.py` 重現,後兩列由 `t1.py`、`t4.py` 重現。
- `assertj` 這列的另一個輸入是 `import static …Assertions.*;`。
- 一併確認:Truth 與 AssertJ 並存時 `assertj` 仍為假,`assertThat as at` 這種改名 import 修後判成假。
- 這些修復都成立,屬於預期行為。

**② 修補處的正常、錯誤與相鄰呼叫路徑**
- 以下都維持修前的結果:`assertTrue(x || true)`、`assertFalse(x && false)`、`assertFalse((a || b) && false)`、`assertEquals(x, x, 0.0)`、`assertEquals(x, x, "m")`、具名 `message =`、具名 `absoluteTolerance =`、`assertEquals(f(x), f(x))`。
- 全部在 JUnit4、kotlin.test、JUnit5 三種 import 下各跑一次,與修前一致。
- 修補處不成立的只有 C1(效能)和 C2(字串內的 `++`、`--`)。
- `spans` 改成呼叫端往下傳的路徑:程式內搜尋確認 `_tg_fn_cands` 兩個呼叫端都沒有退化。`spans` 為空串列時用 `is None` 判斷,沒有誤判。
- 小觀察:`single=False` 且沒有 prev 時,`spans` 仍白算一次。結果不受影響,不報 finding。
- 修補把 `_tg_standalone` 的 `->` 改成「算獨立成句」。副作用是 `val r = foo { x ->` 換行 `assertThat(x)` 換行 `}`(lambda 的回傳值)現在也列。這是計劃明文規定的行為,屬判斷題,不報 finding。

**③ 新發現的同一案例,修前、修後各是什麼結果**
- C1:修前 0.15s / 0.35s,修後 5.57s / 5.22s,結果同為 `['tq/self-compare']`。修前也沒有 C1 的問題,所以確定是這次修補造成。
- C2:修前列、修後不列。

**未驗範圍**
- Java 檔的 `assertj` 欄位(只驗了 Kotlin 與 `import static`)。
- `tq/not-run` 和 `tq/mock-echo` 的完整路徑(修補沒碰到這兩條)。
- 計劃文字同步的內容細節。
- 型錄與 `check.py`。
- 沒有跑到不帶 `-k` 的全套測試。
- 原有鏡頭裡的「資料狀態五問」沒有逐題走完,只涵蓋空輸入與大輸入。

最嚴重 severity:major;blocking 共 1 條
