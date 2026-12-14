severity: major

審稿對象:`/Users/enzo/harness/lumos-cs-recon/governance/review-reports/csharp對帳不變量範本/r1-snapshot.md`。內部交叉引用我逐個核對過,目標都存在:調研的〈起因與現況缺口〉〈五、對帳〉〈設計檢核題〉〈實跑印證〉E4,以及〈四個機制與不做清單〉第 4 個、五個 lands_in 節點、`Systems/csharp-arch-template`、`Projects/Room資料庫測試守衛_計劃`、D-15。只有範圍 5 的「總路線第 4 個機制那句」找不到,列在 F5。我沒有在 repo 改檔。

## 圖譜鏡頭(固定席逐條判)
鏡頭節點 `CSharp對帳不變量範本_計劃` 就是這份 spec 本身,沒有既有行為或合約可以被它破壞,判**不影響**。它的〈合約候選〉還沒蓋章,所以也沒有被破壞的合約。

這份設計會讓它 lands_in 的節點裡兩類既有宣稱變得不實:
- `Systems/棧別提問表態閘` 的「全表 79 題」與「cs 題組多四題」。
- `Systems/效能檢核目錄` 的全表題數與「C# 流程證據四題」。

其中前者已列入範圍 5,後者列在 F4。

## Findings

**F1** 範圍 1 與範圍 5:既有測試 `t_cs_flow_evidence_triggers` 會因加題而紅,但沒列進同步清單
severity: major
blocking: 是
判準:不改,實作者照清單做完,會留下一支必紅的既有測試。
- 問題:範圍 5 只說要改 `t_stack_question_triggers` 的 id 集合。但 `t_cs_flow_evidence_triggers` 的 ⓪ 寫死「除了流程四題,其他 cs 題都不帶 `test_evidence_only`」。新增的 `cs-ledger`、`cs-recon` 都帶這個旗標,這一條會紅。
- 同一支測試的 ⓪ 還檢查「`F <= set(specs)`」與四題的題目原文。該改成怎麼樣(把集合擴成六題,還是另列)是需要決定的事,spec 沒決定。
- 佐證:spec 的不影響聲明是「不新增旗標、不改表態閘的判斷」,而測試的其他 cs 題判斷正好以旗標為界。
引句:「測試總檔全表 id 守衛 `t_stack_question_triggers` 加兩個 id。」
file: `/Users/enzo/harness/lumos-cs-recon/scripts/test_lumos.py:72363`

**F2** 範圍 2〈程式碼三段〉:③在沒開 ImplicitUsings 的測試專案貼不起來,夾具又把這個前提遮住
severity: major
blocking: 是
判準:照範本貼的工程師會編譯失敗,而且工具鏈自己的實跑看不到。
- 問題:草稿 ③ 只有 `using CsCheck; using Xunit;`,卻用了 `List`、`HashSet`、LINQ。能編譯全靠測試專案開了 `<ImplicitUsings>enable`。
- 夾具那邊,①只放「套件行」,`PropertyGroup`(含 `ImplicitUsings`、`Nullable`)由夾具自己提供。所以 S4 實跑永遠編得過,測不出這個前提。
- 同一個坑 T1 已踩過(2026-12-08 真實專案發現,補了 `using Xunit;`),spec 沒吸取。
- 佐證:草稿檔 `/private/tmp/claude-501/s/775841488459/scratchpad/csmod/recon-spike/LedgerProperties.cs` 開頭只有兩行 using。
引句:「①的套件行原樣放進夾具的測試專案檔」
file: `/Users/enzo/harness/lumos-cs-recon/scripts/test_lumos.py:149838`

**F3** 範圍 2〈使用前提〉:CsCheck 4.9.1 的框架下限沒寫
severity: minor
blocking: 否
判準:不改,net6、net7 或 .NET Framework 的消費專案會在還原時撞牆,而且看不出原因。
- 問題:本機 NuGet 快取裡 4.9.1 只有 `lib/net8.0`。spec 只寫「目標框架 .NET 9 用 4.9.1」與 5.x 的條件,沒講 net8 以下不支援。也沒講 .NET 10 專案該怎麼辦。
- 另外 ③ 用了 C# 9 以後的 record 與 `with`,但前提沒寫語言版本。
file: `/Users/enzo/.nuget/packages/cscheck/4.9.1/lib`(只有 net8.0 一個資料夾)

