severity: clean

這一輪沒有找到需要擋下的問題,本輪修補我沒有挑出錯。

### 三問的回答

**①原問題的修復效果有何行為證據**

| 組 | 做法 | 結果 |
|---|---|---|
| G1 記憶體上限沒有測試守著 | 把 `_cd_one` 裡的 `rss=True` 改成 `rss=False`,跑 `t_contract_diff_tool_memory_cap` | 測試翻紅,「沒等到每支上限」那條 22.6 秒失敗,另一條也紅。未改的原碼同一支測試 6 條全過。 |
| G2 Tab 後接註解被判成不是 OpenAPI 3 | 把 `[ \t]#` 還原成 `" #"`,跑 `t_contract_diff_yaml_tab_comment` | 測試翻紅,Tab 加註解那條失敗。未改的原碼 4 條全過。 |
| G2 升級那次推送的原因句走不通 | 把 `_cd_oas3_why` 的分支拿掉,跑 `t_contract_diff_upgrade_push_hint` | 測試翻紅,5 條失敗。未改的原碼 8 條全過。 |
| G3 指令總目錄、型錄、登記 | 在真 repo 根跑 `t_csharp_security_catalog_covers_rules`、`t_command_index_complete`、`t_contract_diff_registered`、`t_contract_diff_docs_mention` | 全過。 |

- 另用真 oasdiff 驗證:`openapi: "3.0.0"` 後面接 Tab 加 `# c` 的文件,真工具能正常解析,離開碼 0。所以「認得是 OpenAPI 3 後叫工具」不會在工具那一端出錯。
- 整組 `-k contract_diff` 在真 repo 根、帶真 oasdiff 的 PATH 下跑完:337 條通過、0 失敗。
- 最慢兩支餘裕只有 3 倍:`t_contract_diff_not_openapi3_not_compared` 60.6 秒,`t_contract_diff_bad_config_not_silent_off` 59.3 秒。當時機器上有別的測試同時在跑,所以這個數字偏悲觀。

**②修補處的正常、錯誤與相鄰路徑是否仍成立**
- `_cd_oas3_why` 把「基準那一版是、被推那一版是」「被推那一版不是」「兩版都不是」三種情況都還原成原句。只有「基準不是、被推是」這一種換成新原因句,判定結果沒變。
- 這三種對照案例都在 `t_contract_diff_upgrade_push_hint` 裡,手動 `--diff` 的對照案例也在,都通過。
- `openapi: 3.0.0#x` 維持叫工具。`openapi: "3.0.0"#x` 維持判成不是 OpenAPI 3。
- 指令總目錄改了幾列的措辭騰字數,`t_command_index_complete` 的 4500 字元上限仍過,每個指令名與每個子檔都還在。我沒看出省字造成語意丟失。

**③新發現的同一案例在修前、修後各是什麼結果**
- 沒有新發現,所以沒有需要比對修前、修後的案例。
- 修前版本(`c9df9460…`)我只讀了修補差異,沒有另外跑修前的測試。所以「原問題在修前會重現」這一點,我只用「拿掉修補後測試翻紅」間接證明,沒有直接在修前提交上重跑。

### 驗過與未驗的範圍
- 讀了修補差異裡的程式、測試、型錄、指令總目錄與兩篇筆記的改動。
- 另外讀了 `_cd_is_oas3`、`_cd_settings`、`_cd_run`、`_cd_compare_in`、`_cd_one`、`_cd_finish`,這幾個函式沒有新增回歸。
- 各自跑過上面的 `-k` 子集,沒有改動 repo 根。
- 沒有跑 `lumos pitfalls --diff`(圖譜鏡頭附帶的範圍計算在派工時超時,派工詞說不用自己補算),也沒有逐條判 pitfalls claims。
- 沒有實跑任何 `LUMOS_SKIP_*`。
- 計劃筆記沒有審。
- 清理類的簡化、效率、重用角度沒有新增候選。

最高等級:clean
