severity: minor

這一輪修補整體修對了。我獨立驗證的六個重點裡,只找到一個小缺口(a1)。工作樹的狀態跟我開工時相同,我沒改任何檔。我的臨時目錄已用字面路徑刪除。

## 我驗證了什麼

- **Math 引數排除(CS-76 到 CS-80):成立。**
  - 我用 .NET 9 建置了 33 個交換後的形狀。被排除的形狀全部編不過,包括 `-x`、`(x)/60`、`/60L`、`/60u`、`*60L`、`/0x10`、`<<2`、`~x`、`%7`、`*60ul`、`/(long)60`、`*1_000`。
  - 另外跑了 1476 個差異案例(`+ - * / %` 乘各種另一邊、三種包裝與 4 個方法),拿修補前的規則(把 `r1-delta.patch` 反向套用重建)對照修補後的規則。結果是修補後有 0 個多挑的、0 個「原本會挑、現在不挑、換了又編得過」的行。純整數常數的形狀沒有一個被挑到。
  - 只有 `Math.Round(ts.TotalMinutes / 60m)`、`/ 60.0`、`* 'a'`、`(int)n`、`/ (n)` 這幾種還會挑。
- **存在性檢查的對調方向(CS-108、CS-109):對。**
  - `0 <= …`、`0 > …`、`-1 != …`、`-1 == …`、`-1 < …`、`-1 >= …` 不挑。
  - `0 < …`、`0 >= …`、`0 == …`、`-1 > …`、`-1 <= …` 照挑。IndexOf 與 LastIndexOf 兩個規則的結果一致。
- **`StringComparison` 臂:等價。** 我跑了 52920 組(42 個字串各配 42 個字串,乘 6 種比較方式與 5 種文化,含零寬字元、`\r\n`、`ß`、`İ`、代理對、空字串)。`IndexOf(...)>=0` 與 `LastIndexOf(...)>=0` 一次都沒不同。字元加比較方式的寫法也都一致。
- **委派建立的形狀(CS-82、CS-83):**
  - 不挑:`new EventHandler(OnX)`、`new EventHandler(this.OnX)`、`new Action(() => …)`、`new Handler(this.OnX)`、`new(this.OnX)`。
  - 挑:`new TimeSpan(0,5,0)`、`new TimeSpan(5)`、`new TimeSpan(Foo())`、`new TimeSpan(-x)`、`new Money()`、`new Money { }`、`new(5)`。
  - 不挑(已知限制):`new Money(amount)`、`new Vector2(x)`、`new List<int>(other)`。
  - 以上跟型錄已知限制的說法一致,`-=` 也對稱。
- **`global::` 八列:**
  - `global::System.StringComparer.Ordinal`、`global::System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull` 等現在都挑得到。
  - 空白寫法 `global :: System . …` 也中。
  - 換出來的壞法只換最後的成員名,必然編得過。
  - 帶 `global::` 的 switch 排除(CS-118、CS-119)仍然成立。
  - `System.Decimal.Round(…)` 不挑,跟型錄寫的一樣。
- **測試守得住:**
  - `-k cs_choice_b3` 在 HEAD 的乾淨副本上是 442 過、0 敗。
  - 我把新增的子條件逐個改壞,再跑 S2 樣本自檢,下列 19 個都紅。
    - CS-79:拿掉前綴一元運算。
    - CS-77:拿掉括號。
    - CS-76:拿掉整數常數節點。
    - CS-80:拿掉前綴一元運算。
    - CS-76:`{kind: argument}`。
    - CS-108:`StringComparison` 臂、`(<=|>)`、右邊 `<=`、括號 stopBy。
    - CS-109:`(<=|>)`、`>=|<`、`(!=|==|<|>=)` 拿掉 `>=`。
    - CS-82:拿掉 `generic_name`、`identifier`、`anonymous_method`、`lambda`,以及「恰好一個引數」。
    - CS-83:拿掉 `member_access`。
    - CS-88、CS-95、CS-119:`global::`。
  - 唯一例外是 a1。
- **效能:**
  - 3000 層括號、3000 項加總、3000 層前綴負號、500 層巢狀 `new` 都在 2.6 秒內完成。
  - 3000 個同名成員相加時,CS-78 的輸出大小跟修補前逐位元組相同,不是修補造成的新問題。
- **型錄已知限制新增的句子:** 逐句對過。`Array.IndexOf(arr,x)>=0` 挑到且等價、`>= (0)` 挑到、`'a'` 常數挑到且編不過、`Math.Abs` 與三元挑到。都屬實。

## 發現

### a1 整數常數的正則字元集,`+ - / %` 四個字元沒有樣本行釘住
severity: minor
blocking: 否
引句:「(整數常數 = 單一個整數常數,或只有數字、括號與 + - * / % 的算式;這個成員存取那一邊一定不是,」
file: `configs/ast-grep/csharp-choice/rules-choice/api.yml`(CS-76 到 CS-80 各有兩處 `'^[\s\d()+\-*/%]+$'`)
file: `governance/review-reports/code-CSharp選擇點第三批/evidence/r1-fold/tools/arms.py.txt:44`(只列舉不帶跳脫、不含 `-`、長度 4 以內的字元集)

失敗場景:
- 我把 `[\s\d()+\-*/%]` 分別改成拿掉 `%`、`/`、`+`、`-`,五條規則一起改。每一種改法下,`-k cs_choice_b3_samples` 都是 122 過、0 敗。
- 拿掉 `*`、`(`、`)`、`\s`、`\d` 才會讓 S2 紅,因為樣本只用到 `* ( ) 數字 空白`。
- 全部四個字元一起拿掉時,整組 `-k cs_choice_b3` 只有 S11 的規則段雜湊那 5 條紅(437 過、5 敗),沒有任何一條是樣本抓到的。
- 實際後果是 `Math.Round(ts.TotalMinutes / (60 + 1))` 與 `/ (60 % 7)` 這類必然編不過的行會被挑到,變成要人放行的雜訊。
- 收貨紀錄與計劃寫的是「543 個全部紅」,計劃〈排除條件〉也寫「規則的每個子條件都在裡面」。這個數字是依列舉工具的臂定義算的,而那個定義把這個字元集排除在外,所以字面上不算說謊,但這四個字元沒有被釘住。
- 之後若有人改這個正則,S11 的雜湊會紅。他重跑列舉工具,工具不會把這四個字元列為沒釘住的臂,就能照舊更新釘值而不補樣本。
- 補法:各補一行 MISS 樣本即可,例如 `Math.Round(ts.TotalMinutes / (60 + 1))`、`(60 - 10)`、`(60 / 2)`、`(60 % 7)`。

## 不構成發現的觀察

- 型錄已寫的限制「兩邊都是名字的乘法直接當引數,整行沒有壞法」,影響範圍比列出的例子大。`Math.Round(ts.TotalMinutes * rate)`、`ts.TotalMinutes * d` 這類很常見的業務寫法,在 tree-sitter 裡被剖成指標宣告,所以 CS-78 完全不挑。修補前後行為相同,型錄也有寫,不算新問題。
- `total += new Money(order.Amount)`、`new TimeSpan(order.Ticks)` 這類唯一引數是成員存取的寫法,也被當成委派建立而不挑。型錄只舉了 `new Money(amount)`,但規則註解寫的是「名字(識別字、成員存取…)」,方向已記載。
