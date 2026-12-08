# CSharp選擇點第三批 設計審第二輪 收貨紀錄

2026-12-08。六席(正確性、邊界、整合、回滾、資源、架構對齊,都是 sonnet)共 32 條,major 9 條(正確性 F1、F2、F3;邊界 F1、F2;整合 1;回滾 F1、F2;資源 F5)。整合席與架構對齊席的報告沒有編號,這裡照報告裡出現的順序編成整合 1 到 6、架構對齊 1 到 3。

這一輪的大方向由編排者裁(依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核),三條原則寫在計劃〈排除條件〉與〈審計修正紀錄〉:排除只留看結構就講得死的;每個排除條件都有樣本、都改壞過一次;撤除條件沿用上一批的。

## 先查世界

發現依根因分四組:排除的精度(G-X)、測試守不住排除(G-T)、回退與撤除條件(G-R)、文件(G-D)。

- PRIOR-ART:(G-X,排除的精度)同類工具內建的「這種壞法不要產生」靠型別或結構,不靠名字:PIT 預設用一個過濾器事先避開 `for` 迴圈計數器的壞法(從位元組碼的結構認迴圈計數器),記錄呼叫靠呼叫目標的型別排除;Google 的做法(arid nodes)有一部分用名字比對,論文自己說這類啟發式不健全、要靠開發者回饋持續修;等價壞法能機械判掉的只有「編出來一樣」那一部分(TCE)。迴圈不結束的壞法,同類工具都是靠逾時處理而且算成抓到:Stryker 的 Timeout 算 detected,PIT 的上限是正常耗時乘 1.25 加 4 秒,cargo-mutants 是基準的 5 倍、至少 20 秒(跟這個引擎相同),Infection 另有把逾時當成沒抓到的選項。這個引擎把逾時記成跑不出結果、要人放行,所以比它們更需要事先避開看得出來的那幾種。https://raw.githubusercontent.com/hcoles/pitest/master/pitest-entry/src/main/java/org/pitest/mutationtest/build/intercept/timeout/AvoidForLoopCountersFilterFactory.java ; https://pitest.org/quickstart/mutators/ ; https://ar5iv.labs.arxiv.org/html/2102.11378 ; https://zenodo.org/record/268492 ; https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/ ; https://pitest.org/faq/ ; https://mutants.rs/timeouts.html ; https://infection.github.io/guide/usage.html
- 方向:對 — 排除留在規則這一層、只收看結構講得死的,跟 PIT(結構與型別)同方向;Google 那種名字比對連作者都說不健全,而這裡沒有它賴以修正的大量人工回饋,所以名字排除能換結構就換、換不了就拿掉。來源:PIT 的迴圈計數器過濾器原始碼、Google arid nodes 論文(上面兩個網址)。
- PRIOR-ART:(G-T,測試守不住排除)規則測試的通行做法是每條規則配「該中」「不該中」的例子:ESLint 的 RuleTester(valid、invalid 兩組)、Semgrep 的規則測試標註(`ruleid:`、`ok:`)、ast-grep 自己的規則測試(valid、invalid 加快照);Stryker.NET 的壞法測試是每個形狀一支。沒有一家內建「規則的每個子條件有沒有被例子走到」的檢查。https://eslint.org/docs/latest/integrate/nodejs-api ; https://docs.semgrep.dev/writing-rules/testing-rules ; https://ast-grep.github.io/guide/test-rule.html ; https://github.com/stryker-mutator/stryker-net/blob/master/src/Stryker.Core/Stryker.Core.UnitTest/Mutators/StringMethodMutatorTests.cs
- 方向:對 — 樣本行尾標記加整包自檢就是世界通行的「該中、不該中的例子」那一種,形狀不用換;缺的是「每個子條件各有例子」這一步,同類工具也沒有現成的,所以自己補:機械列舉每個子條件、逐個拿掉看測試紅不紅(對規則做變異測試),再用一支測試釘住規則段與標記行數,讓規則或樣本單獨被動時會紅。來源:ESLint RuleTester、Semgrep 規則測試文件(上面兩個網址)。
- PRIOR-ART:(G-R,回退與撤除條件)同 repo 上一批計劃的撤除條件是現成的一套(逐列門檻、扣掉編不過的處置寫法與沒跑就放行的、撤列一律人讀完再決定),直接沿用,不另立;外部對照:Google 的做法也是看「開發者說這個壞法沒用」的比例來關掉某一類壞法,不是看編不過的數(編不過的在產生前就濾掉),跟「扣掉編不過的放行再算過半」同方向;撤規則分兩步(先看數、人決定、再撤)同 typescript-eslint。https://ar5iv.labs.arxiv.org/html/2102.11378 ; https://typescript-eslint.io/maintenance/issues/rule-deprecations-and-deletions/
- PRIOR-ART:(G-D,文件)簽過核的條款與決策不回頭改字,被取代時另記一筆決策連回去(Fowler、微軟 Azure 架構指引的決策紀錄做法),所以上一批計劃補 d5、回指計劃補 d1,不改兩份的預期值表。https://martinfowler.com/bliki/ArchitectureDecisionRecord.html ; https://learn.microsoft.com/en-us/azure/well-architected/architect-role/architecture-decision-record

