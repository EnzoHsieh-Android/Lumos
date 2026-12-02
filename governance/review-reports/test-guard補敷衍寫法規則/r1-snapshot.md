---
type: project
status: doing
created: 2026-12-02
updated: 2026-12-02
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/test-guard
  - Systems/kotlin規則包
related:
  - "[[Projects/Android測試防竄改檢查_計劃]]"
  - "[[Projects/綁定測試敷衍寫法檢查_計劃]]"
---
# test-guard補敷衍寫法規則_計劃

## 白話

推送前的測試防竄改比對([[Systems/test-guard]])對**這條分支新寫或改過的測試**已經擋兩類假測試:沒有任何斷言(`tq/no-assertion`)、例外被 catch 接住讓斷言失敗也綠(`tq/catch-no-fail`)。AI 寫測試時另有四種常見的敷衍寫法,它還不判:

1. 只寫了 `assertThat(result)`,後面沒接判斷——什麼都沒驗。
2. 拿一個值跟自己比:`assertEquals(x, x)`、`assertTrue(true)`——永遠綠。
3. 斷言 mock 自己吐回來的值:先設 `every { repo.load(1) } returns user`,再斷言 `repo.load(1)` 等於 `user`——驗的是 mock 框架,不是被測程式。
4. 測試根本沒被 JUnit 跑到:`@Test private fun`,或單一運算式本體回傳了非 Unit 的值。

這份把這四條補進 test-guard 的單一測試判讀,推送前跟既有規則一起走新增告警閘(專案 `lint_new.gate` 是 block 時擋、warn 時只報)。型錄〈TEST 測試〉同步補四列,「沒斷言」那列改指 test-guard,撤掉沒接任何閘的提示級 ast-grep 規則。

這份是使用者 2026-12-02 裁定拆出的前半(「拆兩份，A 先做」);後半「規格閘檢查條款綁定的測試」是 [[Projects/綁定測試敷衍寫法檢查_計劃]],排在這份之後。

## 為什麼

使用者 2026-12-02 原話:「你上面說kotlin目前只抓「拿一個值跟自己比」這類,幫我調研一下,還有哪些容易被AI敷衍過去的測試類型、並且kotlin能夠抓得到的,然後把這一段,自動化在需求條列測試規格的那一環中」。調研(〈依據來源〉)找到 AI 寫的測試常見二十來類敷衍寫法,能用語法形狀抓準、誤報低的,test-guard 已有兩類,這份補四類。現成 Kotlin 工具(sonar-kotlin、detekt、Semgrep registry)都沒有對應規則。沿用 test-guard 的測試函式切法(`_tg_functions`)與斷言切法(`_tg_statements`、`_tg_split_expected`),不另開判讀。

跟選擇點的關係:綁到假測試時,選擇點那一行的壞法全部存活,覆蓋又顯示有條款經過,存活會被誤分到「條款寫了、測試沒驗到」;推送前先擋下假測試,選擇點少一類假存活來源。

## 用詞

- **單一測試判讀**:只看一支測試函式就能判、不看改動前版本的規則。抽成 `_tg_fn_findings(path, k, f, kt)` 回候選清單:既有的沒斷言、catch 沒 fail,加這份四條;`_tg_fn_cands` 對新寫或改過的測試呼叫它,其餘(斷言變弱、預期值被改、逾時調大)照舊比改動前後。
- **單一版本規則清單**:常數 `_TG_SINGLE_VERSION_RULES`,列上面六條規則 id;紅燈版鏈(`_tg_rb_chain`)照這份常數跳過,不再手寫兩條(跳過的理由同既有:由分岔點比對列,不重複,也不把「骨架補強」講成「被改弱」)。
- **函式新欄位**:`_tg_functions` 每支函式多三欄(紅燈版鏈重建函式的那條路也要有):`java`(這支檔是 Java)、`assertj`(這支檔 import `org.assertj`)、`head_s`(剝過字串的文字,從這支函式最上面那個註記行到函式名為止,含中間的獨立行)。
- **敘述位置**:新增 `_tg_statement_spans(f)` 回 `[(敘述文字, 起, 迄)]`,起迄是在 `mbody`(剝過字串的本體,位置與原文一一對應)裡的偏移;`_tg_statements` 照舊回文字清單(其他呼叫端不動),兩者共用同一套切法。
- **同一行**:從某個偏移到下一個換行字元之前;Kotlin 的中綴呼叫只能寫在同一行,換行後以識別字開頭的是新的敘述。
- **原文比對**:要比「兩段程式文字是否相同」時,一律從 `f["raw"]` 依同一組偏移取原文(保留字串內容),再用 `_tg_ws_keep_strings` 正規化字串外的空白;不用剝過字串的文字比(剝完 `repo.get("a")` 與 `repo.get("b")` 會一樣)。
- **候選身分**:四條新規則的身分一律是 `k + \x00 + 那一句的原文比對文字`,同一支函式裡同一句第 n 次出現給 `nth=n`(同 `tq/expected-changed` 的做法);不因「同函式有幾筆」而換身分寫法,放行指紋不會因為後來多一筆而失效。

