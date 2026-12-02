severity: major

整合-sonnet 席 r3 報告。先講結論:S1–S26 與預期值表 78 列每一列都有測試真的走到,配對案例 G1–G4 也都有對應測試。**弱點在「計劃明寫的數值與條件」:有 6 處改壞後測試照綠。**

做法:在臨時 clone(d74fc0b63)逐處改壞,跑 `-k scope`(509 支);基線 509 passed。改壞的有:免條款字數、範圍項正則、節名、選節順序、回指讀取、路一有效性、圍欄剝除等。改壞後 509 passed 的算「照綠」。`_scope_cover_since` 日期判法與 `_strip_spans_ws`(36 萬案例差分 0)這兩處沒被改壞。

## I1 範圍項判定的四條明寫規則沒有負例釘住
severity: major
blocking: 是
file: `scripts/lumos:15301-15302`(`_SCOPE_H2_RE`、`_SCOPE_ITEM_RE`)與 `scripts/lumos:15353`(`if picked is None and num and num * 2 >= len(top):`)。
計劃〈用詞〉範圍項明寫:標題要精確、`1.標題`(沒空白)不算項、編號最多 3 位、依出現順序取第一個不混雜的節。測試只釘了全形數字、`2026.`、「範圍散文+做法編號」。四種改壞全綠:
- `\s` 改 `\s?`:`3.5 倍速要求` 這種頂層行會被當範圍項,而且 `int("")` 丟 ValueError,規格閘崩潰(已用探針重現)。
- `{1,3}` 改 `{1,2}`:`100.` 不再算項。
- `\s*$` 拿掉:`## 範圍外的事(不做)` 的編號被選成範圍節,探針選到該節 `[1, 2]`,正常是 `## 做法 [1, 2, 3]`。
- 取第一個改成取最後一個:`## 範圍` 1–2 加 `## 做法` 1–4,正常選 `## 範圍`、改壞選 `## 做法`。
最小重現(目前會綠、該紅):`_scope_items` 對上述四種文字各驗一次,期望值寫死。
引句:「_SCOPE_ITEM_RE = re.compile(r"[0-9]{1,3}\.\s")          # 頂層編號項:行首(不縮排)半形數字加半形句點加空白」(現行程式,不在 B 包內,B 包沒有對應測試)

## I2 免條款理由的 4 字門檻與「含實字」沒有釘在邊界
severity: major
blocking: 是
file: `scripts/lumos:15311`(`_scope_noclause_ok`)。
計劃〈用詞〉免條款、預期值表 S12「至少 4 實字」。測試的反例是 1 字(`無`)和 2 字(NUL 後 `理由`),正例都在 6 字以上。改成 `>= 3`、`>= 5`、拿掉含實字檢查,三種都 509 passed。真實行為:`不涉及` 判不合格、`。。。。` 判不合格。
最小重現:`[noclause:不涉及]` 期望 ✗ 理由不合格,`[noclause:只改文件]`(4 字)期望 ✓,`[noclause:。。。。]` 期望 ✗。
引句:「rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 手冊 [noclause:無]"], [_scp_cl(1, 1), _scp_cl(2, 2)]))」

