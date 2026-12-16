---
type: project
status: doing
created: 2026-12-16
updated: 2026-12-16
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/guard-kill
  - Systems/test-profile-multiplatform
  - Systems/棧別提問表態閘
  - Systems/規格閘
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/多模組依模組選測試指令_計劃]]"
  - "[[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]]"
  - "[[Issues/多模組專案只能設一條測試指令]]"
  - "[[Verification/Android多模組實驗專案實跑基線]]"
  - "[[Verification/多模組依模組選測試指令實驗專案實跑]]"
---
# 選擇點與人裁依模組換指令_計劃

白話:前半([[Projects/多模組依模組選測試指令_計劃]])讓設定可以寫一張「哪個模組資料夾用哪條測試指令」的表,合約測試閘與一般的殺傷力驗證已經會照表換指令。但「推送前對改到的每一行自動挑一個壞法、看測試守不守得住」的選擇點流程,以及「人決定補一條規格、當場驗一次殺傷力」的人裁,還只會用平台那一條指令,所以表內模組的測試在這兩條路上一律量不到基準。這份計劃讓這兩條路也照表換指令,並把同一張問題單裡跟這批動到的函式有關的幾點一起修掉。這是 [[Projects/Android多模組支援總路線_計劃]] 第一批的後半。

## 名詞

前半計劃〈名詞〉裡的平台、模組、模組指令表、模組平台資料、配方、壞法、基準、治理帳、殺傷力帳本照用,下面只列這份新用到的。

- **引擎**:`cmd_guard_kill`。一般殺傷力驗證、選擇點流程、人裁三者都叫它跑配方;後兩者交給它的是當場組的臨時配方(不是筆記登記的)。
- **組**:引擎把配方依「用哪條指令跑」分成的一批,一組用一條指令。前半之後,筆記登記的配方已經依「平台加模組資料夾」分組;臨時配方還只依平台分。現在每一組各建一棵隔離工作樹;這份改成同一個平台的各組共用一棵(〈做法〉的〈共用工作樹〉)。
- **模組組、無模組組**:綁的測試落在表內模組的那一組叫模組組(用表裡那條指令);其餘叫無模組組(用平台的 `run_cmd`)。沒寫表的專案只有無模組組。
- **組鍵**:工具內部用來分辨組的值,一律是「平台名, 模組資料夾或 None」兩格:無模組組的第二格是 None,模組組的第二格是表的鍵。跟引擎分組字典現在用的鍵是同一種表示。形狀與理由見〈做法〉的〈組鍵〉。
- **測試鍵**:選擇點流程內部記一支守衛測試的「平台名, 測試名」兩格。這份計劃不改它。
- **選擇點流程的四個入口**:`lumos choice-kill`(真的跑壞法)、`lumos choice-points`(只列出挑到的行與壞法)、推送前規格閘的選擇點判定(讀帳決定擋不擋)、`lumos code-loop pass` 的選擇點預判(模擬推送那一道)。只有第一個會跑測試。
- **加速路徑**:選擇點流程為了省時間,在逐支跑之外多做的四件事——合併快篩(把一批壞法合起來跑一次測試,全綠就一次判完)、合批編譯檢查(跑測試前先確認壞法編得過,編不過就換同一行的下一個候選,叫換候選)、逐測試覆蓋(先量每支測試跑到哪些行,只跑碰得到那一行的測試)、感染觀測(壞法存活時多看一次程式狀態有沒有被改變)。四者都要從指令推出 Gradle 的任務形狀,推不出就退回逐支跑。
- **到齊判定**:一行的壞法要等「它的測試分到的每一組」都交回覆蓋資料才往下判;少一組就還沒到齊。
- **斷路器**:合併快篩在某一組連續出錯時,把那一組的快篩關掉、隔一陣子再試探的機制。
- **續跑快取**:量過的單支基準與覆蓋資料存成檔,同一個提交再跑時直接拿來用。
- **人裁的兩條路**:`lumos situation-rule` 對情境段(筆記裡的一段情境題)與對選擇點的一行(`--point`)各一條路,都會叫引擎跑一條臨時配方。
- **空窗期提示**:前半替人裁加的暫時訊息——基準不綠而測試在表內模組時,多講一句「這條路還不會依模組換指令」。這份做完就拿掉。
- **準備物件**:選擇點流程建好、交給引擎的一個物件(`_KillPrep`)。引擎每輪到一組、隔離樹備好之後、在跑這一組的配方之前叫它一次;它在那棵樹裡做合批編譯檢查與逐測試覆蓋,並回頭叫選擇點端的回呼(交回這一組的覆蓋結果、取這一組現在的配方、換候選)。感染觀測另有一個同形的物件(`_InfectPrep`),只在感染觀測那一次引擎呼叫用。
- **抽查**:開了逐測試覆蓋時,被覆蓋判成「沒有條款綁的測試經過這一行」或「只有經過的那幾支要跑」的行裡,挑幾行(`--cov-audit` 給的數)照跑全部守衛測試,對一下覆蓋判得對不對;結果記一筆 cov-audit 事件,判錯就讓這次其餘靠覆蓋省掉的行改照跑。
- **跑不出結果**:選擇點對一個壞法的三種判定之一(另兩種是殺掉、存活),帳上寫 `no_result`:沒有任何一支測試給出可信的殺掉,也不能確定全部存活(基準全部不綠、壞法編不過、逾時、弱證據、引擎回錯誤列、缺結果)。這種行下次一律重跑。人裁訊息裡的「跑不出結果」指引擎回的那一列判定是錯誤(`error`)。
- **基準不綠**:改壞之前先在原碼上跑那支測試,結果不是綠(引擎的判定值 `abort`)。選擇點把這支測試從這個壞法的判定裡拿掉、其餘照判,帳上記在 `aborted`(只記測試名,不帶平台);全部都被拿掉就判跑不出結果。人裁只有一支測試,基準不綠直接拒絕。

## 為什麼

- 前半上線後,有表的專案在合約測試閘是綠的那支測試,到了選擇點流程會量不到基準;選擇點推送前那一道把「基準不綠」當成擋下的原因,所以改到表內模組的行只能逐行放行([[Projects/多模組依模組選測試指令_計劃]]〈不做〉與〈實務隱患〉)。
- 人裁同理:測試在表內模組時基準不綠,現在只多印一句空窗期提示,實際上驗不了。
- 加速路徑把 Gradle 的模組路徑(`:core:money` 這種)當成資料夾路徑去找測試結果檔與覆蓋資料檔;模組另外指定資料夾時找不到([[Projects/Android多模組支援總路線_計劃]] 根因三的前兩處)。表的鍵就是資料夾,有了表可以直接用。
- 有四行回頭條件綁著這份計劃要新增的測試名(見〈筆記與說明同步清單〉)。

