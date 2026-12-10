**結論三行**
- **實際是 28 列、32 個候選,不是 29 列**:W21 的 13 列(CS-48~60)加 W24 的 15 列(CS-61~75),沒有 CS-76。28 列都經合併後的引擎列出並實際套用,自檢 0 問題,每個候選至少被一支測試殺掉一次。
- **一般寫法上 0 個編不過(候選 0/32、列 0/28)**。但有四類特殊寫法會編不過:兩類我已收窄規則(CS-55、CS-60),兩類沒修、只記進型錄。
- **引擎本體不用改,但測試總檔有兩處寫死「47 列」要改成 75**(合入後這兩條必紅)。同一行跟第一批搶位置時引擎固定挑最左邊,所以有些新列在某些寫法上挑不到、有些舊列被擠掉,清單在下面。

以下檔名都在 `/private/tmp/claude-501/s/634972713162/scratchpad/w40/out/`。

## 逐列結果

- **(a)** 每列都過:整包自檢「選擇點表 75 列、乾節點 3 列、問題 0 個」(`a-selfcheck-final.txt`)。拿舊規則配新樣本會報 2 個問題,證明自檢不是空轉(`a-selfcheck-oldrules-newsamples.txt`)。
- **(b)(c)** 的逐筆證據是 `summary.tsv`(77 筆壞法事件,其中 4 筆 res2 的行號沒對上、表裡是問號),原始輸出是 `c-<探針>-*.stdout`。「探針」是我自造的最小 C# 專案。
- **(d)** 的證據是 `d-demo-points.txt`(引擎實際挑誰)、`d-demo-allhits.txt`(所有命中)、`d-scanall-pairs.txt`(同行成對統計)。

