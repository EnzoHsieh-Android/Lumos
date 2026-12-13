---
type: project
status: todo
created: 2026-12-13
updated: 2026-12-13
tags:
  - type/project
  - status/todo
  - scope/guards-gates
lands_in:
  - Systems/棧別提問表態閘
  - Systems/效能檢核目錄
  - Systems/csharp規則包
related:
  - "[[Projects/CSharp架構與流程補強_調研]]"
  - "[[Projects/CSharp介面契約差異閘_計劃]]"
  - "[[Projects/後端工程提問與證據擴充_計劃]]"
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Systems/棧別提問表態閘]]"
---
# CSharp流程證據門檻_計劃

> 白話:C# 改動寫到「收訊息」或「多步驟、失敗要補償」的流程時,推送前要求附四類測試當證據:同一則訊息送兩次只做一次、每一步各失敗一次都補償對、補償重跑沒副作用、外呼逾時但對方其實做完了不會重做。做法是在既有的「棧別檢核題」加四題(碰到那類寫法才出題),而且這四題的證據**只收測試**,不收「指到某一行程式」——指到程式只能證明寫了,證明不了送兩次真的只做一次。

調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制與不做清單〉第 2 個的設計。程式還沒寫。

## 摘要

- **做什麼**:C# 題組加四題,都是只看形狀(`shape_only`,改動大也不會整組亮,只有寫到對應寫法才亮):
  - `cs-msg-dedupe`:訊息消費者(MassTransit、NServiceBus、Rebus、CAP、Wolverine、Azure Service Bus、RabbitMQ.Client、Kafka)——同一則訊息送兩次,業務副作用只發生一次。
  - `cs-flow-compensate`:多步驟流程(saga、狀態機、routing slip、Durable Task 編排、名稱帶補償)——每一步各失敗一次,已完成的步驟都正確補償。
  - `cs-flow-compensate-rerun`:同上觸發——補償重跑一次,結果跟跑一次一樣。
  - `cs-flow-timeout-unknown`:上面的流程寫法,加上外呼重試設定與冪等鍵——外呼逾時但對方其實做完了,重送或補償不會重做一次。
- **證據只收測試**:這四題答「已處理」時證據必須是 `test:<名>`;證據寫成 `path:line` 的,表態寫入時就擋,推送前讀治理帳時也擋(帳是能手改的,讀側不信寫側)。
- **取不到證據**:要 Docker 或真中介軟體才跑得起來的,照既有規則答 `todo` 附 Issue(調研說的「未取證」),不准答已處理。
- **不綁框架**:題目寫語意,觸發字只是認出「這裡在收訊息/在做多步驟流程」。

## 為什麼

- 新公司必備技能包含「分散式交易、補償機制、對帳流程」;這類 bug 多半在重送、部分失敗、逾時時才出現,一般單元測試跑不到。
- 既有 C# 型錄〈情境決策表〉D-2(outbox)、D-3(補償)、D-10(冪等鍵)、D-11(佇列確認與重複)、D-14(不重試不冪等的外呼)已寫好標準做法,但只給人看、不出題;推送前沒有任何一道會問。
- 只問「有沒有照做」的題,AI 指到一行程式就能交差。調研引的官方說法一致:去重或冪等要用「同一則訊息送兩次、副作用一次」驗,不是看有沒有開 outbox(〈依據來源〉)。所以證據只收測試。

## 用詞

