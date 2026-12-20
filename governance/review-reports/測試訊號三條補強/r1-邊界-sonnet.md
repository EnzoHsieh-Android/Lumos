severity: major

我替 11 個 finding 補上引句,內容、條數、severity、blocking 都沒改。

**前掃已修的不重報。** 〈範圍〉第 1、6 項引用的函式、常數、測試名,我都開檔核對過,都存在或屬於「待新增」,沒有壞引用。

## Findings

**1. 〈用詞〉斷言起點:同一行兩個中綴斷言的第二個起點被吃掉,spec 說「不影響判定」是錯的**
severity: major
blocking: 是,會讓 S2 同類的正確寫法被誤報,spec 的明文宣稱與實測相反。
引句:「同一行兩個中綴斷言切成兩筆相同的起迄,起點都取第一個,不影響判定」
- spec 段落:〈用詞〉「斷言起點」。
- 重現輸入:
  ```
  if (a) r shouldBe 1 else r shouldBe 2
  ```
  或
  ```
  result.onSuccess { it shouldBe 1 }.onFailure { it shouldBe 2 }
  ```
- 現行程式的輸出:`_tg_statement_spans` 回兩筆完全相同的 `('if (a) r shouldBe 1 else r shouldBe 2', 12, 53)`。
- 壞在哪:
  - 兩筆起點都取第一個 `should`,落在 then 分支。
  - else 分支(或 onFailure 那段)因此「沒有斷言起點」,if 鏈不算「每個分支都有斷言」,onSuccess/onFailure 也不成對。
  - 結果是把「兩邊都斷言」的寫法列成 `tq/conditional-assert`,正好是 S2 要求不列的情形。
  - 把兩個分支各放一行才不會誤報。
- 佐證:file: `scripts/lumos:69080`(`_tg_statement_spans`)的中綴段 `text_of[li]` 對同一行只存一筆、每個 match 都 append 同一個 tuple。
- 修法方向:起點要逐個 `should` 字樣各算一筆,不能用那一行共用的起迄。

**2. S5 的耗時門檻照 spec 字面實作過不了**
severity: major
blocking: 是,條款 [S5] 的 3 倍加 0.5 秒下限對 spec 描述的演算法達不到,「無下限的乘積」又沒設計。
引句:「這條規則的耗時應不超過同一輸入上 `_tg_functions` 耗時的 3 倍(另有 0.5 秒下限),不丟例外」
- spec 段落:〈實務隱患〉效能與 S5 第二個輸入。
- 實測:
  - 一行 `"if(a) "*2000 + assertEquals(1, n)`,現行 `_tg_functions` 約 3.7ms、`_tg_statement_spans` 約 1.6ms,3 倍是 11ms,所以實際門檻是 0.5 秒下限。
  - 我照〈用詞〉寫了最直白的實作:每個 `if(` 的括號整組跳過,逐字掃到 2000 字或換行。結果是 3,505,982 步、0.79 秒,超過 0.5 秒。
  - 這個輸入每個 `if(a) ` 的單句分支都是它後面整串,所以每條都真的掃滿 2000 字。
- 同類乘積:S5 第一個輸入是 2 萬個 `if`,而 `_TG_MAX_STMTS` 把斷言敘述截在 2000 筆。
  - 逐一比對 2 萬個區塊和 2000 筆起點,要做 4000 萬次比較。
  - 「每筆斷言都落在某個區塊」和「每個分支都有起點」都要用已排序區間加 bisect。
  - spec 完全沒寫要用什麼資料結構,只留了一個達不到的耗時條款。
  - 現行 `_tg_functions` 在這個輸入上就要 0.2 秒,3 倍是 0.6 秒,沒什麼餘裕。
- 要補的:單句分支的結尾要預算(例如一次掃出「下一個換行或 `;` 或獨立 else」的位置表,各 `if` 查表),或改寫耗時條款。

**3. R1 絕對門檻 20 次,遇到範本明文教的「把 Iter 調小」會讓正確產生器紅**
severity: major
blocking: 是,正確的產生器會被擋,而且使用者正好是照範本指示調小的。
引句:「每種情況在一次測試裡至少撞到 20 次(絕對次數,不跟著總次數比例調)」
- spec 段落:〈用詞〉門檻、〈範圍〉第 6 項 C01/C02「一樣 `iter: Iter, threads: 1`」,以及〈實務隱患〉最後一條 C# 偶發紅。
- 範本現況:file: `skills/csharp-idioms/test-templates.md:548`「打到真資料庫會慢很多,這時把 `Iter` 調小」。
- 算法:
  - 最稀的情況是「有重送沖正」,比例 712/2000 = 35.6%。
  - Iter ≤ 56 時期望值低於 20,必紅。
  - Iter = 100 時期望值約 36 次,標準差約 4.8,偶發紅機率約 0.05%。
  - Iter = 50 時 C01 必紅。
