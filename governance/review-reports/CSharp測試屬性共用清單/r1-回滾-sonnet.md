severity: major

1. 退這份時,兄弟計劃還在讀已作廢的清單,回退沒交代怎麼處理
severity: major
blocking: 是 — 不改,照〈回退〉做的人會把本計劃改成 superseded,兩份兄弟計劃卻仍指向它,做出一個參照斷掉的系統。
引句:「S1 綁的測試 `t_bound_tests_cs_test_method_re_frameworks` 刪掉(改測試檔先 `lumos anchor approve`),或本計劃改 `superseded`,不留指向已刪測試的綁定;」
- 這份只列了「別人退不帶我」,沒列「我退時別人怎麼辦」。
- 比對計劃的屬性清單直接引用本計劃範圍 1。`file: Projects/CSharp測試比對_計劃.md:80` 寫著「測試屬性的基本清單照 …共用清單_計劃 範圍 1」。
- 綁定讀結果檔計劃的 S3 預期列寫「NUnit、MSTest 的存在性檢查靠 …共用清單_計劃 S1 認得」。見 `file: Projects/CSharp綁定測試讀結果檔_計劃.md:177`。
- 本計劃 S1 的測試一刪,兩份兄弟的 NUnit、MSTest 前提就沒了。清單作廢後,比對那份的「官方屬性名整個相等」定義也找不到出處。
- 兄弟計劃的 RETIRE-IF 與〈回退〉只處理「兄弟退時不帶共用清單」這個方向。
- 反方向要加一項:先確認兄弟兩份已退、或同時把它們的引用改指別處。

2. 範圍 3 與〈回退〉第 3 步指向圖譜裡不存在的行,也沒有原始決策可翻回
severity: minor
blocking: 否 — 落地時只會變成新增文字,不會做出壞系統;但回退照字面做會找不到東西「改回」,也沒有決策可翻。
引句:「`Systems/bound-tests-gate` 裡講 `TEST_METHOD_RE` 只認 xunit 那幾行改成講同一份基本清單」
- `file: docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md` 在主線與選擇點那批 cdd0f361d 兩邊,`grep -c TEST_METHOD_RE` 都是 0。節點裡沒有「只認 xunit」的那幾行。
- 回退第 3 步「決策紀錄用 `lumos decision-add` 記一筆翻回」假設落地時記過決策。
- 全篇(含範圍 3、〈驗收條款〉)沒有任何一處要求落地時 `decision-add`,`grep decision-add` 只命中回退那一行。
- 要嘛範圍 3 補「新寫幾行、記一筆決策」,要嘛回退第 3 步改成「刪掉新增的行」。

3. 只退 `comment_strip` 時,沒有可行的單獨路徑
severity: minor
blocking: 否 — 整份退不受影響;只退剝字串那一項是我的鏡頭假設的場景,實作者不會因此做出壞系統,但會被卡在紅測試上。
引句:「反例測試走 `discover_test_methods`,不直接對正則跑。」
- 正例(NUnit、MSTest 認得)與反例(字串、註解裡的假屬性)綁在同一支測試 `t_bound_tests_cs_test_method_re_frameworks` 上,S1 也只有這一條。
- 只把 `comment_strip` 退回 `c-style` 時,字串反例那幾列會轉紅,測試被擋。
- 〈回退〉只給了「整支刪掉」這條路。結果是為了退一個設定,連 NUnit 和 MSTest 的正向覆蓋一起丟掉。
- 反例該拆成獨立測試,才能單退一項。
- 這項改動是全 C# 專案的行為變更:`_anchor_migration_hint` 與 `_platform_name_files` 也讀 `comment_strip`,見 `file: scripts/lumos:32667`。退它不只影響綁定閘。

4. 〈回退〉第 1 步「改回選擇點那批的版本」,在「那批被撤回」的情境下目標不存在
severity: minor
blocking: 否 — 照字面做會找不到目標版本,編排者讀得出該回主線舊版;但步驟本身自相矛盾。
引句:「**那批被撤回時:** 這份要跟著退(〈落地順序〉)。」
- 〈落地順序〉說那批被撤回時這份跟著退,〈回退〉第 1 步卻說 `TEST_METHOD_RE` 改回「選擇點那批的版本」。
- 那批都被撤了,目標應是主線舊版(方法名只認 ASCII 開頭)。
- 此時 `Systems/bound-tests-gate`、兄弟計劃與非 ASCII 方法名的 S 條款也要一併處理,現在沒有分情境寫。

5. 回退第 4 步要「點名」受影響的消費專案,但沒有辦法知道有哪些
severity: minor
blocking: 否 — 回退說明沒寫對象,就是文字照發,不會做出壞系統。
引句:「期間綁了 NUnit、MSTest 測試的消費專案會變成懸空被擋:回退那次的說明點名」
- 工具鏈 repo 看不到消費專案的治理帳,別份計劃自己也承認「只在消費專案自己的治理帳量得到」。
- 回退那次其實沒有名單可點。
- 懸空輸出本身也沒指向 `test.method_regex`。cdd0f361d 的 `scripts/lumos` 裡,`method_regex` 只出現在 `load_test_profile` 的覆蓋說明與 `_safe_user_regex`,沒有出現在懸空訊息裡。
- 被擋的專案只能靠回退說明得知出口。

RETIRE-IF 的判法(讀 `TEST_PROFILES["csharp-xunit"]["method_re"]` 指向誰)是機械可判、量得到的。缺點是它只在重構時才會觸發,沒有任何「用了沒、擋錯沒」的數據。沒有具體失敗場景,所以不另列 finding。

**各節與風險類**
- **範圍 1、2(清單、正則、`attr_hint`、`comment_strip`)**:已讀。新增 `(?:…)` 非擷取群組的要求與 `_test_name_of_match` 取第一個非空群組的行為對得上(`file: scripts/lumos:7258`),無 finding。
- **〈現況〉**:與 cdd0f361d 的 `TEST_METHOD_RE`、`TEST_PROFILES` 列(`method_re` 在 6307 行、`attr_hint` 在 6309 行)一致,無 finding。
- **REVISIT 檔案**:`configs/ast-grep/csharp-choice/rules-choice/api.yml` 在 cdd0f361d 存在,無 finding。
- **金流、對外送出、不可逆**:排除理由成立。這份只改正則與設定列,不寫檔、不呼叫外部;還原提交即回原樣。
- **守衛面(綁定測試閘)**:逐類想過 S1 反例、`_lens_fallback` 的已知限制與兩個失敗方向,都有明寫。剩下的風險集中在上面第 1 條和第 3 條。

最嚴重 severity:major;blocking 共 1 條(第 1 條)。
