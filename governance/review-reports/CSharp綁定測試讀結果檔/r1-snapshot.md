---
type: project
status: todo
created: 2026-12-06
updated: 2026-12-07
tags:
  - type/project
  - status/todo
  - scope/guards-gates
lands_in:
  - Systems/bound-tests-gate
related:
  - "[[Projects/CSharp測試守衛_計劃]]"
  - "[[Projects/CSharp測試屬性共用清單_計劃]]"
  - "[[Projects/CSharp測試比對_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp綁定測試讀結果檔_計劃

(第 3 層定稿草稿,拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06)。這份以 [[Projects/CSharp選擇點回指_計劃]] 那批程式與 [[Projects/CSharp測試屬性共用清單_計劃]] 先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做一件事。** C# 綁定測試「有沒有真的跑過」改讀結果檔(沿用選擇點那批的跑法與比對),同時拿掉內建指令尾巴的 `TreatNoTestsAsError`。(推送前的測試防竄改比對認 C# 拆到 [[Projects/CSharp測試比對_計劃]];存在性檢查認 NUnit、MSTest 拆到 [[Projects/CSharp測試屬性共用清單_計劃]]。)
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 先落地;依賴項見〈落地順序〉。
- **依據:** 綁定測試的 18 種情況 88 份結果檔(工作十、十三、十七)。每個數字的樣本大小與限制在〈依據來源〉;工作十、十三的原始資料夾已不在,那幾列依據不可重驗(卷證只存了工作十七的部分檔)。
- **拿不準的與代裁的:** 一律列在總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉(本篇用到的是七、十二、十三、十七、十八;都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核);本篇引到時寫「〈要人裁〉第 N 項」或簡寫「代裁N」。

## 白話

這份修一件事:lumos 替 C# 跑「合約綁的那支測試」時,現在靠看螢幕上的文字判斷有沒有跑到,方案裡有多個測試專案時會誤判成失敗。改成讀 dotnet 自己寫的成績單檔(結果檔)。

## 為什麼

- **綁定測試的尾巴會假紅。** `TreatNoTestsAsError` 在多測試專案的方案裡,只要有一個專案對不到篩選就整個回 1,綁的那支明明通過(工作十實測)。只拿掉尾巴、又遇到不理篩選照印 Passed 的新測試平台會假綠(舊測試平台對不到時沒有 Passed 行,不會),所以拿尾巴與讀結果檔必須同一個提交。

PRIOR-ART: 同 repo 沿用綁定測試閘「跑過的證據」那一層([[Systems/bound-tests-gate]]);讀結果檔整套沿用選擇點 C# 跑法([[Projects/CSharp選擇點回指_計劃]] 那批:語言表的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`,上限、DTD 拒收、筆數上限都照它,不另訂數字;那批是照微軟 dotnet test 與 TRX 記錄器文件寫的);自訂指令含 `TreatNoTestsAsError` 的提醒,選擇點那批已有 `_CHOICE_TREAT_NO_TESTS_HINT`(`_ChoiceCsRun.base_red` 用),本篇重用這個常數,不另寫一套文字;世界解是 dotnet 自帶的 trx 結果檔記錄器,所以結果檔借 dotnet。

RETIRE-IF: 帶 `no-trx` 的事件依頂層 `root` 去重達 2 個,而且人工確認那兩個是新測試平台 → 開計劃替它寫專屬內建指令;同一個 `root` 在 4 個不同日期都有帶 `no-trx` 的事件 → 也開(數字是設計者定)。量法照〈到期重看〉第一行數頂層 `reasons` 與 `root`。

## 現況(讀主線 c555d354e 的 `scripts/lumos` 得到的,實測與讀碼分開標;實作會疊在 [[Projects/CSharp選擇點回指_計劃]] 那批程式之上,那批已有、主線還沒有的另標「選擇點那批」)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 讀 C# 結果檔 | 選擇點那批已有 `_choice_trx_read`:讀資料夾底下所有 `.trx`,單檔上限 `_CHOICE_MERGE_FILE_MAX`(8MB)、合計上限 `_CHOICE_MERGE_TOTAL_MAX`(64MB),拒收 DTD、有巢狀深度與結果筆數上限,壞檔與超限的當作沒有、碰到的上限記在回傳的 `limits`;命中判法 `_choice_cs_bound_hit`(綁定名可帶類別段或命名空間,由 `_test_ref_method` 切出方法段)、沒結果的說明 `_choice_cs_no_result`(對到兩個以上同名類別時要全部執行過才算);語言表 C# 那列(`_CHOICE_LANGS`)的 `run_env` 帶五個變數:`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`、`VSTestLogger=trx`、`VSTestResultsDirectory`,經 `_kill_run` 的 `extra_env` 只給子程序 | 讀碼(選擇點那批) |
| C# 綁定測試指令 | `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 讀碼 |
| C# 跑過的證據 | 主控台文字 `Passed:\s*[1-9]`(`_RAN_EVIDENCE["csharp-xunit"]` 的 `re`);讀者 `_ran_evidence_check`、`_ran_evidence_re`(綁定測試跑法拿它當保尾巴的樣式);決定跳不跳過濾冒煙測試的是 `_bound_tests_check`(靠這一列在不在;`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check`(在隔離工作樹裡跑)都經它);`_ran_count` 也讀 `_RAN_EVIDENCE`,但只讀 `count_re`;`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`,`guard kill` 走 `_kill_run`、不經它 | 讀碼;設計審 r1 編排者 grep 重現;設計審 r2 改稿代理讀碼更正讀者清單;r1 前掃補修正關卡與 `_ran_count` |
| 工作十三的補丁 | 補丁已遺失,沒存進卷證;在選擇點那批之上沒驗過。範圍 1 用到的行為已逐條寫進正文,不再照補丁 | 設計審 r1 編排者查卷證與暫存區 2026-12-06 |

## 範圍

