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

> 白話:C# 改動寫到「收訊息」「多步驟、失敗要補償」或「外呼重試設定」時,推送前要求附測試當證據:同一則訊息重送(依序、同時、做到一半失敗後重投)只做一次、每一步各失敗一次都補償對、補償重跑沒副作用、外呼逾時但對方其實做完了不會重做。做法是在既有的「棧別檢核題」加四題(碰到那類寫法才出題),而且這四題的證據**只收測試**,不收「指到某一行程式」——指到程式只能證明寫了,證明不了重送時真的只做一次。

調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制與不做清單〉第 2 個的設計。程式還沒寫。

## 摘要

- **做什麼**:C# 題組加四題,都是只看形狀(`shape_only`,改動大也不會整組亮,只有寫到對應寫法才亮);題號照全表格式守衛只用一個連字號:
  - `cs-dedupe`:訊息消費者(MassTransit、NServiceBus、Rebus、CAP、Wolverine、Azure Service Bus 含 Functions 觸發、RabbitMQ.Client、Kafka、Brighter、eShop 慣例的整合事件處理器;完整觸發字見範圍 1)——同一則訊息重送,業務副作用只發生一次。
  - `cs-compensate`:多步驟流程(saga、狀態機、routing slip、Durable Task 編排、名稱帶補償)——每一步各失敗一次,已完成的步驟都正確補償;收到重複或亂序事件時狀態不走錯。
  - `cs-comprerun`:同上觸發——補償重跑一次(含做到一半中斷後續做),結果跟跑一次一樣。
  - `cs-timeoutdone`:上面的流程寫法,**或**外呼重試設定(兩者任一出現就亮)——外呼逾時但對方其實做完了,重試或補償不會重做一次。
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

- `cs-dedupe`:「收訊息的處理:同一則訊息重送時,業務副作用只發生一次嗎?附一支測試(test:<名>),至少涵蓋三種重送:依序送兩次;兩份同時處理(鎖過期重投時前一份還在跑);處理到一半失敗後重投,不漏做也不多做。去重標記要跟業務寫入在同一個交易、靠唯一鍵擋第二份(型錄 D-11)。要真中介軟體才測得到的答 todo 附 Issue。」
- `cs-compensate`:「多步驟流程:每一步各失敗一次,已完成的步驟都正確補償嗎?流程收到重複或亂序的事件時,狀態不會走錯嗎?附一支測試(test:<名>)(型錄 D-3)。要真中介軟體才測得到的答 todo 附 Issue。」
- `cs-comprerun`:「補償重跑一次(含補償做到一半中斷後續做),結果跟只跑一次一樣嗎?附一支測試(test:<名>)(型錄 D-3)。要真中介軟體才測得到的答 todo 附 Issue。」
- `cs-timeoutdone`:「外呼逾時但對方其實做完了:重試或補償不會重做一次嗎?不冪等的呼叫沒有被自動重試嗎?附一支測試(test:<名>)(型錄 D-14)。要真外部服務才測得到的答 todo 附 Issue。」

## 範圍

