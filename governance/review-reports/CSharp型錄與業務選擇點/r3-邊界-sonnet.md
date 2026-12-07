severity: minor

審完整份快照,重點放在 r3 新改的段落。實驗都在 `/tmp/lumos-seat-work/CSharp型錄與業務選擇點/邊界-sonnet/` 的複本裡跑。做法是把 w44 差異套到型錄、規則和樣本的複本上,再照範圍 1 併成 `api.yml`、`sbr.yml`、`choice-batch2.cs`,用真的 ast-grep 0.51.2 和 `check.py --choice-pack` 跑。

併檔後的自檢報「74 列、問題 0 個」,所以六支樣本串成一支、檔內有多個 `namespace Sample;` 都剖得過。`CS-53` 加接收者限定後,樣本多三行 MISS 再跑仍是 0 個問題;把限定拿掉就報 3 個問題。範圍 3 這一段說法成立。

## 1. 條款 S5 的「依 id 切段逐位元組相同」照範圍 1 併檔會自己紅
severity: minor
blocking: 否 — 實作者跑第一次測試就會看到紅,屬於測試規格沒寫清楚,改法有很多種,不會做出壞系統。

引句:「規則依 `id:` 切段,比對前去掉段尾空白與 `---`;型錄列依那一列整行比」

w44 差異的規則檔每支開頭都有檔頭註解,放在第一條 `id:` 之前。我把六支併進 `api.yml` 後,用「依 `id:` 切段、去掉段尾空白與 `---`」的切法比對,第一批最後一條 `CS-47` 的段尾多了「# 後半批(業務寫法)EF Core 查詢與關聯…」兩行。S5 就會因為一條沒動的第一批規則而紅。`sbr.yml` 沒中,因為 `CS-53`、`CS-54`、`CS-72` 前面沒有檔頭註解。

計劃只寫「規則 id、樣式、排除照 w44 差異不變」,沒交代檔頭註解怎麼處理,也沒說切段要不要把註解歸給下一條。這些註解還寫著「接在檔尾」「寫法照 api.yml」,併檔後是過期說明。

佐證:`/tmp/lumos-seat-work/CSharp型錄與業務選擇點/邊界-sonnet/w/configs/ast-grep/csharp-choice/rules-choice/api.yml`。第一批舊檔在 `/Users/enzo/harness/lumos-csharp-l2b/configs/ast-grep/csharp-choice/rules-choice/api.yml`,每條規則之間只有 `---` 加 `id:`,沒有註解。

## 2. 〈用詞〉「C# 消費專案的帳」把放行事件和 choice-kill 事件混成一種
severity: minor
blocking: 否 — 讀帳的人多讀一下程式就能對上,不會讓程式壞,只會讓 8 週後照字面 grep 的人找不到放行事件。

引句:「讀各專案 `docs/.governance-log.jsonl` 裡 `row` 欄等於那一列號的 choice-kill 事件(欄位 `file`、`fp`、`row`、`label`、原因)」

實際上兩種事件的欄位不同。

- 放行事件是 `gate: lint-new`、`kind: waived`、`scope: choice-kill`。`label`、`row`、`file`、`fp` 在統計列的 `ck_waive` 底下,理由寫在 `note`(截 120 字)。
- choice-kill 的壞法事件才是 `gate: choice-kill`。`row`、`reason` 在頂層,`file`、`fp` 在 `ck` 裡,沒有 `label`。

照字面只撈 choice-kill 事件,看不到 `label`,也看不到放行理由。這會影響撤除條件「放行過半」的分子和〈回退〉「複核放行」兩處。

佐證:`scripts/lumos:19679`(`ck_waive` 只收 label、row、decl、file、fp)、`scripts/lumos:46835`(放行理由寫進 `note`)、`scripts/lumos:18784`。

## 3. `CS-53` 接收者限定留下沒記錄的缺口,範圍 2 的「不留洞」不成立
severity: minor
blocking: 否 — 缺口方向是少問,不會挑錯;但「不留洞」是計劃自己的宣稱,實測不成立。

引句:「跟既有列的分工(不重疊、不留洞)」

引句:「接收者是呼叫或 `await` 的(`(await http.GetAsync(u)).EnsureSuccessStatusCode();`、`Send().EnsureSuccessStatusCode();`),刪整句會連請求一起刪」

併檔複本加了 `CS-53` 限定後,我掃了這幾個形狀。