## 重現表

HIT 是照席位寫的步驟或等價的機械步驟重現到;MISS 是重現不到。卷證檔名都在 `evidence/r2-fold/`。

| 發現 | 嚴重度 | 重現 | 怎麼重現的、跟席位說法的出入 |
|---|---|---|---|
| 正確性 F1 | major | HIT | 修補前的規則包挑 `Math.Round(ts.TotalMinutes / 60, 2, MidpointRounding.AwayFromZero)` 是 `CS-78`;換出來的寫法 .NET 9 建置 CS0121(`repro-build.txt` A01),`/ 60.0` 編得過(A02)。另外量到席位沒提的:`* 2`、一個引數、帶位數、`Math.Ceiling`、`Math.Floor`、`Math.Truncate` 都一樣(A03 到 A08) |
| 正確性 F2 | major | HIT | 修補前 `s.IndexOf("@") >= 0` 挑 `CS-108`;只用既有列時挑 `CS-3`(`hits-diff-r2.txt` 所用的同一套挑法;修補後第二輪小探針那一行挑回 `CS-3`) |
| 正確性 F3 | major | HIT | 補樣本之前機械列舉一次:423 個子條件裡 261 個沒有任何樣本行靠它決定挑不挑(`arms-before.txt`),席位點名的每一臂都在裡面 |
| 正確性 F4 | minor | HIT | `s.LastIndexOf('x', StringComparison.Ordinal)` CS1503(A16),字串版編得過(A17);`Collection<int>.LastIndexOf` CS1929(A27,席位說沒實測的那一個) |
| 正確性 F5 | minor | HIT | 修補前 `total += -delta;`、`if (Check(-1))` 整行沒有壞法 |
| 正確性 F6 | minor | HIT | `xs.OrderBy(…).ThenBy(…).ToList()` 挑 `CS-27` |
| 邊界 F1 | major | 部分 | 挑得到:HIT(修補前的規則七個形狀都挑)。「每個壞法等到逾時」:只重現到一個。用引擎加 .NET 9 實跑七個(`loop-before-ck.stdout.txt`):`while (rd.Read())` 在綁的第一支測試給空資料時跑到 20 秒上限、記成「跑不出結果:壞版測試跑超過時限」;其餘六個(另一個 `while`、`do`-`while`、旗標迴圈的條件、三種游標)都被殺掉——迴圈另有出口(讀到資料後的斷言先紅、陣列越界、`break` 的條件照樣成立) |
| 邊界 F2 | major | HIT | 修補前 `if (flags.IsEnabled("beta"))`、`if (user.IsEnabled())` 不挑,`if (acct.IsEnabled)` 屬性照挑 |
| 邊界 F3 | minor | HIT | 同正確性 F3 |
| 邊界 F4 | minor | HIT | 修補前轉型包的方法群組、泛型方法群組、頂層敘述的區域函式三種都挑 `CS-82` |
| 邊界 F5 | minor | HIT | `ts.Minutes switch { < 1.5 => … }` 與 `case 1.5:` CS0266(A18、A19),原式編得過(A20) |
| 邊界 F6 | minor | HIT | `if (await Foo())`、`if ((ok))`、`if (ok is true)` 沒有 `CS-81`;`System.Math.Round(x)` 沒有 `CS-84`、`CS-85`;`global::System.Math.Truncate` 修補前沒有 `CS-96` |
| 整合 1 | major | HIT | 同邊界 F2;另 `if (cfg.IsProduction())`、沒有接收者的 `if (IsEnabled())` 修補前都不挑 |
| 整合 2 | minor | HIT | 上一批計劃條款 S1 字面有「規則包 不得 有多出的列號」;回指計劃預期值表 S7 那一列還寫 `CS-99`、`CS-98` |
| 整合 3 | minor | HIT | `prototype-phase1.md` 的 `CS-119` 是 `GetValueOrDefault()`(現在是 `CS-117`);`steal/pts-*.txt` 也是舊號;`general/`、`strict/` 是新號 |
| 整合 4 | minor | 部分 | 挑得到:HIT。席位自己註明沒實跑逾時。實跑的結果同邊界 F1;席位舉的 `while (q.TryDequeue(…))` 在第一輪的探針上兩種設定都是殺掉,不是逾時 |
| 整合 5 | minor | HIT | 引擎把型錄「為什麼行為不同」欄原樣印在存活行底下;修補前 `CS-83` 那一欄寫「理由同 CS-82」 |
| 整合 6 | minor | HIT | 上一批計劃的名冊回頭條件是 2027-03-31,晚於這份的 2027-01-05 與 2027-02-02 |
| 回滾 F1 | major | HIT | 上一批計劃的撤除條件與五條回頭條件字面是「`CS-48` 起」 |
| 回滾 F2 | major | HIT | 修補前第二款沒有扣除、沒有壞法下限;壞法 7、放行 5 時第二款撤、第四款不判 |
| 回滾 F3 | minor | HIT | `gov --stats`〈依列號〉的「跑不出結果」不分原因 |
| 回滾 F4 | minor | HIT | 自檢程式擋「已撤的列號又出現在表裡」(讀自檢程式確認,沒有另外實跑) |
| 回滾 F5 | minor | HIT | `_CSC_NON_API`、`_CSC_SAME_TIER` 寫死 `CS-81`、`CS-82`、`CS-83` |
| 回滾 F6 | minor | HIT | 讀引擎對帳函式:殺掉的紀錄不比壞法 |
| 資源 F1 | minor | 部分 | 編不過:HIT(嚴格設定 `IsNullOrEmpty`、`IsNullOrWhiteSpace`、`TryGetValue` 守衛取反都是 CS8602,A21、A23、A24;一般設定只是警告)。行數:MISS。席位數的「`IsNullOr*` 24 行」是規則層的命中;引擎在 `if (string.IsNullOrEmpty(s))` 這種行先挑既有的 `CS-39`(API 類先挑),真實專案 `CS-81` 最後挑到的 106 行裡 `IsNullOr…` 是 0 行、帶 `out` 的 `Try…` 是 11 行(`hits-diff-r2.txt`) |
| 資源 F2 | minor | HIT | 讀引擎:回報上限只限制抽中要擋的存活行;`choice-kill` 不讀它 |
| 資源 F3 | minor | HIT | 單跑 `CS-83`:2000、4000、8000 行 0.69、3.13、13.5 秒(`perf.txt`);修補前後相同 |
| 資源 F4 | minor | HIT | 單跑 `CS-81`:同一句 1000、2000 個 `? :` 0.87、3.81 秒,輸出 11MB、45MB(`perf.txt`);修補前後相同 |
| 資源 F5 | major | HIT | 計劃的 43 秒與 5 秒都出自探針上被殺掉的壞法;實測一個存活壞法:第二輪小探針一般設定那一趟,存活的那一個跑滿綁的 27 支測試花 169 秒,同一趟殺掉的花 65 到 193 秒(看殺掉它的測試排第幾);嚴格變體那一趟是 211 秒與 33 到 156 秒(`r2-probe-summary.txt`) |
| 架構對齊 1 | minor | HIT | `CS-96` 的接收者限定寫法跟同檔 `CS-41` 不同,註解寫「同」 |
| 架構對齊 2 | minor | HIT | 第一、二批八列列舉成員列只列已知限制;計劃沒寫為什麼不一起改 |
| 架構對齊 3 | minor | HIT | 樣本檔尾標題寫審查輪次;檔頭沒有計劃連結 |

