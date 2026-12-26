# 修補的配對案例(給複看輪獨立核對;只是待驗範圍,不是作者判定)

起點 2f2764124f6618383da646aff84063036570cdba。測試都在 `scripts/lumos_tests/test_pr_gate.py`。

| 組 | 角色 | 行為 | 預期從哪來 | 案例 |
|---|---|---|---|---|
| 工具沒裝的判法 | repair | 前面改了 PATH、第一段只是準備、換行或 & 接下一段 → 嚴格時判不清 | 預期值表 S5「工具確定沒裝才不擋」 | `t_codeloop_strict_lint_undecided` ⑥ 看不準那幾列 |
| 工具沒裝的判法 | preserve | 只叫一支工具而且沒裝(結尾 `\|\| true`、前面有一般環境變數、接管線、`{LUMOS}` 轉接)→ 不紅 | 預期值表 S5;既有規則 | 同一支 ⑥ 沒裝那幾列、⑧ |
| 同批放寬 | repair | 同一批改成只提醒或關掉、檢查沒跑成或宣告檔壞 → 判不清 | 那道閘的既有規則:放寬從下次起 | 同一支 ⑦d |
| 同批放寬 | preserve | 本來就設成只提醒 → 不紅;不帶嚴格 → 照舊放行 | 預期值表 S5 | 同一支 ⑦c、⑥b |
| 設定檔讀法 | repair | config.json 開頭有位元組順序記號 → 不紅 | 正確寫法不誤擋 | 同一支 ⑥ BOM |
| 設定檔讀法 | preserve | config.json 真的壞掉 → 判不清 | 預期值表 S5 | 同一支 ⑥、⑦ |
| 分不進那幾類的擋下 | repair | 證據寫錯 → 講哪一個、指令用佔位寫法 | 預期值表 S1 | `t_pr_gate_other_reason_commands` |
| 分不進那幾類的擋下 | preserve | 本機推送(不帶嚴格)的訊息不變 | 計劃:本機行為不動 | 既有測試 `-k t_prepush`、`-k t_code_loop` |
| 多母合併 | repair | 合過三個母以上 → 講分不出 | git 作者說明不支援 | `t_pr_gate_case_picks_latest_of_kind` ⑤ |
| 多母合併 | preserve | 一般合併照舊點名自己改的檔 | 預期值表 S2 | 同一支 ①、`t_pr_gate_code_after_review` |
| 遠端主線 | preserve | 第一個母不在主線 → 算範圍紅;已在主線 → 下一步講補審 | 預期值表 S4、S9 | `t_pr_gate_range_unresolved`、`t_pr_gate_behind_mainline` ①b |

沒有修前成功證據單獨留檔的:遠端主線那組(修前同名測試在第一輪凍結的版本就是綠的,可用起點版本重跑)。
