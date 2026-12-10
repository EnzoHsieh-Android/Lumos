severity: major

第 2 輪邊界席。整份設計逐節讀過,規則和引擎實跑過。我用引擎的挑選函式(`_choice_scan` 加 `_choice_file_points`)逐行看挑到哪一列、換成什麼,並在臨時副本上做規則改壞。下面每條都附實跑輸出。臨時目錄已用字面路徑刪掉,repo 沒動。

## 發現

### F1 迴圈相關的換向會讓壞法跑到逾時,修補只擋了一半
severity: major
blocking: 是。實作者照〈實務隱患〉「迴圈游標不挑」的字面做,會以為這類已擋乾淨,但常見的形狀仍會挑到,每個壞法等到逾時、記成「跑不出結果」,只能人工放行。

- 位置:〈實務隱患〉「迴圈游標的 `+=`、`-=` 不挑」、`aor.yml` 的 `CS-82`、`CS-83`、`uoi.yml` 的 `CS-81`。
- 計劃自己的理由是「換了方向迴圈不會結束,壞法只會跑到逾時」,但只排除「左邊名字出現在 `while`/`do` 條件裡」這一種。引擎實跑,下面這些照挑:
  - 空更新式 `for` 的本體游標:`j += step;`(`for (int j = 0; j < len; ) { j += step; }`)換成 `j -= step;`。
  - `while (true) { if (i >= len) break; i += step; }` 裡的 `i += step;` 換成 `i -= step;`。
  - 旗標式分頁迴圈:`while (hasMore) { pos += step; hasMore = pos < len; }`。條件裡沒有 `pos`,同樣照挑。
- `CS-81` 對 `while`、`do`-`while` 的條件沒有任何讓開,實跑照挑:
  - `while (rd.Read())` 換成 `while (!rd.Read())`。
  - `do { n = 2; } while (rd.Read());` 換成 `while (!rd.Read())`。
  - `while (xs.Any()) { xs.RemoveAt(0); }` 換成 `while (!xs.Any())`。
  - 這種取反在資料耗盡或空集合時不會結束。只要綁定的測試有一支走到空狀態,整個壞法就逾時,而不是被殺掉。
- 計劃〈實務隱患〉有講「`foreach` 裡的累加、條件裡沒有那個名字的 `while` 照挑」,但沒講這些會逾時。這跟它拿來排除 `while (offset < total)` 的理由矛盾。〈既有列優先〉已知漏網清單也沒列。
- 建議:要嘛把「游標」排除改成任何包住它的迴圈,左邊名字沒在別處被讀就不挑;要嘛把這幾種照實寫進已知限制,並說明每個要等 5 倍基準時間的逾時。
- file: `configs/ast-grep/csharp-choice/rules-choice/aor.yml`(`CS-82` 的 `inside … while_statement/do_statement … has condition $A`)
- file: `configs/ast-grep/csharp-choice/rules-choice/uoi.yml`(`CS-81` 的 `inside field: condition`)

### F2 `CS-81` 把所有 `.IsEnabled(…)` 呼叫都排除,不只記錄等級守衛
severity: major
blocking: 是。型錄列文與計劃都說只排「記錄等級守衛」,實際效果是整類功能旗標檢查都沒人問,實作者不會發現。

- 規則:`regex: '(^|\.)(IsEnabled|IsDevelopment|IsProduction|IsStaging|IsEnvironment)$'`,套在任何呼叫的 `function` 上,沒有限定接收者。
- 實跑(ast-grep 與引擎):`if (user.IsEnabled())` 和 `if (features.IsEnabled("beta"))` 都不挑。`if (acct.IsEnabled)` 屬性形式照挑。
- `IsEnabled(…)` 同時是功能旗標、啟用狀態這類業務條件的常用名,測試完全翻得了,跟 `logger.IsEnabled` 不同。
- 反方向也漏:NLog、log4net 的 `log.IsDebugEnabled` 屬性形式照挑(實跑 `if (!log.IsDebugEnabled)`),也就是計劃要避免的「必然存活」。
- 建議:把 `IsEnabled` 限定在接收者像記錄器的形狀(例如 `logger`、`_logger`、`Log`、`ILogger`)。或者老實把這條寫成「整個 `IsEnabled(…)` 呼叫都不收」,並承認功能旗標被讓掉。同時補上 `Is(Trace|Debug|Info|Warn|Error)Enabled` 屬性。
- file: `configs/ast-grep/csharp-choice/rules-choice/uoi.yml`(`CS-81` 末段 `not: {kind: invocation_expression, has: {field: function, regex: …}}`)

### F3 新測試守不住:規則改壞八處,`-k cs_choice_b3` 全綠
severity: minor
blocking: 否。現行規則行為是對的,只是之後有人改壞時測試不會紅。

我在臨時副本上各改壞一處,跑 `python3.14 scripts/test_lumos.py -k cs_choice_b3`,結果如下。

