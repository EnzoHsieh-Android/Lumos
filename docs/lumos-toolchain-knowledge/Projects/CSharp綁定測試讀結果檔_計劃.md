---
type: project
status: todo
created: 2026-12-06
updated: 2026-12-06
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
- **拿不準的與代裁的:** 一律列在總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉(本篇用到的是七、十二、十三;都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核);本篇引到時寫「〈要人裁〉第 N 項」或簡寫「代裁N」。

## 白話

這份修一件事:lumos 替 C# 跑「合約綁的那支測試」時,現在靠看螢幕上的文字判斷有沒有跑到,方案裡有多個測試專案時會誤判成失敗。改成讀 dotnet 自己寫的成績單檔(結果檔)。

## 為什麼

- **綁定測試的尾巴會假紅。** `TreatNoTestsAsError` 在多測試專案的方案裡,只要有一個專案對不到篩選就整個回 1,綁的那支明明通過(工作十實測)。只拿掉尾巴、又遇到不理篩選照印 Passed 的新測試平台會假綠(舊測試平台對不到時沒有 Passed 行,不會),所以拿尾巴與讀結果檔必須同一個提交。

PRIOR-ART: 同 repo 沿用綁定測試閘「跑過的證據」那一層([[Systems/bound-tests-gate]]);讀結果檔整套沿用選擇點 C# 跑法([[Projects/CSharp選擇點回指_計劃]] 那批:語言表的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`,上限、DTD 拒收、筆數上限都照它,不另訂數字;那批是照微軟 dotnet test 與 TRX 記錄器文件寫的);世界解是 dotnet 自帶的 trx 結果檔記錄器,所以結果檔借 dotnet。

RETIRE-IF: `no-trx` 裡新測試平台的專案去重後達 2 個 → 開計劃替它寫專屬內建指令;同一個專案連續 4 次推送被 `no-trx` 擋 → 也開(數字是設計者定)。量法照〈到期重看〉第一行數 `extra.reasons`。

## 現況(讀主線 c555d354e 的 `scripts/lumos` 得到的,實測與讀碼分開標;實作會疊在 [[Projects/CSharp選擇點回指_計劃]] 那批程式之上,那批已有、主線還沒有的另標「選擇點那批」)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 讀 C# 結果檔 | 選擇點那批已有 `_choice_trx_read`:讀資料夾底下所有 `.trx`,單檔上限 `_CHOICE_MERGE_FILE_MAX`(8MB)、合計上限 `_CHOICE_MERGE_TOTAL_MAX`(64MB),拒收 DTD、有巢狀深度與結果筆數上限,壞檔與超限的當作沒有、碰到的上限記在回傳的 `limits`;命中判法 `_choice_cs_bound_hit`(綁定名可帶類別段或命名空間,由 `_test_ref_method` 切出方法段)、沒結果的說明 `_choice_cs_no_result`(對到兩個以上同名類別時要全部執行過才算);語言表 C# 那列(`_CHOICE_LANGS`)的 `run_env` 已帶 `VSTestLogger=trx`、`VSTestResultsDirectory`,經 `_kill_run` 的 `extra_env` 只給子程序;`strict_utf8` 是嚴格解碼 | 讀碼(選擇點那批) |
| C# 綁定測試指令 | `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 讀碼 |
| C# 跑過的證據 | 主控台文字 `Passed:\s*[1-9]`(`_RAN_EVIDENCE["csharp-xunit"]` 的 `re`);讀者 `_ran_evidence_check`、`_ran_evidence_re`(綁定測試跑法拿它當保尾巴的樣式);決定跳不跳過濾冒煙測試的是 `_bound_tests_check`(靠這一列在不在;`cmd_bound_tests` 與 `_codeloop_guard_verdict` 都經它);`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`,`guard kill` 走 `_kill_run`、不經它 | 讀碼;設計審 r1 編排者 grep 重現;設計審 r2 改稿代理讀碼更正讀者清單 |
| 工作十三的補丁 | 補丁已遺失,沒存進卷證;在選擇點那批之上沒驗過。範圍 1 用到的行為已逐條寫進正文,不再照補丁 | 設計審 r1 編排者查卷證與暫存區 2026-12-06 |

