# code-條款回指範圍b r6 收貨紀錄

第六輪由編排者依 2026-12-02 授權「照這個排程做，進入無人值守」代裁加開(理由見 r5-intake.md〈跑滿上限處置〉與 cap-retro.json)。修補提交 149332267,修正紀錄 26909fb29,修正關卡全過(187 秒)、殺傷力配方 259cf76bb8ae 全殺。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 種類 | 案例 | 對應 r5 發現 | 守它的測試 |
|---|---|---|---|---|
| G1 | repair | 推送前改到一份範圍全有條款的新計劃 → rc 0、不擋、不寫 scope-missing;同時改三份計劃,前一份擋了不影響後面的 | r5 I1 | `t_spec_gate_push_scope_coverage`、`t_spec_gate_push_scope_multi_plan` |
| G1 | repair | 選擇點路二:改到的檔的家是 A、範圍項只連到別的節點 → 不印範圍項 | r5 I2 | `t_choice_points_scope_hint_route2` |
| G1 | repair | 兩個 `0.` 範圍項 → 不報「範圍項 0 沒有條款回指」 | r5 I3 | `t_spec_gate_scope_bad_numbering` |
| G1 | repair | spec-trace:條款全綁、只有範圍項沒條款 → rc 0;有未標條款 → rc 1 | r5 I4 | `t_spec_trace_scope_column` |
| G1 | repair | `[noclause：理由夠長]` 全形冒號合格 | r5 I5 | `t_spec_gate_scope_noclause` |
| G1 | repair | 圍欄與 HTML 註解裡的 `[Scope:2]`、`[scope :1]` 範例不印 ⚠ | r5 I6 | `t_spec_gate_scope_marker_variants` |
| G2 | repair | ``[`scope` of work]``、``[sc`o`pe of work]`` 不報疑似變體;``[`scope`:1]``、``[`scope` 1]`` 照報(拿掉反引號後與無反引號同一支正則判,寬鬆正則已刪) | r5 C1 | `t_spec_gate_scope_marker_variants` |
| G2 | repair | `1. 登入 [scope:`x`1] 流程` 首行保留原文寫歪的標記;合格標記照剝 | r5 C2 | `t_spec_gate_scope_uncovered_item` |
| G2 | preserve | r3 測試「行尾 ``[sc`o`pe`` 算疑似變體」改成不報不崩(與 C1 判準一致),另加行尾 ``[sc`o`pe:`` 照報 | r5 C1 連帶 | `t_spec_gate_scope_marker_variants` |
| G3 | repair | 條款號 4301 位:規格閘範圍那道印「判不了範圍覆蓋」、不帶 traceback;推送前範圍那道擋下;排序鍵先比位數再比字串,與數字排序相同 | r5 E1 | `t_spec_gate_scope_huge_clause_no` |
| G3 | 不擴 | 推送前預期值表那圈(`_expected_push_one`)與 `cmd_spec_trace` 開頭轉整數,超長條款號仍崩:基準版 a6074273a 就會崩、屬共用條款綁定路徑,依授權代裁不在本功能修 | r5 E1 另一半 | — |
| G4 | preserve | 選擇點路一每份計劃只取一次範圍項,輸出逐字不變 | r5 R1 | `t_choice_points_scope_hint_live_only` |
| — | doc | 代碼審手冊變異改法補三類(拿掉且或一邊、子句逐個拿掉、離開碼與擋放行對調、字元類少一字與拿掉看得見過濾)與擋放行兩邊都要案例 | r5 跑滿回顧 | — |

擴充運算子變異:1487 個,最後存活 173 個逐條寫了理由,摘要見 r5-mutation.md。

## r6 席報告收貨(八席同輪收齊才落地,從逐字稿存;取最長、以 severity: 開頭那則)

| 席 | 檔級 | 條數 | 引句 quote-check(自己那包 / 整份) |
|---|---|---|---|
| 正確性-sonnet | major | 1 | 全錨 / 全錨 |
| 邊界-sonnet | minor | 1 | 全錨 / 全錨 |
| 資源-sonnet | clean | 0 | 無引句(clean) |
| 整合-sonnet | minor | 1 | B 包錨不到(引句出自 A 包) / 全錨 |
| 通才-sonnet | clean | 0 | 無引句(clean);報告稱沒讀到鏡頭檔(派工詞有給路徑),圖譜鏡頭那條沒判 |
| 架構對齊-sonnet | minor | 1 | 全錨 / 全錨 |
| 資安-sonnet | clean | 0 | 無引句(clean) |
| 世界-sonnet | minor | 1 | 全錨 / 全錨 |

refcheck:正確性席提到的 `governance/residual-index.json` 不存在,是「沒讀」的說明、不是證據。seat-check 派工單沒列材料檔,vacuous。載體選架構對齊席(自己那包與整份都全錨)。

## 重現(編排者在工作樹與 scratchpad 實跑)

| id | 現象 | 指令 | 結果 |
|---|---|---|---|
| C1 | 拿掉 `_clause_id_key` 換半形那步,`-k scope` 照綠 | 在原檔與變異版各載一份,同一份含 `S１`、`S０３`、`S٢`、`S5` 的計劃跑 `_clause_rows_noindex`、`_scope_cover`、`_spec_trace_scope` | 現象 HIT(測試確實守不到);但條款列的條款號一律是 `f"S{int(...)}"`(`clause_bindings` 規整),ids 為 `['S1','S2','S3','S5']`,兩版輸出逐字相同 → 換半形那步在三個呼叫端都碰不到,是等價變異、不是必要行為的測試缺口。進一步:條款號既已規整、超過 4300 位在 `clause_bindings` 就丟例外被 `_scope_rows` 接住,送進排序的條款號一定是 4300 位以內的半形整數,`int(c[1:])` 不會出錯,整支 `_clause_id_key` 多餘 |
| E1 | `[S7] … [scope:1]` 與 `[S07] … [scope:2]` 並存 → 只印「範圍項 2 沒有條款回指」 | `_clause_rows_noindex` + `_scope_cover` | HIT:rows 只有 `('S7',[1],'duplicate')`,problems 只有範圍項 2 那條 |
| I1 | ``[scope`x` of work]``、``[scope`x`]`` 被報疑似變體 | `_scope_mark_variants` | HIT:兩者都回 `[(3,'scope')]`;沒反引號的 `[scope of work]` 回空 |
| A1 | 條款號排序兩種寫法並存 | `grep -n _clause_id_key scripts/lumos` 對照 `int(x[1:])` 各處 | HIT |
| W1 | 手冊說新運算子「PIT RemoveConditionals、Stryker LogicalOperator 同此」 | 讀 skills/lumos-code-loop/SKILL.md 與 PIT、Stryker 官方運算子頁 | HIT:名稱與行為對不上 |

## 先查世界

- PRIOR-ART:等價變異的定義是所有輸入下輸出都與原版相同,殺不死,應排除或刪掉造成它的多餘程式;TCE(編譯後相同即判等價、保守可直接丟)與 Just 等人 ICSE 2014 的等價變異成因研究;採用:C1 是碰不到的分支造成的等價變異,把多餘的排序鍵整支拿掉、改回全檔一致的 `int(c[1:])`。來源 https://orbilu.uni.lu/bitstream/10993/20289/1/ICSE15.pdf 、 https://discovery.ucl.ac.uk/id/eprint/1508140/1/icse14-xy.pdf
- PRIOR-ART:W1 運算子名稱對照 PIT 與 Stryker 官方運算子頁(世界席查證):Stryker LogicalOperator 是 `&&`↔`||` 對調、ConditionalExpression 是條件換成常數,PIT REMOVE_CONDITIONALS 是整個條件換掉;本專案三類是自訂運算子,改寫括號裡的出處。來源 https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/ 、 https://pitest.org/quickstart/mutators/
- 方向:對 — 「測試只守一邊」這組根因 r4、r5、r6 連三輪有 major,但 r6 唯一的 major 是碰不到的分支造成的等價變異,r5 擴充運算子後 1487 個變異沒再找出必要行為的缺口;業界同樣以逐測試覆蓋選測試加等價變異排除收斂(PIT、Stryker 的 per-test coverage 與 TCE),方向不換。來源 https://pitest.org/faq/ 、 https://orbilu.uni.lu/bitstream/10993/20289/1/ICSE15.pdf

## 處置(依 2026-12-02 授權「照這個排程做，進入無人值守」代裁)

- 折入:C1(拿掉 `_clause_id_key`,範圍三處改回 `int(c[1:])`,測試改成釘「送進排序的條款號已規整」)、A1(同一改動消掉第二種排序寫法)、W1(手冊改寫出處:三類是自訂運算子,精神類似 Stryker ConditionalExpression 與 LogicalOperator)。
- 放行 E1:規格閘「範圍覆蓋在條款綁定之前」是設計審 r1 刻意排的順序;範圍那道擋下後使用者修好範圍,條款綁定那道就會報重複定義,不修。
- 放行 I1:「詞後面緊接反引號段算像標記開頭」是代碼審 r2 C1 刻意定的規則(程式註解寫明),只多一行提醒、不改擋不擋,不修。
- 修補後要對修補差異再派全新席(r7);r6 跑滿,依授權代裁加開,cap-decision 與回顧照記。
