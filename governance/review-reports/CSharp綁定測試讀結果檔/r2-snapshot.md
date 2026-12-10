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
  - Systems/guard-kill
related:
  - "[[Projects/CSharp測試守衛_計劃]]"
  - "[[Projects/CSharp測試屬性共用清單_計劃]]"
  - "[[Projects/CSharp測試比對_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp綁定測試讀結果檔_計劃

(第 3 層定稿草稿,拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06)。這份以 [[Projects/CSharp選擇點回指_計劃]] 那批程式與 [[Projects/CSharp測試屬性共用清單_計劃]] 先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做一件事。** C# 綁定測試「有沒有真的跑過、綁的那支有沒有通過」改讀結果檔(借選擇點那批語言表的環境變數、讀結果檔與比對那幾支函式,結果夾自己建),同時拿掉內建指令尾巴的 `TreatNoTestsAsError`。(推送前的測試防竄改比對認 C# 拆到 [[Projects/CSharp測試比對_計劃]];存在性檢查認 NUnit、MSTest 拆到 [[Projects/CSharp測試屬性共用清單_計劃]]。)
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 先落地;依賴項見〈落地順序〉。
- **依據:** 綁定測試的 18 種情況 88 份結果檔(工作十、十三、十七)。每個數字的樣本大小與限制在〈依據來源〉;工作十、十三的原始資料夾已不在,那幾列依據不可重驗(卷證只存了工作十七的部分檔)。
- **拿不準的與代裁的:** 一律列在總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉(本篇用到的是七、十二、十三、十七、十八;都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核);本篇引到時寫「〈要人裁〉第 N 項」或簡寫「代裁N」。

## 白話

這份修一件事:lumos 替 C# 跑「合約綁的那支測試」時,現在靠看螢幕上的文字判斷有沒有跑到,方案裡有多個測試專案時會誤判成失敗。改成讀 dotnet 自己寫的成績單檔(結果檔)。

## 為什麼

- **綁定測試的尾巴會假紅。** `TreatNoTestsAsError` 在多測試專案的方案裡,只要有一個專案對不到篩選就整個回 1,綁的那支明明通過(工作十實測)。只拿掉尾巴、又遇到不理篩選照印 Passed 的新測試平台會假綠(舊測試平台對不到時沒有 Passed 行,不會),所以拿尾巴與讀結果檔必須同一個提交。

PRIOR-ART: 同 repo 沿用綁定測試閘「跑過的證據」那一層([[Systems/bound-tests-gate]]);讀結果檔借選擇點 C# 那批的零件([[Projects/CSharp選擇點回指_計劃]]:語言表的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`,上限、DTD 拒收、筆數上限都照它,不另訂數字;那批是照微軟 dotnet test 與 TRX 記錄器文件寫的),跑一次與結果夾照主線 `_run_bound_tests` 的 `_one` 自己做;原因碼不改結果元組、照 `_spec_gate_judge_items` 已在用的 `tails` 旁路字典帶;「跑過且通過」照 VSTest 結果檔記錄器的 TestOutcome 列舉只認 Passed;世界解是 dotnet 自帶的 trx 結果檔記錄器,所以結果檔借 dotnet。

RETIRE-IF: 上線 12 週後(落地那次照〈到期重看〉換成的日期)從接上的 C# 消費專案治理帳抽 C# 綁定測試的 `unfilterable` 事件(按「專案+平台根+提交」去重,最多 20 筆,不足就全看),人逐筆判是誤擋(綁的那支其實跑過且通過)還是真擋;誤擋多於真擋 → 照〈回退〉把讀結果檔這一半整半退回(數字是設計者定)。

## 現況(讀主線 c555d354e 的 `scripts/lumos` 得到的,實測與讀碼分開標;實作會疊在 [[Projects/CSharp選擇點回指_計劃]] 那批程式之上,那批已有、主線還沒有的另標「選擇點那批」)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 讀 C# 結果檔 | 選擇點那批已有 `_choice_trx_read`:讀資料夾底下所有 `.trx`,單檔上限 `_CHOICE_MERGE_FILE_MAX`(8MB)、合計上限 `_CHOICE_MERGE_TOTAL_MAX`(64MB),拒收 DTD、有巢狀深度與結果筆數上限,壞檔與超限的當作沒有、碰到的上限記在回傳的 `limits`;命中判法 `_choice_cs_bound_hit`(綁定名可帶類別段或命名空間,由 `_test_ref_method` 切出方法段)、沒結果的說明 `_choice_cs_no_result`(對到兩個以上同名類別時要全部執行過才算);語言表 C# 那列(`_CHOICE_LANGS`)的 `run_env` 帶五個變數:`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`、`VSTestLogger=trx`、`VSTestResultsDirectory`,經 `_kill_run` 的 `extra_env` 只給子程序 | 讀碼(選擇點那批) |
| C# 綁定測試指令 | `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 讀碼 |
| C# 跑過的證據 | 主控台文字 `Passed:\s*[1-9]`(`_RAN_EVIDENCE["csharp-xunit"]` 的 `re`);讀者 `_ran_evidence_check`、`_ran_evidence_re`(綁定測試跑法拿它當保尾巴的樣式);決定跳不跳過濾冒煙測試的是 `_bound_tests_check`(靠這一列在不在;`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check`(在隔離工作樹裡跑)都經它);`_ran_count` 也讀 `_RAN_EVIDENCE`,但只讀 `count_re`;`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`,`guard kill` 走 `_kill_run`、不經它 | 讀碼;設計審 r1 編排者 grep 重現;設計審 r2 改稿代理讀碼更正讀者清單;r1 前掃補修正關卡與 `_ran_count` |
| 跑一次與結果元組 | 主線 `_run_bound_tests` 的 `_one` 呼叫 `_kill_run(..., keep_re=<_ran_evidence_re 的樣式>, started=procs)`,同時跑時子程序經 `_BtProcs` 登記,一支出錯或 Ctrl-C 由 `_BtProcs.reap` 收掉同批的程序群組;C# 那列的 `_ran_evidence_re` 回 `Passed:\s*[1-9]`,`_kill_cap` 拿它在輸出太長要截斷時保住那一行;結果元組是 `(node, plat, method, verdict, detail, secs)`,`_spec_gate_judge_items` 與 `_bound_tests_check` 都照六個值拆,`_spec_gate_judge_items` 另用 `tails` 旁路字典收輸出尾巴;逾時記 `red`「超時」、`_bound_tests_check` 當紅擋 | 讀碼;設計審 r1 編排者重現 |
| 工作十三的補丁 | 補丁已遺失,沒存進卷證;在選擇點那批之上沒驗過。範圍 1 用到的行為已逐條寫進正文,不再照補丁 | 設計審 r1 編排者查卷證與暫存區 2026-12-06 |

## 範圍

