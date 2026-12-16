# 第 4 輪 通才席的鏡頭

先讀 /Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r4-brief.md,那是你的共同規則(隔離、輸出格式),逐條照做。一律用繁體中文回答。
你的席名:通才-sonnet。實驗目錄:/tmp/lumos-seat-work/code-標明細節是誰說的/通才-sonnet/。做完只跑這一行刪它:rm -rf /tmp/lumos-seat-work/code-標明細節是誰說的/通才-sonnet
審材(完整讀):/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r4-pack-甲.patch

鏡頭:通才,照八個角度依序找,每個角度最多列 6 個候選,全部收齊再去重。先找會出錯的,再找清理類:
1. 逐行:讀每段改動的每一行,再讀它所在的整個函式。逐行問:什麼輸入、狀態、時機或平台會讓這行錯?條件反了、差一、空值、把 0 當假、複製貼上用錯變數、例外被吞、正規式沒跳脫。
2. 被刪掉的行為:這次刪掉或換掉的每一行,講出它原本守住的行為,再到新碼裡找有沒有補回來。
3. 跨檔追蹤:每個改到的函式(尤其 cmd_spec_trace、_spec_gate_front)找它的呼叫者,看有沒有呼叫端被弄壞;也看它借用的既有函式(_tg_functions、_tg_statement_spans、_tg_split_expected、_nodehome_cat_blobs_capped、_situation_rule_read/write、_h2_section_lines、_expected_table_lines、_lens_default_base)的前提有沒有被違反。
4. 重用:新碼是不是重做了專案裡已經有的東西,講出該改叫的既有函式。
5. 簡化:可以推導出來的重複狀態、稍有不同的複製貼上、過深的巢狀、死碼;講出更簡單的寫法。
6. 效率:重複計算或重複讀寫;講出更便宜的做法。
7. 修的深度:有沒有在共用機制上一層層加特例;講出更通用的改法。
8. 慣例:讀 repo 根的 CLAUDE.md,逐條對照;只在能逐字引出那條規則、也能指出違反的那一行時才報。
清理類的候選,失敗情境寫具體代價;與「跟既有寫法一不一致」有關的歸架構對齊席。講得出具體失敗情境的就列,不要因為半信半疑默默丟掉。去重後最多報 10 條,超過留最嚴重的。

修補差異 `governance/review-reports/code-標明細節是誰說的/r3-repair.patch` 看 `scripts/lumos` 那一部分,測試只在要查某個案例時才翻。共同規則裡的〈修補鏡頭〉與〈三問〉也要答。
