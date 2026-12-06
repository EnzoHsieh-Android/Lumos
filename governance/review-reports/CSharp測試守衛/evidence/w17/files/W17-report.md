**結論:18 種情況全部跑完,共 55 個樣本資料夾、84 份 .trx,每一份都能用 `xml.etree` 正常解析;但「沒有 trx」「有 trx 但零筆」「離開碼與 trx 內容對不上」三類都真的出現,讀取程式不能只看 trx 或只看離開碼。**

## 樣本庫

- 根目錄:`/private/tmp/claude-501/s/634972713162/scratchpad/w17/lib/`,共 4.8 MB。
- 總表:`/private/tmp/claude-501/s/634972713162/scratchpad/w17/lib/summary.tsv`,93 列、25 欄,一份 trx 一列,沒有 trx 的情況也佔一列。
- 腳本:`/private/tmp/claude-501/s/634972713162/scratchpad/w17/run.sh`(跑法)與 `/private/tmp/claude-501/s/634972713162/scratchpad/w17/summarize.py`(產總表)。
- 小方案都留著,bin 與 obj 已刪:`/private/tmp/claude-501/s/634972713162/scratchpad/w17/` 底下的 `fx`、`fx-03`、`fx-05`、`fx-06`、`fx-07`、`fx-08`、`fx-10`、`fx-11`、`fx-14`、`fx-18`、`mtp`。
- `fx-03` 已還原;其他複本保留壞法,改了什麼寫在各樣本的 `meta.txt`。
- 環境:dotnet 9.0.117、VSTest 17.12.0、xunit 2.9.3、xunit.runner.visualstudio 2.8.2、macOS arm64。

樣本資料夾清單(每個都有 `console.txt`、`meta.txt`,多數有 `trx/`):

```
01-green-nofilter            02-filter-one-green          03-filter-one-red
03-red-nofilter              04-filter-nomatch            05-prod-compile-error
06-test-compile-error        07-stackoverflow-filter      07-stackoverflow-nofilter
08-hang-kill-term            08-hang-kill-kill            08-hang-kill-rootonly
08-hang-kill-rootonly-kill   08-hang-kill-single-csproj   09-hang-blame-timeout
10-samename-added            10-samename-existing
11-class-dot-method          11-nested-method             11-nested-plus
11-nested-deeper-theory      11-chinese-method            11-displayname-by-method
11-displayname-by-display    11-theory-one-row-red
12-own-logger-trx            12-own-results-dir(trx-user-dir/)   12-own-console-quiet
13-zhTW-green                13-zhTW-red
14-skip-static-alone         14-skip-dynamic-alone        14-skip-static-with-green
14-skip-dynamic-with-green   14-skip-nofilter
15-samesecond-try1 … try8
16-single-csproj             16-single-csproj-filter
17-mtp-vstest-env-only       17-mtp-vstest-env-with-trxpkg   17-mtp-report-trx
17-mtp-report-xunit-trx      17-mtp-report-trx-red        17-mtp-report-trx-nomatch
17-mtp-report-trx-filter-one
18-warmup-run1 / run2 / run3
```

清單外多做的變體:`03-red-nofilter`、`07-stackoverflow-nofilter`、`08` 的另外四種殺法、`10-samename-existing`、`11-nested-plus`、`11-nested-deeper-theory`、`11-displayname-by-display`、`14-skip-nofilter`、`16-single-csproj-filter`、MTP 的紅燈/對不到/篩一支。

## 總表一:離開碼、耗時、trx 內容

以下由 summary.tsv 濃縮。「T2」是 Shop.Tests2 的 trx,「T」是 Shop.Tests 的。檔名前綴一律是 `_enzodebijixingdiannao_2026-12-05_`,表中只寫時分秒。Counters 只列非零欄,其餘都是 0。

