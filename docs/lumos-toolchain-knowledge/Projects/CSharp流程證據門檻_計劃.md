---
type: project
status: done
created: 2026-12-13
updated: 2026-12-13
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/棧別提問表態閘
  - Systems/效能檢核目錄
  - Systems/csharp規則包
  - Systems/每輪修補差異派工
  - Systems/補新語言SOP
related:
  - "[[Projects/CSharp架構與流程補強_調研]]"
  - "[[Projects/CSharp介面契約差異閘_計劃]]"
  - "[[Projects/後端工程提問與證據擴充_計劃]]"
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Systems/棧別提問表態閘]]"
---
# CSharp流程證據門檻_計劃

> 白話:C# 改動寫到「收訊息」「多步驟、失敗要補償」或「外呼重試設定」時,推送前要求附測試當證據:同一則訊息重送(依序、同時、做到一半失敗後重投)只做一次、每一步各失敗一次都補償對、補償重跑沒副作用、對方可能已做完的請求(外呼逾時、對沖重送、資料庫提交結果不明、訊息重試)不會被重做。做法是在既有的「棧別檢核題」加四題(碰到那類寫法才出題),而且這四題的證據**只收測試**,不收「指到某一行程式」——指到程式只能證明寫了,證明不了重送時真的只做一次。

調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制與不做清單〉第 2 個的設計。程式還沒寫。

## 摘要

- **做什麼**:C# 題組加四題,都是只看形狀(`shape_only`,改動大也不會整組亮,只有寫到對應寫法才亮);題號照全表格式守衛只用一個連字號:
  - `cs-dedupe`:訊息消費者(MassTransit、NServiceBus、Rebus、CAP、Wolverine、Azure Service Bus 含 Functions 觸發、Event Hubs、儲存體佇列、RabbitMQ.Client、Kafka、Brighter、eShop 慣例的整合事件處理器;完整觸發字見範圍 1)——同一則訊息重送,業務副作用只發生一次。
  - `cs-compensate`:多步驟流程(saga、狀態機、routing slip、Durable Task 編排、名稱帶補償)——每一步各失敗一次,已完成的步驟都正確補償;收到重複、亂序或同時打到同一實例的事件時狀態不走錯。
  - `cs-comprerun`:同上觸發——補償重跑一次(含做到一半中斷後續做、補償與遲到成功的原步驟同時發生),結果跟跑一次一樣。
  - `cs-timeoutdone`:上面的流程寫法,**或**外呼重試設定(兩者任一出現就亮)——對方可能已做完的請求(外呼逾時後重試或補償、對沖重送、資料庫提交結果不明的整筆重跑、訊息重試)不會被重做一次。
- **證據只收測試**:這四題答「已處理」時證據必須是 `test:<名>`;證據寫成 `path:line` 的,表態寫入時就擋,推送前讀治理帳時也擋(帳是能手改的,讀側不信寫側)。
- **取不到證據**:要 Docker 或真中介軟體才跑得起來的,照既有規則答 `todo` 附 Issue(調研說的「未取證」),不准答已處理。
- **不綁框架**:題目寫語意,觸發字只是認出「這裡在收訊息/在做多步驟流程/在設重試」。

## 為什麼

- 新公司必備技能包含「分散式交易、補償機制、對帳流程」;這類 bug 多半在重送、部分失敗、逾時時才出現,一般單元測試跑不到。
- 既有 C# 型錄〈情境決策表〉D-3(補償)、D-11(佇列確認與重複)、D-14(不重試不冪等的外呼)已寫好標準做法,但只給人看、不出題;推送前沒有任何一道會問。
- 只問「有沒有照做」的題,AI 指到一行程式就能交差。調研引的官方說法一致:去重或冪等要用「同一則訊息送兩次、副作用一次」驗,不是看有沒有開 outbox(〈依據來源〉)。所以證據只收測試。

## 用詞

- **棧別檢核題**:`scripts/lumos` 的 `_STACK_QUESTION_SPECS`,每題 `{id, q, when}`;推送前改動行碰到 `when` 的題要在 `lumos code-loop dispositions` 表態(satisfied 附證據、na 附理由、todo 附 Issue、tension)。家是 [[Systems/棧別提問表態閘]]。
- **只看形狀**(`shape_only`):不因改動超過行數門檻整組亮、不進改檔前推播的整組清單。
- **表態四種答法**:satisfied(已處理,附一個證據:`path:line` 或 `test:<名>`)、na(不適用,理由去空白標點後中文 ≥10 字或總長 ≥25 字)、todo(還沒做,附一篇開著的 `Issues/` 筆記,理由同 na 門檻)、tension(這題的做法跟鄰居不同,附既有寫法清單、隱患、建議與選了哪邊;選建議做法時另附證據)。
- **治理帳**:`docs/.governance-log.jsonl`,表態寫進這份帳;推送前從帳重建紀錄來核對。
- **寫側/讀側**:寫側是 `lumos code-loop dispositions` 收表態時驗形狀(`_dispositions_validate`,satisfied 交給 `_disp_satisfied_shape`、tension 交給 `_dispositions_tension_shape`);讀側是推送前 `code-loop check` 核對每一題的 `_one`(satisfied 與 tension 選建議做法的證據都經過它裡面的 `_ev`)。
- **型錄 D-列**:C# 型錄 `skills/csharp-idioms/checks-catalog.md`〈情境決策表〉的列號(D-1 到 D-16),每列寫一個情境的標準做法與例外。
- **在途分支**:已經表態、還沒推上去的分支。
- **`--carry`**:`lumos pitfalls --diff … --dispositions-template --carry` 產表態樣板時,把同一分支上一次表態裡 id 相同且仍適用的答案帶過來,新題留空要人答;題目表裡已沒有的 id 不帶。
- **寫側與讀側版本錯開**:消費專案的推送掛鉤與 CI 跑 repo 裡的 `scripts/lumos`,人寫表態常用裝在本機的 `lumos`;兩份可以是不同版本。

