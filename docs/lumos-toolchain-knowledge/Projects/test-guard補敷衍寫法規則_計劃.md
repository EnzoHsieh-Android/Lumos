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

使用者 2026-12-02 原話:「你上面說kotlin目前只抓「拿一個值跟自己比」這類,幫我調研一下,還有哪些容易被AI敷衍過去的測試類型、並且kotlin能夠抓得到的,然後把這一段,自動化在需求條列測試規格的那一環中」。調研(〈依據來源〉)找到 AI 寫的測試常見二十來類敷衍寫法,能用語法形狀抓準、誤報低的,test-guard 已有兩類,這份補四類。現成 Kotlin 工具(sonar-kotlin、detekt、Semgrep registry)都沒有對應規則。沿用 test-guard 的測試函式切法(`_tg_functions`)、斷言切法(`_tg_statements`)與呼叫拆解(`_tg_call_parts`),不另開判讀。

跟選擇點的關係:綁到假測試時,選擇點那一行的壞法全部存活,覆蓋又顯示有條款經過,存活會被誤分到「條款寫了、測試沒驗到」;推送前先擋下假測試,選擇點少一類假存活來源。

## 用詞

- **單一測試判讀**:只看一支測試函式就能判、不看改動前版本的規則。抽成 `_tg_fn_findings(path, k, f, kt)` 回候選清單:既有的沒斷言、catch 沒 fail,加這份四條;`_tg_fn_cands` 對新寫或改過的測試呼叫它,其餘(斷言變弱、預期值被改、逾時調大)照舊比改動前後。
- **單一版本規則清單**:常數 `_TG_SINGLE_VERSION_RULES`,列上面六條規則 id;紅燈版鏈(`_tg_rb_chain`)照這份常數跳過,不再手寫兩條(跳過的理由同既有:由分岔點比對列,不重複,也不把「骨架補強」講成「被改弱」)。
- **函式新欄位**:`_tg_functions` 每支函式多三欄(紅燈版鏈重建函式的那條路也要有):`java`(這支檔是 Java)、`assertj`(這支檔 import `org.assertj.core.api.Assertions.assertThat` 或 `org.assertj.core.api.Assertions.*`(Java 的 `import static …;` 同),而且沒有別的以 `.assertThat` 結尾的 import;整檔只算一次,各函式共用)、`head_s`(剝過字串的文字,從這支函式最上面那個註記行到函式名為止,含中間的獨立行)。
- **敘述位置**:新增 `_tg_statement_spans(f)`(不在 fn 上存快取,`_tg_fn_cands` 切一次往下傳給 `_tg_fn_findings` 與斷言變弱比對)回 `[(敘述文字, 起, 迄)]`,起迄是在 `mbody`(剝過字串與註解的本體,位置與原文一一對應)裡的偏移;中綴斷言那一筆的起迄是它所在那一行。`_tg_statements` 改成取 spans 的文字,輸出逐字不變:順序(先非中綴、再中綴)、中綴同一行多個照個數重複、`_TG_MAX_STMTS` 截斷都照舊,其他呼叫端不動。一支函式只切一次。
- **獨立成句**:敘述起點(往前跳過 `識別字.` 這種限定名,例 `org.assertj.core.api.Assertions.`)所在那一行,起點之前只有空白,或同一行起點前最近的非空字是 `{` 或 `;`;而且起點之前最近的非空行(在 `mbody` 裡看)的最後一個非空字不是 `=`、`,`、`(`、`.`、`+`、`-`、`*`、`/`、`%`、`>`(含 `->`)、`<`、`&`、`|`、`:`(行尾的 `?` 是可空型別、不算續行),那一行也不以 `else` 結尾、不是以 `if`、`for`、`while` 開頭又不以 `{` 結尾;前一行以 lambda 箭頭 `->` 結尾時算獨立成句(本體第一句)。Kotlin 不寫分號,前一句以 `)`、`}`、識別字結尾都算獨立成句。
- **同一行**:從某個偏移到下一個換行字元之前;Kotlin 的中綴呼叫只能寫在同一行,換行後以識別字開頭的是新的敘述。
- **原文比對**:要比「兩段程式文字是否相同」、或拆呼叫找引數與鏈時,一律從剝掉註解、保留字串的原文(`_tg_strip(f["raw"], keep_strings=True)`,位置同 `mbody`)依同一組偏移取字,再用 `_tg_ws_keep_strings` 正規化字串外的空白;不用剝過字串的文字比(剝完 `repo.get("a")` 與 `repo.get("b")` 會一樣)。
- **候選身分**:四條新規則的身分是 `k + \x00 + 那一句的原文比對文字`,同一支函式裡同一句第 n 次出現給 `nth=n`(同 `tq/expected-changed` 的做法);`tq/not-run` 的判法①沒有「那一句」,身分固定是 `k + \x00 + private`,判法②用最後那一句;①②同時命中列兩筆、各自放行。不因「同函式有幾筆」而換身分寫法,放行指紋不會因為後來多一筆而失效。

