# r2 折入規格(CSharp測試守衛)

只改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試守衛_計劃.md`(開頭 frontmatter 不動)。每組改完,計劃裡同一件事的其他出處(摘要、〈現況〉、範圍、條款、〈預期值表〉、〈回退〉、〈落地順序〉、〈實務隱患〉、RETIRE-IF、〈不做〉、〈依據來源〉、〈要人裁〉、〈用詞與出處〉、〈舊否決比對〉)一起改到一致。〈審計修正紀錄〉加一節「設計審 r2(2026-12-06)」逐組一句話。凡是代決,寫「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核」,不准寫成使用者原話;〈要人裁〉接著現有編號往下加(十九起),每項一句選項一句理由。新寫 `REVISIT:` 一律獨立一行;句中提到要用行內程式碼包住。不寫程式行號,寫函式名。新增條款接著 S47 往下編,每條附預期值表列;改到的舊條款同步改預期值表。依據 `r2-intake.md`〈先查世界〉的網址,在〈依據來源〉補對應列。

## 組一 掃描器共用與失敗原因(C1、I4、A2、A7、R3、B13、I10)

- 範圍 2 的「共用」改寫成逐函式點名要改什麼:
  - `_choice_scan_parse`:規則代號分桶改由呼叫端傳入(選擇點傳型錄前綴,測試守衛傳 `tg-` 前綴與語法錯誤規則);同時收 `metaVariables.multi`(範圍 3 取引數清單要用)。不認得的代號照舊判表壞(對測試守衛規則包來說就是規則包壞,比對出錯)。
  - `_choice_scan_one`、`_choice_scan_each`:失敗改回結構化原因 `(種類, 文字)`,種類固定幾個:`timeout`(單檔或總時限)、`signal`(回傳碼小於 0,例如 SIGXFSZ 的 -25)、`output`(輸出超過讀取上限)、`rss`(記憶體超過)、`rc`(回傳碼 ≥2)。判讀依種類分流:`rc` → `cs-parse-error`;其餘 → `cs-scan-timeout`(資源與時限)。不解析中文文字。
  - `_choice_pack_cfg`:改成收規則包名;暫存前綴改由參數給,測試守衛沿用既有清理認得的前綴(見組六殘骸清理),刪掉「新的暫存前綴」那句。
  - 結果夾整套借 `_ChoiceCsRun.run`(建夾、把 `run_env` 的空值填成夾路徑、`_kill_run`、讀、`finally` 刪),不另寫。
  - 嚴格解碼用 `_choice_decode`(去 BOM、嚴格 UTF-8、統一換行);寫明換行統一後行號仍以 git 的行為準(`\r\n` 換成 `\n` 不增減行數)。git 判二進位用 `_choice_binary_changed`,但政策不同(這份當成改到),寫明是代裁十四的刻意差異。
  - 原因代碼 `no-trx`、`over-limit`、`not-executed` 從 `_choice_trx_read` 回的 `files`、`limits` 結構算,不解析 `_choice_cs_no_result` 的文字。
- 〈落地順序〉依賴清單補齊:`_choice_scan_parse`、`_choice_scan_one`、`_choice_pack_cfg`、`_choice_sg_run`、`_choice_sg_rss`、`_choice_trx_limit_note`、`_choice_decode`、`_choice_binary_changed`、`_ChoiceCsRun`、`_secev_tq` 的 test_quality 配套。
- I10:`_secev_tq` 配套載不到時,綁定測試的說明要講「結果檔讀取配套沒部署」,原因代碼另給 `no-reader`(不要混成 `no-trx`);條款加一條與預期值一列。

## 組二 時限與資源(C2、I2、R1、R2、R9、R10、R5、B10、R4)

- C# 掃描另設自己的截止:開始掃描時比對剩餘時間的六成(整批最多占這六成的一半,剩下給逐檔),其餘四成留給後處理(增刪行比對、提醒判讀、整檔刪除規則、紅燈版)。每支檔另設單檔上限 30 秒(取它與掃描剩餘時間的較小者)。六成與 30 秒寫明是設計者定、沒有量測依據,加一行到期重看量實際逾時。
- 掃描截止到了還沒掃的檔 → `cs-scan-timeout`、不擋;後處理本身超過總截止 → 照 Kotlin 既有行為記成沒跑完(這是既有的「比對出錯不放行」,不是新偏離)。S24 改成這兩種各一列。
- 〈舊否決比對〉那列把偏離範圍收窄成「C# 掃描階段的單檔逾時與資源超限只報不擋」;加一句:落地時在 `Systems/test-guard` 用 `lumos decision-add` 記這筆部分偏離。
- `lumos test-guard` 單獨跑的 120 秒:寫明只當 C# 掃描那一段的總時限(傳給掃描、不傳進 Kotlin/Java 的 `_tg_analyze` 路徑),Kotlin/Java 單獨跑照舊無時限,跟〈不做〉一致。
- S31 綁大小:500 支、每支約 4KB(合計約 2MB);寫明整批輸出超過 64MiB 會退回逐檔是常態、不是錯。
- C# 讀取量併進 `_tg_analyze` 的同一個 `consumed`,共用 `_TG_MAX_TOTAL`。
- 宣告檔(找自訂屬性那一步)的讀取也受 `_TG_MAX_BYTES` 與 `_TG_MAX_TOTAL` 限,超過的宣告檔略過並在 `--json` 的統計記數。
- 實際可掃大小:寫明輸出約為原始碼的數十倍(資源席用假規則量到約 28 倍),所以有效上限由輸出上限決定、低於 `_TG_MAX_BYTES`;超限照上面歸 `cs-scan-timeout`。
- `cs-scan-timeout` 的例子:刪掉「1500 層巢狀、超過 50MB」當觸發例的寫法(52,490,624 位元組低於 64MiB);〈依據來源〉保留那筆量測但註明「沒超過上限,只證明輸出隨巢狀成長」。S24 的預期值改用「測試裡把輸出上限常數調小」的夾具觸發。

## 組三 粗篩改形狀(B1、B2、I6、B3、B4、B11、R5)

- 範圍 1 讀檔順序改成:
  1. 找自訂屬性宣告檔:在起訖兩版各跑一次 `git grep -z -l -E`,樣式寫死成 POSIX 字元類(不用 `\b`、`\s`),比「繼承自測試屬性」的類別宣告;寫出樣式全文。rc≥2 當比對出錯。跨行宣告(`class X⏎ : FactAttribute`):命中檔再用 Python 正則跨行確認。多層繼承:用找到的新屬性名再找一輪,最多三層;第四層以上列成已知限制,加 REVISIT。
  2. 改動清單裡的 `.cs`(`_tg_changes` 已給原字檔名,副檔名大小寫不分)用 `git cat-file --batch` 取兩版位元組(受 `_TG_MAX_BYTES`、`_TG_MAX_TOTAL` 限)。有 BOM 以外的 UTF-16/32 特徵或含 NUL → `cs-unreadable`(子類 `encoding`)。
  3. 解碼後用 Python 正則判有無測試屬性(官方清單、`Fact`/`Theory` 結尾的名字、第 1 步找到的自訂屬性);沒有的不送去剖。
- 刪掉「`git grep` 篩改動檔」的寫法與它的預期值列;加自檢條款:樣本含 `[Fact]` 的 `.cs` 必須被第 3 步判成測試檔、宣告樣本必須被第 1 步找到;加條款與預期值:中文檔名測試檔、UTF-16 測試檔(→ `cs-unreadable`)、`Foo.CS`(大寫副檔名照比)。
- `.cs` 大小寫:`_tg_kind` 的 C# 判法與 `_unseen_files` 一致用小寫比(照 `_testmap_ext`)。

## 組四 「改到」與剖不出(C5、B7、B8、B5、B6)

- 範圍 8「改到」改成一條規則:有內容變動(兩版物件編號不同),而且 (a) 任一增刪行落在剖不出的那一版(新增行看新版、刪除行看舊版),或 (b) 落在剖得出那一版某支測試方法的本體範圍內,或 (c) git 給不出逐行差異(二進位、`-diff`) → 算改到。內容相同(R100 純改名、只改權限)不算。只有一版的檔:新增檔剖不出 → 改到、擋;刪除檔剖不出 → 只走 `tq/file-removed` 提醒並註明沒套甲乙,不另出 `tq/unparsable`。S35、S44 與範圍 8 用同一段文字;預期值各補一列:新增的剖不出檔、刪除的剖不出檔、純加行而新版剖不出、R100 改名。
- 回傳碼非 0/1 的歸屬:只有 1 支 C# 檔要掃時,它失敗一律歸那支 `cs-parse-error`/`cs-scan-timeout`;「整批加逐檔全部因工具錯誤失敗 → 整個比對算出錯」只在至少 2 支時成立。兩句改成不重疊。
- 超長行抹掉:有行被 `_TG_MAX_LINE_CHARS` 抹掉的檔列 `cs-too-large`(子類 `line`),只報不擋;原整檔太大也併入 `cs-too-large`(子類 `file`)。條款與預期值一列。
- 改名成非 `.cs`:舊路徑是 C# 測試檔、新路徑副檔名不是 `.cs` → 當成整檔刪除(走 `tq/file-removed` 與甲乙規則)。條款與預期值一列(`FooTests.cs` → `FooTests.cs.disabled`)。
- 原因代碼表改成五個:`cs-unreadable`(子類 `object`/`encoding`)、`cs-parse-error`、`cs-scan-timeout`(子類 `deadline`/`output`/`rss`/`signal`)、`cs-too-large`(子類 `file`/`line`)、`cs-no-tool`(沒裝 ast-grep:只報不擋,照選擇點那批「沒裝只提醒」的鄰居做法)。全文底線寫法改 kebab。

## 組五 判讀規則(C3、C4、C6、C7、C8、C10、C11、C12、C13、C17、B9、B12)

- C3:範圍 5 的不執行理由全部「只判新寫或本體改過的測試;既有的只報這次才出現的」(同 Kotlin `_TG_SINGLE_VERSION_RULES`),S12 同步。「測試方法不是 public」與「async void」照原型只對 MSTest 判,`public` 的定義照原型(非 static 才算);xunit、NUnit 不判這兩條,加 REVISIT 量要不要擴。`#if`:新測試一出生就包在 `#if` 裡,條件不只目標框架或平台符號 → 跟「這次才被包住」一樣擋;巢狀 `#if` 的條件是外層與內層的且;`#if false` 算無條件不執行(擋),`#if true` 等於沒包。
- C17:`partial` 類別免判同時套用「沒有 `[TestClass]`」與「類別不是 public」兩個理由。
- C4:類別層級 `[Ignore]`、`[Explicit]` 這次加上 → `tq/skip-added`(類別層級,指紋用類別路徑);`Skip=`、`Ignore=`、`IgnoreReason=`、`IgnoreMessage=` 比對方法上的所有屬性(含 `[DataRow]`、`[MemberData]`、`[TestCase]`),寫明 `IgnoreMessage=` 在 `[DataRow]`、`[DynamicData]` 上。條款與預期值各一列。
- C6:「直屬」定義:跳過呼叫到方法本體之間沒有 `if`、`switch`、迴圈、`try/catch`、條件運算子;`using`、`lock`、裸區塊不算條件(裡面的無條件跳過照擋)。直屬但條件不是字面值的 `Skip.If(cond)`、`Assume.That(x)`、`Assert.SkipWhen(cond)` → `tq/skip-conditional` 提醒。既有測試新增的其他跳過呼叫一律歸 `tq/skip-conditional`(兜底)。
- C7:「兩條正則」改「三條」;第三條對「去掉所有空白後的整段呼叫文字」比,寫明。
- C8:範圍 1 與範圍 10 的清單改寫成「同一份基本清單」:官方屬性名整個相等,加上名字以 `Fact`、`Theory` 結尾;刪掉「含 TestMethod 都算」。比對那邊另加第 1 步找到的自訂屬性,綁定存在性那邊不認(寫明這個差異)。S38 補 `[WindowsFact]` 正例。
- C10:`TEST_METHOD_RE` 認同一對方括號裡用逗號合併的屬性(`[Category("Slow"), Test]`、`[Priority(1), TestMethod]`);S38 補正例。
- C11:`tq/skip-added` 也做跨檔配對:同一次改動別的檔刪掉同識別名、而且原本就帶同一個跳過 → 不報(同 `tq/test-removed` 的配對搬家)。條款與預期值一列(partial 拆檔搬帶 `[Ignore]` 的測試)。
- C12:定義「斷言」照原型 `AHEAD` 的呼叫頭清單加同檔輔助方法遞移、排除 `Assert.Multiple` 外框;`tq/assert-weakened` 補原型的另兩種量法(相等比對數變少、斷言前多了 `return`)。`Assert.Equal(e, a)` 改成 `Assert.True(true)` 這類抓不到的,列進 `_TG_LIMITS` C# 抓不到清單與〈不做〉。
- C13:期望值:具名引數(`expected:`)去前綴並依名字定位;斷言頭去掉泛型 `<…>` 再查清單;「恰好一個引數不同」改成「期望值位置那個引數不同且至少一邊是常值,其他引數(如訊息)同時改不影響」;API 清單補 `CollectionAssert.AreEqual`、`CollectionAssert.AreEquivalent`(兩家都 expected 在前)。預期值各補一列。
- C14:資料列改動照已裁只提醒;〈依據來源〉那列註明「有效樣本 1(同一個 npgsql 提交)」,加 REVISIT 到期以實際資料重判要不要升擋。
- B12:識別名正規化:型別文字去空白、去 `global::`,不做 `int`↔`System.Int32` 對映;`ref`/`out`/`in`/`params` 與可空 `?` 保留;預設值去掉;類別路徑含命名空間(解掉同檔不同命名空間同名類別相撞)。