1. **四題加進 C# 題組**:`_STACK_QUESTION_SPECS["cs"]` 加 `cs-dedupe`、`cs-compensate`、`cs-comprerun`、`cs-timeoutdone`,都帶 `shape_only: True`,題目原文照〈四題原文〉。觸發字(不分大小寫,沿用既有比對,先剝字串與註解):
   - 消費者:`IConsumer\s*<`、`ConsumeContext\s*<`、`AddConsumer`、`IHandleMessages\s*<`、`ICapSubscribe`、`\[CapSubscribe`、`\bWolverine\b`、`(?:Add|Use)Wolverine`、`ServiceBusProcessor`、`ServiceBusReceiver`、`ProcessMessageAsync`、`ServiceBusTrigger`、`RabbitMQTrigger`、`KafkaTrigger`、`BasicConsume`、`EventingBasicConsumer`、`ConsumerBuilder\s*<`、`IIntegrationEventHandler\s*<`、`Paramore\.Brighter`。
   - 多步驟流程(三題共用):`MassTransitStateMachine`、`Automatonymous`、`Saga`(不加字邊界,`AddSagaStateMachine` 也要亮)、`RoutingSlip`、`Compensat`、`TaskOrchestrator`、`OrchestrationTrigger`、`DurableTask`。
   - 逾時題 = 上面流程觸發字,或外呼重試設定:`AddStandardResilienceHandler`、`AddResilienceHandler`、`\.AddRetry\(`、`WaitAndRetry`、`RetryAsync`、`MaxRetryAttempts`、`DisableForUnsafeHttpMethods`。不收冪等鍵字樣(`Idempotency-Key`、`IdempotencyKey`):伺服端收標頭的程式也會出現它,會被問錯題(那是型錄 D-10 的伺服端情境,不在這份)。
2. **證據只收測試**:題目表加旗標 `test_evidence_only: True`(只這四題帶;命名照 `shape_only`、`android_only` 的「…_only」慣例;不叫 `test_only`,那個字已用在別處的規則欄位)。兩側共用一支小函式(判「這題帶旗標而證據不是 `test:` 開頭」,回錯誤句或空),規格一律用既有的 `_stack_spec_by_id(qid)` 取,不另寫迴圈查表:
   - 寫側:在 `_dispositions_validate` 的迴圈裡、形狀函式回來之後依題號呼叫(比照 `kt-situation` 在迴圈裡分流的先例),**不改** `_disp_satisfied_shape` 與 `_dispositions_tension_shape` 的簽名;satisfied 與 tension 選 suggested 兩條都判。
   - 讀側:在 `_one` 裡 satisfied 與 tension 選建議做法兩條路共用的 `_ev` 之前判(讀側的 tension 形狀函式帶 `check_evidence=False`、不驗證據,所以判斷不能放進形狀函式)。
   - 錯誤句「這題要指到一支測試(test:<名>);指到程式行只證明寫了,證明不了重送、失敗、逾時時的行為」。`test:` 前綴照既有寫法分大小寫比。
   - 提示文字分題:缺 evidence 時的錯誤句(`_disp_satisfied_shape` 的「path:line 或 test:<名>」)與 `_DISP_EVIDENCE_FMT` 對帶旗標的題改印「test:<名>」;表態樣板(`--dispositions-template`)對這四題的證據提示同樣只寫 `test:<名>`。其他題照舊收 `path:line`。
   - 跟 `needs_backing` 的分工:`test_evidence_only` 硬擋證據**種類**(不是測試就不收);`needs_backing` 管證據**強度**(寫表態時用變異測試確認那支測試會被改壞的程式打紅,沒背書只提醒)。兩者互相獨立,一題可以同時帶;這一版四題只帶前者(見〈不做〉)。
3. **文件與提示句同步**(凡寫「satisfied 可附 path:line」或「情境決策表不出題」的地方都要對這四題講清例外):[noclause:文件與既有守衛的同步,四個 id 由 t_stack_question_triggers 全表比對與題號格式守衛守住]
   - [[Systems/效能檢核目錄]]:〈題目 id 對照〉加四列(含補上漏列的 `cs-extcode`);〈①動手改代碼前〉那一列的全表題數整串照 `_STACK_QUESTION_SPECS` 實際題數重寫(cs 改 10,kt 現有 11 也一起訂正),同一節表態那列「satisfied(證據 path:line/test:名…)」補一句這四題只收 test:。
   - [[Systems/棧別提問表態閘]]:補一行旗標說明(仿既有 `needs_backing` 那行的寫法)與一行版本錯開的 RULE(見〈實務隱患〉版本錯開);寫「satisfied 附 path:line 或 test:」的段落補這四題的例外。
   - 指令說明:`skills/lumos-code-loop/SKILL.md` 與它的 `reference.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md` 裡講表態 satisfied 證據的句子補一句「帶 test_evidence_only 的題只收 test:」。
   - C# 型錄 `skills/csharp-idioms/checks-catalog.md`〈情境決策表〉開頭說明改寫:D-3、D-11、D-14 的情境由這四題在推送前問(表本身仍不出題、觸發字仍是無);D-2(outbox)與 D-10(伺服端冪等鍵)不在題內。`skills/csharp-idioms/SKILL.md` 與 [[Systems/csharp規則包]] 寫「情境決策表不接閘、推送前不出題」的句子照同一句改。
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

