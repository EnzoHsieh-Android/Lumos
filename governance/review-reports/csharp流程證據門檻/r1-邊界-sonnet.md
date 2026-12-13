severity: major

整體看,這份投稿的設計方向可行。我實際載入 `scripts/lumos` 跑了極端輸入,發現一處照規格寫不出來的缺口,和幾處邊界漏洞。

1. 四個題號全都違反既有的題號格式守衛(範圍 1、範圍 3)
   - 問題:`t_stack_question_triggers` 內有一條守衛 `fullmatch(r"[a-z]+-[a-z0-9]+", i)`,見 `scripts/test_lumos.py:71426`。`cs-msg-dedupe`、`cs-flow-compensate`、`cs-flow-compensate-rerun`、`cs-flow-timeout-unknown` 都有兩個以上連字號,全部不合格。
   - 範圍 3 只說「全表 id 守衛加四個 id」,沒提格式守衛。照規格做,測試總檔一跑就紅。
   - 題號是治理帳與 `gov --stats` 的持久鍵,事後改名要在途分支重答(規格〈回退〉也這樣寫),所以題號必須在這一輪定下。
   - 佐證:`ids` 取自 `_STACK_QUESTION_SPECS`,四個新 id 不符合上述 regex。
引句:「測試總檔全表 id 守衛 `t_stack_question_triggers` 加四個 id。」
severity: major
blocking: 是 題號是持久鍵,規格按字面實作會讓既有守衛紅,必須在動工前決定改題號或放寬格式。

2. tension 選 existing 完全不需要測試證據(範圍 2、S3)
   - 規格只攔 satisfied 與 tension 選 suggested。
   - 但 `_dispositions_tension_shape` 在 chosen=existing 時完全不看 evidence,見 `scripts/lumos:86374`。
   - 讀側 `_one` 也只在 `chosen == "suggested"` 才呼叫 `_ev`,見 `scripts/lumos:95889`。
   - 所以這四題用 tension+existing 只要附一個存在的 `path:line` 加兩句夠長的 hazard/suggestion,就能過,不必有測試。
   - 規格把 na 當作已知的共通逃法,但沒提 tension 是另一條。⚠ 不確定對題意是否算合理表態。
引句:「tension(這題的做法跟鄰居不同,附既有寫法清單、隱患、建議與選了哪邊;選建議做法時另附證據)」
severity: minor
blocking: 否 這是與 na 同量級的既有逃法,規格沒明講,補一句「接受或擋」即可。

3. `test:` 前綴的 `path:line` 能通過寫側(範圍 2、S3)
   - 我實測 `_dispositions_split_test("test:src/Order.cs:12", {}, None)` 回 `(None, 'src/Order.cs:12')`,即被當成合法測試名。
   - 所以寫側不會擋,只有推送前讀側的存在性檢查才會擋。
   - S3 宣稱寫側擋程式行證據,只對沒有 `test:` 前綴的寫法成立。
   - 另外,`test:Foo(1,2)`、`test:Foo[Theory]` 會被 `_test_name_ok` 以逗號或方括號為由拒絕,參數化測試要寫方法名。
   - `TEST:Foo` 大寫目前走 `path:line` 分支,回的是「行號 'Foo' 不是數字」。規格要換成新錯誤句,但沒定義新函式與既有檢查的先後順序。
引句:「遇到帶旗標的題、證據不是 `test:` 開頭 → 錯誤句」
severity: minor
blocking: 否 讀側仍會擋,只是寫側的提早回饋名實不符。

4. 多平台專案的平台前綴不驗是 C# 測試(範圍 2)
   - `_dispositions_split_test("test:android:Foo", {"android":..,"ios":..}, "android")` 回 `('android','Foo')`。
   - `_dispositions_check_test` 依前綴的平台去查,不驗該平台是 C# 測試 profile。
   - 在 C# 加 Android 的混合 repo,Kotlin 測試名也能當 C# 流程題的證據。
   - 規格沒提平台前綴。
severity: minor
blocking: 否 不影響單一平台專案,混合 repo 才會繞過。