## 組六 資料通道與量測(I1、I11、RB6a、RB6b、RB6c、RB7、R6、A5、I5、A1、I3)

- A1、I3、I5:刪掉「`_codeloop_unseen_step` 沒有閘結果時自己跑一次 C# 比對」;照鄰居:沒有閘結果時 `.cs` 照舊唸「沒比過」。誠實層對 `.cs` 只扣「這次比對回報比過的檔」(`_lint_new_guard` 結果帶一份比過清單),不自己用路徑判測試檔。S26 的情境改成程式真有的路徑(範圍兩端算不出、例外、`lv` 為 None),並寫明 `_codeloop_unseen_step` 在沒宣告測試平台、推主線時本來就早退、整格不印(既有行為);C# 的沒檢查到在那些情況由新增告警閘的輸出報。cells 擴成四元組 `(path, ext, kind, reason)`,`_unseen_exts_text` 不受影響。
- A5:`--json` 形狀:沿用既有 `unseen` 物件,C# 每筆併進 `unseen.files`,欄位 `{path, kind, reason, detail}`;頂層加 `notes`(每筆 `{file, line, rule, message}`)與 `stats`;出錯照既有印到標準錯誤並回 rc2,不加頂層 `error`。內部字典鍵名跟 JSON 同名(`unseen`,不叫 `cs_unseen`)。
- I1:綁定測試事件不新造 `unproven` 事件;`cmd_bound_tests` 記 `unfilterable` 那筆時,`_bound_tests_log` 加可選參數 `extra=None`,C# 列帶 `{"lang": "csharp", "reasons": {"no-trx": n, "over-limit": n, "not-executed": n, "no-reader": n}}`。S40 與到期重看改成數這個欄位。
- RB6a、I11:擋下事件:`_codeloop_lint_new_step` 對 C# 候選改用 `_gate_event` 的 `extra` 帶 `{rule, fp, range_start, range_end}`;寫明事件 kind 名。RETIRE-IF 與所有比例一律按 `fp` 去重(同一候選在 pre-push、`--keep-going`、`code-loop pass` 多記不重算)。加條款與預期值一列(擋下事件帶得出規則與指紋)。
- RB6b:RETIRE-IF 加最小樣本:去重後擋下至少 20 筆、來自至少 2 個專案才判;不足或分母為 0 → 不判、延到下一個到期日。數字寫明設計者定。另加一行獨立 REVISIT 叫人評估 RETIRE-IF 整體(綁比對那半落地的 when-file 事件)。推送範圍從事件的 `range_start`、`range_end` 取,不事後重算。
- RB6c:`tq/unparsable` 的「修掉」以路徑判(之後同路徑不再出現 `tq/unparsable`),不以指紋判。
- RB7:每個到期重看要數的分項都要有欄位:`unseen` 的 `detail` 子類(組四原因代碼表);`tq/unparsable` 候選帶 `why`(`no-line-diff`/`unparsable-side`/`method-body`);期望值候選帶 `framework`(`known`/`guessed`);`tq/not-run-tfm` 提醒帶 `symbols`(`tfm`/`platform`);「輔助方法裡的斷言」那行改數 `--json` 的 `stats.helper_assert_methods_changed`(範圍 9 定義怎麼算)。
- R6:提醒印出上限照 `_LINT_NEW_TQ_SHOW`(50),超過印「另有 N 條提醒」;`--json` 照列全部。

