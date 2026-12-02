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
  - Systems/規格閘
related:
  - "[[Projects/Android測試防竄改檢查_計劃]]"
  - "[[Projects/條款回指範圍_計劃]]"
  - "[[Projects/條款綁測試算進度_計劃]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
---
# 綁定測試敷衍寫法檢查_計劃

## 白話

計劃的驗收條款用 `[test:測試名]` 綁一支測試,規格閘會跑它、要它在實作前紅、實作後綠。但「會紅會綠」擋不住一種測試:**看起來有,其實什麼都沒驗**——只寫了 `assertThat(x)` 沒接判斷、拿一個值跟自己比、斷言 mock 自己吐回來的值、或因為 Kotlin 寫法讓 JUnit 根本沒跑到它。

推送前的測試防竄改比對([[Systems/test-guard]])已經對**這條分支新寫或改過的測試**擋兩類:沒有任何斷言(`tq/no-assertion`)、例外被 catch 接住讓斷言失敗也綠(`tq/catch-no-fail`)。還缺兩塊:

1. **缺的寫法**:上面那四種,test-guard 都不判。
2. **缺的時間點**:把一支**早就存在、本來就沒斷言**的測試綁到新條款上,這條分支沒改那支測試,test-guard 看不到;規格閘也只看它會不會紅綠,條款就被當成驗過了。

這份做兩件事:test-guard 的單一測試判讀補四條規則(推送前跟既有規則一起走新增告警閘:專案 `lint_new.gate` 是 block 時擋、warn 時只報);規格閘在條款綁定那一步,把綁定的測試函式交給**同一支判讀**,不管那支測試這次有沒有改。

好比驗收單上每個項目都有人簽名。test-guard 檢查這次新簽的名字是不是空白;這份再補幾種假簽名的樣子,並在把某個簽名欄指派給新項目時,也檢查一次那個舊簽名。

## 為什麼

使用者 2026-12-02 原話:「你上面說kotlin目前只抓「拿一個值跟自己比」這類,幫我調研一下,還有哪些容易被AI敷衍過去的測試類型、並且kotlin能夠抓得到的,然後把這一段,自動化在需求條列測試規格的那一環中」。

調研(〈依據來源〉)找到 AI 寫的測試常見二十來類敷衍寫法,其中能在 Kotlin 用語法形狀抓準、誤報低的,test-guard 已有兩類;這份補另外四類。現成 Kotlin 工具(sonar-kotlin、detekt、Semgrep registry)都沒有「測試要有斷言」這類規則。不另開一套 ast-grep 規則包:test-guard 已有 Kotlin/Java 測試函式切法(`_tg_functions`)與斷言判讀(`_tg_has_assertion`、`_tg_statements`),同一件事兩套判讀會分家。

## 用詞

- **綁定測試**:計劃條款定義行 `[test:名]` 指到的測試;名稱對到測試檔用規格閘紅燈版現成那一套(`_platform_name_files`,經 `_redbase_find_one`),「Kotlin、Java 平台」照 `_redbase_row_reason` 的判法(平台 profile 的副檔名含 `.kt` 或 `.java`),再用 test-guard 的 `_tg_functions` 切出那支函式。不另寫檔案查找。
- **單一測試判讀**:test-guard 對一支測試函式回候選的那一段(現在是 `_tg_fn_cands` 裡「沒斷言」「catch 沒 fail」兩條;這份抽成一支不看改動前版本的判讀,新舊兩處共用)。
- **新計劃**:跟〈依據來源〉與範圍覆蓋同一套判法(`_plan_sources_is_new`),生效日 `_tq_bound_since()`,預設 2027-01-04,環境變數 `LUMOS_TQ_BOUND_SINCE` 可覆寫(寫法同 `_scope_cover_since`)。
- **斷言輔助函式**:專案自己寫、裡面呼叫斷言的函式(例如 `checkUserIsValid(u)`);在 `.lumos/config.json` 的 `test_quality.assert_helpers`(名稱正則字串清單)登記後,呼叫它算作有斷言。test-guard 推送前那一道與規格閘這一道讀同一個設定。