## 實務隱患

- **觸發字誤觸發**:`Saga`、`Compensat` 不分大小寫且不加字邊界,識別字如變數名 `sagaId`、類別名 `CompensationService` 都會亮;整行註解與字串裡的字樣不會(比對前已剝掉;但 `//` 前面沒空白的行尾註解、多行區塊註解中間不以 `*` 開頭的行不會被剝,是既有比對的行為)。單有重試設定(例:一般 HttpClient 掛 `AddStandardResilienceHandler`)也會亮逾時題,要答 na 或附測試。已排除:只看形狀的題誤亮代價是多答一題(可答 na 附理由),漏亮代價是沒人問;寧可多問。
- **觸發字漏觸發**:觸發只看差異裡的改動行(含刪除行),不看上下文行;只改處理器或流程的方法內文、類別宣告與註冊不在差異裡就不亮——所有框架都一樣,不只 Wolverine(Wolverine 的處理器另外是慣例命名、沒有介面)。拿掉冪等檢查那一刻最需要問,反而最不會亮。照實寫進〈照實講的限制〉;要補得另開「改動所在函式」的脈絡機制,不在這份。
- **刪除行也亮**:拿掉消費者或流程那次也會被問(刪除行也算觸發,是既有比對的行為)。已排除:答 na 附理由即可。
- **AI 逃題**:na 只要理由過門檻;tension 選 `existing`(沿用既有寫法)只要附既有寫法的 `path:line` 與兩段過門檻的隱患、建議,也不需要測試(寫側只在選 suggested 時驗證據,讀側 existing 那條不經 `_ev`)。已排除:兩條都是所有檢核題共通的自填理由逃口,tension 在 `code-loop check` 印成 ⚠ 讓人裁,表態也附進派工鏡頭給審查席反駁;不在這份另加限制。
- **既有在途分支**:加題後,已表態但碰到新觸發字的分支推送時會被要求補答(`--carry` 帶過舊答案,新題留空要人答)。已通過代碼審的分支若為了答 satisfied 而新增測試檔,那是改程式,代碼審留痕照既有規則失效、要重審;答 todo 附 Issue 不動程式就不會。已排除:題目表改動本來就這樣,不另開過渡期。
- **寫側與讀側版本錯開**:推送閘跑 repo 裡的 `scripts/lumos`,寫表態常用本機 `lumos`。讀側新、寫側舊:讀側要四題,舊寫側回「不是題目表裡的 id」;讀側舊:四題與證據限制都不生效,也沒有提醒。同一張表態閘已有先例(盲判紀錄多了 spec 欄,靠一條 RULE 要求各台機器 `lumos update`)。處理:上主線時在 [[Systems/棧別提問表態閘]] 寫一行 `RULE:新增檢核題上主線後,寫表態的 lumos 要跟推送閘同版本(先 lumos update,或直接用 python3.14 scripts/lumos code-loop dispositions);舊版寫側會回「不是題目表裡的 id」,舊版讀側不會問新題 [依據:相容] [since:<上主線日>] [retire:人裁] [until:2027-03-31] [confirmed:<上主線日>]`。不加版本檢查機制:不加它的最小解是這條 RULE 加升級順序(先更新推送閘那份、寫側跟上),跟業界「伺服端先升、用戶端跟上」的升級順序同一個形狀;每次加題都有同樣的版本窗口,`LUMOS_VERSION` 是粗標籤不隨內容變,要做得另開全題表的指紋機制,不該掛在這份。
- **要求的測試本身又觸發四題**:測試檔排除只看路徑形狀(`test_` 開頭、`tests/` 目錄等),.NET 慣例的 `Orders.Tests/OrderTests.cs` 不會被排除;送兩次、補償重跑的測試裡會有 `IConsumer<`、`Compensat` 字樣,同一分支四題照樣只答一次。已排除:只是多出現一次,不會循環;不為這份另加測試專案排除(寧可多問)。
- **工具鏈自己的 C# 範例檔**:本 repo 的 ast-grep C# 範例檔(`configs/ast-grep/csharp-choice/samples/` 底下)含 `Saga`、`Compensat` 這類字樣,改它時本 repo 的推送閘也會出這幾題。已排除:答 na 附「規則範例檔、不是服務程式」即可。
- **讀側與寫側不一致**:只改寫側,手改帳就繞過。已排除:範圍 2 明寫兩側共用同一支判斷。
- 資安、資料遷移、不可逆操作:不碰(只改題目表與表態形狀驗證,不寫檔、不連網、不刪東西)。已排除:理由同前。觸發比對沿用既有 `_stack_norm_line`,新觸發字都是字面量或單一 `\s*`,沒有巢狀量詞。

