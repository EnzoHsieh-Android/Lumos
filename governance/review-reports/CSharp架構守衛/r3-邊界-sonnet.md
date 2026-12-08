severity: minor

這一席替極端輸入說話,涵蓋 `--root`、`--scope`、舊檔清單、開關、資料檔格式五類,大部分都扛住了。

我實跑了 Python 產生器的 `--root`、`--scope`、`--node` 約 40 組輸入。另跑了 3 次 dotnet:一次是把資料檔的 `NamesIn` 與 `CommentOrString` 單獨抽出來,餵 19 種 C# 原始碼;一次是 `--root Types` 的完整編譯;還有一次是第一次 `dotnet run` 前的環境檢查,沒有算實跑結果。

**Finding 1(`--root` 撞名):`--root` 若與 `ArchRuleDefinition` 的靜態方法同名,產生器 rc 0,產出編不過。**
severity: minor
blocking: 否。只有取這種根名字的專案才中,而且編譯期就大聲紅,不會靜默放行;不改,實作者不會做出壞系統。
- 引句:「csharp 的範圍要涵蓋四個層專案(少一層就擋、點名缺哪一層);`--root` 查 C# 保留字與長度」
- 設計段落:修訂版五的產生器一行,以及〈範圍〉1 的 `root_reserved` 與 `root_max`。設計只擋 C# 保留字與長度,沒擋跟測試碼自己用的名字撞的根。
- 重現:假專案放 `src/Types.Domain` 等四層,執行 `arch-template csharp --root Types … --legacy all`,rc 0。把 `--print test` 的輸出依檔頭拆檔後 `dotnet build`,出現數十條 `error CS0118: 'Types' is a namespace but is used like a variable`。
- 原因:根命名空間 `Types` 讓 `Types.Architecture.Tests` 在全域建出 `Types` 命名空間,蓋過 `using static ArchRuleDefinition` 的 `Types()`。
- 同形狀:`--root Classes`、`Interfaces`、`Attributes`。根的任一段都會中,例如 `Shop.Types` 的命名空間 `Shop.Types.Architecture.Tests` 也會蓋過。
- 我沒實跑 `Classes` 等名字,是照同一個機制推的。`--root System` 我也沒編譯,只確認產生器在缺層專案時照常擋下(rc 2)。
- file: `scripts/lumos:70228`(`_arch_tpl_root_error`)只查樣式、保留字、長度。
- file: `scripts/templates/csharp-arch-target.md:593`(第 593 行等處)與 `scripts/templates/csharp-arch-target.md:182`(`namespace {{ROOT}}.Architecture.Tests;`)是撞名的來源。
- 建議:`root_reserved` 再加這幾個名字,或改成 `ArchRuleDefinition.Types()` 這種全限定寫法。

**Finding 2(型別名比對):逐字識別字 `@event` 的型別抽不出來。**
severity: minor
blocking: 否。罕見,錯的方向是偏嚴,不會漏查;若不改,頂多採用當天多紅一條。
- 引句:「規則要認的 9 個型別名寫死成 C# DDD 範本的命名。」
- 設計段落:〈拿不準〉清單與 LegacyList 的 `Token` 樣式。
- 我把資料檔的 `NamesIn` 抽出來實跑:`namespace A; public class @event {} public class Z {}` 只得到 `A.Z`。
- file: `scripts/templates/csharp-arch-target.md:324`(`Token` 的 `(\w+)` 不收 `@`)。
- 結果:列在舊檔清單的 `@event` 沒進清單型別集合,採用當天不受豁免。檔案不在清單上時,也不會被當成新型別。
- 設計的〈拿不準〉沒列這一項,補一行即可。

