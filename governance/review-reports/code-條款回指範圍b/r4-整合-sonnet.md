severity: major

席名:整合-sonnet(finding 字母 I)。審的是 r4-B.patch,同時對照計劃全文與 r4-A.patch。

我的臨時目錄(`/tmp/lumos-seat-work/code-條款回指範圍b/整合-sonnet-r4` 與 w1~w5)被另一席誤刪。我已在 scratchpad 重建並重跑。下面的變異數字都是重跑後的結果。

## 固定席與機械檢查

- **spec-gate 與 spec-trace:** `spec-gate 條款回指範圍_計劃 --no-run` 的範圍覆蓋、條款綁定、預期值表(89 列)都是 ✓。`spec-trace` 26 條全綁、範圍項 1–5 有條款、範圍項 6 免條款,rc 0。
- **指紋逐字相同:** 我把 a6074273a 與 HEAD 的 `scripts/lumos` 各載成模組,對 390 份 `Projects/*_計劃.md` 比較 `_clause_sha`、`_clause_block_sha`、`_choice_plan_sections`、`_choice_plan_view` 的 all、block、clauses、sections。只有計劃本身不同(它自己寫了標記),其餘 389 份逐字相同。「沒寫新標記就逐字不變」的宣稱成立。
- **圖譜固定席:** 我讀不到固定席檔 `scope-lens-r4.txt`(scratchpad 與派工單都沒給路徑可讀)。我只能靠 diff 判斷,沒有看到會破壞節點宣稱的行為。Systems/規格閘與 skills 說明和程式一致(生效日 2026-12-15、頂層 `1.` 半形編號、`[scope:]` 只寫定義行、補 `[[Systems/…]]` 要重跑規格閘)。
- **計劃〈範圍〉與〈天花板〉:** 每句都找得到對應程式,只有下面 I1 的測試缺口。

## ② 新拆函式的變異結果

我對六支函式加上 `_scope_noclause_ok`、`_scope_is_item_line`、`_choice_scope_hint` 殘餘做行級變異,共 193 個。變異是逐行改比較運算子、整數加減一、條件換 True/False、拿掉 not、return 換 None、刪陳述、字串換空、量詞。每個跑相關測試子集並帶 `-x`。

- **scope 組**(`_scope_pick_section`、`_scope_item_new`、`_scope_noclause_reason`、`_scope_fields`、`_scope_noclause_ok`、`_scope_is_item_line`):103 個變異,殺 88、編不過 12、存活 3。
- **choice 組**(`_choice_scope_route1`、`_choice_scope_route2`、`_choice_scope_hint`):90 個變異,殺 73、編不過 12、存活 5。
- **八個存活逐個判過:**
  - 在 `_scope_fields`:`closes[k]+1` 改成 +2,`top` 初值 -1 改成 -2、-0。標記一旦跨出欄位就必然比欄位尾端長 9 字以上,所以等價。
  - 在 `_choice_scope_route1`:提早 `return hits` 改成 `return None`,與後面的 `or` 等價。
  - 在 `_choice_scope_route1`:刪掉 `c = str(c)`,內容都是字串,等價。
  - 在 `_choice_scope_route1`:`split("#S", 2)`,同一條只有一個 `#S` 時等價。
  - 在 `_choice_scope_route1`:兩個「5→6」「5→4」其實只改到註解裡的數字,等價。
- **r3 的 40 個存活:** 我沒拿到逐筆清單,摘要裡只有數量。我用 scratchpad 的 `scope-r3-mutation/confirm.jsonl`(42 筆)逐個檢查。
  - 大多數等價:提早 `return`、`_inline_hidden` 的邊界位移、`[0-9]` 對 `\d`、`_h2_section_lines` 已先 `strip()` 所以 `^` 與 `\s*` 多餘。
  - 兩處不等價,見 I2、I3。

## Findings

## I1 舊計劃的疑似變體與錯位提醒,沒有測試守
severity: major
blocking: 是
file: `scripts/lumos` 的 `_spec_gate_scope_part`,即 `out += cov["hints"]` 那一行,在 15547 行附近。
計劃〈範圍〉2 明寫「提醒不擋(新舊計劃都印…)」,又寫「沒有任何條款帶 `[scope:]` 的舊計劃…(疑似變體與錯位標記的提醒照印)」。

