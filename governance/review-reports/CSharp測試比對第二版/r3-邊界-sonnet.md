severity: major

## 第二輪各組驗收(先講結論)
- 組一(剝字串旗標):過。實跑 `_strip_c_comments(csharp=True, keep_length=True, blank_strings=True)` 處理逐字、原始(`"""`、`""""`、`$$"""`)、內插、`'{'` 字元、`\u007B` 都長度不變且括號平衡。只有〈天花板〉第 9 條承認的洞(洞裡的字串含 `)`)會剩一個 `)`。
- 組二(`#` 行全抹):過。
- 組三(掃描器):**沒過**,見 #2(往後收屬性區段失敗時的平方級)、#1(`re.search` 沒有起點錨)。
- 組四(拆呼叫與斷言鏈):**沒過**,見 #3(主詞往回收的字元集)。
- 組五(語言表):過。`_tg_test_rules` 的元組現況是六欄、`_tg_renames` 確實拆它。
- 組六(誠實層):部分過。`_tg_cs_compared` 的範圍與截止時間有疑慮,見 #5、#6。
- 組七(規則細節):過。`return` 外層大括號的判法逐例走過沒看到洞。
- 組八(文件與回頭行):過。`_TG_LIMITS` 現況確實是 14 個元素,與計劃的逐項分類相符。

---

1. 屬性名比對用 `re.search`,等於拿掉屬性名的起點錨
severity: major
   blocking: 是——自訂屬性、正式碼會被當成測試檔比,候選與計劃自己的 S1、S18、〈不做〉相反,而且可能擋推送。
   - spec 段落:〈用詞〉C# 測試檔、〈不做〉自訂測試屬性、〈天花板〉第 11 條、S1、S18。
   - 引句:「名字比對用 `re.search(_cs_test_attr_pattern(), 名字 + "]")`(那支樣式尾端要看到一個 `]`、`(`、`,` 或空白才算完);命名空間超過那支樣式的 8 段上限的認不到(進天花板)。」
   - 問題:`_cs_test_attr_pattern()` 是設計給放在 `\[` 與逗號後面用的,本身沒有起點錨。拿 `re.search` 去比,名字中間出現 `Test`、`TestCase`、`TestMethod` 就算命中。
   - 實跑:`re.search(_cs_test_attr_pattern(), n)`,其中 `n` 是屬性名加 `]`。
     - `SlowTest]`、`IntegrationTest]`、`MyTestCase]`、`XTestMethod]`、`MyTestAttribute]` 都回 True;改用 `re.match` 全是 False。
     - 12 段與 9 段命名空間加 `.Fact]` 用 `re.search` 回 True,用 `re.match` 回 False(`_CS_RE_NS_SEGS_MAX` 是 8)。
   - 輸入→錯誤輸出:
     - 輸入:`Calc.cs` 裡只有 `[IntegrationTest] public void A(){…}`,沒有任何標準測試屬性。
     - spec 預期:自訂屬性不認,檔案不比,誠實層照列「沒比過」。
     - 實作照字面做:判成 C# 測試檔,方法會進比對,並產生 `tq/*` 候選。
   - 反方向:〈天花板〉說 9 段以上命名空間「認不到」,其實 `re.search` 會從後面的段落起頭配上,認得到。兩處文字有一處是假話。
   - 佐證 file: `scripts/lumos:6695`(`_cs_test_attr_pattern`,結尾是前瞻 `(?=[\s(\],])`,不吃 `]`,所以不能用 `fullmatch`,但可以用 `match`)。

2. 「往後收相鄰屬性區段」失敗後從「那個屬性區段之後」繼續,長疊屬性後面接不上方法時是平方級
severity: major
   blocking: 是——〈用詞〉寫「線性」、S20 要求耗時成長不超過 6 倍,但 S20 的輸入全是收得成方法的成功案例,量不到失敗那條路。
   - spec 段落:〈用詞〉測試方法、S20。
   - 引句:「哪一步對不上就不算這個測試方法,從那個屬性區段之後繼續找;認到了就從方法結尾之後繼續找,已經收進某支方法的屬性區段不再當起點」
   - 問題:「已收進某支方法的不再當起點」只在認到方法時生效。失敗時只前進一個區段,下一個起點又把剩下的整疊重收一次。
   - 實跑(照 spec 字面寫的簡化模擬,每個區段當起點、往後收相鄰區段):輸入是 n 行 `[TestCase(i)]` 後接 `int field;`。

     | n | 相鄰區段往後跳的次數 | 耗時 |
     |---|---|---|
     | 2000 | 1,999,000 | 0.24 秒 |
     | 4000 | 7,998,000 | 0.96 秒 |
     | 8000 | 31,996,000 | 3.86 秒 |

     放大 2 倍耗時變 4 倍。
   - 外推:2 萬行約 24 秒;`_TG_MAX_LINES` 是 10 萬行,約 10 分鐘,推送閘等於卡死。
   - 「後面接不上」的情況:欄位、抽象或無本體方法、回傳型別寫法掃描器沒列到。
   - 修法:失敗時直接跳到那一疊的結尾。S20 補一筆「2 萬個 `[TestCase]` 後接 `int x;`」。
   - 佐證 file: `scripts/lumos:69086`(Kotlin `_tg_functions` 沒有這種多區段往後收,所以現有 Kotlin 效能測試涵蓋不到)。

