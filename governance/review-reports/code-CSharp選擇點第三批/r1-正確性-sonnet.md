severity: minor

我實跑了規則和測試守衛,共找到三條,都不是 major,另有一條擋不到的改壞放在最後。

## a1 CS-76 到 CS-80 的 Math 引數排除少了幾種同類形狀,壞法編不過
severity: minor
blocking: 否
引句:「②引數是一個二元運算式,兩邊直接是這個成員存取與整數常數(ts.TotalMinutes / 60、60 - ts.TotalMinutes)」
file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:959`

失敗場景:排除只認「引數本身是這個成員存取」或「一個二元運算式,兩邊直接是成員存取與整數常數」。以下形狀都沒被排除,規則照挑,換成整數兄弟寫法後 Math.Round、Math.Ceiling 在 double 與 decimal 兩個多載之間模稜兩可。

我在 .NET 9 把這幾行的壞法換上去建置,全部是 CS0121:
- `Math.Round(ts.TotalMinutes * 100 / 60)`,命中 CS-78。
- `Math.Round(ts.TotalHours * 60 + 5)`,命中 CS-77。
- `Math.Ceiling(ts.TotalDays / 7 + 1)`,命中 CS-76。
- `Math.Round(Math.Max(ts.TotalMinutes, 1))`,命中 CS-78。
- `Math.Round(Math.Abs(ts.TotalMinutes))`,命中 CS-78。
- `Math.Round(flag ? ts.TotalMinutes : 0)`,命中 CS-78。
- `Math.Round(ts.TotalMinutes / 60 * 100)`,命中 CS-78。

型錄「已知限制」只列了括號或負號、除以整數變數、lambda 回傳值這三種,上面這幾種沒列。照型錄寫的,每一筆編不過的壞法都會擋推送、要人逐行放行。

## a2 CS-108、CS-109 的存在性檢查排除,對帶起點引數的 IndexOf 不等價
severity: minor
blocking: 否
引句:「找第一個還是最後一個答案都一樣,測試不可能分得出來」
file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:1630`

失敗場景:排除只看比較運算子與常數,不看引數個數。`s.IndexOf(x, start) >= 0` 這種帶起點的寫法會被排除,但它跟 `LastIndexOf(x, start) >= 0` 不等價。

我用 .NET 9 實跑 `s = "xxa"`:
- `IndexOf("a", 1) >= 0` 得 True。
- `LastIndexOf("a", 1) >= 0` 得 False。

`IndexOf('a', 1)` 與 `LastIndexOf('a', 1)` 的結果相同。

我也掃了 `s.IndexOf(x, start) >= 0`、`== -1`、`IndexOf(x, start, 5) < 0`。三個形狀都沒挑到 CS-108,只剩 CS-3、CS-5、CS-2 在那一行。tokenizer 或 parser 常寫這種「從某位置起有沒有」的檢查,「起點方向」這個壞法就問不到了。

## a3 CS-82、CS-83 把右邊任何 `new` 都當委派排除,值型別的累加被一起排掉
severity: minor
blocking: 否
引句:「①右邊是 lambda、匿名方法、new 出來的委派,或帶泛型引數卻沒被呼叫的名字」
file: `configs/ast-grep/csharp-choice/rules-choice/aor.yml:79`

失敗場景:規則只看右邊是不是 `object_creation_expression`,沒看它建的是不是委派。我掃出以下四行都沒有 CS-82、CS-83:
- `deadline += new TimeSpan(0, 5, 0);`
- `span -= new TimeSpan(1, 0, 0);`
- `total += new Money(5);`
- `pos += new Vector2(1, 1);`

對照組 `deadline += TimeSpan.FromMinutes(5);` 和 `total += Money.Of(5);` 都有命中。`+=` 換 `-=` 在這幾行是真正的業務題,而且這幾行通常沒有別的列可挑,等於整行少守。

型錄「反方向會漏挑的」只寫了「右邊跟同型別某方法同名」,沒寫這一種。

## 已驗證沒問題的部分
- `-k cs_choice_b3` 我沒跑。我把規則和樣本複製到臨時目錄,用自寫的 HIT/MISS 核對腳本跑,原樣是 0 問題。
- 我逐一改壞了約 75 個子條件,分布在 CS-76 到 80、81、82、83、84、86、88、90、92、94、96 到 105、108、109、118、119。改壞的種類包括:拿掉一臂、改正則、拿掉 `constraints`、拿掉 `global::` 與命名空間前綴、拿掉指派左邊排除。
- 這 75 個裡,有效的改壞(約 60 個)幾乎都會讓樣本核對翻紅。例外是 CS-118、CS-119 的 `\b`、CS-81 的 `\r?`(CRLF)、CS-108 的 `-\s*1` 空白,這四個改壞後樣本照綠。
- 另有約 15 個我自己改壞 YAML 的,不算有效改壞。
- 這四個倖存的改壞只動規則本體,規則段的 sha256 釘值照樣會紅,所以我沒另列為一條。
- CS-81、CS-82、CS-83 的行為跟型錄「已知限制」寫的一致,逐句實跑過:
  - `cb += act`、`while (true)` 加 `break`、`total -= item.Count`(類別有 `Count()` 方法)、`if (await …)`、`if (ok is true)` 都照寫的行為。
  - `System.Math.Round` 沒有列可挑、`Math.Round(x, mode)` 會挑到,也都照寫的行為。
- CS-96 的 `Math`、`System.Math`、`global::System.Math`、`decimal`、`Decimal` 都命中,自訂的 `Truncate` 擴充方法與方法群組不命中。
- 本機 CRLF 檔對 CS-81 的結果與 LF 檔相同。

臨時目錄已用字面路徑 `rm -rf /tmp/lumos-seat-work/code-CSharp選擇點第三批/正確性-sonnet` 刪掉。
