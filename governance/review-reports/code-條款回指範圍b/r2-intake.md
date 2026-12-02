# code-條款回指範圍b r2 收貨紀錄

第一輪 8 席 18 條全折(4 major),修補在 7b36ea02d(八組)。使用者 2026-12-01 指示範圍回指每輪加世界鏡頭。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | 標題形式條款 `### [S1] … [test:…]` 在非讀取器節底下補 `[scope:]`/`[noclause:]`,`_choice_plan_sections` 節名與計劃視圖 all/block 逐字不變 | r1 C1 | `t_scope_marker_parsed_and_stripped` |
| G2 | repair | `[noclause:]` 理由只算看得見的字(反引號段刪除,同 `[manual:]` 的 `_clause_visible`),`item["noclause"]` 不含 NUL | r1 E1、C2 | `t_spec_gate_scope_noclause`、`t_spec_trace_scope_column` |
| G3 | repair | 路二連結走 `link_target`(去 `.md`、別名、錨點、NFC),家節點名經共用 `_home_systems`,與 `_choice_test_order` 同一套 | r1 A1 | `t_choice_points_scope_hint_route2` |
| G3 | preserve | `_choice_test_order` 守的測試排序不變 | 原有 | `-k choice_test_order` |
| G4 | repair | 建讀端現場出錯 → choice-points 與 choice-kill 不印提示、rc 與其他輸出不變;路一經過已結案計劃的條款不列 | r1 I2、I1 | `t_choice_scope_hint_error_silent`、`t_choice_points_scope_hint_live_only` |
| G5 | repair | `_scope_marks_strip` bisect 判重疊、不在迴圈重組 head;`_scope_items` 一趟分節、子項收 list;`_scope_cover_hints` 只格式化要印的 5 行;輸出與舊版逐字相同 | r1 G1、E3、R1、C3、R2 | `t_scope_tag_linear_time`(三個大輸入形狀) |
| G6 | repair | 範圍提醒、問題清單、spec-trace 人讀版印計劃文字走 `_scope_show`(`_kill_esc` hidden/wide) | r1 S1 | `t_spec_gate_scope_marker_variants`、`t_spec_trace_scope_column` |
| G7 | repair | `[scope:]` 寫在別的標記括號裡印錯位 ⚠;範圍節判不了覆蓋時不印孤兒;已有條款回指的項壞 `[noclause:]` 照列 | r1 E2、E4、I4 | `t_spec_gate_scope_marker_variants`、`t_spec_gate_scope_orphan_clause`、`t_spec_gate_scope_noclause` |
| G8 | repair | 空白規則抽成 `_strip_spans_ws`,`_slot_strip_keys` 與 `_scope_marks_strip` 共用,前者行為不變 | r1 A2 | `t_scope_marks_strip_rule`、`t_nodehome_test_tag_strip_edges` |
| G8 | preserve | `_slot_strip_keys` 既有輸出(187,347 行新舊比對 0 差異) | 原有 | `-k slot` |

實作者自承:G3 家節點名那一側兩處改壞沒翻紅(圖譜讀檔時路徑已轉 NFC,行為等價);修補時用過一次範圍限定在自己臨時目錄路徑的 `pkill -f`(違反派工紀律,已在後續派工詞明文禁止)。

## r2 席報告收貨(八席同輪收齊才落地,從逐字稿存)

quote-check:邊界 E1 引的是本收貨紀錄(不在審材)、整合 I4 引句含跳脫換行,工具錨不到,由下表重現撈回;資源、通才、資安 clean 無引句;其餘全錨定。正確性、邊界兩席自承沒讀圖譜鏡頭,固定席由整合席逐條答(不影響)。

| id | 席 | 等級 | 重現 | 處置 |
|---|---|---|---|---|
| I1 | 整合 | major | HIT:席位實跑拿掉推送前「新計劃」判斷,`-k spec_gate_push_scope` 照綠;現有兩支推送前測試都把生效日設 2000-01-01 | 折:補舊計劃推送不擋、不寫事件的測試 |
| I2 | 整合 | major | HIT:席位實跑把 `_SCOPE_COVER_SINCE` 改 2020-01-01,`-k spec_gate_scope` 照綠;測試總檔 setdefault 讓預設值永遠走不到 | 折:補清掉環境變數驗預設值與覆寫只講一次的測試 |
| I3 | 整合 | minor | HIT:`vals.update(got)` 改成 `vals = set(got)` 照綠 | 折:補同一行兩個 `[scope:]` 取聯集的測試 |
| I4 | 整合 | minor | HIT:讀 `_scope_items` 第 15341 行一帶 `cur = None`,沒有「散文後縮排子項不併入上一項」的測試 | 折:補測試 |
| I5 | 整合 | minor | HIT:`{1,3}` 改 `{1,9}` 照綠 | 折:補四位數開頭頂層行不算範圍項的測試 |
| C1 | 正確性 | minor | HIT:讀 `_scope_marks_read`(`_clause_visible` 刪反引號段再拼)與 `_scope_marks_strip`(原行位置判),標記中間夾反引號時兩邊不一致 | 折:這種位置印疑似變體 ⚠、不算回指(讀端與剝除端同一判法) |
| E1 | 邊界 | minor | HIT:`python3.14 scripts/test_lumos.py -k choice_test_order` → 選中 0 個測試 | 折:本輪配對案例 G3 preserve 列的指令寫錯,實際守它的是 `t_choice_points_scope_hint_route2` 末段;r3 配對案例改正 |
| E2 | 邊界 | minor | HIT:`[noclause:這是一\x00個理由字]` 理由帶 NUL、NUL 算進 4 字門檻 | 折:理由去掉 NUL 再判 |
| A1 | 架構對齊 | minor | HIT:讀盲判材料挑 specs 那段仍手刻 `h[:-3]` 家節點名 | 折:改用 `_home_systems` |
| A2 | 架構對齊 | minor | HIT:讀四處空索引 `clause_bindings(text, {}, None, …)` 仍各寫一份 | 折:改呼叫 `_clause_rows_noindex` |
| A3 | 架構對齊 | minor | HIT:`_choice_scope_fill` 另建 ctx | 折:重用 `_choice_seg_fill` 那一份 |
| W1 | 世界 | minor | HIT:`_inline_hidden` 只認 1、2 個反引號,沒收尾的反引號隱藏到行尾,與 CommonMark §6.1 不同 | 放行:既有共用函式文件寫明的保守取捨,範圍覆蓋只沿用;改它牽動 `_inline_hidden` 全部呼叫端,不在這次範圍;寫進計劃〈天花板〉,作者被擋時看得到「沒有條款回指」可改寫 |

資安席另提一個不歸它的慢案例(`[manual:` 重複且不收尾,`_scope_marks_read` 87 秒):編排者用 2 萬次重複實跑 `_scope_marks_read` 0.0 秒,MISS,不列。

## 修補因果

上一輪修補造成的:無(I1、I2、I3、I4、I5 是第一輪就在的測試缺口,C1、E2 是第一輪 G2 修法沒涵蓋的輸入,A1、A2、A3 是第一輪抽共用件沒推廣到舊碼,E1 是編排者寫錯配對案例)。
