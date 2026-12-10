severity: major

審查範圍:範圍 3、4、5、9、RETIRE-IF 與〈依據來源〉。我用系統的 ast-grep 0.51.2 在臨時目錄自造規則包與樣本實跑了 `tg-constraint` 和 `tg-call`。計劃沒給 `tg-constraint` 的 YAML,我用的規則形狀是「祖先鏈上有 `Assert.That` 或 `Assume.That` 的呼叫」,下面第 1、2 條是用這個形狀跑出來的。

1. `tg-constraint` 規則形狀不全,照字面實作會把期望值抓錯、漏掉泛型與全名的斷言
severity: major
blocking: 是 — 計劃只寫「引數裡的呼叫」,實作者得自己決定收哪一層、怎麼比頭,選錯就會把真的竄改放過
引句:「| `tg-constraint` | `Assert.That`、`Assume.That` 引數裡的呼叫(NUnit 約束式;範圍 3 的分組鍵要用) | 呼叫頭、引數清單(多,只取引數節點) |」

實跑結果:
- **一次收進多筆,不只約束呼叫:**
  - 樣本 `Assert.That(svc.Total(), Is.EqualTo(5).Within(0.01))` 收到 `svc.Total()`(實際值的呼叫)、`Is.EqualTo(5).Within(0.01)`(外層鏈)、`Is.EqualTo(5)`(內層)三筆。
  - `Is.Not.EqualTo(Foo.Bar(1))` 連 `Foo.Bar(1)` 也收。
  - `Assert.That(() => { Helper(); }, …)` 裡的 `Helper()` 也被收,它同時是 `tg-call` 敘述層的一筆,兩條規則重複收同一個呼叫。
- **外層鏈的期望值會抓錯:** 外層 `Is.EqualTo(5).Within(0.01)` 的「呼叫頭」文字含 `Is.EqualTo(5)`,引數清單只有 `[0.01]`。
  - 實作者若取外層當約束頭,「第一個引數」就是 0.01。
  - 這時把 5 改成 7,分組鍵(頭文字)跟著變,配不上而不報。
- **泛型與全名版本被漏掉:** 規則寫成「函式文字比對 `^(Assert|Assume)\.That$`」時,`Assert.That<int>(x, Is.EqualTo(5))` 和 `NUnit.Framework.Assert.That(…)` 都不命中,期望值改了不報。
  - 範圍 3 要求斷言頭去泛型,範圍 4 的跳過呼叫頭正則允許前綴 `([\w.]+\.)?`,`tg-constraint` 卻沒有同樣的規定。
- **哪些約束頭算期望值不一致:**
  - 範圍 3 只列 `Is.EqualTo`、`Is.SameAs`、`Is.EquivalentTo`。
  - 原型的 `STRONG_NU` 認 `Has.\w+(.Not)?.EqualTo`(見卷證 `cs_tg_v3b.py.txt` 第 20 行)。
  - NUnit 很常見的 `Assert.That(list, Has.Count.EqualTo(3))` 改成 4,依計劃不報。不在清單的一律不報是代裁項(要人裁第十六項),所以這一點算 minor,但計劃沒寫出這個取捨。
- **`Assume.That` 收了沒人用:** 範圍 3 只用 `Assert.That`,收 `Assume.That` 的約束只會多產生雜訊。

要補的:規則限定哪一層才算約束(例如「只收直接掛在 `Assert.That` 引數節點下、根標識字是 `Is`、`Has`、`Does` 等的最外層鏈,以內層呼叫的第一引數為期望值」)。同時要寫明斷言頭的比法(去泛型、容前綴),或明說取不到的寫進 `_TG_LIMITS`。

2. `tg-call` 的父節點清單沒涵蓋 lambda 運算式本體,xunit 的 `Assert.All` 與 `Assert.Collection` 內層斷言抓不到
severity: major
blocking: 是 — 這兩個是 xunit 的常見寫法,內層期望值被改不會報,斷言計數也會算錯
引句:「| `tg-call` | 敘述層的呼叫(`invocation_expression`,父節點是運算式敘述、`return`、箭頭本體 `=>`、`await` 這類;鏈內部的子呼叫與當引數的呼叫不另收) | 呼叫頭、引數清單(多,只取引數節點) |」

實跑結果:
- 樣本 `Assert.All(xs, x => Assert.Equal(5, x));` 與 `Assert.Collection(xs, e => Assert.Equal(1, e), …)`,內層 `Assert.Equal(5, x)` 的父節點是 `lambda_expression`。
- 用「父節點是運算式敘述」的規則,內層沒被收。只有大括號 lambda 裡的敘述 `{ Assert.Equal(2, e); }` 會被收。
- 所以 `Assert.Collection(xs, e => Assert.Equal(1, e))` 的 1 改成 2:
  - 外層 `Assert.Collection` 不在期望值位置清單裡,內層沒收,整句不報。
  - 範圍 6 的斷言句數與相等比對數也數不到內層。
- 「箭頭本體 `=>`」到底含不含 lambda 沒寫清楚。
- 原型 `AHEAD` 的處理是外層算一句、內層排除,所以「內層不收」可能是刻意的。若是刻意,要在範圍 3 寫成已知限制並列進 `_TG_LIMITS`;若不是,就要補上 lambda 運算式本體。

3. `tq/skip-added` 的「直屬」不看位置,方法最後一句的 `Assert.Pass` 會被當成無條件跳過而擋下
severity: minor
blocking: 否 — 這是少數寫法的誤擋,可以放行,不會讓系統壞掉
引句:「**「直屬」的定義:** 跳過呼叫到方法本體之間沒有 `if`、`switch`、迴圈、`try/catch`、條件運算子;」