## 四題原文

題目原文是這個功能的實質內容,實作照下面逐字寫進 `q`(標點可依既有題目風格微調,語意不改):

- `cs-dedupe`:「收訊息的處理:同一則訊息重送時,業務副作用只發生一次嗎?測試要涵蓋三種重送:依序送兩次;兩份同時處理(鎖過期重投時前一份還在跑);處理到一半失敗後重投,不漏做也不多做。去重標記要跟業務寫入在同一個交易、靠唯一鍵擋第二份,擋下的那一份要被當成重複確認掉(不丟例外、不進重試或死信)(型錄 D-11)。同時處理那種要用能真的開兩條連線、會擋唯一鍵的資料庫測(EF Core InMemory、單一共用連線的 SQLite in-memory 都不算),做不到的答 todo 附 Issue。三種通常是幾支測試:證據填最直接的一支(test:<名>),其餘寫進 reason。要真中介軟體才測得到的答 todo 附 Issue。」
- `cs-compensate`:「多步驟流程:每一步各失敗一次,已完成的步驟都正確補償嗎?流程收到重複或亂序的事件、或兩個事件同時打到同一個流程實例時,狀態不會走錯或被後寫蓋掉嗎?附一支測試(test:<名>)(型錄 D-3)。要真中介軟體或真資料庫才測得到的答 todo 附 Issue。」
- `cs-comprerun`:「補償重跑一次(含補償做到一半中斷後續做、補償已啟動時原步驟才遲到成功),結果跟只跑一次一樣嗎?附一支測試(test:<名>)(型錄 D-3)。要真中介軟體才測得到的答 todo 附 Issue。」
- `cs-timeoutdone`:「對方可能已經做完、這邊卻再做一次:外呼逾時後的重試或補償、並行對沖(hedging)重送的慢請求、資料庫提交結果不明時的整筆重跑、訊息重試重跑處理器——這些情況下不會重做一次嗎?不冪等的呼叫沒有被自動重試嗎?附一支測試(test:<名>)(型錄 D-14)。要真外部服務才測得到的答 todo 附 Issue。」

## 範圍

1. **四題加進 C# 題組**:`_STACK_QUESTION_SPECS["cs"]` 加 `cs-dedupe`、`cs-compensate`、`cs-comprerun`、`cs-timeoutdone`,都帶 `shape_only: True`,題目原文照〈四題原文〉。觸發字(不分大小寫,沿用既有比對,先剝字串與註解):
   - 消費者:`IConsumer\s*<`、`ConsumeContext\s*<`、`AddConsumer`、`IHandleMessages\s*<`、`ICapSubscribe`、`\[CapSubscribe`、`\bWolverine\b`、`(?:Add|Use)Wolverine`、`ServiceBusProcessor`、`ServiceBusReceiver`、`ProcessMessageAsync`、`ServiceBusTrigger`、`RabbitMQTrigger`、`KafkaTrigger`、`EventHubTrigger`、`QueueTrigger`、`EventProcessorClient`、`BasicConsume`、`EventingBasicConsumer`、`ConsumerBuilder\s*<`、`IIntegrationEventHandler\s*<`、`Paramore\.Brighter`。
   - 多步驟流程(三題共用):`MassTransitStateMachine`、`Automatonymous`、`Saga`(不加字邊界,`AddSagaStateMachine` 也要亮)、`RoutingSlip`、`Compensat`、`TaskOrchestrator`、`OrchestrationTrigger`、`DurableTask`。這串定成一個模組常數(比照外部回應碼題共用的 `_EXTCODE_WHEN`),三題都引用它,不各抄一份。
   - 逾時題 = 上面流程常數,或外呼重試設定:`AddStandardResilienceHandler`、`AddResilienceHandler`、`AddStandardHedgingHandler`、`AddHedging`、`\.AddRetry\(`、`\.Retry\(`、`WaitAndRetry`、`RetryAsync`、`RetryForever`、`MaxRetryAttempts`、`DisableForUnsafeHttpMethods`、`EnableRetryOnFailure`、`UseMessageRetry`。對沖(hedging)會並行重送慢請求、EF Core 連線韌性會在提交結果不明時整筆重跑、MassTransit 訊息重試會重跑處理器,都是「對方可能已做完又被重做」的來源。不收冪等鍵字樣(`Idempotency-Key`、`IdempotencyKey`):伺服端收標頭的程式也會出現它,會被問錯題(那是型錄 D-10 的伺服端情境,不在這份)。
