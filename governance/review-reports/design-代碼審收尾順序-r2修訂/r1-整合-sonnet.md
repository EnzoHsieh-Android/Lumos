severity: major

整合與知識同步鏡頭。我在臨時複本上照做法 15 的最小實作(沒有遠端時走放行出口)跑了相關測試。`t_codeloop_govlog_with_docs` 與 `t_codeloop_check_local_range_matches_push` ③b 如計劃所列翻紅。其餘跑過的 `t_situation_rule_diff_flag`、`t_codeloop_pass_requires_clean_mechanical`、`t_honest_unseen_step_edges`、`t_secev_s01_no_registration_unchanged` 與 `-k blind_judge`(171 條)都綠。計劃列的既有測試沒有漏。問題在知識筆記同步與條款覆蓋。

固定席節點逐條判:
- `Systems/pitfalls-code-loop` 與 `Systems/棧別提問表態閘` 管的行為會被改,F3、F4 的舊句會變成說謊。
- `Systems/每輪修補差異派工`:兩份手冊的〈收尾順序〉節歸它管。做法 16 改手冊第 5 條與節尾句,與它既有 WHY 的「八步短句逐條照抄 `_FINISH_ORDER`」不衝突,不影響。
- `Systems/代碼審修正關卡`、`Systems/筆記內容審`、`Systems/存量漂移守衛`、`Systems/bound-tests-gate`、`Systems/派工鏡頭`:這份修訂碰不到它們管的檔和合約,不影響。

### F1
severity: major
blocking: 是
spec 段落:做法 15 最後一段(`_kt_bj_segments` 的三種用法)。
問題:規格要求 `_kt_bj_segments` 走新出口時回 `([], None)`,又要求寫入模式與 `lumos situation-rule` 走到同一出口時 rc 2、不報「對不上任何一段」。「頂端已在主線上」那條既有出口也回同一組 `([], None)`。呼叫端從回傳值分不出兩種情況,照字面實作會撞牆。規格沒說用什麼訊號區分,例如哨兵值或另回一個旗標。`_situation_rule_segments` 只轉傳 `segs`,連呼叫端都拿不到原因句。
引句:「`_kt_bj_segments` 看到同一個常數時印那句、回 `([], None)`,其他「範圍是 None」的形狀照舊」
佐證:`scripts/lumos:80856-80873` 的 `tip_on_ml` 分支回 `[], None`;`scripts/lumos:81704-81716` 的 `_situation_rule_segments` 只回 `segs`。

### F2
severity: major
blocking: 是
spec 段落:做法 15 與〈條款〉S21–S23。
問題:做法 15 指定了三個新行為,條款表一條都沒有綁測試。這三個行為是寫入模式 rc 2、`situation-rule` rc 2、`code-loop pass` 在沒有遠端時照「判不了」處理。S23 只守 `--template`。`t_codeloop_govlog_with_docs` 恰好守「沒有遠端的 main 上 pass 寫 passed 帳」,計劃卻選擇改夾具加遠端,不驗新出口。結果是 `pass` 走新出口時能不能寫 passed 帳完全無守衛。實測:出口接上後該測試的 `kind=passed` 斷言翻紅,只剩 fail-open 那筆帳。
引句:「不改驗新出口,改了就失去它守的事」
佐證:`scripts/lumos:77982` 的 `_codeloop_pass_mech` 在非擋下時 return True。我的複本實測 `t_codeloop_govlog_with_docs` 紅,原因是第一筆 `code-loop` 事件變成 fail-open。

### F3
severity: major
blocking: 是
spec 段落:做法 14 修訂補充、做法 17。
問題:做法 17 讓兩條既有筆記說謊,做法 14 只點名其中一條「講目標分支整段沒票才沿用的 WHY」。
- `Systems/棧別提問表態閘.md` 第 95 行的合約候選 WHY 寫「盲判沿用只在目標分支整段沒票」,綁 `t_blind_judge_follows_carried_branch`。
- 同篇第 96 行寫「寫入盲判照舊只看目標分支自己的格」。
- `Verification/代碼審收尾順序首輪自我變異.md` 第 17 行寫「後備票只補目標分支整段沒票的段」。
- 卷證 `governance/review-reports/design-代碼審收尾順序/contract-candidates.md` 第 4 條也是同一句。第 95 行還把「放寬就讓沒判過的材料沿用別人的票」當理由,逐格合併正好放寬了這一條,卻沒有任何地方重新裁決這個合約候選。
引句:「[[Systems/棧別提問表態閘]] 講「目標分支整段沒票才沿用」的 WHY 改成逐格(做法 17)」
佐證:`docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:95-96`、`docs/lumos-toolchain-knowledge/Verification/代碼審收尾順序首輪自我變異.md:17`。

