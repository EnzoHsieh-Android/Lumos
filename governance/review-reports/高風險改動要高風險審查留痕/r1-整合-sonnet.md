severity: major

我逐節讀完 spec,並對照了 `scripts/lumos`、`scripts/test_lumos.py`、`.github/workflows/ci.yml`、`scripts/hooks/pre-push`、技能頁與兩篇相關筆記。r1-intake 的 P1 到 P7 我覆核過,沒有推翻。治理帳事件沒有欄位白名單或格式守衛,多一個 `anchor_tier` 欄位不會讓守衛翻紅。`gov --stats` 的 `_STATS_NODE_SEMANTICS` 與 `loop list` 的關門判定只讀 `nodes`,不受影響。

1. 擋下訊息要印的「開 high 迴圈的指令」,照 spec 指定的寫法抄,照做會被拒絕。
   - spec 段落:做法第 2 點第三個子項,對應 S1。
   - 引句:「指令寫法參照 `_codeloop_pass_rows` 找不到帳列時印的那一條」
   - 問題:被抄的那條指令用的是同一個迴圈編號。錯配的迴圈已經有帳列,定錨是 standard 或 light,而定錨第一筆定下就不能換。
   - 照著把同一編號用 `--tier high` 再呼叫 `loop next`,會被擋下,訊息是「要換請開新的審查編號」。使用者按訊息操作會卡在死路。
   - 只有「新編號」才解得開,spec 沒寫這一點。
   - file: `scripts/lumos:80438` 的 `_codeloop_pass_rows` 找不到帳列時印 `lumos loop next {_rf_qloop(loop)} --tier <分級> ...`,是同編號。
   - file: `scripts/lumos:26690-26693` 的 `loop next` 在 `tier != anchor` 時印「擋下…分級第一筆定下就不能中途換」並回 rc2。
   - file: `scripts/lumos:80447-80452` 的輕量棘輪擋下用的是 `{loop}-std` 這種新編號。可見現成的作法本來就是換新編號。
   - 相關衝突:輕量迴圈抓到 major 的擋下訊息,會叫人開 `-std --tier standard`。在 high 改動上,照做之後馬上被 S12 的新擋下拒絕,spec 沒講兩個擋下的先後與訊息怎麼協調。
severity: major
   - blocking: 是,照字面實作會印出照做必失敗的指令,使用者拿不到出路。

2. S12 的「記通過當下就擋」沒有綁生效日與環境變數,跟回退節矛盾。
   - spec 段落:做法第 3 點、第 4 點,以及〈回退〉。
   - 引句:「最快:把生效日的環境變數設成遠期日期,新規則立刻不生效,不用改程式。」
   - 問題:做法第 4 點的比對對象是「通過紀錄的 `ts`」,只談推送閘認紀錄那三處。第 3 點的 `code-loop pass` 拒絕沒有說要不要看生效日,S12 與預期值表也沒有日期條件。
   - 照字面實作會做成無條件拒絕。這樣一來:
     - 回退的環境變數對 pass 完全沒用,spec 宣稱的「立刻不生效」不成立。
     - 測試總檔把環境變數預設到遠期之後,既有跑 `code-loop pass` 的測試對 high 範圍仍會被拒絕,「既有測試停在生效前語意」做不到。
   - 另一種實作是在 pass 也套生效日,但 spec 沒給 `ts` 要取哪個值。pass 當下的 `ts` 是 HEAD 提交時間,這點也沒寫。
   - file: `scripts/lumos:92870-92871` 的 pass 分支用 `_codeloop_git_ts(repo_root)`,也就是 HEAD 的 `%cI`。
severity: major
   - blocking: 是,字面實作會讓回退與測試隔離兩個承諾失效。

3. 最快的回退路徑到不了真正的後盾,也就是主線 CI。
   - spec 段落:〈回退〉,以及〈實務隱患〉第三點。
   - 引句:「主線合併之後 CI 會對合併提交再判一次;合進來那一側的紀錄如果寫於生效日前後交界」
   - 問題:回退靠的是 `LUMOS_CODELOOP_TIER_MATCH_SINCE`,它是本機的環境變數。
   - CI 的 `code-loop gate` 步驟自己列環境變數,只有 `LUMOS_SKIP_BOUND_TESTS`、`BEFORE`、`SHA`、`BRANCH`,拿不到本機設定。
   - 新規則上線後若出現誤擋,本機設遠期可以推,推到 main 之後 CI 仍用常數日期判,照樣紅。要真的退,得改 workflow 或常數,也就是提交,不是「不用改程式」。
   - 消費專案的 CI 也一樣不吃使用者本機的環境變數。
   - spec 判斷是否回退的訊號,只寫了「已用 high 迴圈審過卻被擋」,沒涵蓋這條 CI 路徑。
   - file: `.github/workflows/ci.yml:308-331`。