2. **證據只收測試**:題目表加旗標 `test_evidence_only: True`(只這四題帶;命名照 `shape_only`、`android_only` 的「…_only」慣例;不叫 `test_only`,那個字已用在別處的規則欄位)。兩側共用一支小函式(判「這題帶旗標而證據不是 `test:` 開頭」,回錯誤句或空),規格一律用既有的 `_stack_spec_by_id(qid)` 取,不另寫迴圈查表:
   - 寫側:在 `_dispositions_validate` 的迴圈裡、形狀函式回來之後依題號呼叫(比照 `kt-situation` 在迴圈裡分流的先例);satisfied 與 tension 選 suggested 兩條都判。
   - 讀側:在 `_one` 裡 satisfied 與 tension 選建議做法兩條路共用的 `_ev` 之前判(讀側的 tension 形狀函式帶 `check_evidence=False`、不驗證據,所以判斷不能放進形狀函式)。
   - 共用函式只在形狀函式回空(證據形狀本身合法)時才呼叫;形狀函式已回錯(型別錯、要附 evidence、`path:line` 切不開)就不再加「這題要指到一支測試」,同一題不出兩句錯誤。共用函式本身遇到非字串、null、空字串也回空。
   - 錯誤句「這題要指到一支測試(test:<名>);指到程式行只證明寫了,證明不了重送、失敗、逾時時的行為」。`test:` 前綴照既有寫法分大小寫比。
   - 提示文字分題走既有的 `fmt=` 往下傳(`_disp_value_type_err` 的 docstring 記過:不准事後 `.replace` 改句子):新增常數 `_DISP_TEST_EVIDENCE_FMT = ("test:<名>", ";這題只收測試,多支測試挑最直接的一支,其餘寫進 reason")`;`_disp_type_err`、`_disp_satisfied_shape`、`_dispositions_tension_shape` 各加一個選填參數 `fmt=None`(函式內 `fmt = fmt or _DISP_EVIDENCE_FMT`;不直接寫 `fmt=_DISP_EVIDENCE_FMT`,因為 `_disp_type_err` 定義在常數之前,預設值在定義時求值會載入失敗),只有 `_dispositions_validate` 迴圈與讀側 `_one` 對帶旗標的題傳新常數。缺 evidence 的句子用 `fmt[0]` 組句、預設情境逐字不變:`_disp_satisfied_shape` 的「satisfied 要附 evidence({fmt[0]})」;`_dispositions_tension_shape` 的句子保留前綴,寫成「chosen=suggested 要附 evidence(這次改動裡採新做法的那一行 path:line,或 test:<名>)」——帶旗標時改成「chosen=suggested 要附 evidence(test:<名>)」,兩種逐字列進條款測試。`code-loop dispositions` 擋下時印的全題共用規則行補半句「帶 test_evidence_only 的題只收 test:」。表態樣板不另加欄位:四題的題目原文已寫「附一支測試(test:<名>)」,樣板帶出題目原文就夠了。其他題照舊收 `path:line`。
   - 跟 `needs_backing` 的分工:`test_evidence_only` 硬擋證據**種類**(不是測試就不收);`needs_backing` 管證據**強度**(寫表態時用變異測試確認那支測試會被改壞的程式打紅,沒背書只提醒)。兩者互相獨立,一題可以同時帶;這一版四題只帶前者(見〈不做〉)。
