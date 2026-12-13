severity: major

這份設計的主體(旗標、兩側共用判斷、觸發字分層)和現有程式對得上,我沒找到寫讀兩側會對不上的輸入。但有一條會讓計劃指定要改的守衛測試翻紅。另有幾處觸發字漏亮和一個繞過路徑。我用 python3.14 在程序內把四題掛進 `_STACK_QUESTION_SPECS["cs"]` 實跑 `_stack_applicability`,S1、S2 的樣本結果都和預期值表一致。400 行 `var x = 1;` 只亮既有的五題。

1. 範圍 1、範圍 3、S1 到 S4:四個新題號全部過不了既有的題號格式守衛。
   - 守衛是 `t_stack_question_triggers` 裡的 `re.fullmatch(r"[a-z]+-[a-z0-9]+", i)`。
   - `cs-msg-dedupe`、`cs-flow-compensate`、`cs-flow-compensate-rerun`、`cs-flow-timeout-unknown` 都有兩個以上連字號,第二段不准含 `-`,四個都回 False。
   - 範圍 3 只說「全表 id 守衛加四個 id」,沒提格式那條。實作者照寫會得到一條紅測試,而且測試總檔是簽過名的。
   - 題號是表態與帳的鍵,也寫死在 S1 到 S4、預期值表和測試名裡。放寬格式或改名,計劃都得先決定。
   - 佐證:`scripts/test_lumos.py:71426`。我也實測過四個題號。
   引句:「測試總檔全表 id 守衛 `t_stack_question_triggers` 加四個 id。」
severity: major
   blocking: 是,不先裁定題號格式,實作者會改守衛或改名,而題號已被多處條款綁定。

2. 範圍 2、實務隱患「AI 用 na 逃題」:「證據只收測試」可以用 tension 繞過,隱患節只談 na。
   - 寫側 `_dispositions_tension_shape` 只在 `chosen=suggested` 時才查 evidence。
   - 讀側 `_one` 的 tension 分支,`chosen=existing` 只驗 `existing` 的 `path:line` 在樹裡存在,不碰 `_ev`。
   - 表態檔寫 `status:tension, chosen:existing, existing:[<任一存在的 path:line>]`,再附兩段過門檻的 hazard 與 suggestion,就能不附任何測試通過。
   - 樣板的 hint 只是提示,寫側不要求有 hint。
   - 佐證:`scripts/lumos:86410`(寫側,只有 suggested 才驗證據)、`scripts/lumos:95889` 到 `95900`(讀側 existing 不經 `_ev`)。
   引句:「tension 選 suggested 時證據同一條規則。」
severity: minor
   blocking: 否,這和 na 同屬已被接受的自填理由逃口,但隱患節沒寫,實作者不會做出壞系統。

3. 範圍 1 消費者觸發字:Azure Functions 的訊息觸發不會亮 `cs-msg-dedupe`。
   - 摘要和型錄 D-11 都點名 Azure Service Bus,但觸發字只收 `ServiceBusProcessor`、`ServiceBusReceiver`、`ProcessMessageAsync`。
   - 實測 `[ServiceBusTrigger("q")] ServiceBusReceivedMessage msg` 與 `public async Task Run([ServiceBusTrigger("q")] string m)` 都回空。
   - 〈照實講的限制〉只列了「自寫消費迴圈」,沒列函式觸發屬性。
   引句:「`ServiceBusProcessor`、`ServiceBusReceiver`、`ProcessMessageAsync`」
severity: minor
   blocking: 否,補觸發字或補進限制節即可。

4. 範圍 1 流程與逾時觸發字:`\bSaga` 的字邊界和重試設定寫法各有漏亮的輸入。
   - 實測 `x.AddSagaStateMachine<S, T>();` 不亮,因為 `Saga` 前面是 `Add`。隱患節卻寫「識別字如變數名 `sagaId`」會亮。MassTransit 只改註冊、沒動狀態機類別時會漏。
   - 實測 `options.Retry.MaxRetryAttempts = 3;` 與 `await policy.RetryAsync(3)` 都不亮逾時題。型錄 D-14 的核心寫法 `DisableForUnsafeHttpMethods` 也不在觸發字裡。
   - 兩者都是漏亮方向,但〈觸發字漏觸發〉只談 Wolverine。
   引句:「`\bSaga`、`Compensat` 不分大小寫,識別字如變數名 `sagaId`、類別名 `CompensationService` 都會亮」
severity: minor
   blocking: 否,觸發字清單可事後補,「寧可多問」的取捨已明寫。

5. 範圍 3 文件同步:要改的地方列得不完整。
   - 〈效能檢核目錄〉第 216 行的表態列寫「satisfied(證據 path:line/test:名…)」。對這四題已不成立,範圍 3 沒列要改這句。
   - 同一行的全表題數 `kt=10` 已經過時(kt 現有 11 題)。範圍 3 只提把 cs 從 6 改 10,實作者照改會留下半新半舊的一行。
   - 佐證:`docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md:216`。
   引句:「[[Systems/效能檢核目錄]]〈題目 id 對照〉加四列、全表題數 cs 從 6 改 10」
severity: minor
   blocking: 否,屬文件漂移,沒有守衛會因此翻紅。

固定席逐條判:
- `Systems/棧別提問表態閘`:不破壞。第 32 行的合約候選 KEY 列的是「path:line 不存在、test: 掃不到、Issue 不存在、na 理由太短、缺 id」這幾種擋法。新規則只多一種擋法,既有擋法不變。S3 的「`cs-async` 仍收 `path:line`」也守住了第 61 行以外的行為。「某棧行數超過門檻全表適用」那條對 `shape_only` 本來就有例外,四題照用既有例外。該節要補一句新擋法。
- `Systems/效能檢核目錄`:不破壞。這份節點的題目 id 對照表沒有機械守衛(測試只讀第 72342 行那一列),題數寫錯不會翻紅。要同步的地方見第 5 條。
- `Systems/csharp規則包`:不影響。計劃只改型錄〈情境決策表〉開頭那段說明。我查過沒有測試釘住「這張表不出題」那句字面。

實務隱患鏡頭(守衛面):
- 讀寫側不一致:已排除。`_dispositions_verdict` 對所有非情境題只走 `_one`,CI、合併側、`code-loop pass` 都共用同一支。
- 繞過路徑:`na`、`todo` 屬既有逃口,另見第 2 條的 tension。
- 在途分支與 `--carry`:無風險。新題從樣板重答,`ent = dict(prev)` 只帶 id 相同的舊答案。
- 效能與記憶體:每個不適用的 C# 推送在帳上多四筆 auto-na,每筆帶完整觸發字清單,約多 1KB,可忽略。
- 資安、併發、不可逆操作:無。只改題目表與形狀驗證,不寫檔、不連網。

最嚴重等級 major,blocking 共 1 條。

最高等級:major