## 照實講的限制

- 只證明「有一支這個名字的測試存在」,不證明它測的是題目問的事;被跳過(`Skip`)或空方法體的測試照樣算數,同一支舊測試也能同時當四題的證據。證明力靠代碼審的審查席判。
- 寫側只驗 `test:` 前綴與名字形狀;`test:src/Order.cs:12` 這類寫法寫側會收、讀側在測試索引找不到才擋。多平台專案的平台前綴不驗是不是 C# 那個平台的測試。都是既有 `test:` 證據的行為。
- 觸發靠字面,框架以外的自寫消費迴圈(自己 `while` 拉訊息)認不出;只改方法內文不亮(見〈實務隱患〉)。
- 只認 `.cs` 檔的改動行;`.cshtml`、`.razor`、`.csx` 不亮。
- 狀態機只認 MassTransit(含 Automatonymous);Stateless 這類通用狀態機函式庫的 `StateMachine<` 不收(太通用,多半不是跨服務流程)。
- 證據要求沒有真中介軟體語意(重投遞旗標、順序、DLX);程序內測試匯流排驗不到這些(調研〈已知限制〉)。

PRIOR-ART: 調研查過的世界做法——Microsoft 補償交易模式、microservices.io 冪等消費者、Azure Service Bus 結算說明、NServiceBus outbox 文件都把「重送時副作用只一次」「補償要冪等、可續做」寫成要驗的行為,不是看設定;同時處理的重送要靠唯一鍵當序列化點、應用層先查後寫擋不住(inbox 模式);業界沒有「對每個消費者自動送兩次」的通用工具(調研〈事件驅動〉),所以要求附手寫測試。本工具內部借既有的棧別檢核題與表態閘(題目、觸發、表態、讀側核對都現成),只加一個旗標;同類先例是 [[Projects/後端工程提問與證據擴充_計劃]] 替 Kotlin 後端加的兩題。

RETIRE-IF: 上線後八週內四題在所有接入專案合計零觸發,或答 na 的筆數多過 satisfied 加 todo(以「分支 × 題」去重計數,`--carry` 帶過的同一答案不重複算;題目多半被當噪音)→ 攤給人裁要不要撤或改觸發字;使用者確認不再以 C#/.NET 後端為主 → 停止擴充、只維持不壞。

REVISIT:2027-02-28 數四題在接入專案的觸發與表態分布(satisfied、na、todo 各幾筆,以分支 × 題去重),照 RETIRE-IF 判

## 舊否決比對

