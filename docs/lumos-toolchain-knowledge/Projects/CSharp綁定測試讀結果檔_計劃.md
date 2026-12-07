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
  - Systems/測試假綠形態
  - Systems/規格閘
  - Systems/代碼審修正關卡
related:
  - "[[Projects/CSharp測試守衛_計劃]]"
  - "[[Projects/CSharp測試屬性共用清單_計劃]]"
  - "[[Projects/CSharp測試比對_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp綁定測試讀結果檔_計劃

(第 3 層定稿草稿,拆分自總綱 [[Projects/CSharp測試守衛_計劃]](2026-12-06)。這份以 [[Projects/CSharp選擇點回指_計劃]] 那批程式與 [[Projects/CSharp測試屬性共用清單_計劃]] 先合進主線為前提,見〈落地順序〉。)

## 摘要

- **做一件事。** C# 綁定測試「有沒有真的跑過、綁的那支有沒有通過」改讀結果檔(借選擇點那批語言表的環境變數、讀結果檔與比對那幾支函式;「建結果夾、填環境變數、跑、讀、刪」抽成一支兩邊共用的 `_cs_trx_run`,選擇點那批也改走它),同時拿掉內建指令尾巴的 `TreatNoTestsAsError`。(推送前的測試防竄改比對認 C# 拆到 [[Projects/CSharp測試比對_計劃]];存在性檢查認 NUnit、MSTest 拆到 [[Projects/CSharp測試屬性共用清單_計劃]]。)
- **前提:** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 的程式)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 先落地;依賴項見〈落地順序〉。
- **依據:** 綁定測試的 18 種情況 88 份結果檔(工作十、十三、十七)。每個數字的樣本大小與限制在〈依據來源〉;工作十、十三的原始資料夾已不在,那幾列依據不可重驗(卷證只存了工作十七的部分檔)。
- **拿不準的與代裁的:** 一律列在總綱 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉(本篇用到的是七、十二、十三、十七、十八;都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核);本篇引到時寫「〈要人裁〉第 N 項」或簡寫「代裁N」。

## 白話

這份修一件事:lumos 替 C# 跑「合約綁的那支測試」時,現在靠看螢幕上的文字判斷有沒有跑到,方案裡有多個測試專案時會誤判成失敗。改成讀 dotnet 自己寫的成績單檔(結果檔)。

## 為什麼

- **綁定測試的尾巴會假紅。** `TreatNoTestsAsError` 在多測試專案的方案裡,只要有一個專案對不到篩選就整個回 1,綁的那支明明通過(工作十實測)。只拿掉尾巴、又遇到不理篩選照印 Passed 的新測試平台會假綠(舊測試平台對不到時沒有 Passed 行,不會),所以拿尾巴與讀結果檔必須同一個提交。

PRIOR-ART: 同 repo 沿用綁定測試閘「跑過的證據」那一層([[Systems/bound-tests-gate]]);讀結果檔借選擇點 C# 那批的零件([[Projects/CSharp選擇點回指_計劃]]:語言表的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`,上限、DTD 拒收、筆數上限都照它,不另訂數字;那批是照微軟 dotnet test 與 TRX 記錄器文件寫的),跑一次與結果夾抽成共用函式 `_cs_trx_run`(選擇點那批 `_ChoiceCsRun.run` 與主線 `_one` 兩邊的差異都只是參數,含各自傳的 `keep_re`;0b 裁示,見〈審計修正紀錄〉r3、r4),綁定測試閘與選擇點那批都走它;原因碼不改結果元組、照 `_spec_gate_judge_items` 已在用的 `tails` 旁路字典帶;「跑過且通過」照 VSTest 結果檔記錄器的 TestOutcome 列舉只認 Passed;世界解是 dotnet 自帶的 trx 結果檔記錄器,所以結果檔借 dotnet。

RETIRE-IF: 上線 12 週後(落地那次照〈到期重看〉換成的日期)從接上的 C# 消費專案治理帳抽樣,母體是帶 C# 明細(`cs_items`)的 `unfilterable` 與 `red-blocked`、`red-advisory` 事件,每條明細算一筆(按「專案+平台根+方法+提交」去重,同一個提交的重跑只算一次;最多 20 筆,不足就全看);人逐筆在那個專案切到事件的 `commit`、照明細的 `root` 與 `method` 重跑那一支、看這次的結果檔,判是誤擋(綁的那支其實跑過且通過)還是真擋;`red-advisory` 不擋人,只算誤判、不算誤擋;誤擋多於真擋 → 照〈回退〉把讀結果檔這一半整半退回(數字是設計者定)。**母體看不到走跳過出口的專案**(`--skip`、`LUMOS_SKIP_BOUND_TESTS` 記 `skipped-flag`、`skipped-env`,拿掉 `run_cmd` 記 `no-config`,這幾種事件不帶 `cs_items`),過不去的專案最常走這幾條,所以判讀時另數同期 C# 專案這三種事件的數量一起看,跳過出口多就把「誤擋多於真擋」當作低估。抽到 0 筆時不判,延到下一次到期(落地那次換成的帶日期 REVISIT 往後加 12 週);**連兩次到期都是 0 筆,就記一句「沒有接上的 C# 專案」交人裁,不再延**。修正關卡那條路量不到(事件寫在隔離工作樹的帳、跟樹一起刪;〈到期重看〉)。

## 現況(讀主線 c555d354e 的 `scripts/lumos` 得到的,實測與讀碼分開標;實作會疊在 [[Projects/CSharp選擇點回指_計劃]] 那批程式之上,那批已有、主線還沒有的另標「選擇點那批」)

| 項目 | 現況 | 怎麼知道的 |
|---|---|---|
| 讀 C# 結果檔 | 選擇點那批已有 `_choice_trx_read`:讀資料夾底下所有 `.trx`,單檔上限 `_CHOICE_MERGE_FILE_MAX`(8MB)、合計上限 `_CHOICE_MERGE_TOTAL_MAX`(64MB),拒收 DTD、有巢狀深度與結果筆數上限,壞檔與超限的當作沒有、碰到的上限記在回傳的 `limits`;命中判法 `_choice_cs_bound_hit`(綁定名可帶類別段或命名空間,由 `_test_ref_method` 切出方法段)、沒結果的說明 `_choice_cs_no_result`(對到兩個以上同名類別時要全部執行過才算);語言表 C# 那列(`_CHOICE_LANGS`)的 `run_env` 帶五個變數:`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`、`VSTestLogger=trx`、`VSTestResultsDirectory`,經 `_kill_run` 的 `extra_env` 只給子程序 | 讀碼(選擇點那批) |
| C# 綁定測試指令 | `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` | 讀碼 |
| C# 跑過的證據 | 主控台文字 `Passed:\s*[1-9]`(`_RAN_EVIDENCE["csharp-xunit"]` 的 `re`);讀者 `_ran_evidence_check`、`_ran_evidence_re`(綁定測試跑法拿它當保尾巴的樣式);決定跳不跳過濾冒煙測試的是 `_bound_tests_check`(靠這一列在不在;`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check`(在隔離工作樹裡跑)都經它);`_ran_count` 也讀 `_RAN_EVIDENCE`,但只讀 `count_re`;`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`,`guard kill` 走 `_kill_run`、不經它 | 讀碼;設計審 r1 編排者 grep 重現;設計審 r2 改稿代理讀碼更正讀者清單;r1 前掃補修正關卡與 `_ran_count` |
| 跑一次與結果元組 | 主線 `_run_bound_tests` 的 `_one` 呼叫 `_kill_run(..., keep_re=<_ran_evidence_re 的樣式>, started=procs)`,同時跑時子程序經 `_BtProcs` 登記,一支出錯或 Ctrl-C 由 `_BtProcs.reap` 收掉同批的程序群組;C# 那列的 `_ran_evidence_re` 回 `Passed:\s*[1-9]`,`_kill_cap` 拿它在輸出太長要截斷時保住那一行;結果元組是 `(node, plat, method, verdict, detail, secs)`,`_spec_gate_judge_items` 與 `_bound_tests_check` 都照六個值拆,`_spec_gate_judge_items` 另用 `tails` 旁路字典收輸出尾巴;逾時記 `red`「超時」、`_bound_tests_check` 當紅擋 | 讀碼;設計審 r1 編排者重現 |
| 工作十三的補丁 | 補丁已遺失,沒存進卷證;在選擇點那批之上沒驗過。範圍 1 用到的行為已逐條寫進正文,不再照補丁 | 設計審 r1 編排者查卷證與暫存區 2026-12-06 |

## 範圍