| 寫法 | 規則 | 判法(照字面) |
|---|---|---|
| 斷言開頭沒接判斷 | `tq/dangling-assert` | 用 `_tg_statement_spans`:`_tg_call_parts` 拆出的呼叫名是 `assertThat` 或 `assertWithMessage(…).that`、**恰好 1 個引數**、鏈是空的;敘述**獨立成句**;右括號之後同一行下一個非空字不是 `.`、`?.`、`{`、`)`、`,`、也不是識別字(中綴),下一行起第一個非空字不是 `.`、`?.`、`?:`、`&&`、`\|\|`。`expectThat`、assertk 的 trailing lambda、Hamcrest 兩引數以上、`with(assertThat(x)) { … }`、`val s =` 換行 `assertThat(x)`、`listOf(` 裡逐行列的 `assertThat(a),` 一律不算 |
| 斷言比自己、零變數恆真 | `tq/self-compare` | ①用 `_tg_call_parts` 拆,不用 `_tg_split_expected`(它認不得 `isSameAs`、會切出 `containsExactly`、把具名 `message =` 當容差)。比的兩邊這樣取:呼叫名是 `assertEquals`、`assertSame`、`assertArrayEquals`、`assertContentEquals` 時,先拿掉具名 `message =` 參數,剩下的位置參數交給既有的 `_tg_split_first_arg` 判訊息與容差的位置(kotlin.test 與 JUnit 5 訊息在最後、JUnit 4 第一個字串是訊息、多出的數字是容差),取它切出的預期與實際;呼叫名是 `assertThat`、恰好 1 個引數、鏈**恰好一環**而且是 `isEqualTo`、`isSameAs`、`isSameInstanceAs` 帶 1 個引數時,比 `assertThat` 的引數與那一環的引數;中綴 `shouldBe` 那一行恰好一個 `shouldBe`、左右兩邊(在 `mbody` 裡取、去尾端空白後照〈原文比對〉)比對。兩邊去掉具名參數前綴 `expected =`、`actual =` 後原文比對相同,而且**不含呼叫括號**就列。函式名(不分大小寫)含 `equal` 或 `hashcode` 的測試不判①(同 SonarJava S5863 的例外:驗 `equals` 自反性要比自己)。`assertNotEquals`、`containsExactly…`、`expectThat`、鏈兩環以上(`.isEqualTo(x).isNotNull()`)不判。兩邊(剝掉字串常值後)含 `++`、`--` 的不判(有副作用,兩次求值不同)。②`assertTrue` 的條件只剩字面 `true`(或以 `\|\| true` 結尾)、`assertFalse` 的條件只剩字面 `false`(或以 `&& false` 結尾、而且最外層沒有 `\|\|`:`a \|\| b && false` 等於 `a`);有訊息參數時條件的取法同 `_tg_const_stmt` 裡的 `cond`。同一支函式裡有 `fail(` 時②不算(占位寫法)。不用 `_tg_tautology`(它把 `assertTrue(false)` 這種必紅的也當恆真)、不用 `_tg_const_stmt` 的判斷結果(那是「實際值是常值」,會把預期實際寫反的正常斷言列進來) |
| 斷言 mock 自己回的值 | `tq/mock-echo` | 在 `mbody` 找 MockK `every {` 與 `coEvery {`,用 `_rg_bracket_map` 取對應的右大括號;右大括號後同一行接 `returns` 才算一筆 stub(`returnsMany` 取到的值帶著 `Many` 前綴,比不中任何斷言,不另外排除);大括號內是「呼叫」;`returns` 之後是「值」,值的終點是同一行裡第一個括號深度回到 0 的 `;`、獨立的字 `andThen`、或行尾,三者取最早,在 `mbody` 裡取後去尾端空白(`mbody` 已剝註解,行尾註解不進值),值的括號用 `_rg_bracket_map` 配對跳過(跨行時照配對,正規化後本來就比不中斷言);呼叫與值都照〈原文比對〉取文字。表是 `{呼叫: [(值, stub 起點)…]}`,同一個呼叫 stub 多次全收;一支函式最多收 `_TG_MAX_STMTS` 筆 stub,超過的那幾筆不收、已收的照判,不丟例外。斷言用 `_tg_statement_spans` 與 `_tg_call_parts` 取兩邊:`assertEquals(a, b)`、`assertSame(a, b)`(兩邊取法同 self-compare①)、`assertThat(a).isEqualTo(b)`、`assertThat(a).isSameAs(b)`、`a shouldBe b`;**兩個方向各查一次**:一邊是表裡的呼叫、另一邊等於那個呼叫在這句斷言起點之前的任一筆 stub 的值,就列。只查表,不兩兩比 |
| 測試方法不合 JUnit 規格 | `tq/not-run` | 只對註記 `@Test`、`@ParameterizedTest`、`@RepeatedTest`(`@TestFactory`、`@TestTemplate` 不判):①`head_s` 裡有獨立的修飾詞 `private`(Kotlin 與 Java);②Kotlin(`java` 為假)、`assertj` 為真、`sig` 以 `=runBlocking{` 或 `=assertThat(` 開頭(`runBlocking<Unit>`、`runTest`、其他包裝函式、有宣告回傳型別的都不判);`=assertThat(` 開頭時那整個運算式就是最後一句;`=runBlocking{` 開頭時,本體最後一句斷言敘述的起點,括號深度要等於 `runBlocking {` 大括號內第一層,而且**獨立成句**(`forEach {`、`repeat(3) {`、`if (c)` 裡的不算——它們回 Unit);那一句是 AssertJ 鏈(`assertThat(…)` 後接至少一個點號方法呼叫,方法名開頭是 `is`、`has`、`contains`、`starts`、`ends`、`matches`、`satisfies`、`extracting` 其中之一)、迄點之後只剩空白與 `}`。訊息寫「測試方法不合 JUnit 規格(private 或有回傳值):JUnit 5 不會執行(5.13 起記一筆 discovery issue,舊版靜默略過)、JUnit 4 載入時報錯」,不分 JUnit 版本 |

`_TG_WHY` 四條的修法各一句,照寫:`tq/dangling-assert`「在 `assertThat(x)` 後面接上真正的判斷,例如 `.isEqualTo(預期)`」;`tq/self-compare`「預期值改成獨立寫出的常值或另一條路算出的值;驗 `equals` 自反性的測試函式名帶 equal,或用 `lint-waive` 附理由放行」;`tq/mock-echo`「斷言被測程式的輸出,不要斷言 mock 自己回的值;要驗有呼叫就用 `verify`」;`tq/not-run`「拿掉 `private`;單一運算式本體改成大括號本體,或寫成 `runBlocking<Unit>`、`runTest`」。

## 範圍

