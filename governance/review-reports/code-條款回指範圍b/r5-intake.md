# code-條款回指範圍b r5 收貨紀錄

第五輪由使用者裁定加開(2026-12-02「加開第五輪 (Recommended)」);第四輪修補後由實作者對修補差異重跑機械式變異,摘要見同目錄 r4-mutation.md。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 種類 | 案例 | 對應 r4 發現 | 守它的測試 |
|---|---|---|---|---|
| G1 | repair | `LUMOS_SCOPE_COVER_SINCE` 設 `20261201`、`2026-W01-1`、`2026-12-01T00` → 退回預設 2026-12-15、stderr 有「不採用」 | r4 C1 | `t_spec_gate_scope_coverage_old_plan_hint` |
| G1 | repair | 舊計劃條款寫 `[Scope:2]` 或錯位 `[scope:2]` → 規格閘照印 ⚠(不只新計劃) | r4 I1 | `t_spec_gate_scope_marker_variants`、`t_spec_gate_scope_bad_marker` |
| G1 | repair | 錯位標記長於 30 字 → 原文截 30 字;``[`scope`:1]`` 印疑似變體 | r4 I2、I3 | `t_spec_gate_scope_bad_marker`、`t_spec_gate_scope_marker_variants` |
| G1 | repair | 兩個 `0.` 範圍項只報「編號有 0」;S2、S10 照數字排序(孤兒、選擇點提示、spec-trace) | r4 I4 | `t_spec_gate_scope_bad_numbering`、`t_spec_gate_scope_orphan_clause`、`t_spec_trace_scope_column`、`t_choice_points_scope_hint_live_only` |
| G2 | repair | `[audit:a [scope:1]]`、`[kill:…]`、`[src:…]`、`[git:…]`、`[residual:…]` 讀端回空、提醒印「寫在其他標記的括號裡」;欄位鍵表與 `INV_TAG_RE` 同一來源 `_INV_TAG_KEYS` | r4 G1 | `t_spec_gate_scope_bad_marker` |
| G2 | preserve | `INV_TAG_RE` 正則字面與修補前逐字相同,讀它的既有功能行為不變 | 原有 | `-k clause`、`-k slot`、`-k psrc` |
| G3 | repair | ``[`scope`]`` 不報疑似變體(與沒反引號的 `[scope]` 一致) | r4 C2 | `t_spec_gate_scope_marker_variants` |
| G3 | repair | 選擇點路一 `[scope:999,1]` 只列第 1 項 | r4 E2 | `t_choice_points_scope_hint_live_only` |
| G3 | repair | `1. [scope:3]` 範圍項的首行顯示為空字串,不是 `1.` | r4 E3 | `t_spec_gate_scope_uncovered_item` |
| G4 | repair | `_scope_visible` 已刪 | r4 A1、E1、G2 | `grep` |
| G5 | preserve | spec-trace 範圍欄改反向對照表,輸出逐字不變 | r4 R1 | `t_spec_trace_scope_column` |
| — | doc | 代碼審手冊補「修補後重跑變異」、派工範本刪檔規則補「只刪自己那一層、照整行字面指令」 | r4 跑滿回顧 | `-k templates` |

## r5 席報告收貨(八席同輪收齊才落地,從逐字稿存;取最長、以 severity: 開頭那則)

quote-check:整合 I1、I4 引句是測試行加了反引號與斜線拼接,工具錨不到,由下表重現撈回;通才、架構對齊、資安、世界 clean 無引句;其餘全錨定。本輪各席照派工詞那一行刪自己的臨時目錄,沒有再刪到上層。整合席留在系統暫存區的 gctl-run-* 約 10 個,與別的會談的現場混在一起(數百個)分不出歸屬,依規則不刪,留給使用者裁。

編排者重現:在 `git clone --shared` 的複本(c05347f39)上改壞一處、清 __pycache__、跑相關子集。