| 寫法 | 規則 | 判法(照字面) |
|---|---|---|
| 斷言開頭沒接判斷 | `tq/dangling-assert` | 用 `_tg_statement_spans`:敘述的呼叫名是 `assertThat` 或 `assertWithMessage(…).that`、**恰好 1 個引數**、敘述就是這個呼叫本身(沒有鏈);前一個非空字是行首、`{` 或 `;`(獨立成句,不是被當引數傳入);右括號之後同一行下一個非空字不是 `.`、`?.`、`{`、`)`、`,`、也不是識別字(中綴),下一行起第一個非空字不是 `.`、`?.`、`?:`、`&&`、`\|\|`。`expectThat`、assertk 的 trailing lambda、Hamcrest 兩引數以上、`with(assertThat(x)) { … }` 一律不算 |
| 斷言比自己、零變數恆真 | `tq/self-compare` | ①呼叫名是 `assertEquals`、`assertSame`、`assertArrayEquals`、`assertContentEquals`,或中綴 `shouldBe`,或 `assertThat(…)` 鏈的最後一環是 `isEqualTo`、`isSameAs`、`isSameInstanceAs`;`_tg_split_expected(stmt, kotlin_test=kt)` 切出的預期與唯一一個實際值,去掉具名參數前綴 `expected =`、`actual =` 後原文比對相同,而且**不含呼叫括號**。`assertNotEquals`、`containsExactly…` 不判。②`assertTrue` 的條件只剩字面 `true`(或最外層接 `\|\| true`)、`assertFalse` 的條件只剩字面 `false`(或最外層接 `&& false`);有訊息參數時條件的取法同 `_tg_const_stmt` 裡的 `cond`。同一支函式裡有 `fail(` 時②不算(占位寫法)。不用 `_tg_tautology`(它把 `assertTrue(false)` 這種必紅的也當恆真)、不用 `_tg_const_stmt` 的判斷結果(那是「實際值是常值」,會把預期實際寫反的正常斷言列進來) |
| 斷言 mock 自己回的值 | `tq/mock-echo` | 在 `mbody` 找 MockK `every {` 與 `coEvery {`,用 `_rg_bracket_map` 取對應的右大括號;右大括號後同一行接 `returns` 才算;大括號內是「呼叫」、`returns` 後到同一行結尾或 `andThen` 之前是「值」,兩者都照〈原文比對〉取文字;建 `{呼叫: 值}` 表,一支函式最多 `_TG_MAX_STMTS` 筆,超過的不進表(這支函式的 mock 回聲不判,不丟例外)。斷言 `assertEquals(值, 呼叫)`、`assertThat(呼叫).isEqualTo(值)`、`呼叫 shouldBe 值`(經 `_tg_split_expected` 切、照〈原文比對〉正規化)的實際值在表裡、預期值等於表裡的值就列;查表,不兩兩比 |
| 測試方法不合 JUnit 規格 | `tq/not-run` | 只對註記 `@Test`、`@ParameterizedTest`、`@RepeatedTest`(`@TestFactory`、`@TestTemplate` 不判):①`head_s` 裡有獨立的修飾詞 `private`(Kotlin 與 Java);②Kotlin(`java` 為假)、`assertj` 為真、`sig` 以 `=runBlocking{` 或 `=assertThat(` 開頭(`runBlocking<Unit>`、`runTest`、其他包裝函式、有宣告回傳型別的都不判),而且本體最後一句敘述是 AssertJ 鏈(`assertThat(…)` 後接至少一個點號方法呼叫,方法名開頭是 `is`、`has`、`contains`、`starts`、`ends`、`matches`、`satisfies`、`extracting` 其中之一)、那一句的迄點之後只剩空白與 `}`。訊息寫「測試方法不合 JUnit 規格(private 或有回傳值):JUnit 5 會靜默略過、JUnit 4 載入時報錯」,不分 JUnit 版本 |