| 列 | 內容 | 候選數 | (b) 套用與編譯 | (c) 殺得掉嗎 | (d) 跟第一批同行 | 探針 |
|---|---|---|---|---|---|---|
| CS-48 | 拿掉鏈尾的 `ThenInclude` | 1 | 2 行都編得過 | 殺掉 2/2 | 同行對 CS-15 時新列贏 | biz |
| CS-49 | `DeleteBehavior.Restrict`→`Cascade` | 1 | 編得過 | 殺掉 | 對 CS-15 新列贏 | biz |
| CS-50 | `FirstOrDefaultAsync`→`FirstAsync` 或 `SingleOrDefaultAsync` | 2 | 一般編得過;可空警告當錯誤時 `FirstAsync` 編不過(CS8619) | 兩個候選都被殺 | **前面有 `OrderBy` 時挑 CS-27,CS-50 挑不到** | biz、biz2、cf |
| CS-51 | `SingleAsync`→`SingleOrDefaultAsync` 或 `FirstAsync` | 2 | 一般編得過;可空當錯誤時 `SingleOrDefaultAsync` 編不過(CS8602) | 兩個都被殺 | 單獨成行沒衝突 | biz、cf |
| CS-52 | 拿掉鏈式的 `EnsureSuccessStatusCode()` | 1 | 一般編得過;**回傳 void 的運算式本體方法或 lambda 編不過(CS0201,2 行)** | 殺掉 | `(await …).EnsureSuccessStatusCode();` 整句只中 CS-15,CS-52 不中 | res、res3 |
| CS-53 | 刪掉區塊裡唯一一句的 `EnsureSuccessStatusCode();` | 1 | 編得過 | 殺掉 3/3 | 不是唯一一句時歸 CS-15,不重複 | res |
| CS-54 | 刪掉唯一一句的 `DisableForUnsafeHttpMethods();` | 1 | 編得過 | 殺掉 2/2 | 同上 | res |
| CS-55 | 拿掉 `AddStandardResilienceHandler()` | 1 | 一般編得過;後面接 `.Configure` 編不過(CS1929,**已收窄**);void 運算式本體編不過(CS0201,沒修) | 原測試存活 2 行(測試太弱),補測試後殺掉 | 對 CS-15 新列贏 | res、res2、res3 |
| CS-56 | `MaxRetryAttempts` 改成 1 | 1 | 編得過 | 殺掉 3/3 | 對 CS-15 新列贏 | res、res2 |
| CS-57 | 拿掉 `RequireAuthorization()` | 1 | 編得過 | 殺掉 2/2 | **同行 lambda 裡有 `.First()` 時挑 CS-19,CS-57 挑不到** | auth |
| CS-58 | `[Authorize(…)]` 刪掉引數 | 1 | 編得過 | 殺掉 2/2 | 屬性跟方法同一行時 CS-58 在左、贏過 CS-19 | auth |
| CS-59 | `decimal.Round` 拿掉捨入模式 | 1 | 編得過 | 殺掉 3/3 | `AwayFromZero` 歸 CS-44、`ToZero` 歸 CS-59,不重複 | biz |
| CS-60 | `CurrentCulture`→`InvariantCulture` | 1 | 一般編得過;指派左邊編不過(CS0200,**已收窄**) | 殺掉 | **同行左邊有 `ToUpper()` 時挑 CS-36,CS-60 挑不到** | biz、cf |
| CS-61 | `RequiresNew`→`Required` | 1 | 一般編得過;switch 運算式分支編不過(CS8510,沒修) | 殺掉 | 同行左邊有 `Any(` 時挑 CS-23 | biz、cf |
| CS-62 | `Required`→`RequiresNew` | 1 | 同 CS-61 | 巢狀那行殺掉;最外層那行存活(等價) | 同 CS-61 | biz、cf |
| CS-63 | `Suppress`→`Required` | 1 | 編得過 | 殺掉 | 對 CS-15 新列贏;同行左邊有 `Skip(` 時挑 CS-25 | biz |
| CS-64 | 拿掉 `Include` | 1 | 編得過 | 殺掉 3/3 | **`Include(…).First(…)` 挑 CS-64,舊的 CS-19 被擠掉** | biz |
| CS-65 | 拿掉 `IgnoreQueryFilters()` | 1 | 編得過 | 殺掉 | 它在 `OrderBy` 左邊時挑 CS-65,在右邊時挑 CS-27 | biz |
| CS-66 | `Cascade`→`Restrict` | 1 | 編得過 | 殺掉 | 對 CS-15 新列贏 | biz |
| CS-67 | `FirstAsync`→`FirstOrDefaultAsync` 或 `SingleAsync` | 2 | 一般編得過;可空當錯誤時 `FirstOrDefaultAsync` 編不過(CS8619,2 行) | 兩個候選都被殺過;另有 3 行存活(見下) | 單獨成行沒衝突 | biz、cf |
| CS-68 | `SingleOrDefaultAsync`→`SingleAsync` 或 `FirstOrDefaultAsync` | 2 | 一般編得過;可空當錯誤時 `SingleAsync` 編不過(CS8619) | 兩個都被殺 | 單獨成行沒衝突 | biz、biz2、cf |
| CS-69 | 拿掉 `IsUnique()` | 1 | 編得過 | 殺掉 | 對 CS-15 新列贏 | biz |
| CS-70 | 拿掉 `IsConcurrencyToken()` | 1 | 編得過 | 殺掉 | 對 CS-15 新列贏 | biz |
| CS-71 | 拿掉 `IsRowVersion()` | 1 | 編得過 | 殺掉(只在 SQLite,用預設值加觸發器模擬) | 對 CS-15 新列贏 | biz |
| CS-72 | 刪掉 `…OriginalValue = …;` 整句 | 1 | 編得過 | 殺掉 | **同行右邊有 `.First()` 時挑 CS-19,CS-72 挑不到**;對同級的 CS-15、CS-17 是洗牌,這次挑到 CS-72 | biz |
| CS-73 | `Math.Round` 拿掉捨入模式 | 1 | 編得過 | 殺掉 3/3 | 同 CS-59 | biz |
| CS-74 | `InvariantCulture`→`CurrentCulture` | 1 | 編得過 | 殺掉 2/2 | 同行左邊有 `ToLowerInvariant()` 時挑 CS-37 | biz |
| CS-75 | `ToZero` 等→`AwayFromZero`(兩個引數的 Round) | 1 | 編得過 | 殺掉 3/3 | 同行兩個 Round 誰在左誰贏(CS-75 或 CS-44) | biz |

## 編不過的比例與建議