PRIOR-ART:查了九個方向。①cargo-mutants 在多套件工作區預設「每個壞法只跑被改檔所在套件的測試」,要整個工作區的測試得明寫開關(https://mutants.rs/workspaces.html)。②PIT 的 Gradle 外掛是每個子專案各自套用、各自一份設定;測試放在別的子專案時要明寫 `mainSourceSets`、`additionalMutableCodePaths`(https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md)。pitest.org 的彙總頁只講各模組的報告怎麼合成一份,沒講測試在別的模組怎麼設(https://pitest.org/aggregating_tests_across_modules);這裡只引它「各模組各跑、結果再合」這一點。③Stryker.NET 預設在測試專案的資料夾執行;一個被測專案對多個測試專案時,才在設定明列那幾個測試專案、改在被測專案的資料夾執行,文件明說一個被測專案可以對多個測試專案(https://stryker-mutator.io/docs/stryker-net/configuration/)。④Google 的做法只對這次改到的行產生壞法、限制每行與每次審查的壞法數(https://arxiv.org/pdf/2102.11378);設計審 r1 世界席讀了全文後回報:它用建置系統的覆蓋分析找出哪些測試目標跑得到那一行,方向跟這裡的逐測試覆蓋相同,不是用模組換指令。⑤Gradle 從根目錄廣播 `--tests` 時沒有那支測試的子專案會失敗;論壇那串中有人提到把測試任務設成「沒有符合的測試也不算失敗」(`setFailOnNoMatchingTests(false)`,串裡沒有人確認這是公認的解法;https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835)。這裡不用那個開關:它會讓打錯的測試名也變成綠;改成只叫測試所在模組的任務。⑥Gradle 官方講了三句:輸入與輸出自上次執行沒變的任務會被略過(https://docs.gradle.org/current/userguide/performance.html);要在別的位置重用先前的產物得開建置快取,而輸入檔預設以絕對路徑辨識(https://docs.gradle.org/current/userguide/build_cache.html);檔案的修改時間與大小都沒變時,沿用上一次算的指紋、偵測不到內容變了(https://docs.gradle.org/current/userguide/incremental_build.html)。「每組新開一棵樹就沒有上一次建置可以沿用,同一棵樹連著用才省得到」是從前兩句推的,官方沒有這一句。第三句講的風險,就是引擎既有的錯開修改時間機制(`_kill_wait_new_second` 寫檔前等到跟上次寫檔、上次測試結束不同秒;`_kill_after_write` 寫後讀回修改時間,沒變就再碰一次,還不行記成弱證據)在擋的事,共用樹之後照用。這是〈共用工作樹〉的依據。⑦StrykerJS 的增量模式被中斷時,會把已完成的部分結果寫進增量檔、下次接著跑(https://stryker-mutator.io/docs/stryker-js/incremental/)。這裡不採,理由見〈不做〉。⑧cargo-mutants 官方支援在原地改壞、測完還原(`--in-place`),並明寫殘留風險:被中斷或當掉時可能還原不了,建議用專門的、可以丟掉的工作目錄(https://mutants.rs/in-place.html)。這裡共用的那棵樹就是可以丟掉的那一種,換組前另驗一次乾淨。⑨Bazel 的遠端快取頁:動作快取是「動作的雜湊對到結果」,一個動作有輸入、輸出名稱、指令列與環境變數(https://bazel.build/remote/caching);「指令列變了就不該沿用舊結果」是從這兩句推的,對應〈選擇點端〉舊帳比對把指令也算進去。反例是 StrykerJS 的增量模式:設計審 r2 世界席回報它的文件明寫不偵測環境與設定的變動(⑦ 那一頁),這裡不照它。借用的形狀:一個模組一份設定、一個模組一次執行、結果再合起來——對應這裡的「一組一條指令,判定在選擇點端合」。不借「只跑被改檔所在模組的測試」:這裡要跑的是計劃條款綁的守衛測試,它可以在別的模組(例如 app 模組的測試守著金額模組的程式),照測試所在的模組換指令才跑得到。查過的詞:Practical Mutation Testing at Scale diff-based test selection build targets;pitest multi-module gradle-pitest-plugin subprojects;cargo-mutants workspace test package;Gradle --tests multi-project No tests found;Stryker monorepo multiple projects per test project;Gradle incremental build new working directory build cache relocatable;mutation testing incremental interrupted partial results。

RETIRE-IF:跟前半同一個條件——殺傷力帳本在所有消費專案連續兩季沒有一列帶 `module` 欄、而且已知消費專案的設定檔沒有一個寫 `module_cmds`,模組指令表整個拿掉時,這份加的組鍵與治理帳的模組欄一起拿掉(臨時配方回到只依平台分)。單看這一半:治理帳連續兩季沒有一筆選擇點事件帶 `modules` 欄,就表示沒有專案在表內模組上跑選擇點,這一半可以先撤、前半留著。

## 需求原話

- [Q1] 使用者 2026-12-11
  > 多模組這件事排進項目裡，大型專案應該都是多模組的架構
- [Q2] 使用者 2026-12-15
  > 無人值守，我授權你全權決定，直到這個議題搞定為止

這兩句只定了方向(多模組要支援)與授權(細節由編排的 AI 決定)。這份計劃的條款與預期值表裡的具體做法、欄位名、訊息字樣、數字都是 AI 補的,沒有一項是使用者逐字說的,所以不寫〈出處舉證〉表;要人確認的地方列在〈實務隱患〉與設計審的處置紀錄。

## 範圍

1. 引擎分組打開:`cmd_guard_kill` 對臨時配方(選擇點、人裁、感染觀測那一次)也照 `_kill_module_group` 分組,不再只對筆記登記的配方分;配方自己帶的 `module` 欄一律丟掉、由引擎填。交給各階段的那包現場資料多帶組鍵與模組資料夾,逐列回呼多帶 `module`(有才帶,取自當前那一組的標記)。同一個平台的各組共用一棵隔離工作樹。[[Systems/guard-kill]]
2. 引擎側的共用狀態改用組鍵:合併快篩、準備物件、合批編譯、覆蓋基準、感染觀測裡所有「以平台名當鍵」的字典與集合照〈狀態逐項去向〉改;測試結果資料夾與覆蓋資料檔的位置,模組組改用表的鍵(資料夾)算;續跑快取檔名模組組多算一格。[[Systems/guard-kill]]
3. 選擇點端:開跑前用跟引擎同一支載入函式、同一個根、同一支分組函式算好每支守衛測試的組鍵(放進守衛資料),`_ChoiceKillRun` 的到齊判定、換候選、抽查、感染觀測資格都改用它;開跑前的三道檢查(指令有沒有 `{method}`、Android 任務對不對、表有沒有錯)改看「每支測試實際會用的那條指令」;覆蓋與合批編譯的開關、時限改照每組自己的指令與旗標;同名測試跨模組與表有錯各自的判法(含不走依覆蓋判存活的捷徑);舊帳怎麼帶(模組與指令都比)。[[Systems/規格閘]]
4. 治理帳與輸出:選擇點每個壞法那筆與 run 那筆,有模組組時多帶模組欄位;既有欄位對無模組組不變;開跑時有模組組就多印一行分組說明;被時限或中斷截斷時點名跨組沒到齊的行、run 那筆記下行數;治理帳統計的一處排除條件跟著補。[[Systems/規格閘]]
5. 人裁:兩條路的事前檢查改看那支測試實際會用的指令;表有錯與同名跨模組在事前就拒絕;拿掉空窗期提示的兩句常數、`_situation_rule_module_gap` 與釘住它們的測試條目。[[Systems/棧別提問表態閘]]
6. 不用改的三處以測試釘住:`lumos choice-points`、推送前規格閘的選擇點判定、`lumos code-loop pass` 的選擇點預判都不讀測試指令,有表與沒表結果相同;平行子程序各自分組、彙總結果與單一程序相同。[[Systems/規格閘]]
7. 問題單([[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]])13 點逐點處置:這批修第 1、6、13 點與第 10 點的選擇點那一側,其餘寫明不修的理由與回頭條件(〈問題單 13 點處置〉)。[[Systems/test-profile-multiplatform]]
8. 筆記與說明:見〈筆記與說明同步清單〉(含四行回頭條件各自怎麼收)。
9. 實跑:在實驗專案的副本上,寫好模組指令表,實跑選擇點與人裁各一次,結果寫成驗證紀錄。

## 做法

### 組鍵(範圍 1)

- 形狀:一律兩格 `(平台名, 模組資料夾或 None)`,跟引擎分組字典現在用的鍵(前半已定)是同一種表示。無模組組的第二格是 None;模組組的第二格是表裡正規化後的鍵。全檔不再有第二種寫法(設計審 r1 之前的稿子是「無模組組用字串、模組組用 tuple」,已換掉)。
- 為什麼不會撞:平台名與資料夾分開放、不接成一個字串,所以不管兩者裡有什麼字元(冒號、斜線、空白)都分得開;兩個不同的組至少有一格不同。
- 同名多模組的哨兵(`_KILL_SAME_NAME`)不會進組鍵:引擎的分組字典裡,同名那一組的第二格是這個哨兵,但那一組只記錯誤列、不建樹、不建現場資料(前半既有行為),所以沒有任何一份現場資料的 `gkey` 第二格是哨兵。選擇點端對同名的測試不組配方(〈選擇點端〉),人裁在事前拒絕(〈人裁〉)。下面兩支小函式因此不用處理哨兵。
- 兩支小函式(新增,放在 `_kill_module_group` 旁邊)。原稿另外兩支不做:造鍵直接寫兩格,取平台名直接取第一格。
  - `_kill_gkey_sort(gkey)`:排序用,回 `(gkey[0], gkey[1] or "")`。None 不能跟字串比大小,所以凡是對組鍵排序的地方一律帶它當 `key=`。表的鍵不會是空字串(前半載入時就擋掉),所以同一個平台的無模組組一定排在它的模組組前面;全部是無模組組時,排出來的順序跟現在對平台名排序相同。
  - `_kill_gkey_label(gkey)`:印給人看用。第二格是 None 回平台名本身(呼叫端原本怎麼消毒照舊,印出來跟現在逐字相同),否則回 `平台 <平台名> 模組 <資料夾>`——跟前半既有訊息的字樣相同(合約測試閘與規格閘點名模組的那幾句就是「平台 X 模組 Y」),兩格各過 `_module_cmds_show`(截短消毒)。不用括號形式(專案裡沒有先例;設計審 r2 架構對齊席 F5)。
- 沒寫表的專案為什麼一個位元都不變(逐項,S6 釘住):
  - 分組:`_kill_module_group` 對沒有表的平台直接回「沒有模組」、不讀任何檔(前半既有行為),所以每個組鍵的第二格都是 None,一個平台一組,跟現在一樣。
  - 寫出去的東西:治理帳、終端、`--json`、交回呼叫端的結果裡,平台欄與「以平台名為鍵的物件」一律從組鍵的第一格取(字串),不把兩格的鍵寫出去;模組欄位有才寫(〈治理帳〉)。
  - 續跑快取檔名:雜湊的輸入在第二格是 None 時跟現在逐字相同(〈狀態逐項去向〉續跑快取那一列)。
  - 順序:引擎走訪組的順序不改(配方第一次出現的順序);對組鍵排序的地方在第二格全是 None 時跟現在對平台名排序相同。
  - 工作樹:一個平台只有一組時,樹在那一組跑完就收,開樹與收樹的時機跟現在一樣,同一時間只開著一棵(〈共用工作樹〉)。
- 引擎分組:`cmd_guard_kill` 裡決定「要不要依模組分」的條件(現在是「沒有給臨時配方而且沒有來源標記」)拿掉,一律叫 `_kill_module_group`;「表有錯就整組記錯誤列」那個分支原本也掛在同一個條件上,一併變成一律判。分組前先把每條配方的 `module` 鍵丟掉(臨時配方是呼叫端組的字典,不信任它自帶的值);結果列的 `module` 照前半的寫法由引擎依分組結果蓋上。
- 交給各階段的那包現場資料(`cmd_guard_kill` 每組建的那個 SimpleNamespace)多兩格:`gkey`(這一組的組鍵,`(平台名, 模組資料夾或 None)`)與 `module`(模組資料夾或 None)。既有的 `plat` 不動,照舊拿來填結果列的平台欄、查平台資料;它的指令、平台資料前半已經換成模組平台資料那一份。
- 逐列回呼(`_KillHooks.flush` 組給 `on_row` 的那個字典):交列的當下,結果列還沒有 `module`(引擎要等整個走訪跑完才依各組的標記蓋上)。所以這一鍵從當前那一組的標記取(`marks` 的最後一項的 `module`),不是從結果列取;標記的 `module` 不是 None 才帶這一鍵,是 None 就不帶(字典的鍵跟現在相同)。引擎現在的順序是「先交出上一組的列、再替下一組加標記」,所以交列時最後一項標記就是這些列所屬的那一組;實作時不要動這個順序(S1 的預期值釘住)。
- 交回呼叫端的結果(`result_out["rows"]`,`cmd_guard_kill` 結尾逐欄組的那一段;人裁與 `kill-add --try` 讀的是它):這裡結果列已經蓋過 `module`,有就多帶 `module` 一鍵,沒有就不帶。人裁的 `killing_module` 只從這裡取(見〈人裁〉)。
- 同名測試落在多個模組、或表有錯:引擎的處理不變(前半已定:各記錯誤列、不建樹、說明以 `_MODULE_CMDS_TAG` 開頭)。臨時配方現在也會走到這兩個分支。
- 感染觀測另外叫引擎的那一次(`_ChoiceKillRun._infect_guard`)同樣會分組;它要的觀測資料(`_InfectPrep.req`)改以組鍵為鍵(見下表)。
- 既有測試要翻的見〈既有測試要翻的清單〉。

### 共用工作樹(範圍 1)

- 現況:引擎每一組各開一棵隔離工作樹(`_isolated_worktree`),跑完就拆。新樹沒有任何建置產物,所以每一組第一次跑測試都是從頭建置。組一多,時間幾乎都花在這上面(數字見〈成本〉)。
- 改成:同一次引擎呼叫裡,同一個平台、同一個起點提交的各組依序共用一棵樹,只換指令。平台之間不共用(各平台照舊各一棵)。
- 讀程式確認做得到的三件事:
  - 樹會回到起點:每條配方套完壞法都用 `git checkout` 還原那支檔(`_kill_revert`);還原失敗時那一組剩下的配方作廢。合批編譯是直接把原文寫回去。所以一組正常跑完時,樹裡有版控的檔跟起點提交相同,多出來的只有建置產物(沒有版控)。
  - 基準不會被別組頂替:基準的快取(`baselines`)以展開後的完整指令為鍵。照舊每組新開一本,不跨組。
  - 「還原後修改時間沒錯開」的紀錄(`mstate`)講的是樹裡的檔,要跟著樹走:同一棵樹的各組共用一本,換樹才新開。
- 寫法:
  - 走訪組之前,先照走訪順序算出每個平台「最後一個組」是哪一個(走訪順序本身不改)。
  - 輪到一組、要用樹時:這個平台已有開著的樹、樹的起點提交等於這一組取到的 `ghead`、而且樹是乾淨的,就沿用;否則把舊樹收掉、照現在的寫法開一棵新的。
  - 乾淨的判法重用既有的 `_dirty_non_bookkeeping(樹路徑)`(預設不算沒被追蹤的檔;設計審 r2 架構對齊席 F1,前一版自己寫了一套 `git status`):回空清單才算乾淨;回非空清單、或回 None(git 跑不起來或超過它既有的時間上限)都當不乾淨、另開新樹。它在樹裡的行為(讀過程式):樹是一棵完整的 git 工作樹,它拿到的路徑相對於樹的最上層,跟簿記清單的寫法對得上;所以樹裡的簿記檔(治理帳、用量帳、留痕資料夾等)若被測試改了,會被扣掉、仍算乾淨。這不算問題:這些檔不是建置與測試的輸入(不是原始碼、不是建置檔),留在樹裡不會改變後一組的編譯或測試結果;樹跑完就丟,不會回寫到工作目錄。真有測試去讀樹裡的治理帳,那跟〈實務隱患〉講的「沒有版控、又會影響測試結果的殘留」是同一類,由 S11 的對照涵蓋。知識庫放在 repo 子資料夾的佈局,簿記路徑對不上清單,簿記檔被改就當不乾淨、另開新樹——只多付一次建置,不會判錯。
  - 一組跑完:它是這個平台的最後一個組就收樹,不是就留著。只記錯誤列、沒用到樹的組(表有錯、同名、平台不在設定、指令不合)照樣算一組:它是最後一個組時也要把前面留下的樹收掉。
  - 收樹一定發生:每棵樹各用一個 `contextlib.ExitStack` 包住 `_isolated_worktree`;走訪組的迴圈外層用 `try/finally` 把還開著的全部收掉(丟例外、被中斷、看過停止都走這裡)。為什麼不寫成「平台在外層的 `with`」:走訪順序是配方第一次出現的順序,平台會交錯(例:甲平台的組、乙平台的組、再回到甲平台的另一組),而走訪順序不能改(〈不做〉),一棵樹的壽命會跨過別的平台的組,套不進巢狀的 `with`。工具主程式裡 `ExitStack` 沒有先例(2026-12-16 搜過,0 處);這是這份計劃唯一引進的新寫法,實作時在那一處留一行註解講這個理由。
  - `--keep-worktree`:共用之後留下的是「每個平台一棵」(中途因不乾淨或起點變了而換樹時,被換掉的那一棵也留),不再是每組一棵。留下的樹裡混著這個平台各組的建置產物,有版控的檔是最後一組跑完還原後的狀態,不是單一組的現場。「現場保留」那一行照舊每棵樹印一次。要看單一組的現場,只跑那一組(`guard kill --id …` 或 `choice-kill --only …`)。
  - 清殘骸:什麼時候清、清什麼都不改——引擎建樹時只在帶臨時配方的呼叫(選擇點、人裁、感染觀測)才清(`sweep_repo` 只在給了臨時配方時傳),一般 `guard kill` 跑筆記登記的配方時不清;清的對象是系統暫存資料夾裡 `lumos-kill-` 開頭、修改時間超過一天(`_ISOLATED_WT_STALE_SEC`)、沒有保留標記的資料夾。共用之後變的是殘留的大小:被強殺或當機時留下的那一棵,裝的是這個平台到當時為止各組的建置產物,比以前單一組的大。怎麼認、怎麼手動清見〈實務隱患〉。
  - 現場資料裡的暫存資料夾(`scratch`)跟著樹、各組共用。各階段放進去的檔(合併快篩的初始化腳本、覆蓋分析的清單與輸出)都要是「用之前重寫」,不能讀到上一組留下的;實作時逐個確認,有哪一個會讀到舊檔就改成用之前先刪,並記進實作紀錄。
  - 選擇點的 C# 跑法物件照舊每組新建(C# 沒有模組指令表,一個平台只有一組)。
- 同一時間開著幾棵樹:平台交錯時,前一個平台的樹要留到它的最後一個組,所以同時開著的樹數最多等於「已經開過樹、後面還有組的平台數」加上正在跑的這一個平台,上限是平台數。同一個平台的配方連在一起時是一棵。
- 沒寫表的專案(重新推過一次):一個平台只有一組,「最後一個組」就是它自己,樹在那一組跑完就收。所以不管平台在配方裡怎麼交錯,都是開一棵、用完收掉、再開下一棵;同時只有一棵,開樹與收樹的次數、先後跟現在相同。
- 感染觀測那一次是另一次引擎呼叫,不能沿用第一次的樹(第一次的樹在那次呼叫結束時已經收掉);那一次裡,同一個平台的各組同樣共用一棵。不把樹留到下一次呼叫:樹的收尾現在綁在一次呼叫裡,中斷的清理靠這一點,跨呼叫保留要另訂一套「誰負責收」的規則(見〈不做〉)。
- 平行:每個子程序各自是一次完整的執行、各開自己的樹;同一時間開著的樹數是各子程序的數字加起來(每個子程序最多是它碰到的平台數)。
- 磁碟:樹活到那個平台的最後一個組跑完,裡面的建置產物是各組用到的模組的聯集,覆蓋資料檔也一組一組累積;以前每組一棵、跑完就丟,同時只佔一組的量。平行時再乘上子程序數。沒有量過,併進 S11 要量的項目(〈成本〉)。

### 狀態逐項去向(範圍 2、3)

原則:當「字典的鍵、集合的元素、比對相不相等」用的平台名,改成兩格的組鍵——下表寫「改組鍵」的都是這個意思:鍵從平台名字串變成 `(平台名, 模組資料夾或 None)`。當「結果列的平台欄、查平台資料、組測試鍵、寫進治理帳既有欄位」用的平台名不動;手上只有組鍵時取它的第一格。印給人看的一律過 `_kill_gkey_label`(無模組組印出來跟現在逐字相同)。下表是對 `_KillMerge`、`_KillPrep`、`_KillCompile`(含它的基底類別)、`_KillCovBase`、`_InfectPrep`、`_ChoiceKillRun`、`_choice_kill_` 開頭、`_choice_infect_` 開頭、`_kill_merge_` 開頭這幾處,搜 `c.plat`、`tk[0]`、`p["plats"]`、`p["cov"]`、`["platforms"].get(`、`plat ==`、`for plat in`、`sorted(` 八種寫法之後逐處歸類的結果(2026-12-16 搜到 107 處,每一處都落在下面某一列;設計審 r1 指出 `_choice_kill_body` 裡有一處排序原本沒有明列,已補在那一列)。

| 哪一項 | 現在的鍵 | 去向 | 理由 |
|---|---|---|---|
| `cmd_guard_kill` 的分組字典 | (平台, 模組) | 不用改 | 前半已經是兩格;這次只拿掉「臨時配方不分」的條件。走訪順序(配方第一次出現的順序)也不改 |
| `cmd_guard_kill` 每組開的隔離工作樹,與跟著它的 `mstate`、`scratch` | 一組一棵 | 同一個平台的各組共用一棵(〈共用工作樹〉);`baselines` 照舊每組一本 | 每組從頭建置的固定成本在組多時吃掉總時限(〈成本〉) |
| `_KillHooks.flush` 交給逐列回呼的字典 | 逐鍵手寫,沒有 `module` | 多帶 `module`,取自當前那一組的標記(〈組鍵〉) | 交列當下結果列還沒有 `module` |
| `cmd_guard_kill` 的「查過未提交變更」集合 | (平台, 平台根) | 不用改 | 同一個平台的各組共用同一個平台根,提醒本來就只該印一次 |
| `_KillHooks.stopped`(已有決定性結果、後面不必再跑的壞法) | 配方的 `group`(選擇點填的是「檔:行」) | 不用改 | 鍵不是平台;一個壞法在前一個模組組被殺掉,後面的組就不再跑它,這正是要的 |
| `_KillMerge.plats`(各組快篩的開關與沒開的原因) | 平台名 | 改組鍵 | 兩個模組組的指令不同、樹不同,一組關掉不該關到另一組 |
| `_KillMerge.survived`(各組快篩判全部存活的壞法) | 平台名 | 改組鍵 | 不分開的話,同一個平台兩個模組組的存活名單會混成一份(現在是同一個鍵底下取聯集),`_ChoiceKillRun.finish` 判「每一組都由快篩判完」時分不出是哪一組判的 |
| `_KillMerge.streak`、`hang_streak`(斷路器的兩個連續計數)、`cool`(跳開後的冷卻計數) | 平台名 | 改組鍵 | 斷路器一組一個;門檻(`_CHOICE_MERGE_BREAKER`、`_CHOICE_MERGE_HANG_BREAKER`)不改,小組數不到門檻的後果見〈實務隱患〉 |
| `_KillMerge.trips`、`reopen`(跳開與恢復次數)、`unclean`、`last_unclean`(沒跑乾淨的原因)、`init_off`(合併基準不帶事件腳本才通過的原因)、`isolated`(移出合併道的測試) | 平台名 | 改組鍵 | 都是「這一組怎麼了」的紀錄;寫進 run 那筆時怎麼拆見〈治理帳〉 |
| `_KillMerge.kinds`、`whys`(這個壞法在這一組的快篩結果與沒跑乾淨的原因) | (平台名, 壞法的 `group`) | 改成 (組鍵, 壞法的 `group`) | 同一行在兩個模組組各有一個快篩結果 |
| `_KillMerge.tripped`(這次執行斷路器有沒有跳過) | 沒有鍵(整次一個布林) | 不用改 | 只餵 run 那筆的 `merge_tripped` |
| `_kill_merge_off`、`_kill_merge_breaker`、`_kill_merge_note_unclean`、`_kill_merge_trip` 四支的 `plat` 參數 | 呼叫端傳 `c.plat`,函式裡拿它當上面那些字典的鍵,也拿它印訊息 | 呼叫端改傳 `c.gkey`;函式裡當鍵的照用、印訊息的改 `_kill_gkey_label` | 同上 |
| `_kill_merge_ready`、`_kill_merge_base`、`_kill_merge_iter`、`_kill_merge_screen` 裡的 `c.plat` | 傳給上面四支、或直接當 `mg.plats`、`mg.cool`、`mg.init_off`、`mg.isolated`、`mg.kinds`、`mg.whys`、`mg.survived` 的鍵,另有印訊息的 | 當鍵的改 `c.gkey`;印訊息的改 `_kill_gkey_label(c.gkey)` | 同上 |
| `_kill_merge_restore`、`_kill_merge_emit` 裡的 `"platform": c.plat` | 結果列的平台欄 | 不用改 | 平台欄照舊是原平台名;`module` 由引擎在迴圈後依分組蓋上 |
| `_choice_merge_init_write` 的訊息 | 印 `c.plat` | 改 `_kill_gkey_label(c.gkey)` | 只是訊息 |
| `_KillPrep` 的「哪些組開覆蓋」(`cov`)、「哪些組開合批編譯」(`compile`)兩個集合,與查它們的 `c.plat in …` | 平台名 | 改組鍵(查的地方改 `c.gkey`) | 模組平台資料的編譯旗標是用模組那條指令重算的(前半),各組可能不同 |
| `_KillPrep` 的覆蓋狀態 `state`、編譯狀態 `cstate`、每組的回呼對照 `hk_of` | 平台名 | 改組鍵(`_KillPrep.run`、`_measure`、`_KillCompile.run`、`batches`、`one_batch`、`_KillCovBase.trip` 裡寫它們的地方都改 `c.gkey`) | 一組一棵樹,狀態跟樹走 |
| `_KillPrep` 交給選擇點的回呼:`on_done`(到齊,選擇點端是 `on_prep`)、`recipes_of`(`_refresh` 裡叫)、`on_swap`(`_KillCompile.invalid` 裡叫) | 第一格或第二格是平台名 | 改傳 `c.gkey` | 選擇點端要知道是哪一組 |
| `_KillPrep.run` 裡的 `_kill_err_all(c.results, c.plist, c.plat, …)` | 結果列的平台欄 | 不用改 | 同 `_kill_merge_restore` |
| `_KillPrep`、`_KillCompile`、`_KillCovBase` 裡以 `_kill_esc(c.plat)` 開頭的警告訊息 | 印平台名 | 改 `_kill_gkey_label(c.gkey)` | 兩個模組組的警告要分得出是哪一組 |
| `_KillPrep._cache_path`(續跑快取檔名,雜湊「平台名、測試名、測試檔內容指紋、版本」;`_measure`、`_KillCovBase.cached`、`store` 三處叫) | 平台名加測試名 | 第一個參數改收組鍵。函式裡查測試指紋表(`blob_of`,它的鍵是測試鍵)仍用「組鍵的第一格, 測試名」;雜湊的輸入在第二格是 None 時不變(檔名逐字相同),有模組時在輸入尾端多接一格模組資料夾 | 一支測試只會分到一個組,鍵本來就不會撞,而且快取資料夾的指紋含設定檔;多接一格是保險:同一個提交上不改設定、只搬建置檔讓測試換了模組時,不會拿到用另一條指令量的基準。指紋表若直接拿組鍵去查會查不到、續跑快取安靜停用,所以明寫取第一格 |
| 編譯預算(`_CHOICE_COMPILE_BUDGET_K`) | 沒有鍵(整次一個總額) | 不用改 | 預算管的是整次執行的時間;代價見〈成本〉 |
| `_InfectPrep.req` 與 `run` 裡的 `self.req.get(c.plat, [])` | 平台名 | 改組鍵(`c.gkey`) | 感染觀測那一次引擎呼叫也分組 |
| `_InfectPrep` 的 `put`、`fail` 與 `_apply`、`_batches`、`_call` 裡的 `plat` | 只往回呼的第二格傳(選擇點端的回呼不看這一格)與組指令時取平台資料 | 不用改 | 不當鍵 |
| `_choice_merge_results_dir`(測試結果資料夾)、`_choice_cov_exec_path`(覆蓋資料檔) | 用指令裡 Gradle 模組路徑的各段當資料夾 | 模組組改用「執行目錄加表的鍵」當模組資料夾(前者多一個選填參數 `module=None`,後者讀現場資料的 `module`;模組組不看指令裡的 `-p`);無模組組照舊;「不在工作樹裡就回 None」的圍欄不變 | 修總路線根因三的前兩處:模組另外指定資料夾時,Gradle 路徑不是資料夾 |
| `_choice_task_swap`(把指令裡的任務名換成別的任務) | 字串比對,沒有鍵 | 不用改 | 不碰資料夾 |
| `_choice_cov_key`(覆蓋快取資料夾的指紋) | 提交加設定檔內容等 | 不用改 | 設定檔已經在指紋裡 |
| `_choice_tests_sha`、`_choice_test_blobs`(守衛測試集合的指紋,每項「平台:測試名@內容指紋」) | 平台名加測試名 | 不用改 | 它回答的是「守衛測試有沒有變」,不是「用哪條指令」;指令換了而測試沒變時舊帳怎麼判,由〈選擇點端〉舊帳那一條管 |
| `_ChoiceKillRun` 每一行的 `order`、`tests`、`rows` | 測試鍵(平台, 測試名) | 不用改 | 一支測試只分到一個組(同名跨模組整支被拒),測試鍵已經唯一 |
| `_ChoiceKillRun._recipes` 預先寫進 `rows` 的錯誤列(現有:檔不在平台的 repo;這批新增:同名跨模組、索引不完整) | 跟引擎交回的列分不出來 | 多帶一格 `pre: True`;引擎交回的列沒有這一格 | 依覆蓋判存活的捷徑與 `cross_left` 都要分得出「預先寫的」與「引擎交回的」(〈選擇點端〉) |
| `_ChoiceKillRun.cov_judge`(覆蓋分類是「沒有測試經過」時直接記存活;`reach_done` 與 `_resolve` 兩處叫它) | 不看這一行的 `rows` | 開頭多一道:這一行有被模組指令表拒絕的預先錯誤列就不記存活、改走一般判定(〈選擇點端〉) | 被拒的測試沒有量過覆蓋,不能說「沒有測試經過」 |
| `_ChoiceKillRun.rid_map` | (配方身分, 平台名) | 不用改 | 一條配方只綁一支測試,配方身分裡已含測試名與那一行 |
| `_ChoiceKillRun._recipes` 的 `p["plats"].add(t["plat"])` | 平台名 | 改成加這支測試的組鍵(欄位名 `plats` 不改) | 到齊判定與抽查都要「每一組」 |
| `_ChoiceKillRun.recipes_of` 的 `r.get("platform") == plat` | 平台名 | 參數改收組鍵,比「這條配方綁的測試的組鍵」 | 同一個平台的兩個模組組不能互拿配方 |
| `_ChoiceKillRun.on_swap` 的清列(`tk[0] != plat`)與最後回的 `r["platform"] == plat` | 平台名 | 參數改收組鍵;清列與回傳都比「那支測試的組鍵」 | 見〈選擇點端〉換候選 |
| `_ChoiceKillRun.on_prep` 的 `p["cov"][plat]`、到齊判定 `set(p["cov"]) >= p["plats"]`、`tk[0] == plat`、`tk[0] != plat` | 平台名 | 參數改收組鍵;`cov` 的鍵是組鍵;兩處過濾改成比「那支測試的組鍵」 | 同一個平台的兩個模組組不能互看 |
| `_ChoiceKillRun.finish` 的 `sorted(plats)`、`kinds.get((q, loc))`、`whys[(q, loc)]`、`self.merge.survived.get(q, ())` | 逐平台 | 逐組鍵;排序帶 `_kill_gkey_sort`;寫帳時拆成既有欄位與模組欄位(〈治理帳〉) | None 不能跟字串比大小,不帶排序鍵會丟例外 |
| `_ChoiceKillRun.finish` 叫的 `_choice_timeout_gradle(平台設定, 列的平台)` | 平台名 | 見〈選擇點端〉時限 | 模組組要看模組那條指令 |
| `_ChoiceKillRun.audit_done` 的 `passing`(把 `cov` 的鍵當平台名,組出「經過的測試鍵」) | 把 `cov` 的鍵直接當測試鍵的第一格 | 改成取組鍵的第一格(平台名)再組測試鍵 | `cov` 的鍵變成組鍵之後,直接拿來組會組出不存在的測試鍵,殺掉它的測試永遠不在裡面,抽查會一律判錯 |
| `_ChoiceKillRun._resolve` 的 `for q in p["plats"]` 查 `hk_of` | 平台名 | 字面不用改(兩邊都變成組鍵) | 自動跟著 |
| `_ChoiceKillRun._audit_pick` 的 `plats <= {plat}` | 平台名 | 改比組鍵 | 抽查只挑「只有這一組」的行 |
| `_ChoiceKillRun._cls`、`reach_done` 的 `sorted(p["cov"])`,與 `reach_done` 把 `cov` 的鍵當平台名組測試鍵的 `passing` | 平台名 | 排序帶 `_kill_gkey_sort`;組測試鍵改取組鍵的第一格 | 同 `audit_done` |
| `_choice_infect_tests` 的 `p["cov"].get(tk[0])` | 用測試鍵的平台名查 `cov` | 改成用那支測試的組鍵查(函式多一個選填參數「測試鍵 → 組鍵」,不給時照舊用平台名) | `cov` 的鍵變成組鍵之後,用平台名查不到,會漏掉「只留經過的測試」那一步 |
| `_choice_infect_elig` 的「跨平台組」(`len({q for q, _n in tests}) > 1`) | 觀測測試跨兩個平台就不觀測 | 改成數「觀測測試的組鍵有幾種」(同上的選填參數),原因字樣不改 | 一次觀測只在一棵樹裡跑一條指令 |
| `_ChoiceKillRun._infect_eligible` 的 `plat_ok`、`_infect_req` 的 `plat = tests[0][0]`、`r["platform"] == plat`、`req.setdefault(plat, …)` | 平台名 | `plat_ok` 改收組鍵、看那一組實際的指令;`_infect_req` 改用第一支觀測測試的組鍵挑配方與當 `req` 的鍵 | 同上 |
| `_ChoiceKillRun.cov_fields`、`compile_fields` | 只取各組狀態的值、不輸出以平台為鍵的字典 | 不用改 | 沒有鍵 |
| `_choice_kill_guard` 的 `for plat in sorted(…)`(檢查指令有沒有 `{method}`) | 逐平台 | 有表(或表有錯)的平台跳過,改由 `_choice_gkeys` 逐組查(〈選擇點端〉) | 模組組用的不是平台的指令 |
| `_choice_kill_precheck` 的 `for plat in sorted(…)`(Android 任務檢查) | 逐平台 | 改成逐組(〈選擇點端〉) | 同上 |
| `_choice_kill_cov`、`_choice_kill_compile_plats`(回「開覆蓋」「開合批編譯」的集合,與裡面逐平台的提醒) | 平台名 | 集合元素改組鍵;模組組讀模組平台資料的旗標與指令(〈選擇點端〉);提醒的字樣不變 | 同 `_KillPrep` 那兩個集合 |
| `_choice_kill_body` 裡判要不要印 C# 跑法逾時說明的那一處:`sorted({q for p in kr.plan_of.values() for q in p["plats"]})` 與接著的 `guard["pdata"]["platforms"].get(q)` | 把 `plats` 的元素當平台名排序、查平台資料 | 排序帶 `_kill_gkey_sort`;查平台資料改取組鍵的第一格,模組組取模組平台資料(`_platform_module_entry`) | `plats` 的元素變成組鍵之後,不帶排序鍵會丟例外、直接查會查不到 |
| 上列範圍裡跟組無關的排序(23 處):`_KillPrep.run` 依位置排配方、`_KillCompile.probe`、`_InfectPrep._batches`、`_kill_merge_pre`、`_kill_merge_failed_first`、`_choice_test_blobs`、`_choice_only_problems`、`_ChoiceKillRun.__init__` 取節點、`_resolve` 排等著的行、`_audit_pick` 排行、`reach_done` 排測試名、`_choice_kill_carried_lines`、`_choice_kill_precheck` 排已放行的行 | 排的是行、測試名、檔名、節點 | 不用改 | 被排的東西裡沒有組鍵 |
| 平行子程序的切分(`_choice_shard_split`)與彙總 | 依行輪流切,彙總只加計數 | 不用改 | 沒有平台假設;每個子程序自己跑完整流程、自己分組 |

### 選擇點端(範圍 3)

- 組鍵在開跑前算一次、放進守衛資料:新增 `_choice_gkeys(env, guard)`,`_choice_kill_body` 在 `_choice_kill_guard` 回來、確定有守衛測試之後叫它。它做四件事,成功回 None、擋下回結束碼 2:
  - 取設定:直接叫引擎用的那一支 `_guard_kill_cfg(env)`,把它回的那份設定接走用(它裡面就是 `load_platforms(_repo_root_from_env(env))`);不另包一層自己的載入(設計審 r2 架構對齊席 F3:前一版等於第三種外包裝)。不用守衛資料裡那一份:它是從 `_vault_repo_root`(往上找 `.git`)那個根載入的,引擎是從 `_repo_root_from_env`(知識庫上面那層 `docs` 的上一層)載入的;標準佈局兩者是同一個資料夾,知識庫放在 repo 子資料夾的佈局兩者不同。也不用 `_kill_cfg_load`:它先自己解析設定檔,壞 JSON 會回錯誤,而引擎那一支遇到壞 JSON 只提醒一句、退回預設設定,兩邊會不同源。`_guard_kill_cfg` 在設定讀不了(載入丟 `ValueError`)時會往標準錯誤印一句擋下的話、設定回 None;這裡用 `contextlib.redirect_stderr` 把這一步印的字接走不印(壞 JSON 的那句提醒也在裡面;`_kill_cfg_load` 既有的接法),回 None 就不擋:`guard["kpdata"]` 記 None、每支測試的組鍵當 `(平台名, None)`,由引擎之後自己載入時照它的規矩印與處理。`ValueError` 以外的例外不另接:`_guard_kill_cfg` 本來就只接這一種,別種在引擎那裡一樣會穿出去,這裡只是早一步,不為它多一種行為。所以沒寫表的專案在這一步沒有新的擋下路徑、也沒有新的輸出。
  - 表有錯:守衛測試所屬的平台裡有一個帶 `module_cmds_error` 就擋(訊息見下面〈開跑前的檢查〉)。
  - 逐支算:平台沒有表的,組鍵是 `(平台名, None)`、不讀任何檔;有表的,叫 `_kill_module_group(那份設定, 平台名, {"test": 測試名}, 一份 _ModuleCmdCache)`,組鍵是 `(平台名, 它回的模組資料夾或 None)`。結果放進 `guard["gkeys"]`:`{測試鍵: (組鍵, None)}` 或 `{測試鍵: (None, 不跑的原因)}`(同名跨模組、索引不完整);那份設定放進 `guard["kpdata"]`(是 None 時不會有模組組,用到它的地方都走不到)。
  - 有表的平台逐組查指令有沒有 `{method}`(見下面)。
- 守衛資料沒有 `gkeys` 鍵時(別的呼叫端、測試的假批次),下面每一處都把每支測試的組鍵當成 `(平台名, None)`,行為跟現在相同。
- `_ChoiceKillRun` 加一支方法 `_gkey(測試鍵)`:回 `guard["gkeys"]` 裡那一項,沒有這個鍵或沒有這一項就回 `((平台名, None), None)`。
- 一行的模組清單只有一個算法:新增 `_choice_line_modules(guard, 測試鍵清單)`,回這幾支測試裡組鍵第二格不是 None 的那些組,每組一項兩格 `[模組資料夾, 那條指令字串的短雜湊]`,去重、依資料夾排序(被拒的測試不算;守衛資料沒有 `gkeys` 時回空清單)。指令字串取模組平台資料的 `run_cmd`(`_platform_module_entry(guard["kpdata"], 平台名, 模組資料夾)`,就是引擎實際會展開的那一條),短雜湊用既有的 `_choice_sha` 取前 8 碼。寫帳(〈治理帳〉的 `modules`)與讀舊帳(下面〈舊帳〉)都叫它,傳的都是「這一行全部的守衛測試」(`_ChoiceKillRun` 組配方時用的那一份順序)。
- 組配方(`_ChoiceKillRun._recipes`):
  - 這支測試有組鍵:把組鍵加進這一行的 `plats`(現在加的是平台名),配方照舊(配方不帶 `module`)。
  - 這支測試被拒(同名跨模組、索引不完整):不組配方,直接在這一行的 `rows` 記一列錯誤(跟現在「檔不在那個平台的 repo」同一種寫法),`detail` 是分組函式給的原因(以 `_MODULE_CMDS_TAG` 開頭);不加進 `plats`;測試鍵照舊留在這一行的 `order` 裡。這種預先寫的列(連同既有「檔不在 repo」那一種)都多帶一格 `pre: True`,引擎交回的列沒有。
- 取配方與換候選:`recipes_of(行, 組鍵)` 回「這一行、而且綁的測試的組鍵等於它」的配方;`on_swap(組鍵, 行, …)` 清列時只清「組鍵等於它」的列(現在是只清這個平台的列),其他組的列留著;最後回新配方裡屬於這一組的。換候選之後,前面已經跑完的組留下的列是舊候選的結果,這是多平台時既有的取捨(前面的組不會再跑,清掉就永遠湊不齊),模組組沿用;代價見〈實務隱患〉。
- 依覆蓋判存活的捷徑不收被拒的測試(設計審 r2 正確性席 F1):
  - 現況(讀過 `reach_done`、`cov_judge`、`_resolve`):開了逐測試覆蓋、一行的覆蓋分類是「沒有條款綁的測試經過這一行」時,`reach_done` 直接叫 `cov_judge` 記一筆存活(`via` 是 `cov`),等抽查結果的行由 `_resolve` 叫同一支;`cov_judge` 不看這一行的 `rows`。被拒的測試沒有配方、沒進 `plats`,所以沒被量過覆蓋——照現況,一行只要「量得到的測試都沒經過」就會被記成存活,即使被拒的那一支其實守著它。
  - 改法(只擋一處):`cov_judge` 開頭多一道——這一行的 `rows` 裡有帶 `pre` 而且 `detail` 以 `_MODULE_CMDS_TAG` 開頭的列,就不記依覆蓋判的存活,改叫 `finish`(一般判定)。`reach_done` 與 `_resolve` 兩個呼叫點因此一起擋到,不用各改。一般判定讀到那一列,照下面〈判定〉回跑不出結果、原因以 `模組指令表:` 開頭。
  - 覆蓋分類是「只有經過的那幾支要跑」的行不經過 `cov_judge`:引擎跑完經過的那幾支之後走一般判定,被拒的那一列還在 `rows` 裡,沒被別支殺掉就同樣判跑不出結果。兩種情形結果一致。
  - 只擋模組指令表造成的拒絕(同名跨模組、索引不完整),不擋既有的「檔不在平台的 repo」:那一種現況就是照樣依覆蓋判存活,沒寫表的專案也會碰到,改了就違反「沒寫表的專案不變」(S6)。它是不是也該擋,記在〈實務隱患〉另案處理。表有錯是開跑前整次擋下,走不到這裡。
- 一行跨組時什麼時候寫判定(把現況寫準;這批不改這些規則):
  - 立刻結案、後面的組不再跑這個壞法:某一組交回的列是強的殺掉、編不過、或弱逾時(`_CHOICE_STOP_ON` 那三種)。弱逾時那一種的後果:先跑的組弱逾時,這一行就記跑不出結果、後面的組不跑,即使後面的組可能殺得掉。這是跨平台時既有的行為,模組組沿用;跑不出結果的行下次一律重跑,代價見〈實務隱患〉。
  - 等到齊才寫:存活、弱證據的殺掉、基準不綠。
  - 整次正常跑完(不是被截斷)時還沒到齊的行:`_ChoiceKillRun.run` 結尾照既有規則各寫一筆缺結果的跑不出結果。
  - 被時限、中斷或看過停止截斷時:沒到齊的行不寫判定;前面幾組替它跑出來的列只在記憶體裡,隨程序結束丟掉,下次整行重跑。
- 截斷時點名跨組沒到齊的行(新增):`_ChoiceKillRun` 被截斷收尾時,把「引擎真的交回過列(`rows` 裡至少一列不帶 `pre`)、還沒結案、而且組鍵不只一個」的行記進交給收尾的那包資料(`facts` 多一格 `cross_left`,內容是排序過的「檔:行」清單)。只有預先寫的錯誤列的行不算:它沒有白跑任何一組。新增 `_choice_kill_cross_hint(清單)`,緊接在既有的 `_choice_kill_unrun_hint` 印「還有 N 個沒跑」那一句之後叫(單份收尾與平行父程序兩處;父程序把各子程序的清單接起來再叫),印到跟那一句同一個輸出流(標準輸出;設計審 r2 架構對齊席 F4)。清單不是空的就印:第一行 `⚠ 有 <N> 行的守衛測試分在多個組、這次沒跑完就停了,前面幾組的結果沒有留下;一次只跑一行,固定成本只剩它碰到的那幾組:`,接著最多五行 `  lumos choice-kill --only <檔:行>`,超過五行再加一行 `  …還有 <K> 行`。清單是空的不印。`<檔:行>` 是要給人照抄進殼層的,過專案既有的 `_sh_quote`(包 `shlex.quote`:沒有特殊字元時原樣,有空白等字元時加單引號)。既有那句括號裡的短提示 `(choice-kill --only … 補)` 沒有加引號,這批不動它:它在沒寫表的專案也會印,改了輸出就變(S6);兩句不一致的地方記在〈實務隱患〉。run 那筆事件另記這份清單的長度(〈治理帳〉的 `cross_left`)。這是跨組的行收斂的路:單獨跑一行時要付的只有那一行碰到的組,仍跑不完就調大 `--max-seconds`。
- 核對兩邊分組一致:`on_row` 收到一列時,用列的平台與 `module`(引擎從當前那一組的標記帶來的;沒有這一鍵就是 None)組成兩格的組鍵,跟 `_gkey` 給的比;不一樣就不採計這一列,改記一列錯誤,`detail` 是「模組指令表:這支測試開跑前後分到的模組不一樣(跑的途中專案的檔被動過?),這一列不採計」。兩邊用同一支載入函式、同一個根、同一支分組函式,正常不會不一樣;這一道只防跑到一半有人搬檔。
- 判定(`_choice_kill_judge`):在既有的「編不過、逾時、弱證據或結果不明」三種原因之前多看一種——還在場的測試裡有一列是錯誤、而且 `detail` 以 `_MODULE_CMDS_TAG` 開頭:判跑不出結果,回的原因是那一列的 `detail`、摘錄給空字串(帳上的 `reason` 因此以 `模組指令表:` 開頭,照既有的長度上限截)。順序上仍排在「有測試強殺掉」之後:別支測試殺掉這個壞法時照樣算殺掉。
- 開跑前的檢查。三道的擋下訊息都經 `_situation_rule_say` 印到標準錯誤,所以實際印出來的每一句前面都有固定的 `擋下:`;下面寫的是 `擋下:` 之後的字:
  - 表有錯(在 `_choice_gkeys`):不跑、不寫帳、結束碼 2。訊息一句:`模組指令表:平台 <平台> 的 module_cmds 有錯——<載入時那句錯誤>;選擇點沒跑,帳沒動(改 .lumos/config.json 的 <鍵>)`,`<鍵>` 是把 `_platform_cmd_key(設定, 平台)` 回的字串結尾的 `run_cmd` 換成 `module_cmds`。不寫「跑完回成功但證不出」(問題單第 11 點在合約測試閘的寫法不準,這裡不重蹈),也不只點名一支測試——受影響的是那個平台全部的測試。
  - 指令沒有 `{method}`:沒有表的平台照舊在 `_choice_kill_guard` 查平台的 `run_cmd`(訊息逐字不變);有表(或表有錯)的平台 `_choice_kill_guard` 跳過,由 `_choice_gkeys` 對「至少有一支守衛測試分到」的每一組查那一組的指令(模組組是表裡那條,無模組組是平台的 `run_cmd`)。不合時訊息:`.lumos/config.json 的 <鍵> 要是含 {method} 的字串(只跑那一支測試);整套一起跑判不出是哪支守住這一行`,`<鍵>` 用 `_platform_cmd_key(設定, 平台名, 模組資料夾)`([[Projects/多模組依模組選測試指令_計劃]]〈設定鍵的印法與空窗期提示〉),句子其餘跟現在逐字相同;結束碼 2。
  - Android 任務檢查(`_situation_rule_android_cmd_problem`,人裁與選擇點共用):多一個選填參數 `module=None`。沒給時逐字不變。給了模組時:
    - 檢查的指令是模組平台資料那一條。
    - 判「`<模組>:test` 形狀的任務是不是 Android 的 test 任務」時,讀的建置檔是「平台根加表的鍵」那個資料夾的(`_gradle_blocked_tasks` 多一個選填參數 `module_dir=None`,給了就用它、不用 Gradle 路徑各段去拼資料夾;不給時行為不變)。沒有模組前綴的 `test` 照舊看平台根。
    - 訊息第一行的「預設平台的 run_cmd」改成「模組 <資料夾> 的測試指令」;「改哪裡」那一行的鍵用 `_platform_cmd_key` 帶模組的寫法。
    - 「模組候選」那一行不印(它是從被改壞的原始碼檔往上找建置檔推的,答的是「原始碼在哪個模組」,不是「測試在哪個模組」;模組組的模組已經確定),改印一行 `  模組:<資料夾>(module_cmds 的鍵就是模組資料夾;指令裡的 Gradle 模組路徑照這個模組實際的填)`。
    - 「正確格式」「有 product flavor 時」「工具不自動改設定」三行不變。
    - `_choice_kill_precheck` 對這次要跑的行的守衛測試分到的每一個不同的組各叫一次(現在是每個平台一次);無模組組的叫法跟現在相同。
- 同名測試跨模組(都在表內而且指令不同,或一半表內一半表外):不擋整次執行。跟下面「開跑的分組說明」同一個位置、同一批行(只在不是子程序時),這些行的守衛測試裡只要有被拒的,往標準錯誤印一行(不經 `_situation_rule_say`,前面是 `⚠ `):`⚠ 模組指令表:有 <N> 支守衛測試同名落在多個模組、這次不跑(<前幾個測試名>);沒被別支測試殺掉的壞法會記成跑不出結果——請把其中一支改名`;被它守的行照上面〈判定〉處理。
- 覆蓋與合批編譯的開關(`_choice_kill_cov`、`_choice_kill_compile_plats`):回的集合元素從平台名改成組鍵(取自 `guard["gkeys"]`);模組組讀模組平台資料(`_platform_module_entry(guard["kpdata"], 平台名, 模組資料夾)`)的 `coverage`、`compile_check` 與指令,無模組組照舊讀守衛資料裡的平台資料。
- 時限(`_choice_timeout_gradle(platforms, plat)`):兩個位置參數不動(有既有測試照這個簽名呼叫),多一個選填參數 `entry=None`:給了就直接看這一份平台資料的指令是不是 Gradle。`_ChoiceKillRun.finish` 對逾時那一列,用列的平台與 `module` 找出模組平台資料傳進去;列沒有 `module` 時照舊。
- 加速路徑推形狀:各階段本來就讀現場資料裡的指令,前半已經把模組組的指令換成表裡那條,所以推形狀自動用對的指令。這批不擴充認得的任務形狀。任務是單純的 `test`(純 Kotlin 模組,例如 `:core:money:test`)的模組組,逐項是:
  - 合併快篩:有。判任務形狀的規則(`_GRADLE_UNIT_TASK_RE`)本來就接受單純的 `test`,所以照既有的門檻啟動(同一組至少兩支不同名的守衛測試;只有一支時記「合併道不足 2 支」、快篩種類記 `none`)。
  - 合批編譯檢查:沒有。推編譯任務要從 `test<變體>UnitTest` 取變體(`_choice_unit_variant`),單純的 `test` 取不到。
  - 逐測試覆蓋:沒有(同一個原因,覆蓋資料檔的位置推不出來),壞法跑全部守的測試。
  - 續跑快取:沒有。它存的是覆蓋基準量到的東西,覆蓋接不起來就不寫。
  - 感染觀測:不觀測(它要求那一組推得出編譯任務)。
- 感染觀測:`_infect_eligible` 的「這一組的指令行不行」改收組鍵、看那一組實際的指令;`_choice_infect_tests`、`_choice_infect_elig` 各多一個選填參數(測試鍵 → 組鍵;`_ChoiceKillRun` 傳自己的 `_gkey`),不給時照舊;`_infect_req` 以組鍵為 `req` 的鍵。
- 開跑的分組說明:`_choice_kill_body` 在 `_choice_kill_precheck` 過了之後、判斷要不要開平行子程序(`_choice_shard_may_spawn`)之前印,而且只在自己不是子程序時印(`shard` 是 None:單份執行與平行的父程序都會走到這裡;父程序之後不建 `_ChoiceKillRun`,所以不能放在那裡印)。算法:取這次要跑的行(`todo` 的前 `max_mutants` 行,跟之後分給子程序或加進 `_ChoiceKillRun` 的是同一批),把每一行守衛測試的組鍵收起來;只要有一個模組組,往標準輸出印一行 `依模組分組:<組標籤> <N> 支測試;…`(依 `_kill_gkey_sort` 排,標籤用 `_kill_gkey_label`,也就是 `平台 <平台名> 模組 <資料夾>`,N 是這些行的守衛測試裡分到那一組的不同測試鍵數)。全部是無模組組時不印(沒寫表的專案輸出不變)。這一行同時回應問題單第 10 點在選擇點這一側的缺口。
- 舊帳(`_choice_kill_pick` 決定哪些行不用重跑):
  - 殺掉:照認(`_choice_disposition` 只看 `killing_test` 還在不在現有守衛測試裡,寫法沒變;舊列沒有 `killing_module` 不影響)。
  - 跑不出結果:既有規則本來就重跑。
  - 存活(跑出來的與依覆蓋判的兩種都算):既有規則是守衛測試指紋沒變就帶過去不重跑(依覆蓋判的另看覆蓋指紋)。多一個條件:帳上那一筆的 `modules`(沒有這一鍵、或值不是清單,都當空清單)要跟這一行現在的模組清單(`_choice_line_modules`)逐項相同才帶;不同就不帶、重跑。每一項是 `[模組資料夾, 指令短雜湊]`,所以模組變了與指令字串變了是同一個比對。
  - 這一條涵蓋的情形:舊版寫的列沒有 `modules`,這一行現在有測試在模組組 → 重跑一次(舊版是用錯指令量的,不管當時是基準不綠被拿掉、依覆蓋判的、還是 `aborted` 被截斷過);新版寫的列帶著當時的 `modules`,模組與指令都沒變 → 照帶,不會每次重跑(即使那支測試的基準真的是紅的);表後來才加、測試被搬到別的模組、或模組沒變只改了表裡那條指令字串 → 清單變了,重跑一次;沒寫表的專案兩邊都是空的 → 既有規則一個字不變。
  - 不再比 `aborted` 裡的測試名(設計審 r1 之前的稿子那樣寫,已換掉:依覆蓋判的存活列沒有 `aborted`、`aborted` 超長時會被截、新版寫的真紅列會每次重跑)。
  - 為什麼指令的雜湊放在 `modules` 裡、不併進既有的守衛測試指紋(`tests_sha`):`tests_sha` 是每一筆都有的欄位,把指令算進去的話,沒寫表的專案算出來的值也會跟舊帳不同,舊的存活列全部重跑一次,違反「沒寫表的專案不變」;而且 `tests_sha` 還有別的讀端(run 那筆、感染觀測比對),一起變動的面太大。放在 `modules` 裡只有模組組的行多一格,無模組組的行沒有這一鍵。
  - 沒涵蓋的:無模組組的行、只改了平台的 `run_cmd`。這是現在的行為(守衛測試指紋不含指令),這批不改;沒寫表的專案因此不變。
  - 殺掉的列不看 `modules`:指令後來改了,舊的殺掉列照認、不重跑。理由:殺掉是「那個提交上那支測試真的紅了」的事實,改指令不會讓它變成沒殺掉;要重驗就改那一行或走人裁。
  - 感染觀測的舊事實會不會被沿用(讀過 `_choice_infect_line`、`_infect_guard`):顯示感染觀測時取的是這一行最新的一筆 infect 事件,只比壞法指紋與 `tests_sha`,不看 `modules`。不用另訂規則:存活列一旦因 `modules` 不同而重跑,同一次執行結尾會替每一個判成存活的行補記一筆新的 infect 事件(觀測到或沒觀測),蓋過舊的;重跑後不再是存活的行不顯示觀測。還沒輪到重跑之前,舊的存活列與它的舊觀測一起留著,兩者同進同出。
  - 推送前那一道不看 `modules`(設計審 r2 整合席 F5):「choice-kill 帶不帶過去」與「推送閘認不認」是兩套判斷。`modules` 只決定 choice-kill 要不要重跑這一行;推送前規格閘的選擇點判定(`_choice_push_judge_round`)讀同一筆存活列時不看這一欄,照舊當存活(要人處置或重跑),不會因為清單不同就當成沒這一筆、也不會因此放寬。S7 釘住。
  - 參數怎麼傳:`_choice_kill_body` → `_choice_kill_ledger(…, mods_of=None)` → `_choice_kill_pick(…, mods_of=None)`,兩支都是新增的選填參數:一支函式「待判的那一行 → 現在的模組清單」;預設 None 表示不檢查(既有呼叫與既有測試的呼叫法不受影響)。`_choice_kill_body` 在守衛資料有 `gkeys` 時傳。
- `_choice_kill_body` 裡判「要不要印 C# 跑法的逾時說明」那一處,排序帶 `_kill_gkey_sort`、查平台資料取組鍵的第一格(見〈狀態逐項去向〉)。
- 只量覆蓋不跑壞法的那條路(`--reach-only`)用同一份守衛資料與同一個 `_ChoiceKillRun`,跟著生效,不另寫。

### 治理帳(範圍 4)

- 原則:既有欄位只描述無模組組,寫法與現在逐字相同;模組組的資料放新欄位,而且「有才寫」——沒有模組組的執行,寫出來的每一筆跟現在逐鍵相同。兩格的組鍵不能當 JSON 物件的鍵,所以模組組一律寫成清單、每項一個物件帶 `platform` 與 `module` 兩格。
- 每個壞法那一筆(判定事件,`_ChoiceKillRun.finish` 組、`_choice_event_extra` 寫):
  - `killing_test` 維持「平台:測試名」。殺掉它的測試在模組組時多帶 `killing_module`(模組資料夾字串)。
  - `merge_kind`(現在是 {平台名: 種類})只放無模組組(鍵寫組鍵的第一格);這個壞法的測試全在模組組時它是空物件。
  - `merge_why`(現在是 {平台名: 快篩沒跑乾淨的原因},沒有就不帶這一鍵)只放無模組組;無模組組都跑乾淨時照舊不帶。
  - 模組組放 `module_merge_kind`:清單,每項 `{"platform", "module", "kind"}`,那一組快篩沒跑乾淨時多一格 `why`(截到既有原因欄的長度上限),有才帶;依 `_kill_gkey_sort` 排;這個壞法沒有測試在模組組就不寫這一鍵。`_choice_event_extra` 多一個選填參數收它。
  - `modules`:這一行全部守衛測試的模組清單(`_choice_line_modules`,傳這一行的守衛測試順序),每項兩格 `[模組資料夾, 指令短雜湊]`;是空的就不寫這一鍵。它不看判定是哪一組交回的:只要這一行有任何一支守衛測試在模組組就寫,哪怕殺掉它的測試在無模組組、或這一筆是依覆蓋判的存活、或是跑不出結果。原因:讀舊帳時要拿它跟「這一行現在的模組清單」比(〈選擇點端〉舊帳),兩邊必須是同一個算法。人裁寫的那一筆不帶 `modules`(人裁只知道自己綁的那一支測試,不知道這一行全部的守衛測試;它寫的是殺掉列,讀舊帳時不看這一欄)。
- run 那一筆(`_choice_kill_report` 組):`merge_unclean`、`merge_off`、`merge_trips`、`merge_reopen`、`merge_init_off`、`merge_isolated` 六個既有欄位(都是 {平台名: …})只放無模組組,組的時候從 `_KillMerge` 對應那幾本裡只取第二格是 None 的那幾組、鍵寫成組鍵的第一格。模組組放一個新欄位 `module_groups`:清單,每項 `{"platform", "module"}` 再加上那一組在六個欄位裡「有值」的那幾個(鍵名同上、值的形狀同那個欄位裡單一平台的值,例如 `merge_off` 是原因字串、`merge_trips` 是次數);依 `_kill_gkey_sort` 排;沒有模組組就不寫這一鍵。`merge_tripped`(整次一個布林)不變。另多一個整數欄位 `cross_left`:這次因截斷而沒到齊的跨組行數(〈選擇點端〉截斷時點名那份清單的長度),大於 0 才寫;平行時各子程序的 run 那筆各記自己的。這是設計審 r2 唯一准加的帳欄位:沒有它,「同一行連著幾次因時限沒到齊」只印在終端、帳上數不到,〈不做〉半份落盤那一條的回頭條件永遠不會被觸發。
- 型別表與縮帳:治理帳事件的型別表加 `killing_module`(字串)、`modules`(清單)、`module_merge_kind`(清單)、`module_groups`(清單)、`cross_left`(整數)五列。一筆太大要縮的時候(`_gate_event_fit` 只丟呼叫端點名的清單欄):新欄位都不列進可丟的清單——判定事件照舊只丟 `aborted`,run 事件照舊只丟它原本那一欄;還超過就照寫(寫入端沒有硬上限,這是既有行為)。理由:`modules` 是讀舊帳要比的,丟了會判錯;`module_merge_kind` 與 `module_groups` 沒有判定類的讀端、只供人看與回頭條件數,但它們的長度上限是組數,丟了省不了多少、卻讓「這一組怎麼了」的紀錄不完整。讀端因此不會遇到被截過的模組欄位。
- 抽查、可達、無效壞法、感染觀測四種事件:它們的鍵是「檔加行指紋」,抽查那筆的 `killing_test` 照舊是「平台:測試名」,這批不加欄位。
- 讀端:治理帳的統計(`lumos gov --stats`)對選擇點事件是照白名單取欄位,新欄位不在白名單裡、被丟掉,不出錯;型別檢查只查型別表裡認得的鍵。這批只動一處讀端:`_gov_choice_count_verdict` 做「依列號統計」時,現在把原因是「基準不綠沒跑」的跑不出結果排除(不是壞法的錯);原因以 `_MODULE_CMDS_TAG` 開頭的跑不出結果(同名、表的問題、索引不完整、分組不一致)同樣不是壞法的錯,加進同一個排除。跑不出結果的原因分類那一欄照既有寫法取冒號前那一段,會自動多出「模組指令表」一類,不用改。報表要不要分模組統計,不在這批。
- 舊帳相容:沒有新欄位的舊列,判法見〈選擇點端〉舊帳那一條。
- 平行子程序:每個子程序各寫各的判定事件(本來就是),新欄位照上面的規則各自帶;父程序彙總對數字照舊相加,不合併 `module_groups`(各子程序的 run 那筆各自帶自己跑到的組、各記自己的 `cross_left`);父程序唯一多接的是印提示用的那份跨組清單(〈選擇點端〉截斷時點名)。

### 人裁(範圍 5)

- 取「這支測試實際會用的平台資料」:新增 `_situation_rule_test_entry(平台設定, 平台名, 測試名, 快取)`,回三格(平台資料, 模組資料夾或 None, 拒絕的原因或 None)。先看平台的表有沒有錯(有錯直接回原因);再叫 `_kill_module_group`:分到模組就回 `_platform_module_entry` 那一份與模組資料夾;沒有模組回平台資料與 None;同名跨模組回原因。人裁用的平台設定本來就是 `_guard_kill_cfg` 載入的那一份(跟引擎同一支取根函式),所以事前檢查與引擎同源。
- 情境段那條路(`_situation_rule_platform`):現在只看預設平台、不知道是哪支測試。改成把 `--test` 的值傳進來,用上面那支取資料;Android 任務檢查帶 `module=`。
- 選擇點那條路(`_situation_rule_test_platform` 與 `_situation_rule_platform_for`):同樣改用上面那支,平台是 `--test` 的平台。
- 兩條路的拒絕(都在叫引擎之前,經 `_situation_rule_say` 印到標準錯誤、前面有固定的 `擋下:`,結束碼 2,計劃不動、殺傷力不跑;下面是 `擋下:` 之後的字):
  - 表有錯:`模組指令表:平台 <平台> 的 module_cmds 有錯——<載入時那句錯誤>;殺傷力沒跑,計劃沒動`。
  - 同名跨模組:`_kill_module_group` 給的原因(本身以 `模組指令表:` 開頭),後面接 `;殺傷力沒跑,計劃沒動`。
- 殺傷力本身:人裁交給引擎的臨時配方不變(不帶 `module`);引擎因範圍 1 自己分到模組組、用模組指令量基準與跑壞法。
- 模組從哪裡來(只認一個來源):人裁讀的是引擎交回的 `result_out["rows"]`;這批讓那一列在結果列有 `module` 時多帶 `module`(〈組鍵〉)。`_situation_rule_kill` 回的那一列因此帶著引擎實際用的模組;`_situation_rule_point` 寫治理帳的那一筆,`killing_test` 維持「平台:測試名」(`_choice_test_key`),那一列有 `module` 時多帶 `killing_module`,沒有就不帶。事前檢查用 `_situation_rule_test_entry` 算出的模組只拿來選要檢查的指令與印訊息,不寫進帳。這一欄記錯了怎麼辦見〈實務隱患〉不可逆那一條。
- 拿掉空窗期提示:刪 `_SITUATION_RULE_MODULE_GAP_HINT`、`_SITUATION_RULE_MODULE_GAP_ADVICE` 兩句常數與 `_situation_rule_module_gap`;`_situation_rule_kill` 裡算它、印它的那一段拿掉。
- 下一步建議(`_situation_rule_kill_advice`):簽名改回只收結果列一個參數。多一個分支放在最前面:判定是錯誤、而且說明以 `_MODULE_CMDS_TAG` 開頭時,回新的固定句 `_SITUATION_RULE_MODULE_TABLE_ADVICE`:`照上面那句修模組指令表,或把同名的測試改名;修好、提交後再跑`。這是保底:事前檢查已經擋掉表有錯與同名,只有事前檢查之後、引擎分組之前專案被動過才會走到。其餘分支逐字不變。
- 既有測試要翻的見〈既有測試要翻的清單〉。

### 既有測試要翻的清單(範圍 1、3、5)

設計審 r2 整合席 F1 指出前一版只搜函式名,漏掉直接摸內部狀態的測試,這一節重做。這份清單決定實作時要簽多大的測試基準變更。

搜法(2026-12-16,在測試總檔):搜對這幾個物件的屬性與建構參數的使用——`mg.plats`、`.plats[`、`.plats ==`、`.survived`、`.kinds[`、`.isolated`、`.trips`、`.streak`、`.hang_streak`、`.cool`、`.reopen`、`.unclean`、`.init_off`、`.whys`、`.on_swap(`、`.on_prep(`、`.recipes_of(`、`plan_of[`、`"plats":`、`"cov":`、`_KillPrep(`、`_KillCompile(`、`_KillCovBase(`、`_InfectPrep(`、`blob_of=`、`_choice_kill_compile_plats(`、`_cache_path(`、`SimpleNamespace(plat=`;另補三組——假現場把 `plat=` 寫在參數中間或先放進字典的(搜 `plat=`)、直接叫斷路器那四支的(`_kill_merge_breaker(`、`_kill_merge_off(`、`_kill_merge_trip(`、`_kill_merge_note_unclean(`)、經輔助函式間接造現場的(搜那幾支輔助函式的呼叫)。扣掉別的功能的同名片段,命中落在 56 個函式(48 支測試、8 支測試用的輔助函式)。逐支看過之後:

- 要改的:35 個函式——直接摸內部狀態或造假現場的 26 支測試與 6 支輔助函式(共 51 處),加上釘舊行為的 3 支(`t_guard_kill_module_cmd` 3 條、`t_platform_cmd_key` 一組條目、`t_cs_choice_fix4_wording` 1 條)。
- 命中但不用改的:24 個函式(22 支測試、2 支輔助函式),理由列在後面。
- 這些數字是讀測試原文數的,還沒有實作可以跑;實作時以「改完程式、不改測試先跑一次,紅的與下面清單逐支對」為準,對不上的記進實作紀錄。

假現場沒有 `gkey` 的問題定死:**測試全改,程式不留退路**。引擎交給各階段的現場資料一定有 `gkey` 與 `module`;程式讀 `c.gkey` 的地方不寫「沒有就退回 `c.plat`」(退路會變成第二種行為,而且讓漏改的測試安靜地走舊路)。測試裡凡是自己造現場(帶 `plat` 的 SimpleNamespace 或先組字典再轉)的地方一律加 `gkey=(平台名, None)` 與 `module=None`,不逐處判斷那條路徑讀不讀。大部分測試是經輔助函式造現場的,改輔助函式一處就涵蓋。

一、測試用的輔助函式(6 支、7 處):

| 函式 | 幾處 | 怎麼改 |
|---|---|---|
| `_ckm_ready_ctx` | 1 | 造的現場加 `gkey=("app", None)`、`module=None`(呼叫端用關鍵字換掉 `plat` 的,`gkey` 跟著給) |
| `_ckm_iso_base` | 1 | 造的現場(`plat="kotlin"`)加 `gkey`、`module` |
| `_ckcc_unit` | 2 | 現場(`plat="p"`)加 `gkey`、`module`;建 `_KillPrep` 時 `compile={"p"}` 改成 `{("p", None)}` |
| `_cki_site` | 1 | 現場(`plat="kotlin-junit"`)加 `gkey`、`module` |
| `_ckc_cb_stub` | 1 | 現場(`plat="kotlin-junit"`)加 `gkey`、`module`;假的準備物件那支 `_cache_path` 替身照舊收兩個位置參數,不用改 |
| `_cki_prep` | 1 | `_InfectPrep({"kotlin-junit": items}, …)` 的鍵改成 `("kotlin-junit", None)` |

二、自己造現場或自己建準備物件的測試(11 支、13 處):

| 測試 | 幾處 | 怎麼改 |
|---|---|---|
| `t_choice_kill_merge_cmd` | 1 | 現場用的那份字典(`plat="app"`)加 `gkey`、`module` |
| `t_choice_kill_merge_edges` | 1 | 同上 |
| `t_choice_kill_merge_events_cmd` | 2 | 兩個現場(`plat="kotlin"`)加 `gkey`、`module` |
| `t_choice_kill_merge_events_order` | 1 | 現場(`plat="kotlin"`)加 `gkey`、`module` |
| `t_choice_cov_partial_resume` | 2 | 現場加 `gkey`、`module`;`_KillPrep(…, {plat}, …)` 開覆蓋的集合改成 `{(plat, None)}`;`blob_of` 的鍵是測試鍵,不改 |
| `t_kill_revert_shared` | 1 | 現場(`plat="p"`)加 `gkey`、`module` |
| `t_kill_target_git_shared` | 1 | 同上 |
| `t_kill_mtime_settle_shared` | 1 | 同上 |
| `t_choice_infect_instrument_check` | 1 | 自己建的 `_InfectPrep({"kotlin-junit": its}, …)` 鍵改組鍵 |
| `t_choice_infect_eligible` | 1 | 自己建的 `_InfectPrep({q: [it]}, …)` 鍵改 `(q, None)` |
| `t_choice_infect_crlf_apply` | 1 | 自己建的 `_InfectPrep({"kotlin-junit": [it]}, …)` 鍵改組鍵 |

三、以平台名字串當鍵去設或去斷言內部狀態的測試(15 支、31 處):

| 測試 | 幾處 | 怎麼改 |
|---|---|---|
| `t_choice_kill_merge_interrupt` | 1 | 手造的那一行 `"plats": {"app"}` 改成 `{("app", None)}` |
| `t_choice_kill_merge_multi_platform` | 2 | 手造的 `plats` 改成組鍵的集合;`merge.survived.setdefault(p, …)` 的鍵改 `(p, None)` |
| `t_choice_kill_merge_ledger_counts` | 2 | 手造的 `plats`(`{"kotlin-junit"}`)與 `merge.survived.setdefault("kotlin-junit", …)` 改組鍵 |
| `t_choice_kill_merge_no_lane_chunk` | 2 | 同一條斷言裡兩個 `mg.survived.get("kotlin-junit", set())` 改組鍵(見下面「永遠為真」) |
| `t_choice_kill_merge_hang_breaker` | 6 | 四處 `mg.plats["kotlin"]`(兩處設值、兩處斷言)改 `mg.plats[("kotlin", None)]`;兩處 `_kill_merge_breaker(mg, "kotlin", …)` 第二個參數改組鍵 |
| `t_choice_kill_merge_budget_hint` | 3 | 兩條 `mg.plats == {"app": …}` 的鍵改 `("app", None)`;手造的 `"plats": {"app"}` 改組鍵。`mg.plats == {}` 那一條不用改 |
| `t_choice_kill_merge_need_counts_uncached` | 1 | `mg.plats == {"app": (False, "時限不夠")}` 的鍵改組鍵 |
| `t_choice_kill_merge_need_message_missing` | 1 | `mg.plats == {"app": (False, "基準量不齊")}` 的鍵改組鍵 |
| `t_choice_kill_merge_event_fields` | 2 | 手造的 `"plats": {"app", "lib"}` 改組鍵;`merge.kinds[("app", loc)]` 改 `merge.kinds[(("app", None), loc)]`。斷言帳上 `merge_kind` 是 {平台名: 種類} 的那幾條不用改(寫帳時取第一格) |
| `t_choice_kill_merge_off_reasons` | 4 | 四條 `mg.plats == {…}` 的鍵改組鍵(`app`、`lib`、`kotlin-junit`);比對標準錯誤 `⚠ app:這次不合併(…)` 的那幾條不用改(無模組組的標籤就是平台名) |
| `t_choice_kill_merge_isolate_failing` | 2 | `mg.isolated == {"kotlin": …}` 與 `mg.plats.get("kotlin")` 的鍵改組鍵;`mg.isolated == {}` 兩條不用改 |
| `t_choice_kill_merge_isolate_solo` | 1 | `"g2" not in mg.survived.get("kotlin-junit", set())` 改組鍵(見下面「永遠為真」) |
| `t_csharp_lab_fixes2_merge_msg` | 1 | `mg.plats == {plat: (False, "指令形狀不支援")}` 的鍵改 `(plat, None)` |
| `t_choice_compile_swap_keeps_other_plat` | 2 | 手造的 `"plats": {"app", "lib"}` 改組鍵;`kr.on_swap("lib", loc, …)` 改 `kr.on_swap(("lib", None), loc, …)` |
| `t_cs_choice_method_segment` | 1 | `"api" not in (got or set())` 改組鍵並補正向對照(見下面「永遠為真」) |

四、不會紅、但斷言會變成永遠為真的(要改才保有殺傷力;已算在上面的處數裡):

- `t_cs_choice_method_segment`:`_choice_kill_compile_plats` 回的集合元素變成組鍵之後,`"api" not in 集合` 對任何內容都成立。改成 `("api", None) not in got`,並加一條正向對照:同一次呼叫裡該開合批編譯的那個平台 `("android", None) in got`(集合裡查得到東西,才證明「不在」不是因為鍵的形狀不對)。
- `t_choice_kill_merge_isolate_solo`:`"g2" not in mg.survived.get("kotlin-junit", set())` 用舊鍵查不到東西、永遠成立,整條斷言剩下前半。改鍵,並加正向對照:同一個鍵底下查得到快篩真的判存活的那個壞法(那支測試裡有就用它;沒有就斷言這個鍵存在於 `mg.survived`)。
- `t_choice_kill_merge_no_lane_chunk`:同一條裡 `"g2" not in …` 會變成永遠為真,`"g1" in …` 會紅,所以整條會紅、不會漏;兩個鍵一起改。
- 通則:實作時搜 `not in mg.`、`.get("` 接平台名、`== {}` 這三種寫法再掃一次;凡是「查不到就成立」的斷言,旁邊要有一條同鍵查得到的對照。

五、釘舊行為、要照新行為翻的(3 支,前一版已列):

- `t_guard_kill_module_cmd`:三條要翻——「帶選擇點來源標記、臨時配方綁 moneyOnly → 用平台指令跑、結果列沒有 module」「帶臨時配方、不帶來源標記(人裁的呼叫法)→ 同樣用平台指令跑、帳本列沒有 module」改成用模組指令跑、列帶 `module`;「表有錯時,選擇點借這支函式跑的臨時配方不看表的錯(照舊用平台指令跑)」改成臨時配方同樣各記一列錯誤、不量基準、不開隔離樹。
- `t_platform_cmd_key`:釘空窗期提示的那一組整組刪——取 `_situation_rule_module_gap` 來測的各條、`_situation_rule_kill_advice` 帶 `module_gap=` 的三條、兩句常數字樣的兩條、主程式原文裡 `_situation_rule_module_gap(` 只出現一次的那條、實跑人裁看到提示與「不要為此改 run_cmd」的那幾條。`_platform_cmd_key` 本身的條目留著。
- `t_cs_choice_fix4_wording`:有一條用字串比對釘著主程式原文含 `_situation_rule_kill_advice(r0, module_gap=gap)`;改成比對 `_situation_rule_kill_advice(r0)`。

六、命中但不用改的(24 個函式):

- 經輔助函式造現場、自己不碰鍵的(改輔助函式就涵蓋,20 個):`_ckm_need_ready`、`t_choice_cov_name_check`、`t_choice_cov_rerun_edges`、`t_choice_cov_base_read_rejects`、`t_choice_compile_probe_split`、`t_choice_compile_units_guards`、`t_choice_compile_probe_rotate`、`t_choice_compile_suspect_same_file`、`t_choice_compile_suspect_cap`、`t_choice_infect_classify`、`t_choice_infect_compile_drop`、`t_choice_infect_window`、`t_choice_infect_halt`、`t_choice_infect_apply_out_of_time`、`t_choice_infect_too_many_suspects`、`t_choice_infect_control_red`、`t_choice_infect_target_fence`、`t_cs_choice_newlines`、`_cki_p`、`t_choice_infect_node_multiline`。後兩個與 `t_choice_infect_tests_pick` 用平台名當假 `cov` 的鍵去叫 `_choice_infect_tests`、`_choice_infect_elig`:這兩支純函式的「測試鍵對到組鍵」是選填參數,不給時照舊用平台名(〈選擇點端〉感染觀測),所以這些呼叫不變;這個選填參數是純函式的預設值,不是現場資料的退路。
- `t_choice_infect_tests_pick`:同上,不用改。
- `t_choice_kill_same_name_two_platforms`:手造的那一行沒有 `plats`,判定走 `on_row`,不碰組鍵。
- `t_choice_cov_src_pkgs_edges`:建 `_KillPrep` 時開覆蓋的集合是空的。
- `t_cs_choice_guard_same_lang_judge`:命中的是另一個類別自己的 `plan_of`,不相干。

七、另外兩類,實作時搜了再定(數不在上面):

- `t_choice_kill_timeout_gradle_hint`:照 `_choice_timeout_gradle(平台設定, 平台名)` 兩個位置參數呼叫;這批保留這個簽名、只加選填參數,不用翻,列在這裡是提醒實作時不要改掉位置參數。`_choice_kill_pick`、`_choice_merge_results_dir` 在既有測試裡也是照位置參數直接呼叫,這批只加選填參數。
- 共用工作樹與未提交警告:在測試總檔搜數隔離樹次數的(`_isolated_worktree`、`worktree add`、`_KILL_WT_LIVE`)與釘未提交警告那一句的(`有未提交變更`)條目,逐條確認;只有「同一個平台多個組」與「只有簿記檔沒提交」兩種情境的預期會變。另有用字串比對釘主程式原文的測試(改到的那幾段原文若被釘住會紅),跑子集時一併看。搜到要翻的記進實作紀錄,並在簽測試基準變更時一起列。

### 不用改的三處與平行(範圍 6)

- `lumos choice-points`、推送前規格閘的選擇點判定(`_choice_push_judge_round`)、`lumos code-loop pass` 的選擇點預判(`_codeloop_pass_choice`,它模擬推送那一圈):三處只挑行、讀帳、判擋不擋,不讀測試指令、不跑測試。這批不改它們;用一條測試釘住「同一份帳、有表與沒表的設定,三處的輸出與結束碼相同」。
- 它們讀帳時會讀到帶新欄位的列:三處只取自己認得的欄位,多出來的欄位不影響(同一條測試用一筆帶 `killing_module`、`modules`、`module_merge_kind` 的列釘住)。
- 平行:父程序依行輪流分給子程序,每個子程序是帶 `--only` 的完整 choice-kill,自己載入設定、自己分組。同一行的所有測試都在同一個子程序裡,所以一行的各組不會被拆到兩個子程序。每個子程序各開自己的樹、各付自己的固定成本(〈成本〉)。測試釘住:同一批行,單一程序與兩個子程序跑出來的每行判定、`killing_test`、`killing_module` 相同。

### 沒寫表的專案不變怎麼釘(範圍 1 到 5;S6)

S6 是「維持既有行為」的條款,不進預期值表;它的測試(`t_choice_kill_no_table_same`)照下面寫:

- 對照怎麼來:動任何程式之前,先在沒改過的程式上,用一份沒寫表的兩平台設定與固定的一批改動(含一行殺掉、一行存活、一行基準不綠),跑 `lumos choice-kill`、`lumos situation-rule` 與 `lumos guard kill --json` 各一次,把正規化後的結果以字面值寫進測試。改完再跑同一批,逐項比。那份字面值之後不准為了讓測試過而改;真的要改(例如別的計劃改了輸出)要在實作紀錄寫原因。
- 比哪些:每行的判定、標準輸出與標準錯誤、治理帳每一筆的鍵與值、殺傷力帳本每一列、`--json` 的輸出、交回呼叫端的結果列、續跑快取的檔名。
- 比之前正規化哪些:`ts`、`commit`、`head_sha`、`token`、`run_id`、`attempt_id`、名字以 `secs` 結尾的欄位、輸出裡的秒數與暫存資料夾路徑。實作時把組事件與組帳本列的幾支函式逐欄對過,還有別的每次不同的欄位就補進清單並記進實作紀錄。
- 唯一的例外:只有簿記檔沒提交時,引擎不再印未提交警告(S9)。選擇點寫過治理帳之後接著跑人裁時,人裁的輸出會少這一句。測試在這一點上明寫:對照的字面值裡拿掉這一句,並另加一條斷言「人裁的輸出不出現 `有未提交變更`」;其餘逐字比。
- 不讀檔:把走測試檔建索引的函式換成一叫就丟錯的替身,叫引擎跑一條臨時配方,要照常跑完(沒有表的平台分組時不建索引、不讀檔)。
- 開樹與收樹:沒寫表的兩平台設定,臨時配方三條、平台交錯(甲、乙、甲;甲的兩條在同一組),記下開樹與收樹的先後:每個平台各開一棵,前一棵收掉之後才開下一棵,任何時刻開著的不超過一棵(跟改之前相同)。
- 依覆蓋判存活的捷徑對既有的預先錯誤列不變:沒寫表的設定並開覆蓋,一行的守衛測試有一支的檔不在平台的 repo、其餘的覆蓋分類是沒有測試經過,照舊記一筆依覆蓋判的存活(`via` 是 `cov`)。這一條釘的是「新加的那一道只認模組指令表的拒絕」。

### 問題單 13 點處置(範圍 7)

| 點 | 內容(一句) | 處置 | 怎麼做或為什麼不做 |
|---|---|---|---|
| 1 | 模組資料夾能進不能列,測試不進索引,安靜改用平台指令 | 這批修 | 見下面〈索引不完整〉 |
| 2 | 鍵的路徑是繞圈的符號連結,訊息講成沒有建置檔 | 這批不修 | 屬載入時檢查表的函式(`_module_cmds_check` 一組),這批不動;結果是擋下(表有錯),只是原因講得不準,不會放行錯的東西 |
| 3 | 建置檔是連結、目標進不去,訊息不準 | 這批不修 | 同第 2 點 |
| 4 | 鍵含控制字元,訊息印出來看不出是哪個字 | 這批不修 | 同第 2 點;消毒函式是全檔共用的,改它的印法波及面大 |
| 5 | 上層資料夾能進不能列時擋下,探測函式的說明寫得像都放行 | 這批不修 | 行為是設計內的,要改的只有函式說明文字;這批不動那支函式,不為一句說明開它 |
| 6 | 平台根是相對路徑、工作目錄被刪,取絕對路徑丟例外穿出去 | 這批修 | 見下面〈取不到絕對路徑〉;選擇點一次最長跑三十分鐘、中途建樹拆樹,比合約測試閘更容易碰到 |
| 7 | (已處理) | 已處理 | 2026-12-16 實驗專案實跑做完時已改 |
| 8 | 兩處各自判斷空白類字元,沒有互相註明 | 這批不修 | 純整理,沒有行為差異;兩處都不是這批動到的函式 |
| 9 | 「沒有這個檔」的錯誤碼容忍三處各一套 | 這批不修 | 同第 8 點;統一入口要逐處確認各自的預設為什麼不同,值得單獨一份改動 |
| 10 | 看不出測試實際用了哪條指令、屬於哪個模組 | 這批修一半 | 選擇點這一側:治理帳多模組欄位、開跑印分組說明(〈治理帳〉與〈選擇點端〉)。合約測試閘那一側(文字、JSON、治理帳)不修:要動合約測試閘的輸出形狀,不是這批的函式 |
| 11 | 表有錯時合約測試閘的訊息開頭不準、只點名一支、硬擋欄記否 | 這批不修 | 屬合約測試閘外層;這批新寫的兩句表有錯訊息(選擇點、人裁)照實寫「沒跑」、點名平台,不重蹈 |
| 12 | 綁定測試紅時明細把「找不到符合的測試」截掉 | 這批不修 | 屬合約測試閘的截法。選擇點與人裁的摘錄走殺傷力驗證自己的摘錄;它有沒有同樣的問題,S11 實跑時用一支故意寫錯模組指令的測試看一次,結果記進驗證紀錄 |
| 13 | 工作目錄只有治理帳改過也警告有未提交變更 | 這批修 | 見下面〈只有簿記檔改過〉;選擇點每跑一行就寫治理帳、接著人裁再叫引擎,比一般殺傷力驗證更常碰到 |

不修的各點(2、3、4、5、8、9、11、12,與 10 的合約測試閘那一側)留在問題單,問題單那一行回頭條件的收法見〈筆記與說明同步清單〉。

- 索引不完整(第 1 點):`_walk_test_files` 多一個選填參數 `on_error=None`,原樣交給 `os.walk` 的 `onerror`(現在沒給,列不出的資料夾被安靜跳過);不給時行為不變。`_platform_name_files` 多一個選填參數把它往下傳。共用查法替有表的平台建索引時(`_module_cmd_items` 裡,經 `_ModuleCmdCache`)傳一個收集器,把列不出來的資料夾記在快取上(`_ModuleCmdCache` 多一本 `gaps`:跟 `index` 同一個鍵 → 列不出的資料夾相對路徑清單)。之後查一支測試時:
  - 那個平台的 `gaps` 是空的:照舊。
  - 不是空的,而且這支測試名不在索引裡:不退回平台指令,回錯誤 `平台 <平台> 底下有資料夾列不出來(<前幾個資料夾>),測試檔的索引不完整,分不出測試 <名字> 在哪個模組;請修好資料夾權限`。呼叫端照既有「共用查法回錯誤」的處理:合約測試閘判證不出、殺傷力驗證記錯誤列、選擇點記跑不出結果、人裁事前拒絕。
  - 不是空的,而這支測試名在索引裡:照索引回(用查得到的那幾份)。殘留:列不出的資料夾裡若還有一份同名測試,同名跨模組的檢查看不到它;接受,理由是那一份本來就沒有人讀得到、Gradle 自己也跑不到它。
  - 只有有表的平台會傳收集器;沒有表的平台不建這份索引,行為不變。
- 取不到絕對路徑(第 6 點):共用查法組索引快取鍵時取平台根的絕對路徑;工作目錄不在了會丟 `OSError`。在 `_module_cmd_items` 取鍵的那一處接住,回錯誤 `平台 <平台> 的平台根取不到絕對路徑(工作目錄不在了?);這支測試這次判不出用哪條指令`。只接 `OSError`;呼叫端的處理同上一條。
- 只有簿記檔改過(第 13 點):`cmd_guard_kill` 查未提交變更的那一處,現在是自己對平台根跑 `git status --porcelain`、讀原文(而且先對整段輸出去頭尾空白,第一行的狀態欄會被吃掉一格,原文沒辦法可靠地比路徑)。改成叫專案既有的 `_dirty_non_bookkeeping(平台根, untracked=True)`:回的清單不是空的才印警告,句子不變。不另寫比對。這支函式的家是 [[Systems/代碼審修正關卡]];修正關卡、規格閘補跑紅的警告、人裁與選擇點開跑前的檢查已經共用它,它的說明寫的就是同一個症狀(實地跑第一次就被治理帳洗版)。細節:
  - 傳哪個根:這一組的平台根(跟現在查的是同一個資料夾)。平台根可能在另一個 repo(多平台各自一個 repo),警告講的本來就是「這個平台的 repo 有沒有沒提交的東西」。
  - 沒被追蹤的檔照算(`untracked=True`):現在的寫法就會把沒追蹤的檔算進去,這一點不改。
  - 扣掉的是整份簿記清單(`_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS`:治理帳、用量帳、殺傷力帳本、簽核帳、代碼審與設計審的留痕資料夾等),不是只有治理帳一支。理由:這些都是工具自己一直在寫的檔,只有它們沒提交不代表「配方或測試還沒提交」;同一個症狀用同一個判法,不開第二套清單。代價有兩個:留痕資料夾裡有沒提交的檔時不再提醒(那些檔不影響殺傷力的結果);以及簿記資料夾的比對要 git 回的路徑落在清單那一層或更深——留痕資料夾的上層(`governance/`)整個都還沒有任何已追蹤的檔時,git 對沒追蹤的東西只回一行上層資料夾的路徑,對不上清單、不會被扣,警告照印(這支函式既有的限制;剛建好、一次都沒提交過留痕的專案會碰到)。
  - 路徑怎麼對:這支函式拿到的路徑相對於「平台根所在 repo 的最上層」,簿記清單寫的也是相對 repo 最上層的固定路徑。知識庫放在 repo 子資料夾的佈局,治理帳的實際路徑多一段前綴、對不上清單,警告照印;這是這支函式既有的限制(其他呼叫端相同),這批不改它,也不在引擎這一側補前綴。
  - 查不到(git 跑不起來或超過這支函式既有的時間上限,回 None):當成沒有、不印(現在的寫法在 git 跑不起來時也不印)。
  - 誰看得到這句:選擇點主流程叫引擎時標準輸出被收起來,這句本來就看不到;看得到的是人裁與一般殺傷力驗證。選擇點與人裁在叫引擎之前已經用同一支函式查過知識庫所在的 repo、不乾淨就擋,所以改完之後,這兩條路上引擎這句警告只在「平台根在另一個 repo」或「有沒被追蹤的檔」時才會出現。

### 成本(範圍 1、2、3)

- 總時限不變:`lumos choice-kill` 一次的總時限是 `_CHOICE_MAX_SECONDS`(1800 秒),到了就停在配方之間,沒跑到的行算沒跑、下次再跑。這批不為模組加時限。
- 走訪順序:引擎照配方第一次出現的順序走訪各組(分組字典的插入序),不是照組鍵排序;這批不改這個順序(改了的話,沒寫表的多平台專案順序會跟著變)。選擇點交給引擎的配方是照待跑的行的順序組的,所以哪一組先跑取決於待跑的行怎麼排。時限到的時候,還沒輪到的組的行這次沒有判定。
- 改之前的算法(每組一棵新樹;設計審 r1 資源併發席指出):量測([[Verification/Android多模組實驗專案實跑基線]])是新樹第一次跑單支測試 34.3 秒(重用常駐程序)到 52.1 秒(含新開常駐程序),每格只量一次。每組都付一次的話:10 組約 343 到 521 秒,佔總時限 19% 到 29%;30 組(`_CHOICE_MAX_MUTANTS` 是 30,每個壞法各落在不同模組的最壞情形)約 1029 到 1563 秒,佔 57% 到 87%,還沒算基準與壞法本身。所以改成共用工作樹。
- 共用工作樹之後,一次引擎呼叫的固定成本:
  - 每個平台付一次「新樹從頭建置」:34.3 到 52.1 秒。
  - 之後每一組還要付的,逐項:
    - Gradle 設定階段:每次呼叫都有(官方文件:設定階段不管跑哪個任務都會執行),含在下面每一次呼叫的秒數裡。
    - 那個模組第一次編譯:樹裡還沒有這個模組的產物時,要編它自己與還沒編過的相依模組。另外,前一組最後一個壞法改過的那個模組,還原之後要重編一次(樹裡留著的產物是照壞法編的,原始碼還原後輸入變了);後一組的模組若相依它,這一次重編就算在後一組頭上。這兩項都沒有量過;上界是一次從頭建置。
    - 單支基準:每支守衛測試一次。程式的保守單價是 10 秒(`_CHOICE_MERGE_UNIT_SECS`;實驗專案在同一棵樹裡一次約 5 到 6 秒)。
    - 逐測試覆蓋:開了覆蓋的組,覆蓋跟單支基準是同一次呼叫,另加一次分析呼叫。
    - 合批編譯檢查:開了的組每批一次編譯呼叫,受編譯預算限制(總時限的四分之一,跨組共用一個總額);組多時後面的組可能分不到預算、退回不做(既有的退回)。
    - 合併基準:快篩啟動的組一次。
  - 估算(每組一支守衛測試、單價用保守的 10 秒、上面「那個模組第一次編譯」與「前一組還原後重編」兩項都當成 0):10 組約 52.1+9×10=142 秒,佔總時限約 8%;30 組約 52.1+29×10=342 秒,佔約 19%。8% 與 19% 是不含這兩項的最小值,不是預期值(設計審 r2 資源併發席 F1:前一版把「相依模組已編好」當理由,漏了還原後要重編)。S11 實跑時量一次、回頭校正(回頭條件見〈實務隱患〉),量測口徑:在同一棵樹裡,前一組已經跑過至少一個壞法並還原之後,換到另一個模組跑第一支單支基準的秒數;不是在乾淨建好的樹上量。上界是每組都跟從頭建置一樣貴,也就是改之前的數字。
  - 感染觀測那一次是另一次引擎呼叫:有存活的壞法要觀測時,每個平台再付一次從頭建置(34.3 到 52.1 秒),不是每組一次。它的兩個上限是整次呼叫共用的、不按組歸零:合併呼叫最多 6 次(`_CHOICE_INFECT_CALLS_MAX`)、時窗 600 秒(`_CHOICE_INFECT_MAX_SECS`)。存活的壞法分散在很多模組組時,一組至少用掉一次呼叫,排在後面的組會因次數或時窗用完而記成沒觀測。這不影響擋不擋(觀測只是存活列的補充說明),這批不調這兩個上限;回頭條件見〈實務隱患〉。
- 平行:每個子程序是一次完整的執行,各付自己的固定成本(每個平台一次從頭建置、自己碰到的每一組的上列各項),也各做自己的測試檔索引掃描(開跑前算組鍵一次、主引擎一次、感染觀測那一次一次;只有有表的平台會掃)。同一時間開著的樹數是各子程序的數字加起來(每個子程序最多是它碰到的平台數;〈共用工作樹〉)。平行分攤的是壞法本身的時間,不分攤固定成本。開跑前算組鍵的那次掃描發生在計時起點之前,不算進總時限。
- 磁碟:一棵樹活到那個平台的最後一個組跑完,佔的是「一份原始碼加各組用到的模組的建置產物聯集加累積的覆蓋資料檔」;以前每組一棵、跑完就丟,同時只佔一組的量。平行時乘上子程序數,平台交錯時再乘上同時開著的樹數。沒有量過:S11 實跑時記共用樹收掉前的大小(`du -sh` 樹的路徑),跟單組跑完時的大小對照。
- 組多到固定成本吃掉總時限時,使用者看到的是收尾那句既有的「還有 N 個沒跑(--max-mutants …、--max-seconds …),再跑一次 lumos choice-kill」;有跨組沒到齊的行時,緊接著另有點名那幾行的提示(〈選擇點端〉),run 那筆記下行數。出口:調大 `--max-seconds`,或照提示用 `--only <檔>:<行>` 一次跑一行。已經判成殺掉或存活的行下次不重跑,所以每跑一次、待跑的行會變少。
- 不開 Gradle 建置快取、不設模組組數上限、不做半份結果落盤:見〈不做〉。

### 筆記與說明同步清單(範圍 8)

實作完成、`t_choice_kill_module_cmd` 存在之後,下面每一處都要改到(S10 逐處核對)。引號裡是 2026-12-16 在各檔搜到的現況字樣,用來找位置。

- 四行綁 `t_choice_kill_module_cmd` 的回頭條件:
  - [[Systems/test-profile-multiplatform]]:
    - 刪正文講「選擇點流程…與情境題人裁…只用平台的 `run_cmd`」的那個小節(含「後半做完之前先不要改成表」那一條)。
    - 摘要那行「模組指令表寫錯不丟例外…」的 WHY,與正文「用到這個平台的四條路各自處理…別的平台照常」那一條:補上選擇點與人裁兩條路,並把「別的平台照常」改準——合約測試閘、規格閘、修正關卡、一般殺傷力驗證是別的平台照常;選擇點是開跑前整次擋下(這次要跑的守衛測試所屬的平台有一個表有錯就擋),人裁是事前拒絕。
    - 那一行回頭條件加 `[closed:日期 選擇點與人裁已依模組換指令]`。
  - [[Systems/guard-kill]]:
    - 改正文〈依模組選指令(模組指令表)〉裡「只有筆記登記的配方會依模組分」那一段(改成臨時配方也分、配方自帶的模組欄不採)。
    - 摘要那行「選擇點流程與人裁借這支函式跑臨時配方時不依模組分組…」的 WHY 改寫成現況,綁的測試留著(`t_guard_kill_module_cmd`,它那三條已翻)。
    - 摘要那行講「寫檔與還原的兩步各只有一份」的 WHY 裡「多平台換候選只清這個平台組的列」一句,改成「換候選只清這一組(平台加模組)的列」。
    - 補三段:組鍵的形狀與兩支小函式;共用工作樹(同一個平台的各組共用一棵、沿用前用既有的簿記判法驗乾淨、收樹的時機、平台交錯時同時開著幾棵、為什麼用 `ExitStack`);未提交警告改用既有的簿記判法。
    - 正文〈依模組選指令(模組指令表)〉裡「分組鍵從『平台』變成『平台加模組資料夾』兩格,每組一棵隔離工作樹、各量各的基準」那一句:改成同一個平台的各組共用一棵、各量各的基準。
    - 正文〈--keep-worktree 留下的樹會變多〉整節重寫(標題一起改):留下的是每個平台一棵(中途換樹時多一棵),裡面混著各組的建置產物;結尾「不帶 `--keep-worktree` 時照舊跑完一組就拆掉那棵樹,同時存在的樹數不變」改成樹留到那個平台的最後一個組、平台交錯時同時不只一棵;清法那幾行指令留著。
    - 摘要講 `recipes_override` 的那行 WHY 裡「建隔離工作樹前清殘骸」:補一句共用之後殘留的那一棵比以前大、一般 `guard kill` 仍不清。
    - 那一行回頭條件加 `[closed:…]`。
  - [[Systems/棧別提問表態閘]]:刪摘要「人裁借殺傷力驗證跑、拿到基準不綠時自己查…」那行 WHY 與正文〈模組指令表的空窗期提示(暫時做法)〉一節;補人裁事前檢查改看實際指令的說明;那一行回頭條件加 `[closed:…]`。
  - [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]]:第 1、6、13 點與第 10 點的選擇點那一側標「已處理」並寫日期;那一行回頭條件加 `[closed:日期 第 1、6、13 點與第 10 點一半已修]`;另起一行新的回頭條件管剩下的各點:`REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 第 2、3、4、5、8、9、11、12 點與第 10 點的合約測試閘那一側:總路線收尾時逐點決定修或以「不修」結案`。