2026-12-13 跑 `lumos rejections` 按概念比對,沒有撞到:
- [[Projects/Room資料庫測試守衛_計劃]] 否決過「題組表態(只問不擋)」——那裡程式看得出升級路徑缺不缺,能真擋;這份要的是重送、失敗、逾時時的行為,程式看不出來,只能要測試證據,形狀不同。
- [[Projects/CSharp架構與流程補強_調研]]「兩階段提交只做檢核題」——一致,這份正是檢核題。
- [[Projects/Android寫法回合結束檢查與改檔前推列_計劃]]「不另起剝字串與觸發比對」——一致,這份沿用棧別提問的同一條比對通道。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 消費者要冪等、證據是「同一訊息送兩次副作用一次」 | 冪等消費者模式;Service Bus 重複偵測與結算語意(鎖到期會重投、前一份可能還在跑) | https://microservices.io/patterns/communication-style/idempotent-consumer.html ;https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement |
| 題目要求涵蓋同時處理與做到一半失敗後重投 | inbox 模式:去重標記與業務寫入同交易、唯一鍵是同時重送的序列化點,應用層先查後寫在同時重送下兩份都會過 | https://dzone.com/articles/idempotency-under-concurrency ;https://milanjovanovic.tech/blog/implementing-the-inbox-pattern-for-reliable-message-consumption |
| 補償逐步、可續做、補償本身冪等 | Microsoft 補償交易模式 | https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction |
| 逾時但對方成功、不冪等呼叫不重試 | Polly 重試策略;.NET HTTP 韌性(`DisableForUnsafeHttpMethods`) | https://www.pollydocs.org/strategies/retry.html ;https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience |
| 去重不等於副作用只一次(外部副作用不在交易內) | NServiceBus outbox 文件 | https://docs.particular.net/nservicebus/outbox/ |
| 版本錯開靠升級順序規則、不另做版本檢查 | Kubernetes 版本差距政策:元件允許版本差距、規定先升伺服端再升用戶端 | https://kubernetes.io/releases/version-skew-policy/ |
| 不綁框架 | MassTransit v9 商業授權 | https://www.nuget.org/packages/MassTransit |
| 四類測試的分法 | 調研〈四個機制與不做清單〉第 2 點與 E6 實跑(補償、冪等鍵、重試) | [[Projects/CSharp架構與流程補強_調研]] |

## 驗收條款

- [S1] 當 C# 改動行出現訊息消費者寫法(例 `public class OrderConsumer : IConsumer<OrderPlaced>`、`processor.ProcessMessageAsync += Handle;`、`channel.BasicConsume(queue, false, consumer);`、`public async Task Run([ServiceBusTrigger("q")] string m)`)時,C# 題組應亮 `cs-dedupe`;只出現一般 C# 寫法(`var x = 1;`、`await db.SaveChangesAsync();`)時不應亮;改動 400 行一般寫法時也不應因行數門檻而亮。[scope:1] [test:t_cs_flow_evidence_triggers]
- [S2] 當 C# 改動行出現多步驟流程寫法(例 `public class OrderStateMachine : MassTransitStateMachine<OrderState>`、`await CompensateAsync(ctx);`、`x.AddSagaStateMachine<S, T>();`)時,應同時亮 `cs-compensate`、`cs-comprerun`、`cs-timeoutdone`;只出現外呼重試設定(例 `services.AddHttpClient<PayClient>().AddStandardResilienceHandler();`、`options.Retry.MaxRetryAttempts = 3;`)時只亮 `cs-timeoutdone`,不亮兩題補償題;只出現冪等鍵標頭(`req.Headers.Add("Idempotency-Key", key);`)時四題都不亮。[scope:1] [test:t_cs_flow_evidence_triggers]
- [S3] 當表態檔裡這四題任一題答 satisfied 而證據是 `src/Order.cs:12` 時,`lumos code-loop dispositions` 應回 2、不寫入,錯誤句含「這題要指到一支測試」;同一題證據寫 `test:Dedupe_same_message_twice` 時應照常收;`cs-async` 答 satisfied 證據 `src/Order.cs:12` 應照常收。tension 選 suggested 時證據同一條規則。[scope:2] [test:t_cs_flow_evidence_test_only_write]
- [S4] 當治理帳上這四題任一題的 satisfied 紀錄證據是 `path:line`(繞過寫側、直接寫帳)時,推送前的 `code-loop check` 應把那一題判成問題並擋下,訊息含「這題要指到一支測試」;證據是存在的 `test:<名>` 時應判過。[scope:2] [test:t_cs_flow_evidence_test_only_check]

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
| S4 | 帳上 `cs-timeoutdone` satisfied、evidence `src/Pay.cs:3`(檔與行都存在) | 擋下、含「這題要指到一支測試」 | 範圍 2:讀側不信寫側 |
| S4 | 帳上同題 satisfied、evidence 存在的 `test:<名>` | 判過 | 範圍 2:讀側測試證據照收 |