| 寫法 | 規則 | 現況 | 這份 |
|---|---|---|---|
| 沒有任何斷言(含空本體) | `tq/no-assertion` | test-guard 已擋(新寫或改過的) | 規格閘綁定測試也判 |
| 例外被接住、斷言失敗也綠 | `tq/catch-no-fail` | test-guard 已擋(新寫或改過的) | 規格閘綁定測試也判 |
| 斷言開頭沒接判斷:`assertThat(result)` 單獨成句 | `tq/dangling-assert`(新) | 沒有 | 兩處都判 |
| 斷言比自己:`assertEquals(x, x)`、`assertThat(x).isEqualTo(x)` | `tq/self-compare`(新) | `assertTrue(true)` 這種恆真只在「斷言變弱」比較改動前後時算 | 兩處都判(恆真也算) |
| 斷言 mock 自己回的值:`every { r.load(1) } returns u` 後 `assertEquals(u, r.load(1))` | `tq/mock-echo`(新) | 沒有 | 兩處都判 |
| 測試根本沒被跑:`@Test fun t() = runBlocking { … }` 沒寫 `: Unit`、`@Test private fun` | `tq/not-run`(新) | 沒有 | 兩處都判(只 Kotlin;Java 的 private 也算) |
| 綁定的測試被停用:test-guard 跳過標記認得的全部寫法(`@Ignore`、`@Disabled`、`@Enabled*`、`@SdkSuppress`、`@FlakyTest`、`@Config(minSdk/maxSdk)`、`assume*()`,含類別層級的跳過) | `tq/skip-added` | test-guard 只在這次新加時擋 | 規格閘綁定測試一律判 |

## 範圍

1. test-guard 單一測試判讀補四條規則:`tq/dangling-assert`、`tq/self-compare`、`tq/mock-echo`、`tq/not-run`;判讀抽成不看改動前版本的一支(`_tg_fn_findings`),推送前比對仍只判新寫或改過的測試,`_TG_WHY` 補說明與修法;`tq/not-run` 判 `private` 與回傳型別看宣告行原文與 `sig`(`annot` 已剝修飾詞);`_TG_LIMITS` 與 `commands/test-quality-standard.md`「抓不到」那句(JUnit 5 改成 private 不列)同步改寫;型錄〈TEST 測試〉補四列(TEST-39 到 TEST-42,來源欄附〔查證 日期:網址〕),〈統計〉手寫數字同步(check.py 的 stats_problems 會核)。[[Systems/test-guard]]
2. 規格閘多一道「綁定測試寫法」(插在 `_spec_gate_prepare` 之後、`--no-run` 提早收之前,`--no-run` 也跑:只讀靜態檔不跑測試;不分風險高低):對 Kotlin、Java 平台的綁定測試,找到測試函式(test-guard 的切法)、跑範圍 1 的判讀加「綁定測試被停用」;新計劃有命中 rc 1,舊計劃印 ⚠ 不擋;沒有 Kotlin/Java 綁定測試就印「—(沒有 Kotlin 或 Java 綁定測試,不適用)」。[[Systems/規格閘]]
3. 推送前(`spec-gate --push-check`)對兩種新計劃重查:這次改到的計劃檔本身,以及綁定測試所在檔這次被改到的進行中計劃;命中加進推送前的擋下清單,原因開頭 `[綁定測試寫法]`;`_spec_gate_push_bad_head` 與 `_spec_gate_push_bad_tail` 補這個標籤的標題與尾段(補斷言、`lint-waive` 或登記 `assert_helpers`,不講「把條款的測試做綠」)。[[Systems/規格閘]]
4. 誤報出口兩條:`.lumos/config.json` 的 `test_quality.assert_helpers` 登記斷言輔助函式(兩處共用);逐支逐條放行走既有 `lumos lint-waive`,指紋同 test-guard 候選(`_tg_cand`:函式級規則用函式鍵;跳過標記用「函式名 + 跳過」、類別層級用所在檔;同一函式裡同一規則的多筆以敘述文字區分,同 `tq/expected-changed`)、必附理由、記帳。[[Systems/test-guard]]
5. 判不了照實講:測試檔讀不了、括號配不平(test-guard 判 `tq/unparsable` 的同一套)、找不到綁定測試函式時,新計劃擋下並寫明原因,舊計劃印 ⚠;沒有 traceback。[[Systems/規格閘]]
6. 文件 [noclause:只改系統筆記、型錄與技能說明的措辭]:Systems/test-guard、Systems/規格閘 補 WHY;lumos-project-notes 寫測試那段與 kotlin-idioms 型錄說明同步。

