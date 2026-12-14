severity: minor

整體判斷:照計劃字面實作,沒有查到既有測試會因此變紅。我對照了 `t_stack_question_triggers` 的 id 集合、`t_cs_flow_evidence_triggers` 的「其他 cs 題不帶 `test_evidence_only`」、寫側與讀側測試,以及各筆記裡的題數,結果都跟計劃要改的處所一致。九種改十二種、三支改五支這類鏡像也都同步了,沒有殘留舊數字。以下是仍存在的同步缺口與內部矛盾,都是 minor。

**1. T4 的圍欄數,跟「附一段轉接實作最小範例」互相打架**
severity: minor
blocking: 否
引句:「轉接介面是同步的;專案的帳本是非同步(`async`)時,轉接實作在裡面等結果(`.GetAwaiter().GetResult()`),只限測試用。附一段轉接實作的最小範例(把自己的帳本服務包成 `ILedgerUnderTest`)。」
S3 與範圍 4 都寫死「三個圍欄(xml 一個、csharp 兩個)」,範圍 3 也只抽三個圍欄。最小範例若寫成獨立的 csharp 圍欄,就是第四個,`t_cs_recon_template_shape` 會紅。計劃沒說範例放在哪裡。
建議:寫明範例併進 ② 的 `UnderTest.cs` 圍欄(當註解範例),或改成「三個以上圍欄」並讓抽取只取指定那幾個。

**2. 效能檢核目錄那串全表題數,只改數字、沒補它的解釋子句**
severity: minor
blocking: 否
引句:「〈①動手改代碼前〉那列全表題數 cs 從 10 改 12」
file: `docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md:216`
同一格緊接著寫「cs 另有 2026-12-13 加的流程證據四題(…)同樣 shape_only」。只改成 12,讀的人算不出多出的兩題從哪來。
建議:同一格補一句「另有對帳兩題 `cs-ledger`、`cs-recon`,帶 `shape_only` 與 `test_evidence_only`」。
這串數字散落、又沒有機械守衛。`Systems/補新語言SOP.md:30` 的 KEY 行記過這串數字漏改的前科。

**3. README 的 C# 流程題段落沒列進同步清單**
severity: minor
blocking: 否
引句:「`skills/lumos-code-loop/SKILL.md` 那句「目前是 C# 流程證據四題…」改成列六個 id」
file: `README.md:528`
README 有一段專門介紹 C# 流程四題,講的是「推送前要 AI 逐題表態的題目會多出對應的四題」。加了對帳兩題之後,使用者面的說明仍只有四題,範圍 5 沒提它。README 目前沒有家(沒有任何 Systems 節點的 about_code 列它),所以也沒有節點會提醒要改。
建議:二選一。補一句對帳兩題,或在範圍 5 明寫「README 不改」並附理由。

**4. 「只拿掉題目、留範本」的回退,漏了那些反向指向題目的句子**
severity: minor
blocking: 否
引句:「**只拿掉題目、留範本**:刪兩題與範圍 5 講題目的句子,T4 與兩支範本測試照留」
範圍 5 要在 `test-templates.md` 開頭補「由兩題的題目原文指過來」。範圍 2 的對帳十題也寫「`cs-recon` 題目原文指到這裡」。題目拿掉後這兩句會講錯,回退清單沒列要改回。T4 開頭那句「兩題的題目原文指到這裡」同理。
建議:在回退節加一條,拿掉題目時這幾句的說法一併改成「獨立範本、無題目指入」。

**5. 參數化 `_arch_tpl_cs_dotnet_test` 時,「失敗名取最後一段」不是新修的**
severity: minor
blocking: 否
引句:「失敗名取最後一段(`dotnet test` 印的是含命名空間與類別的完整名稱,例 `Recon.Tests.LedgerProperties.L04_…`)」
file: `scripts/test_lumos.py:121846`
現有那行 `red = {x.split(".")[-1].split("_", 1)[0] ...}` 已經取最後一段並切出編號。真正缺的只有 `DOTNET_CLI_UI_LANGUAGE=en`。
照字面「修」可能重複處理,或把規則編號切法(`split("_",1)[0]`)改壞,連帶影響架構測試那支。
建議:改寫成「沿用現有取名邏輯,只加環境變數與三個參數」。另外註明這個語言變數會套到既有的架構測試呼叫端。計劃寫「預設值維持現在的行為」,但這一項不是行為不變。

**6. 同步清單沒說這些程式檔的說明寫進哪個家**
severity: minor
blocking: 否
引句:「[[Systems/csharp規則包]]:responsibility 的測試範本清單補 T4;加一條 WHY 記「範本多一條 L00 防空轉」的理由與實跑出處。」
專案紀律是「改到的每支檔都得先有家」,改了程式要把說明寫進它的家。
`scripts/test_lumos.py` 的家是 `Systems/測試執行器.md` 等,`scripts/lumos` 的家有多篇。`lands_in` 只列了五篇,沒有一篇掛 `test_lumos.py`。
`csharp規則包` 新加的那條 WHY 也沒寫 `[test:]` 綁定(例 `t_cs_recon_template_dotnet`)。
建議:在範圍 5 補一句,說明 `test_lumos.py`、`scripts/lumos` 的改動由 `棧別提問表態閘` 與 `csharp規則包` 的新增段落承載,並要求新 WHY 帶 `[test:]`。

最高等級:minor
