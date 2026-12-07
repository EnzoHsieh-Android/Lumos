severity: major

我沒有正則原稿可以直接跑,所以照 spec 的形狀自寫了一份實作,連同 `_cs_strip_spans` 原碼(選擇點那批 cdd0f361d)一起複製到臨時目錄跑。測試資料是開源六專案 C# 裸倉庫裡含測試屬性的 1181 支 `.cs`,約 1.6 萬個測試方法。下面的數字是這份仿作的結果,不是 spec 的直接證據。

1. 連續屬性鏈的上限沒給下限,實測會漏掉真測試,S4 還會把上限往下壓
severity: major
blocking: 是 — 不改,實作者為了讓 S4 在 1 秒內過會選小上限,NUnit 專案裡掛很多 `[TestCase]` 的真測試會被判懸空擋下,這正是這份要解決的問題。
引句:「上限數字由實作量測定、寫進 S4 的測試,照 `KOTLIN_TEST_RE`、`JAVA_TEST_RE` 中段加長度上限的先例。」
- 範圍 2 要求後續屬性鏈用有界量詞,但 S1 與 S4 都沒給「至少要容納幾個屬性」的下限。
- 語料實測:連續屬性行最長 87(Sonarr 的 `455.cs`),其次 79、68(`449.cs`)、63(nodatime 的 `32.cs`)。
- 仿作鏈上限取 30 時,16453 個方法裡 140 個認不到,全是 nodatime 的長 `[TestCase]` 表。取 150 時剩 3 個,而且那 3 個是 `[property: …]` 目標屬性,本來就不該認。
- 時間隨上限線性放大:20000 行 `[Test]` 後面沒有方法,上限 30 要 0.15 秒,上限 100 要 0.45 秒。上限放到能容納 87 以上,又要守 S4 的「1 秒內」,可選的範圍很窄。
- 預期值表沒有一列驗「長鏈仍認得」,S4 也沒有。「1 秒」是絕對值,CI 四片同時跑時會抖。
- 補法:S1 加一列「N 個連續 `[TestCase]`(N 不小於 100)後接方法,仍認得」,並寫明上限下限。

2. S4 的三種病態輸入都在 200KB 以下,量不到「上限相乘」造成的放大
severity: minor
blocking: 否 — 不改也不會做出壞系統,只是 S4 守不住大檔,並且 `_lens_fallback` 沒有單檔時限。
引句:「單支病態檔(上萬行屬性後面沒有方法、屬性沒收尾)打斷不了;正則寫成會回溯的形狀時,每次健檢與推送前都會卡住。」
- 仿作上限取 150,三個變體:
  - 同一行塞 80000 個 `[TestCase(1)]`(約 1MB):4.9 秒。
  - 2000 組 `[Test]` 後接 500 個空白(約 1MB):2.9 秒。
  - 20000 組 `[Test]` 接 199 字的 `#` 行(約 4MB):3.2 秒。
- 這些都不是指數回溯,是「鏈上限 × 單段上限」乘出來的線性放大,S4 的三種形狀量不出來。
- `_lens_fallback` 對原文跑 `finditer`,只在檔與檔之間查時限。補法:S4 加一列「單行密集」或「長空白」的 1MB 輸入,或在 spec 寫明每個起點最壞步數的總上限。

3. 比對那份範圍 1 的那一句少了 `Attribute` 尾與命名空間前綴,跟這份的共用清單不一致
severity: major
blocking: 是 — 不改,比對那邊會依那一句只認「官方名加 Fact/Theory 結尾」,`[NUnit.Framework.Test]`、`[TestAttribute]` 這類寫法兩個讀者認的集合不同,而 S5 驗不出來。
引句:「這三條規則寫在常數旁的說明。」
- 這份範圍 1 要求三條規則(Fact/Theory 結尾、`Attribute` 尾與命名空間前綴、含 `TestMethod` 不算)都寫成常數旁的說明文字。常數本身只有 8 個名字,規則不在程式裡。
- 兩個讀者各自把規則實作一次,「不各抄一份」只對名字成立,對規則不成立。
- 兄弟計劃(這輪一起改的那一句):

file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md:80`

  該行寫「官方屬性名整個相等,加上名字以 `Fact`、`Theory` 結尾的」,沒有提 `Attribute` 尾與命名空間前綴。
- S5 只驗名字、`WindowsFact` 與前綴相符的別名,沒驗 `Attribute` 尾與命名空間前綴。
- 補法:規則做成同一個建構函式(例如 `_cs_test_attr_pattern()`),讓兩個讀者呼叫它;或兄弟那句與 S5 都補上這兩條。

4. 「官方名後面接 `\b`」擋不住 `.`,`[Test.Slow]` 這類會被收成測試
severity: minor
blocking: 否 — 失敗方向是多收,走到真跑才判沒證據,不會放過真的壞綁定。
引句:「官方名後面接 `\b`,不吃前綴相符的別名。」
- `\b` 在 `Test` 與 `.` 之間成立。屬性名最前面的 `Test.`(例如命名空間叫 `Test` 的自訂屬性)連同後面的 `.Slow` 會被屬性本體那段吞掉。
- 仿作輸入 `[Test.Slow] public void X1(){}` 回 `['X1']`,S6 沒有這一列。
- 同一個機制:官方名後面接 `Attribute` 尾與 `\b` 的次序,spec 字面寫反了。`Test\b` 後面不可能再接 `Attribute`,實作者得自己發現要寫成 `(?:Attribute)?\b`。
- 補法:改成「官方名後面只可接 `Attribute`、`(`、`]`、`,` 或空白」,並在 S6 加 `[Test.Slow]`。

5. 預處理指令那一條沒寫行尾(CRLF)與長度,表裡也沒有 CRLF 列
severity: minor
blocking: 否 — 不改,Windows 換行的 C# 專案可能讓整條預處理指令支援靜默失效,結果是漏認、被擋,不是放過。
引句:「依據:C# 預處理指令必須獨占一行,所以「整行 `#` 開頭」是精確的形狀。」
- 仿作用 `#[^\n]{0,200}(?=\n)` 時,CRLF 的 `#if` 例子能過。但 spec 只說「該行去掉前導空白後以 `#` 開頭」,沒說行尾怎麼判。
- 若實作者寫成 `#[^\n\r]*$` 加 `re.M`:`$` 在 `\r\n` 前不成立,整條預處理指令支援失效,只在 CRLF 檔案出現。
- 預處理那一行的長度上限也沒寫,超過就漏。
- 補法:S1 預處理指令那一列加 CRLF 變體,spec 寫明「行尾可為 `\r\n`、行長上限 N」。