- **棧別檢核題**:`scripts/lumos` 的 `_STACK_QUESTION_SPECS`,每題 `{id, q, when}`;推送前改動行碰到 `when` 的題要在 `lumos code-loop dispositions` 表態(satisfied 附證據、na 附理由、todo 附 Issue、tension)。家是 [[Systems/棧別提問表態閘]]。
- **只看形狀**(`shape_only`):不因改動超過行數門檻整組亮、不進改檔前推播的整組清單。
- **表態四種答法**:satisfied(已處理,附一個證據:`path:line` 或 `test:<名>`)、na(不適用,理由去空白標點後中文 ≥10 字或總長 ≥25 字)、todo(還沒做,附一篇開著的 `Issues/` 筆記,理由同 na 門檻)、tension(這題的做法跟鄰居不同,附既有寫法清單、隱患、建議與選了哪邊;選建議做法時另附證據)。
- **治理帳**:`docs/.governance-log.jsonl`,表態寫進這份帳;推送前從帳重建紀錄來核對。
- **寫側/讀側**:寫側是 `lumos code-loop dispositions` 收表態時驗形狀(`_dispositions_validate`,satisfied 交給 `_disp_satisfied_shape`、tension 交給 `_dispositions_tension_shape`);讀側是推送前 `code-loop check` 核對每一題的 `_one`(satisfied 與 tension 選建議做法的證據都經過它裡面的 `_ev`)。
- **型錄 D-列**:C# 型錄 `skills/csharp-idioms/checks-catalog.md`〈情境決策表〉的列號(D-1 到 D-16),每列寫一個情境的標準做法與例外。
- **在途分支**:已經表態、還沒推上去的分支。
- **`--carry`**:`lumos pitfalls --diff … --dispositions-template --carry` 產表態樣板時,把同一分支上一次表態裡 id 相同且仍適用的答案帶過來,新題留空要人答。

## 範圍

1. **四題加進 C# 題組**:`_STACK_QUESTION_SPECS["cs"]` 加 `cs-msg-dedupe`、`cs-flow-compensate`、`cs-flow-compensate-rerun`、`cs-flow-timeout-unknown`,都帶 `shape_only: True`。題目原文點名型錄的 D-列,並寫明「取不到證據答 todo 附 Issue」。觸發字(不分大小寫,沿用既有比對):
   - 消費者:`IConsumer<`、`ConsumeContext<`、`IHandleMessages<`、`ICapSubscribe`、`\[CapSubscribe`、`\bWolverine\b`、`(?:Add|Use)Wolverine`、`ServiceBusProcessor`、`ServiceBusReceiver`、`ProcessMessageAsync`、`BasicConsume`、`EventingBasicConsumer`、`ConsumerBuilder<`、`IIntegrationEventHandler<`、`Paramore\.Brighter`。
   - 多步驟流程(三題共用):`MassTransitStateMachine`、`Automatonymous`、`\bSaga`、`RoutingSlip`、`Compensat`、`TaskOrchestrator`、`OrchestrationTrigger`、`DurableTask`。
   - 逾時題另加:`AddStandardResilienceHandler`、`AddResilienceHandler`、`\.AddRetry\(`、`WaitAndRetry`、`IdempotencyKey`;標頭名 `Idempotency-Key` 通常寫在字串裡,一般觸發比對會先剝掉字串,所以放進只剝註解的 `when_raw`(寫法 `Idempotency-Key`,不分大小寫)。
2. **證據只收測試**:題目表加旗標 `test_evidence: True`(只這四題帶)。寫側 `_disp_satisfied_shape` 與 `_dispositions_tension_shape`(兩支目前都不知道是哪一題,要多收一個參數:題目規格或這個旗標,呼叫點在 `_dispositions_validate` 的迴圈裡、手上有題號)遇到帶旗標的題、證據不是 `test:` 開頭 → 錯誤句「這題要指到一支測試(test:<名>);指到程式行只證明寫了,證明不了重送、失敗、逾時時的行為」;讀側在 `_one` 裡 satisfied 與 tension 選建議做法兩條路共用的 `_ev` 之前判(讀側的 tension 形狀函式帶 `check_evidence=False`、不驗證據,所以判斷不能放進形狀函式)。兩側共用一支小函式,不各寫一份;`test:` 前綴照既有寫法分大小寫比。其他題照舊收 `path:line`。
3. **文件同步**:[[Systems/效能檢核目錄]]〈題目 id 對照〉加四列、全表題數 cs 從 6 改 10;C# 型錄 `skills/csharp-idioms/checks-catalog.md`〈情境決策表〉開頭說明改寫:D-2、D-3、D-10、D-11、D-14 由這四題在推送前問(表本身仍不出題、觸發字仍是無);[[Systems/棧別提問表態閘]] 補一行這個旗標;測試總檔全表 id 守衛 `t_stack_question_triggers` 加四個 id。[noclause:文件與既有守衛的同步,四個 id 由 t_stack_question_triggers 全表比對守住]

## 不做

