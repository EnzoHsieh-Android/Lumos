# code-CSharp測試比對第二版 r3 待驗案例(只列待驗範圍,不是已修好的結論)

修前 20054b9ced04a7c11343c539aada37b5484d74c6 → 修後 98bd2800a3ae5f58786acbf6a8e15cfe1c723954。測試都在 scripts/test_lumos.py,用 `python3.14 scripts/test_lumos.py -k <名>` 跑。

## repair(原問題)

| 組 | 待驗行為 | 案例 |
|---|---|---|
| G1 | 既有跳過呼叫(Skip.If、Assert.SkipWhen、Assert.Ignore 等)條件裡的字串改了要列新加跳過;只改理由字串(含具名 reason: 與內插字串)或空白不列 | t_tq_guard_cs2_r2_skip_condition_strings |
| G2 | 外層已有同條件 #if DEBUG、本體再包一次不重報;C# 紅燈版紀錄不列 redbase-weakened、列 redbase-unreadable | t_tq_guard_cs2_r2_new_fields |
| G3 | `_tg_pairs` 拿掉預設配對鍵後,Kotlin 與 C# 的配對照舊(兩語言都從語言表取鍵) | t_tq_guard_cs2_removed、t_tq_guard_cs2_probes |
| G4 | 「只含目標框架符號」的 #if 判法收成一支後,測試外層與本體兩處判讀照舊 | t_tq_guard_cs2_r1_missed、t_tq_guard_cs2_not_run |
| K2 | 內插字串洞裡只改空白會被列成期望值被改:寫進已知限制,不修 | `-k tq_guard_cli_contract`(限制句逐字比對) |

## preserve(要維持的既有行為)

| 組 | 待驗行為 | 案例 |
|---|---|---|
| G1 | 跳過呼叫沒改的不列;Kotlin 的跳過判讀與指紋不變 | t_tq_guard_cs2_skip_call、`-k tq_guard` 的 Kotlin 測試 |
| G2 | Kotlin/Java 紅燈版比對照舊 | `-k tq_guard_redbase`(t_tq_guard_redbase_weakened 等) |
| 全部 | 新增告警閘 block 模式的擋與放行流程 | `-k lint_new` |