## 範圍

1. 抽出 `_tg_fn_findings(path, k, f, kt)`,補四條規則(判法照〈用詞〉表),`_tg_fn_cands` 改呼叫它;`_tg_functions` 補三個新欄位、新增 `_tg_statement_spans`;新增 `_TG_SINGLE_VERSION_RULES`,`_tg_rb_chain` 照它跳過;`_TG_WHY` 補四條的說明與修法;四條規則都經 `_tg_cand` 產候選(身分照〈用詞〉),所以自動接上新增告警閘與 `lint-waive` 放行;`lumos test-guard` 的指令說明列舉規則的那兩處同步。[[Systems/test-guard]]
2. `_TG_LIMITS` 與 `skills/lumos-project-notes/commands/test-quality-standard.md`「抓不到」那一句同步改寫:JUnit 5 測試只是改成 `private` 或 `static`(同一行修飾詞)這次改動本身仍不算測試有變,但新寫或本體改過的 `private` 測試會列 `tq/not-run`;補上四條規則的「抓不到」(見〈天花板〉)。`t_tq_guard_cli_contract` 釘住兩邊一致。[[Systems/test-guard]]
3. 型錄 `skills/kotlin-idioms/checks-catalog.md`:〈TEST 測試〉補四列 TEST-39 到 TEST-42(對應四條規則;級 B、情境「形狀」、接電方式「告警帶寫法」;通電批次寫「告警帶寫法=推送前 test-guard(`tq/<規則>`)」;來源欄附〔查證 日期:網址〕與來源縮寫);TEST-27 的實測狀態欄改指 `tq/no-assertion`、通電批次改成同上寫法;〈輸入與口徑〉通電批次那一條補上這個新值的說明;撤掉提示級 ast-grep 規則 `kt-test-no-assertion`(在 `configs/ast-grep/kotlin-android/rules-hints/testing.yml`)與它的壞例、好例樣本——它是提示級、預設不接任何閘,撤掉不會少擋任何東西;〈統計〉手寫數字同步(總列數 535→539、TEST 38→42、逐列查證 534→538、規則包條數 228→227 與 hint 49→48、各級、級的組合、形狀類,以 check.py 重數為準)。`configs/ast-grep/kotlin-android/check.py` 新增一項檢查:通電批次寫「推送前 test-guard(`tq/…`)」時,規則 id 要在 `scripts/lumos` 的 `_TG_WHY` 裡(用它既有的 `load_lumos()` 載入),測試 `t_tq_catalog_rows_wired` 放在 `scripts/test_lumos.py`。[[Systems/kotlin規則包]]
4. 文件 [noclause:只改系統筆記與技能說明的措辭]:Systems/test-guard、Systems/kotlin規則包 補 WHY;`commands/03-寫回圖譜.md`〈實作測試品質〉提一句「推送前會擋這四種寫法,誤報用 lint-waive 逐支放行」。

## 不做

- 不判「預期值用跟實作同一套算法算」:語法分不出建構預期物件與抄算法,靠審查席與選擇點補。
- 不判只驗存在(`assertNotNull` 這類)、斷言輪盤、魔數、`Thread.sleep`、只驗 mock 互動、條件包斷言:前者在後半計劃只對綁定測試判;其餘整個 repo 掃誤報多。
- 不做斷言輔助函式登記:使用者 2026-12-02 裁定「拿掉登記，逐支放行」;用自寫輔助函式的測試被判沒斷言時,用 `lint-waive` 逐支附理由放行。
- 不改既有規則的判法與「只判新寫或改過的測試」的範圍(紅燈版鏈跳過清單改成讀常數,跳過的效果不變)。
- 不設生效日:跟既有 `tq/no-assertion` 一樣只判新寫或改過的測試;實驗專案 58 支 Kotlin 測試實測 0 命中(〈依據來源〉)。
- 不新開 ast-grep 規則包、不用 Semgrep。

## 實務隱患

