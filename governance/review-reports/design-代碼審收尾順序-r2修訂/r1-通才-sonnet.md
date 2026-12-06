severity: minor

審查範圍:2026-12-06 三段修訂(沒有遠端放行、`_FINISH_ORDER_BACK`、盲判逐格合併)及其與全文的銜接。內部交叉引用已逐一核對:做法 15、16、17、〈範圍 10 診斷結果〉、S18、REVISIT、`_kt_bj_carried_from` 與 `_CODELOOP_NO_REMOTE_NOTE` 的出處都在文內。程式現況用 `/Users/enzo/harness/lumos-finish-order-r2` 查證。

## F1 沒有遠端的出口,`_kt_bj_segments` 回 `([], None)` 分不出三種呼叫端
severity: minor
blocking: 否(實作者會自己補訊號,不會做出壞系統,但規格字面給不出來)

spec 段落:做法 15(`_kt_bj_segments` 看到同一個常數時印那句、回 `([], None)`;寫入模式與 `lumos situation-rule` 走到這個出口時 rc 2)。

引句:「給結果檔的寫入模式與 `lumos situation-rule`(`_situation_rule_segments`,第二個呼叫端)走到這個出口時 rc 2」

問題:`_kt_bj_segments` 對「頂端已在主線上」早就回 `([], None)`。三種呼叫端的處理卻不同:
- `--template` 要 rc 0,而且要印「這次沒有要盲判的段」。
- 寫入模式與 `situation-rule` 在沒有遠端時要 rc 2,並講「要帶 `--diff`」。
- 頂端已在主線上時照舊,不是 rc 2。

呼叫端從 `([], None)` 看不出是哪一種。照字面做,寫入模式會落到 `_kt_bj_validate` 報「對不上被推版本的任何一段」,正是 spec 說要避開的訊息。反過來用 `([], None)` 當訊號,又會把「頂端已在主線」誤判成 rc 2。spec 沒定義訊號,例如改回 `(None, None)` 讓呼叫端靠已印的原因判 rc 2,或另回一個旗標。

佐證:
- file: `scripts/lumos:80856-80874`。`tip_on_ml` 已經回 `[], None`。
- file: `scripts/lumos:80893-80895`。`segs is None` 才 `return 2`,`[]` 會往下走。
- file: `scripts/lumos:81712`。`_situation_rule_segments` 只拿到 `segs, rng`。

## F2 沒有遠端時 `code-loop pass` 的機械兩道也被一起放掉,spec 沒講
severity: minor
blocking: 否

spec 段落:範圍 1 第四條、做法 15。

引句:「`code-loop pass` 照它對「判不了」的現行處理」

問題:`_codeloop_pass_mech` 呼叫 `_codeloop_guard_verdict(keep_going=True, mech_only=True)`,不帶範圍,所以會走到新出口。新出口在表態與新增告警兩道之前就 `return`,這兩道在沒有遠端的 repo 裡 `pass` 時整個沒跑。

具體情境:
1. 小專案沒設遠端,`pass` 在沒跑機械檢查的狀況下記了通過。
2. 第一次推送時,掛鉤帶明確範圍,新增告警或表態才擋。
3. 修碼後留痕失效,要重審一輪。

這就是本計劃議題 3、4 要消掉的那種「做完才發現要重來」。

使用者裁定的是「`check` 放行」,沒有明講 `pass` 也不跑機械兩道。〈實務隱患〉守衛面逐形狀列表沒有這一格。至少要補一句:`pass` 在沒有遠端時不跑機械兩道,第一次推送才補;或讓 `mech_only` 繞過這個出口,仍從空樹算。

佐證:
- file: `scripts/lumos:77982`。`_codeloop_pass_mech` 呼叫 guard_verdict。
- file: `scripts/lumos:88259-88268`。`diff_range is None` 那段,`mb == head_sha` 的早退在 dispositions 與 lint-new 之前。

## F3 修訂沒有同步改到的舊句:`cmd_lint_waive` 的「第 ④–⑥ 步要重來」與手冊節尾
severity: minor
blocking: 否

spec 段落:範圍 2(`cmd_lint_waive` 那句)、做法 16(手冊節尾)。

引句:「放行檔不是簿記檔,表態或 pass 之後才放行,第 ④–⑥ 步要重來」

