severity: major

我逐節讀完 642 行,並把需要實跑的片段在臨時目錄用 ast-grep 0.51.2 和 git 2.39.2 實跑過(臨時目錄已刪)。

1. 「改到」的 (a) 條文與 S32 預期值表的 using 列互相矛盾
severity: major
blocking: 是 — 實作者照條文寫,會讓 S32 的「只改檔頭 `using` → 只有 unseen」那一列紅;照預期值寫,條文 (a) 又變成空話。
引句:「(a) 任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版)」
- 照這條,「舊版剖得出、新版剖不出」時,新版的任何一條新增行(含 `using` 行)都落在剖不出的那一版,(a) 成立,要擋。
- 預期值表 S32 第一列(「改的行在某支測試方法本體裡;另一次只改檔頭的 `using`」)卻要求後者「只有 unseen」,同一支檔的 S32 子案例也得到相反結論。
- 〈依據來源〉第 8 列又說「丙(用語法樹殘留範圍)範圍不準」所以不用。要讓 `using` 列成立,只能回頭用語法樹殘留範圍,等於把已否決的丙版放回來。
- 兩邊必須裁一邊:要嘛條文限定「剖不出那版的哪個範圍」,要嘛預期值表那列改成擋。
- S38 引用同一段條文,一併受影響。

2. 規則包的 `syntax-error` 寫成「沿用」選擇點那條,照抄會把合法 C# 判成剖不出
severity: major
blocking: 是 — 沿用字面最省事的做法是複製選擇點的檔,而那份規則裡有 3 條非 ERROR 的啟發式。
引句:「這份的語法錯誤規則沿用選擇點那批的 `syntax-error`,即 `_CHOICE_SYNTAX_RULE`」
- 範圍 2 另一處寫「`rules-syntax/` 的 ERROR 節點規則」,兩句對不上。
- `git -C /Users/enzo/harness/lumos-csharp-l2b show cdd0f361d:configs/ast-grep/csharp-choice/rules-syntax/error.yml` 除了 `kind: ERROR`,還有 `declaration_expression`、`assignment_expression`、`binary_expression`(含 `generic_name`)和 `cast_expression` 四種形狀。這些是給「選擇點與它重疊就略過」用的。
- 我把該檔原樣放進臨時目錄,對這個樣本跑 ast-grep(檔名為臨時檔):

```
[Fact] public void T1() { var n = (count) - 1; Assert.Equal(1, n); }
[Fact] public void T2() { Assert.True(a < b, c > d); }
[Fact] public void T3() { var x = (a) + b; }
```

- 三處都命中 `syntax-error`:`(count) - 1`、`a < b, c > d`、`(a) + b`。
- 這三種都是合法 C#。若比對照抄,整支檔會得到 `cs-parse-error`,改到本體就被 `tq/unparsable` 擋下,每次都要放行。
- 計劃必須寫明比對包只放 `kind: ERROR`,不放那三條,並加一個樣本(`(count) - 1`)釘住。

3. 識別名的「類別路徑」做不出來:規則包切什麼沒列,file-scoped namespace 實測不被範圍包含
severity: major
blocking: 是 — 識別名是所有比對規則的鍵,命名空間、泛型與參數正規化的取法不定,不同實作者會得到不同鍵。
引句:「類別路徑含命名空間(同檔不同命名空間的同名類別不相撞)」
- 規格寫「規則包 YAML 只切出全部方法與它們的屬性」,但沒有任何一處列出 `tg-` 規則清單,也沒寫各規則回哪些節點和變數。需要的至少有類別與 struct、record、namespace、`#if` 分支、modifier、base list、呼叫與引數、參數清單、`return` 與直屬關係。
- 實測 file-scoped namespace:
  - `namespace A.B;` 的 `file_scoped_namespace_declaration` 節點只涵蓋那一行(1-1 行),後面的 class 不在它的範圍裡。
  - 若類別路徑用範圍包含來推,`namespace X { class A }` 改成 `namespace X; class A`,識別名會從 `X.A.M` 變成 `A.M`。
  - 預期值表 S14 有「stryker 3e71d7742f 改成檔案範圍命名空間 → 不報」,得靠 `_tg_renames` 的本體簽名配對補救;簽名是否對縮排不敏感,規格沒寫。
