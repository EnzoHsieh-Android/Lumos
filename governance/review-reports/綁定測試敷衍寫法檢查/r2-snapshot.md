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
  - Systems/kotlin規則包
related:
  - "[[Projects/Android測試防竄改檢查_計劃]]"
  - "[[Projects/條款回指範圍_計劃]]"
  - "[[Projects/條款綁測試算進度_計劃]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
---
# 綁定測試敷衍寫法檢查_計劃

## 白話

計劃的驗收條款用 `[test:測試名]` 綁一支測試,規格閘會跑它、要它在實作前紅、實作後綠。但「會紅會綠」擋不住一種測試:**看起來有,其實什麼都沒驗**——只寫了 `assertThat(x)` 沒接判斷、拿一個值跟自己比、斷言 mock 自己吐回來的值、或因為寫法讓 JUnit 根本沒跑到它。

推送前的測試防竄改比對([[Systems/test-guard]])已經對**這條分支新寫或改過的測試**擋兩類:沒有任何斷言(`tq/no-assertion`)、例外被 catch 接住讓斷言失敗也綠(`tq/catch-no-fail`)。還缺兩塊:

1. **缺的寫法**:上面那四種,test-guard 都不判。
2. **缺的時間點**:把一支**早就存在、本來就沒斷言**的測試綁到新條款上,這條分支沒改那支測試,test-guard 看不到;規格閘也只看它會不會紅綠,條款就被當成驗過了。

這份做兩件事:test-guard 的單一測試判讀補四條規則(推送前跟既有規則一起走新增告警閘:專案 `lint_new.gate` 是 block 時擋、warn 時只報);規格閘多一道「綁定測試寫法」,把綁定的測試函式交給**同一支判讀**,不管那支測試這次有沒有改,另外只對綁定測試多一條「只驗存在」的提醒。

好比驗收單上每個項目都有人簽名。test-guard 檢查這次新簽的名字是不是空白;這份再補幾種假簽名的樣子,並在把某個簽名欄指派給新項目時,也檢查一次那個舊簽名。

## 為什麼

使用者 2026-12-02 原話:「你上面說kotlin目前只抓「拿一個值跟自己比」這類,幫我調研一下,還有哪些容易被AI敷衍過去的測試類型、並且kotlin能夠抓得到的,然後把這一段,自動化在需求條列測試規格的那一環中」。

調研(〈依據來源〉)找到 AI 寫的測試常見二十來類敷衍寫法,其中能在 Kotlin 用語法形狀抓準、誤報低的,test-guard 已有兩類;這份補另外四類。現成 Kotlin 工具(sonar-kotlin、detekt、Semgrep registry)都沒有「測試要有斷言」這類規則。不另開一套 ast-grep 規則包:test-guard 已有 Kotlin/Java 測試函式切法(`_tg_functions`)與斷言判讀(`_tg_has_assertion`、`_tg_statements`),同一件事兩套判讀會分家。

跟選擇點的關係:選擇點拿條款綁的測試去殺壞法;綁到假測試時,它經過的每一行壞法都存活,覆蓋又顯示有條款經過,存活被分到「條款寫了、測試沒驗到」甚至當成「規格沒寫」去問人,而沒被跑的測試讓覆蓋變空、整行直接判存活。在綁定那一步先擋下,選擇點報出的存活少一類假存活來源;省多少要看 `tq-bound` 記帳(實驗專案上線前實測 0 命中,在那裡不會省)。

## 用詞

