# r3 折入規格(CSharp測試屬性共用清單)

主要改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md`(開頭 frontmatter 不動)。另准改:
- `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`:第 1 步 `git grep -E` 樣式那句(組四 I4)與〈回退〉第 5 項(組三 RB1),各只改那一句。
- `docs/lumos-toolchain-knowledge/Projects/CSharp測試守衛_計劃.md`:〈要人裁〉第十一、十八項把講 NUnit、MSTest 現況或回退後「懸空」的用字改成「偽證據」(組四 I6),只改這兩處用字。

每組改完,計劃裡同一件事的其他出處(摘要、白話、〈現況〉、範圍、〈不做〉、〈實務隱患〉、驗收條款、〈預期值表〉、〈回退〉、〈落地順序〉、RETIRE-IF、〈依據來源〉、〈用詞與出處〉、〈原計劃條款對照〉)一起改到一致。〈審計修正紀錄〉加一段「r3 設計審(2026-12-07)」逐組條列,寫明代決項「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核」。條款句式照既有 `當…時…應…不得…` 加 `[test:]`;不新增測試名(新增的預期值列綁既有六支之一)。

## 組一 效能、上限、記憶體(R1、R2、R3、R4、R5、C3、C4)

- 範圍 2 有界量詞那點改寫:
  - 上限寫成具名常數(名字由實作定,放在 `_CS_TEST_ATTR_NAMES` 旁),每個常數有下限與天花板,天花板=下限的 2 倍:屬性鏈 128–256 個屬性、單一屬性本體 1000–2000 字元、預處理指令行 400–800 字元。另外命名空間前綴段數、名字長度、各處空白也都用有界量詞(C4;數字由實作定,寫進同一組常數)。
  - 計數口徑(R4、C3、R5):上限一律數字元。屬性本體=方括號之間的全部字元(含屬性名與小括號);指令行=從 `#` 到行尾、不含 `\r`、`\n`。屬性鏈數的是屬性個數;夾在屬性之間的預處理指令行不占名額,但任兩個屬性之間至多 2 行指令行。
  - 形狀(R3):本體與字串寫成展開式——一般字元用單一字元類一段一段吃,只有遇到內層方括號或字串時才進群組;內層方括號與字串的個數也設上限(由實作定,寫進常數)。不用佔有式(`TEST_METHOD_RE` 是模組層常數、要能在舊 Python 載入,見 `t_lumos_module_level_regex_loads_on_old_python`)。依據寫 repo 既有的 `_strip_c_comments` 上方註解(同型事故與展開式解法)。
- S4 條款改寫(R1、R2):
  - 判法改成:用 `time.process_time()` 量 CPU 時間、每個尺寸跑三次取最小值,輸入放大 4 倍時耗時少於 8 倍(本 repo `t_arch_target_rule_show_many_fields_linear` 先例),不得隨輸入長度超線性成長。刪掉「1 秒內,或輸入加倍時耗時不超過 3 倍」。
  - 加一句:上限常數每個都落在「下限 ≤ 值 ≤ 天花板」,由 S4 那支測試直接讀常數斷言。
  - 加一句記憶體:最壞輸入(預期值表那列)用 `tracemalloc` 量峰值不超過 64MB。
- 預期值表 S4 那幾列照改成「放大 4 倍耗時少於 8 倍」;加兩列:
  - 「上限常數範圍」:讀常數 → 每個都在下限與天花板之間。
  - 「記憶體」:連續 16 支 `[TestCase(…)]`、每支本體 2000 字元且含 40 個字串,再接方法 → `tracemalloc` 峰值 ≤ 64MB,方法照認。
- S1 預期值表加一列(R5):`[TestMethod]` 後接 128 個 `[DataRow(…)]`、每個前後各包一行 `#if`/`#endif` → 認得。LC3 那列寫明「方括號之間 1000 字元」(C3)。
- 〈實務隱患〉效能那條:把「量級在秒內」改成依上限常數的天花板算出的量級,並寫明天花板由 S4 鎖住。

