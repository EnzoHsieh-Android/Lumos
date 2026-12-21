# code-決定分類與等價證據與有值斷言 代碼審 r4 收貨紀錄

人裁加開的第 4 輪(標準級上限 3 輪;cap-decision extra-round 由 AI 代裁、待複核,跑滿回顧 cap-retro.json 已記)。修補鏡頭:修前 6120583759074e6d47c9729b7a9895501cd8691f → 修後 a3ca13cee4d3139be09b4d12ef0e515e7fe221ee;材料 r4-repair.patch(451 行)、r4-repair-binding.json、r3-behavior-cases.md。三席:正確性-sonnet、架構對齊-sonnet,另照「超過三輪每輪多派世界鏡頭」加世界-sonnet(可上網)。派工前修正關卡 r3 全部通過(r3-fixcheck.txt)、殺傷力配方重跑全 killed;暖過鏡頭,三席都說沒附到固定席節點。

## 收貨三道

- quote-check:三席各自的引句全錨(正確性 1、架構對齊 1、世界 4 句;世界席有一句引的是計劃筆記,也在修補差異裡)。
- refcheck:正確性 1、架構對齊 12、世界 1 處全對。
- 三份報告都已是正規化格式。`git status` 看過,repo 沒被審查席動過;三席臨時目錄已刪(架構對齊席自己刪了,另兩席由編排者用字面路徑刪)。
- 編號:正確性席 c1、架構對齊席 a1、世界席 w1–w4。

## 機械重現

| id | 做了什麼 | 結果 |
|---|---|---|
| c1 | `assertNotNull(r)` 加 `expect<List<Int>>(listOf(1)) { r.size }`、`expect(5, "m", { r.size })` | HIT:席位兩版各跑,修前修後都列(誤報);單層泛型 `expect<Int>` 修後已對。採信 |
| a1 | `_tg_present_other` 括號沒配上時 `continue`,同族退到預設值 | HIT 寫法不同;正確性席另把「跳過」改成「當成配到結尾」實跑,判讀結果跟原版相同(等價)。採信為一致性差異、沒有行為差 |
| w1 | Java `assertNotNull(r, () -> "要有值")`、`assertTrue(r != null, () -> "要有值")` | HIT:修前修後都不列(漏報)。計劃第 16 點寫「JUnit 5 的 Supplier<String> 訊息」指的是 Kotlin 呼叫 JUnit 5 時寫的 `{ … }`,Java 的 `() ->` 沒涵蓋。採信 |
| w2 | JUnit 4 串接或常數訊息、Hamcrest 三引數、AssertJ `as()` | HIT:修前修後都不列(漏報)。採信 |
| w3 | Spring `andExpect`、RestAssured、AssertJ BDD `then`、Kotest 光寫 should、`expect(5, block = { … })`、`@Test(expected=…)` 加 `assertNotNull` | HIT:修前修後都列(誤報)。採信 |
| w4 | tried `" a " → "a" → " a "` | HIT:修前修後都收。採信 |

## 歸因

- c1、w1–w4:有證據的原有漏查(席位兩版同一輸入結果相同)。
- a1:有證據的修復回歸(寫法是這輪新增),但正確性席的對照改壞證明沒有可見的行為差。

## 分組(依根因)

- 甲 有值判法認得的框架寫法不夠廣(c1、w1、w2、w3):同一類——判法只照 Kotlin 那幾種寫法認訊息與驗值呼叫,其他框架與 Java 寫法沒列。這是第 4 輪仍出現的同一族,但四條全是原有漏查、這輪修補判對的都判對(兩席各自確認 lambda 訊息、單層泛型、兩引數 expect 修好,效能線性:交錯 999 句 0.017 秒)。
- 乙 括號沒配上的處理跟鄰居不同(a1):沒有行為差。
- 丙 等價證據比對去空白(w4):原有設計(計劃第 9 點「去掉空白後相同」)。

## 先查世界

- 方向:對 — 第 3 輪跑滿回顧已查 Sonar S2699(https://community.sonarsource.com/t/extenability-of-s2699-tests-should-include-assertions/581)與 PMD(https://github.com/pmd/pmd/pull/4864):同類工具照已知斷言 API 的名字認,認不到的靠設定補或接受;本輪世界席另查 JUnit 5 Assertions(https://docs.junit.org/current/api/org.junit.jupiter.api/org/junit/jupiter/api/Assertions.html)、Hamcrest MatcherAssert(https://hamcrest.org/JavaHamcrest/javadoc/2.2/org/hamcrest/MatcherAssert.html)、Spring MockMvc expectations(https://docs.spring.io/spring-framework/reference/testing/mockmvc/hamcrest/expectations.html),列出的都是「再多認幾種寫法」,沒有指出判法形狀錯。
- 不再這一輪補寫法的理由:有值規則只提醒、不擋;每輪多認幾種寫法,下一輪審查席就會在相鄰框架找到下一種(第 1 到 4 輪各一次),照同類工具的做法改成「認得的寫法有上限、其餘寫進天花板、靠提醒帳回頭看」。

## 去向

| id | 席 | 等級 | 去向 |
|---|---|---|---|
| c1 | 正確性 | minor | 放行:修前就漏、只提醒不擋;巢狀泛型與三引數 expect 寫進計劃〈天花板〉,REVISIT 2027-03-31 翻提醒帳回頭補 |
| a1 | 架構對齊 | minor | 放行:正確性席的對照改壞證明跳過與退到預設值判讀結果相同,沒有行為差;括號沒配上的本體編譯不過 |
| w1 | 世界 | minor | 放行:修前就漏、只提醒不擋;Java 的 `() ->` 訊息寫進〈天花板〉,讓計劃講明只涵蓋 Kotlin 的 `{ … }` |
| w2 | 世界 | minor | 放行:修前就漏、只提醒不擋;JUnit 4 非常值訊息、Hamcrest 三引數、AssertJ as() 寫進〈天花板〉 |
| w3 | 世界 | minor | 放行:修前就誤報、只提醒不擋;Spring、RestAssured、BDD then、光寫 should、@Test(expected) 寫進〈天花板〉 |
| w4 | 世界 | minor | 放行:原有設計;等價只是建議、放行要人確認,只差空白的情形寫進〈天花板〉 |

這一輪沒有改程式與測試;計劃〈天花板〉多兩行列出上表放行的寫法、加一行 REVISIT(只是把放行的風險照實寫下,不改行為),在記帳前改好。