## 範圍

1. **綁定測試改讀結果檔,拿掉 `TreatNoTestsAsError`(同一個提交)。** 沿用選擇點那批的跑法與比對(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項)。工作十三第二版補丁已遺失(沒存進卷證、在選擇點那批之上沒驗過),這份不再照補丁,會用到的行為逐條寫在下面。
    - 內建指令改成 `dotnet test --filter FullyQualifiedName~{method}`。
    - **跑法:** 每次跑在一個專用暫存夾(結果夾);環境變數走語言表 C# 那列的 `run_env`(含 `VSTestLogger=trx`、`VSTestResultsDirectory=<結果夾>`),經 `_kill_run` 的 `extra_env` 只給子程序。
    - **讀檔:** 用 `_choice_trx_read` 讀結果夾(單檔 `_CHOICE_MERGE_FILE_MAX` 8MB、合計 `_CHOICE_MERGE_TOTAL_MAX` 64MB,拒收 DTD、巢狀深度與結果筆數上限照它),壞檔、超限的當作沒有。
    - **命中判法:** 用 `_choice_cs_bound_hit` 與 `_test_ref_method`:綁定名可帶類別段或命名空間;比結果檔 `TestMethod` 的 `name` 與類別,不比帶參數的 `testName`,Theory 的資料列與 DisplayName 才不會假紅。綁的那支至少一筆執行過才算跑過(結束碼非 0 照舊先判紅,走不到這一步);略過(NotExecuted)不算。同名跨類別(只綁方法名、結果檔對到兩個以上類別)照 `_choice_cs_no_result` 的讀法:對到的要全部執行過才算,有一個被跳過就判沒證據並教人改綁 `類別.方法`(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項)。整套跑(指令沒有 `{method}`)任一筆執行過就算。
    - **沒結果的說明:** 用 `_choice_cs_no_result`,說明點名結果檔與常見原因;主控台文字不再算數。
    - **超過上限:** 綁的那支在讀得到的結果檔裡沒有證據、而 `_choice_trx_read` 回報碰到上限時,判沒證據,說明含「結果檔超過上限」(`_choice_trx_limit_note`)並教人收窄篩選;不退回看主控台文字(中文語系印的不是 Passed;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七、十三項;S4)。
    - **讀取配套沒部署:** `_choice_trx_read` 依賴 `_secev_tq()` 的 test_quality 配套(取巢狀深度上限),載不到時回空;這時說明要講「結果檔讀取配套沒部署」,原因另給 `no-reader`,不混成 `no-trx`(S7)。
    - **事件原因:** 不新造 `unproven` 事件。`_bound_tests_check`(`cmd_bound_tests` 與 `_codeloop_guard_verdict` 都經它)記 `unfilterable` 那筆時,`_bound_tests_log` 加可選參數 `extra=None`(同既有 `secs`、`calc_secs` 的可選欄位寫法),C# 列帶 `{"lang": "csharp", "reasons": {"no-trx": n, "over-limit": n, "not-executed": n, "no-reader": n}}`;四個原因:`no-trx`(一份可讀的結果檔都沒有)、`over-limit`(碰到上限)、`not-executed`(有結果但綁的那支沒被執行)、`no-reader`(讀取配套沒部署)。到期重看數這個欄位(S5)。
    - **寫死的說明句:** `_bound_tests_check` 裡寫死的「這一支跑完回成功,但它自己的輸出裡看不到有跑過任何測試」,C# 列改印結果檔版說明(`_choice_cs_no_result` 的文字,或上限、配套沒部署的說明),其餘語言照舊。
    - **`TreatNoTestsAsError` 的提醒寫成正式行為:** 消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘印一行提醒(這個尾巴在多專案方案會假紅、建議拿掉),不擋、不替人改指令(S8)。
    - **介面怎麼改:**
      - `_RAN_EVIDENCE["csharp-xunit"]` 那一列保留(`_bound_tests_check` 靠它在不在決定跳不跳過濾冒煙測試),改成帶一個結果檔旗標;`re` 鍵保留給 `_ran_evidence_re` 當保尾巴的樣式(`_kill_run` 的 `keep_re`)用,但不再算證據;`fix_hint` 拿掉教人加尾巴那句。
      - `_ran_evidence_check` 加收方法名與結果夾兩個參數,**預設 None**(其他語言與既有測試不受影響);帶結果檔旗標的列改讀結果夾,其餘語言照舊讀輸出。
      - `_run_bound_tests` 的 `_one` 工作者建結果夾(整套借選擇點那批的 `_ChoiceCsRun.run`),結果夾登記進既有收尾登記 `_LINT_WT_REG`,跑完(含逾時與例外)在 `finally` 刪、SIGTERM 由收尾登記刪,讀結果檔的結果用新的欄位帶回;同一個 `(root, cmd)` 去重時共用同一次跑與同一個結果夾,**結果夾只解析一次**,結果給所有共用它的綁定(不在 `results` 迴圈裡每條綁定各讀一次;S6)。強殺(SIGKILL、休眠判死)留下的結果夾殘骸由既有 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收(系統暫存區同前綴、超過一天、沒有保留標記的目錄;不擴 `_lint_new_clean_stale`、不開前綴元組),在 `code-loop check` 的綁定測試路徑呼叫一次(S6);結果夾前綴給具名常數 `_BOUND_CS_RESULT_PREFIX`(名字照實作定,照鄰居 `_FIX_CHECK_PREFIX` 的形狀,值不得是別的既有前綴的開頭、也不得以別的既有前綴開頭)。[[Projects/CSharp測試比對_計劃]] 範圍 2 的比對暫存夾也呼叫同一個函式、帶它自己的前綴常數,兩份各自呼叫、程式上互不相依。
      - 讀者清單(一起看):`_ran_evidence_check`、`_ran_evidence_re`、`_bound_tests_check`(決定跳不跳過濾冒煙;`cmd_bound_tests` 與 `_codeloop_guard_verdict` 經它);`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`。

