---
type: system
status: doing
created: 2026-12-05
updated: 2026-12-24
responsibility: 負責 C# 選擇點的 ast-grep 規則包(規則、樣本)與 C# 告警規則包(`configs/ast-grep/csharp/`:接閘、覆核、停放三級的規則、設定與樣本;地基 4 條、資安 12 條、指標規則 1 條,資安與指標那 13 條全在停放級)、C# 型錄 checks-catalog.md 的內容與列號(含〈告警型錄〉的 SGC- 代號、〈資安涵蓋〉與它的〈沒檢查的〉,以及排在〈告警型錄〉之前的〈介面契約差異閘〉那一節的採用說明;那道閘本身的家是 contract-diff)、技能文件的〈資安分析器配方〉〈套件弱點稽核〉〈相依套件弱點掃描當資安證據〉〈秘密掃描〉〈污點分析(CodeQL)當資安證據〉(這四段掃描的完整做法在參考檔 `skills/csharp-idioms/security-scans.md`,設定配方在 `skills/csharp-idioms/security.md`,技能檔本體只留硬規則與指路)〈資安自寫規則〉〈指標當驗收證據〉〈效能證據怎麼留〉〈照假設檔寫查詢預算〉〈個資與外洩〉與測試範本(T1 端點授權、T2 資源擁有者,含 T2 的〈再收一種:破壞測試證據〉;T3 照假設檔寫查詢預算,是技能檔那一節的例子與指令細節、不是資安範本;T4 帳本與對帳的性質測試,是 cs-ledger、cs-recon 兩題指過來的範本,也不是資安範本;T5 並行請求的回應歸類) `skills/csharp-idioms/test-templates.md`,以及選擇點語言表 C# 那一列的說明;C# 業務情境題在 `skills/csharp-idioms/checks-catalog.md` 的〈情境決策表〉(表本身只給審查參考、不接閘;D-3、D-11、D-14 另由 C# 流程證據四題在推送前問);不負責型錄與告警包的自檢程式本身(在 kotlin規則包,共用自檢的 --choice-pack、--alert-pack 兩種參數模式)、不負責選擇點掃描與跑壞法的判定(在 guard-kill 與規格閘)、不負責回合結束鉤子與新增告警閘(在 回合結束寫法檢查 與 lint-new-gate)、不負責資安證據閘怎麼判分析器報告(在 安全證據閘)、不負責讀效能假設檔與對查詢次數上限的指令本身(在 效能假設檔)
aliases: []
about_code:
  - skills/csharp-idioms/checks-catalog.md
  - skills/csharp-idioms/SKILL.md
  - configs/ast-grep/csharp-choice/rules-arid/arid.yml
  - configs/ast-grep/csharp-choice/rules-choice/aor.yml
  - configs/ast-grep/csharp-choice/rules-choice/api.yml
  - configs/ast-grep/csharp-choice/rules-choice/lcr.yml
  - configs/ast-grep/csharp-choice/rules-choice/nul.yml
  - configs/ast-grep/csharp-choice/rules-choice/ror.yml
  - configs/ast-grep/csharp-choice/rules-choice/sbr.yml
  - configs/ast-grep/csharp-choice/rules-choice/uoi.yml
  - configs/ast-grep/csharp-choice/rules-syntax/error.yml
  - configs/ast-grep/csharp-choice/samples/api-guards.cs
  - configs/ast-grep/csharp-choice/samples/api.cs
  - configs/ast-grep/csharp-choice/samples/arid.cs
  - configs/ast-grep/csharp-choice/samples/broken.cs
  - configs/ast-grep/csharp-choice/samples/choice.cs
  - configs/ast-grep/csharp-choice/samples/error.cs
  - configs/ast-grep/csharp-choice/sgconfig.yml
  - configs/ast-grep/csharp-choice/samples/choice-batch2.cs
  - scripts/lumos
  - configs/ast-grep/csharp/sgconfig.yml
  - configs/ast-grep/csharp/sgconfig-review.yml
  - configs/ast-grep/csharp/sgconfig-unwired.yml
  - configs/ast-grep/csharp/rules/cs-empty-catch.yml
  - configs/ast-grep/csharp/rules-unwired/cs-async-void.yml
  - configs/ast-grep/csharp/rules-unwired/cs-task-result.yml
  - configs/ast-grep/csharp/rules-unwired/cs-transactionscope-suppress-in-async.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-addauthorization-without-fallbackpolicy.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-cert-validation-disabled.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-config-flag-false.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-cors-any-origin-with-credentials.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-http-endpoint-literal.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-minimal-endpoint-without-authorization.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-open-redirect-nonliteral.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-read-token-no-validation.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-signature-validator-returns-token.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-tvp-literal-signing-key.yml
  - configs/ast-grep/csharp/rules-unwired/cs-auth-useauthorization-without-prior-useauthentication.yml
  - skills/csharp-idioms/test-templates.md
  - configs/ast-grep/csharp/rules-unwired/cs-metriccollector-null-scope.yml
  - skills/csharp-idioms/security-scans.md
  - configs/ast-grep/csharp-choice/samples/choice-batch3.cs
  - skills/csharp-idioms/analyzer-recipe.md
  - skills/csharp-idioms/security.md
  - skills/csharp-idioms/performance.md
  - skills/csharp-idioms/choice-points.md
tags:
  - type/system
  - status/doing
  - scope/stack-knowledge
