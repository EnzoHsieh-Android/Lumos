severity: major

我只審了 spec 本身,並對照 `scripts/lumos` 與微軟 .NET 文件做了查證。工具本身(新觸發字的比對成本)沒發現問題。題目內容有兩處在重送、同時處理、逾時下會漏掉真正會壞的情況,另有三處觸發字清單與依據的小缺口。

整份 spec 都讀了。逐節結果:
- 摘要、為什麼、用詞:已讀,無 finding。
- 範圍:有 finding 4。
- 不做:已讀,無 finding。
- 實務隱患:有 finding 4。
- 照實講的限制:有 finding 3。
- 依據來源:有 finding 5(MassTransit 授權、Service Bus 鎖到期重投、微軟 HTTP 韌性文件三條已逐一核對,成立)。
- 驗收條款、預期值表、回退、要人裁、審計修正紀錄:已讀,無 finding。
- 交叉引用:未發現壞引用。

## 工具本身(a)

比對成本與回溯:無風險。
- 新觸發字都是字面量或單一 `\s*`(`IConsumer\s*<`、`ConsumerBuilder\s*<` 等),沒有巢狀量詞。
- 任一觸發字的 `\s*` 只掃它自己後面的空白,不會因重複出現而變二次方,所以超長行也維持線性。
- 比對路徑在 `_stack_applicability` 裡是每行對每個模式各查一次,多約 35 個模式不構成成本。
- `shape_only` 題在 `over and not spec.get("shape_only")` 處被排除,不會因行數門檻整組亮。
- 讀側多四題:`pidx = _platform_test_index(...)` 在 `_one` 裡只建一次,四題共用,沒有重複建索引的成本。
- file: `scripts/lumos:45409-45470`、`scripts/lumos:95851-95880`。

## Findings

### F1 cs-compensate 沒要求「兩個事件同時打到同一個流程實例」的測試
- spec 段落:四題原文 `cs-compensate`、依據來源第 2 列。
- 問題:`cs-dedupe` 明寫要測「兩份同時處理」,但流程題只問「重複或亂序」。
  - saga 最常見的壞法是兩個事件幾乎同時到達同一實例,造成丟更新、狀態被後寫蓋掉,或補償與正向步驟同時跑。
  - 另一個是逾時後補償已啟動、原步驟才遲到成功。
  - 題目沒要求,AI 寫「依序送重複、亂序」的單執行緒測試就能交差。
  - `cs-comprerun` 的「補償做到一半中斷後續做」也只涵蓋循序,沒涵蓋補償與遲到的正向步驟同時發生。
- 查證:依據來源表第 2 列只把「同時處理」掛在消費者去重上,沒有流程實例層級的依據。
引句:「流程收到重複或亂序的事件時,狀態不會走錯嗎?附一支測試(test:<名>)(型錄 D-3)。」
severity: major
blocking: 是,題目原文是這個功能的實質內容,同時處理這個失敗模式在流程題裡漏掉,等於證據門檻擋不住最典型的 saga 競態。

### F2 cs-dedupe「兩份同時處理」的測試沒限定要真資料庫的唯一鍵
- spec 段落:四題原文 `cs-dedupe`。
- 問題:題目要求用唯一鍵擋第二份,測試的逃口只寫「要真中介軟體才測得到的答 todo」,沒提資料庫。
  - 用 EF Core InMemory provider 或假倉儲寫的「同時兩份」測試不會執行唯一索引,會綠。
  - 換成 SQLite 時鎖與隔離行為也和 SQL Server 不同。
  - 這樣的測試能當 `test:` 證據收下,但證明不了序列化點在資料庫。
- 查證:spec 自己在依據來源引了「應用層先查後寫在同時重送下兩份都會過」,這個結論正是需要真資料庫唯一索引才驗得到。
  - 〈照實講的限制〉承認「證明力靠審查席判」,但題目文字沒給審查席與作者這條判準。
引句:「去重標記要跟業務寫入在同一個交易、靠唯一鍵擋第二份(型錄 D-11)。要真中介軟體才測得到的答 todo 附 Issue。」
severity: minor
blocking: 否,題目文字補一句「同時處理要用真的有唯一索引的資料庫(不用 InMemory provider)測,否則答 todo」即可。