6. 已知限制沒列到的幾種寫法
severity: minor
blocking: 否 — 失敗方向都是懸空被擋,與已知限制同方向;缺的是文件而不是行為。
引句:「存取修飾之後,`async` 與 `static`、`virtual`、`override`、`sealed`、`new`、`unsafe`、`partial`、`extern` 順序任意」
- 仿作實跑,都回空:
  - `[Test] async public Task X()`、`[Test] static public void X()`:修飾詞放在存取修飾前面,C# 合法,spec 的「順序任意」只管存取修飾之後。
  - `[Test] public abstract void X();`:`abstract` 不在清單。
  - `[Test] public async global::System.Threading.Tasks.Task X()`:回傳型別含 `::`。
  - `[method: Test]`:屬性目標。
  - 前面項目有兩層小括號,例如 `[Category(F(G(1))), Test]`。
- `[Test] public/**/void X()`:`_strip_fill` 把區塊註解整段刪掉(不補空白),`public` 與 `void` 黏成 `publicvoid`,認不到。
- 語料裡這幾種都找不到真實例,所以只是文件缺漏。
- 補法:併進「已知限制」一行。

7. 沒列進同步清單的讀者與算不進去的註腳
severity: clean
blocking: 否 — 核對後沒有行為問題。
- `_loose_declared_methods`(`scripts/lumos`,選擇點那批約 6926 行)讀 `method_re.pattern` 判斷是否以 `^` 開頭,不在 spec 的「同步清單」裡。只要組出來的 pattern 不以 `^` 開頭就不受影響。已讀,無 finding。
- `_raw_test_titles` 讀 `comment_strip`,只用在字串標題型(JS 與 Dart),C# 不走。已讀,無 finding。

各節核對結果:
- 摘要、白話、為什麼:已讀。「落成常數、兩個讀者從它組出」只對名字成立,見 finding 3。
- PRIOR-ART、RETIRE-IF:已讀。選擇點那批 `_cs_strip_spans` 認 `$`、`$$`、`$@`、`@$`、逐字與原始字串,實跑認得。字元 `'"'` 處理正確,`#region` 裡的撇號與引號只影響同一行。
- 現況表:逐項核對與原碼相符。
  - `_LENS_IDENT_RE` 只認 ASCII。
  - `_anchor_migration_hint` 在沒有 `file_name_match` 時回空字串。
  - `_platform_name_files` 先剝再比。
  - `_apply_test_overrides` 只換 `method_re`。
- 範圍 1:見 finding 3。
- 範圍 2:
  - 逗號合併的括號配對跳過,`[Category(Test.Slow)]` 實測回空,正確。
  - 屬性引數巢狀一層的規則,在剝字串後的路徑上沒問題。
  - `_lens_fallback` 走原文,逐字字串結尾是反斜線時會漏,屬已知的原文路徑限制。
  - 泛型、修飾順序、partial 都能實跑。
  - 非 ASCII 方法名(`加總`、`Ünï`)認得。
- 範圍 3:`Systems/test-profile-multiplatform` 是落點,`Systems/bound-tests-gate` 不改的說法成立(沒有講 `TEST_METHOD_RE` 的行)。
- 落地順序、不做、回退:已讀,無 finding。REVISIT 指向的 `configs/ast-grep/csharp-choice/rules-choice/api.yml` 只在選擇點那批,主線沒有,符合描述。
- 〈要人裁〉第十一項與第十八項在總綱存在,內容對得上。「十一甲」只在這份與兩份兄弟出現,總綱沒有這個寫法,但〈用詞與出處〉有說明簡寫,不算壞引用。
- 預期值表:S1、S6 各列用仿作逐列跑過。基本列、巢狀方括號、`#if`、泛型、CRLF、`@$`、四引號原始字串、`[Category(Test.Slow)]` 的預期都符合。
- 條款 S1–S6:`t_lumos_module_level_regex_loads_on_old_python` 與 `_re_has_new_syntax` 在主線存在。`m.TEST_METHOD_RE.findall` 的單一擷取群組測試只在選擇點那批的 `test_lumos.py`,主線沒有,與「這份在那批之上改」一致。

實務隱患逐類:
- 金流、對外送出、不可逆:排除理由成立,只改正則與設定列。
- 守衛面:這份擴大「判為存在」的範圍,不會放過懸空的綁定。多收的方向(`[Test.Slow]`、`#if false` 區塊裡的測試)會在真跑時被擋。圖譜鏡頭的 `bound-tests-gate` ★INVARIANT★(懸空、方法名不合法、證不出跑過都擋)不影響:這份只改存在性判定的集合,真跑與 rc 判定不動,方法名非 ASCII 的合法性由選擇點那批負責。
- 效能:見 finding 1、2。

最嚴重等級 major,blocking 共 2 條(finding 1、3)。

臨時目錄已用編排者給的字面指令刪除。