## 組二 下游讀者與出口提示(I1、I2、R6)

- 範圍 2 同步清單補「經 `methods_for` / `discover_test_methods` 間接讀同一份集合的讀者」:規格閘留痕推送閘、`spec-trace`、修正關卡的 `tests-exist`、派工鏡頭的綁定測試徽章(I1 列的那幾處,寫函式名、不寫行號)。寫明規格閘留痕的行為變化:已完成計劃留痕裡綁 NUnit、MSTest 的測試,現在被判找不到、只記一句不擋;改後被判存在、會真跑,紅了或證不出跑過就擋。預期值表加一列(綁 S1)。〈回退〉第 4 步發布說明那句補這件事。
- 範圍 2 說明字樣那點補(I2):推送閘 `_run_bound_tests` 的偽證據訊息也帶 `attr_hint`(只多印說明、不改擋放行)。〈實務隱患〉自訂屬性那條的「出口提示正好印給這種情形」改成兩處都印。預期值表加一列(綁 S3):推送閘擋下自訂屬性綁定時,訊息含 `test.method_regex`。
- S3 與 `attr_hint` 說明(R6):自設 `test.method_regex` 要用有界量詞(`{0,N}`)才過得了 `_safe_user_regex`;S3 預期值表加一列「用範例寫法、帶屬性鏈的自設正則被採用,不被退回內建」,範例寫法寫在計劃裡。

## 組三 回退(RB1、RB2、RB3、RB4、RB5、RB6、B2)

- 〈回退〉補反方向(RB1):比對那份單獨退時,S5 測試裡比對那半的斷言(比對那半的正則與 `git grep -E` 基底名樣式)由比對那份的回退一起拿掉,S5 回到只斷言存在性檢查這一邊;兄弟 `CSharp測試比對_計劃.md`〈回退〉第 5 項補同一句。
- 「只退剝法」那段(RB2)補:S6 條款文字與預期值表改成「字串裡的屬性會被當成測試方法(已知限制)」並解綁刪掉的測試;`Systems/test-profile-multiplatform` 講 `csharp+strings`、`custom_regex_strip` 的文字改回;兩份 `reference.md` 中主線那份(`skills/lumos-project-notes/reference.md`)照改;`WHY:` 行標 `[status:superseded]` 加 `[被取代:]`。〈實務隱患〉收假測試那條補「只退剝法後回到這個狀態」。
- 〈回退〉加一步(RB3):回退那次提交把這份的三條 REVISIT 各加 `[closed:日期 理由]`(理由至少 4 個實字),寫法照兄弟〈回退〉第 9 項。`_cs_strip_spans` 那條的 `when-status` 改成同時認 `done` 與 `superseded`(`when-status` 接受 `done|superseded`,寫法照 lumos-project-notes skill)。
- 「release 線只前滾」刪掉(RB4),〈實務隱患〉與〈回退〉第 4 步改寫成:回退何時到消費專案看安裝方式——軟連結到來源 clone 的,來源 clone 更新就到;複製進專案的要重跑更新;對外發布線(release 分支、tag)目前沒有落地,引 [[Projects/全repo審視_計劃]] 第 7 項。到的那一刻綁 NUnit、MSTest 的專案會被擋,出口同自設 `test.method_regex`。
- RB5:加一行 `REVISIT:2027-06-30 查接上的 C# 專案治理帳裡綁定測試閘判偽證據、事後證明是真測試(漏認)的筆數與放行紀錄,有就交人裁要不要回退或改正則`,〈回退〉開頭「要人裁定撤掉時」那句指到這一行。
- RB6:〈回退〉第 3 步補總綱〈要人裁〉第十一、十八項的狀態改回(寫成「已撤回」並附日期),與兄弟讀結果檔 S3 預期值表那列;回退時用 `lumos decision-add` 記翻案(寫法照兄弟〈回退〉第 7 項)。
- B2:RETIRE-IF 那句「〈回退〉第 2 步同一條但書」改成指第 1 步與第 2 步兩處(常數與建構函式在第 1 步、S5 測試在第 2 步)。