| 情況 | 離開碼 | 秒 | trx 數與檔名 | 每份筆數與 outcome | ResultSummary outcome | Counters 非零欄 |
|---|---|---|---|---|---|---|
| 01 全綠 | 0 | 4.62 | 2:`21_33_00.trx`、`21_33_00[1].trx` | T2 13 Passed;T 54 Passed | Completed ×2 | total=executed=passed=13;=54 |
| 02 篩一支綠 | 0 | 1.90 | 2:`…02.trx`、`…02[1].trx` | T2 0 筆;T 1 Passed | Completed ×2 | 全 0;total=executed=passed=1 |
| 03 篩一支紅 | 1 | 4.74 | 2:`…47.trx`、`…47[1].trx` | T2 0 筆;T 1 Failed | Completed;Failed | 全 0;total=1 executed=1 failed=1 |
| 03 紅、不篩 | 1 | 1.98 | 2 | T2 13 Passed;T 53 Passed+1 Failed | Completed;Failed | 13;total=54 executed=54 passed=53 failed=1 |
| 04 篩不到 | **0** | 1.93 | 2:`…04.trx`、`…04[1].trx` | 兩份都 0 筆 | Completed ×2 | 全 0 |
| 05 正式碼編不過 | 1 | 1.74 | **0** | — | — | — |
| 06 測試碼編不過 | **1** | 4.55 | **1**:`21_33_58.trx` | T2 13 Passed(沒壞的那個專案照跑) | Completed | total=executed=passed=13 |
| 07 堆疊溢位、篩一支 | 1 | 6.00 | 2:`21_34_37.trx`、`21_34_39.trx` | T2 0 筆;T **0 筆** | Completed;Failed | 全 0 ×2 |
| 07 堆疊溢位、不篩 | 1 | 3.22 | 2:`…41.trx`、`…41[1].trx` | T2 13 Passed;T **45 Passed**(正常是 54) | Completed;Failed | 13;total=executed=passed=45 |
| 08 卡住、整樹 TERM | 143 | 20.55 | 1:`21_35_04.trx` | 只有 T2 的 0 筆;卡住的 T 沒有 trx | Completed | 全 0 |
| 08 卡住、整樹 KILL | 137 | 20.52 | 1 | 同上 | Completed | 全 0 |
| 08 只殺最上層 TERM | 143 | 20.56 | 1 | 同上 | Completed | 全 0 |
| 08 只殺最上層 KILL | 137 | 20.50 | 1 | 同上 | Completed | 全 0 |
| 08 單一 csproj 卡住、TERM | 143 | 20.48 | **0**(`trx/` 是空資料夾) | — | — | — |
| 09 blame-hang 10 秒 | 1 | 12.22 | 2:`21_36_47.trx`、`21_36_57.trx`,另有 2 份 Sequence xml | T2 0 筆;T 0 筆 | Completed;Failed | 全 0 ×2 |
| 10 同名(自己加) | 0 | 4.73 | 2 | T2 0 筆;T 2 Passed | Completed ×2 | 全 0;total=executed=passed=2 |
| 10 同名(既有) | 0 | 1.84 | 2 | T2 1 Passed;T 2 Passed | Completed ×2 | 1;2 |
| 11 類別.方法 | 0 | 1.83 | 2 | T2 0 筆;T 1 Passed | Completed ×2 | 全 0;1 |
| 11 巢狀(篩方法名) | 0 | 1.90 | 2 | T 1 Passed;T2 1 Passed | Completed ×2 | 1;1 |
| 11 巢狀(篩 `PricingTests+Nested`) | 0 | 1.84 | 2 | T 3 Passed;T2 1 Passed | Completed ×2 | 3;1 |
| 11 巢狀兩層 Theory | 0 | 1.90 | 2 | T2 0 筆;T 2 Passed | Completed ×2 | 全 0;2 |
| 11 中文方法名 | 0 | 1.90 | 2:`21_34_15.trx`、`21_34_16.trx`(沒撞秒) | T2 0 筆;T 1 Passed | Completed ×2 | 全 0;1 |
| 11 DisplayName(篩方法名) | 0 | 1.91 | 2 | T 1 Passed;T2 1 Passed | Completed ×2 | 1;1 |
| 11 DisplayName(篩 `DisplayName~`) | 0 | 2.02 | 2 | T2 0 筆;T 1 Passed | Completed ×2 | 全 0;1 |
| 11 Theory 一筆紅 | 1 | 4.63 | 2 | T2 0 筆;T 3 Passed+1 Failed | Completed;Failed | 全 0;total=4 executed=4 passed=3 failed=1 |
| 12 自帶 `--logger trx` | 0 | 1.93 | 2(沒有重複多出) | 13;54 Passed | Completed ×2 | 13;54 |
| 12 自帶 `--results-directory` | 0 | 2.04 | 2,**全在 `trx-user-dir/`**;`trx/` 沒被建立 | 13;54 Passed | Completed ×2 | 13;54 |
| 12 自帶 `console;verbosity=quiet` | 0 | 1.88 | **0** | — | — | — |
| 13 中文語系綠 | 0 | 2.50 | 2 | 13;54 Passed | Completed ×2 | 13;54 |
| 13 中文語系紅 | 1 | 2.52 | 2:`21_33_51.trx`、`21_33_52.trx` | T2 0 筆;T 1 Failed | Completed;Failed | 全 0;total=1 executed=1 failed=1 |
| 14 靜態跳過單跑 | **0** | 4.93 | 2 | T2 0 筆;T 1 NotExecuted | **Completed** ×2 | 全 0;**只有 total=1** |
| 14 動態跳過單跑 | **0** | 1.96 | 2 | T2 0 筆;T 1 NotExecuted | Completed ×2 | 全 0;只有 total=1 |
| 14 靜態跳過+一支綠 | 0 | 1.89 | 2 | T2 0 筆;T 1 NotExecuted+1 Passed | Completed ×2 | 全 0;total=2 executed=1 passed=1 |
| 14 動態跳過+一支綠 | 0 | 2.12 | 2 | 同上 | Completed ×2 | 同上 |
| 14 不篩 | 0 | 1.84 | 2 | T2 13 Passed;T 54 Passed+2 NotExecuted | Completed ×2 | 13;total=56 executed=54 passed=54 |
| 15 第 1–6、8 次 | 0 | 1.83–2.20 | 2:`HH_mm_ss.trx` 與 `HH_mm_ss[1].trx` | 13;54 Passed | Completed ×2 | 13;54 |
| 15 第 7 次 | 0 | 1.97 | 2:`21_37_38.trx`、`21_37_39.trx` | 13;54 Passed | Completed ×2 | 13;54 |
| 16 單一 csproj | 0 | 1.50 | 1 | 54 Passed | Completed | 54 |
| 16 單一 csproj+篩 | 0 | 1.62 | 1 | 1 Passed | Completed | 1 |
| 17 MTP 只帶兩個環境變數(有無 TrxReport 套件各一次) | 0 | 3.40 / 1.15 | **0** | — | — | — |
| 17 MTP `--report-trx` | 0 | 4.55 | 1:`…13_38_34.411.trx`,另有 `Mtp.Tests_net9.0_arm64.log` | 7 Passed+1 NotExecuted | Completed | total=8 executed=7 passed=7 **notExecuted=1** |
| 17 MTP `--report-xunit-trx` | 0 | 1.17 | 1:`enzo_enzodebijixingdiannao_…13_38_35.522.trx` | 7 Passed+1 NotExecuted | Completed | 同上 |
| 17 MTP 紅 | 1 | 1.21 | 1 | 6 Passed+1 Failed+1 NotExecuted | Failed | total=8 executed=7 passed=6 failed=1 notExecuted=1 |
| 17 MTP 篩不到 | **1** | 1.15 | 1 | 0 筆 | **Failed** | 全 0 |
| 17 MTP 篩一支 | 0 | 1.17 | 1 | 1 Passed | Completed | 1 |
| 18 暖身第 1 / 2 / 3 次 | 0 | **4.59 / 1.87 / 1.89** | 各 2 | 13;54 Passed | Completed ×2 | 13;54 |

