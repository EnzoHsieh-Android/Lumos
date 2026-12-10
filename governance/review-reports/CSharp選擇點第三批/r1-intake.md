# CSharp選擇點第三批 設計審 首輪前掃 收貨(r1-intake)
preflight-4: ran

四類前掃詳細證據在 `r1-preflight.md`。以下是語意類(第④類)的命中與要交審查席的清單。

## 語意類命中:修改前 → 修改後(已改在計劃真檔)

1. Kotlin `C-17` 描述
   - 前:`條件取反照 Kotlin 型錄 C-17 的做法(只認直接坐在條件位置上的節點,本來就帶 ! 的歸前綴否定那一列)。`
   - 後:`…(認條件位置上的識別字、成員存取、呼叫,本來就帶 ! 的歸前綴否定那一列);C# 這一版另外不收 &&、|| 的運算元(Kotlin 的 C-17 收),因為那一行一定有 CS-7、CS-8。`;〈依據來源〉那列同步改。
   - 證據:`configs/ast-grep/kotlin-choice/rules-choice/uoi.yml` 的 `C-17` 含 `conjunction_expression`、`disjunction_expression`。
2. 已知漏網形狀
   - 前:`大括號本體寫在同一行的 if (flag) { n = n + 1; }、同一行前面還有別的陳述、? : 寫在 if 的條件裡。`
   - 後:改成會漏的真形狀:`if (flag) { n = n + 1; } else {`、`n = n + 1; if (flag)`、`if (flag ? true : false) n = n + 1;`,並註明單獨一行的 `if (flag) { n = n + 1; }` 不漏。
   - 證據:引擎 `_choice_scan` 實跑,`CS-81` 對單行 `if (flag) { n = n + 1; }` 不中,對另外三種中。
3. 條件取反讓開條件漏寫 `do`-`while`
   - 前:只寫 `if`/`while` 與 `? :`。
   - 後:補 `do`-`while` 的最後一行只有 `} while (…);`,或整個陳述沒有。
   - 證據:`uoi.yml` 的 `CS-81` 有 `do_statement` 一支。
4. 預期值表 S1 第 3 列預期欄
   - 前:`不過:列號集合不是連號 45 個`
   - 後:`不過:讀表自檢先報「CS-100 規則在型錄沒有對應的列」(表壞,測試在讀表那一步就紅,連列號集合那條都沒輪到跑)`
   - 證據:卷證 `evidence/mutations.txt` M1a、`t_cs_choice_b3_rows_wellformed` 開頭 `_cse_tables()`。
5. 範圍 3 第二批計劃被取代的條款清單
   - 前:`條款 S1、S2、S5、S7、S8 字面上的「69」與「不得出現 CS-76」由這份取代`
   - 後:`條款 S1、S2、S7、S8 字面上的「69 列」與預期值表「全文沒有 CS-76」、條款 S5「CS-48 起的列類別只有 API、SBR」由這份取代(…S14 的「自檢 69 列」是…歷史紀錄,不取代)`
   - 證據:第二批計劃 S1、S2、S5、S7、S8、S14 各條原文。

同輪另修(非語意類,見 `r1-preflight.md`):硬門「105 個壞法」→ 114、「每列 1 個反例形狀」→ 12 列探針沒反例由樣本補、「既有六支測試」→ 七支、預期值表來源「代裁第 7 項」→〈裁定紀錄〉第 6 項。

## 交審查席的清單(沒改,動到〈裁定紀錄〉、〈不做〉或沒有來源可引)

1. 調研報告(60 項、17 條查詢、「挑 18 組做原型」)不在 repo;型錄列一覽是 19 個寫法組,「18 組」對不上(計劃〈為什麼〉)。要補出處或改數字,需編排者提供原報告。
2. 原型階段 3 筆實跑數字卷證裡沒有輸出:「原型第一階段 2 個存活」(〈開工前硬門〉)、`Contains` 換 `StartsWith`「7 個形狀 4 個編不過」、`++`/`--`「9 個形狀 4 個編不過」(〈不做〉與型錄說明段、守檔筆記 WHY 也引了同樣數字)。
3. 〈不做〉「整個 `.Where(…)` 拿掉(撞既有否決)」:查不到對應舊否決。
4. 驗證筆記有一句 FACT 寫「一般設定全部重跑 105 個壞法」,同樣是把耗時樣本數當壞法數(實際 114);驗證筆記不在這次可改範圍,請編排者改。
5. 第二批計劃的決策 d3 只列 S1、S2、S7、S8,沒列 S5(第三批計劃已改成寫清楚);第二批計劃不在可改範圍,請編排者決定要不要補。
6. `REVISIT:2027-02-08`(上線滿八週)與 2026-12-08 起算八週的 2027-02-02 差六天;上線日未定,留給編排者決定要不要對齊。