- 區塊唯一一句 `(await http.GetAsync(u)).EnsureSuccessStatusCode();`:所有列都不中。`CS-15` 排除唯一一句,`CS-53` 被限定排除,`CS-52` 不收陳述層級且接收者是括號。這是 EnsureSuccessStatusCode 最常見的寫法之一,卻沒列進已知限制,也沒列進〈不做〉。
- 同一句不是唯一一句時,只有 `CS-15` 會中,而它刪整句同樣連請求一起刪。計劃拿這個理由收窄 `CS-53`,卻不收窄 `CS-15`,理由不一致。
- 限定只查有沒有 `invocation_expression`,不查 `await`。`(await t).Resp.EnsureSuccessStatusCode();`(`t` 是已存在的 Task 變數)照樣命中 `CS-53`,刪掉會連 `await t` 一起刪,正是計劃說要避免的情形。

佐證:`/tmp/lumos-seat-work/CSharp型錄與業務選擇點/邊界-sonnet/w/e.cs` 的掃描輸出是 `CS-15` 中第 3 行、`CS-52` 中第 4 行、`CS-53` 中第 6 行,第 2 行(唯一一句的 await 形狀)沒有任何列命中。

## 4. 「整個呼叫」列在回傳值、指派、引數位置會命中,而且拿掉呼叫後多半編不過,已知限制沒列
severity: minor
blocking: 否 — 結果是記成「壞法編不過」交人放行,跟其他已知形狀同一條處置路徑,只是清單宣稱不完整。

引句:「規則排除不到、壞法編不過的形狀(不改規則;規則改了要重跑〈開工前硬門〉)」

我用 w44 的 `CS-55` 規則掃了以下形狀,三種都命中,不在排除範圍內:

- `return b.AddStandardResilienceHandler();`
- `var h = b.AddStandardResilienceHandler(); h.Configure(...)`
- `Use(b.AddStandardResilienceHandler())`

拿掉呼叫後,回傳型別或後續成員對不上。回傳形狀是常見的自寫 helper。同一類形狀也會出現在 `CS-64` 的 `Include`(`var q = ….Include(…)` 之後再接 `ThenInclude`),以及 `CS-69` 到 `CS-71`。計劃的已知限制只列了運算式本體、多一層括號、明寫泛型三種。S11 又規定「補跑中新發現的殺不掉或編不過形狀要排除或不收」,「已列入已知限制的除外」。這幾種沒列進去,實作者會被逼著去改規則,或不知道該不該改。

佐證:`/tmp/lumos-seat-work/CSharp型錄與業務選擇點/邊界-sonnet/t/s.cs` 對 `CS-55` 的掃描輸出,第 11 到 13、15 行命中。

## 已讀、無 finding 的部分

- 範圍 6 的〈情境決策表〉:`dt_table` 的八欄表頭字、`D-` 連號檢查都和計劃一致,「(無)」觸發字和「主:(無);例外:(無)」都合法。`scripts/lumos` 的情境題閘確實只讀 Kotlin 型錄(`_KT_CATALOG_REL`)。
- 臨時關閉做法:`LUMOS_CHOICE_SINCE_CSHARP` 設未來日期、總開關 `LUMOS_CHOICE_SINCE` 連 C# 一起關,兩者都和 `_choice_lang_since` 相符。
- 空號 `CS-57`:`_choice_retired` 要求「已撤列號」整節恰好一行、`_choice_retired_problems` 擋表與規則 id 重用,都和計劃相符。
- 範圍 4 的兩處「47 列」:`scripts/test_lumos.py:163019` 與 `:163975` 確實是寫死 47 的兩處斷言。
- 引用的函式與常數都存在:`_choice_file_points`、`_cse_real_scan`、`_choice_hit`、`_choice_fp`、`_gov_choice_by_row`、`_RULEPACK_SAMPLE_RE`(`scripts/lumos:84537`)、`_CHOICE_MAX_MUTANTS`、`_LINT_SARIF_MAX_BYTES`。
- `RULE:CS-71` 的 `[retire:when-gone:…api.yml::IsRowVersion]`:併檔後 `IsRowVersion` 只出現在 `CS-71` 的訊息和樣式,與計劃說法一致。
- 開工前硬門的數字(77 筆、12 筆編不過、67 行、9 行少掉)內部加得起來。
- 沒查證的兩條引用:SonarQube 熱點頁網址(超出可查範圍)、CS1717 的「層級 3 警告」(我試的微軟頁網址回 404,沒查到)。

## 風險類

- 金流、對外送出、不可逆:無。計劃只加型錄列、規則和樣本檔,不新增任何送出或扣款路徑,新增檔可整批逐項刪除。
- 自我治理(守衛面):有。上面第 1 項是 S5 測試規格的問題,第 4 項是已知限制清單不完整。放行是既有逃生口,計劃有交代。
- 效能:有。超長鏈輸出量的段落已有實測和處置,我沒發現新的放大路徑。

最嚴重等級:minor,blocking 共 0 條。