## 回退

- **整包還原**:拿掉四題與 `test_evidence_only` 旗標、判斷那支小函式、兩側呼叫點、分題的提示文字、範圍 3 的文件句子與版本 RULE、全表 id 守衛的四個 id、這份計劃的四條驗收條款與它們的測試,計劃狀態改回並寫明原因;C# 型錄、C# skill 與 csharp規則包的說明句改回「不出題」。測試總檔是簽過名的檔,還原要 `lumos anchor approve`。
- **只拿掉證據限制**:刪掉四題的旗標,題目照留(退回一般檢核題,`path:line` 也收)。S3、S4 的測試會紅,要一起拿掉或改成驗「照收」,測試總檔要重簽;條款同步改寫。日後重加旗標前,先清點帳上這段期間用 `path:line` 答這四題、還沒推的分支——重加後讀側會擋它們的最後一筆表態,要先通知重答。
- **在途分支**:退掉題目後照常 `--carry` 產樣板即可:題目表已沒有的 id 不會被帶過來,其餘題的答案照帶;讀側不看帳上多出來的舊 id。不要不帶 `--carry` 重產(會把其他題的答案全部丟掉重答)。只有把整份舊表態檔原樣重送時,寫側才會以「不是題目表裡的 id」擋下,刪掉那四個鍵再送即可。缺表態時那句「題組換過了」的提示對退回情境措辭不準(它把退掉的 id 也當成別棧的舊題),不影響判定。
- **殺傷力**:拿掉每一題的觸發字各一次,S1、S2 對應那條要紅;拿掉寫側判斷 S3 紅、拿掉讀側判斷 S4 紅。

## 要人裁

- 四題的觸發字清單、題號、題目原文與「寧可多問」的取捨是編排者依使用者「無人值守,你幫我做最佳判斷」代裁,待使用者複核。
- 調研〈待使用者複核〉三點(回應新增欄位不算破壞、列舉新增值算破壞、事件格式先不做機械閘)與這份無關,照舊待複核。

## 審計修正紀錄

- r1(2026-12-13,6 席):34 條/blocking 8/題號格式、文件同步、型錄對應、版本錯開、題目原文五類 major 全折,唯一放行的是既有剝註解函式的最壞情況效能(不是這份造成)。席報告與分組見 `governance/review-reports/csharp流程證據門檻/`。
  - 題號改成單連字號(`cs-msg-dedupe` → `cs-dedupe` 等四個):例 `re.fullmatch(r"[a-z]+-[a-z0-9]+", "cs-flow-compensate")` 為 None → 改名後四個都匹配。
  - 冪等鍵字樣移出觸發字:例 `req.Headers.Add("Idempotency-Key", key);` 原預期只亮逾時題 → 改成四題都不亮。
  - 補題目原文一節,`cs-dedupe` 要求涵蓋依序、同時、做到一半失敗三種重送。
  - 寫側改在 `_dispositions_validate` 迴圈裡判,不改兩支形狀函式簽名;旗標改名 `test_evidence_only`。
