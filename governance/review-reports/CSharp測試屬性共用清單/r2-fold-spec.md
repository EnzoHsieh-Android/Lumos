# r2 折入規格(CSharp測試屬性共用清單)

主要改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md`(開頭 frontmatter 不動)。另准改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md` 範圍 1 講基本清單那一句與第 1 步 `git grep -E` 樣式那一句(組二),其他兄弟與總綱內容不動。每組改完,計劃裡同一件事的其他出處(摘要、白話、〈現況〉、範圍、〈不做〉、〈實務隱患〉、驗收條款、〈預期值表〉、〈回退〉、〈落地順序〉、RETIRE-IF、〈依據來源〉、〈用詞與出處〉、〈原計劃條款對照〉)一起改到一致。〈審計修正紀錄〉加一段「r2 設計審(2026-12-06)」逐組條列,寫明代決項「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核」。條款句式照既有 `當…時…應…不得…` 加 `[test:]`;不新增測試名(新增的預期值列綁既有五支之一),測試名前綴維持(放行理由見 r2-intake〈處置〉A2)。

## 組一 上限要有下限、效能改倍率判法(C1、B1、I1、R1、R2、B2)

- 範圍 2 有界量詞那點補下限,寫明「上限數字由實作量測定,但不得低於下限」:
  - 後續屬性鏈至少 128 個屬性(理由:`[DataRow]`、`[InlineData]` 這類不是起點,鏈一超限整支方法漏掉;語料最長在測試屬性後接 36 行、`[TestCase]` 連 87 行;取 128 留餘裕)。
  - 單一屬性本體(方括號內)至少 1000 字元(語料單行最長 824)。
  - 整行預處理指令行至少 400 字元。
- 預期值表加正例列(綁 S1 正例測試,名字逐列不重複):
  - `[TestMethod]` 後接 128 行 `[DataRow(…)]` 再接方法 → 認得(照 stryker-net `LinqMutatorTest.cs` 的形狀自造)。
  - `[Theory]` 後接 128 行 `[InlineData(…)]` 再接方法 → 認得。
  - 單一 `[TestCase(…)]` 引數 1000 字元再接方法 → 認得。
- S4 改判法:病態輸入的耗時應「1 秒內,或輸入加倍時耗時不超過 3 倍」(守的是不超線性;本 repo `t_arch_target_rule_show_many_fields_linear` 先例),不再寫固定「1 秒內」一種。預期值表 S4 那幾列照改:
  - `[Fact(` 沒收尾那列加大到 20000 行(R2:4000 行在無上限版本也只要 0.05 秒,守不到)。
  - 加一列「單行密集」:同一行 80000 個 `[TestCase(1)]`(約 1MB)。
  - 加一列「長空白」:2000 組 `[Test]` 後接 500 個空白。
  - 每列都寫「加倍不超過 3 倍」。
- `_lens_fallback` 時限只在檔與檔之間那條隱患照留;補一句:下限放大後單支大型資料表檔(數百 KB 的 `[TestCase]` 表)耗時與檔大小 × 鏈上限成正比,是線性、量級在秒內。

## 組二 規則進程式、兩個讀者加兄弟的樣式都從它組出(B3、C4、A1、I3)

- 範圍 1:除了 `_CS_TEST_ATTR_NAMES`,另定一個建構函式 `_cs_test_attr_pattern()`,把三條規則(`Fact`/`Theory` 結尾、可帶 `Attribute` 尾與命名空間前綴、名字只是含 `TestMethod` 的不算)寫在程式裡,回傳「屬性名」那一段正則(非擷取);`TEST_METHOD_RE` 與比對那半的 Python 正則都呼叫它,不各自手寫規則。「三條規則寫在常數旁的說明」那句改掉。
- 名字後面的邊界改成:官方名後只可接 `Attribute`、`(`、`]`、`,` 或空白(取代「後面接 `\b`」;B4:`\b` 會放過 `[Test.Slow]`,而且 `Test\b` 後不可能再接 `Attribute`)。S6 反例加 `[Test.Slow] public void X1()` → 不認。
- S5 的輸入補 `[TestAttribute]`、`[NUnit.Framework.Test]`、`[Test.Slow]` 三種,兩個讀者都要判一致。
- 兄弟 `CSharp測試比對_計劃.md`:
  - 範圍 1 那句補上 `Attribute` 尾與命名空間前綴,並改成「照 `_CS_TEST_ATTR_NAMES` 與 `_cs_test_attr_pattern()`」。
  - 第 1 步 `git grep -E` 樣式那句:寫明這個樣式是找「繼承測試屬性的自訂屬性宣告檔」用的基底名清單,名字部分在執行時從 `_CS_TEST_ATTR_NAMES` 組出,不在程式裡寫死;S5 在比對那份落地時一併驗它。只改這兩句與直接相關的半句。
- 摘要「實際讀它的有兩個」改成:兩個讀者(比對、存在性檢查)加比對那半找自訂屬性宣告的預篩樣式,三處都從同一個常數組出。

