# 第 2 輪配對案例(待驗範圍,不是已修好的證據)

## repair:第 1 輪各組原問題與守它的新測試

| 組 | 待驗行為 | 測試 |
|---|---|---|
| G1 | 叫 oasdiff 時的記憶體上限沒有測試守著(把上限關掉測試照綠) | t_contract_diff_tool_memory_cap |
| G2 | `openapi:` 那一行的值後面用 Tab 接註解時被誤判成不是 OpenAPI 3 | t_contract_diff_yaml_tab_comment |
| G2 | 只有基準那一版不是 OpenAPI 3(升級那一次推送)時,原因句叫人「改成產 OpenAPI 3」走不通 | t_contract_diff_upgrade_push_hint |
| G3 | 指令總目錄沒列 contract-diff、沒有登記測試 | t_contract_diff_registered |
| G3 | 型錄新的一節排在〈資安涵蓋〉之後,既有守衛要求〈資安涵蓋〉是最後一節 | t_csharp_security_catalog_covers_rules |

## preserve:修補處要維持的既有行為(候選)

- 被推那一版不是 OpenAPI 3、或兩版都不是時,原因句與判定維持原樣:t_contract_diff_upgrade_push_hint 裡標 ★對照★ 的案例、既有的 t_contract_diff_not_oas3 類案例。
- `openapi: 3.0.0#x` 這種沒有空白分隔的 # 不是註解,行為不變:t_contract_diff_yaml_tab_comment 的對照案例。
- 記憶體沒超過時照常比、逾時照舊算逾時:既有的 t_contract_diff_* 逾時與真工具案例。
- 指令總目錄省字之後每個指令名都還在:t_command_index_complete。
