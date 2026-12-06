# r2 收貨紀錄(CSharp測試屬性共用清單)

## 席位收貨(六席全部交回後一次寫入)

審材:`r2-snapshot.md`(sha256 394a6f21ac676b3c3ba5e9254490f045f030ba777c4a709e6c5b69d729510394,215 行);修訂輪另附 `r2-delta.patch`(第一輪折入的計劃差異,256 行)。

席位與報告(全部 sonnet;外家未派,結論是「只有同一家模型審過」):正確性 4 條(major 1)、邊界 6 條(major 2;報告另有第 7 項席位自標 clean,是「核對後沒有行為問題」的記錄,工具不算發現,不入帳)、整合 4 條(major 1)、資源併發 3 條(major 1)、回滾 5 條(major 1)、架構對齊 2 條(F1–F2;major 0,另 ⚠ 2 條交編排者)。共 24 條,major 6。

圖譜鏡頭:派工前一刻暖鏡頭,逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:六份已是正規化格式。
- quote-check:六份全數錨定。
- refcheck:五份 missing 0;邊界席 missing 1 是 `configs/ast-grep/csharp-choice/rules-choice/api.yml`(只在選擇點那批),已知。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

席位越界:架構對齊席自承在自己的臨時目錄寫了一份 `git show` 的唯讀副本(超出「Bash 只准唯讀 git」);回滾席臨時目錄也留了一份副本。都沒改任何 repo;編排者在收齊後用字面路徑刪掉整個迴圈臨時目錄。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(A1–A2 對應報告 F1–F2)。本輪沒有指定題。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| C1、B1、I1、R1 | 真實專案有很長的屬性鏈,有界上限沒有下限會漏 | corpus-cs `Sonarr.git` 的 `src/NzbDrone.Core.Test/ParserTests/SingleEpisodeParserFixture.cs` 算最長連續 `[` 開頭行;`stryker-net.git` 的 `LinqMutatorTest.cs` 第 58–62 行 | HIT:87 行;stryker 是 `[TestMethod]` 後接一串 `[DataRow(…)]`(`DataRow` 不是起點,鏈超限整支漏) |
| RB1 | 〈回退〉第 2 步無條件刪 S5 測試,與 RETIRE-IF 的保留條件矛盾 | 讀 `r2-snapshot.md` 第 40、181 行 | HIT:第 40 行寫比對那半還用就留;第 181 行把 `t_bound_tests_cs_attr_names_single_source` 列入刪除、無但書 |
| C2、I2、RB4 | 既有守衛測試把剝法值限定三種 | 讀 `scripts/test_lumos.py` 的 `t_comment_strip_keeps_strings_all_c_style` | HIT:③ 斷言 `<= {"c-style","c-style+strings","none"}` |
| C3、RB3 | `attr_hint` 只印在偽證據那一支 | 讀 `scripts/lumos` 的 `cmd_doctor` 綁定檢查段 | HIT:`_attr` 只進 `fake.append(…不是 {_attr} 測試方法)`;`dangling` 那行沒有 |
| B3、C4 | 兄弟那句少了 `Attribute` 尾與命名空間前綴 | 讀 `Projects/CSharp測試比對_計劃.md` 範圍 1 | HIT:只寫「官方屬性名整個相等,加上名字以 `Fact`、`Theory` 結尾的」 |

其餘條目(B2、B4–B6、I3、I4、R2、R3、RB2、RB5、A1、A2)是讀計劃本文或讀席位附的 file:line 就能確認的缺漏與實測;編排者逐條讀過。B4(`[Test.Slow]` 被 `\b` 放過)照正則語意成立,`\b` 在 `t` 與 `.` 之間成立。R2、R3、B2 的耗時是席位自擬實作量的,編排者沒重跑;結論不依賴精確數字。

### 判讀

- 觀察與判準分開:
  - 上限下限(C1、B1、I1、R1)觀察成立。判準採 R1 實測:屬性鏈上限至少 128 個、單一屬性本體至少 1000 字元(R1 在六個語料倉庫量到最長 36 行接在測試屬性後、單行最長 824 字元;Sonarr 的 87 行 `[TestCase]` 每個都是起點,不靠鏈長)。下限寫成條款與預期值列,上限數字仍由實作定,但不得低於下限。
  - 下限放大後,S4 的「固定 1 秒」會跟下限打架(R1:A=1000、P=64 時 2000 行長屬性 3.4 秒)。判準改採 R2 的倍率判法(本 repo `t_arch_target_rule_show_many_fields_linear` 先例:輸入放大 4 倍時耗時要少於 8 倍,折算成加倍約 2.8 倍,這份取 3 倍):守的是「不超線性」,不是絕對秒數;`[Fact(` 那列加大到無上限版本會紅的量級(R2)。
  - B3 觀察成立;判準「規則做成同一個建構函式」採用,把三條規則從說明文字搬進程式,兩個讀者都呼叫它。I3 指出兄弟的 `git grep` 樣式其實是找自訂屬性宣告檔的「基底名」,語意不同;採用:它也從同一個常數在執行時組出,S5 涵蓋。
  - RB2 的情境②退法順序採用「先退依賴者」(兄弟兩份 → 這份 → 選擇點那批),並明寫情境②會讓非 ASCII 與 NUnit、MSTest 綁定懸空、是刻意接受。
  - RB5 的「不可逆」:release 線只前滾,回退要等下一版才到消費專案、到的那一刻綁 NUnit、MSTest 的專案被擋。採用:〈實務隱患〉不可逆那行改寫,不再寫「已排除」。
