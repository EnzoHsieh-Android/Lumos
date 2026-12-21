# code-CSharp測試比對第二版 r2 待驗案例(只列待驗範圍,不是已修好的結論)

修前 beb37b7763c358d7b1c83cd1d4b873ad091986b5 → 修後 20054b9ced04a7c11343c539aada37b5484d74c6。測試都在 scripts/test_lumos.py,用 `python3.14 scripts/test_lumos.py -k <名>` 跑。

## repair(原問題)

| 組 | 待驗行為 | 案例 |
|---|---|---|
| G1 | MSTest 抽象或 partial 類別沒有 [TestClass] 不列不會執行;一般類別照列 | t_tq_guard_cs2_r1_false_alarm |
| G2 | 既有跳過呼叫或早退 return 只改空白、理由字串不列新加跳過;條件本身改了照列 | t_tq_guard_cs2_r1_false_alarm |
| G3 | 預期字串只改字串裡的空白列 expected-changed;字串外空白不列 | t_tq_guard_cs2_r1_missed |
| G4 | 新測試 Assert.True(true, "訊息")、IsTrue、That 帶訊息列 self-compare;本體有 Assert.Fail 不列 | t_tq_guard_cs2_r1_missed、t_tq_guard_cs2_r1_name_lists |
| G5 | 既有測試本體把斷言包進非目標框架 #if 列不會執行;#if NET8_0 不列;只包非斷言不列;本來就在裡面不重報 | t_tq_guard_cs2_r1_missed |
| G6 | 測試檔改名成 .cs.disabled、.cs.bak 列 test-removed;改回 .cs 不列 | t_tq_guard_cs2_r1_missed |
| G7 | 任一版太大或讀不出的 .cs 不算比過(誠實層照列沒比過) | t_tq_guard_cs2_r1_compared_toolarge |
| G9 | lint-new 與代碼審 guard 格扣掉比過的 C# 測試檔 | t_tq_guard_cs2_r1_unseen_wiring |
| G13–G17 | 不會執行的邊界、清單名單、放行循環、有值判讀、大輸入耗時 | t_tq_guard_cs2_r1_not_run_edges、t_tq_guard_cs2_r1_name_lists、t_tq_guard_cs2_r1_waive_cycle、t_tq_guard_cs2_r1_presence_fn、t_tq_guard_cs2_large_input |

## preserve(要維持的既有行為)

| 組 | 待驗行為 | 案例 |
|---|---|---|
| G8、G10、G11 | Kotlin/Java 的比對結果、候選指紋、說明文字不變(字串外空白收成一支、語言表取鍵、候選組法共用都是重構) | `-k tq_` 的 Kotlin 測試(t_tq_guard_*、t_tq_config_* 等) |
| G9 | test-guard 那一處的沒比過清單照舊 | t_honest_test_guard_names_unseen_cs |
| G10 | 紅燈版只收 Kotlin/Java | `-k tq_redbase` 一類(搜 _tg_rb_compare 的測試) |
| 全部 | 新增告警閘 block 模式的擋與放行流程 | `-k lint_new` |
| G12 | 只改說明文字,無行為 | — |