### F3 逾時題的重試設定觸發字漏掉 hedging,而它的設計就是並行重複送同一請求
- spec 段落:範圍 1 逾時題觸發字、〈實務隱患〉觸發字漏觸發。
- 問題:微軟文件的 `AddStandardHedgingHandler` 會對慢請求並行重送(Max attempts 預設 10,Delay 2s),對不冪等呼叫比重試更容易製造重複副作用。
  - 觸發字只收 `AddStandardResilienceHandler`、`AddResilienceHandler`、`\.AddRetry\(`、`WaitAndRetry`、`RetryAsync`、`MaxRetryAttempts`、`DisableForUnsafeHttpMethods`,漏了 `AddStandardHedgingHandler` 與 `AddHedging`。
  - 只改成 hedging 的 diff 不會被問 `cs-timeoutdone`。
  - 同一缺口也包括 EF Core 的 `EnableRetryOnFailure`(提交結果不明時整筆交易會被重跑)與 MassTransit 的 `UseMessageRetry`。
- 查證:https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience 寫「Hedging retries slow requests in parallel」,並列出 hedging 預設 Max attempts 10。
引句:「`AddStandardResilienceHandler`、`AddResilienceHandler`、`\.AddRetry\(`、`WaitAndRetry`、`RetryAsync`、`MaxRetryAttempts`、`DisableForUnsafeHttpMethods`」
severity: minor
blocking: 否,觸發字清單可補,而且〈照實講的限制〉可加一行「重試設定只認這些字面」。

### F4 消費者觸發字清單是封閉列表,沒標明漏掉的「至少一次投遞」常見框架
- spec 段落:摘要、範圍 1 消費者觸發字、〈照實講的限制〉。
- 問題:清單裡沒有以下常見寫法。
  - Hangfire 的 `AutomaticRetry` 與 `BackgroundJob.Enqueue`:預設失敗重跑,是典型的重複副作用來源。
  - Azure Event Hubs 的 `EventProcessorClient`。
  - AWS SQS 的 `ReceiveMessageAsync`。
  - Dapr 的 `[Topic(`。
- 限制一節只提「自寫 while 消費迴圈認不出」,沒提這些有名字的框架同樣不亮,使用者會誤以為訊息消費已全覆蓋。
引句:「觸發靠字面,框架以外的自寫消費迴圈(自己 `while` 拉訊息)認不出;只改方法內文不亮(見〈實務隱患〉)。」
severity: minor
blocking: 否,補入觸發字或在限制一節明列未涵蓋的框架即可。

### F5 cs-dedupe 沒問去重紀錄的保留期限,死信重放與久後重投會穿過去重
- spec 段落:四題原文 `cs-dedupe`。
- 問題:測試涵蓋依序、同時、做到一半失敗三種,但沒有「去重標記已被清理或過期後,同一則訊息才重投(例如死信佇列重放)」。
  - 這是 inbox 表有 TTL 或清理作業時的真實洞。
  - Service Bus 的重複偵測視窗本身也有期限。
  - 這屬於題目涵蓋面的擴充,不是依據錯誤。
- 查證:依據表引用的是 inbox 模式與 Service Bus 結算說明,兩者都沒有要求去重紀錄保留多久。
引句:「至少涵蓋三種重送:依序送兩次;兩份同時處理(鎖過期重投時前一份還在跑);處理到一半失敗後重投,不漏做也不多做。」
severity: minor
blocking: 否,可選擇在題目補一句或列入 spec 的「不做」。

### 依據核對結果
- 微軟 HTTP 韌性文件確認 `DisableForUnsafeHttpMethods` 存在,而且標準處理器預設對所有 HTTP 方法重試。這和 `cs-timeoutdone` 的題意一致。
- NuGet 頁面確認 MassTransit 現行 9.3.0 為商業授權,與依據表相符。
- Service Bus「鎖到期後重投,前一份可能還在跑」的論述是官方結算語意,依據表此列成立。我沒有逐一開啟 dzone 與 milanjovanovic 兩個網址,這兩條只算未核對。

## 實務隱患鏡頭
- 併發與重送:四題主體涵蓋重送、同時、部分失敗,缺口見 F1 與 F2。
- 逾時與重試:主體成立,觸發字缺口見 F3。
- 資源與效能:無。原因是比對全是線性字面量,讀側共用一個測試索引。
- 資安、資料遷移、不可逆操作:無。原因是只改題目表與表態形狀驗證,不寫檔、不連網、不刪東西。

blocking 共 1 條(F1)。
最高等級:major
