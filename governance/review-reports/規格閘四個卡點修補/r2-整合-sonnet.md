severity: major

整份已逐節讀完。要點:範圍 3 跟既有已綁測試的條款正面衝突,spec 卻說沒有拒簽的理由。範圍 2 說「完整設計審後改條款也放行」,在有留痕的路徑上做不到。範圍 1、範圍 4、回退、白話與誤報估算表已讀,無 finding。範圍 1、4 引到的檔、函式與句子在程式裡都找得到。

**F1　範圍 3 與〈既有刻意決定〉第 5 列:`signoff --expected` 拒簽有已綁測試的條款,spec 卻寫「沒有拒簽的理由」**
severity: major
blocking: 是 — 照字面實作會讓既有測試 `t_signoff_expected_refuse` 轉紅,spec 沒列它,也沒說要改哪條已綁條款。
- spec 段落:〈既有刻意決定〉第 5 列(自願簽)、〈根因〉第 3 點、〈做法〉範圍 3。
- 引句:「只是不再拒絕自願簽(〈不做〉只說不要求,沒有拒簽的理由)」
- 引句:「拒簽沒有寫下來的理由;〈不做〉那句只是不要求。」
- 問題:拒簽的理由有寫下來,而且綁了測試。`高風險測試證據加嚴_計劃` 的驗收條款 [S6] 明文要求「計劃不是要簽的計劃 → `lumos signoff --expected` 回 2、不寫事件」,綁 `t_signoff_expected_refuse`。該測試對風險低計劃斷言 `returncode == 2` 且 stderr 含「不需要預期值表簽核」。
- 範圍 3 對「沒有預期值表節」的低風險計劃雖然仍回 2,訊息卻改成「沒有預期值表」,子斷言會紅。對有表的低風險計劃回 0,條款字面被推翻。
- 〈落點〉沒列 `高風險測試證據加嚴_計劃` 要改 [S6],spec 驗收條款也沒有「改 `t_signoff_expected_refuse`」這一項。測試檔改動要先簽名,這步會卡到實作者。
- 補充:`t_signoff_expected_refuse` 另外三個子斷言(帶 `--by`/`--ref`、表格檢查不過、治理帳寫不進去)不受影響。
- file: `scripts/test_lumos.py:76920-76930`
- file: `docs/lumos-toolchain-knowledge/Projects/高風險測試證據加嚴_計劃.md:177-178`,該檔 [S6] 條款行(`grep -n "\[S6\]"` 可得)
- file: `scripts/lumos:18343-18346`

**F2　範圍 2「不比內容指紋」的理由與 S7 最後一句,在有風險低留痕的路徑上不成立**
severity: major
blocking: 是 — S7 把「有留痕」列為要查的路徑,卻要求折改條款後放行,這條路徑的程式會擋,測試寫在這條路徑上會對不起來。
- spec 段落:〈做法〉範圍 2 推送前、S7。
- 引句:「完整設計審的最後一輪本來就會折入、改條款,綁內容會讓折完的計劃永遠對不上」
- 引句:「-std 完整設計審過了處置閘時應放行,完整設計審之後改了條款也應放行」
- 問題:有風險低留痕的路徑(`_spec_gate_push_one`)在呼叫任何審查檢查之前,先過 `_spec_gate_push_stale`。條款區塊指紋 `clause_sha` 對不上,就回「風險低留痕過期,重跑 lumos spec-gate」並直接擋下。
- 只有 `done` 且現在仍判低的計劃會跳過這道,改走 `_spec_gate_push_nogo_only`。
- 完整設計審折改條款後,有留痕的 doing 計劃一定先被留痕過期擋住,到不了 spec 說的「放行」。只有沒留痕、走 `_spec_gate_push_nogo_only` 的路徑才放得行。
- 後果:實作若已完成,重跑規格閘會走「實作後才跑」的補法(要換空殼),也就是範圍 4 要修的那個痛點。
- spec 要在二選一:說明有留痕路徑仍要重跑規格閘,並讓 PASS 那行與手冊講「規則密集的審要在實作前審完」;或改 `_spec_gate_push_stale` 對規則密集的計劃放寬。現在兩邊都沒寫。
- file: `scripts/lumos:17324-17350`(`_spec_gate_push_stale`)
- file: `scripts/lumos:17720-17735`(`_spec_gate_push_one`)