## 總表二:RunInfos、名字欄位、主控台摘要行(逐字)

| 情況 | RunInfos 原文(前 300 字) | UnitTest name | TestMethod className / name | 主控台摘要行 |
|---|---|---|---|---|
| 01 全綠 | 無 | `Shop.Tests2.ReportTests.Templates_Verbatim_Strings` | `Shop.Tests2.ReportTests` / `Templates_Verbatim_Strings` | `Passed!  - Failed:     0, Passed:    13, Skipped:     0, Total:    13, Duration: 20 ms - Shop.Tests2.dll (net9.0)` 與 Shop.Tests 的同形一行 |
| 02、04、10、11 的零筆那份 | `[Warning] No test matches the given testcase filter `FullyQualifiedName~Tag_Trims` in /private/…/Shop.Tests2.dll` | (無) | (無) | 零筆的專案**不印摘要行** |
| 03 紅 | `[Error] [xUnit.net 00:00:00.10]     Shop.Tests.LabelsTests.Tag_Trims [FAIL]` | `Shop.Tests.LabelsTests.Tag_Trims` | `Shop.Tests.LabelsTests` / `Tag_Trims` | `Failed!  - Failed:     1, Passed:     0, Skipped:     0, Total:     1, Duration: 4 ms - Shop.Tests.dll (net9.0)` |
| 05 編不過 | (沒有 trx) | — | — | 無摘要行;最後一行 error:`…/fx-05/src/Shop/Labels.cs(29,96): error CS1525: Invalid expression term ';' […/Shop.csproj]` |
| 07 堆疊溢位 | `[Error] The active test run was aborted. Reason: Test host process crashed : Stack overflow.\n   at System.String.Concat(System.String, System.String)\n   at Shop.Labels.Tag(System.String)\n …`(RunInfo 文字共 8269 字) | 篩一支:無;不篩:只有跑完的 45 支 | — | `Test Run Aborted.` |
| 09 blame-hang | T:`[Error] The active test run was aborted. Reason: Test host process crashed || [Warning] Data collector 'Blame' message: The specified inactivity time of 10 seconds has elapsed. Collecting hang dumps from testhost and its child processes.`;T2 多一條 `[Warning] Data collector 'Blame' message: All tests finished running, Sequence file will not be generated.` | (無) | (無) | `Test Run Aborted.` |
| 10 同名 | 無 | `Shop.Tests.DupBetaTests.Same_Method_Name` | `Shop.Tests.DupBetaTests` / `Same_Method_Name` | `Passed!  - Failed:     0, Passed:     2, …` |
| 11 巢狀 | 無 | `Shop.Tests.PricingTests+Nested.Subtotal_Of_Single_Line` | `Shop.Tests.PricingTests+Nested` / `Subtotal_Of_Single_Line` | `Passed! … Total:     1 …` ×2 |
| 11 巢狀兩層 Theory | 無 | `Shop.Tests.PricingTests+Nested+Deeper.Subtotal_Multiplies(q: 1, p: 1, expected: 1)` | `Shop.Tests.PricingTests+Nested+Deeper` / `Subtotal_Multiplies` | `Passed! … Total:     2 …` |
| 11 中文 | 無 | `Shop.Tests.PricingTests.折扣門檻_剛好一百元_打九折` | `Shop.Tests.PricingTests` / `折扣門檻_剛好一百元_打九折` | `Passed! … Total:     1 …` |
| 11 DisplayName | 無 | **`自訂顯示名稱: 小計加總`** | `Shop.Tests.PricingTests` / `Subtotal_Sums_Lines` | `Passed! … Total:     1 …` |
| 11 Theory 一筆紅 | `[Error] [xUnit.net 00:00:00.10]     Shop.Tests.PricingTests.DiscountRate_Threshold(subtotal: 100, expected: 0.1) [FAIL]` | `Shop.Tests.PricingTests.DiscountRate_Threshold(subtotal: 100, expected: 0.1)` | `Shop.Tests.PricingTests` / `DiscountRate_Threshold` | `Failed!  - Failed:     1, Passed:     3, Skipped:     0, Total:     4, Duration: 12 ms - Shop.Tests.dll (net9.0)` |
| 13 中文語系紅 | 零筆那份:`[Warning] 沒有任何測試符合 /private/…/Shop.Tests2.dll 中的指定 testcase 篩選 `FullyQualifiedName~Tag_Trims``;紅的那份同 03(英文) | `Shop.Tests.LabelsTests.Tag_Trims` | 同 03 | `失敗!  - 失敗:     1，通過:     0，略過:     0，總計:     1，持續時間: 3 ms - Shop.Tests.dll (net9.0)`(全形逗號) |
| 13 中文語系綠 | 無 | 同 01 | 同 01 | `已通過! - 失敗:     0，通過:    13，略過:     0，總計:    13，持續時間: 22 ms - Shop.Tests2.dll (net9.0)` |
| 14 跳過 | `[Warning] [xUnit.net 00:00:00.09]     Shop.Tests.SkipTests.Static_Skipped [SKIP]` | `Shop.Tests.SkipTests.Static_Skipped` | `Shop.Tests.SkipTests` / `Static_Skipped` | 單跑:`Skipped! - Failed:     0, Passed:     0, Skipped:     1, Total:     1, Duration: 1 ms - Shop.Tests.dll (net9.0)`;配綠:`Passed!  - … Passed:     1, Skipped:     1, Total:     2 …` |
| 17 MTP `--report-trx` | 綠:無;紅:`[Error] Exit code indicates failure: '2'. Please refer to https://aka.ms/testingplatform/exitcodes for more information.`;篩不到:同句但 `'8'` | `Mtp.Tests.MtpTests.Static_Skipped` | `Mtp.Tests.MtpTests` / **`Mtp.Tests.MtpTests.Static_Skipped`**(name 是全名) | `Passed! - Failed: 0, Passed: 7, Skipped: 1, Total: 8, Duration: 122ms`(沒有補空白、沒有 dll 名) |
| 17 MTP `--report-xunit-trx` | 無 | `Mtp.Tests.MtpTests.Static_Skipped` | `Mtp.Tests.MtpTests` / `Static_Skipped` | 同上形 |