3. **文件與提示句同步**(凡寫「satisfied 可附 path:line」或「情境決策表不出題」的地方都要對這四題講清例外):[noclause:四個 id 由 t_stack_question_triggers 全表比對與題號格式守衛守住;文件句子沒有機械守衛,靠實作提交前照本節清單逐處打開確認,回頭條件見 REVISIT]
   - [[Systems/效能檢核目錄]]:〈題目 id 對照〉加四列與 `cs-extcode`(只補 cs 題組;其他棧在這張表缺的列是既有漂移,不在這份);〈①動手改代碼前〉那一列的全表題數整串照 `_STACK_QUESTION_SPECS` 實際題數重寫(cs 改 10,kt 現有 11 也一起訂正),同一節表態那列「satisfied(證據 path:line/test:名…)」補一句這四題只收 test:。
   - [[Systems/棧別提問表態閘]]:補一行旗標說明(仿既有 `needs_backing` 那行的寫法)與一行版本錯開的 RULE(見〈實務隱患〉版本錯開);寫「satisfied 附 path:line 或 test:」的段落補這四題的例外。
   - 指令說明(家是 [[Systems/每輪修補差異派工]]):`skills/lumos-code-loop/SKILL.md` 與它的 `reference.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 裡講表態 satisfied 證據的句子補一句「帶 test_evidence_only 的題只收 test:」。
   - C# 型錄 `skills/csharp-idioms/checks-catalog.md`〈情境決策表〉開頭說明:把原本「這張表不出題、不擋推送」這類句子的主詞限縮成「這張表本身」,再補一句「D-3、D-11、D-14 的情境另由這四題在推送前問;D-2(outbox)與 D-10(伺服端冪等鍵)不在題內」;觸發字仍是無。不刪「不接閘」字樣(測試 `t_cs_skill_points_to_catalog` 釘著 SKILL.md 開頭要有「審查」與「不接閘」)。`skills/csharp-idioms/SKILL.md` 開頭指路句(「推送前不出題、不擋」)與 [[Systems/csharp規則包]] 型錄說明(「不接閘的〈情境決策表〉」)照同一方式限縮加補。
   - [[Systems/csharp規則包]] 那條「情境決策表只給審查參考、不接閘」的 WHY(綁 `t_cs_situations_content_only`):表不接閘這個決定不變,但它的「代價:這四類只靠審查」對 D-3、D-11、D-14 不再成立;照筆記規矩把原行標 `[status:superseded]` `[被取代:[[Projects/CSharp流程證據門檻_計劃]]]`,另寫一條新 WHY(表仍不接閘;D-3、D-11、D-14 改由檢核題問、證據只收測試;D-2、D-10 仍只靠審查),測試綁定照舊。
   - [[Systems/補新語言SOP]] 那行各棧題數參考照實際題數重寫(cs 從 5 改成不含外部回應碼題的 9,其他棧照 `_STACK_QUESTION_SPECS` 一併訂正)。
   - [[Projects/CSharp後端平移總路線_計劃]] 寫「前四類寫成型錄〈情境決策表〉給審查參考」的兩處補一句指向這份。
   - 測試總檔全表 id 守衛 `t_stack_question_triggers` 加四個 id;四個 id 都要過同一支測試裡的題號格式守衛(只一個連字號),不放寬守衛。

## 不做

- **不判測試寫得對不對**:只要求指到存在的測試;那支測試是不是真的送兩次、真的讓每一步失敗,交給代碼審的審查席判(見〈照實講的限制〉)。要機械驗得另做「破壞測試背書」(`needs_backing`),這一版不加:它要在消費專案本機跑變異測試,C# 這邊還沒有對應的破壞配方。
- **不擋被跳過或空殼的測試**:`[Fact(Skip=…)]`、空方法體照樣被測試索引收進去;要擋得改共用的測試索引(全棧共用),不在這份。
- **不出 outbox 題(型錄 D-2)與伺服端冪等鍵題(型錄 D-10)**:存完到發送之間掛掉不能丟事件、伺服端收冪等鍵要複合鍵與同鍵不同內容回 422,是另外兩個情境,要另寫題目與觸發字;這份只做 D-3、D-11、D-14。
- **不做靜態規則**:`autoAck: true`、沒開 publisher confirms、佇列沒 DLX 這類可靜態抓的,調研列為另一件事(告警規則包),不在這份。
- **不接情境決策表出題**:Kotlin 那套切段、盲判、引規格的情境題不延伸到 C#;那張表維持只給人看。
- **不做「對調順序」題**:調研說只對聲稱順序敏感的消費者要求,認不出誰聲稱,不出題;`cs-compensate` 只問流程本身收到亂序事件時狀態不走錯。
- **不綁框架、不提供測試範本程式**:測試範本(「同一 MessageId 送兩次」的寫法)留給 csharp-idioms 之後補。
- **不做版本檢查機制**:見〈實務隱患〉版本錯開。
- **不問去重紀錄保留多久**:去重標記被清理或過期後才重投(例:死信佇列久後重放)會穿過去重;這是保留期限的設計題,不在四題原文,列進〈照實講的限制〉。
- **不在表態樣板關掉這四題的張力提示**:見〈實務隱患〉AI 逃題。

## 實務隱患

- **觸發字誤觸發**:`Saga`、`Compensat` 不分大小寫且不加字邊界,識別字如變數名 `sagaId`、類別名 `CompensationService` 都會亮;整行註解與字串裡的字樣不會(比對前已剝掉;但 `//` 前後任一邊沒空白的行尾註解,例 `var a = 1;// Saga` 或 `var a = 1; //Saga`,以及多行區塊註解中間不以 `*` 開頭的行不會被剝,是既有比對的行為)。單有重試設定(例:一般 HttpClient 掛 `AddStandardResilienceHandler`)也會亮逾時題,要答 na 或附測試;型錄 D-14 的標準修法 `DisableForUnsafeHttpMethods` 本身也是觸發字,加上這行修法同樣會被問一次(修法行正是該附測試證明不重試的時候)。已排除:只看形狀的題誤亮代價是多答一題(可答 na 附理由),漏亮代價是沒人問;寧可多問。
- **觸發字漏觸發**:觸發只看差異裡的改動行(含刪除行),不看上下文行;只改處理器或流程的方法內文、類別宣告與註冊不在差異裡就不亮——所有框架都一樣,不只 Wolverine(Wolverine 的處理器另外是慣例命名、沒有介面)。拿掉冪等檢查那一刻最需要問,反而最不會亮。照實寫進〈照實講的限制〉;要補得另開「改動所在函式」的脈絡機制,不在這份。
- **刪除行也亮**:拿掉消費者或流程那次也會被問(刪除行也算觸發,是既有比對的行為)。已排除:答 na 附理由即可。
- **AI 逃題**:na 只要理由過門檻;tension 選 `existing`(沿用既有寫法)只要附既有寫法的 `path:line` 與兩段過門檻的隱患、建議,也不需要測試(寫側只在選 suggested 時驗證據,讀側 existing 那條不經 `_ev`)。而且表態樣板會主動推這條路:新觸發字在同目錄兄弟檔沒出現過時(例:某目錄第一次寫消費者),張力候選會在樣板帶「status 填 tension」的提示。已排除:兩條都是所有檢核題共通的自填理由逃口,tension 在 `code-loop check` 印成 ⚠ 讓人裁,表態也附進派工鏡頭給審查席反駁;張力候選是對全表一致的機制,為四題另開例外會在候選計算裡多一條分流、而 ⚠ 照樣攤人,不在這份另加限制。
- **既有在途分支**:加題後,已表態但碰到新觸發字的分支推送時會被要求補答(`--carry` 帶過舊答案,新題留空要人答)。已通過代碼審的分支若為了答 satisfied 而新增測試檔,或為了答 todo 新建一篇 `Issues/` 筆記,都算改動(Issues 不在簿記白名單),代碼審留痕照既有規則失效、要重審;只有引用一篇已存在的 Issue 才不會。已排除:題目表改動本來就這樣,不另開過渡期。
- **寫側與讀側版本錯開**:推送閘跑 repo 裡的 `scripts/lumos`,寫表態常用本機 `lumos`。讀側新、寫側舊:讀側要四題,舊寫側回「不是題目表裡的 id」;讀側舊:四題與證據限制都不生效,也沒有提醒。同一張表態閘已有先例(盲判紀錄多了 spec 欄,靠一條 RULE 要求各台機器 `lumos update`)。處理:上主線時在 [[Systems/棧別提問表態閘]] 寫一行 `RULE:新增檢核題上主線後,寫表態的 lumos 要跟推送閘同版本(先 lumos update,或直接用 python3.14 scripts/lumos code-loop dispositions);舊版寫側會回「不是題目表裡的 id」,舊版讀側不會問新題 [依據:相容] [since:<上主線日>] [retire:人裁] [until:2027-03-31] [confirmed:<上主線日>]`。不加版本檢查機制:不加它的最小解是這條 RULE 加升級順序(先更新推送閘那份、寫側跟上),跟業界「伺服端先升、用戶端跟上」的升級順序同一個形狀;每次加題都有同樣的版本窗口,`LUMOS_VERSION` 是粗標籤不隨內容變,要做得另開全題表的指紋機制,不該掛在這份。
- **要求的測試本身又觸發四題**:測試檔排除只看路徑形狀(`test_` 開頭、`tests/` 目錄等),.NET 慣例的 `Orders.Tests/OrderTests.cs` 不會被排除;送兩次、補償重跑的測試裡會有 `IConsumer<`、`Compensat` 字樣,同一分支四題照樣只答一次。已排除:只是多出現一次,不會循環;不為這份另加測試專案排除(寧可多問)。
- **工具鏈自己的 C# 範例檔**:本 repo 的 ast-grep C# 範例檔(`configs/ast-grep/csharp-choice/samples/` 底下)含重試設定字樣,但規則包範例檔整批被棧別觸發排除(`_RULEPACK_SAMPLE_RE`),改它不會出這幾題。已排除:既有排除已涵蓋。
- **讀側與寫側不一致**:只改寫側,手改帳就繞過。已排除:範圍 2 明寫兩側共用同一支判斷。
- 資安、資料遷移、不可逆操作:不碰(只改題目表與表態形狀驗證,不寫檔、不連網、不刪東西)。已排除:理由同前。觸發比對沿用既有 `_stack_norm_line`,新觸發字都是字面量或單一 `\s*`,沒有巢狀量詞。