- **綁定測試**:計劃條款定義行 `[test:名]` 指到的測試。名稱對到測試檔用規格閘紅燈版現成那一套(`_platform_name_files`,經 `_redbase_find_one`),「Kotlin、Java 平台」照 `_redbase_row_reason`(平台 profile 的副檔名含 `.kt` 或 `.java`),再用 `_tg_functions` 切出函式。名稱對到不只一支檔、或同一支檔裡同名函式不只一個(多載、巢狀類別),**每一支都判**,任一支命中就報那一支(以函式鍵指名)。不另寫檔案查找。
- **單一測試判讀**:不看改動前版本、只看一支測試函式就能判的規則(`_tg_fn_findings(f, kt, cfg)`):既有的沒斷言、catch 沒 fail,加這份四條。這些規則的 id 收成一份常數 `_TG_SINGLE_VERSION_RULES`,紅燈版鏈(`_tg_rb_chain`)照這份常數跳過,不再手寫兩條。推送前比對照舊只對新寫或改過的測試呼叫它。
- **新計劃**:跟〈依據來源〉與範圍覆蓋同一套判法(`_plan_sources_is_new`),生效日 `_tq_bound_since()`,預設 2027-01-04,環境變數 `LUMOS_TQ_BOUND_SINCE` 可覆寫(寫法同 `_scope_cover_since`,覆寫通知只講一次)。
- **斷言輔助函式**:`.lumos/config.json` 的 `lint_new.assert_helpers`(名稱正則字串清單,跟 test-guard 的其他設定同在 `lint_new` 底下;`lumos test-quality scan` 不讀它,scan 照舊用 `--check-helper`)。判法:①正則只套在**呼叫名識別字**上、用 `fullmatch`、名稱長度上限 200 字;②能 fullmatch 空字串的、或能 fullmatch 任一探針名(`load`、`run`、`x`)的太寬,整筆拒收;③符合名稱的呼叫,還要在**同一支檔或同一平台測試根**找得到那個函式的定義,而且定義本體裡 `_tg_has_assertion` 為真(只往下看一層),才算有斷言;找不到定義或定義裡也沒斷言就不算。壞值(不是清單、元素不是字串、正則編不過)印一句、當作沒登記,不丟例外。推送前 test-guard 讀被推送那一版的設定(同 `_nodehome_config` 讀快照),規格閘讀工作目錄。
- **判不了**分兩級:**擋得了**——測試檔讀不了、不是合法 UTF-8、剝字串可信時括號仍配不平;新計劃擋,可用放行出口(範圍 4)逐支放行。**看不到**——名稱在測試索引找不到函式(Kotest 字串式、Spek、JUnit 3、一行寫完的類別)、平台根在 repo 外、被 git 忽略、剝字串不可信(`_tg_strip_unreliable`,例如字串模板內嵌字串);一律印 ⚠「未經判讀」並列出原因,不擋、不印 ✓、不算「不適用」。
- **規格閘的放行身分**:`bound\x00<函式鍵>\x00<規則>`(nth 固定 1),跟 test-guard 推送前的候選指紋分開:test-guard 舊的放行不會讓綁定測試通過,規格閘的放行也不放掉 test-guard 的候選。

| 寫法 | 規則 | 判法(照字面) | test-guard 推送前 | 規格閘綁定測試 |
|---|---|---|---|---|
| 沒有任何斷言(含空本體) | `tq/no-assertion` | 既有 `_tg_has_assertion` 為假(加斷言輔助函式) | 已擋 | 擋 |
| 例外被接住、斷言失敗也綠 | `tq/catch-no-fail` | 既有 `_tg_catch_no_fail` | 已擋 | 擋 |
| 斷言開頭沒接判斷 | `tq/dangling-assert`(新) | 呼叫名是 `assertThat`、`assertWithMessage(…).that` 之一,**恰好 1 個引數**,右括號後下一個非空字不是 `.`、`?.`、`{`、也不是中綴識別字;`expectThat`、assertk 的 trailing lambda、Hamcrest 兩引數以上一律不算 | 擋 | 擋 |
| 斷言比自己、零變數恆真 | `tq/self-compare`(新) | ①預期與實際兩引數(`_tg_split_expected` 切)空白正規化後逐字相同、而且**不含呼叫括號**;②`assertTrue(true)`、`assertFalse(false)` 與 `_tg_tautology` 判恆真的條件,但同一支函式裡有 `fail(` 時不算(占位寫法)。不重用「實際值是常值」(`_tg_const_stmt`)——那會把預期與實際寫反的正常斷言列進來 | 擋 | 擋 |
| 斷言 mock 自己回的值 | `tq/mock-echo`(新) | 本體裡 MockK `every { 呼叫 } returns 值`、`coEvery { 呼叫 } returns 值` 用 `_rg_bracket_map` 配括號取出,建 `{呼叫文字: 值}` 表(每支函式最多 `_TG_MAX_STMTS` 筆);斷言 `assertEquals(值, 呼叫)`、`assertThat(呼叫).isEqualTo(值)`、`呼叫 shouldBe 值` 的實際值文字在表裡、預期值文字等於表裡的值就列;查表不兩兩比 | 擋 | 擋 |
| 測試根本沒被跑 | `tq/not-run`(新) | 只對 `@Test`、`@ParameterizedTest`、`@RepeatedTest`:①宣告行裡函式名**之前**、反引號之外有 `private`(Kotlin 與 Java);②Kotlin 單一運算式本體、沒宣告回傳型別、本體最後一個運算式是 AssertJ 鏈(`assertThat(…).is…(…)` 之類)**而且檔案 import `org.assertj`**。其他最後運算式型別判不出的一律不列 | 擋 | 擋 |
| 綁定的測試被停用 | `tq/skip-added` | 規格閘只認**綁定函式自己**與**它所在類別宣告**上的 `@Ignore`、`@Disabled`(無條件停用);用剝過字串的文字找,類別範圍用 `_tg_class_at` 算;`@Config(minSdk/maxSdk)`、`@Enabled*`、`@SdkSuppress`、`assume*()` 這些條件式的不算 | 不變(照舊只在新加時列) | 擋 |
| 只驗存在 | `tq/weak-only`(新) | 綁定測試裡**每一條**斷言都是 `assertNotNull`、`isNotNull()`、`isNotEmpty()`、`shouldNotBe null`、`assertTrue(x != null)` 這類存在性斷言 | 不判 | 只提醒 ⚠ |