## 不做

- 不判「預期值用跟實作同一套算法算」:語法分不出建構預期物件與抄算法,靠審查席與選擇點補(〈天花板〉1)。
- 不擋斷言輪盤(一個測試多個斷言沒訊息)與魔數:不是假測試,研究裡比例極高會淹沒其他告警。
- 不做提醒類(測試裡 `Thread.sleep`、只驗 mock 互動、斷言包在條件裡):誤報多,先不接(〈天花板〉的回頭條件)。
- 不新開 ast-grep 規則包、不用 Semgrep:沿用 test-guard 的切法與判讀,一件事一套判讀。
- 不改 test-guard 既有規則的判法與「只判新寫或改過的測試」的範圍;不改條款綁定、範圍覆蓋、選擇點的擋下判定。

## 實務隱患

- 斷言輔助函式誤報:專案自寫的 `checkXxx()` 會被判沒斷言;用 `assert_helpers` 登記,擋下訊息直接印登記寫法。
- 寫法變體:Kotest 中綴 `shouldBe`、Truth 連鎖、Turbine `awaitItem()`、Compose `assertIsDisplayed()`、JUnit4 `@Test(expected=…)` 都要算有斷言(test-guard 現有判法);`assertThat(x).apply { … }` 不算開頭沒接判斷。
- `runTest` 回傳 `TestResult`、JUnit 允許;只有 `runBlocking` 而且沒寫 `: Unit` 才算沒被跑。
- 新規則讓 test-guard 推送前那一道多擋:已經推上主線的舊測試不重判(只判新寫或改過的);改到舊測試時才會被新規則看到,擋下訊息照 test-guard 現有格式附放行指令。
- 效能:規格閘只對綁定測試所在檔切一次函式;同一支檔多支綁定測試共用一次切法。
- 已排除:金流:不碰付款與點數
- 已排除:對外送出:不寄信、不呼叫外部服務,只讀本機檔
- 已排除:不可逆:只印與擋推送,寫入只有治理帳追加一筆擋下事件
- 守衛面:這份就是改推送前比對與規格閘的擋下條件,走完整設計審

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| AI 寫的測試常沒斷言、空測試 | GPT-3.5 測試類別層級 Unknown Test 47.04%、Empty Test 37.33% | https://arxiv.org/html/2410.10628v2 |
| LLM 測試壞味道普遍、沒斷言與例外處理比例 | SF110 上 StarCoder 21.2% 沒斷言、18.2% 有 catch 或 throw | https://arxiv.org/abs/2305.00418 |
| agent 寫的測試多半沒判斷或弱判斷 | 80.2% 測試修補沒有判斷或只有弱判斷 | https://arxiv.org/html/2606.18168v1 |
| 敷衍寫法分類 | testsmells.org 的 Empty、Unknown、Redundant Assertion、Exception Handling、Ignored | https://testsmells.org/pages/testsmells.html |
| 斷言比自己 | Error Prone SelfAssertion | https://errorprone.info/bugpattern/SelfAssertion |
| 斷言開頭沒接判斷 | SonarJava S2970;assertk-lint UnusedAssertkAssertion | https://rules.sonarsource.com/java/tag/tests/RSPEC-2970 |
| 斷言 mock 自己回的值 | test smell catalog「Is Mockito Working Fine?」 | https://test-smell-catalog.readthedocs.io/en/latest/Code%20related/Mock%20and%20stub%20related/Is%20Mockito%20Working%20Fine.html |
| Kotlin 測試沒被跑 | JUnit 測試方法不能有回傳值、不能 private;detekt-junit-rules TestFunctionsShouldReturnUnit | https://github.com/BraisGabin/detekt-junit-rules |
| 現成 Kotlin 工具沒有「測試要有斷言」 | sonar-kotlin 沒有 S2699 對應檢查 | https://github.com/SonarSource/sonar-kotlin |
| 停用測試 | Android Lint IgnoreWithoutReason | https://googlesamples.github.io/android-custom-lint-rules/checks/IgnoreWithoutReason.md.html |