- **一般寫法**:以候選計 0/32,以列計 0/28。
- **可空警告當錯誤的專案(cf 探針)**:10 行裡 8 行編不過。其中 5 行是 CS-50、51、67、68 四列的「改成會回空值或不回空值」那個候選,另 3 行是下面的指派左邊與 switch 分支。
- **建議**:
  - 四列雙候選留在清單,型錄已註明這個情況。真正的解法是引擎在 C# 編不過時自動換另一個候選(現在只有 Android 會換)。
  - CS-60 指派左邊、CS-55 後接 `.Configure`:已在規則裡排除,重跑確認不再命中。
  - CS-61、62 在 switch 運算式分支(CS8510):沒修,第一批的列舉列是同一族,建議一起處理。
  - CS-52、55 在回傳 void 的運算式本體(CS0201,共 3 行):沒修,只寫進型錄說明;要排除得在規則裡多加一層「不在運算式本體正下方」。

## 殺不掉清單

- **等價(3 行)**:
  - `Tx.cs:68`,CS-62:最外層沒有外部交易,`Required` 跟 `RequiresNew` 一樣。
  - `Query.cs:26`、`Query.cs:68`,CS-67→`SingleAsync`:用主鍵查,只會有一筆。
- **測試太弱,補了就殺掉(3 行)**:
  - `Query.cs:14`,CS-67→`FirstOrDefaultAsync`:補 `Q67s_PrintMissingOrderThrows`(查無此單要丟找不到),證據 `c-biz-3-supp.stdout`。
  - `Rs.cs:92`、`Rs.cs:99`,CS-55:補 `R55_OrderGetIsRetried`、`R55_RefundGetIsRetried`(對方回 503 一次再成功),證據 `c-res2-1.stdout`。

## 跟第一批的衝突

- **同一個語法節點被新舊兩列同時命中:0 對**;新列彼此也是 0 對(掃 22 支檔、791 筆命中)。
- **引擎的挑法**:一行只挑一個。先比等級,同級不同類洗牌,**同類別內固定挑最左邊**。W21 報告寫「同屬 API 級會洗牌」是錯的。
- **新列挑不到的寫法**(示範行在 `/private/tmp/claude-501/s/634972713162/scratchpad/w40/work/demo/src/Demo/Demo.cs`):
  - `db.Orders.OrderBy(o => o.Seq).FirstOrDefaultAsync(…)` → 挑 CS-27,CS-50 挑不到。
  - `app.MapGet("/first", () => Store.Orders.First()).RequireAuthorization();` → 挑 CS-19,CS-57 挑不到。
  - `name.ToUpper() + amount.ToString("N2", CultureInfo.CurrentCulture)` → 挑 CS-36,CS-60 挑不到。
  - `…OriginalValue = versions.First();` → 挑 CS-19,CS-72 挑不到。
  - `(await http.SendAsync(req)).EnsureSuccessStatusCode();` → 只中 CS-15,CS-52 不中。
- **舊列被擠掉的寫法**:
  - `db.Orders.Include(o => o.Lines).First(…)` → 挑 CS-64,CS-19 被擠掉。
  - 新的 API 級列跟 CS-15(刪整句)同行時一律新列贏;CS-49、55、66、69、70、71 都有示範。
- 這些都是「那一行換別的壞法」,不是整列永遠挑不到:每列在 demo 或主要探針裡都至少有一個真命中。

## 要引擎配合

- **測試總檔兩處寫死 47 列,要改成 75**:`t_cs_choice_lang_table`(「47 列選擇點全是 CS- 開頭」)與 `t_cs_choice_catalog_isolated`(「沒改壞的副本讀得出來(47 列)」)。我照規定沒動 `scripts/`。
- **沒有任何一列需要改引擎本體**。
- W39 已知毛病對這批的影響:
  - C# 編不過不換候選:直接影響四列雙候選。
  - 訊息重複「壞法編不過:壞法編不過」:有重現。
  - 被跳過的測試那條(M1):沒特別測。

## 可合入差異