## 照實講的限制

- 只證明「有一支這個名字的測試存在」,不證明它測的是題目問的事;`cs-dedupe` 要求的三種重送通常是幾支測試,證據只收一支名字,其餘寫在 reason,齊不齊工具不驗;被跳過(`Skip`)或空方法體的測試照樣算數,同一支舊測試也能同時當四題的證據。證明力靠代碼審的審查席判。
- 寫側只驗 `test:` 前綴與名字形狀;`test:src/Order.cs:12` 這類寫法寫側會收、讀側在測試索引找不到才擋。多平台專案的平台前綴不驗是不是 C# 那個平台的測試。都是既有 `test:` 證據的行為。
- 觸發靠字面,框架以外的自寫消費迴圈(自己 `while` 拉訊息)與自寫重試迴圈(型錄 D-14 講的 `for` 重試)認不出;只改方法內文不亮(見〈實務隱患〉)。觸發字沒收的有名框架:Hangfire 背景工作的自動重試、AWS SQS、Dapr 訂閱、EasyNetQ、Azure SDK 用戶端的重試選項;Brighter 與 Wolverine 只在 `using` 或註冊那行亮,處理器類別本身不亮。
- 測試要用能真的開兩條連線、會擋唯一鍵的資料庫(不收 EF Core InMemory 與單一共用連線的 SQLite in-memory),只寫在題目原文裡,工具不驗。
- 去重紀錄過期或被清理後才重投(死信久後重放)不在題目內。
- 只認 `.cs` 檔的改動行;`.cshtml`、`.razor`、`.csx` 不亮。
- 狀態機只認 MassTransit(含 Automatonymous);Stateless 這類通用狀態機函式庫的 `StateMachine<` 不收(太通用,多半不是跨服務流程)。
- 證據要求沒有真中介軟體語意(重投遞旗標、順序、DLX);程序內測試匯流排驗不到這些(調研〈已知限制〉)。

PRIOR-ART: 調研查過的世界做法——Microsoft 補償交易模式、microservices.io 冪等消費者、Azure Service Bus 結算說明、NServiceBus outbox 文件都把「重送時副作用只一次」「補償要冪等、可續做」寫成要驗的行為,不是看設定;同時處理的重送要靠唯一鍵當序列化點、應用層先查後寫擋不住(inbox 模式);業界沒有「對每個消費者自動送兩次」的通用工具(調研〈事件驅動〉),所以要求附手寫測試。本工具內部借既有的棧別檢核題與表態閘(題目、觸發、表態、讀側核對都現成),只加一個旗標;同類先例是 [[Projects/後端工程提問與證據擴充_計劃]] 替 Kotlin 後端加的兩題。

RETIRE-IF: 上線後八週內四題在所有接入專案合計零觸發,或答 na 的筆數多過 satisfied 加 todo(以「分支 × 題」去重計數,`--carry` 帶過的同一答案不重複算;題目多半被當噪音)→ 攤給人裁要不要撤或改觸發字;使用者確認不再以 C#/.NET 後端為主 → 停止擴充、只維持不壞。

REVISIT:2027-02-28 數四題在接入專案的觸發與表態分布(satisfied、na、todo 各幾筆,以分支 × 題去重),照 RETIRE-IF 判

REVISIT:[when-status:Projects/CSharp流程證據門檻_計劃=done][by:2027-01-31] 照範圍 3 清單逐處打開確認文件句子都同步了(grep 至少用「path:line」與「test:」兩詞分開搜、「不出題」「不接閘」「cs=」,同一句在程式與文件有好幾種寫法);漏了就補,同類漏第二次就另開文件題數的機械守衛 [closed:2026-12-13 改完成前照清單逐處搜過,只有表態閘那篇合約候選行漏了例外,已補上]

## 舊否決比對