VSTest 樣本的 `adapterTypeName` 都是 `executor://xunit/VsTestRunner2/netcoreapp`。

## 寫讀取程式的人要注意的事

**沒有 trx 的情況**
- 正式碼編不過(05):離開碼 1、零份 trx,連 `trx/` 資料夾都不會出現。
- 單一專案卡住被外面殺掉(08 單一 csproj):零份 trx。
- 指令自帶任何 `--logger`(12 console quiet):`VSTestLogger=trx` 整個失效,離開碼 0 卻沒有 trx。
- 指令自帶 `--results-directory`(12):環境變數被蓋過,trx 寫到使用者指定的地方,原本那個資料夾不會建立。
- xunit v3 + MTP(17):兩個 VSTest 環境變數完全無效,離開碼 0、零份 trx。

**有 trx 但零筆**
- 篩選對不到(04):離開碼 **0**、兩份 trx 都 0 筆、`ResultSummary outcome="Completed"`,唯一線索是 RunInfos 的 `[Warning] No test matches…`。這句會跟著語系變成中文,不要比對字串。
- 對方案下篩選時,沒對到的那個專案每次都多出一份 0 筆的 trx。「兩份裡有一份零筆」是正常,「全部零筆」才是沒對到。
- 測試主機當掉(07 篩一支、09):當掉的專案 trx 0 筆、Counters 全 0,只有 `outcome="Failed"` 與一條 `[Error]` 的 RunInfo。當掉的那支測試**不會出現在 UnitTestResult 裡**。

