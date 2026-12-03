severity: major

我讀了快照與存量程式,沒有重跑 `-k choice` 這類測試,所以下面的「會紅」都是照程式與測試的寫法推的。可以確認沒有問題的有兩項。壞法身分 `_choice_identity` 只由編輯清單算出,`_choice_pick_iter` 多帶 `node_s`、`node_e`、`node_old` 不會改身分、指紋與帳上沿用存活的比對。判讀檔的 `judgment_sha`、`deps_sha` 只算判讀檔內容、條款原文與測試所在檔,判讀材料多一行不會連帶讓判讀變成「待複核」。

## K1 計劃說的「推送前存活提示」沒有 `_choice_why_line` 呼叫端,推送閘找不到可接的位置
severity: major
blocking: 是

失敗場景:`_choice_why_line` 現存呼叫端是三處,但不是計劃列的三處。
- `choice-points`:經 `_choice_points_lines`。
- choice-kill 判存活。
- choice-kill 依覆蓋判存活。

推送閘的存活示例走 `_choice_push_show`,每例只印一行 `檔:行  列號 [宣告] 尾巴`,完全不印「為什麼行為不同」。choice-kill 結尾的「存活與分類」清單(`_choice_kill_survivor_list`)也是另一條印法。所以 S2、S7 說的「存活提示多印一行」,範圍 1 與範圍 3 在推送閘與這份清單上都沒有承接點。照字面實作會做出下面三種結果之一:
- 推送閘完全沒有類別提示與觀測行。
- 實作者去找一個不存在的呼叫端。
- 各自在 `_choice_push_show` 的 `extra` 尾巴或清單裡硬塞,版面不一致。

建議改法:列出真正會印這行的四處(`choice-points`、choice-kill 兩個存活分支、推送閘示例、「存活與分類」清單),每處寫明印在哪、縮排幾格、示例上限 `_CHOICE_PUSH_SHOW` 之外怎麼辦。另外,推送閘與這份清單目前都沒有 `infect` 事件的讀取路徑。`_choice_ledger_aux` 只收 `reach/invalid/cov-audit/layer` 四種 kind,要讀 `infect` 得擴它,計劃沒提。

引句:「`_choice_why_line` 改收 `(why, category, mutant)`,三個呼叫端(推送前存活提示、choice-points、choice-kill 交出存活)跟著改」

file: `scripts/lumos:80615`、`scripts/lumos:81895`、`scripts/lumos:82052`、`scripts/lumos:83573`

## K2 新增一行會讓既有測試紅,計劃沒列要改哪些,「為什麼」欄為空時提示印在哪也沒定
severity: major
blocking: 是

失敗場景:
- `t_choice_survivor_why` 直接呼叫 `m._choice_why_line("相等與不相等對調")` 與 `m._choice_why_line(None)`,簽名多兩個必填參數就紅。
- 同一支測試用一個沒有 `node_old` 的假 mutant 呼叫 `_choice_points_lines`,斷言每種狀態印出的行數是 `[2,2,1,1]`。ROR 存活多一行提示後變成 `[3,3,1,1]`。
- 測試輔助函式 `_cks_after` 只跳過「恰好一行」`為什麼行為不同` 再找「範圍項:」那行,有 10 處引用。「怎麼殺掉它:」與「觀測:」插進去後範圍項位置全移,`t_choice_kill_scope_hint` 這一族會紅。
- 提示依類別印、不依為什麼欄的內容。為什麼欄是空、`—`、`(無)` 時 `_choice_why_line` 現在回空字串,「在為什麼那一行底下」沒有可以掛的行,提示要不要印、印在哪都沒定。

建議改法:
- 簽名改成新增選用參數,並把一參數呼叫保持原輸出。
- 寫明兩行與範圍項的先後。例如「為什麼」→「怎麼殺掉它」→「觀測」→「範圍項」,並同步改 `_cks_after`。
- 驗收條款補一條「為什麼欄為空時提示的位置」。
- 把要改的既有測試列進〈範圍〉,免得推送前才發現。

引句:「在「為什麼行為不同」那一行底下多印「怎麼殺掉它:…」,ROR 帶整數常數時接建議邊界值」

file: `scripts/test_lumos.py:151548`、`scripts/test_lumos.py:151553`、`scripts/test_lumos.py:156220`

## K3 `_choice_why_line(why, category, mutant)` 沒有類別提示表的來源參數
severity: major
blocking: 是

失敗場景:`tiers` 是從 `tables["tiers"]` 一路當參數傳進 `_choice_pick`。新的簽名只有 `(why, category, mutant)`,沒有 `hints` 或 `tables`。呼叫端 `_choice_points_lines(x, status, reach, scope)` 與 choice-kill 的結果收集物件也都沒有 `tables`。實作只剩兩條路,各有問題:
- 每個存活行呼叫一次 `_choice_tables()`。這會重讀整份型錄並重跑規則包自檢,存活多時變慢。
- 用模組層全域快取。測試裡用合成型錄(如 `_sit_catalog`、`_CB2_SYN_CAT`)與抽換 `kp.CHOICE_TIERS` 的情境會吃到真型錄的提示,而且 `t_choice_survivor_why` 那種不經 `tables` 的呼叫拿不到提示。

建議改法:寫明 `hints` 怎麼傳到這三個印行處。例如 `_choice_points_lines` 與 choice-kill 的收集物件新增 `hints` 參數,由已讀好的 `tables["hints"]` 帶入,缺鍵時整行不印。

引句:「`choice_tables` 輸出多一個 `hints`。」

file: `scripts/lumos:80600`、`scripts/lumos:79638`、`scripts/lumos:80453`

