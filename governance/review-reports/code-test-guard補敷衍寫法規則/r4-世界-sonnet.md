severity: major

## W1 tq/not-run 判法②只認鏈第一環是 is/has/contains 等,`.as()`、`usingRecursiveComparison()` 等寫法的測試不會被抓
severity: major
blocking: 是

失敗場景:
- 輸入:AssertJ 檔裡寫 `@Test fun t() = runBlocking { assertThat(x).as("說明").isEqualTo(1) }`,或 `assertThat(x).usingRecursiveComparison().isEqualTo(y)`、`assertThat(list).doesNotContain(z)`、`allMatch { … }`。
- 我們的判法:程式只看 `chain[0][0].startswith(_TG_NR_CHAIN)`,也就是鏈第一環。`as`、`describedAs`、`withFailMessage`、`usingRecursiveComparison`、`doesNotContain`、`allMatch` 都不在前綴表裡,所以回 `out`,不列 `tq/not-run`。
- 規格:JUnit 使用手冊寫「test methods and lifecycle methods must not be `abstract` and must not return a value」。這幾種寫法的本體最後一句同樣回傳 AssertJ 斷言物件,測試一樣不會被執行。JUnit 5.13.0 起這類無效宣告會報 discovery issue。
- 結果:AssertJ 最常見的寫法 `.as("…")` 被整批漏掉。「抓不到」清單只寫「只認 `= runBlocking { … }` 或 `= assertThat(…)`」,沒提前綴白名單這個限制,使用者會以為已經涵蓋。
- 同族漏洞:最後一句不是 `assertThat(`,而是 `assertThatThrownBy { … }.isInstanceOf(…)`、`assertThatCode`、`assertThatExceptionOfType`、BDD 的 `then(x)`。這些回傳的也是斷言物件,但 `name != "assertThat"` 直接放掉。

來源:
- https://docs.junit.org/6.0.3/writing-tests/test-classes-and-methods.html
- https://docs.junit.org/5.13.1/release-notes/ (查到的是「Invalid @Test and @TestTemplate method declarations (for example, when return type is not void)」)
- AssertJ 各方法回傳型別我沒能逐字取到,Javadoc 頁抓取失敗,這部分是我對 AssertJ API 的既有了解:https://assertj.github.io/doc/

建議改法:
- 改成「鏈至少一環,而且本體最後一句以 `assertThat(`、`assertThatThrownBy`、`assertThatCode`、`assertThatExceptionOfType`、`then(` 開頭」。不要看第一環的名字。因為回傳型別是否為 Unit 只取決於最後一句有沒有以點號方法呼叫收尾。
- 或把前綴表補上 `as`、`describedAs`、`using`、`doesNot`、`all`、`any`、`none`、`withFailMessage`。
- 若維持現狀,就把這個限制寫進「抓不到」清單。

引句:「_TG_NR_CHAIN = ("is", "has", "contains", "starts", "ends", "matches", "satisfies", "extracting")」

## W2 tq/dangling-assert 要求「鏈是空的」,`assertThat(x).as("…")` 之後沒接判斷的情形不會被抓
severity: minor
blocking: 否

失敗場景:
- 輸入:獨立一句 `assertThat(x).as("應該相等")`,忘了接 `.isEqualTo(...)`。
- 我們的判法:`not chain` 為假,不列。
- 業界:SonarJava S2970「Assertions should be complete」要抓的就是斷言沒收尾。AssertJ 的 `as()`、`describedAs()` 只是設定描述,沒有任何判斷,所以這句和 `assertThat(x)` 一樣什麼都沒驗。
- 查證限制:我沒能取到 S2970 的 Java 規則全文(rules.sonarsource.com 重導向到首頁,GitHub 原始檔 404)。「S2970 把 `as()` 列入」是我依既有了解寫的,沒有逐字佐證,所以只列 minor。
- 已查到的旁證:Sonar 社群討論提到 `assertThatThrownBy` 因為 SONARJAVA-3454 被移出 S2970 範圍,但我們只認 `assertThat` 和 `assertWithMessage`,這部分沒有誤報風險。

來源:
- https://community.sonarsource.com/t/erroneous-reports-for-assertthatthrownby/27022
- https://rules.sonarsource.com/java/tag/assertj/RSPEC-2970(內容未能取得)