- **不判測試寫得對不對**:只要求指到存在的測試;那支測試是不是真的送兩次、真的讓每一步失敗,交給代碼審的審查席判(見〈照實講的限制〉)。要機械驗得另做「破壞測試背書」(題目旗標 `needs_backing`:寫表態時在本機用變異測試確認那支測試真的會被改壞的程式打紅,沒有背書只提醒),這一版不加。
- **不做靜態規則**:`autoAck: true`、沒開 publisher confirms、佇列沒 DLX 這類可靜態抓的,調研列為另一件事(告警規則包),不在這份。
- **不接情境決策表出題**:Kotlin 那套切段、盲判、引規格的情境題不延伸到 C#;那張表維持只給人看。
- **不做「對調順序」題**:調研說只對聲稱順序敏感的消費者要求,認不出誰聲稱,不出題。
- **不綁框架、不提供測試範本程式**:測試範本(「同一 MessageId 送兩次」的寫法)留給 csharp-idioms 之後補。

## 實務隱患

- **觸發字誤觸發**:`\bSaga`、`Compensat` 不分大小寫,識別字如變數名 `sagaId`、類別名 `CompensationService` 都會亮;整行註解與字串裡的字樣不會(比對前已剝掉;但 `//` 前面沒空白的行尾註解、多行區塊註解中間不以 `*` 開頭的行不會被剝,是既有比對的行為)。已排除:只看形狀的題誤亮代價是多答一題(可答 na 附理由),漏亮代價是沒人問;寧可多問。
- **觸發字漏觸發**:Wolverine 的處理器是慣例命名、沒有介面,只能靠命名空間與註冊入口(`\bWolverine\b` 加 `(?:Add|Use)Wolverine`);只改處理器內文、`using` 與註冊不在差異裡就不亮。照實寫進〈照實講的限制〉,不補猜名字的規則。
- **AI 用 na 逃題**:na 只要理由過門檻(去空白標點後中文 ≥10 字或總長 ≥25 字)。已排除:這是所有檢核題共通的,表態會附進派工鏡頭給審查席反駁;不在這份另加限制。
- **既有在途分支**:加題後,已表態但碰到新觸發字的分支推送時會被要求補答。已排除:題目表改動本來就這樣(`--carry` 帶過舊答案,新題留空要人答),不另開過渡期。
- **要求的測試本身又觸發四題**:測試檔排除只看路徑形狀(`test_` 開頭、`tests/` 目錄等),.NET 慣例的 `Orders.Tests/OrderTests.cs` 不會被排除;送兩次、補償重跑的測試裡會有 `IConsumer<`、`Compensat` 字樣,同一分支四題照樣只答一次。已排除:只是多出現一次,不會循環;不為這份另加測試專案排除(寧可多問)。
- **讀側與寫側不一致**:只改寫側,手改帳就繞過。已排除:範圍 2 明寫兩側共用同一支判斷。
- 資安、併發、資料遷移、不可逆操作:不碰(只改題目表與表態形狀驗證,不寫檔、不連網、不刪東西)。已排除:理由同前。

## 照實講的限制

- 只證明「有一支這個名字的測試存在」,不證明它測的是題目問的事。
- 觸發靠字面,框架以外的自寫消費迴圈(自己 `while` 拉訊息)認不出。
- 只認 `.cs` 檔的改動行;`.cshtml`、`.razor`、`.csx` 不亮。
- 狀態機只認 MassTransit(含 Automatonymous);Stateless 這類通用狀態機函式庫的 `StateMachine<` 不收(太通用,多半不是跨服務流程)。
- 證據要求沒有真中介軟體語意(重投遞旗標、順序、DLX);程序內測試匯流排驗不到這些(調研〈已知限制〉)。

PRIOR-ART: 調研查過的世界做法——Microsoft 補償交易模式、microservices.io 冪等消費者、Azure Service Bus 結算說明、NServiceBus outbox 文件都把「重送時副作用只一次」「補償要冪等、可續做」寫成要驗的行為,不是看設定;業界沒有「對每個消費者自動送兩次」的通用工具(調研〈事件驅動〉),所以要求附手寫測試。本工具內部借既有的棧別檢核題與表態閘(題目、觸發、表態、讀側核對都現成),只加一個旗標;同類先例是 [[Projects/後端工程提問與證據擴充_計劃]] 替 Kotlin 後端加的兩題。

