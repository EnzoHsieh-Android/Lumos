severity: minor

這份 diff 的正則、剝註解換法、自設正則退回 c-style 三處,我都用 b7ad4689 的 `scripts/lumos` 複本實跑過,沒有找到會做出錯行為的 major。只有一條 minor。

1. 自設 `test.method_regex` 被採用後,偽證據訊息仍列出內建屬性清單,內容與該專案實際認得的不符
severity: minor
blocking: 否 — 只多印一段說明,擋與放行的判定沒變,只是提示文字誤導。
引句:「_hint = ((plats.get(plat) or {}).get("profile") or {}).get("attr_hint")」
重現:臨時 repo 設 `test_profile: csharp-xunit`,`test.method_regex` 設成只認 `[MyTest]` 的有界正則,檔案裡有 `[Test] public void NuCase()`。
- `_classify_one` 判 NuCase 為 `fake`。
- `_run_bound_tests` 印出「綁的名字不是真的測試方法(偽證據);認得的測試寫法:[Fact]/[Theory]/[SkippableFact]/[Test]/[TestCase]/…」。
- 這個專案的 `[Test]` 其實不被認,訊息卻把 `[Test]` 列成認得的。
- 原因:`_apply_test_overrides` 只換 `method_re` 和 `comment_strip`,`attr_hint` 沒跟著換。
- 影響:已經設了自設正則的人被誤導,訊息要他「自訂屬性請設 test.method_regex」,但他早就設了。

已讀,無 finding 的部分:

- **S1、S5、S6 與預期值表**:逐列實跑,與表一致。
  - 額外測的寫法全部認得,且方法名取對:具名引數 `[TestCase(1, ExpectedResult = 2)]`、`[Test, Order(1)]`、`[TestMethod("display name")]`、`ValueTask`、`public static`、`internal`、`unsafe`、`partial`、`=>` 表示式主體、屬性與方法間夾 `///`、`#region`、CRLF、BOM、Unicode 方法名、`[return: NotNull]`。
  - 認不到的寫法(`@class` 方法名、`private protected`、`protected internal`、含空白的泛型回傳型別、`ref` 回傳、元組回傳、`[method: Test]`)舊正則本來就不認,不是這份造成的退步;失敗方向都是被擋,不是放過。
- **有界量詞與病態輸入**:找不到超線性的輸入。
  - 在計劃六種以外另試:整檔都是 `[`、`[Test,`、`[a("x"),`、`[Test]` 接剛好 256 個空白、每個屬性本體 1990 字元、鏈 129 個屬性、`[Test]` 後接大量 `#if` 行。耗時都隨長度線性,常數大。
  - 最壞約 7 秒/MB(524KB 的 `[Test]` 加 256 空白約 3.8 秒),屬於計劃接受的上限常數代價。
  - 128 個屬性、每個含 60 個字串,記憶體只多 3 到 4MB。
  - 一般 C# 程式 1.3MB 約 16 毫秒(舊式 3 毫秒);Sonarr 形狀(181 個 `[TestCase]` 後接方法)線性。
- **S4 測試本身**:不會不穩,也量得到要守的東西。
  - 六種形狀放大 4 倍的耗時比連跑三輪都落在 3.85 到 4.2,距離 8 倍門檻有一倍餘裕。
  - tracemalloc 看得到 `re` 的回溯堆疊:我用 `(?:ab|cd)*e` 驗到 20MB 峰值。
  - 單支測試約 30 秒(本機),遠低於預設的 180 秒逾時。
- **自設 `test.method_regex`**:
  - 被採用時剝法換成 `c-style`;編不過或被巢狀量詞擋掉時剝法不換,測試①②都守得住。
  - 單平台與多平台兩條載入路徑都走同一支 `_apply_test_overrides`。
  - 只寫 `comment_strip` 沒有對應的覆蓋鍵,不受影響。
  - 舊的自設 c-style 專案行為不變。
- **同源與其他讀者**:`TEST_METHOD_RE` 恰好一個擷取群組。`_platform_name_files`、`discover_test_methods`、`_lens_fallback` 都吃新正則,剝法值 `csharp+strings` 在 `_strip_test_comments` 有處理。`scripts/lumos` 裡沒有第二份寫死的屬性名單,`slim/` 那份依計劃沒改。
- **非 C# 平台的 `attr_hint`**:印出的是該平台自己的 `attr_hint`,不會印錯。
- **anchor-baseline**:記的 `test_lumos.py` 雜湊與凍結版相同(b00428b6…)。

必答固定席(8 篇,都判不影響):

- **bound-tests-gate**:INVARIANT「懸空、偽證據、方法名不合法、證不出跑過就擋」不變,偽證據只多印說明、照擋(測試④紅綠都驗過)。「掃描器認錯名字」那條教訓,這份有收不到假測試的反例測試。
- **guard-kill**:INVARIANT 講 rc 優先序與 `--json` 純度,與屬性清單無關。SkippableFact 的 PITFALL 只談結果檔,SkippableFact 仍在清單裡。
- **測試假綠形態**:新增「掃描器認錯名字」型要求有反例斷言,S6 測試與 `⑦` 已知限制有照做,合約沒被破壞。
- **規格閘**:兩條 WHY 講選擇點平台(kotlin-junit 或 csharp-xunit)與判定順序,這份沒動。間接讀者行為變化(NUnit、MSTest 改判存在、會真跑)已有測試⑰守住。
- **test-profile-multiplatform**:diff 本身改的就是這篇。新增文字與程式一致(`custom_regex_strip`、`csharp+strings`、清單常數名)。WHY 的 `[test:]` 三個名字都存在。
- **check-t-sentinel**:只有 COMBO、Check K 的規則,不涉及存在性正則。
- **lumos-cli-read**:INVARIANT 講 search 與 contracts 的顯示,不涉及。「Check T 無 Python profile」那條沿用既有的 comment_strip 概念,不衝突。
- **pitfalls-code-loop**:只有審查編制與範圍的 RULE,不涉及。

最嚴重為 minor,blocking 共 0 條。臨時目錄已用指定的字面指令刪除。
