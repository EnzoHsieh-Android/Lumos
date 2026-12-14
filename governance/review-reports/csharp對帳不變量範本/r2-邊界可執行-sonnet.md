severity: major

我把夾具複製到 scratchpad 實跑(.NET 9、CsCheck 4.9.1),也對照了 `scripts/lumos` 與 `scripts/test_lumos.py` 的既有程式。實跑目錄 `/private/tmp/claude-501/s/775841488459/scratchpad/r2-seat-edge` 已刪除。

先講沒問題的部分,這幾項我實測過:
- `DOTNET_CLI_UI_LANGUAGE=en` 有效。在 `LANG=zh_TW` 加 `DOTNET_CLI_UI_LANGUAGE=zh-TW` 下失敗行是「失敗 Recon.Tests...」;改成 `en` 後變回 `Failed ...`,連同時設 `VSLANG=1028` 也一樣。
- 失敗名裡的中文方法名(`L04_同一筆重送…`)能被既有的 C# 測試索引認得。
- PATH 前置 dotnet@9、不設 `DOTNET_ROOT` 可以跑。
- `Recon.Tests.LedgerProperties.L04_…` 這種完整名稱,既有擷取法抓得到 `L04`。

**1. 「三個圍欄」跟「附一段非同步轉接的最小範例」互相矛盾,範例若獨立成圍欄還會排在 ② 前面,圍欄按順序取就會取錯**
severity: major
blocking: 是
引句:「轉接介面是同步的;專案的帳本是非同步(`async`)時,轉接實作在裡面等結果(`.GetAwaiter().GetResult()`),只限測試用。附一段轉接實作的最小範例(把自己的帳本服務包成 `ILedgerUnderTest`)。」
file: `scripts/test_lumos.py:151984`(`_csperf_fences(sec, lang)` 只依語言回圍欄清單,沒有編號)
具體例:
- 範圍 2 的順序是〈使用前提〉在前、〈程式碼三段〉在後。
- 照字面把範例寫成 ```csharp 圍欄,節裡就有 3 個 csharp 圍欄加 1 個 xml 圍欄,共 4 個。
- 那樣 S3 的「三個圍欄(xml 一個、csharp 兩個)」會紅。
- 抽取時按索引取,`fences[0]` 會是範例而不是 ②,`fences[1]` 會是 ② 而不是 ③。夾具把 ② 當 ③ 寫成 `ReconProperties.cs`,編譯失敗。
- 計劃沒寫「靠哪個標記認 ② 與 ③」。
建議:寫死「範例放進 ② 的圍欄當註解或附錄,不另開圍欄」。或改成圍欄首行註解標記(`// UnderTest.cs`、`// ReconProperties.cs`),抽取依標記,形狀守衛也改成數標記。

**2. 產生器實際會對同一筆交易沖正多次,與「每筆最多沖一次」的假設不符;拒絕重複沖正的帳本會被誤紅**
severity: minor
blocking: 否
引句:「產生器的假設:金額小數兩位、不為 0;每筆交易各腿帳戶不同;帳戶是 A–D 四個字串;沖正只對已入帳的交易、每筆最多沖一次。」
具體例:
- ③ 的 `Ops` 裡 `picks` 可重複同一個索引,`rev[k]` 隨機。
- 序列 Post t0、Reverse t0、Reverse t0 很常見。
- 計劃說「最多沖一次」,產生器卻會連發同 id 的沖正。
- 專案帳本若在第二次沖正時丟「已沖正」例外(很常見),轉接層沒吞掉就會在 L00–L05 全紅。
- 這種誤紅不在「會誤紅的合法設計」那張清單裡。
建議:把假設改成「同一筆的沖正可能重送,同 `ReversalId` 的第二次必須跟第一次等同」。轉接層對重複的 `Post` 與 `Reverse` 要吞掉重複例外,寫進〈使用前提〉。

**3. 轉接契約沒講「每次回新的獨立實例、能被多執行緒同時呼叫、查沒出現過的帳戶回 0」**
severity: minor
blocking: 否
引句:「每條 2000 次、轉接層打到記憶體裡的實作時一條約一秒內;打到真資料庫會慢很多,這時把 `Iter` 調小並寫進 reason。」
具體例:
- CsCheck 4.9.1 的 `Sample` 預設多執行緒。我只跑 L02 一條,工廠就在 6 個不同執行緒被呼叫。
- 專案若用固定名字的 EF InMemory、單例或靜態資料庫當帳本,各次迭代會共用狀態。我用單例實測,L00 紅。
- L02 每個操作後對 A–D 四個帳戶都呼叫 `Balance`。帳本對從沒入過帳的帳戶丟 `KeyNotFound` 也會誤紅。
- 計劃只講慢,沒講這三點。
建議:在〈使用前提〉加三句:每次呼叫工廠都回全新且互不干擾的實例;轉接層要能被多執行緒同時呼叫;`Balance` 對沒入過帳的帳戶回 0。

