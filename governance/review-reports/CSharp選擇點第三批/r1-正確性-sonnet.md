severity: major

## 總覽

審查對象是第三批 45 列的規則、型錄、樣本與五支新測試。我查到 3 條 major 和 3 條 minor。下面是我實跑的結果。

- 規則樣板:用 ast-grep 加上工作樹引擎的 `_choice_file_points` 實跑,共 50 多行 C#,涵蓋時間長度、四捨五入、字串比較、排序、條件取反、複合指派、`JsonIgnoreCondition`、`GetValueOrDefault` 各組。
- 壞法編不編得過:用 dotnet 9 實際建置。
- 型錄列文講的行為:`Round`、`Truncate`、`Sum` 對空集合、`Days` 與 `TotalDays`、`UtcDateTime` 與 `DateTime`、`JsonIgnoreCondition` 這幾組,都用 `dotnet run` 對過,和列文一致。其餘列沒逐一實跑,只靠閱讀。

沒問題的部分:
- 硬門表每個數字對得上 `summary-g4.txt`(115、114、65、0、106、0、8)。
- 嚴格變體 102 加 12 對得上。
- 12 列沒有反例行,逐號對得上。
- 搶行 64 = 25 + 39,39 = 16+11+8+4。
- 「`Contains` 7 個形狀 4 個編不過」和「`++`/`--` 9 個形狀 4 個編不過」,都在 `prototype-phase1.md` 找到原始輸出。
- 預期值表 S4 的各行挑法我也跑過,都對。

## Findings

### F1 〈既有列優先〉API 類段落、裁定 10、〈實務隱患〉第 3 條:「沒有 API 搶 API」只在語料上成立,規則層沒有保證

severity: major

blocking: 是。裁定 10 的前提「API 只准搶較低等級的列、第三批沒有引入新的優先規則」在結構上不成立,照它接受會讓已跑過舊列的專案在 API 行上被換題。

- 引擎的挑法是同類別照錨點由左到右。新 API 列的錨點在舊 API 列左邊時,就會搶走舊 API 列。
- 我在 `_choice_file_points` 上對同一份原文,分別用舊規則包(拿掉 `CS-76` 起的命中)和新規則包各跑一次:
  - `var t = items.Sum(i => Math.Max(i.A, 0));`,舊挑 `CS-30`,新挑 `CS-102`
  - `var u = ids.Except(done).First();`,舊挑 `CS-19`,新挑 `CS-112`
  - `var v = xs.TakeWhile(x => x.Ok).FirstOrDefault();`,舊挑 `CS-20`,新挑 `CS-113`
  - `var w = names.Distinct().OrderBy(n => n).ToList();`,舊挑 `CS-27`,新挑 `CS-104`
- 這四行都是普通的 LINQ 鏈。語料上 0 行,是因為 818 支檔裡恰好沒有這種形狀,不是規則保證。
- `t_cs_choice_b3_existing_rows_first` 只比 `samples/*.cs`,而樣本沒有這種行,所以「界線由測試釘住」並不成立。
- 建議二選一:
  - 把這個例外照實寫進計劃:「API 搶 API 由錨點左右決定,語料上 0 行」。同時把這四行加進樣本和 S4 的 API 搶行一欄,並在 REVISIT 的 3% 門檻明說算不算 API 搶 API。
  - 或讓新 API 列自己讓開。

### F2 S1 到 S3 綁定的測試:型錄「候選壞法」欄完全沒釘,改壞一列、五支新測試照綠

severity: major

blocking: 是。換出來的是什麼壞法,正是這批 45 列的核心內容,卻只靠一次性的人工硬門,沒有任何測試守。

- 我複製了一份工作樹(沒動 repo),在型錄裡改三列的候選欄:
  - `CS-97` 的候選從 `First` 改成 `Last`(換出來跟原寫法一樣)
  - `CS-93` 的候選改成自己
  - `CS-109` 的候選改成自己