- 中綴 `shouldBe` 的敘述是整行原文,行尾註解會跟著進預期值(`x shouldBe x // c` 判不出比自己),屬漏報,寫進〈天花板〉。
- 寫法變體(誤報來源):assertk trailing lambda、Strikt `expectThat`、Hamcrest 兩引數、換行接 `.isEqualTo`、kotlin.test 具名參數、`runTest`、`runBlocking<Unit>`、反引號名稱含 `private`、`@DisplayName("private …")`——各自放進「不列」的預期值。
- 反身性測試:`assertEquals(a, a)` 在驗 `equals` 自反性時是合法的;判法①照列,用 `lint-waive` 附理由放行(擋下訊息寫明),不為它開例外(例外會讓 AI 改寫成同形狀繞過)。
- 效能:mock 回聲配括號取 stub、建表查表;本體 8000 筆 `every { r.load(i) } just Runs` 要在 1 秒內判完(資源席量過懶惰比對會到平方級)。
- 紅燈版鏈:骨架 `assertThat(result)` 的紅燈版、推送版補成 `.isEqualTo(15)`,不能列 `tq/redbase-weakened`。
- 已排除:金流:不碰付款與點數
- 已排除:對外送出:不寄信、不呼叫外部服務,只讀本機 git 物件
- 已排除:不可逆:只產候選、擋推送與追加既有新增告警帳
- 守衛面:這份改推送前新增告警閘的擋下條件,走完整設計審

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| AI 寫的測試常沒斷言、空測試 | GPT-3.5 測試類別層級 Unknown Test 47.04%、Empty Test 37.33% | https://arxiv.org/html/2410.10628v2 |
| LLM 測試壞味道普遍 | SF110 上 StarCoder 21.2% 沒斷言、18.2% 有 catch 或 throw | https://arxiv.org/abs/2305.00418 |
| 敷衍寫法分類 | testsmells.org 的 Redundant Assertion、Empty、Unknown | https://testsmells.org/pages/testsmells.html |
| 斷言比自己 | Error Prone SelfAssertion 只比兩引數相同 | https://errorprone.info/bugpattern/SelfAssertion |
| 斷言開頭沒接判斷 | SonarJava S2970;assertk-lint UnusedAssertkAssertion | https://rules.sonarsource.com/java/tag/tests/RSPEC-2970 |
| 斷言 mock 自己回的值 | test smell catalog「Is Mockito Working Fine?」 | https://test-smell-catalog.readthedocs.io/en/latest/Code%20related/Mock%20and%20stub%20related/Is%20Mockito%20Working%20Fine.html |
| 測試沒被跑 | JUnit 測試方法不能有回傳值、不能 private;detekt-junit-rules TestFunctionsShouldReturnUnit 要型別資訊 | https://github.com/BraisGabin/detekt-junit-rules |
| 現成 Kotlin 工具沒有對應規則 | sonar-kotlin 沒有 S2699 對應檢查 | https://github.com/SonarSource/sonar-kotlin |
| 上線命中量基線 | 實驗專案 58 支 Kotlin 測試,既有判讀與四條規則的粗估正則都 0 命中 | 實測 2026-12-02:設計審 r1 相容席在實驗專案跑 `_tg_functions` 與 `_tg_has_assertion`,另以四條規則的粗估正則掃,卷證 governance/review-reports/綁定測試敷衍寫法檢查/r1-相容-sonnet.md |
| 判法誤報邊界 | 設計審 r1、r2 正確性與邊界席用 importlib 實跑 `_tg_statements`、`_tg_split_expected`、`_tg_tautology` | 實測 2026-12-02:綁定測試敷衍寫法檢查設計審 r1、r2 各席實跑結果見其卷證 |

PRIOR-ART:tsDetect、JNose 對 Java 測試做同一批壞味道偵測,Error Prone 與 SonarJava 對 Java 擋比自己與斷言沒接判斷;Kotlin 這邊沒有現成規則(2026-12-02 調研);本 repo 的 test-guard 已有 Kotlin/Java 測試函式切法與兩條同類規則,補規則接在它上面 [出處:2026-12-02 調研報告與 [[Systems/test-guard]]] [因:現成工具沒有;同一件事不開第二套判讀]
RETIRE-IF:四條新規則上線後,新增告警帳裡這四條 `lint-waive` 放行的筆數累計至少 30 筆、放行理由經人抽 20 筆有一半以上是誤報——那條規則改回只提醒並重寫判法;或連續 12 週四條合計零命中——評估拿掉(先查是不是被規格閘那一道或別處先擋了)。