### F4
severity: minor
blocking: 否
spec 段落:做法 14 的 lands_in 同步。
問題:`Systems/pitfalls-code-loop.md` 有三處舊句會被「沒有遠端時放行」改成不完全對,計劃沒點名。
- 第 112 行 WHY 寫「都沒有當首推」。
- 第 120、121 行兩條 PITFALL 的根因寫「遠端沒有主線時起點是空樹」「合成 repo 沒有遠端主線,起點變空樹」。
修訂後,完全沒有遠端的合成 repo 不再走空樹,而是 fail-open、tier unknown。這兩條 PITFALL 的修法「加遠端」仍然有效,但根因句不準了。
引句:「lands_in 八篇各補一條 WHY 或改既有句」
佐證:`docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:112,120-121`。

### F5
severity: minor
blocking: 否
spec 段落:做法 16 的手冊同步。
問題:兩份手冊現有節尾句不一樣。SKILL 版是「過期規則不放寬:第 4 步之後又改了非簿記檔(第 1–3 步那種改動),第 4–6 步要重來;過期訊息會點名是哪幾支非簿記檔害的」,並帶連結。06 版是另一句。「節尾那句換成常數全文」沒說原本的「過期規則不放寬」與「過期訊息會點名」是否保留,照字面換掉會讓這兩句脫離手冊。`t_finish_order_docs_match` 只比對編號清單,不會發現。
引句:「節尾那句換成常數全文、圈號 ①–⑧ 換成 1–8」
佐證:`skills/lumos-code-loop/SKILL.md:24-28` 與 `skills/lumos-project-notes/commands/06-代碼審與推送.md:67-71`。

### F6
severity: minor
blocking: 否
spec 段落:〈回退〉第 ③ 項。
問題:回退說「帳只追加,不用刪」。還原整段替換後,目標分支先前對「後備第一盲判」寫的仲裁會留在帳裡。目標分支重寫第一盲判時,這筆舊仲裁會被配到新票上。這正是做法 17 不選方案 ②③ 所指的錯配,回退段沒提,也沒要求在還原時把這類仲裁標成作廢。
引句:「修訂後在目標分支寫進帳的仲裁(第一盲判在後備的那種)還原後不算數,check 會要目標分支重判第一盲判」
佐證:`scripts/lumos:80386-80405` 的 `_kt_bj_read` 現行讀法,與做法 17 的「不選」理由。

### F7
severity: minor
blocking: 否
spec 段落:使用者裁定「直接放行」的範圍(議題進度、決策 d1、做法 15)。
問題:議題「改回放行」選項的字面是「沒有遠端時本機 check 放行」。計劃只放行「預設起點算成空樹」那一種,沒有遠端但在功能分支且本機有 main 的形狀照舊判(S22)。計劃同時把放行擴到盲判樣板、寫入模式、`situation-rule` 與 `code-loop pass`,而 d1 決策正文只寫 `code-loop check`。縮小和擴大都有寫理由,但使用者原話沒有涵蓋,裁定紀錄也沒標明這是計劃自己的解讀。
引句:「使用者 2026-12-06 裁定,原話「直接放行」」
佐證:`docs/lumos-toolchain-knowledge/Issues/無遠端repo本機check從空樹算.md` 的〈什麼條件算修好〉。

三篇議題的「什麼條件算修好」:
- 議題 1:需要決策紀錄、兩個案例、兩份手冊同步。d1、S21、S22 與手冊同步句已覆蓋,但 F2 的三個行為缺條款。
- 議題 2:需要手冊與常數同步,外加一個斷言檢查這句寫的是哪一步。S24 與 `t_finish_order_back_to_reread` 覆蓋。
- 議題 3:需要寫入與樣板同一份格,以及兩個會翻紅的案例。S25、S26 覆蓋。

實務隱患鏡頭:
- 守衛面:F2 的三個行為無守衛。出口只在 `docs/` 存在時留 fail-open 帳(`_gate_event` 沒有 `docs/` 就回 None)。沒有 `docs/` 的無遠端 repo 放行無痕,RETIRE-IF 的計數數不到。
- 回滾:見 F6。
- 舊帳相容:無,理由是 fail-open 帳是新增事件、不改既有欄位,逐格合併只讀既有的盲判帳格式。

最嚴重 severity: major,blocking 共 3 條(F1、F2、F3)。