- 新增或改過的測試最後一句寫 `Assert.Pass("done")`,「到方法本體之間」沒有條件,所以判無條件跳過而擋下。
- 這句在最後時前面的斷言都已執行,測試沒被跳過。
- 上級裁定(要人裁第三項)講的只是「前面有沒有 `return`」,沒講「呼叫之前還有沒有可執行的斷言」。我在六個裸倉庫的 HEAD 都沒搜到 `Assert.Pass`,所以沒有語料佐證出現頻率。
- 要裁:是只算排在斷言之前的,還是承認最後一句會誤擋。

4. MSTest「類別不是 public」會誤擋用 `DiscoverInternals` 的 internal 測試類別
severity: minor
blocking: 否 — 誤擋的是少數用法,放行即可
引句:「**`public` 的定義照原型:** 有 `public` 而且不是 `static` 才算 public。」

- file: `https://learn.microsoft.com/en-us/dotnet/core/testing/mstest-analyzers/mstest0002`(2026-11-06 更新版)寫明有效的 MSTest 類別是「`public`,或 `internal` 加 `[assembly: DiscoverInternals]`」。
- 計劃沒提這個例外,有 `DiscoverInternals` 的專案新增 internal 的 `[TestClass]` 會被 `tq/not-run` 擋下。
- 要不就在判讀時看程式集屬性,要不就寫進 `_TG_LIMITS`。

5. RETIRE-IF 的最小樣本是不是逐規則算,字面有兩種讀法
severity: minor
blocking: 否 — 到期那天是人評估,而且能延期
引句:「**最小樣本:** 去重後擋下至少 20 個指紋、而且來自至少 2 個專案才判;」

- 前面寫「逐規則算」,最小樣本卻沒說是每條規則各 20,還是四條規則合計 20。
- 若是合計,某條只有 2 個指紋的規則放行 2 次,放行率 100%,就會觸發「那一類降成提醒」。
- 要補一句「每條規則各自去重後滿 20 個指紋、2 個專案才判該條」。

6. 截斷事件讓放行率系統性偏低,而且偏在最需要判斷的大推送
severity: minor
blocking: 否 — 偏差方向是保守(延後撤回),計劃已承認並要求寫進 Verification
引句:「事件的候選清單被 `_gate_event_fit` 截斷時,截掉的筆數(事件帶的該規則候選筆數減清單長度)計入分母、不去重」

- file: `scripts/lumos:1935`(`_gate_event_fit`)整行上限 4096 位元組,每筆約 100 位元組,所以約 25 筆候選就會截尾。
- 被截掉的指紋拿不到,分子永遠對不到它們,分母卻照算。
- 誤報最多的大改動推送最容易被截,八成門檻因此容易達不到。
- 計劃已寫這個偏差,但沒給最嚴重時的處理。建議事件另記「被截斷的規則別」,量的人遇到截斷比例過高就不判、延期。

其餘折入段落的驗收:
- **放行率的量法對得上程式。**
  - 放行檔 `.lumos/lint-waivers.json` 以 `key` 為指紋,正好是 `_tg_cand` 的 16 碼雜湊(`scripts/lumos:58328`),放行綁指紋不綁版本(`scripts/lumos:46253` 一帶),所以「指紋 ∩ 放行檔」可算。
  - 分母為 0 與「不足就延到下一個到期日」寫得一致。
  - 同一指紋多次擋下按 `fp` 去重,沒問題。
  - 放行後改回,指紋不變、不會再被擋,不影響分母。
  - `guard-blocked` 進版控帳、`guard-run` 進本機帳,與 `_GOV_LOCAL_PAIRS` 現況(`scripts/lumos:1638`,目前沒有 `lint-new` 的項目)相容。
  - 讀整本帳而不用 `_gov_metric_events`,理由成立(`_GOV_TAIL_CAP` 只讀 24MB 檔尾,`scripts/lumos:4522`)。
- **〈依據來源〉那列有網址。** 列了 Tricorder 與 CACM 2018 兩個連結,「看了沒採取正面行動」的說法與 CACM 的定義相符。
- **撤回判斷的層次一致。** 單一規則超過八成降一類、三條擋規則都超過才整段撤回,與〈回退〉「比對那一半只退某一類」(第 700 行)和 S18 十一列對得上;`tq/unparsable` 另算也一致。
- **`_tg_cand` 指紋穩定。** 指紋由「規則、檔、ident、第幾個」雜湊而成、不帶行號,換行號或重跑不變。

沒找到問題的部分:跳過三條正則逐字對得上乙版原型;範圍 3 逐 API 的期望值位置與 MSTest、NUnit 簽名相符。

交編排者:
- 共用清單那份的效能形狀問題,我沒看到,所以沒有「子一範圍」項。
- 本席沒有碰到金流、對外送出、不可逆三類,它們與這份的關係我沒有逐類展開。
- 圖譜固定席節點(`Systems/test-guard`、`規格閘`、`pitfalls-lint-adapter`、`pitfalls-code-loop`)我沒有逐條開讀,不判「不影響」。
- 我沒有用 `git grep` 逐一核對全部函式與常數是否存在。這一輪的重點放在新規則與放行率,那部分我沒做完。

最嚴重 severity: major,blocking 共 2 條(第 1、2 條)。

臨時目錄 `/tmp/lumos-seat-work/CSharp測試比對/正確性-sonnet` 還在,收尾時我該跑這行(只刪我這一層):
`rm -rf /tmp/lumos-seat-work/CSharp測試比對/正確性-sonnet`
