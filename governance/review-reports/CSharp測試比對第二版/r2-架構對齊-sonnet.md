severity: major

1. **C# 比對是 Kotlin 規則引擎的複製版,不是掛在既有引擎上的第二個語言**
severity: major
blocking: 是
- spec 段落:〈白話〉、〈範圍〉第 1、2、4、5 項。
- 引句:「做法是沿用 Kotlin 那條現成的比對流程」
- 引句:「判法沿用 Kotlin 的同名函式,只換斷言判讀」
- 問題:spec 一面說只換切法前端,一面新增整排 `_tg_cs_*` 平行函式:`_tg_cs_test_file`、`_tg_cs_functions`、`_tg_cs_fn_cands`、`_tg_cs_fn_findings`、`_tg_cs_conditional`、`_tg_cs_statement_spans`、`_tg_cs_split_expected`。再加 `kind == "cs"` 分流,以及規則元組的第 7 欄語言。Kotlin 與 Java 之間的做法是同一套函式帶旗標(`_tg_functions(text, java)`、`kt`、`kotlin_test`),不是複製一份。`_tg_fn_cands` 裡的逾時調大、斷言變弱的計數、單一版本規則呼叫順序都和語言無關,複製後就有兩份要同步維護。
- 缺口:REVISIT 只處理 `_so_cs_functions` 改用 `_tg_cs_functions`,沒有說兩份規則引擎何時合併。〈為什麼〉也沒有寫明為什麼不改成「`_tg_fn_cands` 吃一組語言轉接函式」。
- 佐證:file: `scripts/lumos:70355`(`_tg_fn_cands` 全文是共用邏輯加 Kotlin 專用的 `_tg_statements`、`_tg_const_stmt`、`_tg_strong`)。file: `scripts/lumos:70324`(`_tg_fn_findings`)。file: `scripts/lumos:69805`(以 `.java` 結尾的旗標分派)。

2. **有幾個 Kotlin 專用的幫手沒被點名,沿用時會對 C# 敘述判錯**
severity: major
blocking: 是
- spec 段落:〈範圍〉第 3、4 項。
- 引句:「沿用 `_tg_pairs` 的配法,分組鍵由呼叫端傳入(`_tg_pairs` 加一個選填參數,預設照舊)」
- 問題:`tq/expected-changed` 的判定鏈是 `_tg_expected_cands`,它呼叫 `_tg_pairs` 再呼叫 `_tg_expected_changed`。`_tg_expected_changed` 內部直接呼叫 Kotlin 的 `_tg_call_parts` 與 `_tg_split_expected`,並用 `_TG_FLIP`、`_TG_CHAIN_FLIP` 判方向互換。spec 只讓 `_tg_pairs` 吃外部分組鍵,沒說 `_tg_expected_changed` 怎麼辦。直接沿用,C# 的 `Assert.True`↔`False` 與流暢鏈互換會用 Kotlin 的表去判。
- 缺口:同樣沒被點名的還有 `_tg_statements`(取敘述)、`_tg_const_stmt`(實際值是常值)、`_tg_strong`(相等比對條數)、`_tg_has_assertion`、`_tg_eq_sides`(self-compare 與 mock-echo 的兩側)。〈用詞〉只寫了定義,沒對到函式,也沒寫哪些共用、哪些另寫。這讓「照 Kotlin 形狀」變成實作者自己猜。
- 佐證:file: `scripts/lumos:69340`(`_tg_expected_changed`)。file: `scripts/lumos:70381`(`_tg_expected_cands`)。file: `scripts/lumos:69371`(`_tg_pairs` 經 `_tg_pair_key` 呼叫 `_tg_split_expected`)。

3. **C# 會同時有多套切方法,REVISIT 收不到全貌,還會在落地那次推送當場觸發**
severity: minor
blocking: 否
- spec 段落:〈為什麼〉、REVISIT 第 3 行、〈範圍〉第 2 項。
- 引句:「比對的 C# 掃描器上線後,評估細節出處檢查的 `_so_cs_functions` 改用它」
- 問題:並存本身有先例。`TEST_METHOD_RE` 是存在性檢查的正則,`_so_cs_functions` 給細節出處檢查用,現況就已經不只一套。新增的 `_tg_cs_functions` 是第三套,spec 只講「兩套」。
- 缺口一:REVISIT 只涵蓋 `_so_cs_functions`,沒涵蓋 `_so_cs_statements` 對 `_tg_cs_split_expected` 的重複,也沒涵蓋 `_tg_cs_*` 與 Kotlin 版的合併(見第 1 條)。
- 缺口二:`[when-symbol:scripts/lumos::_tg_cs_functions]` 在定義該函式的那次推送就成立,是落地當下自觸發,實作者只能當場寫 `[closed:]`,沒有評估的時間。先例 `Systems/派工鏡頭` 的 REVISIT 也是一合併就 closed。
- 建議:改綁帶日期的 REVISIT,或用 `when-file` 綁後續動作,再把涵蓋範圍補全。
- 佐證:file: `scripts/lumos:6741`(`TEST_METHOD_RE`)。file: `scripts/lumos:19914`(`_so_cs_functions`)。

4. **誠實層的「比過」判定與比對本體各讀各的,範圍可能對不上**
severity: minor
blocking: 否
- spec 段落:〈範圍〉第 7 項。
- 引句:「都傳同一支 `_tg_cs_compared(root, base, head)` 造出來的判法」
- 問題:`_tg_cs_compared` 另讀一次兩版 git 內容,判定邏輯與 `_tg_analyze` 的 `_tg_cs_is_test_text` 判定是兩處,有漂移風險。三個呼叫端手上的範圍來源不同:
  - `cmd_test_guard` 用 `f"{used}..{tip}"`,`used` 是 `_tg_start` 算出的分岔點。
  - `lint-new` 用 `diff_range`。
  - `_codeloop_unseen_step` 用 `rng`。