## K4 收尾鉤子在中斷與時限到時根本不會被呼叫,S9 的「全記 unobserved」沒有執行者;多平台時「存活已判定」也不成立
severity: major
blocking: 是

失敗場景:
- `_KillHalt` 在 `cmd_guard_kill` 裡由 `hk.between()` 拋出,被包住整個 `for plat in groups` 的 `try/except _KillHalt: pass` 接住。拋出時直接跳出 `with _isolated_worktree`,在配方迴圈之後的程式碼(也就是 `prep.after`)不會跑,後面其他平台組也不會跑。
- 計劃要求「這一組在迴圈裡收到 `_KillHalt`、總時限到……就不觀測、這組的可觀測存活全記 `unobserved`」。呼叫鉤子的地方根本走不到。
- 另外 `choice-kill` 對被中斷或時限到的壞法的既有做法是「不記」(`_ChoiceKillRun.run` 的 docstring 與 `halted` 判斷)。S9 要寫的事件又與這個慣例相反,等於替沒判完的壞法寫 `infect` 事件。
- 多平台時,一個行的存活要所有平台的列到齊才判得出(`finish`)。平台組 A 的鉤子呼叫時,B 組還沒跑。A 組那條在 A 的列是 `survived`,但可能在 B 被殺掉。
- 照計劃「鉤子只收這一組已交出 survived 列的壞法」,會為最後被殺掉的行寫 `infect` 事件。計劃同時說「存活要在鉤子呼叫前已判定」,與此自相矛盾。這個事件的 `new_sha`、`tests_sha`「同存活那一筆」也還不存在。
- 其他路徑還有:`--reach-only` 的 `prep_only` 在 `prep.run` 後 `continue`,所以鉤子放在迴圈後面時剛好不會跑(靠 `continue` 的巧合,計劃沒寫);`break`(還原失敗)是少數會落到迴圈後面的路徑。

建議改法:
- 寫明鉤子只對單平台的存活行觀測,或延到 `choice-kill` 判完全部壞法、所有平台齊了之後由 `_ChoiceKillRun` 呼叫。
- 把「中斷、時限到」改成「不寫任何 `infect` 事件」,與既有「不記」一致。
- S9 只保留「還原失敗」與 `unsure` 兩種。

引句:「這一組在迴圈裡收到 `_KillHalt`、總時限到、或還原失敗而提早結束(樹髒),或 `mctx.mstate["unsure"]` 非空,就不觀測、這組的可觀測存活全記 `unobserved`(原因照實寫)。」

file: `scripts/lumos:29195`、`scripts/lumos:29327`、`scripts/lumos:82079`

## K5 可觀測判定要看運算元,但壞法 dict 只新增起訖與原文,沒有運算元
severity: minor
blocking: 否

失敗場景:`_CHOICE_ATOMIC_RE` 與「運算元含呼叫」要逐個運算元判。節點的運算元在 `_choice_pick_iter` 裡是 `n["mv"]["A"]`、`["B"]`,不在交出的 dict 裡。計劃只給 `node_s`、`node_e`、`node_old`,又說「不重掃」。實作只能用正則從 `node_old` 字串拆運算元。`a > b && c` 或帶括號、字串裡含運算子的情況可能拆錯,把有呼叫的判成可觀測。UOI(`!$X`)與 NUL 的「運算元」沒定義。

建議改法:`_choice_pick_iter` 直接帶 `operands`(`mv` 的 A、B 原文與 UOI、NUL 的單運算元),可觀測判定只看它。

引句:「`_choice_pick_iter` 交出的壞法 dict 新增 `node_s`、`node_e`(被換掉的那個運算式在檔案裡的起訖位元組)與 `node_old`(原運算式文字);觀測式與建議邊界值都從這三欄取,不重掃。」

file: `scripts/lumos:80305`、`scripts/lumos:80086`

## K6 `infect` 欄位的型別沒定,型別一錯整筆 run 事件在 gov 讀側被丟掉;RETIRE-IF 要看的比例沒有統計輸出
severity: minor
blocking: 否

失敗場景:
- `_gov_event_types_ok` 對 `_GOV_FIELD_TYPES` 已登記欄位型別不符時,整行事件被跳過。已登記的 `cov_secs` 是 `int` 且寫入端用 `math.ceil`。計劃只說「登記進 `_GOV_FIELD_TYPES`」,沒定 `infect_secs` 的型別。若寫成浮點秒而登記 `int`,載有 `judged`、`merged` 等欄位的整筆 run 事件在 `gov --stats` 與讀帳處都被當成不存在。
- `gov --stats` 的選擇點段只認既有 kind(`_gov_choice_counts` 對 `infect` 這種新 kind 直接略過),計劃也沒有一條範圍要它印 `infect` 四種結果的比例與 `unobserved` 原因分佈。REVISIT:2027-03-15 與 RETIRE-IF(`unobserved` 超過三成)到期時沒有工具可讀。「gov 統計欄位白名單」只是讓欄位進 `ck` 字典,沒有消費者。

建議改法:寫明 `infect_secs` 用 `math.ceil` 的 int,`infect_tests` 是 list,並在驗收條款補一條「帶 `infect` 欄位的帳行 `gov --stats` 仍讀得到」。再補一條範圍,在選擇點段加 `infect` 四種結果計數,或把 RETIRE-IF 改成讀帳事件的明確指令。

引句:「欄位登記進 `_GOV_FIELD_TYPES` 與 gov 統計欄位白名單。」

file: `scripts/lumos:19095`、`scripts/lumos:19153`、`scripts/lumos:18574`

臨時目錄已用派工詞給的那一行刪除。

最嚴重 severity:major;blocking 共 4 條
