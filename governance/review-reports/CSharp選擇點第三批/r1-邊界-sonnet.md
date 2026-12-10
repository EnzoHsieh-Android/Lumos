severity: major

# 邊界寫法審查報告:CSharp選擇點第三批 r1(邊界-sonnet 席)

白話:作者的探針都是教科書寫法。我拿真實程式碼(eShopOnWeb 與 eShop)和一批極端寫法逼它,找到一個真的會每次推送都吵人的洞,其餘是補充細節。

以下所有實驗都在臨時 repo 與 dotnet 9 小專案裡跑,用引擎自己的 `choice-points` 或 ast-grep 看挑到哪一列。我沒有動 repo,也沒有跑任何測試。臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/CSharp選擇點第三批/邊界-sonnet`)。

## Findings

### F1 事件訂閱的排除只靠名字,真實語料上漏掉一半

severity: major
blocking: 是。照 spec 實作,真實 C# 專案裡一半的 `CS-82`/`CS-83` 命中是事件接線,每筆都要人放行,久了就學會無視。

- spec 位置:〈型錄列一覽〉CS-82/83;`aor.yml` 的事件訂閱排除(右邊是 lambda 或 `new`、右邊名字像 `On…`/`Handle…`/`…Handler`、左邊名字像 `…Changed`/`…Click`)。
- 問題:真實的事件接線名字多半不在這份名單裡,所以 `+=` 被換成 `-=`(訂閱變取消訂閱),`-=` 被換成 `+=`(取消訂閱變訂閱)。這些換法編得過,但沒有業務問題可問。
- 佐證一(真實語料,新規則包的 `choice-points` 輸出)。語料 `src/eshop`、`src/eshopweb` 裡 `CS-82`/`CS-83` 共 10 行真實命中,其中 5 行是事件接線:
  - `BlazorComponent.cs:11`:`_refresh.RefreshRequested += DoRefresh;`
  - `BlazorLayoutComponent.cs:11`:同上
  - `ToastComponent.cs:42`:`ToastService.OnShow += ShowToast;`
  - `ToastComponent.cs:43`:`ToastService.OnHide += HideToast;`
  - `ToastComponent.cs:85`:`ToastService.OnShow -= ShowToast;`(Dispose 裡的取消訂閱,被換成訂閱)
  - 另 5 行是真累加:`AvailableStock`、`Units`、`Quantity`、`currentPosition`。
  - file: `/private/tmp/claude-501/s/775841488459/scratchpad/choice-b2/steal/pts-new2.txt`(搜尋 `CS-8[23]`)
- 佐證二(用現行規則重現,漏的名字沒有一個在名單裡):
  - `OrderPlaced += Foo;`、`Shutdown += this.Stop;`、`Connected += svc.Connected;`、`bus.Subscribe += Foo;`、`svc.Disconnected += Foo;`、`cb += act;`(委派欄位)
  - 把上面 `ToastComponent` 的三行訂閱加一行取消訂閱貼進臨時 repo,`choice-points` 全部挑 `CS-82`/`CS-83`,輸出例如 `ToastService.OnShow += ShowToast; → ToastService.OnShow -= ShowToast;`。
- 為什麼沒意義:
  - 「訂閱變取消訂閱」等於刪掉那一行,是 `CS-15`(刪陳述)的領域。
  - 「取消訂閱變訂閱」通常藏在 Dispose 裡,測試看不到,必然存活。
  - 這是你問的「事件訂閱被換成取消訂閱算不算有意義的壞法」:算,但跟既有刪陳述重複;而且既然作者自己判斷不收,現行名單就是漏的。
- 建議:二選一。
  - 擴名單(用 `Requested`、`Show`、`Hide` 這類名字不可行,詞太多)。
  - 或承認規則認不出事件,把「事件接線約佔命中一半」寫進〈實務隱患〉並附回頭條件。
  - 現在〈實務隱患〉只講借運算子錨點、沒講這個。

### F2 第三批規則在 `Math.Round(…, MidpointRounding…)` 裡會編不過,硬門沒列

severity: minor
blocking: 否。只是漏列編不過的形狀,不會做出錯誤行為。

- spec 位置:〈開工前硬門〉列的 8 種編不過形狀。
- 問題:`CS-76` 到 `CS-80` 與 `CS-101` 把 `TotalX` 換成 `X`(`double` 變 `int`)。放進寫了捨入模式的 `Math.Round` 會 CS0121 呼叫模稜兩可。
- 佐證:
  - 引擎對 `Math.Round(t.TotalMinutes, MidpointRounding.AwayFromZero)` 挑 `CS-78`,換成 `Math.Round(t.Minutes, MidpointRounding.AwayFromZero)`;dotnet 9 編譯報 `CS0121: ambiguous between Math.Round(decimal, MidpointRounding) and Math.Round(double, MidpointRounding)`。
  - 三個引數的 `Math.Round(t.TotalSeconds, 2, MidpointRounding.AwayFromZero)` 挑 `CS-79`,同樣 CS0121。
  - `Math.Ceiling`、`Math.Floor` 的情形被第一批 `CS-45`/`CS-46` 先挑走(引擎實跑確認),不受影響;`Math.Truncate` 由 `CS-96` 先挑,我沒另外實測。
- 諷刺處:已經寫好捨入模式的謹慎程式碼反而吃到這個。
- 建議:補進已知編不過形狀,或規則排除「在 `Math.Round` 的引數裡」。

### F3 `CS-81` 在「可空且警告當錯誤」的專案,會在 `TryGetValue` 這類守衛上編不過

severity: minor
blocking: 否。只漏列形狀。

- spec 位置:〈開工前硬門〉「嚴格變體另外多 4 個,全是 `CS-117`」。
- 問題:這句暗示嚴格設定下 `CS-81` 乾淨,但探針只有 `int.TryParse`(值型別),沒有帶可空註記的守衛。
- 佐證:
  - 在 net9.0、`Nullable` 啟用、`TreatWarningsAsErrors` 的專案,把 `if (dict.TryGetValue("k", out var v)) { return v.Length; }` 換成 `if (!dict.TryGetValue(…))` 後,dotnet 報 `CS8602 Dereference of a possibly null reference`。
  - 引擎確實挑這種行,也挑 `if (xs.Any())`、`if (d.TryGetValue(…))`。
  - 真實語料 `CS-81` 共 115 行,其中 7 行是 `TryGetValue`(約 6%):`OrderStatusNotificationService.cs:31`/`:41`、`RabbitMQEventBus.cs:136`、`RouteHandlerBuilderExtensions.cs:37`、`RevokeAuthenticationEvents.cs:28` 等。
- 建議:嚴格變體的說明改寫,或在硬門補一個帶 `[MaybeNullWhen]` 的探針形狀。

### F4 `CS-81` 對「測試看不見的條件」沒讓開,語料上約 8% 是必然存活

severity: minor
blocking: 否。

- spec 位置:`CS-81` 規則只讓開 `IsEnabled(…)` 記錄守衛。
- 佐證:語料 115 行 `CS-81` 命中裡,
  - 3 行是 `Dispose(bool disposing)` 的 `if (disposing)`:`CatalogIntegrationEventService.cs:46`、`BasketService.cs:141`、`IntegrationEventLogService.cs:76`;
  - 6 行是 `IsDevelopment()` 或 `IsBuild()` 這類環境檢查(例:`Program.cs:150`、`Extensions.cs:68`)。
  - 合計約 8%,測試沒法翻轉環境,放行時只能寫「不是需求」。
- 建議:比照 `IsEnabled` 讓開 `disposing` 與 `Environment.Is*`。這兩種全專案通用,寫法固定。
- 這是我讀 `pts-new2.txt` 的輸出判斷的,沒有進一步實跑測試殺不殺。

### F5 `CS-82`/`CS-83`:字串 `+=` 只排除字面值,變數與呼叫仍編不過

severity: minor
blocking: 否。規格已承認一種形狀。

- spec 位置:型錄 `CS-82` 型別前提欄「運算元是字串」;〈開工前硬門〉只舉 `Log += s`。
- 問題:型別前提只擋字串字面值與字串樣板。
- 佐證:引擎對 `msg += name;`、`msg += svc.Name;`、`msg += svc.GetName();` 都挑 `CS-82`,換成 `-=`;dotnet 報 `CS0019 Operator '-=' cannot be applied to operands of type 'string' and 'string'`。`msg += "x";` 與 `$"…"` 才被排除。
- 影響:每筆是一個「跑不出結果」,rc 2 要人處置(spec 自己在〈舊否決比對〉也寫「C# 不做合批編譯,編不過每筆都要人處置」)。語料裡 0 行,屬已知形狀的頻率沒量。
- 建議:型錄的型別前提欄寫清楚「只擋字面值」。

### F6 `CS-82`/`CS-83` 對沒大括號的本體過度讓開,而且〈已知漏網〉清單不完整

severity: minor
blocking: 否。

- spec 位置:〈既有列優先〉最後一段的已知漏網形狀。
- 佐證(`ast-grep` 實跑):下面這些本體在自己那一行、本身沒有二元運算式的 `+=`,全部不挑,因為整個 `if`/`while`/`for`/`foreach` 陳述裡有二元運算式:
  - `if (a > b)` 換行接 `total += 1;`
  - `while (xs.Count > 0)` 換行接 `total -= 1;`
  - `for (int i = 0; i < 3; i++)` 換行接 `total += i;`
  - `foreach (var x in xs.Where(o => o > 0))` 換行接 `total += x;`
- 這是「該挑沒挑」。計劃只講同一行的 `if (a > b) x += y;`。
- 漏網清單也漏了「搶行」方向的形狀:`total += a; x = b * c;`(兩個陳述同一行)。
  - 引擎挑 `CS-82`;把順序對調成 `x = b * c; total += a;` 就挑 `CS-12`。
  - 舊包只能挑 `CS-12`,所以第一種是第 3 級的新列搶了既有列,跟〈既有列優先〉原則矛盾。
  - 語料上 0 行,頻率低。
- 建議:漏網清單補這一形狀;`if (ok) return; n = n + 1;` 這類「後面還有別的陳述」我實跑時挑到 `CS-10`(同級打亂的結果),不一定是漏網,不列。

### F7 `EntityState.Modified`/`Unchanged` 在傳統 `switch` 陳述會重複標籤

severity: minor
blocking: 否。

- spec 位置:〈開工前硬門〉編不過清單只提「switch 運算式分支樣式上的 `EntityState` 成員兩個(CS8510)」。
- 佐證:
  - `case EntityState.Modified: … case EntityState.Unchanged: …` 的 switch 陳述,引擎兩行都挑(`CS-118`、`CS-119`)。
  - 換成 `case EntityState.Unchanged:` 之後 dotnet 報 `CS0152 The switch statement contains multiple cases with the label value`。
  - 這是同一族的另一種語法。
- 建議:補進已知編不過形狀,或規則排除 `case` 標籤與 switch 樣式位置。

### F8 兩個小的精度問題

severity: minor
blocking: 否。

- `nameof`:`nameof(TimeSpan.TotalMinutes)` 被挑 `CS-78`,換成 `nameof(TimeSpan.Minutes)`。編得過,但只是改了字串常數,沒有業務問題。其他屬性名列(`CS-76` 到 `CS-80`、`CS-101`)同形。
- `JsonIgnoreCondition`:spec 與型錄寫「只收全域選項(`DefaultIgnoreCondition`)」。但 `[JsonSourceGenerationOptions(DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull)]` 是屬性標註的引數,同樣被排除(ast-grep 實跑確認)。實際只收 `new JsonSerializerOptions { … }` 與指派式。文字應改成「不收屬性標註裡的,含 `JsonSourceGenerationOptions`」。

### F9 `#if` 未啟用分支與 query syntax 兩個沿用的引擎限制