summary: |-
  WHY:C# 的選擇點表放在 C# 慣例 skill 的資料夾、語法樹規則另放一個規則包目錄,讀表與自檢共用 [[Systems/kotlin規則包]] 那支自檢程式(帶參數);C# 專屬的資料(比較列排第一的對照表)放語言表、當參數傳進去,不寫進那支自檢程式 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 4] [因:類別、錨點、型別前提的詞表兩個語言本來就共用,另抄一份自檢會變成兩套實作;自檢程式載入時若去讀 C# 的表,C# 表壞會連 Kotlin 的情境題一起壞] [不選:替 C# 另寫一支自檢程式;把 C# 的對照表寫進自檢程式] [test:t_cs_choice_catalog_selfcheck]
  WHY:語言表只放選擇點這條鏈專用的東西(型錄、規則包、列號前綴、文字編輯的語法、C# 跑法要帶什麼、要不要暖身、錯誤行樣式);測試工具通用的讀法(骨架指令、跑過幾支、環境缺件)留在以 profile 為鍵的表,副檔名由 profile 表衍生、不另寫 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 1,設計審架構席要求說明落在這一篇] [因:接手的人找「某個測試工具的輸出怎麼讀」只去 profile 表、找「選擇點對某個語言怎麼做」只來語言表;同一份資料兩處各寫一份會漂] [不選:語言表另寫副檔名與輸出讀法] [test:t_cs_choice_lang_table]
  WHY:C# 的列號前綴用 CS-(選擇點)、CA-(乾節點),跟 Kotlin 的 C-、A- 不重疊 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 2、4 與〈實務隱患〉資料遷移] [因:掃描輸出靠前綴分選擇點、乾節點與表壞;治理帳的壞法事件不加語言欄,依列號分組的統計靠前綴才不會把兩個語言併成同一列;舊版工具讀到 CS- 只是排到最後、不會出錯] [不選:兩個語言共用同一組前綴、帳上另加語言欄(要改帳的形狀)] [test:t_cs_choice_mixed_langs]
  WHY:第一批只收 47 列選擇點加 3 列乾節點(運算子、空值、刪陳述與通用的 API 兄弟寫法);後端業務寫法另開 [[Projects/CSharp型錄與業務選擇點_計劃]](第二批收 22 列;第三批 [[Projects/CSharp選擇點第三批_計劃]] 收 45 列,選擇點表現在共 114 列),型別敏感的互換留之後的批次 [出處:[[Projects/CSharp選擇點回指_計劃]]〈為什麼〉與〈不做〉] [因:引擎改動碰推送閘、要高風險審查,型錄是內容、量大而風險型態不同,合在一起一輪審不完;C# 這一版不做合批編譯,編不過的壞法每筆都要人處置,所以實測會編不過的幾組先不收] [代價:第一批時冪等、補償、對帳捨入這類業務選擇沒有壞法可挑(第二批補了對帳捨入,其餘幾類見那份〈不做〉)]
  WHY:第二批業務寫法的收列標準照 Kotlin 型錄第三批:兩種寫法都合法、編得過、測試分得出,哪一個對取決於業務,每列寫要問作者的業務問題;另加一道:每列要在開工前硬門經引擎套上壞法、建置、被測試殺掉才收 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈為什麼〉、〈開工前硬門〉] [因:永遠只有一邊對的寫法存活也問不出業務題,歸靜態告警;沒經引擎實跑的列收進來就是帶著推定上線] [不選:照草案 37 列全收] [test:t_cs_choice_biz_rows_wellformed]
  WHY:冪等、補償、訊息重送、快取一致不收成選擇點列,寫成型錄〈情境決策表〉D-1 到 D-16 只給審查參考、不接閘 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈不做〉、範圍 6] [因:這幾類錯在整段流程或兩行的先後,沒有換一個字就變成另一種合法行為的單行寫法;推送前的情境題閘只讀 Kotlin 型錄,C# 要接得另做一條鏈] [不選:硬收成選擇點列;替 C# 另做情境題鏈] [代價:這四類只靠審查與之後的測試守衛] [status:superseded] [被取代:[[Projects/CSharp流程證據門檻_計劃]]]
  WHY:型錄〈情境決策表〉本身仍只給審查參考、不出題、不接閘;其中 D-3、D-11、D-14 的情境改由 C# 流程證據四題(cs-dedupe、cs-compensate、cs-comprerun、cs-timeoutdone)在推送前問、證據只收測試;D-2(outbox)與 D-10(伺服端冪等鍵)仍只靠審查 [出處:[[Projects/CSharp流程證據門檻_計劃]]] [因:重送、補償、逾時重做的錯只有跑起來才看得到,借既有棧別檢核題通道就能問,不用另做情境題鏈] [不選:替 C# 另做切段盲判的情境題鏈;D-2、D-10 一起出題(觸發字與題目另案)] [test:t_cs_situations_content_only] [test:t_cs_flow_evidence_triggers]
  WHY:JWT 驗證旗標、整個 `[Authorize]` 拿掉、拿掉 `.RequireAuthorization()`(CS-57 空號)、非同步延續換 `Suppress` 歸靜態告警;catch 裡裸 `throw;`、`ClockSkew` 不收;取消權杖換 `default`、`UtcNow` 與 `Now` 互換緩收;`Trim` 整個呼叫拿掉、帶比較器的 `Distinct(…)` 拿掉(不帶引數的 `Distinct()` 第三批走過開工前硬門、收成 `CS-104`)與 `WhenAll`↔`WhenAny`、`Add`↔`TryAdd` 這版不收 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈不做〉、〈舊否決比對〉] [因:關掉驗證沒有合法的另一邊;裸 throw 與取消權杖最常見的形狀編不過(CS0161、CS0121);ClockSkew 是連續數值問不出業務題;UtcNow 與 Now 在 UTC 的 CI 上多半存活;最後四項沒經開工前硬門] [不選:照收再靠放行處置]
  WHY:EF Migrate 五列(CS-49、CS-66、CS-69、CS-70、CS-71)這次不收 [出處:設計審通過後,編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核;r3 資源併發席引微軟 EF Core 9 破壞性變更 https://learn.microsoft.com/en-us/ef/core/what-is-new/ef-core-9.0/breaking-changes(這份沒開原頁、沒實跑)] [因:用 `Database.Migrate()` 建庫的專案,這五列的壞法讓模型跟遷移快照不符,EF Core 9 起 Migrate 丟例外,所有測試都會「殺掉」它;殺掉的原因是建庫失敗、不是業務測試守住,殺掉又以(檔, 行指紋)永久沿用,給的是假的安全感,比不收還糟] [不選:照收加型錄使用提醒、收窄(型錄說明段加前提)] [代價:刪除行為、唯一索引、併發權杖這幾類業務題不再被選擇點問到;重評見〈不做〉`REVISIT:2027-03-31`]
  WHY:CS-52、CS-55 在運算式本體(`=> …`)或 lambda 本體、而且接收者不是另一個呼叫時不收;CS-53 的接收者限定是識別字或不含呼叫與 `await` 的成員存取 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]] 範圍 3、〈不做〉第四條] [因:拿掉呼叫後剩不能當陳述的運算式(CS0201),跟已排除的「呼叫自己是一整句」同一種毛病,同一判法延伸只多兩道排除、不改引擎、不碰第一批;CS-53 接收者是呼叫或 `await` 時刪整句會連請求一起刪,殺掉的原因變成沒送請求] [不選:寫成已知限制交人放行] [代價:回傳值的運算式本體也一起不挑(少挑)] [test:t_cs_choice_biz_expr_body]
  WHY:第二批的規則照類別進既有的 `api.yml`、`sbr.yml`,樣本收成一支 `choice-batch2.cs`,不按業務主題分新檔、不插進既有樣本 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]] 範圍 1] [因:Kotlin 第三到第五批的業務列也全進 api.yml;樣本的行指紋與標記比對看那一行與前後各兩行,插進既有樣本會動到既有標記] [不選:w44 差異的六支業務主題規則檔與樣本] [test:t_cs_choice_biz_samples]
  PITFALL:需要運算元的列只寫「節點種類加正則」時命中位置一樣、卻不回傳運算元,那一列悄悄產不出候選;寫成裸樣式則整包規則被語法樹工具拒收 [出處:[[Projects/CSharp選擇點回指_計劃]]〈實測〉1 與範圍 4] [根因:C# 的裸運算式不是合法的頂層程式,樣式要帶外框程式才剖得出來] [修法:一律用帶外框程式的樣式加選擇器寫;自檢擋命中沒帶回運算元的列] [test:t_cs_choice_catalog_selfcheck]
  PITFALL:條件存取那一列沿用 Kotlin 的錨點時產不出任何候選,而且沒有警告 [出處:[[Projects/CSharp選擇點回指_計劃]] 設計審第三輪] [根因:C# 的規則命中的是整個條件存取運算式,沒法直接命中問號加點那兩個字元] [修法:另立「條件存取符」錨點,從接收者結尾往後找第一個問號加點、原地換掉;中間夾註解時定位不到、不產生候選,自檢會回報] [test:t_cs_choice_edits]
  PITFALL:專案把警告或分析器升成錯誤時,幾種形狀的壞法編不過:可空警告當錯誤時 CS-50、CS-51、CS-67、CS-68 各一個候選(CS8619、CS8602);`q = q.Include(x => x.L);` 拿掉剩 `q = q;`(CS1717),同形有 CS-48、CS-64、CS-65、CS-52 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈不做〉第二條,cf 探針實測] [根因:C# 這一版不做合批編譯、不自動換候選,挑到會編不過的候選就整行跑不出結果] [修法:記成「壞法編不過」交人放行,不改規則;型錄說明段寫明「警告當錯誤」的形狀與放行寫法] [test:t_cs_choice_biz_rows_wellformed]
  PITFALL:列舉成員寫在 switch 的標籤或分支樣式上、兄弟成員也在同一個 switch 時,CS-61、CS-62、CS-63、CS-75 換了會編不過(CS8510;重複的 case 標籤是 CS0152) [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈不做〉第三條,cf 探針實測 CS8510] [根因:規則只認成員存取、不看是不是在 switch 標籤裡;要收窄得連同族的第一批 CS-41 到 CS-44 一起改] [修法:寫進型錄已知限制,記成壞法編不過交人] [test:t_cs_choice_biz_rows_wellformed]
  PITFALL:等價的壞法會存活:CS-62 在外面沒有交易時(最外層)、CS-50 換 `SingleOrDefaultAsync` 與 CS-67 換 `SingleAsync` 用在主鍵查詢時,行為跟原寫法相同 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈實務隱患〉等價與存活的處置成本] [根因:語法樹沒有型別與執行情境,分不出外層有沒有交易、查詢條件是不是主鍵] [修法:放行理由寫「等價」;型錄那幾列「為什麼行為不同」欄寫明] [test:t_cs_choice_biz_rows_wellformed]
  WHY:乾節點 CA-1 認 Serilog 記錄呼叫看語法樹欄位(成員名、接收者、最多四段 ForContext 呼叫鏈,`Write` 要第一個引數是 `LogEventLevel` 的成員,可帶命名空間),不用整段字面正則;`Write(level, …)`、`Write(logEvent)`、五段以上的鏈不收,方向是多挑 [出處:代碼審 code-CSharp選擇點回指b r3 u1、b3(governance/review-reports/code-CSharp選擇點回指b/r3-intake.md);取捨與事故經過的 PITFALL 依認家規則放在 [[Systems/規格閘]]] [因:字面正則對巢狀泛型、兩層括號、字串裡的分號與右括號、鏈中間的註解都會漏;語法樹沒有型別,分不出變數等級的 Write 是不是 Serilog] [不選:遞迴的工具規則(500 段以上的鏈讓 ast-grep 0.51.2 堆疊溢位、整批掃描失敗,2026-12-07 實測);把 Write 一律算記錄(會蓋掉 log.Write(stream) 這類寫檔呼叫)] [test:t_cs_choice_fix6_serilog_arid_structure]
  SEE:[[Projects/CSharp選擇點回指_計劃]] [[Systems/kotlin規則包]] [[Systems/規格閘]] [[Systems/guard-kill]] [[Systems/test-profile-multiplatform]]
  RULE:C# 告警規則包的停放級或覆核級規則,樣本外誤報一成以下而且判到 10 處以上才升接閘;接閘級量到誤報超過一成就降回停放 [依據:審計] [since:2026-12-07] [retire:when-gone:configs/ast-grep/csharp/sgconfig.yml] [confirmed:2026-12-07] [applies:configs/ast-grep/csharp/] [出處:[[Projects/規則包覆核兩級接新增告警閘_計劃]] d3;[[Projects/CSharp規則包地基與回合結束檢查_計劃]] 範圍 3]
  WHY:C# 告警規則包首批四條只把 cs-empty-catch(SGC-1)放接閘,async void(SGC-2)、.Result(SGC-3)、交易 Suppress(SGC-5)三條停放 [出處:[[Projects/CSharp規則包地基與回合結束檢查_計劃]] 範圍 3、要人裁第 2 項 A 案] [因:空 catch 是唯一在樣本外量過、調參後命中都是真空 catch 的;另三條不是誤報多(.Result 抽 14 筆幾乎全是同名屬性)、就是還沒量過] [不選:四條全接閘(冤枉人);四條全停放(第一版接上卻一條都不擋)] [代價:新版空 catch 規則只抓一般型別,落地後要重量(REVISIT 2027-03-05)] [test:t_csharp_rulepack_samples]
  PITFALL:規則包某一級的設定指到不存在的規則目錄時,ast-grep 報錯結束(rc 6)、整次掃描沒有結果;目錄在、沒有規則檔才回 0 筆 [出處:[[Projects/CSharp規則包地基與回合結束檢查_計劃]]〈實測〉P4] [根因:ast-grep 0.51 的 ruleDirs 要目錄存在,git 又不留空目錄,新 clone 的覆核級目錄會不見] [修法:空的級別目錄放 .gitkeep(rules-review/.gitkeep);自檢把掃描失敗當問題、不當 0 命中] [test:t_csharp_rulepack_unwired_dir]
  PITFALL:消費專案 lint.json 宣告 C# 包的 sgconfig-unwired.yml 或 sgconfig-review.yml 也會通過回合結束的白名單,停放級規則就被接上閘 [出處:[[Projects/CSharp規則包地基與回合結束檢查_計劃]] 範圍 4、要人裁第 5 項] [根因:白名單只看 --config 在工具鏈 configs/ast-grep/ 底下,不看是哪一份設定(Kotlin 包也一樣)] [修法:技能檔範本只給 sgconfig.yml、文件寫明不要接另兩份;改閘要兩包一起,現況由測試釘住] [test:t_lint_new_allowlist_csharp_same_dir_configs]
  PITFALL:規則層 ignores 用目錄名(**/obj/**、**/bin/**)時,專案放在祖先目錄叫 bin 或 obj 的地方,整條規則一筆都不報、閘靜默放行 [出處:代碼審 code-CSharp規則包地基 r1 c1(governance/review-reports/code-CSharp規則包地基/r1-intake.md)] [根因:ast-grep 拿整條路徑比 glob,回合結束檢查傳的是絕對路徑,每一層祖先目錄都會被比] [修法:ignores 只列產生碼的檔名(Roslyn 認產生碼的檔名慣例加 SDK 寫進 obj/ 的兩種),建置資料夾靠消費專案的 .gitignore;ast-grep 的 glob 分大小寫,designer 兩種寫法都列] [test:t_csharp_rulepack_ignores_filename_only]
  REVISIT:2027-06-07 C# 告警包規則數破百時,自檢改成每級掃一次整個樣本目錄再按規則分組(現在每條規則各開一次 ast-grep,300 條 39 秒)
  WHY:第一批 11 條資安規則(cs-auth- 開頭)全部放停放級、不接閘;清單型的 SGC-11 也放停放級、嚴重度 info,不放覆核級 [出處:[[Projects/CSharp資安靜態檢查_計劃]] 範圍 2,2026-12-08 裁定] [因:樣本外還沒有一條量到升級線;清單型連正確寫法也會列出來,帶著已知誤報樣本搬進接閘級或覆核級,共用自檢各報 3 個問題(計劃〈實測〉八的 M4、M5 實跑)] [不選:清單型放覆核級——自檢不准覆核級命中任何好例] [test:t_csharp_rulepack_security_levels]
  WHY:收下沒簽章權杖的規則(SGC-26)只抓 RequireSignedTokens = false,放停放級;ValidateIssuerSigningKey = false 不寫規則 [出處:[[Projects/資安檢查補三個缺口_計劃]] 範圍 3] [因:實跑只有前者會收下沒簽章的權杖,後者就是預設值、錯的金鑰照擋;樣本外 64 個專案各看一處有 8 處不該報(12.5%),超過一成] [不選:剔掉測試檔與同作者複製品把誤報壓到一成以下再接閘——那是看了答案再挑母體] [代價:量完後又改成報得更多(有解密金鑰也報、SAML 與 JWT 同檔也報),沒有重抽,升級前要重量] [test:t_csharp_unsigned_token_rule]
  PITFALL:有解密金鑰就當成「只解密的權杖」而不報,會放過真漏洞 [出處:[[Projects/資安檢查補三個缺口_計劃]] 設計審第一輪] [根因:以為沒有那把金鑰就造不出權杖,沒實跑;不要求簽章時,沒簽章也沒加密的權杖一樣被收下] [觸發:替這類規則加「不報」的條件] [不適用:另給 SignatureValidator 時函式庫改走那支委派,寫得對不對由 SGC-14 管] [修法:每個不報的條件先拿真函式庫跑一次攻擊者的權杖] [test:t_csharp_unsigned_token_rule]
  RULE:資安自寫規則要離開停放級,除了上面那條「樣本外判到 10 處以上、誤報一成以下」,還要先備齊四件:逐項拿掉規則條件的改壞證據(每拿掉一個比對樣式、正規式選項或結構條件,都有一支樣本變紅)、規則檔頭每一項已知漏各有一支 known-miss- 開頭的壞例樣本並釘 0 命中、帶已知誤報樣本的先收窄到樣本不中再重量、要進回合結束檢查的先量掃描秒數(三萬行的平坦檔與單句一萬層的長鏈各只跑那一條,都要在 2 秒內) [依據:審計] [since:2026-12-08] [confirmed:2026-12-08] [retire:when-gone:skills/csharp-idioms/checks-catalog.md::cs-auth-]
  WHY:資安規則「逐項拿掉規則條件」的改壞證據在停放時不做、升級前才做 [出處:[[Projects/CSharp資安靜態檢查_計劃]] 2026-12-08 裁定採乙] [因:升級前要重量樣本外,那時規則形狀還會動,現在補的證據到時要重做;SGC-8、SGC-10 這一版改了規則本體,所以已經先做] [不選:這一版就把 11 條都補齊]
  PITFALL:帶已知誤報樣本(review-fp- 開頭)的規則搬進接閘級或覆核級,共用自檢就不過 [出處:[[Projects/CSharp資安靜態檢查_計劃]]〈實測〉八、十] [根因:自檢不准接閘級與覆核級命中任何好例,已知誤報樣本也算好例] [repro:把 cs-auth-minimal-endpoint-without-authorization.yml 搬進 rules/ 跑共用自檢,3 個問題] [修法:先把規則收窄到樣本不中、樣本改名成一般好例、重量樣本外] [影響:SGC-11、13、15、17、18、26 六條照現在的形狀沒有直接升級的路;SGC-13 的設定鍵名誤報是其中一例,清單型的 SGC-11 收窄不了就留在停放]
  PITFALL:SGC-10 的原型抓 AllowAnyOrigin() 配 AllowCredentials(),每一次命中都不是真問題 [出處:[[Projects/CSharp資安靜態檢查_計劃]] 設計審第一輪] [根因:寫規則時只讀了文件的警告句、沒實跑;這種寫法框架建政策時就丟例外,服務起不來] [修法:只留判斷一律回 true 的 SetIsOriginAllowed 配 AllowCredentials()] [防回歸:好例 FrameworkRejectsAnyOrigin.cs(共用自檢要求好例 0 命中),t_csharp_rulepack_security_rules 另釘它 0 命中]
  WHY:技能文件的負向斷言(提到覆核或停放設定檔的子句要帶否定詞、json 範本不准指到那兩份設定、提到 obj/ 或 bin/ 要同時提 .gitignore)只當一張列得出來的黑名單,不宣稱擋得住所有矛盾 [出處:[[Projects/CSharp資安靜態檢查_計劃]] 2026-12-08 裁定第 9 項] [因:原型五種改壞抓到四種,同一個子句裡接相反的話擋不到] [不選:只留整句釘——另起一句說可以接停放級時照綠] [test:t_csharp_idioms_skill_no_contradiction]
  WHY:指標規則 cs-metriccollector-null-scope(SGC-4,抓測試裡收集器範圍傳 null)放進這一包的停放級,而且只當提醒、不打算升級進閘 [出處:[[Projects/CSharp_OpenTelemetry指標條款_計劃]] 範圍 4、〈已裁定〉1 與 4(編排者依使用者授權代裁,待使用者複核)] [因:樣本外命中數是 0;官方允許刻意聽靜態全域 Meter 時傳 null,規則分不出這種正當用法;它只對測試碼有意義,而回合結束檢查預設不掃測試路徑,為一條規則改路徑規則不划算] [不選:另開一包放測試寫法規則;為它改回合結束檢查的路徑規則;放進 test-guard——test-guard 判的是斷言敷不敷衍,這條抓的是測試之間互相汙染,不是同一件事] [test:t_csharp_rulepack_unwired_dir]
  PITFALL:抓「建構式第一個參數是 null」用樣式寫法時,13 種寫法只抓到最基本的 1 種,具名參數、完整命名空間、目標型別 new 都漏,而且沒有任何警告 [出處:[[Projects/CSharp_OpenTelemetry指標條款_計劃]]〈實測〉二] [根因:ast-grep 的樣式比的是整段語法形狀,引數換成具名或型別多一段命名空間就不是同一個形狀] [修法:按語法節點比對(建構運算式與目標型別 new 各一支,引數認位置與具名)] [test:t_csharp_rulepack_metriccollector_null_scope_shape]
  WHY:技能檔〈指標當驗收證據〉的範例用下單管道(channel)當標籤,不用付款方式 [出處:[[Projects/CSharp_OpenTelemetry指標條款_計劃]]〈實測〉三、〈已裁定〉6] [因:範例條款裡的收費字眼會命中規格閘收費類的關鍵字,把寫這種條款的計劃判成風險高] [不選:沿用實驗當時的付款方式標籤] [test:t_csharp_idioms_metric_clause_section]
  REVISIT:2027-03-05 照 [[Projects/CSharp_OpenTelemetry指標條款_計劃]] RETIRE-IF 的量法量 cs-metriccollector-null-scope 的樣本外命中與誤報,數字寫回這一篇;到 2027-06-05 仍湊不到 20 筆就刪規則、只留文件
  WHY:第 5 層的效能只在技能檔寫〈效能證據怎麼留〉一節,不建 BenchmarkDotNet 或 k6 這類比毫秒的比對工具;查詢次數對上限的檢查另見 [[Systems/效能假設檔]] [出處:[[Projects/CSharp效能證據_計劃]]〈為什麼〉與〈已裁定〉1(編排者依使用者授權代裁,待使用者複核)] [因:推送前證據不收毫秒只收次數的裁定仍成立;後端沒有固定的量測機器,共用 CI 上的時間不可比;最常見的效能事故 N+1 能用查詢次數寫成一般測試] [不選:仿 Android 的基準比對指令做一支讀 BenchmarkDotNet 結果檔的比對] [test:t_csharp_idioms_perf_evidence_section]
  PITFALL:只斷言查詢結果的測試,把一道批次查詢改回逐筆(N+1)照樣全綠 [出處:[[Projects/CSharp效能證據_計劃]]〈實測〉一] [根因:兩種寫法回傳的資料一模一樣,只有送出的命令數不同] [修法:測試掛命令攔截器數命令,同一支跑兩種資料量並斷言次數相同] [test:t_csharp_idioms_perf_evidence_examples]
  WHY:SonarAnalyzer.CSharp 不要用 [出處:[[Projects/CSharp新專案起點就擋得住_計劃]] 2026-12-30 Oreo 代裁,待主人複核;https://www.sonarsource.com/license/ssal/] [因:授權不准把它的輸出交給 AI 解讀,而我們的流程就是 AI 讀告警] [不選:只給人看——推送前的告警一定會進 AI 的視野] [代價:浮點互比相等、時間沒指定種類兩個洞沒有分析器補] [test:t_csharp_skill_security_wiring_notes]
  WHY:新的 C# 專案遇到有已知漏洞的套件會擋,翻掉 2026-12-08「套件公告先只提醒」;既有專案照舊 [出處:[[Projects/CSharp新專案起點就擋得住_計劃]] 2026-12-30 Oreo 代裁,待主人複核] [因:當時不確定新公司的情況;現在是從零做自己的產品,而且查漏洞不用另裝工具] [不選:還原時就讓它失敗——放行沒有理由與到期日可寫] [test:t_vuln_blocks_known]
  WHY:C# 的相依套件弱點掃描改成要做:技能檔教套件稽核開全部模式(只提醒)與 OSV-Scanner 掃鎖檔登記成相依掃描證據;這一份全是文件與範本;會擋的套件漏洞閘是後來另做的([[Systems/套件漏洞閘]],新的 C# 專案預設開,既有專案照舊只提醒) [出處:[[Projects/CSharp資安第三方掃描_計劃]] 範圍 1、2;使用者 2026-12-08 裁定 C# 資安可用既有的第三方掃描工具、套件公告先只提醒] [因:威脅類別表的「供應鏈」本來就要相依掃描證據,C# 專案只能走人工替代;實測 net9.0 以下的專案預設看不到間接相依的公告] [不選:維持主線資安計劃原本的不做;預設就把高風險公告升成錯誤——使用者裁先只提醒,要擋的寫法列為選用] [test:t_csharp_idioms_nuget_audit_recipe]
  WHY:不接 Semgrep 社群版,SecurityCodeScan 從可選改成不建議 [出處:[[Projects/CSharp資安第三方掃描_計劃]]〈不做〉與〈依據來源〉] [因:Semgrep 官方寫社群版對 C# 只有單一函式內的污點分析、框架類的付費規則在社群版不回報結果,跟既有的自寫規則重疊大;SecurityCodeScan 最新版是 2022 年 9 月、之後四年沒有發版;已經裝了的不必急著移除,要移除就單獨一筆提交(拿掉分析器時閘不擋也沒有提醒)] [不選:兩個都列成可選讓專案自己試——沒人驗過的工具寫進配方會被照抄] [test:t_csharp_idioms_nuget_audit_recipe]
  WHY:污點分析(CodeQL)只在專案自己把它列進核可工具清單、並在決策紀錄寫明授權依據時才跑;沒列就不跑、結果裡寫「污點分析沒跑」;只放 CI 或手動,不放推送前與回合結束 [出處:[[Projects/CSharp資安第三方掃描_計劃]] 範圍 3;使用者 2026-12-08 裁定先接、沒有授權就不跑] [因:隨工具附的授權條款只開給開源程式庫或有付費 GitHub Advanced Security 授權的,AI 判斷不了專案有沒有授權;兩萬行的專案建資料庫加分析約兩分鐘、記憶體高點約 5 GB] [不選:一律跑;由工具鏈替專案判斷是不是開源] [test:t_csharp_idioms_codeql_evidence]
  PITFALL:目標框架 net9.0 以下的專案,套件稽核不報別的套件帶進來的間接相依的公告,還原照樣乾淨、沒有任何提示 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第一節] [根因:套件稽核的模式在目標 net10.0 以上才預設看全部相依,以下預設只看直接引用的套件] [修法:在 Directory.Build.props 開全部模式] [test:t_csharp_idioms_nuget_audit_recipe]
  PITFALL:乾淨專案的 OSV-Scanner 報告餵資安證據閘被判「覆蓋沒證明」,明明掃過卻登記不成 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第二、五節] [根因:預設的 JSON 輸出只列有弱點的套件,乾淨時一個套件都不列,閘數到 0 個套件] [修法:當覆蓋證明的那份 JSON 加全部套件的旗標] [test:t_csharp_idioms_dependency_scan_evidence]
  PITFALL:沒有鎖檔的專案把專案檔或資料夾交給 OSV-Scanner,它說乾淨、結束碼 0,但只讀了直接相依;間接相依帶進的弱點被當成掃過,資安證據閘(家是 [[Systems/安全證據閘]])的覆蓋證明數到的套件數不是 0、也擋不住 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第二節] [根因:工具讀得到專案檔但不解析間接相依,也不讀還原產生的資產檔,而且不報錯] [修法:先開鎖檔,兩道指令都明指鎖檔;沒鎖檔算沒檢查] [test:t_csharp_idioms_dependency_scan_evidence]
  PITFALL:範本 T2 的斷言用了 Assert.True、Assert.False 或帶自訂訊息時,漏檢查的測試照樣會紅,但資安證據閘判成「不是斷言造成的失敗」,看的人會往環境問題查 [出處:[[Verification/2026-12-08_CSharp個資補強實跑]] 第二節] [根因:資安證據閘(家是 [[Systems/安全證據閘]])靠失敗訊息開頭認斷言失敗,xUnit 對不帶訊息的 True、False 寫出的開頭沒有冒號,帶自訂訊息時只剩自訂那句,都對不上] [修法:範本只用實測認得的九個斷言、不帶自訂訊息] [test:t_csharp_idioms_privacy_section]
  PITFALL:收破壞測試證據時報告檔找不到或被拒收:記錄器的相對路徑落在測試專案資料夾,收證指令的報告路徑卻是相對於下指令那一層,兩邊照同一個寫法就對不上;上一次的報告檔沒刪也會被拒收 [出處:[[Verification/2026-12-08_CSharp個資補強實跑]] 第三節] [根因:兩個路徑的起點不同,而且收證工具只收新產生的報告] [修法:記錄器那邊只寫檔名、收證那邊帶測試專案資料夾,每個階段先刪報告檔] [test:t_csharp_idioms_t2_kill_evidence]
  PITFALL:用 NUnit 或 MSTest 的專案,漏檢查時被說成「不是斷言造成的失敗」(實測:這兩家的失敗訊息閘一支都不認);全綠報告能否登記、破壞測試證據能否收是從判法推的、未實跑,推得收不起來、物件授權類補不齊最低證據 [出處:[[Verification/2026-12-08_CSharp個資補強實跑]] 第三節] [根因:資安證據閘(家是 [[Systems/安全證據閘]])靠失敗訊息開頭認斷言失敗,這兩家經同一個記錄器寫出的訊息一支都對不上] [修法:範本 T2 寫明只對 xUnit 成立;放寬閘的判法另開 Issue,待開] [test:t_csharp_idioms_t2_kill_evidence]
  PITFALL:多專案方案照單一鎖檔的範例只給 OSV-Scanner 一支鎖檔,它說沒有問題、結束碼 0,另一個專案完全沒掃;鎖檔比專案檔舊時也一樣說乾淨 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 6.2 節;設計審第一輪邊界席、回滾席、威脅席、整合席] [根因:鎖檔是每個專案各一支,工具只掃給它的那幾支;一般的還原會安靜改寫鎖檔,沒提交的話版控裡是舊的;資安證據閘的覆蓋證明只數套件數,數得到就過(閘的家是 [[Systems/安全證據閘]])] [修法:列舉每支鎖檔各給一個 -L、列舉結果寫進環境說明;掃之前先用鎖定模式還原,失敗算沒檢查;鎖檔與專案檔同一個提交] [test:t_csharp_idioms_dependency_scan_evidence]
  PITFALL:專案開了警告當錯誤時,照配方開套件稽核的全部模式會讓還原直接失敗,不是只提醒 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 6.1 節;設計審第一輪邊界席、回滾席、整合席] [根因:稽核警告 NU1901 到 NU1904 會被警告當錯誤升成錯誤,低、中風險的也算] [修法:在同一處把這四個代號加進不當錯誤的清單;專案檔自己設這份清單時要帶上既有值,不然會蓋掉上層的排除;有沒有被當成錯誤用正向對照看,讀屬性看不到只在 Release 開的與命令列旗標開的] [test:t_csharp_idioms_nuget_audit_recipe]
  PITFALL:根目錄的建置設定檔開了套件稽核全部模式,子資料夾另有一份設定檔時,子資料夾裡的專案沒生效,還原 0 條稽核警告、也沒有任何提示 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 6.1 節;設計審第一輪邊界席] [根因:MSBuild 從專案資料夾往上找,找到第一份設定檔就停,不會再往上讀] [修法:寫進離專案最近的那一份,或在較近那份開頭匯入上一層;每個專案資料夾做一次正向對照(讀屬性印 all 不代表稽核在作用,見下面講正向對照的那一行)] [test:t_csharp_idioms_nuget_audit_recipe]
  PITFALL:gitleaks 有四種情形(設計審第二輪另實測到三種,見下面講合併提交的那一行)是掃了幾筆、沒有洩漏、結束碼 0,其實少掃:範圍 A..B 不含 A 那一筆;淺層 clone 只有抓回來的那幾筆;repo 根自帶的設定檔放行了整個路徑;資料庫連線字串裡的密碼預設規則常認不得 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 6.3 節;設計審第一輪邊界席、威脅席] [根因:範圍是原樣傳給 git log 的;淺層 clone 連 git 自己數的提交數也只有那幾筆;被掃目錄根的設定檔會自動載入而且一般輸出不提;預設規則沒有專門認連線字串的,靠通用規則的關鍵字與亂度] [修法:第一次掃不帶範圍;掃了 0 筆算沒掃(筆數不要求等於 git 數的提交數:合併與空提交本來就不算);先看是不是淺層;設定檔的放行要有人看過;連線字串另加自訂規則或靠審查] [test:t_csharp_idioms_secret_scan_howto]
  PITFALL:相依掃描或 CodeQL 的報告裡有弱點、但那個編號沒寫進證據的宣告規則時,資安證據閘照樣判合格;照套件稽核印的 GHSA 編號宣告則被判未校準 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 6.5 節;設計審第一輪正確性席、整合席、威脅席] [根因:閘只拿宣告的規則去對報告,沒宣告的命中不看、也不要求人簽;OSV-Scanner 的報告優先用 CVE 編號(閘的家是 [[Systems/安全證據閘]];閘的修法另開 Issue,待開)] [修法:技能檔寫明證據只代表宣告的沒命中、報告要人另外讀、編號抄報告的規則欄;CodeQL 另列沒宣告與沒涵蓋的清單,類別層級仍要人審] [test:t_csharp_idioms_codeql_evidence]
  PITFALL:把 OSV-Scanner 或 CodeQL 列進專案的工具清單,同一類原本只登記審查的護欄當場被判證據不足,簽例外也蓋不掉 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 6.5 節;設計審第一輪整合席] [根因:工具清單有那一類的工具時,類別表的最低證據從人工替代變回掃描;這是護欄層的錯,例外只蓋證據層(閘的家是 [[Systems/安全證據閘]])] [修法:列工具的同一筆提交,把同一類每條護欄的必要證據改成含掃描並重收] [test:t_csharp_idioms_dependency_scan_evidence]
  WHY:OSV-Scanner 與 CodeQL 的報告先當事實佐證;要登記成證據時,技能檔寫明整條護欄仍缺「校準樣本有代表性」這項人簽的判斷、照共用的資安護欄手冊不簽、走例外;不改手冊、不另立一套 [出處:[[Projects/CSharp資安第三方掃描_計劃]]〈審計修正紀錄〉G2(編排者在設計審第一輪的裁定)] [因:手冊寫明閘核對不了規則有沒有生效時不要簽那一項;技能檔原本教的是相反的路,接手的人會在兩套之間猜] [不選:改手冊替 C# 加例外;技能檔教人簽那一項] [代價:掃描證據登記之後,每條護欄實務上要每 30 天簽一次例外] [test:t_csharp_idioms_dependency_scan_evidence]
  WHY:加一支漂移守衛測試,比對技能檔與範本檔抄下來的閘常數(漏洞庫過期天數、覆蓋證明類型名、斷言名單、閘代碼、證據種類、人簽的判斷名、威脅類別代號)跟工具裡的一致 [出處:[[Projects/CSharp資安第三方掃描_計劃]] 範圍 9 與〈審計修正紀錄〉(設計審第一輪回滾席)] [因:技能檔是 AI 照抄的來源,閘改了這些常數時沒有任何東西會紅,文件會安靜地教錯] [不選:只在每個常數旁邊寫以工具為準] [test:t_csharp_idioms_gate_constants_in_sync]
  WHY:範本 T2 加 OWN05(甲夾帶擁有者欄位,之後這一筆要還在甲名下),技能檔加〈請求不直接綁實體〉 [出處:[[Projects/CSharp資安第三方掃描_計劃]] 範圍 5、6 與〈審計修正紀錄〉G6;[[Verification/2026-12-08_CSharp個資補強實跑]] 第 5.1 節] [因:請求直接綁實體時擁有者比對還在、範本前五支全綠,專案會拿那份全綠的報告登記成物件授權的行為證據] [不選:只在技能檔寫壞例好例,不加測試] [代價:只驗擁有者一個欄位;角色、價格這類欄位要專案自己加] [test:t_csharp_idioms_privacy_section]
  PITFALL:記錄時把整個物件攤開記,開了遮罩也照印沒標分類的欄位(實測:密碼雜湊原文);技能檔原本的好例就是這樣寫 [出處:[[Verification/2026-12-08_CSharp個資補強實跑]] 第 5.2 節;設計審第一輪威脅席] [根因:攤開的寫法會記所有公開屬性,遮罩只管標了分類的;物件日後加欄位也是預設照印] [修法:好例改成逐個參數明列;一定要攤開時每個欄位標分類或標排除] [test:t_csharp_idioms_privacy_section]
  PITFALL:技能檔圍欄裡的設定檔範例用了雙中括號(TOML 的表格陣列標頭),被檢查技能檔筆記連結的測試當成指不到的筆記 [出處:[[Projects/CSharp資安第三方掃描_計劃]]〈實測〉(設計審第一輪折入時加秘密掃描自訂規則範例撞到)] [根因:那道檢查原本對整份原文找雙中括號,沒分圍欄內外] [修法:檢查改成略過圍欄裡的字;圍欄外指不到的連結照樣紅] [test:t_cs_choice_r1fix_skill_docs]
  WHY:技能檔裡「設完自查」改成正向對照:拿一個已知會中的樣本,用專案同一套設定實際跑一次,看到它被報出來才算這道掃描有在作用;讀設定值降成對照沒中時的排查清單;沒實跑過的專案形狀不寫保證句,只列實測過的形狀 [出處:[[Projects/CSharp資安第三方掃描_計劃]]〈審計修正紀錄〉第二輪(編排者依使用者授權代裁,待使用者複核);[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第七節] [因:第一輪補的自查都是讀某個設定值、列舉會壞的情況,第二輪又被新的情況打穿(稽核被關掉、門檻調高、來源沒有公告資料時讀屬性照樣印 all;設定檔沒有沿用預設規則時照樣說沒有洩漏);同一類連兩輪,再列舉也列不完] [不選:繼續補列舉;寫一支工具替專案自動做對照——這一份不改工具] [代價:對照只證明那個樣本、那條路徑有在作用;套件稽核的樣本會因公告撤回或改級而失效,要先在空專案驗樣本] [test:t_csharp_idioms_nuget_audit_recipe]
  PITFALL:套件稽核照配方開了全部模式、讀屬性也印 all,其實整道沒在看:稽核開關被關掉、門檻被調到只報嚴重、或只用不提供公告資料的內部套件來源時,還原 0 條稽核警告、沒有任何提示,內建的弱點清單指令還印沒有弱點 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 7.1 節;設計審第二輪邊界席、威脅席] [根因:全部模式只是稽核的其中一個設定;沒設稽核來源時拿套件來源查,查不到資料的那條警告不會出] [修法:用正向對照確認;內部來源另設稽核來源指到官方來源] [test:t_csharp_idioms_nuget_audit_recipe]
  PITFALL:OSV-Scanner 連不上漏洞庫時結束碼 127,卻照樣寫出 0 筆結果的報告,餵資安證據閘那一項判合格 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 7.2、7.5 節;設計審第二輪邊界席;[[Issues/資安證據閘收了連線失敗的OSV報告]]] [根因:報告裡沒有分得出連線失敗的欄位,閘只讀報告內容、拿不到結束碼(閘的家是 [[Systems/安全證據閘]])] [修法:技能檔寫結束碼只有 0 與 1 算掃完、其他不登記,校準樣本同一趟重掃當正向對照;閘沒改] [test:t_csharp_idioms_dependency_scan_evidence]
  PITFALL:相依掃描證據登記之後沒人重掃,抓取時間後第 15 天起這個專案每次推送都被擋;想退掉登記,在分支上拿掉證據或把護欄降成候選也被擋 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 7.5 節;設計審第二輪回滾席] [根因:漏洞庫抓取時間過了 14 天證據判過期;登記進主線的護欄變弱或被拿掉要核可鏈上的修訂核可(閘的家是 [[Systems/安全證據閘]])] [修法:技能檔在登記之前寫明維護成本(至少每 14 天重掃並提交、例外每 30 天再簽)與撤回要使用者簽,先在分支上試] [test:t_csharp_idioms_dependency_scan_evidence]
  PITFALL:gitleaks 另有三種回報沒有洩漏、結束碼 0 的少掃:秘密只在合併提交自己的差異裡(解衝突時手打的);repo 自帶的設定檔沒有沿用預設規則;那一行帶行內放行註解 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 7.3 節;設計審第二輪邊界席、威脅席、整合席、回滾席] [根因:git 列歷史時預設不印合併提交的差異,gitleaks 掃的就是那份輸出;設定檔沒寫沿用預設時預設規則整組不載入;行內放行不留痕跡] [修法:兩道指令帶 -m(同一個秘密會多報、大 repo 明顯變慢,技能檔照實寫);用正向對照確認設定抓得到;掃前列出行內放行逐處看過] [test:t_csharp_idioms_secret_scan_howto]
  PITFALL:技能檔第一輪給的自訂連線字串規則會中一般的指派式(例:把請求的密碼欄位指給變數),而同一節說命中要當外洩處理 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 7.3 節;設計審第二輪整合席] [根因:規則只看「password 或 pwd 後面接等號與六個字元」,沒要求是連線字串] [修法:規則收窄成同一行前面要有另一個連線字串欄位、值不是佔位字開頭;測試拿範例裡的正則對 15 行負樣本與 4 行正樣本實際比對] [影響:密碼欄位排最前、拆行串接的連線字串抓不到,技能檔照實寫] [test:t_csharp_idioms_secret_scan_howto]
  PITFALL:把 gitleaks 列進專案的工具清單,秘密管理類原本走人工替代的護欄在護欄層被判證據不足,而它的報告現在登記不成證據、補不上 [出處:[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第 7.5 節;設計審第二輪整合席] [根因:工具清單有秘密掃描類的工具時,類別表的最低證據從人工替代變回秘密掃描(閘的家是 [[Systems/安全證據閘]])] [修法:技能檔寫明不要列;等閘收得了它的報告再說] [test:t_csharp_idioms_secret_scan_howto]
  WHY:四段資安掃描(套件稽核的對照與排查、相依掃描、秘密掃描、CodeQL)的完整做法放在技能資料夾的參考檔 `skills/csharp-idioms/security-scans.md`,技能檔本體只留每段的硬規則、什麼時候讀與指路;〈個資與外洩〉的對照表與三條底線留在本體,好壞例與套件稽核的設定配方在 `skills/csharp-idioms/security.md` [出處:[[Projects/技能檔矛盾清理與拆檔_計劃]]〈第二段怎麼拆〉(個資好壞例搬出本體,待使用者複核);[[Projects/CSharp資安第三方掃描_計劃]]〈審計修正紀錄〉第三輪(架構對齊 1;編排者依使用者授權代裁,待使用者複核)] [因:本體從 475 行長到 926 行,其他棧的本體都在 250 行以內、長東西放參考檔;掃描教學只在要跑那個工具時才用得到,個資那張表是寫程式與審查每次都要看的] [不選:全部留本體;連個資的對照表也搬走] [代價:本體搬完當時仍有 682 行(之後分析器配方也搬出去;現在幾行以檔案為準),高於 Anthropic 技能文件建議的 500 行;讀者要多開一支檔才看得到指令] [test:t_csharp_idioms_scan_reference_split]
  WHY:套件稽核與秘密掃描的正向對照各寫成一整段貼上的區塊:子殼層包住、第一句失敗即停、先回 repo 根、臨時目錄用 mktemp、離開時只刪那個目錄、寫檔與提交前先確認人在複本裡、複本帶著還沒提交的設定,最後一定印出中或沒中 [出處:[[Projects/CSharp資安第三方掃描_計劃]]〈審計修正紀錄〉第三輪 H1;[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第八節] [因:第二輪寫的分行指令沒有串起來,複製那一步失敗時後面幾行照跑,實測會把假權杖提交進使用者真的 repo、刪掉隔壁同名的資料夾,還印出對照通過;另開工作樹只取得到已提交的內容,剛設好還沒提交的設定驗不到] [不選:每行用 && 串起來(中斷時不清理、固定名字的資料夾照樣撞);寫成工具指令(這一份不改工具)] [代價:區塊長,只在 bash、zsh、dash 試過;被版控忽略的檔只帶 nuget.config] [test:t_csharp_idioms_secret_scan_howto]
  PITFALL:秘密掃描的增量指令寫成 `-m 上次..終點` 時,沒併進終點的分支、被強制推送蓋掉的提交、壓成一筆合併前的原始提交都掃不到,結束碼 0 [出處:[[Projects/CSharp資安第三方掃描_計劃]]〈審計修正紀錄〉第三輪 H2(威脅席 F2,實測:同一個臨時 repo 這樣掃 2 筆 0 發現,改成涵蓋所有分支後 5 筆 2 發現)] [根因:git 的 A..B 只列終點的祖先;秘密一旦推上遠端就算外洩,不管那個分支後來有沒有合併] [修法:增量那一道改成 `--all ^上次掃到的提交`,合併請求的 ref 要另外抓;沒合併的分支每次都會重掃] [test:t_csharp_idioms_secret_scan_howto]
  PITFALL:把整份 CodeQL 報告提交進公開 repo,等於公開一張「哪個檔第幾行有沒修的弱點」的清單;資安證據閘只看宣告的規則,其餘命中它不看、也不擋 [出處:[[Projects/CSharp資安第三方掃描_計劃]]〈審計修正紀錄〉第三輪 H2(威脅席 F3,實測:最小專案的報告 7 筆裡 6 筆不在宣告的規則內,都帶檔名與行號)] [根因:登記成證據要求報告在樹上,而閘的判定([[Systems/安全證據閘]])只對宣告的規則負責] [修法:技能檔教提交前讀整份、公開 repo 不建議登記,或先把報告過濾成只留宣告的規則(過濾前後餵閘判定相同)] [test:t_csharp_idioms_codeql_evidence]
  PITFALL:CodeQL 在私有套件來源連不上的專案上照樣結束碼 0、結果變少(實測 7 筆變 5 筆,SQL 注入那一筆不見),只看筆數會當成乾淨 [出處:[[Projects/CSharp資安第三方掃描_計劃]]〈審計修正紀錄〉第三輪 H4(邊界席 F4);[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]] 第八節] [根因:不建置的擷取模式還原不到套件時認不出呼叫的目標,污點走不過去;工具只在報告的通知區與統計欄留訊號] [修法:技能檔教看通知區有沒有 error 級、看「呼叫認得出目標的比例」;那份報告餵閘會判無效] [test:t_csharp_idioms_codeql_evidence]
  WHY:效能附檔 `skills/csharp-idioms/performance.md`〈照假設檔寫查詢預算〉寫明只給查詢文字判讀不穩、給假設檔讓答案變穩但沒有明顯變準,並附實驗量到的數字 [出處:[[Projects/效能假設檔與查詢預算_計劃]] 範圍 11 與實驗 9(2026-12-08,一個模型、每種材料各判三次)] [因:不寫的話讀的人會以為有了假設檔 AI 就判得準,實驗量到的是可重現、不是變準] [不選:只教怎麼寫假設檔、不講它幫得到哪裡] [test:t_csharp_idioms_perf_assume_section]
  WHY:第三批(`CS-76` 到 `CS-120`,45 列)收常見業務寫法的兄弟互換,收列標準與「每列先經引擎實跑」那一道同第二批;規則照類別進 `api.yml`、`aor.yml`、`uoi.yml`,樣本一支 `choice-batch3.cs` [出處:[[Projects/CSharp選擇點第三批_計劃]]〈為什麼〉、〈開工前硬門〉] [因:第一、二批沒有時間長度、次要排序、累加累減、條件取反這幾類日常業務寫法的壞法可挑;候選來自 2026-12-08 調研的 60 項主表] [不選:60 項全收;沒經引擎實跑就收] [test:t_cs_choice_b3_rows_wellformed]
  WHY:新列不准搶走既有列原本會挑的行:跟既有運算子列同一級的新列(條件取反 `CS-81`、複合指派 `CS-82`、`CS-83`)把規則收窄到「那一行沒有二元運算式或 `!`」的形狀(既有的前綴列只有 `CS-9` 的 `!`,負號與 `~` 沒有既有列會挑、不算),`total += a * b`、`if (a && b)` 這種行留給既有列 [出處:編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁(2026-12-08),待使用者複核;[[Projects/CSharp選擇點第三批_計劃]]〈既有列優先〉] [因:引擎一行只挑一個,同一級的類別照行指紋打亂、同類別照錨點由左到右,沒有「先來的列優先」這種順序可設;不收窄時 818 支 C# 檔的語料上有 25 行從既有列改挑到這三列,這些行上既有列的業務題會被擠掉(已經放行或殺掉的行不重問,還沒處置的行換成新列的題)] [不選:改引擎加一欄列的優先序(要動推送閘用的挑法、另開高風險審查);照原型不收窄] [代價:`total += a * b` 這種最像業務計算的累加行,累加方向的壞法挑不到] [test:t_cs_choice_b3_existing_rows_first]
  WHY:第三批原型試過五種壞法沒收、不佔列號:`ThenBy(…)` 整個拿掉、`Take($N)` 加 1、`Contains` 換 `StartsWith`、`++` 與 `--` 互換兩種 [出處:[[Projects/CSharp選擇點第三批_計劃]]〈不做〉;2026-12-08 探針實跑] [因:前兩種跟既有列或同批的列命中同一個呼叫,引擎一行只挑一個、永遠輪不到或永遠蓋掉別人;`Contains` 分不出集合與字串,7 個形狀 4 個編不過(CS1929);`++`、`--` 整個節點換樣板時引擎會加括號,`(x--);` 不是合法陳述,9 個形狀 4 個編不過(CS0201)] [不選:照收再靠「編不過記跑不出結果」吸收]
  PITFALL:新加的運算子級列會把既有列原本挑的行搶走(同一行改挑新列:放行與殺掉過的行不會重問,舊的放行理由蓋在沒人看過的新壞法上;還沒處置、存活或跑不出結果的行換成新壞法) [出處:2026-12-08 第三批原型,新舊規則包對同一份語料各跑一次挑選比出來] [根因:挑法同一級內照行指紋打亂類別、同類別照錨點位置,新列的錨點在前或類別排前就贏,跟列號先後無關] [修法:新列的規則自己排除「那一行已有既有運算子列會命中」的形狀;API 類的新列排在較低等級之前是等級表既有的設計,不在此列] [test:t_cs_choice_b3_existing_rows_first]
  WHY:第三批的 API 類新列照等級表排在較低等級的既有列之前(真實專案 eShop 與 eShopOnWeb 舊包有壞法的 1647 行裡 11 行、含為新列造的探針與樣本合計 101 行(設計審第二輪修補後重量;樣本多了排除條件各一行那幾段),原本由比較、空值、算術、刪陳述的列挑,改由 API 列挑);同一行有新舊兩個 API 列、新列的錨點在左邊時也會換掉既有的 API 列(語料 0 行、構造得出,樣本釘六行);兩種都接受、不收窄 [出處:編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁(2026-12-08),待使用者複核;[[Projects/CSharp選擇點第三批_計劃]]〈既有列優先〉、〈實務隱患〉] [因:引擎本來就讓 API 類最先挑,既有的 API 列也是這樣蓋過比較、空值、算術的列,第三批沒有引入新的優先規則] [不選:把 42 條 API 規則收窄到整句沒有既有列會命中的形狀(這些列在最有業務意義的行上都不出場);改引擎加列的優先序] [代價:這些行原本的壞法換成 API 壞法,不是多一個;已經放行或殺掉過的行不重問] [test:t_cs_choice_b3_existing_rows_first]
  WHY:複合指派 `CS-82`、`CS-83` 認事件接線只看結構、不看名字:右邊是 lambda、匿名方法、委派建立的形狀(new 恰好一個引數,而且是 lambda、匿名方法或沒被呼叫的名字;引數是常數、呼叫或不只一個的 new 是值的累加,照收),右邊是帶泛型引數卻沒被呼叫的名字(不看宣告在哪,一律不收),右邊的名字(含包了轉型的)是同一個型別裡宣告的方法、或同一個區塊裡的區域函式,或左邊是同一個型別裡用 event 宣告的成員,就不收;處理器與事件都宣告在別的檔、委派變數相加、頂層敘述裡的區域函式(不在任何區塊裡,規則找不到)這三種認不出來、照挑,前兩種在樣本釘成已知行為 [出處:[[Projects/CSharp選擇點第三批_計劃]]〈實務隱患〉;2026-12-08 設計審第一輪在 eShop、eShopOnWeb 上量到] [因:原本靠「名字像事件、像處理器」的字表,真實專案 10 行複合指派命中裡 5 行是事件接線、全漏;訂閱換成取消訂閱編得過但沒有業務題可問,每筆都要人放行] [不選:擴名字字表(詞太多、同類工具 Stryker.NET 也不靠名字);只在已知限制寫認不出事件] [test:t_cs_choice_b3_samples]
  PITFALL:條件取反 `CS-81` 的規則在深層巢狀的大檔會慢到掃描超時、輸出上百 MB(1000 節的方法鏈單跑 7 秒;2000 條的 else-if 鏈 3 秒、輸出 156MB) [出處:2026-12-08 設計審第一輪資源席實測,修補時二分到三個原因] [根因:語法樹工具取父節點要從樹根往下找、成本跟深度成正比,而這條規則每個識別字、成員存取、呼叫都要問;原寫法把掃整棵子樹的檢查排在最前面、if 的排除連後面整串 else 都掃、父節點比對直接寫會把父節點整段原文附在每一筆輸出裡] [修法:先問一次父節點(收的條件位置併成一次問;設計審第二輪起只收 if 與三元的條件,迴圈條件整類不收)、坐在條件位置上的才掃子樹;if 的排除不往後掃整串 else-if;父節點比對包兩層否定] [影響:改寫這條規則時看起來等價的寫法就會退回去,改完要跑那支測試] [test:t_cs_choice_b3_deep_nesting_scan]
  PITFALL:型錄「候選壞法」欄改錯了,自檢與列的形狀測試都不會紅(自檢只核規則命中哪裡,不核換成什麼) [出處:2026-12-08 設計審第一輪正確性席把三列的候選欄改壞,當時五支測試全綠] [根因:換成什麼只寫在型錄的候選欄,原本只靠開工前硬門人工實跑一次] [修法:第三批 45 列逐列釘候選欄,並由引擎對樣本實際套用、釘換出來的那一行] [test:t_cs_choice_b3_candidates]
  WHY:第三批的規則自己決定「這一行不挑」時,只留看語法結構就講得死的情形(換了一定等價、一定編不過、迴圈一定不結束或一次都不跑,或那一行有既有列會挑);靠名字猜語意的排除能換成看結構就換,換不了就拿掉、照挑、寫進型錄已知限制 [出處:編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁(2026-12-08),待使用者複核;[[Projects/CSharp選擇點第三批_計劃]]〈排除條件〉] [因:靠名字的排除連兩輪設計審被新寫法打穿:第一輪事件接線的名字字表漏一半,第二輪只憑 `IsEnabled` 這個名字讓開,把功能旗標 `flags.IsEnabled("beta")` 這種測試翻得了的業務條件一起漏問;漏問的代價是該守的業務條件沒人守,多問的代價只是一筆放行] [不選:替每種認不出來的寫法再加名字或啟發式(`log.IsDebugEnabled`、`while (true)` 加 `break` 的游標);照舊只憑名字讓開] [代價:認不出來的記錄守衛、自訂環境旗標、迴圈游標的其他寫法照挑,每一行要人放行一次,迴圈不結束的還要等滿逾時上限] [test:t_cs_choice_b3_samples]
  PITFALL:規則裡的排除條件改壞了(拿掉一個名字、一個分支),樣本自檢與列的形狀測試照綠 [出處:2026-12-08 設計審第二輪正確性席與邊界席各自在副本改壞八、九處,測試全綠] [根因:樣本只替每一列放至少一行命中與一行不中,沒有替每一個排除條件各放一行;`CS-82` 與 `CS-83` 是兩份複製,反例只標在其中一份] [修法:機械列舉每條規則的每個子條件(每個 not、任一與全部的每一項、正則的每個選項),各配一行只靠它決定挑不挑的樣本,逐個拿掉確認測試紅;測試釘住規則段雜湊與每列的標記行數,規則或樣本單獨被動就紅] [影響:改第三批任一條規則都要重做列舉與逐個改壞、更新釘值] [test:t_cs_choice_b3_exclusion_arms]
  PITFALL:規則裡寫了永遠不會成立的條件,看起來有排除、其實沒有(第三批「被當方法呼叫的不收」的 `?.` 那一半) [出處:2026-12-08 設計審第二輪折入時替每個排除條件補樣本行,`maybe?.TotalMinutes()` 標不中卻命中] [根因:`a?.B()` 的語法樹是「呼叫包住條件存取、條件存取裡才是成員綁定」,跟 `a.B()` 的「呼叫包住成員存取」形狀不同,照 `a.B()` 的寫法對不到;另一個同類怪癖是兩邊都是名字的乘法直接當引數(`F(a.b * c)`)會被剖成指標宣告、整行沒有壞法] [修法:`?.` 那一半改成對成員綁定、條件存取、呼叫三層;乘法引數那個是語法樹工具的既有限制,寫進型錄已知限制] [test:t_cs_choice_b3_samples]
  PITFALL:存在性檢查的排除(`IndexOf`、`LastIndexOf` 的結果跟 0 或 -1 比)沒看引數,帶起點的 `s.IndexOf(x, start) >= 0` 被當成等價讓開,其實兩個方向掃的範圍不同、換了行為會變 [出處:2026-12-09 代碼審第一輪正確性席;折入時用 .NET 9 實跑,字串、字元、`List<T>`、`Array` 的帶起點多載都不等價] [根因:排除只看比較運算子與常數,沒看呼叫的是哪一個多載] [修法:只認恰好一個引數、或第二個引數是 `StringComparison` 成員的呼叫;同一次把呼叫包括號、常數寫在左邊的對調寫法補進排除] [test:t_cs_choice_b3_samples]
  PITFALL:複合指派右邊只要是 `new` 就當委派讓開,值型別的累加(`deadline += new TimeSpan(0, 5, 0)`、`total += new Money(5)`)整行沒有壞法可問 [出處:2026-12-09 代碼審第一輪正確性席] [根因:規則只看右邊是不是物件建立,沒看建的是不是委派] [修法:只認委派建立的形狀(恰好一個引數,是 lambda、匿名方法或沒被呼叫的名字);唯一引數是名字的 `new Money(amount)` 看結構跟委派建立分不出來,留在不挑、寫進型錄已知限制] [test:t_cs_choice_b3_samples]
  PITFALL:複合指派 `CS-82`、`CS-83` 的掃描時間在幾千個方法的類別、幾千支的 else-if 鏈上平方成長,超過推送前 15 秒預算時那支檔記成沒驗到(只提醒、不擋) [出處:2026-12-09 代碼審第一輪邊界席;折入時重現] [根因:認事件接線的兩個條件每一條都要把整個型別的成員看一遍;else-if 鏈在語法樹上一層包一層,往外找迴圈與型別的成本跟深度成正比] [修法:沒有便宜的改法(那幾個條件拿掉會把事件接線挑回來);量到的數與超過預算的規模寫在 [[Projects/CSharp選擇點第三批_計劃]]〈實務隱患〉] [repro:一個類別 4000 個方法各一行 `total += x;`,只跑 `CS-82` 約 8 秒;4000 支沒大括號的 else-if 每支 `x += step;` 整包約 18 秒]
  WHY:C# 分析器配方(四個套件、禁本地時鐘的清單、19 條 warning 與 5 條降掉的規則)寫成照抄用的三支檔,放技能資料夾的參考檔 `skills/csharp-idioms/analyzer-recipe.md`,技能檔本體〈機檢接線〉只留一段指路(什麼時候讀、一行硬規則);套件版本一律釘死、等級一律 warning、Meziantou 整包先關只開點名的、接完要用一行探針自己驗一次 [出處:[[Projects/CSharp分析器配方_計劃]]〈為什麼〉與〈依據來源〉;使用者 2026-12-09 裁定分析器等級一律只提醒] [因:舊配方(版本寫浮動、四條設成會讓建置失敗的等級、Meziantou 全開)在真實專案對同一段藏了十個毛病的改動報 13 條、真的只有 3 條,而且在三種專案形狀下不是還原失敗就是裝了沒作用;新配方同一段改動報 5 條、5 條都是真的] [不選:照舊寫永遠用最新版;關鍵規則設成會讓建置失敗的等級——既有程式一條違規整個方案就編不過,新增告警閘沒有報告可比;配方全文留在本體——本體有 700 行上限] [代價:釘的版本會過期,要定期重驗;真實專案接上後既有告警多 45 條、一次建置多五六秒;讀者要多開一支檔] [test:t_csharp_idioms_analyzer_recipe_severity]
  PITFALL:Meziantou.Analyzer 3.0.324 以後的版本裝在 .NET SDK 9 以下的專案,整包不作用:建置成功、一條 MA 開頭的告警都沒有,也沒有任何載入失敗的訊息 [出處:[[Verification/2026-12-09_CSharp分析器配方實跑]]〈結果〉二;官方 3.0.324 發行說明] [根因:3.0.324 起套件裡只剩給新編譯器(Roslyn 5)用的分析器(逐版下載套件看內容:3.0.323 還帶舊編譯器用的那幾份),SDK 9 帶的是舊編譯器;為什麼連一則訊息都沒有,沒查] [觸發:版本寫浮動或升到最新版,而專案還在 SDK 9 以下] [修法:配方釘 3.0.323(兩邊都能用);確定只用 SDK 10 以上才換新版;換完照參考檔〈接完自己驗一次〉看兩條警告是不是都在] [test:t_csharp_idioms_analyzer_recipe_packages]
  PITFALL:把分析器的套件參照寫進根目錄的 Directory.Build.props 或中央套件管理檔時,方案裡只要有非 C# 的專案(例如 docker-compose 的專案檔),整個方案還原失敗 [出處:[[Verification/2026-12-09_CSharp分析器配方實跑]]〈結果〉二] [根因:根目錄的設定會套到方案裡每一個專案,非 C# 的專案沒有目標框架、吃到套件參照就還原不了(SDK 9 報 Invalid restore input,SDK 10 另外還報 NU1105)] [修法:套件那一組加上只套副檔名是 .csproj 的專案的條件;中央套件管理另外不收浮動版本(NU1011),版本要釘死] [test:t_csharp_idioms_analyzer_recipe_packages]
  PITFALL:專案開了警告當錯誤時,照分析器配方接上後配方點名的每一條警告都變成建置錯誤(最小方案 23 個);只設 CodeAnalysisTreatWarningsAsErrors=false 救不回來 [出處:[[Verification/2026-12-09_CSharp分析器配方實跑]]〈結果〉二] [根因:警告當錯誤不分來源一律升級;那個只管程式碼分析的開關只認 CA 開頭的規則,VSTHRD、MA、AsyncFixer 的照樣是錯] [修法:把配方點名的規則代號列進不當錯誤的清單(帶上既有值)] [同族:套件稽核開全部模式時的同一個坑(本篇另一行 PITFALL)] [test:t_csharp_idioms_analyzer_recipe_severity]
  PITFALL:想用 Meziantou 的 MA0032(呼叫時沒給取消權杖就報)補「方法或端點自己沒收取消權杖」這個洞,拿來當閘會擋到一堆合理的寫法、又漏掉真的 [出處:[[Verification/2026-12-09_CSharp分析器配方實跑]] 所附草稿報告第三節;[[Projects/CSharp分析器配方_計劃]]〈不做〉] [根因:它不看手上有沒有權杖可傳,啟動程式、種子資料、前端互通這些本來就沒有權杖的地方都會中(真實專案既有程式 96 條:正式碼 28、測試碼 68);而新寫的「端點沒收權杖、裡面呼叫兩個收得了權杖的方法」它一條都沒報,原因沒查出來,只觀察到漏的兩處都是泛型方法上的選填權杖參數] [修法:配方把它降成建議級,不進閘;這個洞照技能檔 R5 靠審查] [test:t_csharp_idioms_analyzer_recipe_severity]
  PITFALL:分析器配方的嚴重度片段貼進專案的 .editorconfig 時漏了開頭的區段標頭那一行,整段設定對 C# 檔不生效而且沒有任何訊息;接完自驗的探針只剩 RS0030,看起來跟 Meziantou 沒載入一模一樣 [出處:代碼審第一輪通才席 a2;[[Verification/2026-12-09_CSharp分析器配方實跑]]〈六〉] [根因:EditorConfig 的設定行要在區段標頭底下才套得到檔案;RS0030 原廠預設就是警告所以照報,MA0245 要靠這一段才開] [修法:參考檔〈接完自己驗一次〉改成四列判讀表並寫明怎麼分(標頭漏掉時 CA 開頭的規則也不報、降掉的 VSTHRD200 反而以警告出現;Meziantou 沒載入時其他規則照常)] [同族:禁用清單沒接上時探針只剩 MA0245(本篇下一行)] [test:t_csharp_idioms_analyzer_recipe_severity]
  PITFALL:分析器配方的專案檔少了把禁用清單接成 AdditionalFiles 的那一行時,本地時鐘的禁用清單整個不作用,建置照樣成功、沒有任何訊息 [出處:代碼審第一輪通才席 a2、a3;[[Verification/2026-12-09_CSharp分析器配方實跑]]〈六〉] [根因:BannedApiAnalyzers 只讀以 AdditionalFiles 加進專案的清單檔,清單檔只是放在根目錄不算;第一版的測試只看套件參照與禁用清單的三行字,沒看這一行,而且用中央套件管理的那一份專案檔原本只有一句散文、沒有範例可以守] [修法:參考檔補上中央套件管理那一份專案檔的完整範例;測試守兩段完整範例各有一行接線且在只套 C# 專案的那一組裡;判讀表寫明只看到 MA0245 代表這個] [test:t_csharp_idioms_analyzer_recipe_packages]
  PITFALL:技能檔各條規則的機檢欄提到的分析器規則,有幾條不在配方點名的清單裡(Meziantou 整包先關後不會報)或被配方降成建議級,讀的人會以為那件事有規則擋著而不再人工看 [出處:代碼審第一輪通才席 a1;[[Verification/2026-12-09_CSharp分析器配方實跑]]〈六〉] [根因:配方改成整包先關、點名才開,各條的機檢欄是更早寫的、沒有人回頭對;兩邊沒有東西綁在一起] [修法:機檢欄照實寫(配方沒點名的寫明不會報與怎麼自己加開,降掉的寫明不擋);那五條不收進配方,因為真實專案的雜訊沒量過] [影響:測試只看同一行有沒有寫明,同一行提到兩條沒點名的規則而只漏標一條時抓不到] [test:t_csharp_idioms_analyzer_recipe_body_rule_mentions]
  WHY:SKILL.md 開頭加〈接入清單〉一節,只按順序指路到既有各節與參考檔、不重抄做法 [出處:2026-12-10 C# 全流程實驗發現 G、J] [因:接入步驟散在分析器配方、檢查閘、資安掃描、選擇點各節,探針照紀律區塊找不到 C# 指路,init 也不產〈架構參考 Skills〉] [不選:init 自動改寫消費專案 CLAUDE.md(紀律區塊由安裝流程管,另寫一節會跟它搶)] [test:t_csharp_lab_fixes_batch3]
  WHY:掃描參考檔〈秘密掃描〉多一段指到推送前那一道(lumos secret-scan):哪個設定開、它不吃專案的 gitleaks 設定檔與忽略檔、誤報怎麼放行、掃不到什麼;整段貼上的正向對照區塊不動,型錄與技能主檔原本說工具鏈不掃的幾句改成「專案開了才掃、沒開就沒有檢查」 [出處:[[Projects/秘密掃描與套件弱點接進推送前_計劃]] 範圍 4] [因:推送前那一道落地之後,對開了閘的專案「工具鏈不跑秘密掃描」不再是真的;正向對照是給手動跑、吃專案設定時用的,那一道不吃專案設定、用不到它] [test:t_csharp_idioms_scan_reference_points_to_push_gate] [test:t_csharp_idioms_secret_scan_howto]
  WHY:介面契約差異閘的採用說明放在型錄的〈介面契約差異閘〉一節(排在〈告警型錄〉之前,因為既有守衛要求〈資安涵蓋〉是最後一節;不是表、自檢不讀),技能主檔只在〈參考檔〉那一句補半句指過去,〈個資與外洩〉那張「外洩的路、誰顧」表不加列 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 8 與〈連帶要改的既有守衛與文件〉第 8 項] [因:介面相容不是外洩,放進外洩那張表會讓人以為這道閘顧個資;技能主檔本體只留規則與指路] [不選:在技能主檔另開一節] [test:t_contract_diff_docs_mention]
  WHY:範本 T4 比調研建議多一條 L00「送出的每筆都照原樣進帳」防空轉,並用夾具實跑正確版與十二種埋錯版逐列核對紅綠 [出處:[[Projects/CSharp對帳不變量範本_計劃]] 預期值表 S4] [因:動筆前實跑發現帳本什麼都不記時借貸平衡、餘額、只增不改、重送、沖正五條全綠,只有 L00 會紅;同一個坑在架構範本叫規則空轉] [不選:只靠範本說明提醒專案自己改壞,工具鏈不實跑] [test:t_csharp_t4_recon_dotnet]
  WHY:T4 的實跑測試重用架構範本的 dotnet 輔助,只加專案檔路徑與額外環境變數兩個參數(預設值就是舊行為);另加一支還原再建置的小輔助,把失敗分成還原失敗與編譯失敗,都算紅 [出處:[[Projects/CSharp對帳不變量範本_計劃]] 範圍 3] [因:設計審架構席指出另寫一套子程序封裝會成第二種做法;中文介面下失敗行不是英文,所以這支呼叫時傳 DOTNET_CLI_UI_LANGUAGE=en] [不選:把語言變數加進輔助的預設環境,會改到架構那支] [test:t_csharp_t4_recon_dotnet]
  WHY:C# 範本 T4 加兩條覆蓋統計(C01 操作序列、C02 對帳輸入,每類至少 20 次,自己的次數常數 CoverIter=2000、不跟打真資料庫時調小的 Iter)與 T5 並行請求回應歸類(共用 TaskCompletionSource 起跑、不用 Barrier) [出處:[[Projects/測試訊號三條補強_計劃]] 範圍 6] [因:CsCheck 4.9.1 的分類版只印不擋,要自己計數斷言;Barrier 是同步等待,請求多時會佔滿執行緒池(設計審邊界席的推論,沒實測;範本只用 TaskCompletionSource 實跑過)] [不選:用 CsCheck 分類版(不會紅);覆蓋統計跟 Iter 一起縮(縮了最稀那類撞不到門檻)] [test:t_csharp_t4_recon_shape] [test:t_csharp_t5_concurrency_shape]
  WHY:效能條款的好壞例與查詢預算、量測的完整做法放 `skills/csharp-idioms/performance.md`,選擇點題庫怎麼用放 `skills/csharp-idioms/choice-points.md`,本體只留硬規則與什麼時候讀 [出處:[[Projects/技能檔矛盾清理與拆檔_計劃]]〈第二段怎麼拆〉] [因:Claude Code 壓縮對話後每支技能只保留開頭 5,000 token,只在做效能或答選擇點題時才用得到的內容留在本體,會把每次都要看的規則擠掉] [不選:整份規則按主題全拆(每次寫程式都要看的那些會變成要多開幾支檔)] [代價:本體拆完仍約 1.7 萬 token]
  WHY:拆檔後刻意留在入口頁的硬規則(資安兩段、效能、假設檔、個資三條底線、選擇點)用測試連同所在的節標題整行釘在入口頁,跟「讀入口頁加附檔全文」的檢查分開;附檔名單跟入口頁自己寫的那幾支對照 [出處:代碼審 code-技能檔拆章程式 r1、r2 正確性席與架構對齊席] [因:每次都會讀到的只有入口頁;讀全文的檢查看不出規則搬走,六句一起刪掉時測試全綠] [不選:所有檢查都只讀入口頁(附檔寫了矛盾的話就沒人抓)] [不選:只釘每條的一小段字(沒釘到的後半句被改掉照綠)] [test:t_skill_entry_keeps_hard_rules]
verified_by:
  - "[[Verification/2026-12-06_CSharp型錄與業務選擇點_開工前硬門]]"
  - "[[Verification/2026-12-06_CSharp選擇點實機驗收]]"
  - "[[Verification/2026-12-08_CSharp停放規則樣本外量測]]"
  - "[[Verification/2026-12-08_CSharp_OpenTelemetry指標條款_落地]]"
  - "[[Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘]]"
  - "[[Verification/2026-12-08_CSharp個資補強實跑]]"
  - "[[Verification/2026-12-08_CSharp選擇點第三批_開工前硬門]]"
  - "[[Verification/2026-12-09_CSharp分析器配方實跑]]"
  - "[[Verification/2026-12-20_測試訊號三條補強CSharp實跑]]"
  - "[[Verification/2026-12-24_資安檢查補三個缺口]]"
---
# csharp規則包

> 白話:改動選擇點([[Projects/改動選擇點都要有需求守住_計劃]])對 C# 用的兩樣東西——一張「這種寫法可以換成哪幾種壞寫法」的表(型錄),與一包用語法樹找出這些寫法在哪裡的規則(規則包)。這一篇另外說明工具裡那張「語言表」:選擇點對每個語言各自怎麼做,都查它。來源計劃:[[Projects/CSharp選擇點回指_計劃]]。

## 檔案與分工

- `skills/csharp-idioms/checks-catalog.md`:型錄,有選擇點要讀的兩節〈選擇點表〉〈乾節點規則〉,給審查參考、表本身不接閘的〈情境決策表〉(`D-1` 到 `D-16`,業務情境;D-3、D-11、D-14 另由 [[Projects/CSharp流程證據門檻_計劃]] 的四題在推送前問;第二批各列的「對應決策表」欄指到重疊的 `D-` 列),告警規則包各條代號對照的〈告警型錄〉(`SGC-` 代號,見下面告警規則包那條),加上講資安規則各自對應哪一類風險、哪些沒檢查的〈資安涵蓋〉。壞法(候選樣板、型別前提、錨點)以它為單一來源;列號只准往後加,撤掉的列號記在表格前面那一行「已撤列號」。
- `configs/ast-grep/csharp-choice/sgconfig.yml`(設定檔)、`configs/ast-grep/csharp-choice/rules-choice/` 底下依類別分檔的選擇點規則(`ror.yml` 比較與相等、`lcr.yml` 邏輯、`uoi.yml` 前綴否定、`aor.yml` 算術、`sbr.yml` 刪陳述、`nul.yml` 空值處理、`api.yml` API 兄弟寫法;第二批 `CS-48` 起的業務寫法也照類別放,API 類進 `api.yml`、SBR 類 `CS-53`、`CS-54`、`CS-72` 進 `sbr.yml`,不另開業務主題的檔,新樣本是 `choice-batch2.cs`;第三批 `CS-76` 起也照類別放,API 類進 `api.yml`、複合指派 `CS-82`、`CS-83` 進 `aor.yml`、條件取反 `CS-81` 進 `uoi.yml`,新樣本是 `choice-batch3.cs`)、`configs/ast-grep/csharp-choice/rules-arid/arid.yml`(乾節點)、`configs/ast-grep/csharp-choice/rules-syntax/error.yml`(語法錯誤):規則包。規則只負責「命中哪個語法節點、帶回哪些運算元」,規則 id 等於型錄列號;換成什麼不寫在規則裡。語法錯誤規則另收語法樹會剖錯的形狀,命中範圍內的選擇點略過(少檢查的方向)。
- `configs/ast-grep/csharp-choice/samples/`:樣本。每一列至少一筆命中與一筆不中,標記寫在行尾註解裡,自檢拿真的語法樹工具掃過核對。分八支:`choice-batch3.cs`(第三批 CS-76 起的兄弟互換各列,含「同一行有既有運算子列時不挑」的反例,見 [[Projects/CSharp選擇點第三批_計劃]])、`choice-batch2.cs`(第二批 CS-48 起的業務寫法各列,資料存取、外呼韌性、權限、金額、交易、快取等形狀,見 [[Projects/CSharp型錄與業務選擇點_計劃]] 範圍 1–4)、`choice.cs`(運算子、空值、刪陳述各列)、`api.cs`(API 兄弟寫法)、`api-guards.cs`(API 列的位置限定,逐列各放)、`arid.cs`(乾節點)、`error.cs`(語法樹會剖錯的形狀)、`broken.cs`(文法不認得的語法;故意編不過,另放一支免得剖壞別的樣本)。樣本只求剖得出語法樹,不求編得過。
- `skills/csharp-idioms/SKILL.md`:C# 慣例 skill。跟型錄同資料夾所以歸這一篇管;給消費專案看的選擇點設定與注意事項在附檔 `skills/csharp-idioms/choice-points.md`,內容變了(開跑前檢查擋什麼、哪些情形記跑不出結果、哪些檔不挑)要跟著改。
- `skills/csharp-idioms/analyzer-recipe.md`:分析器配方的參考檔([[Projects/CSharp分析器配方_計劃]])。照抄用的三支檔(套件、禁用清單、嚴重度)、接完自己驗一次、為什麼這樣配、抓得到與抓不到、降掉哪些;技能檔本體的〈機檢接線〉只留硬規則與指路。釘的版本與點名的規則改了,要照 [[Verification/2026-12-09_CSharp分析器配方實跑]] 的做法重驗,並連三支讀原文的測試裡的清單一起改。
- `configs/ast-grep/csharp/`:C# 告警規則包([[Projects/CSharp規則包地基與回合結束檢查_計劃]]),消費專案在 `.lumos/lint.json` 的 `cs` 鍵宣告它,回合結束檢查與推送前的新增告警閘會擋新增的告警(接法寫在 `skills/csharp-idioms/SKILL.md` 的〈回合結束檢查〉)。三級各一份設定:`sgconfig.yml` 只載 `rules/`(接閘,首批只有 `configs/ast-grep/csharp/rules/cs-empty-catch.yml`)、`sgconfig-review.yml` 載 `rules-review/`(覆核,目前空的,放 `.gitkeep` 讓目錄存在)、`sgconfig-unwired.yml` 載 `rules-unwired/`(停放:地基那批三條 `configs/ast-grep/csharp/rules-unwired/cs-async-void.yml`、`configs/ast-grep/csharp/rules-unwired/cs-task-result.yml`、`configs/ast-grep/csharp/rules-unwired/cs-transactionscope-suppress-in-async.yml`,加上第一批資安規則(檔名都是 `cs-auth-` 開頭)與之後各計劃加的規則;有哪幾條以這個目錄與型錄〈告警型錄〉為準,這裡不逐條列)。一條規則一個檔、id 等於檔名、id 用 `cs-` 開頭;訊息開頭是型錄〈告警型錄〉的代號 `[SGC-n]`,不超過 120 字;每個規則檔都帶同一份規則層 `ignores`,只列產生碼的檔名(`.g.cs`、`.g.i.cs`、`.generated.cs`、`.designer.cs`、`.Designer.cs` 結尾,`TemporaryGeneratedFile_` 開頭,`.AssemblyInfo.cs`、`.AssemblyAttributes.cs` 結尾),不列 `obj/`、`bin/` 這種資料夾名(原因見摘要的 PITFALL);建置資料夾靠消費專案的 `.gitignore`。樣本放 `samples/bad|good/<規則 id>/`,好例裡 `review-fp-` 開頭的檔是停放級已知誤報的形狀,一定要被停放級命中;壞例裡 `known-miss-` 開頭的檔是已知漏的形狀,共用自檢不認得這個前綴,由各條規則自己的測試釘成 0 命中;樣本照第 2 層的樣本排除不當產品碼掃、不用有家。這個目錄不放自檢程式。
- 讀表與自檢的程式不在這裡:兩個語言共用 [[Systems/kotlin規則包]] 的那支自檢程式(選擇點走 `--choice-pack`、告警規則包走 `--alert-pack` 兩種參數模式),這一篇不另有一份。掃描、挑壞法、要不要求的判定在 [[Systems/規格閘]];跑壞法的執行核心與 C# 專屬的跑法在 [[Systems/guard-kill]]。
- `configs/ast-grep/csharp/rules-unwired/cs-metriccollector-null-scope.yml`:指標規則([[Projects/CSharp_OpenTelemetry指標條款_計劃]]),抓測試裡收集器的範圍傳 null。它配技能檔的〈指標當驗收證據〉一節:那一節教指標類驗收條款怎麼寫成測試(計數類綁測試、延遲百分位這類只能靠人看營運環境),節尾的〈機檢〉講這條規則。這條只對測試碼有意義、只當停放級提醒;已知漏六種與已知誤報一種都留了樣本、由它自己的測試釘住現況,這一版不修。技能檔那一節的條款範例、好例壞例也各有一支測試守(範例不出現收費字眼、好例先等再讀、該節寫的代號等於規則檔的代號)。

## 自檢

改型錄或規則包之後跑這一條,要「問題 0 個」(2026-12-08 實跑:選擇點表 114 列,乾節點規則 3 列,問題 0 個):

```
python3.14 configs/ast-grep/kotlin-android/check.py --choice-pack --catalog skills/csharp-idioms/checks-catalog.md --rules configs/ast-grep/csharp-choice --choice-prefix CS- --arid-prefix CA- --sample-ext .cs --first 'CS-1=$A >= $B' --first 'CS-2=$A <= $B' --first 'CS-3=$A > $B' --first 'CS-4=$A < $B'
```

`--first` 那四項是「比較列挑到時哪個候選排第一」的對照表(邊界互換),正式的值放在語言表 C# 那一列;手跑自檢時要照抄一份傳進去,兩邊不一致時以語言表為準、把這裡的命令改掉。要裝 ast-grep。

改告警規則包(`configs/ast-grep/csharp/`)、型錄〈告警型錄〉或技能檔提到規則代號的地方之後跑這一條,要印「告警規則包自檢通過」(2026-12-24 實跑:17 條規則,接閘 1、覆核 0、停放 16;停放的 16 條裡 12 條是 cs-auth- 開頭的資安規則):

```
python3.14 configs/ast-grep/kotlin-android/check.py --alert-pack --rules configs/ast-grep/csharp --id-prefix cs- --code-prefix SGC- --catalog skills/csharp-idioms/checks-catalog.md --catalog-section 告警型錄 --skill skills/csharp-idioms/SKILL.md --skill skills/csharp-idioms/security.md --skill skills/csharp-idioms/performance.md --skill skills/csharp-idioms/choice-points.md --fp-must-hit --require-ignores
```

它查:id 不重複、`cs-` 開頭、等於檔名;嚴重度對目錄(`rules/` 只收 error、warning,`rules-review/` 只收 info,`rules-unwired/` 各級);訊息以 `[SGC-n]` 開頭、有分號與「改用/改成」、不超過 120 字;每條規則壞例至少中一處、好例三級都不中(`review-fp-` 的規矩見上);三級設定載到的規則跟目錄一致;規則層 `ignores` 八項檔名帶齊;型錄〈告警型錄〉每條代號有一列、每列欄位數跟表頭一樣、「規則 id」就是規則檔裡那條規則、「級別」等於規則所在目錄、出處不空;技能檔寫的「`規則 id`(型錄代號 SGC-n)」跟規則檔一致,而且規則包每條規則都要有這個標註。`--catalog`、`--skill` 明給的檔不在或不是 UTF-8、`--catalog-section` 明給的節型錄裡沒有,都算問題(以 1 結束),不會印「沒比對」放行。沒裝 ast-grep 以 2 結束、掃描失敗以 1 結束,都不印通過。

## 語言表各欄位為什麼這樣分

語言表(`_CHOICE_LANGS`,在選擇點程式旁;家是 [[Systems/規格閘]])以語言為鍵,Kotlin 一列、C# 一列,是選擇點這條鏈唯一的語言來源。欄位的值看程式;這裡記的是分組的理由。

| 組 | 放什麼 | 為什麼放語言表 |
|---|---|---|
| 身分與宣告 | 對應的測試平台 profile 名、訊息裡的語言名、宣告怎麼判、手動入口是不是無條件算 | 選擇點的語言跟「哪個測試平台守它」是一對一;C# 要專案明寫才算宣告、Kotlin 照舊無條件,這個差別是語言的屬性,不是各入口各寫一次的條件 |
| 型錄與規則包 | 型錄路徑與覆寫用的環境變數、規則包設定檔、選擇點與乾節點的列號前綴、排第一對照表、要不要每個比較列都有對照項、候選能不能補匯入 | 一次語法樹呼叫只能帶一個規則包,所以每個語言各掃一次;掃描輸出靠列號前綴歸類,前綴不屬於這個語言就算表壞 |
| 掃描讀檔 | 暫存檔副檔名、剝註解與字串的做法、要不要嚴格照 UTF-8 解、不算改到的行首樣式、測試檔的額外判法、自動產生的檔的判法、判讀材料的宣告樣式與圍欄語言名、外層宣告的取法 | 這些是「這個語言的原始檔長什麼樣」;寫成欄位,Kotlin 那一列填現況的值就逐字不變 |
| 生效日 | 生效日常數與它的環境變數名 | 新語言上線要能單獨開關、單獨回退,不能動到 Kotlin 的生效日 |
| 文字編輯 | 空值合併與非空斷言的字面、換行結不結束陳述、方法名的列命中的是不是識別字本身、字串前綴字元、落在字串或註解裡的命中丟不丟 | 套壞法是文字替換,語法差異集中成參數,編輯函式兩個語言共用一支 |
| 跑法 | 額外帶的環境變數、要不要讀結果檔、支不支援合批編譯、要不要暖身、支不支援逐測試覆蓋、編不過的錯誤行樣式、輸出截斷時要留下的行樣式 | 執行核心是一般的破壞測試指令也共用的;C# 專屬的跑法查這幾欄、而且只在選擇點的呼叫端打開時才生效(見 [[Systems/guard-kill]]) |

不放語言表的:副檔名(由測試平台表那個 profile 的值衍生,不另寫一份)、骨架指令、「跑過幾支」的讀法、環境缺件的樣式——這些是測試工具通用的讀法,留在以 profile 為鍵的那幾張表([[Systems/test-profile-multiplatform]])。分工的理由見摘要的 WHY。

外層宣告的取法是實作階段才加的欄位:C# 的宣告樣式只認型別宣告,而真實的類別常超過 Kotlin 段材料往上找 120 行的上限,沿用會讓判讀材料的外層宣告是空的。

## 怎麼改

1. 加一列:型錄加列(列號往後加)、規則包加同 id 的規則、樣本加命中與不中各至少一筆,跑自檢到 0 個問題。候選先在真的 .NET 小方案換過、建置過、跑過測試,把編不過的形狀寫進型錄說明段。
2. 需要運算元的列(比較、邏輯、算術、空值、前綴 `!`)一律用「帶外框程式的樣式加選擇器」寫(原因見摘要的 PITFALL)。
3. 型別敏感、實測會編不過的互換先不收:C# 這一版不做合批編譯,編不過的壞法每一筆都要人處置。
4. 後端業務寫法的列走 [[Projects/CSharp型錄與業務選擇點_計劃]](第二批 `CS-48` 起)、常見業務寫法的兄弟互換走 [[Projects/CSharp選擇點第三批_計劃]](第三批 `CS-76` 起);挑不出單行選擇點的業務情境寫進型錄〈情境決策表〉,不收成選擇點列。
5. 新列不搶既有列:跟既有運算子列同一級(AOR、ROR、LCR、UOI)的新列,規則要自己排除「同一行已有既有列會命中」的形狀;加完用新舊規則包對同一份語料各跑一次 `choice-points` 比一次(原因見摘要的 PITFALL)。
