severity: clean

這是 r3 架構對齊席的報告。這一輪的修補(`_test_ref_hit` 帶冒號只整串比)沒有引入第二種做法,也沒有跨層直呼。我在 `/Users/enzo/harness/lumos-csharp-realrun-fixes` 只讀程式,只跑了 `-k cs_dotted`(40 支全過)。

**1. 分層與依賴方向:對齊**
- 新規則只加在唯一入口 `_test_ref_hit`(`scripts/lumos:27957`),沒有在呼叫端散落 `if` 或 `stack == "csharp"`。
- `_test_ref_method`(`scripts/lumos:27939`)沒動。`_choice_test_blobs` 對結果列的比法照舊。
- 呼叫端我數到 10 處:2497、16626、16898、18009、18028、26695、37439、57393、79358、81483。派工詞寫「九處」,入口說明寫「十處呼叫端」,後者才對,不影響行為。
- 筆記寫在既有節點:Issue 的 PITFALL 行、Systems/規格閘。格式與鄰居的 `PITFALL:` 行一致,有 `[出處][根因][修法][test][同族]`。

**2. 命名與錯誤處理:對齊**
- 測試名 `t_spec_gate_push_cs_dotted_cfg_gone` 沿用同組的 `_cs_dotted_` 與 `t_spec_gate_push_*` 命名。
- 測試用既有的 `_rrf_cs_repo`、`_rrf_run`、`_sg_plan2`、`_sg_commit`、`_ck_cleanup`,沒有另立一套。
- 冒號判斷同時認半形與全形,跟 `_split_test_ref_ex`(`scripts/lumos:6764`)的 `[:：]` 一致。

**3. 第二種做法:沒有**
- 沒有新的讀檔、路徑或跳脫工具函式。
- 結構檢查(`_rrf_mset_compares`)會抓任何繞過入口的直接比對,這一輪沒有繞過。

**具體輸入走查(都沒發現不一致)**
- `csharp:A.M`、`csharp：A.M`、`A:b.M`:整串不在集合就回 None。拿掉這條規則,前兩個會取到 `M` 而判成存在。
- `A.M:x`:修補前後都是 None,因為方法段 `M:x` 不在集合裡。
- `A::M`、`:M`、`M:`:沒有點,修補前後都整串比,結果不變。
- C# 合法名字不含冒號:命名空間、類別、方法名沒有。明確介面實作寫成 `IFoo.Method`,也沒有冒號。
- 帶冒號的名字若整串就在集合裡,仍判存在(單元測試 `a:b.M5` 那格已驗)。
- Python 與 Kotlin 在 `dotted=True`:`_dotted_ident` 要求點號兩邊都是識別字,帶冒號的名字本來就不取最後一段,所以跟主線版判定一致。
- 多平台設定下前綴已被切掉:名字本身帶冒號才受影響(例如 `csharp:A:B.M` 的 `A:B.M`)。這種名字本來就不是合法 C# 名字,從存在變成懸空,兩種都是擋。

**新測試有沒有驗到**
- 拿掉整條規則:`csharp:PayTests.M5` 會被取到 `M5`,單元測試的前三格與 `t_spec_gate_push_cs_dotted_cfg_gone` 的 `gone=True` 幾格會紅(推送前不再擋、還會去跑)。
- 只認半形:`csharp：PayTests.M5` 那格會紅。
- 只認全形:半形那幾格會紅。
- 「不帶冒號的 `PayTests.M5` 照跑」那格守住不誤擋。
- `csharp:M5` 與 `jvm:fee_jvm` 兩格拿掉規則也不會紅,因為它們沒有點,修補前後都是整串比。這兩格是無差別的,但沒有任何改壞能讓它們漏過,不構成問題。

**未驗範圍:** 我沒有在單平台 C# 推送前路徑對全形冒號名字(`csharp：PayTests.M5`)做端到端實跑。`cfg_gone` 的判斷只看半形 `":"`,全形名字會往下走、被判懸空而擋下,我沒確認它的訊息。兩種都是擋,我也講不出具體的壞行為,所以不列為 finding。

我沒有建臨時目錄,所以不需要清理。
