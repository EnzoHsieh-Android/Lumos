severity: minor

我只讀了 r5-repair.patch 和 `scripts/lumos` 現況,沒有跑測試或任何指令。暫存目錄已照字面指令刪掉。

**1. 分層與依賴方向:對齊。**
- 修補只動三處:`_gov_choice_counts` 的狀態字典(`scripts/lumos:22429`)、`_gov_choice_count_verdict` 的存活分支(`scripts/lumos:22634`、`22654`),以及 `_gov_ai_layer1` 的讀法(`scripts/lumos:22758`)。
- 算數留在 `_gov_choice_counts`,`_gov_ai_layer1` 和 `_render_gov_ai_decisions` 只讀結果,沒有跨層直呼。
- 存活分支直接改 `c[...]` 字典,跟 `_gov_choice_count_verdict` 其他分支一樣。
- 「默許」與「還沒回答」的說明只是改 print 的字,呼叫結構沒變。

**2. 命名與錯誤處理:大致對齊,有一處不一致。**
- 命名:`disp_waive`、`disp_kill`、`disp_seq` 沿用字典裡 `row_waive`、`last_v`、`layer_last` 這種小寫底線鍵。
- 錯誤處理:清單與選擇點兩半各自 try/except,印「算不出來(…);唯讀統計,不影響推送與任何判定」,是修補前就有的寫法,這次沒動。
- 不一致處:同一筆放行,`row_waive` 用 `_loop_ts_newer` 比時間(`scripts/lumos:22443` 前一行),`disp_waive` 卻用讀入序號 `disp_seq`。同一個區塊裡「誰比較新」有兩種比法。影響很小,因為放行取代放行那一步仍由 `_loop_ts_newer` 的 `if` 把關。

**3. 第二種做法:有一處,但範圍很窄,我不判 major。**
- 專案原本比「同一行誰最新」,是看事件時間(`_loop_ts_newer`),或單格後寫贏(`last_v`、`layer_last`)。
- 這次的 `disp_seq` 是第一次用「帳上讀入順序」來比放行與殺掉誰新。
- 序號只在 `_gov_choice_counts` 內部用,不外洩成第二套介面。放行與殺掉兩種事件的時間欄位來自不同的列,也不好直接互比。
- 因為它跟 `row_waive` 的時間判法並存,所以列成 minor。

severity: minor
blocking: no
file: `scripts/lumos:22443`
引句:「c["disp_waive"][wk] = (c["disp_seq"], str(w.get("label") or "?"), w.get("origin") or "human")」
依據: file: `scripts/lumos:22440`(同區塊 `row_waive` 用 `_loop_ts_newer` 比時間,`disp_waive` 改用讀入序號,同一行放行的新舊有兩種比法)

不對齊共 1 條,其中 major 0 條