| id | 席 | 等級 | 重現 | 根因組 |
|---|---|---|---|---|
| I1 | 整合 | major | HIT:`_spec_gate_push_scope` 拿掉 `not probs or`,`-k spec_gate_push_scope` 19 passed 0 failed | T 測試缺口(放行那一邊沒有正向案例) |
| I2 | 整合 | major | HIT:`_choice_scope_route2` 的 `if links & mine and` 改 `if links and`,`-k choice_points_scope` 31 passed 0 failed | T |
| I3 | 整合 | major | HIT:`_scope_cover` 的 `if n == 0 or any(` 改 `if any(`,`-k spec_gate_scope` 168 passed 0 failed | T |
| I4 | 整合 | major | HIT:`cmd_spec_trace` 的 `return 1 if untagged else 0` 改 `if untagged or scope_items`,`-k spec_trace` 39 passed 0 failed | T |
| I5 | 整合 | minor | HIT:讀 `_NOCLAUSE_TAG_RE` 的 `[:：]`,測試只對 `[scope：…]` 測全形冒號 | T |
| I6 | 整合 | minor | HIT:讀 `_scope_cover_hints` 的 `_visible_lines(_note_lines(_plan_sources_uncomment(text)))`,沒有圍欄與註解裡寫歪標記的案例 | T |
| C1 | 正確性 | minor | HIT:讀 `_SCOPE_MARK_LOOSE_RE` 的負向先行只排除直接收尾,``[`scope` of work]`` 會報、`[scope of work]` 不報 | V 提醒判法 |
| C2 | 正確性 | minor | HIT:讀 `_scope_item_new` 的 `_scope_marks_strip(vis[...])`,vis 已藏反引號段,原文寫歪的標記被當合格剝掉 | V |
| E1 | 邊界 | minor | HIT:讀 `_scope_cover` 的 `int(c[1:])`,4301 位以上 ValueError 沒接 | B 例外 |
| R1 | 資源 | minor | HIT:讀 `_choice_scope_route1` 的 `have = {…}` 在條款迴圈內 | P |

資安、架構對齊、通才、世界 clean(世界:PIT RemoveConditionals、Stryker ConditionalExpression 與這裡的條件包裝同族;存活逐個寫理由符合 Stryker 等價變異文件;修補後重跑與給整行刪除指令有業界對應、無反例)。

## 修補因果

上一輪修補造成的:C1(r4 C2 只排除 `[scope]` 直接收尾一種)、C2(r4 E3 改成先切編號再剝標記,剝的是藏過反引號的字串)、E1(r4 I4 加的數字排序)、R1(r4 E2 加的存在檢查放進迴圈)。I1–I6 不是修補造成(第一版就沒有那些案例)。

## 跑滿上限處置(依 2026-12-02 授權代裁)

第五輪仍有 major。測試缺口這組 r2、r3、r4、r5 連續都有 major,依規則查方向。

方向:對 — 機械式變異的方向成立(r4 修補後重跑的部分這輪沒有再被打穿,四條 major 全落在變異運算子沒產生的形狀),缺的是運算子:①拿掉 `and`/`or` 其中一個運算元(PIT RemoveConditionals、Stryker LogicalOperator/ConditionalExpression:https://pitest.org/quickstart/mutators 、https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/ );②命令的離開碼與「擋/放行」決定本身(Google 差異式變異以「行為會不會被測試看見」為準:https://arxiv.org/pdf/2102.11378 );③每個擋/放行分支都要有正向與反向案例各一(I1、I3 都是只測一邊)。

代裁:加開第六輪。修第五輪 10 條;實作代理對全部範圍相關函式用擴充後的運算子(上面①②,另加每個 `if` 的子句逐一拿掉)重跑變異,列存活並補齊;第六輪照樣八席含世界鏡頭。理由:四條 major 都是「程式對、測試沒守」,不推會擋在必要行為的回歸保護上;改運算子是有來源的明確補法,不是再靠席位手挑。

## 記帳更正(載體換報告)

編排者先記了全錨的六席,最後才記整合席當載體,被擋(原報告 r5-整合-sonnet.md 有 3 句引句加了反引號或拼接,錨不到)。整合席還沒入帳,照既定做法請同席重交一份內容、等級、條數不變、只把引句改成快照逐字片段的報告,存新檔名 r5-整合-sonnet-引句更正.md 當載體;原報告保留不改。教訓已在記憶:先挑全錨的載體席再開始記帳。