- 為什麼不該跟 Iter 走:C01/C02 只跑產生器,不碰轉接層,不該跟「打真資料庫」的 Iter 共用。
- 修法方向:C01/C02 用自己固定的次數(或把 Iter 下限寫進範本),否則專案照範本調小就被擋。
- Kotlin 同理:標準寫「每種情況至少 20 次」但沒綁迭代數。file: `https://raw.githubusercontent.com/kotest/kotest/v5.9.1/kotest-property/src/commonMain/kotlin/io/kotest/property/statistics/coverage.kt` 的 `withCoverageCounts` 是絕對次數,Kotest 預設迭代 1000,1.5% 以下的情況就機率性紅。

**4. T5「同步起跑」在執行緒池吃緊時卡住,「拿掉鎖」變體也沒保證會紅**
severity: major
blocking: 是,S10 的「各自紅/正確版綠」兩邊都可能偶發。
引句:「同步起跑(`Barrier` 或 `TaskCompletionSource`)送 N 個請求、每筆歸類」
- spec 段落:〈範圍〉第 6 項 T5,S10。
- 第一個洞:
  - spec 寫「`Barrier` 或 `TaskCompletionSource`」二選一,沒說 N。
  - `Barrier.SignalAndWait` 會卡住執行緒。N 個請求用 `Task.Run` 起跑,N 超過池的最小工作執行緒數(CI 兩核機器預設約 2)時,池每 0.5 秒才多開一條。
  - 200 筆要等上百秒,或卡到測試逾時。
  - 〈用詞〉把「逾時」歸成「歸不了類」,於是慢機器上正確版也會因逾時讓「歸不了類 = 0」紅。
  - 要寫死:只准用 `await` 一個共用的 `TaskCompletionSource` 當起跑閘,N 的上界與逾時值也要定。
- 第二個洞:
  - 記憶體假實作的「檢查再扣」視窗極小。單核或執行緒不交錯時,拿掉鎖也不會多賣,「拿掉鎖」那個壞法會偶發綠。
  - 範本需要在檢查與扣減之間放一個測試專用的暫停(`await Task.Yield()` 或同步點)強制交錯。reference.md 現行文字就寫了「最穩是在讀與寫之間留一個測試專用的暫停點」(file: `skills/lumos-project-notes/reference.md:528`),T5 沒採用。

**5. 斷言敘述 2000 筆上限截斷後,規則會誤報**
severity: minor
blocking: 否,真實測試很少有 2000 筆以上的斷言,只在極端輸入出現。
引句:「這支測試至少有一筆斷言起點,而且**每一筆**都落在至少一個條件區塊裡」
- spec 段落:〈範圍〉第 1 項與 S5 沒寫截斷時怎麼辦。
- 實測:2100 行 `if (a) assertEquals(1, n)` 後接一筆無條件 `assertEquals(2, n)` 和 `r shouldBe 3`。
  - `_tg_statement_spans` 只回 2000 筆,最後一筆的起點在 59993,本體長 63055,後面兩筆無條件斷言被丟掉。
  - 規則因此認定「每一筆斷言都在區塊裡」而誤報。
- 另一個順序問題:中綴斷言是接在一般斷言之後才收,不是照位置。一般斷言先把 2000 筆填滿時,中綴斷言一筆都進不來。
- 修法方向:`len(spans) >= _TG_MAX_STMTS` 時這條規則不判(沒證據就不報)。

**6. 非斷言的字被當成斷言,吃掉區塊外的「無條件」判定(漏報)**
severity: minor
blocking: 否,方向是漏報,不擋推送。
引句:「起點不落在任何條件區塊裡的斷言敘述,加上所有明確失敗」
- spec 段落:〈用詞〉無條件斷言、明確失敗。
- 實測:
  - `if (shouldSkip) { r?.let { assertEquals(1,it) } }` 的 spans 有兩筆。第二筆是整行 `if (shouldSkip) …`,起點是條件裡的 `shouldSkip`,在區塊外,算「無條件」。原因是 `_TG_INFIX_RE` 把任何 `should[A-Z]\w*` 當中綴斷言,排除的只有後面接 `=` 的。
  - `sut.fail("x")` 被切成以 `fail(` 開頭的一筆,照〈用詞〉算明確失敗,也就是無條件。
  - `val ok = verifySignature(sig)` 被當 `verify\w*` 斷言。
- 這些都讓該報的測試不報。`_TG_LIMITS` 已承認 `promise.fail(e)` 有這問題,但新規則沒有再收窄。
- 修法方向:新規則的「無條件斷言」不採用中綴那筆整行 span,也不採 `.fail(`(前面有 `.` 的 `fail`)。

**7. 常見的「分支不是斷言就是丟例外」寫法被誤報**
severity: minor
blocking: 否,可 `lint-waive`,但對這類寫法會一律誤列。
引句:「斷言敘述的文字以 `fail(`(前面可帶 `Assert.`、`Assertions.`、`org.junit.Assert.`)或 `throw AssertionError` 開頭的」
- spec 段落:〈用詞〉明確失敗只收 `fail(` 與 `throw AssertionError`。
- 會被列的輸入:
  - `if (r != null) { assertEquals(1, r.v) } else { throw IllegalStateException("null") }`
  - `r?.let { assertEquals(1, it) } ?: error("null")`
  - `r?.let { … } ?: throw …`
  - `@Test(expected = X::class)` 加條件內斷言。現行 `_tg_has_assertion` 把 `expected=` 當斷言,但新規則的無條件判定沒算它。我實測 `_tg_has_assertion` 回 True。
