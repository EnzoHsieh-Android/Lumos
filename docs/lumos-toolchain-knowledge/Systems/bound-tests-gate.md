---
type: system
status: done
created: 2026-08-22
updated: 2026-12-31
about_code_stamp: batch-2026-08-23/2026-08-23/5461ed371d06
self_audit: sonnet/2026-08-30
responsibility: 負責推送前與 CI 跑哪些測試:合約測試閘(綁了 [test:] 的測試當場跑)、推送前掛鉤的閘順序與一次列出全部擋下原因、CI 的範圍判定與測試要的外部工具安裝;不負責各道閘自己的判定(歸各閘的家)
aliases:
  - 受波及合約測試真跑閘
  - bound tests
  - 合約測試閘
tags:
  - type/system
  - status/done
  - scope/guards-gates
summary: |-
  WHY:全套分片改照耗時分:執行器讀 `governance/test-durations.json`,權重由大到小丟給總耗時最少的一份(下限 0.05 秒、平手比支數);沒有表照名字輪流分,表格式不對每一份都擋;同一個 PR 有新推送就取消舊 CI,推到 main 每個提交各自一組不被取代 [出處:[[Projects/推送與CI提速_計劃]]] [因:照名字輪流分時 CI 各台 6.1–14.3 分不等,最慢那台決定整次時間] [不選:主線同一提交略過全套與快轉合併(設計審 r1 三席指出 PR 與主線環境對不齊、排隊中的主線 CI 會被取代,只省機器時間不省人的等待,使用者裁定拿掉);讀表失敗各份自行退回輪流分(各份可能混用兩種分法、聯集出錯)] [test:t_runner_shard_by_duration] [test:t_ci_yml_speed_shape]
  WHY:耗時表的刷新做成 `lumos test-durations refresh` 子指令、不放進測試執行器的旗標,耗時表列進簿記檔清單 [出處:2026-10-14 [[Projects/推送與CI提速_計劃]]] [因:它改寫進版控的檔,屬於主程式的工作;表錯只影響全套分得平不平均,與推送前在時間上限內挑到哪幾支(沒挑到的由雲端全套跑),全套不會漏跑,所以只改它的提交不讓代碼審留痕失效、推送判成文件改動] [不選:執行器跑完自動改表(每次推送都會帶一個表的改動)] [test:t_test_durations_refresh] [test:t_codeloop_pass_survives_bookkeeping_commits]
  WHY:耗時表改用 `lumos test-durations refresh --ci` 拿主線最近幾趟全綠線上檢查的秒數整份重做,每支取中位數;份數不齊、有重複或紅的、跑過卻沒有秒數就擋,舊表不動;份數、重複、紅的交給總結工作那支判;只給工具鏈本體用 [出處:Oreo 2026-12-27 裁定(待主人複核)] [因:本機秒數跟線上機器的快慢比例差很多,線上同一台兩份差 14.7%,改用線上秒數試算剩 3.1%;推送前挑測試也照這張表,拿七次雲端真紅的推送重放,新表七次都挑得到、舊表漏一次] [不選:讀合併請求的秒數(可能有還沒合的測試);每趟線上檢查自動改表(多一個會失敗的環節)] [代價:每支秒數是線上機器的,推送前估的分鐘數不等於本機實際;還沒進主線的重測試照舊要用不帶 --ci 的刷新先登記,之後整份重做會把它拿掉並印出來] [test:t_test_durations_refresh_from_ci]
  PITFALL:CI 分片那一步的子殼層繼承 Actions 預設的 bash -e,測試一紅子殼層就直接結束,紅的那份印不出耗時(離開碼照樣保留,判定不受影響) [出處:2026-10-14 推送與CI提速 代碼審 r1 通才席、合約圖譜席] [根因:errexit 會被子殼層繼承,rc=$? 與之後的 echo 沒機會跑] [修法:子殼層開頭 set +e] [test:t_ci_yml_speed_shape]
  PITFALL:包子程序跑整檔的測試自己另設的超時比單支上限 180 秒緊很多時,同一台 CI 機器的另一份一變重就連續超時(本機與主線照綠) [出處:2026-10-21 安全證據閘合併請求 CI 連兩次紅] [根因:CI 一台同時跑兩份、互搶 CPU,t_test_quality_cli 在主線 CI 已要 40 秒卻只給 60 秒] [修法:內層超時放寬到 150 秒,仍在單支上限之內;2026-12-22 同一支長到 81–127 秒又連兩次紅,再拆成兩支各跑一段案例,見 [[Systems/test-quality-cli]]] [test:t_test_quality_cli]
  WHY:gates 後段有一步,帶開關用真的 .NET 跑 C# 新專案起點那四支 [出處:2026-12-31 C# 新專案起點代碼審第 1 輪] [因:全套裡它們沒帶開關,只驗不靠 .NET 的那一半] [不選:在每台 shards 都裝 .NET——單支要兩分多鐘,會撞單支時限] [代價:連不上 NuGet 時這一步會紅,重跑即可] [test:t_ci_yml_test_tools_in_sync]
  WHY:[2026-10-06 [[Projects/CI加速_計劃]]]分支與合併請求的 CI 拆成三個工作(推 tag 另有一個只跑安全證據判定的工作,見 [[Systems/安全證據閘]];最後都有一個總結工作,見 [[Systems/檢查全綠總結]]):prep(編譯類檢查、決定範圍、純文件子集)→ shards(全套用 matrix 分給多台機器、每台背景跑自己那幾份 `--shard i/$SHARD_TOTAL`)與 gates(自主迴圈測試、健檢、證據大小上限、代碼審留痕閘、秘密掃描、筆記形狀閘、存量漂移檢查、回頭重讀提醒、錨點驗證)同時跑;這三個工作各自抓全部提交(shards 不下載審查證據、檔案內容用到才抓,見 [[Systems/審查證據補取]];另外兩個抓完整)、補本機 main、裝 Python(總結工作只讀流程檔,不用);後盾步驟的指令逐字照搬,刻意改過的(驗簽那步要帶推送前的舊頂端;代碼審留痕、筆記形狀、漂移、回頭重讀四步改成合併請求也跑)在測試裡換新指紋並寫理由(`t_ci_yml_matrix_and_gates_shape` 用指紋守),全套跟後盾不再有先後——全套紅了後盾照跑 [出處:Enzo 2026-10-06「CI 好慢,拖慢整個開發速度」] [因:一台機器切 4 片已跑到 32–38.5 分、離 45 分上限只剩約 7 分] [不選:主線推送在同一棵檔案樹已於合併請求跑綠時不重跑全套(看提交歷史的測試在合併請求與主線結果會不同,見 [[Systems/測試假綠形態]] 鏡頭逾時暖快取那條;Enzo 改裁不做);本機全綠就不等 CI(要改全域規則)] [test:t_ci_yml_matrix_and_gates_shape]
  WHY:CI 在 pull_request 事件多一步建出追蹤 origin/main 的本機 main(git branch --track main origin/main),讓 PR 跟推到 main 時是同一種環境 [出處:2026-10-03 第一個 PR(EnzoHsieh-Android/Lumos#1)CI 紅] [因:PR 取出的是不在分支上的合併提交、本機沒有 main,t_lens_timeout_keeps_warming_cache 與 t_codex_s1_lens_arm_claim 以 main@{upstream} 找主線而整支紅;容器重現:沒本機 main 紅、補上就綠] [不選:改兩支測試各自退回 origin/main(dispatch-lens 認主線的規則也要跟著改,範圍更大)]
  WHY:_classify_test_refs 多一個呼叫者:note-shape 的筆記測試綁定第①道,名稱逐一重包成 `[test:名]` 再交(同修正關卡),判 real 才算指得到 [出處:2026-10-03 [[Projects/筆記測試綁定要存在_計劃]]] [因:判存在不另寫第二套] [test:t_note_shape_test_refs_touched_note]
  WHY:[2026-10-02 Projects/代碼審修正關卡第0步_計劃]「`[test:]` → resolve_test_refs → 名稱規則(2026-10-15 起是 _test_name_ok,原本是白名單)→ real/fake/dangling/bad-name」抽成 `_classify_test_refs`(修正關卡第 3 項也用),判定不變;修正關卡在自己建的隔離工作樹裡呼叫 `_bound_tests_check`(帳與測試快取落在樹裡、跟著刪) [出處:Projects/代碼審修正關卡第0步_計劃] [因:推送前合約測試閘與修正關卡第 3 項要用同一套判法,分開寫會漂]
  KEY:★INVARIANT★ code-loop check 對 impact 固定席上合約綁的測試逐支真跑,任一紅/懸空(dangling/fake)/方法名不合法/★證不出跑過(unfilterable)★ → blocked=True rc1;沒 run_cmd/diff 算不出/無固定席/沒綁 → 不擋但寫 gate=bound-tests 帳 [test:t_bound_tests_gate] [audit:sonnet/2026-08-22]
  KEY:★閘不得把「指令回成功」當「測試跑過」★(2026-09-09 消費專案接入靜默失效 [F];r1 代碼審把判準整條換掉):主力證據是★逐支看測試工具自己的輸出有沒有說「執行了 N 支(N≥1)」★(_RAN_EVIDENCE,只填實測過「跑 1 支」與「跑 0 支」兩種輸出的 profile:swift-xctest/csharp-xunit/node-jest(node-vitest 共用同一條)/playwright/python;★C# 例外(2026-12-07)★:csharp-xunit 那列不再算證據,C# 改讀結果檔、照綁定名比對類別與方法,見下面〈C# 讀結果檔〉;★Swift 另加一道(2026-12-26)★:有支數還要看綁的那支自己的逐支結果行,見講 Swift 逐支結果行的那條 WHY);沒有樣式可比的 profile 才退回過濾能力冒煙測試(拿不存在的測試名跑一次看回不回 0)。任一支證不出來 → 狀態 unfilterable、不報綠,擋的路徑上跟紅一樣擋 [test:t_bound_tests_unproven_blocks_push]
  KEY:為什麼不是只用冒煙測試(同上,r1 實測推翻第一版):★大多數測試工具都分不出「測試不存在」與「測試通過」★——xcodebuild 三段 -only-testing 但方法名打錯回 0、dotnet test --filter 對不到回 0、jest -t 對不到回 0;只有 pytest(回 5)分得出來。只靠冒煙測試等於把最常見的幾種棧全判成不可信,不是擋錯人就是等於沒擋 [test:t_bound_tests_rejects_unfilterable_cmd]
  KEY:★xcodebuild 帶 -quiet 時跑 1 支跟跑 0 支的輸出一模一樣★(2026-09-09 在 calc-ios 實測,逐字比對過兩份輸出):所以 swift 骨架指令刻意不帶 -quiet,unfilterable 的訊息也直接點名這件事;dotnet 原本的解法是尾巴加 `-- RunConfiguration.TreatNoTestsAsError=true`(實測對不到回 1、對到回 0),2026-12-07 翻案拿掉:多測試專案的方案帶它會假紅,改讀結果檔判,骨架指令不再帶(見本篇 decisions)
  KEY:★「擋」跟「講」是兩個地方★(2026-09-09 代碼審 r2 blocker):判定在 _codeloop_guard_verdict、但印給人看的在 cmd_code_loop,後者原本只認 green/red——低風險推送因此在假綠上一個字都不印就放行,高風險擋下時也看不到逃生指令。動判定一定要回頭看列印分流 [test:t_code_loop_check_speaks_about_unproven]
  KEY:證據行不得被輸出截斷砍掉(同上 r2):輸出超過 256KB 取頭尾各半時,符合證據樣式的行要從中段撈回來(_kill_cap 的 keep_re);★審查席舉的 jest 實例實測不成立(jest 29 摘要仍在最後一行),這是防禦性修法★——沒有它等於押注「所有測試工具都把摘要印在最後」;C# 例外(2026-12-07):C# 的判定不看輸出,keep_re 對 C# 只是把 dotnet 的摘要行留在尾巴裡給人看
  KEY:整套跑(run_cmd 沒有 {method})那條路也驗證據(同上 r2):整套跑但一支都沒執行、退出碼仍為 0 的情況不得報綠;★天花板:整套跑只證得出「有測試跑過」,證不出「你綁的那一支跑過」★;C# 例外(2026-12-07):C# 整套跑也讀結果檔,綁的那支要在結果檔裡命中且通過才綠
  KEY:★這一層不驗「跑的是不是正確那一支」★(同上 r2 訂正):它只數輸出裡有沒有「N passed」,不比對測試名(C# 例外,2026-12-07:C# 讀結果檔、照綁定名比對方法名與類別,見〈C# 讀結果檔〉;Swift 也例外,2026-12-26:另看綁的那支自己那一行逐支結果,見講 Swift 停用測試的那條 RULE)。「合約綁的名字對到別支測試」是更早的存在性靜態檢查(resolve_test_refs 判 real/dangling/fake)擋下的,別把既有防線的功勞算到新機制頭上
  KEY:零覆蓋不再靜默(同上 [E]):五種來源各自出聲(找不到知識庫/沒節點引用/有節點引用但沒帶合約/沒綁測試/算不出範圍),訊息帶「受波及合約測試」關鍵字以通過 pre-push 對 check 輸出的 grep 過濾 [test:t_bound_tests_explains_no_pins]
  KEY:(2026-09-09 表態閘起)pre-push 對每個分支 ref 都叫 check,低風險那一路帶 `--bound-tests-advisory`:紅了只印、寫帳、不擋(2026-09-07 人裁「低風險只提醒」搬進 check 內部執行,不再另呼叫 bound-tests --advisory);高風險不帶旗標,上面那條合約照擋;tag 推送仍走獨立的 bound-tests --advisory [test:t_prepush_computes_impact_once]
  KEY:合約測試真跑掛在 check(擋的路徑)不掛 pass——design-loop bound-tests-gate-c r1 架構席抓到的,測試結果隨提交變;判定檔這種一次性事實掛在 pass 另見 [[Projects/留痕驗過審查_計劃]];去重鍵=平台根加解析後完整指令(同 kill);用哪條指令由依模組選測試指令的共用查法決定——平台有模組指令表時照測試所在的模組換指令,同一支測試可能對到幾條,見 [[Systems/test-profile-multiplatform]];超時用 runner 同名 LUMOS_TEST_TIMEOUT,whole-suite 600s(同 kill)
  KEY:[2026-09-17 風險低放行]pre-push 在 code-loop check 之前多一段:專案有知識庫時,對每個 ref 的範圍叫 `lumos spec-gate --push-check <範圍> --repo <根>`(沒有知識庫不叫)(一律另帶 `--push-remote <遠端> --pushed-ref <ref>`(2026-12-21 起不再判 lumos 認不認得,舊版由推送一開始的版本握手整次擋下,見 [[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]),選擇點那一圈用它讀被推送版本;2026-10-06 起用 _brange:推分支時是 push-range 算的起點(新分支首推與合過主線是跟主線的分岔點、一般增量是遠端舊值;2026-12-04 起遠端舊值本機找得到的一般推送也問它),遠端舊值找不到與推標籤同 _range,見 [[Projects/新分支首推會擋的閘改用真起點_計劃]]),rc1 就擋(風險低計劃留痕裡的測試沒全綠、留痕過期,或 2026-11-08 起的新計劃〈依據來源〉不合格,或改動選擇點沒有有效處置,見 [[Projects/改動選擇點都要有需求守住_計劃]];擋下時印通用文案,原因看上面逐條)(或改到的判斷沒查成,見 [[Projects/選擇點沒查成就不放行_計劃]]);沒有知識庫、或 rc 不是 0、1 時,改叫 `lumos code-loop check --choice-only` 單獨問選擇點那一道:它回 1 就擋,問不成而這次改到 .kt/.cs/.swift 也擋,其餘放行並記成這次沒檢查(回傳碼 128 以上是被中斷,掛鉤停下,見下面 pp_stop_if_signaled 那行)。判定與訊息都在 [[Systems/規格閘]],這裡只管掛接 [test:t_prepush_hook_calls_spec_gate_push_check]
  WHY:[2026-09-30 Projects/存量漂移防線_計劃 [S18]]推送前掛鉤在 code-loop check 之後、test-layers 與全套測試之前多一段 drift check(每個 ref,分支與 tag 都查;code-loop 約 0.6 秒、它最壞每個 ref 60 秒預算加前置的 git 呼叫、全套 8 分鐘,便宜的先擋)。回傳碼:1 擋;128 以上(被訊號殺掉)整支掛鉤停下、不跑全套;其他非零(工具錯誤、git 太慢逾時)講一句「這次沒檢查」再放行。CI 那步回 1 印擋下原因並紅,其他非零照原碼紅(工具出錯寧可紅,同 code-loop gate、note-shape 兩步)——掛鉤與 CI 對「其他非零」刻意不同,CI 是最後一道後盾。掛鉤裡的上線標記註解是 lumos 截範圍起點用的,不能改寫。CI 的全套測試仍在它前面(CI 是後盾,順序只影響全套紅時這步有沒有跑到)。模式、判定與訊息都在 [[Systems/存量漂移守衛]],這裡只管掛接 [test:t_prepush_and_ci_wire_drift_check]
  WHY:[2026-09-30 推送閘接漂移檢查代碼審 r2 架構對齊席 F3]推送前掛鉤裡「rc1 擋、其他非零放行」的十二道閘(每支檔有家、筆記形狀擋、spec-gate --push-check(其他非零另問選擇點那一道,見上面風險低放行那行)、code-loop check、drift check、2026-10-28 起的 Room 守衛 room-guard、2026-12-09 起的秘密掃描 secret-scan、2026-12-12 起的介面契約差異閘 contract-diff、2026-12-26 起的證據大小 evidence check、2026-12-30 起的套件漏洞 vuln-scan 與 C# 起點檢查 dotnet-checks,以及 2026-10-09 起帶 --gate 的回頭重讀 note-audit reread-check)都先過 pp_stop_if_signaled:回傳碼 128 以上(被訊號殺掉,多半是 Ctrl-C)就印「<閘名>被中斷(rc=…),推送停下,後面的檢查不跑。」並以那個回傳碼離開、不跑全套——被中斷不是工具錯誤,當成放行等於按一下 Ctrl-C 就繞過那道閘;原本只有 drift 那道會停。anchor verify、doctor 與 2026-12-27 起的資料庫升級 ef-guard(只有 3 放行,見 [[Systems/ef-guard]])是任何非零都擋(2026-10-14 起也先過 pp_stop_if_signaled;要接的呼叫列在掛鉤的「中斷就停」註解區塊、刻意不接的附理由),advisory 的(test-layers、bound-tests --advisory、pitfalls)恆放行,不接 [出處:2026-09-30 推送閘接漂移檢查代碼審 r2 架構對齊席 F3;2026-12-09 [[Projects/秘密掃描與套件弱點接進推送前_計劃]] 範圍 4 把數字對齊成八道;[[Projects/CSharp介面契約差異閘_計劃]] 範圍 6 加一道成九道] [因:被中斷不是工具錯誤,當成放行等於按一下 Ctrl-C 就繞過那道閘] [test:t_prepush_interrupt_stops_every_gate]
  PITFALL:[2026-09-30 推送閘接漂移檢查代碼審 r1 正確性席、併發回滾席、外家席實測;r2 正確性席、邊界席、架構對齊席、外家否決席]範圍起點的坑:①把 遠端舊值..本地新值 原樣當範圍,功能分支合過主線、或重定基底後 force push 時,git log 舊..新 會把合進來的主線提交(別人的轉正)算成這次的;②共用起點判法(_lens_push_base)只在舊值是全 0 或找不到時才算分岔點,主線只認 main/master 的 upstream;③CI 裡前一步 fetch 過,main 的 upstream 就是這次頂端,before 是全 0 或找不到時會判「頂端已在主線、沒有新東西」整步跳過。r1 折入時在掛鉤的 bash 與 CI 的 shell 各補一份起點算法,r2 查出兩份各有洞:CI 補法只在 before 找不到時換起點(合過主線照樣算進別人的轉正)、新分支首推退到頂端的父提交(一次推多個提交時前面的不查,頂端是合主線的合併提交時反而查進主線那一側);掛鉤的主線候選 upstream 排在遠端預設分支前面(git-flow、主線叫 trunk 時用到過期的 main/master)、交叉合併只看 git 挑的第一個合併基底。★現在起點只在 lumos 的 _push_range_start 算一處★:掛鉤原樣交 遠端舊值..本地頂端 加 --push-remote <遠端名> --pushed-ref <遠端 ref>,CI 交 before..sha(空的換成 40 個 0)加 --push-remote origin --pushed-ref "$GITHUB_REF";主線候選是遠端 HEAD、main/master 的 upstream、遠端 main/master,跳過指到 refs/remotes/<推送遠端>/<被推分支> 的那個(遠端與分支都比;推主線本身時用遠端舊值),其餘全部一起算分岔點(merge-base --all 頂端 加 所有候選),取離頂端最近的——r3 查出照順序取第一個候選時 git-flow 與 fork 兩頭顧不到、只比分支短名會把正本的 main 當成被推的那條跳過;每一個分岔點都是舊值的祖先才用舊值,否則用不是舊值祖先的分岔點裡歷史最長的那個;舊值或主線候選的 git 查詢本身失敗(逾時、跑不起來)算判不了,不退成只查最後一個提交。CI 裡 actions/checkout 不建 origin/HEAD,那步先照 github.event.repository.default_branch 補上,預設分支叫 develop/trunk 也找得到主線 [test:t_prepush_drift_range_ref_shapes,t_prepush_drift_start_mainline_shapes,t_ci_drift_start_shapes,t_ci_drift_default_branch_shapes,t_drift_check_push_start_edges,t_prepush_and_ci_wire_drift_check]
  KEY:逃生門 `code-loop check --skip-bound-tests --note` 或 `bound-tests --skip --note`(留痕 kind=skipped);CI 設 LUMOS_SKIP_BOUND_TESTS=1(CI 的全套在另一個工作同時跑當後盾)
  KEY:★2026-09-12 這道閘的核心保證被實際打穿過一次(Java 補棧代碼審 r1 資安席)★——閘驗的是「合約綁的名字有沒有出現在 discover_test_methods 掃出來的集合裡」,所以★掃描器認錯名字=閘直接失效★:當時 Java 的方法正則太鬆,一支「掛註解但不是 void 的誘餌方法」後面接一支完全沒掛註解的空方法,那支空方法就被收成真證據,健檢一聲不吭。教訓:新增任何語言的測試掃描時,除了「收得到真測試」還要有「收不到假測試」的斷言,兩邊都要 [test:t_java_profile_discovery]
  DEP:[[Systems/pitfalls-code-loop]]
  DEP:[[Systems/guard-kill]]
  KEY:[2026-09-11 多平台缺指令,Issues/多平台設定下測試指令被默默略過]沒設 run_cmd 改成★逐平台★——有指令的平台照跑,沒指令的平台那幾支列成 not_run(平台點名);全部沒指令才 no-config(寫了模組指令表的平台一定有 run_cmd,不會走到沒指令;表有錯是另一條路、判證不出,見下面講模組指令表的那幾行);原本碰到第一支沒指令就整批 no-config,連前面已判的懸空紅都被吞掉(違反上一行合約「任一懸空 → 擋」的原意)。訊息改由 _no_run_cmd_reason 給:多平台點名平台,最上層還留著 test.run_cmd 就照 2026-07-10 並存優先序講明它不生效、要搬;code-loop check 與 bound-tests 兩條路共用 [test:t_bound_tests_multiplatform_missing_cmd]
  KEY:[2026-09-12,2026-10-06 起改成多台機器,見上面那行 WHY]CI 的全套測試改成切 4 片同時跑(`--shard i/4`,跟推送前掛鉤同一支旗標);單行程版本已經從 25–27 分鐘漲到撞 job 上限 30 分被砍(8a45751b 那次),不是測試紅、是跑不完。上限同時拉到 45 分留餘裕;任一片紅就整步紅,四片的尾端都會印出來
  KEY:[2026-09-17]推送閘擋下時的逃逸自動記:code-loop check 回 rc1 那個分支多兩個 grep——「受波及合約的測試沒過」→ lumos loop escape --auto --stage push-gate;「tier=high 且」開頭的缺留痕句 → --stage push-gate-unreviewed(lumos 端查有風險低留痕才記);兩者都 || true,記帳失敗不能變成擋推送的第二個理由。單源:[[Projects/逃逸自動記_計劃]]
  KEY:[2026-09-18]推送前與 CI 的全套測試,純文件改動只跑文件子集(Enzo 裁「像這種改動 CI 可以跳過吧」「判成 light 的也不用」):掛鉤每個 ref 讀 pitfalls 的 suite,全部 docs → 分片改帶 `--suite docs`(執行器挑「讀真 repo 根、而且讀 README/根目錄文件/assets/docs 底下非圖譜文件」的測試,連看它呼叫的本檔輔助函式一跳;2026-09-18 實推量到舊挑法 209 支四片跑 234 秒、跟全套一樣慢——假環境裡順手寫 CLAUDE.md 的重測試全被挑進來;收緊後 63/1021 支、四片 21 秒,測試釘 ≤10% 且不含 t_ci_wait/t_slim_gate;讀真圖譜的測試平常不算;★推送碰到圖譜筆記時★(pitfalls 的 suite_graph)加 `--graph` 把讀★真★圖譜(lumos 找到的那個目錄名,不是任何 -knowledge 字樣:假環境 x-knowledge 會把 34 支評測 fixture 帶回來)的 12 支加回——圖譜健檢只驗結構、驗不到檢索品質(代碼審 code-文件子集收緊 r1/r2 通才席),合計 75 支、四片 55 秒;掛鉤先讀檔探執行器認不認得 `--graph`,不認得退全套;先挑子集再切片);改到程式但 spec-gate --push-check 判 light ★且 pitfalls light_ok★ 的,文件子集之外再跑 `--suite keys --keys <affected_keys>`(原始碼整字提到關鍵字的測試;關鍵字怎麼抽以 `_affected_test_keys` 為準,挑測試的順序與時間上限見 [[Systems/測試執行器]]),兩組各自分片、真的同時跑(2026-09-18 實測前一版是一組跑完才跑下一組,註解卻寫平行);keys 每片都 rc3(沒對到)不擋、講明全套由 CI 跑(推 main 有主線 CI;功能分支要開 PR 才有 CI),有紅照擋;其餘全套。CI 只認 docs(push 事件用 before..sha 問 lumos;首推/force-push 對不到起點/pull_request 一律全套)。純文件推送的自主迴圈測試(整支 68 秒)兩邊都只跑讀真 CLAUDE.md 那一條(`-k real_claude_md`,接線測試真跑確認選得到 1 支);★light 推送前也一樣★,除非 pitfalls 的 `autoloop_full` 為真:只從程式檔抽的關鍵字(不是整份 affected_keys;2026-12-23 起分開算)有任一個整字出現在那支測試的原始碼裡(它測自主迴圈模組、主程式常數、兩支探針腳本),或抽不出任何關鍵字(不知道改了什麼就整支跑);整字比對只有 lumos `_keys_mentioned` 一份,執行器 `--suite keys` 也用它(代碼審 code-light自主迴圈 r1)——2026-09-18 在隔離工作樹造真 light 情境實測 108 秒 → 40 秒。CI 對 light 照跑全套(推 main 的 push 事件與 PR 事件;功能分支沒開 PR 前沒有 CI)。[2026-11-05 [[Projects/推送只跑受影響測試_計劃]]]推功能分支(pitfalls `--pushed-ref` 判出 `pushed_mainline` false 而且 `suite_computed` true)原本判全套的也降成 light 跑法,不受 light_ok 約束;判主線看的是推去的目的地(掛鉤每行的遠端 ref),不看本機分支名——`git push Lumos feat:main` 照全套(t_prepush_feature_branch_mixed_with_main 釘兩個不同名案例,代碼審 r2 通才席抓到原測試全同名);全套由 PR 的 CI 跑(PR 事件一律全套),推 main 照舊本機全套。執行器不認得 --suite(讀檔探旗標)就退全套。push-check 輸出用 tee 即時印(r1 併發席:先存檔再印人會以為卡住);暫存檔全收 _PP_TMP 掛 trap。★誠實界線★:文件子集是「原始碼字樣」挑的,不是真的追蹤誰讀了哪個檔——第一版單看字樣挑到 254 支跑 9 分半比全套分片還慢,現在 docs/、governance/ 要跟真 repo 根寫法同現才算
  TEST:t_bound_tests_gate(綠/紅/懸空/逃生門/env/no-config/壞設定檔/新分支首推 12 斷言(2026-08-30 機械重數訂正,原記十));本 repo 實跑 42 支 29s
  WHY:[2026-09-29 [[Projects/最低Python版本改3.14_計劃]]]測試指令用 {python} 佔位符,由 lumos 代入自己那支直譯器並加引號(Windows 用 list2cmdline;POSIX 照佔位符在樣板裡的引號狀態跳脫,2026-12-13 起);原本吃 PATH 上的 python3,3.14 只以 python3.14 存在的機器會把每一支綁定測試跑紅、被當成「證不出跑過」擋推送。三處代入點(guard kill、合約測試閘本體、過濾探針)都經同一支函式 [test:t_test_run_cmd_uses_running_python]
  WHY:[2026-09-29 [[Projects/最低Python版本改3.14_計劃]]]pre-push 有 scripts/lumos 卻找不到 Python 3.14 就擋下,不再像以前「找不到 python 就放行、找到 3.9 就拿 3.9 跑」;沒有 scripts/lumos 的 repo 照舊放行 [test:t_hooks_block_without_python314]
  WHY:[status:superseded] [被取代:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]] pp_cl_reason 加第六種 android_e2e,逃生路文字補 Android 端到端驗收那條(跑驗收、提交紀錄、waive 放行、LUMOS_SKIP_ANDROID_E2E=1);ci.yml 的擋下說明不加這一種 [出處:[[Projects/Android端到端驗收_計劃]] 設計審 r3 整合席] [因:CI 不跑這道,列進 ci.yml 是永遠不會出現的死條目;種類名帶數字,兩支守衛測試抽種類名的樣式改成收數字] [test-gone:t_prepush_cl_reason_table_matches_lumos] [test-gone:t_prepush_cl_reason_sentences_match_plan]
  WHY:[2026-10-30 Enzo 裁]推送被擋時掛鉤輸出的最後一行改成第一筆擋下那道閘實際跑的指令(`下一步:…`),全套測試紅與自主迴圈紅兩條不經彙總的路也各補一行重跑指令;重查會印該道修法,所以不把修法再抄一份;指令由各閘交給 `pp_record_block`,掛鉤自己印、不經 lumos,所以 push-summary 出錯時也有 [出處:2026-10-30 研究報告現況核對抽 5 道閘] [因:原本最後一行是散文或 git push --no-verify,而受控實驗顯示訊息指名下一個做得到的呼叫才恢復得好(2609.35381 v2,OpenAI 模型與無終端情境,套到 Claude 是推論)] [不選:lumos 依閘名查表再填一個共用範圍(各閘範圍不同,新分支首推與推標籤會重查到別的東西,2026-10-30 代碼審抓到);只調換各閘順序(全套前的閘最後印的是彙總,換了也看不到);印預演指令(預演沒落地)] [test:t_prepush_next_step_is_the_call_the_gate_ran] [test:t_prepush_blocked_last_line_is_next_step]
  PITFALL:被擋時「最後一行是重查指令」只到掛鉤輸出為止,真的 git push 之後還會印自己的 error: failed to push some refs 那行 [出處:2026-10-30 代碼審實測] [根因:那行由 git 在掛鉤回非零後印,掛鉤管不到] [防回歸:量代理被擋後的行為時,要把這行算進它讀到的最後一句]
  PITFALL:掛鉤多一行含閘門指令名的提示字串,掃掛鉤文字數呼叫的接線測試就把它算成第二個呼叫而變紅 [出處:2026-10-31 推送被全套測試擋下] [根因:測試用指令名子字串認呼叫,分不出真的呼叫與印給人看的字串] [修法:只認帶 "$GRAPHCTL" 前綴的呼叫行] [test:t_reread_block_hook_and_ci_wiring]
  WHY:CI 裝 detekt 之後多下載 compose-rules detekt 外掛 0.4.28、比對寫死的 sha256,路徑放進 LUMOS_DETEKT_COMPOSE_JAR,CI 上找不到時外掛那支測試判紅 [出處:2026-11-06 Projects/Android現成檢查接上CI與推送前_計劃 範圍 2] [因:本機沒外掛時測試只能略過,CI 不真跑就等於沒驗] [test:t_detekt_compose_rules_shared_config]
  WHY:pre-push 呼叫 spec-gate --push-check 回 1 時印通用的「推送前規格閘擋下,原因見上面列的每一條」(擋下記錄的理由同樣改通用),不再只講風險低計劃的條款測試 [出處:[[Projects/計劃依據來源必填_計劃]] 範圍 2] [因:push-check 擋的原因有條款測試、預期值表簽核、新計劃的〈依據來源〉、改動選擇點沒有有效處置或沒查成幾種,固定文案會把缺〈依據來源〉講成測試沒綠] [test:t_psrc_hook_generic_message]
  PITFALL:純文件推送時 CI 只跑 prep 工作的文件子集,原本只裝 ruff;文件子集裡有要外部工具的測試(t_detekt_compose_rules_shared_config 等,CI 上找不到 ast-grep、detekt、compose-rules 外掛會判紅),#178 合併後主線紅 3 支,而且只印每片尾巴、查不出名字 [出處:2026-11-08 #178 主線 CI] [根因:三支工具只在全套的 shards 工作裝,prep 跑文件子集前沒裝] [修法:prep 在文件子集前也裝同一組工具;文件子集紅時照全套那步先撈 ✗ 行] [repro:CI=1 不給 LUMOS_AST_GREP 跑 python3.14 scripts/test_lumos.py --shard 4/4 --suite docs --graph,t_detekt_compose_rules_shared_config 紅]
  PITFALL:純文件推送的 CI 在 prep 同一台同時跑四份文件子集時,t_slim_gate 逾時 180 秒、t_dispatch_lens_spec_mode_core 在鏡頭預算內算不完 scripts/lumos 的牽連而把它放進略過清單,同一輪重跑照紅;同內容在分支走全套分片是綠的 [出處:2026-11-15 #208 主線 CI] [根因:一台跑四份搶資源,超過 shards 那段量出來「一台同時兩份不變慢」的上限] [修法:文件子集改成同時兩份(--shard i/2)] [防回歸:下一次純文件推上主線看 prep 那一步綠不綠]
  WHY:五支測試工具的安裝只寫在一份共用動作 `.github/actions/test-tools/action.yml`,準備、全套分片與後盾工作都用它(後盾工作前面幾道只要 gitleaks,帶 `only: gitleaks`;後段的真 .NET 起點測試才裝齊,別的工具下載失敗會讓這個工作紅,但前面幾道已經跑完) [出處:2026-12-25 雲端試跑前置調研,協調者同意分三個合併請求做] [因:兩份各約 90 行靠逐字比對的測試守,雲端試跑會變成第三份] [不選:照 2026-11-08 代碼審的原裁定「每個工作各自抄、不另立共用動作」(當時只有三支工具、兩個用處);要退回就還原那次提交] [test:t_ci_yml_test_tools_in_sync]
  PITFALL:CI 用 curl 未驗證身分下載 detekt 與 compose-rules 外掛的發布檔,GitHub 有「未驗證使用者逾時增加」事件時 504 或連線中斷,#182 合併後主線同一類下載連紅四次(curl --retry 3 預設只等約 7 秒) [出處:2026-11-08 githubstatus 事件 Increase in timeouts for some unauthenticated users] [根因:發布檔下載沒帶 token、重試時間短過下載站故障] [修法:改 gh release download 帶 github.token,包 5 次逐次拉長的重試(共等 150 秒),sha256 校驗照留] [test:t_ci_yml_release_downloads_authenticated]
  PITFALL:CI 全套第 1、2 份同機跑合計接近 30 分鐘上限,shards 工作會被 GitHub 取消而不是紅 [出處:2026-11-13 主線 CI 兩次 cancelled(#201、#203 合併後)] [根因:分片按測試順序切,重的測試集中在前兩份(1570、1693 秒,最輕 876 秒)] [防回歸:ci.yml shards timeout-minutes 45] [修法:分片依實測耗時重新平衡]
  REVISIT:2027-01-07 看 2026-12-17 多切幾台之後連續 20 趟的實測;最慢一台都在 25 分鐘內才考慮把時間上限調回 30 分
  WHY:推送前掛鉤給 spec-gate --push-check 一律帶 --push-remote/--pushed-ref(2026-12-20 起不再 grep lumos 原文探 dest 字樣,lumos 太舊由推送一開始的握手整次擋下,[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]])。選擇點那一道擋下的原因在 push-check 印 light 分級之前併入,有選擇點沒處置就不會印 light、掛鉤不會誤降測試範圍 [出處:[[Projects/改動選擇點都要有需求守住_計劃]] 範圍 4 接線;論文〈Practical Mutation Testing at Scale〉2.3 https://arxiv.org/pdf/2102.11378] [因:選擇點沒處置時不能讓掛鉤照 light 降測試範圍] [test:t_spec_gate_push_choice_range]
  REVISIT:2026-12-15 文件子集現在挑進 t_slim_gate 這類重測試(上面 KEY 寫「不含 t_ci_wait/t_slim_gate」,2026-11-15 主線 CI 實際跑到),查子集挑法是不是放寬了、要不要收回 [closed:2026-12-22 現在列出的 122 支文件子集不含 t_slim_gate 與 t_ci_wait]
  WHY:平行旋鈕的解析與同時跑的等待各抽一支共用:_parallel_knob(repo_root, block) 收區塊名(bound_tests 與 choice_kill 同一個 2–16 規則、提醒字面照區塊名組、去重鍵帶區塊名),_bound_tests_parallel(repo_root) 單參數入口照留;_bt_run_workers(工作清單, 工作者數, 做一件事, 出錯收尾) 是原本 _run_bound_tests 裡那段 daemon 工作執行緒取工作、逐條等 0.1 秒、出錯不再派新的,合約測試閘傳原本的 _settle_and_reap、choice-kill 平行傳刪 RUN 加等各份結束 [出處:[[Projects/選擇點變異平行_計劃]] 範圍 1、4] [因:計劃要求旋鈕與等待照合約測試閘那一套、不另寫第二份] [不選:choice-kill 另寫一套等待與解析] [代價:開執行緒那段也包進 try,開到一半出錯同樣先收尾再往外丟(合約測試閘多這一點保護)] [test:t_bound_tests_parallel_matches_sequential] [test:t_bound_tests_parallel_error_stops_fast] [test:t_choice_kill_parallel_config_values]
  WHY:推送前掛鉤在跑讀工作目錄的那幾道(裁判簽名、全套測試)之前,推 refs/heads/* 的 ref 本地頂端不等於目前簽出的 HEAD 時印一句提醒(推標籤、刪除 ref 不比);只提醒不擋 [出處:Projects/代碼審收尾順序_計劃 範圍 8] [因:2026-12-03 實驗 T26 症狀 4:簽出 f 推 main,簽名與測試驗的是 f 不是被推的 main] [不選:直接擋(先量誤報,REVISIT 再判)] [test:t_prepush_warns_checkout_mismatch] [test:t_prepush_checkout_mismatch_not_branch]
  REVISIT:2027-01-15 看推送紀錄:簽出與被推版本不同的提醒出現幾次、幾次真的推錯版本;真推錯一次就改成擋下,零次而誤報多就撤掉這句提醒
  WHY:推送前掛鉤放行轉印的過濾樣式抽成具名變數 _cl_ok_forward_re,由測試從掛鉤檔讀出來驗沒看提醒各種行都穿得過 [出處:[[Projects/CSharp誠實層_沒檢查要講_計劃]]] [因:新增告警閘「沒被檢查」那行曾被過濾吞掉,使用者推 C# 什麼都看不到] [test:t_honest_prepush_filter_passes_unchecked]
  WHY:選擇點新增的兩句沒看提醒(對 C# 還沒生效、只看 Kotlin 與 C#)都維持「提醒:」開頭,句子裡的語言名由選擇點語言表衍生 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 7] [因:推送前掛鉤放行時靠這個開頭把提醒轉印給人看,換開頭會被過濾吞掉;語言名寫死的話,把 C# 那一列拿掉(回退)之後還會說看 C#] [test:t_cs_choice_honest_layer]
  WHY:判綁定的測試存不存在時,C# 平台的「類別.方法」用最後一個點取方法段(容許非 ASCII 的名字);看的是平台的 profile、不是選擇點 C# 跑法的開關,所以沒寫設定檔而被預設成 csharp-xunit 的專案也適用;其他平台照各處原本的切法 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 3] [因:C# 骨架指令的篩選是包含式的,只綁方法名會撞到別的類別的同名測試而成弱證據,要讓「類別.方法」綁得上;規格閘原本整串比,這種綁定會被判懸空、守的測試變空] [代價:舊版工具把這種綁定判成懸空,退版或新舊版混用前要先改回只寫方法名] [test:t_cs_choice_method_segment]
  WHY:C# 平台的合約測試改讀結果檔判「綁的那支有沒有跑過且通過」,骨架指令同一個提交拿掉 TreatNoTestsAsError 尾巴;跑一次、讀法、比對都借選擇點那批,C# 的判定只有判定表一個入口(_bound_cs_judge) [出處:[[Projects/CSharp綁定測試讀結果檔_計劃]] 範圍 1] [因:尾巴在多測試專案的方案裡會假紅(篩選對不到的那個專案回 1);只拿尾巴不讀結果檔,遇到不理篩選照印 Passed 的新測試平台會假綠] [不選:超過上限或讀不到時退回看主控台的 Passed 行(中文語系印的不是 Passed);從顯示名字拆掉括號段再比(設計審連三輪找到會把內層測試算成外層的洞)] [代價:每次跑多帶關常駐編譯的環境變數,建置變慢;判不出的一律擋下] [test:t_bound_tests_cs_trx_evidence] [test:t_bound_tests_cs_no_reader] [test:t_bound_tests_cs_trx_over_limit]
  PITFALL:NUnit 參數化測試、泛型類別、參數化夾具在結果檔裡的名字帶括號,綁定名比不中,合約測試閘判沒證據擋下(原因碼 no-match) [出處:[[Verification/2026-12-07_CSharp結果檔落地前手驗]]] [根因:結果檔的名字原樣比對、不拿掉括號段] [修法:參數化測試改綁同一個類別裡不帶參數的測試,泛型類別或參數化夾具改綁只有方法名] [test:t_bound_tests_cs_trx_bracket_names]
  PITFALL:C# 專案把 bound_tests.parallel 設成大於 1 時,同一個平台根底下會同時開兩個篩選不同的 dotnet test、一起寫同一份建置輸出,可能因檔案鎖結束碼非 0 而判紅 [出處:[[Projects/CSharp綁定測試讀結果檔_計劃]]〈實務隱患〉併發] [根因:去重鍵含方法名,同根不同篩選各開一個程序;帶的環境變數只關節點重用與編譯器伺服器,擋不住檔案鎖] [防回歸:C# 專案的 bound_tests.parallel 維持預設(循序);工具不擋這個設定]
  WHY:自訂的 C# 測試指令把 TreatNoTestsAsError 設成 true 時,合約測試閘只提醒一行(回傳字典另開 hints 一欄,放行、紅、證不出三種狀態都帶;三個呼叫端各自印到標準輸出或併進備註),不擋、不替人改指令;舊設定的改法是從 test.run_cmd 拿掉那段尾巴 [出處:[[Projects/CSharp綁定測試讀結果檔_計劃]] 範圍 1] [因:結果檔已經判得出有沒有跑到,尾巴只剩多測試專案假紅的壞處] [不選:併進 not_run_reason(那欄講的是沒跑到的事實,只看它的呼叫端會把設定建議當成沒跑的原因);自動改寫指令] [test:t_bound_tests_cs_treat_no_tests_hint]
  WHY:C# 綁定證不出或判紅時,治理帳 unfilterable 與 red-blocked、red-advisory 那一筆的頂層多帶 lang、cs_items、cs_reasons(整行超過 4096 位元組就從 cs_items 尾端丟、記 cs_items_truncated),不新造事件類別;平台根寫相對 repo 根的路徑,根在 repo 外寫設定裡的原字串 [出處:[[Projects/CSharp綁定測試讀結果檔_計劃]] 範圍 1〈事件原因〉] [因:撤除條件要逐筆判誤擋,判讀資料要在事件當下寫進帳,事後重建不出來;絕對路徑會把本機帳號路徑寫進版控帳] [不選:另帶頂層 root 欄;直接呼叫 _gate_event_fit(它自己組事件來量,量的跟寫的不是同一行)] [test:t_bound_tests_cs_unproven_reason]
  WHY:C# 判沒證據時的說明固定「標記 結果檔:、修法、原因」這個順序;印訊息的兩個呼叫端只在有非 C# 的證不出(模組指令表與 Swift 逐支結果行造成的不算)或 C# 原因碼含 no-trx 時才印通用那句「設定檔在 test.run_cmd」(回傳字典多 cs_reason_codes、non_cs_unproven 兩欄給它們判) [出處:[[Projects/CSharp綁定測試讀結果檔_計劃]] 範圍 1] [因:修正關卡把原因截成 200 字,修法放後面會被截掉;其餘原因的修法已在說明裡,再印通用句會把人帶去改不相干的設定] [不選:原因在前、修法在後] [test:t_bound_tests_cs_unproven_reason]
  WHY:每次跑 C# 綁定各建一個結果夾(系統暫存區、專用前綴),跑完、逾時、丟例外都刪;被強殺留下的由下一次有 C# 綁定要跑時清超過一天的同前綴夾;共用同一條指令的綁定只跑一次、結果檔只讀一次 [出處:[[Projects/CSharp綁定測試讀結果檔_計劃]] 範圍 1] [因:結果夾共用會讀到別次跑的結果檔;同時兩次推送只刪超過一天的才不會互刪] [不選:另裝訊號處理或登記進別的收尾登記;沒有 C# 綁定時也清] [test:t_bound_tests_cs_result_dir_per_run]
  SEE:[[Systems/guard-kill]] [[Systems/規格閘]] [[Systems/代碼審修正關卡]] [[Systems/測試假綠形態]] [[Systems/推送排隊]]
  WHY:合約測試閘跑 C# 時帶語言表那一列六個環境變數裡的五個,不帶記憶體上限 DOTNET_GCHeapHardLimit(共用函式 _cs_trx_run 的 skip_env 參數;使用者自己環境裡設的照舊生效) [出處:代碼審 code-CSharp綁定測試讀結果檔 r1 c1;[[Projects/CSharp綁定測試讀結果檔_計劃]] 範圍 1〈跑法〉寫的也是五個] [因:約 4GB 的上限是替選擇點跑壞法設的(壞法可能讓測試一路吃記憶體);合約測試閘跑正常程式、整套跑上限 600 秒,帶它只會多一種假紅] [不選:照抄語言表六個] [test:t_bound_tests_cs_result_dir_per_run]
  PITFALL:帶 C# 明細的治理帳事件在牽連節點很多時,明細丟光整行仍超過 4096 位元組(實跑 300 條明細配 100 個節點,整行 7026) [出處:代碼審 code-CSharp綁定測試讀結果檔 r1 c3] [根因:原本只截 cs_items、沒截 nodes] [修法:整行超過而節點多於 20 個時先把 nodes 截到 20、記 cs_items_truncated,再截明細;先截節點是為了留住到期重看要抽樣的明細;2026-12-19 起依模組分組的 modules 也照同一套截(記 modules_truncated),兩種清單都沒有的事件照舊不截] [test:t_bound_tests_cs_unproven_reason]
  PITFALL:跑綁定測試那一支對結束碼非 0 一律回紅,分不出「測試失敗」與「測試指令自己沒跑起來」;合約測試閘兩種都擋所以沒差,但規格閘共用它時壞指令會被當成先紅 [出處:2026-12-08 eShopOnWeb 實跑] [根因:C# 結束碼非 0 不讀結果檔、其他格式不看有沒有支數] [修法:_run_bound_tests 加 noresult 旁路(掛在 tails 旁路字典 _BtTails 上,函式簽名不變),呼叫端帶了才填、才在結束碼非 0 時讀 C# 結果檔;判定與原因碼不變,合約測試閘不帶、行為照舊] [test:t_bound_tests_no_result_side_channel] [同族:t_run_no_result_judgement] [[Issues/測試指令跑不起來被規格閘當成紅]]
  WHY:推送前掃秘密(lumos secret-scan)排在逐 ref 迴圈裡 Room 守衛之後、回頭重讀之前,分支與 tag 同一個呼叫;離開碼 1 記一筆擋下、128 以上整支停下、其他非零(3 是工具沒裝)講一句沒檢查後放行;掛鉤一律叫它,不再讀 lumos 原文判有沒有這支指令(2026-12-20 起,[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]) [出處:[[Projects/秘密掃描與套件弱點接進推送前_計劃]] 範圍 2] [因:接在分支與 tag 分岔之後才能兩條路共用;對映照 Room 守衛那一套,沒裝工具的機器才推得出去(專案要求工具在場時由掃描自己回 1,改成擋)] [不選:塞進代碼審檢查當第七道(推 tag 那條路任何非 0 都擋)] [test:t_prepush_secret_scan_rc_mapping] [test:t_prepush_secret_scan_shares_state]
  WHY:推送前比介面契約(lumos contract-diff)排在逐 ref 迴圈裡秘密掃描之後、回頭重讀之前,分支與 tag 同一個呼叫、離開碼對映照秘密掃描那一段;CI 為了真工具的測試在裝工具的共用動作裝釘版本的 oasdiff,線上檢查不跑這道閘 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 6、9] [因:照抄秘密掃描那一段最少新東西;真工具的測試沒裝會記成跳過,全套的跳過數上限是 0,CI 不裝就紅] [不選:塞進代碼審檢查;CI 也跑這道閘(使用者對目標公司的 CI 沒有權限,計劃要人裁第 13 項)] [test:t_prepush_contract_diff_mapping] [test:t_contract_diff_ci_and_hook_wiring]
  WHY:合約測試閘、專案層程式檢查、冒煙探針呼叫 _kill_run 時傳 nowatch=False,不關 Gradle 檔案監看 [出處:[[Projects/殺傷力驗證Gradle沿用舊編譯_計劃]]] [因:這幾處跑的是沒改壞的程式,監看沿用舊編譯不會讓結果誤判;關了只讓平常的增量建置變慢] [不選:全部一律關——改到跟殺傷力驗證無關的閘的速度與行為] [test:t_kill_nowatch_only_kill_sites]
  PITFALL:改到的檔明明有筆記寫到、只是那篇沒帶合約,合約測試閘卻講「沒有任何節點引用」;2026-12-15 起拆成兩種:有正文直接寫到或確認過的家、但沒合約的是 no-contract,真的沒有引用才是 no-pins(事故與間接節點不算引用) [出處:[[Issues/波及計算不讀開頭欄位登記的檔而新開的家節點看不到]]] [根因:_bound_tests_for_diff 只看有沒有帶合約的必推項,沒合約跟沒引用落到同一個狀態] [test:t_bound_tests_no_contract_vs_no_pins]
  WHY:推送前掛鉤跑 doctor --ci --capped(一律帶,2026-12-20 起不再讀工具檔找旗標,[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]):結束碼與落帳照 --ci,每段只列前幾條加「另 N 條」;CI 照舊 --ci 全列 [出處:[[Issues/推送輸出被健檢全列洗版]]] [因:--ci 原本等於全列,一次推送 555 行裡前 430 行是健檢,被擋的原因埋在後面] [不選:讓 --ci 不再全列、CI 改帶 --verbose(消費專案的 CI 範本與每日巡檢都靠 --ci 拿完整日誌,要全部跟著改)] [test:t_doctor_ci_capped_for_prepush]
  WHY:同名測試落在多個表內的模組、指令不同時,每條指令都跑,合成一個判定取最差(紅、證不出、沒指令、綠),不設條數或整體時間上限;旁路(輸出尾巴、原因碼等)一支測試一格,填最差那一條的(2026-12-19 加的 module_runs 例外:每一項各記一筆,給合約測試閘講每個模組用哪條指令) [出處:[[Projects/多模組依模組選測試指令_計劃]]〈合約測試閘〉與設計審 r4 資源席] [因:每一條都是使用者自己列進表的模組的指令,少跑一條就是有一份沒人守] [不選:只跑其中一條;設條數上限] [代價:同名測試遍佈很多表內模組時跑很久,量隨使用者自己寫的表線性成長;設定開了同時跑時耗時相加會高於實際經過的時間] [test:t_bound_tests_module_cmd]
  WHY:模組指令表有錯、或綁定測試一半在表內模組一半在表外時,那支測試不跑、判證不出而不判紅,說明以固定標記「模組指令表:」開頭,原因旁路帶 module-cmds;表有錯只影響那個平台,一半表內一半表外只影響那一支 [出處:[[Projects/多模組依模組選測試指令_計劃]] 設計審 r2] [因:紅在規格閘代表新行為還沒做、測試如預期失敗,設定寫錯不是這個意思,判紅會讓風險低計劃靠假的紅燈過關;當成沒有設定則整道閘只提醒不擋] [不選:判紅;沿用載入設定丟例外(整道閘當成沒有設定)] [test:t_bound_tests_module_cmd]
  WHY:合約測試閘外層認模組指令表的證不出用原因旁路,而且拿到旁路之後第一步先把 module-cmds 分到另一本、從 C# 那本拿掉;這幾支用那句說明(2026-12-19 起原因最前面另加表的問題那一句,_bound_mc_unproven),不套「跑完回成功但看不到有跑過」,也不算進「有沒有其他種類的證不出」 [出處:[[Projects/多模組依模組選測試指令_計劃]] 設計審 r3] [因:C# 那本之後會被寫成治理帳上的 C# 專用欄位,不能混進別的語言;這一處既有的做法就是原因旁路,另用標記開頭比對會變成同一支函式裡兩種寫法;通用那句叫人去看 run_cmd,對設定有錯幫不上忙] [不選:外層比對說明開頭的標記] [test:t_bound_tests_module_cmd]
  WHY:過濾探針、低風險推送的延後判斷看的是每支測試實際會用的每條指令(共用查法回的),不是平台的 run_cmd;共用查法回了錯誤時一律當成照跑,交給真跑那一步判證不出 [出處:[[Projects/多模組依模組選測試指令_計劃]]〈外面四處〉] [因:模組指令沒被探到就是假綠的入口;平台指令整套跑而模組指令鎖得到單支時,照平台指令判會把跑得了的測試延後] [不選:只看平台指令] [代價:表有幾條用得到的指令,探針第一次就多探幾次,每次是一次真的 Gradle 呼叫] [test:t_bound_prechecks_module_cmd]
  WHY:同名測試在多個表內模組時合成的說明最多列五項、其餘寫「等 N 處」,超過五項時先列判定最差的 [出處:governance/review-reports/code-多模組依模組選測試指令/r1-intake.md 的 r1] [因:同名測試遍佈三百個模組時這句量到三萬多字,紅燈時又被印好幾次;被截掉的不能是讓整支判紅的那幾項] [不選:照模組資料夾順序截(紅的那一項可能被截掉)] [test:t_bound_tests_module_cmd]
  WHY:真跑綁定測試的函式用呼叫端掛在旁路物件上的共用查法快取,不為它多開參數 [出處:governance/review-reports/code-多模組依模組選測試指令/r1-intake.md 的 g2] [因:這支函式已被太複雜的規則檢查點名並列在既有告警的基準裡,新增告警閘靠函式定義那一行的字面認告警,那一行一動就被當成新告警擋下] [不選:多收一個選填的 cache 參數] [test:t_bound_prechecks_module_cmd]
  WHY:CI 全套多切幾台,目標是抽到最慢的機器也在 35 分鐘內,不追求最快 [出處:[[Issues/CI全套分片貼著45分鐘上限被取消]]] [因:CI 機器快慢差約 1.45 倍,抽到慢機器的那台要 42 到 45 分以上;先試切少一點,實測最慢 35.8 分沒到目標,再往上切之後照最慢的估約 31 分;2026-12-27 為了縮短整趟時間加到 18 台,模擬約 29 分] [不選:一台跑三份以上(2026-11-15 一台四份就逾時);再往上切(帳號 Pro 同時最多 40 台,18 台加後盾兩趟用掉 38 台,切到 20 台兩趟就互相排隊);放寬上限(只是把撞牆往後延)] [test:t_ci_yml_matrix_and_gates_shape]
  WHY:被時間上限砍掉的那一台也要留得下線索,讓人知道最後卡在哪一支 [出處:[[Issues/CI全套分片貼著45分鐘上限被取消]]] [因:2026-12-12 到 16 日好幾次被砍之後,都查不出當時卡在哪一支] [test:t_ci_yml_speed_shape]
  PITFALL:只用 Swift Testing 的測試真的跑了卻被判成沒證據(XCTest 那行固定印 Executed 0 tests) [出處:2026-12-18 IceCubesApp 複本實跑,16 支都跑了] [根因:Swift 的證據樣式只認 XCTest 的總結行] [修法:一條樣式吃兩種總結行(_RAN_EVIDENCE_SWIFT_RE);Swift Testing 那行錨行首、行首只收色碼與符號與空白、最多 12 個] [test:t_swift_ran_evidence_two_frameworks] [[Projects/iOS跑過才算跑過_計劃]]
  RULE:測試指令直接寫 xcodebuild 或 swift test 時,Swift 總結行的支數把停用、跳過、取消的也算進去,不能單獨當成綁的那支跑過的證據;要另看它自己那一行逐支結果。`swift test --parallel` 對 XCTest 連那一行都不印,只能判證不出 [不適用:走 lumos xcodebuild-test 的,它讀結果檔] [依據:外部] [since:2026-12-18] [confirmed:2026-12-26] [retire:when-gone:scripts/lumos::_swift_lines_why] [test:t_swift_bound_skipped_unproven] [[Projects/iOS綁到停用測試要擋_計劃]]
  WHY:靠專案宣告的敏感路徑升 high 的推送,合約測試照高風險那條路硬擋,不替它另開一條只提醒的路 [出處:[[Projects/人工指定高風險路徑_計劃]]〈不做〉與〈實務隱患〉] [因:這道閘只認分級結果、不看是哪個來源升的;計劃明寫不改 high 之後的編制與下游閘] [代價:清單寫太寬時,原本只提醒的紅測試全部變成擋推送]
  PITFALL:過了代碼審的功能分支推送前幾乎沒跑到相關測試,只印抽不出關鍵字 [出處:2026-12-23 重放 14 次推送,關鍵字全部是空的] [根因:帶留痕檔時判全套提早回傳、沒交出檔清單,降成子集後沒有字可用] [觸發:推送同時改到守衛檔與程式檔] [不適用:只改守衛檔或純文件,本來就沒有程式可抽] [test:t_affected_keys_survive_guard_files]
  WHY:iOS 的合約測試建議走 xcodebuild-test,閘不加結果檔參數、不讀結果檔(2026-12-26 起會另看逐支結果行):沒跑成回非 0 照舊判紅擋下、印原因 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]]〈做法〉] [因:參數化測試的部分輸入被取消、整套跑時有顯示名稱的停用測試,逐支結果行看不出來;結果檔只有轉接指令讀得到] [不選:像 C# 那樣由閘自己加結果檔參數再讀(要先列測試才知道跑哪些)] [test:t_xcodebuild_test_not_run]
  WHY:Swift 綁定測試結束碼 0 時另看逐支結果行:綁的那支有跳過、取消、已知問題,或只看得到平行跑的開跑行,判證不出;單支跑卻只看到別支也判證不出;輸出截斷過、一行都沒有、只有顯示名稱而且都通過時照舊看總結行 [出處:[[Projects/iOS綁到停用測試要擋_計劃]]] [因:總結行的支數是「開始或跳過的測試數」;同名有一支停用也擋,因為合約只寫名字] [不選:讀 swift test 的結果檔(不平行時沒有 XCTest 那份、跳過沒記號);從原始碼反查顯示名稱] [代價:用 --parallel 跑 XCTest 的專案,通過的也會被擋,要拿掉它或改用 xcodebuild-test] [test:t_swift_bound_other_test_unproven] [test:t_swift_bound_parallel_no_result] [test:t_swift_bound_pass_stays_green]
  WHY:推送前挑測試時,改到任何一個測試分檔都算改到測試總檔,讀整套原文(_suite_text)的守衛要挑進來 [出處:[[Projects/拆測試總檔_計劃]] 範圍 2] [因:拆檔後改到的檔名不再是 test_lumos,照舊判法會安靜漏掉這類守衛] [test:t_tsplit_keys_suite_part_changed]
  PITFALL:測試搬進分檔後,改測試查不到任何筆記,必看筆記與推送前合約測試一起變成 0,沒有東西紅 [出處:2026-12-25 代碼審 code-機械搬移測試總檔 r1 正確性席] [根因:筆記的 about_code 與正文只寫入口的路徑,各道檢查拿改到的檔的路徑去比] [觸發:把一支檔拆成多支、筆記還寫舊路徑] [修法:拿改到的檔去比筆記的地方,分檔都連入口一起比(_suite_home_keys、_suite_with_entry);不用比的列在測試的例外表並寫理由] [不適用:一般原始檔拆檔——那要把新檔登記進家的 about_code;測試抓到真 bug 時也不適用,那要修程式] [test:t_suite_part_homes_follow_entry]
  PITFALL:改了測試分檔、照規矩把教訓寫進測試總檔的家,提交與推送都被「每支檔有家」擋下,救法還教人把分檔逐支登記 [出處:2026-12-25 代碼審 code-機械搬移測試總檔 r3 正確性席] [根因:寫回落點拿改到的測試檔跟那篇管的檔取交集,分檔不在裡面] [觸發:測試寫在分檔、筆記只列入口] [不適用:名字相近的別的資料夾照擋] [test:t_suite_part_note_route]
  WHY:用一支總盤點測試守「每處都認得測試分檔」:主程式每支碰到筆記管哪支檔的函式,都登記碰到幾處、走分檔對應幾處,處數一變就紅、要人回來看那一處 [出處:2026-12-25 代碼審 code-機械搬移測試總檔 r3、r4] [因:連三輪各找到一處漏掉的,逐處補永遠差一處;第一版只比文字、例外整支放行,平常寫法就繞得過,才改成看語法樹加記處數] [不選:把分檔逐支登記進筆記(一百多支,新開的又會漏);例外整支放行(同一支後來多一處比對看不到)] [代價:改到這些函式要順手更新處數;欄位名是拼出來的、包成還沒列名的函式再比的、同一支裡一加一減剛好抵銷的看不到] [test:t_suite_part_lookup_inventory]
  PITFALL:主線多一支測試分檔,別條分支什麼都沒改,做完的回頭重讀紀錄也作廢 [出處:2026-12-25 代碼審 code-機械搬移測試總檔 r2 邊界席、資源席] [根因:家列了測試入口時把樹裡全部分檔都寫進對照指紋,沒改的也佔一行] [觸發:用一份會隨別人新增檔案而變的清單算指紋] [修法:指紋只留這條分支改過的分檔(_note_reread_fp_walk_keys)] [不適用:退回看頂端內容的舊算法時,本來就跟著主線變] [test:t_reread_fp_suite_parts_only_own_changes]
  WHY:每篇筆記提到哪些檔,同一次執行只掃一次 [出處:2026-12-25 搬移那次推送前的波及計算] [因:原本改幾支檔就把全部筆記掃幾遍,改 143 支超過 15 分鐘還沒算完;連同計分時的查詢詞改用集合查,改 8 支從 49 秒降到 14 秒,輸出一字不差] [不選:只對這次搬移放寬時限] [test:t_impact_reverse_lookup_scans_notes_once] [test:t_rank_score_many_query_words]
  PITFALL:長輸出截斷時留下的行共用名額,綁的那支的跳過行被別種行擠掉、照樣判綠 [出處:2026-12-26 設計審] [根因:中段只留前 20 行,XCTest 每個類別都印一行總結] [觸發:類別超過 20 個、輸出超過 256KB] [不適用:只留一種行的呼叫端] [修法:_kill_cap 收一組樣式、各有名額,第二條只收這條指令綁的那幾支] [test:t_swift_bound_truncated_output]
  WHY:線上的後盾工作多一步秘密掃描(--ci),合併請求與推主線都跑,推標籤不跑;範圍用同一個工作前面算好的那一段,不另算;工具用跑測試那個共用安裝動作裝 [出處:[[Projects/Lumos自己打開秘密掃描_計劃]] 範圍 8] [因:用跳過掛鉤的方式推、或機器沒裝掛鉤時,原本沒有第二道;內容這時已經公開,擋的是進主線] [不選:另開一個工作(總結檢查的名單要跟著改)] [代價:後盾工作多裝一次工具,約 12 秒] [test:t_ci_secret_scan_wired]
  PITFALL:測試還在跑時改寫主程式檔,子程序會讀到寫一半的空檔、沒輸出就回 0,看起來像閘漏放行 [出處:2026-12-26 秘密掃描切片測試] [根因:直接覆寫不是原子動作,空的 Python 檔執行起來就是成功] [觸發:背景跑子集時同一個工作樹又改 scripts/lumos] [不適用:單獨重跑照樣紅——那是測試抓到真 bug] [修法:等測試跑完再改,或寫暫存檔再 replace] [repro:邊跑 -k secret_scan 邊覆寫主程式]
  WHY:開跑前先領名額,回報與記帳的 secs 扣掉排隊秒數 [出處:[[Projects/本機測試共用名額_計劃]]] [因:secs 拿來判要不要縮小範圍,排隊混進去會誤判成測試變慢] [test:t_slots_wait_not_in_recorded_secs]
  WHY:排隊中專案被改了就不跑、判證不出並叫人重跑 [出處:[[Projects/本機測試共用名額_計劃]]] [因:要跑哪些是排隊前從筆記與設定算的,照舊的跑完說綠會漏掉新綁的] [不選:領到之後重新算一次——呼叫端拿著舊範圍,兩邊會對不上] [test:t_slots_changed_while_waiting]
  WHY:「排隊中被改了、請重跑」那一句,手動指令、推送前、規格閘都原樣印,不給跳過指令、不記漏網 [出處:代碼審 code-本機測試共用名額 r4] [因:一支都沒跑,重跑就好;套「跑完回成功卻證不出」的說明會叫人去查測試指令] [test:t_slots_changed_reason_shown]
  WHY:推送前找不到 3.14 而擋下時明說「跳過推送不會留下紀錄」 [出處:[[Projects/跳過說實話_計劃]]] [因:推送被跳過後沒有適合拿來記的掛鉤,參照異動掛鉤分不出有沒有跳過;原本印的「會記」是假話] [test:t_prepush_no_py314_says_not_recorded]
  WHY:規格閘沒跑完(離開碼不是 0、1)或專案沒有圖譜時,推送前掛鉤改問 code-loop check --choice-only,同一支判定答該不該擋;連問都問不成才看檔名,有 Kotlin、C#、Swift 的檔就擋;掛鉤介面版本 2 加到 3 [出處:[[Projects/選擇點沒查成就不放行_計劃]] 〈沒查成就擋〉] [因:原本這兩條路直接放行,選擇點那一道等於沒跑] [不選:掛鉤自己判宣告與略過(兩份判定會走鐘)] [代價:還沒合主線的工作樹會先被握手擋下,合主線就好] [test:t_prepush_choice_not_run_blocks] [test:t_prepush_hook_api_flags_pinned]
  WHY:推送時 LUMOS_TEST_TIMEOUT 設成比 180 秒寬(含 0 不限時)會講一句,並在進版控的治理帳記一筆 env-setting/loosened;縮短只講不記 [出處:[[Projects/檢查變鬆要講出來_計劃]]] [因:不限時會讓跑太久的測試從紅變綠,帳上卻看不出來;縮短只會更容易紅,不是變鬆] [不選:正式推送不採用(有專案的測試本來就要超過 180 秒)] [不選:記成 skipped-env(它沒有略過任何檢查)] [test:t_test_timeout_override_visible]
  WHY:起點檢查的離開碼 4 是刻意沒跑(只改文件),掛鉤記進彙總的「這次沒檢查」,不加新狀態 [出處:[[Projects/假告警多的規則改提示與純文件少跑_計劃]] 2026-12-31 設計審第 1 輪] [因:加狀態要同時改掛鉤、排序、總表三處;記成通過會讓下一次拿它當上次通過] [test:t_dc_not_run_is_not_pass]
  WHY:gates 另有一步帶開關,用真的 Gradle 跑 Kotlin 新專案的鎖定設定 [出處:2026-12-31 Android 新專案代碼審第 4 輪] [因:只比對字串的測試,把記號搬到錯的地方照樣綠] [不選:另外釘 Gradle 版本下載——用雲端機器自帶的,不用連網抓套件] [代價:雲端機器換掉 Gradle 時這一步會紅] [test:t_newproj_locking_real_gradle]
verified_by:
  - "[[Verification/2026-09-09_接入靜默失效七項落地]]"
  - "[[Verification/2026-09-11_多平台缺指令逐平台處理]]"
  - "[[Verification/2026-10-15_order-web實地跑vitest合約測試]]"
  - "[[Verification/多模組依模組選測試指令實驗專案實跑]]"
  - "[[Verification/2026-12-18_iOS補棧在真實App重驗]]"
  - "[[Verification/2026-12-24_iOS測試照名字對到完整名稱實跑]]"
  - "[[Verification/合併請求查審查留痕重放與重演_2026-12-26]]"
  - "[[Verification/檢查變鬆要講出來_甲_2026-12-30]]"
about_code:
  - .github/workflows/ci.yml
  - scripts/hooks/pre-push
  - scripts/lumos
  - .github/actions/test-tools/action.yml
  - governance/eval/pr-gate-replay/replay.py
decisions:
  - content: C# 骨架測試指令拿掉 `-- RunConfiguration.TreatNoTestsAsError=true` 尾巴,合約測試閘改讀結果檔判綁的那支有沒有跑過且通過(翻 2026-09-09「尾巴不能省」)
    id: d1
    context: "2026-09-09 的做法靠尾巴讓篩選對不到測試時回非零,當時只驗過單一測試專案;多測試專案的方案帶尾巴時,篩選對不到的那個專案回 1,綁的那支通過也判紅。原本的否決只在程式註解與一行舊 KEY,沒有決策紀錄"
    why_chosen: 它要擋的事(對不到測試不能算綠)不變,改由結果檔擋:結果檔裡沒有綁的那支就判沒證據。只拿尾巴不讀結果檔會在新測試平台假綠,所以兩件事同一個提交。依據與數字見 Projects/CSharp綁定測試讀結果檔_計劃〈舊否決比對〉(當初實測多專案假紅的原始資料夾已不在,那份計劃標了不可重驗)
    decided: 2026-12-07
    valid: true
---
# bound-tests-gate

# bound-tests-gate

> 白話:改到相依功能,以前工具只會「點名」那些功能綁的測試,跑不跑靠自律。現在 pre-push 每次呼叫的 `code-loop check` 會把被點名的測試當場跑完:紅的、綁了不存在測試的、名字不合法的,一律擋推送。

本機的掛接點在 `scripts/hooks/pre-push`(推送前呼叫 `code-loop check`,tag 推送另走 `bound-tests --advisory`);CI 那一側在 `.github/workflows/ci.yml`,全套與後盾閘分成平行的工作跑。

## 怎麼跑

★2026-09-07 起有兩條路★([[Projects/合約測試閘什麼時候跑_計劃]],人裁):
- **高風險推送**:照舊藏在 `code-loop check` 裡,紅了**擋**。
- **低風險推送**:pre-push 同一次 `code-loop check` 帶 `--bound-tests-advisory`(2026-09-09 表態閘起;之前是另外呼叫 `lumos bound-tests --advisory`,現在只有 tag 推送還走那條),紅了**印出來、記帳,但不擋**。
  不選「低風險也擋」的理由:擋下去最可能的結果不是人去修測試,是人改走 `--no-verify`
  ——而 pre-push 自己在別的地方就把那條當第三選項在教,那條零留痕。

2026-12-19 起多一種會走高風險那條路的情形([[Projects/人工指定高風險路徑_計劃]]):專案宣告了敏感路徑,這次推送改到清單裡的檔、或改到清單檔本身,分級升 high,這道閘就從只提醒變成紅了擋。這道閘只認分級結果、不看是哪個來源升的,所以沒有替它另開一條路。對專案的代價:清單寫太寬時,整個專案每次推送都是 high,原本只提醒的紅測試全部變成擋推送;分級怎麼判見 [[Systems/pitfalls-code-loop]]。

★而且波及計算一次推送只算一次★:pre-push 算一份寫進暫存檔給這道閘(`bound-tests --from-json`)讀。
以前同步點名(`impact --sync-only --from-json`)也讀這一份;2026-09-11 起推送前的點名改由 [[Systems/每支檔有家]] 照家算,不再讀它。
算不出來時這道閘記 `range-unavailable` 放行,不拖垮別的檢查。

1. `impact --diff <range>` 取固定席(合約/事故/直接相依)裡帶合約的節點。
   ★新分支首推★:起點是空樹時改用主線 tip(`_mainline_ref`),不是放棄計算、也不是跑滿全部;
   連主線都問不到才記 `range-unavailable`。
2. 每個節點的 ★INVARIANT★ 行 `[test:…]` 用 `resolve_test_refs` 解平台前綴,再用 Check T 同一套平台真測試索引判存在(real/dangling/fake)。
3. real 的逐支用設定檔宣告的指令真跑(`_kill_run`,同 kill,但傳 `nowatch=False`:合約測試閘跑的是沒改壞的程式,不關 Gradle 檔案監看,見 [[Systems/guard-kill]])。用哪條指令問依模組選測試指令的共用查法:平台沒寫模組指令表時就是平台的 run_cmd;有表時照測試檔所在的模組換成表裡那條,同名測試在幾個表內的模組就有幾條(見本篇〈模組指令表在這道閘的行為〉與 [[Systems/test-profile-multiplatform]])。去重鍵=平台根加完整指令。超時:單支 `LUMOS_TEST_TIMEOUT`(預設 180s,同測試 runner),整套(run_cmd 無 {method})600s。(2026-10-13 補:設了 `bound_tests.parallel` 就同時跑,工具鏈本體另受領到幾個名額限制,見本篇〈同時跑幾支與 secs 的意思〉)
4. 任一紅 → check 回 BLOCKED(rc1),訊息列合約、測試、尾段輸出,並給 `--skip-bound-tests --note` 範本。

## 帳的類別(2026-09-07 拆細,不擋的都寫帳讓零觸發看得見)

`green` / `red-advisory`(低風險,只提醒) / `red-blocked`(高風險,擋) /
`skipped-flag`(人給了理由) / `skipped-env`(CI 環境變數) /
`no-config`(沒 run_cmd) / `no-vault`(找不到知識庫) / `no-pins`(沒有節點引用改到的檔) / `no-contract`(有節點引用、但都沒帶合約;2026-12-15 從 no-pins 拆出) / `no-bound`(固定席沒綁測試) /
`range-unavailable`(範圍算不出,含首推連主線都問不到) /
`whole-suite-deferred`(測試指令不可過濾、而且這次是低風險 → 不跑)。

★為什麼要拆這麼細★:紅了擋跟紅了只提醒,後果完全不同;人給理由跳過跟 CI 常態跳過,
意義也完全不同。混成同一個 kind 就回答不了人裁時掛的那條回頭條件(「只提醒到底夠不夠」)。
★耗時也拆成兩個獨立欄位★(`secs` 跑測試、`calc_secs` 算波及)(2026-10-13 補:secs 自此是牆上時間並帶 `secs_kind: wall`,沒帶的舊帳是逐項相加):
以前塞在自由文字的備註裡,回頭條件量不到。

`gov --stats` 看 bound-tests 那列就知道這道閘在這個專案有沒有真的開。

## 設計迴圈紀錄
`bound-tests-gate-c` r1 四席(通才/正確性邊界/可執行性成本/架構對齊)20 條:19 折 1 放行(hermetic:run_cmd 是專案自宣告指令,與 CI 同信任邊界)。我自己記帳走歪兩次(處置帳一輪只能一筆;每席都要留痕)才過閘,編號 -b/-c 是這樣來的。

## 回頭看條件
- 30 天後 `gov --stats` 若 bound-tests 只有 no-config/no-pins/no-contract、零 green/red → 入口 hook 加「本專案沒設 run_cmd,合約測試閘沒開」提醒;再 30 天仍零 → 列入只退場不痛的機制檢討。
- 三次 check 超過 3 分鐘 → 加只跑 direct 相依的縮圈選項。(2026-10-13 補:只算帶 `secs_kind: wall` 的帳;本 repo 打開同時跑後實測約 1 分鐘)
- gov --stats 出現 red 且原因是外部資源 → 加單支白名單跳過。

REVISIT:2027-03-31 Swift 逐支結果行還看不到三種:參數化測試有輸入被取消(平行的 Xcode 以外)、整套跑時有顯示名稱的停用測試、單支跑時只連到有顯示名稱的別支。查 swift test 能不能寫出帶跳過與取消的結果檔,能就改讀它

REVISIT:2027-03-25 查有沒有再出現一次改一百支以上測試分檔的推送(2026-12-25 搬移那次的波及計算約五分鐘,時間多花在每問一支檔就把候選筆記重新切詞);有就把每篇切好的詞記下來只切一次

## 鏡頭側呈現(2026-09-03 v1.1)

`lumos dispatch-lens` 對每條 ★INVARIANT★ 合約行用同一個 `_classify_one` 標「綁定測試:有/懸空/偽證據」或「★裸合約★」,並在段尾固定寫「有=方法存在,不代表跑過或有殺傷力(閘只看 rc)」。鏡頭是參考、本閘是判決:鏡頭讀 base 版合約行、閘讀工作樹版節點,分支改了合約行時兩邊可能不同。單源 [[Projects/派工鏡頭注入_計劃]] v1.1 節。

## 推送前掛鉤的回頭重讀那一段(2026-10-01 接上,2026-10-09 轉擋)

drift check 那段之後(2026-10-28 起中間隔一道 Room 守衛,見 [[Systems/room-guard]];2026-12-09 起再多一道秘密掃描,見 [[Systems/secret-scan]];2026-12-12 起秘密掃描之後再多一道介面契約差異閘,見 [[Systems/contract-diff]];2026-12-27 起再多一道資料庫升級,見 [[Systems/ef-guard]];2026-12-31 起再多套件漏洞與 C# 起點檢查兩道,見 [[Systems/套件漏洞閘]]、[[Systems/CSharp起點檢查閘]])、test-layers 之前,多一段 `note-audit reread-check`(回頭重讀守檔筆記,[[Projects/守檔筆記對照改動_計劃]]〈做法〉4;判定歸 [[Systems/筆記內容審]],呼叫那段歸 [[Systems/存量漂移守衛]])。2026-10-01 接上時只提醒:工具恆回 0,掛鉤只在 130(Ctrl-C)停、其他非零照推。2026-10-09 起([[Projects/舊句兩道轉擋_計劃]]〈掛鉤與 CI〉)掛鉤那段帶 `--gate`,改成跟上面「rc1 擋、其他非零放行」的幾道同一種形狀:回 1 擋下並印通用逃生段(2026-10-14 起擋下改成記下、跑完其他閘才在全套之前統一擋),128 以上原樣交給 pp_stop_if_signaled(刻意推翻「只有 130 停」——這道會擋人之後,被外部砍掉也不該當作放行),其他非零(工具錯誤、逾時)講一句放行;標準錯誤不再丟。要接 pp_stop_if_signaled 的呼叫 2026-10-14 起列在掛鉤的「中斷就停」註解區塊,守衛照清單逐支驗被殺掉會停(原本那支數行數的測試併進去了,見下面〈推送前一次列出全部擋下原因〉)。★CI 那步不帶 `--gate`、照舊 continue-on-error 並吞掉回傳碼★,跟上面「CI 是最後一道後盾、工具出錯寧可紅」的慣例刻意不同:合併後主線 CI 用整個 PR 的累計範圍重算,候選與指紋跟作者本機看到的不同,擋在 CI 會誤擋;代價是 `--no-verify` 跳過本機掛鉤時這一道沒有兜底(人裁接受)。

## 同時跑幾支與 secs 的意思(2026-10-13)

WHY:`.lumos/config.json` 的 `bound_tests.parallel`(2–16 的整數)打開後,`_run_bound_tests` 先照原順序收集去重後要跑的指令,再用自建的 daemon 工作執行緒同時跑、最後照原順序組結果;一支出錯或被中斷就不再派新的,同批已開跑的子程序整個程序群組收掉;沒寫或不合法一律循序。本 repo 設 4,那是上限:工具鏈本體領到幾個名額就最多同時跑幾支,見 [[Systems/推送排隊]] [出處:[[Projects/合約測試閘並行執行_計劃]]] [因:同一批 51 支循序 176.5 秒、同時 4 支約 56 秒,時間花在循序本身] [不選:預設就同時跑——消費專案的測試工具可能互搶建置目錄;縮小綁定範圍或因後面跑全套而跳過這道閘——改的是該守什麼或判定語意;ThreadPoolExecutor——工作者不是 daemon,程式結束與 Ctrl-C 都要等已開跑的測試跑完,map 依提交順序取結果讓排在後面的例外晚浮上來;主流程只 join 第一條執行緒——它先收工後變滿速空轉] [test:t_bound_tests_parallel_matches_sequential] [test:t_bound_tests_parallel_config_values]
PITFALL:閘回報與記帳的 secs 原本是每個綁定項目秒數相加,同一支被幾篇綁就加幾次,同時跑時又被重疊放大 [出處:2026-10-13 實測同時跑 CLI 報 215 秒、實際約 60 秒] [根因:sum(每項秒數) 不是牆上時間] [修法:改量跑測試那段的牆上時間,記帳多帶 secs_kind=wall;沒帶這欄的舊帳 secs 是相加值,不跟之後比] [test:t_bound_tests_secs_is_wall_time]
PITFALL:測同時跑被中斷的測試,在推送前掛鉤裡永遠收不到中斷、8 支照跑完 [出處:2026-10-13 推送閘實測紅] [根因:掛鉤在背景開測試分片,非互動 shell 的背景程序繼承「忽略 SIGINT」,Python 看到已忽略就不裝 KeyboardInterrupt] [修法:送中斷的子程序開頭先把 SIGINT 裝回預設處理] [test:t_bound_tests_parallel_interrupt_stops_dispatch]
WHY:同時跑時子程序一律經由 `_BtProcs.launch` 開:開之前看收尾標記、數一支「正在開」,收尾立標記後等正在開的都開完(最多 30 秒;期限在第一次收尾時定下,中途再按 Ctrl-C 重叫收尾也沿用同一個期限,不會越按越久)再整組收掉;收尾中途再按 Ctrl-C 也收完再走 [出處:2026-10-13 高風險代碼審第三輪併發席,[[Issues/合約測試閘並行收尾小問題]]] [因:舊版開完才登記、收尾最多等 2 秒,開程序卡更久或收尾中再按一次 Ctrl-C 都會在程式結束後留下孤兒] [不選:開程序與登記整段包在同一把鎖——同時跑的開頭會退化成一支一支開] [test:t_bound_tests_parallel_slow_spawn_reaped] [test:t_bound_tests_parallel_interrupt_reaps] [test:t_bound_tests_reap_deadline_not_reset]

## 合併請求那趟也查後盾(2026-12-26)

白話:以前高風險改動有沒有審查紀錄,線上要等合進主線之後才查,紅的時候改動已經在主線上。現在合併請求那趟就先查。做法是把 GitHub 替合併請求產生的那個合併提交,當成「已經合進主線」的樣子,用推主線那趟同一套參數去查,所以合併前後的結論一致。設計與被否決的做法在 [[Projects/合併前查審查留痕_計劃]]。

- **範圍只在一處算**:`lumos ci-range` 先核對取出的提交是不是這個合併請求的合併提交,再印三個值給後面的後盾用。核對不過就紅,不退回去查別的範圍。流程檔的殼層不自己算。
- **線上判不出就紅**:審查留痕那一步帶嚴格旗標;本機掛鉤不帶,判不出照舊放行並記帳。兩邊刻意不同,線上是最後一道。
- **略過審查留痕的環境變數在線上沒有用**:線上同時設了「合約測試不重跑」,兩個略過不疊加。
- **這道擋不住的**:檢查綠了之後別的合併請求先進主線,GitHub 不會自己重跑,合進去主線仍可能紅。要堵住得開主線保護的「合併前必須跟上主線」,那是使用者的決定。
- 重放腳本 `governance/eval/pr-gate-replay/replay.py`:拿已經合併的合併請求照同一種形狀重跑,用來量誤擋與花的時間。

## 推送前一次列出全部擋下原因(2026-10-14)

白話:推送被擋時,原本一次只看得到第一個原因,修好重推(每次掛鉤要跑幾分鐘)才看到下一個;現在全套測試之前那幾道便宜的閘全部跑完,一次列出全部原因,有任何一道擋下就在全套之前結束。

WHY:全套測試之前的 16 道閘(裁判簽名、簽名檔沒提交、圖譜健檢、每支檔有家、筆記形狀、雙向門放行、代碼審判定、存量漂移、Room 守衛(2026-10-28 起)、秘密掃描(2026-12-09 起)、介面契約差異閘(2026-12-12 起)、資料庫升級(2026-12-27 起)、套件漏洞與 C# 起點檢查(2026-12-30 起)、證據大小上限(2026-12-26 起)、回頭重讀)擋下時不再立刻結束,改成記下、照原樣印那一道的說明、繼續下一道;跑到建測試 log 暫存檔之前有任何一筆,就叫 `lumos push-summary` 印「這次推送共有 N 筆擋下(M 道閘)」逐筆一行、記一筆 `prepush-summary` 治理帳,然後一律 exit 1,自主迴圈與全套都不跑。同一道被多個 ref 擋各記一筆,ref 欄在非刪除的推送行多於一行時才印 [出處:[[Projects/推送前一次列出全部擋下原因_計劃]]] [因:2026-10-13、10-14 兩批推送被依序擋了四次與兩次,每次修完重推才看到下一道] [不選:維持遇錯就停——那是 2026-09-06 全 repo 審視 #12 只調順序時的裁定,沒評估過一次列出;pre-commit 的幾道一起改——那幾道合計幾秒,重提交的代價不是要解的痛] [test:t_prepush_collects_all_blocks] [test:t_prepush_each_gate_blocks_alone] [test:t_prepush_multi_ref_blocks]

WHY:[status:superseded] [被取代:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]] 擋不擋只看記憶體裡的兩個純量(`_PP_BLOCKED`、`_PP_NBLK`),記一筆時先設它們、才追加暫存檔;彙總照 `--count` 算筆數,暫存檔讀不到或少幾行時講明有幾筆沒寫進去。`push-summary` 回非零或不存在(舊版 lumos)時掛鉤自己印簡版彙總,照樣 exit 1 [出處:[[Projects/推送前一次列出全部擋下原因_計劃]] 第二輪設計審] [因:暫存檔寫不進去(磁碟滿、暫存目錄被刪)或觀測那支壞掉,都不能把擋下變成放行;bash 3.2 搭 set -u 展開空陣列會出錯,所以不用陣列]

WHY:`push-summary` 讀暫存檔只照換行字元切,不用 `splitlines`;找 repo 根跟 `push-range` 同一支 `_note_audit_root`(沒帶 `--repo` 又不在 git 專案裡就回 2)。掛鉤寫暫存檔(含雙向門放行那份留底檔)失敗時,錯誤訊息整組丟掉 [出處:第一輪代碼審邊界席、架構對齊席] [因:`splitlines` 也會在 U+2028、U+2029、U+0085 這類字元斷行,而 git 允許 ref 名帶它們(git 2.39.2 的 `git check-ref-format` 實測可過;跳頁與 0x1c–0x1e 是控制字元,會被拒,推不出來),那一筆會被切成兩段丟掉,跟掛鉤照換行寫的擋下檔對不上;`2>/dev/null` 寫在 `>>` 後面時,bash 先開檔,開檔失敗的訊息在導走之前就印出來了,所以掛鉤裡寫進檔案又丟掉 stderr 的重導向一律包成一組] [test:t_push_summary_anchor_note_and_separators] [test:t_push_summary_repo_root_like_push_range] [test:t_prepush_block_survives_lost_record] [test:t_prepush_touched_file_write_fails_quietly]

WHY:[status:superseded] [被取代:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]] 代碼審判定那一道,掛鉤在逐 ref 迴圈之前讀一次 `scripts/lumos` 的原始碼,看有沒有 `"--keep-going"` 字樣。有就帶上這個旗標,讀它最後印的 `LUMOS-BLOCKS:` 行,每個種類記一筆;有多行時只取最後一行。原因用掛鉤寫死的對照表,查不到用通用句。沒有那個字樣就不帶旗標,照舊只看回傳碼。不論那一行在不在、解析出幾筆,回 1 時至少記一筆,那一行也不印給人看 [出處:[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉5、6;第一輪代碼審架構對齊席] [因:掛鉤與 scripts/lumos 分開複製到消費專案,core.hooksPath 又讓好幾個工作樹共用一份掛鉤,版本一定會錯開;舊版不認得旗標回 2,而 2 在掛鉤裡是放行] [不選:執行 `code-loop check --help` 看輸出——同一支掛鉤探 `--shard`、`--suite`、`--graph` 都是讀檔找字樣,而且註解寫明不執行對方,多一種做法還要多一條中斷條目;掛鉤改讀 `--json`——要呼叫兩次或另外組文字,逃逸自動記帳又靠文字裡的兩句擋下句]

WHY:[status:superseded] [被取代:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]] 每種擋下的一句話原因只存在掛鉤 `pp_cl_reason` 那一份;它的種類要跟 `scripts/lumos` 判定會產生的 `reason_kind` 一樣多、一樣名(雙向),而產生 `reason_kind` 的地方一律寫字面字串 [出處:第一輪代碼審架構對齊席、邊界席;第二輪代碼審通才席、架構對齊席、合約席] [因:掛鉤要能配舊版 lumos 跑,不能向 lumos 要這份表;新加一種擋下卻沒補掛鉤的表,彙總會退成通用句;種類若經變數產生,守衛從原始碼抽不到、會照綠] [不選:`scripts/lumos` 也存一份句子表、`--json` 的 blocks 每筆帶 `summary`——第一輪折入時加的,沒有任何程式讀,只為了給漂移測試一個比對對象,第二輪拿掉] [test-gone:t_prepush_cl_reason_table_matches_lumos]

WHY:同一個 ref 的代碼審判定同時印出「受波及合約的測試沒過」與「tier=high 且…缺留痕」兩句時,逃逸自動記帳只記一筆,而且是合約測試紅那一筆 [出處:第一輪代碼審通才席] [因:原本遇錯就停時只會印第一句;收集模式兩句都印,兩筆都記的話,修好測試重推時缺留痕那筆又記一次,`push-gate-unreviewed` 的筆數會比實際抓到的漏多] [test:t_prepush_escape_records_once]

WHY:[status:superseded] [被取代:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]] 裁判簽名也改成收集:它管的是測試檔與掛鉤,不管 `scripts/lumos`;被改的若是掛鉤本身,它這一刻已經在跑,提早結束換不到可信度。這次推送反正已經因它被擋,不會變成放行;彙總裡有它時最前面多一行講明代碼審與雙向門放行這次跑的測試用的是沒簽名的測試檔;`push-summary` 印的與掛鉤簡版彙總印的都有這一行 [出處:[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉1] [因:兩道會在全套之前跑 scripts/test_lumos.py 裡的測試,它們的綠燈這次不算數] [test-gone:t_prepush_plain_summary_anchor_note]

WHY:擋不擋只看記憶體裡的兩個純量(`_PP_BLOCKED`、`_PP_NBLK`),`pp_record_block` 先設它們、才追加暫存檔;沒擋與這次沒檢查由 `pp_record_gate` 只寫檔、不動純量。`push-summary` 回非零(128 以上除外,那是被中斷,掛鉤以那個碼停下)時掛鉤只印一行「推送彙總沒印出來(lumos push-summary 回 N)」,有擋下照樣 exit 1、沒擋下照常往下跑;沒有簡版彙總 [出處:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]〈範圍〉1、6;[[Projects/推送前一次列出全部擋下原因_計劃]] 第二輪設計審] [因:暫存檔寫不進去或觀測那支壞掉,都不能把擋下變成放行;bash 3.2 搭 set -u 展開空陣列會出錯,所以不用陣列;簡版彙總只為配舊版 lumos 而存在] [不選:保留簡版彙總——它是第二份句子與彙總,兩份會漂] [test:t_prepush_block_survives_lost_record] [test:t_prepush_summary_records_event] [test:t_prepush_summary_failure_one_line]

WHY:擋下檔每行四欄(狀態、閘名、ref、一句),狀態只有 blocked、passed、skipped;16 道閘每道都記一筆結果,沒跑的也記 skipped(沒有知識庫(規格閘例外:選擇點那一道單獨問,該擋就記 blocked)、範圍是空的、沒有簽名檔、算不出空樹、只推刪除時 ref 寫 -)。`push-summary` 筆數、閘數、遺失筆數與帳的閘名清單只算 blocked(帳另有 `skipped` 欄放這次沒檢查的閘名),另列「其他閘」:沒擋、這次沒檢查(附那一句)、沒留下結果,同一道多個 ref 取最重;沒擋下時印一行「全套測試之前 K 道閘沒有擋下(…)」(有檢查這次沒跑時再多一行講幾道)、在本機帳記一筆彙總(兩種彙總都帶每道閘的結果,給 [[Systems/專案檢查總表]] 看後來有沒有沒過;一行四欄都沒有時改講沒有閘留下結果;只推刪除又沒擋下時掛鉤不叫它);三欄的舊擋下檔當 blocked 照收,整份都沒有四欄時不印「其他閘」。閘名與中文名的對照只在 lumos 的 `_PUSH_GATES` [出處:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]〈範圍〉1–3] [因:原本只列擋下的,靜默放行的四道(每支檔有家、筆記形狀、規格閘、代碼審判定)看不出這次到底有沒有檢查] [不選:掛鉤自己存一份中文名——又是第二份表] [test:t_prepush_summary_lists_every_gate] [test:t_prepush_summary_no_block_one_line] [test:t_push_gates_table_matches_hook] [test:t_push_summary_anchor_note_and_separators] [test:t_push_summary_repo_root_like_push_range]

WHY:掛鉤判「有沒有知識庫」(圖譜健檢與規格閘都靠它;沒有就不叫、記這次沒檢查(沒有知識庫);規格閘那一處另外單獨問選擇點那一道)跟 lumos 的 `_vault_in` 同一套:`docs/*-knowledge`、`docs/knowledge`、根目錄本身是知識庫(有 `MOC/` 加 `Verification/` 或 `Systems/`);掛鉤自己寫一份、不為了共用多開一次 python [出處:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]〈範圍〉1、2026-12-21 代碼審 r1] [因:原本只認 docs 底下兩種,根目錄型知識庫的專案兩道整個被跳過] [不選:叫 lumos 問有沒有知識庫——每次推送多啟動一次 python,約 1.2 秒] [test:t_prepush_standalone_vault_runs_gates]

WHY:代碼審判定一律帶 `--keep-going`(`--push-old` 在遠端舊值存在時帶),讀最後一行 `LUMOS-BLOCKS:` 每個種類記一筆,擋下檔那一句寫種類本身;擋下句子只在 lumos 的 `_CL_KIND_SAY`,`push-summary` 查它翻成句子,查不到用「代碼審判定擋下(細節在上面)」。它的種類要跟判定會產生的 `reason_kind` 一樣多、一樣名(雙向),產生 `reason_kind` 的地方一律寫字面字串 [出處:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]〈範圍〉3、4] [因:掛鉤不再配舊版 lumos,句子沒有理由留在掛鉤;兩份表會漂] [不選:掛鉤留 `pp_cl_reason`——拆的就是這份] [test:t_cl_kind_say_covers_reason_kinds] [test:t_push_summary_cl_kind_sentence] [test:t_prepush_block_kinds_each_recorded]

WHY:推送一開始(找到 Python 3.14 之後、裁判簽名之前)叫一次 `lumos hook-api`,第一行要是 `LUMOS-HOOK-API: <整數>` 且不小於掛鉤的 `_PP_HOOK_API_MIN`(數字看掛鉤);回 2、或格式不對、或版本太小 → 印「版本對不上」兩行(合上最新主線或 lumos update)後整次擋下;其他非零講「lumos 跑不起來」也擋;128 以上照中斷停下。掛鉤不再讀 lumos 原文找旗標字樣,一律帶新旗標;測試執行器的 `--shard`、`--suite`、`--graph` 三個探針照留 [出處:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]〈範圍〉4、5] [因:舊 lumos 對不認得的旗標回 2,而各閘把 2 當成這次沒檢查、放行,探針一漏就靜默少檢查] [不選:逐道判參數錯——要比錯誤字樣,散在十幾處] [test:t_prepush_hook_api_mismatch_blocks] [test:t_prepush_no_lumos_probes] [test:t_prepush_mixed_versions] [test:t_prepush_hook_api_flags_pinned]

RULE:掛鉤要求 lumos 多認得什麼(新旗標、新子指令、擋下檔新欄位)時,同一個提交把 `hook-api` 印的值與掛鉤的 `_PP_HOOK_API_MIN` 一起加一;擋下檔新欄位不在掛鉤旗標的指紋裡,要人記得 [依據:相容] [since:2026-12-20] [confirmed:2026-12-20] [retire:when-gone:scripts/hooks/pre-push::_PP_HOOK_API_MIN] [test:t_prepush_hook_api_flags_pinned] [test:t_prepush_hook_api_mismatch_blocks]

WHY:裁判簽名也改成收集:它管的是測試檔、掛鉤與它們自動跑的腳本,加上線上檢查總結的判定腳本(清單是 `ANCHOR_FILES`,一檔一份簽章時再加全部測試分檔),不管 `scripts/lumos`;被改的若是掛鉤本身,它這一刻已經在跑,提早結束換不到可信度。彙總裡 anchor 那道是 blocked 時最前面多一行講明代碼審與雙向門放行這次跑的測試用的是沒簽名的測試檔(沒擋的 anchor 不印) [出處:[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉1;[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]〈範圍〉3] [因:兩道會在全套之前跑 scripts/test_lumos.py 裡的測試,它們的綠燈這次不算數] [test:t_prepush_each_gate_blocks_alone] [test:t_push_summary_anchor_note_and_separators]

WHY:中斷一律結束:清單上的每一支呼叫被訊號殺掉(128 以上)就以那個回傳碼停下;陷阱拆開,EXIT 只收拾,INT/TERM/HUP 先收掉自己的背景工作再以 130/143/129 結束 [出處:[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉2] [因:原本 EXIT、INT、TERM 共用一支陷阱、裡面不結束,掛鉤自己被中斷時刪掉暫存目錄後照樣往下跑(/bin/bash 3.2.57 實測),收集模式會更常踩到;bash 要等手上那支前景子程序結束才跑陷阱,所以「立刻」是那支結束之後不再開始下一道] [test:t_prepush_interrupt_stops_every_gate]

PITFALL:掛鉤被砍或按 Ctrl-C 之後,全套測試的各片變成 ppid=1 的孤兒繼續跑(最多八分鐘,輸出寫進已刪的資料夾),兩個測試 log 也留在 TMPDIR [出處:第一輪代碼審併發席,/bin/bash 3.2.57 實測四片全成孤兒;第二輪代碼審併發席、架構對齊席:只對掛鉤送 HUP 時 8 片全活著;第三輪代碼審併發席、邊界席:片的子行程沒收、子殼的 HUP 陷阱沒測試守] [根因:掛鉤的陷阱只對 `jobs -p` 列出的直接子行程(跑測試的子殼)送 TERM,各片是孫行程;非互動 bash 用 & 起的背景命令又忽略 SIGINT,Ctrl-C 對整個行程群組送的 INT 也殺不到;主殼與子殼原本都沒接 HUP;兩個 log 用 mktemp 建在 `$_PP_TMP` 外] [修法:跑測試的子殼 `run_group` 自己接 TERM 與 HUP,用主殼同一支 `_pp_kill_jobs`(`jobs -p`)收掉它起的各片——不自己記 pid 收,「& 起片」與「記下 pid」之間有空窗,訊號落在中間會漏收剛起的那片;各片起的時候先換到自己的行程群組,`_pp_kill_jobs` 對每個工作整組送 TERM(不是組長才退回只送本人),連片自己起的子行程一起收(第三輪代碼審併發席:只收片本人時,片的子行程全成孤兒,起片後幾毫秒內收到訊號時連片也會漏);主殼也接 HUP(129);測試看那一片的 pid 在掛鉤結束後有沒有消失,不靠「睡幾秒再看有沒有寫下結束標記」的計時窗口(負載下會假綠);兩個 log 改放 `$_PP_TMP` 內,紅時要給人看的那份先複製到外面再印路徑;測試起掛鉤時先把 SIGINT 裝回預設,不然測試跑在推送前閘的背景分片裡、繼承「忽略 SIGINT」,bash 的 INT 陷阱裝不上,測 Ctrl-C 的斷言會假紅] [test:t_prepush_interrupt_stops_every_gate] [test:t_prepush_test_logs_inside_tmp]

PITFALL:整組只送一發 TERM 時,送的那一刻正在 fork 的片(或它的子行程)生出來的孩子變成 ppid=1 的孤兒 [出處:第四輪代碼審併發席,/bin/bash 3.2.57 模擬掛鉤啟動後 20–45 毫秒送 TERM] [根因:訊號是逐一投遞給群組當下的成員,剛生出來的孩子已經在群組裡、卻沒收到那一發;之後沒人再送] [修法:`_pp_kill_jobs` 送完第一發後短等 0.2 秒,再對每個群組送第二發,群組已空的錯誤吞掉;測試用「收到 TERM 才生孫行程」的假片讓這個情形每次都成立] [test:t_prepush_interrupt_stops_every_gate]

PITFALL:在原生 Windows 的 Python 上推送時,全套測試每一片一起跑就 AttributeError、被判成有紅,推送永遠被擋,「紅的是這幾支」又是空的 [出處:第四輪代碼審正確性席、併發席、通才席] [根因:換群組那段無條件呼叫 `os.setpgid`,Windows 的 Python 沒有它;就算繞過,Windows 的 `os.execv` 是起新行程後讓舊的立刻回 0,測試沒跑完就判綠] [修法:有 `setpgid` 才換群組再 `exec`(`setpgid` 失敗就不換、照樣 `exec`);沒有就在同一個行程裡用 `runpy` 跑測試檔,離開碼照實傳出] [test:t_prepush_interrupt_launcher_without_setpgid]

WHY:推送行程的環境帶一個放了 sitecustomize 的 PYTHONPATH,就能讓換群組那段與其他每個 `$PY` 閘一啟動就回 0;掛鉤不為這件事加機制 [出處:第四輪代碼審資安席] [因:要先刻意放一支 sitecustomize、再讓推送行程的環境指過去才成立,屬刻意設定環境的手法,在工具鏈的資安範圍外(工具鏈本身的資安只看提示注入、讀寫與執行越界、非刻意的一步繞過;見 Systems/pitfalls-code-loop 工具鏈資安範圍 RULE);非刻意殘留、別的程序帶進來的 PYTHONPATH 屬那條 RULE 的第 ③ 類、照審;而且每個 `$PY` 閘都一樣,不是換群組那段獨有、修補前就有] [不選:整支掛鉤統一給 `$PY` 加 `-I` 或清掉 PYTHONPATH——改動面是每一支閘,換到的只是「已經能改環境的人」多走一步]

找不到 Python 3.14、暫存目錄建不起來、使用者中斷這幾種前提壞掉的,照舊立刻結束、不收集;找不到 `scripts/lumos` 照舊提醒後放行 [test:t_prepush_stops_without_python]。代碼審判定內部的六道(含有資安登記時的安全證據、有 e2e 段時的 Android 端到端驗收)怎麼一次判完見 [[Systems/pitfalls-code-loop]]〈code-loop check --keep-going〉。

## 名稱篩選的跳脫與撞名(2026-10-15)

- `_run_cmd_expand` 依平台 `name_filter` 跳脫:regex(Jest/Vitest -t)跳脫正規式字元與斜線再加 shell 引號;regex_tail(Playwright -g)跳脫後錨在結尾 `\s<名字>(?:\s@\S+)*$`(容許 Playwright 接在標題後面的 tag)(-g 比專案名、檔名、describe、標題整串);swift 看指令:有 `swift test` 就照 regex 跳脫,否則當 ident;plain(dart)與 ident 只加引號。POSIX 上「加引號」照佔位符在樣板裡的引號狀態決定(已在單引號或雙引號裡就照那種引號跳脫、不再包一層,見 [[Systems/test-profile-multiplatform]] 測試名含空白那條 PITFALL)。Windows 上名稱含 `& | < > ^ % " !` 判不合法(cmd.exe 不認單引號)。 [test:t_run_cmd_name_filter_escape]
- `_run_bound_tests` 對名稱篩選型平台先做靜態撞名檢查(`_name_collision_reason`,guard kill 也用):數「篩選選得到的全部標題」(含 it.skip、帶 ${ 的樣板、.each、含逗號的標題),拿實際會用的篩選式比每個標題(regex 含這個名字、不分大小寫;regex_tail 用錨定式 search、只看測試;plain 含這個名字、分大小寫;describe 加測試的拼名只在同一支檔裡配對),撞名就不跑、記證不出(不是綠)。Windows 上 {method} 改用 list2cmdline(cmd.exe 不認單引號),規格閘與推送前閘一致。跑過的證據補了 playwright 一筆實測樣式(vitest 跟 jest 共用 node-jest 那一條,見下一節)。單源 [[Projects/測試名收自由字串_計劃]]。 [test:t_name_filter_collision_not_green]
- 推送前合約測試閘的名稱合法性改用 `_test_name_ok`;`類別.方法` 拿最後一段比,只在點號兩邊都是識別字時才用;C# 平台例外:用最後一個點切開、兩邊不空也不含空白就取後段,容許非 ASCII 的名字(取方法段共用 `_test_ref_method`,[[Projects/CSharp選擇點回指_計劃]] 範圍 3)。 [test:t_test_name_ok_rules] [test:t_clause_binds_free_string]

## 跑過證據認得 vitest(2026-10-15,[[Projects/前端框架從vue分出_計劃]] F1)

`node-jest` 那條「跑過的證據」樣式改成同時吃 jest(`Tests:       1 passed, 1 total`)與 vitest(`      Tests  1 passed | 33 skipped (34)`),`node-vitest` 指向同一條;所以設定寫 `node-jest` 卻用 vitest 跑的專案也認得。中段限長 200 字(舊樣式遇到超長一行會二次方回溯,4 萬字實測 11 秒);數字前只要求「前一個字不是數字」(色碼結尾的 m 緊貼數字,字詞邊界不成立),空白只收同一行的、不跨行;`Tests:` 與 `Tests` 兩支都要在行首或行首前綴之後(前綴只收空白、色碼與游標控制碼、方括號或 ISO 時間戳、以冒號結尾的工作區前綴,如 turbo 的 `@org/web:test:`、pnpm -r 的 `packages/app test:`),測試標題裡出現「Tests: 2 passed」或「Tests 2 passed」都不算(代碼審 r3 折入,測試 t_ran_evidence_workspace_prefixes、t_ran_evidence_title_lines_rejected、t_ran_evidence_prefix_regex_linear;r2 折入,測試 t_ran_evidence_anchored_to_summary_line、t_ran_evidence_bounded_middle_fast;r1 折入,測試 t_ran_evidence_colored_per_line_reader、t_ran_evidence_no_cross_line_match)。全部 skipped 照舊判沒跑過。vitest 對不存在的測試名同樣回 0(5.0.4 實測),所以這條摘要行是唯一的證據。成本:每支綁定測試各起一次 vitest、預設依序跑,綁得多時用 `bound_tests.parallel`。測試 t_ran_evidence_vitest_one_passed、t_ran_evidence_vitest_all_skipped、t_ran_evidence_node_jest_accepts_vitest、t_ran_evidence_jest_summary_kept、t_ran_evidence_long_line_fast。

實地驗收(order-web 綁合約後推送拿到綠燈)要等測試名能收中文句子,見計劃的 S30。(2026-10-15 補:測試名已能收中文句子,見 [[Projects/測試名收自由字串_計劃]];實地驗收拿到綠燈與否以那份計劃的 S30 為準)

- 2026-10-20 pre-push 的 code-loop 那段與 ci.yml 多了安全證據那一道:非分支 ref(tag)改叫 `code-loop check --security-only`、任何非 0 都擋;CI 加 tag 觸發與只在 tag 跑的 security_tag 工作,其他工作限分支或 PR(2026-12-25 起最後的總結工作例外,每次都跑)。說明的家在 [[Systems/安全證據閘]]。
- 2026-10-28 pre-push 在存量漂移那段之後、回頭重讀之前多一道 Room 守衛(`room-guard`):全套之前的閘變成 10 道,先過 pp_stop_if_signaled 的「rc1 擋、其他非零放行」閘變成 7 道(當時的數字;2026-12-09 加秘密掃描後是 11 與 8,2026-12-12 加介面契約差異閘後是 12 與 9),擋下一樣記進推送前彙總;CI 不接(回頭條件在家那篇)。判定與說明的家在 [[Systems/room-guard]]。

## C# 讀結果檔(2026-12-07,[[Projects/CSharp綁定測試讀結果檔_計劃]])

白話:C# 平台不再看主控台有沒有印「Passed: N」,改成每次跑讓 dotnet 寫一份結果檔,打開結果檔看「綁的那一支」有沒有跑過而且通過。

- **誰走這條路:** 「算不算 C#」只有 `_bound_is_cs` 一處判;平台的測試格式在選擇點語言表裡有跑法欄位的那一列(由 `_cs_lang_row` 取,不看專案有沒有明寫宣告;沒寫設定檔而被預設成 C# 的專案也算)。語言表拿掉那一列時,靠常數 `_BOUND_CS_PROFILES` 認出是 C#、一律判沒證據(原因碼 no-reader),不退回看主控台文字。選擇點那批整批撤掉時名字不存在、會直接丟例外——這是刻意的,退的順序見計劃〈回退〉。
- **跑一次:** 跟選擇點那批共用 `_cs_trx_run`(建結果夾、照語言表那一列填環境變數、跑、該讀時讀、刪夾),兩邊的差異全部是參數(這邊不帶記憶體上限那一個環境變數,只帶五個;這邊傳 `nowatch=False`、不關 Gradle 檔案監看);合約測試閘這邊結束碼非 0 不讀(已判紅);規格閘、相依回歸、推送前與修正關卡帶 `_BtTails` 旁路進來時,結束碼非 0 也讀結果檔,用來分辨「測試真的紅」跟「指令自己沒跑起來」([[Systems/規格閘]])。讀取配套不在不讀、不暖身。選擇點那邊的說明在 [[Systems/guard-kill]]。
- **判定:** 只有 `_bound_cs_judge` 一個入口,順序就是原因碼的優先序:no-reader → 結果檔記綁的那支沒通過(紅)→ 綠 → over-limit → no-trx → no-match → not-executed → unclassified。「算不算執行過」只問選擇點那批的 `_choice_cs_no_result`,不另寫一份。整套跑(指令沒有方法佔位符)也走同一張表。
- **原因碼給誰看:** 原因碼走旁路字典(`_run_bound_tests` 的 `reasons`),結果元組形狀不變,所以規格閘與修正關卡接收結果的寫法不用改(兩邊另有小改:規格閘多認結果檔開頭的說明、修正關卡多帶提醒);只有 `_bound_tests_check` 拿它組事件欄位。
- **事件欄位的量法:** 帳本寫行時才補時間與提交編號兩欄,截斷 `cs_items` 時用同格式的佔位值補上再量(提交編號佔位 40 字,只會量大不會量小)。
- **已知限制:** 名字帶括號的(NUnit 參數化測試、泛型類別、參數化夾具)比不中;新測試平台(Microsoft.Testing.Platform)不寫這種結果檔,一律判沒證據;`.runsettings` 檔裡設的 TreatNoTestsAsError 認不出、不提醒;修正關卡那條路的事件寫在隔離工作樹的帳、跟樹一起刪,到期重看量不到。回頭條件都在計劃〈到期重看〉。
- **舊設定怎麼改:** 自訂的 C# 測試指令帶 `TreatNoTestsAsError=true` 的,從 `test.run_cmd` 拿掉那段尾巴(閘會提醒,不會自己改)。C# 專案的 `bound_tests.parallel` 維持預設的循序。

## 模組指令表在這道閘的行為

白話:平台寫了「哪個模組用哪條指令」的表之後,這道閘跑每支綁定測試前先問一句「這支該用哪幾條指令」,其餘判紅綠、逾時、跑過證據的規則都不變。表怎麼寫、同名測試怎麼歸、表寫錯怎麼檢查,主說明在 [[Systems/test-profile-multiplatform]];這裡只記這道閘自己的處理。設計在 [[Projects/多模組依模組選測試指令_計劃]]。

- **一支測試只對到一條模組指令:** 用那條跑,結果的平台欄照舊是原平台名,說明多一句「模組 <資料夾>」。
- **同名測試在幾個表內的模組、指令不同:** 每條都跑,合成一個判定,取最差的:紅 > 證不出 > 沒指令 > 綠。說明列出每一項的模組資料夾、測試檔路徑與各自的結果,讓人看得出為什麼被當成多支。每條指令各自一個逾時上限,不共用。說明最多列五項,其餘寫「等 N 處」;超過五項時先列判定最差的(都是證不出時,看得到被停用或跳過的 Swift 測試排前面;其餘同樣差的照原順序),沒超過時照原順序。設上限的理由:同名測試遍佈三百個模組時這句會長到幾萬字,紅燈時又會被印好幾次;先列最差的理由:被截掉的不能是讓整支判紅的那幾項,不然使用者看到「紅」卻在說明裡找不到紅的那一項。
- **表有錯,或這支測試一半在表內模組、一半在表外:** 不跑,判證不出。跟撞名一樣是開跑前靜態查出的;判證不出而不判紅的理由見摘要。
- **沒有表的平台:** 判定、輸出、帳本列都跟沒有這個功能時相同,也不多讀任何檔。

「模組指令表的證不出」在各處用什麼認(兩種寫法並存,是照每一處既有的寫法,不是漏改):

| 哪一處 | 用什麼認 | 認了之後 |
|---|---|---|
| 合約測試閘外層(`_bound_tests_check`) | 原因旁路的碼 `module-cmds` | 整道閘照既有規則判「證不出跑過」(高風險推送擋、低風險提醒並記帳);原因句用那句說明,最前面先講表的問題(整平台表錯或個別對不上,2026-12-19 起);不寫進帳上 C# 專用的欄位 |
| 規格閘逐支判定 | 說明開頭的固定標記「模組指令表:」 | 弱證據,見 [[Systems/規格閘]] |
| 推送前重跑規格閘留痕 | 同一個固定標記 | 照擋、不記漏網,見 [[Systems/規格閘]] |
| 修正關卡 | 經規格閘同一支逐支判定 | 記「不是綠」的失敗,見 [[Systems/代碼審修正關卡]] |

- 外層讀原因旁路的規矩:拿到之後先把 `module-cmds` 與 `swift-lines` 分出去,剩下的才能當成 C# 的碼用。之後在外層新增讀旁路的程式也要讀分流後的那幾本。
- 撞名的固定標記在外層沒有人認,所以外層這一處不是「比照撞名」。

開跑前後的兩處判斷(外加共用查法回錯誤時的處理)跟著改看「這支測試實際會用的每條指令」:

- **低風險推送的延後判斷:** 每一條都「有 `{method}` 或沒設」才留下照跑,有任一條「有設但沒有 `{method}`」就延後給 CI。
- **過濾探針:** 對每個綠的結果取它的每條指令,依「平台根加指令」去重後各探一次。任一條探不過,照舊整批改判成分不出;探不過的那條來自表時,原因後面附上指令原文——這一處只拿得到整道閘的彙總結果,拿不到是哪個模組,使用者從指令看得出是表的哪一列。
- **共用查法回了錯誤時**(表有錯,或一半表內一半表外),這兩處一律當成照跑:不延後、不略過,交給真跑那一步判證不出並講原因。
- 延後判斷、過濾探針與真跑那一步共用外層建的同一份查詢快取,所以一次合約測試閘每個平台只建一次「測試名對測試檔」索引。真跑那一步(`_run_bound_tests`)原本自己另建一份,等於把測試樹走兩遍;改成共用時沒有替它加參數,而是把快取掛在它本來就收的旁路物件上,都沒掛才自己建。兩本旁路同一種給法——建的時候當參數給:外層不傳輸出尾巴,給原因旁路 `_BtReasons`;規格閘與修正關卡本來就傳輸出尾巴,給 `_BtTails`。之後要帶快取的新呼叫端照這個分:不要為了帶快取而開始傳輸出尾巴(那會讓這支開始填尾巴、C# 改讀結果檔)。不加參數的理由:這支函式已經被「太複雜」的規則檢查點名、列在既有告警的基準裡,而新增告警閘認告警靠的是函式定義那一行的字面,那一行一動就會被當成新告警擋下。

這種證不出其實沒跑:2026-12-19 起手動指令的標題句改講「因為模組指令表的問題沒跑」,原因開頭也先講表的問題(整平台表錯或個別對不上),見下面〈判紅講原因、依模組講指令、沒跑也講一句〉。

## 判紅講原因、依模組講指令、沒跑也講一句(2026-12-19,[[Projects/測試沒跑或跑壞時輸出講原因_計劃]])

- 判紅的說明欄是 `rc=` 接共用的失敗原因(規則寫在 [[Systems/guard-kill]]〈跑測試失敗時一律講原因〉),不再只是輸出最後 120 字。
- 有模組指令表時:回傳與 JSON 多 `module_runs`(每支表內測試的節點、平台、方法、模組、實際指令、判定;同名多模組各一項,最多 50 項,超過記 `module_runs_more`)與 `modules`(依模組分組的支數);治理帳多 `modules`,一行超過 4096 位元組時跟 `cs_items` 同一套先截節點再截清單;手動 `lumos bound-tests` 與推送前彙總各印一行「受波及合約測試依模組:…」。沒有表時這些都不出現。
- 證不出跑過而原因是模組指令表時,原因先講表的問題(整平台表錯「一支都沒跑(N 支)」、個別對不上「對不上 N 支」),回傳多 `module_cmds_unproven`;帳上 unfilterable 那筆的 `hard` 跟會不會擋對得上(`_bound_tests_log` 的選填參數)。
- 帳上一行的截法抽在 `_bound_log_fit`;推送前彙總那幾句的新分支抽在 `_cl_say_bound_mods`(依模組那一行)與 `_cl_say_bound_quiet`(沒真的跑的幾種),是為了不讓既有函式的複雜度超過新增告警閘的門檻。
- 推送前彙總在沒真的跑的狀態(沒有合約這類零覆蓋、跳過、範圍算不出、整批延後)時各印一行「受波及合約測試」開頭的說明(部分延後不另印:綠或紅那一句的原因已經接了「另有 N 支沒跑」)(`_BOUND_QUIET_REASONS` 與 `_BOUND_ZERO_REASONS`),推送掛鉤放行時轉印得出來。
