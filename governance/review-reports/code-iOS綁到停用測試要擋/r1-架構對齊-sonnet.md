severity: minor

## F1 平行 Xcode 的完整名稱拆法在樣式裡另寫了一份,沒有用既有的 `_xct_method`

severity: minor

blocking: 否(⚠ 判準:同一件事出現第二份寫法,但截斷時 `_kill_cap` 只吃樣式、叫不到函式,而且多了「按點切」這一步,所以不算引入第二種做法)

引句:「par = r"Test case '(?:[^\n]{0,300}?[./])?(?:`" + n + "`|" + n + ")" + call + "' "」

依據: file: `scripts/lumos:92679`

- 既有做法:`_xct_method(full)` 把完整名稱拆成函式名。斜線與參數括號只認反引號外面的,最後拆掉反引號。`_xct_pick`(`scripts/lumos:92727`)靠它比名字。
- 這次的做法:`_swift_bound_res` 用樣式前綴 `[./]`、可選反引號、`call` 重做同一件事。同一支函式的 `st` 裡 `(aka '…')` 那段又寫了一次。反引號內外不分,跟 `_xct_method` 的規則是兩套。
- 跟設計文字也不一致:計劃〈做法〉第 2 點寫名字取出後「再交給 `_xct_method` 切斜線、參數括號與反引號」,程式沒有叫它。
- 怎麼一致:
  - 判定那一側:用樣式抓出 `Test case '…'` 引號裡整段,交給 `_xct_method`(沒反引號的再取最後一個點之後)比對。
  - 截斷留行那一側:維持樣式。
  - 若不想分兩條路:在樣式旁註明「規則對應 `_xct_method`,截斷留行只能用樣式」,並把計劃那句改成實際做法。

## 三問

**1. 分層與依賴方向:一致。**
- 新函式放在 `_ran_evidence_check`(`scripts/lumos:102021`)旁邊。
- `_bt_text_judge` 由 `_run_bound_tests` 呼叫,位置對應 C# 走 `_bound_cs_judge`(`scripts/lumos:101798`)的那一支分岔。
- 原因碼走既有的 `reasons` 旁路,在 `_bound_tests_check` 與 `module-cmds` 同一段分走,C# 帳欄位不受影響。
- 規格閘只拿得到說明文字:`_spec_gate_judge_items`(`scripts/lumos:18971`)呼叫 `_run_bound_tests` 時不帶 `reasons`。所以靠開頭標記認,跟 `_MODULE_CMDS_TAG`、`_BOUND_CS_TAG` 同一套。
- 沒有看到跨層直呼。

**2. 命名與錯誤處理:大致一致,沒有另列發現。**
- `_SWIFT_LINES_TAG`、`_SWIFT_LINES_REASON` 對應 `_MODULE_CMDS_TAG`、`_MODULE_CMDS_REASON`(`scripts/lumos:102390`)。
- `_why` 結尾、空字串表示沒意見,對應 `_env_missing_why`、`_run_no_result_why`。
- 判定字典的 `swift_lines_unproven` 對應 `module_cmds_unproven`。前者是整數,後者的來源 `_bound_mc_unproven` 回的是分平台字典;讀者只看有沒有值與支數,不列發現。
- 外來文字用 `_out_clean`(`scripts/lumos:28786`)。同區鄰居多用 `_kill_esc`,但 `_out_clean` 本來就是擋下訊息的共用底層,用得對。
- 「怎麼修在前、原文在後」對應 C# 判定表的寫法。

**3. 第二種做法:只有 F1。**
- repo 裡沒有可共用的 Swift 逐支結果行解析。在 `scripts/` 搜 `Test Case`、`Test case '`、`Test run with`,除新碼外只有總結行樣式 `_RAN_EVIDENCE_SWIFT_RE`(`scripts/lumos:101711`)。
- 轉接指令 `_xct_summary` 與 `_xct_judge`(`scripts/lumos:92733`、`92750`)讀的是結果檔,不解析輸出行。
- 去色碼沿用 `_ANSI_RE`,跟 `_ran_evidence_check` 相同。
- `_kill_cap` 把 `keep_re` 擴成可收一組,是在原函式上擴充,沒有另寫一支截斷。
- `_SWIFT_CUT_RE` 是認截斷記號的另一種寫法:既有讀者在 `scripts/lumos:37566`、`37955` 直接比字串 `...[truncated `,也沒有共用函式可借。差別很小,不列發現。
- 測試沿用 `_mc_tmp`、`_kr_init_repo`、`_mc_pay_note`。替身寫法同 `scripts/lumos_tests/test_072_canary_record.py:203`。檔名 `test_<主題>.py` 不帶編號,符合分檔檔頭的規矩。

本席沒有建暫存目錄、沒有跑測試,也沒有改 repo。

最嚴重等級:minor;blocking 0 條。
