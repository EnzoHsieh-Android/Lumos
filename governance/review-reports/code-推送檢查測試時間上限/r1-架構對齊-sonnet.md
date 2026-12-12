severity: minor

整份 diff 照既有做法加了一列個別時間上限,沒有另起機制,也沒有跨層。有兩處寫法跟鄰居有出入,結構沒問題。

**1. 分層與依賴方向:對齊。**
- 新增的 `"t_codeloop_guard_prepush": 360` 加在 `TIMEOUT_OVERRIDE` 表末尾。
- 它沿用了前面幾列的格式:上一列的行尾逗號改接新列,新列的說明註解放在該列之前。這跟 `t_prepush_feature_branch_mixed_with_main`、`t_suite_strips_git_env_from_hook_invocation` 那兩列一樣。
- 這支測試在 `scripts/test_lumos.py:30827`,表在 `scripts/test_lumos.py:50354` 起,全域上限不動。
- 簽章帳本(`docs/.governance-log.jsonl`)與基準檔(`governance/anchor-baseline.json`)的更新,跟前兩次加列時的寫法相同。
- 新 PITFALL 寫進 `測試執行器.md`(測試執行器的家),跟上面同族的 PITFALL 同處。
- `lumos test-durations refresh` 確實存在(`scripts/lumos:80102`),PITFALL 的修法指得到。

**2. 命名與錯誤處理:大致對齊,有兩處不一致。**
- 註解寫法對齊:每一列都先寫量測值,再寫哪一份 CI 被砍,最後寫本機交替量的結果。
- PITFALL 的欄位也齊:`[出處:]`、`[根因:]`、`[修法:]`、`[repro:]`。三選一的證據欄用 `[repro:]`,跟同檔 `t_situation_rule_interrupt` 那條一樣。
- 不一致一:新 PITFALL 的 `[根因:]` 寫「也沒有守衛提醒」,這是承認有風險,卻沒有在同一輪另立 REVISIT 回頭條件。專案 CLAUDE.md 鐵則 4 要求把這類話搬成獨立一行。鄰居的做法是把回頭條件另寫成 `REVISIT:` 行,例如 `測試執行器.md` 的 `REVISIT:2027-03-07 ...`。這份 diff 的 REVISIT 只放在 `contract-diff.md`,講的是壓縮測試耗時,不是補守衛。
- 不一致二:`contract-diff.md` 新增的 `REVISIT:2027-01-31` 是帶日期的寫法,格式對。但它綁的是一條測試的時間上限,屬於測試執行器的範圍。同族的前兩列(`t_prepush_feature_branch_mixed_with_main` 等)用的是 `[防回歸:...]`,沒有放 REVISIT,也沒有放進 contract-diff。這是放置位置跟鄰居不同。

**3. 第二種做法:沒有。**
- 放寬時間仍然只用 `TIMEOUT_OVERRIDE`。
- 回頭條件用的是既有的 `REVISIT:YYYY-MM-DD` 寫法。
- 寫入走既有的 `lumos set` 與簽章流程。

**發現一:PITFALL 承認「沒有守衛提醒」卻沒另立回頭條件**
引句:「根因:耗時表沒有那批測試,也沒有守衛提醒」
severity: minor
blocking: 否
對照:同檔 `docs/lumos-toolchain-knowledge/Systems/測試執行器.md` 的 `REVISIT:2027-03-07 重數 t_runner_suite_flags ...` 是獨立一行,承認風險的句子沒有留在根因欄裡。

**發現二:耗時上限的回頭條件放進 contract-diff 而不是測試執行器**
引句:「REVISIT:2027-01-31 把 t_contract_diff_ 開頭那批測試的合計耗時從約 11 分鐘壓到 5 分鐘內」
severity: minor
blocking: 否
對照:前兩次個別上限都沒另立 REVISIT,只用 PITFALL 的 `[防回歸:]`,見 `docs/lumos-toolchain-knowledge/Systems/測試執行器.md` 內 `整支掛鉤真跑好幾趟的測試` 那條。這次把回頭條件放進 contract-diff 的 REVISIT,擺放位置不同。內容本身有指向該表的列,可接受。

不對齊共 2 條,其中 major 0 條

最高等級:minor
