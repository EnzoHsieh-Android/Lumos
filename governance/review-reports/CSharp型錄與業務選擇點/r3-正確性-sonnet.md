severity: minor

我只找到三條 minor,沒有 major 或 blocker。

我在 `/tmp/lumos-seat-work/CSharp型錄與業務選擇點/正確性-sonnet/` 用 ast-grep 0.51.2 和 `check.py` 自己重做了一遍,沒跑 dotnet,也沒碰 `/Users/enzo/harness` 底下任何檔。做法是套 w44 差異、把六支規則搬進 `api.yml`/`sbr.yml`、六支樣本併成 `choice-batch2.cs`、再加上 `CS-53` 接收者限定。結果有三點:

- 自檢跑出「74 列,乾節點 3 列,問題 0 個」。
- 拿掉 `CS-55` 的 lambda 本體排除,自檢報 1 個問題,範圍 3 那段說的就是這個結果。
- `CS-53` 的限定在我的樣本上只剩 `r.` 與 `x.Resp.` 兩種接收者會命中。

## 1. 範圍 2 說「不重疊、不留洞」,但 `CS-53` 收窄後,區塊唯一一句的 `(await x).EnsureSuccessStatusCode();` 沒有任何列會挑
severity: minor
blocking: 否 — 這是已知的少檢查方向,實作者不會因此做出壞系統,但計劃的「不留洞」說法與實況不符。
引句:「`CS-53`、`CS-54` 只收大括號區塊裡唯一一句的那種;不是唯一一句的由 `CS-15` 收。」
file: `configs/ast-grep/csharp-choice/rules-choice/sbr.yml`:`CS-15` 的規則排除了「區塊唯一一句」。
file: `evidence/w44-catalog-27rows.diff`:`CS-52` 的規則在整句時只留接收者是呼叫的形狀。

- 輸入:`{ (await http.GetAsync(u)).EnsureSuccessStatusCode(); }`,大括號區塊的唯一一句。
- `CS-15` 因為是唯一一句而排除。
- `CS-52` 因為接收者是括號運算式而排除。
- `CS-53` 因為接收者限定而排除。
- 這個寫法在呼叫外部服務的程式裡很常見,現在這一行三列都不命中,沒有選擇點。
- 〈實務隱患〉說這個形狀「整句只中 `CS-15`」,只有在它不是唯一一句時才成立。
- 建議在範圍 2 或〈不做〉明寫這個洞,不要寫「不留洞」。

## 2. 已知限制列表漏了「lambda 本體」這個形狀,而且它在 EF 裡常見
severity: minor
blocking: 否 — 現有的「壞法編不過、交人放行」流程會接住,只是列表不完整,放行前每趟重跑成本會被低估。
引句:「運算式本體或 lambda 本體的收窄只做在 `CS-52`、`CS-55`,其他整個呼叫的列(`CS-48`、`CS-64`、`CS-65`、`CS-69`、`CS-70`、`CS-71`)在 `void X(...) => idx.IsUnique();` 這種形狀會 CS0201」
file: `evidence/w44-catalog-27rows.diff`:`CS-69` 到 `CS-71` 的規則只排除 `inside expression_statement`,沒排除 `arrow_expression_clause` 或 `lambda_expression` 的本體。

- 句子點名了運算式本體,但沒提 lambda 本體。
- 例:`HasIndex(x => x.K, ib => ib.IsUnique())` 這類 lambda 本體,`CS-69` 命中、拿掉呼叫後剩 `ib => ib`,會編不過(CS0201)。
- 這是我依 EF Core 的 `HasIndex(..., Action<IndexBuilder>)` 多載推的,沒跑 dotnet。⚠ 交編排者決定要不要補列。
- 補上這個形狀,範圍 1 那段已知限制就跟 `CS-52`、`CS-55` 做過 lambda 排除的事實一致。

## 3. 放行事件的資料路徑與〈用詞〉寫的欄位不符,「扣掉編不過處置寫法」那一步照字面做不出來
severity: minor
blocking: 否 — 資料都在帳上,只是讀法寫得不準,撤除判讀的人要自己摸索。
引句:「讀各專案 `docs/.governance-log.jsonl` 裡 `row` 欄等於那一列號的 choice-kill 事件(欄位 `file`、`fp`、`row`、`label`、原因)」
file: `scripts/lumos`:19679 一帶,放行事件是 `gate=lint-new`、`kind=waived`、`scope=choice-kill`,不是 choice-kill 事件。
file: `scripts/lumos`:46835,放行事件的 `file`、`fp`、`row`、`label` 放在 `ck_waive` 底下。
file: `scripts/lumos`:46835,放行理由是 `note` 且只存前 120 字。

- `label` 只有「等價/不是需求/不適用」三種,不含「…編不過…」。
- RETIRE-IF 範圍 1 第一條要判「理由開頭是編不過處置寫法」,只能讀那 120 字的 note。
- 〈用詞〉寫的「原因」欄是 no_result 事件才有的欄位,放行事件沒有。
- 建議把放行事件與 choice-kill 事件分開寫讀法,並寫明理由在 `note` 前 120 字。

## 其餘各節已讀,無 finding
- 列數與草案去向對得上:27 列、31 個候選、草案 37 列去向,以及草案號與 `CS-` 號的對照。
- `CS-53` 的接收者限定行為對得上計劃宣稱。我自己多試了四種接收者:`this.r`、`base.Resp`、`r!`、`x.Items[0]`。前兩種命中,後兩種不命中,符合限定的預期。
- 預期值表的探針行號對得上:biz、res 的行號我對 bundle 還原後的檔逐條核過。殺掉各列的測試名也都出現在 `w40-out/c-*.stdout.txt`。
- `242 + 9` 的挑法比對、`30 + 9 = 39` 行、固定成本約 620 秒的推算,都對得上卷證。
- 引用的函式、常數、測試輔助都存在:`_choice_file_points`、`_cse_real_scan`、`_choice_fp`、`_RULEPACK_SAMPLE_RE`、`_gov_choice_by_row`、`_choice_kill_pick`、`dt_table` 等。
- 微軟 NU1301 頁面確實寫「local source … doesn't exist」。CS1717 那頁我抓到 404,沒能核對,計劃自己也承認沒開原頁。
- 把六支樣本併成一支,`using` 和 `namespace Sample;` 重複出現,在 0.51.2 下標記全部成立,不會因語法樹剖錯而翻轉。
- 圖譜固定席(`csharp規則包`、`規格閘`、`kotlin規則包`)判不影響。這份只加列、規則、樣本和文件;情境題閘讀死 Kotlin 型錄,C# 型錄多一張 `D-` 表不會被接上,`dt_table` 在 C# 型錄上也不會觸發 Kotlin 的檢查。

## 風險類
- 金額(捨入):`CS-59`、`CS-73`、`CS-75` 的分工和排除我讀過沒有洞,`System.` 前綴與具名引數交給 `CS-75`,計劃也有寫。
- 外送(外呼重試):只是把寫法當壞法換掉,不新增送出動作。
- 不可逆(刪除行為、交易):`CS-49`、`CS-66` 與 `CS-61` 到 `CS-63` 只換成兄弟寫法,在使用者自己的測試環境跑,不碰生產。
- 守衛面:新列會進推送前的選擇點問答,放行是逃生口且有帳可查;改測試檔要簽章,計劃都有寫。

最嚴重 severity:minor;blocking 共 0 條。
