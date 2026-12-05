# 實作前規格閘紅燈證據(2026-12-05,工作樹 244fc5f49 加未提交的範圍 1、4 新測試、程式與手冊未改)

這次只實作範圍 1、4(S1–S3、S16、S17 是新行為,S4、S18、S19 是 keeps);範圍 2、3 的條款綁的測試還沒寫,照規格閘懸空只提醒。
註:這一輪規格閘跑在背景,跑的途中工作樹開始寫實作;五條新行為全部判紅,代表各自被跑到時實作還沒滿足它(實作只會讓它轉綠,不會轉紅)。

```
[spec-gate] 計劃風險: 高(關鍵字「金流」(第 186 行,金流);連到 Systems/design-loop(risk/守衛面);連到 Projects/雙向門放行_計劃(risk/守衛面);連到 Projects/規格閘不把不做節的詞算進風險_計劃(risk/守衛面);實務隱患節缺已排除行:守衛面)
    風險高=還原提交之後外面還要人收拾(金流、對外送出、資料不可逆、守衛面)或沒證明不用,照走設計審;要當風險低:硬訊號一個都不能命中,且「## 實務隱患」節裡四類各一行 `已排除:<類>:<理由≥4 字>`
[spec-gate] 舊否決: 圖譜寫下的有 668 筆;動手前跑 lumos rejections 讀完、按概念比對,撞到先問人
[spec-gate] 依據來源: ✓ 19 列
[spec-gate] 範圍覆蓋: ✓ — 4 個範圍項都有條款回指或免條款(## 範圍)
[spec-gate] 條款綁定: ⚠ — 20 條全標(綁了 11/靠人 0),懸空 9 只提醒不擋(綁的測試找不到,逐條見下;spec-trace 會唸;句式與回退節已驗)
    S5(第 140 行)t_sgfix_dense_low_plan_needs_full_review:寫錯:程式碼裡完全找不到這個名字
    S6(第 141 行)t_sgfix_dense_threshold_boundary:寫錯:程式碼裡完全找不到這個名字
    S7(第 142 行)t_sgfix_prepush_dense_requires_full_review:寫錯:程式碼裡完全找不到這個名字
    S8(第 143 行)t_sgfix_dense_not_retroactive:寫錯:程式碼裡完全找不到這個名字
    S11(第 146 行)t_sgfix_signoff_expected_voluntary_low:寫錯:程式碼裡完全找不到這個名字
    S12(第 147 行)t_sgfix_signoff_expected_low_no_table:寫錯:程式碼裡完全找不到這個名字
    S13(第 148 行)t_sgfix_spec_gate_voluntary_sign_line:寫錯:程式碼裡完全找不到這個名字
    S14(第 149 行)t_sgfix_voluntary_sign_counts_when_high:寫錯:程式碼裡完全找不到這個名字
    S20(第 155 行)t_sgfix_gov_stats_voluntary_separate:寫錯:程式碼裡完全找不到這個名字
[spec-gate] 預期值表: ✓ — 29 列(指紋 fa7f710319ab);推送前要簽:lumos signoff '規格閘四個卡點修補_計劃' --expected --note "<確認了什麼>"
[spec-gate] 跑: S1 紅(t_sgfix_new_code_missing_teaches_order)
[spec-gate] 跑: S2 紅(t_sgfix_append_code_missing_teaches_order)
[spec-gate] 跑: S3 紅(t_sgfix_empty_node_hint_mentions_spec_first)
[spec-gate] 跑: S4 綠(t_lint_about_code_must_exist)
[spec-gate] 跑: S9 綠(t_door_rule_version_pin)
[spec-gate] 跑: S10 綠(t_prepush_nogo_light_review_required)
[spec-gate] 跑: S15 綠(t_push_check_expected_unsigned)
[spec-gate] 跑: S16 紅(t_sgfix_low_not_red_stub_value_hint)
[spec-gate] 跑: S17 紅(t_sgfix_impl_template_has_spec_gate_stop)
[spec-gate] 跑: S18 綠(t_spec_gate_low_rerun_after_impl)
[spec-gate] 跑: S19 綠(t_spec_gate_redbase_skips_after_green)
[spec-gate] 相依回歸: [R1] 當本計劃落地,Systems/design-loop 的「處置閘第五步(2026-09-08,[[Projects/條款綁測試算進度_計劃…」應維持 ← t_disposal_step5_shares_checker t_disposal_step5_grammar_skip_only t_spec_gate_not_retroactive t_disposal_clause_gate
[spec-gate] 相依回歸: ✓ — 4 支全綠(來自 1 個節點)
[spec-gate] 資安登記: 連到的節點登記了 0 條護欄();格子算不出來(status=unknown),open 數不印
[spec-gate] 匯總: 條款 20/綁了 11/靠人 0/紅 5/綠 6/弱證據 0/相依回歸 4 支綠
    紅=新行為還沒做、綠=既有行為或已做完,兩種都合法;風險高只印不擋。接著走:
    lumos loop next
[spec-gate] 紅燈版: 沒存 t_sgfix_new_code_missing_teaches_order(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_sgfix_append_code_missing_teaches_order(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_sgfix_empty_node_hint_mentions_spec_first(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_sgfix_low_not_red_stub_value_hint(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_sgfix_impl_template_has_spec_gate_stop(不是 Kotlin 或 Java 的測試)
rc=0
```