- 這些在語意上都是「條件不成立就紅」。〈實務隱患〉誤報一節沒列。
- 修法方向:至少 `throw` 開頭的分支與 `?: throw/error` 照明確失敗處理,並寫進〈天花板〉。

**8. S5 與 `if (` 的寫法不一致,S5 第二個輸入可能根本沒測到東西**
severity: minor
blocking: 否,補一句寫法定義即可。
引句:「每個 `if (`(前一個非空白字詞不是 `else`)開一條鏈」
- spec 段落:〈用詞〉條件區塊 1 寫「`if (`」,S5 與預期值表第二個輸入用「`if(a) `」(無空白)。
- 問題:
  - 字面照 `if (` 比,`if(a)`(Java 風格常見)全認不出,2000 個 `if(a) ` 的輸入退化成一個無事的空跑。
  - 該條款的意義(量乘積形狀)完全沒測到。
  - 如果實作用 `\bif\s*\(`,則 spec 的字面要改,兩處(〈用詞〉與 S5)寫成同一個樣式。

**9. C02「差額剛好等於容差」在範本預設容差為 0 時是空檢查**
severity: minor
blocking: 否,預設值下少一道保險,不會誤報。
引句:「有我有他無、有他有我無、有只差金額、有只差狀態、有金額與狀態都不同、有差額剛好等於容差、有兩邊完全一樣的鍵」
- spec 段落:〈用詞〉C02 的情況。
- 範本預設 `Tolerance = 0m`(見 `t_csharp_t4_recon_shape` 的 `public static readonly decimal Tolerance = 0m;`)。
- 此時產生器的 case 4(`Amount + Tolerance`)跟 case 5/6 的「兩邊完全相同」等價。把「剛好等於容差」的分支拿掉,C02 也不會紅。
- 修法方向:spec 要寫明 `Tolerance = 0m` 時這一類不檢查,或要求範本在驗這一類之前把容差設成非 0。

**10. C01/C02 的覆蓋斷言在 CsCheck 的 `Sample` 外面,失敗時不印種子,紅了無法重現**
severity: minor
blocking: 否,只影響除錯,不影響判斷。
引句:「不到門檻的列成字串清單用 `Assert.Equal(空清單, 不足清單)` 斷言,紅了印出哪一類幾次」
- spec 段落:〈範圍〉第 6 項。
- 斷言發生在 `Sample` 結束之後,CsCheck 只會在 `Sample` 內拋例外時附種子。
- 範本沒固定 `seed:`。出現偶發紅時看不到是哪個種子。
- 修法方向:C01/C02 固定 seed,或把種子寫進失敗訊息。固定 seed 也會讓第 3 項的偶發紅機率變成零。

**11. 單行超過 2 萬字的檔,被抹掉的那一行若含無條件斷言,新規則會多誤報一條**
severity: minor
blocking: 否,該檔本來就因 `tq/too-large` 要放行。
引句:「一行塞 2000 個 `if(a) `(約 1.2 萬字,不超過單行 2 萬字上限)後面接一筆斷言」
- spec 段落:S5 提到單行上限,但沒說新規則怎麼處理被抹行。
- 現況:`_TG_MAX_LINE_CHARS` 把超長行換成空行(file: `scripts/lumos:69708`)。
- 後果:一支測試的無條件斷言剛好在那一行時,抹掉後只剩條件區塊內的斷言,會多列 `tq/conditional-assert`。
- 修法方向:該檔有 `tq/too-large` 時這條規則不判。

## 已讀、無 finding 的部分
- 〈白話〉、〈需求原話〉、〈為什麼〉、〈用詞〉裡的「函式鍵、身分」、〈不做〉、〈回退〉、〈審計修正紀錄〉:已讀,無 finding。
- Kotest 的 `withCoverageCounts` 簽名、`@ExperimentalKotest`、`suspend`、只讀 `statistics()[null]`、失敗訊息 `Required coverage of 20 for [重送] but was [0]`,我對照 v5.9.1 原始碼,與 spec 吻合。
- 長度與括號的邊界:400 層巢狀 `if (a) {` 實測 `_tg_functions` 0.0017 秒、不丟例外。字串樣板、字元常值 `'{'`、反引號函式名、註解裡的 `if` 都已被 `_tg_strip` 剝掉,位置同原文。

## 實務隱患逐類
- 效能:有,見第 2 項。
- 資源(記憶體):無。區塊清單最多約 2 萬筆小 tuple,斷言敘述截在 2000 筆,深度 400 實測沒有遞迴。
- 並行/執行緒池:有,見第 4 項。
- 外部呼叫、金流、不可逆、資安:無。spec 已排除,範本只在記憶體假實作和本機實驗專案裡跑。

最嚴重 severity 是 major,blocking 共 4 條(第 1、2、3、4 項)。