## 範圍

1. test-guard 單一測試判讀:抽出 `_tg_fn_findings(f, kt, cfg)`,補 `tq/dangling-assert`、`tq/self-compare`、`tq/mock-echo`、`tq/not-run`(判法照〈用詞〉表);規則 id 收進 `_TG_SINGLE_VERSION_RULES`,`_tg_rb_chain` 照它跳過;`_TG_WHY` 補說明與修法;`_tg_has_assertion` 加斷言輔助函式參數,三個呼叫點都傳;`_TG_LIMITS` 與 `commands/test-quality-standard.md`「抓不到」那句(JUnit 5 改成 private 不列)同步改寫。型錄〈TEST 測試〉補四列 TEST-39 到 TEST-42(來源欄附〔查證 日期:網址〕),接電方式欄沿用既有值「規則包外接電」並在備註寫 test-guard 規則 id;`check.py` 認這個接電值的條件寫進它的測試;TEST-27 的現成規則與接電欄改指 `tq/no-assertion`,提示級 ast-grep 規則 `kt-test-no-assertion` 與它的樣本撤掉(同一件事一套判讀);〈統計〉手寫數字同步。[[Systems/test-guard]] [[Systems/kotlin規則包]]
2. 規格閘多一道「綁定測試寫法」,插在 `_spec_gate_prepare` 之後、`_spec_gate_twoway_gate` 之前(兩道的 ✗ 一次看完),`--no-run` 也跑(只讀靜態檔);不分風險高低。對 Kotlin、Java 平台的綁定測試跑範圍 1 的判讀、加「綁定測試被停用」與「只驗存在」;新計劃有擋類命中 rc 1,舊計劃印 ⚠;「看不到」照〈用詞〉印 ⚠「未經判讀」;沒有 Kotlin/Java 綁定測試就印「—(沒有 Kotlin 或 Java 綁定測試,不適用)」。`--no-run` 的說明文字同步改成「驗句式、綁定與綁定測試寫法」。[[Systems/規格閘]]
3. 推送前(`spec-gate --push-check`)在 `_spec_gate_push_scan` **之外**另開一圈(照 `src_bad` 的先例),測試跑不了、scan 回 None 都不影響這一圈。選法:先 `git diff --name-only` 取這次改到的檔;改到的計劃檔是新計劃的直接查;沒改到任何測試檔就到此為止;有改到測試檔才建**一次**測試索引,把進行中新計劃的綁定測試名對到檔、跟改到的測試檔取交集,只解析交集裡的檔;索引與解析結果跟範圍 2 共用同一份(`idx`、`parsed`)。命中原因開頭 `[綁定測試寫法]`;`_spec_gate_push_bad_head`、`_spec_gate_push_bad_tail` 補這個標籤的標題與尾段(補斷言、`lint-waive` 或登記 `assert_helpers`,不講「把條款的測試做綠」)。[[Systems/規格閘]]
4. 誤報出口兩條:`lint_new.assert_helpers`(判法照〈用詞〉);逐支逐條放行走既有 `lumos lint-waive`——test-guard 推送前的候選照舊用 `_tg_cand` 指紋,規格閘的命中與「判不了・擋得了」用〈用詞〉的放行身分,兩邊不共用;必附理由、記帳。[[Systems/test-guard]]
5. 判不了照〈用詞〉兩級處理,原因清單跟 `_redbase_parse_file`、`_redbase_read_one` 現成那幾種對齊;沒有 traceback。[[Systems/規格閘]]
6. 記帳:規格閘這一道每判一次(含 ⚠、已放行、看不到、`--no-run`),每支綁定測試每條命中各寫一筆治理帳事件 `tq-bound`,欄位:規則 id、函式鍵、結果(blocked、warned、waived、unseen)、是不是新計劃、計劃節點;同一計劃同一函式同一規則同一結果在同一提交只寫一筆(去重)。test-guard 推送前的命中照它現有的新增告警記帳,不另寫。[[Systems/規格閘]]
7. 文件 [noclause:只改系統筆記與技能說明的措辭]:Systems/test-guard、Systems/規格閘、Systems/kotlin規則包 補 WHY;lumos-project-notes 寫測試那段同步。

## 不做

