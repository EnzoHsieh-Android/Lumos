severity: minor

我逐節讀完 r3 快照與差異,把 `TEST_METHOD_RE` 的形狀照字面做了一份原型,放在 `/tmp/lumos-seat-work/CSharp測試屬性共用清單/正確性-sonnet/proto.py`。我也把 `_cs_strip_spans` 從選擇點那批複製出來,對六個 C# 倉庫跑了一遍。

預期值表的每一列都對得上。S1–S6 與範圍正文互相一致,內部交叉引用也都存在:範圍 2 正則形狀第 4 點、〈回退〉第 1 到 4 步、〈要人裁〉第十一與十八項、兄弟計劃的第 1 步與第 3 步。表裡的方法名也沒有重複。我沒找到「真測試判成懸空、假測試判成存在」而又不在已知限制裡的主要寫法。找到的都是下面幾個小洞。

1. 語料實測數字與倉庫不符,128 下限的理由說錯了
severity: minor
blocking: 否 — 數字錯但 128 的下限本身無害,實作者不會因此做錯決定。
引句:「語料最長在測試屬性後接 36 行、`[TestCase]` 連 87 行,取 128 留餘裕」
file: `corpus-cs/Sonarr.git` 的 `src/NzbDrone.Core.Test/ParserTests/SingleEpisodeParserFixture.cs`
- 這支檔在 `should_parse_single_episode` 前連續有 181 行 `[TestCase]`,不是 87。
- 我的原型對原文跑 `finditer`,四個方法都收到。
- 原因是 `finditer` 會從最後 128 個屬性內的任何一個 `[TestCase]` 重新起算。所以由測試屬性組成的長鏈不會讓方法漏掉。
- 真正會漏的只有「測試屬性後接超過 128 個非測試屬性」,例如 `[TestMethod]` 後接 `[DataRow]`。我實測後接最長 35 行,與引句的 36 行相符。
- 128 這個下限靠 LC1 和 LC2 兩列守得住,但「`[TestCase]` 連 87 行」這句不該當作下限的依據。

2. 剝字串用的 `_cs_strip_spans` 不認預處理指令行,`#region` 文字裡的 `/*` 會吞掉後面的真測試
severity: minor
blocking: 否 — 失敗方向是被擋,而且舊的 `c-style` 剝法也有同一個毛病。
引句:「走 `_strip_c_comments(txt, blank_strings=True, csharp=True)`」
file: `scripts/lumos` 的 `_cs_strip_spans`(選擇點那批 cdd0f361d)
- 輸入是 `#region src/*.cs helpers` 換行 `[Test] public void Zed(){}` 換行 `#endregion`,檔案後面另有一個 `/* c */`。
- C# 規格把 `#region` 後面當一般文字。剝法把 `/*` 當成區塊註解起點,一路吞到後面的 `*/`。我跑出來的結果是 `Zed` 被吃掉、只得到後面的 `Zed2`。如果檔案後面沒有 `*/`,整檔都被吃掉,結果為空。
- 範圍 2 把這個剝法寫成「照 C# 語法」,預期值表與已知限制都沒提預處理指令行的文字。

3. 三個下限的計數口徑沒定
severity: minor
blocking: 否 — 預期值表的列會在實作時翻紅,不會做出壞系統。
引句:「單一屬性本體(方括號內)至少 1000 字元(語料單行最長 824)」
- LC3 那列的「引數 1000 字元」,加上 `TestCase(` 與 `)` 之後,方括號內其實有 1010 字元左右,和「本體至少 1000」差幾個字。
- 指令行下限 400 沒說 `#` 和行尾 `\r` 算不算在內。CRLF 那列寫滿 400 字元,若 `\r` 不算,上限剛好設 400 的實作會判錯。
- 鏈 128 沒說指令行是否和屬性共用同一個計數。msal 那種 `#if`、`[Ignore]`、`#endif` 夾雜的寫法,一組要用掉 3 個名額。

4. 有界量詞清單漏了巢狀方括號內容、命名空間前綴、屬性名長度與空白
severity: minor
blocking: 否 — S4 的病態列會抓到,但規格沒先講清楚。
引句:「屬性本體、字串、後續屬性鏈、預處理指令行、泛型參數都用有界量詞,分支之間互斥」
- 我的原型在「一層方括號」裡用了不設上限的 `[^\]]*`。
- 跑 S4 的 `[Fact(` 20000 行,輸入加倍時耗時是 3.97 倍,超過 3 倍的判準。其他四列的倍率約 2。
- 清單沒把一層方括號的內容、前綴段數、名字長度和 `\s*` 列為要設上限。實作者照字面做會寫成平方時間,要到 S4 紅了才發現。

5. 屬性目標寫法 `[global::NUnit.Framework.Test]` 不認,但已知限制沒列
severity: minor
blocking: 否 — 失敗方向是被擋(判偽證據),不會放過假測試。
引句:「屬性目標(`[method: Test]`)」
- 命名空間前綴規則只認 `\w+\.`。我的原型對 `[global::NUnit.Framework.Test] public void G1(){}` 回傳空。
- 已知限制只列了回傳型別含 `global::`,沒列屬性名前綴含 `global::`。用原始碼產生器產出的測試檔常有這種寫法。

## 圖譜節點與風險類
- `Systems/bound-tests-gate` 的 INVARIANT:不影響。這份只改存在性檢查認得的屬性集合,「真跑前查名字、懸空或偽證據就擋」的行為不變,失敗方向都往被擋靠。
- `Systems/test-profile-multiplatform`:不影響合約。我確認過 `comment_strip` 與 `method_re` 的讀者只有 `discover_test_methods`、`_platform_name_files`、`_anchor_migration_hint`、`_lens_fallback` 四處,計劃都列到了。
- 金流與對外送出:無,這份只讀工作樹裡的測試檔、改正則。
- 不可逆:計劃寫的是可退、代價是回退要等下一版,我同意。
- 守衛面:假測試的反例 S6 與表態都對得上。仍會被多收的只有 `_lens_fallback` 那一格,計劃已列為已知限制。
- 網路查證:NUnit 的 Combinatorial 文件每個範例都搭配 `[Test]`,沒有單獨使用的依據,所以我沒把它當成漏認的屬性。

最嚴重等級 minor,blocking 共 0 條。