1. **綁定測試改讀結果檔,拿掉 `TreatNoTestsAsError`(同一個提交)。** 沿用選擇點那批的跑法與比對(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項)。工作十三第二版補丁已遺失(沒存進卷證、在選擇點那批之上沒驗過),這份不再照補丁,會用到的行為逐條寫在下面。
    - 內建指令改成 `dotnet test --filter FullyQualifiedName~{method}`。
    - **跑法:** 每次跑在一個專用暫存夾(結果夾);環境變數走語言表 C# 那列的 `run_env`,五個照帶(`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`、`VSTestLogger=trx`、`VSTestResultsDirectory=<結果夾>`;前三個跟選擇點那批一致,理由是多專案並行建置互踩;變慢的代價見〈實務隱患〉),經 `_kill_run` 的 `extra_env` 只給子程序。
    - **讀檔:** 用 `_choice_trx_read` 讀結果夾(單檔 `_CHOICE_MERGE_FILE_MAX` 8MB、合計 `_CHOICE_MERGE_TOTAL_MAX` 64MB,拒收 DTD、巢狀深度與結果筆數上限照它),壞檔、超限的當作沒有。
    - **命中判法:** 用 `_choice_cs_bound_hit` 與 `_test_ref_method`:綁定名可帶類別段或命名空間;比結果檔 `TestMethod` 的 `name` 與類別,不比帶參數的 `testName`,Theory 的資料列與 DisplayName 才不會假紅。綁的那支至少一筆執行過才算跑過(結束碼非 0 照舊先判紅,走不到這一步);略過(NotExecuted)不算。同名跨類別(只綁方法名、結果檔對到兩個以上類別)照 `_choice_cs_no_result` 的讀法:對到的要全部執行過才算,有一個被跳過就判沒證據並教人改綁 `類別.方法`(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項)。整套跑(指令沒有 `{method}`)任一筆執行過就算。
    - **沒結果的說明:** 用 `_choice_cs_no_result`,說明點名結果檔與常見原因;主控台文字不再算數。
    - **超過上限:** 綁的那支在讀得到的結果檔裡沒有證據、而 `_choice_trx_read` 回報碰到上限時,判沒證據,說明含「結果檔超過上限」(`_choice_trx_limit_note`)並教人收窄篩選;不退回看主控台文字(中文語系印的不是 Passed;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七、十三項;S4)。
    - **讀取配套沒部署:** `_choice_trx_read` 依賴 `_secev_tq()` 的 test_quality 配套(取巢狀深度上限),載不到時回的空結果跟「結果夾真的沒有 `.trx`」一模一樣,分不出來。所以判法是:讀結果夾之前先看 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 是不是 int;不是才記 `no-reader`,這時不讀結果夾,說明講「結果檔讀取配套沒部署」;是 int 才讀結果夾,再照下面的原因碼分 `no-trx` 等(S7)。
    - **事件原因:** 不新造 `unproven` 事件。`_bound_tests_check`(`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check` 都經它)記 `unfilterable` 那筆時,`_bound_tests_log` 加可選參數 `extra=None`,逐鍵寫進帳的頂層欄位,同既有 `secs`、`calc_secs` 直接寫頂層的寫法(不巢狀成 `extra` 一欄);C# 列帶 `lang`(值 `"csharp"`)、`reasons`(`{"no-trx": n, "over-limit": n, "not-executed": n, "no-reader": n}`)、`root`(證不出的那支所屬平台根,相對 repo 的路徑;同一筆有多個 C# 平台根證不出時寫成排好序的清單,量時逐個攤開)。四個原因:`no-trx`(一份可讀的結果檔都沒有)、`over-limit`(碰到上限)、`not-executed`(有結果但綁的那支沒被執行)、`no-reader`(讀取配套沒部署);怎麼判、誰先見下面〈介面怎麼改〉的「原因碼」。到期重看數頂層 `reasons` 與 `root`(S5)。
    - **寫死的說明句:** `_bound_tests_check` 裡寫死的「這一支跑完回成功,但它自己的輸出裡看不到有跑過任何測試」,C# 列改印結果檔版說明(`_choice_cs_no_result` 的文字,或上限、配套沒部署的說明),其餘語言照舊。
    - **`TreatNoTestsAsError` 的提醒寫成正式行為:** 消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘印一行提醒(這個尾巴在多專案方案會假紅、建議拿掉),文字重用選擇點那批的 `_CHOICE_TREAT_NO_TESTS_HINT`,不另寫一套;不擋、不替人改指令(S8)。
    - **介面怎麼改:**
      - `_RAN_EVIDENCE["csharp-xunit"]` 那一列保留(`_bound_tests_check` 靠它在不在決定跳不跳過濾冒煙測試),改成帶結果檔旗標,鍵名 `reads_trx`(值 `True`;S2、S5 用同一個名字);`re` 鍵保留給 `_ran_evidence_re` 當保尾巴的樣式(`_kill_run` 的 `keep_re`)用,但不再算證據;`fix_hint` 拿掉教人加尾巴那句。
      - `_ran_evidence_check` 加收方法名與「已解析的結果」(`_choice_trx_read` 的回傳)兩個參數,**預設 None**(其他語言與既有測試不受影響);帶 `reads_trx` 的列改看已解析的結果,其餘語言照舊讀輸出。它不收結果夾路徑、自己不讀檔(結果夾在 `_one` 裡就刪了,`results` 迴圈走到時已經不在)。
      - `_run_bound_tests` 的 `_one` 工作者建結果夾(整套借選擇點那批的 `_ChoiceCsRun.run`),跑完在刪夾之前用 `_choice_trx_read` 讀一次,解析結果用新的欄位帶回、放進共用它的每條綁定;結果夾在 `finally` 刪(正常結束、逾時、例外都走這裡)。SIGTERM、SIGKILL 中斷時 `finally` 不一定跑得到,留下的結果夾一律由一天後的 `_isolated_worktree_sweep` 收(下一句),不另裝訊號處理、不登記進別的收尾登記。同一個 `(root, cmd)` 去重時共用同一次跑與同一個結果夾,**結果夾只解析一次**,結果給所有共用它的綁定(`results` 迴圈裡不再讀檔;S6)。中斷(SIGTERM、SIGKILL、休眠判死)留下的結果夾殘骸由既有 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收(系統暫存區同前綴、超過一天、沒有保留標記的目錄;不擴 `_lint_new_clean_stale`、不開前綴元組);呼叫位置在 `_run_bound_tests` 開頭,這一次要跑的綁定裡有 C# 的才呼叫一次——`code-loop check`、修正關卡、規格閘判斷三條路徑都經它;`mech_only`、`--skip` 這類不跑綁定測試的路徑就不清,殘骸等下一次有跑時收(S6);結果夾前綴給具名常數 `_BOUND_CS_RESULT_PREFIX`(名字照實作定,照鄰居 `_FIX_CHECK_PREFIX` 的形狀,值不得是別的既有前綴的開頭、也不得以別的既有前綴開頭)。[[Projects/CSharp測試比對_計劃]] 範圍 2 的比對暫存夾也呼叫同一個函式、帶它自己的前綴常數,兩份各自呼叫、程式上互不相依。
      - **原因碼:** 在讀完結果的那一層(`_one` 讀完結果夾之後、按綁定分配結果時)產生,隨結果元組多帶一欄 `reason` 傳到 `_bound_tests_check`:主線 `_run_bound_tests` 的結果元組現在是 `(node, plat, method, verdict, detail, secs)`,加在最後成為第 7 欄(非 C# 或判綠的列放 None;`_bound_tests_check` 拆元組的幾處一起改)。優先序 `no-reader` > `over-limit` > `no-trx` > `not-executed`:單檔 9MB 超限、讀到的檔數為 0 時記 `over-limit`(不記 `no-trx`);有結果但綁的那支全是 NotExecuted 記 `not-executed`。計數單位是綁定條數:共用同一次跑的幾條各計一次。
      - 讀者清單(一起看):`_ran_evidence_check`、`_ran_evidence_re`、`_bound_tests_check`(決定跳不跳過濾冒煙;`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check` 經它,修正關卡在隔離工作樹裡跑);`_ran_count` 也讀 `_RAN_EVIDENCE`,但只讀 `count_re`,C# 那列沒有這個鍵,加 `reads_trx` 不影響它;`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`。

2. **文件與圖譜。**
   - 綁定測試舊文字同步改:`Systems/bound-tests-gate` 講跑過證據(`_RAN_EVIDENCE`)、dotnet 尾巴、「這一層不驗跑的是不是正確那一支、不比對測試名」的三行 KEY(C# 改讀結果檔、照 `_choice_cs_bound_hit` 比對方法名與類別);`_ran_evidence_check` 說明裡「不比對測試名」那句;`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處;`_SKELETON_RUN_CMD` 上方「尾巴不能省」的註解改寫。

## 落地順序

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,目前在 csharp-l2b-design 分支)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 落地,這份才開工;這份的範圍是疊在那批之上寫的(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十七項)。現在只做設計,實作等選擇點那批合進主線後才動手;開工的回頭條件見 [[Projects/CSharp測試屬性共用清單_計劃]]〈落地順序〉第一行 REVISIT(這份又要等那份落地)。
- **依賴項**(那批有、主線還沒有):
  - 語言表 `_CHOICE_LANGS` C# 那列的 `run_env`;
  - `_choice_trx_read`,連同 `_choice_cs_bound_hit`、`_choice_cs_no_result`、`_test_ref_method`、`_choice_trx_limit_note`,以及它依賴的 `_secev_tq` 的 test_quality 配套;
  - `_kill_run` 的 `extra_env`;
  - `_ChoiceCsRun`;
  - `_CHOICE_TREAT_NO_TESTS_HINT`(S8 的提醒文字重用它)。
- **整體順序:** 選擇點那批合進主線 → [[Projects/CSharp測試屬性共用清單_計劃]] → 這份與 [[Projects/CSharp測試比對_計劃]](兩者互不相依,都依賴共用清單那份);各自的退法見各自的〈回退〉。
- **這份落地時:** 在 `Systems/bound-tests-gate` 用 `lumos decision-add` 記拿掉 `TreatNoTestsAsError` 的翻案(〈舊否決比對〉)。
- **那批被撤回時:** 這份要一起退(〈回退〉)。

## 到期重看

**日期怎麼定:** 下面各行不寫死日期,綁這份落地的事件:它自己的測試 `t_bound_tests_cs_trx_evidence` 出現;`[by:]` 只是條件寫錯時的保底。落地那次推送會被點名,那時把各行改成「上線日加 12 週」的帶日期 REVISIT。**作廢:** 回退時作廢這幾行,寫法是在那一行加 `[closed:日期 理由]`(理由至少 4 個實字;〈回退〉)。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 綁定測試:數治理帳裡 C# 綁定測試 `unfilterable` 事件的頂層 `reasons` 欄位,`no-trx`、`over-limit`、`not-executed`、`no-reader` 各幾次;帶 `no-trx` 的事件依頂層 `root` 去重達 2 個、人工確認那兩個是新測試平台,或同一個 `root` 在 4 個不同日期都有帶 `no-trx` 的事件,就開一份計劃替它寫專屬的內建指令(同 RETIRE-IF)
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 量第一個真實 C# 消費專案綁定測試結果檔的單檔與合計大小;任一次碰到上限就開計劃另訂 VSTest 的上限

## 不做

- **不替新測試平台(Microsoft.Testing.Platform)做專屬指令。** 它不寫 VSTest 的結果檔,這份一律判沒證據並講明。
- **不改 `guard kill`。** 拿掉 `TreatNoTestsAsError` 後,`guard kill` 在「篩選選不到」時基準那一次結束碼是 0,會判成存活而不是沒跑到;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`,讀不到這份的結果檔。受影響範圍:`guard kill` 跑的是消費專案設定裡的 `run_cmd`,只有用內建骨架、或照 S2 改過指令(拿掉尾巴)的專案受影響;設定裡自訂指令還帶尾巴的專案不受影響。退場面:目前只能把綁定測試那一半整半退回,沒有只退 `guard kill` 這一塊的做法。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 開計劃讓 guard kill 的 C# 基準跑也讀結果檔,或證明篩選選不到不會判存活

- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉;其中「測試品質收證吃結果檔」跟這份讀的是同一種結果檔,另開計劃。

## 實務隱患

- 已排除:金流:本篇不比對、不讀 git 物件,新增的只是讀結果檔與寫自己的結果夾,都不碰收費或扣款;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:對外送出:新增的讀結果檔與寫結果夾都在本機;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:不可逆:本篇不比對、不讀 git 物件,新增的是讀結果檔與寫自己的結果夾;結果夾正常結束、逾時、例外在 `finally` 刪,SIGTERM、SIGKILL 留下的由一天後的 `_isolated_worktree_sweep` 收,都只是暫存區的殘骸;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 守衛面沒有排除:這份就是改推送前的閘。下面逐條寫。
- **併發。** 同一台機器同時兩次推送時:綁定測試每個工作各一個結果夾(範圍 1),正常結束或丟例外後都不留殘(S6)。同一工作樹兩次 `dotnet test` 互踩 `bin/obj` 是現有行為,這份不處理。比對的暫存夾見 [[Projects/CSharp測試比對_計劃]]。
- **資源。** 結果夾正常結束、逾時、例外在 `finally` 刪;SIGTERM、SIGKILL 留下的結果夾一律由一天後的 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收(`_run_bound_tests` 開頭、這次要跑的綁定有 C# 才呼叫;`mech_only`、`--skip` 不跑就不清,殘骸等下一次有跑時收;範圍 1);結果檔讀取沿用 `_choice_trx_read` 的單檔與合計上限,同一個 `(root, cmd)` 只解析一次(範圍 1)。
- **綁定測試:建置變慢可能先撞逾時。** `run_env` 關掉編譯器伺服器與節點重用(`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`),每次建置變慢,單支逾時(`LUMOS_TEST_TIMEOUT` 預設 180 秒)、整套逾時(`_BOUND_TESTS_WHOLE_SUITE_TIMEOUT` 600 秒)可能先到。處理:五個變數照帶,跟選擇點那批一致(理由是多專案並行建置互踩);逾時照既有判法記沒跑完。
- **綁定測試:新測試平台一律沒證據。** 處理:說明文字點名這個原因;單一專案的出口是既有旁路 `bound-tests --skip --note`(留痕);專屬指令照 RETIRE-IF 開計劃(REVISIT)。
- **綁定測試:讀取配套沒部署。** `_secev_tq` 的 test_quality 配套載不到時 `_choice_trx_read` 回空;處理:說明講「結果檔讀取配套沒部署」、原因記 `no-reader`(範圍 1,S7)。
- **綁定測試:使用者指令自帶 `--results-directory`。** 結果檔寫到別處,判成沒證據(誤擋)。處理:選擇點那批的 `_CHOICE_NO_RESULT_HEAD` 只把它列為可能原因;本篇在 C# 列的結果檔版說明(`_bound_tests_check` 裡取代寫死說明句的那段)裡,`_choice_cs_no_result` 的文字之外**另加**一句叫人拿掉;不替人改指令。
- **綁定測試:使用者指令自帶 `--logger "console;…"`。** 工作十三實測會零份結果檔(誤擋);自帶 `--logger trx` 沒事;html、junit 記錄器沒測。處理:說明文字點名;見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七項。
- **綁定測試:固定 `LogFileName` 加多專案會互相覆蓋。** 處理:內建指令不設檔名,讓 dotnet 自己取;使用者自己設的不管。
- **綁定測試:測試在容器或遠端跑。** 結果檔不在本機暫存夾,判沒證據。處理:選擇點那批的 `_CHOICE_NO_RESULT_HEAD` 沒有「容器或遠端」;本篇在 C# 列的結果檔版說明(同「自帶 `--results-directory`」那條)裡,`_choice_cs_no_result` 的文字之外**另加**一句點名。
- **綁定測試:消費專案行為會變。** 已經照舊指令寫進設定的專案不會自動改;舊指令帶尾巴在多專案方案仍會假紅。處理:文件寫一句舊設定怎麼改;閘看到自訂指令含 `TreatNoTestsAsError` 時印一行提醒(範圍 1 的正式行為,S8)。
- **綁定測試:結果檔格式只在 xunit 2.9 驗過。** NUnit、MSTest 的結果檔沒看過。處理:條款 S3 手動驗一次。存在性檢查認不認得 NUnit、MSTest 的測試見 [[Projects/CSharp測試屬性共用清單_計劃]]。
- **綁定測試:同名不同類別。** 只綁方法名、兩個類別有同名方法時,照 `_choice_cs_no_result` 的讀法對到的要全部執行過才算,有一個被跳過就判沒證據,說明教人改綁 `類別.方法`(範圍 1;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項)。
- **綁定測試:結果檔超過上限。** 上限是選擇點那批沿用的數字(單檔 8MB、合計 64MB),大套件整套跑沒量過;碰到時判沒證據、說明講明是上限並教人收窄篩選(範圍 1),回頭條件見到期重看那一行(量真專案結果檔大小)。
- **綁定測試:測試程序當掉時說明講錯原因。** 工作十七:堆疊溢位時 45 筆全過但結果檔總結是失敗。處理:結束碼非 0 時先照既有流程判紅,不走到讀結果檔那一步。

## 用詞與出處

- **工作N**:編排者派的第 N 件子工作,報告與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w<N>/`(例:工作三十六的報告是 `w36/W36-report.md`,輸出在 `w36/out/`)。本稿引到的有工作十、十三、十七,以及前稿說明的工作三十八(上面的工作三十六只是舉例)。這些在暫存區、會被清(設計審 r1 時工作十、十三的資料夾已不在,引到它們的依據不可重驗);卷證只有 `governance/review-reports/CSharp測試守衛/evidence/w17/` 存了工作十七的部分檔。實作時用到的樣本搬進規則包樣本夾當夾具,數字與重跑指令記進 Verification。
- **原型版本**:工作十三的「第一版」「第二版」指綁定測試補丁的版本,跟比對原型的版本號無關(比對原型的版本見 [[Projects/CSharp測試比對_計劃]]〈用詞與出處〉)。
- **前稿**:工作三十八合併之前的兩份稿(a 綁定測試改讀結果檔、b 兩版比對),合併說明在 `w38/W38-report.md`。
- **裁定、上級裁定、編排方裁定**:使用者經編排者轉達的指示;第 3 層最近一次是 2026-12-06,落點見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉標「已裁」的各項。
- **〈要人裁〉第 N 項、代裁N**:總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第 N 項(一到二十七全文留在總綱;「代裁十六」「代裁:十一甲」這類簡寫同指那一項)。

## 依據來源

除非另寫,依據都是單人實測或讀碼;工作十、十三的原始資料夾已不在,引到它們的依據不可重驗。

| 機制 | 依據 | 出處 |
|---|---|---|
| 1 尾巴會假紅 | 多測試專案方案、篩選只對到一個專案時帶尾巴回 1 | 實測 2026-12-05:工作十建兩個測試專案的方案跑帶尾巴與不帶尾巴(依據不可重驗:原始資料夾已不在) |
| 1 只看文字不夠 | 中文語系印的不是 Passed;新測試平台不理 `--filter` 照印 Passed: 3(這個情況只拿掉尾巴會假綠;舊測試平台對不到時沒有 Passed 行,不會) | 實測 2026-12-05:工作十三第一版(依據不可重驗:原始資料夾已不在) |
| 1 讀結果檔 | 新測試 20 條檢查、逐道改壞 15 處全紅;真方案五種情況整路驗過。限制:只有 xunit 2.9;補丁已遺失、在選擇點那批之上沒驗過,這份改沿用選擇點那批的讀法(下一列) | 實測 2026-12-05:工作十三第二版補丁(依據不可重驗:原始資料夾已不在) |
| 1 沿用選擇點那批的跑法與比對 | 選擇點那批已照微軟文件寫好結果檔跑法(`run_env`)、讀法(`_choice_trx_read`)、命中(`_choice_cs_bound_hit`,對到兩個以上同名類別要全部執行過)與沒結果說明(`_choice_cs_no_result`);同一份結果檔兩套讀法會分岔 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);讀碼:選擇點那批 `scripts/lumos`;https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-vstest ;https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-mtp |
| 1 結果檔超過上限判沒證據 | 上限沿用選擇點那批(Gradle 校準來的數字),大套件沒量過;退回看主控台文字會把中文語系誤判帶回來([[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七項已否決) | 代裁 2026-12-06(同上);實測 2026-12-06:設計審 r1 編排者在選擇點那批讀 `_choice_trx_read` 與 `_choice_trx_limit_note` 的上限與說明 |
| 1 結果檔的各種狀況 | 18 種情況、55 個樣本、88 份結果檔:沒有結果檔 5 種;略過記成 NotExecuted;當掉時個別結果全過但總結失敗 | 實測 2026-12-05:工作十七 |
| 1 對不到測試預設回 0 | 官方文件〈Exit codes〉 | https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-vstest (前稿開過,這次沒重開) |
| 1 篩選是子字串比對 | 官方文件〈Syntax〉 | https://learn.microsoft.com/en-us/dotnet/core/testing/selective-unit-tests (前稿開過,這次沒重開) |
| 回退兩半對等、到期重看以 `[closed:]` 作廢 | 開關依壽命分類、附到期日,退場時連設定與測試一起清 | https://martinfowler.com/articles/feature-toggles.html ;https://www.thoughtworks.com/en-au/insights/blog/continuous-delivery/managing-feature-toggles-teams |
| 回退逐項列連帶物 | 拿掉開關要連設定、用到它的程式與只為它寫的測試一起清 | https://martinfowler.com/bliki/FeatureFlag.html |

## 舊否決比對

在主線 c555d354e 跑了 `lumos rejections`(547 條 WHY 否決)並 grep ast-grep、規則包、TreatNoTestsAsError、fail-open、整支不解析;`lumos decisions` 與 `lumos contracts` 對 `Systems/test-guard`、`Systems/bound-tests-gate` 各跑一次;`lumos search` 查了六組詞。

| 舊否決(出處) | 說什麼 | 這份 |
|---|---|---|
| `_SKELETON_RUN_CMD` 上方註解「尾巴那段 runsettings 不能省」(2026-09-09);[[Systems/bound-tests-gate]] 的 KEY 行「dotnet 的解法是尾巴加 TreatNoTestsAsError」 | 沒有尾巴時對不到測試回 0,閘拿結束碼當跑過就是假綠 | **正式翻。** 它要擋的事(對不到測試不能算綠)不變,改由結果檔擋。翻的理由:當時只驗單一測試專案;多專案方案帶尾巴會假紅(工作十)。它是程式註解加舊 KEY 行,沒有 `decisions:` 紀錄;實作時用 `lumos decision-add` 在 `Systems/bound-tests-gate` 記一筆決策,四欄附工作十、十三的數字 |
| [[Systems/bound-tests-gate]] 的合約行(綁 `t_bound_tests_gate`) | 證不出跑過也要擋 | 一致。讀結果檔是換證據來源,證不出仍判沒證據 |

## 驗收條款

- [S1] [scope:1] 當綁的那支測試在結果檔裡有 `_choice_cs_bound_hit` 算得到的一筆執行過(綁定名可帶類別段或命名空間,比 `TestMethod` 的 `name` 與類別、不比帶參數的 `testName`)而結束碼是 0 時,綁定測試閘 應 判綠,Theory 的資料列與 DisplayName 應 不讓它假紅;只有略過、名字只是子字串相符或結果檔一筆都沒有時 應 判沒證據;只綁方法名而結果檔對到兩個以上同名類別、其中有被跳過的時 應 判沒證據,說明教人改綁 `類別.方法`。 [test:t_bound_tests_cs_trx_evidence]
- [S2] [scope:1] 當讀 C# 的內建測試指令(`_SKELETON_RUN_CMD` 那列)與 `_RAN_EVIDENCE` 的修法提示時,它們 應 不再教人加 `TreatNoTestsAsError`,`_RAN_EVIDENCE["csharp-xunit"]` 應 帶 `reads_trx` 為 `True`;叫人拿掉它的提醒不算。 [test:t_bound_tests_cs_skeleton_run_cmd_multi_project]
- [S3] [scope:1] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁的那支通過 應 判綠,綁的名字存在但篩選選不到(例:被 `#if` 排除在編譯外)時 應 判沒證據。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在、綁存在但被 `#if` 排除兩次,把 code-loop check 的輸出與結果檔的 sha256 存進 Verification]
- [S4] [scope:1] 當綁的那支在讀得到的結果檔裡沒有證據、而結果檔碰到 `_choice_trx_read` 的單檔或合計上限時,綁定測試閘 應 判沒證據,說明 應 含「上限」並教人收窄篩選,不得 退回看主控台文字判綠。 [test:t_bound_tests_cs_trx_over_limit]
- [S5] [scope:1] 當 C# 綁定測試(`_RAN_EVIDENCE` 那列帶 `reads_trx`)證不出跑過、`_bound_tests_check` 記 `unfilterable` 那筆時,事件 應 在頂層帶 `lang`(`"csharp"`)、`reasons`、`root`(同 `secs` 直接寫頂層的寫法),`reasons` 的鍵是 `no-trx`、`over-limit`、`not-executed`、`no-reader`,計數照優先序 `no-reader` > `over-limit` > `no-trx` > `not-executed` 按綁定條數算、跟實際原因相符;不得 另造 `unproven` 事件,不得 把這幾欄巢狀進 `extra` 一欄。 [test:t_bound_tests_cs_unproven_reason]
- [S6] [scope:1] 當綁定測試閘跑 C# 綁定測試時,每個工作 應 有自己的結果夾,跑完、逾時或丟例外之後結果夾 應 在 `finally` 被刪;同一個 `(root, cmd)` 去重的幾條綁定 應 共用同一次跑與同一個結果夾,`_choice_trx_read` 被呼叫的次數 應 等於不重複的 `(root, cmd)` 數;SIGTERM 中斷或強殺留下、超過一天的同前綴殘骸 應 在下一次有 C# 綁定要跑時由 `_run_bound_tests` 開頭呼叫的 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收掉;不得 擴充 `_lint_new_clean_stale` 或另開前綴元組。 [test:t_bound_tests_cs_result_dir_per_run]
- [S7] [scope:1] 當 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 不是 int(test_quality 配套載不到)時,綁定測試閘 應 不讀結果夾、判沒證據,說明 應 含「結果檔讀取配套沒部署」,原因 應 記 `no-reader` 而不是 `no-trx`。 [test:t_bound_tests_cs_no_reader]
- [S8] [scope:1] 當消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘 應 印一行提醒建議拿掉,文字 應 是 `_CHOICE_TREAT_NO_TESTS_HINT`,不得 因此擋下或改寫指令;內建指令 應 不帶它。 [test:t_bound_tests_cs_treat_no_tests_hint]
- [S9] [scope:2] 當寫完節點筆記時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時對改到的每一篇各跑一次 lumos lint,再跑一次 lumos doctor,輸出存進 Verification]

