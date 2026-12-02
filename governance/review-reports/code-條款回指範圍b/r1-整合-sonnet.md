severity: major

我是整合-sonnet(finding 字母 I),用 spec-conformance 鏡頭審 r1-B.patch,並對照計劃全文與 r1-A.patch。在 `d3f2971d6` 的暫存 clone 跑了指令與兩個改壞實驗。計劃預期值表 60 列都有測試斷言,26 條條款也都綁了測試,整體對得上規格。我只找到兩個測試抓不住的洞和三個較小的不一致。

## 核對結果(依派工詞①到⑤)

**① 逐條 S1–S26。**
- 預期值全是寫死的字面值,沒有拿被測函式算期望值。例如 S8 的 `"    範圍項:Projects/選擇_計劃 第 2 項(條款 S1、S2)"`、S23 的整句標題、S26 的 6 格縮排都是字面比對。
- `_scp_lineno` 是測試自己數行號,不是呼叫被測函式。
- 具體改壞而測試照綠的有兩處,見 I1、I2。
- 其餘條款我沒找到「合理改壞而測試照綠」的反例,但沒有逐條跑改壞實驗,只靠讀測試。

**② 預期值表 60 列。**
- 我逐列對過,每一列都有斷言(S1 七列、S5 五列、S10 四列、S13 四列,加總 60)。
- 弱一點的一列:S1 第 3 列要求「存活判讀仍有效」,測試只比四層依據指紋與計劃視圖相同,沒有去驗判讀狀態本身。指紋相同已足以推出狀態不變,所以我不另報 finding。
- S14 綁的是既有測試 `t_drift_code_review_r2_regressions`。它在 `scripts/test_lumos.py:88137` 寫死 `[scope:企業戶]` 並斷言 `_guard_formal_line(...) is None`,吻合。

**③ 計劃〈範圍〉對程式。**
- 範圍 1–5 的每一句都找得到對應程式。
- 計劃沒寫、程式多做的只有一處:孤兒條款清單會排除帶 `scope_bad` 的條款,這是合理的。
- 計劃有寫但沒做的見 I3、I4。

**④ 圖譜與 skills 新增句子。**
- Systems/規格閘新增的六條 WHY 與程式行為一致:
  - 範圍覆蓋插在〈依據來源〉之後、條款綁定之前。
  - 生效日 2026-12-15 與環境變數覆寫。
  - 推送前跟 `src_bad` 一起併入,在 light 分級之前。
  - 讀不到就擋,不寫帳。
  - spec-trace 的欄位。
  - 選擇點的兩條路與只取進行中計劃。
  - 引用的 test 名稱都存在。
- Systems/design-loop 的 `SEE:` 行與計劃一致,多連了計劃節點,無害。
- skills 兩份說明與程式一致,但落點與計劃字面不同,見 I5。
- 圖譜鏡頭固定席(`scope-lens-r1.txt`):
  - **lumos-cli-read、guard-kill、lumos-cli-lifecycle、bound-tests-gate:** 不影響。這次改動沒碰 search 濾網、guard kill 的 rc、re-inject、bound-tests 的判定。
  - **design-loop 處置閘第五步:** 不影響。`_clause_check` 沒動,`clause_bindings` 的 `refs` 與 `manual` 不受新標記影響,新增的只有 `scope` 與 `scope_bad` 兩個欄位。
  - **測試假綠形態(還原翻紅釘要有前置斷言):** 新測試大多有前置斷言(S8、S9、S26 等),但 I1、I2 這兩個改壞點沒有任何測試走得到。
  - **殘留問答:** 鏡頭沒算出,我也沒看到這次 diff 有換編號重問的跡象,無法再多判。

**⑤ 計劃自跑指令。**
- `spec-gate 條款回指範圍_計劃 --no-run`:
  - 範圍覆蓋 ✓,6 個範圍項(第 6 項免條款)。
  - 條款綁定 26 條全標,綁了 26。
  - 預期值表 60 列。
  - 另有風險高訊號,要簽預期值表,與計劃自述一致。
