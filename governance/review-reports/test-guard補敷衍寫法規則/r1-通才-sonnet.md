severity: major

整份讀完。四條規則的方向對得上使用者要擋的東西。我用 importlib 載入 `scripts/lumos` 實跑 `_tg_functions` 和 `_tg_statements`,確認 `private` 分行寫時會落進 `annot`、`sig` 會以 `=runBlocking{` 開頭,和計劃的假設一致。依據來源我上網核對過,下面幾條是出處撐不住那句話的地方。

## G1 型錄統計數字改了,但把這些數字寫死的既有測試沒列進範圍
severity: major
blocking: 是

`scripts/test_lumos.py` 裡的 `_KT_STATS_LINES` 把〈統計〉每個數寫死:總列數 535、TEST 38、B 228、形狀類 428、規則包條數 228、hint 49、逐列查證 534、級的組合。`t_kt_catalog_stats_consistent` 用 `_kt_line_sub` 把這些數各加 1 當改壞版本,要求型錄自檢抓得到。

計劃範圍 3 把型錄統計改成 539、TEST 42、227、hint 48,卻沒有要求改這張表。照字面實作後:
- `_kt_line_sub` 找不到舊數字就原樣不動。
- 改壞版本等於沒改壞,自檢沒多報,測試轉紅。
- 推送前全套閘和 CI 都會紅,而且驗收條款 S10 只指 `t_tq_catalog_rows_wired`,不會提前發現。

建議改法:範圍 3 明列「同步改 `scripts/test_lumos.py` 的 `_KT_STATS_LINES`」,S10 加「`t_kt_catalog_stats_consistent` 仍綠」。

引句:「總列數 535→539、TEST 38→42、逐列查證 534→538」

## G2 `tq/not-run` 的候選身分沒有定義
severity: major
blocking: 是

〈用詞〉說四條新規則的身分一律是 `k + \x00 + 那一句的原文比對文字`。但 `tq/not-run` 是整支函式的性質:
- 判法①(`private`)沒有「那一句」。
- 判法②只有最後一句。
- 同一支函式可以同時中①和②,兩筆同規則的候選。

照字面實作會發生兩種情況:
- 身分取 `k` 或空字串,①和②指紋相同。放行其中一個會把另一個一起放行。
- 或者實作者各自發明身分,放行指紋沒有契約可驗。

S8 只驗「放行其中一筆後其他規則照判」,不驗同一規則兩條判法。

建議改法:寫明①的身分是 `k\x00private`、②的身分是 `k\x00` 加那句原文,並補一列預期值:同時 `private` 又回傳 AssertJ 鏈時,兩筆各自可放行。

引句:「四條新規則的身分一律是 `k + \x00 + 那一句的原文比對文字`」

## G3 使用者看到的訊息只有 `not-run` 一條有寫死,反身性的放行提示沒有任何條款或測試約束
severity: minor
blocking: 否

範圍 1 只說「`_TG_WHY` 補四條的說明與修法」。〈用詞〉表只給了 `tq/not-run` 的說明句,沒給修法。`dangling-assert`、`self-compare`、`mock-echo` 的說明和修法都沒有。

〈實務隱患〉說反身性測試 `assertEquals(a, a)` 要靠擋下訊息告訴人用 `lint-waive` 放行,才不會讓 AI 把它改寫成同形狀繞過。但這個要求沒進任何驗收條款。S8 只驗「帶 `_TG_WHY` 的說明與修法」,沒驗反身性那句有沒有寫進去。

實作者可以寫一句「斷言比自己,永遠綠」就過關。人和 AI 讀訊息都不知道合法的反身性測試該怎麼辦,使用者看到的訊息缺這一句,正是會讓人改走 lint-waive 麻木的地方。

建議改法:`self-compare` 的修法寫死「驗 `equals` 自反性等合理場景用 `lint-waive` 附理由放行」,S8 或 S2 加一個斷言去比對這個字樣。其餘三條各給一句修法。

引句:「判法①照列,用 `lint-waive` 附理由放行(擋下訊息寫明),不為它開例外」

## G4 標準文件的「抓什麼」那一條沒同步
severity: minor
blocking: 否

file: `skills/lumos-project-notes/commands/test-quality-standard.md:38`:〈推送前的防竄改檢查〉的「抓什麼」那條,逐項列舉 test-guard 會抓的事,內容停在跳過標記、測試被刪、斷言變弱、預期值被改。

範圍 2 只同步「抓不到」那一句,範圍 4 只在 `03-寫回圖譜.md` 加一句。上線後,AI 讀的標準文件仍然說 test-guard 不抓這四種寫法。

我查了 `t_tq_guard_cli_contract` 的內容,它只釘 `_TG_LIMITS`(「抓不到」)和標準文件一致,沒有任何測試守「抓什麼」。這一處不補就不會有東西提醒。

建議改法:範圍 2 把「抓什麼」那條也列進同步項。

引句:「`_TG_LIMITS` 與 `skills/lumos-project-notes/commands/test-quality-standard.md`「抓不到」那一句同步改寫」