- 缺口:spec 沒說 `root, base, head` 怎麼從這些範圍字串拆出來。`_unseen_files` 是 choice、lint、guard 三格共用的函式,加 guard 專用的逐檔判定參數也沒有先例。
- ⚠ 我沒有跑 lint-new 路徑確認它的比對起點與 `diff_range` 是否一致。
- 佐證:file: `scripts/lumos:106372`(三格共用 `memo`)。file: `scripts/lumos:70803`。file: `scripts/lumos:51727`。

5. **`.verified.` 沿用截圖候選函式,細節沒定;說明表另開一張的做法也沒有同類先例**
severity: minor
blocking: 否
- spec 段落:〈範圍〉第 6、7 項。
- 引句:「跟截圖基準同一條 `tq/snapshot-changed`」
- 問題:`_tg_image_cands` 按目錄一筆,固定寫 `extra=f"{len(items)} 張基準圖"`,而且不接語言參數。一個目錄同時有 PNG 與 `.verified.txt` 時,該用 `_TG_WHY` 還是 `_TG_WHY_CS`,spec 沒決定,S16 的字樣也沒涵蓋。
- 缺口:`_TG_WHY_CS` 加 `_tg_cand(lang=)` 是新做法。專案裡語言差異的先例是 `_CHOICE_LANGS` 這類一語言一列的登錄表,不是並存兩張訊息表。
- 建議:至少寫明決策,以及 `.verified.` 的 `extra` 文字。
- 佐證:file: `scripts/lumos:69826`(`_tg_image_cands`)。file: `scripts/lumos:69611`(`_TG_WHY` 是 `(why, verify)` 元組)。file: `scripts/lumos:99182`(`_CHOICE_LANGS`)。

6. **`_TG_LIMITS` 把原有句子一律標 Kotlin/Java,會誤標語言無關的句子**
severity: minor
blocking: 否
- spec 段落:〈範圍〉第 7 項。
- 引句:「原有的句子(提早 `return`、catch 只看第一個、修飾詞改動不算有變、`tq/mock-echo` 只認 MockK、參數化刪資料列)」
- 問題:現有 `_TG_LIMITS` 有幾句與語言無關,例如建置檔與 CI 讓測試不跑、超過 2 萬字的行不比、「實作裡寫死測試輸入」。S19 又要求每句帶前綴並逐字同步,實作者會把這些全標成 Kotlin/Java,對 C# 使用者就是錯誤的免責範圍。
- 建議:spec 要逐句分類(Kotlin/Java、C#、共通),不要寫成「原有的一律標 Kotlin/Java」。
- 佐證:file: `scripts/lumos:70748`(`_TG_LIMITS` 現有各句)。

7. **命名與參數形狀有幾處跟鄰居不一致**
severity: minor
blocking: 否
- spec 段落:〈範圍〉第 2、4 項。
- 引句:「屬性名的化簡(去 `global::`、命名空間、`Attribute` 尾)只用字串操作,一個函式 `_cs_attr_simple_name`」
- 引句:「尾端加第 7 欄語言(`kt`/`cs`),四個拆它的地方」
- 問題一:其他新函式都是 `_tg_cs_*`,只有這一支是 `_cs_*`。`_cs_` 在現況是 choice point 與共用屬性清單那邊的前綴(`_cs_test_attr_pattern`、`_cs_choice_test_name`)。如果只有比對用,應叫 `_tg_cs_attr_name`;如果打算共用,要寫明家節點。
- 問題二:`_tg_pairs(old, new, kotlin_test=False)` 要加的外部分組鍵參數沒有名字,也沒對到 `kotlin_test` 這個旗標。
- 問題三:規則元組從 6 欄擴成 7 欄,再多四個位置拆包處,是脆弱的位置式擴充。上一次加 `kt` 也是這樣做,算有先例,但用具名結構更穩。
- 順帶:`_tg_call_parts(csharp=)` 對得上 `_strip_c_comments(…, csharp=)`,這點是對齊的。
- 佐證:file: `scripts/lumos:69839`、`scripts/lumos:69858`、`scripts/lumos:70663`(位置式拆包處)。

8. **lands_in 沒涵蓋所有新函式的家,也沒標落點**
severity: minor
blocking: 否
- spec 段落:front matter 的 `lands_in`、〈範圍〉第 7 項。
- 引句:「誠實層那幾支的家:[[Systems/pitfalls-lint-adapter]]」
- 問題:`pitfalls-lint-adapter` 的 responsibility 寫明「不負責作弊比對的規則與它接進閘的那一層(test-guard)」。新增的 `_tg_cs_compared` 是 `_tg_` 前綴、做的是作弊比對的判定,家應是 `test-guard`,只是被誠實層呼叫。
- 缺口:`_cs_attr_simple_name` 的家 spec 沒有指定(見第 7 條)。
- 缺口:`lint-new` 文字輸出那段呼叫端所屬的節點沒有列。spec 只列了三個 lands_in,沒有交代這支呼叫端寫在哪一篇。
- 佐證:file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:1`(responsibility 欄)。file: `docs/lumos-toolchain-knowledge/Systems/test-guard.md:8`(about_code)。

不對齊共 8 條、其中 major 2 條。