5. 純刪除也會亮題,但證據規則要求測試(範圍 1、S1)
   - `lines_by_stack` 收的是增行與刪行,見 `scripts/lumos:76060` 附近的 `changed_lines`。我實測 `"-    IConsumer<Foo>"` 的刪行會命中 `IConsumer<`。
   - 刪掉一個消費者的改動會亮 `cs-msg-dedupe`。這時沒有可寫的行為測試,實際只能答 na。
   - 規格寫的是「改動行」,沒交代刪行。
severity: minor
blocking: 否 只是多問,用 na 可以過。

6. 觸發只認 diff 內的字面,方法本體編輯不亮(〈照實講的限制〉)
   - hunk 的 context 行不進 `changed_lines`。
   - `IConsumer<` 通常在類別標頭,`ConsumeContext<` 通常在簽章行。只改 `Consume` 方法內部邏輯而沒動標頭或簽章,四題都不亮。
   - 規格只對 Wolverine 承認這個漏洞。實際上對所有框架的消費者與 saga 都成立,而這正是冪等缺陷最常引入的位置。
   - 其他實測:`IConsumer <X>`(有空白)與只改 `AddConsumer<X>()` 註冊都不命中。
   - `/* a */ Compensate();` 這種以 `/*` 開頭的行整行被丟掉(`_stack_norm_line` 回 None)。
severity: minor
blocking: 否 這是寧可漏亮的既定取捨,但限制清單應該寫全。

7. `cs-flow-timeout-unknown` 的觸發描述前後矛盾(摘要與範圍 1、S2)
   - 摘要寫「上面的流程寫法,加上外呼重試設定與冪等鍵」,讀起來是交集。
   - 範圍 1 與 S2 實際是聯集:只有重試或冪等鍵就單獨亮這題。
   - 後果是,任何 `AddStandardResilienceHandler()` 的一行 DI 註冊都會要求測試證據。
   - 規格沒把這個噪音寫進〈實務隱患〉。
引句:「上面的流程寫法,加上外呼重試設定與冪等鍵——外呼逾時但對方其實做完了,重送或補償不會重做一次。」
severity: minor
blocking: 否 預期值表與 S2 已經鎖定聯集,只需修正摘要。

8. 錯誤提示文字沒同步(範圍 2)
   - 現有訊息 `satisfied 要附 evidence(path:line 或 test:<名>)` 與 `_DISP_EVIDENCE_FMT` 會告訴作者這四題也可以附 `path:line`,隨後才被新規則擋掉。
   - 規格沒要求針對帶旗標的題改寫這些提示或樣板文字。
severity: minor
blocking: 否 只是引導上的不一致。

已讀,無 finding:〈用詞〉、〈不做〉、〈舊否決比對〉、〈依據來源〉、〈回退〉、〈要人裁〉。

極端輸入的其餘實測(皆未發現新問題):
- 100 萬字元單行處理約 0.34 秒,沒有退化。
- 全形字樣不命中,屬可接受。
- 400 行 `var x = 1;` 目前只亮 5 個既有非 `shape_only` 題,與 S1 預期值相符。
- `Orders.Tests/OrderTests.cs`、`*.g.cs`、`obj/`、`Migrations/*.Designer.cs` 都不被排除(`_stack_changed_ok` 皆回 True),與規格自述一致。

固定席逐條判:
- `Systems/棧別提問表態閘`:不影響合約。該節點 0 條合約。「讀側不信寫側」「無法驗證擋下」的 KEY 仍成立,因為規格讓兩側共用同一個判斷。但 tension 證據規則「同 satisfied」那句需要隨旗標改寫,規格範圍 3 已列入。
- `Systems/效能檢核目錄`:不影響。只動題目 id 對照與題數(cs 從 6 變 10)。第 216 行的題數串與第 224 行「改措辭不改 id」的規則都要同步,規格範圍 3 已涵蓋,但漏提 id 格式問題(見 1)。
- `Systems/csharp規則包`:不影響,本規格不碰規則包程式。

實務隱患逐類:
- 資安、併發、資料遷移、不可逆操作:無。只改題目表與表態形狀驗證,不寫檔、不連網、不刪東西。
- 相容性:有。題號是持久鍵,見 1。
- 效能:無。見上方極端輸入的實測。

總結:投稿的證據門檻機制本身可行,但題號格式守衛未被考慮,按字面實作會讓既有守衛紅,其餘多為邊界與限制清單的補述。

最高等級:major
