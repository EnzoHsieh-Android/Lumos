severity: major

我照鏡頭只讀、只在臨時目錄做實驗,實驗用 w44 差異套在型錄與規則包副本上,用 ast-grep 0.51.2 掃,沒跑 dotnet。臨時目錄已照指令刪除。

## 1. 「可空警告」只是「警告當錯誤」的一小角,編不過的分類與豁免清單建在錯誤的失敗模型上
severity: major
blocking: 是 — 實作者會把型錄說明段、撤除條件和豁免清單(只豁免 CS-50、51、67、68)都照「只有可空警告」寫,結果在一般的「警告當錯誤」專案裡,合法的列會被三成條款撤掉。
引句:「一般寫法以候選計 0/32、以列計 0/28」

- 輸入:`q = q.Include(x => x.L);`,這是累加查詢的常見寫法。我掃了這行,CS-64 命中,拿掉呼叫之後剩 `q = q;`。這是 CS1717,微軟文件標為警告(level 3)。專案開 `TreatWarningsAsErrors` 就編不過。
- 同形的還有 `q = q.IgnoreQueryFilters();`(CS-65)、`q = q.Include(…)` 後接 ThenInclude 的(CS-48),以及 `r = r.EnsureSuccessStatusCode();`(CS-52)。
- 實測探針沒覆蓋這種寫法。cf 變體只設了 `WarningsAsErrors=nullable`(`/private/tmp/claude-501/s/634972713162/scratchpad/w40/work/cf/src/Biz/Biz.csproj:6`)。我在 w40 探針原始碼裡 grep `q = q.` 與 `query = query`,沒有任何命中。
- 引擎也預期過分析器當錯誤:`scripts/lumos` 的 `_CS_COMPILE_ERR_RE` 註解寫了「IDE0005、CA1822 都算」。
- 後果:
  - 「一般寫法 0 個編不過」不成立。
  - 範圍 1 撤除條件裡「最新一筆是壞法編不過的行數超過一列行數三成就收窄或撤」,只豁免四列。上面這些在警告當錯誤的專案裡會批量編不過,合法列會被撤,而且這些放行理由寫「不適用」,也會灌高「超過一半標不適用或等價」那條。
- 需要編排者補:把失敗模型從「可空警告」擴成「警告或分析器當錯誤」,並決定哪些列要豁免、或改以專案設定判定。
- ⚠ 「編不過」這一步沒跑 dotnet 驗,依據是 CS1717 的官方定義加上掃描結果。
- 佐證:`file: /private/tmp/claude-501/s/634972713162/scratchpad/w44/w44-catalog-27rows.diff:169-171`(CS-48 的 `ef.yml` 排除只看 `expression_statement` 與接收者)。

## 2. CS-64「後面緊接 ThenInclude 不收」漏掉明寫泛型的 `ThenInclude<…>`
severity: minor
blocking: 否 — 漏掉的形狀編不過,只會記成「壞法編不過」交人,不會誤判成殺掉或存活。
引句:「`CS-48`、`CS-64` 排除後面緊接 `ThenInclude` 的」

- 輸入:`q.Include(a => a.B).ThenInclude<O, B, Z>(b => b.Z)`。
- 實測:CS-64 命中 `q.Include(a => a.B)`,CS-48 沒命中那個 ThenInclude。
- 原因:排除用的是 `[.]\s*ThenInclude$` 這個正則,成員存取的文字以 `ThenInclude<O, B, Z>` 結尾,對不上。
- 拿掉 Include 後 ThenInclude 接不上,就是 2026-12-05 工作二十四實測過的 CS1061。
- 預期值表 S2 只測了非泛型的那一行。
- 佐證:`/private/tmp/claude-501/s/634972713162/scratchpad/w44/w44-catalog-27rows.diff:173`、`:245`,實驗檔 `edge.cs` 第 8 行。

## 3. CS-52、CS-55 的運算式本體排除只看直接父節點,多一層括號就漏
severity: minor
blocking: 否 — 漏掉會編不過,結果同樣記成「壞法編不過」交人。
引句:「呼叫的父節點是運算式本體(`=> …`)或 lambda 的本體、而且接收者不是另一個呼叫時不收」

- 輸入:`void A3(HttpResponseMessage r) => (r.EnsureSuccessStatusCode());`。
- 實測:CS-52 命中。
- 原因:排除用 `inside` 預設只比對直接父節點,父節點是括號運算式,排除不到。
- 拿掉呼叫後剩 `=> (r)`,回傳 void 時是 CS0201,正是範圍 3 想擋的那一類。
- S6 的五個輸入都沒有括號形狀。
- 佐證:`/private/tmp/claude-501/s/634972713162/scratchpad/w44/w44-catalog-27rows.diff:439-443`。