1. 抽出 `_tg_fn_findings(path, k, f, kt)`,補四條規則(判法照〈用詞〉表),`_tg_fn_cands` 改呼叫它;`_tg_functions` 補三個新欄位、新增 `_tg_statement_spans`;新增 `_TG_SINGLE_VERSION_RULES`,`_tg_rb_chain` 照它跳過,而且呼叫 `_tg_fn_cands` 時帶參數不算單一版本規則(算完再丟是白算);`_TG_WHY` 補四條的說明與修法;四條規則都經 `_tg_cand` 產候選(身分照〈用詞〉),所以自動接上新增告警閘與 `lint-waive` 放行;`lumos test-guard` 的指令說明列舉規則的那兩處同步。[[Systems/test-guard]]
2. `skills/lumos-project-notes/commands/test-quality-standard.md`〈推送前的防竄改檢查〉「抓什麼」那一條補上四條規則;`_TG_LIMITS` 與同一份文件「抓不到」那一句同步改寫:JUnit 5 測試只是改成 `private` 或 `static`(同一行修飾詞)這次改動本身仍不算測試有變,但新寫或本體改過的 `private` 測試會列 `tq/not-run`;補上四條規則的「抓不到」(見〈天花板〉),含「一支函式超過 `_TG_MAX_STMTS` 筆斷言或 mock stub 時,之後的不判(stub 超過的不收、已收的照判)」。`t_tq_guard_cli_contract` 釘住兩邊一致。[[Systems/test-guard]]
3. 型錄 `skills/kotlin-idioms/checks-catalog.md`:〈TEST 測試〉補四列 TEST-39 到 TEST-42(對應四條規則;級 B、情境「形狀」、接電方式「告警帶寫法」;通電批次寫「告警帶寫法=推送前 test-guard(`tq/<規則>`)」(全篇只用這一種寫法);來源欄附〔查證 日期:網址〕與來源縮寫);TEST-27 的實測狀態欄改指 `tq/no-assertion`、通電批次改成同上寫法;〈輸入與口徑〉通電批次那一條補上這個新值的說明;撤掉提示級 ast-grep 規則 `kt-test-no-assertion`(在 `configs/ast-grep/kotlin-android/rules-hints/testing.yml`)與它的壞例、好例樣本——它是提示級、預設不接任何閘,撤掉不會少擋任何東西;〈統計〉手寫數字同步(總列數 535→539、TEST 38→42、逐列查證 534→538、規則包條數 228→227 與 hint 49→48、各級、級的組合、形狀類,以 check.py 重數為準),`scripts/test_lumos.py` 裡寫死這些數字的 `_KT_STATS_LINES` 同步改成新數字(動測試檔,照規矩先簽名)。`configs/ast-grep/kotlin-android/check.py` 新增一個獨立函式檢查:通電批次寫「推送前 test-guard(`tq/…`)」時,規則 id 要在 `scripts/lumos` 的 `_TG_WHY` 裡;它要借 `scripts/lumos`,所以照 check.py 既有慣例不放進 `catalog_problems`(複本測試沒有 `scripts/lumos`),仿 `api_decision_problems` 由主流程帶 `lumos=` 參數呼叫,載不到時照既有那條報原因;測試 `t_tq_catalog_rows_wired` 放在 `scripts/test_lumos.py`,用 `lumos=` 傳入真的模組。[[Systems/kotlin規則包]]
4. 文件 [noclause:只改系統筆記與技能說明的措辭]:Systems/test-guard、Systems/kotlin規則包 補 WHY;`commands/03-寫回圖譜.md`〈實作測試品質〉提一句「推送前會擋這四種寫法,誤報用 lint-waive 逐支放行」。

## 不做

- 不判「預期值用跟實作同一套算法算」:語法分不出建構預期物件與抄算法,靠審查席與選擇點補。
- 不判只驗存在(`assertNotNull` 這類)、斷言輪盤、魔數、`Thread.sleep`、只驗 mock 互動、條件包斷言:前者在後半計劃只對綁定測試判;其餘整個 repo 掃誤報多。
- 不做斷言輔助函式登記:使用者 2026-12-02 裁定「拿掉登記，逐支放行」;用自寫輔助函式的測試被判沒斷言時,用 `lint-waive` 逐支附理由放行。
- 不改既有規則的判法與「只判新寫或改過的測試」的範圍(紅燈版鏈跳過清單改成讀常數,跳過的效果不變)。
- 不設生效日:跟既有 `tq/no-assertion` 一樣只判新寫或改過的測試;實驗專案 58 支 Kotlin 測試用粗估正則掃過 0 命中(〈依據來源〉)。
- 不新開 ast-grep 規則包、不用 Semgrep。
- 型錄 TEST-39 到 TEST-42、TEST-27 改指與撤 `kt-test-no-assertion` 歸這份;[[Projects/綁定測試敷衍寫法檢查_計劃]] 重寫時只引用,不再認領,單一測試判讀的簽名以這份的 `_tg_fn_findings(path, k, f, kt)` 為準。

## 實務隱患

