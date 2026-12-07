severity: major

我沒有找到 `TEST_METHOD_RE` 對單一寫法判錯的具體案例。我是把程式碼複製到臨時目錄,用 python3 單獨驗的。但有一條屬性鏈長度的規格洞,會讓現在能綁的 xunit 與 MSTest 測試變成懸空。另有兩條小的不一致。

1. 屬性鏈與屬性本體的上限沒有下限,真實的 MSTest `[DataRow]` 長鏈會判成懸空
severity: major
blocking: 是 — 不改,實作者只要依 S4 的「1 秒內」量出一個偏小的上限,就會讓現在能綁的 xunit `[Theory]`+`[InlineData]` 與 MSTest `[TestMethod]`+`[DataRow]` 變成懸空被擋。
引句:「上限數字由實作量測定、寫進 S4 的測試,照 `KOTLIN_TEST_RE`、`JAVA_TEST_RE` 中段加長度上限的先例。」

- **現況是無上限。** 現行 `TEST_METHOD_RE` 的後續屬性是 `(?:\s*\[[^\]]*\])*`,數量與長度都沒有上限(`scripts/lumos` 的 `TEST_METHOD_RE`,l2b 版與主線一致)。規格改成有界量詞,這是對 xunit 使用者的向後相容退步。
- **S4 與預期值表只有上限。** 它們只擋「太慢」,沒有任何一列要求「夠長的真實屬性鏈仍要認得」。〈已知限制〉也沒列這條。
- **`[TestCase]` 鏈有補救,`[DataRow]` 和 `[InlineData]` 沒有。** `[TestCase]` 本身就是起點,鏈太長時正則會從後面的 `[TestCase` 重新起算,所以不受影響。`[DataRow]`、`[InlineData]` 不是測試屬性,起點只有最前面的 `[TestMethod]` 或 `[Theory]`,鏈一超限就整支漏掉。
- **真實語料。** 我用本機 Python 掃了六專案的 HEAD,共 12090 條屬性鏈:
  - `file: corpus-cs/stryker-net.git 的 src/Stryker.Core/Stryker.Core.UnitTest/Mutators/LinqMutatorTest.cs:60` 有 `[TestMethod]` 後接 35 個 `[DataRow]`(約 2.2KB)。
  - `file: corpus-cs/CommunityToolkit-dotnet.git 的 tests/CommunityToolkit.Diagnostics.UnitTests/Extensions/Test_TypeExtensions.cs:57` 有 23 個非測試屬性(約 3.7KB)。
  - Sonarr 的 `SingleEpisodeParserFixture.cs:11` 有連續 176 個 `[TestCase]`(約 16KB)。
- **建議補法(規格層):** 把下限寫成條款。例如 S4 另加一列正例:`[TestMethod]` 後接 N 個 `[DataRow]`,N 取語料最大值以上並留餘裕。屬性本體長度也要有下限。

2. 新增 `csharp+strings` 會讓現有測試 `t_comment_strip_keeps_strings_all_c_style` 的檢查③變紅,規格沒列這處改動
severity: minor
blocking: 否 — 實作者推送前會看到紅,但「改這支守衛測試的允許集合」這個決定和 `lumos anchor approve` 都沒寫進計劃。
引句:「`_strip_test_comments` 認這個值,走 `_strip_c_comments(txt, blank_strings=True, csharp=True)`」

- `file: scripts/test_lumos.py:113166`:`{p.get("comment_strip","c-style") for p in m.TEST_PROFILES.values()} <= {"c-style","c-style+strings","none"}`。這一列在選擇點那批(cdd0f361d)也一樣。
- `csharp-xunit` 的 `comment_strip` 改成 `csharp+strings` 後,這條必紅。
- 〈回退〉第 2 步只列了新增的五支測試,沒有這支既有測試的改動與回退。

3. `attr_hint` 其實印在「偽證據」那行,不是「懸空」那行
severity: minor
blocking: 否 — 出口提示在自訂屬性專案身上照樣會出現,只是計劃的用詞與預期值表和程式現況對不上。
引句:「(懸空訊息會印它,順便點出自訂屬性的出口)」

