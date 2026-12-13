severity: major

開場總結:我逐節讀完整份修訂稿,並在程序內把四題和觸發字掛上實測。〈四題原文〉、觸發字樣本、預期值表十四列的亮與不亮都對得上(`cs` 現有 6 題、加四題後 10 題也對)。整份計劃用到的函式、常數和 `[[ ]]` 目標都存在。要提的是「提示文字分題」照現有程式碼做不出來,以及幾處補進來的宣稱跟程式現況對不上。

附加節點:派工尾端沒有附上任何圖譜節點,所以固定席逐條判無對象可判。

## 逐節

- 摘要、為什麼、用詞、不做、回退、依據來源、要人裁、審計修正紀錄:已讀,無 finding。
- 驗收條款與預期值表:見 finding 8。
- 範圍 1:見 finding 6、7。
- 範圍 2:見 finding 1、2、3、5。
- 範圍 3:見 finding 9。
- 實務隱患:見 finding 4、5。

## Findings

### 1. 提示文字分題與「不改簽名」互相矛盾,實作者卡死
範圍 2 同時要求兩件事。
- 一是 `_disp_satisfied_shape` 與 `_DISP_EVIDENCE_FMT` 對帶旗標的題改印「test:<名>」。
- 二是不改形狀函式的簽名。

引句:「**不改** `_disp_satisfied_shape` 與 `_dispositions_tension_shape` 的簽名」
引句:「與 `_DISP_EVIDENCE_FMT` 對帶旗標的題改印」

查證:
- `scripts/lumos:86081` 的 `_disp_satisfied_shape(ent, platforms, default_platform)` 沒有題號,不知道自己在答哪一題。
- 缺 evidence 的句子寫死在 `scripts/lumos:86088`。
- 型別錯誤句走 `_disp_type_err`(`scripts/lumos:86061`)再進 `_disp_value_type_err`,預設格式取自 `_DISP_EVIDENCE_FMT`(`scripts/lumos:86069`)。
- `_disp_type_err` 有三個呼叫點:`scripts/lumos:86083`、`scripts/lumos:86406`(tension 形狀函式)、`scripts/lumos:95880`(讀側 `_one`)。
- 它們都拿不到題號。
- `_disp_value_type_err` 的 docstring 寫明「原本事後 .replace 改句子」是被審查退回過的做法(`scripts/lumos:86072`),所以不能事後換字串。
- 要做到只有兩條路:改簽名加參數,或事後替換句子。
- spec 兩條都禁,也沒列出 tension 選 suggested 缺 evidence 的那句(`scripts/lumos:86417` 的「path:line,或 test:<名>」)要不要改。

severity: major
blocking: 是,照字面實作不出來,必須在改簽名(加選填參數)與只改呼叫端之間擇一寫明,並把 tension 缺 evidence 那句列入。

### 2. 「表態樣板的證據提示」在程式裡不存在
引句:「表態樣板(`--dispositions-template`)對這四題的證據提示同樣只寫 `test:<名>`」

查證:`_dispositions_template` 產的每題只有 `{"status":"","question":…,"evidence":"","reason":"","issue":""}`(`scripts/lumos:96076`)。`evidence` 是空字串,不帶任何格式提示,提示只在 `question` 原文裡。規則提示是 `_cmd_codeloop_dispositions` 裡寫死的一整句(`scripts/lumos:97212`),不分題。照這段做,實作者無處可改,或得自創新欄位。要嘛刪掉這條,要嘛明寫改 `_cmd_codeloop_dispositions` 那句規則提示並說明怎麼分題。

severity: minor
blocking: 否,四題的 `q` 本身已寫 `test:<名>`,功能不受影響,只是這句指令無對象。

### 3. 共用判斷函式的輸入契約沒寫
引句:「回錯誤句或空),規格一律用既有的 `_stack_spec_by_id(qid)` 取,不另寫迴圈查表」

查證:spec 沒說函式吃什麼參數,也沒說下列情況怎麼處理。
- evidence 不是字串、是 null 或空字串:`_disp_satisfied_shape` 已先回型別錯或「要附 evidence」(`scripts/lumos:86083`、`scripts/lumos:86088`)。若新判斷再回「這題要指到一支測試」,同一題會有兩句錯誤。
- 寫側 tension 選 suggested 時,evidence 的型別檢查在 `scripts/lumos:86406`。
- 讀側的 `_one` 先過 `_disp_type_err` 再進 `_ev`(`scripts/lumos:95880`)。

沒寫「型別錯與缺 evidence 時新判斷回空,讓位給既有錯誤句」,讀側遇到帳上手改成清單的 evidence 時可能 `startswith` 丟例外。例外會被 `_one` 外層接成「無法驗證」,所以仍會擋,只是訊息難看。

severity: minor
blocking: 否,有外層接住,屬可執行性的細節缺口。

### 4. 工具鏈範例檔的宣稱與實況不符
引句:「本 repo 的 ast-grep C# 範例檔(`configs/ast-grep/csharp-choice/samples/` 底下)含 `Saga`、`Compensat` 這類字樣」

查證:`grep -rniE "saga|compensat" configs/ast-grep/csharp-choice/samples` 零命中。實際會命中的是 `configs/ast-grep/csharp-choice/samples/choice-batch2.cs:152-160` 的 `AddStandardResilienceHandler` 與 `MaxRetryAttempts`,只會亮 `cs-timeoutdone`,不會亮兩題補償題。處置(答 na 附理由)仍成立,但這是補進來的、未查證的宣稱。

