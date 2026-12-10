severity: major

席位:正確性/邏輯(sonnet)。我逐節讀完整份,檢查了預期值表每一格、`w44` 差異的規則與樣本、`w44/out` 的挑法輸出,以及 `scripts/lumos`、`check.py` 的對應程式。

預期值表 S9 與 S2 各格的列號、行號、候選、樣本原文,在 w40 探針路徑下全部對得上 `b-*-picks.jsonl` 和樣本檔。問題出在換路徑之後,不在表格本身。

**1. S9 的輸入檔會被引擎當規則包教材樣本整支排掉**
severity: major
blocking: 是 — 照字面做,`choice-points` 對這 8 支檔一個候選都不會產生,S9 無法實作成預期的樣子。
引句:「27 列每一列 應 至少產生一個候選、挑到的列號與套完的文字 應 等於〈預期值表〉」
- 範圍 1 把 8 支輸入放在 `configs/ast-grep/csharp-choice/samples/edits/`。計劃只防了自檢不把它們當標記樣本(`_choice_sample_marks` 只看第一層)。
- 引擎另有一道排除:`_choice_changed` 先過 `_kt_sit_path_ok`,再過 `_stack_changed_ok`,裡面有 `not _RULEPACK_SAMPLE_RE.match(cur_file)`。
- `_RULEPACK_SAMPLE_RE` 的樣式是 `configs/ast-grep/[^/]+/samples/.*(\.kts?|\.cs…)$`,`.*` 會跨子目錄。
- `configs/ast-grep/csharp-choice/samples/edits/biz-Query.cs` 我用該樣式實測是匹配的。
- 所以只要 S9 走真的 `choice-points`(以 git 差異為入口),這 8 支都不會出現在待挑清單。
- 計劃沒寫 S9 是繞過路徑篩選直接呼叫 `_choice_file_points`,還是把檔複製到別的路徑再跑。
- file: `scripts/lumos:82996` 到 `82999`(路徑篩選)、`scripts/lumos:70323`、`scripts/lumos:84537`(正規式)

**2. S9 釘死的候選是 w40 路徑下的結果,換成 `edits/` 路徑後不會重現**
severity: major
blocking: 是 — 8 格寫明候選的預期值換路徑後會隨機翻面,實作者要嘛得到紅測試,要嘛被迫憑空改預期值。
引句:「從 w40 探針原檔逐位元組複製 8 支到」
- 行指紋 `_choice_fp(rel, lines, ln)` 是 `sha256(rel + "\0" + 前後各 2 行)`,而 `_choice_pick_iter` 用 `int(fp,16)` 當種子去洗候選。
- 預期值表裡兩個候選的列,在 w40 時的 `rel` 是 `src/Biz/Query.cs`、`src/Biz/Query2.cs`。
- 搬到 `…/edits/biz-Query.cs` 之後 `rel` 變了,種子跟著變,候選是 `FirstAsync` 還是 `SingleOrDefaultAsync` 等於重抽一次。
- 受影響的是 CS-50 兩格、CS-51 兩格、CS-67 兩格、CS-68 兩格,共 8 格。
- 若每格各有 50% 機率翻面,8 格全部不變的機率約 1/256。
- w40 自己的輸出也看得出候選取決於指紋:`b-biz2-picks.jsonl` 裡內容幾乎相同的 6 行 CS-50,挑到的候選不一樣(第 13、28、38 行是 `SingleOrDefaultAsync`,第 18、23、33 行是 `FirstAsync`)。
- 範圍 8 與 S14 的比對仍在探針原路徑下做,所以那邊的 242 行相同不能證明 S9 的路徑也相同。
- file: `scripts/lumos:83543`、`scripts/lumos:83651`、`scripts/lumos:83653`、`scripts/lumos:83660`

**3. S6 的「任拿掉一道」對 `CS-55` 的 lambda 本體排除不成立,樣本沒有咬到它**
severity: minor
blocking: 否 — 實作者補一行樣本就能解決,不會做出壞系統。
引句:「把規則裡運算式本體或 lambda 本體的排除任拿掉一道時,自檢 應 回報問題」
- `w44/out/narrow-mutation.txt`:同時拿掉 `CS-52` 和 `CS-55` 兩條規則的 lambda 排除(2 行),只報 1 個問題,而且只是 `CS-52` 的 `rs.cs` 第 76 行。
- 樣本裡沒有 `CS-55` 的 lambda 本體寫法,所以單獨拿掉 `CS-55` 那一道,自檢 0 問題。
- 能咬到它的輸入:`Action<IHttpClientBuilder> f = b => b.AddStandardResilienceHandler();`。這句會被命中,拿掉呼叫後剩 `b => b`,編不過(CS0201)。
- 運算式本體那道在兩條規則各有一個樣本(第 75、77 行),沒有這個洞。

**4. `CS-75`「只收不在三個引數的 Round 裡」跟實跑不符,寫法不同的三引數呼叫會漏進 `CS-75`**
severity: minor
blocking: 否 — 候選照樣是合法壞法(換成 `AwayFromZero`),只是分工的說法不精確,沒有人會做出錯的東西。
引句:「只收不在三個引數的 `decimal.Round`、`Math.Round` 裡的位置」
- `CS-59`、`CS-73` 的樣式和 `CS-75` 的排除樣式,都只認字面 `decimal.Round($A,$B,MidpointRounding.$M)` 和 `Math.Round(…)`。
- 具名引數和 `System.` 前綴的三引數呼叫配不上這兩者,結果由 `CS-75` 收下。
- 實跑證據,都是三引數 Round,卻被 `CS-75` 挑到:
  - `decimal.Round(d: x, decimals: 2, mode: MidpointRounding.ToZero)`(`b-edge-picks.jsonl` 第 27 行)
  - `decimal.Round(x, 2, System.MidpointRounding.ToZero)`(第 30 行)
