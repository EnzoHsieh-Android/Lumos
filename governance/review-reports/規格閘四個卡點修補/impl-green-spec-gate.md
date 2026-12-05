# 實作後規格閘綠燈證據(2026-12-05,工作樹 244fc5f49 加範圍 1、4 的實作與測試,未提交)

```
[spec-gate] 計劃風險: 高(關鍵字「金流」(第 186 行,金流);連到 Systems/design-loop(risk/守衛面);連到 Projects/雙向門放行_計劃(risk/守衛面);連到 Projects/規格閘不把不做節的詞算進風險_計劃(risk/守衛面);實務隱患節缺已排除行:守衛面)
    風險高=還原提交之後外面還要人收拾(金流、對外送出、資料不可逆、守衛面)或沒證明不用,照走設計審;要當風險低:硬訊號一個都不能命中,且「## 實務隱患」節裡四類各一行 `已排除:<類>:<理由≥4 字>`
[spec-gate] 舊否決: 圖譜寫下的有 671 筆;動手前跑 lumos rejections 讀完、按概念比對,撞到先問人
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
[spec-gate] 跑: S1 綠(t_sgfix_new_code_missing_teaches_order)
[spec-gate] 跑: S2 綠(t_sgfix_append_code_missing_teaches_order)
[spec-gate] 跑: S3 綠(t_sgfix_empty_node_hint_mentions_spec_first)
[spec-gate] 跑: S4 綠(t_lint_about_code_must_exist)
[spec-gate] 跑: S9 綠(t_door_rule_version_pin)
[spec-gate] 跑: S10 綠(t_prepush_nogo_light_review_required)
[spec-gate] 跑: S15 綠(t_push_check_expected_unsigned)
[spec-gate] 跑: S16 綠(t_sgfix_low_not_red_stub_value_hint)
[spec-gate] 跑: S17 綠(t_sgfix_impl_template_has_spec_gate_stop)
[spec-gate] 跑: S18 綠(t_spec_gate_low_rerun_after_impl)
[spec-gate] 跑: S19 綠(t_spec_gate_redbase_skips_after_green)
[spec-gate] 相依回歸: [R1] 當本計劃落地,Systems/design-loop 的「處置閘第五步(2026-09-08,[[Projects/條款綁測試算進度_計劃…」應維持 ← t_disposal_step5_shares_checker t_disposal_step5_grammar_skip_only t_spec_gate_not_retroactive t_disposal_clause_gate
[spec-gate] 相依回歸: ✓ — 4 支全綠(來自 1 個節點)
[spec-gate] 資安登記: 連到的節點登記了 0 條護欄();格子算不出來(status=unknown),open 數不印
[spec-gate] 匯總: 條款 20/綁了 11/靠人 0/紅 0/綠 11/弱證據 0/相依回歸 4 支綠
    紅=新行為還沒做、綠=既有行為或已做完,兩種都合法;風險高只印不擋。接著走:
    lumos loop next
rc=0
```

## 改壞驗證(複本上逐處改壞、清快取跑對應測試;-B 與 PYTHONDONTWRITEBYTECODE=1 不寫 __pycache__)