severity: major
   - blocking: 是,spec 承諾的最快回退在主線 CI 不成立,真出事時會多一輪紅燈才發現。

4. spec 列的改動會讓既有測試翻紅,而且沒有明說 `anchor_tier` 沒值時寫不寫。
   - spec 段落:做法第 1 點,以及〈實務隱患〉的測試總檔簽核。
   - 引句:「治理帳事件除了既有的 nodes 再多一個 `anchor_tier` 欄位」
   - 問題:有兩個既有測試會被牽連,spec 沒列出。
     - 第一個測 `_codeloop_gov_log(..., loop="L")` 寫出的位元組,必須等於寫死九個鍵的事件加換行。`anchor_tier` 若無條件寫入就會紅。這牽涉沒有審查帳時 `anchor_tier` 該省略還是寫 null,spec 沒定。
     - 第二個把 `_codeloop_pass_mech` 換成回傳布林的 lambda,並用 `ok, _node = m._codeloop_pass_gate(...)` 兩元組解包。spec 要改這兩支的回傳形狀,這兩處會斷。
   - file: `scripts/test_lumos.py:170962-170968`。
   - file: `scripts/test_lumos.py:158702-158711`。
severity: minor
   - blocking: 否,紅燈會在本機立刻看到,不會做出壞系統,只是漏列影響範圍。

5. 生效日的常數值、格式與先例引用不準。
   - spec 段落:做法第 4 點,以及〈依據來源〉第三列。
   - 引句:「寫法照處置閘資安席那條既有的生效日(`_SECURITY_SEAT_SINCE`:帶時區、用 `_loop_ts_key` 比)」
   - 問題:
     - spec 沒給新常數的日期。既有先例的規則是「設隔日不設當日」,因為合入當天白天用舊碼寫的帳切不開。
     - spec 沒說環境變數接受純日期還是帶時區字串。
     - 〈依據來源〉把「環境變數覆寫加測試總開關」記在 `_SECURITY_SEAT_SINCE` 名下,但它沒有環境變數,也沒有測試總開關。
     - 真正有這套寫法的是 `_FINDING_SEAT_SINCE`,在 `_finding_seat_since_key` 接受純日期。
     - 該先例另有守衛測試,比對技能頁寫的「目前 YYYY-MM-DD」是否等於常數。spec 沒說新常數要不要比照。
   - file: `scripts/lumos:16947`、`scripts/lumos:21218-21229`、`scripts/test_lumos.py:159-163`、`scripts/test_lumos.py:12374`。
severity: minor
   - blocking: 否,是文件精度問題,實作者看得到先例。

6. 對另一篇計劃的否決理由有一半不是出自那篇的否決欄。
   - spec 段落:做法第 5 點,以及 S14。
   - 引句:「同一篇也否決過「記通過時才算分級」,理由是要多算一次」
   - 問題,我開了那篇對照:
     - d1 的不選是「只在 tier=high 要求 `--loop`」,理由「pass 不算 tier,要多一次分級計算」。這是另一件事,不是「pass 時比對分級」。
     - 否決的是「`code-loop check` 讀判定」,理由「合併與新分支路徑已很複雜,且 CI 跟著變」。spec 說「推送檢查去讀審查判定」,大致對得上。
     - 「消費專案審查帳不進版控、本機與 CI 判得不同」不在否決欄,出自〈相容〉段。
     - 同一份計劃有四條 2026-12-15 到期的回頭條件。其中「判斷 `check` 要不要也讀 `nodes`」,這份計劃的做法等於回答了。spec 只收掉一行,另一行的處理沒講。
   - spec 把 d1 的「valid:true」決策當作可以直接引用,卻沒說要不要用 `decision-add` 補記這次是補充還是翻案。
   - file: `docs/lumos-toolchain-knowledge/Projects/留痕驗過審查_計劃.md:43-51`、`:119`。
severity: minor
   - blocking: 否,不影響程式行為,但交接者會抄錯理由。

