# code-條款回指範圍b r7 收貨紀錄

第七輪由編排者依 2026-12-02 授權「照這個排程做，進入無人值守」代裁加開(理由見 r6-intake.md〈處置〉與 cap-retro.json)。修補提交 e5f33e232,修正紀錄 ab3df27dc,修正關卡全過(161 秒)、殺傷力配方 259cf76bb8ae 全殺。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 種類 | 案例 | 對應 r6 發現 | 守它的測試 |
|---|---|---|---|---|
| G1 | repair | 拿掉 `_clause_id_key`;`_scope_cover`、`_spec_trace_scope`、`_choice_scope_hint` 三處改回 `int(c[1:])` 排序;條款號由 `clause_bindings` 規整成 `S<整數>`(`S007`→`S7`、全形 `S９`→`S9`),超過 4300 位在那裡就丟 ValueError、由 `_scope_rows` 接住 | r6 C1、A1 | `t_spec_gate_scope_huge_clause_no`、`t_spec_gate_scope_orphan_clause`、`t_spec_trace_scope_column`、`t_choice_points_scope_hint_live_only` |
| G1 | preserve | 超長條款號:規格閘範圍那道印「判不了範圍覆蓋」、推送前擋下,行為同 r6 | r5 E1 | `t_spec_gate_scope_huge_clause_no` |
| — | doc | 手冊變異改法的出處改寫成自訂運算子;補「存活落在碰不到的分支時刪掉那段」 | r6 W1、跑滿回顧 | — |
| — | 放行 | 條款號重複定義時規格閘先報範圍覆蓋;詞後緊接反引號段算像標記開頭 | r6 E1、I1 | — |

編排者已在複本把三處排序各改成字串排序,各有測試翻紅(孤兒條款、spec-trace 範圍欄、選擇點提示)。

## r7 席報告收貨(八席同輪收齊才落地,從逐字稿存;取最長、以 severity: 開頭那則)

| 席 | 檔級 | 條數 | 引句 quote-check(A 包 / 整份) |
|---|---|---|---|
| 正確性-sonnet | clean | 0 | 無引句(clean) |
| 邊界-sonnet | clean | 0 | 無引句(clean) |
| 資源-sonnet | clean | 0 | 無引句(clean) |
| 整合-sonnet | minor | 2 | 1 句錨不到(I1 引計劃筆記,計劃不在程式審材) |
| 通才-sonnet | clean | 0 | 無引句(clean);這輪有讀鏡頭、固定席逐條答 |
| 架構對齊-sonnet | minor | 1 | 錨不到(引句跨兩行) |
| 資安-sonnet | clean | 0 | 無引句(clean) |
| 世界-sonnet | minor | 1 | 全錨 / 全錨 |

載體選世界席(全錨)。

## 重現(錨不到的兩條由編排者機械重現)

| id | 現象 | 指令 | 結果 |
|---|---|---|---|
| A1 | `_scope_rows` 的 err 只有例外類名 | `grep -n "def _scope_rows" -A7 scripts/lumos` | HIT:`return [], e.__class__.__name__` |
| I1 | 預期值表 S2 列仍寫「條款號排序先比位數再比字串」 | `grep -n 條款號排序先比位數再比字串 計劃` | HIT:計劃第 282 行 |
| I2 | 範圍三處排序不改變結果 | 席位在臨時 clone 三處改成 `key=lambda c: 0`,`-k scope` 674 過 | 採信席位重現(clause_bindings 輸出已照整數序) |
| W1 | 手冊「碰不到的分支就刪」沒要求先指出上游保證並補測試 | 讀 skills/lumos-code-loop/SKILL.md 該句 | HIT |

## 處置(依 2026-12-02 授權「照這個排程做，進入無人值守」代裁;本輪沒有 major)

- 折入 I1(spec):預期值表 S2 列改寫成「條款號在讀進來時已規整成半形整數,照數字排」。計劃筆記不在程式審材(快照排除計劃),不動這輪審過的程式。
- 放行 A1:`_scope_rows` 只會接到 `int()` 的長度上限例外,類名已說明原因;同一份計劃條款綁定那一道會印完整訊息。
- 放行 I2:三處排序明示數字序、不依賴 `clause_bindings` 的輸出順序;三處改字串序或反向都各有測試翻紅。
- 放行 W1:延後到合併後的文件小提交,手冊該句補「刪之前指出上游哪行程式強制這個保證,並補一條釘住上游保證的測試」;現在改會動到這輪審材。