- 泛型類別 `Outer<T>`:類別名後的型別參數算不算路徑,沒寫。
- 參數型別正規化只寫了「去空白、去 `global::`」,沒定這幾種:
  - 帶屬性的參數(NUnit 的 `[Values(1,2)] int x`)。
  - 元組型別 `(int, string) t`。
  - 帶逗號的泛型 `Dictionary<int, string>`。
  - `this`、`scoped` 之類的修飾字。
  - 預設值裡含逗號的字串。
- 同一組 `metaVariables.multi` 會把逗號分隔符一起帶回,引數那段有寫要濾掉,參數清單沒寫。

4. 範圍 8 第一條(unseen 不經 `_unseen_files`)與範圍 1 / 範圍 9 的設計互相矛盾,會重複計數
severity: minor
blocking: 否 — 只影響誠實層的計數與去重,不影響擋不擋。
引句:「這類 unseen 由 C# 比對自己產生,不經 `_unseen_files` 的副檔名篩選」
- 範圍 8 寫的理由是「`.cs` 進了 `_TG_SRC_EXTS` 之後就不會出現在那裡」。
- 但範圍 1 改成呼叫端傳的副檔名集合不含 `.cs`,只用 `seen_files` 扣比過的檔。
- 所以剖不出、太大的 `.cs` 不在比過清單裡,`_unseen_files` 照樣會回它(沒有原因碼),C# 自己的 unseen 也有一筆。
- 兩邊合併的去重鍵沒定(範圍 9 第 203 行只寫「併入」),S26 的「印 1 支沒檢查到(cs-parse-error 1)」可能多算。

5. 誠實層的「測試檔 / 正式碼」分類仍照路徑,「全部比過就不印」永遠達不到
severity: minor
blocking: 否 — 只造成提醒雜訊,但會讓 S26 與 S45 的斷言在真實專案無法成立。
引句:「C# 測試檔都比過就不印測試檔那半」
- `file: scripts/lumos:88259` 的 `_unseen_files` 用 `_choice_is_test(path, layout)` 依路徑判 test 或 main。
- 在 `tests/` 底下的輔助檔、fixture 或 builder 沒有測試屬性,不進比對、不在比過清單,每次改到都被列成「測試檔沒比過」。
- 內容無法嚴格解碼的非測試 `.cs`(例如 CP1252 或 Big5 的舊正式碼):範圍 1 第 3 步先嚴格解碼才分類,解碼失敗就直接歸 `cs-unreadable`(範圍 8)。所以舊編碼的非測試 `.cs` 也被當成測試檔無法讀。
- UTF-16 無 BOM 的 ASCII 檔反過來解得開(NUL 是合法 UTF-8),走 `tq/unparsable`,不是 `cs-unreadable`,所以 S45 的 `u16.cs` 只涵蓋有 BOM 的那種。
- 規格沒給「無法分類」的 `kind` 值,S36 只處理沒有測試方法的正式碼。
- 要補的決定:無法分類時用 latin-1 之類的寬鬆解碼只做屬性掃描,或 unseen 的 `kind` 標未知。

6. 自訂屬性宣告的 `git grep` 預篩比不中冒號後換行的寫法,測試檔會靜默被丟掉
severity: minor
blocking: 否 — 影響罕見寫法,但失敗方式是無提醒的漏檢。
引句:「命中檔再用 Python 正則跨行確認是類別宣告、取出屬性名」
- 規格宣稱樣式只比冒號那一段,所以跨行也會命中,但這只對冒號在後一行開頭成立。
- 我用規格的原樣 POSIX 樣式,對 git 2.39.2 實跑 `git grep -z -l -E`。
- 命中:`class A : FactAttribute`、`class B⏎ : FactAttribute`、`class F:FactAttribute`、`: Xunit.Sdk.FactAttribute`、`: global::Xunit.FactAttribute`、帶 BOM 的檔、中文檔名、`Foo.CS`(要 `:(icase)` 才中)。
- 不命中:
  - `class C :⏎ FactAttribute`(冒號在行尾、基底型別在下一行)。
  - `class H : /* c */ FactAttribute`。
  - `class I : // c⏎ FactAttribute`。
  - UTF-16 編碼的宣告檔。
- 只掛這種自訂屬性的測試檔,結果是「不是測試檔」,連 unseen 都不出。
- 規格的自檢樣本 S42 沒有這幾種。
- 補充:`git grep -z -l <sha>` 的輸出每筆帶 `<sha>:` 前綴,規格沒寫要剝。

