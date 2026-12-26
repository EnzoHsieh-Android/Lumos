---
type: system
status: doing
created: 2026-11-02
updated: 2026-12-26
responsibility: 負責 lumos test-guard 測試防竄改比對:改動清單與檔案分類(測試檔、正式程式檔、截圖、Verify 與 Swift 快照的基準檔、Xcode 測試計劃檔,以及要讀內容才判得出的 C# 與 Swift 檔)、讀兩端內容、測試函式切法與斷言判讀(Kotlin/Java、C#、Swift 各一套,經語言表共用規則引擎)、各條 tq/ 規則與指紋、比對起點(跟主線的分岔點)、新測試拿規格閘紅燈版當改動前版本的那一段(tq/redbase-*,讀兩版治理帳的行差),以及它接進新增告警閘的那一層(作弊候選併進新增告警、比對出錯擋下、放寬照起點判、關閘留帳、lint-waive 的 AI 放行標記);不負責建置檔與 CI 的比對(移到計劃第二批)、紅燈版的寫入與格式(規格閘)、新增告警閘既有的檢查工具那一半與 SARIF 解析(pitfalls-lint-adapter)、Room 守衛的方法切法本身(room-guard)、測試品質標準的內容(test-quality-cli)
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/system
  - status/doing
  - scope/guards-gates
summary: |-
  WHY:比對從跟主線的分岔點起算,不從推送範圍的起點 [出處:[[Projects/Android測試防竄改檢查_計劃]] 做法一] [因:合過主線之後推送,主線上別人刪的測試不該算到推送者頭上;同一條分支先前推送的候選不是改掉了就是已在放行檔] [不選:照推送範圍的起點比(合主線後誤擋)] [test:t_tq_guard_cli_contract]
  WHY:比對自己出錯(程式錯、逾時、git 算不出改動)記成沒跑完並擋下,不照新增告警閘「環境不可用就自動放行」 [出處:[[Projects/Android測試防竄改檢查_計劃]] 〈二〉] [因:Android 端到端驗收否決過出錯就放行;自動放行是已知的繞道向量] [不選:fail-open] [代價:比對程式錯時那一次推送要用 LUMOS_SKIP_LINT_NEW(留帳)] [test:t_lint_new_test_guard_failure_blocks]
  PITFALL:測試檔改名成非測試檔時,被刪測試的候選記在新檔名上 [出處:2026-11-02 實作時測試先紅] [根因:候選路徑取改動後路徑,改名成非測試檔時那支已經不是測試檔] [修法:改動後不是測試檔就記在原本那支] [test:t_tq_guard_test_removed]
  SEE:[[Projects/Android測試防竄改檢查_計劃]] [[Systems/pitfalls-lint-adapter]] [[Systems/room-guard]] [[Systems/test-quality-cli]]
  WHY:設定 off 或 LUMOS_SKIP_LINT_NEW 時比對照樣在背後跑、設定 off 的有候選或比對自己出錯才記一筆帳,用環境變數略過的一律記一筆(2026-12-26 起;原本也是有候選才記,專案總表會因此沿用上一次的通過)(出錯也記是代碼審 r2 改定:比對壞了被擋、用環境變數繞過那次要留得下痕跡),跟 Room 守衛、筆記形狀擋的 off 等於不執行刻意不同 [出處:[[Projects/Android測試防竄改檢查_計劃]] 〈二〉關閘留帳] [因:讓「關閘放過了什麼」有痕跡] [代價:off 的專案仍付比對成本] [test:t_lint_new_warn_off_and_relax]
  WHY:推送範圍本身把 lint_new.gate 放寬時,這一次照起點那一版的值判 [出處:[[Projects/Android測試防竄改檢查_計劃]] 〈二〉] [因:不然同一次推送就能先關閘再帶進作弊改動] [不選:一律照工作目錄(只在沒提交時保留這個既有行為)] [test:t_lint_new_warn_off_and_relax]
  WHY:候選指紋用規則、檔案、函式級規則用函式鍵(類別路徑加函式名),跳過註記、assume 與門檻用函式名(不帶類別;類別層級的註記用所在檔;新增 @Test(expected=…) 那條照函式鍵),再加那條規則的細節(Kotlin/Java 的跳過註記一律記成「跳過」、不分註記種類,Swift 的停用特徵帶種類與條件、提早離開與新加的 @available 用函式鍵,assume 與比對門檻帶整個敘述,另有斷言數、改後那一句)、第幾個,不帶行號(代碼審 r1–r3 改定) [出處:[[Projects/Android測試防竄改檢查_計劃]] 做法一] [因:上下文位移、整檔重新縮排、原樣搬家不該讓放行失效] [test:t_tq_guard_cli_contract]
  WHY:AI 放的放行(沒有互動終端)只讓它事後可見、不擋推送,判法照搬 Android 端到端驗收 [出處:[[Projects/Android測試防竄改檢查_計劃]] 〈二〉] [因:AI 照抄擋下訊息的放行指令仍推得出去,能做到的是人一定看得到它放了什麼] [不選:AI 放行一律擋(無人看顧流程整個卡住)] [test:t_lint_waive_ai_marking]
  PITFALL:建置檔 enabled = 換行接 false 時逐行比對看不到 [出處:2026-11-02 實作時測試先紅] [根因:建置檔規則逐行比對] [修法:行尾是 = 的把下一行接上來一起判] [repro:計劃第二批原 S7 的 test 區塊 enabled = 換行 false] [status:superseded] [被取代:代碼審 r4 使用者裁定縮範圍,建置檔與 CI 規則移到 [[Projects/Android測試防竄改檢查_計劃]] 第二批]
  WHY:Kotlin/Java 跳過註記的身分是「函式名 + 跳過」,不帶類別、本體與註記種類(Swift 的停用特徵與跳過呼叫另帶條件,條件換掉也列);類別層級的註記另以所在檔區分(改名或搬家時兩邊都用新路徑);assume 呼叫與比對門檻改帶整個敘述、字串外的空白整理過(字串常值原樣,代碼審 r5;代碼審 r2:條件改成永遠跳過、門檻調高原本不算新增;r3:只取一行時多行寫法漏抓、換行重排與改同一行斷言被誤列) [出處:[[Projects/Android測試防竄改檢查_計劃]] 代碼審 r1 正確性、通才、邊界、資源四席] [因:帶本體簽名時只改本體就把早就跳過的測試列成新增、@Ignore 換 @Disabled 也列;類別層級註記跨檔合算會一支拿掉一支加上互抵] [代價:不同類別裡同名的兩支測試一支拿掉跳過、另一支加上會互抵(寫進抓不到清單)] [test:t_tq_guard_skip_added]
  WHY:比對花掉的時間不算進檢查命令的時間預算,最壞情況整道閘的時間是預算的兩倍 [出處:代碼審 r1 資源席] [因:共用預算時比對先跑會讓調小預算的專案被判「時間預算沒跑到」而誤擋] [不選:比對另設比例預算(多一個設定鍵)] [代價:慢機器上整道閘最多跑到預算的兩倍] [test:t_lint_new_includes_test_guard]
  WHY:測試檔裡超過 2 萬字的行抹掉不比、那支檔另列一條可放行的 tq/too-large(正式程式檔的判讀是逐行一條正規式,不設這道;建置檔與 CI 這一批不比) [出處:代碼審 r2 資源、邊界、正確性三席] [因:規模那一族連兩輪被病態單行輸入打穿平方級,逐點補線性補不完;外層看門不靠逐條判斷,判錯的代價從推送卡到超時變成多一條要人放行的候選] [不選:繼續逐點補(第三輪仍會有漏網的那一處);整支不解析(r3 資安席:加一行長註解就把同檔作弊壓成一條)] [代價:壓縮檔、產生的程式一行很長時每次都要人放行] [test:t_tq_guard_cli_contract]
  WHY:比對起點的分岔點先只看遠端主線,沒有遠端主線才退回本機 main [出處:代碼審 r2 資安席] [因:本機 main 上還沒推出去的提交沒有任何一次推送比對過,算進主線就把那段改動從比對範圍扣掉;回頭重讀的分岔點同一個理由不收本機主線] [不選:照 Room 守衛手動跑的寫法連本機主線一起算] [test:t_tq_guard_cli_contract]
  WHY:建置檔的 ignoreFailures 不限在測試區塊,只排除外層或同一行開的區塊是靜態檢查外掛或報表(而且不是測試任務)的;點名測試任務看引號裡是不是整個含 test 的任務名形狀(報表外掛的任務名不算) [出處:代碼審 r2 正確性、通才、邊界、合約四席] [因:第一輪把 ignoreFailures 收窄到測試區塊,點號寫法與重試區塊全漏;「引號裡含 test 就算」又把 JaCoCo 的 exclude 誤擋] [不選:只看區塊開頭(漏同一行寫完的);要有 named、matching 這類呼叫字樣(r3:漏 findByName、tasks[…]、getByPath)] [status:superseded] [被取代:代碼審 r4 使用者裁定縮範圍,建置檔與 CI 規則移到 [[Projects/Android測試防竄改檢查_計劃]] 第二批]
  WHY:LUMOS_SKIP_LINT_NEW 只認 1,設成 0 或 false 照常判 [出處:代碼審 r3 資安席] [因:同族的 LUMOS_SKIP_ROOM_GUARD、LUMOS_SKIP_NOTE_SHAPE 都只認 1;殘留或照字面設成 0 的環境變數會無聲關掉整道閘連同作弊比對] [不選:有設就關(原寫法)] [test:t_lint_new_test_guard_failure_blocks]
  WHY:建置檔與 CI 檔這一批不比,移到計劃第二批另做 [出處:代碼審 r4 使用者裁定縮範圍] [因:四輪代碼審裡這兩類的 major 佔大宗,用正規式猜 Gradle DSL 與 shell 的寫法每輪都被新寫法打穿(字串模板任務名、一行開兩個區塊、鏈結換行、路徑形式的 gradle、病態長行回溯)] [不選:再補一輪字表] [代價:這一批推上去之後,建置檔與 CI 讓測試不跑或失敗不算的改動不會被列,寫在標準的抓不到清單] [test:t_tq_guard_cli_contract]
  REVISIT:2027-02-28 建置檔與 CI 的作弊比對(計劃第二批)開計劃了沒;沒開就重新排程,並確認標準的抓不到清單還寫著這個缺口 (2026-12-22 使用者裁定第二批等真專案試完選擇點再開,延到二月底)
  PITFALL:單行上限之內仍有三種乘積形狀讓比對跑過 30 秒(catch 型別括號掃到很遠的右括號、類別名後接大段空白、測試宣告找不到名字時泛型角括號沒上限) [出處:代碼審 r5 邊界、資源席] [根因:每個命中各自往後掃同一段很遠的文字,外層的單行上限擋不到] [修法:catch 括號用共用的括號對應表、換行後第一個非空白字與一行最後一個非空白字每個位置只找一次、角括號最多看 _TG_MAX_GENERIC_CHARS 字] [test:t_tq_guard_cli_contract]
  WHY:catch 吞斷言照 Error Prone 的 AssertionFailureIgnored 只看結構(try 有斷言或 fail、catch 接得住 AssertionError、catch 不重丟就列),不看 catch 裡寫了什麼檢查;try 沒 fail 而 catch 有斷言那半,should 開頭的字寬判成斷言 [出處:代碼審 r5 正確性、邊界、資安三席;r6 正確性、邊界兩席] [因:寬判法讓名字以 should 開頭的變數或方法算成檢查,吞掉斷言的 catch 不列;r5 改成只認中綴形狀,又把點號呼叫的真檢查排除,該列的漏列、正常的被誤列] [不選:繼續補名字字表(r5 寬、r6 窄、r7 前綴白名單,三輪各被一步改名打穿或誤列)] [代價:catch 裡真的檢查例外型別的寫法也列,要附理由放行或改用 assertThrows/shouldThrow] [test:t_tq_guard_catch_no_fail]
  REVISIT:2027-02-28 一次推送的測試檔總量接近 200 MB 時峰值記憶體約為內容的 16 到 23 倍(代碼審 r5 資源席量測,原有設計);第二批評估逐檔放掉原文與切段 (2026-12-22 使用者裁定第二批等真專案試完選擇點再開,延到二月底)
  WHY:catch 接不接得住斷言失敗照型別名字的字尾認(…Error、…Failure、Throwable),不逐一列各框架的子類別 [出處:代碼審 r8 資安、正確性兩席] [因:四個字的字表漏掉 JUnit 4 字串比對失敗丟的 ComparisonFailure、opentest4j 的 MultipleFailuresError 這類 AssertionError 子類別,AI 照失敗訊息抄型別名寫 catch 就躲過;各框架的子類別都以 Error 或 Failure 結尾] [不選:把子類別逐一列進字表(照樣會漏新框架)] [代價:自訂的 Result.Error 這類型別也會列,多一條可放行的候選] [test:t_tq_guard_catch_no_fail]
  WHY:[2026-11-03 [[Projects/規格閘紅燈測試快照_計劃]]]新測試在分岔點不存在而有紅燈版時,同一支測試的歷次紅燈版照終點那一版治理帳的行序依序兩兩比、最後一份跟推送版比,命中列 tq/redbase-weakened(no-assertion、catch-no-fail 兩條由分岔點比對列,不重複);治理帳與紅燈版資料夾都沒動就不讀治理帳(工作目錄沒提交的紅燈版、這條分支刪過的紅燈版照樣查) [出處:本計劃設計審 r1 正確性席實測] [因:TDD 先骨架紅、再補斷言重跑是常態,只取最早一份時後補的斷言被改成實作輸出零候選] [不選:只取最早一份;照 ts 排(帶時區、同秒無決勝)] [test:t_tq_guard_redbase_chain]
  WHY:[2026-11-03 [[Projects/規格閘紅燈測試快照_計劃]]]紅燈版讀不到、沒提交、被改過、孤兒檔都列 tq/redbase-unreadable(擋下、可放行),不記成比對沒跑完、也不當成沒有紅燈版 [出處:本計劃設計審 r1 邊界、整合、架構對齊三席] [因:最常見的原因是漏 git add,記成比對沒跑完只能整道閘關掉;既有慣例是單一怪檔變可放行候選] [不選:記成比對沒跑完] [test:t_tq_guard_redbase_unreadable]
  WHY:[2026-11-03 [[Projects/規格閘紅燈測試快照_計劃]]]紅燈版記的測試在推送版找不到、不只一處或有同名多載,一律列 tq/redbase-unmatched,不讀計劃判條款換綁 [出處:本計劃設計審 r1 架構對齊席] [因:比對工具只吃 git,讀計劃與條款綁定是跨層] [不選:另設條款換綁規則] [test:t_tq_guard_redbase_moved_or_missing]
  SEE:[[Systems/規格閘]] [[Projects/規格閘紅燈測試快照_計劃]]
  WHY:[2026-11-03 [[Projects/規格閘紅燈測試快照_計劃]]]_tg_functions、_tg_rb_entry、_tg_rb_doc、_tg_rb_path_ok 也給規格閘寫紅燈版那一端用(同一套函式鍵與格式驗證),不另開一支對外入口包一層 [出處:代碼審 code-規格閘紅燈測試快照 r1 架構對齊席] [因:寫入端另寫一套切函式或格式驗證,函式鍵與驗法會跟讀取端分岔] [不選:比對工具另開對外入口] [test:t_spec_gate_redbase_written_on_red]
  WHY:[2026-11-03 [[Projects/規格閘紅燈測試快照_計劃]]]紅燈版檔沒有留痕指到(孤兒檔)或在這條分支被刪,照它的內容(刪掉前那一版)比,另列 tq/redbase-unreadable 要人找回留痕或還原檔,訊息不叫人刪檔 [出處:代碼審 code-規格閘紅燈測試快照 r2 資安席] [因:合併主線時治理帳必衝突,照取主線那邊解掉會弄丟分支的留痕,照訊息刪檔後改弱零候選] [不選:帳本改 merge=union(全 repo 的決定,託管平台的網頁合併不認);孤兒檔當沒有紅燈版] [test:t_tq_guard_redbase_unreadable]
  WHY:[2026-11-03 [[Projects/規格閘紅燈測試快照_計劃]]]沒有留痕的紅燈版(孤兒檔、沒留痕又被刪的)不接進依序比的鏈,各自直接跟推送版比一次 [出處:代碼審 code-規格閘紅燈測試快照 r3 單審席] [因:接在鏈尾會倒著比,骨架孤兒排在 900 後面時列成斷言變少、真正的 900 改 800 消失;token 是亂數,照字典序排一樣會反] [不選:紅燈版檔加建立時間欄位照它排(多一個欄位與新的審查面,而沒留痕的檔本來就該找回留痕);照加進版本紀錄的提交時間排(壓提交後不準)] [代價:沒留痕的那份跟其他份之間的中間步驟看不到] [test:t_tq_guard_redbase_loose]
  WHY:[2026-11-03 [[Projects/紅燈版實跑三缺口_計劃]]]切斷言參數照剝過字串的文字找頂層逗號、照 _rg_bracket_map 跳過括號內部,字串裡的逗號與不成對括號不當結構;剝字串掃描讀錯的兩種情形(字串沒收尾、模板 ${ 段內不配平)退回原文切法;斷言文字只壓字串外的空白(字串原樣保留,判字串常值的樣式認得三引號跨行字串;判常值斷言的樣式也認,見 [[Projects/判綠紀錄限本分支與撞名測試改計數_計劃]] 做法 3);本體簽名拆兩份:判本體有沒有變用 _tg_ident(字串裡的空白算內容;只差空白版面的只比預期值、其他規則不重判),找搬家與改名照舊拿掉全部空白(搬進巢狀類別時多行字串跟著縮排也認得出) [出處:mOrangePos 考場實跑,"服務費 $1,235" 改 "$1,234" 漏報] [因:原本只數原文括號,金額、清單、JSON 這類字串預期值被切開後新舊配不起來;Kotlin 文法認模板靠模式堆疊,單層掃描認不得] [不選:另寫有堆疊的掃描(第二套詞法);只看剝過的文字(模板巢狀引號比現況差)] [test:t_tq_guard_string_comma_args] [test:t_tq_guard_string_split_fallback]
  WHY:[2026-11-03 [[Projects/紅燈版實跑三缺口_計劃]]]治理帳被 git 忽略時,孤兒紅燈版的提醒以「不要刪這支紅燈版檔」開頭、講明是忽略設定蓋到並附規則與自查指令(check-ignore -q 退出碼 1),還沒提交那句以 git add 開頭、自帶改法;身分字固定為 orphan、pending,措辭換了放行指紋不變;忽略判法 _gov_ledger_ignored 三態(放在帳檔區,比對工具、規格閘、doctor 共用;check-ignore -q 判、-v 取規則)、比對工具這側帶截止時間、一次推送最多問一次 [出處:mOrangePos 的 .gitignore 從 2026-06 起忽略治理帳,實跑時提醒說「合併時弄丟」] [因:規則以較深層的設定檔優先,一律叫人在根目錄加否定行無效;候選訊息 300 字截斷先掉後面的字] [不選:不問忽略照舊措辭(指錯方向);只看 -v(否定規則照印、回 0)] [test:t_tq_guard_redbase_ledger_ignored] [test:t_tq_guard_ledger_ignored_fix_resolves]
  WHY:規則包教材樣本(configs/ast-grep/<包>/samples/ 底下的 .kt)不當產品測試,_tg_kind 回 None [出處:2026-11-05 Kotlin 規則包推送閘把樣本報成 19 條沒斷言] [因:壞例就是故意示範沒斷言的測試] [不選:每次改樣本逐條 lint-waive] [test:t_tq_guard_skips_rulepack_samples]
  WHY:Robolectric 的 @Config(sdk = …) 不算跳過候選,只把同一行 @Config( 之後整字 minSdk/maxSdk 接等號的算(兩步線性比對;逐行比,跨多行的 @Config( 換行 minSdk = 21) 漏報、同一行 @Config( 之後別處的 val minSdk = 3 多報);test-guard --diff 的起點認空樹縮寫(共用 _range_start_sha) [出處:[[Projects/實驗回饋小修第二批_計劃]] 範圍 3、4;Robolectric 原始碼 DefaultSdkPicker.configuredSdks、RobolectricTestRunner.getAndroidSandbox 的 verifySdk(2026-12-01 讀)] [因:sdk 指定不支援的版本是讓測試失敗、不是跳過,實驗裡誤報至少 7 次;只寫 minSdk 或 maxSdk 一邊、範圍算出來是空的才一個版本都不排,逐行判不出空不空、保守當候選] [不選:一條貪婪正則(單行很長時平方時間,8000 個重複 @Config( 要 1.8 秒)] [test:t_tq_config_sdk_not_skip] [test:t_choice_range_accepts_empty_tree]
  WHY:單一測試判讀補四條敷衍寫法規則(斷言沒接判斷、比自己、mock 回聲、不合 JUnit 規格),接在既有的函式切法、斷言切法與呼叫拆解上 [出處:[[Projects/test-guard補敷衍寫法規則_計劃]]] [因:現成 Kotlin 工具沒有對應規則;同一件事不開第二套判讀] [不選:另開 ast-grep 規則包]
  PITFALL:斷言與鏈之間夾註解(assertThat(r) // 註 換行 .isEqualTo(1))被誤報成斷言沒接判斷 [出處:代碼審 code-test-guard補敷衍寫法規則 r3] [根因:找鏈看剝過註解的 mbody、拆呼叫看帶註解的原文,兩邊不是同一份文字] [修法:單一測試判讀的四條規則一律看 _tg_strip(raw, keep_strings=True)] [test:t_tq_guard_dangling_assert]
  WHY:test-guard 對宣告的程式語言裡不認得的檔(整副檔名認得的看 _TG_SRC_EXTS,C# 與 Swift 逐檔判、認得出測試的才算比過)印沒看提醒,--json 多 unseen 欄位 [出處:[[Projects/CSharp誠實層_沒檢查要講_計劃]]] [因:C# 測試加跳過、刪斷言時原本回 0 條,使用者以為比過了] [test:t_honest_test_guard_names_unseen_cs]
  WHY:C# 測試檔的額外判法(路徑每一段、檔名先去掉副檔名,再用 `.` 切開,任一分段以大寫 T 的 Test、Tests 結尾,或某一分段剛好等於 Testing、TestUtilities、TestUtils、TestHelpers、TestCommon、TestSupport、TestFixtures 之一;例 `src/Shop/Testing/Fake.cs`、`MyApp.Tests.Common/X.cs` 算,`MyApp.Testimonials/X.cs` 不算)做成參數,只由選擇點的兩個呼叫端傳入;共用的測試檔判法本體不改,誠實層替沒看的檔標「測試或正式碼」與共改對照都不套用(2026-12-17 註:C# 這個決定不動;本體 `_choice_is_test` 另由 [[Projects/原始碼集分類統一判測試_計劃]] 為了 Gradle 原始碼集名放寬——src 底下照共用名字規則認成測試的資料夾也算,例 androidTestDemo,規則見 [[Systems/gradle模組認法]]——連帶影響除錯版資料夾檢查與誠實層的種類標籤兩處) [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 2] [因:改共用本體會同時改掉共改對照、除錯版資料夾檢查與誠實層三處既有的範圍] [不選:把名字判法併進共用判法] [代價:誠實層對 OrderServiceTest.cs 這種檔的種類標籤可能標成正式碼] [test:t_cs_choice_scan_scope]
  PITFALL:中文開頭、沒加反引號的 Kotlin 測試被改弱、改預期值或刪掉都不會列 [出處:2026-12-16 設計審第 1 輪邊界席] [根因:切函式的名稱規則 Kotlin 那半首字只收英文,Java 那半早就收中文] [修法:首字改收任何文字] [影響:升級後第一次改到這種測試會開始被列] [test:t_zh_test_name_tamper_guard]
  WHY:專案宣告(source_sets)成測試的檔,測試防竄改照舊不當測試;沒看提醒替檔案標測試或正式碼的分類也不讀宣告 [出處:[[Projects/原始碼集專案宣告_計劃]]〈不做〉] [因:測試防竄改的寬判法不併進共用分類,拿掉或改動任何一處都會讓原本認得的變不認得] [代價:測試專用模組放在 src/main 的測試碼被改弱,這一道不會列]
  WHY:單一測試判讀補 tq/conditional-assert:斷言全部落在 if 區塊或回呼(?.let、onSuccess/onFailure、collect 這類)裡、區塊外沒有一句無條件斷言才列;if 鏈最後有 else 且每個分支都有斷言、onSuccess 與 onFailure 緊接成對且兩邊都有斷言、有明確失敗(fail 這類)、@Test(expected=…)、那支檔有超長行時都不判 [出處:[[Projects/測試訊號三條補強_計劃]] 範圍 1;參考模型對拍實驗報告建議 R5] [因:條件不成立或回呼沒被叫到時一個斷言都不跑,測試照樣綠] [不選:只要有一句斷言在條件裡就列(正常的分支斷言大量誤報)] [代價:else 內巢狀 if 跟 else if 判法不一致,方向是少報(寫在標準的抓不到清單)] [test:t_tq_guard_conditional_assert]
  REVISIT:[when-status:Projects/CSharp測試比對_計劃=done][by:2027-06-30] C# 測試防竄改做好時,把 tq/conditional-assert 接到 C# 測試(第二版已接:C# 測試整支進比對,_tg_cs_conditional) [closed:2026-12-21 C# 測試比對第二版做完已接上]
  WHY:C# 測試沿用文字判讀、比對自己讀 C#(自寫線性掃描器 _tg_cs_functions,語言表 _TG_LANG_OPS 一語言一列,規則引擎不複製) [出處:[[Projects/CSharp測試比對第二版_計劃]]] [因:第一版 ast-grep 加分級四輪 158 條不收斂;細節出處檢查的 C# 讀法丟引數] [不選:ast-grep 語法樹、借 _so_cs_functions] [test:t_tq_guard_cs2_split]
  WHY:.cs 與 .swift 不加進 _TG_SRC_EXTS、紅燈版不收 C# 與 Swift:只比認得出測試的檔(小表 _TG_TEXT_LANGS 一種語言一列,逐檔讀內容判),每種語言各開一次讀取額度 [出處:[[Projects/CSharp測試比對第二版_計劃]]] [因:常數是整副檔名比過的宣告,另一個讀者是紅燈版] [test:t_tq_guard_cs2_detect]
  PITFALL:re.finditer(樣式字串, 文字, 起點) 把起點當旗標(4 是 LOCALE)丟例外 [出處:2026-12-21 C# 比對實作] [根因:模組層 re 函式第三個位置參數是 flags,只有編譯過的樣式才收起點] [修法:要帶起點一律先 re.compile] [test:t_tq_guard_cs2_mock_echo]
  PITFALL:C# 的不會執行與跳過判讀把格式化當作弊(MSTest 抽象或 partial 基底類別沒有 [TestClass] 被列不會執行、既有跳過呼叫只改空白或理由字串被列新加跳過)[出處:2026-12-21 代碼審 code-CSharp測試比對第二版 r1 邊界席] [根因:類別判讀沒看 abstract 與 partial;跳過身分取原文含字串與空白] [修法:abstract、partial 不報(MSTEST0030);身分的呼叫名取抹掉字串的判讀文字,引數與 if 條件取保留字串的版本、去掉字串外空白,整個引數就是理由字串時換成空字串——所以改條件裡的字串算新增跳過] [觸發:改 C# 類別判讀或跳過身分的取法] [不適用:Kotlin/Java 那一半的判讀] [test:t_tq_guard_cs2_r1_false_alarm]
  PITFALL:C# 測試檔改名成不會編譯的副檔名(.cs.disabled、.cs.bak)或超過大小上限時,作弊比對與誠實層都當成比過 [出處:2026-12-21 代碼審 code-CSharp測試比對第二版 r1 正確性與整合席] [根因:用內容有沒有測試屬性判,沒看那一版的路徑會不會被編譯、內容是不是太大的佔位字] [修法:路徑不是 .cs 結尾那一版當空內容;任一版太大或讀不出不算比過] [test:t_tq_guard_cs2_r1_missed] [test:t_tq_guard_cs2_r1_compared_toolarge]
  WHY:新寫的測試只檢查有值(tq/presence-only,Kotlin/Java、C# 與 Swift)走提醒通道、不另開告警等級:比對一跑完就把它從候選拆出去,下游讀候選的地方都只看到會擋的 [出處:[[Projects/決定分類與等價證據與有值斷言_計劃]] AI 補的決定第 18、19 點] [因:派工詞要只報不擋;照抄已抑制告警的提醒通道,不用逐處改放行、擋下、空樹與關閘的計數] [不選:逐條規則分級(C# 第一版這樣做,設計審四輪沒收斂)] [test:t_tq_guard_presence_only_hint]
  WHY:tq/presence-only 只看新寫的測試,不在單一版本規則那支函式裡判 [出處:[[Projects/決定分類與等價證據與有值斷言_計劃]] AI 補的決定第 17 點] [因:既有測試把相等比對換成有值由斷言變弱報,單一版本規則對本體改過的也會跑] [test:t_tq_guard_presence_detect]
  WHY:型錄 TEST-44「測試只檢查有值」接到 tq/presence-only,Kotlin/Java、C# 與 Swift 都只提醒、不擋 [出處:[[Projects/決定分類與等價證據與有值斷言_計劃]] AI 補的決定第 15、19 點] [因:主人 2026-12-21 派工詞要只報不擋;編排者同日代裁兩種語言擋放要一致、待主人複核,見 [[Projects/CSharp測試比對第二版_計劃]] 代裁 9 與 12] [test:t_tq_guard_presence_only_hint]
  PITFALL:有值提醒找 check、expect 時每個命中都把「從那裡到本體結尾」整段重剝、重建括號表,交錯 999 句 check 的判讀是只切句的 160 倍 [出處:代碼審 code-決定分類與等價證據與有值斷言 r3 架構對齊席] [根因:跟上面「單行上限之內仍有三種乘積形狀」同族——每個命中各自往後掃同一段很遠的文字] [修法:括號表整段算一次、每個呼叫只拆自己那一段] [test:t_tq_guard_presence_detect]
  WHY:Swift 測試沿用文字判讀,前端自己切(_tg_sw_ 開頭的函式),規則引擎、放行與新增告警閘不動 [出處:[[Projects/iOS測試防竄改_計劃]]] [因:C# 第一版改用 ast-grep 四輪審查不收斂,第二版只換讀原文的前端才上線,照那個形狀做] [不選:ast-grep 的 Swift 文法、SwiftLint(只看單版、沒有 Swift Testing 的規則)] [代價:編譯條件分支、跨檔輔助函式這類看不到的寫在天花板清單] [test:t_tq_guard_sw_routing]
  WHY:Swift 快照基準檔的資料夾名分大小寫、另開一條判法,不併進不分大小寫的 _TG_IMG_DIR [出處:[[Projects/iOS測試防竄改_計劃]]] [因:Jest、syrupy、Snapshooter 用小寫的 __snapshots__,併進去會讓那些專案的推送開始被擋] [不選:共用資料夾字表加一個名字] [test:t_tq_guard_sw_rows_snapshots]
  WHY:既有 Swift 測試的本體裡加編譯條件,比的是「原本一定會編譯的檢查這次有沒有被包進去」,不比條件字串;整支測試外面包的編譯條件則列新出現的那幾個 [出處:[[Projects/iOS測試防竄改_計劃]] 設計審第三輪邊界席] [因:比條件字串時,沿用檔裡本來就有的條件多包幾句就躲過] [不選:本體裡也列新出現的條件字串] [test:t_tq_guard_sw_single]
  PITFALL:Xcode 測試計劃檔把測試目標搬到別的套件資料夾時,被說成「目標不見」,同一次真正新增的略過反而沒列 [出處:2026-12-25 用正式程式重量開源專案的歷史(Pocket Casts 的模組測試搬家)] [根因:目標的鍵含專案路徑,搬家就配不到] [修法:兩邊各剩一個同名目標時當成同一個再比;同名不只一個就不猜、照列] [觸發:改測試計劃檔的目標對應] [不適用:目標真的被拿掉或改名] [test:t_tq_guard_sw_testplan]
  PITFALL:C# 與 Swift 共用的編譯條件讀法遇到一長串 #elseif 時記憶體翻倍(26 個分支用到 3.9 GB) [出處:[[Projects/iOS測試防竄改_計劃]] 設計審第三輪] [根因:把組好的條件又拿去組下一個分支的條件] [修法:只存原始條件,最多寫前 50 個否定] [觸發:改 _tg_cs_ifs] [不適用:條件文字要逐字比對的用途] [test:t_tq_guard_sw_scale]
verified_by:
  - "[[Verification/2026-11-02_Android測試防竄改檢查實跑]]"
  - "[[Verification/2026-12-21_CSharp測試比對第二版實跑]]"
  - "[[Verification/決定分類與等價證據與有值斷言_2026-12-21]]"
---
# test-guard

比對一段範圍改動前後兩版,列出讓測試變得不會紅的改動(作弊候選)。程式在 `scripts/lumos`(比對本體的函式以 `_tg_` 開頭,入口 `cmd_test_guard`;接進新增告警閘的那一層在 `_lint_new_verdict` 一帶,檢查工具那一半的家是 [[Systems/pitfalls-lint-adapter]])。

- Kotlin/Java 測試函式的切法借 Room 守衛的 `_rg_methods`,那套切法的家在 [[Systems/room-guard]];C# 與 Swift 用這裡自己的 `_tg_cs_parse`、`_tg_sw_parse`(見上面各自那段)。
- 規則一覽、抓不到什麼、怎麼放行寫在測試品質標準的〈推送前的防竄改檢查〉節(家在 [[Systems/test-quality-cli]]);逐條判法與取捨在 [[Projects/Android測試防竄改檢查_計劃]] 做法一、二;代碼審 r1 修掉的判讀缺口與取捨在卷證 `governance/review-reports/code-Android測試防竄改檢查/`。

## 專案宣告不影響這一道(2026-12-17,[[Projects/原始碼集專案宣告_計劃]])

專案在主線設定的 `source_sets` 把資料夾宣告成測試,測試防竄改照舊不把它當測試:例如測試專用模組放在 `src/main` 的測試碼被改弱,這一道不會列(改之前也不會)。沒看提醒替檔案標「測試或正式碼」的分類同樣不讀宣告。選擇點判一支檔是不是測試(`_choice_is_test`)有讀:宣告成測試的不挑、宣告成正式碼的跳過「`src` 下一段名字像測試」那一圈。規則寫在 [[Systems/gradle模組認法]]〈專案宣告〉。