severity: minor
blocking: 否。這兩項是引擎既有行為,第三批沿用,不是這份計劃造成的。

- `#if NETFRAMEWORK` 分支內的 `total += 1;`、`t.TotalMinutes`、`if (ok)`,引擎照挑(`choice-points` 實跑)。編譯器根本看不到那段碼,壞法必然存活,只能放行。
- LINQ 查詢語法:`orderby o.A descending, o.B` 沒有任何列覆蓋,`CS-90`/`CS-91` 只管方法呼叫式。
- 建議:在已知漏網清單各補一句,不用改規則。

## 預準掃描(第 ④ 類「機械宣稱驗語意」)表態

- 前掃 #1(Kotlin `C-17` 描述):同意。`configs/ast-grep/kotlin-choice/rules-choice/uoi.yml` 的 `C-17` 確實含 `&&`/`||`,C# `CS-81` 不收,改後句子正確。
- 前掃 #2(已知漏網形狀):同意。
  - 單獨一行的 `if (flag) { n = n + 1; }` 與 `if (ok) { n = n + 1; } else { n = 2; }` 實跑都不挑。
  - 補充在 F6。
- 前掃 #3(`do`-`while`):同意。`do { n++; }` 換行 `while (ok);` 實跑會挑,regex 對。
- 前掃 #4(S1 第 3 列預期欄)與 #5(第二批計劃被取代條款):我只讀了文字,沒另查第二批計劃,不表態。
- 交審查席清單:
  - 第 1 項(調研報告 18 組對 19 組)我不判,與邊界無關。
  - 第 2 項(原型 3 筆數字沒輸出):`Contains`→`StartsWith` 的 7 形狀 4 個編不過,我沒驗;不收的理由我不推翻。
  - 第 3、6 項不表態。
  - 第 4、5 項是帳務更正,不影響邊界。