**離開碼與 trx 內容對不上**
- 測試碼編不過(06):離開碼 1,但留下一份「13 筆全過、Completed」的 trx,來自沒壞的另一個專案。只看 trx 會誤判全綠。
- 堆疊溢位不篩(07):離開碼 1,當掉專案的 trx 是「45 筆全 Passed、failed=0」,只有 `outcome="Failed"` 透露出事,正常應該有 54 筆。要看 ResultSummary 的 outcome,不能只數 Failed。
- 被外面殺掉(08 方案):離開碼 143 或 137,資料夾裡卻有一份看起來正常的 0 筆 Completed trx,是另一個專案先跑完留下的;卡住的專案什麼都沒寫。
- 全部被跳過(14 單跑):離開碼 0、Completed,但沒有任何一支真的執行。

**XML 完整性**
- 84 份全部解析成功,沒有遇到截斷或壞掉的 XML;被殺的專案是「完全沒寫」而不是「寫一半」。
- 堆疊溢位的 trx 有 1.2 MB(其他是 2–75 KB)。RunInfo 文字只有 8269 字,大小主要在別處;我看到檔頭的 `<Output><StdOut>` 也印了堆疊,但沒有量它佔多少。

**跳過**
- outcome 值是 `NotExecuted`,`[Fact(Skip)]` 與 `[SkippableFact]` 兩種長得一樣;理由在 `Output/ErrorInfo/Message`。
- VSTest 的 Counters 裡 **`notExecuted` 是 0**,只有 `total` 比 `executed` 多。MTP 兩種 trx 則是 `notExecuted=1`。要算跳過數請數 UnitTestResult,不要信 Counters。