**F4** 範圍 5:漏列兩處,加題後會失真
severity: minor
blocking: 否
判準:不改,三個月後讀的人看到「四題」「沒有範本」會被誤導,但不影響程式行為。
- 效能檢核目錄:③推送前那列寫「C# 流程證據四題只收 test:名」。範圍 5 對這個節點只列〈題目 id 對照〉加兩列與〈①〉那列題數。
- 調研〈起因與現況缺口〉寫「對帳:**沒有**業務對帳的檢查或範本」。範圍 5 只說補指向,沒說要把這句改掉。
- 另外 `Systems/棧別提問表態閘` 的「這四題目前只帶前者」,是否在「列舉了四個 id 處」的範圍內也不明確。
引句:「〈①動手改代碼前〉那列全表題數 cs 從 10 改 12。」
file: `/Users/enzo/harness/lumos-cs-recon/docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md:218`
file: `/Users/enzo/harness/lumos-cs-recon/docs/lumos-toolchain-knowledge/Projects/CSharp架構與流程補強_調研.md:43`
file: `/Users/enzo/harness/lumos-cs-recon/docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:187`

**F5** 範圍 5:總路線那條指示找不到對應的句子
severity: minor
blocking: 否
判準:實作者得自己發明要改哪裡,可能亂補。
- 問題:`CSharp後端平移總路線_計劃` 是按「層」寫的,沒有「第 4 個機制那句」。它也沒有引用調研。
- 唯一能沾邊的是第 2 層那格與「第 2 層拆成兩份」一節,提到流程證據四題。
引句:「[[Projects/CSharp後端平移總路線_計劃]]、[[Projects/CSharp架構與流程補強_調研]]:第 4 個機制那句補指向這份。」
file: `/Users/enzo/harness/lumos-cs-recon/docs/lumos-toolchain-knowledge/Projects/CSharp後端平移總路線_計劃.md:66`

**F6** 範圍 2:③「原樣貼,不用改」與使用前提、限制節互相矛盾,而且要改的地方不只一行
severity: minor
blocking: 否
判準:專案的沖正編號或金額單位不同時,照字面只改 L05 會漏掉另一處。
- 問題:範圍 2 說 ③ 不用改。使用前提卻說沖正編號不同就「改 L05 那一行」,限制節又說「要自己改產生器與 L05」。
- 草稿裡 `r-<id>` 同時出現在產生器的 `ReverseOp` 與 L05 兩處。
- 同時 `Reverse(txId, reversalId)` 這個介面形狀假定沖正編號由呼叫端給。專案若是帳本自己產編號,轉接介面對不上,spec 沒提。
引句:「專案不同就改 L05 那一行」
file: `/private/tmp/claude-501/s/775841488459/scratchpad/csmod/recon-spike/LedgerProperties.cs`(產生器與 L05 各有一處 `r-` 規則)

**F7** 範圍 2〈程式碼三段〉:②只給兩行工廠,轉接層本體沒有範例,介面是同步的
severity: minor
blocking: 否
判準:工程師的帳本多半是 EF Core 或 Dapper 加 async,照範本接不上,也不知道怎麼接。
- 問題:②只給「專案改這裡」的兩行工廠。spec 說專案自己實作兩個介面,但三段程式碼都沒有轉接類別骨架。
- `Post`、`Entries`、`Balance` 都是同步的。對真實帳本要用 `GetAwaiter().GetResult()` 包,並在每次取得新帳本時重建資料庫(例如 SQLite 記憶體)。
- 每條性質 2000 次,每次要新帳本,用資料庫替身會很慢。這些前提在〈使用前提〉與〈照實講的限制〉都沒寫。
- 範本只驗轉接層看得到的行為,這句只講了資料庫交易不在範圍,沒講怎麼包裝。