- 不判「預期值用跟實作同一套算法算」:語法分不出建構預期物件與抄算法,靠審查席與選擇點補(〈天花板〉1)。
- 不擋斷言輪盤(一個測試多個斷言沒訊息)與魔數:不是假測試,研究裡比例極高會淹沒其他告警。
- 不做 test-guard 推送前那一道的提醒類(測試裡 `Thread.sleep`、只驗 mock 互動、條件包斷言):整個 repo 掃誤報多;規格閘只對綁定測試做「只驗存在」一條提醒,其他留〈天花板〉的回頭條件。
- 不新開 ast-grep 規則包、不用 Semgrep:沿用 test-guard 的切法與判讀,一件事一套判讀。
- 不改 test-guard 既有規則的判法與「只判新寫或改過的測試」的範圍(紅燈版鏈的跳過清單改成讀常數,跳過的效果不變);不改條款綁定、範圍覆蓋、選擇點的擋下判定。
- test-guard 的四條新規則不設生效日:跟既有 `tq/no-assertion` 同樣只判新寫或改過的測試(實驗專案 58 支 Kotlin 測試實測 0 命中,〈依據來源〉)。

## 實務隱患

- 斷言輔助函式誤報:專案自寫的 `checkXxx()` 會被判沒斷言;用 `assert_helpers` 登記,而且那支函式本體要有斷言;擋下訊息直接印登記寫法。
- 寫法變體:Kotest 中綴 `shouldBe`、Truth 連鎖、Turbine `awaitItem()`、Compose `assertIsDisplayed()`、JUnit4 `@Test(expected=…)` 都算有斷言(test-guard 現有判法);assertk trailing lambda、Strikt `expectThat`、Hamcrest 兩引數不算開頭沒接判斷。
- 回傳型別要型別推論才判得準:`= runBlocking { assertEquals(…) }` 最後是 Unit、JUnit 照跑;只抓有 AssertJ 證據的那一種,其餘不列(〈天花板〉)。
- 骨架:用 `TODO()` 當本體的綁定測試會被判沒斷言;骨架請寫 `fail("TODO")`,擋下訊息寫明。
- 效能:mock 回聲照〈用詞〉配括號取 stub、建表查表,不用懶惰比對整段本體(8000 筆 `just Runs` 的 stub 要在 1 秒內判完);推送前一圈沒改到測試檔就不建索引。
- 已排除:金流:不碰付款與點數
- 已排除:對外送出:不寄信、不呼叫外部服務,只讀本機檔
- 已排除:不可逆:只印、擋推送與追加治理帳事件
- 守衛面:這份就是改推送前比對與規格閘的擋下條件,走完整設計審

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| AI 寫的測試常沒斷言、空測試 | GPT-3.5 測試類別層級 Unknown Test 47.04%、Empty Test 37.33% | https://arxiv.org/html/2410.10628v2 |
| LLM 測試壞味道普遍、沒斷言與例外處理比例 | SF110 上 StarCoder 21.2% 沒斷言、18.2% 有 catch 或 throw | https://arxiv.org/abs/2305.00418 |
| agent 寫的測試多半沒判斷或弱判斷(只驗存在那條提醒) | 80.2% 測試修補沒有判斷或只有弱判斷 | https://arxiv.org/html/2606.18168v1 |
| 敷衍寫法分類 | testsmells.org 的 Empty、Unknown、Redundant Assertion、Exception Handling、Ignored | https://testsmells.org/pages/testsmells.html |
| 斷言比自己 | Error Prone SelfAssertion | https://errorprone.info/bugpattern/SelfAssertion |
| 斷言開頭沒接判斷 | SonarJava S2970;assertk-lint UnusedAssertkAssertion | https://rules.sonarsource.com/java/tag/tests/RSPEC-2970 |
| 斷言 mock 自己回的值 | test smell catalog「Is Mockito Working Fine?」 | https://test-smell-catalog.readthedocs.io/en/latest/Code%20related/Mock%20and%20stub%20related/Is%20Mockito%20Working%20Fine.html |
| 測試沒被跑 | JUnit 測試方法不能有回傳值、不能 private;detekt-junit-rules TestFunctionsShouldReturnUnit | https://github.com/BraisGabin/detekt-junit-rules |
| 自訂斷言函式登記 | SonarJava S2699 的 `customAssertionMethods` 只比名稱、不驗本體;社群有「偵測被呼叫函式裡的斷言」的需求 | https://community.sonarsource.com/t/assertions-in-called-method-detection-s2699/6859 |
| 現成 Kotlin 工具沒有「測試要有斷言」 | sonar-kotlin 沒有 S2699 對應檢查 | https://github.com/SonarSource/sonar-kotlin |
| 上線命中量基線 | 實驗專案 `app/src` 11 支 Kotlin 測試檔 58 支測試,既有判讀與四條新規則的近似式 0 命中(設計審 r1 相容席實測) | 實測 2026-12-02:設計審 r1 相容席在實驗專案跑 `_tg_functions` 與 `_tg_has_assertion`,並以近似式估四條新規則 |

