severity: major

第二輪的語言表、`_tg_cs_call_parts`、`_tg_cs_split_expected`、`_tg_cs_compared` 我都試著打穿,多數對得上。有兩處照字面實作會做錯,另有幾處銜接不一致。

## Findings

### 1. 屬性名比對改成 `re.search`,把名字中段的 `Test`、`Fact` 都放進來,跟〈不做〉和天花板 11 互相矛盾
- spec 位置:〈用詞〉C# 測試檔(第 48 行)、〈不做〉自訂測試屬性(第 128 行)、〈天花板〉第 11 點。這是 r2C7/r2B14 的修法。
- 問題:`_cs_test_attr_pattern()` 的樣式左邊沒有錨點,尾端只有前瞻 `(?=[\s(\],])`。`re.search` 會從名字中間任一位置起配。
- 結果一:`[SlowTest]`、`[IntegrationTest]`、`[MyTest]`、`[FooTestCase]`、`[AnotherTestMethod]` 全被當成測試屬性。〈不做〉明寫 `[SlowTest]` 不認。
- 結果二:命名空間超過 8 段的名字也被認出來,天花板 11 說「9 段以上認不到」。
- 這會讓 S1「沒有測試屬性的檔不產生候選」在帶這類屬性的檔上失效。
- 實跑:`python3.14`,用 importlib 載入 `scripts/lumos` 後執行 `re.search(m._cs_test_attr_pattern(), n + "]")`:
  - `MyTest`、`IntegrationTest`、`SlowTest`、`AnotherTestMethod`、`FooTestCase` 都回 True。
  - `a.b.c.d.e.f.g.h.i.Fact`(9 段)回 True。
  - `re.fullmatch` 全回 False,因為前瞻不吃字元。
  - 正解是 `re.match`(左錨、不需右錨)。
- file: `scripts/lumos:6695` 樣式本體(`_cs_test_attr_pattern`)。
- file: `scripts/lumos:6687` `_CS_RE_NS_SEGS_MAX = 8`。

引句:「名字比對用 `re.search(_cs_test_attr_pattern(), 名字 + "]")`」
引句:「名字不以 `Fact`、`Theory` 結尾的認不到,這支方法不比」

severity: major
blocking: 是——照字面實作,自訂屬性會被當測試比,而且 8 段上限的行為跟 spec 另外兩處說法相反。

### 2. 掃描器「對不上就從那個屬性區段之後繼續」在疊屬性後接非方法時是平方級
- spec 位置:〈用詞〉測試方法(第 51 行)。
- 問題:「已收進某支方法的屬性區段不再當起點」只寫在成功路徑。失敗時規則是從失敗的那一個屬性區段之後繼續找。
- 輸入:2 萬個 `[TestCase(i)]` 疊在一起,後面接 `public abstract void A();`、屬性、或介面方法宣告(成員宣告不收,不成方法)。
- 過程:每個屬性區段都是測試屬性,每個都當一次起點。每次往前、往後各收一遍相鄰屬性區段,收到全部才發現後面不是方法,然後只前進一格。
- 工作量約 n²/2 = 2×10^8 次區段跳躍,純 Python 要數分鐘。
- 輸出:卡住,而且 `_tg_cs_functions` 沒有 deadline 檢查,是原子呼叫。
- 這跟「線性、不設條數上限」的承諾衝突,也在推送前的熱路徑上。
- S20 只測成功路徑(疊屬性後接合法方法)。
- 修法:失敗時跳到這一串相鄰屬性區段的尾端之後,並在 S20 加這個失敗形狀。

引句:「哪一步對不上就不算這個測試方法,從那個屬性區段之後繼續找」

severity: major
blocking: 是——spec 自己的線性保證在這個輸入下不成立,照字面實作會讓推送閘卡死。

### 3. 共用函式裡沒進語言表的幾行,會把 Kotlin 規則漏到 C# 上(r2A1/r2A5 銜接處)
- spec 位置:〈範圍〉3 對照表(第 89 行)宣稱「規則函式只照表呼叫」。但 `_tg_fn_cands` 與 `_tg_fn_findings` 裡有幾行沒登記。
- file: `scripts/lumos:70366` `_TG_EXPECTED_ANN.search(f["annot"])` 會對 C# 的 `annot` 跑 Kotlin 的 `\bexpected\s*=`。
  - `annot` 保留字串內容,所以 `[InlineData("expected = 1")]` 或 `[Fact(DisplayName = "returns expected = x")]` 新出現時,會多一條 Kotlin 版的 `tq/skip-added`。
  - 身分是 `k\x00expected=`,跟 C# 自己的跳過規則並存、重複報。