- 結果 `-k cs_choice_b3` 是 `61 passed, 0 failed`。
- 另外跑了 `cs_choice_lang_table`(17 過)、`cs_choice_catalog_selfcheck`(14 過)、`cs_choice_biz_rows_wellformed`(20 過)、`cs_choice_biz_no_new_vocab`(7 過),也全綠。
- `mutations.txt` 的 M1 到 M6 沒有任何一筆改候選欄。
- 原因:
  - `t_cs_choice_b3_no_new_vocab` 只收集錨點的集合,沒有逐列對應。
  - 樣本自檢只核命中標記,不核套用。
  - `t_cs_choice_b3_existing_rows_first` 只讀 `mutant["row"]`,不看換出來的文字。
- `CS-82`、`CS-83` 的 `-=`、`+=` 是借引擎只換一個字元的做法。計劃自己在〈實務隱患〉承認引擎一改就會換不出東西,而「自檢不會紅」。測試只比對型錄欄裡有沒有「實際換出來是 `$A -= $B`」這句字。
- 建議:新增一支測試,逐列釘「候選欄文字」。至少對 `CS-82` 和 `CS-83`,用 `_cse_cands` 斷言換出來的那一行文字。

### F3 CS-96(`Truncate`→`Floor`):規則不限接收者,自訂 `Truncate` 擴充方法每次都編不過

severity: major

blocking: 是。字串截斷的擴充方法是業務碼裡很常見的寫法,每遇到就多一筆要人放行的「跑不出結果」。

- 規則只比方法名,列文寫「`Math.Truncate`、`decimal.Truncate` 都算」,但沒限制接收者。對比 `CS-88`、`CS-89`、`CS-92` 到 `CS-95`、`CS-118`、`CS-119`,它們都用 regex 限定了型別名。
- 實跑:`public static string Truncate(this string s, int n)` 和 `var s = text.Truncate(10);`,引擎挑到 `CS-96`,換成 `text.Floor(10)`。dotnet 建置得到 CS1061。
- 探針只有 `Math.Truncate` 的形狀,所以硬門看不到。
- 同理 `DateTime.Truncate(TimeSpan)` 這類自訂擴充也會中。
- 計劃對 `Contains`、`++` 用的標準是「編不過比例高就不收」。這一列沒有套同一把尺。
- 建議:規則改成只收接收者是 `Math`、`decimal`、`Decimal`、`System.Math` 的呼叫。

### F4 〈開工前硬門〉已知會編不過的形狀不完整

severity: minor

blocking: 否。壞法編不過會被引擎記成「跑不出結果」,RETIRE-IF 也有處理,只是計劃列的清單不完整。

我實跑確認(`Math.Round` 的 int 引數那條用 dotnet 建置,switch 那條用引擎挑法):
- **整數引數呼叫 `Math.Round`、`Math.Ceiling`、`Math.Floor` 會模稜兩可。**
  - `var a1 = ts.TotalMinutes;`:引擎挑 `CS-78` 換成 `ts.Minutes`,下一行 `Math.Ceiling(a1)` 就是 CS0121。
  - `var avg = nums.Average();`:引擎挑 `CS-103` 換成 `.Min()`,下一行 `Math.Round(avg, 2)` 也是 CS0121。
  - 直接寫在同一行的形狀(`Math.Ceiling(ts.TotalMinutes)`)會被既有的 `CS-46` 或 `CS-84`、`CS-85` 先挑走,所以不受影響。
- **`CS-118`、`CS-119` 遇到 switch 敘述會產生重複 case 標籤。** `switch (st) { case EntityState.Modified: … case EntityState.Unchanged: … }` 被換成兩個 `Unchanged`,得到 CS0152。計劃只列了 switch 運算式的 CS8510。
- **`CS-82` 的「型別前提:運算元是字串」只擋字面值。** 引擎的 `_choice_stringy` 只認 `"` 開頭。`msg += other;` 照樣被挑成 `-=`,得到 CS0019。計劃只列了 `Log += s` 這一個形狀,而它是很常見的寫法。

### F5 CS-82、CS-83 只排除 `for` 標頭,while 或 foreach 裡的游標步進會被換成 `-=`

severity: minor

blocking: 否。結果是掛住(`--blame-hang-timeout` 收掉)、記成「跑不出結果」,多花時間又要人放行。