**其他逐項問過、不成立,已讀,無 finding:**
- **`--root` 的形狀:**
  - 空字串、尾端點號、數字開頭的段(如 `Shop.2x`)都在樣式檢查被擋。
  - 195 字被擋;194 字的上限我沒實測編譯(第二輪的實跑結果沿用)。
  - 保留字 `class` 被擋。
  - `var`、`global`、`Class` 這類情境關鍵字或大小寫變體不擋,規格也這樣寫。
  - 單段 `_`、`Domain`、`System` 不擋,產生器只會因為找不到對應的層專案名而擋,沒有誤放。
- **`--scope` 的形狀:**
  - 結尾斜線 `src/Shop.Domain/` 被正規化,實測 rc 0。
  - 單段 `src`、重複給同一個目錄、不存在或是檔的路徑、含空白或中文的路徑,都被擋。
  - 含空白的路徑錯誤訊息講的是「沒有已追蹤的檔」,不是「路徑有空白」,但結果是擋下。
  - 互相包含的 `src` 搭 `src/Shop.Domain` 先被「少於兩段」擋掉;我沒測到兩個都合法、一個包著另一個的情形。
- **`--node`:**
  - `none` 與 `NONE` 被擋。
  - 空字串、`Systems/`、`a/b/c`、`../x`、含反斜線的名字都被擋。
  - 含引號、`{{ROOT}}`、空白、`$`、反引號的 `Systems/…` 名字照放行。
  - 這些名字只進節點標題一處,單次掃描替換不會二次展開,因此無害。
- **舊檔清單解析(`NamesIn`,19 種輸入)全部合理,逐類結果如下:**
  - 全域命名空間、檔案範圍命名空間、巢狀命名空間累加、並列命名空間各算各的、泛型巢狀、`record struct`、`enum`,都得到預期全名。
  - 大括號出現在字串、字元、註解、`#region`、`#warning`、屬性參數裡,都不影響配對。
  - 雙檔案範圍命名空間回 NULL,走 L00,與設計一致。
  - `foreach (var record in …)` 會多收一個名為 `in` 的偽型別 `A.X+in`,無害,偏嚴那一側。
  - 字元字面值裡的雙引號出現在內插字串中(`$"{(c == '"' ? 1 : 2)}"`),字串樣式會對不齊,但這次測例剛好因為只有一個命名空間而退回 bare 路徑,得到正確結果。
  - 我沒構造「對不齊且多命名空間」的輸入,所以那條組合沒驗過。
- **資料檔(frag、佔位字、test 塊):**
  - 我只讀了 `_arch_tpl_compose` 的程式。frag 同名重複、撞到產生器佔位字、frag 內文再含佔位字、test 塊零支或多支函式,都有明確拒絕。
  - frag 定義寫在使用它的塊之後也成立,因為填字在最後才做。
  - 這一區我沒另外跑變異或實測,記為「讀碼確認」。
- **開關組合:** csharp 不收的 `--modules single` 與其他 Android 開關,在 `_arch_tpl_args_error` 被擋。
- **實務隱患逐類:**
  - 併發、回滾:無。產生器只讀不寫;回滾我沒做新舊輸出比對,這一席不派回滾。
  - 效能:`WalkScopes` 已剪枝 `bin`、`obj`、`node_modules` 與連結目錄,並只走一次。
  - 資源釋放:無。
  - 守衛面:除了 Finding 1(該拒絕卻產出壞檔,且是編譯期紅,不是靜默放行),我沒找到邊界輸入下產出的測試靜默放行的情形。

**沒查:**
- 第二輪「清單型別名累加外層型別」在 `#if` 對不齊的檔上的行為,設計自己已列在〈拿不準〉。
- 25 條規則在極端型別形狀下的語意(例如全名帶 `+` 的巢狀型別對 `NameEndsWith` 的影響),以及 xunit v3 換法的實跑。
- r1-preflight.md 第 ④ 類的改前改後逐條對照:我沒讀,這一輪火力放在邊界輸入。

最嚴重為 minor,blocking 共 0 條。

我的臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/CSharp架構守衛/邊界-sonnet`)。