PRIOR-ART:tsDetect、JNose 對 Java 測試做同一批壞味道偵測,Error Prone 與 SonarJava 對 Java 擋沒斷言與比自己;Kotlin 這邊 sonar-kotlin、detekt、Semgrep registry 都沒有對應規則(2026-12-02 調研);本 repo 的 test-guard 已有 Kotlin/Java 測試函式切法與兩條同類規則,補規則接在它上面 [出處:2026-12-02 調研報告與 [[Systems/test-guard]]] [因:現成工具沒有;同一件事不開第二套判讀]
RETIRE-IF:上線後累計 3 個專案、至少 50 筆新四條規則與規格閘綁定測試的命中,其中被 `lint-waive` 放行的超過四成(誤報多過真報),或連續 8 週零命中——前者逐條檢討、改回只提醒,後者拿掉規格閘那一道(test-guard 的規則另看)。

## 驗收條款

- [S1] 當推送比對到一支新寫的 Kotlin 測試只有 `assertThat(result)` 單獨成句,test-guard 應列 `tq/dangling-assert`;寫成 `assertThat(result).isEqualTo(15)` 或 `assertThat(r).apply { isNotNull() }` 應不列 [test:t_tq_guard_dangling_assert] [scope:1]
- [S2] 當新寫的測試有 `assertEquals(x, x)`、`assertThat(x).isEqualTo(x)` 或 `assertTrue(true)`,test-guard 應列 `tq/self-compare`;`assertEquals(15, total(3, 5))` 應不列 [test:t_tq_guard_self_compare] [scope:1]
- [S3] 當新寫的測試先 `every { repo.load(1) } returns user` 再 `assertEquals(user, repo.load(1))`,test-guard 應列 `tq/mock-echo`;斷言的是被測物 `sut.name(1)` 應不列 [test:t_tq_guard_mock_echo] [scope:1]
- [S4] 當新寫的 Kotlin 測試是 `@Test fun t() = runBlocking { … }` 沒寫 `: Unit`、或 `@Test private fun`,test-guard 應列 `tq/not-run`;`= runTest { … }` 與 `: Unit = runBlocking { … }` 應不列 [test:t_tq_guard_not_run] [scope:1]
- [S5] 當推送只改到別的檔、沒碰到某支早就存在的敷衍測試,test-guard 應不列它(新規則只判新寫或改過的測試) [test:t_tq_guard_new_rules_only_changed] [scope:1]
- [S6] 當新計劃的條款綁一支早就存在、這條分支沒改、本體只有 `repo.load(1)` 的 Kotlin 測試,規格閘應 rc 1、印「綁定測試寫法: ✗」、原因指名那支測試、`tq/no-assertion` 與檔:行 [test:t_tq_bound_gate_no_assertion] [scope:2]
- [S7] 當綁定測試命中 S1 到 S4 任一條、`tq/catch-no-fail`,或標了 `@Ignore`/`@Disabled`,規格閘應各自報對應規則並擋 [test:t_tq_bound_gate_each_rule] [scope:2]
- [S8] 當綁定測試用 `assertEquals`、Kotest `shouldBe`、Truth 連鎖、Turbine `awaitItem()`、Compose `assertIsDisplayed()` 或 `@Test(expected = X::class)`,規格閘應不報 [test:t_tq_bound_gate_assertion_forms] [scope:2]
- [S9] 當同一支測試檔裡沒綁的測試函式有敷衍寫法,規格閘應不報(只判綁定的那幾支) [test:t_tq_bound_gate_only_bound] [scope:2]
- [S10] 當計劃不是新計劃(早於生效日)而綁定測試有命中,規格閘應印 ⚠、rc 不因此變 1 [test:t_tq_bound_gate_old_plan_warns] [scope:2]
- [S11] 當計劃沒有任何 Kotlin 或 Java 綁定測試,規格閘應印「—(沒有 Kotlin 或 Java 綁定測試,不適用)」 [test:t_tq_bound_gate_not_applicable] [scope:2]
- [S12] 當推送改到一份新計劃、或改到某份進行中新計劃的綁定測試所在檔,而那支測試有命中,推送前應擋、原因開頭 `[綁定測試寫法]`;只改到別的檔應不查 [test:t_tq_bound_push_check] [scope:3]
- [S13] 當 `.lumos/config.json` 的 `test_quality.assert_helpers` 登記 `^check[A-Z]` 而測試只呼叫 `checkUserIsValid(u)`,test-guard 與規格閘都應判有斷言 [test:t_tq_assert_helpers_shared] [scope:4]
- [S14] 當 `lint-waive` 放行了某支綁定測試的某條規則,規格閘應改印「已放行」、不擋,其他規則照判 [test:t_tq_bound_gate_waive_one] [scope:4]
- [S15] 當綁定測試所在檔括號配不平、讀不了,或找不到綁定測試函式,新計劃應擋並寫明「判不了綁定測試寫法」與原因、不帶 traceback;舊計劃印 ⚠ [test:t_tq_bound_gate_cannot_judge] [scope:5]
- [S16] 當型錄〈TEST 測試〉補上 TEST-39 到 TEST-42,規則包自我檢查 `check.py` 應全過(含〈統計〉數字與每列查證來源),每列接電欄寫 test-guard 與對應 `tq/` 規則 id [test:t_tq_catalog_rows_wired] [scope:1]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 新測試本體 `assertThat(result)` 單獨成句 | 列 `tq/dangling-assert` | 〈用詞〉規則對照表 |
| S1 | `assertThat(result).isEqualTo(15)` | 不列 | 〈驗收條款〉S1 好例 |
| S1 | `assertThat(r).apply { isNotNull() }` | 不列 | 〈實務隱患〉寫法變體 |
| S2 | `assertEquals(x, x)` | 列 `tq/self-compare` | 〈用詞〉規則對照表 |
| S2 | `assertThat(x).isEqualTo(x)` | 列 `tq/self-compare` | 〈用詞〉規則對照表 |
| S2 | `assertTrue(true)` | 列 `tq/self-compare` | 〈用詞〉恆真也算 |
| S2 | `assertEquals(15, total(3, 5))` | 不列 | 〈驗收條款〉S2 好例 |
| S3 | `every { repo.load(1) } returns user` 後 `assertEquals(user, repo.load(1))` | 列 `tq/mock-echo` | 〈用詞〉規則對照表 |
| S3 | 同樣的 stub 後 `assertEquals("Bob", sut.name(1))` | 不列 | 〈用詞〉規則對照表 |
| S4 | `@Test fun t() = runBlocking { assertEquals(1, n) }` | 列 `tq/not-run` | 依據來源(JUnit 不能有回傳值) |
| S4 | `@Test fun t(): Unit = runBlocking { assertEquals(1, n) }` | 不列 | 依據來源(寫明回傳 Unit 就合規) |
| S4 | `@Test fun t() = runTest { assertEquals(1, n) }` | 不列 | 〈實務隱患〉runTest 回 TestResult |
| S4 | `@Test private fun t() { assertEquals(1, n) }` | 列 `tq/not-run` | 依據來源(不能 private) |
| S5 | 主線上已有的測試本體 `assertThat(r)`,這次只改別的檔 | 不列 | 〈範圍〉第 1 項只判新寫或改過的 |
| S6 | 新計劃綁舊測試、本體 `repo.load(1)`,分支沒改那支 | rc 1;`綁定測試寫法: ✗`;原因含測試名、`tq/no-assertion`、檔:行 | 〈白話〉缺的時間點 |
| S7 | 綁定測試 `try { assertEquals(1, n) } catch (e: Throwable) { }` | 擋,`tq/catch-no-fail` | 〈用詞〉規則對照表 |
| S7 | 綁定測試 `@Ignore("等 #12") @Test fun t() { assertEquals(1, n) }` | 擋,`tq/skip-added` | 〈用詞〉規則對照表 |
| S7 | 綁定測試 `assertEquals(x, x)` | 擋,`tq/self-compare` | 〈用詞〉規則對照表 |
| S8 | 綁定測試 `result shouldBe 15` | 不報 | 〈實務隱患〉Kotest 中綴 |
| S8 | 綁定測試 `flow.test { assertEquals(1, awaitItem()) }` | 不報 | 〈實務隱患〉Turbine |
| S8 | 綁定測試 `composeRule.onNodeWithText("OK").assertIsDisplayed()` | 不報 | 〈實務隱患〉Compose |
| S8 | `@Test(expected = IOException::class) fun t() { sut.read() }` | 不報 | 〈實務隱患〉JUnit4 expected |
| S9 | 同檔沒綁的測試 `fun other() { }` 空本體 | 不報 | 〈範圍〉第 2 項只判綁定的 |
| S10 | 生效日前的計劃、綁定測試沒斷言 | ⚠,rc 不因此變 1 | 〈用詞〉新計劃判法 |
| S11 | 計劃的綁定測試都是 Python | `—(沒有 Kotlin 或 Java 綁定測試,不適用)` | 〈範圍〉第 2 項 |
| S12 | 推送改到綁定測試所在檔、那支沒斷言、計劃是新計劃 | 推送前擋,原因開頭 `[綁定測試寫法]` | 〈範圍〉第 3 項 |
| S12 | 推送只改到跟綁定測試無關的 kt 檔 | 不查 | 〈範圍〉第 3 項 |
| S13 | `assert_helpers: ["^check[A-Z]"]`、測試只 `checkUserIsValid(u)` | 兩處都不報 | 〈範圍〉第 4 項 |
| S14 | 放行某支綁定測試的 `tq/no-assertion` | 那一筆印已放行、不擋 | 〈範圍〉第 4 項 |
| S15 | 綁定測試所在檔括號配不平、新計劃 | rc 1;`判不了綁定測試寫法`;沒有 traceback | 〈範圍〉第 5 項 |
| S16 | 型錄 TEST-39 到 TEST-42 四列加上後跑 `check.py` | 全過;四列接電欄各寫對應 `tq/` 規則 id | 〈範圍〉第 1 項 |