- 中綴 `shouldBe` 的左右兩邊在 `mbody`(已剝註解)取偏移,行尾註解不進比對。
- 寫法變體(誤報來源):assertk trailing lambda、Strikt `expectThat`、Hamcrest 兩引數、換行接 `.isEqualTo`、kotlin.test 具名參數、`runTest`、`runBlocking<Unit>`、反引號名稱含 `private`、`@DisplayName("private …")`——各自放進「不列」的預期值。
- 反身性測試:`assertEquals(a, a)` 在驗 `equals` 自反性時是合法的;函式名含 equal 或 hashcode 的不判①(照 SonarJava S5863 的例外),其餘用 `lint-waive` 附理由放行(擋下訊息寫明)。不加這個例外的最小解(全靠逐支放行)不夠:驗 equals 的測試每支都要放行,正是會讓人放行麻木的路;AI 為繞過而改函式名的代價是名字對不上內容,審查看得到。
- 效能:mock 回聲配括號取 stub、建表查表;值的終點取同一行第一個深度 0 的 `;`、`andThen` 或行尾,一行很多筆 stub 時總工作量仍是線性(取「到行尾」會變平方級,設計審 r1 資源席量過);`assertj` 整檔算一次;紅燈版鏈不算單一版本規則;大輸入(約 4MB 本體、2000 筆斷言、深層巢狀)四條合計耗時不超過同輸入 `_tg_functions` 的 3 倍(S11)。
- 紅燈版鏈:骨架 `assertThat(result)` 的紅燈版、推送版補成 `.isEqualTo(15)`,不能列 `tq/redbase-weakened`。
- 已排除:金流:不碰付款與點數
- 已排除:對外送出:不寄信、不呼叫外部服務,只讀本機 git 物件
- 已排除:不可逆:只產候選、擋推送與追加既有新增告警帳
- 守衛面:這份改推送前新增告警閘的擋下條件,走完整設計審

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| AI 寫的測試常沒斷言、空測試(撐的是既有 `tq/no-assertion`,四條新規則沒有 AI 頻率實證) | GPT-3.5 測試類別層級 Unknown Test 47.04%、Empty Test 37.33% | https://arxiv.org/html/2410.10628v2 |
| LLM 測試壞味道普遍(撐的是既有兩條) | SF110 上 StarCoder 21.2% 沒斷言、18.2% 有 catch 或 throw | https://arxiv.org/abs/2305.00418 |
| 敷衍寫法分類 | testsmells.org 的 Redundant Assertion、Empty、Unknown | https://testsmells.org/pages/testsmells.html |
| 斷言比自己 | SonarJava S5863:斷言拿物件跟自己比是 bug,函式名含 equal、hashCode 的例外;Error Prone SelfAssertion 只管 Truth `assertThat(x).isEqualTo(x)` 同一實例 | https://rules.sonarsource.com/java/RSPEC-5863 ;https://errorprone.info/bugpattern/SelfAssertion |
| 斷言開頭沒接判斷 | SonarJava S2970「斷言要完整」:Truth、AssertJ 的 `assertThat` 後面沒接判斷就報;Error Prone CheckReturnValue 用「回傳值沒被用」的結構判同一件事 | https://rules.sonarsource.com/java/tag/assertj/RSPEC-2970 ;https://errorprone.info/bugpattern/CheckReturnValue |
| 斷言 mock 自己回的值 | test smell catalog「Is Mockito Working Fine?」 | https://test-smell-catalog.readthedocs.io/en/latest/Code%20related/Mock%20and%20stub%20related/Is%20Mockito%20Working%20Fine.html |
| 測試沒被跑 | JUnit 5 使用手冊:測試方法不能 private、不能有回傳值;SonarJava S5810:JUnit 5 會不出聲略過這些方法;detekt-junit-rules TestFunctionsShouldReturnUnit 要型別資訊(原始碼讀 bindingContext) | https://docs.junit.org/5.14.1/writing-tests/test-classes-and-methods.html ;https://rules.sonarsource.com/java/RSPEC-5810 ;https://github.com/BraisGabin/detekt-junit-rules |
| 現成 Kotlin 工具沒有對應規則 | sonar-kotlin 沒有 S2699 對應檢查 | https://github.com/SonarSource/sonar-kotlin |
| 上線命中量基線 | 實驗專案 58 支 Kotlin 測試,既有判讀與四條規則的粗估正則都 0 命中 | 實測 2026-12-02:設計審 r1 相容席在實驗專案跑 `_tg_functions` 與 `_tg_has_assertion`,另以四條規則的粗估正則掃,卷證 governance/review-reports/綁定測試敷衍寫法檢查/r1-相容-sonnet.md |
| 判法誤報邊界 | 設計審 r1、r2 正確性與邊界席用 importlib 實跑 `_tg_statements`、`_tg_split_expected`、`_tg_tautology` | 實測 2026-12-02:綁定測試敷衍寫法檢查設計審 r1、r2 各席實跑結果見其卷證 |

PRIOR-ART:tsDetect、JNose 對 Java 測試做同一批壞味道偵測,Error Prone 與 SonarJava 對 Java 擋比自己與斷言沒接判斷;Kotlin 這邊沒有現成規則(2026-12-02 調研);本 repo 的 test-guard 已有 Kotlin/Java 測試函式切法與兩條同類規則,補規則接在它上面 [出處:2026-12-02 調研報告與 [[Systems/test-guard]]] [因:現成工具沒有;同一件事不開第二套判讀]
RETIRE-IF:四條新規則上線後,新增告警帳裡這四條 `lint-waive` 放行的筆數累計至少 30 筆、放行理由經人抽 20 筆有一半以上是誤報——那條規則改回只提醒並重寫判法;或至少兩個消費專案接上之後,那幾個專案的新增告警帳連續 12 週四條合計零命中——評估拿掉(先查是不是被規格閘那一道或別處先擋了)。命中與放行筆數讀各消費專案自己 repo 的新增告警帳,不讀工具鏈 repo 的。

## 驗收條款