- 架構對齊 ⚠ 兩條:
  - 只在 C# 列加 `custom_regex_strip`、Java 同樣的洞不處理:維持(動 Java 超出這份範圍,Java 現有自設正則的專案已在現行行為下運作);計劃寫明這個刻意差異,並加一行回頭條件。
  - `csharp+strings` 與選擇點那批 `_CHOICE_LANGS` 的 `"csharp"` 字樣不同:維持(兩張分派表、語意不同:這裡是「C# 語法+清字串」,那裡是位置對齊剝法);〈用詞與出處〉寫一句。
- 重複報的同一件:C1=B1=I1=R1(下限);C2=I2=RB4(守衛測試 ③);C3=RB3(`attr_hint` 在偽證據);C4=B3(規則沒進常數);A1=I3(第三份名單)。

### 先查世界

這是第二輪。組一(效能與上限)、組二(共用清單)、組三(回退)在第一輪也出現且這一輪有 major,各加一行方向。

- 組一(上限下限與效能判法;C1、B1、I1、R1、R2、B2、R3):PRIOR-ART: 回溯式正則引擎的最壞情形隨輸入超線性成長,檢測方式是比較輸入加倍時的耗時比(https://arxiv.org/abs/2311.17620 、https://v8.dev/blog/non-backtracking-regexp);本 repo `t_arch_target_rule_show_many_fields_linear` 用「1 秒內,或輸入放大 4 倍時耗時少於 8 倍」。採用倍率判法(加倍不超過 3 倍)。
  方向:對 — 微軟的即時測試探索用 Roslyn 分析器在原始碼上找測試,官方也寫明它看不到 `#if` 等寫法、建置後仍以組件為準(https://devblogs.microsoft.com/dotnet/real-time-test-discovery/ 、https://learn.microsoft.com/visualstudio/test/test-explorer-faq);原始碼上的辨識本來就是近似,存在性檢查只要判名字在不在,有界正則加下限條款足夠,不換成語法樹(零依賴家規,ast-grep 是選配)。
- 組二(共用清單規則進程式;B3、C4、A1、I3):本 repo `_INV_TAG_KEYS` 一個常數組出多處的先例。
  方向:判不準 — 查了「single source of truth shared regex constant multiple readers」「attribute name list shared between analyzers」,沒有直接講這個形狀的外部來源;照 repo 先例做。
- 組三(回退;RB1、RB2、RB5):PRIOR-ART: 有依賴的變更回退時先退依賴者、再退被依賴者(https://support.liquibase.com/hc/en-us/articles/43904501295643 、https://javascript.plainenglish.io/the-hidden-danger-of-reverting-dependent-prs-a-git-horror-story-157c096c4e71 、https://www.fitgap.com/stack-guides/designing-safe-rollback-paths-for-microservices-and-distributed-dependencies)。
  方向:對 — 上面三個來源一致;這份把情境②的退法照這個順序寫。
- 組四(同步清單與文件;C2、I2、RB4、I4、C3、RB3):repo 內查證,沒有對外查。
- 組五(正則細節;B4、B5、B6):B5 依據 C# 預處理指令獨占一行(https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives),行尾可為 `\r\n`。

### 處置

24 條:折 23 條;放行 1 條(minor):
- A2(測試名前綴 `t_bound_tests_cs_*` 跟 profile 層命名不同):放行。理由:S1 的測試名是從總綱照搬的(拆分規格「測試名不改」),兄弟兩份與總綱對照表都引用它;新增的 S3–S6 跟 S1 同一組,維持同前綴讓一份計劃的測試好找。改名的代價(三份計劃與對照表一起改)大於命名一致的好處。

### 代決(工具內部取捨,編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核)

1. 下限:屬性鏈至少 128 個、單一屬性本體至少 1000 字元、預處理指令行至少 400 字元。
2. S4 改倍率判法,不用固定秒數。
3. 三條規則做成建構函式 `_cs_test_attr_pattern()`,兩個讀者與兄弟的 `git grep` 樣式都從它或 `_CS_TEST_ATTR_NAMES` 在執行時組出。
4. Java 不動,寫回頭條件。
5. 測試名前綴維持。

### 折入後核對(改稿代理交回後)

- 五組都折進計劃;兄弟 `CSharp測試比對_計劃` 只改範圍 1 那句與第 1 步 `git grep -E` 那句。spec-gate rc0(依據來源 16 列;預期值表 29 列;五條條款綁的測試尚未寫故懸空只提醒);兩份 lint 0;refcheck missing 0。
- 改稿代理超出規格逐字範圍、編排者核對程式後採用的一處:凡是名字在程式碼裡出現的綁定(NUnit、MSTest 方法、已知限制那些寫法),`cmd_doctor` 的綁定檢查判的是偽證據(`fake`)、不是懸空(`dangling`);所以〈為什麼〉、〈實務隱患〉、S1–S3、〈回退〉、已知限制講「懸空」的地方改成「偽證據」或「懸空或偽證據」;S2「綁不存在的名字判懸空」照留。
- 本紀錄原寫倍率先例是「不超過小輸入 8 倍」,改稿代理讀原測試指出實際是「輸入放大 4 倍時耗時少於 8 倍」;已在記帳前改正上面兩處。
- 其他照程式改寫:CRLF 那列的 `#if` 行寫滿 400 字元,讓指令行下限也有一列守;〈依據來源〉名字邊界那列出處改成「實測 2026-12-06」(原引本紀錄,當時還沒進 HEAD,spec-gate 擋)。
