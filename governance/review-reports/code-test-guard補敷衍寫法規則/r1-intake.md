# code-test-guard補敷衍寫法規則 代碼審 r1 收貨紀錄

兩席(正確性-sonnet、架構對齊-sonnet)從逐字稿存檔;report-normalize 已正規化、quote-check 全數錨定、refcheck 全對得上。共 6 條:C1–C4、A1、A2;major 2 條(C1、C2),其餘 minor。輪內有 major,全部折入、不放行。

## 機械重現(編排者)

| id | 重現 | 結果 |
|---|---|---|
| C1 | `_tg_assertj_file(_tg_strip("import org.assertj.core.api.Assertions.*\n"))` 回 False | HIT |
| C2 | 拿掉 `\|\| true` 或 `&& false` 的尾巴判斷,`-k tq_guard_self_compare` 照綠 | HIT |
| C3 | `list.forEach { item ->` 換行 `assertThat(item)`:前一行以 `>` 結尾被當續行 | HIT |
| C4 | `assertEquals(i++, i++)` 列成比自己;`assertFalse(a \|\| b && false)` 列成恆假 | HIT |
| A1 | `_tg_eq_sides` 自寫訊息位置判斷,與既有 `_tg_split_first_arg` 重複 | HIT(讀碼) |
| A2 | `_tg_statement_spans` 在 fn 上存 `_spans`、`_tg_line_of` 存 `_nls` | HIT(讀碼) |

refuted:無。

## 根因分組與處置(全折)

1. **import 判讀**(C1):正則改成非貪婪並吃掉結尾的 `;`,`Assertions.*` 認得出;補正例與「`Assertions.*` 加 Truth」反例。
2. **測試沒釘到的分支**(C2):補 `|| true`、`assertFalse(false)`、`&& false`、`assertTrue(x || y)` 反例,以及 kotlin.test 三參數 `assertEquals("a", "a", "m")`(照 JUnit 4 判法會把第一個字串當訊息,只有看 import 才列)。
3. **獨立成句的邊角**(C3):前一行以 lambda 箭頭 `->` 結尾算獨立成句;泛型 `>`、`++`、單一運算式本體 `= assertThat(…)` 寫進「抓不到」。
4. **恆真恆假與副作用**(C4):兩邊含 `++`/`--` 不判;`&& false` 另要求最外層沒有 `||`。原本想加的「尾巴在括號深度 0」改壞後不會紅——以它結尾就一定在最外層,拿掉。
5. **第二套做法**(A1、A2):assertEquals 這族改呼叫既有的 `_tg_split_first_arg` 判訊息與容差(順帶支援 JUnit 4 四參數);拿掉 fn 上的快取欄,`_tg_fn_cands` 切一次往下傳、換行位置在 `_tg_fn_findings` 記一次。

每處修補都改回原樣跑過對應測試,翻紅(C1、C2 兩處、C2 kotlin.test、C3、C4 兩處)。

## 先查世界

- PRIOR-ART:import 文法——Kotlin 的 import 是 `import 名稱(.* | as 別名)?`,Java 是 `import static? 名稱(.*)?;`;照這兩個文法收 `*` 與結尾分號。https://kotlinlang.org/docs/packages.html#imports ;https://docs.oracle.com/javase/specs/jls/se21/html/jls-7.html#jls-7.5
- PRIOR-ART:運算子優先序——Kotlin 的 `&&` 比 `||` 先結合,所以 `a || b && false` 是 `a || (b && false)`,不恆假;`|| true` 結尾時整個式子恆真。https://kotlinlang.org/docs/reference/grammar.html#disjunction
- PRIOR-ART:lambda 語法——參數列以 `->` 結束、之後是本體敘述,不是續行。https://kotlinlang.org/docs/lambdas.html#lambda-expression-syntax
- A1、A2 是專案內做法對齊,不查外部。
