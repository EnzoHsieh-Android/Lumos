---
type: project
status: doing
created: 2026-12-20
updated: 2026-12-20
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/test-guard
  - Systems/kotlin規則包
  - Systems/csharp規則包
---
# 測試訊號三條補強_計劃

## 白話

測試「綠了」不等於「驗到了」。2026-12-20 的參考模型對拍實驗(票券實驗專案)找到三種「測試綠、但其實沒驗到」的情形,這份把它們補進 lumos:

1. **隨機測試沒撞到該撞的情況**:隨機產生 2000 輪操作,其中「付款時券已被別張訂單佔著」一次都沒出現,測試照樣全綠。補法:隨機測試要附「每一種情況撞到幾次」的統計,低於門檻當成沒測,測試要紅。
2. **並行測試只看最終狀態**:200 個同時請求裡 92% 回伺服器錯誤,但庫存或餘額守恆,只斷言最終狀態的測試照樣綠。補法:每一筆回應都要歸類(成功、預期中的拒絕),歸不了類的筆數斷言為 0。
3. **斷言全寫在條件或回呼裡**:`if (結果 != null) { 斷言 }`、`結果?.let { 斷言 }`、`onFailure { 斷言 }`、`flow.collect { 斷言 }`——條件不成立或回呼沒被叫到,整支測試一個斷言都沒跑,照樣綠。補法:推送前的測試防竄改比對([[Systems/test-guard]])加一條規則,一支新寫或改過的測試,斷言全部落在這類區塊裡、區塊外沒有任何無條件斷言時列出來(走新增告警閘)。