7. S14 說要同步「三處文件」,沒有點名是哪三處。
   - spec 段落:S14。
   - 引句:「指令參考、代碼審技能與指令頁裡講通過紀錄的段落應同步」
   - 我找到的對應位置是:
     - 指令參考:`skills/lumos-project-notes/reference.md:81`,「code-loop 收斂留痕」那列。
     - 代碼審技能:`skills/lumos-code-loop/SKILL.md:13`、`:63`、`:96` 三處都講留痕與 `loop next --tier`。
     - 指令頁:`skills/lumos-project-notes/commands/06-代碼審與推送.md:8-9`。
   - 「指令參考」也可能被讀成 `skills/lumos-code-loop/reference.md`,因為兩份都叫 reference.md。
   - 落點節點 `Systems/pitfalls-code-loop` 有兩條 WHY 在講 pass 寫入前驗證與兩道預檢(約第 81 行與第 89 行),S14 沒列,但 `lands_in` 有寫。
   - `Systems/規格閘.md`、`CHANGELOG.md` 與 `docs/methodology/圖譜即合約.md` 也講到通過紀錄,我沒逐一判斷是否要改。
   - 其他:`lands_in` 的 `Systems/pitfalls-code-loop` 存在,`[[Projects/人工指定高風險路徑_計劃]]` 存在,交叉引用都對得上。
severity: minor
   - blocking: 否,文件精度。

8. 新舊版工具混用時,上線後舊版工具寫的通過紀錄會被擋,訊息卻指向錯的補救。
   - spec 段落:做法第 2 點第三個子項,對應 S8。
   - 引句:「通過紀錄帶迴圈編號但沒有定錨分級、或定錨分級不是 high:不算數。」
   - 情境:某台機器的 lumos 是安裝版、沒更新。它在生效日之後寫的通過紀錄,`nodes` 有迴圈編號,但沒有 `anchor_tier`,提交時間也晚於生效日。
   - 結果:新版 CI 會依 S8 擋下,說「這個迴圈沒有分級可對」。這種擋下的補救是「更新工具後重記一次」,spec 沒給這一句。
   - 反向,新版寫的紀錄給舊版讀,多出的欄位沒有影響,〈回退〉那句成立。
   - file: `scripts/lumos:80247-80250` 的 `_codeloop_mark_from_event` 現況只取 `kind`、`head_sha`、`detail`、`ts`,舊版不會讀新欄位。
severity: minor
   - blocking: 否,不會做錯判定,只是訊息會誤導。

9. 合併那一側的查找只回第一筆有效紀錄,分級比對放在查找之後。
   - spec 段落:做法第 2 點第一段,對應 S11。
   - 引句:「`_codeloop_guard_verdict` 認紀錄的三個地方都呼叫它:同一版的紀錄、追尾豁免、合併提交認合進來那一側的紀錄」
   - 問題:`_codeloop_merge_side_record` 從候選事件由新到舊找,遇到第一筆「有效」就回傳。spec 把分級比對放在 `_codeloop_merge_side_pass` 的結果上,不是在查找之內。
   - 如果同一側有兩筆都有效的紀錄,例如中間只多簿記提交,而較新的一筆是低定錨,先回傳的那筆被分級比對否決。較舊、定錨為 high 的那筆根本沒被看到,會產生不該有的擋下。
   - 本機讀紀錄的 `_codeloop_read_from_ledger` 也只取同分支「最後一筆」,有相同形狀。
   - 這個順序在實務上少見,所以我標 minor。
   - file: `scripts/lumos:82617-82632`、`scripts/lumos:80208-80214`。
severity: minor
   - blocking: 否。

## 實務隱患鏡頭

- **守衛面**:判錯方向有兩條。該擋沒擋,這份設計補;不該擋卻擋,見 finding 1、2、3。還有一條 spec 承認而我覆核屬實的邊界:消費專案審查帳不進版控時,在新工作樹或 CI 上沒有帳,所以沒帶迴圈編號的紀錄放行。
- **資料與相容**:治理帳多一個欄位無害,舊版工具不讀它。本機紀錄檔只有 `governance/code-loop/<branch>.json` 一個讀者,不會在別處被嚴格比對。舊版寫、新版讀的情況見 finding 8。
- **別的會談正在跑的迴圈**:生效日用「被記通過的提交的提交時間」判。把提交壓成一個或 rebase 之後,提交時間會變成新的,而這正是 `CLAUDE.md` 規定推送前要做的事。
  - 上線前就以 standard 開的迴圈,只要在生效日之後重壓提交再記通過,就落在新規則下。
  - spec 說「上線當週才有這種紀錄,之後自然消失」,但那個保護只對「已記、尚未重壓」的紀錄成立,對進行中的迴圈不成立。
  - 擋下訊息要能指向「換新編號重審」,這又回到 finding 1。
- **金流、對外送出、不可逆**:無。spec 已排除,我也沒找到相反證據。這份只多寫帳本欄位,`git revert` 可回到修改前。

最嚴重是 finding 1 的指令死路,以及 finding 2 與 3 的回退承諾不成立;blocking 共 3 條(finding 1、2、3)。