PRIOR-ART:tsDetect、JNose 對 Java 測試做同一批壞味道偵測,Error Prone 與 SonarJava 對 Java 擋沒斷言與比自己;SonarJava 的自訂斷言函式只比名稱,這份多一步驗定義本體有斷言,堵「登記空殼函式」的繞法;Kotlin 這邊 sonar-kotlin、detekt、Semgrep registry 都沒有對應規則(2026-12-02 調研);本 repo 的 test-guard 已有 Kotlin/Java 測試函式切法與兩條同類規則,補規則接在它上面 [出處:2026-12-02 調研報告、設計審 r1 與 [[Systems/test-guard]]] [因:現成工具沒有;同一件事不開第二套判讀;只比名稱的登記會變成後門]
RETIRE-IF:本 repo 治理帳 `tq-bound` 事件累計至少 50 筆擋類命中(結果 blocked 或 waived)後,waived 佔(blocked + waived)超過四成——誤報多過真報,逐條檢討、改回只提醒;或規格閘這一道上線後連續 8 週(從生效日 2027-01-04 起算)沒有任何 blocked 與 waived——拿掉規格閘這一道(test-guard 的規則另看新增告警帳)。

## 驗收條款

- [S1] 當推送比對到一支新寫的 Kotlin 測試只有 `assertThat(result)` 單獨成句,test-guard 應列 `tq/dangling-assert`;`assertThat(result).isEqualTo(15)`、換行接 `.isEqualTo(15)`、assertk `assertThat(r) { it.isEqualTo(1) }`、Strikt `expectThat(r) { isEqualTo(1) }`、Hamcrest `assertThat(x, equalTo(1))` 應不列 [test:t_tq_guard_dangling_assert] [scope:1]
- [S2] 當新寫的測試有 `assertEquals(x, x)`、`assertThat(x).isEqualTo(x)` 或 `assertTrue(true)`,test-guard 應列 `tq/self-compare`;`assertEquals(sut.total(), 15)`(預期實際寫反)、`assertEquals(f(x), f(x))`(含呼叫)、同函式有 `fail(` 的 `assertTrue(true)` 應不列 [test:t_tq_guard_self_compare] [scope:1]
- [S3] 當新寫的測試先 `every { repo.load(1) } returns user` 再 `assertEquals(user, repo.load(1))` 或 `assertThat(repo.load(1)).isEqualTo(user)`,test-guard 應列 `tq/mock-echo`;斷言 `sut.name(1)` 或 stub 引數不同(`load(2)`)應不列 [test:t_tq_guard_mock_echo] [scope:1]
- [S4] 當新寫的 Kotlin 測試是 `@Test private fun`、或 `@Test fun t() = runBlocking { assertThat(x).isEqualTo(1) }` 而檔案 import `org.assertj`,test-guard 應列 `tq/not-run`;`= runBlocking { assertEquals(1, n) }`、`runBlocking<Unit> { … }`、`= runTest { … }`、名稱含 private 的反引號函式、`@TestFactory` 應不列 [test:t_tq_guard_not_run] [scope:1]
- [S5] 當推送只改到別的檔、沒碰到某支早就存在的敷衍測試,test-guard 應不列它 [test:t_tq_guard_new_rules_only_changed] [scope:1]
- [S6] 當一支新測試的紅燈版是 `assertThat(result)` 骨架、推送版補成 `assertThat(result).isEqualTo(15)`,紅燈版鏈應不列 `tq/redbase-weakened`、也不列 `tq/dangling-assert` [test:t_tq_guard_rb_chain_skips_single_version] [scope:1]
- [S7] 當本體有 8000 筆 `every { r.load(i) } just Runs`,`tq/mock-echo` 的判讀應在 1 秒內完成 [test:t_tq_guard_mock_echo_linear] [scope:1]
- [S8] 當新計劃的條款綁一支早就存在、這條分支沒改、本體只有 `repo.load(1)` 的 Kotlin 測試,規格閘應 rc 1、印「綁定測試寫法: ✗」、原因指名那支測試的函式鍵、`tq/no-assertion` 與檔:行 [test:t_tq_bound_gate_no_assertion] [scope:2]
- [S9] 當綁定測試命中 `tq/dangling-assert`、`tq/self-compare`、`tq/mock-echo`、`tq/not-run`、`tq/catch-no-fail` 各一,或函式自己或所在類別標了 `@Ignore`/`@Disabled`,規格閘應各自報對應規則並擋 [test:t_tq_bound_gate_each_rule] [scope:2]
- [S10] 當同檔另一個類別有 `@Ignore`、或綁定測試所在類別有 `@Config(minSdk = 21)`、或 `@Before` 裡有 `assumeTrue(…)`、或字串裡寫了 `"@Ignore"`,規格閘應不報停用 [test:t_tq_bound_gate_skip_scope] [scope:2]
- [S11] 當綁定測試每條斷言都是 `assertNotNull(r)` 這類存在性斷言,規格閘應印 ⚠ `tq/weak-only`、rc 不因此變 1;有一條 `assertEquals` 就不印 [test:t_tq_bound_gate_weak_only] [scope:2]
- [S12] 當同一支檔裡沒綁的 `@Test fun other() { }` 空本體,規格閘應不報 [test:t_tq_bound_gate_only_bound] [scope:2]
- [S13] 當綁定測試名對到兩支檔、或同檔兩支同名(多載、巢狀類別),規格閘應每一支都判、命中的那一支以函式鍵指名;都乾淨就不報 [test:t_tq_bound_gate_same_name] [scope:2]
- [S14] 當計劃不是新計劃(早於生效日)而綁定測試有擋類命中,規格閘應印 ⚠、rc 不因此變 1;生效日當天建立的算新計劃;`LUMOS_TQ_BOUND_SINCE` 覆寫生效 [test:t_tq_bound_gate_old_plan_warns] [scope:2]
- [S15] 當計劃沒有任何 Kotlin 或 Java 綁定測試,規格閘應印「—(沒有 Kotlin 或 Java 綁定測試,不適用)」 [test:t_tq_bound_gate_not_applicable] [scope:2]
- [S16] 當規格閘這一道擋下,輸出應在雙向門那一道之前;`--no-run` 也照判 [test:t_tq_bound_gate_order_and_no_run] [scope:2]
- [S17] 當推送改到一份新計劃、或改到某份進行中新計劃的綁定測試所在檔,而那支測試有擋類命中,推送前應擋、原因開頭 `[綁定測試寫法]`、標題不寫「風險低計劃沒過」、尾段不寫「把條款的測試做綠」;測試跑不了(scan 回 None)時照擋;只改到跟綁定測試無關的檔應不查;沒改到任何測試檔時不建測試索引 [test:t_tq_bound_push_check] [scope:3]
- [S18] 當 `lint_new.assert_helpers` 登記 `check[A-Z]\w*` 而 `checkUserIsValid(u)` 的定義本體有 `assertEquals`,test-guard 與規格閘都應判有斷言;定義本體沒斷言、或找不到定義,都應照判沒斷言;登記 `.*` 或空字串應整筆拒收並印一句 [test:t_tq_assert_helpers_resolved] [scope:4]
- [S19] 當 test-guard 早前放行過某支測試的 `tq/no-assertion`,這支測試被綁到新計劃時規格閘應照擋;`lint-waive` 放行規格閘印出的身分後應改印「已放行」、不擋,其他規則照判 [test:t_tq_bound_gate_waive_separate] [scope:4]
- [S20] 當綁定測試所在檔括號配不平(剝字串可信),新計劃應擋並寫明「判不了綁定測試寫法」與原因、不帶 traceback;放行身分可放行;Kotest 字串式測試、字串模板內嵌字串的檔應印 ⚠「未經判讀」、不擋、不印 ✓ [test:t_tq_bound_gate_cannot_judge_tiers] [scope:5]
- [S21] 當規格閘這一道判過一支綁定測試,治理帳應有 `tq-bound` 事件,欄位含規則 id、函式鍵、結果、是不是新計劃、計劃節點;同一提交重跑不重寫 [test:t_tq_bound_ledger_events] [scope:6]
- [S22] 當型錄補上 TEST-39 到 TEST-42、TEST-27 改指 `tq/no-assertion`、`kt-test-no-assertion` 撤掉,規則包 `check.py` 應全過 [test:t_tq_catalog_rows_wired] [scope:1]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 新測試本體 `assertThat(result)` 單獨成句 | 列 `tq/dangling-assert` | 〈用詞〉規則表判法 |
| S1 | `assertThat(result)` 換行再接 `.isEqualTo(15)` | 不列 | 〈用詞〉規則表判法 |
| S1 | assertk `assertThat(r) { it.isEqualTo(1) }` | 不列 | 〈用詞〉規則表判法 |
| S1 | Strikt `expectThat(r) { isEqualTo(1) }` | 不列 | 〈用詞〉規則表判法 |
| S1 | Hamcrest `assertThat(x, equalTo(1))` | 不列 | 〈用詞〉恰好 1 個引數 |
| S2 | `assertEquals(x, x)` | 列 `tq/self-compare` | 〈用詞〉規則表判法 ① |
| S2 | `assertThat(x).isEqualTo(x)` | 列 `tq/self-compare` | 〈用詞〉規則表判法 ① |
| S2 | `assertTrue(true)`,同函式沒有 `fail(` | 列 `tq/self-compare` | 〈用詞〉規則表判法 ② |
| S2 | `assertEquals(sut.total(), 15)` | 不列 | 〈用詞〉不重用實際值是常值 |
| S2 | `assertEquals(f(x), f(x))` | 不列 | 〈用詞〉含呼叫括號不算 |
| S2 | `try { sut.run(); fail("x") } catch (e: IllegalStateException) { assertTrue(true) }` | 不列 | 〈用詞〉同函式有 fail 不算 |
| S3 | `every { repo.load(1) } returns user` 後 `assertEquals(user, repo.load(1))` | 列 `tq/mock-echo` | 〈用詞〉規則表判法 |
| S3 | 同樣 stub 後 `assertThat(repo.load(1)).isEqualTo(user)` | 列 `tq/mock-echo` | 〈用詞〉規則表判法 |
| S3 | 同樣 stub 後 `assertEquals("Bob", sut.name(1))` | 不列 | 〈用詞〉實際值不在表裡 |
| S3 | 同樣 stub 後 `assertEquals(user, repo.load(2))` | 不列 | 〈用詞〉呼叫文字不同 |
| S4 | `@Test private fun t() { assertEquals(1, n) }` | 列 `tq/not-run` | 依據來源(JUnit 不能 private) |
| S4 | import `org.assertj` 的檔、`@Test fun t() = runBlocking { assertThat(x).isEqualTo(1) }` | 列 `tq/not-run` | 依據來源(JUnit 不能有回傳值) |
| S4 | `@Test fun t() = runBlocking { assertEquals(1, n) }` | 不列 | 〈實務隱患〉最後是 Unit |
| S4 | `@Test fun t() = runBlocking<Unit> { foo() }` | 不列 | 〈實務隱患〉明寫 Unit |
| S4 | `@Test fun t() = runTest { assertEquals(1, n) }` | 不列 | 〈實務隱患〉runTest 回 TestResult |
| S4 | ``@Test fun `private keys stay hidden`() { assertEquals(1, n) }`` | 不列 | 〈用詞〉只看函式名之前 |
| S4 | `@TestFactory fun gen(): Stream<DynamicTest> = …` | 不列 | 〈用詞〉只對 Test 類註記 |
| S5 | 主線上已有的測試本體 `assertThat(r)`,這次只改別的檔 | 不列 | 〈範圍〉第 1 項只判新寫或改過的 |
| S6 | 紅燈版骨架 `assertThat(result)`,推送版補成 `.isEqualTo(15)` | 不列 `tq/redbase-weakened`、不列 `tq/dangling-assert` | 〈用詞〉紅燈版鏈照常數跳過 |
| S7 | 8000 筆 `every { r.load(i) } just Runs` | 判讀 1 秒內完成 | 〈實務隱患〉效能 |
| S8 | 新計劃綁舊測試、本體 `repo.load(1)`,分支沒改那支 | rc 1;`綁定測試寫法: ✗`;原因含函式鍵、`tq/no-assertion`、檔:行 | 〈白話〉缺的時間點 |
| S9 | 綁定測試 `try { assertEquals(1, n) } catch (e: Throwable) { }` | 擋,`tq/catch-no-fail` | 〈用詞〉規則表判法 |
| S9 | 綁定測試所在類別宣告上 `@Disabled` | 擋,`tq/skip-added` | 〈用詞〉規則表判法 |
| S9 | 綁定測試 `assertThat(result)` 單獨成句 | 擋,`tq/dangling-assert` | 〈用詞〉規則表判法 |
| S10 | 同檔另一個類別 `@Ignore` | 不報停用 | 〈用詞〉只認綁定函式與所在類別 |
| S10 | 所在類別 `@Config(minSdk = 21)` | 不報停用 | 〈用詞〉條件式的不算 |
| S10 | `@Before` 裡 `assumeTrue(isCi)` | 不報停用 | 〈用詞〉條件式的不算 |
| S10 | 字串 `val s = "@Ignore me"` | 不報停用 | 〈用詞〉剝過字串的文字 |
| S11 | 綁定測試只有 `assertNotNull(r)` 與 `assertThat(r).isNotEmpty()` | ⚠ `tq/weak-only`,rc 不因此變 1 | 〈用詞〉只驗存在 |
| S11 | 同上再加一條 `assertEquals(3, r.size)` | 不印 | 〈用詞〉每一條都是存在性才算 |
| S12 | 同檔沒綁的 `@Test fun other() { }` 空本體 | 不報 | 〈範圍〉第 2 項只判綁定的 |
| S13 | `[test:loads]` 對到 A.kt 與 B.kt 各一支,B 那支沒斷言 | 報 B 那支,以函式鍵指名 | 〈用詞〉同名每一支都判 |
| S14 | 生效日前一天建立的計劃、綁定測試沒斷言 | ⚠,rc 不因此變 1 | 〈用詞〉新計劃判法 |
| S14 | 生效日當天建立的計劃、綁定測試沒斷言 | rc 1 | 〈用詞〉新計劃判法 |
| S15 | 計劃的綁定測試都是 Python | `—(沒有 Kotlin 或 Java 綁定測試,不適用)` | 〈範圍〉第 2 項 |
| S16 | 風險低計劃、綁定測試沒斷言、雙向門也擋 | 先印綁定測試寫法 ✗、再印雙向門 | 〈範圍〉第 2 項插入位置 |
| S17 | 推送改到綁定測試所在檔、那支沒斷言、計劃是新計劃 | 推送前擋,原因開頭 `[綁定測試寫法]` | 〈範圍〉第 3 項 |
| S17 | 同上而測試跑不了 | 照擋 | 〈範圍〉第 3 項在 scan 之外 |
| S17 | 推送沒改到任何測試檔 | 不建測試索引、不查 | 〈範圍〉第 3 項選法 |
| S18 | 登記 `check[A-Z]\w*`、`checkUserIsValid` 定義有 `assertEquals` | 兩處都判有斷言 | 〈用詞〉斷言輔助函式 ③ |
| S18 | 登記 `check[A-Z]\w*`、`checkUserIsValid` 定義只有 `u.toString()` | 照判沒斷言 | 〈用詞〉斷言輔助函式 ③ |
| S18 | 登記 `.*` | 整筆拒收、印一句 | 〈用詞〉斷言輔助函式 ② |
| S19 | test-guard 早前放行過那支測試的 `tq/no-assertion`,現在被新計劃綁定 | 規格閘照擋 | 〈用詞〉放行身分分開 |
| S19 | 放行規格閘印出的身分 | 那一筆印已放行、不擋 | 〈範圍〉第 4 項 |
| S20 | 綁定測試所在檔括號配不平、新計劃 | rc 1;`判不了綁定測試寫法`;沒有 traceback | 〈用詞〉判不了・擋得了 |
| S20 | 綁定測試是 Kotest 字串式 | ⚠「未經判讀」,不擋、不印 ✓ | 〈用詞〉判不了・看不到 |
| S21 | 規格閘判過一支沒斷言的綁定測試 | 治理帳一筆 `tq-bound`,結果 blocked | 〈範圍〉第 6 項 |
| S22 | 型錄補四列、TEST-27 改指、撤 `kt-test-no-assertion` 後跑 `check.py` | 全過 | 〈範圍〉第 1 項 |