2. **文件與圖譜。**
   - 綁定測試舊文字同步改:`Systems/bound-tests-gate` 講跑過證據(`_RAN_EVIDENCE`)、dotnet 尾巴、「這一層不驗跑的是不是正確那一支、不比對測試名」的三行 KEY(C# 改讀結果檔、照 `_choice_cs_bound_hit` 比對方法名與類別);`_ran_evidence_check` 說明裡「不比對測試名」那句;`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處;`_SKELETON_RUN_CMD` 上方「尾巴不能省」的註解改寫。

## 落地順序

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,目前在 csharp-l2b-design 分支)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 落地,這份才開工;這份的範圍是疊在那批之上寫的(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十七項)。現在只做設計,實作等選擇點那批合進主線後才動手;開工的回頭條件見 [[Projects/CSharp測試屬性共用清單_計劃]]〈落地順序〉第一行 REVISIT(這份又要等那份落地)。
- **依賴項**(那批有、主線還沒有):
  - 語言表 `_CHOICE_LANGS` C# 那列的 `run_env`;
  - `_choice_trx_read`,連同 `_choice_cs_bound_hit`、`_choice_cs_no_result`、`_test_ref_method`、`_choice_trx_limit_note`,以及它依賴的 `_secev_tq` 的 test_quality 配套;
  - `_kill_run` 的 `extra_env`;
  - `_ChoiceCsRun`。
- **整體順序:** 選擇點那批合進主線 → [[Projects/CSharp測試屬性共用清單_計劃]] → 這份與 [[Projects/CSharp測試比對_計劃]](兩者互不相依,都依賴共用清單那份);各自的退法見各自的〈回退〉。
- **這份落地時:** 在 `Systems/bound-tests-gate` 用 `lumos decision-add` 記拿掉 `TreatNoTestsAsError` 的翻案(〈舊否決比對〉)。
- **那批被撤回時:** 這份要一起退(〈回退〉)。