1. **綁定測試改讀結果檔,拿掉 `TreatNoTestsAsError`(同一個提交)。** 借選擇點那批的零件判讀結果檔(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項),跑一次與結果夾照主線自己的做法。工作十三第二版補丁已遺失(沒存進卷證、在選擇點那批之上沒驗過),這份不再照補丁,會用到的行為逐條寫在下面。
    - 內建指令改成 `dotnet test --filter FullyQualifiedName~{method}`。
    - **借什麼、不借什麼:** 只借語言表 C# 那列的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`,以及判定表要用到的 `_choice_trx_limit_note` 與 `_CHOICE_TRX_NOT_FAILED`(結果不是 Passed、也不是 NotExecuted 的算失敗,同選擇點那批的分法)。選擇點那批包好的「跑一次」不借:〈要人裁〉第十二項的代裁清單不含它;它的建構參數(期限、放結果夾的隔離工作樹暫存夾、工作樹)是 choice-kill 的概念;要它帶 `started`、自訂前綴與這裡的 `keep_re` 等於改別人的函式(名字與四處對不上的細節見〈審計修正紀錄〉r1 組一)。
    - **分工:** 選擇點那批的結果夾放在隔離工作樹的上層暫存夾、跟著工作樹收;綁定測試的結果夾在系統暫存區、靠同前綴清理收。生命週期不同,所以各建各的;把結果目錄填進環境變數的方式兩邊相同,都是照語言表同一個欄位(`run_env` 裡值為 `None` 的那個變數)填這一次的結果夾。
    - **跑法:** `_run_bound_tests` 的 `_one` 對 C# 那列(`_RAN_EVIDENCE` 那列帶 `read_results`)每次跑先用 `tempfile.mkdtemp(prefix=_BOUND_CS_RESULT_PREFIX)` 建一個結果夾;環境變數照抄 `run_env`、把值為 `None` 的那個(`VSTestResultsDirectory`)填成這個夾,五個照帶(`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`、`VSTestLogger=trx`、`VSTestResultsDirectory=<結果夾>`;前三個跟選擇點那批一致,理由是多專案並行建置互踩;變慢的代價見〈實務隱患〉);呼叫 `_kill_run(cmd, root, timeout, keep_re=<_ran_evidence_re 對 C# 那列回的樣式>, extra_env=<上面那份>, started=procs)`,子程序照舊經 `_BtProcs` 登記;`finally` 刪夾。`keep_re` 是 `_ran_evidence_re` 對 C# 那列回的 `Passed:\s*[1-9]`(`re` 鍵):新判法不再拿它算證據,只用來在輸出太長要截斷時把 dotnet 的摘要行留在尾巴裡給人看。
    - **只讀一次、什麼時候不讀:** 有 C# 綁定要跑時,`_run_bound_tests` 進入工作迴圈前判一次讀取配套在不在(`getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 是不是 int;`_choice_trx_read` 載不到配套時回的空結果跟「結果夾真的沒有 `.trx`」一模一樣,所以要先看),結果傳給各工作,工作執行緒裡不再呼叫 `_secev_tq()`(S7)。`_one` 只在三件事都成立時讀:沒逾時、結束碼是 0(非 0 已判紅,不讀)、配套在;讀就用 `_choice_trx_read` 讀一次(單檔 `_CHOICE_MERGE_FILE_MAX` 8MB、合計 `_CHOICE_MERGE_TOTAL_MAX` 64MB,拒收 DTD、巢狀深度與結果筆數上限照它,壞檔、超限的當作沒有),解析結果在刪夾之前帶回。同一個 `(root, cmd)` 去重的幾條綁定共用同一次跑、同一個結果夾與同一份解析結果(S6)。
    - **判定表(一處、一個函式):** 新增一個函式(名字照實作定,例如 `_bound_cs_judge`)同時產生判定、原因碼與說明文字;輸入是讀取配套在不在、`_choice_trx_read` 的回傳(`files`、`rows`、`limits`)與綁定名,命中的筆由它呼叫 `_choice_cs_bound_hit` 算。逾時與結束碼非 0 在進表之前照舊判紅,不進表。照下面順序,先中的為準:
      1. 讀取配套沒部署 → 沒證據,原因碼 `no-reader`,說明講「結果檔讀取配套沒部署」並教人 `lumos update`(S7)。
      2. 命中的筆裡有一筆不是 Passed、也不是 NotExecuted → **紅**(不是原因碼),說明「結果檔記綁的那支沒通過」;結束碼是 0 也一樣(指令被 `| tail`、`|| true` 吞掉結束碼時才會走到)。只認 Passed 是「跑過且通過」,其他值不逐一列舉(S1)。
      3. 命中的筆算得到執行過(照 `_choice_cs_no_result` 的讀法:只綁方法名而對到兩個以上類別時要全部執行過,否則任一筆執行過)→ 綠;走到這列時執行過的就是 Passed。
      4. `limits` 不是空的(碰到上限,而讀得到的結果裡綁的那支沒有判綠或判紅的筆)→ 沒證據,原因碼 `over-limit`(S4)。
      5. `files` 是 0(結果夾裡一份可解析的結果檔都沒有)→ 沒證據,原因碼 `no-trx`。
      6. 有可解析的結果檔,但綁的那支一筆都沒有(含整份零筆:篩選打錯、`#if` 排除、混合方案裡綁在新測試平台專案的那支都落這裡)→ 沒證據,原因碼 `no-match`。**`no-match` 不算新測試平台訊號**(新測試平台是零份結果檔,落 `no-trx`)。
      7. 綁的那支有筆、全部是 NotExecuted(含同名跨類別有被跳過的)→ 沒證據,原因碼 `not-executed`。
      說明文字:除了 `no-reader` 是本篇自己的一句,其餘都用 `_choice_cs_no_result` 的文字(它帶上限那句 `_choice_trx_limit_note`),再接原因碼對應的修法:`over-limit` 教收窄篩選、`no-trx` 教拿掉自帶的 `--logger`、`--results-directory` 並另加「測試在容器或遠端跑」一句、`no-match` 教核對綁定名(巢狀類別寫 `外層+內層.方法` 或 `內層.方法`)、`not-executed` 教看跳過條件或改綁 `類別.方法`。原因碼由這張表給,說明文字由同一個函式用同一份讀取結果組,不另判一次。
    - **比對用的綁定名:** 交給 `_choice_cs_bound_hit`、`_choice_cs_no_result` 之前,判定表把綁定名裡的 `+` 換成 `.`(巢狀類別的類別全名用 `+` 接,`_choice_cs_bound_hit` 切結果檔的類別用 `.` 與 `+`、切綁定名只用 `.`);篩選仍用原綁定名。所以 `外層+內層.方法` 篩得到也比得中;`外層.內層.方法` 篩選對不到(dotnet 的全名是 `外層+內層.方法`),落 `no-match`,說明教人改寫(〈實務隱患〉)。
    - **整套跑:** 指令沒有 `{method}` 時也走同一張表:綁的那支要有命中且通過才綠,沒命中照 `no-match`;不再是「任一筆執行過就算」。
    - **超過上限:** 不退回看主控台文字(中文語系印的不是 Passed;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七、十三項;S4)。
    - **事件原因:** 不新造 `unproven` 事件。`_bound_tests_check`(`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check` 都經它)記 `unfilterable` 那筆時,`_bound_tests_log` 加可選參數 `extra=None`,逐鍵寫進帳的頂層欄位,同既有 `secs`、`calc_secs` 直接寫頂層的寫法(不巢狀成 `extra` 一欄)。這一筆裡有 C# 綁定證不出時帶兩欄:`lang`(值固定 `"csharp"`)與 `cs_reasons`(按平台根分的計數:`{"<平台根>": {"<原因碼>": 次數}}`;平台根是相對 repo 的路徑、用 `/` 分隔,等於 repo 根時寫 `.`;原因碼是判定表的 `no-reader`、`over-limit`、`no-trx`、`no-match`、`not-executed` 五個,只寫出現過的)。不另帶 `root` 欄:平台根就是 `cs_reasons` 的鍵,一筆裡有幾個根各自帶自己的計數。同批裡非 C# 的證不出(其他語言的跑過證據、過濾探針)不進 `cs_reasons`、也不讓 `lang` 出現,照舊只進 `nodes` 與 `note`;整批沒有 C# 綁定證不出時兩欄都不寫。欄名用 `cs_reasons` 不用 `reasons`:別處 `ck` 記錄已有一個清單形狀的 `reasons`。計數單位是綁定條數:共用同一次跑的幾條各計一次(S5)。
    - **寫死的說明句:** `_bound_tests_check` 裡寫死的「這一支跑完回成功,但它自己的輸出裡看不到有跑過任何測試」,C# 列改印判定表給的說明(含原因碼對應的修法),其餘語言照舊。`cmd_bound_tests` 與 `code-loop check`(`_cl_say_bound`)在 `unfilterable` 時另印的通用那句「設定檔在 `test.run_cmd`」只在有非 C# 的證不出、或 C# 的原因碼有 `no-trx` 時印;其餘 C# 原因的修法已在說明裡(S10)。
    - **`TreatNoTestsAsError` 的提醒寫成正式行為:** 消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘提醒一行(平台名加「這個尾巴在多測試專案的方案裡,篩選對不到的那個專案會回 1,綁的那支通過也判紅;結果檔已經判得出有沒有跑到,建議從 `test.run_cmd` 拿掉」),本篇另寫一個常數(名字照實作定,例如 `_BOUND_CS_TREAT_NO_TESTS_HINT`),以「提醒:」開頭;不重用選擇點那批的提醒(它講 choice-kill 的「基準」,理由見〈審計修正紀錄〉r1 組七)。印出點:`_bound_tests_check` 的回傳字典多一個 `hints` 清單帶這一行(每個帶尾巴的 C# 平台一行),三個呼叫端照它們現在各自的印法出去——`cmd_bound_tests` 不帶 `--json` 時印到標準輸出(跟它既有的「提醒:」行同一個通道),帶 `--json` 時只放在 JSON 的 `hints` 欄、不另印到標準輸出;`code-loop check` 由 `_cl_say_bound` 在各狀態都印到標準輸出,推送前掛鉤放行時靠「提醒」這個詞轉印(`_cl_ok_forward_re`);修正關卡把它併進自己的 `notes`。不擋、不替人改指令(S8)。
    - **規格閘與修正關卡第 4 項:** `_spec_gate_verdict` 遇到 `unproven` 原本回固定句「弱證據:一支都沒跑到(匯入錯、檔名錯、環境缺?)」,把原因丟掉。C# 判定表給的說明前面加一個固定標記(名字照實作定,照 `_NAME_COLLISION_TAG` 的寫法),`_spec_gate_verdict` 看到 `detail` 以這個標記開頭就回「弱證據:」接那段說明,不蓋成固定句;修正關卡第 4 項經 `_spec_gate_judge_items` 走同一條(S10)。
    - **介面怎麼改:**
      - `_RAN_EVIDENCE["csharp-xunit"]` 那一列保留(`_bound_tests_check` 靠它在不在決定跳不跳過濾冒煙測試),改成帶結果檔旗標,鍵名 `read_results`(值 `True`;跟選擇點那批語言表 `_CHOICE_LANGS` 同一個概念的鍵同名;S2、S5 用同一個名字);`re` 鍵保留給 `_ran_evidence_re` 當保尾巴的樣式(`_kill_run` 的 `keep_re`)用,那一列加註「不再算證據」;`fix_hint` 拿掉教人加尾巴那句。
      - `_ran_evidence_check` 加收方法名與「已解析的結果」(`_choice_trx_read` 的回傳)兩個參數,**預設 None**(其他語言與既有測試不受影響);帶 `read_results` 的列一律交給判定表、不讀主控台文字,回 `(判定是不是綠, 說明)`;已解析的結果是 None(沒有讀過)時判沒證據,說明與原因碼同 `no-reader`。它不收結果夾路徑、自己不讀檔(結果夾在 `_one` 裡就刪了,`results` 迴圈走到時已經不在)。`_run_bound_tests` 的 `results` 迴圈對 C# 那列直接叫判定表(要拿到紅與原因碼),其餘語言照舊經 `_ran_evidence_check`。
      - `_run_bound_tests` 的 `_one` 照上面〈跑法〉建結果夾、跑、在刪夾之前讀一次,`_one` 回傳在 `_kill_run` 的四個值之後多帶解析結果(沒讀時是 None),所以 `seen[key]` 那處從拆四個值改成五個(只在 `_run_bound_tests` 裡面);結果夾在 `finally` 刪(正常結束、逾時、例外都走這裡)。SIGTERM、SIGKILL、休眠判死,以及同時跑時 Ctrl-C 或某支出錯(工作執行緒是 daemon,主流程收尾後就往外丟,工作執行緒的 `finally` 跟直譯器結束搶時間,不保證跑到),留下的結果夾一律由一天後的 `_isolated_worktree_sweep` 收(下一句),不另裝訊號處理、不登記進別的收尾登記。同一個 `(root, cmd)` 去重時共用同一次跑與同一個結果夾,**結果夾只讀一次**,結果給所有共用它的綁定(`results` 迴圈裡不再讀檔;S6)。這些情況留下的結果夾殘骸由既有 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收(系統暫存區同前綴、超過一天、沒有保留標記的目錄;不擴 `_lint_new_clean_stale`、不開前綴元組);呼叫位置在 `_run_bound_tests` 開頭,這一次要跑的綁定裡有 C# 的才呼叫一次——`code-loop check`、修正關卡、規格閘判斷三條路徑都經它;`mech_only`、`--skip` 這類不跑綁定測試的路徑就不清,殘骸等下一次有跑時收(S6);結果夾前綴給具名常數 `_BOUND_CS_RESULT_PREFIX`(名字照實作定,照鄰居 `_FIX_CHECK_PREFIX` 的形狀,值不得是別的既有前綴的開頭、也不得以別的既有前綴開頭)。[[Projects/CSharp測試比對_計劃]] 範圍 2 的比對暫存夾也呼叫同一個函式、帶它自己的前綴常數,兩份各自呼叫、程式上互不相依。
      - **原因碼走旁路字典,不改結果元組:** 結果元組維持 `(node, plat, method, verdict, detail, secs)` 六個值。仿 `_spec_gate_judge_items` 已在用的 `tails` 旁路字典,`_run_bound_tests` 多一個選填參數 `reasons=None`(名字照實作定),給一個字典就在 `results` 迴圈對 C# 證不出的那幾條填 `{(node, plat, method): 原因碼}`;不給不填。只有 `_bound_tests_check` 傳它,再用平台設定的 `root` 把原因碼按平台根加總成 `cs_reasons`。原因碼由判定表給(優先序就是表的順序:`no-reader` > `over-limit` > `no-trx` > `no-match` > `not-executed`;單檔 9MB 超限、讀到的檔數為 0 時記 `over-limit`,不記 `no-trx`)。
      - 讀者清單(一起看):`_ran_evidence_check`、`_ran_evidence_re`、`_bound_tests_check`(決定跳不跳過濾冒煙;`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check` 經它,修正關卡在隔離工作樹裡跑);`_ran_count` 也讀 `_RAN_EVIDENCE`,但只讀 `count_re`,C# 那列沒有這個鍵,加 `read_results` 不影響它;`_run_bound_tests` 的呼叫端是規格閘判斷(`_spec_gate_judge_items`;規格閘條款、相依回歸與修正關卡第 4 項都經它)與 `_bound_tests_check`,兩者都照六個值拆結果元組,元組形狀不變所以兩處拆包與 `_run_bound_tests` 裡「平台沒設指令」那一列的組法都不用改——這樣做是為了不讓規格閘與修正關卡第 4 項跟著動(只有 `_spec_gate_verdict` 為了帶原因多認一個標記);`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`。

2. **文件與圖譜。**
   - 綁定測試舊文字同步改:`Systems/bound-tests-gate` 講跑過證據(`_RAN_EVIDENCE`)、dotnet 尾巴、「這一層不驗跑的是不是正確那一支、不比對測試名」的三行 KEY(C# 改讀結果檔、照 `_choice_cs_bound_hit` 比對方法名與類別);`_ran_evidence_check` 說明裡「不比對測試名」那句;`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處;`Systems/測試假綠形態` 反向型四把 C# 的證據列成 `Passed: 1`、天花板段寫「它證的是有東西跑過,不是跑的是你要的那一支」,這兩處對 C# 不再成立,改成指回 [[Systems/bound-tests-gate]];`_SKELETON_RUN_CMD` 上方「尾巴不能省」的註解改寫;`_RAN_EVIDENCE` C# 那列的 `re` 加註不再算證據(只當保尾巴的樣式)。
   - 選擇點那批 C# 跑法的說明在 `Systems/guard-kill`(選擇點那批的 WHY 行,`Systems/csharp規則包` 的跑法欄指過去);在那裡補一句「綁定測試閘是 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result` 的第二個使用者(只借讀法與比對,跑一次與結果夾自己做)」,並改掉同一行裡「合約測試閘逐字不變」那句(合約測試閘從此也帶 `run_env`)。

## 落地順序

- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,目前在 csharp-l2b-design 分支)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 落地,這份才開工;這份的範圍是疊在那批之上寫的(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十七項)。現在只做設計,實作等選擇點那批合進主線後才動手;開工的回頭條件見 [[Projects/CSharp測試屬性共用清單_計劃]]〈落地順序〉第一行 REVISIT(這份又要等那份落地)。
- **依賴項**(那批有、主線還沒有):
  - 語言表 `_CHOICE_LANGS` C# 那列的 `run_env`;
  - `_choice_trx_read`,連同 `_choice_cs_bound_hit`、`_choice_cs_no_result`、`_test_ref_method`、`_choice_trx_limit_note`、`_CHOICE_TRX_NOT_FAILED`,以及它依賴的 `_secev_tq` 的 test_quality 配套;
  - `_kill_run` 的 `extra_env`。
  - 選擇點那批包好的「跑一次」與判「這個平台開不開選擇點跑法」的那支都不依賴(後者靠設定檔明寫判語言,綁定測試的 C# 判定是平台的 profile 名、含舊式預設,兩者不同;名字見〈審計修正紀錄〉r1 組一)。
- **整體順序:** 選擇點那批合進主線 → [[Projects/CSharp測試屬性共用清單_計劃]] → 這份與 [[Projects/CSharp測試比對_計劃]](兩者互不相依,都依賴共用清單那份);各自的退法見各自的〈回退〉。
- **這份落地時:** 在 `Systems/bound-tests-gate` 用 `lumos decision-add` 記拿掉 `TreatNoTestsAsError` 的翻案(〈舊否決比對〉)。
- **那批被撤回時:** 這份要一起退(〈回退〉)。

## 到期重看

**日期怎麼定:** 下面各行不寫死日期,綁這份落地的事件:它自己的測試 `t_bound_tests_cs_trx_evidence` 出現;`[by:]` 只是條件寫錯時的保底。落地那次推送會被點名,那時把各行改成「上線日加 12 週」的帶日期 REVISIT。**作廢:** 回退時作廢這幾行,寫法是在那一行加 `[closed:日期 理由]`(理由至少 4 個實字;〈回退〉)。

**量法(下面各行共用):** 事件在接上的 C# 消費專案各自的治理帳(`docs/.governance-log.jsonl`),工具鏈沒有跨專案彙整的指令,到期時人逐個專案數;數 C# 綁定測試 `unfilterable` 事件的頂層 `cs_reasons`,去重鍵是「專案+平台根」;同一個提交(事件的 `commit` 欄)的重跑(低風險轉高風險時 `_codeloop_guard_verdict` 會再跑一次)只算一次。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 綁定測試:照上面量法數 `cs_reasons` 裡 `no-reader`、`over-limit`、`no-trx`、`no-match`、`not-executed` 各幾次;帶 `no-trx` 的「專案+平台根」達 2 個、人工確認那兩個是新測試平台,或同一個「專案+平台根」在 4 個不同日期都有 `no-trx`,就開一份計劃替新測試平台寫專屬的內建指令(`no-match` 不算這個訊號;數字是設計者定)
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 照 RETIRE-IF 抽樣判誤擋與真擋;誤擋多於真擋就照〈回退〉退回讀結果檔這一半
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 量第一個真實 C# 消費專案綁定測試結果檔的單檔與合計大小;任一次碰到上限就開計劃另訂 VSTest 的上限
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 對一個大型 C# 方案(多個測試專案)量一次帶 `run_env` 與不帶的冷建置加跑測試耗時,修正關卡那種新建工作樹的冷建置也量;單支會超過 `LUMOS_TEST_TIMEOUT`(180 秒)就開計劃調 C# 的逾時或重用建置
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 查接上的 C# 消費專案有沒有測試專案把 `.trx` 夾具複製進結果夾(MSTest 的 DeploymentItem,或測試程式自己往結果目錄寫檔);有就開計劃讓讀結果檔只認根元素是 VSTest 命名空間的 `TestRun`

## 不做

- **不替新測試平台(Microsoft.Testing.Platform)做專屬指令。** 它不寫 VSTest 的結果檔,這份一律判沒證據並講明(整個方案都是它時記 `no-trx`;跟 VSTest 專案混在同一個方案時,VSTest 專案照寫結果檔,綁在它專案的那支記 `no-match`)。
- **不改 `guard kill`。** 拿掉 `TreatNoTestsAsError` 後,`guard kill` 在「篩選選不到」時基準那一次結束碼是 0,會判成存活而不是沒跑到;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`,讀不到這份的結果檔。受影響範圍:`guard kill` 跑的是消費專案設定裡的 `run_cmd`,只有用內建骨架、或照 S2 改過指令(拿掉尾巴)的專案受影響;設定裡自訂指令還帶尾巴的專案不受影響。退場面:目前只能把綁定測試那一半整半退回,沒有只退 `guard kill` 這一塊的做法。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 開計劃讓 guard kill 的 C# 基準跑也讀結果檔,或證明篩選選不到不會判存活

- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉;其中「測試品質收證吃結果檔」跟這份讀的是同一種結果檔,另開計劃。

## 實務隱患

- 已排除:金流:本篇不比對、不讀 git 物件,新增的只是讀結果檔與寫自己的結果夾,都不碰收費或扣款;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:對外送出:新增的讀結果檔與寫結果夾都在本機;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:不可逆:本篇不比對、不讀 git 物件,新增的是讀結果檔與寫自己的結果夾;結果夾正常結束、逾時、例外在 `finally` 刪,SIGTERM、SIGKILL、同時跑時 Ctrl-C 或出錯留下的由一天後的 `_isolated_worktree_sweep` 收,都只是暫存區的殘骸;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 守衛面沒有排除:這份就是改推送前的閘。下面逐條寫。
- **併發。** 同一台機器同時兩次推送時:綁定測試每個工作各一個結果夾(`mkdtemp` 各自唯一;範圍 1),清理只刪超過一天的同前綴夾,兩次推送不會互刪。同時跑(`bound_tests.parallel` 大於 1)時 C# 的 dotnet 子程序照舊經 `_kill_run` 的 `started` 登記進 `_BtProcs`,一支丟例外或 Ctrl-C 時同批的程序群組被收掉(S6)。同一工作樹兩次 `dotnet test` 互踩 `bin/obj` 是現有行為,這份不處理。比對的暫存夾見 [[Projects/CSharp測試比對_計劃]]。
- **資源。** 結果夾正常結束、逾時、例外在 `finally` 刪;同時跑時 Ctrl-C 或某支出錯,工作執行緒是 daemon、主流程收尾後就往外丟,工作執行緒的 `finally` 不保證跑到(每次最多留同時跑的條數那麼多個夾)。這種與 SIGTERM、SIGKILL、休眠判死留下的結果夾,一律由一天後的 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收(`_run_bound_tests` 開頭、這次要跑的綁定有 C# 才呼叫;`mech_only`、`--skip` 不跑就不清,殘骸等下一次有跑時收;範圍 1);結果檔讀取沿用 `_choice_trx_read` 的單檔與合計上限,同一個 `(root, cmd)` 只讀一次,結束碼非 0、逾時、配套不在時不讀(範圍 1)。
- **綁定測試:建置變慢可能先撞逾時。** `run_env` 關掉編譯器伺服器與節點重用(`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`),每次建置變慢,單支逾時(`LUMOS_TEST_TIMEOUT` 預設 180 秒)、整套逾時(`_BOUND_TESTS_WHOLE_SUITE_TIMEOUT` 600 秒)可能先到;修正關卡在新建的隔離工作樹裡跑,每次都是冷建置,更容易撞到。逾時照既有判法判紅「超時」,高風險推送照紅擋下;出口是 `--skip --note`(整道閘、這一次,見〈回退〉的單一平台出口)。處理:五個變數照帶,跟選擇點那批一致(理由是多專案並行建置互踩)。關掉重用後慢多少沒量過,量測見〈到期重看〉量冷建置那一行。
- **綁定測試:新測試平台一律沒證據。** 處理:說明文字點名這個原因;混合方案裡綁在新測試平台專案的那支落 `no-match`,說明照 `no-match` 那句(〈不做〉);只有某個平台過不去時的出口是拿掉那個平台的 `test.run_cmd`(見〈回退〉的單一平台出口);`--skip --note` 是整道閘、每次推送都要帶;專屬指令照〈到期重看〉數 `no-trx` 那一行開計劃。
- **綁定測試:讀取配套沒部署。** `_secev_tq` 的 test_quality 配套載不到時 `_choice_trx_read` 回空;處理:說明講「結果檔讀取配套沒部署」、原因記 `no-reader`(範圍 1,S7)。
- **綁定測試:使用者指令自帶 `--results-directory`。** 結果檔寫到別處,判成沒證據(誤擋,原因碼 `no-trx`)。處理:選擇點那批的 `_CHOICE_NO_RESULT_HEAD` 已把它列為可能原因,`_choice_cs_no_result` 的文字照用就帶到,本篇不重複;判定表接在 `no-trx` 後面的修法教人拿掉;不替人改指令。
- **綁定測試:使用者指令自帶 `--logger "console;…"`。** 工作十三實測會零份結果檔(誤擋);自帶 `--logger trx` 沒事;html、junit 記錄器沒測。處理:說明文字點名;見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七項。
- **綁定測試:固定 `LogFileName` 加多專案會互相覆蓋。** 處理:內建指令不設檔名,讓 dotnet 自己取;使用者自己設的不管。
- **綁定測試:測試在容器或遠端跑。** 結果檔不在本機暫存夾,判沒證據。處理:選擇點那批的 `_CHOICE_NO_RESULT_HEAD` 沒有「容器或遠端」;本篇只另加這一句,接在判定表 `no-trx` 的說明後面(`_choice_cs_no_result` 的文字之外),不改選擇點那批的常數。
- **綁定測試:消費專案行為會變。** 已經照舊指令寫進設定的專案不會自動改;舊指令帶尾巴在多專案方案仍會假紅。處理:文件寫一句舊設定怎麼改;閘看到自訂指令含 `TreatNoTestsAsError` 時印一行提醒(範圍 1 的正式行為,S8)。
- **綁定測試:結果檔格式只在 xunit 2.9 驗過。** NUnit、MSTest 的結果檔沒看過:參數化測試(`[TestCase]`、`[DataRow]`)在結果檔 `TestMethod` 的 `name` 是不是純方法名、被略過的(Ignore、Inconclusive)記成什麼結果都不知道;名字帶參數會一律判沒證據,略過記成 Passed、NotExecuted 以外的值會判紅。處理:條款 S3 手動驗,兩個框架各加「參數化綁定」「被略過的綁定」兩格,對不上就照實寫成限制。存在性檢查認不認得 NUnit、MSTest 的測試見 [[Projects/CSharp測試屬性共用清單_計劃]]。
- **綁定測試:同名不同類別。** 只綁方法名、兩個類別有同名方法時,照 `_choice_cs_no_result` 的讀法對到的要全部執行過才算,有一個被跳過就判沒證據,說明教人改綁 `類別.方法`(範圍 1;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項)。
- **綁定測試:同名類別其中一個被排除時判綠。** 只綁方法名、兩個類別有同名方法,其中一個被 `#if` 或所在專案沒建出來而不在結果檔裡時,結果檔只看得到另一個的 Passed,判綠;靜態檢查看得到兩個,綁的人本意可能是被排除的那個。這是已知天花板:判定只看結果檔裡有什麼。處理:說明文字與文件教人有同名時改綁 `類別.方法`。
- **綁定測試:巢狀類別寫成 `外層.內層.方法`。** dotnet 的全名用 `+` 接巢狀類別,這樣寫篩選對不到、記 `no-match`(靜態檢查照樣認得它存在)。處理:判定表比對前把 `+` 當段分隔,所以 `外層+內層.方法` 與 `內層.方法` 都比得中;`no-match` 的說明教人改成這兩種寫法(範圍 1)。
- **綁定測試:結果夾裡混進不是這次跑出來的 `.trx`。** `_choice_trx_read` 遞迴讀結果夾底下所有 `.trx`、不看根元素;測試專案若把 `.trx` 夾具複製進結果夾(MSTest 的 DeploymentItem,或測試程式自己往結果目錄寫檔;MSTest 的複製行為沒實測過),會被當成這次的結果,夾具裡剛好有綁的那支 Passed 就判綠。結果夾是這次專用的新夾,只有 dotnet 與測試本身會往裡寫,所以條件窄。處理:讀法是選擇點那批的,本篇不改;承認這個缺口,回頭條件見〈到期重看〉查 `.trx` 夾具那一行。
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
| 1 借選擇點那批的環境變數、讀法與比對 | 選擇點那批已照微軟文件寫好結果檔的環境變數(`run_env`)、讀法(`_choice_trx_read`)、命中(`_choice_cs_bound_hit`,對到兩個以上同名類別要全部執行過)與沒結果說明(`_choice_cs_no_result`);同一份結果檔兩套讀法會分岔 | 代裁 2026-12-06(編排者依使用者「無人值守，你代簽」授權,待使用者複核);讀碼:選擇點那批 `scripts/lumos`;https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-vstest ;https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-mtp |
| 1 跑一次與結果夾自己做、不借選擇點那批包好的 | 那支寫死自己的前綴、呼叫 `_kill_run` 不帶 `started`(同時跑時收不到孤兒)、沒逾時一律讀結果(做不到配套不在時不讀)、建構要隔離工作樹的參數;主線 `_one` 已帶 `started=procs`;主線 `_isolated_worktree_sweep(rr, "lumos-ckshard-")` 是自訂前綴加同前綴清理的先例 | 代裁 2026-12-07(編排者依使用者「無人值守，你代簽」授權,待使用者複核);讀碼:選擇點那批 `cdd0f361d` 的 `scripts/lumos`、主線 `_run_bound_tests`;設計審 r1 六席一致、編排者重現 |
| 1 原因碼走旁路字典 | 改結果元組形狀要動 `_spec_gate_judge_items` 與 `_bound_tests_check` 兩處拆包;同函式已有 `tails` 旁路字典的先例 | 代裁 2026-12-07(同上);實測 2026-12-07:設計審 r1 編排者讀主線 `scripts/lumos` 的 `_spec_gate_judge_items` 重現,記在 `governance/review-reports/CSharp綁定測試讀結果檔/r1-intake.md` |
| 1 判定表另立 `no-match` | 篩選對不到時結果夾有兩份 `.trx`、各 0 筆、結束碼 0;新測試平台是零份結果檔,兩者要分開,不然篩選打錯會被算成新測試平台訊號 | 代裁 2026-12-07(同上);實測 2026-12-05:工作十七 04 篩不到,卷證 `evidence/w17/files/lib/04-filter-nomatch/`;設計審 r1 邊界席用 `_choice_trx_read` 實跑同一份樣本 |
| 1 綁的那支要 Passed 才綠 | VSTest 結果檔記錄器把結果寫成 TestOutcome 列舉(Passed、Failed、NotExecuted、Error、Pending、Completed 等),轉換器把 NotFound 也轉成 NotExecuted;判綠只認 Passed,命中的筆有 Passed 與 NotExecuted 以外的值就判紅,不逐一列舉其他值;choice-kill 那邊 Failed 算跑過是對的(判殺不殺),這邊判綠不能沿用 | 代裁 2026-12-07(同上);https://source.dot.net/Microsoft.VisualStudio.TestPlatform.Extensions.Trx.TestLogger/ObjectModel/TestOutcome.cs.html ;https://source.dot.net/Microsoft.VisualStudio.TestPlatform.Extensions.Trx.TestLogger/Utility/Converter.cs.html |
| 到期重看的量法 | 事件寫進呼叫端 repo 的版控治理帳,每筆帶 `commit`;工具鏈的帳本指令只讀本 repo | 實測 2026-12-07:改稿代理讀主線 `scripts/lumos` 的 `_append_governance_log`、`_bound_tests_log`;設計審 r1 整合席、回滾席報告 `governance/review-reports/CSharp綁定測試讀結果檔/r1-整合-sonnet.md` |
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

- [S1] [scope:1] 當綁的那支測試在結果檔裡有 `_choice_cs_bound_hit` 算得到的筆、而且都是 Passed 或 NotExecuted、至少一筆 Passed(綁定名可帶類別段或命名空間,比 `TestMethod` 的 `name` 與類別、不比帶參數的 `testName`;綁定名裡的 `+` 比對時當段分隔)而結束碼是 0 時,綁定測試閘 應 判綠,Theory 的資料列與 DisplayName 應 不讓它假紅;命中的筆裡有一筆不是 Passed 也不是 NotExecuted 時,就算結束碼是 0 也 應 判紅,說明含「結果檔記綁的那支沒通過」;只有略過、名字只是子字串相符或結果檔一筆都沒有時 應 判沒證據;只綁方法名而結果檔對到兩個以上同名類別、其中有被跳過的時 應 判沒證據,說明教人改綁 `類別.方法`;整套跑(指令沒有 `{method}`)時 應 照同一套判,別支通過 不得 讓沒命中的綁定判綠。 [test:t_bound_tests_cs_trx_evidence]
- [S2] [scope:1] 當讀 C# 的內建測試指令(`_SKELETON_RUN_CMD` 那列)與 `_RAN_EVIDENCE` 的修法提示時,它們 應 不再教人加 `TreatNoTestsAsError`,`_RAN_EVIDENCE["csharp-xunit"]` 應 帶 `read_results` 為 `True`;叫人拿掉它的提醒不算。 [test:t_bound_tests_cs_skeleton_run_cmd_multi_project]
- [S3] [scope:1] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁的那支通過 應 判綠,綁的名字存在但篩選選不到(例:被 `#if` 排除在編譯外)時 應 判沒證據。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在、綁存在但被 `#if` 排除兩次;NUnit、MSTest 再各加兩格:綁一支參數化測試(`[TestCase]`、`[DataRow]`)看結果檔 `TestMethod` 的 `name` 是不是純方法名、判不判綠,綁一支被略過的測試(Ignore、Inconclusive)看結果檔記成什麼、判成什麼;對不上的照實寫成限制;把 code-loop check 的輸出與結果檔的 sha256 存進 Verification]
- [S4] [scope:1] 當綁的那支在讀得到的結果檔裡沒有證據、而結果檔碰到 `_choice_trx_read` 的單檔或合計上限時,綁定測試閘 應 判沒證據,說明 應 含「上限」並教人收窄篩選,不得 退回看主控台文字判綠。 [test:t_bound_tests_cs_trx_over_limit]
- [S5] [scope:1] 當 C# 綁定測試(`_RAN_EVIDENCE` 那列帶 `read_results`)證不出跑過、`_bound_tests_check` 記 `unfilterable` 那筆時,事件 應 在頂層帶 `lang`(`"csharp"`)與 `cs_reasons`(同 `secs` 直接寫頂層的寫法),`cs_reasons` 應 是按平台根分的計數 `{"<平台根>": {"<原因碼>": 次數}}`(平台根等於 repo 根寫 `.`),原因碼取 `no-reader`、`over-limit`、`no-trx`、`no-match`、`not-executed`,照判定表的順序、按綁定條數算、跟實際原因相符;有可解析的結果檔而綁的那支一筆都沒有時 應 記 `no-match` 而不是 `no-trx`;同批非 C# 的證不出 不得 進 `cs_reasons`;不得 另造 `unproven` 事件,不得 把這幾欄巢狀進 `extra` 一欄,不得 改變 `_run_bound_tests` 結果元組的六個值。 [test:t_bound_tests_cs_unproven_reason]
- [S6] [scope:1] 當綁定測試閘跑 C# 綁定測試時,每個工作 應 有自己的結果夾(前綴是 `_BOUND_CS_RESULT_PREFIX`),跑完、逾時或丟例外之後結果夾 應 在 `finally` 被刪;同一個 `(root, cmd)` 去重的幾條綁定 應 只跑一次、共用同一個結果夾、只讀一次;結束碼非 0 或逾時那次 應 不讀結果夾;同時跑時 dotnet 子程序 應 經 `_kill_run` 的 `started` 登記進 `_BtProcs`,一支丟例外時另一支的程序群組 應 被收掉;SIGTERM 中斷、強殺、或同時跑時 Ctrl-C 與出錯留下、超過一天的同前綴殘骸 應 在下一次有 C# 綁定要跑時由 `_run_bound_tests` 開頭呼叫的 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收掉;不得 擴充 `_lint_new_clean_stale` 或另開前綴元組。 [test:t_bound_tests_cs_result_dir_per_run]
- [S7] [scope:1] 當 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 不是 int(test_quality 配套載不到)時,綁定測試閘 應 在 `_run_bound_tests` 進入工作迴圈前判一次(有 C# 綁定時)、結果傳給各工作,應 不讀結果夾、判沒證據,說明 應 含「結果檔讀取配套沒部署」並教人 `lumos update`,原因 應 記 `no-reader` 而不是 `no-trx`;帶 `read_results` 的列在 `_ran_evidence_check` 拿到的已解析結果是 None 時 應 同樣判沒證據。 [test:t_bound_tests_cs_no_reader]
- [S8] [scope:1] 當消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘 應 在 `_bound_tests_check` 回傳的 `hints` 帶一行以「提醒:」開頭、建議拿掉的提醒,不提「基準」,`cmd_bound_tests` 不帶 `--json` 時 應 印到標準輸出、帶 `--json` 時 不得 另印到標準輸出(只在 JSON 的 `hints` 欄),不得 因此擋下或改寫指令;內建指令 應 不帶它。 [test:t_bound_tests_cs_treat_no_tests_hint]
- [S9] [scope:2] 當寫完節點筆記時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時對改到的每一篇各跑一次 lumos lint,再跑一次 lumos doctor,輸出存進 Verification]
- [S10] [scope:1] 當 C# 綁定證不出跑過、而規格閘(含修正關卡第 4 項)經 `_spec_gate_judge_items` 判它時,弱證據的原因 應 帶判定表給的說明,不得 蓋成「一支都沒跑到(匯入錯、檔名錯、環境缺?)」那句固定句;`cmd_bound_tests` 與 `code-loop check` 印 `unfilterable` 時修法 應 依原因碼分(`over-limit` 教收窄篩選、`no-reader` 教 `lumos update`、`no-match` 教核對綁定名),通用那句「設定檔在 `test.run_cmd`」只在有 `no-trx` 或非 C# 的證不出時印。 [test:t_bound_tests_cs_unproven_reason]

## 預期值表

「真、假」是人工判讀的結論;「實測」寫明哪一件工作,「設計」是設計者定的預期。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 結果檔:綁 `M5`,檔裡只有 `M50` 通過;另一份 `M5` 只有 NotExecuted;另一份 `M5` 一筆 Passed | 前兩份沒證據;第三份綠 | 實測 2026-12-05:工作十三補丁裡那支測試(當時叫 `t_csharp_trx_evidence`,補丁已遺失)的檢查項;略過記成 NotExecuted 見工作十七 |
| S1 | 新測試平台的專案:主控台印 Passed: 3,沒有結果檔 | 沒證據;說明點名結果檔 | 實測 2026-12-05:工作十三第一版的假綠 |
| S1 | 結果檔:綁 `FooTests.M5`,檔裡 `Ns.FooTests` 的 `M5` 一筆 Passed;另一份綁 `M5` 而 `ATests.M5` Passed、`BTests.M5` NotExecuted | 前者綠;後者沒證據,說明教人改綁 `類別.方法` | 讀碼:選擇點那批 `_choice_cs_bound_hit`、`_choice_cs_no_result` |
| S1 | 結果檔:綁 `M6`,它是 `[Theory]`,結果檔三筆 `testName` 是 `M6(a: 1)` 這類帶參數的名字、`TestMethod` 的 `name` 是 `M6`;另一支帶 `DisplayName` | 都綠(比 `TestMethod` 的 `name`,不比 `testName`) | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/` 的 11-displayname-by-method、11-nested-deeper-theory(`testName` 帶參數或顯示名,`TestMethod` 的 `name` 是方法名;設計審 r1 確認) |
| S1 | 指令吞掉結束碼(rc 0),結果檔裡綁的 `M5` 一筆 Failed | 紅;說明含「結果檔記綁的那支沒通過」 | 設計(設計審 r1 邊界席:原寫法「至少一筆執行過」會把 Failed 判綠;依據 VSTest TestOutcome 列舉) |
| S1 | 整套跑(指令沒有 `{method}`),綁 `M5`:一份結果檔別支都 Passed、沒有 `M5`;另一份 `M5` 一筆 Passed | 前者沒證據、原因碼 `no-match`;後者綠 | 設計(設計審 r1 正確性席:原寫法「任一筆執行過就算」) |
| S1 | 巢狀類別:結果檔 `Ns.Outer+Inner` 的 `M5` 一筆 Passed;分別綁 `Outer+Inner.M5`、`Inner.M5`、`Outer.Inner.M5`(後者篩選對不到,結果檔零筆) | 前兩個綠;第三個沒證據、原因碼 `no-match`,說明教人改寫成 `外層+內層.方法` 或 `內層.方法` | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/` 的 11-nested-plus、11-nested-method(全名用 `+` 接);判定是設計(設計審 r1 正確性席) |
| S2 | `_SKELETON_RUN_CMD` 的 C# 那列與 `_RAN_EVIDENCE` C# 那列的修法提示 | 都不再教人加 `TreatNoTestsAsError`(叫人拿掉它的提醒,例如自訂指令含它時那一行,不算);C# 那列帶 `read_results: True` | 實測 2026-12-05:工作十(兩個測試專案、篩選只對到一個,帶尾巴回 1) |
| S3 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的綠;綁存在但被 `#if` 排除在編譯外(篩選選不到)的沒證據(NUnit、MSTest 的存在性檢查靠 [[Projects/CSharp測試屬性共用清單_計劃]] S1 認得) | 實測 2026-12-05:工作十三只驗過 xunit 2.9(依據不可重驗);另兩個是待驗 |
| S4 | 自造結果夾:一份 9MB 的 `.trx`(含綁的那支 Passed),超過單檔上限 `_CHOICE_MERGE_FILE_MAX`;主控台照印 Passed | 沒證據;說明含「結果檔超過上限」並教人收窄篩選;不因主控台的 Passed 判綠 | 設計(代裁十三;上限沿用選擇點那批) |
| S5 | 自造四次(平台根是 repo 根):結果夾空的;結果檔超過上限;結果檔有、綁的那支只有 NotExecuted;讀取配套載不到 | 四次 `unfilterable` 事件的頂層 `cs_reasons` 依序是 `{".": {"no-trx": 1}}`、`{".": {"over-limit": 1}}`、`{".": {"not-executed": 1}}`、`{".": {"no-reader": 1}}`;頂層 `lang` 是 `"csharp"`;帳上沒有 `extra`、`root` 這兩欄 | 設計(到期重看要數的欄位;設計審 r2 整合席:不另造事件;r1 前掃:欄位寫頂層,同 `secs`;設計審 r1:按根分、欄名改 `cs_reasons`) |
| S5 | 自造:結果夾只有一份 9MB 的 `.trx`(單檔超限),沒有別的結果檔 | `cs_reasons` 在 `over-limit` 計 1、沒有 `no-trx` | 設計(r1 前掃:原因碼優先序 `over-limit` 先於 `no-trx`) |
| S5 | 自造:兩條綁定共用同一次整套跑,結果夾空的 | `cs_reasons` 的 `no-trx` 計 2(按綁定條數,不按跑的次數) | 設計(r1 前掃:計數單位是綁定條數) |
| S5 | 工作十七 04 篩不到那型:結果夾兩份 `.trx`、各 0 筆、結束碼 0 | 沒證據;`cs_reasons` 在 `no-match` 計 1、沒有 `no-trx` | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/04-filter-nomatch/`;判定是設計(設計審 r1 邊界、整合、資源、正確性四席) |
| S5 | 自造:結果檔有別支 Passed、沒有綁的那支 | 沒證據;`cs_reasons` 在 `no-match` 計 1 | 設計(設計審 r1) |
| S5 | 自造:同一次推送有兩個 C# 平台根 `api/` 與 `web/` 各一條證不出(前者結果夾空、後者篩選對不到),另有一條 Kotlin 綁定證不出 | `cs_reasons` 是 `{"api": {"no-trx": 1}, "web": {"no-match": 1}}`;Kotlin 那條不進 `cs_reasons`、照舊在 `nodes` | 設計(設計審 r1 邊界席、回滾席:原本 `root` 清單配整筆合計會灌水) |
| S5 | 自造:綁 `M5` 的那條判紅、另一條 C# 綁定綠,經 `_spec_gate_judge_items` 與 `_bound_tests_check` 各跑一次 | 兩處都照六個值拆結果元組、不丟例外;`_bound_tests_check` 傳的旁路字典只收證不出那幾條 | 設計(設計審 r1 正確性、邊界、整合三席:規格閘也照六個值拆) |
| S6 | 自造:兩條綁定共用同一個整套跑指令,結束碼 0 | 只跑一次、同一個結果夾、`_choice_trx_read` 只呼叫一次,兩條都拿到同一份解析結果 | 設計(設計審 r1 資源席、整合席;設計審 r2 資源席;設計審 r1 拆格) |
| S6 | 自造:一條綁定的工作逾時;另一次跑丟例外;另一次結束碼 1 | 三次的結果夾都在 `finally` 被刪;逾時與結束碼 1 那兩次不呼叫 `_choice_trx_read`,照舊判紅 | 設計(設計審 r1 正確性、整合、資源三席:原本「呼叫次數等於不重複數」寫不出來) |
| S6 | 自造:`bound_tests.parallel` 設 2,兩條 C# 綁定各自一條指令,其中一支開跑後丟例外 | 另一支的 dotnet 程序群組經 `_BtProcs` 被收掉,不留孤兒;兩個結果夾最晚由下一次的同前綴清理收 | 設計(設計審 r1 六席:借選擇點那批的跑一次會丟掉 `started`) |
| S6 | 自造:系統暫存區放一個超過一天、這份結果夾前綴的殘骸夾(模擬 SIGTERM 中斷、強殺,或同時跑時 Ctrl-C 留下的),然後跑一次有 C# 綁定的綁定測試 | `_run_bound_tests` 開頭的 `_isolated_worktree_sweep` 把殘骸夾刪掉;不碰別的前綴、不碰一天內的同前綴夾;這次沒有 C# 綁定要跑時不呼叫 | 設計(設計審 r2 資源席:強殺時收尾不跑;改用既有函式照 [[Projects/CSharp測試比對_計劃]] 設計審 r3 架構對齊席;r1 前掃:SIGTERM 也靠它收、呼叫位置改 `_run_bound_tests` 開頭) |
| S7 | 自造:讓 `_secev_tq()` 回 None(`JUNIT_MAX_DEPTH` 取不到 int),結果夾裡放一份可讀的 `.trx`,跑一次 C# 綁定測試 | 判沒證據;不讀結果夾;說明含「結果檔讀取配套沒部署」與 `lumos update`;頂層 `cs_reasons` 的 `no-reader` 計 1、沒有 `no-trx` | 讀碼:選擇點那批 `_choice_trx_read` 依賴 `_secev_tq`(設計審 r2 編排者重現;r1 前掃:配套載不到與沒結果檔回傳一樣,要先看 `JUNIT_MAX_DEPTH`) |
| S7 | 自造:配套載不到,`bound_tests.parallel` 設 2,兩條 C# 綁定各一條指令 | `_secev_tq()` 只在進入工作迴圈前呼叫一次,工作執行緒裡不呼叫;兩條都記 `no-reader` | 設計(設計審 r1 資源席:放在工作裡會並行重載配套) |
| S7 | 直接呼叫 `_ran_evidence_check("csharp-xunit", <輸出>, method="M5", parsed=None)`,輸出裡有 `Passed: 1` | 判沒證據,說明同 `no-reader`;不看主控台文字 | 設計(設計審 r1 邊界席:原本沒寫拿到 None 時回什麼) |
| S8 | 消費專案設定的 C# 指令是 `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true`,跑 `lumos bound-tests` 一次不帶 `--json`、一次帶 | 不帶時標準輸出有一行以「提醒:」開頭、建議拿掉、不含「基準」的提醒;帶 `--json` 時標準輸出只有一份可解析的 JSON,提醒在它的 `hints` 欄;判定照讀結果檔,不因提醒擋下 | 設計(設計審 r2 回滾席:原本只在回退清單提到這個提醒;設計審 r1 整合席:推送前掛鉤放行時只轉印含「提醒」的行) |
| S9 | 改到的節點筆記 | `lumos lint` 0 問題;`lumos doctor` 沒有新增項 | 設計(收工慣例) |
| S10 | 自造:規格閘條款綁一支 C# 測試,結果夾碰到單檔上限(原因碼 `over-limit`) | 規格閘那一行印弱證據,原因含「結果檔超過上限」與收窄篩選,不是「一支都沒跑到(匯入錯、檔名錯、環境缺?)」 | 設計(設計審 r1 整合席:`_spec_gate_verdict` 把原因蓋成固定句) |
| S10 | 自造:`lumos bound-tests` 擋下一條 C# 綁定,原因碼分別是 `no-reader`、`no-match`、`no-trx` | 前兩次說明分別教 `lumos update`、核對綁定名,不印「設定檔在 `test.run_cmd`」那句;第三次印那句 | 設計(設計審 r1 整合席:通用修法對上限與配套沒部署是錯指引) |

## 回退

- **綁定測試那一半(整段退),逐項(跟比對那一半對等):**
  1. 還原內建指令(加回尾巴)與證據表 `_RAN_EVIDENCE["csharp-xunit"]` 那一列(一個提交)。不能只還原一半:只加回尾巴會回到多專案假紅;只拿掉讀結果檔,遇到新測試平台不理篩選照印 Passed 時會假綠(舊測試平台對不到時沒有 Passed 行,不會;依據是工作十、十三,已不可重驗);
  2. 回退那次提交之前,先在本機刪一次系統暫存區裡這份結果夾前綴(`_BOUND_CS_RESULT_PREFIX` 的值)的夾:先 `lsof +D` 確認沒有程序開著,再用寫出前綴值的字面絕對路徑逐個刪,不用萬用字元整批刪;別台機器(消費專案的推送機)上的殘骸沒有程式再認得,只能等作業系統清暫存區(盡力而為)。然後拿掉 `_ran_evidence_check` 的兩個新參數、`_run_bound_tests` 的結果夾、讀取配套前置檢查與 `reasons` 旁路參數、判定表那個函式與它的說明標記、`_spec_gate_verdict` 認標記那一支、`_bound_tests_check` 回傳的 `hints` 與按根加總、`_bound_tests_log` 的 `extra`(連同它寫進頂層的 `lang`、`cs_reasons`),以及 `cmd_bound_tests`、`_cl_say_bound` 依原因碼分的修法;拿掉 `_BOUND_CS_RESULT_PREFIX` 常數與 `_run_bound_tests` 開頭那一處 `_isolated_worktree_sweep` 呼叫(不動 [[Projects/CSharp測試比對_計劃]] 自己的那一處);
  3. 拿掉「自訂指令含 `TreatNoTestsAsError` 時提醒」與它的常數(範圍 1 的正式行為;尾巴加回後它會誤導);
  4. S1、S2、S4、S5、S6、S7、S8、S10 綁的測試一起刪或改回(改測試檔先 `lumos anchor approve`);
  5. 範圍 2 改過的 `Systems/bound-tests-gate` 三行 KEY、`Systems/測試假綠形態` 兩處、`Systems/guard-kill` 那一句與 `_ran_evidence_check` 說明改回,`_SKELETON_RUN_CMD` 上方註解改回;
  6. 決策紀錄對落地那次用 `lumos decision-add` 記的那一筆跑 `lumos decision-supersede`(舊的標無效並指向翻回那筆),不另用 `decision-add` 記一筆,免得兩筆方向相反的決策同時有效;
  7. 回頭條件與計劃筆記本身:落地那次推送已把〈到期重看〉各行、〈不做〉`guard kill` 那行改成「上線日加 12 週」的帶日期 REVISIT,不再綁 `t_bound_tests_cs_trx_evidence`;回退那次照位置找——〈到期重看〉那幾行與〈不做〉那一行——各加 `[closed:日期 理由]`,不動 [[Projects/CSharp測試比對_計劃]] 的行。RETIRE-IF 行不能加 `[closed:]`(那只對 REVISIT 行有效),留著當紀錄;計劃筆記用 `lumos set Projects/CSharp綁定測試讀結果檔_計劃 status superseded` 改狀態,摘要加一行寫明是照哪一條退回的。
  - `TEST_METHOD_RE` 的擴充在 [[Projects/CSharp測試屬性共用清單_計劃]],這份退時保留(那份〈回退〉;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十八項)。
  - **回退後遺留的無尾巴設定:** 上線期間才接入、或照 S2 拿掉尾巴的消費專案,設定裡存著無尾巴指令;回退後判法回到看主控台文字,多數情況(中文語系、篩選對不到)判證不出、擋下並由還原的 `fix_hint` 教人加回尾巴,但新測試平台不理篩選照印 Passed 的那類會判綠(假綠)。工具鏈沒有消費專案名冊,也沒有健檢會找「C# 指令沒尾巴」,說明送不到每個專案;處理是回退那次的說明加一句請各專案加回尾巴,這只是盡力。還原時一起檢查舊 `fix_hint` 教人加尾巴那句還對不對。
  - **單一平台的出口:** 只有某個 C# 平台過不去、不想整半退時,拿掉那個平台的 `test.run_cmd`(多平台是 `platforms.<平台>.run_cmd`):綁定測試閘對沒設指令的平台不擋但寫帳(記進 `not_run`、推送放行時提醒「另有幾支沒跑」);修正關卡例外,它把有平台沒跑記成受波及合約測試那一項沒過。`lumos bound-tests --skip --note "<為什麼>"`(推送關卡那條是 `lumos code-loop check --skip-bound-tests --note "…"`)是整道閘、這一次推送全部平台都不跑,每次推送都要重帶,不是單一平台的出口。
  - **這一半自己的 RETIRE-IF:** 見〈為什麼〉下的 RETIRE-IF 行(誤擋多於真擋就退)。
  - **`guard kill` 退化:** 目前只能整半退回,沒有只退 `guard kill` 這一塊的做法(〈不做〉與那裡的 REVISIT)。
- **跟 [[Projects/CSharp測試比對_計劃]] 之間:** 互不相依,可以分開退;[[Projects/CSharp測試屬性共用清單_計劃]](共用清單)不跟著退。
- **選擇點那批被撤回時:** 這份疊在那批之上,要一起退(〈落地順序〉)。

REVISIT:[when-status:Projects/CSharp綁定測試讀結果檔_計劃=superseded][by:2027-12-31] 回退後逐個問接上的 C# 消費專案,設定裡的 C# 測試指令還是無尾巴的就請它加回 `TreatNoTestsAsError` 尾巴(工具鏈沒有名冊,說明送不到;這一行回退時不加 `[closed:]`)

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
| S10 | — | 設計審 r1 新增(規格閘與修正關卡帶原因、修法依原因碼分),綁 S5 的既有測試名 |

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
  - ③5 升成正式題 O1 交第一輪(借 `_ChoiceCsRun.run` 的實作範圍,牽涉總綱〈要人裁〉第十二項),本段不改那句。O1 是這次前掃交給第一輪設計審的正式題代號,題目就是「借不借 `_ChoiceCsRun.run`」;設計審 r1 邊界席(B9)點名它在正文沒定義,所以只留在這一節並在此說明。r1 判:不借(見下段組一)。
  - ④1 「容器或遠端」「自帶 `--results-directory`」寫明是本篇在 `_choice_cs_no_result` 文字之外另加的兩句、加在 C# 列的結果檔版說明。
  - ④2 〈現況〉與範圍 1 寫全 `run_env` 五個變數;〈實務隱患〉補建置變慢可能撞逾時一條。
  - ④3 PRIOR-ART、範圍 1、S8 寫明重用 `_CHOICE_TREAT_NO_TESTS_HINT`;〈落地順序〉依賴項補它。
  - ④4 〈不做〉`guard kill` 補受影響範圍。
- **r1 設計審(2026-12-07):** 六席(正確性、邊界、整合、資源併發、回滾、架構對齊,全部 sonnet)共 45 條、major 13 條,全折;收貨與判讀在 `governance/review-reports/CSharp綁定測試讀結果檔/r1-intake.md`,折入規格在同目錄 `r1-fold-spec.md`。代號:C=正確性、B=邊界、I=整合、R=資源併發、RB=回滾、A=架構對齊,數字是各席報告的條目序號。下面標「代決」的,是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。
  - 組一 不借選擇點那批的 `_ChoiceCsRun.run`(C1、B3、I3、R1、RB3、A1;O1)——代決:它寫死前綴 `lumos-trx-`(跟 `_BOUND_CS_RESULT_PREFIX` 對不上,同前綴清理掃不到)、呼叫 `_kill_run` 不帶 `started`(同時跑時 `_BtProcs` 收不到孤兒)、沒逾時一律讀結果(做不到配套不在時不讀)、`keep_re` 取語言表的編譯錯誤樣式;建構要 `(row, deadline, scratch, wt)` 是 choice-kill 的概念;〈要人裁〉第十二項的代裁清單不含 `_ChoiceCsRun`,要補參數等於改別人的函式。改成只借 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`(與判定表用到的 `_choice_trx_limit_note`、`_CHOICE_TRX_NOT_FAILED`),`_one` 自己建夾、帶 `started=procs`、`finally` 刪;寫明兩邊結果夾的分工;〈依賴項〉刪 `_ChoiceCsRun` 與 `_choice_run_row`(後者靠設定檔明寫判語言,綁定測試的 C# 判定是 profile 名、含舊式預設);S6 條款與預期值表補同時跑時收孤兒一列;〈依據來源〉補一列。
  - 組二 原因碼走旁路字典(C2、B4、I1)——代決:推翻前掃 ①2「結果元組加第 7 欄 `reason`」:`_spec_gate_judge_items` 也照六個值拆,加欄會讓規格閘、相依回歸與修正關卡第 4 項全部丟例外。改成仿 `tails` 的 `reasons=` 旁路字典,只有 `_bound_tests_check` 傳;讀者清單照實列兩個呼叫端;S5 條款加「不得改變六個值」、預期值表補一列。
  - 組三 單一判定表、新原因碼、量法(C3、B1、I2、R4;A2;B5、I6、RB5;B7)——代決:「有結果檔但綁的那支一筆都沒有」(工作十七 04 那型)四個碼都對不上,另立 `no-match`,不算新測試平台訊號;原因碼與說明文字由同一個函式用同一份讀取結果給,優先序 `no-reader` > `over-limit` > `no-trx` > `no-match` > `not-executed`;事件改成按平台根分的 `cs_reasons`、不再帶「字串或清單」的 `root`;〈到期重看〉與 RETIRE-IF 寫明量哪本帳、去重鍵「專案+平台根」、同一個提交只算一次;`rglob` 混入 `.trx`(B6)承認並寫回頭條件;S5 預期值表補 `no-match` 兩列與多根一列。
  - 組四 綁的那支要通過(B2;C4、C5、C7、C8)——代決:命中的筆有 Passed、NotExecuted 以外的值就判紅(原寫法「至少一筆執行過」會在指令吞掉結束碼時把 Failed 判綠),依據 VSTest TestOutcome 列舉;整套跑改成也要綁的那支命中且通過(C5);巢狀類別比對前把 `+` 當段分隔、`外層.內層.方法` 寫進〈實務隱患〉(C4);同名類別其中一個被排除判綠寫成已知天花板(C8);S3 的 NUnit、MSTest 各加參數化與略過兩格(C7);S1 條款與預期值表補三列。
  - 組五 只讀一次、殘骸、配套檢查、逾時(C6、R3、I4;R2;R5;R6):結束碼非 0、逾時不讀;S6「讀檔次數等於不重複數」寫不出來,拆成共用只讀一次、逾時與例外後夾被刪兩格;同時跑時 Ctrl-C 或出錯列進靠一天後清理收的情境;讀取配套檢查在 `_run_bound_tests` 進入工作迴圈前判一次(放在工作裡會並行重載配套);〈實務隱患〉逾時改成照實「判紅、擋推送、出口 `--skip --note`」,冷建置慢多少寫成〈到期重看〉一行。
  - 組六 回退與撤除(RB1、RB2、RB4、RB6、RB7、RB8):`--skip --note` 是整道閘、每次推送都要帶,單一平台的出口改成拿掉那個平台的 `test.run_cmd`(修正關卡例外照實寫);原 RETIRE-IF 兩個條件都只會開計劃、不會撤機制,搬進〈到期重看〉,RETIRE-IF 改成抽樣判誤擋多於真擋就退;翻回改 `decision-supersede`;〈回退〉第 7 項照落地後帶日期的 REVISIT 寫、補 RETIRE-IF 與計劃狀態;回退前先清一次同前綴殘骸;回退後遺留的無尾巴設定寫明後果與送不到的事實,加一行回頭條件。
  - 組七 提醒與說明文字(B8、A4、I5、I8)——代決:推翻前掃 ④3「S8 重用 `_CHOICE_TREAT_NO_TESTS_HINT`」:那句講 choice-kill 的「基準」,綁定測試閘沒有這個詞,而且不含「提醒」,推送前掛鉤放行時只轉印含「提醒」等四個詞的行(`_cl_ok_forward_re`),會被濾掉。本篇另寫一句以「提醒:」開頭,經 `_bound_tests_check` 回傳的 `hints` 由三個呼叫端各自印,`--json` 時不印到標準輸出。`_spec_gate_verdict` 對 C# 改帶原因(照 `_NAME_COLLISION_TAG` 的標記寫法),`unfilterable` 的修法依原因碼分;新增 S10。「自帶 `--results-directory`」已在選擇點那批的說明開頭,本篇只另加「容器或遠端」一句。
  - 組八 其他(B10、I7、A3、A5、架構對齊 ⚠ 欄名):`_ran_evidence_check` 拿到 None 時判沒證據、同 `no-reader`(B10);範圍 2 加 `Systems/測試假綠形態` 兩處與 `_RAN_EVIDENCE` C# 列 `re` 的註記(I7);旗標名 `reads_trx` 改成跟選擇點那批 `_CHOICE_LANGS` 一致的 `read_results`(A3,已在 `cdd0f361d` 核對);`lands_in` 加 `Systems/guard-kill`,範圍 2 補在那篇記綁定測試閘是讀結果函式的第二個使用者(A5;選擇點那批的 C# 跑法說明在 `Systems/guard-kill`,`Systems/csharp規則包` 指過去);事件欄名 `reasons` 跟 `ck` 記錄的清單同名,改成 `cs_reasons`。