## 回退

還原這次提交即可:test-guard 少四條規則、規格閘少一道、推送前少一類原因、型錄回到原狀。擋下時寫的治理帳事件留著,還原後沒有程式讀它,無害。

## 天花板

1. 抓的是形狀,不是意圖:斷言有寫但對錯誤不敏感、預期值抄實作算法,這兩處都看不到(靠審查席、選擇點與 `lumos test-quality` 的人工核對)。
2. 只管 Kotlin、Java 的條款綁定測試與 test-guard 看得到的新寫或改過的測試;其他語言照舊用 `lumos test-quality scan` 手動掃。
3. mock 回聲只抓字面完全一樣的;經過變數轉手的抓不到。
4. 測試函式切法沿用 test-guard 的文字切法(剝字串、配括號),不是完整語法樹;它判不了的檔照範圍 5 處理。
5. 既有測試只被加上 `private` 或 `static` 不算測試有變(修飾詞不進 `annot`),推送前比對不重判;規格閘綁定測試那一道不看改動前,會判。
6. mock 回聲只認 MockK 的 `every`/`coEvery … returns`;Mockito 的 `whenever(…).thenReturn(…)` 不抓。
7. 用 `TODO()` 當骨架本體的綁定測試會被判沒斷言;骨架請寫 `fail("TODO")`。

REVISIT:2027-03-31 上線滿兩個月看治理帳:新四條規則與規格閘綁定測試的命中數、被 `lint-waive` 放行的比例與理由;同時評估〈不做〉裡的提醒類(sleep、只驗 mock 互動、條件包斷言)要不要接、其他語言要不要接

## 審計修正紀錄