## 圖譜鏡頭

- `Systems/csharp規則包`:我只比對了它對「選擇點表 69 列」「第二批最後一批」的敘述與計劃會取代它的部分。
- 判定:不影響。
  - 該節點沒有 KEY/INVARIANT 合約。
  - 敘述只講列數與批次,計劃已列入「文件同步」範圍 4,守檔筆記的 WHY/PITFALL 與 `about_code` 都改。
  - 檔案落點 `choice-batch3.cs` 在計劃裡本來就要加進 `about_code`。

## 實務隱患鏡頭(此功能碰到的風險類)

- 併發:無。型錄與規則是靜態資料,沒有共用狀態。
- 資源:無新增。我沒量規則包整包掃描的時間;計劃的 7→8 秒我不另表態。
- 守衛面(你點名的追問):命中,見 F1(事件接線約佔真實命中一半)、F2/F3/F5/F7(額外編不過形狀)、F4(必然存活條件)。
- 回滾:計劃〈回退〉逐項刪回路徑我讀過,沒發現問題。

最嚴重 major,blocking 共 1 條(F1)。

主要檔案:
- spec 快照:`/Users/enzo/harness/lumos-csharp-choice-b2/governance/review-reports/CSharp選擇點第三批/r1-snapshot.md`
- 規則:`/Users/enzo/harness/lumos-csharp-choice-b2/configs/ast-grep/csharp-choice/rules-choice/aor.yml`(`CS-82`/`CS-83`)
- 規則:`/Users/enzo/harness/lumos-csharp-choice-b2/configs/ast-grep/csharp-choice/rules-choice/uoi.yml`(`CS-81`)
- 真實語料輸出:`/private/tmp/claude-501/s/775841488459/scratchpad/choice-b2/steal/pts-new2.txt`