```
[append 不分節點類型] 套上 1 處 → rc=1 ✗ ④ type 不是 system 的節點 → 照擋、不印這句  擋下:「app/src/Fee.kt」不是這個 repo 裡的檔案(找不到),檔案沒動。about_code 要 | ✗ FAILED t_sgfix_append_code_missing_teaches_order(1 條斷言) | 4 passed, 1 failed
[append 不分理由] 套上 1 處 → rc=1 ✗ ③ 理由是目錄 → 擋下、不印這句  擋下:「src」不是這個 repo 裡的檔案(它是目錄;about_code 要寫到檔案),檔案沒動。about_code 要填這個 re | ✗ FAILED t_sgfix_append_code_missing_teaches_order(1 條斷言) | 4 passed, 1 failed
[new 目錄也當找不到] 套上 1 處 → rc=1 ✗ ⑥ 理由是目錄 → rc 2、不印這句  擋下:--code 「src」不是這個 repo 裡的檔案(它是目錄;about_code 要寫到檔案),沒建檔 | ✗ FAILED t_sgfix_new_code_missing_teaches_order(1 條斷言) | 8 passed, 1 failed
[new 重下指令丟掉存在的 --code] 套上 1 處 → rc=1 ✗ ⑤ 重下指令保留存在的 --code 與 --responsibility、拿掉找不到的  ['lumos', 'new', 'system', 'X', '--respons | ✗ FAILED t_sgfix_new_code_missing_teaches_order(1 條斷言) | 8 passed, 1 failed
[new 事故節點也接] 套上 1 處 → rc=1 ✗ ⑨ 事故節點 --code 不存在的檔 → 照擋、不印這句  擋下:--code 「app/src/Fee.kt」不是這個 repo 裡的檔案(找不到),沒建檔 | ✗ FAILED t_sgfix_new_code_missing_teaches_order(1 條斷言) | 8 passed, 1 failed
[new 不印整句] 套上 1 處 → rc=1 ✗ ② 擋下訊息含先規格後登記的整句  擋下:--code 「app/src/Fee.kt」不是這個 repo 裡的檔案(找不到),沒建檔 | ✗ FAILED t_sgfix_new_code_missing_teaches_order(1 條斷言) | 8 passed, 1 failed
[空節點不印先規格那行] 套上 1 處 → rc=1 ✗ ② 多一行先寫規格的說明  的技術債 | ✗ ③「照上一行補」的上一行就是 append 指令  [] | ✗ FAILED t_sgfix_empty_node_hint_mentions_spec_first(2 條斷言) | 2 passed, 2 failed
[不記 low-after-impl] 套上 1 處 → rc=1 ✗ ④ 治理帳多一筆 low-after-impl、hard 為真、nodes 是這份計劃  [] | ✗ ⑤ 再擋一次再記一筆(回頭條件數不同計劃份數,不靠去重)  [] | ✗ FAILED t_sgfix_low_not_red_stub_value_hint(2 條斷言) | 6 passed, 2 failed
[空殼回值那行拿掉] 套上 1 處 → rc=1 ✗ ② 第 3 步之後、第 4 步之前有「空殼的回傳值要避開每一條的預期值」  (13, -1, 15, "現在有還沒提交的改動:先做第 1 步,不然第 2、3 步會把實作覆寫掉、 | ✗ FAILED t_sgfix_low_not_red_stub_value_hint(1 條斷言) | 7 passed, 1 failed
[第4步後那句拿掉] 套上 1 處 → rc=1 ✗ ③ 第 4 步之後有「先查是不是空殼值剛好等於那條的預期」  (15, -1, "在有還沒提交的改動:先做第 1 步,不然第 2、3 步會把實作覆寫掉、換不回來;同一個工作目錄 | ✗ FAILED t_sgfix_low_not_red_stub_value_hint(1 條斷言) | 7 passed, 1 failed
[推送前那份不帶回值句] 套上 1 處 → rc=1 ✗ S3 改回單平台的擋下訊息講空殼的回傳值要避開每一條的預期值  [spec-gate 推送前] 選擇點那一道被環境變數關掉(LUMOS_CHOICE_SINCE=9999-12 | [spec-gate 推送前] ✗ — 1 份風險低計劃沒過(風險低不派審,推送閘是它唯一的閘): | ✗ FAILED t_spec_gate_record_keeps_platform(1 條斷言) | 13 passed, 1 failed
[範本停點排到實作後] 套上 1 處 → rc=1 ✗ ① 第 1 點有「lumos spec-gate」且排在「→ 實作」之前  1. 測試品質先讀 lumos-project-notes 的 `commands/03-寫回圖譜. | ✗ FAILED t_sgfix_impl_template_has_spec_gate_stop(1 條斷言) | 4 passed, 1 failed
[SKILL 不提 §5] 套上 1 處 → rc=1 ✗ ③ SKILL.md 先判門段提到範本 §5 含這個停點  ,light 就永久失效**(跟 `loop status --light` 同一條 ratchet,改了被略過的行 | ✗ FAILED t_sgfix_impl_template_has_spec_gate_stop(1 條斷言) | 4 passed, 1 failed
```