RETIRE-IF: 上線後八週內四題在所有接入專案合計零觸發,或答 na 的筆數多過 satisfied 加 todo(題目多半被當噪音)→ 攤給人裁要不要撤或改觸發字;使用者確認不再以 C#/.NET 後端為主 → 停止擴充、只維持不壞。

REVISIT:2027-02-28 數四題在接入專案的觸發與表態分布(satisfied、na、todo 各幾筆),照 RETIRE-IF 判

## 舊否決比對

2026-12-13 跑 `lumos rejections` 按概念比對,沒有撞到:
- [[Projects/Room資料庫測試守衛_計劃]] 否決過「題組表態(只問不擋)」——那裡程式看得出升級路徑缺不缺,能真擋;這份要的是重送、失敗、逾時時的行為,程式看不出來,只能要測試證據,形狀不同。
- [[Projects/CSharp架構與流程補強_調研]]「兩階段提交只做檢核題」——一致,這份正是檢核題。
- [[Projects/Android寫法回合結束檢查與改檔前推列_計劃]]「不另起剝字串與觸發比對」——一致,這份沿用棧別提問的同一條比對通道。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 消費者要冪等、證據是「同一訊息送兩次副作用一次」 | 冪等消費者模式;Service Bus 重複偵測與結算語意 | https://microservices.io/patterns/communication-style/idempotent-consumer.html ;https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement |
| 補償逐步、可續做、補償本身冪等 | Microsoft 補償交易模式 | https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction |
| 逾時但對方成功、不冪等呼叫不重試 | Polly 重試策略;.NET HTTP 韌性(`DisableForUnsafeHttpMethods`);IETF 冪等鍵草案 | https://www.pollydocs.org/strategies/retry.html ;https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience ;https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/ |
| 去重不等於副作用只一次(外部副作用不在交易內) | NServiceBus outbox 文件 | https://docs.particular.net/nservicebus/outbox/ |
| 不綁框架 | MassTransit v9 商業授權 | https://www.nuget.org/packages/MassTransit |
| 四類測試的分法 | 調研〈四個機制與不做清單〉第 2 點與 E6 實跑(補償、冪等鍵、重試) | [[Projects/CSharp架構與流程補強_調研]] |

## 驗收條款