1. **綁定測試改讀結果檔,拿掉 `TreatNoTestsAsError`(同一個提交)。** 借選擇點那批的零件判讀結果檔(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項),跑一次與結果夾抽成兩邊共用的 `_cs_trx_run`(0b 裁示,見下面〈借什麼、不借什麼〉)。工作十三第二版補丁已遺失(沒存進卷證、在選擇點那批之上沒驗過),這份不再照補丁,會用到的行為逐條寫在下面。
    - 內建指令改成 `dotnet test --filter FullyQualifiedName~{method}`。
    - **借什麼、不借什麼:** 借語言表 C# 那列的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`,以及判定表要用到的 `_choice_trx_limit_note` 與 `_CHOICE_TRX_NOT_FAILED`(結果不是 Passed、也不是 NotExecuted 的算失敗,同選擇點那批的分法)。語言表那一列的取法(只有一處,r4 A1):定一支取列函式 `_cs_lang_row(profile)`(名字照實作定),從選擇點那批 `_choice_run_row` 的迴圈拆出「只取列」那一半——輸入 profile 名,回 `_CHOICE_LANGS` 裡 `profile` 欄對上、而且 `run_env` 為真的那一列,沒有回 None;**不看專案有沒有明寫宣告那個 profile**(綁定測試的 C# 判定是 profile 名、含舊式預設,理由見〈落地順序〉依賴項)。本篇所有「取語言表那一列」的地方都叫它:`_run_bound_tests` 進入工作迴圈前的 fail-closed、`results` 迴圈判走不走判定表、`_ran_evidence_check` 的防呆;選擇點那批的 `_choice_run_row` 也改走它(取列交給它、再加「專案有沒有宣告」那一步),落點同 `_cs_trx_run`(見下面〈落點與代價〉)。**列不在時怎麼認出是 C#(r4 C1):** 主線寫一個常數 `_BOUND_CS_PROFILES = {"csharp-xunit"}`(名字照實作定,值是語言表原本 C# 那一列的 `profile` 值);平台 profile 在這個集合裡、而 `_cs_lang_row` 回 None(語言表拿掉那一列或沒有 `run_env`)時,判沒證據、原因碼照下面 fail-closed 那一句(`no-reader`),**不得退回 `_ran_evidence_check` 的 `Passed:` 判法**。**「跑一次」也不各寫一份(0b 裁示):** 把「建結果夾、照語言表那列的 `run_env` 填環境變數、呼叫 `_kill_run`(帶 `extra_env` 與 `started`)、該讀時讀結果檔、`finally` 刪夾(`ignore_errors=True`)」抽成一支模組層函式 `_cs_trx_run`(名字照實作定)。參數(r4 C2≈A2 補齊):`cmd`、`cwd`、`timeout`、`keep_re`(兩邊各傳自己的)、語言表那一列、結果夾前綴、放結果夾的上層目錄(可為空,空就是系統暫存區)、`started`(同時跑時登記程序用的 `_BtProcs`,可為空)、`read`(配套不在時傳假,不讀)、`read_nonzero`(結束碼非 0 時讀不讀)。回傳 `_kill_run` 的四個值再加解析結果(沒讀時是 None)。逾時一律不讀。**兩項既有行為要保留:** `started` 為 None 時不傳給 `_kill_run`(選擇點那批既有測試的替身沒有這個參數);上層目錄給了但不存在時退回系統暫存區(同 `_ChoiceCsRun.run` 的 `os.path.isdir` 退回)。選擇點那批的 `_ChoiceCsRun.run` 與綁定測試閘的 `_one` 兩邊的差異**全部都是參數**(含 `keep_re`),沒有第二種做法:
      - 選擇點那批:`keep_re` 傳語言表那一列的 `keep_re`、上層目錄是隔離工作樹的上層暫存夾(結果夾跟著工作樹收)、前綴 `lumos-trx-`、不帶 `started`、`read` 為真、`read_nonzero` 為真(基準不綠也要看結果)。
      - 綁定測試閘:`keep_re` 傳 `_ran_evidence_re` 對 C# 那列回的樣式、上層目錄為空(系統暫存區、靠同前綴清理收)、前綴 `_BOUND_CS_RESULT_PREFIX`、`started=procs`、`read` 看讀取配套在不在、`read_nonzero` 為假(非 0 已判紅,不讀)。
    - **落點與代價(0b 裁示):** 抽出的 `_cs_trx_run` 與「選擇點那批改走它」放在**子三實作分支 rebase 上主線之後、在那個分支裡一起做**,算子三實作的一部分(那個分支自己的代碼審會審到);選擇點那批不另改。改完選擇點那批既有的 `t_cs_choice_*` 測試要照綠(〈落地順序〉)。本篇設計階段不動選擇點那批的程式。
    - **依賴被拿掉時 fail-closed(只涵蓋「拿掉語言表 C# 那一列、或那一列沒有 `run_env`」):** 平台 profile 在 `_BOUND_CS_PROFILES` 裡、而 `_cs_lang_row` 回 None(語言表沒有 C# 那一列、或那一列沒有 `run_env`;選擇點那批走「拿掉語言表 C# 那一列」的退法,見〈落地順序〉)時,`_run_bound_tests` 進入工作迴圈前判一次(跟讀取配套檢查同一處),C# 綁定照跑原指令、不帶 `run_env`、不建結果夾、不讀;逾時、結束碼非 0 照舊判紅,其餘判沒證據,原因碼併入 `no-reader`,說明是本篇自己的另一句常數(「語言表沒有 C# 那一列,讀不了結果檔;選擇點那批退掉時本篇要一起退」);不得丟例外(S7)。**不涵蓋選擇點那批整批撤掉:** 那時 `_CHOICE_LANGS`、`_choice_trx_read` 這些名字都不存在,查表會丟 `NameError`。所以〈回退〉的順序是硬規定(本篇先退或同時退,不得只退選擇點那批);不在程式另做防呆(例如 `getattr` 全域名字)的理由:整批撤掉等於本篇依賴的程式全不在,防呆只會把「順序錯」藏成每個 C# 綁定都被擋;用丟例外讓順序錯當場被看見,比靜默擋全部專案好,而且那是人為退法、不是執行期會自己發生的狀況。
    - **跑法:** `_run_bound_tests` 的 `_one` 對 C# 那列(語言表那一列,取法見〈借什麼、不借什麼〉)每次跑都呼叫 `_cs_trx_run`,由它用 `tempfile.mkdtemp(prefix=_BOUND_CS_RESULT_PREFIX)` 建一個結果夾;環境變數照抄 `run_env`、把值為 `None` 的那個(`VSTestResultsDirectory`)填成這個夾,五個照帶(`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`、`VSTestLogger=trx`、`VSTestResultsDirectory=<結果夾>`;前三個跟選擇點那批一致,理由是多專案並行建置互踩;變慢的代價見〈實務隱患〉);`_cs_trx_run` 呼叫 `_kill_run(cmd, cwd, timeout, keep_re=<_one 傳進來的樣式,即 _ran_evidence_re 對 C# 那列回的>, extra_env=<上面那份>, started=procs)`,子程序照舊經 `_BtProcs` 登記;`finally` 用 `shutil.rmtree(結果夾, ignore_errors=True)` 刪夾(刪不掉的不丟例外、不蓋掉已算好的結果,留給一天後的同前綴清理收)。**不暖身,理由照實寫:** 暖身不會多建(第一支反正要建),只是把第一支的建置搬到一次不算結果的先跑裡;不做的理由是(一)暖身那次的逾時要另設一個數字,沒有現成的;(二)綁定測試閘每條綁定只跑一次、沒有選擇點那批「基準一次、壞法要重編」要扣掉建置時間的比較,除了第一支綁定以外沒有好處,多出來的只是一次不算結果的先跑。第一支吃到冷建置的時間,撞到單支逾時就照既有判法判紅;**修正關卡在新建的隔離工作樹裡每次都是冷建置,最容易撞第一支的逾時,出口是調大 `LUMOS_TEST_TIMEOUT` 或 `LUMOS_SKIP_FIX_CHECK`**(見〈實務隱患〉建置變慢那條)。`keep_re` 是 `_ran_evidence_re` 對 C# 那列回的 `Passed:\s*[1-9]`(`re` 鍵):新判法不再拿它算證據,只用來在輸出太長要截斷時把 dotnet 的摘要行留在尾巴裡給人看。
    - **只讀一次、什麼時候不讀:** 有 C# 綁定要跑時,`_run_bound_tests` 進入工作迴圈前判一次讀取配套在不在(`getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 是不是 int;`_choice_trx_read` 載不到配套時回的空結果跟「結果夾真的沒有 `.trx`」一模一樣,所以要先看),結果傳給各工作;配套不在時工作不讀結果夾。配套在時工作裡照樣經 `_choice_trx_read` 呼叫 `_secev_tq()`(借來的函式第一行就是它,本篇不改),但前置檢查已先載入,工作裡的呼叫走快路徑、不並行重載(S7)。`_one` 只在四件事都成立時讀:沒逾時、結束碼是 0(非 0 已判紅,不讀)、配套在、語言表有 C# 那一列——這四件事由 `_one` 傳給 `_cs_trx_run` 的 `read`(後兩件)與 `read_nonzero=False`(結束碼)表達,逾時 `_cs_trx_run` 自己不讀;讀就由 `_cs_trx_run` 用 `_choice_trx_read` 讀一次(單檔 `_CHOICE_MERGE_FILE_MAX` 8MB、合計 `_CHOICE_MERGE_TOTAL_MAX` 64MB,拒收 DTD、巢狀深度與結果筆數上限照它,壞檔、超限的當作沒有),解析結果在刪夾之前帶回。同一個 `(root, cmd)` 去重的幾條綁定共用同一次跑、同一個結果夾與同一份解析結果(S6)。
    - **判定表(一處、一個函式,C# 唯一的判定入口):** 新增一個函式(名字照實作定,例如 `_bound_cs_judge`)同時產生判定、原因碼與說明文字;輸入是讀取配套在不在、語言表 C# 那一列在不在、`_choice_trx_read` 的回傳(`files`、`rows`、`limits`)、綁定名、平台的 profile 名(`_choice_cs_bound_hit` 與 `_choice_cs_no_result` 都要它:不帶 profile 時 `_test_ref_method` 退回只認英數識別字的切法,綁 `類別.中文方法名` 會整串被當成方法名、比不中)與指令有沒有 `{method}`;命中的筆由它呼叫 `_choice_cs_bound_hit(綁定名, profile, 類別, 方法)` 算。逾時與結束碼非 0 在進表之前照舊判紅,不進表。「算不算執行過」只用 `_choice_cs_no_result(res, 綁定名, profile) == ""` 判(它對兩個以上同名類別要全部執行過、否則任一筆執行過),表裡不另寫一份全部或任一的判法;表只負責分原因碼。照下面順序,先中的為準:
      1. 讀取配套沒部署,或語言表沒有 C# 那一列(`_cs_lang_row` 回 None 而 profile 在 `_BOUND_CS_PROFILES`,見上一條)→ 沒證據,原因碼 `no-reader`,說明是本篇自己的兩句整句常數(各含標記、不帶變數;修法分兩句):配套沒部署那句講「結果檔讀取配套沒部署」並教人 `lumos update`;語言表沒有 C# 那一列那句講「語言表沒有 C# 那一列,讀不了結果檔」,修法是本篇要跟選擇點那批一起退(見上一條,不教 `lumos update`)(S7、S10)。
      2. 命中的筆裡有一筆不是 Passed、也不是 NotExecuted → **紅**(不是原因碼),說明「結果檔記綁的那支沒通過」;結束碼是 0 也一樣(指令被 `| tail`、`|| true` 吞掉結束碼時才會走到)。只認 Passed 是「跑過且通過」,其他值(Failed、Error、Timeout 等)不逐一列舉,一律走這列(S1)。
      3. `_choice_cs_no_result(res, 綁定名, profile) == ""` → 綠;走到這列時命中的筆只有 Passed 與 NotExecuted,算得到執行過的就是 Passed(同一類別裡 Passed 加 NotExecuted 也是綠,例如 Theory 被略過一列)。
      4. `limits` 不是空的(碰到上限,而讀得到的結果裡綁的那支沒有判綠或判紅的筆)→ 沒證據,原因碼 `over-limit`(S4)。
      5. `files` 是 0(結果夾裡一份可解析的結果檔都沒有)→ 沒證據,原因碼 `no-trx`。
      6. 有可解析的結果檔,但綁的那支一筆都沒有(含整份零筆:篩選打錯、`#if` 排除、混合方案裡綁在新測試平台專案的那支都落這裡)→ 沒證據,原因碼 `no-match`。**`no-match` 不算新測試平台訊號**(新測試平台是零份結果檔,落 `no-trx`)。
      7. 有命中的筆、沒有一筆失敗、而第 3 列不綠(全部是 NotExecuted;或只綁方法名、對到兩個以上同名類別,有 Passed 也有 NotExecuted)→ 沒證據,原因碼 `not-executed`。同名跨類別那型的說明用 `_choice_cs_no_result` 回的「分不出綁定的測試有沒有被執行」那句,修法教改綁 `類別.方法`。
      8. 兜底:前面都不中 → 沒證據,原因碼 `unclassified`,說明講「判定表沒有接住這種結果,回報工具鏈」;照上面七列的推法走不到這列,留著是不讓結果落空。
      說明文字的順序:先一個固定標記(下面〈規格閘與修正關卡第 4 項〉),再接原因碼對應的修法,最後才是原因(修正關卡把說明截成 200 字,修法放前面才看得到;S10)。原因:`no-reader` 用本篇自己的常數,其餘用 `_choice_cs_no_result` 的文字(它帶上限那句 `_choice_trx_limit_note`)。修法依原因碼:
      - `no-reader`:兩句分開——配套沒部署教 `lumos update`;語言表沒有 C# 那一列講要跟選擇點那批一起退(上面第 1 列)。
      - `over-limit`:指令有 `{method}` 時教收窄篩選;沒有 `{method}`(整套跑)時教「在 `run_cmd` 加 `{method}` 或拆測試專案」(篩選對整套跑沒得收窄)。**因巢狀深度超限而來的 `over-limit`**(結果檔結構異常):不教收窄篩選(收窄不會讓巢狀變淺),改講「結果檔結構異常(巢狀過深)」;判法是 `limits` 的鍵不是「單檔大小」「合計大小」、而是 `_TrxStream` 丟出的巢狀深度那句訊息(`_choice_trx_read` 把 `_TrxLimit` 的訊息原樣當鍵記進 `limits`;結果筆數上限的鍵也是這一類,實作時照訊息文字分巢狀深度與筆數,筆數那種仍照一般 `over-limit` 教收窄篩選)。
      - `no-trx`:教拿掉自帶的 `--logger`、`--results-directory`,另加「測試在容器或遠端跑」與「結果檔不完整或測試主機當掉」兩句(解析失敗的半份檔、帶 DTD 或壞位元組的檔被當成沒有,也落這列;分不出是哪一種,所以兩句並列,不只教拿掉 `--logger`)。
      - `no-match`:教核對綁定名(巢狀類別寫 `外層+內層.方法` 或 `內層.方法`),再接固定一句「NUnit 參數化測試改綁同一個類別裡不帶參數的測試,泛型類別或參數化夾具改綁只有方法名(這幾種的名字帶括號,目前比不中)」(範圍 1「帶括號的名字不正規化」),另加「結果檔不完整或測試主機當掉」一句(結束碼被吞時,當掉那次的結果檔可能零筆而落這列),再加「或結果夾裡的檔不是 VSTest 結果檔」一句(結果夾裡混進根元素不是 `TestRun` 的 XML 時,讀得進來但一筆都對不到,也落這列;〈實務隱患〉混進 `.trx` 夾具那條)。
      - `not-executed`:教看跳過條件或改綁 `類別.方法`(同一個泛型類別的兩個實例、或參數化夾具的兩組參數,只綁方法名而一個通過一個被跳過時也落這列,照既有「分不出」那句;這型沒有綁法能指到單一實例——綁帶類別段會落 `no-match`——出口是 `--skip --note`,〈實務隱患〉;r9)。
      原因碼由這張表給,說明文字由同一個函式用同一份讀取結果組,不另判一次。
    - **比對用的綁定名:** 交給 `_choice_cs_bound_hit`、`_choice_cs_no_result` 之前,判定表把綁定名裡的 `+` 換成 `.`(巢狀類別的類別全名用 `+` 接,`_choice_cs_bound_hit` 切結果檔的類別用 `.` 與 `+`、切綁定名只用 `.`);篩選仍用原綁定名。所以 `外層+內層.方法` 篩得到也比得中;`外層.內層.方法` 篩選對不到(dotnet 的全名是 `外層+內層.方法`),落 `no-match`,說明教人改寫(〈實務隱患〉)。
    - **帶括號的名字不正規化(設計審 r7 後裁,2026-12-07):** 結果檔裡的 `name`、`className` 原樣比對,不拿掉括號段。NUnit 參數化測試(`name` 是 `Param(1)`)、NUnit 泛型類別(`className` 是 `ns.Foo<Int32>`)、參數化夾具(`Ns.Fx(1)`)的名字帶括號([[Verification/2026-12-07_CSharp結果檔落地前手驗]]),綁 `Param`、`Foo.G`、`Fx.F` 都比不中,落 `no-match`(沒證據、擋下)。比不中的是「綁定名要比的那一段帶括號」:只綁方法名 `G` 而括號在類別名上(`ns.Foo<Int32>` 的 `G`)、或括號在沒被比到的外層段(`ns.Outer<Int32>+Inner` 綁 `Inner.G`)照舊比得中,那支測試確實跑過,判綠是對的(r8 c4)。判定表 `no-match` 的說明多帶固定一句:「NUnit 參數化測試改綁同一個類別裡不帶參數的測試,泛型類別或參數化夾具改綁只有方法名(這幾種的名字帶括號,目前比不中)」(固定句,不看結果檔內容決定印不印,所以只用 xunit 的專案綁定名打錯字落 `no-match` 時也會看到;它是修法,排在「核對綁定名」那句之後、「結果檔不完整或測試主機當掉」之前,r8 a1、c2;修正關卡截 200 字的那行可能截掉它,完整說明看 `lumos bound-tests` 的輸出)。xunit 與 MSTest 的 `name` 是純方法名,不受影響;目前接上的 C# 消費專案只用 xunit。**為什麼不做:** 設計審 r5–r7 連三輪在「從顯示名字拆掉參數段」這一塊找到會把內層測試誤算成外層的洞(r6 c3、r7 c2,引號與括號的判讀),折入條數沒有減少;微軟 vstest 的規格明寫各轉接器的完整名字格式沒有統一、不能依賴,另給 `ManagedType`、`ManagedMethod` 兩個結構欄位(〈依據來源〉)。所以這份不從顯示名字反解;要支援時另開計劃,先驗結果檔有沒有帶那兩個欄位(〈到期重看〉)。選擇點那批的 `_choice_trx_read`、`_choice_top_level`、`_choice_cs_bound_hit` 這份都不改比對規則。PRIOR-ART:vstest RFC 0017(不依賴名字格式、另給結構欄位);本篇照它的方向,先不做反解。
    - **整套跑:** 指令沒有 `{method}` 時也走同一張表:綁的那支要有命中且通過才綠,沒命中照 `no-match`;不再是「任一筆執行過就算」。
    - **超過上限:** 不退回看主控台文字(中文語系印的不是 Passed;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七、十三項;S4)。
    - **事件原因:** 不新造 `unproven` 事件。`_bound_tests_check`(`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check` 都經它)記 `unfilterable` 那筆、以及紅那條路記 `red-blocked`、`red-advisory` 那筆時,`_bound_tests_log` 加可選參數 `extra=None`,逐鍵寫進帳的頂層欄位,同既有 `secs`、`calc_secs` 直接寫頂層的寫法(不巢狀成 `extra` 一欄)。這一筆裡有 C# 綁定證不出或判紅時帶這幾欄(撤除條件要逐筆判誤擋,判讀資料要在事件當下寫進帳,事後重建不出來):
      - `lang`:值固定 `"csharp"`。
      - `cs_items`:每條 C# 證不出或判紅的綁定一個物件 `{"method": 綁定名, "root": 平台根, "reason": 原因碼}`;證不出的原因碼是判定表的六個,判紅的是 `failed`(判定表第 2 列,結果檔記綁的那支沒通過)、`timeout`(逾時)、`exit-code`(結束碼非 0),紅的三個名字照實作定。**大小沿用帳本既有的單行政策,不自訂條數上限:** 寫帳前照 `_gate_event_fit` 的規則對 `cs_items` 做一次——整行(照 `_append_governance_log` 實際寫的那一行量)超過 4096 位元組就從清單尾端丟到裝得下(二分找最多能留幾筆),丟了就記 `cs_items_truncated`(旗標值 `True`)。`_bound_tests_log` 現在直接走 `_append_governance_log`、不經 `_gate_event_build`,所以**不直接呼叫 `_gate_event_fit`**(它自己組事件來量,組出來的行跟 `_bound_tests_log` 寫的不同,量的跟寫的不是同一行);改成**直接呼叫它底下那支 `_gate_event_fit_drop(extra, "cs_items", size)`**(它只收「要丟的清單」與「量整行長度的回呼」,不綁事件組法),`size` 回呼量的是 `_bound_tests_log` 補完全部欄位後實際寫進帳的那一行。**量法(r4 C4):** `_append_governance_log` 寫行時才補 `ts` 與 `commit` 兩欄(`json.dumps({"ts": ts, "commit": commit, **事件}, ensure_ascii=False)` 加換行),回呼自己看不到;所以回呼量的時候用同格式的佔位值補上這兩欄(`ts` 用 25 字元的 ISO 時間字串佔位、`commit` 用 40 字元佔位,是 `git rev-parse --short` 可能長度的上界,量出來只會大不會小),照同樣的 `json.dumps` 參數組一行、算 UTF-8 位元組數。擇這一種、不讓 `_append_governance_log` 另開量長度的出口,理由:它被很多閘共用,為這一處改它的介面牽連面大,佔位值法只在 `_bound_tests_log` 裡。S5 那列斷言量的是**實際寫進帳的那一行**(讀帳最後一行、不超過 4096 位元組),不是回呼量到的數字。這樣截斷旗標命名(`<鍵>_truncated`)、二分與單位都跟既有的一致。
      - `cs_reasons`:只數證不出的,按平台根分的計數 `{"<平台根>": {"<原因碼>": 次數}}`,原因碼是判定表的 `no-reader`、`over-limit`、`no-trx`、`no-match`、`not-executed`、`unclassified` 六個,只寫出現過的;判紅的原因碼不進它。它跟 `cs_items` 的關係:`cs_reasons` 數的是全部證不出的條數、不受 `cs_items` 截斷影響;`cs_items` 沒被截(沒有 `cs_items_truncated`)時,把它裡面原因碼是證不出那六個的按 `root` 加總,就等於 `cs_reasons`。保留它是讓〈到期重看〉不用逐條加總就數得出各原因碼的次數。
      - 平台根的寫法:平台設定的 `root` 與 repo 根各自先 `resolve()` 再取相對路徑、用 `/` 分隔,等於 repo 根時寫 `.`;取不到(根在 repo 外)時寫**設定裡的原字串**(例如 `../shared-tests`,相對路徑),**不寫解析後的絕對路徑**(版控帳不帶本機帳號路徑、跨機器去重鍵穩定;`cs_items.root` 與 `cs_reasons` 的鍵同一個寫法);整段不得丟例外(連 `resolve()` 都失敗也是寫設定裡的原字串)。單一設定的舊式專案平台根沒先解析、repo 放在符號連結底下也照這個寫法算。
      - **靜態判紅不進這幾欄:** 綁定懸空、偽證據、名字不合法在 `plan` 階段就判紅(不跑、不進判定表),它們**不進 `cs_items`、不帶原因碼**(沒跑過,不在 RETIRE-IF 抽樣母體;抽樣要判的是「跑過的結果檔誤擋」,靜態判紅沒有結果檔可重跑);事件的 `lang` 照原規則判(同批有 C# 綁定進了 `cs_items` 才帶;只有靜態判紅的那批 C# 綁定,`lang` 照舊不寫、也不寫別的 C# 欄位)。
      不另帶頂層 `root` 欄:平台根在 `cs_reasons` 的鍵與 `cs_items` 每條裡。同批裡非 C# 的證不出與紅(其他語言的跑過證據、過濾探針)不進這幾欄、也不讓 `lang` 出現,照舊只進 `nodes` 與 `note`;整批沒有 C# 綁定證不出或判紅時這幾欄都不寫。欄名用 `cs_reasons` 不用 `reasons`:別處 `ck` 記錄已有一個清單形狀的 `reasons`。計數單位是綁定條數:共用同一次跑的幾條各計一次(S5)。
    - **寫死的說明句:** `_bound_tests_check` 裡寫死的「這一支跑完回成功,但它自己的輸出裡看不到有跑過任何測試」,C# 列改成判定表給的說明(標記、修法在前)後面再接 `(節點 [方法])`,其餘語言照舊;所以修正關卡截 200 字的那行(`無法確認測試真的跑過:` 接第一條)看得到修法(S10)。`cmd_bound_tests` 與 `code-loop check`(`_cl_say_bound`)在 `unfilterable` 時另印的通用那句「設定檔在 `test.run_cmd`」只在有非 C# 的證不出、或 C# 的原因碼有 `no-trx` 時印;其餘 C# 原因的修法已在說明裡(S10)。為了讓兩個呼叫端判得出要不要印,`_bound_tests_check` 回 `unfilterable` 的字典多帶兩欄:`cs_reason_codes`(這一批 C# 證不出出現過的原因碼,排序過的清單)與 `non_cs_unproven`(有沒有非 C# 的證不出或過濾探針沒過,布林);其他狀態不帶。通用那句印的條件就是 `non_cs_unproven` 為真或 `cs_reason_codes` 含 `no-trx`。**這兩欄與 `hints` 為什麼各自另加、不沿用既有欄位(A4):**
      - `hints`:既有的 `not_run`、`not_run_reason` 講的是「受波及合約測試另有幾支沒跑」,語意是沒跑到的事實、印成「提醒:受波及合約測試另有 N 支沒跑——…」;`hints` 講的是「設定寫法有風險,建議改」,跟有沒有跑無關、各狀態(`red`、`unfilterable`、放行)都可能有,語意不同,硬併進 `not_run_reason` 會讓只看它的呼叫端(例如推送放行時的轉印)把設定建議當成沒跑的原因,所以另開一欄。
      - `cs_reason_codes`:原因碼只存在於判定表的結果與 `cs_items`(事件),回傳字典原本沒有,兩個呼叫端判通用那句要不要印需要它,不能由既有欄位算出;只放 `unfilterable`。
      - `non_cs_unproven`:同上,既有欄位分不出證不出的是 C# 還是別的語言;只放 `unfilterable`。
    - **`TreatNoTestsAsError` 的提醒寫成正式行為:** 消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 而且值是 true 時(`TreatNoTestsAsError=true`,不分大小寫、等號兩邊可有空白;`=false` 不印),綁定測試閘提醒一行(平台名加「這個尾巴在多測試專案的方案裡,篩選對不到的那個專案會回 1,綁的那支通過也判紅;結果檔已經判得出有沒有跑到,建議從 `test.run_cmd` 拿掉」),本篇另寫一個話術常數(名字照實作定,例如 `_BOUND_CS_TREAT_NO_TESTS_HINT`),以「提醒:」開頭;不重用選擇點那批的話術常數(它講 choice-kill 的「基準」,理由見〈審計修正紀錄〉r1 組七)。**偵測規則只留一套(A5):** 寫成一支判斷函式(名字照實作定,例如 `_cs_treat_no_tests_on(cmd)`:值是 true 才回真、不分大小寫、等號兩邊可有空白),綁定測試閘與選擇點那批兩邊共用;選擇點那批的偵測(現在是 `"TreatNoTestsAsError" in str(run_cmd)` 子字串)改用它,同〈借什麼、不借什麼〉的落點寫法(在子三實作分支做、算子三實作的一部分)。話術常數各自保留(受眾不同)。**行為會變:** 選擇點那批原本 `TreatNoTestsAsError=false` 也會提醒,改共用後 `=false` 不再提醒(`=false` 不是會假紅的設定,原本是誤報)。印出點:`_bound_tests_check` 的回傳字典多一個 `hints` 清單帶這一行(每個帶尾巴的 C# 平台一行),**每個回傳狀態都帶**(放行、`red`、`unfilterable` 都一樣),三個呼叫端照它們現在各自的印法出去——`cmd_bound_tests` 不帶 `--json` 時**一律印到標準輸出(放行、`red`、`unfilterable` 所有分支,r4 C3)**;理由:推送前掛鉤放行時是靠「提醒:」開頭的行轉印、不靠通道,放行分支本來就印標準輸出,所以全部分支統一,不跟「該分支其他提示」的通道(`red`、`unfilterable` 的其他提示可能走標準錯誤)走;帶 `--json` 時只放在 JSON 的 `hints` 欄、不另印到標準輸出;`code-loop check` 由 `_cl_say_bound` 在各狀態都印到標準輸出(`red`、`unfilterable` 分支同),推送前掛鉤放行時靠「提醒」這個詞轉印(`_cl_ok_forward_re`);修正關卡把它併進自己的 `notes`。不擋、不替人改指令(S8)。只認指令字串:這個設定寫在 `.runsettings` 檔、用 `--settings` 帶進來時認不出、不提醒(〈實務隱患〉)。
    - **規格閘與修正關卡第 4 項:** `_spec_gate_verdict` 遇到 `unproven` 原本回固定句「弱證據:一支都沒跑到(匯入錯、檔名錯、環境缺?)」,把原因丟掉。C# 判定表給的說明前面加一個固定標記(常數名照實作定,值例如 `結果檔:`,照 `_NAME_COLLISION_TAG` 的寫法),`_spec_gate_verdict` 在認 `撞名:` 那一支旁邊多認這個標記:`verdict` 是 `unproven` 而 `detail` 以它開頭時,跟 `撞名:` 一樣原樣回那段說明(`"weak", str(detail)`),不另加「弱證據:」、不蓋成固定句;修正關卡第 4 項經 `_spec_gate_judge_items` 走同一條(S10)。
    - **推送前規格閘判逃逸:** 推送前規格閘(`_spec_gate_push_check` 經 `_spec_gate_push_scan` 呼叫 `_spec_gate_push_one`;`_spec_gate_push_one` 再呼叫 `_spec_gate_judge_items` 重跑風險低計劃留痕裡的測試)拿 `_spec_gate_verdict` 回的原因判要不要自動記逃逸(原因全是「環境沒跑起來」的不記,判法是 `_spec_gate_push_one` 裡看原因在不在 `_ENV_MISSING_WHYS`)。新原因碼的分法:`no-reader` 的兩句(配套沒部署、語言表沒有 C# 那一列)算環境問題,不記逃逸;`over-limit`、`no-trx`、`no-match`、`not-executed`、`unclassified` 與判紅都不算,照舊記逃逸。做法:「環境沒跑起來」**只留一處判斷**:`no-reader` 的兩句說明是整句常數(含標記、不帶變數),併進 `_ENV_MISSING_WHYS` 這個集合(它現在是由 `_ENV_MISSING_EVIDENCE` 衍生的字串集合,實作改成「衍生的集合再加上這兩句」,例如 `frozenset(…) | {兩句}`);推送前那處的判斷(`why not in _ENV_MISSING_WHYS`)**不動**。不把它們塞進 `_ENV_MISSING_EVIDENCE` 那張表本身(那張表以測試格式為鍵、存的是輸出樣式,形狀不同;它的讀者取 `spec["re"]`)(S10)。
    - **介面怎麼改:**
      - `_RAN_EVIDENCE["csharp-xunit"]` 那一列保留(`_bound_tests_check` 靠它在不在決定跳不跳過濾冒煙測試),**不加任何旗標**:「這個 profile 走判定表」只有一個來源——語言表那一列(由 `_cs_lang_row` 取:`profile` 對上、`run_env` 為真;取法見〈借什麼、不借什麼〉);列不在時以 `_BOUND_CS_PROFILES` 認出是 C#、走 fail-closed(r4 C1)。`re` 鍵保留給 `_ran_evidence_re` 當保尾巴的樣式(`_kill_run` 的 `keep_re`)用,那一列加註「不再算證據」;`fix_hint` 拿掉教人加尾巴那句。(語言表那一列本來就有的 `read_results` 鍵不拿來選列,選列只看 `profile` 與 `run_env`;不得把它當成選列判準以外的第二個來源。)
      - **C# 只有判定表一個入口:** `_run_bound_tests` 的 `results` 迴圈對 `_cs_lang_row(profile)` 回得出那一列的平台直接叫判定表(要拿到綠、紅、沒證據三種結果與原因碼),其餘語言照舊經 `_ran_evidence_check`。`_ran_evidence_check` **不為 C# 加參數、簽名不變**;走判定表的平台不會被叫到它。它那裡加一句防呆:`_cs_lang_row(profile)` 回得出列、**或** profile 在 `_BOUND_CS_PROFILES` 裡卻真的被叫到時,判沒證據、說明寫「C# 走判定表,不該到這裡」,不讀主控台文字(S7)。列不在、profile 在 `_BOUND_CS_PROFILES` 的情況由 `_run_bound_tests` 進工作迴圈前的 fail-closed 先接住(原因碼 `no-reader`),`results` 迴圈同樣用這兩個條件判、不退到 `Passed:` 判法;防呆只是第二道。
      - `_run_bound_tests` 的 `_one` 照上面〈跑法〉呼叫 `_cs_trx_run`(建結果夾、跑、在刪夾之前讀一次),`_one` 回傳在 `_kill_run` 的四個值之後多帶解析結果(沒讀時是 None),所以 `seen[key]` 那處從拆四個值改成五個(只在 `_run_bound_tests` 裡面);結果夾在 `finally` 用 `ignore_errors=True` 刪(正常結束、逾時、例外都走這裡;刪不掉的留給一天後的清理)。SIGTERM、SIGKILL、休眠判死,以及同時跑時 Ctrl-C 或某支出錯(工作執行緒是 daemon,主流程收尾後就往外丟,工作執行緒的 `finally` 跟直譯器結束搶時間,不保證跑到),留下的結果夾一律由一天後的 `_isolated_worktree_sweep` 收(下一句),不另裝訊號處理、不登記進別的收尾登記。同一個 `(root, cmd)` 去重時共用同一次跑與同一個結果夾,**結果夾只讀一次**,結果給所有共用它的綁定(`results` 迴圈裡不再讀檔;S6)。這些情況留下的結果夾殘骸由既有 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收(系統暫存區同前綴、超過一天、沒有保留標記的目錄;不擴 `_lint_new_clean_stale`、不開前綴元組);呼叫位置在 `_run_bound_tests` 開頭,這一次要跑的綁定裡有 C# 的才呼叫一次——`code-loop check`、修正關卡、規格閘判斷三條路徑都經它;`mech_only`、`--skip` 這類不跑綁定測試的路徑就不清,殘骸等下一次有跑時收(S6);結果夾前綴給具名常數 `_BOUND_CS_RESULT_PREFIX`(名字照實作定,照鄰居 `_FIX_CHECK_PREFIX` 的形狀,值不得是別的既有前綴的開頭、也不得以別的既有前綴開頭)。[[Projects/CSharp測試比對_計劃]] 範圍 2 的比對暫存夾也呼叫同一個函式、帶它自己的前綴常數,兩份各自呼叫、程式上互不相依。
      - **原因碼走旁路字典,不改結果元組:** 結果元組維持 `(node, plat, method, verdict, detail, secs)` 六個值。仿 `_spec_gate_judge_items` 已在用的 `tails` 旁路字典,`_run_bound_tests` 多一個選填參數 `reasons=None`(名字照實作定),給一個字典就在 `results` 迴圈對 C# 證不出與判紅的那幾條填 `{(node, plat, method): 原因碼}`(判紅的填 `failed`、`timeout`、`exit-code`);不給不填。只有 `_bound_tests_check` 傳它,再用平台設定的 `root` 組成 `cs_items`、把證不出的原因碼按平台根加總成 `cs_reasons`(平台根寫法見上面〈事件原因〉)。證不出的原因碼由判定表給(優先序就是表的順序:`no-reader` > `over-limit` > `no-trx` > `no-match` > `not-executed` > `unclassified`;單檔 9MB 超限、讀到的檔數為 0 時記 `over-limit`,不記 `no-trx`)。
      - 讀者清單(一起看):`_ran_evidence_check`、`_ran_evidence_re`、`_bound_tests_check`(決定跳不跳過濾冒煙;`cmd_bound_tests`、`_codeloop_guard_verdict` 與修正關卡 `cmd_loop_fix_check` 經它,修正關卡在隔離工作樹裡跑);`_ran_count` 也讀 `_RAN_EVIDENCE`,但只讀 `count_re`,C# 那列沒有這個鍵,本篇不在 `_RAN_EVIDENCE` 加任何鍵,不影響它;`_run_bound_tests` 的呼叫端是規格閘判斷(`_spec_gate_judge_items`;規格閘條款、相依回歸與修正關卡第 4 項都經它)與 `_bound_tests_check`,兩者都照六個值拆結果元組,元組形狀不變所以兩處拆包與 `_run_bound_tests` 裡「平台沒設指令」那一列的組法都不用改——這樣做是為了不讓規格閘與修正關卡第 4 項跟著動(只有 `_spec_gate_verdict` 為了帶原因多認一個標記);`_spec_gate_judge_items` 另有一個呼叫端是推送前規格閘的 `_spec_gate_push_one`(`_spec_gate_push_check` 經 `_spec_gate_push_scan` 呼叫它),它拿原因判要不要記逃逸(判法是看原因在不在 `_ENV_MISSING_WHYS`),新原因碼的分法見上面〈推送前規格閘判逃逸〉;修正關卡第 5 項(受波及合約測試那一項)把 `_bound_tests_check` 的 `reason` 截成 200 字,所以 C# 說明修法放前面;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`。

2. **文件與圖譜。**
   - 綁定測試舊文字同步改:`Systems/bound-tests-gate` 講跑過證據(`_RAN_EVIDENCE`)、dotnet 尾巴、「這一層不驗跑的是不是正確那一支、不比對測試名」的三行 KEY(C# 改讀結果檔、照 `_choice_cs_bound_hit` 比對方法名與類別);`_ran_evidence_check` 說明裡「不比對測試名」那句;`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處;`Systems/測試假綠形態` 反向型四把 C# 的證據列成 `Passed: 1`、天花板段寫「它證的是有東西跑過,不是跑的是你要的那一支」,這兩處對 C# 不再成立,改成指回 [[Systems/bound-tests-gate]];`_SKELETON_RUN_CMD` 上方「尾巴不能省」的註解改寫;`_RAN_EVIDENCE` C# 那列的 `re` 加註不再算證據(只當保尾巴的樣式)。
   - `Systems/bound-tests-gate` 另外兩條 KEY 也改:整套跑那條的天花板「整套跑只證得出『有測試跑過』,證不出『你綁的那一支跑過』」對 C# 不再成立(C# 整套跑也要綁的那支命中且通過),改成註明 C# 例外;證據行不得被輸出截斷砍掉(`keep_re`)那條,對 C# 從「保住證據行」變成「只保 dotnet 摘要給人看」,註明 C# 例外。同一篇加一行寫 C# 專案的 `bound_tests.parallel` 建議維持循序(同一根底下兩個 `dotnet test` 互踩建置目錄,〈實務隱患〉併發),以及舊設定怎麼改(自訂 C# 指令帶 `TreatNoTestsAsError=true` 的,從 `test.run_cmd` 拿掉那段尾巴)。
   - 選擇點那批 `t_cs_choice_run_env` 那條測試的斷言與說明要改(`scripts/test_lumos.py`):本篇上線後 `_run_bound_tests`(合約測試閘)也會帶 `extra_env`(原本只有選擇點那批的呼叫帶),那條測試說明與斷言裡「開關沒開(一般的破壞測試指令、合約測試閘、…)時環境、次數、逾時都照改動前」那一句對合約測試閘不再成立、會翻紅,要拿掉合約測試閘那一項(破壞測試指令、沒有設定檔預設 C#、Kotlin 平台照舊),說明同步改。改 `scripts/test_lumos.py` 要先 `lumos anchor approve` 簽(〈落地順序〉)。
   - 給消費專案看的同一句(舊設定怎麼改)落在下一次發版的 `CHANGELOG.md` 條目(消費專案 `lumos update` 時看得到的只有它);發版時才寫得進去,這只是盡力。
   - 選擇點那批 C# 跑法的說明在 `Systems/guard-kill`(選擇點那批的 WHY 行,`Systems/csharp規則包` 的跑法欄指過去);在那裡補一句「綁定測試閘是 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result` 與共用的 `_cs_trx_run` 的第二個使用者(讀法、比對與跑一次都共用,差異只在參數)」。那一行的原文是「一般的破壞測試指令、合約測試閘與 Kotlin 平台逐字不變」,〔因〕是「沒宣告測試平台的專案預設就被當成 C# 平台,寫成『對 C# 平台』會改到不相干的專案」,〔不選〕是「依平台名一律套用」——整行連同〔因〕〔不選〕一起改:主句拿掉「合約測試閘」(合約測試閘從此也帶 `run_env`、讀結果檔);〔因〕〔不選〕保留給破壞測試指令,另加一句寫明綁定測試閘依 profile 名判 C#(含舊式預設)跟那行否決的做法差在哪:綁定測試閘本來就以 profile 名查 `_RAN_EVIDENCE`、對 C# profile 用 dotnet 的輸出樣式判,舊式預設的專案早就照 C# 判,這份只換證據來源、不擴大套用的專案;破壞測試指令原本沒有任何依 profile 分的行為,依 profile 名套用才會改到不相干的專案。
   - **逐篇寫回什麼(r4 A3):** 每篇 `lands_in` 各寫什麼,落地時照這張清單寫進那一篇(改到的每支檔先要有家)。
     - `Systems/規格閘`:`_spec_gate_verdict` 多認的標記(`unproven` 而 `detail` 以那個標記開頭時原樣回說明,跟 `撞名:` 同寫法),與推送前判逃逸併進 `_ENV_MISSING_WHYS` 的兩句 `no-reader` 整句常數(推送前那處判斷不動)。
     - `Systems/代碼審修正關卡`:第 4 項經 `_spec_gate_judge_items` 走標記原樣回;第 5 項把 `_bound_tests_check` 的 `reason` 截 200 字,所以 C# 說明修法放在前面、原因在後的取捨。
     - `Systems/bound-tests-gate`(預設的家,下列各項寫在這裡):判定表函式、事件欄位(`cs_items`、`cs_reasons`、`lang`、`cs_items_truncated`)與量長度的佔位值法、共用函式 `_cs_trx_run`、取列函式 `_cs_lang_row` 與常數 `_BOUND_CS_PROFILES`、`hints`、`cs_reason_codes`、`non_cs_unproven`;若實作時發現某一項更適合別篇(例如 `_cs_trx_run` 與取列函式放在 `Systems/guard-kill` 的選擇點那批旁邊),照改到的檔的家寫、並在 `Systems/bound-tests-gate` 留 `[[連結]]`。
     - `Systems/guard-kill`、`Systems/測試假綠形態`:照上面兩條既有項目;`Systems/bound-tests-gate` 另寫一行「NUnit 帶括號的名字比不中、落 `no-match`」的限制與守它的測試 `t_bound_tests_cs_trx_bracket_names`。

## 落地順序

- **前提:** **(已成立,2026-12-07:選擇點那批 PR #278、共用清單 PR #277 都已合進主線;子三實作分支 `csharp-l3-s3` 開在合併提交 `b8434b27a` 上,下面寫「還沒合進主線」「rebase 上主線之後」的句子是開工前的歷史寫法;設計審 r6 c2)** 選擇點那批([[Projects/CSharp選擇點回指_計劃]] 那批程式,當時在 csharp-l2b-design 分支)先合進主線、[[Projects/CSharp測試屬性共用清單_計劃]] 落地,這份才開工;這份的範圍是疊在那批之上寫的(代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十七項)。現在只做設計,實作等選擇點那批合進主線後才動手;開工的回頭條件見 [[Projects/CSharp測試屬性共用清單_計劃]]〈落地順序〉第一行 REVISIT(這份又要等那份落地)。
- **依賴項**(那批有、主線還沒有):
  - 語言表 `_CHOICE_LANGS` C# 那列的 `run_env`;
  - `_choice_trx_read`,連同 `_choice_cs_bound_hit`、`_choice_cs_no_result`、`_test_ref_method`、`_choice_trx_limit_note`、`_CHOICE_TRX_NOT_FAILED`,以及它依賴的 `_secev_tq` 的 test_quality 配套;
  - `_kill_run` 的 `extra_env`;
  - `_classify_test_refs` 改走 `_test_ref_method(方法, profile)` 判綁定在不在的那一步(主線判在不在只認英數識別字加 `.`,`外層+內層.方法` 會在真跑之前就被判懸空;選擇點那批這一步帶平台的 profile,`+` 才過得了靜態檢查)。
  - 讀結果檔那幾支(`_choice_trx_read` 等)的例外行為(B1):`_choice_trx_read` 現在接住的例外組含 `LookupError`(檔頭宣告不認得的編碼不會崩,選擇點那批 r2 已加;編排者已核對 `csharp-l2-2026-12` 分支的 `_choice_trx_read` 含 `LookupError`),所以借它不必在本篇另包例外。
  - 本篇另依賴「跑一次」共用函式 `_cs_trx_run`:它不在選擇點那批現有的程式裡,由子三實作分支 rebase 上主線之後,在那個分支新增、並把 `_ChoiceCsRun.run` 改走它(範圍 1〈借什麼、不借什麼〉);本篇的 `_one` 在那之後才呼叫它。
  - 判「這個平台開不開選擇點跑法」的那支(`_choice_run_row`)整支不依賴:它靠設定檔明寫判語言,綁定測試的 C# 判定是平台的 profile 名、含舊式預設,兩者不同(名字見〈審計修正紀錄〉r1 組一)。本篇依賴的是從它拆出來的「只取列」取列函式 `_cs_lang_row`(`profile` 對上、`run_env` 為真,沒有回 None;r4 A1):它同 `_cs_trx_run`,在子三實作分支 rebase 上主線之後新增,`_choice_run_row` 改走它。常數 `_BOUND_CS_PROFILES` 是本篇放主線的(不在選擇點那批)。
- **落地前必驗(S3):** 實作開工前先手驗兩件事,結果存進 Verification:
  - NUnit `[TestCase]`、MSTest `[DataRow]` 的參數化測試,在結果檔 `TestMethod` 的 `name` 是不是純方法名(判定表比的是它)。 **已驗(2026-12-07,[[Verification/2026-12-07_CSharp結果檔落地前手驗]]):NUnit 帶參數(`Param(1)`),MSTest 是純方法名;驗不過。處置見下面「驗不過時怎麼辦」那條 2026-12-07 的裁定:不做名字正規化,NUnit 參數化測試落 `no-match`。**
  - 單一測試專案、篩選對不到時,dotnet 有沒有寫一份零筆的結果檔(工作十七只有兩個測試專案的樣本)。 **已驗(2026-12-07,[[Verification/2026-12-07_CSharp結果檔落地前手驗]]):三個框架都寫一份零筆結果檔、離開碼 0;照原設計落 `no-match`(有可解析的檔、綁的那支一筆都沒有),不判綠。**
  - NUnit 泛型測試類別(`class Foo<T>`)在 `.trx` 的 `className`(`TestMethod` 的 `className`)長相:帶不帶 `` `1 `` 或 `<T>`(r4 正確性席疑點;現有樣本沒有泛型類別),判定表用 `_choice_cs_bound_hit` 切類別段時對不對得上。驗不到(沒環境或沒樣本)就照實寫進〈實務隱患〉那一條(泛型類別名稱形狀)並維持〈到期重看〉那一行回頭條件;驗得到對不上就寫成限制、說明教改綁 `方法名` 不帶類別。 **已驗(2026-12-07,[[Verification/2026-12-07_CSharp結果檔落地前手驗]]):`className` 是 `ns.Foo<Int32>`(短名,沒有反引號與數字);綁 `Foo.G` 比不中、落 `no-match`,寫成限制,說明教改綁只有方法名(〈實務隱患〉)。**
  - 驗不過時怎麼辦:三個框架在設定裡都是同一個 profile(`csharp-xunit`),執行期分不出框架,沒有「只對某個框架關掉讀結果檔」的開關。所以參數化名字驗不過時,這份整份不落地(照舊路:不拿尾巴、不讀結果檔),改設計回設計審。**2026-12-07 裁定(使用者授權編排者做最佳判斷):** 這條「整份不落地」當初的顧慮是 NUnit 參數化名字比不中;實測後確認帶括號的那一筆不會被算成綁定的那支(結果檔裡沒有別的比得中的筆時落 `no-match`,擋下;別的類別有同名不帶括號的測試時的天花板見〈實務隱患〉),而從名字拆參數的設計連三輪設計審都有洞(範圍 1「帶括號的名字不正規化」那條),所以改成:這份照落地,NUnit 參數化測試、泛型類別、參數化夾具列為已知限制(說明帶固定一句教改綁),不做名字正規化;單專案篩不到不寫結果檔時判定照樣是沒證據(落 `no-trx`,不會判綠),落地照走,但〈到期重看〉講 `no-trx` 訊號計數(新測試平台訊號)的那一行,把 `no-trx` 當新測試平台訊號的計數要改成逐個人工確認。
- **整體順序:** 選擇點那批合進主線 → [[Projects/CSharp測試屬性共用清單_計劃]] → 這份與 [[Projects/CSharp測試比對_計劃]](兩者互不相依,都依賴共用清單那份);各自的退法見各自的〈回退〉。
- **這份落地時:** 在 `Systems/bound-tests-gate` 用 `lumos decision-add` 記拿掉 `TreatNoTestsAsError` 的翻案(〈舊否決比對〉)。
- **共用函式與兩處測試(0b 裁示):** 子三實作分支 rebase 上主線之後,在那個分支新增 `_cs_trx_run` 與取列函式 `_cs_lang_row`、把 `_ChoiceCsRun.run` 改走 `_cs_trx_run`、把 `_choice_run_row` 改走 `_cs_lang_row`、把 `TreatNoTestsAsError` 偵測改用共用的那支判斷(算子三實作的一部分,那個分支自己的代碼審會審到;選擇點那批不另改),**改完選擇點那批既有的 `t_cs_choice_*` 測試要照綠**。本篇範圍 2 另要改 `t_cs_choice_run_env` 那條的斷言與說明(合約測試閘不再「照改動前」),改 `scripts/test_lumos.py` 要先 `lumos anchor approve` 簽。「還沒合進主線」只是這份開工前的前提,不是不改選擇點那批的理由。
- **那批被撤回時:** 這份要一起退(〈回退〉)。選擇點那批若走它〈回退〉的「拿掉語言表 C# 那一列」那種退法,本篇要先退或同時退;拿掉之後本篇 fail-closed(C# 綁定一律判沒證據、原因碼 `no-reader`,範圍 1〈依賴被拿掉時 fail-closed〉),不會靜默判綠,但每個 C# 綁定都會被擋。**fail-closed 只涵蓋這一種退法;選擇點那批整批撤掉時名字不存在、會丟例外,所以先退或同時退是硬規定**(不在程式另做防呆的理由見範圍 1)。選擇點那份計劃〈回退〉要補的對應一句交編排者轉給那份,本篇不改它。

## 到期重看

**日期怎麼定:** 下面各行不寫死日期,綁這份落地的事件:它自己的測試 `t_bound_tests_cs_trx_evidence` 出現;`[by:]` 只是條件寫錯時的保底。落地那次推送會被點名,那時把各行改成「上線日加 12 週」的帶日期 REVISIT。**作廢:** 回退時作廢這幾行,寫法是在那一行加 `[closed:日期 理由]`(理由至少 4 個實字;〈回退〉)。

**量法(下面各行共用):** 事件在接上的 C# 消費專案各自的治理帳(`docs/.governance-log.jsonl`),工具鏈沒有跨專案彙整的指令,到期時人逐個專案數;數 C# 綁定測試 `unfilterable` 與 `red-blocked`、`red-advisory` 事件的頂層 `cs_reasons`(證不出的原因碼計數)與 `cs_items`(每條綁定的方法、平台根、原因碼;紅的原因碼只在這裡),去重鍵是「專案+平台根」;同一個提交(事件的 `commit` 欄)的重跑(低風險轉高風險時 `_codeloop_guard_verdict` 會再跑一次)只算一次。**量不到修正關卡那條路:** 修正關卡在自己建的隔離工作樹裡呼叫 `_bound_tests_check`,事件寫在那棵樹的帳、跟樹一起刪,所以下面各行數到的只有推送前閘與 `lumos bound-tests` 那幾條路;冷建置最容易撞逾時的修正關卡偏偏不在樣本裡。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 決定要不要讓修正關卡把綁定測試的事件寫回主工作目錄的帳(現在跟隔離工作樹一起刪,〈到期重看〉與 RETIRE-IF 量不到這條路);要就開計劃
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 綁定測試:照上面量法數 `cs_reasons` 裡 `no-reader`、`over-limit`、`no-trx`、`no-match`、`not-executed`、`unclassified` 各幾次(`unclassified` 出現一次就是判定表有洞,開 Issue);帶 `no-trx` 的「專案+平台根」達 2 個、人工確認那兩個是新測試平台,或同一個「專案+平台根」在 4 個不同日期都有 `no-trx`,就開一份計劃替新測試平台寫專屬的內建指令(`no-match` 不算這個訊號;數字是設計者定)
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 照 RETIRE-IF 抽樣判誤擋與真擋(母體是帶 `cs_items` 的 `unfilterable` 與 `red-*` 事件,人在那個專案照明細的 `root`、`method` 重跑那一支看結果檔);誤擋多於真擋就照〈回退〉退回讀結果檔這一半;`red-advisory` 不擋人,只算誤判、不算誤擋;母體看不到走跳過出口的專案,判讀時另數同期 C# 專案的 `skipped-flag`、`skipped-env`、`no-config` 事件數一起看(跳過多就把誤擋判斷當低估);抽到 0 筆不判,這一行往後延 12 週,連兩次到期都是 0 筆就記一句「沒有接上的 C# 專案」交人裁,不再延
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 量第一個真實 C# 消費專案綁定測試結果檔的單檔與合計大小;任一次碰到上限就開計劃另訂 VSTest 的上限
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 對一個大型 C# 方案(多個測試專案)量一次帶 `run_env` 與不帶的冷建置加跑測試耗時,修正關卡那種新建工作樹的冷建置也量;單支會超過 `LUMOS_TEST_TIMEOUT`(180 秒)就開計劃調 C# 的逾時或重用建置
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 查接上的 C# 消費專案有沒有測試專案把 `.trx` 夾具複製進結果夾(MSTest 的 DeploymentItem,或測試程式自己往結果目錄寫檔);有就開計劃讓讀結果檔只認根元素是 VSTest 命名空間的 `TestRun`
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 查接上的 C# 消費專案有沒有綁帶類別段的泛型類別或參數化夾具測試(`no-match` 事件的 `method` 帶類別段、而那個類別在原始碼是泛型或 `[TestFixture(…)]`):篩選比完整名稱,這型綁定選不到測試(設計審 r5 c1);有就開計劃讓 `{method}` 代入前改寫篩選(例如只代方法名再靠結果檔比類別),沒有就把這行往後延
REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 查接上的 C# 消費專案有沒有用 NUnit(專案檔引用 `NUnit`):有就開計劃支援帶括號的名字,先驗結果檔 `TestMethod` 有沒有帶 `ManagedType`、`ManagedMethod` 這類結構欄位(有就讀欄位,不從顯示名字反解);沒有就把這行往後延

## 不做

- **不替新測試平台(Microsoft.Testing.Platform)做專屬指令。** 它不寫 VSTest 的結果檔,這份一律判沒證據並講明(整個方案都是它時記 `no-trx`;跟 VSTest 專案混在同一個方案時,VSTest 專案照寫結果檔,綁在它專案的那支記 `no-match`)。
- **不改 `guard kill`。** 拿掉 `TreatNoTestsAsError` 後,`guard kill` 在「篩選選不到」時基準那一次結束碼是 0,會判成存活而不是沒跑到;`guard kill` 走 `_kill_run`、不經 `_run_bound_tests`,讀不到這份的結果檔。受影響範圍:`guard kill` 跑的是消費專案設定裡的 `run_cmd`,只有用內建骨架、或照 S2 改過指令(拿掉尾巴)的專案受影響;設定裡自訂指令還帶尾巴的專案不受影響。退場面:目前只能把綁定測試那一半整半退回,沒有只退 `guard kill` 這一塊的做法;〈回退〉的單一平台出口(拿掉那個平台的 `run_cmd`)也會讓 `guard kill` 對那個平台直接擋下回 2,不只綁定測試閘停擺。

REVISIT:[when-test:scripts/test_lumos.py::t_bound_tests_cs_trx_evidence][by:2027-06-30] 開計劃讓 guard kill 的 C# 基準跑也讀結果檔,或證明篩選選不到不會判存活

- **總路線第 3 層另外四樣**(專案檔判定、風險分級認 C# 測試路徑、測試範本、測試品質收證吃結果檔)這份也不做,見總綱 [[Projects/CSharp測試守衛_計劃]] 的〈不做〉;其中「測試品質收證吃結果檔」跟這份讀的是同一種結果檔,另開計劃。

## 實務隱患

- 已排除:金流:本篇不比對、不讀 git 物件,新增的只是讀結果檔與寫自己的結果夾,都不碰收費或扣款;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:對外送出:新增的讀結果檔與寫結果夾都在本機;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 已排除:不可逆:本篇不比對、不讀 git 物件,新增的是讀結果檔與寫自己的結果夾;結果夾正常結束、逾時、例外在 `finally` 刪,SIGTERM、SIGKILL、同時跑時 Ctrl-C 或出錯留下的由一天後的 `_isolated_worktree_sweep` 收,都只是暫存區的殘骸;跑測試那步(寫 `bin/obj`、還原套件連網)照舊
- 守衛面沒有排除:這份就是改推送前的閘。下面逐條寫。
- **併發。** 同一台機器同時兩次推送時:綁定測試每個工作各一個結果夾(`mkdtemp` 各自唯一;範圍 1),清理只刪超過一天的同前綴夾,兩次推送不會互刪。同時跑(`bound_tests.parallel` 大於 1)時 C# 的 dotnet 子程序照舊經 `_kill_run` 的 `started` 登記進 `_BtProcs`,一支丟例外或 Ctrl-C 時同批的程序群組被收掉(S6)。比對的暫存夾見 [[Projects/CSharp測試比對_計劃]]。
- **併發:C# 專案設 `bound_tests.parallel` 大於 1 會互踩建置目錄。** 去重鍵是 `(root, cmd)`、指令裡含方法名,所以同一次推送裡同一個平台根底下會同時開兩個篩選不同的 `dotnet test`,一起寫同一份 `bin/obj`;`run_env` 那三個變數只關節點重用與編譯器伺服器,擋不住檔案鎖,可能結束碼非 0 判紅(沒實測鎖衝突的程度)。預設就是循序([[Systems/bound-tests-gate]] 的並行設定那行不選預設並行,理由就是測試工具可能互搶建置目錄)。處理:不擋這個設定;範圍 2 在 [[Systems/bound-tests-gate]] 加一行建議 C# 專案維持循序。不同推送在同一工作樹互踩 `bin/obj` 也是現有行為,這份不處理。
- **資源。** 結果夾正常結束、逾時、例外在 `finally` 刪(`ignore_errors=True`,刪不掉的留給一天後的清理);同時跑時 Ctrl-C 或某支出錯,工作執行緒是 daemon、主流程收尾後就往外丟,工作執行緒的 `finally` 不保證跑到(每次最多留同時跑的條數那麼多個夾)。這種與 SIGTERM、SIGKILL、休眠判死留下的結果夾,一律由一天後的 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收(`_run_bound_tests` 開頭、這次要跑的綁定有 C# 才呼叫;`mech_only`、`--skip` 不跑就不清,殘骸等下一次有跑時收;範圍 1);結果檔讀取沿用 `_choice_trx_read` 的單檔與合計上限,同一個 `(root, cmd)` 只讀一次,結束碼非 0、逾時、配套不在時不讀(範圍 1)。SIGTERM、SIGKILL 殺掉 lumos 時,dotnet 與測試主機子程序開在自己的程序群組、不會跟著死(`_kill_run` 只在 Ctrl-C 時收程序群組,`_run_bound_tests` 這條路沒裝訊號處理),會跑到結束,卡住的就一直留著並佔著 `bin/obj`,下一次推送的 `dotnet test` 可能撞鎖判紅;這是既有行為,本篇不處理,推送前掛鉤被外層工具逾時殺掉走的就是這條路。
- **綁定測試:建置變慢可能先撞逾時。** `run_env` 關掉編譯器伺服器與節點重用(`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`),每次建置變慢,單支逾時(`LUMOS_TEST_TIMEOUT` 預設 180 秒)、整套逾時(`_BOUND_TESTS_WHOLE_SUITE_TIMEOUT` 600 秒)可能先到;修正關卡在新建的隔離工作樹裡跑,每次都是冷建置,更容易撞到。逾時照既有判法判紅「超時」,高風險推送照紅擋下;出口是調大單支逾時 `LUMOS_TEST_TIMEOUT`(環境變數,0 是不限)、或 `--skip --note`(整道閘、這一次,見〈回退〉的單一平台出口);修正關卡那條的出口是 `LUMOS_SKIP_FIX_CHECK`(整道修正關卡,會留帳)。處理:五個變數照帶,跟選擇點那批一致(理由是多專案並行建置互踩);不暖身(理由見範圍 1〈跑法〉),第一支吃冷建置的時間。關掉重用後慢多少沒量過,量測見〈到期重看〉量冷建置那一行。
- **綁定測試:新測試平台一律沒證據。** 處理:說明文字點名這個原因;混合方案裡綁在新測試平台專案的那支落 `no-match`,說明照 `no-match` 那句(〈不做〉);只有某個平台過不去時的出口是拿掉那個平台的 `test.run_cmd`(見〈回退〉的單一平台出口);`--skip --note` 是整道閘、每次推送都要帶;專屬指令照〈到期重看〉數 `no-trx` 那一行開計劃。
- **綁定測試:讀取配套沒部署。** `_secev_tq` 的 test_quality 配套載不到時 `_choice_trx_read` 回空;處理:說明講「結果檔讀取配套沒部署」、原因記 `no-reader`(範圍 1,S7)。**取捨(⚠ 設計取捨,不改行為):配套不在、或語言表沒有 C# 那一列時,C# 綁定照樣真跑一次**(逾時、結束碼非 0 照舊判紅,其餘判沒證據)——真跑能給出具體的紅(例如測試真的失敗、逾時),不是一律只回「配套沒部署」;代價是白付一次建置時間(擋了還是跑),更新(`lumos update`)後重推要再付一次。不為了省這次建置而改成不跑,因為不跑就連紅都看不到。
- **綁定測試:本機路徑不進版控帳。** 事件的 `cs_items.root` 與 `cs_reasons` 的鍵,平台根在 repo 外時寫設定裡的原字串(相對路徑,例如 `../shared-tests`),不寫解析後的絕對路徑:帳在消費專案的版控裡,絕對路徑帶本機帳號與目錄,也讓同一個平台根在不同機器上去重鍵不同(範圍 1〈事件原因〉)。
- **綁定測試:使用者指令自帶 `--results-directory`。** 結果檔寫到別處,判成沒證據(誤擋,原因碼 `no-trx`)。處理:選擇點那批的 `_CHOICE_NO_RESULT_HEAD` 已把它列為可能原因,`_choice_cs_no_result` 的文字照用就帶到,本篇不重複;判定表接在 `no-trx` 後面的修法教人拿掉;不替人改指令。
- **綁定測試:使用者指令自帶 `--logger "console;…"`。** 工作十三實測會零份結果檔(誤擋);自帶 `--logger trx` 沒事;html、junit 記錄器沒測。處理:說明文字點名;見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第七項。
- **綁定測試:固定 `LogFileName` 加多專案會互相覆蓋。** 處理:內建指令不設檔名,讓 dotnet 自己取;使用者自己設的不管。
- **綁定測試:測試在容器或遠端跑。** 結果檔不在本機暫存夾,判沒證據。處理:選擇點那批的 `_CHOICE_NO_RESULT_HEAD` 沒有「容器或遠端」;本篇只另加這一句,接在判定表 `no-trx` 的說明後面(`_choice_cs_no_result` 的文字之外),不改選擇點那批的常數。
- **綁定測試:消費專案行為會變。** 已經照舊指令寫進設定的專案不會自動改;舊指令帶尾巴在多專案方案仍會假紅。處理:舊設定怎麼改寫在 [[Systems/bound-tests-gate]] 與下一次發版的 `CHANGELOG.md` 條目(範圍 2);閘看到自訂指令帶 `TreatNoTestsAsError=true` 時印一行提醒(範圍 1 的正式行為,S8)。
- **綁定測試:提醒只認指令字串。** 指令寫 `TreatNoTestsAsError=false` 不提醒(那不是會假紅的設定);這個設定寫在 `.runsettings` 檔、用 `--settings` 帶進來時,指令字串裡沒有這個詞,認不出、不提醒,多專案方案照樣回 1、判紅,人看到的是 `rc=1` 那行。處理:承認這個限制,不去讀 `.runsettings`(要解析使用者的設定檔,跟本篇「不替人改指令、只看指令」的範圍不合)。
- **綁定測試:沒設 `test_profile` 的舊式專案一律當 C#。** `load_platforms` 在沒設 `test_profile` 時預設 `csharp-xunit`,所以沒宣告平台的非 C# 專案也走判定表,事件的 `lang` 會標成 `"csharp"`,混進〈到期重看〉與 RETIRE-IF 的樣本。判定本身跟改動前一樣(改動前這些專案也是拿 dotnet 的 `Passed:` 樣式判、一樣證不出)。處理:到期抽樣時人到那個專案看設定裡的 `run_cmd` 是不是 `dotnet test`,不是就剔掉;不改預設 profile(那是全部舊式專案的相容行為)。
- **綁定測試:結果檔格式只在 xunit 2.9 驗過。** NUnit、MSTest 的結果檔沒看過:參數化測試(`[TestCase]`、`[DataRow]`)在結果檔 `TestMethod` 的 `name` 是不是純方法名、被略過的(Ignore、Inconclusive)記成什麼結果都不知道;略過記成 Passed、NotExecuted 以外的值會判紅。處理:兩件都列為〈落地順序〉的落地前必驗(S3)手動驗,對不上就照實寫成限制(參數化名字驗不過的處置見〈落地順序〉2026-12-07 裁定)。存在性檢查認不認得 NUnit、MSTest 的測試見 [[Projects/CSharp測試屬性共用清單_計劃]]。 **2026-12-07 補驗:** NUnit 參數化 `name` 帶參數、四種略過都記 NotExecuted;NUnit 參數化測試不做名字正規化、落 `no-match`,說明教改綁不帶參數的測試(範圍 1;
- **綁定測試:同名不同類別。** 只綁方法名、兩個類別有同名方法時,照 `_choice_cs_no_result` 的讀法對到的要全部執行過才算,有一個被跳過就判沒證據,說明教人改綁 `類別.方法`(範圍 1;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十二項)。
- **綁定測試:同名類別其中一個被排除時判綠。** 只綁方法名、兩個類別有同名方法,其中一個被 `#if` 或所在專案沒建出來而不在結果檔裡時,結果檔只看得到另一個的 Passed,判綠;靜態檢查看得到兩個,綁的人本意可能是被排除的那個。這是已知天花板:判定只看結果檔裡有什麼。處理:說明文字與文件教人有同名時改綁 `類別.方法`。
- **綁定測試:巢狀類別寫成 `外層.內層.方法`。** dotnet 的全名用 `+` 接巢狀類別,這樣寫篩選對不到、記 `no-match`(靜態檢查照樣認得它存在)。處理:判定表比對前把 `+` 當段分隔,所以 `外層+內層.方法` 與 `內層.方法` 都比得中;`no-match` 的說明教人改成這兩種寫法(範圍 1)。
- **綁定測試:結果夾裡混進不是這次跑出來的 `.trx`。** `_choice_trx_read` 遞迴讀結果夾底下所有 `.trx`、不看根元素;測試專案若把 `.trx` 夾具複製進結果夾(MSTest 的 DeploymentItem,或測試程式自己往結果目錄寫檔;MSTest 的複製行為沒實測過),會被當成這次的結果,夾具裡剛好有綁的那支 Passed 就判綠。結果夾是這次專用的新夾,只有 dotnet 與測試本身會往裡寫,所以條件窄。處理:讀法是選擇點那批的,本篇不改;承認這個缺口,回頭條件見〈到期重看〉查 `.trx` 夾具那一行。
- **綁定測試:NUnit 帶括號的名字比不中。** 結果檔裡的名字已驗:NUnit 參數化測試是 `Param(1)`、泛型類別是 `ns.Foo<Int32>`、參數化夾具是 `Ns.Fx(1)`(落地前必驗與設計審 r5 正確性席實跑)。這份不做名字正規化,所以綁 `Param`、`Foo.G`、`Fx.F` 一律落 `no-match`(擋下、不判綠);泛型類別與參數化夾具另外連篩選都選不到(`--filter FullyQualifiedName~Foo.G` 比的是完整名稱 `Ns.Foo<Int32>.G`,結果檔零筆,同樣落 `no-match`;實測 `~G<Int32>.M` 才選得到;巢狀 `Inner.T2` 篩得到、`C.Inner.T2` 篩不到)。處理:`no-match` 說明帶固定一句(參數化測試改綁同類別裡不帶參數的測試;泛型類別或參數化夾具整個類別的類別名都帶括號,改綁只有方法名);真的只有參數化測試可綁時出口是 `--skip --note`;同一個泛型類別的兩個實例(或參數化夾具的兩組參數)只綁方法名、一個通過一個被跳過時落 `not-executed`,沒有綁法能指到單一實例,出口同樣是 `--skip --note`(r9)。**天花板(r8 c5):** 綁只有方法名 `Param`,類別 A 的 `Param(1)` Failed、類別 B 有不帶括號的 `Param` Passed 時,A 那筆比不中、同名跨類別那列也不觸發,判綠——綁到的 B 那支確實通過,A 的紅靠結束碼判(結束碼不是 0 進表前就判紅),只有指令吞掉結束碼(〈實務隱患〉「結果檔不完整、或主機當掉而結束碼被吞」那條)才會漏;同樣在結束碼被吞時,只有 `Param(1)` Failed 會落 `no-match` 而不是紅(照樣擋下,帳上記 `unfilterable`)。自訂名字 `TestName = "Custom"` 的 `name` 是 `Custom`,綁方法名同樣落 `no-match`(實測)。回頭條件見〈到期重看〉NUnit 那一行與泛型類別那一行。
- **綁定測試:結果檔超過上限。** 上限是選擇點那批沿用的數字(單檔 8MB、合計 64MB)。量級:依工作十七樣本(`03-red-nofilter`,54 筆、約 73KB)每筆約 1.35KB,單檔上限約 6000 筆、合計上限約 47000 筆;測試把輸出寫進結果檔時每筆更大、門檻更低。整套跑(單一測試組件超過約 6000 支)與大型 Theory(單一方法展開超過約 6000 列)容易碰到;大套件沒實測過。碰到時判沒證據、說明講明是上限:指令有 `{method}` 教收窄篩選,沒有 `{method}` 教在 `run_cmd` 加 `{method}` 或拆測試專案(範圍 1);大型 Theory 篩選本來就只對到那一支,收窄不了,出口只有 `--skip --note`。回頭條件見到期重看那一行(量真專案結果檔大小)。
- **綁定測試:測試程序當掉時說明講錯原因。** 工作十七:堆疊溢位時 45 筆全過但結果檔總結是失敗。處理:結束碼非 0 時先照既有流程判紅,不走到讀結果檔那一步。
- **綁定測試:結果檔不完整、或主機當掉而結束碼被吞。** 寫到一半被殺的半份檔、帶 DTD 或含壞位元組的檔,`_choice_trx_read` 都當作沒有,落 `no-trx`;主機當掉(工作十七 `07-stackoverflow-filter`:兩份結果檔都零筆、其中一份總結是失敗)而指令被 `|| true` 吞掉結束碼時,落 `no-match`。判定都是沒證據、不會判綠,但從讀取結果分不出是哪一種(`_choice_trx_read` 不回解析失敗的份數,也不讀結果檔的總結)。處理:`no-trx` 與 `no-match` 的說明都另加「結果檔不完整或測試主機當掉」一句,跟原本的修法並列,不只教拿掉 `--logger`(範圍 1);分不出來這件事照實承認。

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
| 1 跑一次與結果夾抽成共用函式 `_cs_trx_run` | 選擇點那批 `_ChoiceCsRun.run` 與主線 `_one` 做同一串事(建結果夾、照 `run_env` 填環境變數、`_kill_run`、讀、刪),兩邊的差異(上層目錄、前綴、`started`、逾時與非 0 時讀不讀)全是參數:那支寫死前綴 `lumos-trx-`、不帶 `started`、沒逾時一律讀,主線 `_one` 帶 `started=procs`、非 0 不讀。r2 曾以選擇點那批尚未合併為由代裁兩邊分開寫;實作時那批已先合進主線,這個理由不成立,r3 改抽共用(原句見〈審計修正紀錄〉)。主線 `_isolated_worktree_sweep(rr, "lumos-ckshard-")` 是自訂前綴加同前綴清理的先例 | 0b 裁示 2026-12-07(編排者依使用者「無人值守，你代簽」授權代裁,待使用者複核;設計審 r3 架構對齊席 A1 major 成立);讀碼:選擇點那批 `cdd0f361d` 的 `scripts/lumos`、主線 `_run_bound_tests`;編排者重現(r3-intake) |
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
| 1 C# 只有判定表一個入口 | 換實作時讓所有呼叫端經過同一個抽象縫,不讓新舊兩條路並存;本篇因此不在 `_ran_evidence_check` 為 C# 另開一條只有測試走得到的分支 | 代裁 2026-12-07(同上);https://martinfowler.com/bliki/BranchByAbstraction.html |
| 1 C# 只有判定表一個入口(同上) | 同上,主幹開發的寫法:先立抽象縫、所有呼叫端改走它,再換掉後面的實作 | https://trunkbaseddevelopment.com/branch-by-abstraction/ |
| RETIRE-IF 判讀資料當下寫進帳 | Google 的靜態分析平台量「有效誤報」靠當下記下的人回饋(點「沒用」),不是事後回頭重建;本篇因此把每條綁定的方法、平台根、原因碼在事件當下寫進帳(紅那條路也寫),抽到 0 筆不判 | 代裁 2026-12-07(同上);https://research.google/pubs/tricorder-building-a-program-analysis-ecosystem/ |
| RETIRE-IF 判讀資料當下寫進帳(同上) | 同上,CACM 2018 那篇的經驗:有效誤報率靠開發者在結果出現當下給的回饋量 | https://cacm.acm.org/research/lessons-from-building-static-analysis-tools-at-google/ |
| 1 帶括號的名字不正規化 | NUnit 參數化 `name` 帶 `(…)`、泛型類別 `className` 帶 `<…>`;MSTest `DataRow` 是純方法名;各轉接器的完整名字格式沒有統一、不能依賴,vstest 另給 `ManagedType`、`ManagedMethod` 結構欄位 | https://docs.nunit.org/articles/nunit/running-tests/Template-Based-Test-Naming.html ; https://github.com/microsoft/vstest-docs/blob/master/RFCs/0017-Managed-TestCase-Properties.md ; 實測 2026-12-07:[[Verification/2026-12-07_CSharp結果檔落地前手驗]](dotnet 9.0.117、NUnit 4.2.2、MSTest 3.6.4) |

## 舊否決比對

在主線 c555d354e 跑了 `lumos rejections`(547 條 WHY 否決)並 grep ast-grep、規則包、TreatNoTestsAsError、fail-open、整支不解析;`lumos decisions` 與 `lumos contracts` 對 `Systems/test-guard`、`Systems/bound-tests-gate` 各跑一次;`lumos search` 查了六組詞。

| 舊否決(出處) | 說什麼 | 這份 |
|---|---|---|
| `_SKELETON_RUN_CMD` 上方註解「尾巴那段 runsettings 不能省」(2026-09-09);[[Systems/bound-tests-gate]] 的 KEY 行「dotnet 的解法是尾巴加 TreatNoTestsAsError」 | 沒有尾巴時對不到測試回 0,閘拿結束碼當跑過就是假綠 | **正式翻。** 它要擋的事(對不到測試不能算綠)不變,改由結果檔擋。翻的理由:當時只驗單一測試專案;多專案方案帶尾巴會假紅(工作十)。它是程式註解加舊 KEY 行,沒有 `decisions:` 紀錄;實作時用 `lumos decision-add` 在 `Systems/bound-tests-gate` 記一筆決策,四欄附工作十、十三的數字 |
| [[Systems/bound-tests-gate]] 的合約行(綁 `t_bound_tests_gate`) | 證不出跑過也要擋 | 一致。讀結果檔是換證據來源,證不出仍判沒證據 |

## 驗收條款

- [S1] [scope:1] 當綁的那支測試在結果檔裡有 `_choice_cs_bound_hit` 算得到的筆、而且都是 Passed 或 NotExecuted、至少一筆 Passed(綁定名可帶類別段或命名空間,比 `TestMethod` 的 `name` 與類別、不比帶參數的 `testName`;綁定名裡的 `+` 比對時當段分隔)而結束碼是 0 時,綁定測試閘 應 判綠(判綠只看 `_choice_cs_no_result(res, 綁定名, profile) == ""`,判定表傳平台的 profile,綁 `類別.中文方法名` 也比得中),Theory 的資料列與 DisplayName 應 不讓它假紅;命中的筆裡有一筆不是 Passed 也不是 NotExecuted(Failed、Error 等任何其他值)時,就算結束碼是 0、同時也有 Passed 也 應 判紅,說明含「結果檔記綁的那支沒通過」;只有略過、名字只是子字串相符或結果檔一筆都沒有時 應 判沒證據;只綁方法名而結果檔對到兩個以上同名類別、其中有被跳過的時 應 判沒證據、原因碼 `not-executed`,說明用「分不出綁定的測試有沒有被執行」那句並教人改綁 `類別.方法`;整套跑(指令沒有 `{method}`)時 應 照同一套判,別支通過 不得 讓沒命中的綁定判綠;判定表前七列都不中時 應 判沒證據、原因碼 `unclassified`,不得 落空。 [test:t_bound_tests_cs_trx_evidence]
- [S2] [scope:1] 當讀 C# 的內建測試指令(`_SKELETON_RUN_CMD` 那列)與 `_RAN_EVIDENCE` 的修法提示時,它們 應 不再教人加 `TreatNoTestsAsError`,`_RAN_EVIDENCE["csharp-xunit"]` 不得 另帶 `read_results` 旗標(C# 走判定表只看 `_cs_lang_row` 取的語言表那一列,列不在時看 `_BOUND_CS_PROFILES` 認 C# 走 fail-closed);叫人拿掉它的提醒不算。 [test:t_bound_tests_cs_skeleton_run_cmd_multi_project]
- [S3] [scope:1] 當對 xunit、NUnit、MSTest 各一個多測試專案的真方案跑綁定測試閘時,綁的那支通過 應 判綠,綁的名字存在但篩選選不到(例:被 `#if` 排除在編譯外)時 應 判沒證據。 [manual:三個框架各建一個含兩個測試專案的方案,各跑綁存在、綁存在但被 `#if` 排除兩次;NUnit、MSTest 再各加兩格:綁一支參數化測試(`[TestCase]`、`[DataRow]`)看結果檔 `TestMethod` 的 `name` 是不是純方法名、判不判綠,綁一支被略過的測試(Ignore、Inconclusive)看結果檔記成什麼、判成什麼;另建一個只有一個測試專案的方案,跑一次篩選對不到,看有沒有寫零筆結果檔;參數化那格與單專案那格是落地前必驗,實作開工前先跑,驗不過照〈落地順序〉處理(參數化名字驗不過這份不落地);略過那格對不上的照實寫成限制;把 code-loop check 的輸出與結果檔的 sha256 存進 Verification]
- [S4] [scope:1] 當綁的那支在讀得到的結果檔裡沒有證據、而結果檔碰到 `_choice_trx_read` 的單檔或合計上限時,綁定測試閘 應 判沒證據,說明 應 含「上限」,指令有 `{method}` 時教人收窄篩選、沒有 `{method}` 時教人在 `run_cmd` 加 `{method}` 或拆測試專案,不得 退回看主控台文字判綠。 [test:t_bound_tests_cs_trx_over_limit]
- [S5] [scope:1] 當 C# 綁定測試(語言表有那一列、走判定表)證不出跑過或判紅、`_bound_tests_check` 記 `unfilterable` 或 `red-blocked`、`red-advisory` 那筆時,事件 應 在頂層帶 `lang`(`"csharp"`)與 `cs_items`(同 `secs` 直接寫頂層的寫法),`cs_items` 應 每條 C# 證不出或判紅的綁定一個 `{"method", "root", "reason"}`(紅的原因碼是 `failed`、`timeout`、`exit-code`),整行(量法含 `_append_governance_log` 自己加的 `ts`、`commit` 兩欄,用佔位值量)超過 4096 位元組時 應 照 `_gate_event_fit` 的規則從尾端丟(二分找最多能留幾筆)並記 `cs_items_truncated`,實際寫進帳的那一行 不得 超過 4096 位元組,不得 自訂條數上限或另帶總條數欄;靜態判紅(綁定懸空、偽證據、名字不合法,`plan` 階段就判紅、不跑)的綁定 不得 進 `cs_items`、不得 帶原因碼;有 C# 證不出時 應 另帶 `cs_reasons`,是只數證不出的、按平台根分的計數 `{"<平台根>": {"<原因碼>": 次數}}`(平台根先 `resolve()` 再取相對 repo 根的路徑,等於 repo 根寫 `.`,在 repo 外寫設定裡的原字串(相對路徑)、不得 寫解析後的絕對路徑,算不出 不得 丟例外;`cs_items.root` 同一個寫法),原因碼取 `no-reader`、`over-limit`、`no-trx`、`no-match`、`not-executed`、`unclassified`,照判定表的順序、按綁定條數算、跟實際原因相符;有可解析的結果檔而綁的那支一筆都沒有時 應 記 `no-match` 而不是 `no-trx`;同批非 C# 的證不出與紅 不得 進這幾欄;不得 另造 `unproven` 事件,不得 把這幾欄巢狀進 `extra` 一欄,不得 改變 `_run_bound_tests` 結果元組的六個值。 [test:t_bound_tests_cs_unproven_reason]
- [S6] [scope:1] 當綁定測試閘跑 C# 綁定測試時,「建結果夾、填環境變數、跑、讀、刪」應 走兩邊共用的 `_cs_trx_run`(選擇點那批 `_ChoiceCsRun.run` 同走它,不得 另有第二份;兩邊差異只在參數,含各自傳的 `keep_re`;`started` 為 None 時 不得 傳給 `_kill_run`,上層目錄不存在時 應 退回系統暫存區),每個工作 應 有自己的結果夾(前綴是 `_BOUND_CS_RESULT_PREFIX`),跑完、逾時或丟例外之後結果夾 應 在 `finally` 以 `ignore_errors=True` 被刪,刪不掉時 不得 丟例外、不得 蓋掉已算好的結果;同一個 `(root, cmd)` 去重的幾條綁定 應 只跑一次、共用同一個結果夾、只讀一次;結束碼非 0 或逾時那次 應 不讀結果夾;同時跑時 dotnet 子程序 應 經 `_kill_run` 的 `started` 登記進 `_BtProcs`,一支丟例外時另一支的程序群組 應 被收掉;SIGTERM 中斷、強殺、或同時跑時 Ctrl-C 與出錯留下、超過一天的同前綴殘骸 應 在下一次有 C# 綁定要跑時由 `_run_bound_tests` 開頭呼叫的 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 收掉;不得 擴充 `_lint_new_clean_stale` 或另開前綴元組。 [test:t_bound_tests_cs_result_dir_per_run]
- [S7] [scope:1] 當 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 不是 int(test_quality 配套載不到)、或 `_cs_lang_row` 取不到 C# 那一列(語言表 `_CHOICE_LANGS` 沒有那一列、或那一列沒有 `run_env`)而平台 profile 在 `_BOUND_CS_PROFILES` 裡時,綁定測試閘 應 在 `_run_bound_tests` 進入工作迴圈前判一次(有 C# 綁定時)、結果傳給各工作,工作 應 不讀結果夾、判沒證據,原因 應 記 `no-reader` 而不是 `no-trx`,說明 應 是本篇的常數(配套載不到時含「結果檔讀取配套沒部署」並教人 `lumos update`,語言表沒有那一列時講「語言表沒有 C# 那一列」),不得 丟例外;配套在時工作裡經 `_choice_trx_read` 呼叫 `_secev_tq()` 走的是已載入的快路徑,不得 並行重載配套;`_cs_lang_row` 取得到列、或在 `_BOUND_CS_PROFILES` 裡的 profile 被叫到 `_ran_evidence_check` 時 應 判沒證據、說明寫「C# 走判定表,不該到這裡」,不得 讀主控台文字,列不在時 不得 退回 `Passed:` 判法。 [test:t_bound_tests_cs_no_reader]
- [S8] [scope:1] 當消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError=true`(不分大小寫)時,綁定測試閘 應 在 `_bound_tests_check` 回傳的 `hints` 帶一行以「提醒:」開頭、建議拿掉的提醒,不提「基準」,`cmd_bound_tests` 不帶 `--json` 時 應 印到標準輸出(放行、`red`、`unfilterable` 各分支都 應 印,`_cl_say_bound` 各分支同)、帶 `--json` 時 不得 另印到標準輸出(只在 JSON 的 `hints` 欄),不得 因此擋下或改寫指令;指令寫 `TreatNoTestsAsError=false` 時 不得 提醒(偵測是跟選擇點那批共用的同一支判斷,選擇點那批的 `=false` 也不再提醒);內建指令 應 不帶它。 [test:t_bound_tests_cs_treat_no_tests_hint]
- [S9] [scope:2] 當寫完節點筆記時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時對改到的每一篇各跑一次 lumos lint,再跑一次 lumos doctor,輸出存進 Verification]
- [S10] [scope:1] 當 C# 綁定證不出跑過、而規格閘(含修正關卡第 4 項與推送前規格閘)經 `_spec_gate_judge_items` 判它時,`_spec_gate_verdict` 應 照 `撞名:` 的寫法原樣回判定表給的說明(以固定標記開頭、修法在前),不得 另加「弱證據:」或蓋成「一支都沒跑到(匯入錯、檔名錯、環境缺?)」那句固定句;推送前規格閘(`_spec_gate_push_one` 判逃逸)應 把 `no-reader` 的兩句常數說明當成環境沒跑起來、不記逃逸(兩句併進 `_ENV_MISSING_WHYS`,推送前那處判斷不動、不得 另有第二處判環境問題),其餘原因碼 應 照舊記逃逸;`cmd_bound_tests` 與 `code-loop check` 印 `unfilterable` 時修法 應 依原因碼分(`over-limit` 依指令有沒有 `{method}` 教收窄篩選或加 `{method}`、`no-reader` 配套沒部署教 `lumos update`、語言表沒有 C# 那一列講要跟選擇點那批一起退,`no-match` 教核對綁定名、再接 S11 那句固定句,`no-trx` 與 `no-match` 另帶「結果檔不完整或測試主機當掉」一句,`no-match` 再帶「或結果夾裡的檔不是 VSTest 結果檔」,巢狀深度造成的 `over-limit` 講「結果檔結構異常(巢狀過深)」而不教收窄篩選),而且修法 應 排在原因前面,修正關卡第 5 項截 200 字的那行 應 看得到修法;`_bound_tests_check` 回 `unfilterable` 時 應 帶 `cs_reason_codes` 與 `non_cs_unproven`,通用那句「設定檔在 `test.run_cmd`」只在 `non_cs_unproven` 為真或 `cs_reason_codes` 含 `no-trx` 時印。 [test:t_bound_tests_cs_unproven_reason]
- [S11] [scope:1] 當結果檔 `TestMethod` 的 `name` 或 `className` 帶括號(NUnit 參數化測試 `Param(1)`、泛型類別 `ns.Foo<Int32>`、參數化夾具 `Ns.Fx(1)`)時,判定 應 用原樣的名字整字比對,綁定名要比的那一段帶括號時(綁 `Param`、`Foo.G`、`Fx.F`)不得 命中、應 判沒證據且原因碼是 `no-match`;只綁方法名 `G` 而類別是 `ns.Foo<Int32>` 時 應 照舊命中;只綁方法名而結果檔裡同名的兩個泛型實例一個 Passed、一個 NotExecuted 時 應 判沒證據且原因碼是 `not-executed`;`no-match` 的說明 應 含固定一句「NUnit 參數化測試改綁同一個類別裡不帶參數的測試,泛型類別或參數化夾具改綁只有方法名(這幾種的名字帶括號,目前比不中)」;同一份結果檔裡不帶括號的 `Plain` Passed 時綁 `Plain` 應 照舊判綠。 [test:t_bound_tests_cs_trx_bracket_names]

## 預期值表

「真、假」是人工判讀的結論;「實測」寫明哪一件工作,「設計」是設計者定的預期。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 結果檔:綁 `M5`,檔裡只有 `M50` 通過;另一份 `M5` 只有 NotExecuted;另一份 `M5` 一筆 Passed | 前兩份沒證據;第三份綠 | 實測 2026-12-05:工作十三補丁裡那支測試(當時叫 `t_csharp_trx_evidence`,補丁已遺失)的檢查項;略過記成 NotExecuted 見工作十七 |
| S1 | 新測試平台的專案:主控台印 Passed: 3,沒有結果檔 | 沒證據;說明點名結果檔 | 實測 2026-12-05:工作十三第一版的假綠 |
| S1 | 結果檔:綁 `FooTests.M5`,檔裡 `Ns.FooTests` 的 `M5` 一筆 Passed;另一份綁 `M5` 而 `ATests.M5` Passed、`BTests.M5` NotExecuted | 前者綠;後者沒證據、原因碼 `not-executed`,說明是「分不出綁定的測試有沒有被執行」那句並教人改綁 `類別.方法` | 讀碼:選擇點那批 `_choice_cs_bound_hit`、`_choice_cs_no_result`(同名跨類別有跑有跳過時回「分不出」那句);原因碼歸屬是設計(設計審 r2 正確性、邊界兩席:原第 7 列條件接不住這型) |
| S1 | 結果檔:綁 `M6`,它是 `[Theory]`,結果檔三筆 `testName` 是 `M6(a: 1)` 這類帶參數的名字、`TestMethod` 的 `name` 是 `M6`;另一支帶 `DisplayName` | 都綠(比 `TestMethod` 的 `name`,不比 `testName`) | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/` 的 11-displayname-by-method、11-nested-deeper-theory(`testName` 帶參數或顯示名,`TestMethod` 的 `name` 是方法名;設計審 r1 確認) |
| S1 | 指令吞掉結束碼(rc 0),結果檔裡綁的 `M5` 一筆 Failed | 紅;說明含「結果檔記綁的那支沒通過」 | 設計(設計審 r1 邊界席:原寫法「至少一筆執行過」會把 Failed 判綠;依據 VSTest TestOutcome 列舉) |
| S1 | 結束碼 0,只綁 `DiscountRate_Threshold`,同一類別的筆:一份是 Failed 加 Passed;一份是 Failed 加 NotExecuted;一份是 NotExecuted 加 Passed | 前兩份紅(說明含「結果檔記綁的那支沒通過」);第三份綠 | 實測 2026-12-07:設計審 r2 邊界席拿工作十七 `11-theory-one-row-red` 的結果檔改結果欄位、照判定表跑;判定是設計 |
| S1 | 結束碼 0,結果檔裡綁的 `M5` 一筆 Error(非 Passed、非 NotExecuted 的其他值),另一筆 Passed | 紅;說明含「結果檔記綁的那支沒通過」(只認 Failed 的寫法會在這列判綠) | 設計(設計審 r2 邊界席:Inconclusive、Timeout、Aborted、Error 等逐個放進去都該紅) |
| S1 | 綁 `OrderTests.計算總額`,平台 profile 是 `csharp-xunit`,結果檔 `Ns.OrderTests` 的 `計算總額` 一筆 Passed | 綠(判定表把 profile 傳給 `_choice_cs_bound_hit`;不傳時整串被當成方法名、落 `no-match`) | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/11-chinese-method`;判定是設計(設計審 r2 邊界席) |
| S1 | 整套跑(指令沒有 `{method}`),綁 `M5`:一份結果檔別支都 Passed、沒有 `M5`;另一份 `M5` 一筆 Passed | 前者沒證據、原因碼 `no-match`;後者綠 | 設計(設計審 r1 正確性席:原寫法「任一筆執行過就算」) |
| S1 | 巢狀類別:結果檔 `Ns.Outer+Inner` 的 `M5` 一筆 Passed;分別綁 `Outer+Inner.M5`、`Inner.M5`、`Outer.Inner.M5`(後者篩選對不到,結果檔零筆) | 前兩個綠;第三個沒證據、原因碼 `no-match`,說明教人改寫成 `外層+內層.方法` 或 `內層.方法` | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/` 的 11-nested-plus、11-nested-method(全名用 `+` 接);判定是設計(設計審 r1 正確性席) |
| S2 | `_SKELETON_RUN_CMD` 的 C# 那列與 `_RAN_EVIDENCE` C# 那列的修法提示 | 都不再教人加 `TreatNoTestsAsError`(叫人拿掉它的提醒,例如自訂指令含它時那一行,不算);`_RAN_EVIDENCE` C# 那列沒有 `read_results` 這類旗標,「走判定表」由 `_cs_lang_row` 取的語言表那一列(`profile` 對上、`run_env` 為真)判,列不在時由 `_BOUND_CS_PROFILES` 認 C# | 實測 2026-12-05:工作十(兩個測試專案、篩選只對到一個,帶尾巴回 1) |
| S3 | xunit、NUnit、MSTest 各一個兩專案方案 | 綁存在的綠;綁存在但被 `#if` 排除在編譯外(篩選選不到)的沒證據(NUnit、MSTest 的存在性檢查靠 [[Projects/CSharp測試屬性共用清單_計劃]] S1 認得) | 實測 2026-12-05:工作十三只驗過 xunit 2.9(依據不可重驗);另兩個是待驗 |
| S4 | 自造結果夾:一份 9MB 的 `.trx`(含綁的那支 Passed),超過單檔上限 `_CHOICE_MERGE_FILE_MAX`;主控台照印 Passed | 沒證據;說明含「結果檔超過上限」並教人收窄篩選;不因主控台的 Passed 判綠 | 設計(代裁十三;上限沿用選擇點那批) |
| S4 | 同上,但平台指令沒有 `{method}`(整套跑) | 沒證據;說明含「上限」,教人在 `run_cmd` 加 `{method}` 或拆測試專案,不教收窄篩選 | 設計(設計審 r2 正確性席:整套跑沒有篩選可收窄) |
| S5 | 自造四次(平台根是 repo 根):結果夾空的;結果檔超過上限;結果檔有、綁的那支只有 NotExecuted;讀取配套載不到 | 四次 `unfilterable` 事件的頂層 `cs_reasons` 依序是 `{".": {"no-trx": 1}}`、`{".": {"over-limit": 1}}`、`{".": {"not-executed": 1}}`、`{".": {"no-reader": 1}}`;頂層 `lang` 是 `"csharp"`;帳上沒有 `extra`、`root` 這兩欄 | 設計(到期重看要數的欄位;設計審 r2 整合席:不另造事件;r1 前掃:欄位寫頂層,同 `secs`;設計審 r1:按根分、欄名改 `cs_reasons`) |
| S5 | 自造:結果夾只有一份 9MB 的 `.trx`(單檔超限),沒有別的結果檔 | `cs_reasons` 在 `over-limit` 計 1、沒有 `no-trx` | 設計(r1 前掃:原因碼優先序 `over-limit` 先於 `no-trx`) |
| S5 | 自造:兩條綁定共用同一次整套跑,結果夾空的 | `cs_reasons` 的 `no-trx` 計 2(按綁定條數,不按跑的次數) | 設計(r1 前掃:計數單位是綁定條數) |
| S5 | 工作十七 04 篩不到那型:結果夾兩份 `.trx`、各 0 筆、結束碼 0 | 沒證據;`cs_reasons` 在 `no-match` 計 1、沒有 `no-trx` | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/04-filter-nomatch/`;判定是設計(設計審 r1 邊界、整合、資源、正確性四席) |
| S5 | 自造:結果檔有別支 Passed、沒有綁的那支 | 沒證據;`cs_reasons` 在 `no-match` 計 1 | 設計(設計審 r1) |
| S5 | 自造:同一次推送有兩個 C# 平台根 `api/` 與 `web/` 各一條證不出(前者結果夾空、後者篩選對不到),另有一條 Kotlin 綁定證不出 | `cs_reasons` 是 `{"api": {"no-trx": 1}, "web": {"no-match": 1}}`;Kotlin 那條不進 `cs_reasons`、照舊在 `nodes` | 設計(設計審 r1 邊界席、回滾席:原本 `root` 清單配整筆合計會灌水) |
| S5 | 自造:綁 `M5` 的那條判紅、另一條 C# 綁定綠,經 `_spec_gate_judge_items` 與 `_bound_tests_check` 各跑一次 | 兩處都照六個值拆結果元組、不丟例外;`_bound_tests_check` 傳的旁路字典只收 C# 證不出與判紅那幾條(判紅那條記 `failed`),綠的不收 | 設計(設計審 r1 正確性、邊界、整合三席:規格閘也照六個值拆;設計審 r2:紅也要記明細) |
| S5 | 自造:同一次推送一條 C# 綁定結果檔記 Failed(結束碼 0)、另一條 C# 綁定結果夾空的,平台根是 repo 根 | 記 `red-blocked`(低風險時 `red-advisory`)一筆,頂層 `lang` 是 `"csharp"`、`cs_items` 兩條(`reason` 分別是 `failed`、`no-trx`,各帶 `method` 與 `root` 為 `.`)、`cs_reasons` 是 `{".": {"no-trx": 1}}`(紅的不進) | 設計(設計審 r2 邊界、整合、回滾三席:原本紅那條路不寫 C# 欄位,撤除條件的樣本漏掉混著紅的推送) |
| S5 | 自造:一次推送有 60 條 C# 綁定都證不出(結果夾空的),方法名夠長使整行超過 4096 位元組 | 寫帳前照 `_gate_event_fit` 的規則從 `cs_items` 尾端丟(二分找最多能留幾筆),記 `cs_items_truncated: true`,沒有另帶總條數的欄;**斷言量實際寫進帳的那一行**(讀治理帳最後一行,含 `_append_governance_log` 加的 `ts`、`commit`)不超過 4096 位元組;`cs_reasons` 的 `no-trx` 計 60 | 設計(設計審 r3 架構對齊、整合兩席:自訂 50 條上限跟帳本單行政策對不上;`cs_reasons` 不受截斷影響;設計審 r4 正確性席 C4:截斷回呼量不到 `ts`、`commit`,改量實際帳行) |
| S5 | 自造:同一次推送兩條 C# 綁定——一條綁定懸空(綁的那支在原始碼裡找不到,`plan` 階段就判紅),另一條結果檔記 `Failed`(判紅) | 懸空那條不跑、不進判定表;`cs_items` 只有 `Failed` 那條(`reason` 是 `failed`),沒有懸空那條、沒有為它造的原因碼;`cs_reasons` 沒有它 | 設計(設計審 r3 正確性、邊界、整合三席:靜態判紅不進抽樣母體) |
| S5 | 自造:平台設定 `"root": "../shared-tests"`(在 repo 外);另一次 repo 放在符號連結底下、平台根是 repo 根,各有一條 C# 綁定證不出 | 兩次都記帳、不丟例外;前者 `cs_items.root` 與 `cs_reasons` 的鍵都是設定裡的原字串 `../shared-tests`(不是解析後的絕對路徑、帳裡不出現本機路徑),後者是 `.` | 設計(設計審 r2 邊界、整合兩席:平台根先解析、取相對路徑會丟 `ValueError`;設計審 r3 邊界席:絕對路徑會把本機帳號路徑寫進版控帳) |
| S6 | 自造:對 `_cs_trx_run` 與選擇點那批 `_ChoiceCsRun.run` 各跑一次(綁定測試閘一次、選擇點基準一次) | 兩邊都經同一支 `_cs_trx_run` 建結果夾、填 `run_env`、呼叫 `_kill_run`、刪夾;差異只在參數(`keep_re`、上層目錄、前綴、`started`、非 0 時讀不讀;`keep_re` 兩邊各傳自己的:選擇點那批傳語言表那列的 `keep_re`、綁定測試閘傳 `_ran_evidence_re` 回的樣式);選擇點那批既有的 `t_cs_choice_*` 測試照綠 | 設計(設計審 r3 架構對齊席 A1,0b 裁示抽共用;設計審 r4 補 `keep_re`) |
| S6 | 自造:對 `_cs_trx_run` 兩次:一次 `started` 為 None;一次上層目錄給一個不存在的路徑 | 前者 `_kill_run` 收到的參數裡沒有 `started`(替身沒有這個參數也不炸);後者結果夾建在系統暫存區、不丟例外 | 設計(設計審 r4 正確性席 C2、架構對齊席 A2:既有行為要保留) |
| S6 | 自造:兩條綁定共用同一個整套跑指令,結束碼 0 | 只跑一次、同一個結果夾、`_choice_trx_read` 只呼叫一次,兩條都拿到同一份解析結果 | 設計(設計審 r1 資源席、整合席;設計審 r2 資源席;設計審 r1 拆格) |
| S6 | 自造:一條綁定的工作逾時;另一次跑丟例外;另一次結束碼 1 | 三次的結果夾都在 `finally` 被刪;逾時與結束碼 1 那兩次不呼叫 `_choice_trx_read`,照舊判紅 | 設計(設計審 r1 正確性、整合、資源三席:原本「呼叫次數等於不重複數」寫不出來) |
| S6 | 自造:讓刪結果夾丟 `OSError`(例如夾裡留一個刪不掉的檔),那一次結束碼 0、結果檔綁的那支 Passed | 判綠照舊、不丟例外;刪不掉的夾留在暫存區給一天後的清理 | 設計(設計審 r2 資源席:沒寫吞錯時刪夾的例外會蓋掉判定) |
| S6 | 自造:`bound_tests.parallel` 設 2,兩條 C# 綁定各自一條指令,其中一支開跑後丟例外 | 另一支的 dotnet 程序群組經 `_BtProcs` 被收掉,不留孤兒;兩個結果夾若沒被工作執行緒的 `finally` 刪到,超過一天後由同前綴清理收,一天內的殘骸會留著 | 設計(設計審 r1 六席:借選擇點那批的跑一次會丟掉 `started`) |
| S6 | 自造:系統暫存區放一個超過一天、這份結果夾前綴的殘骸夾(模擬 SIGTERM 中斷、強殺,或同時跑時 Ctrl-C 留下的),然後跑一次有 C# 綁定的綁定測試 | `_run_bound_tests` 開頭的 `_isolated_worktree_sweep` 把殘骸夾刪掉;不碰別的前綴、不碰一天內的同前綴夾;這次沒有 C# 綁定要跑時不呼叫 | 設計(設計審 r2 資源席:強殺時收尾不跑;改用既有函式照 [[Projects/CSharp測試比對_計劃]] 設計審 r3 架構對齊席;r1 前掃:SIGTERM 也靠它收、呼叫位置改 `_run_bound_tests` 開頭) |
| S7 | 自造:讓 `_secev_tq()` 回 None(`JUNIT_MAX_DEPTH` 取不到 int),結果夾裡放一份可讀的 `.trx`,跑一次 C# 綁定測試 | 判沒證據;不讀結果夾;說明含「結果檔讀取配套沒部署」與 `lumos update`;頂層 `cs_reasons` 的 `no-reader` 計 1、沒有 `no-trx` | 讀碼:選擇點那批 `_choice_trx_read` 依賴 `_secev_tq`(設計審 r2 編排者重現;r1 前掃:配套載不到與沒結果檔回傳一樣,要先看 `JUNIT_MAX_DEPTH`) |
| S7 | 自造:配套載不到,`bound_tests.parallel` 設 2,兩條 C# 綁定各一條指令 | `_secev_tq()` 只在進入工作迴圈前呼叫一次,工作執行緒裡不呼叫;兩條都記 `no-reader` | 設計(設計審 r1 資源席:放在工作裡會並行重載配套) |
| S7 | 直接呼叫 `_ran_evidence_check("csharp-xunit", <輸出>)`(簽名不變),輸出裡有 `Passed: 1` | 判沒證據,說明是「C# 走判定表,不該到這裡」;不看主控台文字 | 設計(設計審 r2 架構對齊、正確性、邊界三席:C# 只有判定表一個入口,這裡只留防呆) |
| S7 | 自造:語言表 `_CHOICE_LANGS` 拿掉 C# 那一列(另一次是那一列沒有 `run_env`),結束碼 0,跑一次 C# 綁定測試 | 判沒證據、不丟例外;不建結果夾、不讀;說明含「語言表沒有 C# 那一列」並講本篇要跟選擇點那批一起退(不教 `lumos update`);頂層 `cs_reasons` 的 `no-reader` 計 1 | 設計(設計審 r2 回滾席:選擇點那批的退法拿掉這一列時本篇要 fail-closed) |
| S7 | 自造:語言表拿掉 C# 那一列,指令輸出含 `Passed: 3`、結束碼 0,平台 profile 是 `csharp-xunit`(在 `_BOUND_CS_PROFILES`);另一次平台是非 C# profile(例如 Kotlin),同一份語言表 | 前者判沒證據、原因碼 `no-reader`,**不退回 `Passed:` 判綠**(`results` 迴圈與 `_ran_evidence_check` 防呆都不看主控台文字);後者照舊經 `_ran_evidence_check`、不受影響 | 設計(設計審 r4 正確性席 C1:列不在時沒有依據認出是 C#) |
| S7 | 自造:對取列函式 `_cs_lang_row` 問四次:`"csharp-xunit"` 且語言表完整;同上但那一列沒有 `run_env`;語言表沒有那一列;非 C# 的 profile | 第一次回那一列;後三次回 None;選擇點那批的 `_choice_run_row` 與綁定測試閘取到的是同一列(同一支函式取) | 設計(設計審 r4 架構對齊席 A1:取列條件只留一處) |
| S8 | 舊設定帶 `TreatNoTestsAsError=true` 的多專案方案(篩選只對到一個專案,帶尾巴回 1,狀態落在 `red`),跑 `lumos bound-tests` 一次不帶 `--json`、一次帶;另造一次 `unfilterable` 分支(結果夾空的)同指令 | `red` 與 `unfilterable` 兩個分支(連同放行分支)標準輸出都有「提醒:」那一行、標準錯誤沒有(不帶 `--json` 時;所有分支一律標準輸出),`code-loop check` 的 `_cl_say_bound` 同;帶 `--json` 時只在 `hints` 欄 | 實測 2026-12-05:工作十(多專案方案帶尾巴回 1);設計(設計審 r3 整合、邊界席:`hints` 在 `red`、`unfilterable` 分支印不印沒定) |
| S8 | 消費專案設定的 C# 指令是 `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true`,跑 `lumos bound-tests` 一次不帶 `--json`、一次帶 | 不帶時標準輸出有一行以「提醒:」開頭、建議拿掉、不含「基準」的提醒;帶 `--json` 時標準輸出只有一份可解析的 JSON,提醒在它的 `hints` 欄;判定照讀結果檔,不因提醒擋下 | 設計(設計審 r2 回滾席:原本只在回退清單提到這個提醒;設計審 r1 整合席:推送前掛鉤放行時只轉印含「提醒」的行) |
| S8 | 消費專案設定的 C# 指令是 `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=false`,跑 `lumos bound-tests` 一次 | 不印這行提醒,`hints` 沒有它;選擇點那批的同一條偵測(共用同一支判斷)對 `=false` 也不再提醒(行為變更:原本 `=false` 也提醒) | 設計(設計審 r2 邊界席:`=false` 原本會誤報;設計審 r3 架構對齊席 A5:兩套偵測規則併成一支) |
| S9 | 改到的節點筆記 | `lumos lint` 0 問題;`lumos doctor` 沒有新增項 | 設計(收工慣例) |
| S10 | 自造:規格閘條款綁一支 C# 測試,結果夾碰到單檔上限(原因碼 `over-limit`) | 規格閘那一行印弱證據,原因是判定表的說明原樣(以固定標記開頭、收窄篩選的修法在前、含「結果檔超過上限」),前面不另加「弱證據:」,不是「一支都沒跑到(匯入錯、檔名錯、環境缺?)」 | 設計(設計審 r1 整合席:`_spec_gate_verdict` 把原因蓋成固定句;設計審 r2 架構對齊席:照 `撞名:` 原樣回) |
| S10 | 自造:`lumos bound-tests` 擋下一條 C# 綁定,原因碼分別是 `no-reader`(配套沒部署)、`no-reader`(語言表沒有 C# 那一列)、`no-match`、`no-trx` | 第一次說明教 `lumos update`;第二次說明講要跟選擇點那批一起退、不教 `lumos update`;第三次教核對綁定名並含「或結果夾裡的檔不是 VSTest 結果檔」;前三次都不印「設定檔在 `test.run_cmd`」那句;第四次印那句;四次回傳字典的 `cs_reason_codes` 依序是 `["no-reader"]`、`["no-reader"]`、`["no-match"]`、`["no-trx"]`,`non_cs_unproven` 都是假 | 設計(設計審 r1 整合席:通用修法對上限與配套沒部署是錯指引;設計審 r2 正確性、整合兩席:回傳字典要帶得出原因碼;設計審 r3 邊界席 B4:`no-reader` 兩句修法分開、`no-match` 加非結果檔那句) |
| S10 | 自造:修正關卡在隔離工作樹裡跑,受波及合約測試那一項(第 5 項)擋下一條 C# 綁定,原因碼 `no-trx`,節點名 30 字 | 那一項沒過的那行(截成 200 字)含 `no-trx` 的修法(拿掉自帶的 `--logger`、`--results-directory`) | 設計(設計審 r2 正確性、整合兩席:修正關卡截 200 字,修法原本在後面被截掉) |
| S10 | 自造:推送前規格閘(經 `_spec_gate_push_one`)重跑一份風險低計劃留痕裡的 C# 測試,原因碼分別是 `no-reader`(配套載不到)、`no-reader`(語言表沒有 C# 那一列)、`no-match` | 前兩者照擋、不自動記逃逸(兩句都在 `_ENV_MISSING_WHYS` 裡,推送前那處判斷沒有多認任何句子);後者照擋、自動記逃逸 | 設計(設計審 r2 整合席:判逃逸要看原因;設計審 r3 架構對齊席 A2:併進 `_ENV_MISSING_WHYS`、函式名改 `_spec_gate_push_one`) |
| S10 | 自造:結果夾裡一份 `.trx` 的巢狀深度超過 `_choice_trx_read` 的上限(綁的那支在別份可讀的結果檔裡沒有) | 沒證據、原因碼 `over-limit`;說明講「結果檔結構異常(巢狀過深)」、不教收窄篩選 | 設計(設計審 r3 邊界席:r2 留下,巢狀深度的 `over-limit` 教收窄篩選是錯修法) |
| S10 | 自造:結果夾裡只有一份寫到一半的 `.trx`(解析失敗);另一次是工作十七 `07-stackoverflow-filter` 那型(兩份零筆、一份總結失敗)而指令吞掉結束碼 | 兩次都沒證據,前者原因碼 `no-trx`、後者 `no-match`;兩次說明都含「結果檔不完整或測試主機當掉」,前者不只教拿掉 `--logger` | 實測 2026-12-05:工作十七,卷證 `evidence/w17/files/lib/07-stackoverflow-filter`;判定是設計(設計審 r2 邊界席) |
| S11 | 結果檔:NUnit `[TestCase(1)] [TestCase(2)] Param`,兩筆 `name` 是 `Param(1)`、`Param(2)`,都 Passed;綁 `Param` | 沒證據、原因碼 `no-match`;說明含「NUnit 參數化測試改綁同一個類別裡不帶參數的測試,泛型類別或參數化夾具改綁只有方法名」,排在「核對綁定名」之後 | 實測形狀 2026-12-07:[[Verification/2026-12-07_CSharp結果檔落地前手驗]];設計審 r7 後裁 |
| S11 | 結果檔:`className` 是 `ns.Foo<Int32>`、`name` 是 `G`,Passed;綁 `Foo.G` | 沒證據、原因碼 `no-match` | 實測形狀 2026-12-07(同上) |
| S11 | 結果檔:參數化夾具 `className` 是 `Ns.Fx(1)`、`name` 是 `F`,Passed;綁 `Fx.F` | 沒證據、原因碼 `no-match` | 形狀實測(設計審 r5 正確性席) |
| S11 | 結果檔:同一份裡有 `Param(1)` Passed 與 `Plain` Passed;綁 `Plain` | 綠(不帶括號的名字照舊比得中) | 設計(反例:限制只落在帶括號的名字) |
| S11 | 結果檔:`className` 是 `ns.Foo<Int32>`、`name` 是 `G`,Passed;只綁 `G` | 綠(只比方法名,類別名的括號不影響) | 設計審 r8 正確性席實跑(c4) |
| S11 | 結果檔:`ns.Foo<Int32>` 的 `G` Passed、`ns.Foo<String>` 的 `G` NotExecuted;只綁 `G` | 沒證據、原因碼 `not-executed`(說明照既有「分不出綁定的測試有沒有被執行」那句,不另加句) | 設計審 r8 正確性席實跑(c1);r9 拿掉補句 |

## 回退

- **綁定測試那一半(整段退),逐項(跟比對那一半對等):**
  1. 還原內建指令(加回尾巴)與證據表 `_RAN_EVIDENCE["csharp-xunit"]` 那一列(一個提交)。不能只還原一半:只加回尾巴會回到多專案假紅;只拿掉讀結果檔,遇到新測試平台不理篩選照印 Passed 時會假綠(舊測試平台對不到時沒有 Passed 行,不會;依據是工作十、十三,已不可重驗);
  2. 回退那次提交之前,先在本機刪一次系統暫存區裡這份結果夾前綴(`_BOUND_CS_RESULT_PREFIX` 的值)的夾:先 `lsof +D` 確認沒有程序開著,再用寫出前綴值的字面絕對路徑逐個刪,不用萬用字元整批刪;別台機器(消費專案的推送機)上的殘骸沒有程式再認得,只能等作業系統清暫存區(盡力而為)。然後拿掉 `_ran_evidence_check` 那一句防呆、`_run_bound_tests` 的結果夾、讀取配套與語言表那一列的前置檢查與 `reasons` 旁路參數、判定表那個函式與它的說明標記、`_spec_gate_verdict` 認標記那一支、兩句 `no-reader` 整句常數與說明標記常數、以及把那兩句併進 `_ENV_MISSING_WHYS` 的那一步(還原成只由 `_ENV_MISSING_EVIDENCE` 衍生;推送前那處判斷本篇沒動,不必還原)、`_bound_tests_check` 回傳的 `hints`、`cs_reason_codes`、`non_cs_unproven` 與按根加總、`_bound_tests_log` 的 `extra`(連同它寫進頂層的 `lang`、`cs_items`、`cs_items_truncated`、`cs_reasons`)、三個呼叫端(`cmd_bound_tests`、`_cl_say_bound`、修正關卡 `cmd_loop_fix_check`)讀 `hints` 與讀 `cs_reason_codes`、`non_cs_unproven` 的那幾行,以及 `cmd_bound_tests`、`_cl_say_bound` 依原因碼分的修法;**共用函式 `_cs_trx_run`、取列函式 `_cs_lang_row` 與共用的 `TreatNoTestsAsError` 偵測判斷留著**(選擇點那批在用,只拿掉綁定測試閘對它們的呼叫);拿掉 `_BOUND_CS_PROFILES` 常數(本篇獨有、列不在時認 C# 用);拿掉 `_BOUND_CS_RESULT_PREFIX` 常數與 `_run_bound_tests` 開頭那一處 `_isolated_worktree_sweep` 呼叫(不動 [[Projects/CSharp測試比對_計劃]] 自己的那一處);
  3. 拿掉綁定測試閘的「自訂指令含 `TreatNoTestsAsError` 時提醒」與它的話術常數(範圍 1 的正式行為;尾巴加回後它會誤導);兩邊共用的偵測判斷留著(選擇點那批在用);
  4. S1、S2、S4、S5、S6、S7、S8、S10 綁的測試一起刪或改回(改測試檔先 `lumos anchor approve`);選擇點那批 `t_cs_choice_run_env` 那條範圍 2 改過的斷言與說明(拿掉合約測試閘那一項)改回(同樣先簽);
  5. 範圍 2 改過的 `Systems/bound-tests-gate` 五行 KEY(三行加整套跑天花板、`keep_re` 兩行)與另加的兩行(C# 維持循序、舊設定怎麼改)、`Systems/測試假綠形態` 兩處、`Systems/guard-kill` 那一整行(主句、〔因〕〔不選〕與第二個使用者那句)與 `_ran_evidence_check` 說明改回,`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處改回,`_SKELETON_RUN_CMD` 上方註解改回;已發版的 `CHANGELOG.md` 那句「舊設定怎麼改(拿掉尾巴)」不改歷史條目,在回退後下一次發版的條目另寫一句收回(見下面〈回退後遺留的無尾巴設定〉);
  6. 決策紀錄對落地那次用 `lumos decision-add` 記的那一筆跑 `lumos decision-supersede Systems/bound-tests-gate "<那筆的子字串或 #dN>" --by "回退:<一句理由>"`(`--by` 必填,寫退回的理由與照哪一條退,例如「回退:RETIRE-IF 抽樣誤擋多於真擋」),不另用 `decision-add` 記一筆,免得兩筆方向相反的決策同時有效。翻案成功後它會開一張連鎖待辦單並在錯誤輸出列出鄰居筆記,照提示逐個判:還受這條決策影響的跑 `lumos rel-cascade confirm <鄰居> --cascade-id <待辦單編號>`,無關的跑 `lumos rel-cascade prune <鄰居> --cascade-id <待辦單編號>`;`lumos rel-cascade list` 查還沒判完的,不然 doctor 會一直唸;
  7. 回頭條件與計劃筆記本身:落地那次推送已把〈到期重看〉各行、〈不做〉`guard kill` 那行改成「上線日加 12 週」的帶日期 REVISIT,不再綁 `t_bound_tests_cs_trx_evidence`;回退那次照位置找——〈到期重看〉那幾行與〈不做〉那一行——各加 `[closed:日期 理由]`,不動 [[Projects/CSharp測試比對_計劃]] 的行。RETIRE-IF 行不能加 `[closed:]`(那只對 REVISIT 行有效),留著當紀錄;計劃筆記用 `lumos set Projects/CSharp綁定測試讀結果檔_計劃 status superseded` 改狀態,摘要加一行寫明是照哪一條退回的。回退那次提交自己在這份計劃的〈回退〉末尾寫一行 `REVISIT:YYYY-MM-DD`(回退日加 4 週):逐個問接上的 C# 消費專案,設定裡的 C# 測試指令還是無尾巴的就請它加回 `TreatNoTestsAsError` 尾巴;用帶日期的寫法、不綁狀態事件,免得回退那次推送就被自己寫的條件點名。
  8. 帶括號的名字不正規化(範圍 1):隨綁定測試這一半一起退——拿掉 `no-match` 說明裡那句固定句、刪 `t_bound_tests_cs_trx_bracket_names`、拿掉 `Systems/bound-tests-gate` 那一行限制;選擇點那批的比對規則這份沒改,不用還原。
  - `TEST_METHOD_RE` 的擴充在 [[Projects/CSharp測試屬性共用清單_計劃]],這份退時保留(那份〈回退〉;代裁,見 [[Projects/CSharp測試守衛_計劃]] 的〈要人裁〉第十八項)。
  - **回退後遺留的無尾巴設定:** 上線期間才接入、或照 S2 拿掉尾巴的消費專案,設定裡存著無尾巴指令;回退後判法回到看主控台文字,多數情況(中文語系、篩選對不到)判證不出、擋下並由還原的 `fix_hint` 教人加回尾巴,但新測試平台不理篩選照印 Passed 的那類會判綠(假綠)。工具鏈沒有消費專案名冊,也沒有健檢會找「C# 指令沒尾巴」,說明送不到每個專案;處理是回退那次的說明加一句請各專案加回尾巴,這只是盡力。這句說明的落點:回退那次的提交說明,以及回退後下一次發版的 `CHANGELOG.md` 條目(消費專案 `lumos update` 時看得到的只有它);再加第 7 項那行帶日期的 REVISIT 逐個問。還原時一起檢查舊 `fix_hint` 教人加尾巴那句還對不對。不做反向提醒(回退後看到「C# 指令沒尾巴」就提醒):回退把本篇的程式整半拿掉了,`hints` 那條通道與判定表都不在,沒有地方印;要做得另寫一份留在回退後的程式,等於回退沒退乾淨。
  - **單一平台的出口:** 只有某個 C# 平台過不去、不想整半退時,拿掉那個平台的 `test.run_cmd`(多平台是 `platforms.<平台>.run_cmd`)。**代價:拿掉 `run_cmd` 也會讓 `guard kill` 對那個平台直接擋下、回 2(`cmd_guard_kill` 遇到平台沒設 `run_cmd` 就這樣),所以不只綁定測試閘停擺,那個平台的殺傷力驗證也一併停。**綁定測試閘對沒設指令的平台不擋但寫帳(記進 `not_run`、推送放行時提醒「另有幾支沒跑」);修正關卡例外,它把有平台沒跑記成受波及合約測試那一項沒過,所以對修正關卡這不是出口——修正關卡的出口是 `LUMOS_SKIP_FIX_CHECK=1`(整道修正關卡這一次都不驗,會記一筆跳過)。`lumos bound-tests --skip --note "<為什麼>"`(推送關卡那條是 `lumos code-loop check --skip-bound-tests --note "…"`)是整道閘、這一次推送全部平台都不跑,每次推送都要重帶,不是單一平台的出口。
  - **這一半自己的 RETIRE-IF:** 見〈為什麼〉下的 RETIRE-IF 行(誤擋多於真擋就退)。
  - **`guard kill` 退化:** 目前只能整半退回,沒有只退 `guard kill` 這一塊的做法(〈不做〉與那裡的 REVISIT)。
- **跟 [[Projects/CSharp測試比對_計劃]] 之間:** 互不相依,可以分開退;[[Projects/CSharp測試屬性共用清單_計劃]](共用清單)不跟著退。
- **選擇點那批被撤回時:** 這份疊在那批之上,要一起退(〈落地順序〉)。選擇點那批若走它〈回退〉的「拿掉語言表 C# 那一列」那種退法,本篇要先退或同時退;拿掉之後本篇 fail-closed(C# 綁定一律判沒證據、原因碼 `no-reader`,不丟例外),不會靜默判綠,但每個 C# 綁定都會被擋到本篇退掉為止。**fail-closed 只涵蓋「拿掉語言表 C# 那一列或沒有 `run_env`」;選擇點那批整批撤掉時 `_CHOICE_LANGS`、`_choice_trx_read` 等名字都不存在、會丟 `NameError`,所以順序是硬規定:本篇先退或同時退,不得只退選擇點那批**(不在程式另做防呆的理由見範圍 1〈依賴被拿掉時 fail-closed〉)。共用函式 `_cs_trx_run` 與取列函式 `_cs_lang_row` 隨選擇點那批在子三實作分支新增,選擇點那批整批撤掉時它們要一起處理,本篇退掉時它們留著。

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
- **r2 設計審(2026-12-07):** 只審第一輪折入差異。六席(正確性、邊界、整合、資源併發、回滾、架構對齊,全部 sonnet)共 43 條、major 4 條(回滾三、架構對齊一),全折;收貨與判讀在 `governance/review-reports/CSharp綁定測試讀結果檔/r2-intake.md`,折入規格在同目錄 `r2-fold-spec.md`。代號同 r1 段。下面標「代決」的,是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。
  - 組一 判定只有一個入口(A1、C5、B4;A2;C1、B1、B2;B3;C4、I1;A5)——代決:C# 只走判定表一個入口,`_ran_evidence_check` 不為 C# 加參數、簽名不變(r1 寫的「加收方法名與已解析結果兩個參數」與 S7 那列 `parsed=None` 的預期值刪掉),改成在它那裡加一句防呆(帶 `read_results` 的列被叫到就判沒證據、說明「C# 走判定表,不該到這裡」)。判定表第 3 列「算不算執行過」直接用 `_choice_cs_no_result(res, 綁定名, profile) == ""`,不另寫全部或任一;第 7 列改成「有命中、沒有失敗、不綠」,同名跨類別有跑有跳過的歸 `not-executed`、說明用「分不出」那句;表尾加兜底列,原因碼 `unclassified`;判定表輸入帶 profile,預期值表補中文方法名一列;預期值表補 Failed 加 Passed、Failed 加 NotExecuted、同類別 NotExecuted 加 Passed 三種組合(邊界席實跑)與 Error 一列;`_bound_tests_check` 回 `unfilterable` 時多帶 `cs_reason_codes` 與 `non_cs_unproven`,讓兩個呼叫端判得出通用那句印不印;`_spec_gate_verdict` 的新標記照 `撞名:` 原樣回,不另加「弱證據:」。
  - 組二 回退與撤除(RB1、RB2、RB3、RB4、RB5、RB6;I8、I9;B6)——代決:
    - 語言表沒有 C# 那一列(或缺 `run_env`)時 fail-closed:判沒證據、原因碼併入 `no-reader`、說明另一句常數、不丟例外(範圍 1、S7、預期值表);〈落地順序〉與〈回退〉寫明選擇點那批走「拿掉語言表 C# 那一列」的退法時本篇要先退或同時退。選擇點那份計劃〈回退〉要補的對應一句交編排者轉給那份,本篇不改兄弟計劃。
    - 事件在 `unfilterable` 與紅那條路(`red-blocked`、`red-advisory`)都帶 `lang` 與 `cs_items`(每條 `method`、`root`、原因碼;紅的原因碼 `failed`、`timeout`、`exit-code`;最多 50 條、超過記 `cs_items_total`);`cs_reasons` 保留,只數證不出、不受上限影響,寫明跟 `cs_items` 的關係。
    - RETIRE-IF 的母體改成帶 C# 明細的 `unfilterable` 與 `red-*` 事件,人判法是在那個專案照明細的 `root`、`method` 重跑那一支看結果檔;抽到 0 筆不判、延到下一次到期;同一提交重跑只算一次;修正關卡的事件寫在隔離工作樹的帳、跟樹一起刪,〈到期重看〉與 RETIRE-IF 照實寫量不到,加一行回頭條件問要不要寫回主工作目錄的帳。
    - 〈回退〉第 7 項:刪掉綁計劃狀態的那行回頭條件(回退那次推送就會成立、又寫明不准結案),改成回退那次提交自己寫一行帶日期的 REVISIT(回退日加 4 週)。
    - 〈回退〉第 6 項:`decision-supersede` 的 `--by` 必填,寫「回退:<一句理由>」;翻案後的連鎖待辦單照提示逐個 `rel-cascade confirm`、`prune`。
    - 修正關卡的出口照實寫 `LUMOS_SKIP_FIX_CHECK`(整道修正關卡,留痕)。
    - 回退後遺留無尾巴設定:不做反向提醒,理由是回退後本篇的程式都拿掉了、沒有地方印。
    - 「舊設定怎麼改」落在 `Systems/bound-tests-gate` 與下一次發版的 `CHANGELOG.md` 條目;「回退那次的說明」落在回退提交說明與回退後下一次發版的 `CHANGELOG.md` 條目。
  - 組三 修正關卡與規格閘路徑(C3、I4、I2、I5、B7):C# 說明順序改成標記、修法、原因,修正關卡第 5 項截 200 字也看得到修法,預期值表補一列;推送前規格閘(`_spec_gate_push_check`)判逃逸時,`no-reader` 兩句算環境問題不記逃逸、其餘原因碼照舊記,讀者清單補這條路;平台根先 `resolve()` 再取相對路徑,在 repo 外寫絕對路徑、不丟例外,預期值表補一列。
  - 組四 說明文字與落地前必驗(C2、B5、B8、C7、C8、R1、I6、I7、C9、B9):`over-limit` 對沒有 `{method}` 的指令教加 `{method}` 或拆測試專案,〈實務隱患〉寫出量級(每筆約 1.35KB、單檔約 6000 筆);解析失敗與主機當掉而結束碼被吞時,`no-trx`、`no-match` 說明另加「結果檔不完整或測試主機當掉」一句,分不出照實寫;`TreatNoTestsAsError=false` 不提醒,`.runsettings` 裡的認不出寫進限制;NUnit `[TestCase]`、MSTest `[DataRow]` 的名字形狀與單專案篩不到有沒有零筆結果檔列為落地前必驗(綁 S3),三個框架共用一個 profile、執行期分不出框架,所以參數化名字驗不過時整份不落地、改設計回設計審;範圍 2 圖譜清單補 `Systems/bound-tests-gate` 整套跑天花板與 `keep_re` 兩條 KEY,`Systems/guard-kill` 那一行連同〔因〕〔不選〕一起改並寫明本篇依 profile 判 C# 跟那行否決的做法差在哪(改那一行,不另記決策);S7 的 `_secev_tq` 宣稱限縮成「配套不在時工作不讀;前置檢查先載入,工作裡走快路徑」;依賴項補 `_classify_test_refs` 改走 `_test_ref_method(..., profile)` 那一步,不借選擇點那批「跑一次」的理由改成組六那句;沒設 `test_profile` 的舊式專案預設 C#、事件 `lang` 會標錯寫進〈實務隱患〉。
  - 組五 資源(R2、R3、R4、R5):C# 專案 `bound_tests.parallel` 大於 1 會互踩建置目錄寫進〈實務隱患〉,範圍 2 在 `Systems/bound-tests-gate` 建議維持循序;`finally` 刪夾寫明 `ignore_errors=True`,S6 條款與預期值表補;不暖身(每條綁定只跑一次,沒有要扣掉建置時間的比較),冷建置撞逾時的出口照實寫(`LUMOS_TEST_TIMEOUT`、`--skip --note`、修正關卡的 `LUMOS_SKIP_FIX_CHECK`);SIGTERM、SIGKILL 時 dotnet 子程序留著是既有行為,寫進〈實務隱患〉資源那條。
  - 組六 其他(A3、A4):各建各的理由改寫成「不改選擇點那批的函式(那批還沒合併、改它要重審),兩邊只重複建夾與填環境變數幾行」,不再靠〈要人裁〉第十二項的清單;把「建夾、填環境變數、讀、刪」抽成共用函式交編排者轉給選擇點那批當建議;`lands_in` 加 `Systems/測試假綠形態`。
- **r3 設計審(2026-12-07):** 只審第二輪折入差異。六席(正確性、邊界、整合、資源併發、回滾、架構對齊,全部 sonnet)共 28 條、major 2 條(架構對齊 A1、A2),全折;收貨與判讀在 `governance/review-reports/CSharp綁定測試讀結果檔/r3-intake.md`,折入規格在同目錄 `r3-fold-spec.md`。代號同 r1 段。**r3 到 high 上限仍有 major,編排者 0b 裁破例開 r4、只審折入差異;r4 仍有 major 就接受風險收。**下面標「代決」或「0b 裁示」的,是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。
  - 組一 第二種做法(A1、A2;A3≈I5、A4、A5、A7)——0b 裁示:
    - A1:推翻 r2 組六「各建各的」(原句:「不改選擇點那批的函式(那批還沒合併、改它要重審),兩邊只重複建夾與填環境變數幾行」;原計劃還寫過「還沒合進主線」「改它要重審」):該理由在實作時不成立(〈落地順序〉要求選擇點那批先合進主線才開工)。改抽一支模組層共用函式 `_cs_trx_run`(建結果夾、照語言表那列 `run_env` 填環境變數、`_kill_run` 帶 `extra_env` 與 `started`、該讀時讀、`finally` 刪夾 `ignore_errors=True`),兩邊差異全是參數(上層目錄、前綴、`started`、`read`、`read_nonzero`)。落點:子三實作分支 rebase 上主線之後在那個分支做(`_ChoiceCsRun.run` 改走它),算子三實作的一部分、由那個分支自己的代碼審審到;改完選擇點那批既有 `t_cs_choice_*` 要照綠。範圍 1〈借什麼、不借什麼〉〈分工〉重寫、〈要人裁〉第 1 列(依據來源「跑一次與結果夾」那列)改寫、〈回退〉補「共用函式留著」、S6 條款與預期值表補一列。
    - A2:「環境沒跑起來」只留一處判斷——兩句 `no-reader` 整句常數併進 `_ENV_MISSING_WHYS`,推送前那處判斷不動;刪「推送前那處的判斷多認這兩句」(原句)。I4 函式名改正:呼叫 `_spec_gate_judge_items` 的、用 `_ENV_MISSING_WHYS` 判逃逸的是 `_spec_gate_push_one`(`_spec_gate_push_check` 經 `_spec_gate_push_scan` 呼叫它);範圍 1、讀者清單、S10 一起改。
    - A3≈I5:刪自訂的「最多 50 條、`cs_items_total`」(原句)。改沿用帳本既有單行政策:整行超過 4096 位元組從清單尾端丟、記 `cs_items_truncated`。讀過 `_gate_event_fit` 與 `_bound_tests_log`:後者不經 `_gate_event_build`、直接走 `_append_governance_log`,所以不直接呼叫 `_gate_event_fit`(它自己組事件來量,量的跟寫的不是同一行),改直接呼叫它底下收「清單與量長度回呼」的 `_gate_event_fit_drop`,量實際寫進帳的那一行;S5 條款與「60 條」那列照這個規則改。
    - A4:`hints`、`cs_reason_codes`、`non_cs_unproven` 各寫一句為什麼不沿用既有欄位(`not_run` 語意是沒跑到、`hints` 是設定建議;後兩欄原本沒有、既有欄位算不出)。
    - A5:`TreatNoTestsAsError` 偵測只留一套(值是 true 才提醒、不分大小寫),做成共用判斷、選擇點那批改用它(同 A1 落點);話術常數各自保留;寫明選擇點那批原本 `=false` 也提醒的行為會變。
    - A7:「走判定表」只留一個來源——語言表那一列(`profile` 對上、`run_env` 為真,同選擇點那批選列判準);`_RAN_EVIDENCE["csharp-xunit"]` 不加 `read_results`;`_ran_evidence_check` 防呆依語言表那一列判;S2、S5、S7、預期值表一起改。
  - 組二 靜態判紅(C1≈B5≈I2):懸空、偽證據、名字不合法在 `plan` 階段就判紅、不跑、不進判定表,不進 `cs_items`、不帶原因碼(沒跑過,不在 RETIRE-IF 抽樣母體);事件 `lang` 照原規則判。S5 條款加一句、預期值表加一列(一條懸空、另一條 `failed` → `cs_items` 只有 `failed`)。
  - 組三 提醒與說明文字(C2≈I3;B2;B4;C3≈B3;巢狀深度)——`hints` 寫明 `red`、`unfilterable` 兩個分支也印(`cmd_bound_tests`、`_cl_say_bound` 同),S8 預期值指定夾具落在 `red`;`no-match` 說明加「或結果夾裡的檔不是 VSTest 結果檔」;`no-reader` 修法分兩句(配套沒部署教 `lumos update`、語言表沒有 C# 那列講要跟選擇點那批一起退),正文、S10 與預期值表對齊;〈落地順序〉引〈到期重看〉改成按內容指;巢狀深度造成的 `over-limit` 說明講「結果檔結構異常(巢狀過深)」、不教收窄篩選,預期值表補一列。
  - 組四 回退與撤除(RB1≈I1;RB2;RB3;RB4)——範圍 2 補 `t_cs_choice_run_env` 那條斷言與說明(合約測試閘不再「照改動前」,改測試檔要先簽);〈回退〉清單補範圍 2 的兩篇筆記(`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃`)、`CHANGELOG.md` 那句、兩句 `no-reader` 常數與說明標記常數與併進 `_ENV_MISSING_WHYS` 那步、三個呼叫端讀 `hints` 的地方、`t_cs_choice_run_env`;單一平台出口寫明拿掉 `run_cmd` 也讓 `guard kill` 對那個平台回 2,〈不做〉對齊;RETIRE-IF 與〈到期重看〉寫明母體看不到走跳過出口的專案,另數同期 C# 專案的 `skipped-flag`、`skipped-env`、`no-config`,`red-advisory` 只算誤判不算誤擋,抽到 0 筆連兩次就記「沒有接上的 C# 專案」交人裁、不再延;fail-closed 只涵蓋拿掉語言表 C# 列或沒有 `run_env`,選擇點那批整批撤掉會丟 `NameError`,〈回退〉順序是硬規定,不在程式另做防呆的理由寫進範圍 1。
  - 組五 資源與邊界(B1;R1;R2;R3;C4)——B1:〈依賴項〉依選擇點那批現在的行為寫(`_choice_trx_read` 接住的例外組含 `LookupError`,編排者核對 `csharp-l2-2026-12` 分支屬實);R1:S6 同時跑那一列改成「超過一天後由同前綴清理收,一天內的殘骸會留著」;R2:〈實務隱患〉寫明配套不在或語言表沒那列時照樣真跑的取捨(能給具體的紅;代價是白付建置時間,更新後再付一次),不改行為;R3:「不暖身」的理由改正(暖身不會多建、只是把第一支的建置搬出來;不做是因為逾時要另設一個數字、第一支綁定以外沒有好處),修正關卡冷建置容易撞第一支逾時,出口 `LUMOS_TEST_TIMEOUT` 或 `LUMOS_SKIP_FIX_CHECK`;C4:平台根在 repo 外時 `cs_items.root` 與 `cs_reasons` 鍵寫設定裡的原字串,不寫絕對路徑,〈實務隱患〉補「本機路徑不進版控帳」,預期值表那列跟著改。
  - 組六 落點(A6):`lands_in` 補 `Systems/規格閘`(`_spec_gate_verdict`、推送前判逃逸的家)與 `Systems/代碼審修正關卡`(修正關卡第 4、5 項的家);折入規格漏列,編排者用 `lumos append` 補。
- **r4 設計審(2026-12-07):** 破例第四輪(帳上已記 `cap-decision extra-round`)、只審第三輪折入差異;派架構對齊與正確性兩席(全部 sonnet;設計審編制沒有資安席,資安留給實作分支的代碼審,0b 同意);共 7 條、major 0(r3 是 28 條 2 個 major),全折,**迴圈收斂、不再開第五輪**;收貨與判讀在 `governance/review-reports/CSharp綁定測試讀結果檔/r4-intake.md`,折入規格在同目錄 `r4-fold-spec.md`。代號:C=正確性、A=架構對齊。外家未派,結論是「只有同一家模型審過」。下面標「代決」的,是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。
  - 取列與辨認 C#(C1、A1)——代決:定取列函式 `_cs_lang_row(profile)`(從 `_choice_run_row` 的迴圈拆出只取列那一半,不看專案有沒有宣告),本篇三處(進迴圈前 fail-closed、`results` 迴圈、`_ran_evidence_check` 防呆)與 `_choice_run_row` 都叫它(落點同 `_cs_trx_run`);列不在時以常數 `_BOUND_CS_PROFILES = {"csharp-xunit"}` 認出是 C#、判沒證據 `no-reader`、不退回 `Passed:` 判法;S7 條款與預期值表補兩列,〈回退〉、〈落地順序〉依賴項補常數與取列函式。
  - 共用函式參數(C2≈A2)——`_cs_trx_run` 參數補 `cmd`、`cwd`、`timeout`、`keep_re`(兩邊各傳自己的);寫明保留 `started` 為 None 不傳給 `_kill_run`、上層目錄不存在退回系統暫存區;「差異全部都是參數」把 `keep_re` 列進去;S6 條款與預期值表補。
  - 提醒的通道(C3)——代決:`hints` 一律印標準輸出(所有分支),理由是推送前掛鉤靠「提醒:」開頭轉印、不靠通道;拿掉原本「跟該分支其他提示同一個通道」那句。
  - 截斷量實際帳行(C4)——代決:擇「回呼用佔位值補 `ts`、`commit`」(`ts` 25 字元、`commit` 40 字元,量出來只大不小),不改 `_append_governance_log` 的介面(它被很多閘共用);S5 條款與預期值表斷言量實際寫進帳的那一行。
  - 落點寫回項(A3)——範圍 2 逐篇列寫回什麼(`Systems/規格閘`、`Systems/代碼審修正關卡`、預設 `Systems/bound-tests-gate`)。
  - 泛型類別名稱形狀——補進〈落地順序〉落地前必驗,另在〈實務隱患〉與〈到期重看〉各加一條(驗不到的回頭條件)。
- **r5–r7 設計審(2026-12-07):** 落地前必驗驗出 NUnit 參數化名字帶參數後,r5 加了「結果檔名字正規化」的設計;r5(9 條、major 3)、r6(11 條、major 1)、r7(11 條、major 2)連三輪都在這一塊找到洞(r6 c3、r7 c2:引號與括號判讀會把內層測試誤算成外層;r7 c1:名字超長的 `limits` 新鍵跟判定表順序矛盾),折入條數沒有減少。使用者 2026-12-07 授權「無人值守，你幫我做最佳判斷」,編排者裁:整塊名字正規化拿掉,NUnit 帶括號的名字列為已知限制(落 `no-match`、說明教改綁),要支援時另開計劃、先驗結構欄位;待使用者複核。r7 的 11 條全折:c1–c5、a1–a5 指的機制隨整塊拿掉而消失;c6(歷史句還寫「從第一個括號截斷」)改寫成 2026-12-07 的裁定。收貨與判讀在 `governance/review-reports/CSharp綁定測試讀結果檔/` 的 `r5-intake.md`、`r6-intake.md`、`r7-intake.md`。外家未派,結論是「只有同一家模型審過」。
- **r8 設計審(2026-12-07):** 只審 r7 折入差異(整塊名字正規化拿掉);正確性與架構對齊兩席(sonnet),共 8 條、major 0,全折:固定句分成兩種情況(參數化測試改綁不帶參數的、泛型類別或參數化夾具改綁只有方法名)並寫進判定表與 S10、定位置(a1、a2、c1、c2);「帶括號就比不中」收窄成「綁定名要比的那一段帶括號」、預期值表補兩列(c4);〈實務隱患〉拿掉「驗不過這份不落地」舊句(a3、c3);裁定理由改寫並把結束碼被吞時的天花板記進〈實務隱患〉(c5)。收貨在 `governance/review-reports/CSharp綁定測試讀結果檔/r8-intake.md`。外家未派,結論是「只有同一家模型審過」。
- **r9 設計審(2026-12-07,確認輪):** 只看 r8 折入差異;正確性與架構對齊兩席(sonnet),共 3 條、major 0,同一個根因(兩席獨立一致):r8 在 `not-executed` 補的「改綁只有方法名」是繞圈子(會落這列的本來就只綁方法名)、跟既有「改綁 `類別.方法`」打架、預期值列標 S11 而條款在 S10。全折:拿掉那句補句,S11 條款補上那一列的行為,〈實務隱患〉寫明這型出口只有 `--skip --note`。折入只是拿掉 r8 加的一句與對齊條款,編排者依使用者「無人值守，你幫我做最佳判斷」授權裁:不再開第十輪,帳上記 `accept-risk`,待使用者複核。收貨在 `governance/review-reports/CSharp綁定測試讀結果檔/r9-intake.md`。外家未派,結論是「只有同一家模型審過」。
- **實作階段補充(2026-12-07):** (a) 語言表的 `run_env` 現在是六個(多了替「跑壞法」設的記憶體上限 `DOTNET_GCHeapHardLimit`);合約測試閘跑的是正常程式,帶它只會多一種假紅,所以合約測試閘照本篇寫的帶五個、不帶記憶體上限(`_cs_trx_run` 的 `skip_env`),選擇點那邊照舊六個(代碼審 r1 c1)。(b) `hints` 只在真的跑過測試之後的三種回傳(放行、紅、證不出)帶,而且只列這次有實際要跑項目的 C# 平台;跳過、沒設定這類提早回傳不帶(沒跑就沒有可提醒的指令)。(c) `no-reader` 兩種同時成立時,配套沒部署那句優先。(d) 多改一個檔 `skills/csharp-idioms/SKILL.md`:原句寫「專案骨架的預設指令有帶它」,內建指令拿掉尾巴後不對,改掉那一句。(e) 選擇點那份計劃〈回退〉與 S17 的對應句由編排者在同一個分支改了([[Projects/CSharp選擇點回指_計劃]])。(f) 逐道改壞 72 處,69 處第一次翻紅,3 處(比對不帶 profile、量長度不補佔位欄、逾時也讀結果夾)補斷言後翻紅。(g) 代碼審 r1(8 條 minor 全折):帶 `cs_items` 的事件整行超過 4096 而節點多於 20 時先把 `nodes` 截到 20 再截明細(S5 的「不超過 4096」在節點很多時原本守不住);「算不算 C#」與「讀取配套在不在」各抽成一支函式;補三處提示文字的斷言。卷證在 `governance/review-reports/code-CSharp綁定測試讀結果檔/`。