全綠(沒守住):
- `CS-81` 正則拿掉 `IsStaging`、`IsProduction`、`IsEnvironment`(各一次),只有 `IsDevelopment` 和 `IsEnabled` 有樣本守。
- `CS-82` 的 `do_statement` 游標排除拿掉。只有 `CS-83` 的那份有守。
- `CS-82`、`CS-83` 的「右邊是區域函式」分支(`local_function_statement`)各拿掉一次,都沒紅。
- `CS-81` 的 `do_statement` 最後一行正則改成永不命中。
- `CS-81` 的 `while_statement` 第一行正則改成永不命中。
- `CS-81` 的 `?:` 分支第二道 `not inside binary` 拿掉。

有紅(守住了):
- `disposing` 排除、`CS-83` 的 `event` 左邊分支、`CS-83` 的 `do`/`while` 排除、`CS-96` 接收者、`CS-79` 的 `Math.Round` 排除、`CS-83` 的 `for` 排除、`CS-82` 的 `for` 排除、`CS-82` 方法群組分支、`CS-83` 的二元運算式排除。

計劃預期值表 S2 與〈實務隱患〉把上述各項寫成已排除,但樣本沒對應標記。建議每個排除分支補一行 MISS 樣本。

### F4 事件接線:頂層敘述的區域函式、轉型、泛型方法群組都認不出來
severity: minor
blocking: 否。命中量小,而且計劃已承認事件接線只認得一部分,但這幾種不在已認不出的清單上。

引擎實跑,下面都照挑,把訂閱換成取消訂閱:
- 頂層敘述裡 `Console.CancelKeyPress += OnCancel;`,`OnCancel` 是頂層區域函式。規則 ② 找的是包住它的 `block` 裡的區域函式,頂層的在 `compilation_unit` 的 `global_statement`,找不到。
- `b.Click += (EventHandler)OnClick;`(轉型包方法群組)。
- `b.Click += OnClick<int>;`(泛型方法群組)。
- 把委派參數當右邊的 `b.Click += h;`。這個算在「委派變數相加」之內,只是列文只舉了 `cb += act`。

守檔筆記 `Systems/csharp規則包` 的 WHY 寫「右邊的名字是同一個型別裡宣告的方法或區域函式」,對頂層敘述不成立,建議在已知限制補一句。

### F5 `CS-76` 到 `CS-80` 的編不過清單漏了 `switch` 運算式分支
severity: minor
blocking: 否。同一個原因(小數常數對上整數),只是寫法沒列。

- 計劃只列 `t.TotalMinutes is > 45.5`(CS0266)。
- 我用 dotnet 9 建置確認,`ts.Minutes switch { < 1.5 => 0, _ => 1 }` 同樣報 CS0266,原式 `ts.TotalMinutes switch { < 1.5 … }` 編得過。引擎照挑(實跑 `var m2 = ts.TotalMinutes switch { < 1.5 => 0, _ => 1 };`)。
- 同理適用 `case 1.5:`。建議把這類「模式裡有小數常數」併進同一條已知限制。

### F6 其他遺漏形狀(都是漏挑,不是誤挑)
severity: minor
blocking: 否。

這些沒有壞法,只是漏挑,計劃已知限制沒列:
- `CS-81` 不挑 `if (await Foo())`、`while (await reader.ReadAsync())`、`if ((ok))`、`if (ok is true)`。
- `CS-84`、`CS-85` 不挑 `System.Math.Round(x)`。
- `CS-96` 的接收者正則不收 `global::System.Math`。

## 已查、沒問題的項目

- 字串內插洞、`nameof(…)`:引擎不挑,與計劃說法一致。
- 多行呼叫、巢狀 lambda、運算式主體成員、`checked` 區塊:正確挑到,換出的文字合法。
- `out var` 的 `TryGetValue` 取反:編得過,只有可空嚴格設定下才有 CS8602,計劃已列。
- 自訂 `Round`、`OrderBy` 擴充方法:不被挑(CS-84 限 `Math`、`decimal`)。
- `Distinct()`、`DefaultIfEmpty()` 的多行鏈:拿掉呼叫後仍是合法程式。
- 〈既有列優先〉已知漏網各條:實跑和計劃說法一致。
  - `if (flag) { n = n + 1; } else {` 挑到的是 `CS-10`,不是 `CS-81`。同級按行指紋打亂,算「可能搶」,不算講錯。
  - `total += a; x = b * c;` 挑到的是 `CS-82`。
  - 對調成 `x = b * c; total += a;` 後挑到的是 `CS-12`。
- 圖譜鏡頭,`Systems/csharp規則包`:這份設計不會破壞該節點宣稱的行為。節點只描述規則包的結構與第三批 WHY,沒有跟實作對不上的合約行。唯一要調的是 F4 提到的「區域函式」那一句(程式碼與筆記對不上,以程式為準)。

## 實務隱患(守衛面)

這份命中的風險類是守衛面、效能(逾時)和回滾路徑。併發與資源:無,因為只加靜態規則與樣本,沒有共用狀態。守衛面的問題集中在 F1 和 F2:消費專案會被要求放行不該被問的行,或看不到該問的功能旗標。

總結:最嚴重是 major,blocking 共 2 條(F1、F2),另有 4 條 minor。