- 路徑:`/private/tmp/claude-501/s/634972713162/scratchpad/w40/w40-catalog-29rows.diff`
- 13 檔(12 支新檔:6 支規則、6 支樣本;1 支修改:`skills/csharp-idioms/checks-catalog.md`),增 913 行、刪 1 行。
- 試套:把 wt40 還原到只剩 `scripts/` 兩支後,`git apply --check` 過、實際套用過、套回後跟備份逐檔相同(`e-apply-check.txt`)。
- 相對 W21、W24 原稿我多做的:CS-55 與 CS-60 各收窄一條、樣本各加一行不該命中的例子、型錄把「草稿,還沒對引擎實跑」改成已實跑,並加一段說明同行先後與新發現的編不過形狀。

## 測試子集(最終版,`tests-final-k-*.txt`)

| 關鍵字 | 過 | 紅 | 紅的是誰 |
|---|---|---|---|
| `cs_choice` | 570 | 2 | 上面寫死 47 列的兩條 |
| `catalog` | 464 | 1 | `t_cs_choice_catalog_isolated`(同一條) |
| `rulepack` | 525 | 0 | — |
| `choice_tables` | 21 | 0 | — |

沒跑不帶 `-k` 的全套。

## 抽驗了什麼、沒做什麼

- **抽驗**:28 列全數經引擎列出並套用;每個候選至少殺一次;雙候選四列兩邊都驗;收窄後重跑確認原本的命中還在(`Rs.cs:92` 的 CS-55、`Money.cs:32` 的 CS-60 都照樣被殺)。
- **沒做**:
  - CS-71 沒在 SQL Server 上跑,只有 SQLite 模擬。
  - 沒跑 MTP 或平行分片的測試形狀。
  - edge 探針(少見寫法)只看引擎挑法、沒編譯:自家同名的 `repo.FirstAsync` 會被 CS-67 命中、`case DeleteBehavior.Cascade:` 換值後可能變重複標籤,這兩個都沒經引擎編譯驗證。
  - `[Authorize(AuthenticationSchemes=…)]` 沒測。
  - 沒上網查資料。
  - 沒 commit、沒推送。

## 留下的東西

- 工作樹:`/private/tmp/claude-501/s/634972713162/scratchpad/w40/wt40`(掛在 lumos-main 底下,基底 61102ad7b;`scripts/` 兩支跟 w39/wt 同雜湊,沒再改)。只多開了這一份。
- 目錄:`/private/tmp/claude-501/s/634972713162/scratchpad/w40/` 共約 1.6GB,含 `out/`(證據)、`work/`(探針專案與工具)、`tmp/`(已清空,只剩一個小檔)。
- 已刪:自己的四個測試現場(`gctl-run-npbv6esd`、`gctl-run-d80nphmm`、`gctl-run-dspzw3j8`、`gctl-run-fhbe3tvv`)、`work/gctl-run-w40`、`tmp/idx-check`、wt40 裡兩個 `__pycache__`。
- **沒有結束任何程序**;收尾時沒有任何程序還開著 w40 底下的檔。別的會談的測試程序看到了,沒碰。

## 編排者抽驗補記(不是子代理寫的)

- **列數**:我從兩份原稿差異數新增的型錄列——第二批 CS-48 到 CS-60 共 13 列;第三批 18 列裡 CS-53、54、59 三列是改第二批的,新的是 CS-61 到 CS-75 共 15 列。合計 28 列,沒有 CS-76;派工時說的「29 列」是誤數。
- **引擎沒被改**:wt40 的 `scripts/lumos` 與 w39/wt 逐位元組相同;w39/wt 的狀態仍只有原本那兩支蓋檔。
- **自檢**:在 wt40 用第二批報告裡的那條自檢指令親手跑,結束碼 0,「選擇點表 75 列、乾節點規則 3 列、問題 0 個」。
- **原始輸出對得上彙總**:抽 CS-64 三行與 CS-71 一行,引擎原始輸出的「殺掉 by <測試>」跟彙總表逐筆相同。
- **寫死 47 列的測試**:親手跑 `-k cs_choice_lang_table`,紅 1 條,斷言印出實際是 (75, 3),跟報告一致——合入時要一起改。
- **沒抽**:其他 27 列的原始輸出、編不過清單逐筆、衝突示範、可空當錯誤那個探針、差異試套、其餘子集。
- 我那次紅跑留下的測試暫存現場已刪、wt40 的快取已清。