**4. ③ 的 `Item?` 在 Nullable 關閉且警告當錯誤的專案編不過,「原樣貼」不成立**
severity: minor
blocking: 否
引句:「不靠 ImplicitUsings:③ 自己寫齊 `using System;`、`System.Collections.Generic`、`System.Linq`、`CsCheck`、`Xunit`。」
具體例:
- 我把夾具專案設成 `Nullable=disable` 加 `TreatWarningsAsErrors=true`。
- ③ 的 `ExpectedKind(Item? ours, Item? theirs)` 兩處報 CS8632,建置失敗。
- 夾具只用 `Nullable=enable` 證明過,〈使用前提〉裡的設定清單沒提 Nullable。
建議:③ 開頭加 `#nullable enable`。夾具專案檔也改成 `Nullable=disable` 加 `TreatWarningsAsErrors`,證明這件事。

**5. 範本的通用型別名與容差比較方向寫死在 ③,專案的型別名和規則可能對不上**
severity: minor
blocking: 否
引句:「範本 ② 與 ③ 的命名空間要一致;專案改命名空間時兩段一起改。」
具體例:
- ③ 在測試命名空間宣告 `Entry`、`Item`、`Tx`、`Leg`、`DiffKind`。
- C# 的名稱解析裡,同命名空間成員優先於 using 引入的型別。專案自己的 `Entry`、`Item` 會被靜默遮蔽,② 的轉接實作要用完整名稱才不會綁錯。
- 計劃沒提這點。
- `ExpectedKind` 寫死「差額 > 容差才報」,產生器的 case 4 也固定產「剛好等於容差」。專案若是「≥ 容差就報」,只改 `ExpectedKind` 還不夠。
- 產生器的 case 1 和 case 3 還會用 `Amount - over` 造出零或負的金額,而計劃寫的是「金額不為 0」。
建議:〈使用前提〉加一句「轉接層用完整名稱引用自己的領域型別」。分類優先序那句旁邊補「容差邊界方向要連 case 4 一起改」,金額為負或為零的情況也寫進假設。

**6. 要新寫的「單獨還原 → 建置 → `--no-build` 跑」流程沒有指明由誰實作,逾時與回傳 None 的分類也沒定義**
severity: minor
blocking: 否
引句:「設了環境變數卻找不到 dotnet、還原失敗或編譯失敗,一律算紅,跟 `LUMOS_ARCH_DOTNET` 那支一致;訊息分開寫「還原失敗(多半是離線或 NuGet 連不上)」與「編譯失敗」,讓人知道不是範本錯。」
file: `scripts/test_lumos.py:121824`(`_arch_tpl_cs_dotnet_test`:只跑 `dotnet test`;逾時回 `(None, None, set(), "dotnet test 跑不完…")`)
具體例:
- 既有輔助只會呼叫 `dotnet test`,計劃的參數化(專案檔路徑、`--no-build`、額外環境變數)並沒有加上單獨的 `dotnet restore` 與 `dotnet build --no-restore`。這兩步要另寫呼叫,而且要自己決定判斷哪一步的非零 rc 對應哪句訊息。
- 還原或建置逾時(`TimeoutExpired`)、測試主機崩潰(rc 非零但解析不到紅的名稱),計劃沒說算「還原失敗」「編譯失敗」還是「紅了哪幾條」。
建議:寫明新增一個還原加建置的小函式,以及三種結果的分類。逾時算還原失敗或編譯失敗。`passed=None` 且 `red` 為空算跑不起來,不能拿去跟預期值表比。

**7. 說要「修」既有輔助的失敗名擷取,但既有程式已經取最後一段**
severity: minor
blocking: 否
引句:「失敗名取最後一段(`dotnet test` 印的是含命名空間與類別的完整名稱,例 `Recon.Tests.LedgerProperties.L04_…`)。」
file: `scripts/test_lumos.py:121846`(`x.split(".")[-1].split("_", 1)[0]`)
具體例:
- 現有程式已經 `split(".")[-1]`,在完整名稱上抽得出 `L04`。
- 需要新增的只有 `DOTNET_CLI_UI_LANGUAGE=en`。
- 照字面實作的人可能找不到可「修」的地方,或重複加一層切法。
建議:這句改成「既有擷取已對,只加語言環境變數,並加測試鎖住這點」。

**8. 實務隱患說「測試目錄沒有被排除」,但程式只在部分目錄結構成立**
severity: minor
blocking: 否
引句:「專案把 T4 貼進自己的測試專案(例 `X.Tests/ReconProperties.cs`)時,改動行有 `ILedgerUnderTest`、`Reconcile`,兩題都會亮;測試目錄沒有被排除。」
file: `scripts/lumos:46174`(`_PITFALL_DIFF_TEST_PAT`)、`scripts/lumos:76896`
具體例:
- `X.Tests/` 不符合 `(?:^|/)tests?/`,這個例子成立。
- 但路徑是 `tests/X/ReconProperties.cs`、`test/…`,或檔名帶 `_test.` 時,整支被排除,貼進去那次一題都不亮。
- 「測試目錄沒有被排除」不是通則,是路徑命名相關。
建議:改寫成「照 `_PITFALL_DIFF_TEST_PAT`,`X.Tests/` 這類命名不被排除,`tests/`、`test/` 目錄會被排除」。

最高等級:major