## 預期值表

「真、假」是人工判讀的結論;「實測」寫明哪一件工作,「設計」是設計者定的預期。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 結果檔:綁 `M5`,檔裡只有 `M50` 通過;另一份 `M5` 只有 NotExecuted;另一份 `M5` 一筆 Passed | 前兩份沒證據;第三份綠 | 實測 2026-12-05:工作十三補丁裡那支測試(當時叫 `t_csharp_trx_evidence`,補丁已遺失)的檢查項;略過記成 NotExecuted 見工作十七 |
| S1 | 新測試平台的專案:主控台印 Passed: 3,沒有結果檔 | 沒證據;說明點名結果檔 | 實測 2026-12-05:工作十三第一版的假綠 |
| S1 | 結果檔:綁 `FooTests.M5`,檔裡 `Ns.FooTests` 的 `M5` 一筆 Passed;另一份綁 `M5` 而 `ATests.M5` Passed、`BTests.M5` NotExecuted | 前者綠;後者沒證據,說明教人改綁 `類別.方法` | 讀碼:選擇點那批 `_choice_cs_bound_hit`、`_choice_cs_no_result` |
| S1 | 結果檔:綁 `M6`,它是 `[Theory]`,結果檔三筆 `testName` 是 `M6(a: 1)` 這類帶參數的名字、`TestMethod` 的 `name` 是 `M6`;另一支帶 `DisplayName` | 都綠(比 `TestMethod` 的 `name`,不比 `testName`) | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/` 的 11-displayname-by-method、11-nested-deeper-theory(`testName` 帶參數或顯示名,`TestMethod` 的 `name` 是方法名;設計審 r1 確認) |
| S2 | `_SKELETON_RUN_CMD` 的 C# 那列與 `_RAN_EVIDENCE` C# 那列的修法提示 | 都不再教人加 `TreatNoTestsAsError`(叫人拿掉它的提醒,例如自訂指令含它時那一行,不算);C# 那列帶 `reads_trx: True` | 實測 2026-12-05:工作十(兩個測試專案、篩選只對到一個,帶尾巴回 1) |
| S3 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的綠;綁存在但被 `#if` 排除在編譯外(篩選選不到)的沒證據(NUnit、MSTest 的存在性檢查靠 [[Projects/CSharp測試屬性共用清單_計劃]] S1 認得) | 實測 2026-12-05:工作十三只驗過 xunit 2.9(依據不可重驗);另兩個是待驗 |
| S4 | 自造結果夾:一份 9MB 的 `.trx`(含綁的那支 Passed),超過單檔上限 `_CHOICE_MERGE_FILE_MAX`;主控台照印 Passed | 沒證據;說明含「結果檔超過上限」並教人收窄篩選;不因主控台的 Passed 判綠 | 設計(代裁十三;上限沿用選擇點那批) |
| S5 | 自造四次:結果夾空的;結果檔超過上限;結果檔有、綁的那支只有 NotExecuted;讀取配套載不到 | 四次 `unfilterable` 事件的頂層 `reasons` 依序在 `no-trx`、`over-limit`、`not-executed`、`no-reader` 各計 1;頂層 `lang` 是 `"csharp"`、`root` 是那個平台根;帳上沒有 `extra` 這一欄 | 設計(到期重看要數的欄位;設計審 r2 整合席:不另造事件;r1 前掃:欄位寫頂層,同 `secs`) |
| S5 | 自造:結果夾只有一份 9MB 的 `.trx`(單檔超限),沒有別的結果檔 | `unfilterable` 事件的 `reasons` 在 `over-limit` 計 1、`no-trx` 是 0 | 設計(r1 前掃:原因碼優先序 `over-limit` 先於 `no-trx`) |
| S5 | 自造:兩條綁定共用同一次整套跑,結果夾空的 | `reasons` 的 `no-trx` 計 2(按綁定條數,不按跑的次數) | 設計(r1 前掃:計數單位是綁定條數) |
| S6 | 自造:兩條綁定共用同一個整套跑指令;另一條綁定的工作逾時;另一條丟例外 | 共用的兩條只跑一次、同一個結果夾,`_choice_trx_read` 被呼叫的次數等於不重複的 `(root, cmd)` 數;逾時、例外那兩次結果夾在 `finally` 被刪 | 設計(設計審 r1 資源席、整合席;設計審 r2 資源席;r1 前掃:只解析一次改成數呼叫次數) |
| S6 | 自造:系統暫存區放一個超過一天、這份結果夾前綴的殘骸夾(模擬 SIGTERM 中斷或強殺留下的),然後跑一次有 C# 綁定的綁定測試 | `_run_bound_tests` 開頭的 `_isolated_worktree_sweep` 把殘骸夾刪掉;不碰別的前綴、不碰一天內的同前綴夾;這次沒有 C# 綁定要跑時不呼叫 | 設計(設計審 r2 資源席:強殺時收尾不跑;改用既有函式照 [[Projects/CSharp測試比對_計劃]] 設計審 r3 架構對齊席;r1 前掃:SIGTERM 也靠它收、呼叫位置改 `_run_bound_tests` 開頭) |
| S7 | 自造:讓 `_secev_tq()` 回 None(`JUNIT_MAX_DEPTH` 取不到 int),結果夾裡放一份可讀的 `.trx`,跑一次 C# 綁定測試 | 判沒證據;不讀結果夾;說明含「結果檔讀取配套沒部署」;頂層 `reasons` 的 `no-reader` 計 1、`no-trx` 是 0 | 讀碼:選擇點那批 `_choice_trx_read` 依賴 `_secev_tq`(設計審 r2 編排者重現;r1 前掃:配套載不到與沒結果檔回傳一樣,要先看 `JUNIT_MAX_DEPTH`) |
| S8 | 消費專案設定的 C# 指令是 `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 印一行提醒建議拿掉,文字是 `_CHOICE_TREAT_NO_TESTS_HINT`;判定照讀結果檔,不因提醒擋下 | 設計(設計審 r2 回滾席:原本只在回退清單提到這個提醒) |
| S9 | 改到的節點筆記 | `lumos lint` 0 問題;`lumos doctor` 沒有新增項 | 設計(收工慣例) |