severity: minor
blocking: 否,不影響設計,只需改正文字。

### 5. 範本提示(hint)會主動把 AI 導向 tension 逃口
引句:「寫側只在選 suggested 時驗證據,讀側 existing 那條不經 `_ev`」

查證:
- `_tension_candidates_into`(`scripts/lumos:75365`)對全部題算候選。
- 新觸發字不在同目錄兄弟檔出現時,表態樣板就帶 hint:「status 填 tension」(`scripts/lumos:96076` 附近)。
- 第一次在某目錄寫消費者或流程的改動,幾乎一定出這句 hint。
- 這四題的賣點是「證據只收測試」,而樣板自己建議走不需要測試的 tension existing。
- spec 的 AI 逃題段只說「自填理由逃口」,沒提到工具自己會推這一步。

要補寫:這四題是否要在 `_tension_candidates_into` 或樣板處排除 hint。

severity: minor
blocking: 否,逃口本來就被接受並印成警示,但放大效應沒被評估。

### 6. 觸發字漏亮面比 spec 承認的大
引句:「觸發靠字面,框架以外的自寫消費迴圈(自己 `while` 拉訊息)認不出;」

查證(實測):
- `policy.Retry(3)` 四題都不亮。
- 清單沒收 `EventHubTrigger`、`QueueTrigger`、SQS(`ReceiveMessageAsync`)、EasyNetQ、`RetryForever`、MassTransit `UseMessageRetry`、Azure SDK 的 `RetryOptions` 與 `MaxRetries`。
- 型錄 D-14 講的「`for` 迴圈自寫重試」(`skills/csharp-idioms/checks-catalog.md:30`)完全沒有觸發字。
- Brighter 只收 `Paramore\.Brighter`,只有新檔的 `using` 行會亮,處理器類別(`RequestHandler<`)不會。Wolverine 同理,摘要卻把兩者列為已涵蓋。

〈照實講的限制〉沒列出這些,應照實補上。

severity: minor
blocking: 否,「寧可多問」的立場下漏亮是已接受的取捨,但摘要列名的框架與實際觸發不符。

### 7. 三題共用同一串流程觸發字,沒說明如何避免漂移
引句:「多步驟流程(三題共用):`MassTransitStateMachine`」

查證:實測 `cs-timeoutdone` 要用「流程字加重試字」,等於同一串字寫三處。既有先例 `_EXTCODE_WHEN` 用共用常數(`scripts/lumos:44743`)。spec 沒要求定共用常數,日後改一題漏兩題的風險高,而測試只用樣本抽驗。

severity: minor
blocking: 否。

### 8. S1 條款字面有歧義
引句:「只出現一般 C# 寫法(`var x = 1;`、`await db.SaveChangesAsync();`)時不應亮」

查證:`await db.SaveChangesAsync();` 會讓既有的 `cs-async` 亮。條款沒寫主詞,預期值表才寫「四題都不亮」。照條款字面寫斷言可能寫成「cs 題組全不亮」,這一步會翻紅。條款要改成「這四題不應亮」。

severity: minor
blocking: 否。

### 9. 文件同步:「補上漏列的 cs-extcode」只補一個
引句:「〈題目 id 對照〉加四列(含補上漏列的 `cs-extcode`)」

查證:`docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md` 的對照表沒有任何 `*-extcode` 列(整檔 `extcode` 只出現在第 216 行的說明句),也沒有 `kt-springdata`、`kt-springhttp`、`kt-situation`。只補 `cs-extcode` 後,表仍然不是全表。該節文字寫「全表集合被 `t_stack_question_triggers` 釘住」,但沒有機械守衛核對這張文件表。另一處正確:第 216 行的 `kt=10` 確實應為 11(題目表實際 11 題)。

severity: minor
blocking: 否。要嘛一併補齊,要嘛註明只補 cs 及原因。

### 其他已查證、無問題
- `Saga` 不加字邊界後,`AddSagaStateMachine` 會亮。`sagaId`、`Sagas`、`CompensationService` 也會亮(spec 已承認)。`Passage`、`Message`、`usage` 不誤亮。
- 題號格式 `[a-z]+-[a-z0-9]+` 對四個新題號都過。
- `test_only` 已存在於 `configs/ast-grep/kotlin-android/check.py`,spec 避開它的說法成立。
- 其餘「不做」「回退」「`--carry`」「版本錯開」段落都與程式碼行為一致。
- 測試檔排除只看路徑形狀,`Orders.Tests/OrderTests.cs` 確實不會被排除,實測 `_stack_changed_ok` 回 True。

### 實務隱患鏡頭
- 觸發誤亮與漏亮:見 finding 6。誤亮的代價是多答一題,已承認。
- 逃題與繞過:見 finding 5。
- 版本錯開:spec 有 RULE 與升級順序,查證合理。
- 資安、資料遷移、不可逆、效能:無,只改題目表與形狀驗證,不寫檔、不連網、不刪東西。比對沿用 `_stack_norm_line`,新字都是字面量或單一 `\s*`,無巢狀量詞,實測九十多行輸入瞬間完成。

blocking 共 1 條(finding 1)。
最高等級:major