預期值表指紋因第 4 項與「代裁第 7 項」修正由 `1eedd77761dd` 變成 `73ed09d394ec`;如已簽核舊指紋需重簽。


---

# r1 收貨與折入(2026-12-08,六席 38 條,blocking 11)

席報告在同目錄 `r1-正確性-sonnet.md`、`r1-邊界-sonnet.md`、`r1-整合-sonnet.md`、`r1-回滾-sonnet.md`、`r1-資源-sonnet.md`、`r1-架構對齊-sonnet.md`(原文沒動)。重現與量測的輸出在 `evidence/r1-fold/`。重現用的工具:ast-grep 0.51.2、工作樹版引擎、.NET SDK 9;語料照計劃〈既有列優先〉的提交重新取(`<工作樹上層>` 以外的臨時目錄,用完已刪)。

## 先查世界

- PRIOR-ART:(第一組,既有處置與 API 換 API)查 Stryker.NET 的基準比對(baseline)文件與相關討論,沒有講「新增壞法種類之後,舊結果怎麼處理」,只有整個重建的選項;沒有現成做法可借,照引擎自己的對帳規則([[Projects/改動選擇點都要有需求守住_計劃]] S24)照實寫。https://stryker-mutator.io/docs/stryker-net/configuration/
- PRIOR-ART:(第二組,回退與撤除條件)同 repo 第二批計劃〈回退〉與 RETIRE-IF 範圍 1 是現成的完整範本,照它補;外部對照 typescript-eslint 撤規則分兩步(先標記、下個大版本才刪),跟「先讀數再照〈回退〉逐項撤、列號不重用」同方向。https://typescript-eslint.io/maintenance/issues/rule-deprecations-and-deletions/
- PRIOR-ART:(第三組,規則認錯的形狀;邊界 F1 事件接線)同類工具都不處理事件的 `+=`:Stryker.NET 的 `AssignmentStatementMutator` 拿得到語意模型,卻只用語法跳過字串字面值,事件訂閱照換;它的壞法清單頁沒提事件;cargo-mutants 的 `+=` 換 `-=` 不看型別。沒有靠名字認事件的先例,所以不擴名單、改看結構。https://github.com/stryker-mutator/stryker-net/blob/master/src/Stryker.Core/Stryker.Core/Mutators/AssignmentStatementMutator.cs ; https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/ ; https://mutants.rs/mutants.html
- PRIOR-ART:(第四組,候選欄沒有測試釘)Stryker.NET 自己的壞法測試逐個釘換出來的文字(`a += b` 換成 `a -= b`),照這個形狀寫 `t_cs_choice_b3_candidates`。https://github.com/stryker-mutator/stryker-net/blob/master/src/Stryker.Core/Stryker.Core.UnitTest/Mutators/AssignmentStatementMutatorTests.cs
- PRIOR-ART:(第五組,資源 6 掃描退化)ast-grep 的關係規則文件沒有講成本;ast-grep 的 PR #1924 與 tree-sitter 的 issue #3714 說明底層語法樹不存父節點、取父節點要從樹根往下找,成本跟深度成正比。所以方向是「父節點只問一次、排在掃子樹之前」,不是換工具。https://ast-grep.github.io/guide/rule-config/relational-rule.html ; https://github.com/ast-grep/ast-grep/pull/1924 ; https://github.com/tree-sitter/tree-sitter/issues/3714
- PRIOR-ART:(第六組,跟前兩批的寫法對齊)決策紀錄的通行做法是只增不改、被取代時另記一筆連回去(Fowler、微軟 Azure 架構指引),所以上一批計劃的 d3 不改字、補 d4;其餘對齊項照同 repo 第二批的寫法。https://martinfowler.com/bliki/ArchitectureDecisionRecord.html ; https://learn.microsoft.com/en-us/azure/well-architected/architect-role/architecture-decision-record

邊界 F1 的方向結論:只看結構(右邊是 lambda、匿名方法、`new` 出來的委派;右邊的名字是同型別宣告的方法或區域函式;左邊是同型別用 `event` 宣告的成員)。真實專案 5 行事件接線修補後 0 行命中,4 行真累加照挑;認不出來的兩種(宣告在別的檔、委派變數相加)照挑並釘在樣本。