- `file: scripts/lumos:2499-2506`:`attr_hint` 只用在 `fake.append(... 在程式碼出現,但不是 {attr} 測試方法)`。
- 名字在程式裡完全找不到時走 `dangling` 那一行,不印 `attr_hint`。
- 預期值表 S6 的「判懸空」,在閘上其實是 `fake`(偽證據)。兩者都擋,但規格與 S2 的措辭沒分開。

4. 共用清單只共用八個名字,三條規則是寫在註解裡、兩個讀者各自重寫
severity: minor
blocking: 否 — 比對那份若漏了 `Attribute` 尾或命名空間前綴,S5 仍會是綠的。
引句:「「名字以 `Fact`、`Theory` 結尾的也算(例 `WindowsFact`)」、「可帶 `Attribute` 尾與命名空間前綴(例 `NUnit.Framework.Test`)」、「名字只是含 `TestMethod` 的不算」這三條規則寫在常數旁的說明。」

- **規則沒進常數。** 常數只含八個名字,三條規則只是說明文字。`TEST_METHOD_RE` 與比對的 Python 正則各自手寫一遍。
- **S5 的輸入只驗兩邊的子集。** S5 與預期值表那列只驗裸名、`WindowsFact`、`TestCaseX`、`FactoryX`。`[TestAttribute]` 與 `[NUnit.Framework.Test]` 只在 S1 針對 `TEST_METHOD_RE` 驗。
- **具體失敗。** 比對那半的正則漏了 `Attribute` 尾或命名空間前綴時,`[NUnit.Framework.Test]` 的檔不會被判成測試檔,比對會靜默跳過,但 S5 不會紅。
- **建議補法:** S5 的跨讀者斷言要包含 `Attribute` 尾與命名空間前綴兩種輸入。

已讀,無 finding(含理由)的部分:

- **預期值表與範圍正文:** 逐列核對,方法名無重複,S1、S3–S6 的測試名與〈回退〉列的五支一致。S4 的 `_re_has_new_syntax` 與 `t_lumos_module_level_regex_loads_on_old_python`、`_INV_TAG_KEYS`、`_lens_fallback` 時限只在檔與檔之間、`_LENS_IDENT_RE` 只認 ASCII、`_anchor_migration_hint` 無 `file_name_match` 即回空字串,都在主線或選擇點那批找到對應。
- **兩個新設定值:** `csharp+strings` 與 `custom_regex_strip` 照字面做得出來。`_strip_c_comments` 已有 `blank_strings` 與 `csharp` 兩個參數;`_apply_test_overrides` 的 `method_regex` 採用分支(`rx is not None`)是自然的掛點,多平台路徑 `dict(TEST_PROFILES[pname])` 也共用同一支。
- **擷取群組形狀:** 只有一個擷取群組的要求,有既有測試 `m.TEST_METHOD_RE.findall(...)` 守(選擇點那批 `scripts/test_lumos.py`)。
- **S6 的兩列反例:** `@$"…"` 與四引號原始字串這兩列,我對照 `_cs_strip_spans` 與 `_cs_strip_str_end` 手算,結果與預期一致,只得 `Y`、`Y2`。
- **交叉引用:** 總綱〈要人裁〉十一與十八、兩份兄弟計劃對 S1、S2、S3、〈落地順序〉的引用都對得上。
- **圖譜鏡頭(`bound-tests-gate` 的 INVARIANT):** 不影響。規格只改「綁定名字存不存在」的正則與剝法,不動「紅或懸空或偽證據就擋」的閘邏輯。S1 認得更多、S6 收更少假測試,方向都不削弱這條合約。我沒跑 `t_bound_tests_g`。
- **實務隱患:**
  - 金流、對外送出、不可逆三類,排除理由成立:只改程式裡的正則與設定列,沒有收費、對外送出或寫檔。
  - 守衛面已逐條答過。我另外看到的風險就是第 1 條的相容退步:xunit 現有綁定在上限偏小時會變懸空。

最嚴重 severity:major;blocking 共 1 條。