3. 主詞往回收的字元集漏了 `>` 與引號,字串常值與泛型呼叫當主詞時主詞錯誤
severity: major
   blocking: 是——spec 承諾的偵測(實際值是常值、分組鍵)在常見寫法上失效。
   - spec 段落:〈用詞〉主詞、〈範圍〉第 3 項實際值是常值、S7。
   - 引句:「識別字、`.`、`?.`、`!`、`this`、`base`、`new` 照收,碰到 `)`、`]`、`}` 用括號表跳到配對的左邊照收」
   - 問題:`"` 與 `>` 不在可收集字元裡,往回掃遇到就停。
   - 輸入→錯誤輸出(照 spec 演算法推演,實作尚不存在):
     - 字串常值主詞:`"x".Should().Be("x");`。判讀文字是 `"   ".Should()`,第一個字元就是 `"`,主詞為空字串,所以「主詞是常值」不成立。
       - 後果:AI 把 `sut.Name.Should().Be("x")` 改成 `"x".Should().Be("x")`,`tq/assert-weakened` 的「實際值是常值」條不觸發。
       - spec 用詞明寫常值含字串、字元,只舉了數字的例子,實作者照例子寫會漏。
     - 泛型呼叫主詞:`provider.GetService<IFoo>().Should().NotBeNull();`。`)` 跳到 `(`,再往左是 `>` 而停,主詞變成 `()`。
       - 後果:`GetService<IFoo>()` 與 `GetService<IBar>()` 兩句分組鍵相同,配對順序可能錯位。
   - 補法:主詞往回收要明寫「遇到 `>` 時回到配對的 `<` 與前面的識別字」與「引號包住的字串、字元整段收」。

4. 計劃自己寫的〈哪些測試要判〉字面會讓類別層級的 `[Ignore]` 漏報
severity: minor
   blocking: 否——現有程式結構可以化解,但字面有岐義,只是一句要補明。
   - spec 段落:〈範圍〉第 4 項、S4、預期值表。
   - 引句:「只有 `ifs` 或 `cls` 變了(本體與屬性都沒動)→ 只判 `tq/not-run`;四樣都沒變 → 不判。」
   - 問題:S4 與預期值表要求「類別上新加 `[Ignore("x")]` → `tq/skip-added`」。字面上類別屬性只動 `cls`,只判 `tq/not-run`,`tq/skip-added` 不會跑。
   - 現況對照:`_tg_hit_cands` 是整檔跑 `_tg_test_hits`、比身分次數,不經逐函式的 `_tg_fn_cands`,所以照現有結構 skip-added 不受這個閘影響。但計劃寫成「只判 `tq/not-run`」,實作者可能把整支 `_tg_fn_cands` 的閘一併套在 skip-added 上。
   - 補法:寫明「跳過類(`tq/skip-added`、`tq/timeout-raised`)走整檔的次數比對,不受這條限制」。
   - 佐證 file: `scripts/lumos:69836`(`_tg_test_rules` 先 `_tg_hit_cands` 再逐函式 `_tg_fn_cands`)。

5. 誠實層「同一段範圍」的前提在 lint-new 與代碼審兩個呼叫端不成立
severity: minor
   blocking: 否——被誤當成「已比對」的只有主線帶進來的別人的檔,不是本分支自己的。
   - spec 段落:〈範圍〉第 7 項。
   - 引句:「三個呼叫端(`cmd_test_guard`、`lint-new` 文字輸出、`_codeloop_unseen_step` 的 guard 格)都用自己傳給 `_unseen_files` 的同一段範圍與同一個截止時間呼叫它,所以「沒比過」清單跟它判的是同一段範圍。」
   - 問題:只有 `cmd_test_guard` 是 `_tg_start(...)` 之後的 `used..tip`,跟 `_tg_analyze` 同一段。lint-new 傳 `diff_range`,代碼審傳 `_codeloop_disp_range` 算出的範圍,實際比對卻是 `_tg_start(start, tip)` 的分岔點到 tip。
   - 輸入→錯誤輸出:把主線合進分支再推,`diff_range` 帶進主線上別人新增的 `X.cs`(有 `[Fact]`)。`_tg_cs_compared` 判它「比過」所以不列「沒比過」,但 `_tg_analyze` 的範圍不含它。
   - 佐證 file: `scripts/lumos:51727`、`scripts/lumos:106372`、`scripts/lumos:55979`、`scripts/lumos:70798`。
   - 補法:`_tg_cs_compared` 內部也先過 `_tg_start`,或明寫只在 `cmd_test_guard` 保證同範圍。