資源 6 的方向結論:查到三個各自獨立的原因(掃子樹的檢查排在最前面;`if` 的排除連 `else` 整串都掃;父節點比對直接寫會把父節點原文附在每筆輸出),三處都改掉之後等於「同三種節點各問一次父節點」的下限;改不掉的殘餘是「每個節點問一次父節點」本身。數字在 `evidence/r1-fold/perf.txt`。

## 重現表

HIT 是照席位寫的步驟或等價的機械步驟重現到;MISS 是重現不到。

| 發現 | 嚴重度 | 重現 | 怎麼重現的、跟席位說法的出入 |
|---|---|---|---|
| 正確性 F1 | major | HIT | 四行各用舊包、修補前新包、修補後新包挑一次:舊包挑 `CS-30`、`CS-19`、`CS-20`、`CS-27`,新包挑 `CS-102`、`CS-112`、`CS-113`、`CS-104` |
| 正確性 F2 | major | HIT | 型錄 `CS-97` 的候選改掉,跑 `-k cs_choice_b3`:紅的只有這次新增的 S9 兩條,原本的斷言全綠(`evidence/r1-fold/mutations-r1.txt`) |
| 正確性 F3 | major | HIT | `text.Truncate(10)` 換 `Floor`,.NET 9 建置 CS1061 |
| 正確性 F4 | minor | HIT | `Math.Ceiling(m)`、`Math.Round(avg, 2)` CS0121;switch 陳述 CS0152;字串變數 `-=` CS0019 |
| 正確性 F5 | minor | HIT | 真實專案有一行 `while` 裡的 `currentPosition += 4` 被挑;`foreach` 沒有條件可看,不算游標 |
| 正確性 F6 | minor | HIT | `[JsonSourceGenerationOptions(DefaultIgnoreCondition = …)]` 修補前不中 |
| 邊界 F1 | major | HIT | 修補前語料的真實專案 10 行 `CS-82`、`CS-83` 命中裡 5 行是事件接線 |
| 邊界 F2 | minor | 部分 | `Math.Round(t.TotalMinutes, 模式)`、三個引數的那一種:CS0121,HIT。席位順帶列的 `CS-101`(`.UtcDateTime` 換 `.DateTime`)MISS:兩種設定都編得過 |
| 邊界 F3 | minor | HIT | 嚴格設定 `TryGetValue` 取反 CS8602;一般設定只是警告 |
| 邊界 F4 | minor | HIT | 修補前真實專案 `CS-81` 命中裡 `disposing` 3 行、`IsDevelopment()` 5 行。席位算 6 行環境檢查是把專案自訂的 `IsBuild()` 算進去,那個認不出來 |
| 邊界 F5 | minor | HIT | `msg += other` 照挑、換了 CS0019 |
| 邊界 F6 | minor | HIT | 本體在下一行的四種都不挑;`total += a; x = b * c;` 挑 `CS-82`、對調才挑 `CS-12` |
| 邊界 F7 | minor | HIT | switch 陳述兩個 `case` 換了 CS0152 |
| 邊界 F8 | minor | 部分 | `nameof(TimeSpan.TotalMinutes)`:語法樹工具的規則命中,但引擎層 MISS——既有的乾節點規則略過 `nameof(…)`,三個規則包在這一行都沒有壞法。`JsonIgnoreCondition` 文字那一半 HIT(同正確性 F6) |
| 邊界 F9 | minor | HIT | `#if` 沒啟用的分支三行照挑;`orderby … descending` 沒有列 |
| 整合 1 | minor | HIT | 直接呼叫 `_choice_disposition`:放行過、殺掉過的行換了壞法仍回放行、殺掉;存活換了壞法回沒紀錄;跑不出結果照回跑不出結果 |
| 整合 2 | minor | HIT | `….Where(…).Distinct().ToList().Single()` 舊包 `CS-21`、新包 `CS-104` |
| 整合 3 | minor | HIT | 席位原句 `if (items.Length > 0) while (ok) total -= a;` 會搶;換別的變數名不一定(同一級的類別照行指紋打亂) |
| 整合 4 | minor | HIT | 修補前 `README.en.md` 有「69 in total」 |
| 整合 5 | minor | HIT | 上一批計劃 d3 的原文沒有 S5 |
| 整合 6 | minor | HIT | 自己重算:真實專案 1647 變 1780(修補前)、搶行 11;其餘 28 行在探針與樣本 |
| 回滾 F1 | major | HIT | 修補前〈回退〉沒有任何講放行檔或舊處置的句子 |
| 回滾 F2 | major | HIT | 修補前〈回退〉沒有計劃狀態、簽核、決策翻案、測試檔簽章 |
| 回滾 F3 | major | HIT | 規則包副本退 `CS-84`、整行刪:自檢報「`CS-85`: 樣本沒有這一列的 MISS」(`evidence/r1-fold/rollback-one-row.txt`) |
| 回滾 F4 | major | HIT | 修補前撤除條件沒有指令、沒有上線日、沒有零事件順延;回頭條件 2027-02-08 跟八週差六天 |
| 回滾 F5 | minor | HIT | 測試總檔寫死的 114 與型錄檔頭那一句都在 |
| 資源 1 | major | HIT | 讀 `_choice_push_judge`:回報上限只決定存活的行抽幾行;缺紀錄的行都擋 |
| 資源 2 | minor | HIT | `_choice_merge_shape("dotnet test …")` 回 None;C# 的合批編譯與覆蓋兩欄都是關的 |
| 資源 3 | minor | HIT | 同整合 6 |
| 資源 4 | minor | 不適用 | 宣稱的是「沒有數據」;查卷證確認 `CS-81` 的殺掉數只有探針的 8 個 |
| 資源 5 | minor | HIT | dotnet/eShop 整包掃描 CPU:舊包 0.61 秒、修補前 0.97 秒(修補後 0.81 秒) |
| 資源 6 | major | HIT | 修補前單跑 `CS-81`:1000 節方法鏈 7.0 秒、2000 條 else-if 3.2 秒與 156MB、8000 條 54.6 秒與 2.5GB。席位說「把掃子樹的檢查挪後沒用」:單挪那一處確實不夠,要三處一起改 |
| 資源 7 | major | HIT | 嚴格設定 `GetValueOrDefault()` 換 `.Value` CS8629;跑不出結果在推送閘算沒過 |
| 架構對齊 1 | minor | HIT | 修補前型錄 45 列的出處都寫工作樹名 |
| 架構對齊 2 | minor | HIT | 修補前第三批說明是撤號行之後的一整段、沒有計劃連結,檔頭批次不照時間序 |
| 架構對齊 3 | minor | HIT | 只有這份計劃有〈裁定紀錄〉這個節名 |
| 架構對齊 4 | minor | HIT | 檔頭註解寫「規則寫法同上面各列」,`CS-76` 到 `CS-80` 其實不同 |
| 架構對齊 5 | minor | HIT | `_csc_line_picks` 存在、跟 `_csb_pick` 取的是同一種東西 |