## 回退

- **綁定測試那一半(整段退),逐項(跟比對那一半對等):**
  1. 還原內建指令(加回尾巴)與證據表 `_RAN_EVIDENCE["csharp-xunit"]` 那一列(一個提交)。不能只還原一半:只加回尾巴會回到多專案假紅;只拿掉讀結果檔,遇到新測試平台不理篩選照印 Passed 時會假綠(舊測試平台對不到時沒有 Passed 行,不會;依據是工作十、十三,已不可重驗);
  2. 拿掉 `_ran_evidence_check` 的兩個新參數、`_run_bound_tests` 的結果夾與結果元組的第 7 欄 `reason`、`_bound_tests_log` 的 `extra`(連同它寫進頂層的 `lang`、`reasons`、`root`)與 C# 列的結果檔版說明;拿掉 `_BOUND_CS_RESULT_PREFIX` 常數與 `_run_bound_tests` 開頭那一處 `_isolated_worktree_sweep` 呼叫(不動 [[Projects/CSharp測試比對_計劃]] 自己的那一處);
  3. 拿掉「自訂指令含 `TreatNoTestsAsError` 時印提醒」(範圍 1 的正式行為;尾巴加回後它會誤導);
  4. S1、S2、S4、S5、S6、S7、S8 綁的測試一起刪或改回(改測試檔先 `lumos anchor approve`);
  5. 範圍 2 改過的 `Systems/bound-tests-gate` 三行 KEY 與 `_ran_evidence_check` 說明改回,`_SKELETON_RUN_CMD` 上方註解改回;
  6. 決策紀錄用 `lumos decision-add` 在 `Systems/bound-tests-gate` 記一筆翻回;
  7. 回退那次提交把綁定測試那一半自己的到期重看(綁 `t_bound_tests_cs_trx_evidence` 的各行與〈不做〉`guard kill` 那行)各加 `[closed:日期 理由]`,不動 [[Projects/CSharp測試比對_計劃]] 的行。
  - `TEST_METHOD_RE` 的擴充在 [[Projects/CSharp測試屬性共用清單_計劃]],這份退時保留(那份〈回退〉;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十八項)。
  - 上線期間才接入、設定裡存著無尾巴指令的消費專案,由回退那次的說明點名、不替人改;還原時一起檢查舊 `fix_hint` 教人加尾巴那句還對不對。
  - **單一專案的出口:** 只有某個專案過不去時不必整半退,用既有旁路 `lumos bound-tests --skip --note "<為什麼>"`(留痕)。
  - **這一半自己的 RETIRE-IF:** 見〈為什麼〉下的 RETIRE-IF 行。
  - **`guard kill` 退化:** 目前只能整半退回,沒有只退 `guard kill` 這一塊的做法(〈不做〉與那裡的 REVISIT)。