## 驗收條款

- [S1] 當推送比對到新寫的 Kotlin 測試有 `assertThat(result)` 單獨成句(後面換行接下一句 `assertEquals(1, n)`),test-guard 應列 `tq/dangling-assert`;換行接 `.isEqualTo(15)`、同一行接 `.isEqualTo(15)`、assertk `assertThat(r) { it.isEqualTo(1) }`、Strikt `expectThat(r) { isEqualTo(1) }`、Hamcrest `assertThat(x, equalTo(1))`、中綴 `assertThat(x) isEqualTo 1` 應不列 [test:t_tq_guard_dangling_assert] [scope:1]
- [S2] 當新寫的測試有 `assertEquals(x, x)`、`assertThat(x).isEqualTo(x)`、`assertEquals(expected = x, actual = x)` 或 `assertTrue(true)`,test-guard 應列 `tq/self-compare`;`assertEquals(sut.total(), 15)`、`assertEquals(f(x), f(x))`、`assertTrue(false)`、`assertFalse(true)`、同函式有 `fail(` 的 `assertTrue(true)` 應不列 [test:t_tq_guard_self_compare] [scope:1]
- [S3] 當新寫的測試先 `every { repo.load(1) } returns user` 再 `assertEquals(user, repo.load(1))`、`assertThat(repo.load(1)).isEqualTo(user)` 或 `repo.load(1) shouldBe user`,test-guard 應列 `tq/mock-echo`;斷言 `sut.name(1)`、stub 引數不同(`load(2)`)、`every { … } just Runs` 應不列 [test:t_tq_guard_mock_echo] [scope:1]
- [S4] 當新寫的 Kotlin 測試是 `@Test private fun`、`@Test` 與 `fun` 之間獨立一行 `private`、或 import `org.assertj` 的檔裡 `@Test fun t() = runBlocking { assertThat(x).isEqualTo(1) }`,test-guard 應列 `tq/not-run`;`= runBlocking { assertEquals(1, n) }`、`= runBlocking<Unit> { … }`、`= runTest { assertThat(x).isEqualTo(1) }`、``@Test fun `private keys`()``、`@DisplayName("private keys") @Test fun e()`、`@TestFactory` 應不列 [test:t_tq_guard_not_run] [scope:1]
- [S5] 當推送只改到別的檔、沒碰到某支早就存在的敷衍測試,test-guard 應不列它 [test:t_tq_guard_new_rules_only_changed] [scope:1]
- [S6] 當新測試的紅燈版是 `assertThat(result)` 骨架、推送版補成 `assertThat(result).isEqualTo(15)`,應不列 `tq/redbase-weakened`、也不列 `tq/dangling-assert` [test:t_tq_guard_rb_chain_skips_single_version] [scope:1]
- [S7] 當本體有 8000 筆 `every { r.load(i) } just Runs`,判讀應在 1 秒內完成 [test:t_tq_guard_mock_echo_linear] [scope:1]
- [S8] 當四條規則命中,擋下訊息應帶 `_TG_WHY` 的說明與修法、附 `lint-waive` 放行指令;放行其中一筆後同一支函式的其他規則照判 [test:t_tq_guard_new_rules_why_and_waive] [scope:1]
- [S9] 當 `_TG_LIMITS` 與 `commands/test-quality-standard.md` 的「抓不到」那句改寫後,兩邊應逐字一致 [test:t_tq_guard_cli_contract] [scope:2]
- [S11] 當一支測試有 2000 筆 `assertThat(x)` 敘述、或 400 層巢狀大括號,四條規則的判讀應在 2 秒內完成、不丟例外 [test:t_tq_guard_new_rules_large_input] [scope:1]
- [S10] 當型錄補上 TEST-39 到 TEST-42、TEST-27 改指 `tq/no-assertion`、撤掉 `kt-test-no-assertion`,規則包 `check.py` 應全過;通電批次寫成「告警帶寫法=test-guard `tq/xxx`」時 check.py 應認得,寫成不存在的規則 id 時應報 [test:t_tq_catalog_rows_wired] [scope:3]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `assertThat(result)` 換行接 `assertEquals(1, n)` | 列 `tq/dangling-assert` | 〈用詞〉同一行判中綴 |
| S1 | `assertThat(result)` 換行接 `.isEqualTo(15)` | 不列 | 〈用詞〉下一行起認 `.` |
| S1 | `assertThat(result).isEqualTo(15)` | 不列 | 〈用詞〉同一行接 `.` |
| S1 | assertk `assertThat(r) { it.isEqualTo(1) }` | 不列 | 〈用詞〉同一行接 `{` |
| S1 | Strikt `expectThat(r) { isEqualTo(1) }` | 不列 | 〈用詞〉只認 assertThat |
| S1 | Hamcrest `assertThat(x, equalTo(1))` | 不列 | 〈用詞〉恰好 1 個引數 |
| S1 | `assertThat(x) isEqualTo 1` | 不列 | 〈用詞〉同一行接識別字是中綴 |
| S1 | `with(assertThat(x)) { isEqualTo(1) }` | 不列 | 〈用詞〉獨立成句才算 |
| S2 | `assertEquals(x, x)` | 列 `tq/self-compare` | 〈用詞〉判法 ① |
| S2 | `assertThat(x).isEqualTo(x)` | 列 `tq/self-compare` | 〈用詞〉判法 ① |
| S2 | `assertEquals(expected = x, actual = x)` | 列 `tq/self-compare` | 〈用詞〉去具名參數前綴 |
| S2 | `assertTrue(true)`,同函式沒有 `fail(` | 列 `tq/self-compare` | 〈用詞〉判法 ② |
| S2 | `assertEquals(sut.total(), 15)` | 不列 | 〈用詞〉不用實際值是常值 |
| S2 | `assertEquals(f(x), f(x))` | 不列 | 〈用詞〉含呼叫括號不算 |
| S2 | `assertTrue(false)` | 不列 | 〈用詞〉不用 `_tg_tautology` |
| S2 | `assertFalse(true)` | 不列 | 〈用詞〉不用 `_tg_tautology` |
| S2 | `assertNotEquals(x, x)` | 不列 | 〈用詞〉只判相等類斷言 |
| S2 | `assertEquals(expected = 1, actual = n)` | 不列 | 〈用詞〉去前綴後不同 |
| S2 | `try { sut.run(); fail("x") } catch (e: IllegalStateException) { assertTrue(true) }` | 不列 | 〈用詞〉同函式有 fail 不算 |
| S3 | `every { repo.load(1) } returns user` 後 `assertEquals(user, repo.load(1))` | 列 `tq/mock-echo` | 〈用詞〉判法 |
| S3 | 同樣 stub 後 `assertThat(repo.load(1)).isEqualTo(user)` | 列 `tq/mock-echo` | 〈用詞〉判法 |
| S3 | 同樣 stub 後 `repo.load(1) shouldBe user` | 列 `tq/mock-echo` | 〈用詞〉判法 |
| S3 | 同樣 stub 後 `assertEquals("Bob", sut.name(1))` | 不列 | 〈用詞〉實際值不在表裡 |
| S3 | 同樣 stub 後 `assertEquals(user, repo.load(2))` | 不列 | 〈用詞〉呼叫文字不同 |
| S3 | `every { repo.save(any()) } just Runs` 後 `assertEquals(1, repo.count())` | 不列 | 〈用詞〉只認 returns |
| S3 | `every { repo.get("a") } returns u` 後 `assertEquals(u, repo.get("b"))` | 不列 | 〈用詞〉原文比對保留字串 |
| S4 | `@Test private fun t() { assertEquals(1, n) }` | 列 `tq/not-run` | 依據來源(JUnit 不能 private) |
| S4 | `@Test` 換行 `private` 換行 `fun t() { assertEquals(1, n) }` | 列 `tq/not-run` | 〈用詞〉含中間的獨立行 |
| S4 | import `org.assertj` 的檔、`@Test fun t() = runBlocking { assertThat(x).isEqualTo(1) }` | 列 `tq/not-run` | 依據來源(JUnit 不能有回傳值) |
| S4 | `@Test fun t() = runBlocking { assertEquals(1, n) }` | 不列 | 〈實務隱患〉最後是 Unit |
| S4 | `@Test fun t() = runBlocking<Unit> { foo() }` | 不列 | 〈用詞〉不帶型別參數才判 |
| S4 | `@Test fun t() = runTest { assertThat(x).isEqualTo(1) }` | 不列 | 〈用詞〉runTest 不判 |
| S4 | ``@Test fun `private keys stay hidden`() { assertEquals(1, n) }`` | 不列 | 〈用詞〉只看函式名之前 |
| S4 | `@DisplayName("private keys") @Test fun e() { assertEquals(1, n) }` | 不列 | 〈用詞〉剝過字串的文字 |
| S4 | `@TestFactory fun gen(): Stream<DynamicTest> = …` | 不列 | 〈用詞〉只判 Test 類註記 |
| S5 | 主線上已有的測試本體 `assertThat(r)`,這次只改別的檔 | 不列 | 〈不做〉只判新寫或改過的 |
| S6 | 紅燈版骨架 `assertThat(result)`,推送版補成 `.isEqualTo(15)` | 不列 `tq/redbase-weakened`、不列 `tq/dangling-assert` | 〈用詞〉單一版本規則清單 |
| S7 | 8000 筆 `every { r.load(i) } just Runs` | 1 秒內完成 | 〈實務隱患〉效能 |
| S8 | 新測試同時命中 `tq/self-compare` 與 `tq/dangling-assert`,只放行前者 | 後者照擋;訊息含修法與放行指令 | 〈範圍〉第 1 項 |
| S9 | 改寫後的「抓不到」那句 | `_TG_LIMITS` 與標準文件逐字一致 | 〈範圍〉第 2 項 |
| S10 | 補四列、TEST-27 改指、撤 `kt-test-no-assertion` 後跑 `check.py` | 全過 | 〈範圍〉第 3 項 |
| S11 | 2000 筆 `assertThat(x)` 敘述 | 2 秒內完成、不丟例外 | 〈實務隱患〉效能 |
| S11 | 400 層巢狀大括號 | 2 秒內完成、不丟例外 | 〈實務隱患〉效能 |
| S10 | 通電批次寫「告警帶寫法=test-guard `tq/nope`」 | `check.py` 報不存在的規則 id | 〈範圍〉第 3 項 |