- [S1] 當推送比對到新寫的 Kotlin 測試有 `assertThat(result)` 單獨成句(前一行 `val result = sut.run()` 不寫分號、後面換行接下一句 `assertEquals(1, n)`),test-guard 應列 `tq/dangling-assert`;`val s =` 換行 `assertThat(x)`、換行接 `.isEqualTo(15)`、同一行接 `.isEqualTo(15)`、assertk `assertThat(r) { it.isEqualTo(1) }`、Strikt `expectThat(r) { isEqualTo(1) }`、Hamcrest `assertThat(x, equalTo(1))`、中綴 `assertThat(x) isEqualTo 1` 應不列 [test:t_tq_guard_dangling_assert] [scope:1]
- [S2] 當新寫的測試有 `assertEquals(x, x)`、`assertThat(x).isEqualTo(x)`、`assertThat(x).isSameAs(x)`、`assertEquals(expected = x, actual = x)`、`assertEquals(x, x, message = "m")` 或 `assertTrue(true)`,test-guard 應列 `tq/self-compare`;`assertThat(x).containsExactly(x)`、函式名含 equal 的 `assertEquals(a, a)`、`assertEquals(sut.total(), 15)`、`assertEquals(f(x), f(x))`、`assertTrue(false)`、`assertFalse(true)`、同函式有 `fail(` 的 `assertTrue(true)` 應不列 [test:t_tq_guard_self_compare] [scope:1]
- [S3] 當新寫的測試先 `every { repo.load(1) } returns user` 再 `assertEquals(user, repo.load(1))`、寫反的 `assertEquals(repo.load(1), user)`、`assertThat(repo.load(1)).isEqualTo(user)` 或 `repo.load(1) shouldBe user`,test-guard 應列 `tq/mock-echo`;斷言寫在 stub 之前、斷言 `sut.name(1)`、stub 引數不同(`load(2)`)、`every { … } just Runs` 應不列 [test:t_tq_guard_mock_echo] [scope:1]
- [S4] 當新寫的 Kotlin 測試是 `@Test private fun`、`@Test` 與 `fun` 之間獨立一行 `private`、或 import `org.assertj.core.api.Assertions.assertThat`(或 `Assertions.*`)的檔裡 `@Test fun t() = runBlocking { assertThat(x).isEqualTo(1) }`,test-guard 應列 `tq/not-run`;`= runBlocking { assertEquals(1, n) }`、`= runBlocking<Unit> { … }`、`= runTest { assertThat(x).isEqualTo(1) }`、``@Test fun `private keys`()``、`@DisplayName("private keys") @Test fun e()`、`@TestFactory`、`= runBlocking { items.forEach { assertThat(it).isEqualTo(1) } }` 應不列;`@Test private fun t() = runBlocking { assertThat(x).isEqualTo(1) }` 應列兩筆、各自可放行 [test:t_tq_guard_not_run] [scope:1]
- [S5] 當推送只改到別的檔、沒碰到某支早就存在的敷衍測試,test-guard 應不列它 [test:t_tq_guard_new_rules_only_changed] [scope:1]
- [S6] 當新測試的紅燈版是 `assertThat(result)` 骨架、推送版補成 `assertThat(result).isEqualTo(15)`,應不列 `tq/redbase-weakened`、也不列 `tq/dangling-assert` [test:t_tq_guard_rb_chain_skips_single_version] [scope:1]
- [S7] 當本體有 2000 行 `every { r.load(i) } returns u`、或 40 行每行用 `;` 串 500 筆 `every { r.load(i) } returns u`,mock 回聲判讀的耗時應不超過同一輸入上 `_tg_functions` 耗時的 3 倍(另有 0.5 秒下限,基準只有幾十毫秒時倍數量不準) [test:t_tq_guard_stub_table_linear] [scope:1]
- [S8] 當四條規則命中,擋下訊息應帶 `_TG_WHY` 的說明與修法、附 `lint-waive` 放行指令;放行其中一筆後同一支函式的其他規則照判 [test:t_tq_guard_new_rules_why_and_waive] [scope:1]
- [S9] 當 `_TG_LIMITS` 與 `commands/test-quality-standard.md` 的「抓不到」那句改寫後,兩邊應逐字一致 [test:t_tq_guard_cli_contract] [scope:2]
- [S11] 當一支測試本體約 4MB、其中 2000 筆 `assertThat(x)` 排在 9 萬行填充之後,或有 2001 筆斷言、2001 筆 `every … returns`,或 400 層巢狀大括號,四條規則合計耗時應不超過同一輸入上 `_tg_functions` 耗時的 3 倍(另有 0.5 秒下限)、不丟例外;`_tg_statements` 對既有測試語料的輸出應跟改動前逐字相同 [test:t_tq_guard_new_rules_large_input] [scope:1]
- [S10] 當型錄補上 TEST-39 到 TEST-42、TEST-27 改指 `tq/no-assertion`、撤掉 `kt-test-no-assertion`,規則包 `check.py` 應全過、`t_kt_catalog_stats_consistent` 仍綠;通電批次寫成「告警帶寫法=推送前 test-guard(`tq/no-assertion`)」時 check.py 應認得,規則 id 不在 `_TG_WHY` 時應報 [test:t_tq_catalog_rows_wired] [scope:3]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `val result = sut.run()` 換行 `assertThat(result)` 換行接 `assertEquals(1, n)` | 列 `tq/dangling-assert` | 〈用詞〉獨立成句:前一行以 `)` 結尾也算 |
| S1 | `val s =` 換行 `assertThat(x)` 換行 `s.isEqualTo(1)` | 不列 | 〈用詞〉前一行以 `=` 結尾是續行 |
| S1 | `listOf(` 換行 `assertThat(a),` 換行 `assertThat(b)` 換行 `)` | 不列 | 〈用詞〉前一行以 `,`/`(` 結尾、下一行 `)` |
| S1 | `org.assertj.core.api.Assertions.assertThat(result)` 單獨一行 | 列 `tq/dangling-assert` | 〈用詞〉跳過限定名 |
| S1 | `list.forEach { item ->` 換行 `assertThat(item)` 換行 `}` | 列 `tq/dangling-assert` | 〈用詞〉箭頭後算獨立成句 |
| S1 | `if (x) {` 換行 `assertThat(r)` 換行 `}` | 列 `tq/dangling-assert` | 〈用詞〉以 `{` 結尾的 if 行之後算獨立成句 |
| S1 | `val l: Int?` 換行 `assertThat(l)` | 列 `tq/dangling-assert` | 〈用詞〉行尾 `?` 不算續行 |
| S1 | `assertThat(r)  // 註解` 換行 `.isEqualTo(1)` | 不列 | 〈用詞〉拆呼叫看剝掉註解的原文 |
| S1 | `assertThat(r) /* 註解 */ .isEqualTo(1)` | 不列 | 〈用詞〉拆呼叫看剝掉註解的原文 |
| S1 | `assertThat(result)` 換行接 `.isEqualTo(15)` | 不列 | 〈用詞〉下一行起認 `.` |
| S1 | `assertThat(result).isEqualTo(15)` | 不列 | 〈用詞〉同一行接 `.` |
| S1 | assertk `assertThat(r) { it.isEqualTo(1) }` | 不列 | 〈用詞〉同一行接 `{` |
| S1 | Strikt `expectThat(r) { isEqualTo(1) }` | 不列 | 〈用詞〉只認 assertThat |
| S1 | Hamcrest `assertThat(x, equalTo(1))` | 不列 | 〈用詞〉恰好 1 個引數 |
| S1 | `assertThat(x) isEqualTo 1` | 不列 | 〈用詞〉同一行接識別字是中綴 |
| S1 | `with(assertThat(x)) { isEqualTo(1) }` | 不列 | 〈用詞〉獨立成句才算 |
| S2 | `assertEquals(x, x)` | 列 `tq/self-compare` | 〈用詞〉判法 ① |
| S2 | `assertThat(x).isEqualTo(x)` | 列 `tq/self-compare` | 〈用詞〉判法 ① |
| S2 | `assertThat(x).isSameAs(x)` | 列 `tq/self-compare` | 〈用詞〉用 `_tg_call_parts` 拆 |
| S2 | `assertEquals(x, x, message = "m")` | 列 `tq/self-compare` | 〈用詞〉拿掉具名 message |
| S2 | `assertEquals(message = "m", expected = x, actual = x)` | 列 `tq/self-compare` | 〈用詞〉拿掉具名 message |
| S2 | JUnit 4 檔的 `assertEquals(x, x, 0.0)` | 列 `tq/self-compare` | 〈用詞〉拿掉容差 |
| S2 | `x shouldBe x // 註解` | 列 `tq/self-compare` | 〈用詞〉在剝過註解的本體取 |
| S2 | `assertThat(x).containsExactly(x)` | 不列 | 〈用詞〉只判相等類鏈尾 |
| S2 | `assertThat(x).isEqualTo(x).isNotNull()` | 不列 | 〈用詞〉鏈恰好一環 |
| S2 | `expectThat(x).isEqualTo(x)` | 不列 | 〈用詞〉只認 assertThat |
| S2 | 函式 `equalsIsReflexive` 裡 `assertEquals(a, a)` | 不列 | 依據來源(S5863 例外) |
| S2 | `@Test fun b() { x shouldBe x }` 寫成一行 | 不列 | 〈用詞〉左右不相等 |
| S2 | `assertEquals(expected = x, actual = x)` | 列 `tq/self-compare` | 〈用詞〉去具名參數前綴 |
| S2 | `assertTrue(true)`,同函式沒有 `fail(` | 列 `tq/self-compare` | 〈用詞〉判法 ② |
| S2 | `assertTrue(x \|\| true)` | 列 `tq/self-compare` | 〈用詞〉判法 ② |
| S2 | `assertFalse(false)` | 列 `tq/self-compare` | 〈用詞〉判法 ② |
| S2 | `assertFalse(x && false)` | 列 `tq/self-compare` | 〈用詞〉判法 ② |
| S2 | `assertTrue(x \|\| y)` | 不列 | 〈用詞〉判法 ② |
| S2 | `assertFalse(a \|\| b && false)` | 不列 | 〈用詞〉最外層有 `\|\|` |
| S2 | `assertTrue((x \|\| true) && y)` | 不列 | 〈用詞〉判法 ② 要以它結尾 |
| S2 | `assertEquals(i++, i++)` | 不列 | 〈用詞〉有副作用不判 |
| S2 | `assertEquals("C++", "C++")` | 列 `tq/self-compare` | 〈用詞〉字串裡的 `++` 不算副作用 |
| S2 | `assertThat(x) // same` 換行 `.isEqualTo(x)` | 列 `tq/self-compare` | 〈用詞〉拆呼叫看剝掉註解的原文 |
| S2 | JUnit 4 檔的 `assertEquals("m", x, x, 0.0)` | 列 `tq/self-compare` | 〈用詞〉`_tg_split_first_arg` |
| S2 | kotlin.test 檔的 `assertEquals("a", "a", "m")` | 列 `tq/self-compare` | 〈用詞〉訊息在最後 |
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
| S3 | 同樣 stub 後寫反 `assertEquals(repo.load(1), user)` | 列 `tq/mock-echo` | 〈用詞〉兩個方向各查 |
| S3 | `every { repo.load(1) } returns user // 註解` 後 `assertEquals(user, repo.load(1))` | 列 `tq/mock-echo` | 〈用詞〉值不含註解 |
| S3 | 一行 `every { r.load(3) } returns u; every { r.load(4) } returns w` 後 `assertEquals(w, r.load(4))` | 列 `tq/mock-echo` | 〈用詞〉值到深度 0 的 `;` |
| S3 | 先 `returns a`、後 `returns b` 同一呼叫,之後 `assertEquals(b, repo.load(1))` | 列 `tq/mock-echo` | 〈用詞〉同呼叫多筆全收 |
| S3 | 同上兩筆 stub,之後 `assertEquals(a, repo.load(1))` | 列 `tq/mock-echo` | 〈用詞〉同呼叫多筆全收 |
| S3 | 同一行 `;` 串兩筆後 `assertEquals(u, r.load(3))` | 列 `tq/mock-echo` | 〈用詞〉第一筆的值不吞第二筆 |
| S3 | `every { repo.get("a") } returns u` 後 `assertEquals(u, repo.get("a"))` | 列 `tq/mock-echo` | 〈用詞〉原文比對保留字串 |
| S3 | `assertEquals(user, repo.load(1))` 寫在 `every { repo.load(1) } returns user` 之前 | 不列 | 〈用詞〉只比斷言之前的 stub |
| S3 | `every { repo.all() } returnsMany listOf(a)` 後 `assertEquals(listOf(a), repo.all())` | 不列 | 〈用詞〉值帶 Many 前綴比不中 |
| S3 | 同樣 stub 後 `assertEquals("Bob", sut.name(1))` | 不列 | 〈用詞〉實際值不在表裡 |
| S3 | 同樣 stub 後 `assertEquals(user, repo.load(2))` | 不列 | 〈用詞〉呼叫文字不同 |
| S3 | `every { repo.save(any()) } just Runs` 後 `assertEquals(1, repo.count())` | 不列 | 〈用詞〉只認 returns |
| S3 | `every { repo.get("a") } returns u` 後 `assertEquals(u, repo.get("b"))` | 不列 | 〈用詞〉原文比對保留字串 |
| S4 | `@Test private fun t() { assertEquals(1, n) }` | 列 `tq/not-run` | 依據來源(JUnit 不能 private) |
| S4 | `@Test` 換行 `private` 換行 `fun t() { assertEquals(1, n) }` | 列 `tq/not-run` | 〈用詞〉含中間的獨立行 |
| S4 | import `org.assertj.core.api.Assertions.assertThat` 的檔、`@Test fun t() = runBlocking { assertThat(x).isEqualTo(1) }` | 列 `tq/not-run` | 依據來源(JUnit 不能有回傳值) |
| S4 | `@Test fun t() = runBlocking { assertEquals(1, n) }` | 不列 | 〈用詞〉not-run ② 最後一句要是 AssertJ 鏈 |
| S4 | `@Test fun t() = runBlocking<Unit> { foo() }` | 不列 | 〈用詞〉不帶型別參數才判 |
| S4 | `@Test fun t() = runTest { assertThat(x).isEqualTo(1) }` | 不列 | 〈用詞〉runTest 不判 |
| S4 | ``@Test fun `private keys stay hidden`() { assertEquals(1, n) }`` | 不列 | 〈用詞〉只看函式名之前 |
| S4 | `@DisplayName("private keys") @Test fun e() { assertEquals(1, n) }` | 不列 | 〈用詞〉剝過字串的文字 |
| S4 | `@TestFactory fun gen(): Stream<DynamicTest> = …` | 不列 | 〈用詞〉只判 Test 類註記 |
| S4 | AssertJ 檔、`= runBlocking { items.forEach { assertThat(it).isEqualTo(1) } }` | 不列 | 〈用詞〉要在第一層 |
| S4 | AssertJ 檔、`= runBlocking { repeat(3) { assertThat(x).isEqualTo(1) } }` | 不列 | 〈用詞〉要在第一層 |
| S4 | AssertJ 檔、`= runBlocking {` 換行 `if (c) assertThat(x).isEqualTo(1)` 換行 `}` | 不列 | 〈用詞〉獨立成句 |
| S4 | AssertJ 檔、`= runBlocking { assertThat(x).let { log(it) } }` | 不列 | 〈用詞〉鏈的方法名前綴 |
| S4 | import `org.assertj.core.api.Assertions.*` 的檔、`@Test fun t() = runBlocking { assertThat(x).isEqualTo(1) }` | 列 `tq/not-run` | 〈用詞〉`assertj` 欄 |
| S4 | import `org.assertj.core.api.Assertions.*` 與 Truth `assertThat` 的檔、同上 | 不列 | 〈用詞〉`assertj` 欄 |
| S4 | 同時 import `org.assertj.core.api.Assertions.assertThat` 與 `com.google.common.truth.Truth.assertThat` 的檔、`= runBlocking { assertThat(x).isEqualTo(1) }` | 不列 | 〈用詞〉`assertj` 欄 |
| S4 | AssertJ 檔、`@Test private fun t() = runBlocking { assertThat(x).isEqualTo(1) }` | 列兩筆 `tq/not-run`(身分 `…private` 與那一句),各自可放行 | 〈用詞〉候選身分 |
| S5 | 主線上已有的測試本體 `assertThat(r)`,這次只改別的檔 | 不列 | 〈不做〉只判新寫或改過的 |
| S6 | 紅燈版骨架 `assertThat(result)`,推送版補成 `.isEqualTo(15)` | 不列 `tq/redbase-weakened`、不列 `tq/dangling-assert` | 〈用詞〉單一版本規則清單 |
| S7 | 2000 行 `every { r.load(i) } returns u` | 不超過 `_tg_functions` 耗時 3 倍 | 〈實務隱患〉效能 |
| S7 | 40 行、每行 `;` 串 500 筆 `every { r.load(i) } returns u` | 不超過 `_tg_functions` 耗時 3 倍 | 〈實務隱患〉值的終點 |
| S8 | 新測試同時命中 `tq/self-compare` 與 `tq/dangling-assert`,只放行前者 | 後者照擋;訊息含修法與放行指令 | 〈範圍〉第 1 項 |
| S9 | 改寫後的「抓不到」那句 | `_TG_LIMITS` 與標準文件逐字一致 | 〈範圍〉第 2 項 |
| S10 | 補四列、TEST-27 改指、撤 `kt-test-no-assertion` 後跑 `check.py` | 全過 | 〈範圍〉第 3 項 |
| S11 | 約 4MB 本體、2000 筆 `assertThat(x)` 在 9 萬行填充之後 | 不超過 `_tg_functions` 耗時 3 倍、不丟例外 | 〈實務隱患〉效能 |
| S11 | 2001 筆 `assertThat(x)` | 前 2000 筆照判、不丟例外 | 〈範圍〉第 2 項上限 |
| S11 | 2001 筆 `every { r.load(i) } returns u` 後接 `assertEquals(u, r.load(1))` | 前 2000 筆 stub 照判、仍列 `tq/mock-echo`、不丟例外 | 〈範圍〉第 2 項上限 |
| S11 | 400 層巢狀大括號 | 不超過 `_tg_functions` 耗時 3 倍、不丟例外 | 〈實務隱患〉效能 |
| S11 | 既有 test-guard 測試用的全部測試原文 | `_tg_statements` 輸出跟改動前逐字相同 | 〈用詞〉敘述位置 |
| S10 | 通電批次寫「告警帶寫法=推送前 test-guard(`tq/nope`)」 | `check.py` 報不存在的規則 id | 〈範圍〉第 3 項 |
| S10 | 改完統計數字後跑 `t_kt_catalog_stats_consistent` | 綠 | 〈範圍〉第 3 項 `_KT_STATS_LINES` |