2026-12-13 跑 `lumos rejections` 按概念比對,沒有撞到否決;另有一條既有決策的前提被部分改寫:
- [[Systems/csharp規則包]]「情境決策表只給審查參考、不接閘」(不選:硬收成選擇點列、替 C# 另做情境題鏈;代價:這四類只靠審查)——表不接閘、不另做情境題鏈都照舊;只有「只靠審查」這個代價對 D-3、D-11、D-14 改了,處理見範圍 3(原行標被取代、另寫新 WHY)。
- [[Projects/CSharp架構與流程補強_調研]] 建議「優先把既有那幾列接上電,不另開一張表」——這份沒有另開表,是用既有的棧別檢核題通道接上 D-3、D-11、D-14 三列;型錄那張表本身維持不出題,因為情境題的切段、盲判、引規格鏈只有 Kotlin 有。
- [[Projects/Room資料庫測試守衛_計劃]] 否決過「題組表態(只問不擋)」——那裡程式看得出升級路徑缺不缺,能真擋;這份要的是重送、失敗、逾時時的行為,程式看不出來,只能要測試證據,形狀不同。
- [[Projects/CSharp架構與流程補強_調研]]「兩階段提交只做檢核題」——一致,這份正是檢核題。
- [[Projects/Android寫法回合結束檢查與改檔前推列_計劃]]「不另起剝字串與觸發比對」——一致,這份沿用棧別提問的同一條比對通道。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 消費者要冪等、證據是「同一訊息送兩次副作用一次」 | 冪等消費者模式;Service Bus 重複偵測與結算語意(鎖到期會重投、前一份可能還在跑) | https://microservices.io/patterns/communication-style/idempotent-consumer.html ;https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement |
| 題目要求涵蓋同時處理與做到一半失敗後重投,擋下的那份當重複確認掉 | inbox 模式:去重標記與業務寫入同交易、唯一鍵是同時重送的序列化點,應用層先查後寫在同時重送下兩份都會過;唯一鍵違反是成功路徑、輸的一方當重複處理 | https://oneuptime.com/blog/post/2026-07-22-inbox-pattern-atomic-deduplication/view ;https://milanjovanovic.tech/blog/implementing-the-inbox-pattern-for-reliable-message-consumption |
| 補償逐步、可續做、補償本身冪等 | Microsoft 補償交易模式 | https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction |
| 流程題要求涵蓋「兩個事件同時打到同一流程實例」 | MassTransit saga 指引把同一實例同時收到多個事件列為 saga 併發問題的常見原因之一;NServiceBus saga 併發文件同 | https://masstransit-project.com/usage/sagas/guidance ;https://docs.particular.net/nservicebus/sagas/concurrency |
| 同時處理要用能開兩條連線、會擋唯一鍵的資料庫測 | EF Core 官方測試策略頁:InMemory 不建議、不支援交易,SQLite in-memory 要共用單一連線;第三方實測 InMemory 不擋唯一索引重複 | https://learn.microsoft.com/ef/core/testing/choosing-a-testing-strategy ;https://www.dotnet-guide.com/articles/ef-core-inmemory-provider-pitfalls/ |
| 逾時但對方成功、不冪等呼叫不重試 | Polly 重試策略;.NET HTTP 韌性(`DisableForUnsafeHttpMethods`) | https://www.pollydocs.org/strategies/retry.html ;https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience |
| 逾時題觸發字收 EF Core 連線韌性與 MassTransit 訊息重試 | EF Core 連線韌性文件寫明交易提交結果不明時會整筆重跑、要自己處理冪等;MassTransit 例外處理文件說明訊息重試會重跑處理器 | https://learn.microsoft.com/ef/core/miscellaneous/connection-resiliency ;https://masstransit.io/documentation/concepts/exceptions |
| 去重不等於副作用只一次(外部副作用不在交易內) | NServiceBus outbox 文件 | https://docs.particular.net/nservicebus/outbox/ |
| 版本錯開靠升級順序規則、不另做版本檢查 | Kubernetes 版本差距政策:元件允許版本差距、規定先升伺服端再升用戶端 | https://kubernetes.io/releases/version-skew-policy/ |
| 不綁框架 | MassTransit v9 商業授權 | https://www.nuget.org/packages/MassTransit |
| 四類測試的分法 | 調研〈四個機制與不做清單〉第 2 點與 E6 實跑(補償、冪等鍵、重試) | [[Projects/CSharp架構與流程補強_調研]] |

## 驗收條款

- [S1] 當 C# 改動行出現訊息消費者寫法(例 `public class OrderConsumer : IConsumer<OrderPlaced>`、`processor.ProcessMessageAsync += Handle;`、`channel.BasicConsume(queue, false, consumer);`、`public async Task Run([ServiceBusTrigger("q")] string m)`)時,C# 題組應亮 `cs-dedupe`;只出現一般 C# 寫法(`var x = 1;`、`await db.SaveChangesAsync();`)時這四題都不應亮(既有題照舊);改動 400 行一般寫法時這四題也不應因行數門檻而亮。[scope:1] [test:t_cs_flow_evidence_triggers]
- [S2] 當 C# 改動行出現多步驟流程寫法(例 `public class OrderStateMachine : MassTransitStateMachine<OrderState>`、`await CompensateAsync(ctx);`、`x.AddSagaStateMachine<S, T>();`)時,應同時亮 `cs-compensate`、`cs-comprerun`、`cs-timeoutdone`;只出現外呼重試設定(例 `services.AddHttpClient<PayClient>().AddStandardResilienceHandler();`、`options.Retry.MaxRetryAttempts = 3;`)時只亮 `cs-timeoutdone`,不亮兩題補償題;只出現冪等鍵標頭(`req.Headers.Add("Idempotency-Key", key);`)時四題都不亮。[scope:1] [test:t_cs_flow_evidence_triggers]
- [S3] 當表態檔裡這四題任一題答 satisfied 而證據是 `src/Order.cs:12` 時,`lumos code-loop dispositions` 應回 2、不寫入,錯誤句含「這題要指到一支測試」;同一題證據寫 `test:Dedupe_same_message_twice` 時應照常收;`cs-async` 答 satisfied 證據 `src/Order.cs:12` 應照常收。tension 選 suggested 時證據同一條規則。缺 evidence 時,這四題的提示句應是「satisfied 要附 evidence(test:<名>)」與「chosen=suggested 要附 evidence(test:<名>)」,其他題的兩句應逐字照舊。[scope:2] [test:t_cs_flow_evidence_test_only_write]
- [S4] 當治理帳上這四題任一題的 satisfied 紀錄證據是 `path:line`(繞過寫側、直接寫帳)時,推送前的 `code-loop check` 應把那一題判成問題並擋下,訊息含「這題要指到一支測試」;tension 選 suggested 而證據是 `path:line` 的紀錄同樣擋下;證據是存在的 `test:<名>` 時應判過。[scope:2] [test:t_cs_flow_evidence_test_only_check]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 改動行 `public class OrderConsumer : IConsumer<OrderPlaced>` | 亮 `cs-dedupe` | 調研〈事件驅動〉觸發符號列 MassTransit |
| S1 | 改動行 `processor.ProcessMessageAsync += Handle;` | 亮 `cs-dedupe` | 型錄 D-11(Service Bus Peek-Lock 接收) |
| S1 | 改動行 `channel.BasicConsume(queue, false, consumer);` | 亮 `cs-dedupe` | 調研〈事件驅動〉裸 RabbitMQ.Client 列為觸發 |
| S1 | 改動行 `public async Task Run([ServiceBusTrigger("q")] string m)` | 亮 `cs-dedupe` | 摘要點名 Azure Service Bus 含 Functions 觸發 |
| S1 | 改動行 `var x = 1;`、`await db.SaveChangesAsync();` | 四題都不亮 | 範圍 1:只看形狀 |
| S1 | 超過專案行數門檻(預設 300)的 400 行 `var x = 1;` | 四題都不亮;其餘非 `shape_only` 的五題照舊因門檻亮 | 範圍 1:`shape_only` 不因行數門檻亮 |
| S2 | 改動行 `public class OrderStateMachine : MassTransitStateMachine<OrderState>` | 亮三題流程題 | 型錄 D-3;調研〈補償〉 |
| S2 | 改動行 `await CompensateAsync(ctx);` | 亮三題流程題 | 型錄 D-3 |
| S2 | 改動行 `x.AddSagaStateMachine<S, T>();` | 亮三題流程題 | 範圍 1:`Saga` 不加字邊界,只改註冊也要亮 |
| S2 | 改動行 `services.AddHttpClient<PayClient>().AddStandardResilienceHandler();` | 只亮 `cs-timeoutdone` | 型錄 D-14(不冪等外呼不自動重試) |
| S2 | 改動行 `options.Retry.MaxRetryAttempts = 3;` | 只亮 `cs-timeoutdone` | 型錄 D-14;Polly v8 重試選項寫法 |
| S2 | 改動行 `req.Headers.Add("Idempotency-Key", key);` | 四題都不亮 | 範圍 1:冪等鍵字樣不收,伺服端也會出現、屬 D-10 |
| S3 | `cs-dedupe` satisfied、evidence `src/Order.cs:12` | 回 2、不寫入、含「這題要指到一支測試」 | 範圍 2:寫側擋程式行證據 |
| S3 | `cs-dedupe` satisfied、evidence `test:Dedupe_same_message_twice` | 收 | 範圍 2:證據只收測試,測試證據照收 |
| S3 | `cs-async` satisfied、evidence `src/Order.cs:12` | 收 | 範圍 2:其他題照舊 |
| S3 | `cs-compensate` tension chosen=suggested、evidence `src/Saga.cs:5` | 回 2、含「這題要指到一支測試」 | 範圍 2:tension 證據同一條規則 |
| S3 | `cs-dedupe` satisfied、沒有 evidence | 回 2、含「satisfied 要附 evidence(test:<名>)」 | 範圍 2:提示文字分題 |
| S3 | `cs-async` satisfied、沒有 evidence | 回 2、含「satisfied 要附 evidence(path:line 或 test:<名>)」 | 範圍 2:其他題提示逐字照舊 |
| S3 | `cs-compensate` tension chosen=suggested、沒有 evidence | 回 2、含「chosen=suggested 要附 evidence(test:<名>)」 | 範圍 2:tension 提示分題 |
| S3 | `cs-async` tension chosen=suggested、沒有 evidence | 回 2、含「chosen=suggested 要附 evidence(這次改動裡採新做法的那一行 path:line,或 test:<名>)」 | 範圍 2:其他題 tension 提示逐字照舊 |
| S4 | 帳上 `cs-timeoutdone` satisfied、evidence `src/Pay.cs:3`(檔與行都存在) | 擋下、含「這題要指到一支測試」 | 範圍 2:讀側不信寫側 |
| S4 | 帳上 `cs-compensate` tension chosen=suggested、evidence `src/Saga.cs:5`(檔與行都存在) | 擋下、含「這題要指到一支測試」 | 範圍 2:讀側 tension 選建議做法那條路也判 |
| S4 | 帳上同題 satisfied、evidence 存在的 `test:<名>` | 判過 | 範圍 2:讀側測試證據照收 |

## 合約候選

候選不等於已標;蓋章照 `guard scaffold → bind → audit` 走,不確定就不標。

- 帶 `test_evidence_only` 的題,satisfied 與 tension 選 suggested 的證據不是 `test:` 開頭時,寫側回 2 不寫入、讀側擋下;兩側共用 `_disp_test_only_err`,讀側不信寫側(S3、S4)。
- 沒帶旗標的題,缺證據與型別錯的提示句逐字照舊(S3 末兩列)——動 `fmt` 預設值會讓既有題的訊息變掉。
- 四題都帶 `shape_only`:超過行數門檻時不跟著全表適用(S1 第六列)。

## 回退

- **整包還原**:拿掉四題與 `test_evidence_only` 旗標、判斷那支小函式、兩側呼叫點、分題的提示文字(`_DISP_TEST_EVIDENCE_FMT` 與三支函式的 `fmt` 選填參數、共用規則行那半句)、流程觸發字常數、範圍 3 的文件句子與版本 RULE、csharp規則包那條 WHY(新 WHY 拿掉、原行撤掉被取代標記)、總路線計劃補的兩句、全表 id 守衛的四個 id、這份計劃的四條驗收條款與它們的測試,計劃狀態改回並寫明原因;C# 型錄、C# skill 與 csharp規則包的說明句改回「不出題」。測試總檔是簽過名的檔,還原要 `lumos anchor approve`。
- **只拿掉證據限制**:刪掉四題的旗標,題目照留(退回一般檢核題,`path:line` 也收);四題原文裡要求附測試(test:<名>)的句子、範圍 3 各處「帶 test_evidence_only 的題只收 test:」的句子、全題共用規則行那半句、`_DISP_TEST_EVIDENCE_FMT` 與 `fmt` 傳參一起改回。S3、S4 的測試會紅,要一起拿掉或改成驗「照收」,測試總檔要重簽;條款同步改寫。日後重加旗標前,先清點帳上這段期間用 `path:line` 答這四題、還沒推的分支——重加後讀側會擋它們的最後一筆表態,要先通知重答。
- **在途分支**:退掉題目後照常 `--carry` 產樣板即可:題目表已沒有的 id 不會被帶過來,其餘題的答案照帶;讀側不看帳上多出來的舊 id。不要不帶 `--carry` 重產(會把其他題的答案全部丟掉重答)。只有把整份舊表態檔原樣重送時,寫側才會以「不是題目表裡的 id」擋下,刪掉那四個鍵再送即可。缺表態時那句「題組換過了」的提示對退回情境措辭不準(它把退掉的 id 也當成別棧的舊題),而且它叫人用不帶 `--carry` 的指令重產,照做會丟掉其他題的答案;退回時照這一節帶 `--carry`,不照那句提示。不改那句提示:它服務的「題組換過」情境帶不帶 `--carry` 結果一樣,這份不碰。
- **整包還原後的消費專案**:已用 `lumos update` 收進新版的消費專案,要各自再跑一次 `lumos update` 才會退回。
- **殺傷力**:拿掉每一題的觸發字各一次,S1、S2 對應那條要紅;寫側 satisfied 與 tension 選 suggested 兩條路各自拿掉一次,S3 各自那一列要紅;讀側 satisfied 與 tension 選建議做法兩條路各自拿掉一次,S4 各自那一列要紅。

## 要人裁

- 四題的觸發字清單、題號、題目原文與「寧可多問」的取捨是編排者依使用者「無人值守,你幫我做最佳判斷」代裁,待使用者複核。
- 調研〈待使用者複核〉三點(回應新增欄位不算破壞、列舉新增值算破壞、事件格式先不做機械閘)與這份無關,照舊待複核。

## 審計修正紀錄

- r1(2026-12-13,6 席):34 條/blocking 8/題號格式、文件同步、型錄對應、版本錯開、題目原文五類 major 全折,唯一放行的是既有剝註解函式的最壞情況效能(不是這份造成)。席報告與分組見 `governance/review-reports/csharp流程證據門檻/`。
  - 題號改成單連字號(`cs-msg-dedupe` → `cs-dedupe` 等四個):例 `re.fullmatch(r"[a-z]+-[a-z0-9]+", "cs-flow-compensate")` 為 None → 改名後四個都匹配。
  - 冪等鍵字樣移出觸發字:例 `req.Headers.Add("Idempotency-Key", key);` 原預期只亮逾時題 → 改成四題都不亮。
  - 補題目原文一節,`cs-dedupe` 要求涵蓋依序、同時、做到一半失敗三種重送。
  - 寫側改在 `_dispositions_validate` 迴圈裡判,不改兩支形狀函式簽名;旗標改名 `test_evidence_only`。
- r2(2026-12-13,6 席):32 條/blocking 3/「提示文字分題」跟「不改簽名」互斥(三席同報)與流程題漏了同一實例同時收事件,兩類 major 全折;其餘是觸發字範圍、文件同步、決策前提、事實描述的 minor,全折。席報告見同目錄 r2-*.md。
  - 提示文字改走既有 `fmt=` 往下傳:三支函式各加選填參數 `fmt`(預設照舊),只有帶旗標的題傳 `_DISP_TEST_EVIDENCE_FMT`;例 `cs-dedupe` satisfied 不附 evidence → 舊「satisfied 要附 evidence(path:line 或 test:<名>)」→ 新「…(test:<名>)」。
  - `cs-compensate` 原文補「兩個事件同時打到同一個流程實例」;`cs-dedupe` 補「同時處理要用會執行唯一索引的資料庫測」。
  - 觸發字補對沖、EF Core 連線韌性、MassTransit 訊息重試、Event Hubs 與儲存體佇列觸發;流程觸發字定成共用常數。
  - 工具鏈範例檔那條隱患改正:範例檔整批被棧別觸發排除,不會出題。
- r3(2026-12-13,3 席:正確性、整合、併發;末輪驗收,邊界、回滾、架構對齊不派):13 條/blocking 0/全是 minor,全折。這輪起因是 r2 記帳後又改了計劃、處置閘判審後被改動,只能再審一輪。
  - `fmt` 預設改 `fmt=None` 再補值:例 `def _disp_type_err(ent, key, what="evidence", fmt=_DISP_EVIDENCE_FMT)` 會在載入時找不到常數 → 改成函式內補預設。
  - tension 缺證據句兩種形狀逐字寫定;`_DISP_TEST_EVIDENCE_FMT` 兩格都寫定;共用函式只在形狀函式回空時才呼叫。
  - `cs-dedupe` 原文補「擋下的那一份要當重複確認掉」「單一共用連線的 SQLite in-memory 不算」「證據填最直接的一支、其餘寫進 reason」;`cs-timeoutdone` 原文涵蓋對沖、提交結果不明、訊息重試三種來源。
  - 依據來源換掉打不開或宣稱對不上的三個網址;型錄與 SKILL 原句限縮主詞;同步清單補 Systems/補新語言SOP。
