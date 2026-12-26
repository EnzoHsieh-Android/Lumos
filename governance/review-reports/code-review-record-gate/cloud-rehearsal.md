# 重演送到 GitHub 的機器跑(2026-12-26)

用 `scripts/cloud_run.py send` 把綁在條款上的測試送到 GitHub 的機器跑。測試在那台機器上造真的合併提交,跑流程檔那幾步的原文;測試過=那一步在那台機器上真的紅(離開碼 1)、講對原因,補齊之後變成 0。

- 被測提交:c5a81bcd666e07ff567b29b52b52e3e218ef096e
- 執行:https://github.com/EnzoHsieh-Android/Lumos/actions/runs/51921733356(編號 34aad37b74d944e1)

| 測試 | 違規的形狀 | 結果 | 秒數 |
|---|---|---|---|
| t_pr_gate_review_record | 高風險、沒有審查紀錄;補上之後放行 | 過 | 33.3 |
| t_pr_gate_ledger_uncommitted | 記了但帳本沒提交 | 過 | 26.5 |
| t_pr_gate_code_after_review | 審過之後又改程式 | 過 | 47.8 |

界線:每支只跑一次;這是試跑,不是放行證據;不是真的違規合併請求。工作接線(那一步紅了,檢查全綠也要跟著紅)由 t_pr_gate_wiring 與檢查全綠總結的既有測試守,沒有在線上實際看過。