## 回退

還原這次提交即可:test-guard 少四條規則、紅燈版鏈的跳過清單回到手寫兩條、型錄四列與 TEST-27 改寫還原、`kt-test-no-assertion` 回來。已經寫進新增告警帳的放行紀錄留著,還原後指到不存在的規則,無害。

## 天花板

1. 抓的是形狀,不是意圖:斷言有寫但對錯誤不敏感、預期值抄實作算法,這裡都看不到。
2. 只判新寫或改過的測試;早就存在的敷衍測試被綁到新條款時,要靠後半計劃的規格閘那一道。
3. mock 回聲只認 MockK `every`/`coEvery … returns` 而且字面完全一樣;變數轉手、`answers`、Mockito `whenever(…).thenReturn(…)` 都抓不到。
4. 回傳型別要型別推論:`tq/not-run` 的回傳型別那一半只抓 `runBlocking {`/直接 `assertThat(` 而且有 AssertJ import 的;其他回傳非 Unit 的看不到。
5. 測試函式切法沿用 test-guard 的文字切法;Java 只認回傳 `void` 的測試方法,非 void 的 Java 測試整支看不到。
6. 用自寫斷言輔助函式的測試會被判沒斷言,只能逐支放行(〈不做〉)。
7. 中綴 `shouldBe` 寫成 `val r = 呼叫 shouldBe 值`、或一行寫完整支測試,比自己與 mock 回聲都判不出。
8. 包在另一個斷言呼叫裡的斷言(`assertAll { … }`、`assertSoftly { … }`、`assertThrows { … }`)不判:既有斷言切法切完外層就跳過整段。
9. 一支函式超過 `_TG_MAX_STMTS`(2000)筆斷言或 mock stub 時,之後的不判(stub 超過的不收、已收的照判);中綴斷言排在非中綴之後,所以先被截掉。
10. 只改了這支測試的另一行、問題是早就存在的,也會列:同既有 `tq/no-assertion`,只看推送版。
12. `assertThat(x).as(…)` 只設定描述、沒接判斷的不判;`tq/not-run` 回傳值那一半只認鏈第一個方法是 is/has/contains/starts/ends/matches/satisfies/extracting 開頭的,`.as(…)` 開頭的鏈與 `assertThatThrownBy`、`assertThatCode`、`then(…)` 起頭的漏;`tq/mock-echo` 只收 `andThen` 之前的第一個值(代碼審 r4 世界鏡頭席,使用者裁「寫進抓不到,不再審」)。
11. 函式名從原文行找:`@Test` 與函式之間的註解或註記字串寫了 `fun 名(`,會認錯函式;修飾詞寫在註記之前(`private` 換行 `@Test fun`)看不到。

