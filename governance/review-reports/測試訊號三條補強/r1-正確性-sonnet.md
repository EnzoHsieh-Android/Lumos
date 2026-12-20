severity: major

# 正確性/邏輯審查:測試訊號三條補強_計劃(r1)

我把 `scripts/lumos` 的 test-guard 一段與 C# 範本 T4 對照著讀。有幾處用 `python3.14` 載入該檔實跑。

**已讀無 finding 的部分:**
- 〈白話〉、〈需求原話〉、〈為什麼〉、〈回退〉已讀,無 finding。
- 〈依據來源〉中 Kotest `withCoverageCounts` 的說法,我用 v5.9.1 的 `coverage.kt` 逐字核對過,全部屬實:
  - 標了 `@ExperimentalKotest`。
  - 是 suspend。
  - 它包住 `checkAll`。
  - 它只讀 `statistics()[null]`。
- 〈範圍〉第 7 項說 Kotlin 範本的 `concurrent_401s_refresh_once` 已是單一類別歸類寫法,屬實:`skills/kotlin-idioms/test-templates.md:2602`,例外記成 -1,斷言 5 筆全是 200。
- 文內 `[[…]]` 交叉引用的目標都存在:
  - `Projects/CSharp測試比對_計劃`
  - `Projects/綁定測試敷衍寫法檢查_計劃`
  - `Projects/新增告警閘_計劃`
  - 四篇 Systems 節點
- `t_csharp_t4_recon_shape`、`t_csharp_t4_recon_dotnet`、`t_tq_guard_cli_contract`、`t_tq_catalog_rows_wired` 在 `scripts/test_lumos.py` 都存在。

---

1. **〈用詞〉斷言起點:同一行兩個中綴斷言都取第一個 `should`,「不影響判定」的宣稱不成立**
severity: major
   blocking: 是——照字面實作,單行 if/else 兩邊都有斷言卻被誤報(S2 要求不列)。
   - 問題:`_tg_statement_spans` 對同一行的中綴斷言回傳同一個 `(文字, 起, 迄)`。〈用詞〉規定起點都取那一行第一個 `should…`。
   - 重現一:`if (a) x shouldBe 1 else y shouldBe 2` 寫在一行。
     - 兩筆斷言的起點都落在 if 分支。
     - else 分支沒有斷言起點,所以「每個分支都有斷言起點」不成立。
     - 這條鏈被當成條件區塊,整支被列,是誤報。
     - 同一行的 `r?.let { it shouldBe 1 } ?: run { q shouldBe 2 }` 也一樣被誤報。
   - 重現二:`r?.let { it shouldBe 1 }; q shouldBe 2` 在同一行。無條件的 `q shouldBe 2` 起點被併進 `?.let` 區塊,整支被誤列。
   - 實跑:`T.a` 的 `r?.let { it shouldBe 1 }; q shouldBe 2` 與 `if (a) { x shouldBe 1 }; y shouldBe 2` 各出兩筆完全相同的 span。
   - 佐證:file: `scripts/lumos:69080`
   - 補充:現行 span 的起點是行首含縮排,不是 `should` 的位置。〈用詞〉描述的「改取第一個 should」是新增邏輯,而且它是錯的。
   - 引句:「同一行兩個中綴斷言切成兩筆相同的起迄,起點都取第一個,不影響判定」

2. **〈用詞〉明確失敗只認 `fail(` 與 `throw AssertionError`:else 分支用慣用的拋錯寫法會被誤報**
severity: major
   blocking: 是——合法的紅燈寫法被列,要靠逐支 `lint-waive`。
   - 輸入:`if (r is Ok) { assertEquals(1, r.v) } else { error("unexpected $r") }`
   - 同類寫法還有:
     - `else { throw IllegalStateException(…) }`
     - `else { throw AssertionFailedError("x") }`(opentest4j 的類別)
     - `else { throw java.lang.AssertionError(…) }`
     - `else { TODO() }`
   - 走法:這幾種都不是 `_TG_ASSERT_RE` 命中的斷言,也不是 `fail(` 或 `throw AssertionError`。else 分支沒有斷言起點,鏈判成不完整,if 分支被當條件區塊,唯一的斷言被列。
   - 但 else 一旦進入,測試必定紅,語意上每條路都有驗。
   - 佐證:`_TG_ASSERT_RE` 只含 `fail`、`assert*`、`verify*` 等字,見 file: `scripts/lumos:69061`
   - 引句:「斷言敘述的文字以 `fail(`(前面可帶 `Assert.`、`Assertions.`、`org.junit.Assert.`)或 `throw AssertionError` 開頭的」
   - 〈實務隱患〉只承認「自寫輔助函式」這一類誤報,沒列這一類。

