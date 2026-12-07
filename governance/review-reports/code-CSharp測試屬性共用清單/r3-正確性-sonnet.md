severity: clean

本輪只審修補範圍。範圍是 r3-repair-review.patch 的 134 行,外加 r3-snapshot.patch 前 445 行。snapshot 後半(第 446 到 796 行)沒讀,那是 S1 到 S6 的測試本體,不在修補範圍內。

**方法:**
- 用 `git show` 把修前(417d56aab)和修後(ba0326934)兩版 `scripts/lumos` 各輸出一份,放在臨時目錄。
- 兩版用 `importlib` 載入(`python3.14 -I`)。
- 對 `_run_bound_tests` 與 `_apply_test_overrides` 各跑同一組案例。
- 沒碰 repo 內的任何執行檔。

**問題一(原問題的修復效果):已修復**
- 案例:平台鍵是 `we\x1b[31mb`,該平台設了自設正則,綁定狀態為 fake 的 `_run_bound_tests`。
- 修前訊息:`...platforms['we\x1b[31mb'].method_regex 比得到的寫法`。repr 顯示 `\x1b`,代表訊息帶著真的 ESC 字元。
- 修後訊息:`...platforms['we\\u001b[31mb'].method_regex ...`。repr 顯示 `\\u001b`,代表控制字元已跳脫成文字。
- 判定仍是 `red`,`err` 為 None。

**問題二(相鄰路徑)與配對案例:都成立**

| 案例 | 兩版結果(修前與修後逐字相同) |
|---|---|
| repair 2a:自設正則沒被採用(`(a+)+$` 被判巢狀量詞) | `attr_hint` 等於內建清單,`comment_strip` 仍是 `csharp+strings` |
| repair 2b:kotlin 平台採用自設正則 | 提示是 `本專案自設的 test.method_regex 比得到的寫法` |
| repair 2c:多平台 `platforms['web']` | 提示指到 `platforms['web'].method_regex` |
| preserve 1:沒設自設正則,綁定 fake | 訊息印完整內建清單,`[Fact]/[Theory]/…/[DataTestMethod]` 與「(另認名字以 Fact、Theory 結尾的;自訂屬性請設 test.method_regex,…)」原樣,方括號和中文沒被跳脫 |
| preserve 2:平台鍵是 `web` | 訊息可讀,與 doctor Check T 走同一個 `_kill_esc` |
| preserve 3:綁定判定與退出碼 | 兩版的 fake 都是 `red`。real 案例我的暫存 repo 沒設好依賴,兩版都回 `unproven`,所以「real 照跑」這條只有 fake 照擋有證據。 |

這些案例沒有任何一個兩版結果不同,只有 repair 1 不同。修補只動 `_run_bound_tests` 的一行(加 `_kill_esc`),其他路徑沒被碰到,所以沒有新增回歸。

**問題三(新發現):沒有新 finding。**

**已讀、無 finding:**
- 讀者面:`attr_hint` 只有兩個讀者,doctor Check T(`scripts/lumos:2499` 已跳脫)與推送閘(已補跳脫)。兩處都走 `_kill_esc`。
- 非 C# 平台:別的內建 profile 的 `attr_hint` 是靜態字串,不含設定值,所以不印錯提示。
- 測試的改壞覆蓋:⑥到⑨我只靠讀碼對照,沒有實際翻紅變異,所以這一條屬未驗。
  - 把 `attr_hint` 賦值移出 `if rx is not None`,⑥會紅。
  - 改成只限 C# 平台,⑦會紅。
  - 把 `where` 寫死成 `"test"`,⑧會紅。
  - 去掉 `_kill_esc` 或整句提示,⑨會紅。
- 上一輪留下的紀錄(`approved_at` 與 note)我沒審,note 的措辭也不審。

**未驗範圍:**
- S1 到 S6 的正則、病態輸入、剝註解與效能測試(`process_time`、`tracemalloc`),這些不在修補範圍。
- 沒跑 repo 的測試檔。
- 圖譜固定席的 `★INVARIANT★` 逐條檢查,只做了跟這次修補直接相關的跳脫面。

臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/code-CSharp測試屬性共用清單/正確性-sonnet`)。

最嚴重 severity:clean,blocking 共 0 條。