- file: `scripts/lumos:70338` `kf = dict(f, raw=_tg_strip(f["raw"], keep_strings=True))` 與 `scripts/lumos:70339` 的 `_tg_ws_keep_strings(kf["raw"][a:b])` 也沒進語言表。
  - 它們要求 `raw` 與 `mbody` 同座標(註解寫「位置同 mbody」)。
  - Kotlin 的 `mbody` 從宣告行開始(`scripts/lumos:69122` 附近 `seg_s = slines[decl:e]`)。
  - spec 把 C# 的 `mbody` 改成「只含方法本體,不含參數列」,卻沒定義 C# 的 `raw`。
  - `_tg_line_of`(`scripts/lumos:69947`)是 `f["decl"] + bisect(nls, pos)`。
  - .NET 預設的 Allman 排版(`{` 在下一行)下,`decl` 行與 `mbody` 起點差一行,所有靠它算行號的規則(self-compare、mock-echo、dangling、not-run)行號少一行。
  - 如果實作者把 `raw` 做成整支方法,`kf["raw"][a:b]` 會取到錯的字。

引句:「`mbody` 只含方法本體,不含參數列」

severity: minor
blocking: 否——前者是可放行的重複候選,後者是行號偏移或需實作者自行補定義,不改判定本身。⚠ `raw` 若錯位會取錯字,spec 沒定義,我判不準實作者會怎麼做。

### 4. C# 的 `sig` 定義跟 Kotlin 的 `sig` 語意不同,`isig` 沒定義
- spec 位置:〈範圍〉2(第 75 行)。
- file: `scripts/lumos:69122` Kotlin 的 `sig` 是 `re.sub(r"\s+","",…)`,連字串內的空白也去掉。目的是讓搬進巢狀類別、多行字串跟著縮排的測試仍認得是同一支。
- file: `scripts/lumos:69123` `isig` 才保留字串空白,供 `_tg_fn_cands`(`scripts/lumos:70360-70361`)的「只差空白版面」分支用。
- spec 的 C# `sig` 是「去字串外空白」,字串內空白保留。
- 輸入:C# 11 原始字串 `"""…"""` 或逐字字串的測試,整類搬進另一層命名空間而被縮排。
  - `sig` 不同,`_tg_renames` 配不到,可能報成「刪一支加一支」。
  - 「只差空白版面」分支永遠不會走,整支被重判所有單一版本規則。
- 欄位表列了 `isig`,但全篇沒定義它。照 `prev["isig"]` 取值會 KeyError,或被實作成跟 `sig` 一樣。

引句:「`sig` 是回傳型別、參數列與本體去字串外空白後接起來」

severity: minor
blocking: 否——只影響縮排搬移後的雜訊與改名配對,不漏掉真的竄改。

### 5. 類別層變動重判 `tq/not-run` 會把舊測試的既有問題當新的報
- spec 位置:〈範圍〉4「哪些測試要判」(第 91 行)與 S12 表第 274 列。
- 〈範圍〉5 的 `tq/not-run` ①②③ 沒有「新寫或改過」的限定,只有 ④ 寫了「這次才有的」。
- 輸入:`[TestClass] public class T`,裡面早就有一支沒 `public` 的 MSTest `[TestMethod] void Legacy()`,本次只在類別加 `[Trait("C","X")]`。
- 預期:S12 說「類別只加一個 `[Trait]` 不會讓整類的舊測試重判」。
- 實際:`cls` 變了,只判 `tq/not-run`,而 ① 對 `Legacy` 成立,所以報一條。
- 類別改名、加 `partial` 也一樣,而且每支方法各一筆。S12 表那一列只用了公開、有 `[TestClass]` 的方法,蓋不到。

引句:「只有 `ifs` 或 `cls` 變了(本體與屬性都沒動)→ 只判 `tq/not-run`」

severity: minor
blocking: 否——可放行的重複候選,但跟條款本意不符。

