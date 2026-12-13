# csharp對帳不變量範本 r1 收貨紀錄

preflight-4: ran

## 前掃(派審查席之前,一席 sonnet 拿固定清單掃)

存在類與壞引用直接修真檔,不算 findings:
- 壞引用:「調研〈現況盤點〉」調研沒有這個標題 → 改成〈起因與現況缺口〉。
- 存在命中:範圍 3「沒設時印一行略過說明,比照 LUMOS_ARCH_DOTNET」——既有那支沒有略過說明的輸出。

語意類命中(修真檔,前→後):
1. 測試支數自相矛盾:摘要寫「加一支只在設了環境變數才實跑的測試」,範圍 3、4 列兩支,S1、S2 另綁 `t_cs_recon_triggers`(範圍沒定義),回退寫「兩支新測試」。
   前:摘要「測試總檔加一支只在設了環境變數才實跑的測試」;回退「兩支新測試」
   後:摘要「測試總檔加三支測試:兩題的觸發與證據限制一支;範本形狀一支;另一支只在設了環境變數才實跑」;範圍 1 補 `t_cs_recon_triggers` 那一項;回退「三支新測試」
2. 對既有程式的描述不對:範圍 3 寫「用 .NET 9(DOTNET_ROOT 指到 dotnet@9,同 LUMOS_ARCH_DOTNET 那支)」;實際 `_arch_tpl_cs_dotnet_test` 只用 `shutil.which("dotnet")`、不設 DOTNET_ROOT。實務隱患寫「前一份計劃踩過」在那份計劃找不到。
   前:「用 .NET 9(`DOTNET_ROOT` 指到 dotnet@9,同 `LUMOS_ARCH_DOTNET` 那支)」
   後:「跟 LUMOS_ARCH_DOTNET 那支一樣只用 PATH 上找到的 dotnet,不在測試裡指定版本;跑的人要讓 PATH 上是 .NET 9」;實務隱患改寫成「2026-12-14 模組邊界守衛實跑時遇到」、版本由跑的人的 PATH 決定
動到「核心裁定」節:沒有(兩處都在範圍與實務隱患的執行細節)。

前掃驗過屬實的宣稱(沒改):shape_only 不因行數門檻亮;test_evidence_only 寫側讀側共用 `_disp_test_only_err`、錯誤句含「這題要指到一支測試」;`_stack_norm_line` 先剝字串與註解、比對不分大小寫;只認 .cs 改動行;題數 79、cs=10、SOP cs=9;SKILL.md 692 行、上限 700;觸發字對預期值表 S1 每一列用真函式比對,結果與表相同。

## 收貨核對

- 四席報告已存檔;quote-check 四份引句全數錨定;refcheck 沒有 missing;seat-check 三席標「沒提到快照檔名」(只觀測,引句都錨在快照上,視為有讀)。
- `git reflog -5` 只有編排者自己的計劃提交,席位沒動 repo。
- 編號:正確性席 c1–c6、邊界可執行席 b1–b7、整合同步席 i1–i10(報告裡的 F1–F10)、架構對齊席 a1–a5(報告裡的不對齊 1–5)。

## 重現表

| id | 命令 | 結果 |
|---|---|---|
| c1 | 範本副本把 R01 換回只數條數,`RECON_BUG=swapkind`、`swapside` 跑 `dotnet test --no-build` | HIT:兩種都八條全綠(Passed 8);改成預期分類比對後兩種都只紅 R01 |
| b1 | grep 範本草稿 | HIT:L03 有 `Assert.True(now.Count >= before.Count)`,R01 有 `Assert.All(... Assert.True(...))` |
| i1 | 讀 `t_cs_flow_evidence_triggers` | HIT:「⓪其他 cs 題不帶 test_evidence_only」寫死只扣 `_CS_FLOW_QIDS`,加兩題後會紅 |
| i2 | 夾具專案檔改 `<ImplicitUsings>disable</ImplicitUsings>`,③ 補五個 using 後建置 | HIT 前提成立(舊草稿沒寫 using);折入後 0 error 編過 |
| a4 | 讀 `_arch_tpl_cs_dotnet_test` | HIT:專案檔名寫死、失敗名正則只認英文且取 `_` 前一段;實跑看到失敗行是 `Recon.Tests.LedgerProperties.L04_…` 完整名稱,原樣套用會取到 `Recon.Tests.LedgerProperties.L04` |
| b7 | 用 `_stack_norm_line` 加兩題觸發字比對 `log.Info($"{ledger}");`、`/* Ledger here */ var x = 1;` | HIT:兩行都不亮 |
| i9 | 用同一比對跑 S1 九個觸發字各一例與三個反例 | HIT:舊 S1 缺 `AccountingEntr`、`DoubleEntry` 兩列;補齊後九例各亮對應那題、不亮另一題,三個反例兩題都不亮 |

## 處置

