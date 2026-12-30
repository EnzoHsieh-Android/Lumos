---
type: system
status: doing
created: 2026-07-04
updated: 2026-12-30
self_audit: sonnet/2026-07-24
responsibility: 負責新增告警閘的檢查工具那一半:讀 .lumos/lint.json、lint-project.json 與 lint-deps.json 的宣告、檔案命令在改動前後兩份快照各跑一次、整專案命令在兩版各整棵取出的工作樹各跑一次、SARIF 解析合併、指紋與差集、放行檔與 lint-waive、自寫規則的出口閘(rule-check、rule-gap)與五支 SARIF 轉接(含 dotnet-sarif、xcodebuild-sarif);不負責作弊比對的規則與它接進閘的那一層(test-guard)、閘在代碼審檢查裡的順序與擋下訊息的組法(pitfalls-code-loop)
tags:
  - type/system
  - status/doing
  - scope/stack-knowledge
related:
  - "[[pitfalls-code-loop]]"
  - "[[lumos-refcheck]]"
  - "[[pitfalls-lint-integration_計劃]]"
  - "[[Projects/新增告警閘_計劃]]"
  - "[[Projects/社群規則第二批_計劃]]"
summary: |-
  FLOW:偵測 diff 涉及棧(去點副檔名對 .lumos/lint.json key)→ 跑該棧宣告的 lint 指令(各輸出 SARIF、per-command temp)→ 解析合併 SARIF → 對齊則過濾到 diff 觸及行/非對齊降級全收 → 併進 pitfalls --diff manifest 餵 reviewer/code-loop
  KEY:核心定位——lumos 只解 SARIF 一種格式(stdlib json)、不內建任何棧規則、不裝/管 linter;規則庫讓給社群 linter(composition over invention);例外(2026-11-02):新增告警閘另有一個內建來源——測試防竄改比對的 tq/ 規則,規則與判法在 [[Systems/test-guard]];第二個例外(2026-12-22):三條 fr/ 規則,只報不擋、不進新增告警閘、不註冊進 .lumos/rules/,規則與判法在 [[Systems/審查發現收成規則]];兩種指紋算法並存(社群工具的告警用規則、檔名、片段,作弊候選用規則、檔名、函式身分加那條規則的細節、第幾個,不帶行號,細節在 [[Systems/test-guard]]),而且 lint_new.gate 設 off 時比對照樣在背後跑、有候選或比對出錯時留帳(既有的檢查工具那一半 off 照舊不跑)(2026-11-03 規格閘紅燈版的候選身分另帶紅燈版 token 與子規則名,見 [[Systems/test-guard]])
  KEY:向後相容(回歸釘)——無 .lumos/lint.json → regex-only 輸出 byte-for-byte 不變、不加 lint_ran/lint_skipped 鍵;config=None 走既有 return 早退,manifest shape 不動
  KEY:uri 正規化(KDS tracer 坐實 detekt 吐絕對 file:///)——剝 file:// + urllib.parse.unquote + 有 uriBaseId 拼 run.originalUriBaseIds[base] + 僅 isabs 才 os.path.relpath(repo_root)(相對 uri 直用,避免 ../.. 誤 drop;例外是開頭正好等於樹的絕對路徑少了開頭斜線的位置,還原成相對路徑,見本篇 SwiftLint 那行 PITFALL) + 反斜線轉正斜線
  KEY:runner 承重——per-command tempfile.mkstemp + shlex.quote 注入 {LINT_SARIF_OUT} + Popen(shell=True,cwd=repo_root,start_new_session=True) communicate(timeout=LINT_CMD_TIMEOUT=180) 逾時 os.killpg 整組 + finally os.unlink;rc≠0 且無可解析 SARIF 才算失敗記 lint_skipped(detekt 333 issues exit 非零仍產 SARIF)
  KEY:SQL/T-SQL 橋接——sqlfluff(無原生 SARIF)經 `lumos sqlfluff-sarif`(讀 --format json → SARIF v2.1)進 lint-adapter;專案 .lumos/lint.json 的 sql 棧宣告(Landmark 65 .sql 真機驗)。Dapper 的 C# 內嵌 SQL 非檔案、linter 看不到(天花板)
  KEY:SARIF v1.0 也支援(2026-07-05,dotnet/Roslyn ErrorLog 預設吐 v1:tool.name/resultFile.uri/message 字串;version 欄位判別 v1/v2.1)+ linter console 輸出 DEVNULL 隔離(dotnet 警告走 stdout,不可污染 --json;Landmark 真機暴露)
  KEY:SARIF 迭代容錯——results optional(run.get('results') or []);per-run tool.driver.name 用 .get() 鏈缺則跳該 run 不連坐;單筆 location try/except 空跳該 finding 不連坐整 run
  KEY:座標系對齊——added 行集合僅由 diff + 行構成;對齊=右端 ref(rsplit '...' 後 rsplit '..')rev-parse==HEAD 且 git status --porcelain 空;非對齊或判定失敗→降級全收不過濾、manifest 標 filtered:false、不升 rc
  KEY:manifest claim——lint claim {file,line,source:"lint:<driver>",rule,message}(讀 message 非 question);regex claim 補 source:"pitfalls-builtin" 保留 class/pattern/question;--json 增 lint_ran/lint_skipped
  DEP:[[pitfalls-code-loop]]
  DEP:[[lumos-refcheck]]
  TEST:12+ 案 test_lumos.py(t_lint_aligned/t_lint_config/t_lint_sarif/t_lint_sarif_malformed_run/t_lint_sarif_relative_uri/t_pitfalls_lint_integration);全套件 412 passed
  VERIFY:[[Verification/2026-07-04_pitfalls-lint-adapter]]
  DECISION:[2026-07-04]吃社群 linter(SARIF 整合)不自建規則庫(valid);[2026-07-04]無宣告 regex-only byte-for-byte 不變(valid)
  WHY:fr/ 三條內建檢查不推翻「吃社群 linter、不自建規則庫」那條決策 [出處:[[Projects/審查發現收成檢查規則_計劃]] 設計審 r1 整合席] [因:它們是從 lumos 自己的審查帳長出來、只看三種寫法的檢查,不是某個棧的規則庫,也不接 SARIF 出口進閘] [不選:作廢那條決策]
  WHY:宣告多一種逗號佔位符 {LINT_FILES_CSV}(檔名逗號串成一個值、整串 shlex.quote,給了命令執行目錄就換成相對路徑),跟舊 {LINT_FILES} 由同一支替換函式一次掃完;辨認兩種佔位符全走 _lint_gate_covers;執行入口接住開程序時的參數太長、回沒跑 [出處:2026-11-06 [[Projects/Android的detekt推送前真的擋_計劃]] 範圍 1、3] [因:detekt 的 --input 只收逗號分隔,空白串兩支以上檔就拒跑,閘當環境問題放行,detekt 推送前從沒擋過;參數太長原本是例外,漏到閘外層變整道例外放行] [不選:替換函式依工具名自動改串法(一條命令可能串兩個工具,猜錯壞另一個)] [test:t_lint_files_csv_substitution] [test:t_lint_files_csv_recognized_everywhere] [test:t_lint_files_substitution_has_one_implementation]
  WHY:要整個專案一起編的檢查工具(dotnet 這類)另寫在 .lumos/lint-project.json,閘把改動前與現在兩版各整棵取出來各跑一次、只比改到的檔 [出處:Projects/CSharp檢查閘真的擋_計劃] [因:檔案命令的快照只有改動檔,編譯起不來;改快照形狀會動到所有既有棧] [不選:把整棵樹放進快照(成本落在每個棧)、只跑現在這一版(分不出新舊告警)] [代價:每次推送多兩次完整建置;規則設定兩邊各用自己那版,這次調嚴規則時改到的檔裡的既有違規會算成新增] [test:t_cs_gate_project_mode_blocks_new]
  WHY:要建置才能檢查的整專案命令(例如 dotnet 接法)另寫一份涵蓋清單(報告資料夾裡的 .covered,一行一支編到的檔),改到的檔不在清單裡就算沒被檢查、不算乾淨;逐命令看:交過清單的命令在清單外的告警不算,兩版都沒交過清單的命令(SwiftLint 的範本就是這種)照樣全部比;同副檔名只要有一條交了清單,清單外的檔就點名沒檢查到,都沒交時改到的檔被工具設定檔排除閘不會講 [出處:Projects/CSharp檢查閘真的擋_計劃] [因:報告只列有告警的檔,光看報告分不出「編了沒事」跟「根本沒編到」;第 0 層實測宣告只建一個專案時改別的專案照樣回乾淨] [test:t_cs_gate_project_coverage]
  WHY:兩版都沒交過涵蓋清單的整專案命令,不受同副檔名別條命令的清單影響 [出處:[[Projects/iOS編譯器告警進新增告警閘_計劃]] 前掃] [因:SwiftLint 旁邊加一條有清單的編譯器轉接之後,方案沒編到的檔上 SwiftLint 的新告警會被丟掉,建置一失敗就全部丟掉] [不選:替 SwiftLint 的範本補一份涵蓋清單(它自己不吐看過哪些檔)] [代價:C# 專案並列一條沒交清單的命令時,清單外的檔上它報的新告警從不擋變成擋] [test:t_lint_project_uncovered_other_command]
  WHY:Swift 編譯器告警由 lumos xcodebuild-sarif 轉接,每次用新的建置資料夾乾淨建一次 [出處:[[Projects/iOS編譯器告警進新增告警閘_計劃]]〈實測〉] [因:沒重編的檔不會再報告警,沿用建置資料夾時五條變零條] [不選:開編譯快取(真專案量不到變快);解析建置輸出的文字(Xcode 自帶結果檔工具)] [代價:兩版各建一次,以分鐘計] [test:t_xcodebuild_sarif_fresh_build_dir]
  PITFALL:Xcode 建置失敗時,沒編到的檔照樣列在原始檔清單裡,照列成涵蓋清單會把新告警漏掉、說成乾淨 [出處:[[Projects/iOS編譯器告警進新增告警閘_計劃]] 設計審 r1 兩席實測] [根因:清單在編譯之前就寫好;兩版同一條建置錯誤在差集裡互相抵掉] [觸發:用建置前產生的檔案清單證明編過] [不適用:清單是編譯完才寫的] [修法:建置離開碼不是零就交空的清單] [test:t_xcodebuild_sarif_covered]
  PITFALL:Swift 巨集展開程式裡的告警(例如預覽區塊)位置指到系統暫存區的展開檔,照字面收會被閘丟掉、說成乾淨 [出處:[[Projects/iOS編譯器告警進新增告警閘_計劃]] 設計審 r1] [根因:結果檔沒有欄位指回原始檔] [觸發:巨集展開出來的程式] [不適用:還原工具沒講檔名的巨集,那種只印對不回去幾條] [修法:用 Xcode 自帶的 swift-demangle 還原模組、檔名與行;清單檔名是目標名不是模組名,先找同名檔、多支才比正規化後的模組名] [test:t_xcodebuild_sarif_macro]
  PITFALL:推送前掛鉤在附加工作樹裡跑時,有外部套件的 Xcode 專案每次建置都失敗,閘永遠說沒檢查到 [出處:[[Projects/iOS編譯器告警進新增告警閘_計劃]] 代碼審 r1] [根因:git 給掛鉤設的 GIT_DIR 會傳給套件管理工具叫的 git,指到別的儲存庫] [觸發:掛鉤底下的命令再去別的儲存庫跑 git] [不適用:那個 git 本來就要對這個 repo 跑] [修法:起子程序前拿掉 git rev-parse --local-env-vars 列的那組變數,只留 GIT_CONFIG_COUNT 與 GIT_CONFIG_PARAMETERS(私有套件的連線設定靠它們,git 自己進子專案時也留)] [test:t_xcodebuild_sarif_git_env]
  PITFALL:檔名帶重音的 Swift 檔,新告警被說成乾淨 [出處:[[Projects/iOS編譯器告警進新增告警閘_計劃]] 代碼審 r1] [根因:Xcode 結果檔把 é 寫成兩個字元,git 與原始檔清單寫成一個,拿字串比就對不上] [觸發:工具回報的檔名要跟 git 的檔名比] [不適用:檔名只有英數與中文] [修法:報告的路徑改寫成原始檔清單裡那一種寫法] [test:t_xcodebuild_sarif_name_forms]
  PITFALL:整專案命令逾時後,編譯程序還在背景跑、繼續寫已經刪掉的暫存樹 [出處:[[Projects/iOS編譯器告警進新增告警閘_計劃]] 代碼審 r1] [根因:Xcode 的子程序自己另開程序群組,只收命令那一組收不到] [觸發:命令底下的工具自己另開群組] [不適用:交給系統常駐服務代跑的程序,它不是子孫,收不到] [修法:由上往下先停住、再列子程序,最後一起結束;列到一半被打斷也要殺已經停住的] [test:t_kill_run_tree_kills_other_groups] [test:t_kill_run_tree_freezes_between_rounds] [test:t_kill_run_tree_interrupted_still_kills]
  WHY:整專案宣告檔只要有一處格式問題就整支當讀不了、一條命令都不跑(比計劃寫的逐條跳過嚴) [出處:Projects/CSharp檢查閘真的擋_計劃 實作時裁] [因:只跑格式對的那幾條會讓寫壞的那個副檔名靜默沒檢查,正是這層要止住的事] [代價:一條寫壞會連累同檔其他副檔名都回沒檢查] [test:t_cs_gate_project_decl_validate]
  WHY:沒被整專案命令掃到的檔上出現新的編譯錯誤也算新增告警(連帶錯誤),而且不限沒改的檔——改到但宣告排除的檔(例如測試專案)上的 error 也比(比計劃寫的寬) [出處:Projects/CSharp檢查閘真的擋_計劃 實作時裁] [因:改甲檔的簽名會讓乙檔編不過,只比改到的檔就漏掉;error 級在兩版之間新增幾乎一定是這次改動造成] [test:t_cs_gate_project_cross_file_errors]
  WHY:被程式內註記關掉的告警(SARIF 的 suppressions)與 note 級只在整專案命令這條路分出來:新增的已抑制告警只提醒不擋,note 級不算 [出處:Projects/CSharp檢查閘真的擋_計劃;使用者 2026-12-05 裁「只提醒」] [因:dotnet 的報告會把 pragma 關掉的也列出來,當成告警會誤擋,完全不看又讓人用註記繞過閘] [test:t_cs_gate_suppressed_and_levels]
  WHY:dotnet 接法由 lumos dotnet-sarif 轉接:它替每個專案指定各自的報告檔並寫涵蓋清單,宣告裡不要自己寫 -p:ErrorLog(工具不擋;寫了會蓋掉轉接指令替每個專案指定的報告檔) [出處:Projects/CSharp檢查閘真的擋_計劃] [因:多個專案寫同一個報告檔會互相蓋掉,實測 5 個專案的方案只留最後一個的結果] [test:t_cs_gate_dotnet_sarif_bridge]
  PITFALL:整專案命令跑到一半被 Ctrl-C 或關掉終端,取出的兩棵工作樹與建置子程序要收乾淨 [出處:Projects/CSharp檢查閘真的擋_計劃 設計審] [根因:建置工具會留常駐程序,工作樹沒登記移除下次建樹會撞名] [修法:第一個訊號溫和收尾並提示再按一次強制結束,建樹被打斷時照樣收掉自己那一筆登記,不下整批清理,見 [[Systems/暫存工作樹收尾]]] [test:t_cs_gate_project_interrupt_cleanup]
  PITFALL:編譯器對找不到原始檔、沒有進入點這類錯誤不給檔案位置,整專案命令的解析原本把它整條丟掉,編不過的提交被判成乾淨 [出處:Projects/CSharp檢查閘真的擋_計劃 代碼審第一輪兩席各自用本機 dotnet 9 重現] [根因:解析共用檔案命令那一套,取不到位置就略過;假建置工具每條結果都帶位置,測試沒走到] [修法:整專案路徑把沒有位置的 error 收成專案層級的一條,訊息裡取出樹的路徑先拿掉再比] [test:t_cs_gate_project_locless_errors]
  PITFALL:整專案命令的連帶編譯錯誤原本逐情況判「比不比得出來」,錯誤落在 .cshtml 這類別的副檔名、起點是空樹、改動前沒有報告時都被丟掉,編不過的提交判成乾淨 [出處:Projects/CSharp檢查閘真的擋_計劃 代碼審第二輪三席各自重現,其中一席用 .NET 9 Razor Pages] [根因:每加一種「不比」的條件就多一種漏掉的情況,上一輪補了沒位置的錯誤、這一輪又從另外三種情況漏] [修法:現在那一版的 error 一律進比對,改動前的報告有同一條才抵掉] [test:t_cs_gate_project_error_unified]
  WHY:連帶的編譯錯誤不看涵蓋清單、副檔名、起點,證明不了改動前就在的一律算新增 [出處:Projects/CSharp檢查閘真的擋_計劃 代碼審第二輪] [因:error 級代表現在編不過,判錯的代價從「漏擋」換成「多擋一次、可逐筆放行」] [不選:繼續逐情況列出哪些能比——同一類問題連兩輪被打穿] [代價:上游專案改動前編不過時,修好後下游原有的錯誤會被算成新增] [test:t_cs_gate_project_error_unified]
  PITFALL:方案裡某個專案在編譯器跑之前就失敗(建置前的自訂步驟報錯、外部命令失敗),只要別的專案有交報告,轉接指令就回成功、閘判乾淨 [出處:Projects/CSharp檢查閘真的擋_計劃 代碼審第三輪邊界席用 .NET 9 重現] [根因:建置工具自己的錯誤不寫進編譯器的報告,而轉接指令只數報告份數、不看建置的離開碼] [修法:另叫建置工具寫一份只記錯誤的紀錄檔,把編譯器報告裡沒有的錯誤合成一份報告;離開碼不是 0 而沒有任何 error 時補一條通用的;只算這次寫出的報告] [test:t_cs_gate_dotnet_build_errors]
  PITFALL:建置紀錄裡看不懂格式的錯誤行留著行首的節點編號,同一條建置錯誤兩次建置編號不同、被當成這次新增,放行的指紋也每次不同 [出處:Projects/CSharp檢查閘真的擋_計劃 代碼審第四輪整合席、邊界席用 .NET 9 重現] [根因:節點編號只在認得標準格式的那條正則裡去掉,認不得的行整行原樣收進訊息] [修法:解析前一律先去掉行首的節點編號] [test:t_cs_gate_dotnet_build_errors]
  PITFALL:改到的檔沒被任何報告涵蓋時,落在它上面的 error 跟著整批丟掉,只回沒檢查到而放行 [出處:Projects/CSharp檢查閘真的擋_計劃 代碼審第四輪資安席用 .NET 9 重現] [根因:涵蓋核對把沒被涵蓋的檔兩邊的結果不分等級全部略過,建置前步驟把錯誤報在改到的檔上、專案沒編到時剛好落進去] [修法:沒被涵蓋的檔上 error 級的結果改進連帶錯誤的比對,warning 級照舊略過;這只對交過涵蓋清單的命令,兩版都沒交過的命令不分流、照常比] [test:t_cs_gate_project_cross_file_errors]
  WHY:整專案命令的觸發看這次所有改到與刪掉的檔,連不掃的測試檔也算 [出處:Projects/CSharp檢查閘真的擋_計劃 代碼審第一輪] [因:連帶的編譯錯誤連測試路徑都算,只改測試檔卻不跑建置的話,測試專案編不過會被判成沒有要檢查的檔] [不選:只看要掃的檔——省一次建置,但文件說照算的錯誤實際上沒人看] [代價:只改測試檔的推送也要等兩次建置] [test:t_cs_gate_project_cross_file_errors]
  WHY:推送前與記通過前的新增告警那一步乾淨通過時記一筆 lint-new passed,只進本機帳(在本機帳分流白名單) [出處:2026-12-10 C# 實驗小修第一批 Y] [因:帳裡只有放行與擋下,看帳以為從沒跑過,要手跑才證明有跑] [不選:寫進版控帳(每次推送都改版控檔,推完工作目錄就髒)] [test:t_csharp_lab_fixes_batch2]
  PITFALL:新增告警閘乾淨通過那筆 passed 若用閘名常數寫,治理帳分流守衛找不到寫入點、CI 紅 [出處:2026-12-10 PR #295 CI 第 9–10 片] [根因:t_gov_split_pairs_drift 照字面「閘名, 種類」找 _GOV_LOCAL_PAIRS 每一組的寫入點,本機 -k 子集沒涵蓋這支守衛] [修法:那一行寫成字面 lint-new 並註明原因] [test:t_gov_split_pairs_drift]
  WHY:放行檔的分類多一類——指紋 secret: 開頭的是秘密掃描的放行,_lint_waivers_split 多回第四份,健檢條數、AI 放的還沒人看過、推送前小結都跟新增告警分開數;lint-waive --ack --all 跳過這一類、結束時印還有幾筆要逐筆標 [出處:[[Projects/秘密掃描與套件弱點接進推送前_計劃]] 範圍 3、設計審 r3 整合席與架構席] [因:秘密放行防的事不可逆,不可以跟著一句話整批標成看過;混在新增告警那一類的話,小結提示的 --ack --all 又跳過它,照提示做了那一行也不會消失] [不選:另開一支函式再切一次(同一個前綴分類會有兩層)] [test:t_secret_scan_waiver_bucket] [test:t_lint_waive_ack_all_skips_secret]
  WHY:放行檔的分類再多一類——指紋 contract: 開頭的是介面契約差異閘的放行,_lint_waivers_split 回第五份,前四份順序不動;健檢條數、AI 放的還沒人看過、--list 都跟新增告警分開數;lint-waive --ack --all 跳過它(跟 secret: 一樣要逐筆標),放行前問的那一句與成功那行講介面契約,放行事件多一類 scope contract-diff [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 5 與要人裁第 9 項] [因:混在新增告警那一類會被整批標成看過、被問成「這條新增告警」;放行次數要能數,撤除條件才判得了] [不選:另開放行檔;--ack --all 一起標] [test:t_contract_diff_waiver_bucket] [test:t_lint_waive_ack_all_skips_secret]
  WHY:要人逐筆看的三類放行(秘密掃描、介面契約、資料庫升級)共用一張表,前綴、名稱、放行前問的那一句都寫在表裡;指紋 efmig: 開頭的是資料庫升級,_lint_waivers_split 回最後一份(排在查不了的檔後面) [出處:[[Projects/資料庫升級守衛_計劃]] 範圍 8] [因:原本每多一類就在清單、標看過、放行、計數各抄一段 if] [不選:再抄一段] [test:t_efg_waive_rewrite_and_ack]
  WHY:只有資料庫升級這一類重放行同一個指紋時會改寫理由、清掉看過的標記,別類照舊回已經放行過 [出處:[[Projects/資料庫升級守衛_計劃]] 範圍 8] [因:推送時還會再驗理由的格式與名字,寫錯的人不能改寫就只能手改放行檔] [test:t_efg_waive_rewrite_and_ack]
  PITFALL:只改 C# 測試檔(標略過、斷言改成自己比自己)的範圍 lint-new 回乾淨,不講作弊比對沒比過 C#;現在 --diff 模式狀態不是 off 就照 test-guard 同一支判斷印「作弊比對沒比過它們」那句並列檔名(認得出測試的 C# 與 Swift 檔已比過,會扣掉),結束碼不變 [出處:[[Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過]]] [根因:cmd_lint_new 沒叫 _unseen_files 與 _unseen_guard_lines] [test:t_lint_new_says_cs_tests_not_compared]
  PITFALL:改動前後兩版帶同一條建置錯誤(例如還原不了套件)時互相抵掉,lint-new 只說「沒有報告涵蓋它」、歸成刻意不查;現在沒被涵蓋那一邊有 error 級建置錯誤時,原因接上前三條錯誤與命令輸出最後一行(消毒過),unchecked_kind 改 failed [出處:[[Issues/新增告警閘兩版都建置失敗時只說沒檢查到]]] [根因:比差集前沒讀建置錯誤,_lint_project_uncovered 只有兩句寫死的話] [test:t_lint_new_both_sides_build_failed_says_so]
  PITFALL:暫存樹改給解開後的路徑之後,工具在訊息裡印沒解開的 /var、/tmp 寫法就剝不掉,同一條舊告警兩版訊息不同、會被當成這次新增 [出處:代碼審 code-資料庫升級守衛 r12 兩席] [根因:剝路徑、認少了斜線的位置、遮建置資料夾、遮摘錄四處各寫各的「拿掉 /private」,只補了一處] [觸發:macOS 的暫存資料夾] [不適用:Linux 的暫存資料夾沒有這層連結] [修法:四處收成同一支;認少了開頭斜線的那處另外要求路徑還存在,不然會把真的相對位置認錯] [test:t_cs_gate_project_error_unified] [test:t_kill_log_fail_excerpt]
  PITFALL:SwiftLint 把檔案位置寫成絕對路徑少了開頭斜線,兩版告警對不起來:error 級的舊告警全算新增而誤擋,warning 級的整批被丟掉、真的新增也判成乾淨 [出處:Projects/閘認回少了開頭斜線的檔案位置_計劃 2026-12-18 用 SwiftLint 0.65.1 實測] [根因:工具在真實路徑落在 /private 底下的樹(macOS 暫存位置都是)、或收到經過符號連結的檔名時這樣寫;報告格式上它是合法的相對位置,閘就當成相對路徑] [修法:檔名還原那一支認樹的絕對路徑拿掉開頭斜線的字面、真實、拿掉 /private 三種寫法;樹裡真的有那支檔就不還原] [test:t_lint_new_slashless_locations_same_verdict]
  PITFALL:要真工具(Xcode、SwiftLint)才跑得動的測試,本機全綠、併進主線後 Linux 的線上檢查判紅 [出處:2026-12-23 主線 05a34df3e 線上檢查] [根因:沒裝工具時丟 _SrcOnly 走跳過通道,來源 repo 的跳過上限是 0 支] [觸發:測試開頭先查工具在不在] [不適用:測試抓到真 bug,那要修程式,不是改成不跑] [修法:沒裝工具時照跑同一個專案、改驗閘講明沒檢查到,照綁的這支測試寫;線上裝得了、但本機不一定有的 .NET 也照這樣,線上沒有時另外判失敗] [不適用:線上檢查裝得了的工具(gitleaks、ast-grep),那是裝起來真跑] [test:t_lint_new_xcodebuild_real]
  WHY:只報不擋、或照設計沒跑成時,新增告警那一步也記一筆 lint-new warned,帶幾項沒檢查到(人放行過的超大檔也算);健檢數「作弊比對有候選」時不數這種 [出處:2026-12-26 開新專案代碼審第 4 輪] [因:原本只有作弊比對有候選才記,有檔太大沒查到時帳上什麼都沒有,專案總表會沿用上一次的通過] [不選:只在印給人看的小結講(總表讀不到)] [test:t_newproj_passed_says_undecided]
verified_by:
  - "[[Verification/2026-07-04_pitfalls-lint-adapter]]"
  - "[[Verification/2026-07-05_csharp-landmark-verify]]"
  - "[[Verification/2026-09-13_社群規則庫可行性實測]]"
  - "[[Verification/2026-12-05_CSharp檢查閘實機驗收]]"
  - "[[Verification/2026-12-22_Swift專案接SwiftLint新增告警閘]]"
about_code:
  - scripts/lumos
---
# pitfalls-lint-adapter

`pitfalls --diff` 從 regex 提示器升級為 **lint 整合器**——偵測 diff 涉及的棧,跑專案 `.lumos/lint.json` 宣告的一組 lint 指令(各輸出 SARIF),lumos 解析合併、過濾到 diff 觸及行,併進既有 pitfalls manifest 餵 reviewer / `lumos-code-loop`。**lumos 只解 SARIF 一種格式、不內建棧規則、不管理 linter**(兩個例外 `tq/` 與 `fr/` 寫在摘要的核心定位那行);無宣告則 regex-only 分毫不變。


## 一條都沒跑就不准說「乾淨」（2026-09-13）

> 白話：宣告了檢查工具、閘卻一條都沒跑，收尾行還寫「沒有新增的告警」——看的人會以為檢查過了。

**怎麼發生的**：宣告的命令要帶一個「把改動的檔案清單塞進來」的佔位，閘才有辦法只檢查這次動到的檔。沒帶佔位的命令會被**降級成只報不擋**（那是刻意的：舊專案的整包掃描宣告不該拖累合格的新宣告）。問題在於，**全部的命令都被降級時，判定仍然回「乾淨」**。

**為什麼不是理論問題**：一個 742 支 C# 檔的真專案，`.lumos/lint.json` 裡五條宣告——`cs`、`sql`、`vue`、`js`、`css`——**沒有一條帶佔位**。那個專案接上這道閘之後，每一次推送都會拿到「沒有新增的告警」，而實際上一個字都沒檢查。

**改成怎樣**：全部降級、一條都沒跑時，判定狀態是「沒有被檢查」，收尾行寫「提醒:新增告警閘:★這次改動沒有被檢查★(…)」(開頭的「提醒:」讓推送前掛鉤在放行時照樣轉印,見 [[Projects/CSharp誠實層_沒檢查要講_計劃]])並講出有幾條宣告沒帶佔位。**不改擋不擋**——宣告寫法不對是設定問題，不是這次改動帶進了新問題，擋了會讓那個專案立刻推不動。[test:t_lint_not_checked]

**.NET 這一類接不上「吃檔案清單」的宣告**：Roslyn 的分析器要靠編譯整個專案才會產出結果，命令沒辦法只吃幾支檔，寫在 lint.json 裡只會落在「只報不擋」那一類。要在 .NET 專案讓這道閘真的擋，改寫進整專案宣告檔（兩版各整棵取出、各建置一次，配轉接指令 `lumos dotnet-sarif`），見 [[Projects/CSharp檢查閘真的擋_計劃]]。


## 組件(spec 逐行權威 `docs/design/2026-07-04-pitfalls-lint-adapter.md`)
- **①② config + 偵測**:`_lint_load_config(repo_root)` 讀 `.lumos/lint.json`(缺/壞→None);`_lint_stacks_for_diff(added,config)` 對 added 每檔 `Path(f).suffix.lstrip('.')` 對 config key、命中收指令(去重)。
- **③ runner + SARIF 解析**:`_lint_run_and_parse(cmd,repo_root)→(claims,ok)`,承重點見 summary(temp/shell/timeout/killpg/uri 正規化/location-less 不連坐/run 級容錯)。
- **④ added 集合 + 座標系對齊**:`_diff_added_lines(diff)→{file:set(line)}`;`_lint_aligned(diff_range,repo_root)→bool`。
- **⑤⑥ 整合 + fallback**:`_pitfall_diff_mode` 尾段合併/過濾/tier/lint_ran;config=None 走 regex-only 早退。

## 天花板
- lint 整合只驗「lint 有沒有真跑到 + SARIF 有沒有正確解析合併」,不驗規則對錯(規則正確性是社群 linter 的事)。
- 座標系對齊靠 heuristic(右端 ref==HEAD + 乾淨工作區);非對齊時降級全收=寧可噪音不漏,過濾精度讓位安全。

## 相關
- 計劃:[[pitfalls-lint-integration_計劃]](本節點是第 ① 塊落地;②③④ 塊待做)。
- 觸發層:[[pitfalls-code-loop]](tier high 觸發對抗代碼審,吃本 manifest)。
- 機械底座同源:[[lumos-refcheck]](vault-free 機械核對,同「查證不靠 LLM」哲學)。

## 新增告警閘怎麼算（2026-09-13，[[Projects/新增告警閘_計劃]]）

> 白話：把檢查工具跑兩次——一次跑「改動前的樣子」、一次跑「現在的樣子」——兩邊比差集，只有現在才有的告警才算這次新增的。

**為什麼不能只看「告警有沒有落在改動行上」**：檢查工具常把問題報在你沒碰過的行。實測重現（見 [[Verification/2026-09-13_社群規則庫可行性實測]]）：只改第 4 行的例外處理，工具把新問題報在第 2 行的 `try:` 那一行——行級過濾判定「第 2 行不在新增行集合裡」，把這條真問題丟掉，而且不說一聲。既有的行級過濾今天就在漏（見 [[Issues/行級過濾漏掉未改動行的新告警]]）。

算的部分（判的部分在 [[Systems/pitfalls-code-loop]]）：

- **兩份快照**：逐檔從版本庫取出「改動前」與「現在」的內容，解到專案根底下一個隨機名、被忽略的目錄。**解在專案底下不是系統暫存區**——檢查工具找設定檔靠「從被掃的檔案往上找」，解到專案外面會讓它找不到專案規則、退化成只用預設規則跑。
- **逐檔取，不整批打包**：整批打包時只要清單裡有一個檔在基準版不存在，整條指令就失敗、零輸出；逐檔取時「取不到」正好等於「這支是新檔」，語意剛好對。
- **路徑要還原**：兩次掃描的檔案躺在不同目錄，工具回報的檔名會帶著各自的前綴，不還原成專案相對路徑的話，兩邊的指紋永遠比不到、每一條舊告警都會被當成新的。
- **指紋算次數不算有無**：規則代號＋專案相對檔名＋正規化後的片段；基準版一次、現在版三次就是新增兩條。正規化去行尾空白、內部連續空白壓一個、丟空行，**但保留前導縮排**——抹掉縮排的話，「同一段程式碼被搬進另一個會執行的區塊」會比不出來，那是行為改變卻無聲放行。
- **片段取不到就弱比對**：工具沒附片段的（實測：主流 Python 檢查器完全不附）由核心自己讀那幾行補上；行號缺失、小於一、超出檔案長度就是取不到，退到「規則＋檔名＋訊息」比對並標明是弱比對。
- **快照裡要補「工具跑得起來需要的東西」**（2026-09-13 六個真專案實跑撞到）：祖先目錄的設定檔（一律取**現在版**，因為兩次掃描要用同一份規則）＋依賴目錄的連結（不進版控，連回真的專案）。沒有這一步，需要專案脈絡的工具會整個跑不起來——實測 eslint 對落在它設定檔那棵樹之外的檔案直接拒跑。設定檔找得到不等於裡面的相對路徑對得上:相對專案根的排除與只納入在這裡不生效,見 [[Issues/新增告警閘的快照路徑讓工具設定檔的相對排除失效]]。
  - **工具分兩類，線是實測畫的**：自帶規則的獨立執行檔（ruff／社群規則庫／SwiftLint／detekt／依賴掃描器）本來就跑得起來（detekt 例外兩件:要型別資訊的規則沒給 classpath 就安靜不跑;它的 `--input` 只收逗號分隔,所以宣告要用逗號佔位符 `{LINT_FILES_CSV}`,見下面〈逗號佔位符〉一節）；要專案依賴才能啟動的（eslint）補上之後才行。**第三類「要先建置才能檢查」的：.NET analyzer 走整專案宣告檔，在 .NET 9 實機驗過（[[Verification/2026-12-05_CSharp檢查閘實機驗收]]）；Gradle 還沒驗過，不要宣稱它可以。**
- **沒有副檔名的檔看第一行認語言**：宣告按副檔名對，但這個專案的主程式沒有副檔名（python3 卻叫 `lumos`）——不看 shebang 的話它對整道閘是隱形的。2026-09-13 真的裝了檢查工具實跑才撞到，不是想出來的。
- **改名另開一支查詢**：既有那支差異查詢同時餵給風險掃描、棧別提問、架構對照，在上面加改名偵測會悄悄改掉它們的輸出。

## 依賴層與規則產線（2026-09-13，[[Projects/社群規則第二批_計劃]]）

- **依賴宣告檔走自己一路**。設定檔的保留鍵 `deps`（不是副檔名）；這次改動碰到任何一支依賴宣告檔就跑它宣告的命令。**理由是實測**：既有的「這支檔要不要掃」過濾把 `.json`／`.txt`／`.lock` 整批當成非程式碼擋掉，而依賴宣告檔大多是那幾種副檔名——不另外走就永遠掃不到。認得的檔名涵蓋 npm／Python／Go／Rust／Java／Ruby／PHP／.NET／Dart／Elixir／Swift／CocoaPods。
- **每條命令只拿自己那個棧的檔**。原本是把全部改動檔丟給每條命令，Python 的檢查器會收到 Kotlin 檔。**這條要守到消費端**：翻紅驗證實測過，只測配對函式的話，把判定裡取檔那一行改壞測試照樣綠。
- **自寫規則的出口閘**：規則放 `.lumos/rules/`、會被它抓到的樣本放 `.lumos/rules/samples/`、登記進 `index.json`。`lumos rule-check` 跑規則對它自己的樣本，不翻紅就擋(更正 2026-10-13:這裡的「擋」指手動跑 rule-check 時回非零;它沒接進任何提交、推送掛鉤或 CI,推送時不會自動跑,要接另案處理)；同時掃規則檔宣告的規則 id，**索引漏列一條，那條就永遠沒樣本也沒人發現**。
  - 誠實邊界：這只證明規則抓得到自己的樣本，**不證明它在真實程式碼上不誤報**。
- **閉環**：記逃逸帳時帶「本來哪條規則該抓」；`lumos rule-gap` 把「標了該抓、但規則還沒寫」列成待辦，附漏過幾次。**不標就不進統計**——自動歸因會製造假訊號，所以這一格靠人標，代價是覆蓋率等於有多少人記得帶那個旗標。

### 怎麼宣告（2026-09-13）

（`{LINT_FILES}` 是這次要掃的檔案清單）。**兩個檔，不是一個**——依賴層走自己的宣告檔，因為 `lint.json` 的每個頂層鍵都被當成「副檔名→命令清單」嚴格驗證，混一個非副檔名的鍵進去會讓那個檔同時有兩種語意：

`.lumos/lint.json`（程式碼，按副檔名）：

```json
{ "py": ["semgrep --config p/python --metrics=off --sarif-output {LINT_SARIF_OUT} {LINT_FILES}"] }
```

`.lumos/lint-deps.json`（依賴宣告檔改動時才跑）：

```json
{ "cmds": ["osv-scanner --format sarif --output {LINT_SARIF_OUT} {LINT_FILES}"] }
```

**自己寫規則**：規則放 `.lumos/rules/`、會被它抓到的樣本放 `.lumos/rules/samples/`、登記進 `.lumos/rules/index.json`。`lumos rule-check` 會跑每條規則對它自己的樣本，不翻紅就擋—(更正 2026-10-13:這裡的「擋」指手動跑 rule-check 時回非零;它沒接進任何提交、推送掛鉤或 CI,推送時不會自動跑,要接另案處理)—**沒有會翻紅的樣本，那條規則可能從頭到尾是死的**。工具清單與座標見 [[Systems/linter精選目錄]]。

## Dart 橋接:讀不懂就失敗,不吐空結果（2026-09-14）

`lumos dart-sarif` 把 `dart analyze --format=json` 轉成 SARIF,接法跟另外兩支橋接一樣(專案 `.lumos/lint.json` 的 dart 棧:`dart analyze --format=json {LINT_FILES} 2>/dev/null | python3 scripts/lumos dart-sarif --out {LINT_SARIF_OUT}`)。

- **★跟 sqlfluff-sarif / stylelint-sarif 刻意不一樣:讀不懂就 rc2、不寫結果檔★**。那兩支讀不懂時吐一份零條告警的 SARIF;照上面那條宣告(錯誤訊息丟掉),dart 沒裝或沒跑起來時送進來的標準輸出是空的——照舊寫法會替一條根本沒跑的檢查報平安,正是新增告警閘 2026-09-13 修掉的假綠。不寫檔之後,閘讀到空檔判「跑不動」、放行並記帳。**形狀有任何一處不對也一樣**:清單裡混進看不懂的項目、欄位型別不對、前後混了別的字,一律當讀不懂(代碼審 r1 正確性席與外家席抓到原本會略過看不懂的項目、照樣報乾淨)。**那兩支的舊行為沒動**(有測試釘著「空輸入不崩、吐空結果」,改它們要另外評估;代碼審 r1 架構對齊席判這是正當的刻意差異)。
- **★編譯期錯誤不收★**(代碼審 r1 外家席,實測重現):閘的快照只有改動檔,改動檔 import 的其他檔、套件解析設定都不在裡面,dart 在新碼上會報「找不到函式/類別」。實測一個有依賴、有相對 import 的 Dart 套件:專案裡直接分析只有 1 條沒用到的變數,快照裡多出 1 條假的 `undefined_function`。所以轉換器丟掉 `type=COMPILE_TIME_ERROR` 的項目,這道閘對 Dart 只收警告、lint 規則與提示。
  - **★代價要講明:這道閘對 Dart 抓不到編譯錯誤★**(代碼審 r2 修正差異席實測):參數個數錯、型別不符、用了沒定義的名字這些真 bug,dart 也歸在編譯期錯誤這一類——新碼有這種錯,這道閘照樣判乾淨。編譯錯誤要靠建置與 CI(Flutter 專案本來就會跑)。另外解析不到的型別會被當成動態型別,依賴它的部分警告也可能報不出來。**Enzo 2026-09-14 裁:維持不收、文件講明**。
  - **補救量過沒用**:讓快照帶上 `pubspec.yaml` 與 `.dart_tool` 連結,外部套件(例如 collection)解析得到了,但專案自己其他檔的引用(`package:自己/…` 或相對路徑)照樣找不到,假錯誤照樣出來——而 Flutter 專案幾乎每支檔都會引用自己專案的其他檔。真要收編譯錯誤得靠「比對時放整份原始碼」,那是改所有語言共用的閘、專案越大越慢。
  - 回頭條件:第一個真 Flutter 專案接進來時,量一次 CI 有沒有跑建置/`flutter analyze`、這道閘漏掉的編譯錯誤有沒有在 CI 被接住;沒有 CI 建置的專案要另外評估放整份原始碼。
REVISIT:2026-12-14 還沒有真 Flutter 專案接進來的話,重看 Dart 這道閘該不該補整份原始碼(看有沒有人因為編譯錯漏進主線而回報)
- **路徑交給適配器的共用正規化**(代碼審 r1 架構對齊席:原本橋接層自己另寫一套):轉換器原樣放 dart 回報的絕對路徑;共用正規化這次補上「字面算不進專案時,兩邊換成真實路徑再算一次」——macOS 暫存目錄是符號連結(`/var` → `/private/var`),只比字面會算出一串 `../`。這條補在共用層,所有回報絕對路徑的工具都受益。同一支函式另認一種看起來像相對路徑的寫法:位置的開頭正好是「樹的絕對路徑拿掉開頭斜線」(字面、真實路徑、兩者拿掉開頭 /private 的寫法都算)時還原成相對樹的路徑;樹裡真的有一支檔的相對路徑就是那一整串時照原樣。SwiftLint 會這樣寫,為什麼與量到什麼見 [[Projects/閘認回少了開頭斜線的檔案位置_計劃]]。
- **冒煙檢查跟閘對齊**(代碼審 r1 整合席實測):`lumos lint-check --smoke` 原本把 `{LINT_FILES}` 字面原樣送出,讀不懂就失敗的工具會被判「跑不動」——照文件接好的 Dart 宣告驗收時現場翻紅。改成換成專案裡真的有的那個棧的檔(取前三支,還沒 git add 的也算)。
- **實跑**:Dart 3.13.3,臨時專案裡舊函式已有一個沒用到的變數、新函式再加一個——閘只擋新的那條;把 dart 拿出 PATH,閘判「環境不可用」而不是乾淨。
- **測試**:轉換與讀不懂的各種形狀 [test:t_dart_sarif_bridge];閘那一層用假的 dart(照真 dart 的輸出形狀)走完整條,CI 沒有 dart 也跑得到 [test:t_dart_gate_with_fake_analyzer];冒煙換檔(含還沒 git add 的檔,r2 修正差異席) [test:t_lintcheck_smoke_fills_lint_files]。
- 天花板:真 dart 端到端只在有 dart 的機器上跑(沒有時測試會印一行說沒驗到)。零真 Flutter 專案。`--out` 給到不存在的目錄時這支講清楚並 rc2(代碼審 r1 邊界席);另外兩支橋接同樣的寫法會丟追蹤訊息,閘一律用系統暫存檔路徑呼叫、碰不到,沒動。

## 複雜度當判準（2026-09-13）

> 白話：「這次改動有沒有把某支函式弄得太複雜」可以當閘，**而且不需要新程式**——各語言的檢查工具本來就有複雜度規則，全都吐同一種格式，這道閘本來就只擋新增的。

- **怎麼接**：在宣告裡把複雜度規則選進去（Python 的 ruff 是 C901＋門檻設定；Kotlin 的 detekt、Swift 的 SwiftLint、eslint 都有對應規則）。
- **舊債自動不追**：這個 repo 現況有 145 支函式超過門檻 10，**一條都不會擋**——它們在基準版就存在。只有「這次讓它跨過門檻」的才擋。實測第一次啟用就抓到當天新寫的一支（複雜度 15），舊的 145 支一條沒響。
- **★已知的缺口★**：指紋是「規則＋檔名＋命中處的程式碼片段」，而複雜度的命中點是函式定義那一行。所以**本來就超標的函式變得更複雜，指紋不變、抓不到**——這道閘擋的是「跨過門檻」，不是「變得更差」。要抓後者得比數字，那是另一件事。
- **為什麼複雜度在「沒有人類 review」的情況下仍然有代價**：代價鏈是「複雜 → 該測的地方觀察不到 → 測試寫到旁邊去 → 假綠 → 漏網」，這條鏈上不需要人。2026-09-13 當天三次寫出「只測輔助函式、沒測消費端」的假守衛，都是翻紅驗證才抓到；而撐過三輪設計審的那個洞（大檔沒有放行出口），要看出它得同時握住同一支函式裡相隔幾十行的兩段。
- **不要追整體比率**：用 SlopCodeBench 那套算法量這個 repo 的主程式，erosion 是 0.92（該文獻的人寫 repo 平均 0.31、agent 產出平均 0.68）；但拿掉最重的兩支只降到 0.89——**是全面的不是兩個熱點**（709 支函式有 239 支超過門檻，佔 92% 的質量）。追總分會逼出為了拆而拆的改動；該管的是「複雜 × 還在一直改」。(更正 2026-10-30:SlopCodeBench 是 arXiv 2603.24755,v1 與 v2(2026-05-07)的規模與比率全變:v1 是 20 題、93 個檢查點、2.2x,v2 是 36 題、196 個檢查點、2.3x 與 2.0x。0.31、0.68 兩版都查得到這兩個數值,但沒逐欄確認列名)

## 踩過的坑(2026-10-03)

- PITFALL:放行帳的規則與檔名欄一律空白,按規則統計放行比例無從算起(本 repo 2026-10-11 前的 283 筆全空、補不回來) [出處:Projects/世界解重新註解2026-10_技術棧知識_調研 核對] [根因:命令列只收指紋,寫入時寫死空字串;原本的測試直接呼叫內部寫入函式、沒走命令列,所以沒抓到] [修法:放行指令加選填的規則與檔名參數,閘門擋下時逐條印出已填好指紋、規則、檔名的放行指令;沒帶規則照樣放行但提醒] [test:t_lint_waive_cli_records_rule_and_file]
- PITFALL:改了函式定義那一行、或把既有程式碼搬進新函式,原本就有的舊告警(複雜度 12、沒有變數的 f 字串)會被新增告警閘當成這次新帶進來的,推送被擋 [出處:Projects/外部回應碼語意要有出處_計劃 推送時連擋兩次] [根因:指紋含命中那行的程式碼片段——複雜度的命中行是函式定義行,加一個參數就換指紋;搬進新函式縮排變了,片段也跟著變] [repro:把一行 `lines.append(f"固定字")` 從 A 函式搬到新函式 B 再推,閘會列 F541 為新增告警] [修法:搬家時順手把那條舊告警修掉;真的修不了才 lint-waive 並寫明是搬家造成]


## 逗號佔位符 {LINT_FILES_CSV}(2026-11-06,[[Projects/Android的detekt推送前真的擋_計劃]])

> 白話:detekt 的 `--input` 只收一個值、多檔用逗號分隔;舊的 `{LINT_FILES}` 把每支檔各自加引號、用空白串,兩支以上檔時 detekt 拒跑,閘當成環境問題放行——Android 專案的 detekt 推送前從來沒擋過。新增第二種佔位符,讓宣告自己說要哪種串法。

- **替換仍只有一處**:`_lint_cmd_with_files` 同時認兩種佔位符,在一次掃描裡換完(連續兩次字串替換時,第二次會重掃第一次換進去的路徑)。逗號那種把檔名用逗號串成一個值、整串交給 `shlex.quote`;多收一個選填的「命令執行目錄」,給了就把逗號串裡的絕對路徑改成相對它的路徑——專案所在目錄名含逗號時才不會被 detekt 拆錯。2026-12-23 起換檔名在執行入口做,一律給專案根([[Projects/小缺口第一批_計劃]] 範圍 1);本來就是相對路徑的不受影響。
- **辨認也只有一處**:「這條命令有沒有檔案佔位符(哪一種)」全走 `_lint_gate_covers`(新增告警閘、執行入口「沒換掉就不跑」、冒煙、規則索引、風險分級、detekt 宣告判定)。原本執行入口、冒煙、規則索引各自比字面,多一種佔位符就要改三處,這次一起收進那支。
- **不依工具名猜串法**:一條命令裡可能串兩個工具(例 `detekt … && ast-grep …`),在替換函式裡看到 detekt 就改用逗號,猜錯會壞另一個;所以做成宣告裡明寫的佔位符。
- **執行入口接住「參數太長」**:開程序時系統回 E2BIG(命令換完太長)原本是例外,一路漏到新增告警閘外層、整道閘例外放行;現在執行入口接住、回沒跑,並透過選填的 `fail_info` 告訴新增告警閘「是參數太長」,閘記成那條命令沒跑到並擋(判法在 [[Systems/pitfalls-code-loop]])。其他呼叫端不給 `fail_info` 也一樣回沒跑。
- 測試:替換 [test:t_lint_files_csv_substitution];六處都認 [test:t_lint_files_csv_recognized_everywhere];只准一處替換的守衛(白名單改成兩種佔位符都認) [test:t_lint_files_substitution_has_one_implementation]。