## 到期重看

**日期怎麼定:** 下面各行不寫死日期,綁這份落地的事件:它自己的測試 `t_bound_tests_cs_trx_evidence` 出現;`[by:]` 只是條件寫錯時的保底。落地那次推送會被點名,那時把各行改成「上線日加 12 週」的帶日期 REVISIT。**作廢:** 回退時作廢這幾行,寫法是在那一行加 `[closed:日期 理由]`(理由至少 4 個實字;〈回退〉)。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 綁定測試:數治理帳裡 C# 綁定測試 `unfilterable` 事件的 `reasons` 欄位,`no-trx`、`over-limit`、`not-executed`、`no-reader` 各幾次;`no-trx` 裡新測試平台的專案去重後達 2 個就開一份計劃替它寫專屬的內建指令(同 RETIRE-IF)
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 量第一個真實 C# 消費專案綁定測試結果檔的單檔與合計大小;任一次碰到上限就開計劃另訂 VSTest 的上限

## 不做

- **不替新測試平台(Microsoft.Testing.Platform)做專屬指令。** 它不寫 VSTest 的結果檔,這份一律判沒證據並講明。
- **不改 `guard kill`。** 拿掉 `TreatNoTestsAsError` 後,`guard kill` 在「篩選選不到」時基準那一次結束碼是 0,會判成存活而不是沒跑到;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`,讀不到這份的結果檔。退場面:目前只能把綁定測試那一半整半退回,沒有只退 `guard kill` 這一塊的做法。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 開計劃讓 guard kill 的 C# 基準跑也讀結果檔,或證明篩選選不到不會判存活

- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉;其中「測試品質收證吃結果檔」跟這份讀的是同一種結果檔,另開計劃。

## 實務隱患

- 已排除:金流:新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊,也不碰收費或扣款
- 已排除:對外送出:新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:不可逆:新增的比對與讀結果檔沒有,只讀 git 物件、寫自己的暫存夾,正常結束、例外與 SIGTERM 都刪;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 守衛面沒有排除:這份就是改推送前的閘。下面逐條寫。
- **併發。** 同一台機器同時兩次推送時:綁定測試每個工作各一個結果夾(範圍 1),正常結束或丟例外後都不留殘(S6)。同一工作樹兩次 `dotnet test` 互踩 `bin/obj` 是現有行為,這份不處理。比對的暫存夾見 [[Projects/CSharp測試比對_計劃]]。
- **資源。** 結果夾登記進既有收尾,正常結束、例外與 SIGTERM 都刪;強殺留下的殘骸由既有 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收(`code-loop check` 綁定測試路徑呼叫;範圍 1);結果檔讀取沿用 `_choice_trx_read` 的單檔與合計上限,同一個 `(root, cmd)` 只解析一次(範圍 1)。
- **綁定測試:新測試平台一律沒證據。** 處理:說明文字點名這個原因;單一專案的出口是既有旁路 `bound-tests --skip --note`(留痕);專屬指令照 RETIRE-IF 開計劃(REVISIT)。
- **綁定測試:讀取配套沒部署。** `_secev_tq` 的 test_quality 配套載不到時 `_choice_trx_read` 回空;處理:說明講「結果檔讀取配套沒部署」、原因記 `no-reader`(範圍 1,S7)。
- **綁定測試:使用者指令自帶 `--results-directory`。** 結果檔寫到別處,判成沒證據(誤擋)。處理:說明文字叫人拿掉;不替人改指令。
- **綁定測試:使用者指令自帶 `--logger "console;…"`。** 工作十三實測會零份結果檔(誤擋);自帶 `--logger trx` 沒事;html、junit 記錄器沒測。處理:說明文字點名;見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七項。
- **綁定測試:固定 `LogFileName` 加多專案會互相覆蓋。** 處理:內建指令不設檔名,讓 dotnet 自己取;使用者自己設的不管。
- **綁定測試:測試在容器或遠端跑。** 結果檔不在本機暫存夾,判沒證據。處理:說明文字點名。
- **綁定測試:消費專案行為會變。** 已經照舊指令寫進設定的專案不會自動改;舊指令帶尾巴在多專案方案仍會假紅。處理:文件寫一句舊設定怎麼改;閘看到自訂指令含 `TreatNoTestsAsError` 時印一行提醒(範圍 1 的正式行為,S8)。
- **綁定測試:結果檔格式只在 xunit 2.9 驗過。** NUnit、MSTest 的結果檔沒看過。處理:條款 S3 手動驗一次。存在性檢查認不認得 NUnit、MSTest 的測試見 [[Projects/CSharp測試屬性共用清單_計劃]]。
- **綁定測試:同名不同類別。** 只綁方法名、兩個類別有同名方法時,照 `_choice_cs_no_result` 的讀法對到的要全部執行過才算,有一個被跳過就判沒證據,說明教人改綁 `類別.方法`(範圍 1;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項)。
- **綁定測試:結果檔超過上限。** 上限是選擇點那批沿用的數字(單檔 8MB、合計 64MB),大套件整套跑沒量過;碰到時判沒證據、說明講明是上限並教人收窄篩選(範圍 1),回頭條件見到期重看那一行(量真專案結果檔大小)。
- **綁定測試:測試程序當掉時說明講錯原因。** 工作十七:堆疊溢位時 45 筆全過但結果檔總結是失敗。處理:結束碼非 0 時先照既有流程判紅,不走到讀結果檔那一步。

## 用詞與出處

- **工作N**:編排者派的第 N 件子工作,報告與輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w<N>/`(例:工作三十六的報告是 `w36/W36-report.md`,輸出在 `w36/out/`)。本稿引到的有工作八、十、十三、十七、十九、二十二、三十五、三十六,以及這次量收窄的工作五十一。這些在暫存區、會被清(設計審 r1 時工作十、十三、十九、二十二的資料夾已不在,引到它們的依據不可重驗);卷證 `governance/review-reports/CSharp測試守衛/evidence/` 存了工作十七、三十五、三十六、五十一的部分檔。實作時用到的樣本搬進規則包樣本夾當夾具,數字與重跑指令記進 Verification。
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
| 1 沿用選擇點那批的跑法與比對 | 選擇點那批已照微軟文件寫好結果檔跑法(`run_env`)、讀法(`_choice_trx_read`)、命中(`_choice_cs_bound_hit`,對到兩個以上同名類別要全部執行過)與沒結果說明(`_choice_cs_no_result`);同一份結果檔兩套讀法會分岔 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);讀碼:選擇點那批 `scripts/lumos`;https://learn.microsoft.com/en-us/dotnet/Core/tools/dotnet-vstest ;https://learn.microsoft.com/da-dk/dotnet/core/tools/dotnet-test-mtp |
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
- [S2] [scope:1] 當讀 C# 的內建測試指令(`_SKELETON_RUN_CMD` 那列)與 `_RAN_EVIDENCE` 的修法提示時,它們 應 不再教人加 `TreatNoTestsAsError`;叫人拿掉它的提醒不算。 [test:t_bound_tests_cs_skeleton_run_cmd_multi_project]
- [S3] [scope:1] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁的那支通過 應 判綠,綁的名字存在但篩選選不到(例:被 `#if` 排除在編譯外)時 應 判沒證據。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在、綁存在但被 `#if` 排除兩次,把 code-loop check 的輸出與結果檔的 sha256 存進 Verification]
- [S4] [scope:1] 當綁的那支在讀得到的結果檔裡沒有證據、而結果檔碰到 `_choice_trx_read` 的單檔或合計上限時,綁定測試閘 應 判沒證據,說明 應 含「上限」並教人收窄篩選,不得 退回看主控台文字判綠。 [test:t_bound_tests_cs_trx_over_limit]
- [S5] [scope:1] 當 C# 綁定測試證不出跑過、`_bound_tests_check` 記 `unfilterable` 那筆時,事件 應 帶 `extra`,內容是 `{"lang": "csharp", "reasons": {…}}`,`reasons` 的鍵是 `no-trx`、`over-limit`、`not-executed`、`no-reader`,計數跟實際原因相符;不得 另造 `unproven` 事件。 [test:t_bound_tests_cs_unproven_reason]
- [S6] [scope:1] 當綁定測試閘跑 C# 綁定測試時,每個工作 應 有自己的結果夾,跑完、逾時、丟例外或收到 SIGTERM 之後結果夾 應 被刪;同一個 `(root, cmd)` 去重的幾條綁定 應 共用同一次跑與同一個結果夾,結果夾 應 只解析一次;強殺留下、超過一天的同前綴殘骸 應 在下一次 `code-loop check` 綁定測試路徑跑完後被 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收掉;不得 擴充 `_lint_new_clean_stale` 或另開前綴元組。 [test:t_bound_tests_cs_result_dir_per_run]
- [S7] [scope:1] 當 `_secev_tq` 的 test_quality 配套載不到、`_choice_trx_read` 回空時,綁定測試閘 應 判沒證據,說明 應 含「結果檔讀取配套沒部署」,原因 應 記 `no-reader` 而不是 `no-trx`。 [test:t_bound_tests_cs_no_reader]
- [S8] [scope:1] 當消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘 應 印一行提醒建議拿掉,不得 因此擋下或改寫指令;內建指令 應 不帶它。 [test:t_bound_tests_cs_treat_no_tests_hint]
- [S9] [scope:2] 當寫完節點筆記時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時對改到的每一篇各跑一次 lumos lint,再跑一次 lumos doctor,輸出存進 Verification]