**F8** 範圍 2〈對帳十題〉與〈八條性質〉:R01 與十題的語意對不齊,限制節沒列
severity: minor
blocking: 否
判準:專案有容差或重複鍵時,R01 會紅,工程師會以為自己的對帳錯了。
- 十題第 6 題問容差,但 R01 的產生器會做 +0.01 的金額差,且要求恰好一類。容差非零的專案會被 R01 打紅,spec 沒講。
- 調研十題第 4 題的差異分類含「時間差」。spec 的 R01 只有四類,也沒說明為什麼不收。
- 產生器對每邊 `DistinctBy` 鍵,而十題第 2 題本來就在問鍵是否唯一。重複鍵這個真實情況沒被產生。
- 以上三點都不在〈照實講的限制〉裡。

**F9** 〈回退〉的殺傷力清單:S1 沒有獨立列,宣稱不成立
severity: minor
blocking: 否
判準:不改,拿掉觸發字測試也不會紅,守衛名不副實。
- 問題:殺傷力寫「拿掉每一題的觸發字各一次,S1 對應那列要紅」。
- S1 的 `Reversal` 那列同行就有 `ledger`,拿掉 `Reversal` 不會紅。
- `AccountingEntr`、`DoubleEntry` 在 S1 完全沒有列。拿掉任一個,`t_cs_recon_triggers` 都不紅。
引句:「拿掉每一題的觸發字各一次,S1 對應那列要紅」

**F10** 範圍 3 與 S4:預期值表是用不合規的草稿量的,實跑逾時上限也沒寫
severity: minor
blocking: 否
判準:T4 改寫成不含 `Assert.True` 後預期紅綠沒人重驗,實跑可能被測試執行器逾時砍掉。
- 紅綠表依據是草稿實跑。草稿 L03、R01 用了 `Assert.True`,R01 還用了 `Assert.All`。而範圍 4 的守衛禁止 `Assert.True`/`Assert.False`。
- 改寫後九種埋錯版的紅綠要重測。spec 沒寫要重測,草稿檔名也和 spec 的 `ReconProperties.cs`、`UnderTest.cs` 不同。
- 測試執行器單支預設 180 秒。既有 `LUMOS_ARCH_DOTNET` 那支因此要加 `LUMOS_TEST_TIMEOUT=0`。
- `t_cs_recon_template_dotnet` 要做一次還原、一次建置、十次 `dotnet test`,每次 8 條各 2000 次。spec 沒寫逾時處理。⚠ 沒量到耗時,是否超 180 秒我判不準。
file: `/Users/enzo/harness/lumos-cs-recon/docs/lumos-toolchain-knowledge/Projects/CSharp架構守衛_計劃.md:844`

## 逐節狀態
- 白話、摘要、為什麼、用詞、兩題原文:已讀,無 finding。題目原文的 `test:L04_同一筆重送幾次都等同送一次` 我實跑確認通過 `_dispositions_split_test`。C# 測試探索也認得運算式主體的方法與中文方法名。
- 範圍 1:F1、F9。範圍 2:F2、F3、F6、F7、F8。範圍 3:F10。範圍 4:已讀,無 finding。範圍 5:F1、F4、F5。
- 不做、實務隱患、照實講的限制、舊否決比對、依據來源、驗收條款、預期值表、合約候選、回退、要人裁:已讀,無獨立 finding(相關點已併入上列)。

## 實務隱患鏡頭逐類
- 誤觸發與漏觸發:已排除,spec 自己寫了,與既有四題同一取捨。我驗過 `IsDebit` 不會亮、`DebitCard`、`LedgerViewModel` 會亮,與 spec 一致。
- 資安、資料遷移、不可逆操作:無。只改題目表、文件、測試,實跑在臨時目錄。觸發字都是字面量或單一 `\b`,沒有巢狀量詞。
- 版本與相依:有隱患,見 F3、F10。
- 既有守衛連動:有隱患,見 F1。另外 `t_stack_question_triggers` 的 id 集合與 `t_csharp_*` 範本測試(讀整份範本檔)我檢查過,T4 排在 T3 之後不影響它們。
- 逾時與資源:見 F10。
- 並行與多會談:無。spec 沒碰共用狀態。
- 在途分支與版本錯開:spec 已引用既有 RULE,不另列。

總結:最嚴重 major,blocking 共 2 條(F1、F2)。
最高等級:major