- `spec-trace`:26 條款 / 未標 0 / 綁了 26 / 懸空 0。範圍覆蓋段是 1:{S1,S13,S14,S15,S16,S20};2:12 條;3:{S6,S21,S22,S23};4:{S7};5:{S8,S9,S24,S25,S26};6:免條款。與計劃宣稱相符。
- `python3.14 scripts/test_lumos.py -k scope`:457 passed、0 failed。

## Findings

## I1 路一的「只留進行中計劃」沒有任何測試守著
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_scope_hint_calc`(`_choice_scope_hint` 內);測試 `t_choice_points_scope_hint_live_only`
- 計劃〈範圍〉5 寫明路一也只留 `guard["live"]` 裡的計劃,但 S24 與測試只驗路二。
- 改壞重現:把 `ctx.view(plan) if plan in live else None` 改成 `ctx.view(plan)`,跑 `-k choice_points_scope_hint`,12 passed、0 failed,全綠。
- 失敗場景:已結案計劃的條款被帳上經過,選擇點存活行仍會印那份計劃的範圍項。
- 只是提示、不影響擋不擋,所以標 minor。
引句:「v = ctx.view(plan) if plan in live else None」

## I2 建 ctx 出錯要不印的 try/except 沒有測試
severity: major
blocking: 是
file: `scripts/lumos` 的 `_choice_scope_fill`;測試 `t_choice_scope_hint_error_silent`
- 計劃〈範圍〉5 與 S25 要求提示整段(含建 ctx、讀計劃、家對照)出錯都不印、rc 不變。
- 測試只把 `_choice_scope_hint` 整支換成丟 `RuntimeError`,走到的是迴圈裡那個 try,建 ctx 的 try 沒被走到。
- 改壞重現:拿掉 `ctx = _choice_layer_ctx_here(rr, guard, blobs) if guard else None` 外面的 try/except,跑同一組 `-k choice_points_scope_hint`,全綠;S25 的 choice-points 與 choice-kill 兩條也過。
- 失敗場景:被讀版本的樹讀失敗,`_choice_layer_ctx_here` 丟例外,choice-points 與 choice-kill 整個崩,而 choice-kill 的存活清單是在已算好的結果之後才印。
- 這是 S25 的必要行為,且沒有任何測試守著。
引句:「ctx = _choice_layer_ctx_here(rr, guard, blobs) if guard else None」

## I3 計劃要求順手改的 `_plan_sources_uncomment` 說明沒改
severity: minor
blocking: 否
file: `scripts/lumos:15122`
- 計劃〈用詞〉範圍項明寫「那支的說明『只給這一節用』順手改成列出兩個使用者」。
- 說明至今仍寫「只給這一節用」,實際已有 `_scope_items` 與 `_scope_cover_hints` 兩個新呼叫端,說明與現況矛盾。
引句:「先剝 HTML 註解(_plan_sources_uncomment),再用 _h2_section_lines 的 spans 分節」

## I4 已有條款覆蓋的範圍項,寫歪的 `[noclause:]` 不會被列出
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_scope_cover`
- 計劃〈範圍〉2 把「`[noclause:]` 理由不合格」列為會列出的問題,沒有附條件。
- 程式在該項已被條款回指時直接 `continue`,不檢查 noclause 理由。
- 失敗場景:範圍項 3 既有 `[scope:3]` 條款又寫了 `[noclause:無]`,規格閘安靜放行。
- 影響很小(那一項本來就有條款守著),但與計劃字面不一致,S12 與測試也沒涵蓋。
引句:「if n == 0 or cover.get(n) or any(it["noclause"] for it in by_no[n]):」

## I5 寫法說明的落點與計劃字面不同
severity: minor
blocking: 否
file: `skills/lumos-project-notes/SKILL.md`、`skills/lumos-project-notes/commands/03-寫回圖譜.md`
- 計劃〈範圍〉6 寫「寫計劃的那一份 commands 補寫法」。
- 實作把寫法段落放進 SKILL.md,commands 只改了 spec-trace 那一列。
- 內容齊全且與程式一致,只是落點偏離計劃字面。
引句:「計劃的 `## 範圍`(或 `## 做法`)用**頂層 `1.` `2.` 編號**寫要做的事」

最嚴重 severity:major;blocking 共 1 條
