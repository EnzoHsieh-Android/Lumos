---
type: system
status: done
created: 2026-07-02
updated: 2026-12-24
self_audit: sonnet/2026-08-21
about_code_stamp: batch-2026-08-23/2026-08-23/082e219ba898
responsibility: 負責測試 profile 與平台設定的載入(.lumos/config.json 的 platforms 與單平台寫法的 test)、綁定寫法的平台前綴解析、平台測試索引,以及平台底下的模組指令表(module_cmds)與依模組選測試指令的共用查法;不負責認一支檔屬於哪個 Gradle 模組(Systems/gradle模組認法)、不負責拿查到的指令去跑或判定(合約測試閘在 Systems/bound-tests-gate、殺傷力驗證在 Systems/guard-kill)
related:
  - "[[Systems/check-t-sentinel]]"
verified_by:
  - "[[Verification/2026-07-02_multiplatform-test-binding]]"
  - "[[Verification/2026-07-25_CheckT-Python-profile]]"
  - "[[Verification/2026-08-21_L4交叉審計30節點清帳]]"
  - "[[Verification/2026-09-08_iOS與Node補棧合成樣本測試]]"
  - "[[Verification/2026-09-12_Java補棧合成樣本測試]]"
  - "[[Verification/選擇點寫回_真實專案試用_2026-12-13]]"
  - "[[Verification/多模組依模組選測試指令實驗專案實跑]]"
  - "[[Verification/選擇點與人裁依模組換指令實驗專案實跑]]"
  - "[[Verification/2026-12-17_路徑開頭與測試骨架跟著模組走_實跑]]"
  - "[[Verification/2026-12-18_iOS補棧在真實App重驗]]"
  - "[[Verification/2026-12-23_iOS多模組依套件換指令實跑]]"
  - "[[Verification/2026-12-24_iOS測試照名字對到完整名稱實跑]]"
plan_refs:
  - "[[Projects/多平台合約測試綁定_計劃]]"
tags:
  - type/system
  - status/done
  - scope/guards-gates