- [S1] 當 C# 改動行出現訊息消費者寫法(例 `public class OrderConsumer : IConsumer<OrderPlaced>`、`processor.ProcessMessageAsync += Handle;`、`channel.BasicConsume(queue, false, consumer);`)時,C# 題組應亮 `cs-msg-dedupe`;只出現一般 C# 寫法(`var x = 1;`、`await db.SaveChangesAsync();`)時不應亮;改動 400 行一般寫法時也不應因行數門檻而亮。[scope:1] [test:t_cs_flow_evidence_triggers]
- [S2] 當 C# 改動行出現多步驟流程寫法(例 `public class OrderStateMachine : MassTransitStateMachine<OrderState>`、`await CompensateAsync(ctx);`)時,應同時亮 `cs-flow-compensate`、`cs-flow-compensate-rerun`、`cs-flow-timeout-unknown`;只出現重試或冪等鍵寫法(例 `services.AddHttpClient<PayClient>().AddStandardResilienceHandler();`、`req.Headers.Add("Idempotency-Key", key);`)時只亮 `cs-flow-timeout-unknown`,不亮兩題補償題。[scope:1] [test:t_cs_flow_evidence_triggers]
- [S3] 當表態檔裡這四題任一題答 satisfied 而證據是 `src/Order.cs:12` 時,`lumos code-loop dispositions` 應回 2、不寫入,錯誤句含「這題要指到一支測試」;同一題證據寫 `test:Dedupe_same_message_twice` 時應照常收;`cs-async` 答 satisfied 證據 `src/Order.cs:12` 應照常收。tension 選 suggested 時證據同一條規則。[scope:2] [test:t_cs_flow_evidence_test_only_write]
- [S4] 當治理帳上這四題任一題的 satisfied 紀錄證據是 `path:line`(繞過寫側、直接寫帳)時,推送前的 `code-loop check` 應把那一題判成問題並擋下,訊息含「這題要指到一支測試」;證據是存在的 `test:<名>` 時應判過。[scope:2] [test:t_cs_flow_evidence_test_only_check]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 改動行 `public class OrderConsumer : IConsumer<OrderPlaced>` | 亮 `cs-msg-dedupe` | 調研〈事件驅動〉觸發符號列 MassTransit |
| S1 | 改動行 `processor.ProcessMessageAsync += Handle;` | 亮 `cs-msg-dedupe` | 型錄 D-11(Service Bus Peek-Lock 接收) |
| S1 | 改動行 `channel.BasicConsume(queue, false, consumer);` | 亮 `cs-msg-dedupe` | 調研〈事件驅動〉裸 RabbitMQ.Client 列為觸發 |
| S1 | 改動行 `var x = 1;`、`await db.SaveChangesAsync();` | 四題都不亮 | 範圍 1:只看形狀 |
| S1 | 超過專案行數門檻(預設 300)的 400 行 `var x = 1;` | 四題都不亮;其餘非 `shape_only` 的五題照舊因門檻亮 | 範圍 1:`shape_only` 不因行數門檻亮 |
| S2 | 改動行 `public class OrderStateMachine : MassTransitStateMachine<OrderState>` | 亮三題流程題 | 型錄 D-3;調研〈補償〉 |
| S2 | 改動行 `await CompensateAsync(ctx);` | 亮三題流程題 | 型錄 D-3 |
| S2 | 改動行 `services.AddHttpClient<PayClient>().AddStandardResilienceHandler();` | 只亮 `cs-flow-timeout-unknown` | 型錄 D-13、D-14 |
| S2 | 改動行 `req.Headers.Add("Idempotency-Key", key);` | 只亮 `cs-flow-timeout-unknown` | 型錄 D-10;`Idempotency-Key` 在引號內,一般比對剝掉字串後看不到,所以放 `when_raw` |
| S3 | `cs-msg-dedupe` satisfied、evidence `src/Order.cs:12` | 回 2、不寫入、含「這題要指到一支測試」 | 範圍 2:寫側擋程式行證據 |
| S3 | `cs-msg-dedupe` satisfied、evidence `test:Dedupe_same_message_twice` | 收 | 範圍 2:證據只收測試,測試證據照收 |
| S3 | `cs-async` satisfied、evidence `src/Order.cs:12` | 收 | 範圍 2:其他題照舊 |
| S3 | `cs-flow-compensate` tension chosen=suggested、evidence `src/Saga.cs:5` | 回 2、含「這題要指到一支測試」 | 範圍 2:tension 證據同一條規則 |
| S4 | 帳上 `cs-flow-timeout-unknown` satisfied、evidence `src/Pay.cs:3`(檔與行都存在) | 擋下、含「這題要指到一支測試」 | 範圍 2:讀側不信寫側 |
| S4 | 帳上同題 satisfied、evidence 存在的 `test:<名>` | 判過 | 範圍 2:讀側測試證據照收 |

## 回退

- **整包還原**:拿掉四題與 `test_evidence` 旗標、判斷那支小函式、兩側呼叫點、範圍 3 的文件句子與全表 id 守衛的四個 id、這份計劃的條款測試;測試總檔是簽過名的檔,還原要 `lumos anchor approve`。
- **只拿掉證據限制**:刪掉四題的旗標,題目照留(退回一般檢核題,`path:line` 也收)。
- **在途分支**:已答這四題的表態在拿掉題目後變成「不是題目表裡的 id」,寫側會擋;要重產表態樣板(不帶 `--carry` 的舊答案)。
- **殺傷力**:拿掉每一題的觸發字各一次,S1、S2 對應那條要紅;拿掉寫側判斷 S3 紅、拿掉讀側判斷 S4 紅。

## 要人裁

- 四題的觸發字清單與「寧可多問」的取捨是編排者依使用者「無人值守,你幫我做最佳判斷」代裁,待使用者複核。
- 調研〈待使用者複核〉三點(回應新增欄位不算破壞、列舉新增值算破壞、事件格式先不做機械閘)與這份無關,照舊待複核。

## 審計修正紀錄