## 去向表

32 條:折 32、放行 0;major 9 條全部折。「折法跟席位建議不同」的在最後一欄註明。

| 發現 | 去向 | 落在哪裡 |
|---|---|---|
| 正確性 F1 | 折 | `CS-76` 到 `CS-80` 的排除從「直接當帶捨入模式的 `Math.Round` 引數」改成「寫在 `Math.Round`、`Ceiling`、`Floor`、`Truncate` 引數裡,引數就是它、或是它跟整數常數的二元運算式」;界線照建置結果定。比編排者說的「整個引數子樹」窄:整數變數、括號、負號那幾種看結構講不死,照原則照挑、列已知限制。樣本、型錄、〈開工前硬門〉、預期值表 S2、S4 |
| 正確性 F2 | 折 | `CS-108`、`CS-109` 排除存在性檢查(六種比較);樣本、型錄、預期值表 S2、S4(那一行挑回 `CS-3`);認不出來的寫法(常數在左、括號、樣式比對)列已知限制 |
| 正確性 F3 | 折 | 原則二:430 個子條件機械列舉、每個配樣本行、逐個改壞;新測試 `t_cs_choice_b3_exclusion_arms`、條款 S11;計劃〈排除條件〉 |
| 正確性 F4 | 折 | 型錄已知限制、〈開工前硬門〉補兩種編不過;不排除(引數的型別看不出來) |
| 正確性 F5 | 折 | 三列的前綴排除改成只看 `!`;樣本、預期值表 S2 |
| 正確性 F6 | 折 | 〈既有列優先〉補反方向那一條;〈白話〉的例子改掉、加括號說明;型錄分工段 |
| 邊界 F1 | 折 | `CS-81` 整類不收 `while`、`do`-`while` 的條件;游標其餘寫法不加啟發式、列已知限制並寫明逾時上限與記法;〈實務隱患〉迴圈那一條重寫、〈不做〉。沒照席位建議的「左邊名字沒在別處被讀就不挑」:那是猜 |
| 邊界 F2 | 折 | `IsEnabled` 只讓開引數是 `LogLevel.` 成員的;功能旗標照挑;`IsDebugEnabled` 這類屬性不追加、列已知限制。沒照席位建議的「限定接收者名字像記錄器」:那還是名字 |
| 邊界 F3 | 折 | 同正確性 F3 |
| 邊界 F4 | 折 | 轉型與泛型的方法群組補進結構判斷;頂層敘述列已知限制;守檔筆記那句 WHY 改掉 |
| 邊界 F5 | 折 | 型錄已知限制、〈開工前硬門〉補 switch 運算式分支與 `case` |
| 邊界 F6 | 折 | `global::System.` 補進 `CS-96` 與 `Math` 四個方法的接收者正則;`await`、括號、`is true`、`System.Math.Round` 列已知限制 |
| 整合 1 | 折 | 同邊界 F2;主機環境四個名字加上結構條件(有接收者;前三個另要沒有引數),型錄寫明不分接收者;樣本放功能旗標的命中行 |
| 整合 2 | 折 | 上一批計劃決策 d5(條款 S1 那一句改讀範圍);回指計劃決策 d1(假號由這份的 `CS-9999`、`CS-9998` 取代);兩份的預期值表都沒改 |
| 整合 3 | 折 | 驗證筆記〈材料與跑法〉加舊號對新號對照表 |
| 整合 4 | 折 | 同邊界 F1。沒照席位建議的「讓開 `Read`、`MoveNext`、`TryDequeue` 一族」:那是名字 |
| 整合 5 | 折 | 型錄 `CS-82`、`CS-83` 的「為什麼行為不同」欄各自寫完整的業務問題,引擎備註搬到規則欄;條款 S1 加一條斷言 |
| 整合 6 | 折 | `REVISIT:2027-01-05` 改成不靠名冊(使用者手上的專案逐一跑)、零專案也要記;`REVISIT:2027-02-02` 加第 ④ 件對帳 |
| 回滾 F1 | 折 | 上一批計劃決策 d5;這份 RETIRE-IF 範圍 1 末款 |
| 回滾 F2 | 折 | RETIRE-IF 範圍 1 整段改成沿用上一批的門檻與扣除;刪掉第一輪自立的三款與 `REVISIT:2027-05-25` |
| 回滾 F3 | 折 | 驗證筆記〈撤除判讀〉附掃帳腳本與指令,假資料跑過一次 |
| 回滾 F4 | 折 | 〈回退〉整批重上用 `CS-121` 起的新號 |
| 回滾 F5 | 折 | 〈回退〉單退清單補兩個常數、排除條件釘值、守檔筆記與驗證筆記的列數 |
| 回滾 F6 | 折 | 〈回退〉明寫殺掉的紀錄沿用是接受的限制與理由 |
| 資源 F1 | 折 | 〈開工前硬門〉、型錄已知限制照實寫(含「引擎先挑 `CS-39`」與「比例沒量到」);早期訊號加看 `CS-81` |
| 資源 F2 | 折 | `REVISIT:2027-02-02` ① 的括號照引擎實情改寫 |
| 資源 F3 | 折 | 沒有便宜的修法(元凶是「同一個區塊裡的區域函式」那個條件,拿掉會把事件接線挑回來);寫進〈實務隱患〉殘餘清單、明寫沒有測試守與理由 |
| 資源 F4 | 折 | 同上,寫進殘餘清單 |
| 資源 F5 | 折 | 〈實務隱患〉效能明寫存活壞法的單價只量一次、真實專案沒有數據;`REVISIT:2027-02-02` ① 殺掉與存活分開記 |
| 架構對齊 1 | 折 | `CS-96` 改成跟 `CS-41` 同一種寫法(對整段成員存取下正則、包兩層否定) |
| 架構對齊 2 | 折 | 〈不做〉補一條理由;回頭條件已在上一批計劃,不另排 |
| 架構對齊 3 | 折 | 樣本檔尾標題改成講形狀、檔頭補計劃連結與條款 |

規則改動前後:語料上既有列的命中逐筆不變(5566 個,舊包、修補前、修補後三者相同);第三批的規則層命中 574 變 523(真實專案 192 變 191)。真實專案上引擎挑到的行只差一行(`} while (RepeatForever);` 不再挑 `CS-81`),搶行 11 行不變。逐臂改壞(最終狀態):430 個全部紅(每一個條款 S2 都紅;`arms-result.tsv`)。 第二輪小探針:14 個壞法,一般設定殺掉 11、存活 1(故意放的)、編不過 2(列進已知限制的兩種);嚴格變體相同,其中一個游標壞法第一次記成跑不出結果、單獨重跑是殺掉;標了不該挑的 11 行沒有一行挑到這批的列(`r2-probe-summary.txt`)。