## G5 `mock-echo` 的表沒定義重複 stub 和斷言先於 stub 的情況
severity: minor
blocking: 否

判法是「建 `{呼叫: 值}` 表、查表」,沒說兩件事:
1. 同一支函式裡對同一個呼叫 stub 兩次、值不同(`every { repo.load(1) } returns a` 之後又 `returns b`),表裡留哪一個。留第一個會漏報第二個的回聲。留最後一個會漏報兩次 stub 之間的回聲。
2. 表不分斷言和 stub 的先後。先對真實或 fake 的 `repo.load(1)` 斷言,再 stub 成同值,也會被判成回聲。

兩者都不是大宗,但「照字面實作」的行為不明。〈天花板〉沒提這兩點。

建議改法:寫「同呼叫多次 stub 取最後一個,只比對出現在斷言之前的 stub」,補兩列預期值。

引句:「建 `{呼叫: 值}` 表,一支函式最多 `_TG_MAX_STMTS` 筆」

## G6 〈依據來源〉有幾列的出處撐不住那句話
severity: minor
blocking: 否

我逐列上網核對:
- **S2970 網址失效。** `rules.sonarsource.com/java/tag/tests/RSPEC-2970` 現在 301 轉到泛用規則總覽頁,點進去看不到 S2970 的內容。同一列的 assertk-lint `UnusedAssertkAssertion` 根本沒給網址。
- **JUnit 規格那句沒引 JUnit。** 「JUnit 測試方法不能有回傳值、不能 private」這句,出處欄只寫了 detekt-junit-rules 的 GitHub 頁。JUnit 5 文件 `docs.junit.org/current/writing-tests/test-classes-and-methods.html` 明寫「must not be private」和「must not return a value」,但計劃沒引它。
  - detekt-junit-rules 的 README 不提 `TestFunctionsShouldReturnUnit`。
  - 該規則的原始碼讀 `bindingContext`、沒有型別資訊就提早回傳,所以「要型別資訊」成立,但出處指的是 README,不是原始碼。
- **Error Prone SelfAssertion 的描述不精確。** 它只管 Truth 的 `assertThat(x).isEqualTo(x)`(同一個實例),不涵蓋 `assertEquals(x, x)`。「只比兩引數相同」讀起來像泛指所有斷言庫。
- **前兩列撐的是既有規則。** arXiv 2410.10628 的數字(Unknown Test 47.04%、Empty Test 37.33%)我核對過,與 GPT-3.5 類別層級相符。arXiv 2305.00418 的 21.2% 和 18.2% 在表 5 的 StarCoder 列,欄位對應 Unknown Test 和 Exception Handling,也相符。但這兩列撐的是 `tq/no-assertion` 與 `tq/catch-no-fail`,四條新規則沒有一列是「AI 常犯這種寫法」的實證。新規則的上線命中量基線是 0。

建議改法:修 S2970 網址、補 JUnit 官方頁、SelfAssertion 改寫成「只比 Truth 的同一實例」,前兩列註明撐的是既有規則。

引句:「| 斷言開頭沒接判斷 | SonarJava S2970;assertk-lint UnusedAssertkAssertion | https://rules.sonarsource.com/java/tag/tests/RSPEC-2970 |」

## G7 RETIRE-IF 的零命中條件跟基線打架,命中數也沒說去哪讀
severity: minor
blocking: 否

〈依據來源〉說實驗專案 58 支測試四條規則 0 命中。RETIRE-IF 又說連續 12 週四條合計零命中就評估拿掉。如果上線後仍是 0,這個條件會在 12 週時照寫法觸發。

另外「新增告警帳」是每個 repo 各自一份,計劃沒說讀哪個 repo 的帳。REVISIT 的「抽 20 筆放行」同樣沒指到哪裡抽。工具鏈 repo 自己的 Kotlin 測試很少,讀本 repo 的帳會讀到 0。

建議改法:零命中那條補「需先有 N 個消費專案接上」,並寫明命中與放行筆數的來源是哪幾個專案的帳。

引句:「或連續 12 週四條合計零命中——評估拿掉」

## G8 本體改過的舊測試會被算到新作者頭上
severity: minor
blocking: 否

`_tg_fn_cands` 對本體有變的測試,不只新寫的,每次都重判四條新規則,而且只看推送版。分岔點那一版如果本來就有 `private` 或 `assertThat(result)` 懸著,別人只是改了這支測試的另一行,也會被擋。

既有的 `tq/no-assertion` 也是這個行為,所以不算新退步。但新規則的舊債範圍更大,這是最容易讓人改走 lint-waive 麻木的路徑。S5 只驗「完全沒碰」那一種,沒有「碰了但問題是舊的」的預期值。

建議改法:要嘛決定「同身分的候選在分岔點版也有就不列」並補條款,要嘛在〈天花板〉承認並附回頭條件。

引句:「`_tg_fn_cands` 對新寫或改過的測試呼叫它,其餘(斷言變弱、預期值被改、逾時調大)照舊比改動前後」

最嚴重 severity:major;blocking 共 2 條
