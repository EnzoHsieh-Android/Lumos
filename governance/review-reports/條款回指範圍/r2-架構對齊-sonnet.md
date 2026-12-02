severity: major

## A1 選擇點範圍提示另造一條資料流,沒用既有的共用算法
severity: major
blocking: 是(引入第二種做法:同一件事「存活行經過哪些條款、那些條款有沒有效」在 choice-points 和存活清單各算一遍)
引句:「`_choice_reach_fill` 除了字樣也回傳每行的 `reach_clauses` 與有效性」

1. 專案已有一個共用算法 `_choice_seg_fill`(`scripts/lumos:81748`)。它的說明寫著「choice-points、存活清單、判讀材料、推送閘共用一個算法」。回傳的 `(判讀狀態, 最新 reach, reach 有效)` 裡,reach 本身就帶 `reach_clauses`,有效性也已算好。`_choice_reach_fill`(`scripts/lumos:79835`)只是把這份結果轉成字樣,`_choice_kill_survivor_list`(`scripts/lumos:82430`)手上也有同一份 `segs`。
2. 「條款 → 計劃」的對應已經有 `_choice_layer_plans`(`scripts/lumos:81791`):從 reach 取經過條款,切 `#S`,再以 `live` 過濾。計劃只要照這個形狀取條款即可,不必另算一套。
3. 讀「被讀版本」的計劃,也已有現成做法。`_choice_layer_ctx_here`(`scripts/lumos:81661`)用 `guard["tenv"]` 建 `_ChoiceLayerCtx`,它的 `view(plan)` 會快取 `_choice_plan_view`,裡面已有 `clauses {條款號: 定義行原文}`。路一要的「條款在被讀版本仍存在且帶 `[scope:]`」,直接用 `ctx.view(plan)["clauses"]` 再套範圍回指解析就行。計劃卻另寫「計劃文字與家對照一律讀 `guard["tenv"]`」,等於再開一條讀計劃的路。
4. 計劃要改 `_choice_ledger_status` 的回傳形狀(把 guard 交出來),也要改 `_choice_reach_fill` 的回傳。鄰居的做法是 out 參數:`reach_out` 這個字典由呼叫端傳入、函式往裡填。`_choice_ledger_status` 目前只有 `cmd_choice_points` 一個呼叫端,測試傳進 `_choice_points_lines` 的 status 也是字典(`scripts/test_lumos.py:150698`、`:152551`)。改成回傳 tuple 或另一種形狀,是第二種資料流慣例。
5. `_choice_kill_survivor_list` 現在簽名是 `(rr, at_sha, res, guard, blobs)`,`guard["tenv"]` 已在手。計劃還要「多收 `env` 參數」,表示它打算在這裡走另一條取計劃與家的路。
6. 具體失敗:choice-points 與 choice-kill 存活清單各算各的有效性和計劃讀法。一邊用 `ctx.view` 的快取、一邊自己讀,同一個存活行可能一邊印「範圍項:… 第 2 項」、另一邊沒印。這正是當初把 `_choice_seg_fill` 設計成共用算法要避免的分岔。
7. 建議:範圍提示函式吃 `_choice_seg_fill` 的 `segs` 加 `_ChoiceLayerCtx`,不改 `_choice_ledger_status` 與 `_choice_reach_fill` 的回傳。要把 guard 帶出來,沿用 `reach_out` 的 out 參數形狀。

## A2 推送前專屬標記只寫了單獨出現的標題,跟依據來源同時擋下時標題講錯
severity: minor
blocking: 否(只影響標題措辭,擋不擋不受影響)
引句:「`_spec_gate_push_bad_head` 認它印「N 份新計劃的範圍覆蓋不合格」」

1. 現有 `_spec_gate_push_bad_head`(`scripts/lumos:17409`)對 `_SOURCES_PUSH_TAG` 的判法是:全是依據來源才講「依據來源不合格」,混了別的就走「N 項沒過(新計劃的〈依據來源〉k 份;另有風險低計劃的留痕與測試或…)」那句。
2. 同一份新計劃同時〈依據來源〉不合格、範圍覆蓋也不合格時,`bad = src_bad + 範圍原因 + …`(`scripts/lumos:17479` 一帶)。照計劃只寫「單獨」那一句,混合時範圍那條會被算進「風險低計劃的留痕與測試」,標題誤導。
3. 計劃沒寫混合規則。選擇點那一條已有「只有它時只講它;混了接在後面」的先例(`scripts/lumos:17412`),範圍標記應比照。尾段排除 `_SCOPE_PUSH_TAG` 也要跟 `(_SOURCES_PUSH_TAG, _CHOICE_PUSH_TAG)` 那個 tuple 一起改,計劃已提到。