- **跟 [[Projects/CSharp測試比對_計劃]] 之間:** 互不相依,可以分開退;[[Projects/CSharp測試屬性共用清單_計劃]](共用清單)不跟著退。
- **選擇點那批被撤回時:** 這份疊在那批之上,要一起退(〈落地順序〉)。

## 對不上

- **工作十七寫 84 份結果檔,實際數是 88 份。** 這份寫 88。
- **工作十七寫「自帶任何記錄器就沒有結果檔」,實測只驗了兩種**(console 沒有、trx 有)。這份照實測寫。

## 原計劃條款對照

條款從 S1 重編,測試名不改。原計劃其他條款在 [[Projects/CSharp測試比對_計劃]] 與 [[Projects/CSharp測試屬性共用清單_計劃]]。

| 新 | ← 原 | 註 |
|---|---|---|
| S1 | S27 |  |
| S2 | S28 |  |
| S3 | S29 | 原 S29 拆兩半:綁存在判綠、綁存在但篩選選不到判沒證據到這裡;綁不存在判懸空到 [[Projects/CSharp測試屬性共用清單_計劃]] S2 |
| S4 | S39 |  |
| S5 | S40 |  |
| S6 | S46 | 原 S46 拆兩半:殘骸清理只留綁定測試這一處(原寫 `code-loop check`,r1 前掃起在 `_run_bound_tests` 開頭);`lumos test-guard` 那一處到 [[Projects/CSharp測試比對_計劃]] S40 |
| S7 | S51 |  |
| S8 | S52 |  |
| S9 | S32 | 原 S32 是兩份都有的收工條款,[[Projects/CSharp測試比對_計劃]] S29 另有一份 |

