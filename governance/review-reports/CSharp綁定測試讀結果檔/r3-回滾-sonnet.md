severity: minor

本版新改的段落(判定表八列、`cs_items`、fail-closed、〈回退〉第 2 到 7 項)我都和前後各節核對過,內部引用對得上。對照主線 `scripts/lumos` 與選擇點那批,下列函式和常數都找到:
- `_isolated_worktree_sweep`、`_ISOLATED_WT_STALE_SEC`(86400)、`_BtProcs`、`_bound_tests_log`、`_append_governance_log`(帳事件自動帶 `commit`)。
- `LUMOS_SKIP_FIX_CHECK`、`decision-supersede --by`(必填)、`rel-cascade`、`REVISIT [closed:]`。
- 選擇點那批的 `_CHOICE_LANGS` C# 列(有 `profile`、`read_results: True`、`run_env`)、`_choice_trx_read`、`_choice_cs_no_result`、`_choice_cs_bound_hit`。

我沒找到會讓實作者做錯的 major 以上缺陷。下面是四條回滾與退場面的 minor。

1. 〈回退〉第 5 項的還原清單漏了範圍 2 已改的兩篇筆記和已寫的 CHANGELOG 句
severity: minor
blocking: 否 — 照〈回退〉做完不會壞程式,但留下兩篇還說 C# 讀結果檔的舊筆記和一句已發出去的「拿掉尾巴」說明,下一個 session 會被誤導。
引句:「`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處」
- 範圍 2 第一條改了這兩篇各一處。
- 〈回退〉第 5 項列的是 `Systems/bound-tests-gate` 的 KEY、`Systems/測試假綠形態`、`Systems/guard-kill`、`_ran_evidence_check` 說明、`_SKELETON_RUN_CMD` 註解,沒列這兩篇,也沒說要把「回退前已發版的 CHANGELOG 那句舊設定怎麼改」收回。
- 〈回退〉第 2 項的程式還原清單也沒列幾樣東西:
  - 兩句 `no-reader` 整句常數、說明標記常數,以及推送前規格閘用它們判逃逸的那個判斷。
  - `cmd_bound_tests`、`_cl_say_bound`、修正關卡三個呼叫端讀 `hints` 的那幾行。第 2 項只寫了「拿掉 `_bound_tests_check` 回傳的 `hints`」,呼叫端沒寫。
  - 實作者照字面清單退,可能退掉回傳欄位而留下 `v["hints"]` 這類讀取,或反過來留下孤兒常數。

2. 〈回退〉的單一平台出口(拿掉 `run_cmd`)還會讓 guard kill 對那個平台直接回 2,文件只提閘和修正關卡
severity: minor
blocking: 否 — 照做會讓一個專案的受影響合約進不了殺傷力驗證,而計劃沒告訴操作者。
引句:「只有某個 C# 平台過不去、不想整半退時,拿掉那個平台的 `test.run_cmd`(多平台是 `platforms.<平台>.run_cmd`)」
- file: `scripts/lumos:29499-29502`:`cmd_guard_kill` 遇到平台沒設 `run_cmd` 會印「擋下:平台 … 沒設定「怎麼跑測試」的指令」並 `return 2`。
- file: `scripts/lumos:78707-78711`:合約測試閘只記 `no-cmd`、不擋,所以計劃只講了閘這一側。
- 〈回退〉另有一句說這個出口讓「合約測試閘不擋但寫帳」,〈不做〉也說 guard kill「只能整半退回」,兩處都沒說明:走這個出口的專案,guard kill 也會跟著一併停擺,不只閘停擺。
- 這個出口是整個平台關掉守衛,不是只關讀結果檔那一半。
- 本版正文沒有「只對某個專案退回舊判法」的做法,所以操作者只剩「整道閘不守」可選。

3. RETIRE-IF 的抽樣母體天生看不到逃生的專案,「誤擋多於真擋」會低估
severity: minor
blocking: 否 — 撤除條件量得到,但偏向放過;實作者照寫不會做錯,只是這條撤除條件比字面弱。
引句:「母體是帶 C# 明細(`cs_items`)的 `unfilterable` 與 `red-blocked`、`red-advisory` 事件,每條明細算一筆」
- file: `scripts/lumos:79015-79022`:`--skip` 和 `LUMOS_SKIP_BOUND_TESTS` 記的 `skipped-flag`、`skipped-env` 不帶 `cs_items`。
- file: `scripts/lumos:79066-79069`:拿掉 `run_cmd` 走的 `no-config` 事件也不帶。
- 專案過不去時最常走這兩條出口(〈回退〉明列),它們全不在母體裡。留在母體裡的,偏向還肯照流程修的專案。
- 母體還含 `red-advisory`:低風險事件不擋人,卻被算成「誤擋」候選。
- 〈到期重看〉那行「抽到 0 筆延 12 週」沒有上限。沒有接上的 C# 消費專案時,這條撤除條件永遠判不出來。這只是附註。

4. fail-closed 只接住「語言表那一列被拿掉」,選擇點那批整批撤掉會讓綁定測試閘丟 NameError
severity: minor
blocking: 否 — 〈回退〉有寫「要一起退」的順序,但順序一錯,後果是推送前掛鉤的 traceback,而不是計劃承諾的 `no-reader` 判沒證據。
引句:「這份疊在那批之上,要一起退(〈落地順序〉)」
- file: `scripts/lumos`(主線):沒有 `_CHOICE_LANGS`、`_choice_trx_read`,`grep -c` 結果是 0。這些都是選擇點那批的東西。
- file: `scripts/lumos:84246` 和 `:29635`(`cdd0f361d` 版):`_CHOICE_LANGS` 和 `_choice_trx_read` 在那批。
- S7 與範圍 1 的「依賴被拿掉時 fail-closed」只模擬了兩種退法:拿掉 C# 那一列、或那一列沒有 `run_env`。選擇點那批若整批 `git revert`,這些名字都不存在,`_run_bound_tests` 進入工作迴圈前的查表和工作裡的讀取都會 NameError。
- 「不得丟例外」這句沒涵蓋這種退法。
- 〈回退〉的順序約束靠人記;實作者若只照 S7 寫防護,這條路沒測。

圖譜固定席逐條判斷:
- `Systems/bound-tests-gate` 的 INVARIANT:「證不出跑過(unfilterable)→ blocked」「沒 run_cmd 不擋但寫帳」。新設計讓 `no-reader`、`no-trx` 等都落在 `unfilterable`,並維持無指令不擋,不影響合約。事件多的欄位只在 `_bound_tests_log` 加,不改 `rc` 與 `blocked`。
- `Systems/guard-kill` 的 INVARIANT(`rc` 優先序、`--json` 純度):不影響。但「基準篩不到時判存活」會讓 guard kill 多出誤判存活,〈不做〉已承認並掛 REVISIT。
- `Systems/測試假綠形態` 的 INVARIANT(還原翻紅釘需前置斷言):不影響;範圍 2 只改反向型的證據描述。

風險類逐類:
- 金流、對外送出、不可逆:同意〈實務隱患〉的排除。新增的只有本機暫存夾與帳欄位,不比對 git 物件,不寫外部。
- 治理帳新欄位:`lang`、`cs_items`、`cs_reasons` 在現有程式裡沒有讀者,也沒有 `lang` 欄位衝突,所以回退後留下舊事件不會讓任何讀取出錯。`bound-tests` 不在 `_GOV_LOCAL_PAIRS`,事件進版控帳,和計劃宣稱一致。
- 暫存夾清理:`_isolated_worktree_sweep` 只清超過一天的同前綴夾,和計劃描述一致;回退後別台機器的殘骸確實沒人再收,計劃已承認。
- 回頭條件:`REVISIT [closed:]` 和 `lumos set status superseded` 只會印提醒、不擋;RETIRE-IF 不能 `[closed:]` 與程式相符。

子一範圍:無。

最嚴重 severity:minor;blocking 共 0 條。
