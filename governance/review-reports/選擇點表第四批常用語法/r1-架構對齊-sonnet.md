severity: minor

**1. 分層與依賴方向:對齊(落點一項見第 4 問)**
- 新規則按類別開 `rules-choice/ret.yml`,跟既有的 `ror.yml`、`sbr.yml`、`api.yml`、`nul.yml` 一樣。跳出、賦值併進 `sbr.yml`,範圍、屬於併進 `ror.yml`。
- 樣本 `samples/choice-batch4.kt` 跟 `choice-batch2/3/5.kt` 同層。
- 三個類別常數仍只改 `configs/ast-grep/kotlin-android/check.py`(`CHOICE_CATEGORIES` 在 1468 行、`CHOICE_TIERS` 在 1471 行)。`scripts/lumos` 不動,沒有跨層。
- 測試放在 `scripts/lumos_tests/` 新分檔,跟 `test_107_choice_points.py`、`test_108_choice_cov.py` 同一層。

**2. 命名與錯誤處理:對齊**
- 列號接在已上線的之後、過門檻才給號,照 `已撤列號:` 規矩撤列。
- 樣本檔名與測試名 `t_choice_*_batch4*` 跟第五批同形(`test_108_choice_cov.py:457`、`:508`、`:607`)。
- 固定列號清單照 `_CB5_IDS`(`test_108_choice_cov.py:276`)。
- 新類別 `RET` 走既有自檢,三個常數缺一就整張表判壞,同 `check.py:1672` 起的做法,沒有另立報錯方式。

**3. 第二種做法:大致對齊,有兩處小偏差(F1、F2)**
- 雙重否定沿用 `Systems/kotlin規則包.md:105` 的判準。ROR 與 `takeIf`/`takeUnless` 不包,也一致。
- `pattern: {context: …}` 在 `configs/ast-grep/csharp-choice/rules-choice/nul.yml:8` 已有先例。`strictness: cst` 是 repo 裡第一次用,只是加在既有形狀上的比對選項,計劃也寫了理由,我不列 finding。
- 撤列辦法照第二批〈回退〉,沒有另一套。
- 釘值測試的處理跟第三批、第五批**不一樣**:我看了 `4ad615e0e`、`01f2a8179`、`4b45f2d9c` 的差異,兩批都沒有回頭改前一批的釘值測試。最接近的先例是 `d656045bb`,用 `collect(dict(tables, first=None))` 換掉傳進去的表、釘值常數不動。細節見 F1。

**4. 落點:kotlin規則包合理,規格閘有疑(F3)**
- `Systems/kotlin規則包` 寫進既有那篇即可,它已經管著整套選擇點規則與樣本,不需另開。

**F1 前批釘值測試改用濾列,少了既有做法的另一半**

severity: minor

blocking: 否,有相近先例,結構沒有分叉,但計劃沒寫清楚照哪個形狀做。

引句:「收表時先濾掉第四批列號再挑,釘值常數與排除樣式一個字都不改」

- file: `scripts/lumos_tests/test_107_choice_points.py:428` 與 `:843`、`scripts/lumos_tests/test_108_choice_cov.py:631`:三支都收兩次,`got` 用關掉新功能的表比釘值,`got_now` 用完整的真表交給 `_crb_pin_first_check` 補驗(定義在 `test_107_choice_points.py:1091`,只准指定的差異)。
- 計劃只說「收表時」濾掉,沒說 `got_now` 怎麼辦。
  - 不濾:第四批列進到舊樣本行,補驗大概率會紅,因為它只准 C-1 到 C-4 的行不同。
  - 兩邊都濾:這三支從此不再用真表看舊樣本行,也沒有比照先例補上「帶第四批列時只准哪些差異」。
- 建議在計劃寫明:照 `dict(tables, …)` 的形狀、用 `_CB4_IDS` 固定清單濾,並交代 `got_now` 的處理。

**F2 賦值規則指向 C-18 的舊形狀**

severity: minor

blocking: 否,S10 已要求賦值那一列外包雙重否定,只是做法段的描述容易讓人照舊例寫。

引句:「的雙重否定(實測巢狀 300 層:正面 41.6MB、雙重否定 240KB)」

- file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:105`:往上超過兩層的規則要整條外包 `not: {not: …}`。C-18 那種「把 not 放進關聯規則裡」明寫是判準之前的既有例外。
- 範圍 2 賦值那條寫「照 C-18」,而同一條規則還要往上多層排除 `init` 與次建構子。
- 建議改寫成「整條外包,同第三批」。

**F3 `lands_in` 列了規格閘,但沒有東西要寫進去** ⚠ 交編排者

severity: minor

blocking: 否,只影響落點標示。

引句:「**lumos 產壞法**:不改程式。實跑讀過的編法」

- file: `docs/lumos-toolchain-knowledge/Projects/選擇點表Android業務寫法_計劃.md:84`:第五批列規格閘,是因為改了 `scripts/lumos` 的 `_choice_also`,要在那篇補 WHY。
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第三批業務情境寫法_計劃.md:80`:第三批同樣動了 `scripts/lumos`。
- 本計劃範圍 6 的文件清單沒有任何一項寫進 `Systems/規格閘`。只有範圍 3「對不上才改程式」成立時才需要。
- 建議拿掉這個落點,或寫明要在那篇記什麼。

我沒有跑整套測試,也沒有建立任何暫存檔;派工指定的那行清理指令已照原樣執行。

不對齊共 3 條,其中 major 0 條
