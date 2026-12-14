severity: major

我把範本夾具在 .NET 9 上實跑了一遍:正確版八條全綠,十二種埋錯版的紅綠與〈預期值表〉逐列相符。下面三條是實跑與讀程式找到的洞。`r2-seat-correct` 已刪。

**1. 性質測試的迭代在多執行緒上並行跑,轉接層只要不是完全隔離就會誤紅,〈使用前提〉沒提**
severity: major
blocking: 是
引句:「轉接介面是同步的;專案的帳本是非同步(`async`)時,轉接實作在裡面等結果(`.GetAwaiter().GetResult()`),只限測試用。」
file: `ReconProperties.cs`(夾具範本第三段)的 `.Sample(..., iter: Iter)` 呼叫,八條性質全都沒有設 `threads`
- 我加了一支探針測試:`ReconGens.Ops.Sample(o => { 記下 Environment.CurrentManagedThreadId }, iter: 2000)`。結果用了 4 條執行緒(預期 1、實際 4),CsCheck 預設就是並行跑迭代。
- 夾具的 `NewLedger() => new SampleLedger()` 每次都回新物件,所以綠。
- 專案照 ② 把自己的帳本包進來時,常見寫法是共用的單例、固定名稱的 EF Core InMemory 或 SQLite、靜態計數器。這時多條執行緒同時寫同一份狀態:L00、L02、L03 會互相看到別次迭代的分錄。
- 結果是「正確帳本」被誤紅,而且是偶發誤紅,連縮小反例都被別條執行緒汙染。
- 「打到真資料庫……把 `Iter` 調小」這句也沒解決,因為問題是並行,不是次數。
- 建議:
  - ③ 的每個 `Sample` 加 `threads: 1`。
  - 或在〈使用前提〉寫明 `NewLedger()`、`NewReconciler()` 必須回完全隔離的實例,不能碰共用狀態,因為迭代是並行的。
  - 夾具再加一個「共用狀態」的情境,證明這條有被守住。

**2. 要求附「轉接實作最小範例」,又規定程式碼恰好三個圍欄,兩條字面互相衝突**
severity: minor
blocking: 否
引句:「程式碼三段,各一個圍欄:①測試專案要加的套件(```xml)②`UnderTest.cs`」
- 同一節上面寫「附一段轉接實作的最小範例(把自己的帳本服務包成 `ILedgerUnderTest`)」。
- S3 與 `t_cs_recon_template_shape` 要求「三個圍欄(xml 一個、csharp 兩個)」,實跑那支靠圍欄順序抽 ① 與 ③。
- 多行的範例要不是變成第四個圍欄,讓形狀守衛紅、抽取順序錯位,就是被迫塞進行內文字而寫不完整。
- 建議:明寫範例放在哪(例如放進 ② 的註解、或改用不同語言標記如 `csharp-sample` 並讓抽取排除它),並把守衛數法同步。

**3. 範本在關掉 nullable 的專案加 `TreatWarningsAsErrors` 時編不過,夾具只驗過 `Nullable=enable`**
severity: minor
blocking: 否
引句:「不靠 ImplicitUsings:③ 自己寫齊 `using System;`、`System.Collections.Generic`、`System.Linq`、`CsCheck`、`Xunit`。」
- 我用 `-p:Nullable=disable -p:TreatWarningsAsErrors=true` 重建,`ReconProperties.cs` 第 104 行的 `Item? ours, Item? theirs` 出 CS8632 兩個錯。
- 夾具專案檔寫的是 `<Nullable>enable</Nullable>`,所以這條永遠測不到。
- 「ImplicitUsings 關掉也編得過」被當成可移植的證明,但 nullable 這個專案層設定沒列進〈使用前提〉。
- 建議:二選一。〈使用前提〉加一條「需要 `<Nullable>enable</Nullable>`,或在 ③ 檔頭加 `#nullable enable`」,或把 ③ 開頭加 `#nullable enable` 並讓形狀守衛檢查它。
- 順帶一個精度問題:範圍 3 說「失敗名取最後一段」是要修的缺陷,但既有的 `_arch_tpl_cs_dotnet_test`(`scripts/test_lumos.py:121824`)已經 `x.split(".")[-1].split("_", 1)[0]`。它也已有 `extra` 參數可傳 `--no-build`。實作時照字面再改一次會多餘或誤動,建議把這兩點改寫成「已具備,只加專案檔路徑與環境變數兩個參數」。

最高等級:major