## 預期值表

「真、假」是人工判讀的結論;「實測」寫明哪一件工作,「設計」是設計者定的預期。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 結果檔:綁 `M5`,檔裡只有 `M50` 通過;另一份 `M5` 只有 NotExecuted;另一份 `M5` 一筆 Passed | 前兩份沒證據;第三份綠 | 實測 2026-12-05:工作十三補丁裡那支測試(當時叫 `t_csharp_trx_evidence`,補丁已遺失)的檢查項;略過記成 NotExecuted 見工作十七 |
| S1 | 新測試平台的專案:主控台印 Passed: 3,沒有結果檔 | 沒證據;說明點名結果檔 | 實測 2026-12-05:工作十三第一版的假綠 |
| S1 | 結果檔:綁 `FooTests.M5`,檔裡 `Ns.FooTests` 的 `M5` 一筆 Passed;另一份綁 `M5` 而 `ATests.M5` Passed、`BTests.M5` NotExecuted | 前者綠;後者沒證據,說明教人改綁 `類別.方法` | 讀碼:選擇點那批 `_choice_cs_bound_hit`、`_choice_cs_no_result` |
| S1 | 結果檔:綁 `M6`,它是 `[Theory]`,結果檔三筆 `testName` 是 `M6(a: 1)` 這類帶參數的名字、`TestMethod` 的 `name` 是 `M6`;另一支帶 `DisplayName` | 都綠(比 `TestMethod` 的 `name`,不比 `testName`) | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/` 的 11-displayname-by-method、11-nested-deeper-theory(`testName` 帶參數或顯示名,`TestMethod` 的 `name` 是方法名;設計審 r1 確認) |
| S2 | `_SKELETON_RUN_CMD` 的 C# 那列與 `_RAN_EVIDENCE` C# 那列的修法提示 | 都不再教人加 `TreatNoTestsAsError`(叫人拿掉它的提醒,例如自訂指令含它時那一行,不算) | 實測 2026-12-05:工作十(兩個測試專案、篩選只對到一個,帶尾巴回 1) |
| S3 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的綠;綁存在但被 `#if` 排除在編譯外(篩選選不到)的沒證據(NUnit、MSTest 的存在性檢查靠 [[Projects/CSharp測試屬性共用清單_計劃]] S1 認得) | 實測 2026-12-05:工作十三只驗過 xunit 2.9(依據不可重驗);另兩個是待驗 |
| S4 | 自造結果夾:一份 9MB 的 `.trx`(含綁的那支 Passed),超過單檔上限 `_CHOICE_MERGE_FILE_MAX`;主控台照印 Passed | 沒證據;說明含「結果檔超過上限」並教人收窄篩選;不因主控台的 Passed 判綠 | 設計(代裁十三;上限沿用選擇點那批) |
| S5 | 自造四次:結果夾空的;結果檔超過上限;結果檔有、綁的那支只有 NotExecuted;讀取配套載不到 | 四次 `unfilterable` 事件的 `extra.reasons` 依序在 `no-trx`、`over-limit`、`not-executed`、`no-reader` 各計 1 | 設計(到期重看要數的欄位;設計審 r2 整合席:不另造事件) |
| S6 | 自造:兩條綁定共用同一個整套跑指令;另一條綁定的工作逾時;另一條丟例外;另一次跑到一半送 SIGTERM | 共用的兩條只跑一次、同一個結果夾、結果夾只解析一次;逾時、例外、SIGTERM 那三次結果夾都被刪 | 設計(設計審 r1 資源席、整合席;設計審 r2 資源席) |
| S6 | 自造:系統暫存區放一個超過一天、這份結果夾前綴的殘骸夾,然後跑一次 `code-loop check` 的綁定測試路徑 | 跑完殘骸夾被 `_isolated_worktree_sweep` 刪掉;不碰別的前綴、不碰一天內的同前綴夾 | 設計(設計審 r2 資源席:強殺時收尾不跑;改用既有函式照 [[Projects/CSharp測試比對_計劃]] 設計審 r3 架構對齊席) |
| S7 | 自造:讓 `_secev_tq()` 回 None,跑一次 C# 綁定測試 | 判沒證據;說明含「結果檔讀取配套沒部署」;`extra.reasons` 的 `no-reader` 計 1、`no-trx` 是 0 | 讀碼:選擇點那批 `_choice_trx_read` 依賴 `_secev_tq`(設計審 r2 編排者重現) |
| S8 | 消費專案設定的 C# 指令是 `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 印一行提醒建議拿掉;判定照讀結果檔,不因提醒擋下 | 設計(設計審 r2 回滾席:原本只在回退清單提到這個提醒) |
| S9 | 改到的節點筆記 | `lumos lint` 0 問題;`lumos doctor` 沒有新增項 | 設計(收工慣例) |