## 回退

還原這次提交即可:test-guard 少四條規則、規格閘少一道、推送前少一類原因、型錄與規則包回到原狀(`kt-test-no-assertion` 回來)。治理帳的 `tq-bound` 與擋下事件留著,還原後沒有程式讀它,無害。

## 天花板

1. 抓的是形狀,不是意圖:斷言有寫但對錯誤不敏感(「只驗存在」之外)、預期值抄實作算法,這兩處都看不到(靠審查席、選擇點與 `lumos test-quality` 的人工核對)。
2. 只管 Kotlin、Java 的條款綁定測試與 test-guard 看得到的新寫或改過的測試;其他語言照舊用 `lumos test-quality scan` 手動掃。
3. mock 回聲只抓 MockK `every`/`coEvery … returns` 而且字面完全一樣的;經過變數轉手、Mockito 的 `whenever(…).thenReturn(…)` 都抓不到。
4. 測試函式切法沿用 test-guard 的文字切法(剝字串、配括號),不是完整語法樹;Java 只認回傳 `void` 的測試方法(`_TG_NAME_RE`),非 void 的 Java 測試在規格閘落入「看不到」。
5. 回傳型別要型別推論:`tq/not-run` 的回傳型別那一半只抓有 AssertJ 證據的;其他最後運算式回傳非 Unit 的看不到。
6. 既有測試只被加上 `private` 不算測試有變(修飾詞不進 `annot`),推送前比對不重判;規格閘綁定測試那一道會判。
7. 斷言輔助函式只往下看一層;輔助函式再呼叫另一支輔助函式才斷言的,要登記到最後那一支。