3. **S5 效能條款:〈用詞〉描述的單句分支掃描是 if 個數 × 2000 字,照字面做會超過 S5 的上限**
severity: major
   blocking: 是——驗收條款 S5 在字面實作下過不了。
   - 輸入:S5 第二個輸入,單行 `if(a) ` × 2000 後接 `assertEquals(1, n)`。
   - 我照〈用詞〉寫了最精簡的逐字元掃描(括號整組跳過、遇換行或 `;` 停、上限 2000),在這個輸入上量到:
     - 掃描了 3.67M 個字元,耗時 0.47 秒。
     - 同一輸入的 `_tg_functions` 只要 0.004 秒,3 倍才 0.012 秒。
   - 所以只能靠 0.5 秒下限過關。
   - 〈用詞〉還要求遇到獨立的字 `else` 也停,每步多一次字詞判斷後會超過 0.5 秒。
   - 問題:spec 沒規定掃描怎麼做成線性,例如用 `re.search` 一次找終止字。
   - 另外,2 萬個 `if (a) { assertEquals(1, n) }` 要判「每一筆斷言是否落在某個條件區塊」。spec 沒說用排序加二分,而 naive 做法是平方級。
   - `_TG_MAX_STMTS=2000` 把斷言筆數截斷了,這一半恰好被遮住。
   - 佐證:file: `scripts/lumos:68829`;實跑結果如上。
   - 引句:「最多掃 `_TG_MAX_STMT_CHARS`(2000)字」

4. **C# T4 的 C01/C02 用同一個 `Iter` 常數:照範本「打真資料庫就把 Iter 調小」,正確的產生器也會穩定紅**
severity: major
   blocking: 是——正確程式上測試紅。
   - 問題:spec 規定 C01、C02 都用 `iter: Iter`,現行範本的 `Iter` 是各 class 的 `const long Iter = 2000`。
   - 範本第 548 行教使用者在打真資料庫時把 `Iter` 調小,spec 沒改這一句。
   - 算術:門檻是絕對 20 次。
     - C01「有重送沖正」期望 712/2000,約 35.6%,`Iter` ≤ 56 時期望值就低於 20,必紅。
     - C02 最低一類約 50%,`Iter` = 50 時期望 25,偶發紅約 8%。
   - 問題的根:C01、C02 只數產生器、不碰轉接層(spec 自己說「自己計數」),本來不需要跟著調小。
   - 佐證:file: `skills/csharp-idioms/test-templates.md:548`;`skills/csharp-idioms/test-templates.md:708`;`skills/csharp-idioms/test-templates.md:784`
   - 引句:「一樣 `iter: Iter, threads: 1`」

5. **C# T5:同步起跑選項 `Barrier` 在 N 個 Task 上會卡死或極慢**
severity: major
⚠(未實跑,環境沒跑 dotnet,交編排者實測)
   blocking: 是——在正確程式上測試可能逾時。
   - 問題:〈範圍〉第 6 項把 `Barrier` 與 `TaskCompletionSource` 當成可互換。
   - `Barrier.SignalAndWait` 是同步阻塞。N 約 200(實驗報告例子的量級)個 `Task.Run` 同時阻塞,會耗盡 ThreadPool,注入新執行緒的速度約每秒 1~2 條。
   - 對照 Kotlin 範本用 `newFixedThreadPool(5)` 加 `CountDownLatch`,每個請求有專屬執行緒,沒有這個問題。
   - 引句:「同步起跑(`Barrier` 或 `TaskCompletionSource`)送 N 個請求」