### 6. `annot` 去掉所有空白後併成一行,`tq/timeout-raised` 會把資料列數字變動當逾時調大
- spec 位置:〈範圍〉2 `annot` 定義(第 75 行)與〈範圍〉4 `tq/timeout-raised`(沿用 `_tg_timeout_raised`)。
- file: `scripts/lumos:69590` `_tg_timeout_raised` 逐行比,要求該行含 `timeout`(不分大小寫),並取該行數字最大值。
- Kotlin 的 `annot` 是一屬性一行。C# 的 `annot` 去掉換行後整串一行。
- 輸入:`[Theory][InlineData(5000)][Timeout(1000)]` 改成 `[InlineData(6000)]`。
  - 同形、最大值 5000→6000,報 `tq/timeout-raised`。
  - 但 `Timeout` 沒變,是資料列變了。
- 反過來,舊版 `[InlineData(9999)]` 蓋住 `Timeout` 的調大,會漏報。

引句:「`annot` = 屬性區段原文(去字串外空白)加修飾字」

severity: minor
blocking: 否——可放行的誤報與少數漏報。

### 7. `_tg_analyze` 第一次 `_tg_read` 沒說要排除 `cs` 列,額度隔離的承諾無法成立
- spec 位置:〈範圍〉1(第 73 行)。
- file: `scripts/lumos:69731` `_tg_analyze` 開頭本來就對 `_tg_sort_changes` 回來的全部 `rows` 做一次 `_tg_read`。`cs` 種類會進 `rows`。
- file: `scripts/lumos:69764` `consumed` 也由同一份 `text` 算出。
- spec 說「另開一次 `_tg_read`」並承諾 C# 不算進 `consumed`、不擠掉 Kotlin 的額度,但沒寫「第一次讀要先把 `cs` 列濾掉」。
- 照字面只加第二次讀,`cs` 內容會被讀兩次、吃掉第一次的 `_TG_MAX_TOTAL`,兩個承諾都不成立。

引句:「另開一次 `_tg_read` 讀兩版,用自己的總量額度」

severity: minor
blocking: 否——spec 缺一句濾法,實作者很可能自己補上,最壞是額度被吃掉、Kotlin 檔被標 `TOOLARGE`。

### 8. 「三個呼叫端用同一段範圍」只保證清單與判定自洽,不保證跟實際比對的範圍一致
- spec 位置:〈範圍〉7(第 109 行)。
- file: `scripts/lumos:55976` lint-new 的實際比對範圍是 `_tg_start` 調整過的 `used..tip`。
- file: `scripts/lumos:51727` lint-new 文字輸出的 `_unseen_files` 收的是原始 `diff_range`。
- `_tg_cs_compared` 沿用後者,所以「已比過」的集合可能跟分析器真正讀的範圍不同。這跟 Kotlin 的 `_TG_SRC_EXTS` 整副檔名一刀切是同一類現況,不是新增的錯。
- 另外 `_tg_cs_compared` 在三個呼叫端各自批次讀一次全部變動的 `.cs`,加上分析器自己讀一次。在 `_UNSEEN_BUDGET = 20` 秒內(`scripts/lumos:106154`)讀完不保證,逾時全列「沒比過」。

引句:「都用自己傳給 `_unseen_files` 的同一段範圍與同一個截止時間呼叫它」

severity: minor
blocking: 否——只可能多列「沒比過」或少數範圍錯位,方向安全。⚠ 實際差多少取決於 fork 點位置,我沒造出會漏列的輸入。

## 第二輪各組驗收
- **組一(剝字串旗標):過。** `_strip_c_comments(…, csharp=True, keep_length=True, blank_strings=True)` 對 `'('`、`'"'`、`@"…"`、`$@"…"` 實跑,字串內容換成空白、引號保留、長度不變。
- **組二(`#` 行全抹):過。** `#region Don't touch`、`#warning "未收尾`、`#region Say "hi` 實跑都不污染後面的程式。
- **組三(掃描器細節):沒過。** 新洞是 #1(`re.search`)與 #2(失敗路徑平方級),另有 #4(`sig` 語意)。
- **組四(C# 自寫拆呼叫):過。** 沒找到會判錯的輸入。
- **組五(語言表):沒過(部分)。** #3 的共用行沒進表。
- **組六(誠實層落地):過(附 #7、#8 小缺)。** `_unseen_files` 呼叫端有三處、`_tg_test_rules` 元組六欄、四處拆解點、`_TG_LIMITS` 十四元素與分類的算術全部對得上。
- **組七(規則細節):過(附 #5、#6 小缺)。**
- **組八(文件與回頭行):過。** 計劃點名的七支測試都存在。

最嚴重 severity:major;blocking 共 2 條(#1、#2);第二輪組一、二、四、六、七、八過,組三、五沒過。