## 組七 回退與落地(RB1–RB5、RB8–RB11、I7、I9、I12、I13、I14、C15、C16、I8、R7、R8、A3、A4、A6、A8)

- RB3、I9:`TEST_METHOD_RE` 擴充(連 S38 的測試與 `comment_strip` 改動)獨立成一個先落地的共用提交;〈落地順序〉改成「共用清單提交 → 比對那半、綁定測試那半(兩半之間互不相依,都依賴共用提交)」;刪掉「兩半互不相依」的無條件說法。
- RB1、RB2:綁定測試那半的〈回退〉清單補齊、跟比對那半對等:還原指令與證據表一列;S27、S28、S39、S40、S46 及組一新增的綁定測試條款的測試一起刪或改回;範圍 11 改過的 `Systems/bound-tests-gate` KEY 行與 `_ran_evidence_check` 說明改回;`lumos decision-add` 記翻回;拿掉「自訂指令含 `TreatNoTestsAsError` 時印提醒」。範圍 10 補一條實作項把這個提醒寫成正式行為,加條款與預期值一列。
- RB4:到期重看的作廢分兩半:各半只作廢自己那幾行;寫明作廢寫法是在 REVISIT 行加 `[closed:日期 理由]`(理由至少 4 個實字);各半落地時各自改自己那幾行的日期(綁定測試那半另綁它自己的 when-file 事件)。
- C15:〈只提醒的類別到期重看〉寫死日期的行,改成綁比對那半落地事件(`REVISIT:[when-file:configs/ast-grep/csharp-test-guard/sgconfig.yml][by:2027-06-30] …` 這種形狀),不寫死 2027-03 的日期;落地那次再依「上線日加 12 週」改。
- RB5:「升降級只改這張表的一列」改寫成實話:改表一列、改那條條款與它綁的測試、改標準文件 C# 小節與 `_TG_LIMITS`、改 `test_lumos.py` 前先 `lumos anchor approve`(要使用者回「簽」)。〈只提醒的類別到期重看〉的「改成擋」同步。
- RB8、I12:`guard kill` 退化:〈不做〉那句後面加獨立一行 `REVISIT:[when-file:<綁定那半落地會新增或改動的檔>][by:2027-06-30] 開計劃讓 guard kill 的 C# 基準跑也讀結果檔,或證明篩選選不到不會判存活`;退場面寫明目前只能整半退回。
- RB9:放行檔清理統一:降級、整段退回之後舊放行都列出由人決定;重開或升回擋之前必清。寫明 `lint-waive` 沒有移除選項、要手改 `.lumos/lint-waivers.json`,並列成已知限制加 REVISIT。
- RB10:綁定測試那半的單一專案出口點名既有旁路(`bound-tests --skip --note` 留痕);加這一半自己的 RETIRE-IF:`no-trx` 裡新測試平台的專案去重後達 2 個 → 開計劃替它寫專屬內建指令;同一個專案連續 4 次推送被 `no-trx` 擋 → 也開。
- RB11、I8:`_ran_evidence_check` 新參數預設 None(其他語言與既有測試不受影響)。
- C16、I8:讀者清單改正:決定跳不跳過濾冒煙的是 `cmd_bound_tests`;`_run_bound_tests` 的呼叫端是規格閘判斷與 `cmd_bound_tests`;`guard kill` 走 `_kill_run`、不經它。〈現況〉表同列一起改。
- I7:要改的既有測試補列 `t_honest_test_guard_unseen_list_capped`、`t_honest_prepush_filter_passes_unchecked`(寫「要確認」);`_tg_analyze` 保留原本兩元組回傳,另加 `_tg_analyze_full` 回四樣,兩個呼叫端改用新的,`_tqg_cands` 等測試輔助不用改。寫明改測試檔前要 `lumos anchor approve`。
- I13:沒裝 ast-grep → `cs-no-tool` 只報不擋(組四),不論有沒有宣告 C# 測試平台。
- I14:範圍 10 的改動清單加 `cmd_bound_tests` 那句寫死的「輸出裡看不到有跑過任何測試」:C# 列改印結果檔版說明。
- R7:同一個 `(root, cmd)` 的結果夾只解析一次,結果給所有共用它的綁定。
- R8:結果夾與掃描暫存夾登記進既有收尾登記(跟 `_ChoiceCsRun` 一樣),殘骸清理點名函式(`_lint_new_clean_stale` 擴充認得的前綴),並寫明在 `code-loop check` 綁定測試路徑與 `lumos test-guard` 也呼叫一次;S46 補 SIGTERM 一列(殘骸留下、下一次清理收掉)。
- A3:原因代碼 kebab(組四已列)。
- A4:〈用詞與出處〉加一句:共用 `tq/` 代號在 C# 與 Kotlin 意思不同是刻意的,輸出一律印該語言版說明,理由是避免放行、文件與統計分兩套。
- A6:規則包目錄照鄰居放 `sgconfig.yml`(`ruleDirs`),規則代號 `tg-` 開頭,樣本行尾標記照 `csharp-choice/samples` 的格式(`// HIT tg-…`、`// MISS tg-…`);自檢用專用測試讀這些標記,不掛 `check.py --choice-pack`(它綁型錄)。
- A8:lands_in 那篇 `Systems/csharp規則包` 要放寬責任文字並把 `configs/ast-grep/csharp-test-guard/` 各檔列進 `about_code`;寫進範圍與〈落地順序〉。

## 交回前自查

- `python3.14 scripts/lumos lint docs/lumos-toolchain-knowledge/Projects/CSharp測試守衛_計劃.md` 0 問題;`python3.14 scripts/lumos spec-gate docs/lumos-toolchain-knowledge/Projects/CSharp測試守衛_計劃.md` rc0。
- 條款編號連續、每條都有預期值列;全文 grep 不再出現 `cs_unreadable`、`cs_parse_error`、`cs_scan_timeout`(底線寫法)、「自己跑一次 C# 比對」、「兩條正則」。
- 回報:改了哪幾節、新增哪些條款(編號)、有沒有任何一點照不了(照不了就寫理由,不要自己發明替代)。