REVISIT:2027-03-31 上線滿約四個月讀各消費專案的新增告警帳(順帶評估是否放寬:`tq/not-run` 認 `.as(…)` 等開頭的鏈、`tq/dangling-assert` 認只有 `.as(…)` 的鏈、`tq/mock-echo` 收 `andThen` 之後的值,放寬要另走設計審):四條新規則各自的命中數、`lint-waive` 放行數與理由;抽 20 筆放行看誤報比例,其中「問題是早就存在的、這次只改了別行」(〈天花板〉第 10 條)佔幾筆,過半就改成「分岔點版同身分已有就不列」;同時看用自寫輔助函式而逐支放行的筆數,多到一個專案超過 10 支時評估重開「斷言輔助函式」的設計(要驗定義本體,不只比名稱)

## 審計修正紀錄

- 2026-12-02 從 [[Projects/綁定測試敷衍寫法檢查_計劃]] 拆出(使用者裁定「拆兩份，A 先做」);判法帶入該計劃設計審 r1、r2 正確性與邊界席的實跑結果(中綴只看同一行、比自己不用 `_tg_tautology` 與 `_tg_const_stmt`、沒被跑只認 `runBlocking {` 與直接 `assertThat(` 且有 AssertJ import、private 在剝過字串的文字找並含中間獨立行、具名參數去前綴、紅燈版鏈讀常數跳過、mock 回聲配括號查表)。
- r1(2026-12-02,六席):33 條/blocking 13/判法照字面會誤判的集中在「獨立成句」、比自己借錯切法、mock 取值範圍;全折,見 governance/review-reports/test-guard補敷衍寫法規則/。
- 實作(2026-12-02):逐條改壞判法跑測試時,三道判斷沒有寫得出的輸入會讓它起作用(下一行開頭的 `)` `,`、中綴左右不含大括號與 val/var、`returns` 字界),拿掉;各道其餘判斷都有一個改壞會翻紅的預期值列。
- 實作(2026-12-02):S11 的 4MB 輸入抓到算行號每筆從頭數換行(5.9 秒對 `_tg_functions` 1.4 秒),改成每支函式記一次換行位置再二分查;S7、S11 的 3 倍門檻加 0.5 秒下限(基準太小時倍數量不準)。
- 實作(2026-12-02):新增告警閘報 mock 回聲與帶位置切法複雜度超標,拆成取值終點、建 stub 表、比對三段,快取判斷另包一層;行為不變,四條規則的測試照綠。
- 代碼審 r2(2026-12-02):r1 修補加的「最外層有沒有 `||`」逐個往前數括號,長條件平方級(30000 個 `||` 要 5 秒),改用 `_rg_bracket_map` 跳過括號一遍掃完;字串裡的 `++` 不算副作用;取條件與取值終點改用共用小工具與配對表。
- 代碼審 r3(2026-12-02,跑滿三輪,使用者裁「再開一輪」):斷言與鏈之間夾註解被誤報(找鏈看剝過註解的文字、拆呼叫看帶註解的原文),四條新規則改用剝掉註解、保留字串的原文;`if`/`for`/`while` 以 `{` 結尾的下一行與行尾 `?` 之後算獨立成句。
- 代碼審 r4(2026-12-02,加開一輪,三席含世界鏡頭):正確性、架構對齊兩席 clean;世界鏡頭席報 `.as(…)` 開頭的鏈漏判回傳值等四條,使用者裁「寫進抓不到,不再審」:判法不動,寫進天花板與抓不到清單,訊息改成 JUnit 5.13 起會記 discovery issue。
