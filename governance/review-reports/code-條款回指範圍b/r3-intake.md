# code-條款回指範圍b r3 收貨紀錄

第二輪 12 條:折 11(2 major 是測試缺口)、放行 W1(`_inline_hidden` 反引號判法,寫進計劃天花板第 8 點)。修補在 40d3f5237。這是 high 上限的最後一輪;使用者 2026-12-01 指示範圍回指每輪加世界鏡頭。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | 推送前:舊計劃(生效日 2099-01-01)改到、範圍項沒條款 → rc 0、不擋、不寫 scope-missing | r2 I1 | `t_spec_gate_push_scope_coverage` |
| G1 | repair | 清掉環境變數時生效日預設 2026-12-15;覆寫 stderr 講一次、同值不重講 | r2 I2 | `t_spec_gate_scope_coverage_old_plan_hint` |
| G1 | repair | 同一行兩個 `[scope:]` 取聯集 | r2 I3 | `t_spec_gate_scope_bad_marker` |
| G1 | repair | 頂層散文後的縮排子項不併入前一項,路二不指到前一項 | r2 I4 | `t_spec_gate_scope_pick_numbered_section`、`t_choice_points_scope_hint_route2` |
| G1 | repair | 四位數開頭的頂層行不算範圍項 | r2 I5 | `t_spec_gate_scope_pick_numbered_section` |
| G2 | repair | 標記中間夾反引號(``[scope`x`:1]``、``[scope:`x`1]``、``[scope:1`x`]``):不算回指、剝除端不剝、印疑似變體 ⚠;讀、剝、變體、錯位四處同用 `_scope_mark_spans` | r2 C1 | `t_spec_gate_scope_marker_variants`、`t_spec_gate_scope_bad_marker` |
| G2 | preserve | `_scope_marks_strip` 對合格標記的剝除結果與上一版逐字相同(187,360 行比對 0 差異) | 原有 | `t_scope_marks_strip_rule` |
| G3 | repair | `[noclause:]` 理由去掉 NUL 再判字數與存 | r2 E2 | `t_spec_gate_scope_noclause` |
| G4 | repair | 盲判材料家節點名用 `_home_systems`;四處空索引改 `_clause_rows_noindex`(筆記形狀那處 `defined_only=False` 保留未定義引用);範圍提示重用 `_choice_seg_fill` 交出的讀端現場,提示出錯只由 `_choice_scope_fill` 接 | r2 A1、A2、A3 | `-k kt_bj`、`-k t_ns_`、`-k kt_sit`、`-k situation_rule`、`t_choice_scope_hint_error_silent` |
| G4 | preserve | 選擇點守的測試排序不變(上一輪配對案例把指令寫成 `-k choice_test_order` 選不到測試,r2 E1;實際守它的是 `t_choice_points_scope_hint_route2` 末段與 `-k choice_test`) | 原有 | `-k choice_test` |

實作者自承:A1、A2 兩處改壞沒翻紅(行為等價,圖譜路徑已是 NFC;筆記形狀那處保留未定義引用目前沒有測試能分辨);S25 的案例因不再另建讀端現場,改成「提示讀計劃時丟例外」。這輪沒有用 pkill/killall/kill。

## r3 席報告收貨(八席同輪收齊才落地,從逐字稿存;通才席完成通知分多則,取最長、以 severity: 開頭那則)

quote-check:整合 I3 引句是測試字串截斷、通才 G2 引的是不在差異裡的舊碼,工具錨不到,由下表重現撈回;資安、世界 clean 無引句;其餘全錨定。本輪正確性、邊界、整合三席逐條答了圖譜鏡頭固定席(不影響)。

