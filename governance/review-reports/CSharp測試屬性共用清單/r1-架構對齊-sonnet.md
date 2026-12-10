severity: major

總覽:專案既有做法是每個測試棧在 `TEST_PROFILES` 放一列,各自帶 `method_re`、`comment_strip`、`attr_hint`。這份計劃的程式端(正則、`comment_strip`、`attr_hint`)都放在這條路上,第 1、2 問對齊。有兩處不對齊:「同一份基本清單」沒有程式端的單一來源(第 3 問),`lands_in` 掛錯家(第 4 問)。我只用唯讀指令讀了 `lumos-csharp-l3`,以及 `lumos-csharp-l2b` 的 `cdd0f361d`。

## 1. 分層與依賴方向:對齊

- 正則仍是模組層的具名常數 `TEST_METHOD_RE`,由 `csharp-xunit` 那列以 `method_re` 引用。位置在 `scripts/lumos:6138`(列在 `scripts/lumos:6314`),選擇點那版在 l2b `cdd0f361d:scripts/lumos:6131`。Kotlin 和 Java 也是各自一個常數,Java 的是 `JAVA_TEST_RE`(`scripts/lumos:6171`)。
- 讀者全走 profile。`discover_test_methods`(`scripts/lumos:7187`)用 `profile["method_re"]` 和 `profile.get("comment_strip","c-style")`,另有 `scripts/lumos:7126` 與 `scripts/lumos:7243` 兩處也用同樣的取法。計劃沒有另開讀路徑,`test.method_regex` 覆蓋照舊走 `_apply_test_overrides`。
- 計劃要求新括號一律用非擷取群組,因為 `_test_name_of_match`(`scripts/lumos:7141`)取第一個非空群組當方法名。這和 `JAVA_TEST_RE` 的寫法一致。
- 計劃沒有繞過 profile 另開路。

## 2. 命名與格式:對齊,另有一處措辭沒定

- `comment_strip` 的值 `"c-style+strings"` 是既有字樣,Java 那列在 `scripts/lumos:6336` 已用。
- 測試名 `t_bound_tests_cs_test_method_re_frameworks` 跟鄰居的 `t_bound_tests_*` 命名一致。
- 條款句式 `當…時…應…不得…`,以及 `[test:]` 和 `[manual:]` 標記,都照專案慣例。
- `attr_hint` 只寫了「改成含 NUnit、MSTest」,沒給實際字串。鄰居的格式是用斜線列屬性名,例如 `"@Test/@ParameterizedTest/@RepeatedTest"`(`scripts/lumos:6324`)。它會被印進「不是 {attr_hint} 測試方法」這句使用者看得到的訊息(`scripts/lumos:2499` 一帶)。但這份的規則含「`Fact`、`Theory` 結尾」,斜線列表列不完。Swift 和 Dart 兩列用的是描述句(`scripts/lumos:6408`、`scripts/lumos:6383`)。所以鄰居本身兩種格式並存,這是我標 ⚠ 的點:這一點專案沒有單一既有做法,請編排者決定是否要計劃釘死字串。我不判它不對齊。

## 3. 第二種做法

`comment_strip` 的改法對齊:Java 那列已經是 `c-style+strings`(`scripts/lumos:6336`),原因和計劃的反例(字串裡的假簽章)同一類。Java 那列有註解說明為什麼要剝字串,計劃沒要求 C# 那列補同樣的註解。這屬風格,不列。

但「同一份基本清單」不對齊,見 F1。

F1. 基本清單沒有程式端單一來源,同一份清單會在三處各寫一遍
severity: major
blocking: 是 — 引入第二種做法,後面接手的人要在 Python 正則和 ERE 兩套寫法之間猜哪份是準的
引句:「C# 測試屬性的基本清單只訂這一份,比對([[Projects/CSharp測試比對_計劃]] 範圍 1)與綁定測試的存在性檢查(範圍 2 的 `TEST_METHOD_RE`)都照它」
- 這份計劃把清單寫成散文,實作只落在 `TEST_METHOD_RE` 一個正則。計劃沒指定程式裡的具名常數或共用片段讓兩個讀者共用。
- 兄弟計劃(`Projects/CSharp測試比對_計劃.md` 範圍 1)另寫了兩份編碼:一份是第 3 步的 Python 正則「判有無測試屬性」,另一份是第 1 步 `git grep -E` 的 POSIX 樣式,內含 `(Fact|Theory|Test|TestCase|TestCaseSource|TestMethod|DataTestMethod)`。見 `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md:83`。
- 這份的 S1 只綁 `TEST_METHOD_RE` 一個測試。沒有任何測試或守衛去鎖「比對那份清單等於這份清單」。
- 那條 ERE 還比共用清單寬:`[[:alnum:]_]*(Test)` 會把 `MyTest` 之類的基底型別也當命中。共用清單只收「整個相等」加 `Fact`/`Theory` 結尾。清單本來要消滅的分岔,已經在文字上出現了。
- 專案既有的做法是抽成單一來源:
  - `_INV_TAG_KEYS`(`scripts/lumos:6132`)被 `INV_TAG_RE` 與範圍回指的欄位判法共用,註解寫「不各抄一份」。
  - `scripts/lumos:38666` 也寫了「正典只有兩張表」。
- 建議收法:把清單落成一個具名的程式端單一來源,三處都從它組出,再加一個漂移守衛。

## 4. 落點:不對齊

F2. `lands_in` 掛的家不是講 `TEST_METHOD_RE`、`method_re`、`comment_strip` 的那篇,範圍 3 要改的「那幾行」也不存在
severity: minor
blocking: 否 — 結構沒分岔,只是筆記落點錯,改掛正確的家就好
引句:「`Systems/bound-tests-gate` 裡講 `TEST_METHOD_RE` 只認 xunit 那幾行改成講同一份基本清單」
- `Systems/bound-tests-gate` 是 54856 位元組。負責範圍是「推送前與 CI 跑哪些測試:合約測試閘、掛鉤閘順序、CI 範圍判定與外部工具安裝」,不含各閘自己的判定。見 `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:8`。
- 我用 grep 查這篇的 `TEST_METHOD_RE`、`attr_hint`、`method_re`、`[Fact]`,沒有任何一行命中。`Systems/` 底下也沒有任何一篇提到 `TEST_METHOD_RE`。
- 講 profile 的家是 `Systems/test-profile-multiplatform`,17435 位元組。它的 KEY 已逐棧記錄:
  - Dart 見 `Systems/test-profile-multiplatform.md:31`。
  - Python 見 `Systems/test-profile-multiplatform.md:32`。
  - `JAVA_TEST_RE` 與 `c-style+strings` 的由來見 `Systems/test-profile-multiplatform.md:33`。
  - `method_regex` 覆蓋見 `Systems/test-profile-multiplatform.md:78`。
- 所以「C# 那列認 NUnit、MSTest、剝字串」照鄰居的慣例該寫進 `test-profile-multiplatform`。範圍 3 說要「改的那幾行」現狀不存在,變成新增而不是修改。〈回退〉第 3 步「改回或標作廢」也沒有原文可回。
- 若堅持掛 `bound-tests-gate`,它的 `about_code` 雖含 `scripts/lumos`(`Systems/bound-tests-gate.md:73`),但那篇的責任文字沒涵蓋正則怎麼認測試。⚠ 是否要同時放寬責任文字,請編排者裁。

不對齊共 2 條,其中 major 1 條。另有 1 個 ⚠(`attr_hint` 字串格式,鄰居本身兩種格式並存,未列入條數)。