- 前半計劃([[Projects/多模組依模組選測試指令_計劃]])〈實務隱患〉:
  - 結尾那行 2027-01-31 的回頭條件:加 `[closed:日期 後半計劃已開,範圍含拿掉空窗期提示]`(這一行在這份計劃建立時就可以收,不用等實作)。
  - 「前後半之間的不一致」那一條:原句不改,後面加一句帶日期的註記「後半已做,這一條不再成立」並連到這份計劃。
- [[Systems/規格閘]]:講選擇點治理帳欄位的幾行(`merge_kind`、`merge_why`、run 那筆的幾個 `merge_` 欄位)補上四個新欄位與「既有欄位只放無模組組」;補存活列多一個「模組清單相同才帶」的條件、開跑的分組說明、截斷時點名跨組的行。
- [[Systems/代碼審修正關卡]]:摘要講 `_dirty_non_bookkeeping` 的那行 WHY,共用它的呼叫端補上「殺傷力驗證的未提交警告」。這篇不列進 lands_in:這批沒有改那支函式,只是多一個呼叫端;記一句是讓之後改簿記清單的人知道殺傷力驗證也吃這份清單。
- [[Issues/多模組專案只能設一條測試指令]]:「現況…修了一半,這篇還開著」那一段改成現況;「後半做完之前先不要改成表」那一條刪掉;〈什麼條件算修好〉裡兩處「等後半」標已做到。
- [[Verification/多模組依模組選測試指令實驗專案實跑]]:「選擇點與人裁依模組換指令(第一批後半,還沒做)」那一條改成已做,並連到 S11 的驗證紀錄。
- [[Projects/Android多模組支援總路線_計劃]]:第一批後半那一項標完成、連到這份計劃與 S11 的驗證紀錄,那一項裡「有三行回頭條件綁著這個測試名」改成「四行」並補上問題單那一行([[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]]);根因三前兩處(結果資料夾、覆蓋資料檔)註明「表內模組已修、沒寫表的模組另外指定資料夾時仍在」。
- 說明文件:
  - lumos-project-notes skill 的 `reference.md`〈多模組專案依模組選測試指令〉:「誰會照表換指令」那一段補上選擇點與人裁;「表寫錯會怎樣」那一段的「別的平台照常」照上面 test-profile-multiplatform 那一條改準;「還沒做到的(選擇點與人裁仍只用平台的 `run_cmd`)」整段(含「這一半做完之前先不要改成表」)刪掉;「原本每個平台一組,現在每個『平台加模組』一組,各開一棵隔離工作樹、各量基準」那一句改成同一個平台的各組共用一棵;「`--keep-worktree` 每一組留一棵樹」那一條改成每個平台留一棵、裡面混著各組的產物。
  - `README.md` 與 `README.en.md` 已知問題那一條:「現在修了一半」「仍只用平台那一條」「這一半做完之前先不要改成表」(英文版是 `This is now half fixed` 那一句與其後講 `lumos choice-kill`、`lumos situation-rule` 的句子)改成現況。
