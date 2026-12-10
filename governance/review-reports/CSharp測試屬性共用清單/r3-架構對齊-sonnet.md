severity: clean

我沒找到跟既有做法不一致的地方。有兩處鄰居本身就不一致,標 ⚠ 交編排者。

## 1. 分層與依賴方向:對齊

- 正則仍由 `TEST_PROFILES["csharp-xunit"]` 的 `method_re` 引用,沒有另開通道(`scripts/lumos:6313`,`method_re: TEST_METHOD_RE`)。
- `TEST_METHOD_RE` 現在是模組層字面常數(`scripts/lumos:6138`),和 `KOTLIN_TEST_RE`(`:6157`)、`JAVA_TEST_RE`(`:6171`)同一個位置。計劃改成「常數加建構函式組出」,位置不變。
- 組出式有先例:`SYMBOL_RE` 用 `SYMBOL_NAMES` 做 join 組出(`scripts/lumos:4366`),`_JS_TITLE_LIT` 也是字串片段拼接(`scripts/lumos:6270` 起那段)。
- 計劃要求新常數與建構函式放在 `TEST_PROFILES` 之前,因為模組載入時就會引用,這個順序合理。
- 所有讀者都經過 `_strip_test_comments`:
  - 殘留索引 `_platform_name_files`(`scripts/lumos:32096`)
  - `discover_test_methods`(`:7187`)
  - `_raw_test_titles`(`:78654`)
  - 另一處讀者(`:7126`)
- 新增 `csharp+strings` 只要在 `_strip_test_comments`(`:7169`)加一條分派,沒有讀者會繞過它。
- 讀者要能認這個新值,選擇點那批的 `_cs_strip_spans` 和 `_strip_c_comments(csharp=True)` 必須先在主線。這是依賴關係,不是跨層呼叫,計劃〈落地順序〉也已寫明。實際位置在 `git -C lumos-csharp-l2b show cdd0f361d:scripts/lumos` 的 `:7192`。

## 2. 命名與格式:對齊

- `attr_hint` 用斜線列加括號補充。Node 與 Dart 的列也是這個形狀(`scripts/lumos:6363`、`:6383`、`:6427`)。Kotlin 與 Java 是純斜線列(`:6324`、`:6338`)。
- 常數取名 `_CS_TEST_ATTR_NAMES` 對照 `_INV_TAG_KEYS`(`:6132`)、`SYMBOL_NAMES`,都是 `<名>_NAMES` 或 `_KEYS` 的全大寫形狀。建構函式 `_cs_test_attr_pattern()` 對照 `_cs_strip_spans`、`_test_name_boundary_re`(`:6688`),都是小寫底線加動詞或名詞。
- `csharp+strings` 沿用 `c-style+strings` 的「語法族加 `+strings`」命名(`scripts/lumos:6336`)。
- 守衛測試 `t_comment_strip_keeps_strings_all_c_style` ③ 的允許集合,計劃要求同步加上新值。
- 計劃已記錄 `csharp+strings` 與 `_CHOICE_LANGS["csharp"]` 是兩張分派表、刻意不合併(〈用詞與出處〉)。我同意,鍵的語意不同。

## 3. 第二種做法:兩個讀者收成一套,但有兩件事要交代

- 兩個讀者:`TEST_METHOD_RE` 與比對那半的判斷正則,都由 `_cs_test_attr_pattern()` 組出。這就是 `_INV_TAG_KEYS` 給 `INV_TAG_RE` 與 `_SCOPE_FIELD_OPEN_RE` 共用的同一形狀,沒有第二套。S5 測試負責鎖住這件事。
- 兄弟計劃 `Projects/CSharp測試比對_計劃.md:80,83` 的 `git grep -E` 預篩,只有名字從常數組出。「Attribute 尾、命名空間前綴」這幾條規則是用 POSIX 語法另寫一份。
  - 計劃明說它的語意不同(找繼承測試屬性的自訂屬性宣告檔),且「可寬不可窄」。
  - 兄弟計劃寫明 S5 在那份落地時一併驗它。
  - 我判定這是有明文限制、有測試把關的預篩,不算第二種做法。
  - 但那份落地前,這份的 S5 只守存在性檢查這一邊(S5 條款括號內已自陳)。
- ⚠ 新欄位 `custom_regex_strip` 與 Java 那列的取捨:
  - 欄位形狀合慣例。選填鍵靠 `.get` 讀,先例有 `file_must_match`、`file_name_match`、`name_filter`。靜態值放進 dict,符合 `scripts/lumos:6375` 的註解。
  - 目前 `_apply_test_overrides`(`scripts/lumos:6470`)沒有任何分支依 profile 欄位決定改不改別的欄位。新增這種耦合是新形狀。
  - 不新增欄位的替代做法是:自設正則被採用時,一律把 `comment_strip` 退回 `c-style`。但這會改變 Java 專案行為,計劃刻意不採。
  - Java 那列(`:6336`,`c-style+strings`)與 C# 那列碰到同一個問題:自設正則要從字串取名。計劃只修 C#,Java 留到 REVISIT:2027-06-30。這是兩列同問題兩種行為。專案沒有既有做法可對,我不硬判,交編排者。
  - 計劃已表態「刻意不動 Java」並附回頭條件,所以不列為 finding。

## 4. 落點:合理

- `Systems/test-profile-multiplatform.md` 共 87 行、約 17KB,`about_code` 只有 `scripts/lumos`。
- 它的〈核心元件〉明寫自己是 `test_profile` 機制(原 P5,`csharp-xunit`/`kotlin-junit`)的權威說明,並有 `csharp-xunit`=預設那一行。計劃要補的位置正是那裡。
- 剝法那兩段(〈剝註解改成認字串〉)也在這篇。
- `Systems/bound-tests-gate.md` 約 54KB,我沒找到講 `TEST_METHOD_RE` 的 KEY 行。計劃選擇不改它,和現況一致。
- ⚠ 新增的 `WHY:` 行,依專案格式必須有 `[出處:]` 與 `[因:]`。計劃範圍 3 只寫「新增一行 `WHY:`」沒寫欄位。這是實作寫圖譜時的 lint 項目,不是設計不一致,所以不列。

不對齊共 0 條,其中 major 0 條。