## 4. CS-61、62、63 只認成員名,比較與 `nameof` 也會被問「巢狀交易要不要回滾」
severity: minor
blocking: 否 — 多出來的是要人放行的雜訊,不是漏判。
引句:「不該挑 CS-62:樣本 tx.cs 的 `var own = f.Required;`」

- 輸入:`if (t == TransactionScopeOption.Required) {}` 和 `nameof(TransactionScopeOption.Required)`。
- 實測:兩處都命中 CS-62,各被換成 `RequiresNew`。
- 這兩個位置不是 `new TransactionScope(…)` 的引數,所問的業務題完全不適用,只能人工放行「不適用」。
- CS-59 與 CS-73 是限定在呼叫裡,這三列沒有同樣的限定。
- 樣本只擋「別的型別的同名成員」,沒擋「同型別但不在建構引數位置」。
- 附帶:規則的 `^` 錨定讓 `global::System.Transactions.TransactionScopeOption.RequiresNew` 完全不命中,屬於少挑,不影響正確性。
- 佐證:`/private/tmp/claude-501/s/634972713162/scratchpad/w44/w44-catalog-27rows.diff:533-566`,實驗檔 `edge.cs` 第 11、12 行。

## 5. CS-56 沒限制指派運算子,`+=` 也被換成 1
severity: minor
blocking: 否 — 只是多挑到一個無意義的壞法,放行即可。
引句:「`MaxRetryAttempts = N`(N 不是 1)→ `1`」

- 輸入:`o.Retry.MaxRetryAttempts += 2;`。
- 實測:整數字面值 `2` 命中 CS-56,規則只看 `inside: assignment_expression` 加 `left` 的正則,沒查運算子是不是 `=`。
- `0x3` 這種寫法也會命中,這是合理的。
- 佐證:`/private/tmp/claude-501/s/634972713162/scratchpad/w44/w44-catalog-27rows.diff:512-517`。

## 6. 預期值表 S2 引用的證據路徑在文件裡沒定義
severity: minor
blocking: 否 — 只影響實作者能不能重現,不影響型錄內容。
引句:「/private/tmp/claude-501/s/634972713162/scratchpad/w60/out/s2-marker-flip.txt」

- `w60` 不在〈用詞〉,也不在附錄 A 的材料位置表(只有 w14、w21、w24、w29、w40、w42、w44)。
- 這是 S2「命中標記改成不中時自檢要報問題」的唯一證據。
- 該路徑不在可讀的證據清單內,我讀不到,無法核對它寫的「報 1 個問題、離開碼 1」。
- ⚠ 編排者需自行確認這份證據存在,並把 w60 補進附錄 A。

## 已讀,無 finding 的項目

- **`samples/edits/` 放在掃描目錄底下**:我把 8 支改動行輸入複製進去再跑 `--choice-pack` 自檢,仍是「74 列,乾節點規則 3 列,問題 0 個」,離開碼 0。
  - ast-grep 會遞迴掃進去,但標記只讀第一層,而 `_choice_operand_problems` 的運算元檢查對這 8 支也沒報問題。
  - 這一版的計劃沒有說明自檢會掃進 `edits/`,但結果沒問題。
- **撤號列被誤用**:`_choice_retired_problems` 同時查表和 `rules-choice/` 的規則 id,CS-57 不會被重用,範圍 1 與 S1 的寫法站得住。
- **一行同時命中多列**:`x.Prop(a=>a.V).IsRowVersion();` 同時命中 CS-15 和 CS-71,是不同節點、同一行,CS-71 屬 API 第 1 級必贏,與〈實務隱患〉的說法一致。
  - 同一行有兩個 `Include(...)` 時只挑最左邊那一個,也一致。
- **有編譯期單獨處理的形狀**:`FirstOrDefaultAsync<O>(…)` 與方法群組不命中是規則刻意排除,不是漏洞。
- **只改 `.cs` 的推送、空專案或沒有測試的專案**:新增的 `.cs` 樣本與 `edits/` 檔案要先被專案宣告成 C# 才會進挑選,語言表 `declared_by: config` 說明本工具鏈 repo 不會被自己的閘掃到。新列沒有改變「沒測試」時的處置路徑。
- **圖譜固定席**:`csharp規則包`、`規格閘`、`kotlin規則包` 三個節點,這份設計只加表列、規則和樣本,不碰引擎與挑法,不影響它們宣稱的行為;三級挑法與一行一個的合約維持原樣。

最嚴重 severity:major,blocking 共 1 條(第 1 條)。