| id | 席 | 等級 | 重現 | 根因組 |
|---|---|---|---|---|
| A1 | 架構對齊 | major | HIT:席位實跑 `[noclause:這個理由夠長了好`x`字字字字]`,`_scope_mark_spans` 回空(當變體)、`_scope_items` 認合格、problems 空、hints 印「寫歪了不算數」 | N 免條款判法沒統一 |
| C1 | 正確性 | major | HIT:同 A1(`[noclause`x`:…]` 等三種位置) | N |
| G1 | 通才 | major | HIT:席位在 a253b25e2 與 HEAD 各跑,合格的 `[noclause:`碼` 只改手冊措辭]` 在 HEAD 被報疑似變體、上一版不報 | N(上一輪修補造成) |
| E1 | 邊界 | minor | HIT:同 A1 | N |
| C2 | 正確性 | minor | HIT:讀 `_scope_cover_hints` 錯位提醒仍對 `_scope_visible` 遮罩字串跑,與變體各報一行 | N(上一輪修補造成) |
| I1 | 整合 | major | HIT:席位實跑四種範圍項規則改壞(`\s?`、`{1,2}`、標題不精確、取最後一節)`-k scope` 照綠,`\s?` 時規格閘丟 ValueError | T 測試缺口 |
| I2 | 整合 | major | HIT:4 字門檻改 3/5、拿掉實字檢查照綠 | T |
| I3 | 整合 | major | HIT:讀 `_scope_marks_read` 的 fields,拿掉 INV_TAG_RE 半邊後 `[test:t_a [scope:1]]` 回 scope [1],測試只驗 ⚠ | T |
| I4 | 整合 | major | HIT:`_choice_scope_hint` 拿掉 `ok and` 照綠 | T |
| I5 | 整合 | major | HIT:`_choice_plan_sections` 圍欄裡也剝照綠 | T |
| I6 | 整合 | minor | HIT:事件指紋、孤兒 5 行上限、值 6 位、首行 40 字、推送前 OSError 各改壞照綠 | T |
| I7 | 整合 | minor | HIT:預期值表 S25 那列與〈範圍〉5 敘述仍寫建讀端現場 | D 文件 |
| I8 | 整合 | minor | HIT:讀 `_situation_rule_insert` 內 `defined(t)` 仍空索引直呼 | R 重用 |
| G2 | 通才 | minor | HIT:同 I8 | R |
| A2 | 架構對齊 | minor | HIT:同 I8 | R |
| I9 | 整合 | minor | HIT:放行檔 C901 理由寫 `_choice_scope_hint_calc`(現名 `_choice_scope_hint`),「每個分支都有改壞驗紅」被 I1–I5 證偽 | D |
| E2 | 邊界 | minor | HIT:讀 `_scope_marks_read` 的 `any(x <= a and b <= y for x, y in fields)` | P 效能 |
| R1 | 資源 | minor | HIT:同 E2(有標記時多兩輪 `[^\]]` 掃描) | P |
| E3 | 邊界 | minor | HIT:`_DAY_RE` 用 `\d`、不驗月日,`LUMOS_SCOPE_COVER_SINCE=２０２６-１２-１５` 被採用 | V 輸入驗證 |
| E4 | 邊界 | minor | HIT:讀 `_SCOPE_MARK_VARIANT_RE`,`[sc`o`pe:1]`、`[scope 1]` 不報 | V |

資安、世界 clean(世界:補缺口的改壞驗紅方式對應 Google 差異式變異;寫歪印 ⚠ 對應 sphinx-needs;生效日對應 SonarQube new code)。

## 跑滿上限處置

第三輪(high 上限)仍有 major,依規則停下、查方向、攤人裁。

方向:要換 — 測試缺口 T 組連兩輪(r2 I1–I5、r3 I1–I6)都是席位手挑改壞才找到、每輪都有新的,不會自己收斂;世界做法是對這次改到的程式機械式逐行產生變異、一次列出全部存活(Google 差異式變異 https://arxiv.org/pdf/2102.11378 、https://research.google/pubs/pub46584/ ;cargo-mutants 的 --in-diff https://mutants.rs/pr-diff.html ;Infection 的 --git-diff-lines https://infection.github.io/guide/how-to.html )。

使用者 2026-12-01 裁定原話:「加開一輪並換做法 (Recommended)」——修掉 N 組、補齊 T 組;修補時由實作代理對這次新增的範圍函式每個常數、條件、分支機械式改壞一遍,列出全部存活並補齊;第四輪照樣八席含世界鏡頭。

## 修補因果

上一輪修補造成的:G1、C2(r2 G2 只把範圍標記統一到 `_scope_mark_spans`,免條款讀取與錯位提醒沒跟上)。A1、C1、E1 是同一根因在免條款那半邊原本就有;T、D、R、P、V 組不是修補造成。