- 範圍 2、S4 的「不重疊、不留洞」沒寫這個例外。
- 同理 `System.Math.Round(x, 2, MidpointRounding.ToZero)` 也會走 `CS-75`。

**5. 運算式本體與 lambda 本體的收窄只做在 `CS-52`、`CS-55`,其他「整個呼叫」列有同形狀的編不過**
severity: minor
blocking: 否 — 編不過會被記成「壞法編不過」交人處置,只多一次人工,不會造成錯誤放行。
引句:「呼叫自己是一整句、接收者又不是另一個呼叫時不收」
- 範圍 2 用同一條通則,但 `CS-48`、`CS-64`、`CS-65`、`CS-69`、`CS-70`、`CS-71` 的規則只排除「直接父節點是 expression_statement」。
- 能咬到的輸入:`void Cfg(IndexBuilder<Pay> idx) => idx.IsUnique();`(`cc.yml` 的 `CS-69`)。
- 這句父節點是 `arrow_expression_clause`,接收者不是呼叫,規則命中,拿掉後剩 `=> idx`(CS0201)。
- `pb => pb.IsRowVersion()` 當 `Action` 的寫法同理。
- 〈不做〉第四條自己說這是「同一種毛病」,卻只收窄兩條。
- 「一般寫法 0 個編不過」那句因此只對已實跑的探針成立。
- ⚠ 交編排者(我沒跑 dotnet,未驗證):`AddStandardResilienceHandler()` 回傳的型別跟 `IHttpClientBuilder` 不同(計劃自己用 CS1929 說明了這點)。`IHttpStandardResiliencePipelineBuilder X(…) => s.AddHttpClient<Pay>().AddStandardResilienceHandler();` 這種回傳型別寫死的包裝方法,拿掉呼叫後多半也編不過,這是四類特殊寫法之外的第五類。

**6. S1「規則包不得有 `CS-57`」跟自己的差異檔字面矛盾**
severity: minor
blocking: 否 — 看實作者怎麼解讀,不會影響行為,最多測試寫得過嚴要回頭改。
引句:「撤號行 應 是 `已撤列號:CS-57`、表與規則包 不得 有 `CS-57`」
- 〈範圍〉1 要求照 w44 差異套用。差異裡的 `au.yml` 第 1 行註解、`au.cs` 第 1 行註解都寫著 `CS-57`。
- 型錄說明段也有。
- 如果測試是 grep 字串,會在計劃指定的檔案上自己紅;如果是比對規則 id,字串可以留。
- 計劃沒說是哪一種。

**7. 範圍 8 的開工核對靠不進版控的暫存區探針,照著做做不出來**
severity: minor
blocking: 否 — 開工核對本來就是人工的,但暫存區被清掉後無法重做,實作者會停在這一步。
引句:「重跑〈開工前硬門〉的挑法比對:9 個探針的 `choice-points`」
- 比對基準 `picks-compare.txt` 與 9 個探針,都在 `/private/tmp/claude-501/s/…/scratchpad/`。
- 計劃只把其中 8 支檔複製進版控,探針的完整專案不進。
- 挑法會跟相對路徑(`src/Biz/…`)綁在一起(見第 2 條),實作者不能憑空重建同路徑的 9 個探針,也沒有別的核對材料。

**圖譜節點判斷(附在派工裡的三個)**
- `Systems/規格閘`:不影響。計劃不改引擎、挑法、等級表,同一行一個壞法的規則照舊;`_choice_disposition` 只讀(檔, 行指紋)與最新一筆,新列只是多出新的行。
- `Systems/kotlin規則包`:不影響。第一批 47 列與 `check.py` 的詞表不動(S5 守),第 3 條的「任拿掉一道」只涉及 `rs.yml` 的 C# 兩列。
- `Systems/csharp規則包`:會談目錄還沒有這篇,無法對照;計劃要在這篇補寫的內容我看了,沒有發現衝突。

**風險類**
- 金額捨入(payment):`CS-59`、`CS-73`、`CS-75`。「不寫模式等於 `ToEven`」成立,只收三種無條件模式也成立,只有第 4 條那個分工描述不精確。
- 對外送出重試(external-send):本計劃不新增送出路徑。`CS-54` 和 `CS-56` 的壞法會多打下游,但是在使用者自己的測試環境裡跑,風險面沒有擴大。
- 不可逆(prod-irreversible):`CS-49`、`CS-66`、`CS-72` 是改程式碼,不是改資料庫;已排除。
- 自管閘(self-governance):`_choice_disposition` 以(檔, 行指紋)為鍵沿用舊殺掉紀錄,與計劃宣稱一致。但第 2 條顯示行指紋含 `rel`,這會讓「換路徑」本身也改變指紋,使用者專案搬資料夾時等同全部重判,計劃沒提。
- 編不過的成本(未列入的類):第 5 條。

**其餘各節**
白話、為什麼、實測、型錄列一覽、草案 37 列去向、不做、依據來源、舊否決比對、回退、審計紀錄,已讀,無 finding。
- 計數我逐項核過:27 列、31 候選、37 列去向分攤、草案號與正式號對照、日期推算(2026-12-07 加八週是 2027-02-01)、各處〈某節〉與範圍號的交叉引用都對得上。
- 錨點「七種」我對照 `CHOICE_ANCHORS` 加 `CHOICE_ANCHORS_MORE` 核過。

最嚴重 severity:major,blocking 共 2 條(第 1、2 條)。