## I3 寫在 `[test:…]` 括號裡的 `[scope:N]` 被算成覆蓋,測試抓不到
severity: major
blocking: 是
file: `scripts/lumos:14008`(`_scope_marks_read` 的 `fields`)。
預期值表(代碼審 r1 E2)寫「`[test:t_a [scope:1]]`:不算數」。測試 `t3` 只驗 ⚠ 有印,而範圍項 1、2 本來就被 S1、S2 覆蓋,看不出有沒有被算進去。把 `fields` 裡的 `INV_TAG_RE` 那半拿掉:`_clause_rows_noindex` 對該行回 `scope [1]`(正常是 `[]`),509 passed。後果:作者寫錯位置,範圍項被悄悄記成有條款,只剩一行 ⚠。
最小重現:`_clause_rows_noindex("- [S1] 當 x,應 y [test:t_a [scope:1]]\n")[0]["scope"] == []`;或讓該行是某範圍項唯一回指,期望 ✗。
引句:「check(f"S17 [scope:1] 寫在 [test:…] 括號裡 → ⚠ 錯位、不算數(代碼審 r1 E2)」

## I4 選擇點路一不查 reach 有效性,測試抓不到
severity: major
blocking: 是
file: `scripts/lumos:82235`(`_choice_scope_hint` 的 `if ok and (r or {}).get("reach") == "clause":`)。
計劃〈範圍〉5 路一明寫「reach 有效而且是經過條款時」。拿掉 `ok and`,509 passed。探針:`seg=(None, {"reach":"clause","reach_clauses":["Projects/乙_計劃#S1"]}, False)`,正常回 None,改壞回「範圍項:Projects/乙_計劃 第 2 項(條款 S1)」。S8、S24 的 seg 都是有效 reach(S24 直接呼叫給 `True`),從沒給過無效的。
最小重現:S24 那段直接呼叫,把 `True` 換成 `False`,期望 `None`。
引句:「seg = (None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃#S1"]}, True)」

## I5 「只剝看得見的位置」在圍欄裡沒有釘住,動到「沒寫新標記的計劃指紋不變」
severity: major
blocking: 是
file: `scripts/lumos:81934`(`_choice_plan_sections`:`buf.append(_scope_marks_strip(lines[no - 1]) if no in visible else lines[no - 1])`)。
改成一律剝(圍欄裡也剝):`-k scope` 509 passed、`-k choice_layer` 62 passed。探針:含 ```` ```- [S1] … [scope:2]``` ```` 的計劃,舊版與現行 `_choice_plan_sections` 相同,改壞後不同。後果:寫範例的計劃(例如談這個標記的計劃)的存活判讀依據指紋變了,判讀全變待複核,違反計劃〈範圍〉1 與 S1 的相容承諾。
最小重現:`_choice_plan_sections` 對含圍欄 `[scope:2]` 的計劃補標前後逐字相同(同 `t_scope_marks_strip_rule` 末段寫法)。
引句:「check("S15 範圍項行尾補 [noclause:只改文件] → _choice_plan_sections 收到的正文段逐字相同」

## I6 幾處明寫的數值或分支沒釘
severity: minor
blocking: 否
改壞都 509 passed:
- `scope-missing` 指紋拿掉問題清單(只剩 `[rel]`):`scripts/lumos:15474`,計劃寫指紋是 [計劃, 問題清單];測試只驗「同一份跑兩次」。
- 孤兒條款 ⚠ 不截 5 行:測試只驗疑似變體那一類。
- `_SCOPE_VAL_RE` 6 位改 5 位。
- 範圍項第一行「前 40 字」改成 8 字。
- 推送前讀計劃 `except (OSError, UnicodeDecodeError)` 拿掉 `OSError`:測試只造 `UnicodeDecodeError`。
引句:「check("S21 沒改過的新計劃跑兩次 → 一筆 scope-missing、hard、帶計劃與指紋」

## I7 預期值表 S25 一列與〈範圍〉5 敘述落後實作
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/條款回指範圍_計劃.md` 預期值表 S25 後補那列寫「提示那段建讀端現場(_choice_layer_ctx_here)就丟例外」。〈範圍〉5 寫「提示函式(含建 ctx、讀計劃、家對照)整段包 try」。r2 A3 後提示不再另建 ctx,測試改成「提示讀計劃丟例外」,表與敘述沒同步。
引句:「代碼審 r1 I2(r2 A3 後:讀端現場改由 _choice_seg_fill 交出、提示不再另建)」

## I8 `_clause_rows_noindex` 的 docstring 說全檔共用,實際還有一份
severity: minor
blocking: 否
file: `scripts/lumos:78516-78517`(`_situation_rule_insert` 內的 `defined()`,仍直接呼叫 `clause_bindings(..., lambda _p: set(), ...)`)。
引句:「全檔的空索引呼叫共用這一支,不各寫一份」

## I9 放行檔 C901 理由提到的函式不存在,且理由已被本席證偽
severity: minor
blocking: 否
file: `.lumos/lint-waivers.json`(本席未查 repo 外檔案)。理由寫 `_choice_scope_hint_calc`,現行函式叫 `_choice_scope_hint`。三筆 C901 理由寫「每個分支都有改壞驗紅的測試」,I1–I5 證明並非如此。
引句:「_choice_scope_hint_calc 路一路二與候選過濾照計劃範圍 5 逐項判,出錯整段不印;每個分支都有改壞驗紅的測試」

## 其他逐項結論(不算 finding)
- **規格閘與 spec-trace**:`spec-gate 條款回指範圍_計劃 --no-run` 範圍覆蓋 ✓ 6 項、條款 26/26、預期值表 78 列。`spec-trace` 26 條全綁、範圍項 1–5 有條款、第 6 項免條款。
- **配對案例**:G1(I1–I5)、G2(夾反引號三種位置、讀剝變體錯位同用 `_scope_mark_spans`)、G3(NUL)、G4(`_home_systems`、`_clause_rows_noindex`、提示出錯只由 `_choice_scope_fill` 接)逐列有測試。拿掉 `_choice_scope_fill` 的 `except Exception`,S25 四條斷言紅,所以出錯防護真被測到。G4 的 `defined_only=False` 與 `True` 在唯一的使用端效果相同(`_ns_test_ref_lines` 先濾 `defined`,另一端只看 `state=="manual"`),等價,不算缺口。
- **G2 preserve**:`_slot_strip_keys` 新舊版 36 萬隨機案例 0 差異;564 份計劃與 Systems 的條款雜湊、區塊指紋、判讀視圖,除這份計劃本身(含新標記)外,全與基線 a6074273a 逐字相同。
- **圖譜固定席**:`lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`pitfalls-code-loop`、`loop-convergence-recording` 的 ★INVARIANT★ 與 ★RISK★,這次改動沒碰到對應程式,判不影響。`design-loop` 的處置閘合約沒動,只多一行 `SEE:`。`測試假綠形態`「還原翻紅釘要配前置斷言」:新測試多數有前置斷言;S25 第二段靠第一段證明提示平常會印,本席拿掉 `except` 後它確實紅。
- **殘留問題**:派工詞附的「這次新增的殘留」本席自己查了,`governance/residual-index.json` 沒有變動,治理帳也沒有任何 residual 事件,無編號重問或改字重問的對象。
- **文件對程式**:`Systems/規格閘`、`design-loop`、兩份 SKILL 與 `03-寫回圖譜.md` 的敘述(生效日 2026-12-15、至少 4 字、跨 `###` 連續編號、補 `[[Systems/…]]` 可能讓留痕過期、淺複製只看 `created`)與程式一致。

我刪掉了自己的 clone 與兩個因改壞變紅而留下的 gctl 現場,沒有碰其他會談的暫存。

最嚴重 severity:major;blocking 共 5 條