## 回退

- **綁定測試那一半(整段退),逐項(跟比對那一半對等):**
  1. 還原內建指令(加回尾巴)與證據表 `_RAN_EVIDENCE["csharp-xunit"]` 那一列(一個提交)。不能只還原一半:只加回尾巴會回到多專案假紅;只拿掉讀結果檔,遇到新測試平台不理篩選照印 Passed 時會假綠(舊測試平台對不到時沒有 Passed 行,不會;依據是工作十、十三,已不可重驗);
  2. 拿掉 `_ran_evidence_check` 的兩個新參數、`_run_bound_tests` 的結果夾、`_bound_tests_log` 的 `extra` 與 C# 列的結果檔版說明;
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
| S6 | S46 | 原 S46 拆兩半:殘骸清理只留 `code-loop check` 那一處;`lumos test-guard` 那一處到 [[Projects/CSharp測試比對_計劃]] S40 |
| S7 | S51 |  |
| S8 | S52 |  |
| S9 | S32 | 原 S32 是兩份都有的收工條款,[[Projects/CSharp測試比對_計劃]] S29 另有一份 |

## 審計修正紀錄

拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06),之前的修正紀錄見總綱。

- **開審前排乾(2026-12-07):** 強殺殘骸清理從「擴充 `_lint_new_clean_stale` 認得結果夾前綴」改成呼叫既有 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)`(範圍 1、〈實務隱患〉資源、S6 條款與預期值表)。依據:[[Projects/CSharp測試比對_計劃]] 設計審 r3 架構對齊席判「擴 `_lint_new_clean_stale` 是第二種做法」,兩份改成各自呼叫同一個函式。編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。