**名字欄位**
- 一般:`UnitTest@name` 是「命名空間.類別.方法」,`TestMethod@className` 是類別全名,`TestMethod@name` 是純方法名。
- Theory:`UnitTest@name` 與 `UnitTestResult@testName` 帶參數(`…(subtotal: 100, expected: 0.1)`),每筆資料一個 UnitTest;`TestMethod@name` 仍是純方法名,多筆共用。
- DisplayName:`UnitTest@name` 與 `testName` 變成顯示名稱本身(`自訂顯示名稱: 小計加總`),不含類別。要對回方法只能用 `TestMethod@className` 加 `@name`。
- 巢狀類別:`className` 用 `+`。篩選字串可以直接寫 `PricingTests+Nested`,它會連 `Nested+Deeper` 一起對到。
- 只用方法名篩會跨類別、跨專案全中(10、11):`Handles_Empty_Input` 一次對到三支,分在兩份 trx。
- 中文方法名在檔內是原樣 UTF-8,檔頭有 BOM。

**檔名**
- 格式是 `_<主機名>_yyyy-MM-dd_HH_mm_ss.trx`;兩個專案同秒收尾時第二份加 `[1]`。
- 同秒非常常見:全綠不篩的 15 次(01、12 兩次、13、15 八次、18 三次)有 14 次撞秒。case 15 第 1 次就出現,第 7 次才沒出現(`21_37_38.trx` 與 `21_37_39.trx`)。
- **哪個專案拿到 `[1]` 不固定**:02 是 Shop.Tests 拿到,11 巢狀是 Shop.Tests2 拿到。要靠檔內的 `storage` 或 `codeBase` 認專案。
- blame-hang(09)會在 trx 資料夾多出兩個子資料夾,各放一份內容相同的 `Sequence_<id>.xml`;卡住的那支記成 `Completed="False"`。沒有產生傾印檔。

**MTP 與 VSTest 的 trx 差異(17)**
- `--report-trx` 要另外加套件 Microsoft.Testing.Extensions.TrxReport(我用 1.5.3 配 MTP 1.5.3);xunit v3 1.1.0 只內建自己的 `--report-xunit-trx`。參數要放在 `dotnet test -- ` 之後,配 `--results-directory`。
- 檔名帶毫秒且是 **UTC**(`…13_38_34.411.trx`,本機時間是 21:38);`--report-xunit-trx` 的檔名前面多使用者名稱。資料夾裡另有一份 `.log`。
- `--report-trx` 的 `TestMethod@name` 是**全名**(含類別,Theory 還含參數,DisplayName 則是顯示名稱),跟 VSTest 的純方法名不同;`--report-xunit-trx` 是純方法名。
- 兩者的 `adapterTypeName` 是 `executor://<guid>/…`,可用來分辨來源。
- 篩不到時 MTP 是離開碼 1、`outcome="Failed"`、RunInfo 寫 `Exit code indicates failure: '8'`,跟 VSTest 的「離開碼 0、Completed」相反。
- 零筆時 MTP 仍寫出空的 `<Results />`、`<TestDefinitions />`;VSTest 零筆時這些節點整個不存在。

**暖身成本**
- 全新 clone 第一次(含還原與建置)4.59 秒,第二、三次 1.87、1.89 秒;NuGet 套件當時已在本機快取。

## 清程序與傾印檔紀錄