REVISIT:2027-03-31 上線滿兩個月讀治理帳 `tq-bound` 與新增告警帳:各規則的 blocked、waived、warned、unseen 筆數與放行理由;unseen 多的形狀評估擴切法;warned 的「只驗存在」命中後多半被人改掉就評估升成擋;同時評估〈不做〉裡 test-guard 的提醒類與其他語言要不要接

## 審計修正紀錄

- r1(2026-12-02,六席:正確性、邊界、相容、資源、通才、架構對齊;另有前掃升級 P1–P5):major 21 條、minor 12 條全折。判法逐條寫死(開頭沒接判斷限 1 引數與後接字元、比自己限不含呼叫且不重用實際值是常值、mock 回聲配括號查表、沒被跑只對 private 與有 AssertJ 證據的回傳型別);停用只認綁定函式與所在類別的無條件註記;斷言輔助函式要驗定義本體有斷言、拒收過寬正則、設定移到 `lint_new` 底下;判不了分「擋得了」與「看不到」兩級,同名每一支都判;規格閘放行身分與 test-guard 分開;紅燈版鏈照常數跳過單一版本規則;推送前另開一圈在 scan 之外、先交集再解析;新增只驗存在的提醒與 `tq-bound` 記帳;TEST-27 改指 test-guard、撤提示級規則。席報告與收貨紀錄在 `governance/review-reports/綁定測試敷衍寫法檢查/`。