7. 改名與搬移的方向只寫了一半
severity: minor
blocking: 否 — 都是少見的操作,且有放行逃生口。
引句:「舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs`」
- 反方向沒寫:`FooTests.cs.disabled` → `FooTests.cs`(重新啟用)。
  - 範圍 1 只寫讀「改動清單裡的 `.cs`」,舊路徑副檔名不是 `.cs` 時,舊版位元組讀不讀沒說。
  - 若不讀,所有舊測試都成了「新測試」,原本帶 `[Ignore]` 的每支都會被 `tq/skip-added` 擋下(「新測試一出生就無條件跳過也報」)。
- 搬進規則包樣本夾:範圍 1 寫「C# 分流前先套 `_RULEPACK_SAMPLE_RE`,命中的不比」,沒說套新路徑、舊路徑還是兩邊。
  - `_tg_kinds` 對 Kotlin 是任一邊是測試檔就算。
  - 若 C# 只套新路徑,把測試檔搬進 `configs/ast-grep/x/samples/`(R100)就整支消失,連整檔刪除提醒都沒有。

8. `.CS` 大小寫只在 `git grep` 與 `_tg_kind` 補了,沿用的函式仍分大小寫
severity: minor
blocking: 否 — 多半是大寫副檔名加二進位檔加剖不出三個條件同時成立,但失敗是靜默的。
引句:「副檔名大小寫不分(`Foo.CS` 照比),`_tg_kind` 的 C# 判法與 `_unseen_files` 一致用小寫比(照 `_testmap_ext`)」
- `git -C /Users/enzo/harness/lumos-csharp-l2b show cdd0f361d:scripts/lumos` 的 `_choice_binary_changed`:用 `f[0].endswith(exts)`,`exts` 是小寫 `.cs`。
- 同檔 `_choice_lang_of` 的說明明寫「大小寫照 git 路徑樣式」比。
- 規格範圍 2 說二進位判定用 `_choice_binary_changed`。
- `Foo.CS` 若含 NUL 或 `-diff` 屬性,而且某一版剖不出:二進位集合不含它,(c) 不成立。(a)(b) 又要增刪行,取不到,最後判成沒改到,只列 unseen。
- 增刪行用的 hunk 取法(`_kt_sit_hunks` 只收 `*.kt`)規格也沒指名、沒寫 pathspec 是否分大小寫。範圍 8 的 (a)(b) 需要舊版行號,`_notelines_parse_hunks` 有 `o`,但規格沒指名哪個函式提供。
- `_RULEPACK_SAMPLE_RE` 的 `\.cs$` 也分大小寫(見 `file: scripts/lumos:69807`)。

9. 兩次整棵樹的 `git grep` 與逐檔讀取沒有截止時間與失敗歸屬;起點是空樹時沒寫
severity: minor
blocking: 否 — 小專案感覺不到,大專案或新分支才會在 block 模式整次擋下。
引句:「回傳碼 0、1 算掃完,≥2 當比對出錯。」
- 規格只對 `git grep` 寫了回傳碼歸屬,沒寫逾時怎麼辦。
- 範圍 2 的「六成」從開始掃描才算。之前兩次整棵樹的 `git grep` 與兩版逐檔讀取吃掉的時間,不受那個預算保護,最後只能由後處理的 `TimeoutError` 記成沒跑完。這正是六成設計要避免的整次沒跑完。
- Kotlin-only 的推送(改動清單沒有 `.cs`)會不會也跑這兩次 `git grep`,沒說。S24 只說不需要 ast-grep。
- 起點是空樹:
  - `_lint_new_guard` 的 `no_baseline` 路徑只印不擋。
  - 範圍 1 讀整個 repo 的 `.cs` 當新增,走分類讀取與掃描,成本與是否略過規格沒寫。
  - 我實測空樹 sha 對 `git grep` 回 rc=1、無輸出,所以預篩那步本身不會出錯。

10. `seen_files` 與 `_sc_changed_files` 的路徑正規化不同,非 ASCII 名稱可能扣不掉
severity: minor
blocking: 否 — 非 ASCII 檔名只有在樹裡存在 NFD 寫法時才發生,結果是誠實層多唸一次「沒比過」。
引句:「`cmd_test_guard` 那處用 `_tg_analyze_full` 帶回的比過清單」
- `file: scripts/lumos:17255`:`_sc_changed_files` 對路徑做 `nfc()`。
- `file: scripts/lumos:58339`:`_tg_changes` 回原字、不做 NFC。
- `seen_files` 來自後者,`_unseen_files` 的路徑來自前者,用字串集合扣會對不上。
- 規格要寫成比對前兩邊都 NFC,或 `seen_files` 也走 `nfc()`。

11. 類別層級跳過只在含測試屬性的檔裡看得到,繼承型或 partial 的另一半漏掉
severity: minor
blocking: 否 — 是已知的內容分流取捨,但這條會被測試改弱的人直接用上,值得寫進 `_TG_LIMITS`。
引句:「是不是測試檔看內容:新舊兩版任一邊切得出至少一支測試方法就算」
- 範圍 4 的類別層級 `[Ignore]` / `[Explicit]` 要在被判為測試檔的檔裡才看得到。
- 兩種情形整檔沒有任何測試屬性,所以不進比對、不進 unseen:
  - 衍生 fixture:`[TestFixture] class Derived : Base {}`,測試全在 Base。
  - `partial` 的另一半只有 `[TestClass]` 或 `[Ignore]` 的宣告、沒有方法。
- 在這兩種檔加 `[Ignore]`,整個類別的測試被關掉,既無候選也無提醒。
- 〈不做〉與 `_TG_LIMITS` 的 C# 抓不到清單沒列這條。

12. `#if` 把屬性清單切開時,「包住」的判定做不出,而且會誤判有 Skip=
severity: minor
blocking: 否 — 只在 `#if` 夾在屬性中間時才發生,影響單一測試。
引句:「巢狀 `#if` 的條件是外層與內層的且」
- 我實測樣本:

```
#if NET6_0
  [Fact]
#else
  [Fact(Skip="x")]
#endif
  public void T1() {...}
```

- `method_declaration` 的範圍從 `#if` 那行開始,涵蓋兩條屬性。
- `#if NET6_0` 不是任何 `preproc_if` 祖先節點,只有 `#else` 變成 `preproc_else`。
- 若照「`preproc_if` 祖先」推,方法被誤判成沒被包住。
- 方法的屬性清單同時含 `[Fact]` 與 `[Fact(Skip="x")]`。範圍 4 的「方法上所有屬性比 `Skip=`」會把這支判成無條件跳過,但那條在 `#else` 分支,實際是條件式。
- 另外 `#if` 夾在類別標頭中間(`#if X public class A { #else public class B { #endif`):我實測會出 `syntax-error`,整支檔剖不出。
- 這與範圍 1 的序號規則(`#if`/`#else` 兩邊各有一份的同名方法)是不同形狀,規格沒寫這種怎麼辦。
- 其餘 `#if` 包住整個方法、`#elif`、`#else` 巢狀的形狀實測有正確祖先節點(`preproc_if` 套 `preproc_elif` 套 `preproc_else`),範圍 5 的「前面各支否定加本支」可由祖先鏈推出。

其他逐項(已讀,無 finding)
- 剖不出的檔:`$@"""` 與缺 `;`、缺 `}` 實測都出 `syntax-error`,不是 MISSING 節點,`kind: ERROR` 夠用。
- 含 NUL 的檔:實測 `kind: ERROR` 命中,而 `_choice_decode` 對 NUL 解得開,範圍 8 的說法成立。
- BOM:`_choice_decode` 會去掉。
- CRLF:只轉 `\r\n`;單獨 `\r` 與 U+2028 行號與 git 的 `\n` 計數一致(ast-grep 實測 `cr.cs` 全在第 1 行)。
- 超大檔、超長行、巢狀類別輸出爆量:規格已用結構化 `cs-scan-timeout` 處理,我沒有新發現。
- `partial` 類別跨檔、改名加改內容、整檔刪除:前三個由 `_tg_renames` 的本體簽名配對與甲乙規則涵蓋。
- 引數與 `Skip.If` 的正則細節:不在我這個鏡頭,沒審。
- 子一範圍:沒有發現。

實務隱患逐類
- 金流、對外送出、不可逆:同意「已排除」。比對只讀 git 物件、寫自己的暫存夾;上線那步沒有新動作。
- 守衛面:這份改的是推送前的閘,風險在(a)擋太多(第 2 條、第 3 條)與(b)靜默漏檢(第 6、7、8、11 條)。
- 併發與暫存:規格寫了 `work` 槽與 `_lint_new_clean_stale` 的新分支,我只確認函式與 `_LINT_WT_REG` 存在,沒有新發現。
- 效能與記憶體:第 9 條。
- 圖譜鏡頭:`Systems/test-guard` 的「比對出錯不放行」被這份刻意偏離,規格已在〈舊否決比對〉與〈落地順序〉寫了部分偏離與 `decision-add`,不另報。

最嚴重等級:major;blocking 共 3 條(第 1、2、3 條)。
