---
type: system
status: doing
created: 2026-12-05
updated: 2026-12-08
responsibility: 負責 C# 選擇點的 ast-grep 規則包(規則、樣本)與 C# 告警規則包(`configs/ast-grep/csharp/`:接閘、覆核、停放三級的規則、設定與樣本;地基 4 條、第一批資安 11 條、指標規則 1 條,資安與指標那 12 條全在停放級)、C# 型錄 checks-catalog.md 的內容與列號(含〈告警型錄〉的 SGC- 代號、〈資安涵蓋〉與它的〈沒檢查的〉)、技能文件的〈資安分析器配方〉〈資安自寫規則〉〈指標當驗收證據〉〈效能證據怎麼留〉與測試範本 `skills/csharp-idioms/test-templates.md`,以及選擇點語言表 C# 那一列的說明;C# 業務情境題在 `skills/csharp-idioms/checks-catalog.md` 的〈情境決策表〉(只給審查參考、不接閘);不負責型錄與告警包的自檢程式本身(在 kotlin規則包,共用自檢的 --choice-pack、--alert-pack 兩種參數模式)、不負責選擇點掃描與跑壞法的判定(在 guard-kill 與規格閘)、不負責回合結束鉤子與新增告警閘(在 回合結束寫法檢查 與 lint-new-gate)、不負責資安證據閘怎麼判分析器報告(在 安全證據閘)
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
tags:
  - type/system
  - status/doing
  - scope/stack-knowledge