summary: |-
  KEY:單一圖譜跨平台綁測試——config 從單 test_profile 擴為 platforms 多根多 profile map;`[test:]` 的「平台:名稱」寫法 的**平台前綴**(android/backend/maestro/playwright)★注意:平台前綴≠profile 名★——profile 名截至 2026-09-12 共 10 個鍵(csharp-xunit/kotlin-junit/java-junit/maestro/playwright/dart/python/swift-xctest/node-jest/node-vitest,其中 node-vitest 是 node-jest 的別名)——★這串每次補棧都要跟著改★:2026-09-08 加 swift/node、2026-09-11 加 python 時都漏了,2026-09-12 補回;兩者同名的只有 maestro/playwright,android 對應 kotlin-junit、backend 對應 csharp-xunit
  KEY:向後相容以「config 有無 platforms 鍵」為信號(multiplatform bool)——無 platforms=legacy,resolve 不切分整串當方法名,舊 test_profile/裸 `[test:]` 只寫名稱 照舊
  KEY:default_platform 規則——多平台缺省即報錯(不猜);未定義平台前綴(半形冒號、前面長得像平台名)Check T 明確報錯(不 fallback);前面含空白、中文或用全形冒號的整串當名稱(2026-10-15 起,見 [[Projects/測試名收自由字串_計劃]])
  KEY:新增內建 profile maestro(綁 flow name:,file_must_match=^appId: 濾非flow yaml,\s*$ 錨多字 name NO MATCH)/ playwright(2026-10-15 起改收句子名:標題整串比對,見 [[Projects/測試名收自由字串_計劃]];maestro 刻意不跟)
  KEY:file_must_match 是 discover 選填 knob(讀檔後去註解前過濾,.get() 相容無此鍵的舊 profile)
  KEY:guard bind/scaffold --platform 旗標——平台另帶(2026-10-15 起 bind 收句子名、名稱有冒號時必帶 --platform;scaffold 拿名字產程式碼,維持識別字,見 [[Projects/測試名收自由字串_計劃]]),bind 寫 `[test:]` 的「平台:名稱」 去重/verify 比完整 ref;scaffold 範本/scaffold_ext/測試目錄偵測跟平台 root 走
  KEY:天花板——Check T 只驗測試識別子存在,不驗跑綠(CI 的事);E2E 要裝置/瀏覽器(無裝置才 skip);跨 repo 只讀不寫
  KEY:swift-xctest / node-jest(=node-vitest 別名) profile(2026-09-08,[[Projects/iOS與Node後端補棧_計劃]];Swift 那半 2026-12-18 在兩個開源 App 複本上重驗過,見 [[Verification/2026-12-18_iOS補棧在真實App重驗]];Node 那半仍只有合成樣本測試)=第 7、8 個 profile:SWIFT_TEST_RE 兩代並收(XCTest `func test*` 靠 lookahead 限前綴、Swift Testing `@Test` 巨集任意名,修飾詞可夾中間)+suffix 目錄模式(頂層 *Tests,pure/state 排除 *UITests,behavioral 只認 *UITests);JEST_TEST_RE 認 test/it/describe('名') 含 .only/.skip/.concurrent/.todo/.fails(2026-10-15 起標題整串比對)+檔名錨 *.test.*/*.spec.*(`__tests__/` 下無後綴檔不在錨內=天花板)+scaffold_name {m}.test [test:t_swift_profile_discovery] [test:t_node_jest_profile_discovery]
  KEY:dart profile(2026-07-26,taroko_app Flutter 接入)=第 6 個 profile:DART_TEST_RE 認 test('名')/testWidgets('名')(2026-10-15 起標題整串比對,$ 插值不收,見 [[Projects/測試名收自由字串_計劃]])+檔名錨 *_test.dart+comment_strip=c-style(Dart 有雙式註解;2026-10-15 起 c-style 剝註解認得字串)+scaffold_name={m}_test;dirs pure=test/、behavioral 含 integration_test/ [test:t_dart_profile_discovery]
  KEY:python profile(2026-07-25,[[Projects/CheckT-Python-profile_計劃]])=第 5 個 profile:行首錨 PYTHON_TEST_RE+檔名錨 file_name_match(basename fnmatch,新欄位,與 maestro file_must_match 內容錨是兩機制)+comment_strip="none"+scaffold_name 模板;discover_test_methods 的註解剝離改語言感知(c-style 預設向後相容)——根因:原對所有語言剝 /*..*/,Python 檔中文註解/字串的巧合配對會吃掉大段內容(本 repo 實測 260→94)。新欄位放 TEST_PROFILES dict 靜態值(multiplatform 路徑繞過 load_test_profile,dict 直達兩路徑都吃到)
  KEY:★[2026-09-12 代碼審 r1 三席同報]JAVA_TEST_RE 原本的無界中段是個洞,不是取捨★——①資安席造出可用的假證據:掛註解的誘餌方法不是 void、後面一支完全沒掛註解的空方法被 discover_test_methods 收成真測試,合約閘照樣放行(打穿 bound-tests-gate 的核心保證) ②正確性席:@DisplayName 這類帶字串的註解裡若出現 void 某某( ,真測試整支消失 ③外家席與邊界席各自量到 1MB 的檔要 43 秒,而這支掃描每次健檢與推送前都跑。修法三件一起:中段改成括號感知且不准跨 ; 與方法體大括號、上限 600 字元;java-junit profile 的 comment_strip 改 "c-style+strings"(掃描前連字串字面一起剝,新模式,其他 profile 不受影響);方法名首字允許非 ASCII。★KOTLIN_TEST_RE 同病(席位量到兩萬個註解 11 秒)也加了上限★ [test:t_java_profile_discovery,t_test_regex_scan_bounded]
  KEY:[2026-09-12 Java 補棧]加內建 profile java-junit(exts=.java、目錄慣例照抄 kotlin-junit 的 test/androidTest)。★方法正則不能照抄 Kotlin 那條★——Kotlin 版用 [^{]*? 擋住跨方法體,但 Java 的參數化註解自己帶大括號(@ValueSource(ints = {1, 2, 3})),照抄會整支漏掉;JAVA_TEST_RE 改用非貪婪 .*?,靠「JUnit 規定測試方法必須回傳 void」收斂成「註解之後最近的一個 void 方法名」。代價:@Test 標在非 void 方法上(JUnit 會拒跑)會抓到下一個 void 方法名。補上這支 profile 的副作用是 .java 的 symbol_profile 不再被標「猜得很弱」(反查的搭檔判定找得到同語言的測試 profile 了) [test:t_java_profile_discovery]
  DEP:[[Systems/check-t-sentinel]]
  TEST:t_maestro_profile_discover｜t_playwright_profile_discover｜t_load_platforms｜t_resolve_test_refs｜t_multiplatform_guard_list｜t_multiplatform_doctor_check_t｜t_archive_live_guard_multiplatform｜t_guard_trace_multiplatform｜t_guard_bind_scaffold_platform(全綠(★「333」為當時全量口徑,已漂;相關 9 支測試現合計 25 斷言全過(2026-08-21 程式碼實證)★))
  VERIFY:[[Verification/2026-07-02_multiplatform-test-binding]]
  WHY:[2026-10-15 [[Projects/筆記指令健檢與規格閘小修_計劃]]]平台 root 不存在的警告同一次執行只印一次(模組層集合記 (平台, root)),load_platforms 每個呼叫端共用 [出處:web 示範規格閘一次跑印三行同一句] [因:重複的警告讓人以為有三個問題] [test:t_platform_root_warning_once]
  WHY:compile_check 對 C# 平台一律當關:沒寫不做,明寫 true 也不做、只提醒一行(判法在讀這個鍵的那一支,查選擇點語言表「支不支援合批編譯」) [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 6 與設計審第二輪] [因:合批編譯要一條只建置、不跑測試的指令,Gradle 把任務名機械改掉就有,dotnet 得由工具解析並改寫使用者的測試指令,設計審連兩輪在這裡被打穿,同類工具(Stryker.NET)也是把編不過記成狀態交人看] [不選:從測試指令推建置指令] [代價:編不過的壞法每個多付一次失敗的建置、要人逐行處置] [test:t_cs_choice_no_compile_batch]
  PITFALL:設定檔形狀壞掉(profile 寫成清單或物件、巢狀過深)時宣告判斷丟例外,純 Kotlin 專案原本正常的選擇點入口改印堆疊 [出處:[[Projects/CSharp選擇點回指_計劃]] 實作階段獨立找錯(次要)] [根因:宣告判斷只接不是合法 JSON 與讀不了兩種例外,而 Kotlin 的手動入口與推送前那一圈現在都先問這一支] [修法:拿去查表會丟的型別錯誤與巢狀過深也當沒宣告] [test:t_cs_choice_fix_config_bad_shapes]
  WHY:「專案有沒有明寫某個 profile 的平台」是平台載入旁的一支共用判斷,誠實層與選擇點的要求判定都呼叫它、兩層不互相呼叫;platforms 裡有一個平台的 profile 名打錯就整份不算宣告 [出處:[[Projects/CSharp選擇點回指_計劃]]〈用詞〉與範圍 3] [因:平台載入在沒設定、打錯時退回 csharp-xunit 預設,有沒有宣告不能看它的回傳;原本的方向是誠實層讀選擇點層,反過來呼叫會變成兩層互相依賴] [不選:各層各寫一份宣告判斷] [test:t_cs_choice_requirement]
  WHY:C# 綁定測試的存在性檢查(TEST_METHOD_RE)認 xunit、NUnit、MSTest 三家的官方測試屬性與名字以 Fact、Theory 結尾的,不認自訂屬性(出口是專案自設 test.method_regex);剝字串用照 C# 語法寫的 csharp+strings,自設正則被採用時退回 c-style [出處:[[Projects/CSharp測試屬性共用清單_計劃]] 範圍 1、2 與設計審] [因:只認 xunit 時 NUnit、MSTest 專案綁的測試一律判偽證據被擋;Java 那種一般 C 式剝法不認 @$"…" 與三個以上引號的原始字串,字串裡的假測試照收、字串外的真測試反被吃掉;自設正則可能從字串取名,連字串一起剝會全取不到] [不選:另案只驗 xunit;照抄 Java 的 c-style+strings;用 Roslyn 認測試方法(要裝 .NET SDK)] [test:t_bound_tests_cs_test_method_re_frameworks,t_bound_tests_cs_test_method_re_negatives,t_bound_tests_cs_custom_regex_keeps_strings]
  WHY:平台測試索引多掛一個「測試原文裡有定義的名字」查詢入口,集合由建索引的函式自己記(照平台各一份)、掛在取測試原文的函式上,判讀端只讀 [出處:2026-12-09 [[Projects/體檢變慢_計劃]]] [因:條款綁的測試名找不到時要分「寫錯」或「設定認不到」,原本每個名字各拿一條正則掃整份測試原文,體檢一次七千多次約 16 秒] [不選:索引多加一個回傳值(加回傳值漏改消費點的錯出過三次);判讀端自己掛快取(索引的快取會有兩套寫法)] [test:t_doctor_scans_do_not_grow_with_note_count]
  PITFALL:測試名含空白時(Kotlin 反引號中文名),樣板寫 `--tests '*{method}'` 的跑測試指令把名字放到引號外、被殼層拆成好幾段,篩選失效、基準判不綠,那支測試在殺傷力、選擇點與合約測試閘裡整個不算,殺得掉的壞法被記成存活 [出處:2026-12-13 CompassKiosk 選擇點寫回試用,見 [[Verification/選擇點寫回_真實專案試用_2026-12-13]]] [根因:填 {method} 時一律再包一層 shlex 引號,不看樣板裡它已經在單引號中;init 骨架與手冊都是這種寫法,實驗專案測試名沒空白所以沒踩到] [修法:照 {method} 與 {python} 在樣板的引號狀態跳脫(單引號、雙引號、都不在三種;單引號外反斜線緊接佔位符當字面反斜線;Windows 照舊),一條規則涵蓋逐支、合併指令與合約測試閘] [test:t_run_cmd_method_inside_template_quotes]
  WHY:跑測試指令的 {method}、{python} 在 POSIX 上照佔位符在樣板裡的引號狀態跳脫,是這一類佔位符的唯一規則 [出處:2026-12-13 代碼審 code-測試名空白引號 r3 架構對齊席指出跟 lint 佔位符做法不同] [因:init 骨架已把 --tests '*{method}' 發到各消費專案,萬用前綴必須跟名字在同一個詞裡,一律引號會讓既有設定照樣拆開] [不選:一律 shlex 引號加被引號單獨包住就警告(lint 的 LINT_FILES_CSV、fzf 的做法)] [代價:多一支自寫的引號狀態掃描,不認 $(...)、$'...'、反引號這類巢狀語境] [test:t_run_cmd_method_inside_template_quotes]
  PITFALL:中文開頭、沒加反引號的 Kotlin 測試名綁了也說找不到,選擇點因此一個壞法都不跑 [出處:2026-12-16 派工] [根因:Kotlin 的測試名規則首字只收英文,Java 那條早就改了沒一起改] [修法:首字改收任何文字] [影響:規格閘與推送前的合約測試檢查從「找不到而擋」變成找得到、真的去跑] [同族:測試防竄改比對的名稱規則同一次改,不然當得了證據卻沒人看它有沒有被改弱;C# 查過本來就收] [test:t_kotlin_test_name_chinese_start]
  WHY:多模組專案依模組換測試指令,用平台底下一張選填的模組指令表(module_cmds,鍵是相對平台根的模組資料夾、值是那個模組的指令);工具從測試名找到測試檔、認出模組再查表,沒列到的模組與不屬於任何模組的測試照舊用平台的 run_cmd,所以有表必有 run_cmd [出處:[[Projects/多模組依模組選測試指令_計劃]]] [因:每個模組跑測試的 Gradle 任務都不一樣,一個平台只有一條指令時別模組的綁定測試一律找不到,見 [[Issues/多模組專案只能設一條測試指令]]] [不選:每個模組設成一個平台(每個綁定都要人手寫模組,寫錯照樣判測試存在、用錯指令跑);工具從資料夾推任務名(任務名因模組種類、風味、外掛而異);只寫表不寫 run_cmd] [代價:有表的平台每道閘一次執行要建一份測試名對測試檔的索引(修正關卡有受波及合約時兩份);鍵是資料夾不是 Gradle 模組路徑,使用者容易寫錯] [test:t_module_cmd_targets]
  WHY:模組指令表寫錯不丟例外:那個平台的資料記一句 module_cmds_error、表當成沒有、載入時印一次警告,由合約測試閘、規格閘、修正關卡與殺傷力驗證各自判證不出或記錯誤(這四條路上別的平台照常);選擇點流程是開跑前整次擋下(這次的守衛測試所屬的平台有一個表有錯就不跑、不寫帳),情境題人裁是事前拒絕 [出處:[[Projects/多模組依模組選測試指令_計劃]] 設計審 r1、r2] [因:合約測試閘把載入設定的例外當成沒有設定,只提醒不擋,而且所有平台一起不跑;表是最容易寫錯的新鍵(把 Gradle 模組路徑當鍵),丟例外等於寫錯一個字就關掉整道閘] [不選:沿用設定有錯就丟 ValueError;表有錯判紅(紅在規格閘代表新行為還沒做,風險低計劃會靠假的紅燈過關)] [代價:寫錯一個鍵,那個平台的綁定測試全部判證不出,高風險推送擋到修好為止] [test:t_module_cmds_config]
  WHY:表裡每一列在工具內部造成一份模組平台資料(原平台資料的複本、只換指令與跟指令連動的合批編譯旗標),它沒有自己的平台名、不放進 platforms,只能用平台名加模組資料夾兩格查到 [出處:[[Projects/多模組依模組選測試指令_計劃]] 設計審 r1] [因:platforms 被原樣當成筆記裡綁定可以寫的平台前綴表,另有靠平台數判斷與走訪全部平台的地方,放進去會被當成使用者宣告的平台;合成名字(平台名@模組)會撞名,也能被配方的平台欄或 --platform 手寫出來繞過分組] [不選:每個模組成為一個有名字的衍生平台] [test:t_module_cmds_config]
  WHY:模組平台資料的合批編譯旗標用那條模組指令重算,不沿用原平台的值 [出處:[[Projects/多模組依模組選測試指令_計劃]]〈設定與載入〉] [因:預設值是從指令推的,沿用會在原平台是純 Kotlin 任務、模組是 Android 任務時把合批編譯檢查安靜關掉] [test:t_module_cmds_config]
  WHY:同名測試一半在表內的模組、一半在沒列進表的地方(沒列的模組、平台根、專案裡的整份副本、buildSrc、另一個建置)時共用查法不回任何指令,回一句列出兩邊資料夾的錯誤,由呼叫端判證不出 [出處:[[Projects/多模組依模組選測試指令_計劃]] 設計審 r2 到 r4] [因:兩條都跑時平台指令多半跑不到表外那一份而紅,規格閘會把那個紅當成新行為還沒做、推送前重跑還會記一筆假的漏網;看資料夾結構推表外那一份算不算,連三輪各被一種版型打穿,錯的方向都是安靜少跑] [不選:兩條都跑;只跑表內那一條;看 Gradle 設定檔或建置邊界推斷哪一份算數] [代價:專案裡只要有一份表外的同名測試,那支綁定測試在高風險推送會被擋到把那個模組列進表、改名或移走副本為止] [test:t_module_cmd_targets]
  WHY:表的鍵在載入時就要過檢查並點名:資料夾裡要直接放著建置檔(Gradle 平台是 Gradle 建置檔、Swift 平台是 Package.swift)、每一段跟磁碟上的資料夾名逐字相同(大小寫與 Unicode 寫法)、不能經過符號連結、不含冒號;檢查時讀不到資料夾也算表有錯,不往外丟 OSError [出處:[[Projects/多模組依模組選測試指令_計劃]] 設計審 r2 到 r4] [因:認模組是字串逐字比對,不分大小寫的檔案系統上寫錯大小寫照樣找得到建置檔,但認出的模組對不到鍵、安靜落回 run_cmd;走測試檔不進符號連結的資料夾;外面有的呼叫端只接 ValueError、有的把 OSError 當成設定讀不動而整段放行] [不選:只寫進說明文件不檢查;比對前先把兩邊正規化(檢查會過、之後認模組照樣對不到鍵)] [代價:每次載入設定都重查檔案系統,很多鍵共用同一個上層資料夾時成本隨鍵數平方成長] [test:t_module_cmds_config]
  WHY:表有錯的警告同一次執行同一句只印一次,而且印的那一刻標準錯誤是程序原本那一個才記成講過;記號含平台根的絕對路徑 [出處:[[Projects/多模組依模組選測試指令_計劃]] 設計審 r3、r4] [因:把標準錯誤收起來的呼叫端有好幾處、底下會載入設定,收聲的那一次若記成講過,之後該看到的人就看不到;逐處備份還原會漏,也擋不住之後新增的收聲點;同一個程序先後載入兩個專案時不能互相吃掉] [不選:照平台根不存在那一行警告的做法(印了就記,由收聲的呼叫端自己備份還原)] [test:t_module_cmds_config]
  WHY:多平台設定(寫了 platforms)而最上層 test 裡有 module_cmds 時,載入設定在標準錯誤提醒一次,不擋、不記成表的錯誤 [出處:governance/review-reports/code-多模組依模組選測試指令/r1-intake.md 的 s1] [因:單平台專案加了第二個平台之後,原本寫在 test 底下的表安靜失效,症狀是別模組的測試找不到,從訊息看不出是表沒生效;同樣情形下最上層的 test.run_cmd 本來就有提醒] [不選:照設計時的決定不提醒(結果是紅不是假綠);記成表的錯誤讓綁定測試判證不出(最上層 test 整段不生效是既有行為,不該因這個鍵變成擋)] [test:t_module_cmds_config]
  WHY:表的鍵在磁碟上找不到逐字相同的名字時,用 Unicode 官方的不分大小寫比對(先分解、轉比對用小寫、再分解)找只差寫法的那一個 [出處:governance/review-reports/code-多模組依模組選測試指令/r1-intake.md 的 w2;Unicode 核心規格第 3 章 D145] [因:轉比對用小寫之後字串可能離開正規化的形式,只做合成再轉小寫時同一個名字的兩種寫法對不起來,訊息變成找不到同名的資料夾] [不選:先合成再轉小寫(原本的寫法)] [test:t_module_cmds_config]
  WHY:表的鍵查得到建置檔就照過;查不到時才分辨原因:對資料夾裡一個建置檔名問狀態(不列目錄),進不去講「讀不到資料夾」,不存在、路徑中間是檔、名字太長、檔名是繞圈的連結照舊講沒有建置檔 [出處:governance/review-reports/code-多模組依模組選測試指令/r1-intake.md 的 b1、r2-intake.md 的 h1 與 v2;Python 官方文件 os.path.exists 條目;POSIX opendir 條目] [不選:查建置檔之前先列目錄(列目錄要讀取權限、拿裡面的檔只要進入權限;只有進入權限的資料夾裡建置檔拿得到,卻會被講成讀不到)] [因:查檔案在不在的函式遇到權限不足也回不在,使用者會照「沒有建置檔」去找一個其實存在的檔] [test:t_module_cmds_config]
  WHY:共用查法的快取由一道閘的最外層建一份、往下傳給這道閘裡每個要查的地方,一次合約測試閘、規格閘各只建一次測試名對測試檔的索引;修正關卡判紀錄裡的測試那一項一次,受波及合約那一項用合約測試閘自己的一份,合計兩次 [出處:governance/review-reports/code-多模組依模組選測試指令/r1-intake.md 的 g2] [因:原本每一層各建一份,一次合約測試閘把平台根走兩遍、規格閘約三遍] [不選:做成整個程序共用的快取(要多一個檔案有沒有變的失效判斷)] [test:t_bound_prechecks_module_cmd]
  PITFALL:Swift 套件跑過測試後,編譯資料夾裡的測試進入點檔被當成真的測試(5 支找到 13 支),合約綁到那些名字會被當成存在 [出處:2026-12-18 自造套件實跑] [根因:找測試與掃程式碼共用的略過目錄清單沒有 .build 與 DerivedData] [修法:兩個名字加進共用清單;這張清單有九個讀者(找測試、符號檢查、健檢數檔、測試目錄偵測、派工鏡頭備援、計劃路徑判斷、選擇點覆蓋),改它是九處一起改] [影響:升級後原本綁到那些假名字的合約會變懸空被擋,改綁真的測試] [test:t_swift_discovery_skips_build_dirs] [[Projects/iOS跑過才算跑過_計劃]]
  WHY:模組指令表也收 swift-xctest,一個直接放著 Package.swift 的資料夾當一個模組;不讀 Package.swift 的內容 [出處:[[Projects/iOS多模組依模組選測試指令_計劃]]] [因:21 個開源 iOS App 有 13 個把測試放在本地套件裡,一條指令跑不到;清單檔常用迴圈產生目標、自訂路徑,讀內容會漏] [不選:每個套件設成一個平台] [代價:直接寫 xcodebuild 的表列一列只跑得到一個類別,要跑全部類別改用 [[Systems/xcodebuild-test轉接指令]]] [test:t_swift_module_cmds_config] [test:t_swift_module_cmd_targets]
  WHY:Swift 走訪測試檔時,沒有 import 測試框架、相對平台根的路徑也不像測試的檔不算,旁邊放著 workspace-state.json 的 checkouts 與 registry 不進去 [出處:[[Projects/iOS多模組依模組選測試指令_計劃]] 設計審 r1、r2] [因:正式碼的 func testConnection 與下載回來的相依套件會跟自己的測試撞名,使用者沒寫錯也被判證不出;平台根自己的名字是 clone 或工作樹的資料夾名,算進去同一個提交會有不同答案] [不選:只看 import(21 個專案會漏 56 支路徑像測試的檔);照資料夾名略過(會丟掉自己的測試);解析語法看繼承(要多一個工具)] [代價:只繼承自家基底類別、自己沒有 import、路徑也不像測試的真測試會被排除,寫法提示會講出條件;它跟別處的真測試同名時只跑別處那支、沒有提示] [test:t_swift_walk_test_files_only]
  PITFALL:認測試的樣式沒關的括號、字串或泛型重複很多次時會慢成平方級 [出處:2026-12-24 寫測試時量到,二十萬個井字 19 秒] [根因:每一個開頭都往後掃到檔尾才放棄] [修法:量詞用不回溯的,往後找結尾的幾段(原始字串、標記括號的退路、泛型參數)各自限長,標記後面的屬性不收標記自己] [觸發:每次健檢與推送前都會掃全部測試檔] [不適用:只掃一次的小字串] [test:t_swift_test_re_forms]
  WHY:認 Swift 測試的樣式改成標記括號收到五層、括號裡的字串當字串看、標記與函式之間收任意屬性、名稱收中文與反引號、收泛型參數 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]]〈實測〉] [因:21 個開源 iOS 專案 27235 個標記原本漏兩成多,漏掉的綁不了合約;新樣式全部認得、原本認得的一個沒少] [不選:叫 Xcode 列測試當索引(每次健檢與推送前都要編譯)] [test:t_swift_test_re_forms]
  PITFALL:主程式用舊版 Python 載入時整支崩掉 [出處:2026-12-24 推送前的相關測試抓到] [根因:測試樣式用了 3.11 才有的不回溯量詞,載入時就編譯樣式] [觸發:在檔案最外層編譯的正規式用新版才有的寫法] [不適用:直接執行 lumos 時開頭會先換到 3.14,走不到這行] [test:t_hook_event_timestamp_roundtrips_on_old_python]