## 審計修正紀錄

拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06),之前的修正紀錄見總綱。

- **開審前排乾(2026-12-07):** 強殺殘骸清理從「擴充 `_lint_new_clean_stale` 認得結果夾前綴」改成呼叫既有 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)`(範圍 1、〈實務隱患〉資源、S6 條款與預期值表)。依據:[[Projects/CSharp測試比對_計劃]] 設計審 r3 架構對齊席判「擴 `_lint_new_clean_stale` 是第二種做法」,兩份改成各自呼叫同一個函式。編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。呼叫位置原本寫「在 `code-loop check` 的綁定測試路徑呼叫一次」,r1 前掃改成 `_run_bound_tests` 開頭(見下段 ③3)。
- **r1 前掃(2026-12-07):** 照前掃報告 `governance/review-reports/CSharp綁定測試讀結果檔/r1-preflight.md` 折入:
  - ①1 `no-reader` 判法改成先看 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 是不是 int,不是才記、不讀結果夾(範圍 1、S7 條款與預期值表)。
  - ①2 〈介面怎麼改〉補「原因碼」:結果元組加第 7 欄 `reason`、優先序 `no-reader` > `over-limit` > `no-trx` > `not-executed`、按綁定條數計(S5 條款與預期值表補單檔超限、共用一次跑兩列)。
  - ①3 結果檔旗標定名 `reads_trx`(範圍 1、S2、S5)。
  - ①4 〈現況〉讀 C# 結果檔那列刪掉原本那句嚴格解碼欄位的說明(那欄管原始碼檔解碼,`_choice_trx_read` 不用)。
  - ①5 事件另帶頂層 `root`;RETIRE-IF 與〈到期重看〉改成依 `root` 去重、同一 `root` 4 個不同日期。
  - ①6 帳欄位改寫頂層(同 `secs`),全文原本的巢狀寫法改成頂層 `reasons`(範圍 1、S5、預期值表、〈到期重看〉、RETIRE-IF、〈回退〉)。
  - ②1 拿掉「結果夾登記進 lint 工作樹收尾登記、SIGTERM 由收尾登記刪」(那個登記只在 `_lint_wt_begin` 開的模式才有、刪檔不刪夾、單槽);改成 `finally` 刪,SIGTERM、SIGKILL 留下的由一天後的 `_isolated_worktree_sweep` 收(範圍 1、〈實務隱患〉、S6 條款與預期值表)。
  - ②2 摘要的〈要人裁〉項目補十七、十八。
  - ②3 〈用詞與出處〉工作編號改成本篇實際引到的十、十三、十七與前稿三十八,卷證只列 w17。
  - ②4 〈實務隱患〉前三條「已排除」改寫成本篇自己的事實(不比對、不讀 git 物件)。
  - ②5 兄弟計劃 [[Projects/CSharp測試比對_計劃]] 兩處仍寫本篇擴 `_lint_new_clean_stale`,那份暫停待人裁,不改。
  - ②7 兩個微軟文件網址改成 `en-us` 小寫路徑。
  - ③1 `_ran_evidence_check` 新參數從結果夾改成已解析的結果;S6「只解析一次」改成數 `_choice_trx_read` 呼叫次數。
  - ③2 〈回退〉第 2 項補拿掉前綴常數與那一處清理呼叫。
  - ③3 清理呼叫改到 `_run_bound_tests` 開頭、有 C# 綁定才呼叫;`mech_only`、`--skip` 不清(範圍 1、〈實務隱患〉、S6、〈回退〉、上段)。
  - ③4 讀者清單補修正關卡 `cmd_loop_fix_check` 與 `_ran_count`(只讀 `count_re`,C# 列沒有,不受影響)。
  - ③5 升成正式題 O1 交第一輪(借 `_ChoiceCsRun.run` 的實作範圍,牽涉總綱〈要人裁〉第十二項),本段不改那句。
  - ④1 「容器或遠端」「自帶 `--results-directory`」寫明是本篇在 `_choice_cs_no_result` 文字之外另加的兩句、加在 C# 列的結果檔版說明。
  - ④2 〈現況〉與範圍 1 寫全 `run_env` 五個變數;〈實務隱患〉補建置變慢可能撞逾時一條。
  - ④3 PRIOR-ART、範圍 1、S8 寫明重用 `_CHOICE_TREAT_NO_TESTS_HINT`;〈落地順序〉依賴項補它。
  - ④4 〈不做〉`guard kill` 補受影響範圍。