## 組三 回退(RB1、RB2、RB5)

- 〈回退〉第 2 步的刪測試清單,`t_bound_tests_cs_attr_names_single_source` 加但書:比對那半還從 `_CS_TEST_ATTR_NAMES` 組正則時留著(與第 1 步、RETIRE-IF 一致)。
- 情境②(選擇點那批也撤回)寫明退的順序:先退兄弟兩份(已落地的)→ 再退這份 → 最後退選擇點那批;並明寫情境②會讓非 ASCII 方法名與 NUnit、MSTest 綁定全部懸空,是刻意接受的代價(那批撤回就是不支援)。依據引 r2-intake〈先查世界〉組三的來源。
- 〈回退〉第 3 步:不刪新增的 `WHY:` 行,改成標 `[status:superseded]` 加 `[被取代:]`(專案作廢規矩),`csharp-xunit` 那一行描述改回。
- 〈實務隱患〉「已排除:不可逆」那行改寫:程式與圖譜可還原,但 release 線只前滾,回退要到下一版才到消費專案,到的那一刻綁 NUnit、MSTest 的專案會被擋(出口同組一的自設 `test.method_regex`);所以不再寫「已排除」,改成「可退,代價是…」。〈回退〉第 4 步發布說明那句對上。

## 組四 同步清單與文件(C2、I2、RB4、I4、C3、RB3)

- 範圍 2 同步清單補:
  - `scripts/test_lumos.py` 的 `t_comment_strip_keeps_strings_all_c_style` ③ 的允許集合加 `csharp+strings`(改測試檔先 `lumos anchor approve`);〈回退〉「只退剝法」時把它改回。
  - `_strip_test_comments` 說明文字的「剝法兩種」改成三種。
  - `scripts/lumos` 裡 `TEST_METHOD_RE` 上方講「xUnit 屬性」的註解。
- 範圍 3 補文件:`skills/lumos-project-notes/reference.md` 與 `slim/skills/lumos-project-notes/reference.md` 講 doctor Check T 對到 `[Fact]/[Theory]/[SkippableFact]` 那句;`Systems/test-profile-multiplatform` 講剝法只有 c-style 與 c-style+strings 那兩段。`[noclause:]` 理由照改(這些是文字)。
- 「說明字樣」那段與〈實務隱患〉自訂屬性那條:`attr_hint` 印在「偽證據」訊息(名字在程式碼出現、但不是測試方法),不是「懸空」訊息;自訂屬性的綁定走的是偽證據那支(名字找得到)。預期值表與 S6 講「判懸空」的地方,凡是名字在程式碼出現的,改成「判偽證據」;兩者都擋,措辭分開。

## 組五 正則細節與已知限制(B5、B6、R3;⚠ 兩條)

- 範圍 2 預處理指令那點寫明:行尾可為 `\n` 或 `\r\n`(以 `\n` 為界,不用 `$` 加多行旗標);預期值表加 CRLF 版的 `#if` 列(綁 S1)。
- 已知限制補一行(失敗方向都是懸空被擋):修飾詞寫在存取修飾前(`async public`、`static public`)、`abstract`、回傳型別含 `global::`、屬性目標(`[method: Test]`)、前面項目兩層以上小括號、`public/**/void` 這種註解黏字。
- 〈實務隱患〉效能那條補:`_cs_strip_spans`(選擇點那批)遇到程式碼裡很長一串 `$` 或 `@` 是平方時間(席位量到 4 萬個約 3 秒),正常檔不會出現;寫成獨立一行 `REVISIT:[when-status:Projects/CSharp測試屬性共用清單_計劃=done][by:2027-03-31] 量 _cs_strip_spans 在長 $/@ 串的耗時,超過 1 秒就改成線性`,原句不寫「已知、不處理」。
- 範圍 2 `custom_regex_strip` 那點補一句:Java 那列同樣是剝字串、自設正則從字串取名同樣會取不到,這份刻意不動 Java(超出範圍、動了會改變既有 Java 專案的行為);並加一行 `REVISIT:2027-06-30 看有沒有 Java 專案回報自設正則從字串取名取不到,有就把 custom_regex_strip 也加到 Java 那列`。
- 〈用詞與出處〉加一句:`csharp+strings`(這份的 `comment_strip` 值)與選擇點那批 `_CHOICE_LANGS` 的 `"csharp"` 是兩張分派表、語意不同(前者是 C# 語法加清字串,後者是位置對齊剝法),刻意不合併。

## 交回前自查

- `python3.14 scripts/lumos lint Projects/CSharp測試屬性共用清單_計劃`、`python3.14 scripts/lumos lint Projects/CSharp測試比對_計劃`、`python3.14 scripts/lumos spec-gate Projects/CSharp測試屬性共用清單_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md --repo .`。
- 交回時列:每組改了哪幾處、預期值表新增的列、任何照程式現況做不到而改寫的地方與理由。
