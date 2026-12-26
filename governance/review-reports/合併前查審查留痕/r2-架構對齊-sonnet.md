severity: minor

**四問**

**1. 分層與依賴方向:大致對齊,一處沒寫清楚(F2)。**
- `ci-range` 是扁平、唯讀、不寫帳的指令,跟 `cmd_push_range`(`scripts/lumos:96674`)同型。
- 步驟用 `$GITHUB_OUTPUT` 交值,跟 `.github/workflows/ci.yml:87-101` 的 `id: suite` 那步同型。
- 事件字串走 `env:`,跟 gates 各步同型(`ci.yml:238-316`)。
- 嚴格旗標的出口走 `_CodeloopKg`,沒有另立清單。
- `_merge_side_caught_up`(`scripts/lumos:103858`)改回三個值,跟 `_codeloop_record_valid_ex`(`:104050`)同形狀。
- 健檢範本照 `_DRIFT_CI_STEP`(`:87711`)的做法:常數範本、說明寫成 YAML 註解、測試比對跟 `ci.yml` 逐字相同。

**2. 命名與錯誤處理:大致對齊,一處漏登記(F1)。**
- `ci-range` 的命名對應 `push-range`。
- `--repo`、`--branch`、`--sha` 沿用既有旗標名,`--strict` 在 `doctor`、`lint` 已有同名同方向的用法。
- 缺參數回 2,跟 `cmd_push_range` 一致;擋下回 1。
- 記帳沿用「一次擋下一筆」。
- `not_judged` 這種「不指某一道閘」的擋下種類,有 `ledger` 當先例(`:116159` 起的表)。

**3. 第二種做法:沒有。**
- 合併提交的判定沿用 `_merge_side_parents`、`_git_is_shallow`、`_merge_side_caught_up`。
- 候選紀錄是從 `_codeloop_merge_side_record` 抽出共用,沒有另寫一套。
- `ci-range` 不重用 `_push_range_start` 是刻意的:計劃要跟推主線那趟同一套參數,沒有自創第二套起點算法。

**4. 落點:合理,不需要另開一篇。**
- `bound-tests-gate` 管 CI 閘順序與範圍判定。
- `pitfalls-code-loop` 放合併側認定與推送檢查。
- `存量漂移守衛` 的 `about_code` 含 `ci.yml`,`push-range` 的說明也在那篇。
- `筆記內容閘` 的 `about_code` 含 `ci.yml`。
- `檢查全綠總結` 的接線不動,不列進 `lands_in` 是對的。

### F1 新擋下種類 `not_judged` 沒寫要登記進種類說明表
severity: minor
blocking: 否 — 只是漏了鄰居的登記慣例,結構一致。
引句:
「帶旗標時改成擋下:回傳的擋下種類(`reason_kind`)寫 `not_judged`,印「判不清」、是哪一樣、原因是什麼。」
敘述與佐證:
- file: `scripts/lumos:116159`(`_CL_KIND_SAY`,上方註解在 116155-116158)要求每個會產生的 `reason_kind` 都在這張表上,推送彙總 `push-summary` 查它換句子。
- file: `scripts/lumos_tests/test_055_prepush_summary.py:916`(`t_cl_kind_say_covers_reason_kinds`)雙向核對。
- 計劃只寫了自己的印法,〈要一起改的說明〉與做法都沒提這張表。
- 補法是表上加一句 `not_judged`。
- 同一個詞在回傳 dict 裡已經是布林鍵(`scripts/lumos:116631`),計劃有說明布林欄位保留,這點不另列。

### F2 ⚠ 紅燈分類放在判定層還是印訊息層沒寫明
severity: minor
blocking: 否 — 計劃沒有明寫由印訊息函式直呼 git,判不準是否跨層。
引句:
「候選紀錄:把 `_codeloop_merge_side_record` 裡「列出那一側最近的紀錄」那一段抽成一支小函式,判定與訊息共用,判定那邊行為不變。訊息這邊:」
敘述與佐證:
- 鄰居的分工是判定層做 git 與讀帳,把結果放進 verdict;印訊息層只排版。
- file: `scripts/lumos:117481` 的 `_cl_say_block` 只吃 `verdict`、`dv` 這類現成資料。
- file: `scripts/lumos:117623` 的 `_cl_say_disp_block` 同樣只讀 `dv`。
- 我搜過 117481 到 117935 這段印訊息函式,沒有看到 git 或讀帳呼叫。
- 這次的分類要跑 `git log --remerge-diff`、祖先判斷和讀合進來那側的治理帳。期限與帳本快取(`merge_cache`)都在 `_codeloop_guard_verdict` 裡面。
- 照鄰居做法,分類結果應在判定函式裡算好、放進 verdict,`_cl_say_` 那支只負責印。計劃需要寫一句定案。

不對齊共 2 條,其中 major 0 條。

(這次只做唯讀查閱,沒有建臨時目錄,也沒跑測試。)