- 沒用過 pkill 或 killall。case 8 五次都是腳本先用 `pgrep -P` 逐層列出再對明確編號 kill,編號與程序樹記在各自的 `meta.txt`。
- 每次到點時的程序樹都是 5 支:`dotnet test`、兩支 MSBuild 節點、`vstest.console`、testhost。
- 殺掉 3 秒後五次都沒有殘留,包括「只對最上層 `kill -KILL`」那次——子孫自己收掉了,沒有需要補殺的。
- 全部跑完後再查一次,沒有 testhost 或跟工作目錄有關的 dotnet 程序。
- case 7 跑前 `ulimit -c 0`;跑前跑後 `/cores` 都是空的,工作目錄與樣本資料夾也沒有傾印檔。
- case 7 讓 macOS 自動產生兩份當機文字報告,**我沒有刪**(它們在家目錄,不在指定的暫存區):
  - `/Users/enzo/Library/Logs/DiagnosticReports/dotnet-2026-12-05-213441.ips`(71,717 位元組)
  - `/Users/enzo/Library/Logs/DiagnosticReports/dotnet-2026-12-05-213443.ips`(85,022 位元組)
- 刪除只做了兩件,都用字面絕對路徑:11 個小方案的 bin 與 obj,以及我自己放在 w17 的兩個比對用暫存檔。

## 沒做到或拿不準的

- **XML 壞掉的樣本沒有生出來**:試過的殺法都是「整份沒寫」,沒遇到寫到一半的 trx;不代表別的時機不會發生。
- case 8 都是先建置好才開跑,20 秒落在測試執行期;沒測「建置途中被殺」。
- case 8「只殺最上層沒有殘留」各只跑一次,而且等了 3 秒才檢查,不保證每次都乾淨。
- case 9 沒被外面殺,12.22 秒自己結束。
- case 18 沒測 NuGet 快取全空的冷啟動。
- MTP 只測了 xunit.v3 1.1.0(`1.*` 解析到的版本)配 MTP 1.5.3。微軟文件說 MTP 2.3 起預設檔名改成 `{asm}_{tfm}_{arch}.trx`、當掉時會保留已收到的結果,這兩點**沒實測**。MTP 下也沒做當掉與卡住的情況。
- 文件來源:`--report-trx` 與所需套件出自 https://learn.microsoft.com/en-us/dotnet/core/testing/microsoft-testing-platform-test-reports ;`--report-xunit-trx` 與「參數放在 `--` 之後」出自 https://xunit.net/docs/getting-started/v3/microsoft-testing-platform 。兩頁都開了原頁,但內容是經摘要工具轉述的,沒有逐字核對原文。
- 總表二的「代表一筆」是腳本機械挑的(優先第一筆非 Passed,否則第一筆),不是人工挑最有代表性的。

## 編排者抽驗補記(不是子代理寫的)

- **份數更正**:報告開頭寫「84 份 .trx」,我用程式重數是 **88 份**(總表 93 列 = 88 份 trx + 5 個沒有 trx 的情況),88 份全部解析成功。總表本身是對的,錯的只有那句話。
- **親手用程式重讀的樣本**(筆數、outcome、Counters、名字欄位都跟報告一致):04 篩不到、06 測試碼編不過、07 堆疊溢位不篩(45 筆全過但 outcome=Failed)、08 整樹 TERM、11 DisplayName、11 Theory 一筆紅、12 自帶 results-directory、14 靜態跳過單跑、17 MTP report-trx(TestMethod name 是全名)。
- **親手重跑的兩種**(輸出在 `spot/`):
  - 指令自帶 `--logger "console;verbosity=quiet"` 加兩個環境變數:結束碼 0、有 Passed 摘要行、**零份 trx** ——跟報告一致。
  - 篩選對不到:結束碼 0、兩份零筆 trx、檔名同秒帶 `[1]` ——跟報告一致。
- **用詞要收窄的一句**:報告寫「指令自帶任何 --logger,VSTestLogger 整個失效」。實測只驗了兩種:自帶 console logger 時沒有 trx;自帶 `--logger trx` 時照樣有 trx(是指令自己那個 logger 寫的)。其他 logger(例如 html、junit)沒測。
- 沒抽驗的:case 8 的程序樹與殘留、case 9、case 15 的八次、case 18 的秒數、MTP 其餘五種、兩份 macOS 當機報告。