- 其他地方:實作時在整個 repo(工具主程式的訊息、skills、兩份 README、圖譜的 Systems 與 Issues)搜下面的檢查詞,搜到的每一處記進實作紀錄。
- S10 的檢查詞(逐一搜;命中的每一處要嘛已改成現況,要嘛是計劃、驗證紀錄、審查卷證這類記當時狀況的歷史文件)。詞只挑會命中這件事的;括號裡是 2026-12-16 在工具主程式、skills、兩份 README、圖譜的 Systems、Issues、Verification 的命中(檔數/行數),實作後這些地方要歸零(主程式的兩個常數名連同測試一起刪):`空窗期提示`(3/6)、`還不會依模組換指令`(2/4)、`仍只用平台`(5/7)、`還沒做到的`(2/4)、`這一半做完之前`(2/2)、`後半做完之前`(2/2)、`等後半`(1/2)、`現在修了一半`(1/1)、`修了一半,這篇還開著`(1/1)、`half fixed`(1/1)、`第一批後半,還沒做`(1/1)、`MODULE_GAP`(2/5)、`module_gap`(2/9)、`每組一棵隔離工作樹`(1/1)、`各開一棵隔離工作樹`(1/1)、`每一組留一棵樹`(1/1)。前一版列的 `空窗`(12 檔 24 行,圖譜全庫加卷證 1573 行)與 `修了一半`(全庫加卷證 318 行)會命中大量不相干的筆記,已換成上面較長的詞(設計審 r2 整合席 F4)。

