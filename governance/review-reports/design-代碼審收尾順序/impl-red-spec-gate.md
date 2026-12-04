# 實作前規格閘紅燈證據(2026-12-04,工作樹 b981f6f23 加未提交的新測試、程式未改)

```
[spec-gate] 計劃風險: 高(關鍵字「錨點」(第 113 行,守衛面);關鍵字「錨點」(第 244 行,守衛面);連到 Systems/pitfalls-code-loop(risk/守衛面);連到 Projects/回頭重讀指紋不因主線前進失效_計劃(risk/守衛面);實務隱患節缺已排除行:守衛面)
    風險高=還原提交之後外面還要人收拾(金流、對外送出、資料不可逆、守衛面)或沒證明不用,照走設計審;要當風險低:硬訊號一個都不能命中,且「## 實務隱患」節裡四類各一行 `已排除:<類>:<理由≥4 字>`
[spec-gate] 舊否決: 圖譜寫下的有 651 筆;動手前跑 lumos rejections 讀完、按概念比對,撞到先問人
[spec-gate] 依據來源: ✓ 15 列
[spec-gate] 範圍覆蓋: ✓ — 10 個範圍項都有條款回指或免條款(## 範圍)
[spec-gate] 條款綁定: ✓ — 20 條全標(綁了 19/靠人 1;句式與回退節已驗)
[spec-gate] 預期值表: ✓ — 43 列(指紋 865fbfcded8c);推送前要簽:lumos signoff '代碼審收尾順序_計劃' --expected --note "<確認了什麼>"
[spec-gate] 跑: S1 紅(t_prepush_merged_main_block_range)
[spec-gate] 跑: S2 紅(t_prepush_incremental_range_unchanged)
[spec-gate] 跑: S3 紅(t_codeloop_check_local_range_matches_push)
[spec-gate] 跑: S4 紅(t_finish_order_docs_match)
[spec-gate] 跑: S5 紅(t_finish_order_hint_printers)
[spec-gate] 跑: S6 紅(t_record_expired_names_files)
[spec-gate] 跑: S7 紅(t_kt_sit_carry_shifts_evidence)
[spec-gate] 跑: S8 紅(t_kt_sit_carry_clears_unknown_where)
[spec-gate] 跑: S9 紅(t_fix_check_test_gap_category)
[spec-gate] 跑: S10 紅(t_fix_check_test_only_hint)
[spec-gate] 跑: S11 紅(t_reread_record_default_report)
[spec-gate] 跑: S12 紅(t_merge_side_first_push_says_why)
[spec-gate] 跑: S13 紅(t_disp_template_carry_empty_hint)
[spec-gate] 跑: S14 紅(t_blind_judge_follows_carried_branch)
[spec-gate] 跑: S15 紅(t_prepush_warns_checkout_mismatch)
[spec-gate] 跑: S16 綠(t_reread_merged_main_no_reask)
[spec-gate] 跑: S17 紅(t_dispatch_cross_repo_doc_first)
[spec-gate] 跑: S18 綠(t_prepush_newbranch_tip_on_main)
[spec-gate] 跑: S19 紅(t_blind_judge_default_range_matches_check)
[spec-gate] 相依回歸: [R1] 當本計劃落地,Systems/bound-tests-gate 的「code-loop check 對 impact 固定席上合約綁的測試逐支真跑,…」應維持 ← t_bound_tests_gate
[spec-gate] 相依回歸: ✓ — 1 支全綠(來自 1 個節點)
[spec-gate] 匯總: 條款 20/綁了 19/靠人 1/紅 17/綠 2/弱證據 0/相依回歸 1 支綠
    紅=新行為還沒做、綠=既有行為或已做完,兩種都合法;風險高只印不擋。接著走:
    lumos loop next
[spec-gate] 紅燈版: 沒存 t_prepush_merged_main_block_range(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_prepush_incremental_range_unchanged(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_codeloop_check_local_range_matches_push(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_finish_order_docs_match(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_finish_order_hint_printers(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_record_expired_names_files(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_kt_sit_carry_shifts_evidence(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_kt_sit_carry_clears_unknown_where(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_fix_check_test_gap_category(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_fix_check_test_only_hint(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_reread_record_default_report(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_merge_side_first_push_says_why(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_disp_template_carry_empty_hint(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_blind_judge_follows_carried_branch(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_prepush_warns_checkout_mismatch(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_dispatch_cross_repo_doc_first(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_blind_judge_default_range_matches_check(不是 Kotlin 或 Java 的測試)
```