6. `_tg_cs_compared` 的截止時間檢查沒寫進逐檔迴圈,而且 C# 額度被正式碼吃掉
severity: minor
   blocking: 否——只是超時與可放行候選,不是錯結果。
   - spec 段落:〈範圍〉第 1、7 項。
   - 引句:「截止時間過了、git 失敗、任何例外都回 `None`(全部照列,寧可多講),不往外丟」
   - 問題一:`_UNSEEN_BUDGET` 是 20 秒,`_tg_cs_compared` 對每個改到的 `.cs`(含正式碼)都要剝註解字串。
     - 實跑 5MB 的剝掃:一般程式約 0.4 秒,每 3 個字元一個內插字串開頭的病態輸入約 1.1 秒。
     - 套到 200MB 額度約 16 到 44 秒,超過 20 秒預算。
     - spec 沒寫「逐檔檢查截止時間」,只有 `_tg_read` 收到 deadline。
   - 問題二:C# 那筆額度(同 `_TG_MAX_TOTAL`)是所有改到的 `.cs` 共用。大量產生碼排在 `Tests/` 前面就會把測試檔擠成 `TOOLARGE`,再因路徑像測試而列 `tq/too-large`。擠掉的順序取決於 git 的路徑排序。
   - 補法:逐檔檢查截止時間;讀取先讀路徑像測試的。

7. `#if` 條件文字沒說要正規化,換行符號轉換會觸發 `tq/not-run` ④
severity: minor
   blocking: 否——可放行,影響面小。
   - spec 段落:〈用詞〉`#if` 分支、〈範圍〉第 5 項 `tq/not-run` ④。
   - 引句:「前置處理指令照堆疊算,每個測試方法記包住它的分支條件清單:`#if A` 記 `A`」
   - 問題:CRLF 檔裡條件字串帶不帶行尾 `\r` 沒寫。EOL 正規化的提交(常見)讓舊版 `DEBUG\r`、新版 `DEBUG`。④「這個條件是這次才有的」判成新增,於是整檔用 `#if DEBUG` 包的測試全部誤報。
   - 補法:條件文字去頭尾空白(含 `\r`)後再比。
   - 佐證:`'\ufeff'.isspace()` 是 False,檔首有 BOM 時第一行的 `#nullable`、`#if` 也不會被「去掉行首空白後以 `#` 開頭」認成指令行。影響只限第一行。

8. `.verified.` 判成快照不限路徑,會改變 Kotlin 專案的行為
severity: major
   blocking: 是——spec 宣稱 Kotlin 行為不變(S23 `[keeps]`),但新增了一類會擋推送的候選。
   - spec 段落:〈範圍〉第 1 項、第 6 項。
   - 引句:「`_tg_kind` 先判檔名含 `.verified.` 而且不在 `_TG_IMG_NOT` 排除目錄的回 `image`(第 6 項;`Foo.verified.cs` 也算快照)」
   - 問題:現有 `image` 分支要求 `_rg_is_test_path(p) or _TG_IMG_DIR.search(p)`(測試路徑或 screenshots 之類目錄)。新規則只看檔名,不看路徑,也不看專案有沒有 C#。
   - 輸入→錯誤輸出:Android 專案改 `app/src/main/resources/seed/user.verified.json`(`verified` 是普通英文字)。現況 `_tg_kind` 回 `None`;照 spec 變成 `image`,產生一筆 `tq/snapshot-changed`,新增告警閘 block 模式下擋推送。
   - 補法:`.verified.` 加上「在測試路徑或同目錄有 `.cs`」的條件,或只在宣告了 C# 測試平台的專案才認。
   - 佐證 file: `scripts/lumos:68909-68925`(`_tg_kind` 現有 image 判法)。

---
最嚴重 severity: major;blocking 共 4 條(#1、#2、#3、#8);第二輪各組驗收:一(過)、二(過)、三(沒過)、四(沒過)、五(過)、六(部分過)、七(過)、八(過)。

我實跑的暫存目錄 `/tmp/lumos-seat-work/CSharp測試比對第二版/邊界-sonnet` 已照整行字面指令刪除,沒有改 repo 裡任何檔。