aliases:
  - 多平台合約測試綁定
about_code:
  - scripts/lumos
---
# 多平台合約測試綁定（test-profile multiplatform）

讓**單一知識圖譜**把 ★INVARIANT★ 的 `[test:]` 綁到**不同平台**的測試（C# xunit / Kotlin JUnit / Maestro E2E / Playwright），解決舊機制「一 repo 一 profile、只掃自己 repo」的三道牆。設計與審計全紀錄見計劃節點 [[Projects/多平台合約測試綁定_計劃]]（design-loop 4 輪收斂）。

## 核心元件（scripts/lumos）

- `load_platforms(repo_root)`：讀 `.lumos/config.json` 的 `platforms` map（多根多 profile）。回 `{multiplatform, default_platform, platforms:{plat:{profile,root}}}`。無 `platforms` 鍵 → legacy 單一條目（向後相容）。
- `resolve_test_refs(inv_text, platforms, default_platform)`：`[test:...]` → `[(platform, name)]`。(2026-10-15 起每一格交給 `_split_test_ref`,規則見下面〈測試名收自由字串〉那段:單平台整串是名稱;多平台冒號前是已定義平台才是前綴,只有「半形冒號而且前面長得像平台名」的未定義前綴才 raise,其他整串是名稱。)
- `_platform_test_index(repo_root)`：惰性建「平台 → (method set, code haystack)」索引，Check T / `classify_invariants` / `cmd_archive` 共用（haystack 也跨 repo）。
- 新內建 profile `maestro` / `playwright`（見 `TEST_PROFILES`），`discover_test_methods` 新增 `file_must_match` 選填 knob。
- **本節點亦為 `test_profile` 機制（原 P5，`csharp-xunit`/`kotlin-junit`）的權威說明**——P5 當初未建 Systems 節點，此處一併涵蓋四 profile，不另建重複節點（L4 審計 2026-07-02 決策）。`csharp-xunit`=預設（`.cs`/`[Fact]`/頂層 `*Tests` suffix;2026-12-07 起存在性檢查也認 NUnit `[Test]`/`[TestCase]`/`[TestCaseSource]` 與 MSTest `[TestMethod]`/`[DataTestMethod]`,屬性名清單在 `_CS_TEST_ATTR_NAMES`、規則在 `_cs_test_attr_pattern()`,不認自訂屬性;`comment_strip` 是 `csharp+strings`(照 C# 語法剝註解、清字串),專案自設 `test.method_regex` 被採用時照 `custom_regex_strip` 退回 `c-style`,見 [[Projects/CSharp測試屬性共用清單_計劃]];任何平台的自設 `method_regex` 被採用時,`attr_hint` 改成指向自設正則,推送閘偽證據訊息與 doctor Check T 不再列內建屬性清單——那份清單這個專案已經不認;提示因此會帶設定檔裡的平台鍵,兩個讀者印出前都走 `_kill_esc`）、`kotlin-junit`=Android 單元（`.kt`/`@Test`/`src/` 下 rglob）。
- `guard bind` / `guard scaffold` 新增 `--platform` 旗標。

## vitest 與 .jsx(2026-10-15,[[Projects/前端框架從vue分出_計劃]] F1)

- 測試 profile 沒有新增:`node-vitest` 仍是 `node-jest` 的別名(同語法、同檔名錨),init 對 Vite 專案寫 `node-vitest` 只是讓設定看得出跑法;跑過證據那份表也加了同一個別名,見 [[Systems/bound-tests-gate]]。
- 符號 profile `typescript` 收 `.jsx`(原本沒有任何 profile 認領,純 `.jsx` 專案 init 猜不出 symbol_profile)。測試 t_init_skeleton_jsx_symbol_profile。

## 剝註解改成認字串(2026-10-15,[[Projects/前端框架從vue分出_計劃]] 代碼審 r3 G1)

`_strip_test_comments` 的 c-style 與 c-style+strings 兩種模式改走共用的 `_strip_c_comments`(2026-12-07 起多一種 `csharp+strings`,C# 那列用:走 `_strip_c_comments(blank_strings=True, csharp=True)`,掃描本體是照 C# 語法寫的 `_cs_strip_spans`,認 `$`、`$$`、`$@`、`@$`、逐字與原始字串,字串內容清空;見 [[Projects/CSharp測試屬性共用清單_計劃]])(Kotlin 建置檔判平台也用它,不留第二套):一條從左到右的掃描,字串裡的 `//` 與 `/*` 不再被當成註解(原本先剝註解再清字串,字串裡的網址會被截斷、`"/*"` 會吃掉後面一大段);c-style+strings 照舊把字串內容清空、保留引號。掃描本體跟測試名收自由字串那支 `_C_STRIP_PAT` 合成一套(原本叫 `_C_STRIP_RE`,已移除;2026-10-20 起寫成 pattern 字串、用時才編,理由見 [[Systems/python直譯器選擇]])(合併主線時收掉主線原本另一套掃描樣式,已移除):多認三個雙引號、三個單引號、C# 的 @ 加雙引號與反引號字串,量詞用佔有式。沒閉合的字串吃到行尾(多行字串與區塊註解吃到檔尾),不回溯,`"\` 重複這種 512KB 輸入也在毫秒級。python profile 照舊不剝。測試 t_strip_c_comments_shared_and_linear、t_strip_test_comments_strings_mode_kept。

## 相關系統
- [[Systems/check-t-sentinel]]（Check T/K 機制；本機制擴充其 discover 面為多平台多根）

## 測試名收自由字串(2026-10-15)

前端慣例是用一句話當測試名,舊設計「識別字名才可綁」讓示範專案 15 條條款全懸空。改法與理由在 [[Projects/測試名收自由字串_計劃]](推翻本篇原本 playwright 與 dart 的 NO MATCH 設計;多根多 profile 那條決策照樣成立)。

- 名稱規則一支 `_test_name_ok`:不空、至多 200 字、不以減號開頭、不含方括號與半形逗號、沒有控制或格式字元;中文、空白、括號、冒號、引號、全形標點都可以。Windows 上另外不收 `& | < > ^ % " !`(cmd.exe 不認單引號);擋下訊息的白話是 `_TEST_NAME_RULE_ZH` 一句。 [test:t_test_name_ok_rules]
- 一格 `[test:]` → (平台, 名稱) 一支 `_split_test_ref`(`resolve_test_refs`、`_kill_method_name`、`_dispositions_split_test` 都改呼叫它;`_test_names_of` 不解前綴與反引號、回那一格原字串,交給下游的 `resolve_test_refs` 切):單平台整串是名稱;多平台第一個冒號(半形或全形)前是已定義平台才是前綴,長得像平台名的未定義前綴照擋(不猜),其他整串是名稱;只切半形逗號;反引號整串包住才拆殼。 [test:t_test_ref_split_rules]
- 字串標題型 profile(node-jest/node-vitest、playwright、dart;`name_filter` 是 regex、regex_tail 或 plain)收第一個引數的完整字面:後面要接逗號或右括號、前面不能是點號或識別字、只認 \' \" \\ \` \$ 跳脫、Dart 的 $ 插值不收、字面限 200 字;過不了名稱規則的(含逗號、方括號)不收進集合。Kotlin 反引號名照舊。 [test:t_js_free_string_test_names_discovered] [test:t_js_title_partial_or_member_not_collected] [test:t_kotlin_backtick_comma_name_still_collected]
- 剝註解的 `c-style`(所有用它的語言,不只這幾家;代碼審 code-測試名收自由字串 r1 編排者裁)改成一趟認字串(原樣留)與註解(刪掉),展開式正規式、沒結尾的 `/*` 刪到檔尾,時間與記憶體都線性;java 的 `c-style+strings` 走同一趟、另把字串內容清空(見上〈剝註解改成認字串〉);C# 的 `csharp+strings`(2026-12-07)改照 C# 語法剝、同樣清空字串,不用 java 那種(一般 C 式剝法不認 `@$"…"` 與原始字串)。已知限制:JS 的正規表示式字面(`/'/`)會被當成字串開頭。 [test:t_js_comment_strip_keeps_strings] [test:t_js_comment_strip_linear]
- playwright 補檔名錨 `*.spec.*`/`*.test.*`;自訂測試檔名的專案在設定寫 `file_name_match`(單平台 `test` 裡,多平台寫在那個平台),舊綁定在不合錨的檔裡時 doctor 會講。Playwright 的宣告字面後面要接逗號(測試本體裡的 `test.skip('原因')` 不算宣告)。 [test:t_playwright_file_anchor_hint] [test:t_playwright_free_string_names_discovered]
- 多平台每個平台設定(跟 run_cmd 同一層)也收 `exts`/`scaffold_ext`/`method_regex`/`file_name_match` 覆蓋(`_apply_test_overrides`)。 [test:t_multiplatform_method_regex_override]
- `guard bind` 收句子名,多平台名稱有冒號時必帶 `--platform`;`guard scaffold` 拿名字產程式碼,維持識別字,擋下時指去 guard bind;`guard trace` 找驗證紀錄改用 `_test_name_boundary_re`(英數頭尾才加邊界)。 [test:t_guard_bind_free_string_name] [test:t_guard_scaffold_rejects_free_string_name] [test:t_archive_and_trace_free_string_names]
- 撞名(`_name_collision_reason`,推送前閘、規格閘、guard kill 共用)數的是「篩選選得到的全部標題」(`_raw_test_titles`,含掃描不收的 skip、樣板、逗號名),不只可綁定的。Playwright 的 `-g` 比「專案名 檔名 describe 標題」整串,所以 name_filter 是 regex_tail:名字錨在結尾 `\s<名字>(?:\s@\S+)*$`(容許 Playwright 接在標題後面的 tag;不用 `|`、`^`,Windows cmd.exe 會當管線),撞名只數結尾是這個名字的測試標題(比法見下面代碼審 r3 那條(用實際篩選式比、不先剝 tag);describe 同名不搶自己那支;describe 加測試拼起來等於這個名字也算);綁 describe 標題在 Playwright 上會選到零支,印 No tests found 並回 1,判紅。標題頭尾有空白的不收。剝註解另認多行字串(三個雙引號、三個單引號、C# 的 @ 加雙引號)。 [test:t_playwright_tail_tags_and_own] [test:t_comment_strip_multiline_strings] [test:t_name_collision_sees_skipped_titles]
- 撞名的已知天花板:跨標題的比對(Jest 拿「describe 標題 + 空白 + 測試標題」整串比、Vitest 用「 > 」連,綁的名稱剛好橫跨兩段)數不到。
- FACT:名稱篩選都是拿正規式比對完整名稱的子字串;Jest 30.5.2 的 -t 不分大小寫、describe 與測試標題用空白連;Vitest 5.0.4 的 -t 分大小寫、用「 > 」連,對不到也回 0;Playwright 1.64.1 的 -g 不分大小寫、標題路徑用空白連,頭尾都是斜線的字串當正規式字面,對不到印 No tests found 並回 1;-g 比的字串含專案名、檔名、describe 與標題(-g login 連 login.spec.ts 整檔都選中、-g chromium 選中整個專案),錨在結尾只選中標題結尾是它的;比的字串在標題後面接上 tag(含 describe 繼承的),標題頭尾的空白不修剪,describe 與測試同名時錨定只選中那支測試 [來源:外部] [confirmed:2026-10-15] [查:order-web 的副本實跑 -t/-g,Jest 用 npx 快取裡的 30.5.2]
- REVISIT:2026-12-15 查消費專案的測試檔有沒有「單引號的正規表示式字面(`/'/`)後面接著被註解掉的測試」讓假名字被收進測試集合的案例;有就給 c-style 剝法加正規表示式字面的辨認(代碼審 code-測試名收自由字串 r1 資安席)。 [closed:2026-12-22 掃三個消費專案的測試檔,0 案例]
- REVISIT:2027-01-15 查消費專案有沒有單一測試檔裡幾十 MB、滿是跳脫字元的字串(c-style 剝註解的展開式正規式對跳脫字元每個仍佔一格狀態,45MB 全是跳脫要 2GB 以上;代碼審 code-測試名收自由字串 r2 資源席);有就把跳脫也併進同一段字元類或改手寫掃描。
- (代碼審 r3)撞名一律拿執行器實際會用的篩選式比每個標題(regex_tail 用錨定式對「空白 + 標題」search,不先剝 tag);describe 加測試的拼名只在同一支檔裡配對(`_raw_test_titles` 帶來源檔);標題索引 `_TitleIndex` 每個平台建一次,每個綁定名只比含這個名字的標題(測試數索引建了幾次、看串接有沒有重算,不量時間,見 [[Projects/判綠紀錄限本分支與撞名測試改計數_計劃]] 做法 2)。 [test:t_name_collision_across_same_file_only] [test:t_name_collision_uses_real_filter] [test:t_name_collision_scales]
- (代碼審 r3)頭尾有空白的標題不收只用在 Playwright(regex_tail);Jest、Vitest、Flutter 照收修剪後的名字。Windows 上 {method} 改用 list2cmdline。剝註解與撞名掃描的正規式量詞改佔有式,8MB 塞滿孤立引號的多行字串額外記憶體從 350MB 以上降到個位數 MB。 [test:t_titled_names_with_edge_spaces_not_collected] [test:t_run_cmd_windows_quoting] [test:t_comment_strip_multiline_memory]

## 模組指令表:多模組專案依模組選測試指令

白話:Android 專案拆成多個模組時,每個模組跑測試的 Gradle 任務都不一樣。平台設定可以多寫一張「哪個模組資料夾用哪條指令」的表,工具自己從測試名找到測試檔、認出它在哪個模組、換成那個模組的指令;筆記裡的綁定照舊只寫測試名,不用寫模組。設計與否決過的做法在 [[Projects/多模組依模組選測試指令_計劃]],這一段是它的主說明,其他篇只講自己那一道閘怎麼用查到的指令。

寫法例(多平台;單平台寫法把 `module_cmds` 放在 `test` 底下):

```json
{"platforms": {"android": {"profile": "kotlin-junit", "root": ".",
  "run_cmd": "./gradlew :app:testDemoDebugUnitTest --tests '*{method}'",
  "module_cmds": {
    "core/money": "./gradlew :core:money:test --tests '*{method}'",
    "payments/legacy-pay-impl": "./gradlew :legacy-pay:testDebugUnitTest --tests '*{method}'"}}}}
```

### 三個名詞

- **模組指令表**:平台的選填鍵 `module_cmds`。鍵是模組資料夾(相對平台根),值是那個模組的指令範本。
- **模組平台資料**:工具替表的每一列造的一份平台資料。它沒有平台名,使用者在設定、配方的平台欄或 `--platform` 寫什麼都指不到它;程式裡只能經 `_platform_module_entry` 用「平台名加模組資料夾」兩格取。結果列、帳本、訊息裡的平台欄一律還是原平台名。
- **共用查法**:`_module_cmd_targets`(本體是 `_module_cmd_items`,多回一格測試檔路徑;`_test_cmds` 只回指令)。回答「這支綁定測試要用哪幾條指令跑」,所有依模組換指令的地方都問它,不各寫一份。

### 寫表的人要知道的規矩

- **鍵是資料夾,不是 Gradle 模組路徑。** Gradle 允許模組另外指定資料夾(例子裡的 `:legacy-pay` 放在 payments/legacy-pay-impl),而工具認模組靠的是資料夾([[Systems/gradle模組認法]])。鍵含冒號會被點名。
- **鍵從平台根寫起。** Gradle 專案放在平台根底下的子資料夾時,鍵要帶那個子資料夾(例 `android/core/money`)。
- **鍵要跟磁碟逐字相同。** 大小寫、Unicode 的組合寫法都算;不能經過符號連結。寫法不同時訊息會給出磁碟上的寫法;只差 Unicode 寫法時不叫人照本機的寫法改(設定檔跨機器共用,同一個資料夾在不同機器上的寫法可能不同),建議把資料夾改成英數字的名字。「是不是只差寫法」用 Unicode 官方的不分大小寫比對(先分解、轉成比對用的小寫、再分解)來認,不是只轉小寫:只轉小寫時,有些字(例如帶兩個附加符號的長 s 與它合成後的寫法)明明是同一個名字卻對不起來,訊息會變成「找不到同名的資料夾」,使用者看不出只是寫法不同。
- **建置檔要用預設檔名。** Gradle 平台認模組只看 `build.gradle.kts` 與 `build.gradle`,Swift 平台只看 `Package.swift`(只有 `Package@swift-6.0.swift` 這種帶版本檔名的不認)。模組的建置檔另外取名時:它自己列在表裡,會被點名沒有那個平台的建置檔;它沒列、而它的上層資料夾在表裡,它的測試會被當成上層模組的、用上層的指令跑。結果看上層那條指令:帶測試名過濾(有 `{method}`)時,建置工具回找不到測試而紅;整套跑(不帶 `{method}`)時,結束碼 0 就判綠,而那支測試其實沒被跑到——這是已知限制。出口:把建置檔改回預設檔名,或不要把它的上層列進表。
- **資料夾讀不到跟沒有建置檔是兩句不同的訊息。** 建置檔查得到就照過,不管資料夾列不列得出來(只有進入權限、沒有讀取權限的資料夾,裡面的建置檔照樣拿得到)。查不到時才分辨原因:這個資料夾或任一層上層進不去(沒有進入權限)講「讀不到資料夾」;資料夾不存在、路徑中間是檔案、名字長到建不出來、建置檔名是繞圈的符號連結,講沒有那個平台的建置檔(Gradle 講「沒有 Gradle 建置檔」,Swift 講沒有 `Package.swift`)。分開的理由:Python 查檔案在不在的函式遇到權限不足也回「不在」,不分辨原因,使用者會照「沒有建置檔」去找一個其實存在的檔。分辨用的是「對資料夾裡一個建置檔名問狀態」,不是列目錄:列目錄要的是讀取權限,拿裡面的檔要的是進入權限,兩者不是同一件事。另外,核對鍵的寫法要列鍵每一段的上層資料夾,上層列不出來時也講「讀不到資料夾」。
- **訊息裡來自外面的字會轉寫成看得見的寫法。** 看不見的字(零寬字元等)與像一般空白的字(不換行空白、全形空白這類)印成 `\uXXXX`,超出基本平面的字印成 8 碼的 `\UXXXXXXXX`;一般空白照原樣。每一段先截到 80 個字再轉寫,所以一段最多 801 個字(每個字最多變成十個字,加一個「…」)。
- **有表必有 `run_cmd`。** 表只列「這幾個模組例外」,沒列到的模組與不屬於任何模組的測試要有預設指令。
- **能寫表的 profile 有三種**:kotlin-junit、java-junit(看 Gradle 建置檔)與 swift-xctest(看 `Package.swift`);別種語言沒有認模組的規則,寫了永遠對不到。
- **值裡沒有 `{method}` 不算錯**,代表那個模組整套跑;各道閘對「鎖不到單支」的既有處理照舊套在這條指令上。
- **多平台設定下 `test.module_cmds` 不生效**:寫了 `platforms` 之後最上層 `test` 整段不生效是既有行為,這個鍵也一樣。載入設定時會在標準錯誤提醒一次(同一個專案根、同一句只講一次;同一個程序先後載入兩個專案會各講一次),不擋、也不記成表的錯誤。提醒的理由:單平台專案加了第二個平台之後,原本寫在 `test` 底下的表會安靜失效,症狀是回到「別模組的測試找不到」,從錯誤訊息看不出是表沒生效。
- **`module_cmds` 這個鍵名打錯字不會被提醒**(設定檔所有鍵都沒有白名單);結果跟沒寫表時一樣:平台指令帶測試名過濾時是「別模組的測試找不到」的紅;平台指令整套跑時,是沒有這張表時就有的假綠(整套跑、結束碼 0 就判綠)。
- 「有沒有寫表」看鍵在不在,不看值的真假:只有空物件算沒寫;`null`、空字串、`0`、空清單、`false` 都算寫壞。這樣定的理由是寫壞的值若當成沒寫,會安靜落回 `run_cmd`。

### 表寫錯會怎樣

- 載入不中斷。那個平台當成沒有表、記一句錯誤,並在標準錯誤印一行「⚠ 」開頭的警告;一張表只講照檢查順序遇到的第一個錯。
- 用到這個平台的六條路各自處理,而且「別的平台受不受影響」不一樣:
  - 合約測試閘、規格閘、修正關卡把這個平台的綁定測試判證不出(不跑);殺傷力驗證(筆記登記的配方與臨時配方都是)把這個平台的配方各記一列錯誤。這四條路上別的平台照常。
  - 選擇點流程(`lumos choice-kill`)是開跑前整次擋下:這次的守衛測試所屬的平台裡有一個表有錯,就不跑、不寫帳、結束碼 2,別的平台的行這次也不跑。理由:表有錯是設定壞了,跟「指令沒有 `{method}`」同一類;半跑半不跑的帳之後很難判讀。
  - 情境題人裁(`lumos situation-rule`)是事前拒絕:綁的那支測試所屬的平台表有錯,在叫殺傷力驗證之前就擋,計劃不動。
  - 各自的細節在 [[Systems/bound-tests-gate]]、[[Systems/規格閘]](含選擇點)、[[Systems/代碼審修正關卡]]、[[Systems/guard-kill]]、[[Systems/棧別提問表態閘]](人裁)。
- 其餘會載入設定的指令(初始化等)不看這句錯誤,只會看到那行警告。體檢是例外:「Android 測試設定」那段對 Kotlin、Java 平台會把同一句錯誤原樣印出來(措辭共用同一個出處),只提醒、不擋、不判證不出。
- 檢查順序定死的理由:逐鍵查與逐道查對同一張表會講出不同的錯,測試釘不住。先查整張表,再照鍵的字典序一個鍵做完全部檢查才換下一個,最後才查正規化後重複。每個鍵那五道的先後與每句訊息的字面由測試 t_module_cmds_config 逐句釘住;要調順序或改字,先改那支測試的預期再動程式,不然使用者照舊訊息查不到新行為。
- 錯誤訊息裡來自外面的字(鍵、平台名、磁碟上的資料夾名、路徑)都先截短再消毒,所以整句有長度上限、不會把控制字元帶到終端或帳上;看不見的字(零寬字元、畫面上是空白的填充字)與像一般空白的字(不換行空白、全形空白這類;一般空白照原樣)印成 `\uXXXX` 的寫法、超出基本平面的字印成 8 碼的 `\UXXXXXXXX`,不然兩個看起來一樣的鍵使用者分不出差在哪個字。像一般空白的字只在這一處多轉寫,沒有加進全檔共用的「像空白」的表(那會改到其他呼叫端印出來的字)。路徑規則沿用實機驗收那一區的相對路徑檢查([[Systems/android-e2e-acceptance]]),只用它的「合不合」、不轉述它回的句子——那句會把鍵原文整串放進去,而且講的是「相對專案根」。

### 同名測試

一個測試名在專案裡有好幾份時,共用查法看每一份落在哪裡:

| 情形 | 結果 | 出口 |
|---|---|---|
| 全部在沒列進表的地方 | 只用平台的 `run_cmd` 跑一次,跟沒有表時一樣 | — |
| 全部在表內的模組 | 每個模組的指令各算一項(同一條指令只算一次) | 殺傷力驗證會拒跑,見 [[Systems/guard-kill]] |
| 一半表內、一半表外 | 不回任何指令,回一句列出兩邊資料夾與檔的錯誤 | 把表外那個模組列進表、把其中一支改名,或把副本移到平台根以外 |

「表外」不分種類:沒列的模組、平台根自己的測試資料夾、專案裡放的整份副本(例如另一棵工作樹)、`buildSrc`、用 includeBuild 收進來的另一個建置,都一樣。用 includeBuild 收進來的建置可以列進表,指令寫成帶建置名的任務路徑。走測試檔時固定略過的資料夾名只有少數幾個,點開頭的資料夾大多照掃,所以放在專案裡的另一棵工作樹會被掃到。

巢狀模組:先認出真正的模組再查表,不拿表的鍵當「有建置檔的資料夾」。core/money/internal 自己有建置檔但沒列時落到平台的 `run_cmd`,不會被往上歸到 core/money。

### 成本

- 沒有表的平台不付任何新成本:共用查法不讀檔。
- 有表的平台,一道閘的最外層建一份快取(`_ModuleCmdCache`),往下傳給這道閘裡每一個要查的地方(延後判斷、過濾探針、真跑那一步;規格閘的條款與相依回歸),所以一次合約測試閘、一次規格閘各只建一次「測試名對測試檔」索引(走一遍平台根);一次修正關卡是判「紀錄裡的測試」那一項一次(前置檢查與跑共用),後面受波及合約那一項等於再過一次合約測試閘、用那一道自己的快取,所以有表又有受波及合約時共兩次。索引的鍵是「平台根的絕對路徑、平台名」兩格。快取要建在逐支測試的迴圈外面;建在裡面,索引會變成每支測試建一次。快取不跨程序、不落檔——跨呼叫要多一個「檔案有沒有變」的失效判斷,而一次推送建的份數是個位數。
- 往下傳的理由:原本每一層各建一份,一次合約測試閘走兩遍平台根、規格閘約三遍;模組多的專案走一遍就是幾千個檔。真跑那一步的函式不加參數,快取掛在它本來就收的旁路物件上,理由在 [[Systems/bound-tests-gate]]。
- 快取裡查資料夾那一本的鍵帶平台根:兩個平台的根可能不同,少了根會互相拿錯答案。

### 選擇點與人裁也依模組換指令(2026-12-16 起)

選擇點流程(`lumos choice-kill` 與推送前選擇點那一道讀的帳)與情境題人裁(`lumos situation-rule`)跟其他四條路一樣,照測試所在的模組換指令;事前檢查與實際執行看的是同一條。設計在 [[Projects/選擇點與人裁依模組換指令_計劃]],各自怎麼用查到的指令見 [[Systems/規格閘]]、[[Systems/棧別提問表態閘]]、[[Systems/guard-kill]]。

- 同名測試落在多個模組:選擇點不擋整次執行,那支測試不跑、開跑時提醒一次,被它守而沒被別支殺掉的壞法記成跑不出結果;人裁事前拒絕。出口都是把其中一支改名。
- 有表的平台底下有資料夾列不出來(索引不完整)、而要查的測試名不在索引裡時,不退回平台指令,改回錯誤——原本是安靜用錯指令跑。六條路都吃這個改動。
- 已經用「每個模組設成一個平台」繞法的專案可以改成表;改了之後選擇點帳上舊的存活列會因為模組清單不同而各重跑一次。

REVISIT:[when-test:scripts/test_lumos.py::t_choice_kill_module_cmd][by:2027-01-31] 第一批後半(選擇點與人裁依模組換指令)做完之後,刪掉〈哪些路還不依模組換指令〉這一小節,並把摘要與上面講「四條路」的地方補上這兩條路。 [closed:2026-12-16 選擇點與人裁已依模組換指令]

### 退版

把這個功能 revert 掉之前要先自查的事(平台指令整套跑的專案會回到上線前的假綠、規格閘留痕與殺傷力帳本怎麼處理)寫在 [[Projects/多模組依模組選測試指令_計劃]]〈回退〉。

## 測試骨架在多模組專案寫到哪個資料夾(2026-12-17,[[Projects/路徑開頭與測試對應跟著模組走_計劃]])

`guard scaffold` 不帶 `--out` 時要自己猜測試資料夾(`_detect_test_dir`)。Kotlin 與 Java(遞迴找、要求路徑有一段叫 `src` 的設定)改成跟著模組走;其他設定(後綴模式、Python、Node、Maestro、Playwright)跟原本一樣。

原本的做法是照設定裡名字的順序找、第一個找得到的名字取字母序第一個資料夾。多模組專案裡這會把骨架寫進別的模組(只有 app 有 `androidTest` 時,行為類合約的骨架一律寫進 app),也會把套件名剛好叫 `test` 的正式碼資料夾當成測試資料夾。

現在的規則(`_detect_test_dir_srcset`):

1. 設定裡每個名字都找;只留「它自己就是一個原始碼集」的資料夾(上一層叫 `src`、而且不是落在別的原始碼集裡面)。每個候選的模組是 `src` 之前的路徑,空路徑代表模組就是平台根。一個都沒留下時整支照原本的做法跑。
2. 候選全在同一個模組(含只有一個候選):不看筆記列管的檔,照設定裡名字的順序回第一個——單模組專案的行為跟改之前相同。
3. 候選分散在好幾個模組:看合約所在筆記的 `about_code` 落在哪個模組(同樣照 `src` 的位置切)。正好一個模組而且那個模組有候選,就回它,並在標準錯誤印一行講放到哪;其餘一律擋下、列出全部候選與原因,要求給 `--out`。
4. 擋的原因有五種:列管的檔切不出模組(只認 `main`、`test`、`androidTest` 這類名字規則認得的原始碼集,`debug`、`demo` 不算)、分散在好幾個模組、那個模組沒有測試資料夾、列管的檔都不在平台根底下、專案找不到 git 目錄。

幾個要知道的邊界:

- 這裡只用 `_srcset_hit` 切 `src` 的位置,不讀建置檔。認一支檔屬於哪個 Gradle 模組的主說明在 [[Systems/gradle模組認法]](那篇寫了兩種認法各給誰用)。
- 專案找不到 git 目錄時不拿列管的檔挑模組:這時專案根會退回筆記資料夾的上一層,`about_code` 接上去不是真的位置,平台根就是專案根時還會被切成錯的模組。
- 路徑比對前兩邊都解成實體路徑、換成相對平台根、轉成 NFC;指到平台根外的符號連結候選直接丟掉。
- 不認 `commonTest` 這類跨平台與變體的測試資料夾當候選(骨架寫到哪照舊看測試棧對照表的名字)。

守著它的測試是 `t_guard_scaffold_module_dir`。

## 設定骨架裡的模組清單不生效(2026-12-19,[[Projects/初始化列出模組與多模組設定寫法_計劃]])

`lumos init` 替 Android 多模組專案產的設定骨架可能帶一個 `_module_cmds_骨架` 鍵(每個模組資料夾一列、指令留佔位字)。載入端只讀認得的鍵,這個鍵跟骨架裡的 `_推測`、`_請先確認` 一樣不會被讀:帶著它載入的結果跟拿掉它之後相同,沒有模組指令表、也沒有錯誤(測試 `t_init_android_module_skeleton` 釘住)。要生效得由人把列搬到 `module_cmds`、填好每個模組的指令。刻意不直接寫成生效的表:工具不知道每個模組的 Gradle 路徑與任務名,寫成生效的等於每個模組都拿一條跑不起來的指令。骨架怎麼產的見 [[Systems/lumos-cli-lifecycle]]。