6. **C# T5 的「拿掉鎖要紅」沒有機制保證,可能在壞程式上綠**
severity: major
⚠(未實跑)
   blocking: 是——S10 要求壞法必紅,字面做法會偶發綠。
   - 問題:in-memory 假實作拿掉鎖後,檢查庫存再扣的視窗只有幾個指令。
   - 一輪起跑不保證撞上競態。spec 沒要求在檢查與扣除之間放 `await Task.Yield()` 或 `Thread.Sleep(0)`,也沒要求多輪重跑。
   - S10 的預期「拿掉鎖 → 歸類測試紅」因此可能偶發綠。
   - 引句:「附『拿掉鎖』『拒絕改回 500』兩種壞法各自翻紅」

7. **〈用詞〉if 鏈:`else if` 與 `else { if … }` 判法不一致,漏報**
severity: minor
   blocking: 否——只是漏報,〈天花板〉已承認形狀判讀有邊界。
   - 輸入:`if (a) { assertEquals(1, n) } else { if (b) { assertEquals(2, n) } }`
   - 外層有最後的 else,且兩個分支的區間內都有斷言起點(else 內的那筆在內層 if 裡),所以外層不算條件區塊。
   - 內層的斷言算在外層 else 區塊內,但外層鏈完整,於是整支不列。
   - 實際 `a`、`b` 都為假時一個斷言都不跑。
   - 同樣意思寫成 `else if (b)` 卻會列。
   - 引句:「一條鏈有最後的 else、而且每個分支裡都有斷言起點時,這條鏈的分支不算條件區塊」

8. **〈用詞〉斷言起點:識別字 `shouldXxx` 被中綴樣式吃進去,造成漏報**
severity: minor
   blocking: 否——只是漏報,而且是 `_TG_INFIX_RE` 既有行為。
   - 輸入:`if (shouldSkip) assertEquals(1, n)`
   - `_TG_INFIX_RE` 命中 `shouldSkip`(後面是 `)`,不是 `=`),成為一筆中綴斷言。
   - 它的起點在 if 條件的括號內,不在任何分支內,被算成無條件斷言,整支不列。
   - 佐證:file: `scripts/lumos:69065`

9. **〈用詞〉判法只看 span:帶 `@Test(expected = …)` 的測試被誤報**
severity: minor
   blocking: 否——少見,可 `lint-waive`。
   - 輸入:`@Test(expected = IllegalStateException::class)` 的測試,斷言全在 `if` 裡。
   - `expected=` 本身就是無條件的斷言,既有 `_tg_has_assertion` 也把它算斷言。
   - R5 的判法沒把它納入,只看 span。
   - 佐證:file: `scripts/lumos:69072`(`_tg_has_assertion`)

10. **R1 Kotlin 寫法:Kotest 預設迭代次數是 1000,而門檻是絕對 20 次**
severity: minor
    blocking: 否——寫法說明不完整,不是判錯。
    - 範本的「1% 不會逼產生器扭曲」是以 C# 每條 2000 次算的。
    - Kotest 的 `checkAll` 預設 1000 次,1% 的類別期望只有 10,低於門檻 20,正確的產生器也會紅。
    - spec 的標準文字沒寫「要明確指定 `iterations`」。
    - 另外 `withCoverageCounts` 的 key 型別要跟 `collect` 進去的值一致。
    - 一筆序列屬於多類時,應用 `classify(條件, 標籤)`,不是反覆呼叫 `collect`。

---

**實務隱患鏡頭(逐類答):**
- **效能:** 見 finding 3。
- **誤報量:** 見 finding 1、2、9。
- **回滾:** 無。還原提交即可,新增告警帳多一種規則 id 無害,spec 的〈回退〉屬實。
- **金流、對外送出、不可逆:** 無。範本裡是記憶體假實作,沒有外送,也不改存檔格式。

最嚴重 severity 是 major;blocking 共 6 條(1、2、3、4、5、6)。其中第 5、6 條未實跑,標 ⚠ 交編排者。