我把那一行改成 `out += cov["hints"] if new else []`,用 `-k t_scope_,t_spec_gate_scope,t_spec_gate_push_scope,t_spec_trace_scope` 跑,全綠、存活。所有 S17、S19 測試都用 `_scope_since("2000-01-01")` 當新計劃。S4 的舊計劃測試只數「範圍覆蓋」或「範圍項」行,沒有寫變體或錯位的輸入。

場景:舊計劃條款寫 `[Scope:2]`,或把 `[scope:2]` 寫在續行。實作會印 ⚠,改壞的版本靜默。
引句:「out += cov["hints"]」

## I2 錯位標記的原文截 30 字,沒有測試守
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_scope_cover_hints`,在 `_scope_show(txt, 30)` 那裡。
計劃寫「`<原文前 30 字>`」。我把 30 改成 31,全綠、存活。只有疑似變體那一路有 30 字測試。變體文字在上游 `ln[pos:pos+30]` 已先截,所以只有錯位路徑(標記長度超過 30,例如 `[scope:` 後接 40 個 9)靠這一行,而它沒有測試。我跑原版確認它確實截在 30 字。
引句:「{_scope_show(txt, 30)} {why}」

## I3 `[`scope`:1]` 這種詞被反引號整個包住的疑似變體,沒有測試守
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_scope_mark_variants`,在 `shown(a, a + 1)` 那裡。
把 `a+1` 改成 `a+2`,全綠、存活。原版對 `說明 [`scope`:1] 一句` 回 `[(3,'scope')]`,也就是會印 ⚠;改壞後這句會靜默。這是 r3 的存活項 #16;「等價」的判斷錯了,因為反引號 span 可以緊貼 `[` 之後開始。現有測試只有 `[sc`o`pe:2]`、`[scop`e`:2]` 這種詞中間夾反引號,沒有「`[` 後立刻反引號」。
引句:「if a not in good and a not in out and "`" in line[a:z] and shown(a, a + 1):」

## I4 編號 0 重複與條款編號數字排序沒有測試守
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_scope_cover`、`_choice_scope_hint`、`_spec_trace_scope`。
- 把 `if n and len(by_no[n]) > 1:` 的 `n and` 拿掉,兩條 `0.` 就會多印一條「範圍編號 0 重複」,測試全綠。
- 把條款排序的 `key=lambda c: int(c[1:])` 換成字串排序,S10、S2 的列出順序會錯。我在 `_choice_scope_hint` 的 sorted 和 `_scope_cover` 的 `ids` 排序上各試一次,都存活。S19 的孤兒測試只用到 S2 到 S8,沒碰到十位數。
- 影響只在輸出多一行或順序,所以標 minor。
引句:「if n and len(by_no[n]) > 1:」

## 其他驗收

- **〈修補配對案例〉G1~G5:** 對應測試都在,預期值寫死。
  - G1:`t_spec_gate_scope_noclause` 三種夾反引號位置,加上理由內部夾反引號合格。
  - G2:`t_spec_gate_scope_pick_numbered_section`、`..._block_event`、`..._push_scope_unreadable`、`..._orphan_clause`,以及 `t_choice_points_scope_hint_live_only` 的四種負例與 40 字、5 行上限。
  - G4:`t_scope_tag_linear_time`。
  - G5:`t_spec_gate_scope_coverage_old_plan_hint` 的全形數字與 2026-02-30 退回預設,加上 stderr 只講一次。
  - 我用變異(把推送前判新舊換成不帶 scope 生效日)證實 S6 的守衛真的會紅。
- **預期值表 89 列:** 逐列核對,沒找到寫死不到字面的列。除了 I1~I4,未發現對不上計劃字面的測試。

## 殘留風險

- 我沒有重跑 `-k scope` 全套。每次變異只跑上面那組以 `t_scope_`、`t_spec_gate_scope` 等為子串的測試,存活者沒有再用完整 `-k scope` 確認。基準全套 `-k scope` 先前在複本上是 581 passed、0 failed。
- I1~I4 之外的原始碼行為,我只做了讀碼核對,沒有更多變異。

最嚴重 severity:major;blocking 共 1 條
