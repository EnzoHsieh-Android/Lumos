severity: major

我載入 `scripts/lumos`,造 Kotlin 與 Java 測試原文實跑了 `_tg_functions` 和 `_tg_fn_findings`。`python3.14 scripts/test_lumos.py -k tq_guard` 508 支全過,`tq_catalog` 11 支過。四條規則多數照規格,效能也沒有平方級路徑:4MB 本體加 2000 筆斷言約 1.8 秒。`_spans`、`_nls` 兩個快取欄沒有被序列化或寫進紅燈版,也沒有呼叫端改過 `mbody`。既有 `tq/no-assertion`、`tq/catch-no-fail` 的候選身分沒變。缺的有兩處:一個條件在實作裡沒生效,一組條件測試守不住。

## C1 `import org.assertj.core.api.Assertions.*` 認不出來,tq/not-run 的「回傳斷言物件」那半整個不會報
severity: major
blocking: 是

規格(計劃〈用詞〉`assertj` 欄、S4 條款)明寫 `Assertions.assertThat` 或 `Assertions.*` 都算 AssertJ 檔。`_tg_assertj_file` 的正則卻讓 `[\w.]+` 先吃掉尾端的 `.`,後面的 `(?:\.\*)?` 因為接不上 `*` 就整段略過。結果 `*` 型 import 抓到的字串是 `org.assertj.core.api.Assertions.`(尾端有點),不在 `aj` 元組裡。

- 輸入:`import org.junit.Test` 加 `import org.assertj.core.api.Assertions.*`,測試寫成 `@Test fun a() = runBlocking { assertThat(x).isEqualTo(1) }`。
- 實際:`_tg_assertj_file` 回 False,findings 空。同樣的測試改用明確 import `Assertions.assertThat`,會報 `tq/not-run`。
- 應該:兩種 import 都報。
- Java 的 `import static ...Assertions.*;` 同樣回 False,不過回傳值那半本來就只判 Kotlin。
- 測試 `t_tq_guard_not_run` 只用 `Assertions.assertThat` 一種 import,所以 508 支全綠沒抓到。
- 重現:`m._tg_assertj_file(m._tg_strip("import org.assertj.core.api.Assertions.*\n"))` 回 False。
- 建議改法:正則改成 `([\w.]+?(?:\.\*)?)\s*;?$`,或先 `rstrip(".")` 再補判 `.*`。測試補 `Assertions.*` 的正例,以及「`Assertions.*` 加 Truth 明確 import」的反例。

引句:「    imps = re.findall(r"^[ \t]*import\s+(?:static\s+)?([\w.]+(?:\.\*)?)", stripped, re.M)」

## C2 self-compare ② 的 `|| true`、`&& false`、`assertFalse(false)` 分支,和 kotlin.test 三引數分支,測試全沒釘
severity: major
blocking: 是

規格 ② 與 `_TG_LIMITS` 明列 `assertTrue(… || true)`、`assertFalse(… && false)`、`assertFalse(false)`。實作的 `tail` 分支和「kotlin.test 三位置參數取前兩個」分支,在 `t_tq_guard_self_compare` 與計劃〈預期值表〉裡都沒有對應的案例。

- 測試的 yes 只有 `assertTrue(true)`,no 只有 `assertTrue(false)` 和 `assertFalse(true)`。
- 把 `("true", "|| true")` 的 tail 拿掉、或把 `&& false` 拿掉,所有 S2 檢查仍全綠。
- `kt=True` 的 `a[:2]` 路徑也沒有專屬案例:樣本檔都沒 import kotlin.test 或 `jupiter.api.Assertions`。
- 我手跑確認實作現在是對的(`assertTrue(x || true)`、`assertFalse(a && false)` 都會報),所以這是測試抓不住錯,不是現況錯。
- 建議:S2 補 yes:`assertTrue(x || true)`、`assertFalse(false)`、`assertFalse(x && false)`。補 no:`assertTrue(x || y)`。另補一組帶 `import kotlin.test.assertEquals` 的 `assertEquals(x, x, "m")`。

引句:「                lit, tail = ("true", "|| true") if name == "assertTrue" else ("false", "&& false")」

## C3 dangling-assert 在 lambda 箭頭之後的獨立斷言漏報
severity: minor
blocking: 否

`_TG_CONT_END` 含 `>`,依規格連 Kotlin 的 lambda 箭頭 `->` 也當續行。AI 常見的寫法會漏掉:

```kotlin
list.forEach { item ->
    assertThat(item)
}
```
- 前一行以 `->` 結尾,判成不是獨立成句,漏報。同樣被漏的還有 `val l: List<String>` 換行 `assertThat(l)`、前一句以 `?` 或 `++` 結尾,以及 `@Test fun c() = assertThat(f())` 單一運算式本體。
- 偏向漏報而不是誤報,規格也是這樣寫的。建議把這些列進 `_TG_LIMITS` 的「抓不到」,或前一行以 `->` 結尾時改判獨立。

引句:「_TG_CONT_END = "=,(.+-*/%><&|:?"」

## C4 self-compare 的兩個小誤報:`i++` 與 `a || b && false`
severity: minor
blocking: 否

- `assertEquals(i++, i++)` 兩邊原文相同又不含括號,被判成比自己。兩邊其實是有副作用的不同求值,應該不列。
- `assertFalse(a || b && false)` 因為字串以 `&& false` 結尾被列出。實際是 `a || (b && false)` 等於 `a`,並不恆假。規格寫的是「最外層」接 `&& false`,實作只比字串結尾,而且 `||true` 沒空格的寫法也比不中。
- 兩種都罕見,放行路徑現成。建議兩邊含 `++`、`--` 時不判,結尾比對加上括號深度為 0 且前面不是 `||` 的限制。

引句:「        if sides and sides[0] == sides[1] and _tg_no_call(sides[0]):」

最嚴重 severity:major;blocking 共 2 條