第 1、2 條是寫法規範與範本(Kotlin 與 C# 各一份);第 3 條是機器規則,只做 Kotlin/Java——C# 測試目前整支不進測試防竄改比對,要等「C# 測試防竄改」那份另做(實驗報告建議清單 R6),這次不做,文件寫明。

## 需求原話

- 主人看完參考模型對拍實驗報告後原話(2026-12-20,經編排者轉達):「先做3條」。
- 三條是實驗報告〈建議採用〉清單的 R1、R4、R5,範圍照編排者派工詞:R1「Kotlin(Kotest)與 C#(CsCheck)都要有寫法與範本;放進測試品質標準〈屬性測試〉與 C# 範本。工具的 API 先查官方文件」;R4「Kotlin 與 C# 範本、專案筆記參考文件、代碼審查題都補」;R5「一支測試的斷言全部落在 if、?.let、onSuccess/onFailure、collect 這類區塊裡、外面沒有無條件斷言時要報。C# 這條要等 C# 測試防竄改(R6)才做,這次不做,文件寫明」。
- 實驗報告(只讀,不在 repo):編排者機器上的 `reports/2026-12-20-reference-model-trial.md`;第 5 節有實跑的探針(Kotlin 5 支、C# 3 支壞測試),第 1 節有「分佈太偏」的實測數字。

## 為什麼

- R1:報告第 1 節實測,第一版 2000 輪裡「付款時券已被佔」0 次、「下單時券已用掉」1 次;加了每種結果的次數統計才看出來,調整後 2 萬輪各撞到 76 與 111 次。沒有這個統計,全綠可能只是沒走到。lumos 的 C# 範本 T4(帳本與對帳的性質測試)現在只寫性質、不看產生器有沒有產出每一種情況。
- R4:專案筆記參考文件〈併發測試怎麼寫才咬得住〉只要求「斷言最終狀態(成功幾次、餘額多少)」;文章的例子是 200 筆裡 92% 回 500 而餘額守恆,這種寫法照樣綠。
- R5:報告第 5 節用臨時小專案實跑 `lumos test-guard`,「斷言包在 if 裡」「斷言寫在不會被呼叫的回呼裡(onFailure)」兩種都沒抓到;工具自己的「抓不到」清單也寫了「包一個永假的 if」。

PRIOR-ART:R1 借 QuickCheck 的 `cover`/`checkCoverage`(標籤出現比例不到要求就讓屬性失敗)與 Kotest 自帶的 `withCoverageCounts`/`withCoveragePercentages`;CsCheck 4.9.1 的分類版 `Sample` 只印分佈表、不會因某類太少而失敗,C# 這邊自己計數再斷言 [出處:〈依據來源〉表 R1 三列] [因:Kotlin 有現成 API 就用;C# 沒有就用最小的自己計數,不寫共用輔助類別]
PRIOR-ART:R4 借 Jepsen 歷史紀錄的做法——每個操作的結果一定標成成功、確定失敗、不確定三種之一,檢查器靠這個分類判讀;我們的版本是「每筆回應歸進成功或預期中的拒絕,歸不了類的計數斷言為 0」[出處:〈依據來源〉表 R4 列] [因:分類寫在測試裡,不加新工具]
PRIOR-ART:R5 相近的是測試壞味道「條件式測試邏輯」(tsDetect、JNose、測試壞味道型錄),但它們只要測試裡出現 if/for 就報,PyNose 的比較指出這樣誤報多;這份只報「斷言全部落在條件或回呼裡、區塊外一個無條件斷言都沒有」,窄很多;接在既有 test-guard 的單一測試判讀上,不另開判讀 [出處:〈依據來源〉表 R5 兩列] [因:現成 Kotlin 工具沒有這條;寬版誤報多]
RETIRE-IF:`tq/conditional-assert` 上線後,各消費專案新增告警帳裡它的 `lint-waive` 放行累計至少 20 筆、抽 10 筆有一半以上是誤報(例如區塊外其實有用自寫輔助函式斷言)——改回只提醒並重寫判法;或至少兩個消費專案接上之後連續 12 週零命中——評估拿掉。R1、R4 是寫法規範:消費專案的代碼審連續兩季沒有任何一席引用這兩條(審查報告 grep「撞到幾次」「歸不了類」)——評估從審查題拿掉、只留在標準裡。

## 用詞

- **覆蓋統計**(R1):隨機產生輸入的測試(屬性測試、操作序列對拍)在跑的時候,每產生一筆就記下它屬於哪幾種「情況」(例:有重送、有沖正、金額與狀態都不同);跑完斷言每一種情況至少撞到門檻次數。
- **門檻**(R1):每種情況在一次測試裡至少撞到 20 次(絕對次數,不跟著總次數比例調)。理由:報告實測的壞分佈是 0 次與 1 次,要抓的是「沒撞到」或「巧合撞到一兩次」;20 次在範本每條 2000 次裡是 1%,不會逼產生器扭曲。範本實際的期望次數先量過(〈範圍〉第 6 項),每一種都要遠高於門檻,正確的產生器才不會偶發紅;真的稀有的情況就把產生器調偏,不降門檻。
- **C01 的情況**(T4 操作序列,一筆序列算一次、可同時屬於多種):有重送交易(同一個交易 Id 的送出出現兩次以上)、有沖正、有重送沖正(同一個沖正編號出現兩次以上)。用 Python 照產生器規則模擬 20 萬筆,換算成 2000 筆的期望次數約是 1546、1547、712。
- **C02 的情況**(T4 對帳輸入,一份輸入算一次、可同時屬於多種):有我有他無、有他有我無、有只差金額、有只差狀態、有金額與狀態都不同、有差額剛好等於容差、有兩邊完全一樣的鍵。同法模擬,換算成 2000 筆約 1000 到 1435 次。
- **回應歸類**(R4):並行測試對每一筆回應判一次:是成功、還是預期中的拒絕(例:庫存不足回 409 且錯誤碼對);兩者都不是的(伺服器錯誤、逾時、非預期例外、錯誤碼不對)算「歸不了類」。斷言三個數:成功筆數、拒絕筆數、歸不了類 = 0;再斷言最終狀態。
- **斷言起點**(R5):`_tg_statement_spans` 切出的每一筆斷言敘述在 `mbody`(剝過字串與註解的本體,位置同原文)裡的起點;中綴斷言(`x shouldBe y`)那筆的起迄是整行,起點改取那一行第一個 `should[A-Z]…` 字樣的位置(同一行兩個中綴斷言切成兩筆相同的起迄,起點都取第一個,不影響判定)。
- **明確失敗**(R5):斷言敘述的文字以 `fail(`(前面可帶 `Assert.`、`Assertions.`、`org.junit.Assert.`)或 `throw AssertionError` 開頭的。`if (x != 預期) fail("…")`、`r?.let { fail("應該是空的") }`、`result.onFailure { fail(it.message) }` 這類寫法,條件本身就是檢查——條件成立時測試紅、不成立時就是驗過了——所以**明確失敗不管落在哪裡都算無條件斷言**。
- **函式鍵、身分**:沿用 [[Systems/test-guard]] 既有的叫法:函式鍵是「類別路徑.函式名」(`_tg_functions` 產的鍵),身分是 `_tg_cand` 拿來算放行指紋的那串字;同身分的候選放行一次就不再列。
- **新增告警閘**:推送前比「這次新增了哪些告警」的那道閘,test-guard 的候選走這道([[Projects/新增告警閘_計劃]])。**紅燈版**:規格閘判紅那一刻存下的新測試內容,推送時當那支測試的改動前版本([[Systems/規格閘]])。
- **條件區塊**(R5),在 `mbody` 裡找,括號一律用 `_rg_bracket_map` 配對:
  1. **if 鏈**:每個 `if (`(前一個非空白字詞不是 `else`)開一條鏈。條件的右括號之後,跳過空白(可跨行)的第一個字是 `{` 就是大括號分支,到配對的 `}`;否則是單句分支,從那個字開始往後掃,括號整組跳過,遇到換行、`;` 或獨立的字 `else` 就停,最多掃 `_TG_MAX_STMT_CHARS`(2000)字。分支之後跳過空白(可跨行),是 `else` 加 `if (` 就接成同一條鏈的下一個分支;是 `else` 加其他就是最後的 else 分支(同樣分大括號與單句)。**一條鏈有最後的 else、而且每個分支裡都有斷言起點**時,這條鏈的分支不算條件區塊(每條路都有斷言);其他鏈的每個分支都算條件區塊。
  2. **回呼區塊**:`?.let`、`?.also`、`?.run`、`?.apply` 後接 `{`,`.onSuccess`、`.onFailure`、`.collect`、`.collectLatest`、`.collectIndexed` 後接 `{`,大括號到配對的 `}`;Java 的 `.ifPresent(` 到配對的 `)`。`.onSuccess {…}` 的右大括號之後(跳過空白)緊接 `.onFailure {…}`(或反過來),兩段都有斷言起點時,這一對不算條件區塊。
  - 不算條件區塊:`when` 分支、`for`/`while`/`forEach`/`repeat` 迴圈、`try`/`catch`、`let`/`also` 前面沒有 `?.` 的、`runTest`/`runBlocking`/`assertThrows` 這類包裝。
- **無條件斷言**(R5):起點不落在任何條件區塊裡的斷言敘述,加上所有明確失敗。`x?.let { 斷言 } ?: fail("…")` 的 `fail` 在區塊外,本來就算無條件。

| 寫法 | 規則 | 判法 |
|---|---|---|
| 斷言全在條件或回呼裡 | `tq/conditional-assert` | 只看新寫或本體有變的測試(同既有單一測試判讀)。這支測試至少有一筆斷言起點,而且**每一筆**都落在至少一個條件區塊裡 → 列一筆;身分 `函式鍵 + \x00 + conditional`,行號是測試開頭那行。沒有任何斷言的交給 `tq/no-assertion`,這條不列 |

`_TG_WHY` 這條:說明「斷言全部寫在條件或回呼裡(if、?.let、onSuccess/onFailure、collect 這類區塊),條件不成立或回呼沒被叫到時一個斷言都不跑,測試照樣綠」;修法「區塊外先無條件斷言前提成立(例如 assertNotNull、斷言 result.isSuccess、斷言收到的筆數),或改成 if/else 兩邊都斷言(else 寫 fail(…));真的是刻意的就用 lint-waive 附理由放行」。

## 範圍

1. **R5 規則**:`scripts/lumos` 的 test-guard 單一測試判讀加 `tq/conditional-assert`(判法照〈用詞〉):新增判讀函式、`_tg_fn_findings` 呼叫它、規則 id 收進 `_TG_SINGLE_VERSION_RULES`(紅燈版鏈呼叫 `_tg_fn_cands` 時本來就帶 `single=False` 不算單一版本規則,這個常數是第二道過濾;照既有六條的做法同步)、`_TG_WHY` 補說明與修法、`_TG_LIMITS` 的「抓不到」改寫(下面第 3 項);`lumos test-guard` 指令說明列規則的兩處(指令簡介表與子指令說明)同步。經 `_tg_cand` 產候選,所以自動接上新增告警閘與 `lint-waive`(規格閘檢查綁定測試敷衍寫法的那一道還沒做,見 [[Projects/綁定測試敷衍寫法檢查_計劃]];做好時會一起認得這條)。[[Systems/test-guard]]
2. **型錄**:Kotlin 型錄〈TEST 測試〉補 TEST-43「斷言只寫在條件或回呼裡」,通電批次寫「告警帶寫法=推送前 test-guard(`tq/conditional-assert`)」;〈統計〉的數字照改;`t_tq_catalog_rows_wired` 寫死的列表(TEST-27、39–42)補 TEST-43。[[Systems/kotlin規則包]]
3. **測試品質標準**(`skills/lumos-project-notes/commands/test-quality-standard.md`):
   - 〈Android 本機單元測試的驗收標準〉底下「屬性測試」那一條加 R1:覆蓋統計與門檻,Kotest 寫法(`collect` 加 `withCoverageCounts`,實驗性 API、要 `@OptIn(ExperimentalKotest::class)`、本身是 suspend、只讀沒帶標籤的 `collect(值)`);同一條末尾一句指路「C# 的同一件事寫在 C# 範本 T4」。
   - 〈推送前的防竄改檢查〉的「抓什麼」加 `tq/conditional-assert`;「抓不到」跟 `_TG_LIMITS` 逐字同步(原「包一個永假的 if」改成只剩區塊外還有別的斷言的情形,加上這條的邊界);「抓不到」之後另起一個項目寫 C# 那一句(〈範圍〉第 8 項),不放進「抓不到」裡(那一段要跟 `_TG_LIMITS` 逐字相同)。
   - `commands/03-寫回圖譜.md`〈實作測試品質〉列敷衍寫法那句從四種改五種。
4. **專案筆記參考文件**(`skills/lumos-project-notes/reference.md`)〈併發測試怎麼寫才咬得住〉加 R4 那一句(回應歸類、歸不了類斷言為 0,附 92% 回 500 仍綠的例子)。
5. **代碼審查題**(`skills/lumos-design-loop/templates.md` §3 代碼審派工詞,第 1 點「測試」那一項)加兩問:並行測試有沒有把每筆回應歸類、斷言歸不了類的為 0?隨機產生輸入的測試有沒有附每種情況撞到幾次、低於門檻會紅?(放在「測試」那一項,不放「冪等與併發」:工具鏈本 repo 派工時會換掉冪等與併發那一項的文字。)
6. **C# 範本**(`skills/csharp-idioms/test-templates.md`):
   - T4 加兩條覆蓋統計 `C01_操作序列撞到每種情況`、`C02_對帳輸入撞到每種差異`(情況照〈用詞〉;門檻常數 `MinHits = 20`,自己計數、不到門檻的列成字串清單用 `Assert.Equal(空清單, 不足清單)` 斷言,紅了印出哪一類幾次;一樣 `iter: Iter, threads: 1`):〈八條性質〉表格之後新增一小節〈兩條覆蓋統計〉列兩條的情況與門檻(〈八條性質〉標題不改,形狀檢查拿它切〈對帳十題〉的範圍);〈使用前提〉「每條性質都設 `threads: 1`」改成含覆蓋統計;〈怎麼證明它有用〉補一段「把產生器改成不產沖正,C01 要紅」。
   - 連帶改的既有測試:`t_csharp_t4_recon_shape` 的 Sample 個數 8 改 10、名稱清單加兩條、加「拿掉 MinHits」「拿掉 C01」兩個改壞;`t_csharp_t4_recon_dotnet` 的過數 8 改 10,加一個「產生器不產沖正」的變體(把範本那一句換字後建置)。
   - 新增 T5「並行請求的回應歸類」:同步起跑(`Barrier` 或 `TaskCompletionSource`)送 N 個請求、每筆歸類、斷言成功數、拒絕數、歸不了類 = 0 與最終狀態;附「拿掉鎖」「拒絕改回 500」兩種壞法各自翻紅。[[Systems/csharp規則包]]
7. **Kotlin 範本**(`skills/kotlin-idioms/test-templates.md`)T4〈HTTP 邊界〉加一小節〈並行請求每筆回應都要歸類〉:講明 `concurrent_401s_refresh_once` 已是單一類別的歸類寫法(例外與逾時記成 -1、斷言 5 筆全是 200),再給多類別的寫法(成功、預期拒絕、歸不了類三個數),寫法在純 JVM Gradle 實驗專案實跑過。[[Systems/kotlin規則包]]
8. **C# 版 R5 不做,寫明**:測試品質標準與 [[Systems/test-guard]] 各寫一句「C# 測試的斷言全在條件裡這條,要等 C# 測試防竄改(切函式與斷言判讀,[[Projects/CSharp測試比對_計劃]])做好才接」。

## 不做

- C# 的 `tq/conditional-assert`(要等 C# 測試防竄改,實驗報告 R6)。
- 實驗報告的 R2、R3、R6–R9(主人說先做 3 條)。
- `when` 分支、迴圈(`for`/`forEach`/`repeat` 空集合時一樣一個斷言都不跑)、提早 `return` 這三種「也可能一個斷言都沒跑」的形狀:各自的合法用法多,這次不判,寫進抓不到。
- 把覆蓋統計做成機器檢查(掃測試有沒有呼叫 `withCoverageCounts`):判不出哪支測試是隨機測試、門檻夠不夠,只寫進標準、範本與審查題。
- 寫共用的 C# 計數輔助類別:兩條覆蓋統計各自十來行,範本原樣貼就能用。

## 實務隱患

- 誤報:`if (x != null) { 斷言 }` 前面已經用自寫輔助函式(`expectOk(x)`)斷言前提,自寫輔助不被認成斷言,會列——跟 `tq/no-assertion` 同一個限制,逐支 `lint-waive` 放行;寫進天花板。
- 誤報:onSuccess 與 onFailure 不在同一條鏈上(分兩句寫)、兩邊都是一般斷言時不認成一對,會列;其中一邊是 `fail(…)` 的照〈用詞〉明確失敗不列。
- 漏報(刻意):明確失敗一律算無條件,`if (r != null) { fail("x") }` 這種只是擺著的失敗也會讓整支不列;換到的是 `if (x != 預期) fail(…)` 這類慣用寫法不誤報。
- 效能:每個 `if` 的單句分支最多掃 2000 字,一行塞很多 `if` 時是「if 個數 × 2000」;判讀前先看本體有沒有斷言與 `if`/回呼字樣,都沒有就不判;大輸入條款(S5)量耗時。
- 判讀共用 test-guard 的文字切法(剝字串與註解、括號配對),不是解析器;字串裡的 `if (` 已被剝掉,不會誤認。
- C# 範本的覆蓋統計是隨機的:每類期望次數要遠大於門檻(實跑量過再定),不然正確的產生器也會偶發紅。
- 已排除:金流:範本裡的帳本與庫存是記憶體假實作,不碰真金流。
- 已排除:對外送出:不寄信、不呼叫外部服務;Kotest 與 CsCheck 只在本機實驗專案裡跑。
- 已排除:不可逆:不改存檔格式,新增告警帳只多一種規則 id,還原提交即可。
- 守衛面:這份就是在改推送前的守衛(test-guard 多一條會擋推送的規則),照風險高走設計審與代碼審。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| R1 Kotest 覆蓋門檻 | 官方文件〈Statistics〉的 `collect` 與 `withCoverageCounts`/`withCoveragePercentages`;原始碼標 `@ExperimentalKotest`、是 suspend、只讀 `statistics()[null]`(沒帶標籤的那組);5.4.0 起就有 | https://kotest.io/docs/proptest/property-test-statistics.html 、https://github.com/kotest/kotest/blob/v5.9.1/kotest-property/src/commonMain/kotlin/io/kotest/property/statistics/coverage.kt |
| R1 CsCheck 只印不擋 | 4.9.1 套件內附 XML 文件:分類版 `Sample(gen, classify, writeLine, …)` 印次數、百分比與四分位表,不判門檻 | 本機 NuGet 快取 `cscheck/4.9.1/lib/net8.0/CsCheck.xml`;https://github.com/AnthonyLloyd/CsCheck |
| R1 覆蓋要求的前例 | QuickCheck `cover` 加 `checkCoverage`:標籤比例沒達到要求就判屬性失敗 | https://hackage.haskell.org/package/QuickCheck/docs/Test-QuickCheck.html 、Hughes〈statistical properties〉講稿 https://wiki.portal.chalmers.se/cse/uploads/FP/hughes_statistical_properties.pdf |
| R1 門檻數字 | 實驗報告第 1 節實測(壞分佈 0 次與 1 次;調整後 2 萬輪 76 與 111 次);1% 與 20 次是這份定的經驗值 | 實測 2026-12-20:參考模型對拍實驗報告第 1 節,第一版 2000 輪「付款時券已被佔」0 次、調整後 2 萬輪 76 次 |
| R4 每筆歸類 | Jepsen 歷史紀錄每個操作標 ok、fail、info 三種之一,檢查器依此判讀 | https://cljdoc.org/d/io.jepsen/history |
| R4 只看最終狀態會漏 | 文章例子 200 筆裡 92% 回 500 仍綠;實驗報告第 6 節 | 實測 2026-12-20:參考模型對拍實驗報告第 6 節引文章例子;lumos 參考文件現行寫法見 `skills/lumos-project-notes/reference.md`〈併發測試怎麼寫才咬得住〉 |
| R5 條件式測試邏輯壞味道 | 測試壞味道型錄〈Conditional Test Logic〉;tsDetect 列為 19 種之一;PyNose 論文指出「出現控制敘述就報」誤報多 | https://github.com/easy-software-ufal/catalog-test-smells 、https://testsmells.github.io 、https://arxiv.org/pdf/2108.04639 |
| R5 探針 | 實驗報告第 5 節:`if` 包斷言、`onFailure` 裡斷言兩支 Kotlin 探針 `lumos test-guard` 都沒列 | 實測 2026-12-20:參考模型對拍實驗報告第 5 節,臨時小專案放 5 支 Kotlin 壞測試實跑 test-guard |

## 驗收條款

- [S1] 當新寫的 Kotlin 測試的斷言只寫在 `if (r != null) { … }`、單句 `if (ok) assertEquals(1, n)`、`if (a) { … } else if (b) { … }`(沒有最後的 else)、`r?.let { … }`、`r?.also { … }`、`result.onSuccess { … }`、`result.onFailure { … }`、`flow.collect { … }`、`flow.collectLatest { … }` 裡,或 Java 測試只在 `if (x != null) { … }`、`opt.ifPresent(v -> …)` 裡,test-guard 應列 `tq/conditional-assert` [test:t_tq_guard_conditional_assert] [scope:1]
- [S2] 當測試在區塊外另有一筆無條件斷言(`assertNotNull(r)` 在 `r?.let { … }` 前、`r?.let { … } ?: fail("x")`、`assertEquals(1, n)` 在 `if` 後)、`if/else` 兩邊都有斷言、`if/else if/else` 每個分支都有斷言、同一條鏈 `.onSuccess { 斷言 }.onFailure { 斷言 }`、`if (x != 3) fail("x")`、`result.onFailure { fail(it.message) }`、斷言寫在 `forEach { … }`、`when (x) { … }`、`try { … }`、`runTest { … }`、`r.let { … }`(沒有 `?.`)裡,或整支沒有斷言,應不列 `tq/conditional-assert` [test:t_tq_guard_conditional_assert] [scope:1]
- [S3] 當推送只改到別的檔、沒碰到某支早就存在的「斷言全在 if 裡」測試,應不列它;新寫的那支被列時,擋下訊息應帶 `_TG_WHY` 的說明與修法,`lint-waive` 放行後不再列 [test:t_tq_guard_conditional_assert_gate] [scope:1]
- [S4] 當新測試的紅燈版就是「斷言全在 if 裡」、推送版沒改那一段,紅燈版鏈應不把這條算成被改弱(規則 id 在 `_TG_SINGLE_VERSION_RULES` 裡) [test:t_tq_guard_conditional_assert_gate] [scope:1]
- [S5] 當測試本體有 2 萬個 `if (a) { assertEquals(1, n) }`、或一行塞 2000 個 `if(a) `(約 1.2 萬字,不超過單行 2 萬字上限)後面接一筆斷言、或 400 層巢狀 `if (a) {`,這條規則的耗時應不超過同一輸入上 `_tg_functions` 耗時的 3 倍(另有 0.5 秒下限),不丟例外 [test:t_tq_guard_conditional_assert_large_input] [scope:1]
- [S6] 當 `_TG_LIMITS` 與測試品質標準的「抓不到」那句改寫後,兩邊應逐字一致;標準應另有一個項目寫明 C# 版這條要等 C# 測試防竄改 [test:t_tq_guard_cli_contract] [scope:3,8]
- [S7] 當 Kotlin 型錄補上 TEST-43,通電批次應指到 `tq/conditional-assert`、規則包 `check.py` 全過、型錄統計測試仍綠 [test:t_tq_catalog_rows_wired] [scope:2]
- [S8] 當 C# 範本 T4 少了 `C01_`/`C02_` 任一條、`MinHits` 常數不見、或 Sample 呼叫數不是 10、不是每個都帶 `threads: 1`,範本形狀檢查應各自點名 [test:t_csharp_t4_recon_shape] [scope:6]
- [S9] 當 T4 原樣接上夾具實跑(設 `LUMOS_RECON_DOTNET=1`),正確版十條全過、既有十二種埋錯紅的性質跟原預期值表一樣;把產生器改成不產沖正時,紅的應恰好是 `C01_` [test:t_csharp_t4_recon_dotnet] [scope:6]
- [S10] 當 C# 範本 T5 實跑(設 `LUMOS_T5_DOTNET=1`),歸類測試應在正確版綠、在「拿掉鎖」與「拒絕改回 500」兩種壞法各自紅,只斷言最終狀態的對照測試應在「拒絕改回 500」照樣綠 [test:t_csharp_t5_concurrency_dotnet] [scope:6]
- [S11] 當 T5 少了歸不了類斷言為 0 那一句、少了同步起跑、或用 `Assert.True`/`Assert.False`/`Assert.All`,範本形狀檢查應點名 [test:t_csharp_t5_concurrency_shape] [scope:6]
- [S12] 當測試品質標準〈屬性測試〉沒寫門檻或沒寫 `withCoverageCounts`、參考文件〈併發測試怎麼寫才咬得住〉沒寫歸不了類為 0、代碼審派工詞「測試」那一項少了兩問之一、Kotlin 範本 T4 沒有〈並行請求每筆回應都要歸類〉小節、`03-寫回圖譜.md` 那句不是五種、[[Systems/test-guard]] 沒有 C# 版要等 C# 測試防竄改那一句,文件檢查應各自點名 [test:t_test_signal_docs_wired] [scope:3,4,5,7]
- [S13] 當標準與 Kotlin 範本裡的 Kotest 覆蓋寫法、Kotlin 多類別歸類寫法照抄進純 JVM Gradle 實驗專案,它們應編譯得過;覆蓋寫法應在某一類 0 次時紅、正確分佈綠;歸類寫法應在「拒絕改回例外」時紅 [manual:照 Kotlin 範本〈實驗專案骨架〉組專案實跑,結果寫進驗證紀錄] [scope:3,7]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `val r = sut.find(1)` 換行 `if (r != null) {` 換行 `assertEquals("a", r.name)` 換行 `}` | 列 `tq/conditional-assert` | 〈用詞〉if 鏈沒有 else |
| S1 | `if (ok) assertEquals(1, n)` 單獨一行 | 列 | 〈用詞〉單句分支到換行 |
| S1 | `if (ok)` 換行 `    assertEquals(1, n)` | 列 | 〈用詞〉分支開頭可跨行 |
| S1 | `if (a) { assertEquals(1, n) } else if (b) { assertEquals(2, n) }` | 列 | 〈用詞〉沒有最後的 else |
| S1 | `r?.let { assertEquals(1, it) }` | 列 | 〈用詞〉回呼區塊 |
| S1 | `result.onFailure { assertTrue(it is IOException) }` | 列 | 〈用詞〉回呼區塊 |
| S1 | `flow.collect { assertEquals(1, it) }` | 列 | 〈用詞〉回呼區塊 |
| S1 | `if (ok) r shouldBe 1` | 列 | 〈用詞〉中綴起點取 should 字樣 |
| S1 | Java `opt.ifPresent(v -> assertEquals(1, v));` | 列 | 〈用詞〉Java ifPresent |
| S1 | `if (a) { assertEquals(1, n) } else { println("skip") }` | 列 | 〈用詞〉else 分支沒有斷言 |
| S2 | `assertNotNull(r)` 換行 `r?.let { assertEquals(1, it.v) }` | 不列 | 〈用詞〉區塊外有無條件斷言 |
| S2 | `r?.let { assertEquals(1, it) } ?: fail("null")` | 不列 | 〈用詞〉fail 在區塊外 |
| S2 | `if (a) { assertEquals(1, n) } else { fail("x") }` | 不列 | 〈用詞〉有最後 else、每個分支都有斷言 |
| S2 | `if (a) assertEquals(1, n) else assertEquals(2, n)` 一行 | 不列 | 〈用詞〉單句分支遇 else 停 |
| S2 | `if (a) {…斷言…} else if (b) {…斷言…} else {…斷言…}` | 不列 | 〈用詞〉整條鏈每個分支都有斷言 |
| S2 | `result.onSuccess { assertEquals(1, it) }.onFailure { assertTrue(it is IOException) }` | 不列 | 〈用詞〉成對 |
| S2 | `if (n != 3) fail("n=$n")` | 不列 | 〈用詞〉明確失敗算無條件 |
| S2 | `result.onFailure { fail(it.message) }` | 不列 | 〈用詞〉明確失敗算無條件 |
| S2 | `list.forEach { assertEquals(1, it) }` | 不列 | 〈用詞〉迴圈不算 |
| S2 | `when (r) { is Ok -> assertEquals(1, r.v) else -> fail("x") }` | 不列 | 〈用詞〉when 不算 |
| S2 | `r.let { assertEquals(1, it) }` | 不列 | 〈用詞〉沒有 ?. |
| S2 | `val s = "if (x) { }"` 換行 `assertEquals(1, n)` | 不列 | 字串已剝 |
| S2 | 只有 `sut.run()`、沒有斷言 | 不列這條(列 `tq/no-assertion`) | 〈用詞〉判法 |
| S3 | 推送只改 `README.md`,`T.kt` 早就有斷言全在 if 裡的測試 | 不列 | 只判新寫或改過的 |
| S4 | 規格閘紅燈版與推送版都是 `if (r != null) { assertEquals(1, r.v) }` | 不列 `tq/redbase-weakened`;`tq/conditional-assert` 由分岔點比對照列 | 〈範圍〉第 1 項 `_TG_SINGLE_VERSION_RULES` |
| S6 | `_TG_LIMITS` 改一個字、標準不改 | `t_tq_guard_cli_contract` 紅 | 〈範圍〉第 3 項逐字同步 |
| S6 | 標準拿掉「C# 版要等 C# 測試防竄改」那句 | 紅 | 〈範圍〉第 8 項 |
| S7 | 型錄 TEST-43 通電批次寫成 `tq/conditional`(不存在的 id) | `check.py` 報不存在的規則 id | 〈範圍〉第 2 項 |
| S11 | T5 拿掉 `Assert.Equal(0, unexplained` 那一句 | 形狀檢查點名歸不了類 | 〈範圍〉第 6 項 |
| S11 | T5 的成功數斷言改成 `Assert.True(ok == 3)` | 形狀檢查點名 Assert.True | 〈範圍〉第 6 項 |
| S13 | Kotest 覆蓋寫法、產生器永遠不產「重送」 | `withCoverageCounts` 失敗訊息「Required coverage of 20 for [重送] but was [0]」 | Kotest 原始碼 coverage.kt 的訊息格式 |
| S13 | Kotlin 歸類寫法、假服務把拒絕改成丟例外 | 歸不了類那個數不是 0,斷言紅 | 〈用詞〉回應歸類 |
| S5 | 2 萬個 `if (a) { assertEquals(1, n) }` | 列、耗時 ≤ 3×`_tg_functions`(下限 0.5 秒) | 〈實務隱患〉效能 |
| S5 | 一行 2000 個 `if(a) ` 接 `assertEquals(1, n)` | 不丟例外、耗時同上 | 〈用詞〉單句分支最多掃 2000 字 |
| S8 | 拿掉 `C01_操作序列撞到每種情況` | 形狀檢查點名 C01_ | 〈範圍〉第 6 項 |
| S9 | 產生器 `rev[k] && posted.Contains(tx.Id)` 改成 `false && …` | 紅的恰好是 `C01_` | 〈範圍〉第 6 項 |
| S9 | 正確版 | 十條全過 | 〈範圍〉第 6 項 |
| S10 | 拿掉鎖 | 歸類測試紅(成功數超過庫存) | 〈範圍〉第 6 項 |
| S10 | 拒絕改回 500 | 歸類測試紅(歸不了類 > 0);只斷言最終狀態的對照測試綠 | 文章 92% 回 500 例 |
| S12 | 參考文件拿掉「歸不了類」那句 | 文件檢查點名參考文件 | 〈範圍〉第 4 項 |

## 回退

還原這次提交即可:test-guard 少一條規則、型錄少一列、文件與範本回到原文。已寫進新增告警帳的 `tq/conditional-assert` 放行紀錄留著,還原後指到不存在的規則,無害。沒有資料要救。

## 天花板

1. 抓的是形狀:區塊外只要有一筆無條件斷言就不列,就算那筆只驗了不相干的前提。
2. 自寫斷言輔助函式不被認成斷言(跟 `tq/no-assertion` 同),區塊外只用輔助函式驗前提的測試會被列,要逐支放行。
3. `when` 分支、迴圈、提早 `return` 不判(〈不做〉)。
4. onSuccess/onFailure 只認寫在同一條鏈上、緊接著的一對。
5. 只判 Kotlin/Java;C# 等 C# 測試防竄改。
6. R1、R4 是寫法規範,沒有機器檢查;靠範本、標準與代碼審查題。

## 審計修正紀錄

- 2026-12-20 開案。
- 前掃(2026-12-20,一席):① 6 條、② 4 條、③ 5 條、④ 3 條不實;已修:門檻改成只看絕對次數(原「20 次且 1% 取大」連報告自己的 76/2 萬都過不了)、S5 第二個輸入改到單行上限內(原 3000 個 `if (a)` 超過 2 萬字會被整行抹掉)、`fail()` 一律算無條件(避免 `if (x != 預期) fail()` 誤報)、拿掉「自動接上規格閘綁定測試那一道」(那道還沒做)、`_TG_SINGLE_VERSION_RULES` 改寫成第二道過濾、補 C01/C02 情況清單與要連帶改的既有測試、章節名改成標準檔實際標題、S12 補兩處文件檢查。