| id | 等級 | 去向 | 怎麼折 |
|---|---|---|---|
| c1 | major | 折 | R01 改用 `ExpectedKind` 算每個鍵的預期類別後整份比對;加 `swapkind`、`swapside` 兩種埋錯 |
| c2 | minor | 折 | 同 b1 |
| c3 | minor | 折 | 〈實務隱患〉改寫成「範本會不會誤紅合法的實作」,列出處理方式 |
| c4 | minor | 折 | 寫進限制:L05 不測雙重沖正與沖正未入帳 |
| c5 | minor | 折 | 同 i2 |
| c6 | minor | 折 | 範圍 5 寫明「四題對應 D 列」的句子仍正確、不改 |
| b1 | major | 折 | 範本去掉 `Assert.True`、`Assert.All`;形狀守衛加擋 `Assert.All`;重跑後預期值表以新範本實跑為準 |
| b2 | minor | 折 | 同 i2 |
| b3 | minor | 折 | 產生器排除 0 元腿與同帳戶多腿;容差搬進 ② 的 `Tolerance` |
| b4 | minor | 折 | 輔助子程序加 `DOTNET_CLI_UI_LANGUAGE=en`;先單獨還原 |
| b5 | minor | 折 | 範圍 3 寫明 `LUMOS_TEST_TIMEOUT=0` |
| b6 | minor | 折 | 〈實務隱患〉加「專案貼範本那次推送會亮兩題」 |
| b7 | minor | 折 | 限制加插值字串與 `/*` 開頭的行不亮;Debit 前邊界的理由改寫 |
| i1 | major | 折 | 範圍 1 加改既有測試那一項;回退同步 |
| i2 | major | 折 | ③ 自帶五個 using;夾具關掉 ImplicitUsings;使用前提寫 net8 以上、C# 10 以上、命名空間一致 |
| i3 | minor | 折 | 使用前提寫框架下限 net8.0 |
| i4 | minor | 折 | 同步清單補表態閘證據表那列、效能檢核目錄 ③ 那列、調研〈起因與現況缺口〉對帳那行 |
| i5 | minor | 折 | 總路線沒有列四個機制,從同步清單拿掉;改指調研〈四個機制〉第 4 項 |
| i6 | minor | 折 | 沖正編號搬進 ② 的 `ReversalId`;③ 只有分類優先序不同時才改一處,寫明 |
| i7 | minor | 折 | 使用前提寫同步介面的轉接範例與速度 |
| i8 | minor | 折 | R01 說明改成「落在預期那一類、容差內不報」;十題第 4、6 題對到 `ExpectedKind`、`Tolerance` |
| i9 | minor | 折 | S1 每個觸發字各一列;`ledger.PostReversal` 改 `svc.PostReversal(id)`;殺傷力改一一對應 |
| i10 | minor | 折 | 同 b1、b5 |
| a1 | minor | 折 | 測試拆三支照前例、加 `_CS_RECON_QIDS`、補讀側條款 S5 |
| a2 | minor | 折 | 還原或編譯失敗一律算紅,跟既有一致,訊息分開寫 |
| a3 | minor | 放行 | 斷言風格跟 T2 同一套,T1 的 `Assert.True` 加訊息是另一套;鄰居本身就不一致,這份不改 T1,計劃寫明 |
| a4 | major | 折 | 參數化 `_arch_tpl_cs_dotnet_test`(專案檔、`--no-build`、額外環境變數),失敗名取最後一段;圍欄用 `_csperf_fences` |
| a5 | minor | 放行 | 夾具留在測試總檔字串裡,沒有另開的檔可掛 `about_code`,家放 csharp規則包;夾具搬成獨立檔時再比照架構範本另開 |

## 先查世界

- PRIOR-ART: R01 判準(c1)——性質測試拿簡化的參考模型當判準、跟受測系統逐項比對,是 model-based 的標準做法;CsCheck 作者把 model-based 列為最划算的一種(https://anthonylloyd.github.io/blog/2024/07/07/cscheck-happy-state);普林斯頓課程講義把它講成「拿較簡單的參考實作當 oracle」(https://www.cs.princeton.edu/courses/archive/fall25/cos326/lec/f25-02-property-based-testing.pdf)。採用:`ExpectedKind` 就是參考模型。不採 `SampleModelBased`:對帳是單次函式,不是有狀態的操作序列。
- PRIOR-ART: 隱式 using(i2)——ImplicitUsings 是專案層 MSBuild 屬性,SDK 依它產生隱藏的全域 using 檔,沒開就沒有(https://learn.microsoft.com/dotnet/core/project-sdk/overview)。採用:範本自帶 using,不依賴專案設定。
- PRIOR-ART: 輸出語言(b4)——CLI 介面語言由 `DOTNET_CLI_UI_LANGUAGE` 決定,.NET 8 起 MSBuild 也跟著它(https://learn.microsoft.com/dotnet/core/compatibility/sdk/8.0/msbuild-language)。採用:子程序設成 en。
- PRIOR-ART: 斷言(b1)——xUnit 的 `Assert.Equal` 失敗時印兩邊值,`Assert.True` 只印 false;本專案 T2 已採這條,沿用,不另查。
- PRIOR-ART: 重用既有輔助(a4)——專案內前例,不查世界。