summary: |-
  WHY:C# 的選擇點表放在 C# 慣例 skill 的資料夾、語法樹規則另放一個規則包目錄,讀表與自檢共用 [[Systems/kotlin規則包]] 那支自檢程式(帶參數);C# 專屬的資料(比較列排第一的對照表)放語言表、當參數傳進去,不寫進那支自檢程式 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 4] [因:類別、錨點、型別前提的詞表兩個語言本來就共用,另抄一份自檢會變成兩套實作;自檢程式載入時若去讀 C# 的表,C# 表壞會連 Kotlin 的情境題一起壞] [不選:替 C# 另寫一支自檢程式;把 C# 的對照表寫進自檢程式] [test:t_cs_choice_catalog_selfcheck]
  WHY:語言表只放選擇點這條鏈專用的東西(型錄、規則包、列號前綴、文字編輯的語法、C# 跑法要帶什麼、要不要暖身、錯誤行樣式);測試工具通用的讀法(骨架指令、跑過幾支、環境缺件)留在以 profile 為鍵的表,副檔名由 profile 表衍生、不另寫 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 1,設計審架構席要求說明落在這一篇] [因:接手的人找「某個測試工具的輸出怎麼讀」只去 profile 表、找「選擇點對某個語言怎麼做」只來語言表;同一份資料兩處各寫一份會漂] [不選:語言表另寫副檔名與輸出讀法] [test:t_cs_choice_lang_table]
  WHY:C# 的列號前綴用 CS-(選擇點)、CA-(乾節點),跟 Kotlin 的 C-、A- 不重疊 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 2、4 與〈實務隱患〉資料遷移] [因:掃描輸出靠前綴分選擇點、乾節點與表壞;治理帳的壞法事件不加語言欄,依列號分組的統計靠前綴才不會把兩個語言併成同一列;舊版工具讀到 CS- 只是排到最後、不會出錯] [不選:兩個語言共用同一組前綴、帳上另加語言欄(要改帳的形狀)] [test:t_cs_choice_mixed_langs]
  WHY:第一批只收 47 列選擇點加 3 列乾節點(運算子、空值、刪陳述與通用的 API 兄弟寫法);後端業務寫法另開 [[Projects/CSharp型錄與業務選擇點_計劃]](第二批收 22 列,選擇點表現在共 69 列),型別敏感的互換留之後的批次 [出處:[[Projects/CSharp選擇點回指_計劃]]〈為什麼〉與〈不做〉] [因:引擎改動碰推送閘、要高風險審查,型錄是內容、量大而風險型態不同,合在一起一輪審不完;C# 這一版不做合批編譯,編不過的壞法每筆都要人處置,所以實測會編不過的幾組先不收] [代價:第一批時冪等、補償、對帳捨入這類業務選擇沒有壞法可挑(第二批補了對帳捨入,其餘幾類見那份〈不做〉)]
  WHY:第二批業務寫法的收列標準照 Kotlin 型錄第三批:兩種寫法都合法、編得過、測試分得出,哪一個對取決於業務,每列寫要問作者的業務問題;另加一道:每列要在開工前硬門經引擎套上壞法、建置、被測試殺掉才收 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈為什麼〉、〈開工前硬門〉] [因:永遠只有一邊對的寫法存活也問不出業務題,歸靜態告警;沒經引擎實跑的列收進來就是帶著推定上線] [不選:照草案 37 列全收] [test:t_cs_choice_biz_rows_wellformed]
  WHY:冪等、補償、訊息重送、快取一致不收成選擇點列,寫成型錄〈情境決策表〉D-1 到 D-16 只給審查參考、不接閘 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈不做〉、範圍 6] [因:這幾類錯在整段流程或兩行的先後,沒有換一個字就變成另一種合法行為的單行寫法;推送前的情境題閘只讀 Kotlin 型錄,C# 要接得另做一條鏈] [不選:硬收成選擇點列;替 C# 另做情境題鏈] [代價:這四類只靠審查與之後的測試守衛] [test:t_cs_situations_content_only]
  WHY:JWT 驗證旗標、整個 `[Authorize]` 拿掉、拿掉 `.RequireAuthorization()`(CS-57 空號)、非同步延續換 `Suppress` 歸靜態告警;catch 裡裸 `throw;`、`ClockSkew` 不收;取消權杖換 `default`、`UtcNow` 與 `Now` 互換緩收;`Distinct`、`Trim` 整個呼叫拿掉與 `WhenAll`↔`WhenAny`、`Add`↔`TryAdd` 這版不收 [出處:[[Projects/CSharp型錄與業務選擇點_計劃]]〈不做〉、〈舊否決比對〉] [因:關掉驗證沒有合法的另一邊;裸 throw 與取消權杖最常見的形狀編不過(CS0161、CS0121);ClockSkew 是連續數值問不出業務題;UtcNow 與 Now 在 UTC 的 CI 上多半存活;最後四項沒經開工前硬門] [不選:照收再靠放行處置]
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
  RULE:資安自寫規則要離開停放級,除了上面那條「樣本外判到 10 處以上、誤報一成以下」,還要先備齊四件:逐項拿掉規則條件的改壞證據(每拿掉一個比對樣式、正規式選項或結構條件,都有一支樣本變紅)、規則檔頭每一項已知漏各有一支 known-miss- 開頭的壞例樣本並釘 0 命中、帶已知誤報樣本的先收窄到樣本不中再重量、要進回合結束檢查的先量掃描秒數(三萬行的平坦檔與單句一萬層的長鏈各只跑那一條,都要在 2 秒內) [依據:審計] [since:2026-12-08] [confirmed:2026-12-08] [retire:when-gone:skills/csharp-idioms/checks-catalog.md::cs-auth-]
  WHY:資安規則「逐項拿掉規則條件」的改壞證據在停放時不做、升級前才做 [出處:[[Projects/CSharp資安靜態檢查_計劃]] 2026-12-08 裁定採乙] [因:升級前要重量樣本外,那時規則形狀還會動,現在補的證據到時要重做;SGC-8、SGC-10 這一版改了規則本體,所以已經先做] [不選:這一版就把 11 條都補齊]
  PITFALL:帶已知誤報樣本(review-fp- 開頭)的規則搬進接閘級或覆核級,共用自檢就不過 [出處:[[Projects/CSharp資安靜態檢查_計劃]]〈實測〉八、十] [根因:自檢不准接閘級與覆核級命中任何好例,已知誤報樣本也算好例] [repro:把 cs-auth-minimal-endpoint-without-authorization.yml 搬進 rules/ 跑共用自檢,3 個問題] [修法:先把規則收窄到樣本不中、樣本改名成一般好例、重量樣本外] [影響:SGC-11、13、15、17、18 五條照現在的形狀沒有直接升級的路;SGC-13 的設定鍵名誤報是其中一例,清單型的 SGC-11 收窄不了就留在停放]
  PITFALL:SGC-10 的原型抓 AllowAnyOrigin() 配 AllowCredentials(),每一次命中都不是真問題 [出處:[[Projects/CSharp資安靜態檢查_計劃]] 設計審第一輪] [根因:寫規則時只讀了文件的警告句、沒實跑;這種寫法框架建政策時就丟例外,服務起不來] [修法:只留判斷一律回 true 的 SetIsOriginAllowed 配 AllowCredentials()] [防回歸:好例 FrameworkRejectsAnyOrigin.cs(共用自檢要求好例 0 命中),t_csharp_rulepack_security_rules 另釘它 0 命中]
  WHY:技能文件的負向斷言(提到覆核或停放設定檔的子句要帶否定詞、json 範本不准指到那兩份設定、提到 obj/ 或 bin/ 要同時提 .gitignore)只當一張列得出來的黑名單,不宣稱擋得住所有矛盾 [出處:[[Projects/CSharp資安靜態檢查_計劃]] 2026-12-08 裁定第 9 項] [因:原型五種改壞抓到四種,同一個子句裡接相反的話擋不到] [不選:只留整句釘——另起一句說可以接停放級時照綠] [test:t_csharp_idioms_skill_no_contradiction]
  WHY:指標規則 cs-metriccollector-null-scope(SGC-4,抓測試裡收集器範圍傳 null)放進這一包的停放級,而且只當提醒、不打算升級進閘 [出處:[[Projects/CSharp_OpenTelemetry指標條款_計劃]] 範圍 4、〈已裁定〉1 與 4(編排者依使用者授權代裁,待使用者複核)] [因:樣本外命中數是 0;官方允許刻意聽靜態全域 Meter 時傳 null,規則分不出這種正當用法;它只對測試碼有意義,而回合結束檢查預設不掃測試路徑,為一條規則改路徑規則不划算] [不選:另開一包放測試寫法規則;為它改回合結束檢查的路徑規則;放進 test-guard——test-guard 判的是斷言敷不敷衍,這條抓的是測試之間互相汙染,不是同一件事] [test:t_csharp_rulepack_unwired_dir]
  PITFALL:抓「建構式第一個參數是 null」用樣式寫法時,13 種寫法只抓到最基本的 1 種,具名參數、完整命名空間、目標型別 new 都漏,而且沒有任何警告 [出處:[[Projects/CSharp_OpenTelemetry指標條款_計劃]]〈實測〉二] [根因:ast-grep 的樣式比的是整段語法形狀,引數換成具名或型別多一段命名空間就不是同一個形狀] [修法:按語法節點比對(建構運算式與目標型別 new 各一支,引數認位置與具名)] [test:t_csharp_rulepack_metriccollector_null_scope_shape]
  WHY:技能檔〈指標當驗收證據〉的範例用下單管道(channel)當標籤,不用付款方式 [出處:[[Projects/CSharp_OpenTelemetry指標條款_計劃]]〈實測〉三、〈已裁定〉6] [因:範例條款裡的收費字眼會命中規格閘收費類的關鍵字,把寫這種條款的計劃判成風險高] [不選:沿用實驗當時的付款方式標籤] [test:t_csharp_idioms_metric_clause_section]
  REVISIT:2027-03-05 照 [[Projects/CSharp_OpenTelemetry指標條款_計劃]] RETIRE-IF 的量法量 cs-metriccollector-null-scope 的樣本外命中與誤報,數字寫回這一篇;到 2027-06-05 仍湊不到 20 筆就刪規則、只留文件
  WHY:第 5 層的效能只在技能檔寫〈效能證據怎麼留〉一節,不建 BenchmarkDotNet 或 k6 的比對工具 [出處:[[Projects/CSharp效能證據_計劃]]〈為什麼〉與〈已裁定〉1(編排者依使用者授權代裁,待使用者複核)] [因:推送前證據不收毫秒只收次數的裁定仍成立;後端沒有固定的量測機器,共用 CI 上的時間不可比;最常見的效能事故 N+1 能用查詢次數寫成一般測試] [不選:仿 Android 的基準比對指令做一支讀 BenchmarkDotNet 結果檔的比對] [test:t_csharp_idioms_perf_evidence_section]
  PITFALL:只斷言查詢結果的測試,把一道批次查詢改回逐筆(N+1)照樣全綠 [出處:[[Projects/CSharp效能證據_計劃]]〈實測〉一] [根因:兩種寫法回傳的資料一模一樣,只有送出的命令數不同] [修法:測試掛命令攔截器數命令,同一支跑兩種資料量並斷言次數相同] [test:t_csharp_idioms_perf_evidence_examples]
verified_by:
  - "[[Verification/2026-12-06_CSharp型錄與業務選擇點_開工前硬門]]"
  - "[[Verification/2026-12-06_CSharp選擇點實機驗收]]"
  - "[[Verification/2026-12-08_CSharp停放規則樣本外量測]]"
  - "[[Verification/2026-12-08_CSharp_OpenTelemetry指標條款_落地]]"
---
# csharp規則包

> 白話:改動選擇點([[Projects/改動選擇點都要有需求守住_計劃]])對 C# 用的兩樣東西——一張「這種寫法可以換成哪幾種壞寫法」的表(型錄),與一包用語法樹找出這些寫法在哪裡的規則(規則包)。這一篇另外說明工具裡那張「語言表」:選擇點對每個語言各自怎麼做,都查它。來源計劃:[[Projects/CSharp選擇點回指_計劃]]。

## 檔案與分工

- `skills/csharp-idioms/checks-catalog.md`:型錄,有選擇點要讀的兩節〈選擇點表〉〈乾節點規則〉,給審查參考、不接閘的〈情境決策表〉(`D-1` 到 `D-16`,業務情境;第二批各列的「對應決策表」欄指到重疊的 `D-` 列),告警規則包各條代號對照的〈告警型錄〉(`SGC-` 代號,見下面告警規則包那條),加上講資安規則各自對應哪一類風險、哪些沒檢查的〈資安涵蓋〉。壞法(候選樣板、型別前提、錨點)以它為單一來源;列號只准往後加,撤掉的列號記在表格前面那一行「已撤列號」。
- `configs/ast-grep/csharp-choice/sgconfig.yml`(設定檔)、`configs/ast-grep/csharp-choice/rules-choice/` 底下依類別分檔的選擇點規則(`ror.yml` 比較與相等、`lcr.yml` 邏輯、`uoi.yml` 前綴否定、`aor.yml` 算術、`sbr.yml` 刪陳述、`nul.yml` 空值處理、`api.yml` API 兄弟寫法;第二批 `CS-48` 起的業務寫法也照類別放,API 類進 `api.yml`、SBR 類 `CS-53`、`CS-54`、`CS-72` 進 `sbr.yml`,不另開業務主題的檔,新樣本是 `choice-batch2.cs`)、`configs/ast-grep/csharp-choice/rules-arid/arid.yml`(乾節點)、`configs/ast-grep/csharp-choice/rules-syntax/error.yml`(語法錯誤):規則包。規則只負責「命中哪個語法節點、帶回哪些運算元」,規則 id 等於型錄列號;換成什麼不寫在規則裡。語法錯誤規則另收語法樹會剖錯的形狀,命中範圍內的選擇點略過(少檢查的方向)。
- `configs/ast-grep/csharp-choice/samples/`:樣本。每一列至少一筆命中與一筆不中,標記寫在行尾註解裡,自檢拿真的語法樹工具掃過核對。分七支:`choice-batch2.cs`(第二批 CS-48 起的業務寫法各列,資料存取、外呼韌性、權限、金額、交易、快取等形狀,見 [[Projects/CSharp型錄與業務選擇點_計劃]] 範圍 1–4)、`choice.cs`(運算子、空值、刪陳述各列)、`api.cs`(API 兄弟寫法)、`api-guards.cs`(API 列的位置限定,逐列各放)、`arid.cs`(乾節點)、`error.cs`(語法樹會剖錯的形狀)、`broken.cs`(文法不認得的語法;故意編不過,另放一支免得剖壞別的樣本)。樣本只求剖得出語法樹,不求編得過。
- `skills/csharp-idioms/SKILL.md`:C# 慣例 skill。跟型錄同資料夾所以歸這一篇管;它的〈選擇點〉節是給消費專案看的設定與注意事項,內容變了(開跑前檢查擋什麼、哪些情形記跑不出結果、哪些檔不挑)要跟著改。
- `configs/ast-grep/csharp/`:C# 告警規則包([[Projects/CSharp規則包地基與回合結束檢查_計劃]]),消費專案在 `.lumos/lint.json` 的 `cs` 鍵宣告它,回合結束檢查與推送前的新增告警閘會擋新增的告警(接法寫在 `skills/csharp-idioms/SKILL.md` 的〈回合結束檢查〉)。三級各一份設定:`sgconfig.yml` 只載 `rules/`(接閘,首批只有 `configs/ast-grep/csharp/rules/cs-empty-catch.yml`)、`sgconfig-review.yml` 載 `rules-review/`(覆核,目前空的,放 `.gitkeep` 讓目錄存在)、`sgconfig-unwired.yml` 載 `rules-unwired/`(停放:地基那批三條 `configs/ast-grep/csharp/rules-unwired/cs-async-void.yml`、`configs/ast-grep/csharp/rules-unwired/cs-task-result.yml`、`configs/ast-grep/csharp/rules-unwired/cs-transactionscope-suppress-in-async.yml`,加上第一批資安規則(檔名都是 `cs-auth-` 開頭)與之後各計劃加的規則;有哪幾條以這個目錄與型錄〈告警型錄〉為準,這裡不逐條列)。一條規則一個檔、id 等於檔名、id 用 `cs-` 開頭;訊息開頭是型錄〈告警型錄〉的代號 `[SGC-n]`,不超過 120 字;每個規則檔都帶同一份規則層 `ignores`,只列產生碼的檔名(`.g.cs`、`.g.i.cs`、`.generated.cs`、`.designer.cs`、`.Designer.cs` 結尾,`TemporaryGeneratedFile_` 開頭,`.AssemblyInfo.cs`、`.AssemblyAttributes.cs` 結尾),不列 `obj/`、`bin/` 這種資料夾名(原因見摘要的 PITFALL);建置資料夾靠消費專案的 `.gitignore`。樣本放 `samples/bad|good/<規則 id>/`,好例裡 `review-fp-` 開頭的檔是停放級已知誤報的形狀,一定要被停放級命中;壞例裡 `known-miss-` 開頭的檔是已知漏的形狀,共用自檢不認得這個前綴,由各條規則自己的測試釘成 0 命中;樣本照第 2 層的樣本排除不當產品碼掃、不用有家。這個目錄不放自檢程式。
- 讀表與自檢的程式不在這裡:兩個語言共用 [[Systems/kotlin規則包]] 的那支自檢程式(選擇點走 `--choice-pack`、告警規則包走 `--alert-pack` 兩種參數模式),這一篇不另有一份。掃描、挑壞法、要不要求的判定在 [[Systems/規格閘]];跑壞法的執行核心與 C# 專屬的跑法在 [[Systems/guard-kill]]。
- `configs/ast-grep/csharp/rules-unwired/cs-metriccollector-null-scope.yml`:指標規則([[Projects/CSharp_OpenTelemetry指標條款_計劃]]),抓測試裡收集器的範圍傳 null。它配技能檔的〈指標當驗收證據〉一節:那一節教指標類驗收條款怎麼寫成測試(計數類綁測試、延遲百分位這類只能靠人看營運環境),節尾的〈機檢〉講這條規則。這條只對測試碼有意義、只當停放級提醒;已知漏六種與已知誤報一種都留了樣本、由它自己的測試釘住現況,這一版不修。技能檔那一節的條款範例、好例壞例也各有一支測試守(範例不出現收費字眼、好例先等再讀、該節寫的代號等於規則檔的代號)。

## 自檢

改型錄或規則包之後跑這一條,要「問題 0 個」(2026-12-06 實跑:選擇點表 69 列,乾節點規則 3 列,問題 0 個):

```
python3.14 configs/ast-grep/kotlin-android/check.py --choice-pack --catalog skills/csharp-idioms/checks-catalog.md --rules configs/ast-grep/csharp-choice --choice-prefix CS- --arid-prefix CA- --sample-ext .cs --first 'CS-1=$A >= $B' --first 'CS-2=$A <= $B' --first 'CS-3=$A > $B' --first 'CS-4=$A < $B'
```

`--first` 那四項是「比較列挑到時哪個候選排第一」的對照表(邊界互換),正式的值放在語言表 C# 那一列;手跑自檢時要照抄一份傳進去,兩邊不一致時以語言表為準、把這裡的命令改掉。要裝 ast-grep。

改告警規則包(`configs/ast-grep/csharp/`)、型錄〈告警型錄〉或技能檔提到規則代號的地方之後跑這一條,要印「告警規則包自檢通過」(2026-12-08 實跑:16 條規則,接閘 1、覆核 0、停放 15;停放的 15 條裡 11 條是 cs-auth- 開頭的資安規則):

```
python3.14 configs/ast-grep/kotlin-android/check.py --alert-pack --rules configs/ast-grep/csharp --id-prefix cs- --code-prefix SGC- --catalog skills/csharp-idioms/checks-catalog.md --catalog-section 告警型錄 --skill skills/csharp-idioms/SKILL.md --fp-must-hit --require-ignores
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
4. 後端業務寫法的列走 [[Projects/CSharp型錄與業務選擇點_計劃]](第二批 `CS-48` 起);挑不出單行選擇點的業務情境寫進型錄〈情境決策表〉,不收成選擇點列。