## 不做

- 不開 Gradle 建置快取:量到 `--build-cache` 約省一半([[Verification/Android多模組實驗專案實跑基線]],每格只量一次)。Gradle 文件說快取的鍵由任務的輸入算出來,改了原始碼就不會命中,所以文件並不支持「壞法編出來的產物被別次拿去用」這個擔心。這裡不開的理由是:不想讓殺傷力的判定依賴建置快取的正確性;代價是放棄這份加速。沒有做過實驗。使用者要用可以自己把 `--build-cache` 寫進指令(前半同一個決定)。共用工作樹之後,同一個平台裡各組已經靠同一棵樹的增量建置省掉大部分重複。回頭條件見〈實務隱患〉的 REVISIT。
- 不設模組組數上限:同一個程序裡各組依序跑,組多只會跑得久;同時開著的樹數最多是平台數(平台交錯時,〈共用工作樹〉),平行時再乘上子程序數,那個數由既有的平行份數規則決定——兩者都跟模組組數無關。總時限已經是上限,到了就停、下次續跑;組多到固定成本吃掉總時限時的出口見〈成本〉。設一個數字上限沒有依據(沒有量過真實專案)。回頭條件同上一條的 REVISIT。
- 不做「前一組的半份結果落盤」:一行跨兩組、被時限截斷時,前一組替它跑出來的列不留(〈選擇點端〉)。世界上有這種做法(StrykerJS 的增量模式被中斷時把已完成的部分結果寫進增量檔)。這裡先不加這個機制,最小解為什麼夠:共用工作樹之後固定成本下降,跨組的行比較跑得完;截斷時會點名這些行並給可照抄的 `--only` 指令,單獨跑一行只付那一行碰到的組;`--max-seconds` 可以調。加落盤要多一份「半份結果」的檔、它的過期規則、以及換候選時怎麼作廢,這些現在都沒有。回頭條件見〈實務隱患〉的 REVISIT:數 run 那筆的 `cross_left`(帳上數得到),同一批行連兩次沒到齊就改做。
- 不把隔離工作樹留到下一次引擎呼叫(感染觀測那一次重新開樹):樹的收尾綁在一次呼叫裡,中斷時的清理靠這一點;跨呼叫保留要另訂誰負責收。代價是感染觀測每個平台多一次從頭建置(〈成本〉)。回頭條件同第一條的 REVISIT(實跑量到感染觀測的建置佔比高再看)。
- 不改引擎走訪組的順序、不改合併快篩斷路器的門檻:前者改了會讓沒寫表的多平台專案順序跟著變;後者沒有實跑數據可以定新門檻(〈實務隱患〉)。
- 不做 KMP(Kotlin Multiplatform)的加速路徑:總路線已裁([[Projects/Android多模組支援總路線_計劃]]〈待使用者裁決〉d1)。KMP 模組的任務推不出形狀時照既有規則逐支跑,仍會依模組換指令。回頭條件跟著總路線那一項。
- 不用類別名分辨同名測試:測試名索引不記類別,要改索引的形狀(前半同一個決定)。同名跨模組在選擇點記跑不出結果、在人裁事前拒絕,出口是改名。回頭條件沿用前半計劃〈實務隱患〉那一行(問使用者碰過沒有)。
- 不做 C# 與其他語言:模組指令表只收 Gradle 的 profile(前半);C# 的專案結構走另一條總路線([[Projects/CSharp後端平移總路線_計劃]])。回頭條件:那條總路線提出「一個平台多條測試指令」的需求時另開計劃。
- 不擴充加速路徑認得的任務形狀(例如讓純 Kotlin 模組的 `test` 任務接上合批編譯、逐測試覆蓋與感染觀測):那是任務形狀的問題,不是選哪條指令的問題;接不上的那幾項照既有規則退回,結果正確只是慢(逐項見〈選擇點端〉加速路徑推形狀)。
- 不改治理帳的讀端報表(分模組統計):新欄位先寫進去,等有人要看再做。唯一動到的讀端是 `_gov_choice_count_verdict` 的一個排除條件(〈治理帳〉讀端)。
- 不修問題單第 2、3、4、5、8、9、11、12 點與第 10 點的合約測試閘那一側:理由逐點見〈問題單 13 點處置〉。
- 不讓選擇點在表有錯時「跑其他平台、只跳過壞的那個」:開跑前整次擋下(結束碼 2)。理由:表有錯是設定壞了,跟「指令沒有 `{method}`」同一類,現況就是整次擋;半跑半不跑的帳之後很難判讀。
- 不替共用工作樹加單獨的關閉開關(設計審 r2 回滾席 F3,附理由放行):理由見〈回退〉。
- 不調感染觀測的合併呼叫次數上限與時窗:它們是整次共用的,模組組多時後面的組會記沒觀測(〈成本〉);不影響擋不擋,調多少要有實跑數據。回頭條件見〈實務隱患〉的 REVISIT。
- 不改既有「檔不在平台的 repo」的守衛測試照樣走依覆蓋判存活的行為:沒寫表的專案也會碰到,改了違反 S6;另案(〈實務隱患〉)。

## 驗收條款

- [S1] 當設定寫了沒有錯的模組指令表、改到的行被表內模組的測試守著時,`lumos choice-kill` 應 用那個模組的指令量基準與跑壞法並判殺掉,判定事件的 `killing_test` 應 是「平台:測試名」、`killing_module` 應 是那個模組資料夾、`modules` 應 含那個模組與它那條指令的短雜湊;守衛測試在沒列進表的模組時 應 用平台的 `run_cmd`、事件 不應 有 `killing_module` 與 `modules`;引擎收到的臨時配方自帶 `module` 欄時 應 丟掉、以自己分組的結果為準,交回呼叫端的結果列 應 帶引擎分到的 `module`,交給逐列回呼的列 應 帶當前那一組的模組(取自組的標記);感染觀測那一次引擎呼叫 應 同樣依模組分組;任務是單純 `test` 的模組組 應 不做合批編譯、不接逐測試覆蓋、不觀測,合併快篩 應 照既有門檻照常啟動 [test:t_choice_kill_module_cmd] [scope:1,2,3,4]
- [S2] 當一行的守衛測試分到兩個模組組時,這一行 應 等兩組都交回覆蓋資料才判定(只到一組時 不應 寫判定);其中一組換候選時 應 只清那一組的列、另一組的列 應 留著;一組的合併快篩斷路器跳開時另一組的快篩 應 照常;一組只有一支守衛測試時那一組的快篩 不應 啟動;抽查判「殺掉它的測試在不在經過的測試裡」時 應 用組鍵的第一格組測試鍵;兩組的續跑快取檔名 應 不同、而無模組組的檔名 應 跟改之前相同;模組組找測試結果與覆蓋資料檔時 應 用表的鍵當資料夾;對組鍵排序的地方在同一個平台的無模組組與模組組並存時 不應 丟例外;被時限或中斷截斷時跨組沒到齊的行 不應 寫判定,收尾 應 在既有「還有 N 個沒跑」那一句的同一個輸出流點名這些行並印可照抄的 `--only` 指令(參數過 `_sh_quote`)、run 事件 應 帶 `cross_left` 記行數,只有預先寫入的錯誤列的行 不應 算進去;先跑的組交回弱逾時時這一行 應 照既有規則立刻記跑不出結果 [test:t_choice_kill_module_state] [scope:2,3,4]
- [S3] 當這次要跑的守衛測試所屬的平台表有錯時,`lumos choice-kill` 應 不跑、不寫帳、回結束碼 2、標準錯誤那一句在固定的 `擋下:` 之後接 `模組指令表:` 並點名平台;當某一組實際會用的指令沒有 `{method}` 或 Android 任務不對時 應 照既有規則擋下、訊息的設定鍵 應 指到那一組的指令(模組組指到表的那一列),Android 任務檢查讀的建置檔 應 是表的鍵那個資料夾的;當守衛測試同名落在多個模組時 不應 擋整次執行,被它守而沒被別支測試殺掉的壞法 應 判跑不出結果、帳上的原因以 `模組指令表:` 開頭,被別支測試殺掉的 應 照樣判殺掉;開了逐測試覆蓋時,有守衛測試被模組指令表拒絕的行 不應 走依覆蓋判存活的捷徑、應 判跑不出結果;逐列回呼帶回的模組跟開跑前算的不一樣時那一列 不應 採計;算組鍵用的設定 應 跟引擎用同一支函式、同一個根載入,設定讀不了時算組鍵這一步 不應 多出新的擋下或輸出 [test:t_choice_kill_module_cmd] [scope:3]
- [S4] 當執行裡有模組組時,判定事件 應 把模組組的快篩種類與沒跑乾淨的原因寫在 `module_merge_kind`、run 事件 應 把模組組的快篩狀態寫在 `module_groups`,既有的 `merge_kind`、`merge_why` 與 run 那筆六個 `merge_` 字典欄位 應 只含無模組組;判定事件的 `modules` 應 從這一行全部守衛測試算(不看判定是哪一組交回的)、整筆超長要縮時 不應 被丟;開跑的分組說明 應 在不是子程序時印一次;舊帳的殺掉列沒有模組欄時 應 照認,存活列(跑出來的與依覆蓋判的)在帳上的 `modules`(沒有就當空)跟這一行現在的模組清單不同時(模組變了,或模組沒變只改了那條指令字串)應 重跑、相同時 應 照既有規則帶過去;治理帳統計的依列號統計 應 把原因以 `模組指令表:` 開頭的跑不出結果排除;兩個子程序平行跑與單一程序跑,每行的判定、`killing_test`、`killing_module` 應 相同 [test:t_choice_kill_module_ledger] [scope:3,4,6]
- [S5] 當人裁綁的測試在表內模組時,兩條路的事前檢查 應 看那個模組的指令、殺傷力 應 用那條指令量基準(原碼上是綠)並跑壞法,訊息 不應 再出現空窗期提示,選擇點那條路寫的帳 應 帶引擎交回的模組;平台的表有錯、或那支測試同名落在多個模組時 應 在叫引擎之前拒絕、回結束碼 2、計劃不動,標準錯誤那一句在固定的 `擋下:` 之後接 `模組指令表:`;Android 任務檢查在模組指令不對時訊息 應 點名模組並指到表的那一列、不印「模組候選」那一行;引擎回的錯誤列說明以 `模組指令表:` 開頭時下一步建議 應 是修表或改名那一句;`_situation_rule_kill_advice` 應 只收一個參數,兩句空窗期常數與 `_situation_rule_module_gap` 不應 還在 [test:t_situation_rule_module_cmd] [scope:1,5]
- [S6] 當設定沒有 `module_cmds` 時,`lumos choice-kill`、`lumos situation-rule` 的判定、終端輸出、治理帳每一筆的鍵與值、殺傷力帳本的列、引擎的 `--json` 輸出與交回呼叫端的結果列、續跑快取的檔名、開樹與收樹的次數與先後 應 跟改之前相同(比法、正規化的欄位與唯一的例外見〈沒寫表的專案不變怎麼釘〉);沒有表的平台分組時 不應 讀任何檔 [test:t_choice_kill_no_table_same] [keeps] [scope:1,2,3,4,5]
- [S7] 當同一份帳分別配上有表與沒表的設定時,`lumos choice-points`、推送前規格閘的選擇點判定、`lumos code-loop pass` 的選擇點預判三處的輸出與結束碼 應 相同;帳裡帶新欄位的列 不應 讓這三處或治理帳統計出錯或改判,推送前那一道對存活列 不應 看 `modules`(清單跟現在不同的存活列照舊當存活),把型別表裡新欄位那四列拿掉(模擬舊版的讀端)再讀同一筆 也不應 出錯 [test:t_choice_kill_module_ledger] [scope:4,6]
- [S8] 當有表的平台底下有資料夾列不出來、而查的測試名不在索引裡時,共用查法 不應 退回平台指令、應 回一句點名資料夾的錯誤;測試名在索引裡時 應 照索引回;平台根取不到絕對路徑時 應 回錯誤、不應 讓例外穿出去;沒有表的平台 應 不受影響 [test:t_module_cmd_index_gaps] [scope:7]
- [S9] 當平台根所在的 repo 沒提交的變更只有簿記檔(`_dirty_non_bookkeeping` 會扣掉的那一份清單)時,殺傷力驗證 不應 印「有未提交變更」的警告;還有別的檔(含沒被追蹤的檔)時 應 照印、句子不變;判斷 應 走 `_dirty_non_bookkeeping`,它回查不到時 不應 印 [test:t_guard_kill_dirty_gov_only] [scope:7]
- [S10] 當實作完成時,〈筆記與說明同步清單〉列的每一處 應 都改到,四行回頭條件 應 各自照清單收掉,清單裡的檢查詞 不應 還搜得到講現況的殘留 [manual:實作後逐處打開核對、逐詞搜一遍,結果記進本計劃實作紀錄] [scope:8]
- [S11] 當實驗專案的副本寫好模組指令表時,`lumos choice-kill` 對一行被純 Kotlin 模組的測試守著的改動 應 判殺掉、帳上帶那個模組,`lumos situation-rule` 對同一個模組的一支測試 應 量到基準綠並判殺掉;同一批跨兩個模組組的行,一次跑完的判定 應 跟各自用 `--only` 單獨跑的判定相同 [manual:在實驗專案的副本實跑,輸出重點、「前一組跑過壞法並還原之後換一個模組第一次跑單支」的秒數、共用樹收掉前的磁碟用量、問題單第 12 點那一次觀察寫成驗證紀錄並用 plan_refs 連回本計劃] [scope:9]
- [S12] 當同一次引擎呼叫裡同一個平台有多個組、起點提交相同而且樹是乾淨的時,引擎 應 讓這些組依序共用一棵隔離工作樹、只換指令,樹 應 在那個平台最後一個組跑完時收掉(最後一個組沒用到樹也一樣);乾淨與否 應 用 `_dirty_non_bookkeeping` 判,它回非空清單或回查不到、或起點提交變了時 應 收掉舊樹另開新的;平台交錯時先開的那棵 應 留到它的最後一個組;帶 `--keep-worktree` 時 應 每個平台留一棵;走訪中途丟例外或被中斷時 不應 留下沒收的樹;不同平台 不應 共用同一棵 [test:t_guard_kill_shared_tree] [scope:1]

## 預期值表

這張表每改一次(增列、改預期、改理由欄)都要重新簽核(`lumos signoff <計劃> --expected`):簽核記的是整張表的指紋,表一動舊簽核就對不上,推送前會被擋。