## A3 兩處既有的小共用件,計劃沒說要重用
severity: minor
blocking: 否
引句:「它自己讀條款定義行與 `[scope:]`(用空測試索引呼叫 `clause_bindings`,同 `_expected_clause_sets`)」

1. 空索引呼叫 `clause_bindings(text, {}, None, lambda _p: set(), lambda _p: "")` 的寫法現在只在 `_expected_clause_sets`(`scripts/lumos:14559`)有一份。新增 `_spec_gate_scope_part` 會變成第二份。建議抽成一支共用函式,或直接重用該函式取 `defined` 列,免得兩邊日後各自漂移。
2. 〈用詞〉寫 `[noclause:]` 與 `[scope:]` 的合格理由是「至少 4 個字而且含實字」。`clause_bindings` 對 `[manual:]` 用的是 `_MANUAL_MIN_CHARS` 加 `re.search(r"[^\W_]", x)`(`scripts/lumos:15866` 一帶)。計劃應寫明沿用這個常數,不要另寫字面 4。
3. `_h2_section_lines` 本來就有 `spans` 參數可以給每節的行號區間。計劃寫「用 `heads` 拿各節標題行號」再自己切,多此一舉。用 `spans` 可直接分節,切法也跟「計劃正文要整段扣掉讀取器的節」那個先例一致。

## A4 RETIRE-IF 要讀治理帳,但這份設計明說不寫治理帳
severity: minor
blocking: 否
引句:「上線滿三個月(2027-03-01 起算),讀治理帳:新計劃的範圍覆蓋檢查一次都沒擋過」

1. 相鄰的〈依據來源〉擋下時寫 `sources-missing` 事件(`_plan_sources_block_event`,`scripts/lumos:15188`),事後可以從帳量「擋過幾次」。
2. 這份在規格閘與推送前兩處都寫「不寫治理帳」。到了 2027-03-01,帳上查不到範圍覆蓋有沒有擋過,也查不到「範圍第 N 項」提示有沒有被人裁引用。撤除條件因此無從判斷,跟專案要求「撤除條件要機械可讀」的做法不一致。
3. 要嘛補一個最小事件(比照 `sources-missing` 的去重寫法),要嘛把 RETIRE-IF 改成讀得到的量(例如擋下的訊息次數)。

## A5 lands_in 只寫 Systems/規格閘,基本合理,但 spec-trace 在那篇沒有落點
severity: minor
blocking: 否
引句:「Systems/規格閘 補 WHY(範圍覆蓋、`[scope:]` 不進 `INV_TAG_RE` 的理由」

1. 範圍覆蓋、`_SCOPE_TAG_RE`、推送前、選擇點範圍提示放在 `Systems/規格閘` 合理。該節點的 responsibility 已含「條款句式/綁定」「推送前讀留痕」「choice-points」,第 98–117 行也已有大段選擇點與覆蓋的 WHY。
2. spec-trace 比較尷尬。`Systems/規格閘.md` 全文沒有 `spec-trace` 這個字(計數 0),spec-trace 與條款認領追溯目前記在 `Systems/design-loop` 與 `Systems/lumos-cli-read`。若只在規格閘寫 spec-trace 新欄位,下一個讀 spec-trace 的人查家節點時找不到。
3. 建議:在規格閘補 WHY 時,同時把 spec-trace 寫進該節點的 responsibility,並在 design-loop 或 lumos-cli-read 補一行 SEE 連過去。
4. 一篇節點接這三件事不算太大,不必另開新節點。

## 已讀,無 finding
- `_SCOPE_TAG_RE` 不進 `INV_TAG_RE`,另立私有正則,命名與 `_KEEPS_RE` 一致。分工方式是「辨認與剝除共用同一支」,值的合格性另判,與 `[keeps]`、`[manual:…]` 既有做法同形。`_clause_body_of` 已有一條內嵌的 `\[manual[:：][^\]]*\]|\[keeps\]`,新增剝除不算第二種做法。
- `_scope_cover_since()` 比照 `_plan_sources_since()`:預設常數、環境變數覆寫、stderr 只講一次、測試總檔預設 9999。與 `_expected_since()` 也同形。`_plan_sources_is_new` 加選填 `since` 保持既有三個呼叫端不變,「是不是新計劃」仍只有一份判法。
- 範圍節讀取先 `_plan_sources_uncomment` 再 `_h2_section_lines`,與〈依據來源〉做法一致。`_plan_sources_uncomment` 的說明寫「只給這一節用」,現在多一個使用者,計劃應順手更新那句說明。
- 範圍覆蓋放在條款綁定之前,形狀與 `_spec_gate_sources_part`(擋回 1、沒事回 None)一致。
- `_spec_gate_push_sources` 的選法(`_spec_gate_touched_plans` 加 `_plan_sources_applies`)與讀工作目錄的做法照抄,合理。