## 組四 文件與兄弟一致(I3、I4、I5、I6)

- 範圍 3 與〈回退〉第 3 步(I3):不改 `slim/skills/lumos-project-notes/reference.md`(`slim/FROZEN.md` 2026-08-20 起凍結),寫明理由;只改 `skills/lumos-project-notes/reference.md`。
- 兄弟第 1 步 `git grep -E` 那句(I4):寫明「全文是基底名的超集(前面的 `[[:alnum:]_]*` 吃掉 `Fact`、`Theory` 結尾的名字,所以 `SkippableFact` 不必列名)」;這份 S5 對它的斷言是「常數裡每個名字都被這個樣式比中」(不窄於常數),不是逐字比全文。
- 範圍 1 建構函式(I5):`_cs_test_attr_pattern()` 加一個選填參數放額外的屬性名(比對那半的自訂屬性用),額外名字套同一套邊界與 `Attribute` 尾、命名空間前綴規則;寫明邊界用前瞻、不吃字元(逗號合併鏈與收尾 `]` 要留給後面)。S5 加一句:帶額外名字時兩個讀者判一致。
- 總綱第十一、十八項(I6):用字改成偽證據(見開頭准改範圍)。

## 組五 正則細節與已知限制(C1、C2、C5、B1、B3)

- C1:範圍 2 下限依據那句改成:語料裡測試屬性後接非起點屬性最長 35–36 行(stryker-net 的 `[TestMethod]` 加 `[DataRow]` 形狀);Sonarr 那支檔 `should_parse_single_episode` 前有 181 個 `[TestCase]`(緊鄰最長 87 行,中間夾空行與註解),但每個都是起點、不靠鏈長;取 128 留餘裕。
- C5:屬性名前綴認 `global::`(依 C# 別名限定詞規格);S1 預期值表加一列 `[global::NUnit.Framework.Test] public void G1()` → 認得;S5 輸入補這一種。
- C2、B1:已知限制補兩條,各寫失敗方向:
  - 預處理指令行(`#region`、`#pragma` 等)的文字裡含 `/*` 或引號時,剝法(選擇點那批 `_cs_strip_spans`)會把它當註解或字串起點、吞掉後面的真測試 → 被擋;舊 `c-style` 同樣,這份不動選擇點那批。
  - 多行 `$@"…"` 內插字串的洞裡含雙引號時,剝法會提早收掉字串,字串裡後半段的假測試會被收成存在 → 放過,由真跑補上(真跑時找不到那支測試會判證不出跑過)。S6 條款文字改成不宣稱涵蓋這一種,預期值表 S6 加一列記這個已知限制(綁 S6、期望值寫「目前會收,已知限制」)。
- B3:「小括號裡可含一層括號」改成「一層小括號或一層方括號」,S1 預期值表加一列 `[Values(new[]{1,2}), Test] public void V1()` → 認得。

## 編輯性

- 範圍 3 新增的 `WHY:` 行寫齊 `[出處:]`、`[因:]`(架構對齊席 ⚠)。

## 交回前自查

- `python3.14 scripts/lumos lint Projects/CSharp測試屬性共用清單_計劃`、`python3.14 scripts/lumos lint Projects/CSharp測試比對_計劃`、`python3.14 scripts/lumos lint Projects/CSharp測試守衛_計劃`、`python3.14 scripts/lumos spec-gate Projects/CSharp測試屬性共用清單_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md --repo .`。
- 交回時列:每組改了哪幾處、預期值表新增的列、任何照程式現況做不到而改寫的地方與理由。