## 去向表

38 條:折 37、接受(附理由)1;major 11 條全部折。

| 發現 | 去向 | 落在哪裡 |
|---|---|---|
| 正確性 F1 | 折 | 計劃〈既有列優先〉照實改寫(語料 0 行、構造得出);樣本加六行、S4 逐行釘;代裁第 10 項補註;REVISIT 門檻算進 API 換 API。沒選「新 API 列自己讓開」 |
| 正確性 F2 | 折 | 新測試 `t_cs_choice_b3_candidates`、條款 S9、預期值表 S9 |
| 正確性 F3 | 折 | `CS-96` 限定接收者;樣本、型錄列文、〈型錄列一覽〉 |
| 正確性 F4 | 折 | 計劃〈開工前硬門〉與型錄已知限制補清單;其中兩種由規則排除 |
| 正確性 F5 | 折 | `CS-82`、`CS-83` 加 `while`、`do`-`while` 游標排除;樣本 |
| 正確性 F6 | 折 | `CS-92`、`CS-93` 只排 `[JsonIgnore]`;樣本兩行命中 |
| 邊界 F1 | 折 | `CS-82`、`CS-83` 事件接線改看結構;樣本;〈實務隱患〉;守檔筆記 WHY |
| 邊界 F2 | 折 | `CS-76` 到 `CS-80` 不收直接當帶捨入模式的 `Math.Round` 引數的;〈開工前硬門〉寫明 `CS-101` 不在此列 |
| 邊界 F3 | 折 | 〈開工前硬門〉、型錄已知限制、驗證筆記改掉「嚴格變體只多 `CS-117`」的說法;規則不排除 |
| 邊界 F4 | 折 | `CS-81` 排除 `disposing` 與四個主機環境方法;自訂旗標寫明認不出來 |
| 邊界 F5 | 折 | 型錄 `CS-82` 規則欄寫明型別前提只擋字面值;已知限制 |
| 邊界 F6 | 折 | 〈既有列優先〉已知漏網分兩個方向補;不改規則 |
| 邊界 F7 | 折 | `CS-118`、`CS-119` 排除兄弟成員同在一個 switch 的標籤與分支樣式(連 switch 運算式一起) |
| 邊界 F8 | 折 | `nameof` 在〈實務隱患〉寫明不受影響與原因;`JsonIgnoreCondition` 同正確性 F6 |
| 邊界 F9 | 折 | 〈實務隱患〉與型錄已知限制各補一句 |
| 整合 1 | 折 | 〈白話〉、〈既有列優先〉「已經處置過的行會怎樣」、〈實務隱患〉守衛面;守檔筆記 PITFALL 那句改掉 |
| 整合 2 | 折 | 同正確性 F1(那一行是六行之一) |
| 整合 3 | 折 | 〈既有列優先〉已知漏網 |
| 整合 4 | 折 | `README.en.md` 改;範圍 4、條款 S5、測試補英文版 |
| 整合 5 | 折 | 上一批計劃補決策 d4(d3 不改字) |
| 整合 6 | 折 | 〈既有列優先〉的表按來源拆;撤除條件補順延與冷門列的下限 |
| 回滾 F1 | 折 | 〈回退〉「消費專案帳上的舊處置」(整批與單列) |
| 回滾 F2 | 折 | 〈回退〉計劃自身、預期值表重簽、測試檔簽章、上一批決策翻案、不能整支還原 |
| 回滾 F3 | 折 | 〈回退〉樣本步驟改成只拿掉列號,附實跑 |
| 回滾 F4 | 折 | 〈為什麼〉RETIRE-IF 範圍 1 重寫;`REVISIT:2027-02-02`、`REVISIT:2027-03-08` 補指令與舊包提交;驗證筆記開〈撤除判讀〉段 |
| 回滾 F5 | 折 | 〈回退〉整批與單列的清單、只退 `CS-81` 的連動 |
| 資源 1 | 折 | 回頭條件拿掉「調每趟上限」,寫明能減少耗時的只有少跑壞法 |
| 資源 2 | 折 | 〈實務隱患〉效能寫明 C# 沒有合併快篩 |
| 資源 3 | 折 | 效能的數字改用真實專案的 7.2%,補推送的基數 |
| 資源 4 | 折 | 〈實務隱患〉照實寫沒有數據,回頭條件併入 `REVISIT:2027-02-02` |
| 資源 5 | 折 | 效能補 CPU 時間 |
| 資源 6 | 折 | `CS-81` 規則改三處;新測試 `t_cs_choice_b3_deep_nesting_scan`、條款 S10;〈實務隱患〉效能;守檔筆記 PITFALL |
| 資源 7 | 折 | 〈實務隱患〉改成「每一筆都擋推送」;`CS-117` 列文;早期訊號 `REVISIT:2027-01-05`;保留的裁定標明是編排者代裁、待使用者複核 |
| 架構對齊 1 | 折 | 型錄 45 列出處改指驗證筆記 |
| 架構對齊 2 | 折 | 型錄第三批說明切三段、移到撤號行之前、帶計劃連結;檔頭批次照時間序 |
| 架構對齊 3 | 折 | 〈裁定紀錄〉併進〈審計修正紀錄〉,14 項代裁與標註原樣保留 |
| 架構對齊 4 | 折 | `api.yml` 檔頭註解照實講寫法不同與原因 |
| 架構對齊 5 | 接受 | 保留 `_csc_line_picks`:`_csb_pick` 一次問一行、還把那一行的全部候選各套一次,整包樣本逐行比要問上千行;理由寫在計劃〈審計修正紀錄〉 |

架構對齊席兩個判不準的(第 3 級讓位而 API 類不讓位;C# 與 Kotlin 同類列的差異)各記一句在計劃〈審計修正紀錄〉。

規則改動前後:語料上既有列的命中逐筆不變(5397 個;dotnet/eShop 547 支檔 3404 個);第三批的命中 410 變 394。探針上重挑只少 2 行(switch 運算式分支樣式),EF 組兩種設定重跑 9 個壞法全殺掉。每一道新排除與新斷言各改壞一次,41 項全紅。