**F3　〈落點〉同步點清單仍有遺漏,且清單的核對辦法抓不到英文那份**
severity: minor
blocking: 否 — 只是說明文字與新行為不一致,不會讓推送被擋;但屬同一類同步缺漏。
- spec 段落:〈落點〉最後一條。
- 引句:「同一說法散落的同步點(實作同一次照改」
- 引句:「`docs/command-reference.md`、`docs/心智模型.md`、`skills/lumos-project-notes/commands/INDEX.md`」
- 漏列如下,均已核對有舊說法:
  - `docs/mental-model.md:187,190`:英文版寫「no design review (one exception: …light design review…)」。清單列了 `docs/心智模型.md` 與 `docs/command-reference.md`,獨缺這份英文心智模型。spec 用來核對的 grep 詞全是中文,抓不到它。
  - `docs/methodology/圖譜即合約-全景圖.md:125`:「風險低的不派審」。
  - `docs/methodology/圖譜即合約.md:162`:「風險低的不派」。
  - `scripts/lumos:17995`:`_spec_gate_push_bad_head` 預設標題「風險低不派審,推送閘是它唯一的閘」。
  - `scripts/lumos:18024`:`_spec_gate_push_check` 的 docstring 同句。
- 規則密集的擋下原因照 spec 放進 `bad` 後,會顯示在這個標題下面,標題講不派審,下一行卻要完整設計審。
- 同一個標題早就跟不做清單的輕量審並存,現況已有類似矛盾,所以只標 minor。
- 已核對:清單列的其餘檔都真有舊說法(`CLAUDE.md:90`、`AGENTS.md:91`、`graph-discipline.md:88`、`docs/指令參考.md:69`、`docs/心智模型.md:185/188`、`INDEX.md:19`、`05-設計審查迴圈.md:12`、`03-寫回圖譜.md:27`、`skills/lumos-project-notes/reference.md:71`)。
- 另外兩個守衛測試不會被卡:`t_design_loop_manuals_nogo_major_std` 只掃同行有「不做清單」與「輕量」的行,英文版已在掃描範圍。
- file: `docs/mental-model.md:187-190`
- file: `docs/methodology/圖譜即合約.md:162`
- file: `scripts/lumos:17995`

**F4　〈落點〉兩條對既有筆記的處理,前提與現況不符**
severity: minor
blocking: 否 — 只是落點寫錯;實作者查不到那行 KEY 會困惑,不會做出錯誤行為。
- spec 段落:〈落點〉雙向門放行、業務簽核留痕兩條。
- 引句:「[[Projects/業務簽核留痕_計劃]] 的 KEY」
- 問題一:`業務簽核留痕_計劃` 沒有任何 KEY 行(`grep -c "KEY:"` 為 0),spec 引的「預期值表簽核只有風險高」這句在全 repo 也搜不到。最接近的是 :23 正文裡「風險高計劃的預期值表由工具要求簽」。
- 那句是「必簽只有風險高」,範圍 3 之後仍成立,不需要改。
- 問題二:`Systems/design-loop.md:50` 有一條現況 KEY「風險低計劃不會進處置閘(不派審;…)」。規則密集計劃會走 -std 進處置閘,那句會再多一個例外。
- `design-loop` 是 spec 自己的 lands_in,spec 的 KEY 清理只列了 `規格閘` 與 `雙向門放行_計劃`。
- `規格閘.md:32` 那條 KEY 確實存在,舊句寫的是「直接實作不派審(2026-10-14 起…)」,與 spec 說的位置吻合。
- file: `docs/lumos-toolchain-knowledge/Systems/design-loop.md:50`
- file: `docs/lumos-toolchain-knowledge/Projects/業務簽核留痕_計劃.md:23`

**F5　「SKILL.md 沒有家」字面屬實,但「每支檔有家」的前提不成立**
severity: minor
blocking: 否 — 多一步無害的 append,不會讓任何東西失敗。
- spec 段落:〈落點〉design-loop 條與同步點清單末句。
- 引句:「各檔的家照每支檔有家先查好再改」
- 屬實的部分:`skills/lumos-design-loop/SKILL.md` 確實沒有任何 Systems 節點的 about_code 列它。只有 `Issues/規格閘判不到演算法密集的計劃` 與 `Issues/規格閘先紅證據的補跑說明太繞` 這兩篇議題列了它。
- 前提不成立:「每支檔有家」只管程式檔。`_NODEHOME_CODE_EXTS` 不含 `.md`,小改動閘的落點檢查(`_sc_diffusion`)也只算 `_is_code_file`。
- 所以「改它之前先 append 認家」不是 pre-commit 的要求,同步點清單裡 11 份 `.md` 與 `CLAUDE.md` 也都沒有家,不需要「先查好」。
- `templates.md` 的家是 `Systems/每輪修補差異派工`,這點屬實。
- file: `scripts/lumos:51648-51652`
- file: `scripts/lumos:17214-17224`

**F6　「放寬」一詞在誤報估算與 REVISIT 兩處方向相反**
severity: minor
blocking: 否 — 只影響三個月後讀 REVISIT 的人;但若照字面做,會做出與意圖相反的調整。
- spec 段落:〈誤報估算〉誤報上限、範圍 2 的 REVISIT。
- 引句:「放寬一級 1/45≈2%」
- 引句:「命中裡完整設計審第一輪全乾淨超過 8 成就把門檻放寬一級」
- 問題:〈誤報估算〉的「放寬一級」指把數字條款門檻從 5 降到 4,命中從 0 變 1 份,是更嚴、多審。REVISIT 的「放寬一級」指命中的計劃多半乾淨、要少審,方向應是調高門檻。
- 三個月後的人照 REVISIT 的字面,對照上面的表去選門檻,會選到 ≥4,結果多審。

**實務隱患鏡頭**
- 並行、兩個程序同時寫:本專案不審,不報。
- Unicode 與多語系:spec 已寫明只認 ASCII 數字、全形與中文數字不數,屬刻意範圍,無新風險。
- 大型輸入與效能:`_dense_signal` 對單份計劃文字做線性掃描;`_nogo_ctx` 已在推送前讀帳一次。命中規則密集時走 (b) 才讀治理帳,與既有 `t_spec_gate_push_scan_reads_ledger_once` 的做法一致。無。
- 帳本與留痕欄位登記:`voluntary` 要加進事件欄位型別表(型別是 `bool`,spec 只說「跟 origin 同兩處」)與 `_gov_row` 白名單。`dense`、`needs_full_review` 與兩個新 kind 不需登記。spec 對 `voluntary` 的寫法夠實作者照做,無。

**固定席**
- `Systems/design-loop` 的 ★INVARIANT★(處置閘第五步,審材必須是 .md 計劃、有 [SN] 時任一條款定義 [綁定測試:有]):不影響。規則密集走的完整設計審審的就是 .md 計劃,spec 沒動第五步,而且規則密集的計劃本來就有綁測試的條款。
- 同節點 KEY 行「風險低計劃不會進處置閘」會多一個例外,已列在 F4。

**範圍 3 與 `高風險測試證據加嚴_計劃` d9、d10、RETIRE-IF**
- d10 的 RETIRE-IF 看 AI 簽占比。spec 讓 `gov --stats` 的人簽/AI 簽只數必簽,自願簽另列。判法合理。
- 只剩 F1 一個衝突:該計劃的 [S6] 與其綁定測試,是 spec 〈既有刻意決定〉漏掉的那一筆。

**第 1 輪處置清單與鏡像核對**
- 鏡像核對補的 5 處(實務隱患自願簽那行、範圍清單第 3 項、落點規格閘那條、另兩份空殼補法、範圍 1 大小寫措辭)已核對,內容與程式對得上。
- 同步類問題只修到一部分,殘缺見 F3 與 F4。

最嚴重 severity 是 major,blocking 共 2 條(F1、F2)。