問題:修訂說「回哪一步」只剩常數那一條規則。但範圍 2 與 S5 對 lint-waive 仍寫舊的「第 ④–⑥ 步要重來」,而 hint(1) 印出的是常數的「回第 ② 步往下走」,兩句並存。

手冊節尾現況是:

引句:「過期規則不放寬:第 4 步之後又改了非簿記檔(第 1–3 步那種改動),第 4–6 步要重來;過期訊息會點名是哪幾支非簿記檔害的」

做法 16 說「節尾那句換成常數全文」,字面照做會連「過期規則不放寬」與「點名是哪幾支檔害的」那半句一起丟掉。這半句是舊否決比對的對外說明。spec 沒說要保留。要改成:節尾換掉的只是「回哪一步」那一半,不放寬與點名那半留著。

佐證:
- file: `skills/lumos-code-loop/SKILL.md:28`
- file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:71`

## F4 逐格合併讓目標分支失去對後備第一盲判重判的出路
severity: minor
blocking: 否(結果②是 spec 明寫的設計,只是回退比較表沒列這個代價)

spec 段落:範圍 4 修訂、做法 17 結果②。

引句:「對那格再寫第一盲判算「已有紀錄」不寫(每格每角色照舊只認第一筆,現在跨兩個分支也成立)」

問題:現況合回主線時,目標分支在那一段寫任何一票,整段就改用目標分支自己的票。後備的第一盲判判錯時,main 可以對該段重寫第一盲判。修訂後,後備有第一盲判的格,main 寫第一盲判一律是「已有紀錄」,整份都是這種格時 rc 2。要換票只能改程式讓段身分換掉,或拿掉 `carried_from` 重表態。

spec 的〈回退〉與〈天花板〉都沒有記這個能力損失,〈實務隱患〉盲判沿用那條只講了好處。

佐證:
- file: `scripts/lumos:80386-80402`。現行 `_kt_bj_read` 以 `not cells.get(seg)` 整段判斷。
- file: `scripts/lumos:80936-80941`。`skipped` 看合併後的格。

## 已讀,無 finding
- 〈用詞〉與 `_FINISH_ORDER_BACK` 本身:前後句與圈號、阿拉伯數字正規化可比對。
- 「只壓提交回第 ③ 步」成立,理由:回頭重讀的指紋用分岔點,不含提交編號。
- 引用的測試都在:`t_codeloop_govlog_with_docs`、`t_codeloop_check_local_range_matches_push`、`t_situation_rule_diff_flag`、`_sra_repo`。`t_codeloop_pass_requires_clean_mechanical` ⑤ 已經是簽出 `same-as-main`,不受影響。
- 抽樣 `_sit_repo` 與 `_make_high_tier_repo`:兩者都有本機 main 的功能分支,所以不會走到新出口。
- 推送閘與 CI:掛鉤與 CI 的 `code-loop check` 一律帶 `--diff`,所以新出口碰不到推送閘(`scripts/hooks/pre-push:666`、`.github/workflows/ci.yml:322`)。
- 完全沒有遠端的出口條件(`git remote` 空、起點為空樹,查詢失敗當有遠端):與 `_codeloop_pass_choice` 的先例方向相反但理由成立。

## 實務隱患逐類
- **守衛面:有+F2。** 推送閘不變;新出口只在不帶範圍、起點為空樹、沒有遠端時觸發。
- **效能:無。** 只在起點為空樹時多一次 `git remote`;逐格合併仍是對同一份帳多折一次。
- **資源:無。** 沒有新的程序或暫存。
- **回滾:有+F4。** 逐格合併回退後,目標分支寫的仲裁會變成沒對象,spec 的〈回退〉已寫。
- **舊帳相容:無。** 帳只追加;新欄位 `carried_from` 與 `material` 舊程式忽略。

## 固定席節點
- `Systems/pitfalls-code-loop`:不影響。「手動 check 不帶範圍時主線候選多加本機 main/master」的 WHY 沒被動到,新出口只在起點算成空樹時才觸發。
- `Systems/棧別提問表態閘`:合併規則改成逐格,節點裡「整段沒票才沿用」的 WHY 要改。做法 14 已列這條,不構成破壞。
- `Systems/每輪修補差異派工`:不影響。這份修訂沒有碰派工詞。

最嚴重 severity:minor;blocking 共 0 條。
