# 第 4 輪 架構對齊席的鏡頭

先讀 /Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r4-brief.md,那是你的共同規則(隔離、輸出格式),逐條照做。一律用繁體中文回答。
你的席名:架構對齊-sonnet。實驗目錄:/tmp/lumos-seat-work/code-標明細節是誰說的/架構對齊-sonnet/。做完只跑這一行刪它:rm -rf /tmp/lumos-seat-work/code-標明細節是誰說的/架構對齊-sonnet
被審材料(完整讀):/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r4-pack-甲.patch

你唯一的工作:判這份 diff 有沒有「跟這個專案既有的做法不一樣」。不找 bug、不評風格好壞,只管一不一致。
對照鄰居(都在 scripts/lumos 裡):條款與表格的讀法(_clause_rows_noindex、_h2_section_lines、_expected_table_lines、_expected_split_cells)、測試防竄改比對(_tg_ 開頭那一族)、C# 測試方法的認法(TEST_METHOD_RE、_cs_test_attr_pattern、_cs_strip_spans)、寫回筆記(_vault_write_lock、_situation_rule_read、_situation_rule_write、cmd_situation_rule)、規格閘印字(_spec_gate_print_rejections)、終端輸出消毒(_scope_show、_kill_esc)、生效日常數(_FINDING_SEAT_SINCE、_plan_effective_day)、指令登記(HELP_WHEN、argparse 段、分派段)。慣例 skill:python-idioms。
三問,逐問答、每問附對照的 file:line:
1. 分層與依賴方向:新碼放的位置、它呼叫誰、誰呼叫它,跟鄰居一樣嗎?
2. 命名與錯誤處理:命名慣例、回傳碼與錯誤訊息的寫法、stderr 與 stdout 的用法、JSON 輸出的寫法,跟鄰居一樣嗎?
3. 第二種做法:有沒有引入專案裡原本沒有的做法,或自創了鄰居已有同功能的小工具?
嚴重度錨:major 只有「引入了第二種做法」或「跨層直呼」;命名、錯誤處理、日誌跟鄰居不一致但結構對是 minor;純風格不列。每條不對齊仍照共同規則的發現格式寫。報告最後寫「不對齊共 N 條,其中 major M 條」。判不準(鄰居本身就不一致)標 ⚠。

修補差異 `governance/review-reports/code-標明細節是誰說的/r3-repair.patch` 看 `scripts/lumos` 那一部分,測試只在要查某個案例時才翻。共同規則裡的〈修補鏡頭〉與〈三問〉也要答。