設定例(下面叫「例設定」):平台 `android`(profile 是 `kotlin-junit`),平台根是專案根,`run_cmd` 是 `gradlew :app:testDebugUnitTest --tests '*{method}'`;表有三列:`core/money` → `gradlew :core:money:test --tests '*{method}'`(純 Kotlin 模組,任務是單純的 `test`:合併快篩照常,接不上合批編譯、覆蓋與感染觀測);`feature/checkout/impl` → `gradlew :feature:checkout:impl:testDebugUnitTest --tests '*{method}'`;`feature/cart` → `gradlew :feature:cart:testDebugUnitTest --tests '*{method}'`。專案樹:`app`、`core/money`、`feature/checkout/impl`、`feature/cart`、`lib/extra` 各有建置檔(`lib/extra` 沒列進表)。測試(每個模組兩支不同名的,合併快篩才會啟動):`appOnly`、`appTwo` 在 app;`moneyOnly`、`moneyTwo` 在 core/money;`checkoutOnly`、`checkoutTwo` 在 feature/checkout/impl;`cartOnly`、`cartTwo` 在 feature/cart;`extraOnly` 在 lib/extra;`zeroIsRejected` 在 core/money 與 feature/checkout/impl 各一份。`gradlew` 是測試用的假腳本:依收到的任務名與測試名決定回綠或紅(只有任務對到那支測試所在的模組才找得到它)、照 Gradle 的位置寫測試結果檔,並把收到的參數記下來供比對。「行 M」是 core/money 正式碼的一行,壞法會讓 `moneyOnly` 紅;「行 C」是 feature/checkout/impl 正式碼的一行,壞法會讓 `checkoutOnly` 紅。組鍵一律寫兩格:無模組組寫 (`android`, 無),模組組寫 (`android`, `core/money`)。「H(資料夾)」指表裡那個模組那條指令字串的短雜湊(`_choice_sha` 取前 8 碼);`modules` 的每一項寫成 [資料夾, H(資料夾)]。「另一個平台 `android2`」指沒有表、平台根在另一個 repo 的第二個平台。「標準錯誤那一句」指 `擋下:` 開頭的那一行。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 例設定;行 M 被 `moneyOnly` 守著;跑 `lumos choice-kill` | 假腳本記到的基準與壞法兩次都是 `:core:money:test`、沒有 `:app:testDebugUnitTest`;判殺掉;判定事件 `killing_test` 是 `android:moneyOnly`、`killing_module` 是 `core/money`、`modules` 是 [[`core/money`, H(`core/money`)]] | 本計劃〈治理帳〉每個壞法那一筆;〈選擇點端〉組配方與一行的模組清單 |
| S1 | 例設定;一行被 `extraOnly` 守著(模組沒列進表) | 假腳本記到 `:app:testDebugUnitTest`;判定事件沒有 `killing_module`、沒有 `modules`、沒有 `module_merge_kind` 三鍵 | [[Projects/多模組依模組選測試指令_計劃]]〈共用查法〉:不在表裡的模組用平台指令;本計劃〈治理帳〉:新欄位有才寫 |
| S1 | 例設定;直接叫引擎並要它交回結果,臨時配方綁 `moneyOnly`、自帶 `module` 是 `feature/checkout/impl` | 交回的那一列 `module` 是 `core/money`;假腳本記到 `:core:money:test` | 本計劃〈組鍵〉:配方自帶的模組欄丟掉;交回呼叫端的結果多帶 `module` |
| S1 | 例設定;直接叫引擎並給逐列回呼,臨時配方兩條:一條綁 `moneyOnly`、一條綁 `appOnly` | 回呼收到 `moneyOnly` 那一列的字典 `module` 是 `core/money`;收到 `appOnly` 那一列的字典沒有 `module` 這一鍵 | 本計劃〈組鍵〉逐列回呼:取自當前那一組的標記(設計審 r1 正確性席 F1) |
| S1 | 例設定;行 C 被 `checkoutOnly`、`checkoutTwo` 守著,壞法是可觀測的那一類而且兩支都沒抓到(存活),觸發感染觀測(這一列只測單一模組組;存活分散在很多組時後面的組記沒觀測,見〈成本〉,不在這一列) | 感染觀測那一次假腳本記到的任務都以 `:feature:checkout:impl:` 開頭,沒有 `:app:` 開頭的;這一行有一筆感染觀測事件 | 本計劃〈組鍵〉:感染觀測那一次引擎呼叫同樣分組;〈選擇點端〉感染觀測 |
| S1 | 例設定並開覆蓋與合批編譯;行 M 被 `moneyOnly`、`moneyTwo` 守著,壞法兩支都抓不到 | (`android`, `core/money`) 那一組:假腳本收到過同時帶 `moneyOnly` 與 `moneyTwo` 兩個測試名的 `:core:money:test` 呼叫(合併快篩有啟動);沒有收到任何 `compile` 開頭的任務;問覆蓋資料檔的位置回 None;感染觀測結果是不觀測(`unobserved`);判定是存活,判定事件 `module_merge_kind` 那一項的 `kind` 是 `pass` | 本計劃〈選擇點端〉加速路徑推形狀:單純 `test` 任務逐項(設計審 r1 邊界席 F1) |
| S2 | 例設定並開覆蓋;一行被 `checkoutOnly` 與 `cartOnly` 兩支守著;只讓 (`android`, `feature/checkout/impl`) 那一組交回覆蓋資料 | 這一行還沒有判定事件;另一組也交回之後才有 | 本計劃〈狀態逐項去向〉`on_prep` 那一列:到齊判定比組鍵 |
| S2 | 同上兩支測試;(`android`, `feature/cart`) 先跑完留下 `cartOnly` 的列,之後 (`android`, `feature/checkout/impl`) 那一組合批編譯判壞法編不過、換候選 | 換完之後這一行的列裡 `cartOnly` 那一列還在、`checkoutOnly` 的舊列不在;這一行的 `plats` 仍是兩個組鍵 | 本計劃〈選擇點端〉取配方與換候選 |
| S2 | 例設定;六行各被 `checkoutOnly`、`checkoutTwo` 守,兩行各被 `cartOnly`、`cartTwo` 守;假腳本照既有 `t_choice_kill_merge_breaker` 的做法:每一組的合併基準(還沒套壞法的那一次合併呼叫)照綠,套上壞法之後對 `:feature:checkout:impl:` 的合併呼叫才逾時,連續 5 次(`_CHOICE_MERGE_BREAKER`)、斷路器跳開 | (`android`, `feature/checkout/impl`) 的合併基準有跑而且通過(快篩有啟動,不是因基準失敗而關);(`android`, `feature/cart`) 的快篩開關仍是開;run 事件的 `module_groups` 裡只有 `feature/checkout/impl` 那一項帶 `merge_trips`;run 事件的 `merge_trips` 是空物件 | 本計劃〈狀態逐項去向〉`_KillMerge` 各列;〈治理帳〉run 那一筆(設計審 r2 邊界席 F2) |
| S2 | 例設定;一行只被 `cartOnly` 一支守著 | (`android`, `feature/cart`) 那一組的快篩沒有啟動(假腳本沒有收到一次帶兩個測試名的呼叫);判定事件 `module_merge_kind` 那一項的 `kind` 是 `none`;run 事件 `module_groups` 那一項的 `merge_off` 是 `合併道不足 2 支` | 本計劃〈選擇點端〉加速路徑推形狀:合併快篩既有的門檻 |
| S2 | 例設定並開覆蓋與抽查;行 C 被 `checkoutOnly`、`checkoutTwo` 守,覆蓋判只有 `checkoutOnly` 經過;這一行被抽到、照跑全部,被 `checkoutOnly` 殺掉 | 抽查那筆事件 `wrong` 是否(殺掉它的測試在經過的測試裡);`killing_test` 是 `android:checkoutOnly` | 本計劃〈狀態逐項去向〉`audit_done` 那一列 |
| S2 | 對 `checkoutOnly`、`cartOnly`(各自的模組組)與 `appOnly`(無模組組)各算一次續跑快取檔名;再用沒寫表的同一份設定算 `appOnly` | 三個都算得出檔名(不是 None:查測試指紋用的是平台名加測試名);兩個模組組的檔名不同;`appOnly` 在有表與沒表時檔名逐字相同 | 本計劃〈狀態逐項去向〉續跑快取那一列 |
| S2 | 例設定但把 `feature/checkout/impl` 那條指令的 Gradle 路徑寫成 `:checkout:testDebugUnitTest`(資料夾仍是 `feature/checkout/impl`);問測試結果資料夾與覆蓋資料檔的位置 | 兩個位置都在執行目錄的 `feature/checkout/impl` 底下,不是 `checkout` 底下 | [[Projects/Android多模組支援總路線_計劃]] 根因三;本計劃〈狀態逐項去向〉結果資料夾那一列 |
| S2 | 對清單 [(`android`, `core/money`), (`android`, 無), (`ios`, 無), (`android`, `app2`)] 帶 `_kill_gkey_sort` 排序 | 回 [(`android`, 無), (`android`, `app2`), (`android`, `core/money`), (`ios`, 無)],沒有例外 | 本計劃〈組鍵〉兩支小函式 |
| S2 | 例設定;一行被 `checkoutOnly` 與 `cartOnly` 守;先跑的那一組交回存活列之後、另一組開跑之前讓時限到 | 這一行沒有判定事件;標準輸出在「還有 1 個沒跑」那一句之後有一行以 `⚠ 有 1 行的守衛測試分在多個組` 開頭,下一行是 `  lumos choice-kill --only <那支檔>:<那一行>`;標準錯誤沒有這兩行;run 事件 `cross_left` 是 1 | 本計劃〈選擇點端〉截斷時點名跨組沒到齊的行;〈治理帳〉run 那一筆 |
| S2 | 例設定;一行被 `zeroIsRejected` 與 `cartOnly` 守(`zeroIsRejected` 被拒、預先寫了一列錯誤);`cartOnly` 那一組還沒輪到就讓時限到 | 標準輸出沒有以 `⚠ 有` 開頭、講分在多個組的那一行;run 事件沒有 `cross_left` 這一鍵 | 本計劃〈選擇點端〉截斷時點名:只算引擎真的交回過列的行(設計審 r2 正確性席 F4) |
| S2 | 對 `_choice_kill_cross_hint` 給兩行:`app/src/Pay Service.kt:5` 與 `core/money/src/Money.kt:9` | 第一行印成 `  lumos choice-kill --only 'app/src/Pay Service.kt:5'`(有單引號);第二行印成 `  lumos choice-kill --only core/money/src/Money.kt:9`(沒有引號) | 本計劃〈選擇點端〉截斷時點名:參數過 `_sh_quote`(設計審 r2 邊界席 F6) |
| S2 | 同上兩支測試;先跑的那一組交回弱逾時的列 | 這一行立刻有一筆跑不出結果的判定事件;假腳本沒有為這個壞法收到另一組的呼叫 | 本計劃〈選擇點端〉一行跨組時什麼時候寫判定(既有行為,這批不改) |
| S3 | 例設定但表多一個鍵 `nope`(沒有建置檔,所以表有錯);行 M 被 `moneyOnly` 守著;跑 `lumos choice-kill` | 結束碼 2;標準錯誤那一句以 `擋下:模組指令表:平台 android 的 module_cmds 有錯——` 開頭、含 `選擇點沒跑,帳沒動` 與 `platforms.android.module_cmds`;治理帳沒有新增任何一筆;假腳本沒被叫過 | 本計劃〈選擇點端〉開跑前的檢查:表有錯 |
| S3 | 例設定但 `core/money` 那條指令拿掉 `{method}`;行 M 被 `moneyOnly` 守著 | 結束碼 2;標準錯誤那一句是 `擋下:.lumos/config.json 的 platforms.android.module_cmds["core/money"] 要是含 {method} 的字串(只跑那一支測試);整套一起跑判不出是哪支守住這一行` | 本計劃〈選擇點端〉開跑前的檢查;[[Projects/多模組依模組選測試指令_計劃]]〈設定鍵的印法與空窗期提示〉 |
| S3 | 例設定但 `feature/cart` 那條指令寫成 `gradlew :cart:test --tests '*{method}'`,而且 `feature/cart` 的建置檔含 Android 外掛字樣(`com.android.library`);專案裡沒有 `cart` 這個資料夾;一行被 `cartOnly` 守著 | 擋下、結束碼 2;標準錯誤第一行以 `擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試` 開頭、整段不含 `預設平台的 run_cmd`、不含 `模組候選`;有一行含 `platforms.android.module_cmds["feature/cart"]`;有一行以 `  模組:feature/cart` 開頭 | 本計劃〈選擇點端〉Android 任務檢查:建置檔用表的鍵那個資料夾 |
| S3 | 例設定;一行只被 `zeroIsRejected` 守著 | 不擋整次執行;標準錯誤有一行以 `⚠ 模組指令表:有 1 支守衛測試同名落在多個模組` 開頭;這一行判跑不出結果,判定事件的 `reason` 以 `模組指令表:` 開頭並含 `core/money` 與 `feature/checkout/impl`;假腳本沒有收到 `zeroIsRejected` | 本計劃〈選擇點端〉同名測試跨模組與判定;[[Projects/多模組依模組選測試指令_計劃]]〈一般殺傷力驗證〉:不替它挑一支跑 |
| S3 | 例設定;行 M 被 `zeroIsRejected` 與 `moneyOnly` 兩支守著,壞法讓 `moneyOnly` 紅 | 判殺掉,`killing_test` 是 `android:moneyOnly` | 本計劃〈選擇點端〉判定:排在「有測試強殺掉」之後 |
| S3 | 守衛資料的 `gkeys` 記 `moneyOnly` 的組鍵是 (`android`, `core/money`);逐列回呼收到一列平台 `android`、測試 `moneyOnly`、沒有 `module` 鍵的殺掉列 | 這一列不採計;記成錯誤列,說明以 `模組指令表:這支測試開跑前後分到的模組不一樣` 開頭 | 本計劃〈選擇點端〉核對兩邊分組一致 |
| S3 | 知識庫放在 repo 的子資料夾 `sub/docs/` 底下、`sub/.lumos/config.json` 是例設定、repo 最上層沒有設定檔;對守衛測試 `moneyOnly` 叫 `_choice_gkeys` | `guard["gkeys"]` 裡 `moneyOnly` 的組鍵是 (`android`, `core/money`)(照 `sub` 那一份設定算的,跟引擎載入的是同一份) | 本計劃〈選擇點端〉取設定:跟引擎同一支函式、同一個根 |
| S3 | 沒寫表的設定,把設定檔寫成壞的 JSON;另一次寫成會讓載入丟 `ValueError` 的內容(兩個平台、沒寫預設平台);各叫一次 `_choice_gkeys` | 兩次都回 None(不擋);這一步沒有往標準錯誤或標準輸出印任何字(`_guard_kill_cfg` 印的那句被接走);每支守衛測試的組鍵是 (平台名, 無) | 本計劃〈選擇點端〉取設定:重用 `_guard_kill_cfg`、讀不了不擋不印(設計審 r1 整合席 F1、r2 架構對齊席 F3) |
| S3 | 例設定並開覆蓋;行 C 被 `zeroIsRejected` 與 `checkoutOnly` 守;覆蓋量到 `checkoutOnly` 沒有經過這一行(分類是沒有測試經過) | 這一行沒有 `via` 是 `cov` 的存活事件;判跑不出結果,判定事件的 `reason` 以 `模組指令表:` 開頭 | 本計劃〈選擇點端〉依覆蓋判存活的捷徑不收被拒的測試(設計審 r2 正確性席 F1) |
| S3 | 同上但這一行被抽查抽到、等抽查結果才判(走 `_resolve` 那個呼叫點) | 同上:沒有依覆蓋判的存活事件,判跑不出結果、原因以 `模組指令表:` 開頭 | 本計劃〈選擇點端〉依覆蓋判存活的捷徑:擋在 `cov_judge`,兩個呼叫點一起擋到 |
| S3 | ★對照★ 例設定並開覆蓋;行 C 只被 `checkoutOnly`、`checkoutTwo` 守,覆蓋量到兩支都沒有經過這一行 | 照舊記一筆依覆蓋判的存活(`via` 是 `cov`),`modules` 是 [[`feature/checkout/impl`, H(`feature/checkout/impl`)]] | 本計劃〈選擇點端〉依覆蓋判存活的捷徑:沒有被拒的測試時不變 |
| S4 | 例設定;一行被 `appOnly`、`appTwo`、`checkoutOnly`、`checkoutTwo` 四支守著,兩組都跑了合併快篩且通過 | 判定事件 `merge_kind` 是 {`android`: `pass`};`module_merge_kind` 是 [{`platform`: `android`, `module`: `feature/checkout/impl`, `kind`: `pass`}];沒有 `merge_why` 鍵 | 本計劃〈治理帳〉每個壞法那一筆 |
| S4 | 同上四支測試,但 (`android`, `feature/checkout/impl`) 那一組的快篩沒跑乾淨(原因字串記作 W) | `module_merge_kind` 那一項 `kind` 是 `unclean`、`why` 是 W;判定事件沒有 `merge_why` 鍵(無模組組跑乾淨了) | 本計劃〈治理帳〉:`merge_why` 只放無模組組,模組組的原因併進 `module_merge_kind` |
| S4 | 例設定;行 C 只被 `checkoutOnly`、`checkoutTwo` 守著 | 判定事件 `merge_kind` 是空物件;run 事件六個 `merge_` 字典欄位都是空物件;標準輸出有一行以 `依模組分組:` 開頭、含 `平台 android 模組 feature/checkout/impl 2 支測試` | 本計劃〈治理帳〉與〈選擇點端〉開跑的分組說明 |
| S4 | 舊帳有一筆行 M 的殺掉列,`killing_test` 是 `android:moneyOnly`、沒有 `killing_module`;現在用例設定再跑 | 這一行不重跑(照認) | 本計劃〈選擇點端〉舊帳:殺掉照認 |
| S4 | 舊帳有一筆行 M 的存活列,沒有 `modules` 鍵(舊版寫的);守衛測試指紋沒變;現在用例設定再跑(行 M 被 `moneyOnly` 守) | 這一行重跑 | 本計劃〈選擇點端〉舊帳:模組清單不同就重跑(設計審 r1 回滾席 F4、正確性席 F2) |
| S4 | 舊帳有一筆行 C 的存活列,`via` 是 `cov`(依覆蓋判的)、沒有 `modules` 鍵、沒有 `aborted`;守衛測試指紋與覆蓋指紋都沒變;例設定 | 這一行重跑 | 本計劃〈選擇點端〉舊帳:兩種存活都算 |
| S4 | 帳上有一筆行 M 的存活列,`modules` 是 [[`core/money`, H(`core/money`)]]、`aborted` 是 [`moneyTwo`](新版寫的,那支基準真的紅);守衛測試指紋沒變;例設定 | 這一行不重跑(照既有規則帶過去) | 本計劃〈選擇點端〉舊帳:模組清單相同照帶(設計審 r1 回滾席 F5) |
| S4 | 舊帳有一筆存活列,沒有 `modules` 鍵;這一行只被 `appOnly` 守(無模組組);守衛測試指紋沒變;例設定 | 這一行不重跑 | 本計劃〈選擇點端〉舊帳:兩邊都是空清單時既有規則不變 |
| S4 | 帳上有一筆行 M 的存活列,`modules` 是 [[`core/money`, H(`core/money`)]];守衛測試指紋沒變;現在把設定裡的表拿掉再跑 | 這一行重跑 | 本計劃〈選擇點端〉舊帳:模組清單變了就重跑 |
| S4 | 同一筆存活列;守衛測試指紋沒變;把表裡 `core/money` 那條指令字串改掉(多加一個參數),模組沒變 | 這一行重跑(那一項的第二格跟現在算的不同) | 本計劃〈選擇點端〉舊帳:指令字串變了也重跑(設計審 r2 回滾席 F4、世界席 F2、架構對齊席 F6) |
| S4 | 帳上有一筆行 M 的殺掉列,帶 `killing_module`;把表裡 `core/money` 那條指令字串改掉 | 這一行不重跑(殺掉照認,不看 `modules`) | 本計劃〈選擇點端〉舊帳:殺掉的列不看 `modules` |
| S4 | 帳上有一筆行 M 的存活列,`modules` 是 [`core/money`](每項是字串、不是兩格);守衛測試指紋沒變;例設定 | 這一行重跑(跟現在算的 [[`core/money`, H(`core/money`)]] 不同) | 本計劃〈選擇點端〉舊帳:逐項相同才帶 |
| S4 | 帳上有一筆行 M 的存活列,`modules` 的值是字串 `core/money`(不是清單);守衛測試指紋沒變;例設定 | 這一行重跑(當成空清單,跟現在的不同) | 本計劃〈選擇點端〉舊帳:值不是清單當空清單 |
| S4 | 例設定;一行被 `appOnly` 與 `moneyOnly` 守,壞法被 `appOnly` 強殺掉 | 判定事件 `killing_test` 是 `android:appOnly`、沒有 `killing_module`;`modules` 是 [[`core/money`, H(`core/money`)]] | 本計劃〈治理帳〉`modules`:從這一行全部守衛測試算 |
| S4 | 例設定;行 M 的判定事件帶一份很長的 `aborted`,讓整筆超過 4096 位元組 | 寫進帳的那一筆 `aborted` 變短、有 `aborted_truncated`;`modules`、`module_merge_kind` 完整,沒有 `modules_truncated` | 本計劃〈治理帳〉型別表與縮帳 |
| S4 | 治理帳裡同一個檔、同一個行指紋、同一個列號有兩筆判定事件:一筆跑不出結果、原因以 `模組指令表:` 開頭,一筆存活;跑治理帳統計 | 依列號統計裡那個列號只記到存活;跑不出結果的原因分類裡「模組指令表」計 1 | 本計劃〈治理帳〉讀端:排除條件(設計審 r1 整合席 F3) |
| S4 | 例設定;四行(兩行被 `checkoutOnly`、`checkoutTwo` 守,兩行被 `cartOnly`、`cartTwo` 守)分別用單一程序與兩個子程序平行跑 | 兩種跑法每行的判定、`killing_test`、`killing_module` 相同;`依模組分組:` 那一行兩種跑法各只出現一次(平行時由父程序印) | 本計劃〈不用改的三處與平行〉;〈選擇點端〉開跑的分組說明 |
| S5 | 例設定;人裁(情境段那條路)綁 `moneyOnly`,壞法會讓它紅 | 假腳本記到的基準是 `:core:money:test`、原碼上是綠;判殺掉;輸出不含「還不會依模組換指令」 | 本計劃〈人裁〉情境段那條路;[[Issues/多模組專案只能設一條測試指令]] |
| S5 | 同上,走選擇點那條路(`--point`),`--test` 是 `android:moneyOnly` | 假腳本記到的基準是 `:core:money:test`;判殺掉;那筆帳的 `killing_test` 是 `android:moneyOnly`、`killing_module` 是 `core/money` | 本計劃〈人裁〉模組從哪裡來 |
| S5 | 例設定但表有錯(同 S3 第一列);人裁綁 `moneyOnly` | 結束碼 2;標準錯誤那一句以 `擋下:模組指令表:平台 android 的 module_cmds 有錯——` 開頭、以 `殺傷力沒跑,計劃沒動` 結尾;計劃檔沒被改;假腳本沒被叫過 | 本計劃〈人裁〉兩條路的拒絕 |
| S5 | 例設定;人裁綁 `zeroIsRejected` | 結束碼 2;標準錯誤那一句以 `擋下:模組指令表:` 開頭、含 `core/money` 與 `feature/checkout/impl`、以 `殺傷力沒跑,計劃沒動` 結尾;假腳本沒被叫過 | 本計劃〈人裁〉兩條路的拒絕 |
| S5 | 例設定但 `feature/cart` 的指令與建置檔同 S3 Android 任務那一列;人裁綁 `cartOnly` | 結束碼 2;標準錯誤第一行以 `擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試` 開頭;整段不含 `模組候選` | 本計劃〈選擇點端〉Android 任務檢查(人裁共用同一支) |
| S5 | 對 `_situation_rule_kill_advice` 給一列判定是錯誤、說明以 `模組指令表:` 開頭的結果;再給一列判定是基準不綠的 | 前者回 `照上面那句修模組指令表,或把同名的測試改名;修好、提交後再跑`;後者回改之前那句「先讓綁定的那支在原碼上真的跑到而且綠…」;函式只收一個參數 | 本計劃〈人裁〉下一步建議 |
| S5 | 在工具主程式原文裡找 `_SITUATION_RULE_MODULE_GAP_HINT`、`_SITUATION_RULE_MODULE_GAP_ADVICE`、`_situation_rule_module_gap` | 三個名字出現次數都是 0 | 本計劃〈人裁〉拿掉空窗期提示 |
| S7 | 一份含行 M 殺掉列(帶 `killing_module`、`modules`、`module_merge_kind`)的帳;分別配例設定與拿掉表的設定,跑 `lumos choice-points`、推送前的選擇點判定、`lumos code-loop pass` 的選擇點預判 | 三處在兩種設定下的輸出與結束碼兩兩相同;假腳本沒被叫過 | 本計劃〈不用改的三處與平行〉 |
| S7 | 治理帳裡放一筆帶 `killing_module`、`modules`、`module_merge_kind` 的判定事件與一筆帶 `module_groups` 的 run 事件;跑治理帳統計;再把型別表裡這四列暫時拿掉(模擬舊版的讀端)跑一次 | 兩次都讀得完、結束碼 0、沒有型別不合的警告;統計的數字兩次相同 | 本計劃〈治理帳〉讀端;〈回退〉治理帳(設計審 r1 回滾席 F8) |
| S7 | 兩份帳各有一筆行 M 的存活列、其餘相同:一份的 `modules` 等於現在算的,另一份的第二格是別的雜湊(指令後來改過);例設定;各跑推送前的選擇點判定 | 兩份的輸出與結束碼相同(都把這一行當存活、照既有規則要人處置或重跑);`modules` 不同的那一份沒有因此被當成沒有紀錄、也沒有被放行 | 本計劃〈選擇點端〉舊帳:推送前那一道不看 `modules`(設計審 r2 整合席 F5) |
| S8 | 例設定;把 `core/money` 底下放測試的資料夾權限改成能進不能列;查 `moneyOnly` | 共用查法回錯誤、不回指令;錯誤含 `列不出來` 與那個資料夾;合約測試閘對它判證不出(不是用 `:app:testDebugUnitTest` 跑) | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] 第 1 點;本計劃〈問題單 13 點處置〉索引不完整 |
| S8 | 同上的權限;查 `appOnly`(在索引裡) | 回一項、指令是平台的 `run_cmd` | 本計劃〈問題單 13 點處置〉索引不完整:名字在索引裡照索引回 |
| S8 | 沒寫表的設定;同樣把一個測試資料夾改成能進不能列;查裡面的測試 | 回一項平台的 `run_cmd`(跟改之前相同) | 本計劃〈問題單 13 點處置〉索引不完整:沒有表的平台不建這份索引 |
| S8 | 例設定、平台根寫成相對路徑;把取絕對路徑換成會丟 `FileNotFoundError` 的替身;查 `moneyOnly` | 共用查法回錯誤、含 `取不到絕對路徑`;沒有例外穿出去 | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] 第 6 點;本計劃〈問題單 13 點處置〉取不到絕對路徑 |
| S9 | 工作目錄只有治理帳那一支檔有沒提交的改動(已追蹤、改了沒暫存);跑一般殺傷力驗證 | 輸出沒有 `有未提交變更` | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] 第 13 點;本計劃〈問題單 13 點處置〉只有簿記檔改過 |
| S9 | 固定件:`governance/` 底下已經有提交過的檔(留痕資料夾的上層有已追蹤的檔,git 才會回到留痕資料夾那一層或更深的路徑);工作目錄沒提交的只有用量帳,與代碼審留痕資料夾裡一支沒被追蹤的新檔 | 輸出沒有 `有未提交變更` | 本計劃〈問題單 13 點處置〉只有簿記檔改過:扣整份簿記清單(設計審 r2 邊界席 F4) |
| S9 | ★對照★ `governance/` 整個資料夾都還沒被追蹤(一個提交過的檔都沒有);工作目錄沒提交的只有它底下留痕資料夾裡的一支新檔 | 輸出有 `有未提交變更`(git 只回 `governance/` 一行,對不上簿記清單;既有函式的限制) | 本計劃〈問題單 13 點處置〉只有簿記檔改過:代價 |
| S9 | 工作目錄除了治理帳,還有一支正式碼有沒提交的改動;另一次是只多一支不在簿記清單裡、沒被追蹤的新檔 | 兩次輸出都有 `有未提交變更` 那一句(逐字同改之前) | 本計劃〈問題單 13 點處置〉只有簿記檔改過:沒被追蹤的檔照算 |
| S9 | 把 `_dirty_non_bookkeeping` 換成替身,分別回一項路徑的清單、空清單、None;跑一般殺傷力驗證 | 回一項時有警告;回空清單與 None 時沒有 | 本計劃〈問題單 13 點處置〉只有簿記檔改過:改用既有函式(設計審 r1 架構對齊席 F2) |
| S10 | 實作完成後打開〈筆記與說明同步清單〉列的每一處;再逐一搜清單結尾列的檢查詞 | 每一處都已照清單改;四行綁 `t_choice_kill_module_cmd` 的回頭條件各自帶 `[closed:…]`;問題單多一行管剩下各點的回頭條件;檢查詞命中的地方只剩計劃、驗證紀錄、審查卷證這類歷史文件 | 本計劃〈筆記與說明同步清單〉(設計審 r1 整合席 F5、F6) |
| S11 | 實驗專案的副本(四個模組,表照 [[Verification/多模組依模組選測試指令實驗專案實跑]] 那一份);改 `core/money` 正式碼一行後跑 `lumos choice-kill`;再對 `core/money` 的一支測試跑 `lumos situation-rule`;另挑兩行分別被兩個模組的測試守著,一次跑完與各自 `--only` 單跑各做一遍 | 選擇點:那一行判殺掉,判定事件 `killing_module` 是 `core/money`,實際執行的任務是 `:core:money:test`;人裁:基準綠、判殺掉、輸出沒有空窗期提示;同名的 `zeroIsRejected` 在選擇點出現一行同名提醒;一次跑完與單跑的判定相同;驗證紀錄記了「前一組跑過壞法並還原之後,換一個模組第一次跑單支」的秒數、共用樹收掉前的磁碟用量(對照單組跑完時的)、感染觀測有沒有因次數或時窗用完記沒觀測的行 | [[Verification/多模組依模組選測試指令實驗專案實跑]] 記的四個模組與各自的任務;本計劃〈範圍〉第 9 項、〈成本〉 |
| S12 | 例設定;直接叫引擎,臨時配方三條依序綁 `appOnly`、`moneyOnly`、`cartOnly`(同一個平台三個組) | 隔離工作樹只開了一棵;三組的假腳本呼叫都在同一個樹路徑底下;引擎回來之後那棵樹已經收掉 | 本計劃〈共用工作樹〉寫法 |
| S12 | 同上三條;第一組跑完之後,在樹裡把一支有版控的檔改掉(模擬還原沒成功) | 第二組用的是另一棵新開的樹;前一棵已收掉;引擎回來之後沒有留下任何一棵 | 本計劃〈共用工作樹〉寫法:乾淨才沿用 |
| S12 | 同上三條;把 `_dirty_non_bookkeeping` 換成替身:第一次回 None(查不到),之後回空清單 | 第二組用的是另一棵新開的樹(回 None 當不乾淨);第三組沿用第二組那一棵;總共開了兩棵 | 本計劃〈共用工作樹〉寫法:乾淨的判法重用既有函式,回 None 當不乾淨(設計審 r2 架構對齊席 F1) |
| S12 | 同上三條;把取起點提交的那一步換成替身:第二組開始回另一個提交 | 第二組用的是另一棵新開的樹、起點是新的那個提交;第三組沿用它;前一棵已收掉 | 本計劃〈共用工作樹〉寫法:起點提交相同才沿用 |
| S12 | 同上三條,帶 `--keep-worktree` | 引擎回來之後留下一棵樹(不是三棵);「現場保留」那一行印一次;那棵樹的暫存資料夾裡有保留標記;樹裡同時有 `app`、`core/money`、`feature/cart` 三個模組的假腳本產物 | 本計劃〈共用工作樹〉寫法:`--keep-worktree` 每個平台留一棵(設計審 r2 整合席 F2) |
| S12 | 同上三條;第二組跑到一半讓逐列回呼丟出停止 | 引擎回來之後沒有留下任何一棵樹(`git worktree list` 只有主工作目錄) | 本計劃〈共用工作樹〉寫法:收樹一定發生 |
| S12 | `android`(例設定)與另一個平台 `android2`;配方四條依序綁 `moneyOnly`、`cartOnly`、`zeroIsRejected`(同名那一組是 `android` 走訪到的最後一個組,它不用樹)、`android2` 的一支測試 | `android` 只開一棵樹;同名那一條記一列錯誤;`android2` 的樹開起來的那一刻,`android` 的樹已經收掉(`git worktree list` 看不到) | 本計劃〈共用工作樹〉寫法:沒用到樹的組是最後一個組時也要收(設計審 r2 整合席 F6、正確性席 F2:前一版的輸入排不出「同名組在最後」,也分不出是最後一組收的還是結尾一起收的) |
| S12 | 兩個平台 `android`(例設定)與 `android2`(沒有表、另一個平台根),臨時配方各一條 | 開了兩棵樹,各在自己的平台根所在 repo 底下;沒有一棵被兩個平台用到;`android` 的樹收掉之後才開 `android2` 的 | 本計劃〈共用工作樹〉:平台之間不共用 |
| S12 | 兩個平台交錯:配方三條依序綁 `appOnly`(`android`)、`android2` 的一支測試、`moneyOnly`(`android`) | 總共開兩棵樹;`android2` 那一組在跑的時候 `android` 的樹還開著(同時兩棵);`android2` 的樹在它那一組跑完就收;`appOnly` 與 `moneyOnly` 兩組的假腳本呼叫在同一個樹路徑底下 | 本計劃〈共用工作樹〉同一時間開著幾棵樹(設計審 r2 正確性席 F3、邊界席 F3、整合席 F3、資源併發席 F4) |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 臨時配方也依模組分組、一個模組組一條指令 | 變異測試工具對多模組都是「一個模組一份設定、一次執行」:cargo-mutants 預設每個壞法只跑一個套件的測試,PIT 的 Gradle 外掛每個子專案各自套用,Stryker.NET 預設在測試專案的資料夾執行、多個測試專案時才明列並改在被測專案的資料夾執行;Gradle 從根目錄廣播篩選會讓沒有那支測試的子專案失敗(論壇那串中有人提到設成沒有符合的測試也不算失敗,這裡不用,它會讓打錯的測試名也變綠) | https://mutants.rs/workspaces.html ;https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md ;https://stryker-mutator.io/docs/stryker-net/configuration/ ;https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835 |
| 照「測試所在的模組」換指令,不照「被改檔所在的模組」 | 守衛測試可以在別的模組;gradle-pitest-plugin 的說明把「測試放在別的子專案」列為要明寫 `mainSourceSets`、`additionalMutableCodePaths` 的情形,Stryker.NET 的設定頁明說一個被測專案可以對多個測試專案 | https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md ;https://stryker-mutator.io/docs/stryker-net/configuration/ ;[[Projects/多模組依模組選測試指令_計劃]] |
| 配方自帶的模組欄不採、由引擎填 | 前半已定「模組平台資料使用者寫不到」;臨時配方是呼叫端組的字典,採用它等於開一個繞過分組的入口 | [[Projects/多模組依模組選測試指令_計劃]] ;[[Systems/guard-kill]] |
| 組鍵一律兩格(平台名, 模組資料夾或無) | 引擎的分組字典、測試鍵、快篩的 `kinds` 都是定形的兩格;同一個鍵兩種型別在專案裡沒有先例,同名多模組也是把哨兵放在第二格、不改鍵的型別(設計審 r1 架構對齊席 F1) | [[Systems/guard-kill]] ;[[Systems/test-profile-multiplatform]] |
| 同一個平台的各組共用一棵隔離工作樹 | 官方講的:輸入與輸出自上次執行沒變的任務會被略過(performance 頁);要在別的位置重用產物得開建置快取,輸入檔預設以絕對路徑辨識(build_cache 頁);檔案的修改時間與大小沒變就沿用上次的指紋(incremental_build 頁,既有的錯開修改時間機制 `_kill_wait_new_second`、`_kill_after_write` 在擋這個);cargo-mutants 官方支援在原地改壞再還原,並寫明被中斷時可能還原不了、建議用可以丟掉的工作目錄。自己的推論(官方沒有這一句):每組新開一棵樹就沒有上一次建置可沿用,同一棵樹連著用才省得到。量到新樹第一次 34.3 到 52.1 秒,每組一棵時 30 組佔總時限 57% 到 87% | https://docs.gradle.org/current/userguide/performance.html ;https://docs.gradle.org/current/userguide/build_cache.html ;https://docs.gradle.org/current/userguide/incremental_build.html ;https://mutants.rs/in-place.html ;[[Verification/Android多模組實驗專案實跑基線]] |
| 沿用樹之前先驗有版控的檔跟起點相同,不同就另開;判法重用 `_dirty_non_bookkeeping` | 還原失敗時既有做法是同組剩下的配方作廢防污染;共用之後污染會跨組,所以換組時再驗一次。專案已有判「工作目錄除簿記檔外乾不乾淨」的函式,不另寫一套(設計審 r2 架構對齊席 F1);cargo-mutants 的原地模式同樣提醒還原可能失敗 | [[Systems/guard-kill]] ;[[Systems/代碼審修正關卡]] ;https://mutants.rs/in-place.html |
| 每棵樹用 `ExitStack` 收,不用巢狀的 `with` | 走訪順序是配方第一次出現的順序、平台會交錯,一棵樹的壽命跨過別的平台的組;標準庫文件:`ExitStack` 用在「要管理的資源個數或壽命在寫程式時定不下來」的情形,離開時依登記的反序收掉 | https://docs.python.org/3/library/contextlib.html#contextlib.ExitStack ;[[Systems/guard-kill]] |
| 治理帳的模組組資料寫成清單、不寫成以組鍵為鍵的物件 | JSON 的鍵只能是字串;把平台名與資料夾接成字串當鍵會回到「分隔字可能撞」的問題 | https://www.rfc-editor.org/rfc/rfc8259#section-4 |
| 既有治理帳欄位只放無模組組、模組欄位有才寫 | 沒寫表的專案帳要逐鍵相同;統計那一側是照白名單取欄位,新欄位不影響它 | [[Systems/規格閘]] ;[[Systems/reversibility-governance-ledger]] |
| `killing_test` 維持「平台:測試名」,模組另放 `killing_module` | 舊帳與人裁都用這個寫法比對;改寫法會讓舊的殺掉列全部對不上 | [[Systems/規格閘]] |
| 表有錯:選擇點開跑前整次擋(結束碼 2),人裁事前拒絕 | 跟既有「指令沒有 method」同一級;設定壞了不該留下半套帳 | [[Systems/規格閘]] ;[[Systems/棧別提問表態閘]] |
| 同名測試跨模組:選擇點記跑不出結果(別支殺掉仍算殺掉),人裁事前拒絕 | 前半已定「不替它挑一支跑,挑錯就是拿不相干的測試背書」;選擇點一行有多支守衛測試,只擋那一支才不會讓整次白跑 | [[Projects/多模組依模組選測試指令_計劃]] ;[[Verification/多模組依模組選測試指令實驗專案實跑]] |
| 換候選只清這一組的列 | 既有對平台組的取捨(前面的組不會再跑,清掉就永遠湊不齊)原樣沿用 | [[Systems/規格閘]] |
| 選擇點端開跑前自己算組鍵(直接重用引擎的 `_guard_kill_cfg`),逐列回呼再核對一次 | 到齊判定要在引擎開跑前就知道一行有幾組;守衛資料與引擎取的根不同,另一支載入函式對壞 JSON 的處理也不同,直接叫引擎那一支兩邊才同源、也不多一種外包裝(設計審 r2 架構對齊席 F3);核對只防跑到一半搬檔 | [[Systems/guard-kill]] ;[[Systems/規格閘]] |
| 舊帳的存活列:帳上的 `modules` 跟現在的不同就重跑;每項兩格 `[模組資料夾, 指令短雜湊]`,從這一行全部守衛測試算、超長時不丟 | 守衛測試指紋不含指令;舊版用錯指令量的存活列(含依覆蓋判的、`aborted` 被截過的)沒有 `modules`,會重跑一次;新版寫的帶著 `modules`,不會每次重跑。指令也算進去的依據:Bazel 的遠端快取以動作的雜湊為鍵,動作含指令列(「指令列變了不沿用」是從該頁兩句推的);StrykerJS 的增量模式不偵測環境與設定的變動、文件把它列為限制(設計審 r2 世界席回報),這裡不照它。不併進 `tests_sha`:那會讓沒寫表的舊帳全部重跑。寫端與讀端用同一支函式算,才比得起來 | https://bazel.build/remote/caching ;https://stryker-mutator.io/docs/stryker-js/incremental/ ;[[Systems/規格閘]] ;[[Systems/reversibility-governance-ledger]] |
| 續跑快取檔名模組組多算一格 | 快取資料夾指紋已含設定檔;多一格防「不改設定只搬建置檔」 | [[Systems/guard-kill]] |
| 模組組的測試結果與覆蓋資料檔位置、Android 任務檢查讀的建置檔,都用表的鍵當資料夾 | 實測:結果檔跟資料夾走,不跟 Gradle 路徑走 | [[Verification/Android多模組實驗專案實跑基線]] |
| 不開建置快取、不設組數上限、總時限不變 | Gradle 文件:快取的鍵由任務輸入算出、改了原始碼就不命中,不支持「壞法產物被誤用」的擔心;不開是不想讓判定依賴快取的正確性,代價是放棄約一半的加速(量到 34.3 到 52.1 秒對 16.1 到 26.7 秒,每格一次),沒有做過實驗;組數由總時限兜底 | https://docs.gradle.org/current/userguide/build_cache.html ;[[Verification/Android多模組實驗專案實跑基線]] |
| 編譯預算跨組共用一個總額 | 預算的定義是總時限的比例,不是每組的比例 | [[Systems/guard-kill]] |
| 截斷時點名跨組沒到齊的行並印 `--only` 指令(參數過既有的 `_sh_quote`、跟「還有 N 個沒跑」同一個輸出流);不做半份結果落盤 | StrykerJS 的增量模式被中斷時會把已完成的部分結果寫進增量檔、下次接著跑。這裡先不採:共用工作樹後固定成本下降、`--only` 一次一行、`--max-seconds` 可調,既有的出口先用;有回頭條件。印給人照抄的參數加殼層引號是專案既有做法(`_sh_quote` 包標準庫的 `shlex.quote`) | https://stryker-mutator.io/docs/stryker-js/incremental/ ;https://docs.python.org/3/library/shlex.html#shlex.quote ;[[Systems/規格閘]] |
| run 事件多一個整數欄位 `cross_left` | 回頭條件要帳上數得到才會被觸發(專案規矩:純散文的回頭條件沒人回頭);沒有它,「同一批行連著沒到齊」只印在終端 | [[Systems/規格閘]] ;[[Systems/reversibility-governance-ledger]] |
| 依覆蓋判存活的捷徑不收被模組指令表拒絕的測試 | 被拒的測試沒量過覆蓋,不能說「沒有測試經過這一行」;PIT 把「沒有測試覆蓋」與「跑了沒殺掉」分成兩種狀態(NO_COVERAGE 與 SURVIVED),前者的前提是覆蓋量得完整。只擋模組指令表的拒絕,既有「檔不在 repo」不動,守住沒寫表的專案不變 | https://pitest.org/quickstart/basic_concepts/ ;[[Systems/規格閘]] |
| 索引不完整時名字不在索引裡回錯誤、不退回平台指令 | 問題單第 1 點:安靜改用平台指令是這張單裡唯一會讓結果錯的 | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] |
| 平台根取不到絕對路徑時接住 `OSError`、回錯誤 | 問題單第 6 點記的現象(工作目錄被刪後丟 `FileNotFoundError`,是 `OSError` 的一種);標準庫文件:取絕對路徑在多數平台等於把目前的工作目錄接上路徑再正規化,所以相對路徑要先取得到工作目錄 | https://docs.python.org/3/library/os.path.html#os.path.abspath ;[[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] |
| 未提交警告改用既有的簿記判法、扣整份簿記清單 | 專案已有 `_dirty_non_bookkeeping`,它要解的就是同一個症狀(實地跑第一次就被治理帳洗版),修正關卡、規格閘、人裁、選擇點已共用;同一個判法不開第二套(設計審 r1 架構對齊席 F2) | [[Systems/代碼審修正關卡]] ;[[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] |
| 治理帳統計的依列號統計排除原因以「模組指令表:」開頭的跑不出結果 | 既有對「基準不綠沒跑」的排除是同一個理由:不是壞法的錯 | [[Systems/規格閘]] |
| 引擎、選擇點端、人裁同一個提交合入 | 引擎的回呼改傳兩格的組鍵之後,舊的選擇點端到齊判定永遠湊不齊;專案規矩一個功能一個提交 | [[Systems/guard-kill]] ;[[Systems/規格閘]] |
| 只對改到的行產生壞法(選擇點流程既有的做法,這批不改) | 大型程式庫的變異測試只在審查時對改動的行做、並限制每行的壞法數 | https://arxiv.org/pdf/2102.11378 |

## 回退

合入方式:引擎、選擇點端、人裁三處的改動必須在同一個提交合入,不可分段上線。理由:引擎的回呼一改成傳兩格的組鍵,舊的選擇點端(以平台名當鍵)到齊判定永遠湊不齊,每一行都寫不了判定;反過來選擇點端先改、引擎還只依平台分,模組組的測試照舊量不到基準。回退同樣整包退、不拆。問題單第 1、6、13 點的修補與共用工作樹也在同一個提交裡(專案規矩是一個功能一個提交)。

什麼時候退(任一成立;數字是 AI 定的,依據寫在各條後面):

- 跑不出結果太多(帳上數得出來):治理帳裡,以事件的 `ts` 算最近 7 天、帶 `modules` 的選擇點判定事件有 10 筆以上,其中「判定是跑不出結果、而且原因以 `模組指令表:` 開頭或以 `基準不綠沒跑` 開頭」的超過一半。把基準不綠算進去的理由:模組那條指令寫錯(任務名打錯、少了模組前綴)時,最常見的樣子不是表有錯,而是每一支的基準都不綠。用「最近 7 天」不用「連續兩次執行」:run 事件之間沒有先後串接的欄位,平行時一次執行又有好幾筆 run,「連續兩次」在帳上數不出來;7 天與 10 筆是讓比例有意義的最小樣本。超過一半時,這條路給出的判定比它自己拒絕的少,對使用者不比空窗期(逐行放行)好。這兩個數字沒有實跑數據支持,S11 做完照實際比例重定一次(回頭條件見〈實務隱患〉)。
- 判反了(帳上數不出來,只在 S11 實跑與使用者回報時比得出來):模組組的壞法有任何一個判定,跟「手動在那個提交上套同一個壞法、用那個模組的指令跑同一支測試」的結果相反(工具判殺掉而手動是綠,或工具判存活而手動是紅)。一個就退:這條路的用途就是判定,判反一次就不能信。工具自己不會發現這一條,所以 S11 的對照(一次跑完與各自單跑、以及至少一個壞法手動重做)是它唯一的機械來源。
- 沒寫表的專案行為變了:S6 的測試紅,或消費專案回報同一份設定、同一批改動的判定或輸出跟升級前不同。
- 不用退版的出口:單一專案碰到問題時,可以先把那個專案設定裡的 `module_cmds` 拿掉(回到只用平台指令、表內模組的行逐行放行),不必等工具退版。

共用工作樹沒有單獨的關閉開關(設計審 r2 回滾席 F3,不加,理由):共用只影響成本與樹裡的殘留,不改判定的規則;判定有沒有因此受影響,由 S11 的對照驗(跨組的行一次跑完與各自 `--only` 單跑的判定相同)。懷疑共用造成問題時,現成的對照組就是 `--only` 單跑一行:它碰到的組少,只碰到一組時就是一棵樹自己用,等於沒有共用。多一個開關等於多一條要測、要維護的路徑,而它能回答的問題 `--only` 已經能回答。真的確認是共用造成判錯,就整包退。

revert 是動到工具主程式與測試總檔的改動,照一般流程走(推送前的閘、高風險代碼審、測試總檔簽名)。退完的狀態與要做的事:

- 行為:有表的專案回到前半做完時的狀態——選擇點與人裁只用平台指令,表內模組的測試量不到基準。實際後果:改到表內模組的行會被選擇點推送前那一道逐行擋下(基準不綠沒跑、判跑不出結果);出口只有逐行放行(`lumos lint-waive choice:<檔>:<行> --note "不適用:<理由>"`)或暫時把表拿掉。
- 合約測試閘與一般殺傷力驗證:「跑筆記登記的配方時依模組換指令」是前半,不受影響。但這批有兩處動的是引擎層,一般殺傷力驗證會跟著退:共用工作樹退回每組一棵(只影響時間與同時開著的樹數,不影響判定);未提交警告退回「只有簿記檔沒提交也印」(第 13 點)。
- 問題單三點跟著退:合約測試閘那一側回到「有表的平台底下有資料夾列不出來時,名字不在索引裡的測試安靜改用平台指令」(第 1 點)與「平台根是相對路徑而工作目錄不在時例外穿出去」(第 6 點);殺傷力驗證回到「只有簿記檔沒提交也印未提交警告」(第 13 點)。只想退選擇點與人裁、留這三點,要另開提交把它們撿回來(三點的測試是獨立的兩支:`t_module_cmd_index_gaps`、`t_guard_kill_dirty_gov_only`)。
- 空窗期提示:revert 會把兩句常數、`_situation_rule_module_gap` 與釘住它們的測試一起帶回來,人裁重新印提示。
- 治理帳:新版寫下的列帶 `killing_module`、`modules`、`module_merge_kind`、`module_groups`、`cross_left`;交回呼叫端的結果列多 `module`(只有人裁與 `kill-add --try` 讀,舊版不讀這一鍵)。舊版的讀端是照白名單取欄位、型別表只查認得的鍵,不認得的鍵略過不出錯(S7 用假帳釘住)。舊版讀到模組組留下的殺掉列會照認(`killing_test` 的寫法沒變);讀到存活列時舊版不看 `modules`,照守衛測試指紋帶過去,而那支測試在舊版又量不到了——結果是那一行維持存活,不會被誤判成守住。之後再升回新版:這些列帶著當時的 `modules`,跟那時的模組清單相同就照帶,不同就重跑。
- 續跑快取:模組組的檔名舊版算不出來,留著沒人讀,照既有的過期規則清掉。
- 筆記:〈筆記與說明同步清單〉改掉的各處要改回(幾篇 Systems 筆記的小節、四行回頭條件把 `[closed:…]` 拿掉並把日期往後改)。由做退版的人照清單逐處做,記進退版那次的提交說明。
- revert 之後本計劃條款綁的 `[test:]` 會懸空,status 改 superseded 或在實作紀錄記一句「已撤回」。

怎麼確認退成功(在實驗專案的副本上,表照 S11 那一份;工具用退版後的那一份)。五道都照程式實際的行為寫過一次(設計審 r2 回滾席 F2):

- `python3.14 scripts/test_lumos.py -k t_platform_cmd_key`:綠(釘空窗期提示的那一組條目回來了)。
- 這批新增的八支測試都不在了:`t_choice_kill_module_cmd`、`t_choice_kill_module_state`、`t_choice_kill_module_ledger`、`t_situation_rule_module_cmd`、`t_choice_kill_no_table_same`、`t_module_cmd_index_gaps`、`t_guard_kill_dirty_gov_only`、`t_guard_kill_shared_tree`。確認法:帶 `--list` 查,六個關鍵字各一次(前三支共用一個)——`python3.14 scripts/test_lumos.py --list -k t_choice_kill_module`、`… --list -k t_situation_rule_module_cmd`、`… --list -k t_choice_kill_no_table_same`、`… --list -k t_module_cmd_index_gaps`、`… --list -k t_guard_kill_dirty_gov_only`、`… --list -k t_guard_kill_shared_tree`;每一次標準輸出沒有列出任何名字、標準錯誤印 `(-k '<關鍵字>' 沒有對到任何測試)`、結束碼 0。不要用不帶 `--list` 的 `-k`:選中 0 支在那條路是結束碼 1(印「選中 0 個測試…視為失敗」),那是測試執行器防「沒跑到卻當成通過」的設計,拿來當「確認不在了」容易誤讀。
- 對 `core/money` 的一支測試跑 `lumos situation-rule`:輸出有「殺傷力判定是 基準不綠」與「人裁與選擇點還不會依模組換指令」那一句。
- 在副本上改 `core/money` 正式碼裡 S11 沒有跑過的另一行(帳上沒有那一行的紀錄)、提交,再跑 `lumos choice-kill`:那一行印出的字含 `跑不出結果:基準不綠沒跑`。不要拿 S11 跑過的那一行來驗:它在帳上已經有殺掉列,選擇點把殺掉的行當成已處置、直接跳過,帶 `--only` 也一樣(`--only` 只解除「存活而守衛測試沒變就不重跑」那一條,不解除殺掉的)。
- `lumos gov --stats`:讀得完、沒有型別不合的警告(帳裡留著新版寫的帶模組欄位與 `cross_left` 的列)。

## 實務隱患

- 守衛面:這份計劃改選擇點流程與人裁兩道守衛的執行路徑,也動引擎的分組條件,風險高,走完整設計審與代碼審。最要緊的三件事:沒寫表的專案一個位元都不能變(S6);不能開出「測試沒跑到卻判守住」的入口(同名、表有錯、索引不完整、兩邊分組不一致四處都判跑不出結果或擋下,不判存活也不判殺掉);兩個模組組的狀態不能互蓋(S2)。
- 已排除:金流:不碰任何算錢或記點數的程式;改的是「選擇點與人裁跑哪條測試指令」。
- 已排除:對外送出:不呼叫外部服務、不寄送;指令是使用者自己寫在設定裡、本機執行的,跟 `run_cmd` 同一個信任邊界。
- 不可逆:治理帳是只增不改的檔,這次多寫四個欄位。寫進去的列撤不回,但既有欄位的意思不變;〈回退〉已寫舊版讀到新欄位的處理。寫錯怎麼補救:`killing_module` 只供人看,沒有任何閘或統計讀它;殺掉的行下次不重跑,所以記錯的值會留著。補救是在問題單記一筆(哪一行、記成什麼、應該是什麼),那一行的內容之後一變就會重判、寫新的一筆;不為它開作廢路徑。`modules` 記錯的後果是存活列多重跑一次或少重跑一次:多跑無害;少跑要「記的清單碰巧等於現在的、而當時用的指令不對」才會發生,那需要引擎與選擇點端分組不一致,逐列核對會先把那些列擋下。
- 換候選之後,前面已經跑完的組留下的是舊候選的列:一行的測試跨兩個模組組、後一組換了候選時,判定會把「前一組對舊壞法的結果」與「後一組對新壞法的結果」合起來看。這是多平台時既有的取捨,但有表之後一行跨組會比以前常見(以前要同語言兩個平台才會發生)。前一組的列若是強的殺掉,那一行照判殺掉(殺掉的是舊候選,帳上記的壞法身分卻是新候選,這一點既有行為就有);前一組的列是存活時,最壞是新候選其實前一組殺得掉、卻因為前一組不會再跑而被記成存活,多一次人看,不會少擋。設計審請確認:前一組已經殺掉的行,後一組的合批編譯還會不會替它換候選(會的話要不要在換候選前先看這一行是不是已有強的殺掉列)。
- 同名測試只要存在,被它守而沒被別支殺掉的壞法一律落到跑不出結果:實驗專案就有一組(`zeroIsRejected` 在兩個表內模組、指令不同)。出口是改名;訊息每次開跑提醒一次。開了覆蓋時,這種行也不走依覆蓋判存活的捷徑(〈選擇點端〉)。
- 選擇點端與引擎各算一次分組:選擇點端改用引擎那一支載入函式與同一個根(`load_platforms(_repo_root_from_env(env))`)來算,兩邊同一份設定、同一支分組函式;另有逐列核對保底,核對不過的列判跑不出結果。知識庫放在 repo 子資料夾的佈局(守衛資料的根與引擎的根不同)在這批之前就存在:守衛測試的平台名在引擎那份設定裡找不到時,引擎照既有行為記「平台不在設定裡」的錯誤列,這批不改這個行為。
- 認模組讀工作目錄、跑測試在隔離樹(那個提交):工作目錄有未提交的搬檔時兩邊會不一致,既有的未提交提醒涵蓋(第 13 點的修補只扣簿記檔,不影響這個提醒)。
- 共用工作樹之後,前一組留下的東西後一組看得到:有版控的檔沿用前會驗、不乾淨就換樹;建置產物對應的是起點提交(壞法都已還原,Gradle 以輸入內容判斷要不要重做;還原後修改時間沒錯開的檔由跟著樹走的 `mstate` 記著,照既有規則降成弱證據)。剩下的風險是「沒有版控、又會影響測試結果」的殘留,例如測試自己寫在樹裡的暫存檔:以前每組一棵新樹看不到,現在同一個平台後面的組看得到。S11 實跑對照一次(跨兩個模組組的行,一次跑完與各自 `--only` 單跑的判定相同)。
- 被強殺或當機留下的共用樹(設計審 r2 回滾席 F5):正常結束、丟例外、收到中斷都會收樹;收不到的是程序被強殺(`kill -9`)或機器當掉。殘留在系統暫存資料夾(Python 的 `tempfile.gettempdir()` 回的那一個)底下、名字以 `lumos-kill-` 開頭的資料夾,裡面是那棵樹;平台根所在的 repo 另多一筆工作樹登記。共用之後殘留的那一棵裝著這個平台到當時為止各組的建置產物,比以前單一組的大。誰清:下一次帶臨時配方的引擎呼叫(選擇點、人裁、感染觀測)建樹時會清掉超過一天、沒有保留標記的;一般 `guard kill` 跑筆記配方時不清(既有行為,這批不改);一天之內不會自動清。手動清:先確認沒有 choice-kill 或 guard kill 還在跑;在平台根跑 `git worktree list`,找路徑落在暫存資料夾、資料夾名以 `lumos-kill-` 開頭的那幾行;對每一行,把那一行印出的完整路徑逐字貼進 `git worktree remove --force <那一行的完整路徑>`,再把它上一層那個 `lumos-kill-` 開頭的暫存資料夾用完整的字面絕對路徑刪掉,最後 `git worktree prune`。路徑一律逐字貼,不用萬用字元、不用變數接路徑。
- 共用樹的磁碟用量沒有量過:樹活到那個平台跑完,建置產物是各組聯集、覆蓋資料檔累積,平行時乘上子程序數(〈成本〉)。S11 實跑時量一次;量到的數字大到會讓人的磁碟吃緊,就回頭考慮每 N 組換一棵樹。
- 組多時跑不完:總時限不變;引擎照待跑的行帶出來的順序走訪各組,還沒輪到的組的行這次沒有判定。已判成殺掉或存活的行下次不重跑,所以多跑幾次會往後推進;跨組的行被截斷時前面幾組的結果不留,靠收尾點名的 `--only` 指令收斂。幾十個模組的真實專案一次要幾分鐘沒有量過。
- 感染觀測的兩個上限是整次共用的:合併呼叫 6 次、時窗 600 秒,不按組歸零。存活的壞法分散在很多模組組時,後面的組會記成沒觀測。不影響擋不擋(存活照樣是存活),只是那幾行少了「程式狀態有沒有被改變」的補充說明。這批不調上限;回頭條件在下面 2027-01-31 那一行。
- 兩句給人照抄的 `--only` 提示引號不一致:新加的截斷提示過 `_sh_quote`;既有「還有 N 個沒跑」那一帶括號裡的短提示沒有加引號,檔名含空白時照抄會斷。這批不動既有那一句(沒寫表的專案輸出會變,違反 S6),另開問題單處理。
- 既有行為、這批沒動:守衛測試的檔不在平台的 repo 時,選擇點預先替它記一列錯誤;開了覆蓋、其餘測試都沒經過那一行時,照樣會被記成依覆蓋判的存活(沒量過覆蓋的那一支被當成不存在)。這批只擋模組指令表造成的拒絕;這一種在沒寫表的專案也會發生,要不要一起擋另開問題單決定。
- 先跑的組弱逾時會讓整行記跑不出結果、後面的組不跑(既有行為,模組組沿用):有表之後一行跨組比以前常見,這種行會比以前多。它不會判錯(跑不出結果的行下次重跑、推送前那一道照擋),代價是多一次重跑或多一次人看。
- 斷路器的門檻對小組到不了:合併快篩連續失敗 5 次(沒跑到測試)或 15 次(跑到後掛住)才跳開;按組計之後,一組只有幾個壞法時數不到門檻,同一類失敗會在多個組各自重複付一次合併呼叫。失敗的成本有總時限兜底,不會判錯。門檻這批不改:改成多少要有實跑數據。回頭條件見下面的 REVISIT。
- 表有錯時選擇點整次擋下:寫錯一個鍵,所有碰到那個平台的推送都過不了選擇點那一道,直到修好;訊息點名平台與載入時那句錯誤。
- 索引不完整的修補動到前半已經審過的共用查法:有表的平台只要平台根底下任何一個非略過的資料夾列不出來,名字不在索引裡的綁定測試就從「用平台指令跑」變成「證不出」。這是刻意的(原本是安靜跑錯指令),但會讓原本碰巧綠的推送被擋;訊息點名資料夾。
- 未提交警告改扣整份簿記清單:代碼審留痕資料夾這類簿記資料夾裡有沒提交的檔時,殺傷力驗證不再提醒。知識庫放在 repo 子資料夾的佈局,簿記路徑對不上清單,警告照舊每次都印(這支函式既有的限制)。
- 人裁治理帳那一筆的形狀、`_choice_kill_judge` 原因欄的長度上限、治理帳型別表的確切寫法,這份計劃只寫了要加什麼;實作時照那幾支函式現有的寫法加,加的位置記進實作紀錄。
- 另一個會談若同時在改選擇點流程的函式,實作前先問一次、對過改動範圍再動手。
REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 翻治理帳的選擇點 run 事件數兩個數:`cross_left` 大於 0 的筆數(時限到了、跨組的行沒到齊)、`module_groups` 超過十項的筆數(一次跑的模組組超過十個);消費專案的帳不在手上時才改問使用者有沒有碰過。任一個數不是 0,就量那個專案每個平台從頭建置與換模組第一次跑的秒數,重新決定要不要開建置快取、設組數上限、或把隔離樹留給感染觀測那一次;兩個數都是 0、或到期時拿不到帳也問不到答案,就在這一行後面加 `[closed:日期 一句結果]` 結案。
REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 翻治理帳數「判定事件帶 `modules` 而且清單有兩項以上」的筆數(一行跨兩個模組組);有的話抽幾筆看換候選後混到舊候選列的情形有沒有造成誤判存活,有就開計劃讓換候選時把別組的列一起作廢重跑;一筆都沒有就加 `[closed:日期 沒有跨組的行]` 結案。
REVISIT:2027-01-31 五件事各自處理,前三件讀帳、後兩件讀 S11 的驗證紀錄:①翻治理帳的 run 事件:同一個 `head_sha` 有兩筆以上 `cross_left` 大於 0(同一批行連兩次因時限沒到齊),有就開計劃做「前一組的半份結果落盤」;②同一筆 run 的 `module_groups` 裡有兩個以上的組帶 `merge_unclean` 或 `merge_trips`(同一類合併失敗在多個組各自重複),有就開計劃把斷路器改成平台層共用的旗標;③照〈回退〉「跑不出結果太多」的算法數一次實際比例,重定那兩個門檻;④「前一組跑過壞法並還原之後換一個模組第一次跑單支」的秒數與共用樹的磁碟用量有了沒有,有就校正〈成本〉的估算;⑤感染觀測有沒有因次數或時窗用完而記沒觀測的行,有就量一組要幾次呼叫、重定那兩個上限或改成按組分。五件都處理完在這一行後面加 `[closed:日期 一句結果]`;S11 到期還沒做就把日期往後改並寫原因。

## 審計修正紀錄

- r1(2026-12-16,7 席):37 條/blocking 11/四處換了形狀(組鍵改成一律兩格、同一個平台的各組共用一棵工作樹、舊帳存活列改比模組清單、未提交警告改用既有的簿記判法,共涵蓋 7 條),其餘 27 條折入、3 條附理由放行。
- 席報告在 `governance/review-reports/選擇點與人裁依模組換指令/`(`r1-*-sonnet.md`);首輪前掃的留痕是同一個資料夾的 `r1-intake.md`。
- r1 換掉或拿掉的機制:字串與 tuple 混型的組鍵,連同 `_kill_gkey`、`_kill_gkey_split` 兩支小函式;每組一棵隔離工作樹;舊帳比 `aborted` 測試名的例外與 `mod_names` 參數;自己濾治理帳路徑的未提交比對;選擇點端用 `_kill_cfg_load` 載入設定與它的擋下訊息。
- r1 折入新增的機制,以及不加它的最小解為什麼不夠:
  - 共用工作樹(含沿用前的乾淨檢查):最小解是照舊每組一棵,但 30 組時光固定成本就佔總時限 57% 到 87%。
  - `_choice_line_modules` 與「模組清單相同才帶」:最小解是比 `aborted` 的測試名,但依覆蓋判的存活列沒有 `aborted`、`aborted` 會被截、新版寫的真紅列會每次重跑。
  - 截斷時點名跨組的行(`cross_left` 與 `_choice_kill_cross_hint`):最小解是只印既有那句「還有 N 個沒跑」,但使用者不知道哪幾行每次都白跑前半、要單獨跑。
  - 治理帳統計多一個排除條件:最小解是不動讀端,但模組指令表造成的跑不出結果會被算成「同一列號的壞法判定不一致」。
- r1 逐條(zq 正確性、bj 邊界、zh 整合、zy 資源併發、hg 回滾、jg 架構對齊、sj 世界):
  - zq1 折:〈組鍵〉逐列回呼改從當前那一組的標記取 `module`;〈選擇點端〉核對那一條;S1 條款與預期值加一列。
  - zq2 折(併入舊帳換形狀):〈選擇點端〉舊帳;S4。
  - zq3 折:〈狀態逐項去向〉續跑快取那一列明寫查指紋表取組鍵第一格;S2 預期值。
  - zq4 折:〈選擇點端〉「一行跨組時什麼時候寫判定」寫明弱逾時的取捨;〈實務隱患〉一條;S2 預期值一列。
  - zq5 折:〈成本〉走訪順序改成配方第一次出現的順序;〈實務隱患〉與回頭條件跟著改;〈不做〉寫明不改順序。
  - zq6 折:〈狀態逐項去向〉`_choice_kill_body` 那一列明列那處排序。
  - zq7 折:預期值表斷路器那一列改成同一組六行、連續 5 次。
  - zq8 折:〈狀態逐項去向〉`survived` 那一列的理由改成「混成一份」。
  - bj1 折:〈選擇點端〉加速路徑推形狀逐項(合併快篩有,其餘四項沒有);S1 條款、預期值與例設定的說明。
  - bj2 折(併入未提交警告換形狀):〈問題單 13 點處置〉只有簿記檔改過。
  - bj3 折:同 zq5。
  - bj4 折:同 zq3。
  - zh1 折:〈選擇點端〉取設定改用 `load_platforms`、載入出錯不擋不印;S3 條款與兩列預期值。
  - zh2 折:〈選擇點端〉分組說明與同名提醒改在平行判斷之前、不是子程序時印;S4 條款與預期值。
  - zh3 折:〈治理帳〉讀端改準、加一個排除條件;〈不做〉註明這個例外;S4 預期值一列。
  - zh4 折:同 zq5。
  - zh5 折:〈筆記與說明同步清單〉補齊各處並列出檢查詞;S10。
  - zh6 折:同步清單 test-profile-multiplatform 那一項改成實際搜得到的字樣,「別的平台照常」改準。
  - zy1 折(換形狀):〈共用工作樹〉;〈成本〉重算;S12。
  - zy2 折:〈選擇點端〉寫判定的時機與截斷時點名;〈不做〉不做半份落盤與回頭條件;S2 預期值。
  - zy3 折:同 zq5。
  - zy4 放行:門檻對小組到不了只是多付幾次合併呼叫,有總時限兜底、不會判錯;改門檻要實跑數據。〈實務隱患〉一條與 REVISIT。
  - zy5 折:〈成本〉平行那一條與〈不做〉組數上限那一條改對(同時開的樹數等於子程序數、各付固定成本與索引掃描)。
  - hg1 折:〈回退〉補什麼時候退、退完的實際後果、怎麼確認退成功;〈實務隱患〉不可逆那一條補寫錯怎麼補救。
  - hg2 放行:專案規矩一個功能一個提交,不拆;〈回退〉寫明三點退回後各自回到什麼行為與撿回來的做法。
  - hg3 放行:`killing_module` 只供人看、沒有閘讀它;補救是問題單記一筆、那一行內容變了自然重判,不開作廢路徑。〈實務隱患〉不可逆那一條。
  - hg4、hg5 折(換形狀):〈選擇點端〉舊帳;〈治理帳〉`modules` 與縮帳;S4 六列預期值。
  - hg6 折:〈回退〉開頭的合入方式。
  - hg7 折:S6 條款與新的小節〈沒寫表的專案不變怎麼釘〉(對照怎麼來、比哪些、正規化哪些欄位、不讀檔;S6 是維持既有行為的條款,規格閘不收它的預期值列,所以寫在做法)。
  - hg8 折:S7 條款與一列預期值(假帳過統計、模擬舊版讀端)。
  - hg9 折:同 zq4。
  - jg1 折(換形狀):〈組鍵〉;〈狀態逐項去向〉整張;預期值表的組鍵寫法。
  - jg2 折(換形狀):〈問題單 13 點處置〉只有簿記檔改過;S9;同步清單加 [[Systems/代碼審修正關卡]]。
  - sj1 折:〈依據來源〉第 2 列與 PRIOR-ART ②改引 gradle-pitest-plugin 的說明與 Stryker.NET 設定頁,pitest.org 那一頁只留它真的支持的那一句。
  - sj2 折:PRIOR-ART ③、⑤與〈依據來源〉第 1 列照原文改。
  - sj3 折:〈不做〉建置快取那一條與〈依據來源〉對應列的理由改寫。
- r2(2026-12-16,7 席):34 條/blocking 3/沒有再換形狀,33 條折入、1 條附理由放行;這一輪只多兩個小東西(`modules` 每項多一格指令短雜湊、run 事件多一個整數欄位 `cross_left`),其餘都是改寫說法、改預期值、重用既有函式。
- r2 席報告在同一個資料夾(`r2-*-sonnet.md`)。
- r2 新增的兩個小東西,以及不加它的最小解為什麼不夠:
  - `modules` 每項改成兩格(加指令短雜湊):最小解是只比模組資料夾,但模組沒變、只改表裡那條指令字串時,舊的存活列(可能是用錯的指令量的)會一直被帶過去。
  - run 事件的 `cross_left`:最小解是只在終端點名,但落盤與否的回頭條件要數「同一批行連著幾次沒到齊」,帳上沒有這個數就永遠數不到。
- r2 重用既有函式取代自己寫的:共用樹的乾淨檢查改用 `_dirty_non_bookkeeping`;`_choice_gkeys` 的載入改成直接叫 `_guard_kill_cfg`;截斷提示的參數過 `_sh_quote`;組標籤照前半「平台 X 模組 Y」的字樣。
- r2 逐條(編號加 2 字頭):
  - 2zq1 折(blocking):〈選擇點端〉新增「依覆蓋判存活的捷徑不收被拒的測試」;擋在 `cov_judge` 一處、預先寫的列帶 `pre`;只擋模組指令表的拒絕,「檔不在 repo」照舊並記進〈實務隱患〉;〈狀態逐項去向〉兩列;S3 條款與三列預期值;〈沒寫表的專案不變怎麼釘〉一條。
  - 2zq2 折:S12 同名組排最後那一列重排配方並加後面的平台。
  - 2zq3 折:〈共用工作樹〉「同一時間開著幾棵樹」;〈不做〉組數上限、〈成本〉平行、〈沒寫表的專案不變怎麼釘〉開樹與收樹改對;S12 加一列兩平台交錯。
  - 2zq4 折:`cross_left` 只算引擎真的交回過列的行(同一個 `pre` 標記);S2 一列預期值。
  - 2bj1 折:S12 補「起點提交變了」「乾淨檢查回查不到」「帶 `--keep-worktree`」各一列;〈依據來源〉補取不到絕對路徑一列。
  - 2bj2 折:S2 斷路器那一列的假腳本改成合併基準照綠、套上壞法後的合併呼叫才逾時。
  - 2bj3 折:同 2zq3。
  - 2bj4 折:S9 第二列寫明固定件並加一列對照;〈問題單 13 點處置〉那一條的代價補上這個限制。
  - 2bj5 折:〈沒寫表的專案不變怎麼釘〉那個例外改成明寫「期望這一句不出現」。
  - 2bj6 折:截斷提示的 `--only` 參數過 `_sh_quote`;既有那句短提示不動(改了沒寫表的輸出會變),不一致記進〈實務隱患〉;S2 一列預期值。
  - 2zh1 折(blocking):〈既有測試要翻的清單〉整節重做(搜法、逐支、處數、永遠為真的斷言、命中但不用改的);假現場定死「測試全改、程式不留退路」。
  - 2zh2 折:〈共用工作樹〉`--keep-worktree` 那一條改準;同步清單補 [[Systems/guard-kill]] 兩處與 skill 說明兩句;S12 一列。
  - 2zh3 折:同 2zq3。
  - 2zh4 折:S10 檢查詞換成只會命中這件事的,每個附命中數。
  - 2zh5 折:〈選擇點端〉舊帳寫明推送前那一道不看 `modules`;S7 條款與一列預期值。
  - 2zh6 折:同 2zq2、2bj1。
  - 2zy1 折:〈成本〉下界的理由改對(前一組還原後要重編),8% 與 19% 標明是不含這項的最小值,寫明 S11 的量測口徑。
  - 2zy2 折:感染觀測的兩個上限整次共用寫進〈成本〉〈實務隱患〉〈不做〉,不調上限、有回頭條件;S1 那一列註明只測單一模組。
  - 2zy3 折:run 事件加 `cross_left`;三行回頭條件改成讀帳上數得到的東西。
  - 2zy4 折:磁碟用量寫進〈共用工作樹〉〈成本〉〈實務隱患〉,併進 S11 要量的項目;同 2zq3。
  - 2hg1 折:〈回退〉觸發條件重寫成帳上數得出來的(把基準不綠算進去、「連續兩次執行」改成最近 7 天);「判反了」明寫不是帳上條件。
  - 2hg2 折:〈怎麼確認退成功〉五道照程式行為改對(查測試不在了改用 `--list`、列出八支測試名;選擇點那一道換一行)。
  - 2hg3 放行(不加共用工作樹的關閉開關):理由寫在〈回退〉——共用只影響成本與殘留,判定有沒有受影響由 S11 的對照驗,`--only` 單跑就是不共用的對照組。同一條的另一半折:〈回退〉「一般殺傷力驗證不受影響」改對(共用樹與未提交警告會跟著退)。
  - 2hg4 折:`modules` 每項兩格,指令字串變了也重跑;寫明不併進 `tests_sha` 的理由與感染觀測的舊事實怎麼被蓋過;S4 條款與三列預期值。
  - 2hg5 折:同 2zy3;被強殺留下的共用樹誰清、怎麼認、怎麼手動清寫進〈實務隱患〉,〈共用工作樹〉「清殘骸」那一條改準。
  - 2jg1 折(blocking):乾淨檢查改用 `_dirty_non_bookkeeping`,回查不到當不乾淨;寫明它在樹裡會把簿記檔扣掉、為什麼不算問題;S12 條款與一列預期值。
  - 2jg2 折:〈共用工作樹〉寫明為什麼用 `ExitStack`、這支檔沒有先例;〈依據來源〉一列。
  - 2jg3 折:`_choice_gkeys` 直接重用 `_guard_kill_cfg`、接走它印的字,不另包一層;S3 那一列改成丟 `ValueError` 的內容。
  - 2jg4 折:截斷提示跟「還有 N 個沒跑」同一個輸出流(標準輸出);S2 預期值。
  - 2jg5 折:組標籤照「平台 X 模組 Y」;S4 預期值字面跟著改。
  - 2jg6 折:同 2hg4。
  - 2sj1 折:〈依據來源〉共用工作樹那一列與 PRIOR-ART ⑥分開寫「官方講的」與「自己的推論」;PRIOR-ART ⑤「唯一的解法」改成「串中有人提到」。
  - 2sj2 折:同 2hg4;PRIOR-ART ⑨與〈依據來源〉舊帳那一列補 Bazel 與 StrykerJS。
  - 2sj3 折:PRIOR-ART ⑥、⑧與〈依據來源〉補 Gradle 增量建置頁(對應既有的錯開修改時間機制)與 cargo-mutants 的原地模式。

## 實作紀錄

(實作時記:同步清單逐處核對與逐詞搜尋的結果、共用工作樹暫存資料夾裡各檔是不是用前重寫、S6 正規化欄位的最後清單、既有測試搜到要翻的條目、治理帳新欄位加在哪幾支函式。)
