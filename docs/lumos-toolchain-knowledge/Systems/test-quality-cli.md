---
type: system
status: doing
created: 2026-10-08
updated: 2026-12-25
responsibility: 測試品質CLI的明示本機命令收證與JUnit一致性核對,另含 lumos-project-notes 的測試品質接入標準文件(各棧撰寫補充);不裁決業務答案或驗證報告真實性
self_audit: GPT-6-Codex-clean-agent/2026-10-08
aliases: []
about_code:
  - scripts/test_quality.py
  - scripts/test_test_quality_cli.py
  - scripts/lumos
tags:
  - type/system
  - status/doing
  - scope/evals
summary: |-
  WHY: 接入來源掃描與明示執行收證，分開機械核對與業務判準 [出處:2026-10-08 使用者要求功能接線與建立測試專案] [因:單純文件與固定示範無法供消費專案直接使用，報告身份和快照須核對]
  WHY:實機演練的收證卷證,考場是不能公開的私有專案時,公開 repo 只放去識別化摘要(代稱、考場原有的子套件路徑攤平而演練新增的套件層照留、不放原始碼與收據快照),能重跑的完整卷證留在考場的本機分支 [出處:Enzo 2026-11-01 裁,[[Projects/Android單元測試標準實機演練_計劃]]] [因:工具鏈 repo 公開,入門說明要求推之前確認無公司識別資訊] [不選:完整卷證全放公開 repo(考場是自建合成專案時照舊這樣做)] [代價:別台機器重跑不了,公開那份不能單獨核對收據] [applies:考場是私有專案的演練與收證卷證]
  WHY:裝置那路的失敗訊息同時含像堆疊的一行與 Caused by: 時判成不是斷言,不改判定、照實記成已知取捨 [出處:[[Projects/Android測試防竄改檢查_計劃]] 做法五第二條,設計審 r1 實測] [因:改看報告尾端連續堆疊區塊會把訊息自帶 Caused by: 緊貼真實堆疊的合法案例判錯,也認不得真機的 ... 27 trimmed 截斷行;訊息裡的堆疊樣字串與真正的 Caused by: 文字上分不出來,往拒收的方向錯比較安全] [不選:改看尾端連續堆疊區塊] [代價:這種訊息的字串比較失敗要改訊息或在本機那路收] [test:t_test_quality_cli]
  WHY:收證工具那支測試檔照順序切成前段(收證與歸因)與後段(子程序收尾、缺檔與部署),各由主測試檔的一支入口跑,案例用語法樹列、並核對跑到的案例數;兩支入口的說明都寫上那支檔名(按改到的檔名挑測試時只看入口函式自己的原始碼) [出處:2026-12-22 主線與合併請求的雲端檢查各逾時一次] [因:整份在雲端要 81–127 秒,同一台同時跑兩份時會超過單支上限;案例只會變多,放寬上限撐不久] [不選:再放寬上限(單支硬上限 180 秒)、拿掉案例] [不選:照單雙數分(條款綁的歸因案例被拆散,綁一支只守到一半)] [不選:第二支取名為第一支加尾碼(綁定用子字串挑測試,規格閘會判撞名)] [代價:分界是一支具名案例,改它的名字要另選分界] [test:t_tq_cli_process_and_deploy]
  SEE:[[Projects/規格閘紅燈測試快照_計劃]] [[Systems/test-guard]]
  WHY:`junit()` 在解析那一處把 LookupError(檔頭宣告不認得的編碼,`encoding="foo"`、`"rot13"`)轉成 `JUnitRejected("report_unparseable")`,不讓各呼叫端各自補接 [出處:代碼審 code-CSharp選擇點回指b r3 a1(governance/review-reports/code-CSharp選擇點回指b/r3-intake.md)] [因:LookupError 不是 ValueError,安全證據閘、Kotlin 合併快篩、e2e 報告、capture 的例外組都接不到,一份壞檔就讓指令丟例外;在讀法本身轉一次,所有呼叫端一起受惠] [不選:各呼叫端的 except 各補 LookupError(同族要改五處,下一個新呼叫端又會漏)] [代價:配套檔指紋 `_TEST_QUALITY_BUNDLE_DIGESTS` 要跟著更新] [test:t_cs_choice_fix6_junit_unknown_encoding]
  WHY:測試品質標準〈屬性測試〉要求隨機產生輸入的測試附每種情況撞到幾次、每種至少 20 次(絕對次數)、總次數明寫(範本 2000 次);並行測試每筆回應都要歸類、斷言歸不了類為 0;同兩件事寫進專案筆記參考文件〈併發測試怎麼寫才咬得住〉與代碼審派工詞「測試」那一項的兩問 [出處:[[Projects/測試訊號三條補強_計劃]] 範圍 3–5;參考模型對拍實驗報告建議 R1、R4] [因:實驗裡第一版 2000 輪關鍵情況 0 次與 1 次照樣全綠;200 筆並行請求 92% 回伺服器錯誤而餘額守恆,只看最終狀態的測試照樣綠;20 次在 2000 次裡是 1%,範本實際每種期望 700 次以上,不會偶發紅] [不選:門檻跟總次數按比例調(總次數一縮門檻跟著縮,等於沒門檻);不寫總次數(Kotest checkAll 預設 1000 次,別的設定改小時跟著縮)] [test:t_test_signal_docs_wired]
  WHY:測試品質標準〈推送前的防竄改檢查〉的抓不到清單逐句標語言(Kotlin/Java:、C#:、Swift:、共通:),跟 test-guard 的 _TG_LIMITS 逐字一致 [出處:[[Projects/CSharp測試比對第二版_計劃]]] [因:C# 與 Swift 接進比對後同一句可能只對一種語言成立,不標會讓讀者以為每種語言都抓不到或都抓得到] [test:t_tq_guard_cli_contract]
verified_by:
  - "[[Verification/測試品質工具接線_Node與Laravel原生消費驗證]]"
  - "[[Verification/測試品質工具接線_CSharpAndroidiOS原生消費驗證]]"
  - "[[Verification/測試品質分支推送前修復驗證]]"
  - "[[Verification/測試品質分支第二輪修復驗證]]"
  - "[[Verification/測試品質分支第三輪審查停點]]"
  - "[[Verification/測試品質第四輪修補驗證]]"
  - "[[Verification/2026-11-01_Android單元測試標準實機演練]]"
  - "[[Verification/2026-12-20_測試訊號三條補強Kotlin實跑]]"
---
# test-quality-cli

## 判準與收證分工

WHY: 明示執行trusted命令與唯讀核對分開 [出處:[[Projects/測試品質工具接線_計劃]]] [因:暫存來源不隔離外部服務，收證只提供可重放內容，不能讓工具假裝評估業務答案或報告真實性]。呼叫者明示設定、runtime、lock等context；快照不自動證明完整依賴閉包。既有風險放行閘保持原流程。

PITFALL: Node原生無匹配測試仍可退出0，甚至把檔案包裝算作passed [出處:[[Verification/測試品質工具接線_Node與Laravel原生消費驗證]]] [根因:runner整體退出碼與實際named-case選取不是同一件事] [防回歸:test_wrapper_success_without_selected_target_invalid及原生zero-selected卷證]。用capture --target與check --target核對實際身份，不能只看測試數或退出0。

REVISIT:[when-file:scripts/test_quality.py][by:2026-11-08] 擴充reporter或框架前先驗其真實身份與assertion歸因，format支援不等同原生framework資格。

PITFALL: 原生reporter可能抹掉assertion例外型別，單看通用failure無法歸因 [出處:[[Verification/測試品質工具接線_CSharpAndroidiOS原生消費驗證]]] [根因:xUnit JUnit logger把型別写成failure，XCTest與AGP instrumentation reporter不填型別] [防回歸:test_xunit_generic_logger_assertion_is_attributed與test_xctest_native_assertion_message_is_attributed、test_android_native_assertion_without_type_is_attributed及原生卷證]。有限辨識必須沿實際訊息結構；一般執行例外只在訊息內提到斷言名稱不構成歸因，用反例守住。

PITFALL: 用 Truth 或 JUnit 陣列比較寫的 Android 本機測試、或裝置上用字串 `assertEquals`、不帶訊息的 `assertTrue`、Hamcrest `assertThat` 寫的儀器測試,故障版明明是斷言紅,收證核對卻整份拒收(判成不是斷言失敗) [出處:[[Verification/2026-11-01_Android單元測試標準實機演練]]] [根因:本機那路的型別名單要求結尾剛好是 ComparisonFailure,Truth 的多了 WithFacts、陣列比較的多了 Array 前綴;裝置那路只認第一行以 `java.lang.AssertionError:` 開頭、全文有 JUnit `Assert` 堆疊] [防回歸:test_truth_local_assertion_types_are_attributed、test_truth_expect_rule_type_is_not_attributed、test_truth_lookalike_types_are_not_attributed、test_truth_device_text_without_type_is_not_attributed、test_runtime_exception_mentioning_truth_type_is_not_attributed、test_device_comparison_failure_and_bare_assertion_are_attributed、test_device_hamcrest_and_caused_by_in_message_are_attributed、test_local_array_comparison_failure_is_attributed_device_text_is_not、test_device_attribution_is_linear_on_many_newlines、test_device_runtime_around_comparison_failure_is_not_attributed;裝置那路五道條件各一支放寬就紅的(2026-11-02,[[Projects/Android測試防竄改檢查_計劃]]):test_device_indented_frames_are_attributed、test_device_first_line_trailing_space_is_stripped、test_device_assert_phrase_needs_word_boundary、test_device_assert_frame_must_be_fail_or_assert、test_device_message_mentioning_assert_frame_counts_from_first_frame;安全證據閘裝置文字那半 t_secev_tq_device_text_fault_counts_like_assertion]。這是上一條「原生 reporter 抹掉型別」的同族(AGP 裝置那路)。本機精確加 Truth 兩個型別與 `org.junit.internal.ArrayComparisonFailure`;`Expect` 規則的 `Truth$SimpleAssertionError` 也包非斷言例外,不加。裝置那路改成「第一行剛好是 `java.lang.AssertionError` 或 `org.junit.ComparisonFailure`、從第一個堆疊行起(含這一行)第一個 `Caused by:` 之前有 JUnit `Assert` 或 Hamcrest `MatcherAssert.assertThat` 堆疊」;Truth 與陣列比較在裝置上沒有型別名,維持不認。第一版切 `Caused by` 用了 `\n\s*Caused by:`,大量連續換行會變成二次方(10 萬個換行 16 秒,推送前的閘打斷不了),改成只吃空白與 Tab、從第一個堆疊行起(含這一行)才找,大輸入測試釘住。正反例都取自同一天平板與本機的實跑報告。收據存著當時的歸因結果,換了這版判定,同一份報告重算不同的舊收據核對會回 `recorded test outcomes differ from raw report`,要重收;安全證據閘兩條路共用這個判定:故障敏感度那條開始接受這類故障收據(t_secev_tq_truth_fault_counts_like_assertion),JUnit 宣告那條從無效變斷言失敗、兩者都不放行(t_secev_tq_truth_junit_declared_is_assertion_failed)。

`scripts/test_test_quality_cli.py` 的獨立控制覆蓋收證、原生錯誤歸因與無效結果；不把業務算式抄成預期答案。

## 推送前審查的故障控制

PITFALL: suite總數與逐案例狀態矛盾時曾把失敗基準當全綠 [出處:code-test-quality-native-push/r1-正確性-codex.md] [防回歸:test_suite_failure_summary_cannot_hide_green_case、test_root_failure_summary_cannot_hide_green_case；正常控制test_consistent_suite_summary_retains_green_capture]。解析資格只能授予列出的結果一致性，報告真實性仍由可信runner收證。

PITFALL: 逾時之外的中斷缺少finally清理，且事後才檢查輸出大小會先耗盡磁碟 [出處:code-test-quality-native-push/r1-資源-codex.md] [防回歸:test_cancelled_capture_stops_child、test_output_limit_stops_writer_before_completion]。selectors可能重試InterruptedError，故中斷以既有invalid例外處理通道結束；控制先驗子程序確實進入，再取消並確認停止。本次資格限POSIX本機可信命令，Windows留後續獨立實驗。

WHY: CLI與來源scanner共用參數定義與同一namespace [出處:code-test-quality-native-push/r1-架構-codex.md a3] [因:重建argv形成第二份契約，改旗標時易只接一邊] [防回歸:test_scan_entrypoints_share_options_and_results]。各責任函式分開解析、跨階段驗證與命令執行，避免修復與純重構混成不可比較的一步。


## 第二輪部署與解析邊界

PITFALL: 檔案都存在仍可能新舊混裝，同時間戳同大小的 bytecode 也曾讓新來源執行舊判讀 [出處:code-test-quality-native-push/r2-正確性-codex.md 與 r2-controls-red.txt] [防回歸:test_mixed_sidecars_refused_before_false_green、test_source_bytes_not_stale_bytecode_authorize_capture；正常 scan/capture/check/capabilities 與既有來源保持控制]。配套校驗的取捨見 [[Projects/測試品質部署配套校驗_計劃]]；只證本機配套一致，不證業務答案或報告真實性。

PITFALL: ASCII bytes 搜尋漏掉 UTF-16 的 DTD，suite 失敗標記不在 testcase 內亦曾被忽略 [出處:code-test-quality-native-push/r2-資安-codex.md 與 r2-邊界-codex.md] [防回歸:test_utf16_dtd_is_not_a_valid_receipt、test_plain_utf16_report_retains_valid_capture、test_orphan_failure_refused]。拒收依標準 XML parser 的宣告事件；正常 UTF-16 不跟著被擋。

PITFALL: 另看 argv 首項會漏掉合法 --vault 全域選項 [出處:code-test-quality-native-push/r2-架構-codex.md] [防回歸:test_global_vault_option_retains_structured_deployment_error、test_mixed_scanner_retains_legacy_help]。命令身份沿正式 argparse，不維護第二份命令解析。

PITFALL: 只在 launcher 本身仍存活時清理程序群，會漏掉「launcher rc1、worker 繼續跑」；worker 繼承 stdout/stderr 時還會讓已退出的 launcher 被誤判逾時。CLI capture 與 handbook model runner 都建立獨立 POSIX 程序群，必須採同一項返回前清理政策 [出處:code-test-quality-r4-repair/r1-architecture-report.md A1 與 r2-boundary-report.md B1] [防回歸:test_failed_capture_stops_stream_detached_worker、test_failed_capture_stops_worker_that_inherits_streams、test_cancelled_capture_stops_child]。可信測試 runner 正常使用 worker 仍屬本程序群責任；子程序主動 setsid 逃逸不在可攜式保證內。CLI capture、選配 Semgrep backend 與 handbook 模型命令三個入口共用本檔同一個 runner，不各自保留清理實作；繼承管線的控制要先證明 worker 確實寫進同一條管線，再斷言它已被清掉。

WHY: 共用 runner 用 CaptureTimeout 與 CaptureInterrupted 兩個 ValueError 子型別回報逾時與 SIGTERM 中斷，呼叫端按型別分類，中斷一律往上傳、不收成單一輸入的錯誤 [出處:code-test-quality-r4-repair/r3-邊界-sonnet.md BND-1、r3-架構對齊-sonnet.md ARC-2] [因:改用訊息字串比對時，Semgrep backend 把 SIGTERM 收成單檔 unavailable 後繼續掃下一檔，多拖一整段 backend 逾時；字串一改，逾時也會悄悄變成 unavailable] [不選:各呼叫端比對例外訊息字串] [代價:直接執行 scanner 收到 SIGTERM 時以 traceback 非零結束，經 lumos 入口才轉成結構化不完整結果] [test:t_test_quality_scan_cli]。控制方法為 test_sigterm_during_semgrep_stops_scan_and_backend；子型別保留原訊息，CLI capture 的 receipt reason 不變；逾時例外帶著已讀到的部分輸出，供 handbook 保存原始事件。

PITFALL: 逾時邊界上 launcher 剛退出時，macOS 對只剩殭屍 leader 的程序群 killpg 回 EPERM，權限錯誤從 finally 蓋掉原本的回傳或逾時 [出處:code-test-quality-r4-repair/r4-邊界資源-sonnet.md BND4-1] [根因:清理只容忍 ProcessLookupError] [防回歸:test_zombie_only_group_permission_error_is_not_fatal]。leader 被 reap 之前 PGID 不會被別人重用，所以 EPERM 一律視為已無可清；控制用注入的 EPERM 驗呼叫仍正常回傳，因為真實競態 300 次只出現十幾次、不能當穩定測試。

WHY: `scripts/lumos` 在此節點只負責測試品質子命令的部署完整性與註冊入口；CLI其他子命令仍各歸原家。來源：第二輪部署低風險計劃與混裝控制。

PITFALL: test-quality 三支 bundle 檔加進隨工具安裝的清單、又新增 test-quality 子指令後，四道同步守衛在分支上一直是紅的，直到推送前跑全套才發現：文件寫的頂層指令數、每個子指令 --help 的「什麼時候用」、指令總目錄字數上限、提交前與提交後掛鉤的豁免清單 [出處:2026-10-09 測試品質分支推送前全套] [根因:分支開發期間只跑相關子集，這幾道守衛不在子集裡] [防回歸:t_precommit_whitelist_drift_guard、t_every_subcommand_has_when、t_docs_command_count、t_command_index_complete]。新增子指令或 vendored 檔時，連同這四處一起改；豁免在來源 repo 本身照樣不生效。

PITFALL: 三支 sidecar 照指紋表的字典順序載入時，Semgrep 轉接器排第一、頂層 import 共用 runner，被依賴者還沒從已驗 bytes 登記，標準 import 就從磁碟另載一份並吃同時間戳同大小的舊 bytecode；指紋檢查回報全部合格，scan --semgrep 卻跑舊判讀 [出處:governance/review-reports/測試品質部署配套校驗/r1-通才-sonnet.md、r1-邊界-sonnet.md、r1-接手-sonnet.md 三席獨立重現] [根因:載入順序沒照依賴、載入後沒核對引用來源] [防回歸:test_semgrep_adapter_uses_verified_runner_not_stale_bytecode、test_fifo_sidecar_does_not_hang_other_commands、test_sidecar_runtime_error_only_blocks_test_quality]。改成依賴順序 `_TEST_QUALITY_LOAD_ORDER` 載入，載入後以物件身分核對每支 sidecar 引用的配套模組與其函式、類別都是已驗那份（不靠名字比對，包過一層的函式、工廠產物、取別名的實例才不會誤報）；數字與字串常數沒有來源資訊，核對看不到，靠依賴順序那道擋。順序改錯時守衛單獨回部署不完整（test_bundle_reference_guard_rejects_wrong_load_order）。用 `_regular_own_fd` 非阻塞開檔後判一般檔，任何載入例外只讓 test-quality 回不完整。

## 測試品質接入標準的前端節(2026-10-15,[[Projects/前端知識與風險詞_計劃]] 做法 8)

- lumos-project-notes 的 `commands/test-quality-standard.md` 加〈網頁前端(Vitest／Jest + Testing Library)的撰寫補充〉:假計時器下 user-event 要設 `advanceTimers`、fetch 替身要能控制先後、同輪連點用同步的 `fireEvent.click` 兩次;`03-寫回圖譜.md`〈實作測試品質〉加一句指過去。綁的測試 `t_test_quality_standard_frontend_section`。

## 測試品質接入標準的 Room 節(2026-10-28,[[Projects/Room資料庫測試守衛_計劃]] 做法 7)

- `commands/test-quality-standard.md` 加〈Android 資料層(Room)的撰寫補充〉:mock DAO 只證 Repository 邏輯、真的 Room 用記憶體資料庫;查詢、資料限制、交易、升級、Flow/LiveData 重送、型別轉換、預載資料庫七種情況各一條;官方不建議 Robolectric 跑 Room、Room KMP 用 `BundledSQLiteDriver`;升級用 `MigrationTestHelper` 加跑完全部升級的那支;Robolectric 跑升級測試要把結構檔放進 debug assets 標明是社群做法。`03-寫回圖譜.md` 那一句一併指過去。推送前的機械檢查在 [[Systems/room-guard]]。綁的測試 `t_test_quality_standard_android_room_section`。

## 測試品質接入標準的 Android 本機單元測試節(2026-11-01,[[Projects/Android本機單元測試驗收標準_計劃]])

- `commands/test-quality-standard.md` 在原生收證那一節之後加〈Android 本機單元測試的驗收標準〉,分「要有哪些」「怎麼寫才算數」「什麼證據才算過」三段:必有單元與邊界情況、Robolectric 是最後手段、不開 `isReturnDefaultValues`;協程(一支一個 `runTest`、共用排程器、`MainDispatcherRule`、`backgroundScope`)與 Flow(斷言 `value`、`stateIn` 先起收集者)的寫法;零選中、靠預設回傳值才綠、本機綠當裝置綠、重試到過都不算過。放在原生收證之後是 Enzo 選的:驗收條件跟收證規則放在一起讀。`03-寫回圖譜.md` 那一句一併指過去。綁的測試 `t_test_quality_standard_android_unit_section`。
- 實機演練(2026-11-01,[[Projects/Android單元測試標準實機演練_計劃]])之後,同一節補了:加測試函式庫前看實際解析版本、儀器測試等真執行緒用真時間、收證前刪舊報告加 `--rerun`(Gradle 7.6 以前用 `--rerun-tasks`)、同類別混著當掉紅時縮小篩選、裝置那路哪些斷言收得到、Kotlin 靜態掃描要裝 Semgrep 並帶 `--semgrep`、機器抓不到要靠審查的四件事。綁的測試 `t_test_quality_standard_android_drill_lessons`。

## 給安全證據閘用的讀法(2026-10-20,[[Projects/安全主張驗收閘_計劃]])

- `junit()` 改成自訂 XMLParser target 邊解析邊數深度(超過 64 層立刻停)、每個案例處理完就清掉元素,不先建整棵樹;拒收改丟帶原因代碼的 `JUnitRejected`(`ValueError` 子類別,既有呼叫端照樣接得到),訊息字串與優先序不變。C 版解析器的 iterparse 不收自訂 builder,所以不用 iterparse。拒 DTD 只有 `NoDtdTreeBuilder` 一處(target 委派給它),丟 `JUnitRejected("report_unparseable", 原訊息)`,安全證據閘不比對訊息字串;XML 語法錯照舊是 `ET.ParseError`(型別本身就分得出來)[test:t_secev_r1_junit_dtd_typed_rejection]。
- `load_receipt` 抽成只吃資料的 `load_receipt_data(get)`、核對本體抽成 `fault_check(phases, target)`;`check()` 改呼叫它們,輸出不變。閘門從提交樹讀三份 capture 重跑同一套,不採信作者存的結果檔;拒收丟帶代碼的 `ReceiptRejected`。說明的家在 [[Systems/安全證據閘]]。
- REVISIT:[when-status:Projects/安全主張驗收閘_計劃=done][by:2027-01-31] 照 [[Verification/測試品質第四輪修補驗證]] 的 revalidate_when 重驗那篇(這次改了拒收型別與 bundle 指紋)
