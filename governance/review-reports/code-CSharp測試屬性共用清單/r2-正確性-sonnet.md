severity: minor

我拿修前 b7ad4689 與修後 417d56aa 的 `scripts/lumos`,各複製到臨時目錄載入同一支探針跑過。repair 的行為修好了,preserve 1 到 4 也都成立。但新增的提示分支有一塊測試守不住。

1. 提示只在「自設正則被採用」時才改,這個邊界與其他平台、多平台的 `{where}` 沒有測試守住
severity: minor
blocking: 否 — 我造出兩個壞法,新增與既有測試照綠;這屬測試覆蓋,不是修補本身的行為錯誤。
引句:「prof["attr_hint"] = f"本專案自設的 {where}.method_regex 比得到的寫法"」
- 壞法一:把 `attr_hint` 改寫也放進 `else`(自設正則被 `_safe_user_regex` 擋下、實際用內建正則時)。
- 壞法二:把 `{where}` 寫死成 `test`,讓多平台印出錯的位置。
- 兩個壞法我都在複製出來的測試檔(sha 與 anchor-baseline 登記的 `320c4784…` 相符)上跑 `-k t_bound_tests_cs_custom_regex`,結果都是 `6 passed, 0 failed`。
- 原因:⑤只測「採用」這一條,②只比名字集合,④讀的是全域 `TEST_PROFILES`。
- 其他平台(kotlin、java、swift、node、python 等)改提示這條,全測試檔沒有案例。
- 歸因:有證據的原有漏查。這個分支是修補才加的,沒有前一版可比;修補只補了「採用」那一條。
- 只有這兩個壞法在我的探針跑得出提示錯誤:壞法一已用複本跑過(不採用時 `attr_hint='MUT'`),壞法二只確認測試仍綠。
- ⚠ 計劃 S3 與 preserve 2、3、4 都要求這幾條,是否升 major 請編排者裁。

已驗主張(兩版同一案例,命令是 `python3.14 probe.py <目錄> before|after`)

| 案例 | 修前 | 修後 |
|---|---|---|
| repair:自設正則 `\[MyTest\]…`,檔裡 `[Test] void NuCase` | 分類 fake,推送閘擋下,訊息列出 `[Fact]/[Theory]/…/[DataTestMethod]` 整串內建清單 | 分類 fake,照擋,訊息是「認得的測試寫法:本專案自設的 test.method_regex 比得到的寫法」,沒有內建清單 |
| preserve 1:沒設自設正則,`[STATestMethod]` | fake,印內建清單加「自訂屬性請設 test.method_regex」 | 完全相同 |
| preserve 2:巢狀量詞 `(a+)+b` 與編不過的 `(unclosed` | 警告「不採用」,`attr_hint` 與 `comment_strip` 維持內建 | 相同;`NuCase` 仍判 real |
| preserve 3:kotlin、java、swift、node-jest、python、dart、playwright、maestro 設自設正則 | 提示維持各自內建 | 提示改成「本專案自設的 test.method_regex…」,推送閘與分類都沒丟例外;maestro 的 `plain` 判 dangling,走另一條訊息 |
| preserve 4:`platforms` 下 `web` 設 `method_regex`,`api` 沒設 | web 與 api 的提示都維持內建 | web 的提示是「platforms['web'].method_regex」;`api:StaCase` 仍印內建清單(兩版各跑過);全域 `TEST_PROFILES` 沒被改到(複本隔離) |

回答三問
1. 原問題修好了:同一案例修前列內建清單,修後指向自設正則,證據見上表第一列。
2. 修補處的相鄰路徑仍成立:無自設正則、自設正則被拒、其他平台、多平台各平台獨立,都已跑過兩版。
3. 新發現只有上面第 1 條,修前沒有這個分支,所以沒有同一案例的修前結果。

已讀,無其他 finding
- `_apply_test_overrides` 在複本上改,不會污染全域 `TEST_PROFILES`。
- 三個讀 `attr_hint` 的地方(doctor Check T、推送閘、`_run_bound_tests`)在各平台都有值,沒有 KeyError。
- doctor 偽證據行因此會讀成「不是 本專案自設的 … 比得到的寫法 測試方法」,語句稍生硬,屬措辭。

未驗範圍
- 我只重驗了這次修補的相鄰路徑,沒有重審第 1 輪的正則與剝註解。
- 固定席筆記沒有逐篇重讀;修補只動 `_apply_test_overrides` 的提示一行,看不出會破壞其中的 INVARIANT。
- 沒有跑全套測試。

臨時目錄已用字面指令清掉,gctl 現場(我自己跑出來的)也已刪。

最嚴重 severity:minor,blocking 共 0 條。
