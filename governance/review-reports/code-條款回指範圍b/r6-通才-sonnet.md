severity: clean

我讀了 r6-A.patch 的修補差異(`92e7094f7` 到 `149332267`),也逐列驗了 r6-intake.md〈修補配對案例〉。沒有發現會做錯行為的問題。我讀到的 `scripts/lumos` 與 `149332267` 版逐項對得上。固定席節點沒附,所以圖譜鏡頭那條我沒判。

## 特別追的四點

**1. `_SCOPE_MARK_LOOSE_RE` 還有沒有讀者:沒有。**
- 我用 grep 掃整個 repo(不含 `.git` 與卷證)沒有殘留。測試檔、`docs`、`skills` 都沒有。
- 刪掉後,疑似變體提醒改用同一支 `_SCOPE_MARK_VARIANT_RE`,所以「拿掉反引號後的比對」與「沒反引號的比對」判準一致。
- 實測 `[`scope`:1]`、`[`scope` 1]` 照報,`[`scope` of work]` 不報。
- 漏報的只有行尾 ``[sc`o`pe``,這是 r6-intake.md 已明列的刻意改法。
- `t_spec_gate_scope_marker_variants`、`t_spec_gate_scope_uncovered_item` 跑過,全綠。

**2. `_clause_id_key` 與其他地方的 `int(c[1:])` 排序:有不一致,但不是缺陷。**
- 範圍相關的三處都已換:`_scope_cover`、`_spec_trace_scope`、`_choice_scope_hint`。
- 其他排序還是 `int(x[1:])`:`cmd_spec_trace` 主表、`_choice_plan_view`、`_choice_points_lines` 等。
- 這些排序只在超過 4300 位的條款號才會分歧。那種條款號在這些路徑上本來就崩,r6-intake.md 已代裁「不擴」。
- 一般條款號的順序一致:前導 0 同值保持原順序,全形數字照 `int()` 的認法換成半形。`t_spec_gate_scope_huge_clause_no` 有釘 `S007`、全形 `S９`、`S10` 的順序。

**3. `_scope_rows` 接例外後的兩個呼叫端:兩邊都對。**
- `_spec_gate_scope_part`:印「⚠ 判不了範圍覆蓋」後回 None,後面的條款綁定照舊擋。測試確認 rc 為 1、沒有 traceback。
- `_spec_gate_push_scope`:例外時放進 bad 清單,開頭是 `_SCOPE_PUSH_TAG`,`_spec_gate_push_bad_head` 與 `_spec_gate_push_bad_tail` 都認它,所以標題與尾段照舊。
- 一個措辭上的小事:這條「讀條款丟 ValueError」的擋放在「是不是新計劃」之前,所以舊計劃也會被擋。標題卻寫「N 份新計劃的範圍覆蓋不合格」。這與「讀不成文字」那一條的處理一致。超長條款號的舊計劃在基準版也會崩,所以我沒把它列成 finding。

**4. `_scope_item_new` 的 `first`:只有一個讀者,行為與預期一致。**
- 讀者只有 `_scope_cover` 印「範圍項 N 沒有條款回指」那一行。
- 我拿 12 個輸入對照新舊算法:合格標記、整行只有標記、反引號包住標記、行尾沒關的反引號、多個標記,結果新舊逐字相同。
- 唯一不同的是 ``[scope:`x`1]``:舊算法把它當合格標記剝掉,新算法保留。這正是 r5 C2 要的改法。

## 其他驗收

- 路一把 `have` 搬出迴圈:`hits, have = [], {}` 在提早 return 之前就初始化,每份計劃只算一次。
- `ctx.scope_items(plan)` 本來就有快取,所以輸出與效能都不變。
- 配對案例 G1 到 G4 都有對應測試。我只實跑了 G2、G3、G4 裡相關的幾支,G1 沒有重跑。

最嚴重 severity:clean;blocking 共 0 條