- 實跑:
  - `while (offset < total) { Process(offset); offset += pageSize; }`
  - 引擎挑 `CS-82`,換成 `offset -= pageSize;`,迴圈永遠不結束。
- 規則註解寫「迴圈步進不是業務上的加減」,但排除只涵蓋 `for_statement`。
- `foreach (...) { count += 1; }` 換成 `count -= 1` 不會掛,可以被測試殺掉,不算問題。

### F6 CS-92、CS-93 的屬性引數排除,把 `[JsonSourceGenerationOptions(DefaultIgnoreCondition = …)]` 的全域設定也排掉了

severity: minor

blocking: 否。結果是少檢查,不會誤挑。

- 規則註解寫「只收全域選項(`DefaultIgnoreCondition`)與其他位置」,但排除條件是「成員存取的父節點是 `attribute_argument`」。
- 實跑 ast-grep:`[JsonSourceGenerationOptions(DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull)]` 不被挑。
- 這個寫法是 .NET 8 以後原始碼產生器的全域設定,兩個成員在值型別屬性上並不等價。
- 排除的本意只該是 `[JsonIgnore(Condition = …)]`(屬性層級)。
- 建議:把排除收窄到屬性名是 `JsonIgnore` 的 attribute。

## 逐項表態:`r1-intake.md` 交審查席的清單

1. **調研報告與「18 組」**:`evidence/research-report.md` 與 `prototype-phase1.md` 都在卷證裡。60 項和 Q1 到 Q17 對得上,現行 snapshot 已沒有「18 組」字樣。無 finding。
2. **原型階段 3 筆數字**:都找得到原始輸出。
   - 「2 個存活」在 `prototype-phase1.md` 第一節。
   - `Contains` 的 7 個形狀、4 個編不過,在 CS-123 那段。
   - `++`/`--` 的 9 個形狀、4 個編不過(CS-124 是 6 個形狀、3 個編不過,CS-125 是 3 個、1 個)。
   - 無 finding。
3. **`.Where(…)` 的「既有否決」**:現行 snapshot 的〈不做〉已改成「偏故障注入…這份不做」,不再宣稱撞否決。無 finding。
4. **驗證筆記「105 個壞法」**:已改成「硬門表 114 個壞法;耗時統計樣本是其中 105 個」。無 finding。
5. **第二批決策 d3 沒列 S5**:不影響這份設計的行為。無 finding。
6. **REVISIT 2027-02-08 與八週差六天**:只是日期精度,不影響實作。無 finding。

## 前掃第④類「機械宣稱驗語意」的改前改後

- Kotlin `C-17` 描述
- 已知漏網形狀
- `do`-`while` 讓開條件
- 預期值表 S1 第 3 列
- 範圍 3 的取代條款清單

這 5 條都對得上我實跑的結果。`do`-`while` 的 `} while (more);` 確實被 `CS-81` 挑到。

## 圖譜鏡頭:`Systems/csharp規則包`

這份設計沒有破壞該節點宣稱的行為或合約。守檔筆記補了第三批 WHY 與 PITFALL,`t_cs_choice_b3_docs_synced` 綠。但 PITFALL「新加的運算子級列會把既有列原本挑的行搶走」只涵蓋第 3 級,不涵蓋 F1 的 API 搶 API,建議一併補上。

## 實務隱患

- 併發、資源:無。型錄、規則、樣本都是靜態資料。
- 效能:規則多 45 條,計劃的量測(7 秒到 8 秒)我沒重跑。F5 的掛住形狀會讓單點耗時拉長到逾時上限。
- 回滾:〈回退〉逐項刪回的步驟可行,我沒實跑。
- 守衛面:F1(搶行)、F3(白擋)、F4(編不過)、F5(掛住)都落在這一類。

清理:我的臨時目錄 `/tmp/lumos-seat-work/CSharp選擇點第三批/正確性-sonnet` 已刪。repo 內沒有改檔、沒有 git 寫入,也沒有碰別人的臨時目錄。

最嚴重的是 major,blocking 共 3 條(F1、F2、F3)。minor 有 3 條(F4、F5、F6)。