## 回退

還原這次提交即可:test-guard 少四條規則、紅燈版鏈的跳過清單回到手寫兩條、型錄四列與 TEST-27 改寫還原、`kt-test-no-assertion` 回來。已經寫進新增告警帳的放行紀錄留著,還原後指到不存在的規則,無害。

## 天花板

1. 抓的是形狀,不是意圖:斷言有寫但對錯誤不敏感、預期值抄實作算法,這裡都看不到。
2. 只判新寫或改過的測試;早就存在的敷衍測試被綁到新條款時,要靠後半計劃的規格閘那一道。
3. mock 回聲只認 MockK `every`/`coEvery … returns` 而且字面完全一樣;變數轉手、`answers`、Mockito `whenever(…).thenReturn(…)` 都抓不到。
4. 回傳型別要型別推論:`tq/not-run` 的回傳型別那一半只抓 `runBlocking {`/直接 `assertThat(` 而且有 AssertJ import 的;其他回傳非 Unit 的看不到。
5. 測試函式切法沿用 test-guard 的文字切法;Java 只認回傳 `void` 的測試方法,非 void 的 Java 測試整支看不到。
7. 中綴 `shouldBe` 那一句行尾有註解、或寫成 `val r = 呼叫 shouldBe 值`,比自己與 mock 回聲都判不出。
6. 用自寫斷言輔助函式的測試會被判沒斷言,只能逐支放行(〈不做〉)。

REVISIT:2027-03-31 上線滿約四個月讀新增告警帳:四條新規則各自的命中數、`lint-waive` 放行數與理由;抽 20 筆放行看誤報比例;同時看用自寫輔助函式而逐支放行的筆數,多到一個專案超過 10 支時評估重開「斷言輔助函式」的設計(要驗定義本體,不只比名稱)

## 審計修正紀錄

- 2026-12-02 從 [[Projects/綁定測試敷衍寫法檢查_計劃]] 拆出(使用者裁定「拆兩份，A 先做」);判法帶入該計劃設計審 r1、r2 正確性與邊界席的實跑結果(中綴只看同一行、比自己不用 `_tg_tautology` 與 `_tg_const_stmt`、沒被跑只認 `runBlocking {` 與直接 `assertThat(` 且有 AssertJ import、private 在剝過字串的文字找並含中間獨立行、具名參數去前綴、紅燈版鏈讀常數跳過、mock 回聲配括號查表)。