建議改法:鏈只有 `as`、`describedAs`、`withFailMessage`、`overridingErrorMessage` 這類「設定型」方法時,也算沒接判斷。或把這個限制寫進「抓不到」清單。

引句:「**恰好 1 個引數**、鏈是空的;敘述**獨立成句**」

## W3 tq/mock-echo 對 MockK 的 returnsMany、andThen、answers、returnsArgument 判不到
severity: minor
blocking: 否

失敗場景:
- 輸入:`every { m.f() } returns 1 andThen 2`,之後 `assertEquals(2, m.f())`。或 `every { m.f() } returnsMany listOf(a, b)`,之後 `assertEquals(a, m.f())`。
- 我們的判法:只取 `returns` 後到 `andThen` 前的第一個值。第二個值沒進表,`returnsMany` 的值帶 `Many` 前綴所以比不中。兩種都不列。
- 業界:MockK 文件的 Answers 表列出 `answers { }`、`returnsMany list`、`returnsArgument(n)`、`andThen value`、`andThenMany list`,都是 mock 自己決定回傳值。
- 這組判法的設計已經在「抓不到」寫了 `answers`、`returnsMany`,所以不算誤擋,只是 `andThen` 後面的值也漏了,清單沒明講。

來源:https://mockk.io/

建議改法:
- `andThen` 之後的值也收進同一個呼叫的 stub 表。
- `returnsMany listOf(a, b)` 拆成各元素後收進表。
- 在「抓不到」清單補一句 `andThen` 後的值不收。

引句:「`returnsMany` 取到的值帶著 `Many` 前綴,比不中任何斷言,不另外排除」

## W4 tq/not-run 的訊息「JUnit 5 會靜默略過」過時,5.13 起不是靜默
severity: minor
blocking: 否

失敗場景:
- 輸入:使用者看到 `tq/not-run` 訊息「JUnit 5 會靜默略過」,在 JUnit 5.13 以上的專案裡檢查建置輸出,看到的是 discovery issue 紀錄。
- 規格:JUnit 5.13.0 起引擎會把無效的 `@Test`、`@TestTemplate` 宣告(例如回傳型別不是 void)報成 discovery issue。預設只有嚴重度達 ERROR 才會中止,其餘記錄後略過。測試仍然不會執行,所以本條判斷方向正確,只是訊息的「靜默」不準。
- 範圍:private 的情形,使用手冊只寫「must not be private」。SonarJava S5810 仍描述為「JUnit5 ignores without any warning」,我只在搜尋摘要看到這句,沒取得全文。
- 另外 JUnit 4 的 private 或回傳非 void 確實在載入時報錯,這半句沒問題。

來源:
- https://docs.junit.org/5.13.1/release-notes/
- https://docs.junit.org/6.0.3/running-tests/discovery-issues.html
- https://docs.junit.org/6.0.3/writing-tests/test-classes-and-methods.html

建議改法:訊息改成「JUnit 5 不會執行(5.13 起會記一筆 discovery issue,舊版靜默略過)、JUnit 4 載入時報錯」。

引句:「JUnit 5 會靜默略過、JUnit 4 載入時報錯」

## 對照紀錄(不是發現)
- tq/self-compare 的 `equal`/`hashcode` 函式名例外:Sonar S5863 Java 版文件的例外確實是 equals/hashCode 的單元測試,所以我們沒少例外。Error Prone SelfAssertion 沒有程式層的例外,只能用 `@SuppressWarnings`,所以我們比它寬鬆,不會誤擋。
- Kotlin 單一運算式本體 `= runTest { … }` 在 JVM 上回 `TestResult`(Unit),`runBlocking<Unit>` 與有宣告回傳型別的也不判。這與判法的排除一致,沒有誤報。
- Truth、Hamcrest、kotlin.test 的斷言方法回傳 void/Unit,所以判法②限定 AssertJ 檔是對的。
- 沒有做實驗,也沒有建暫存目錄,所以不需要刪檔。
- 派工詞提到的派鏡頭鎖 `.warming` 沒有檢查,也沒刪。我只做了審查。

最嚴重 severity:major;blocking 共 1 條
