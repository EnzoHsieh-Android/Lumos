severity: minor

整體判斷:第三批在分層、命名、寫法上跟前兩批對得上,沒有發現第二種做法或放錯層。只有三條小的不一致,另有一個保留意見。

我跑了 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k cs_choice_b3`,結果 422 過、0 敗。沒有改動 `/Users/enzo/harness/lumos-csharp-choice-b2` 裡任何檔,也沒有在 `/tmp/lumos-seat-work` 建任何東西,所以沒有暫存要清。

## 問 1:分層與放置,對齊

- **規則放哪**:規則檔照類別接在檔尾,跟前兩批同樣做法。CS-76 到 80 與 CS-84 到 120 在 `api.yml`,CS-82、83 在 `aor.yml`,CS-81 在 `uoi.yml`。規則 id 就是型錄列號。
- **排除條件寫在哪**:全部寫在規則本體(`not` / `any` / `all`),型別前提只用既有的「運算元是字串」放在型錄欄。這跟 `api.yml:739-743`(CS-60 的指派左邊排除)和 `api.yml:703-723`(CS-59 的 `constraints`)同一層。第三批沒有把排除搬進引擎。
- **對應方式**:
  - 樣本另開 `choice-batch3.cs`,沒有插進舊樣本檔,跟 `choice-batch2.cs` 的理由一致。
  - 型錄表順序按列號,說明段照第二批切成三段(起頭段、跟既有列的分工、已知限制),都排在撤號行之前,跟 `checks-catalog.md:52-80` 同形。
- **測試輔助函式**:測試重用 `_cse_tables`、`_cse_cands`、`_cse_real_scan`、`_csb_marks`、`_csb_segs`、`_csb_kw`、`_css_pack_copy`、`_ktpack_sg`。沒有重寫既有輔助函式的功能。

## 問 2:命名與寫法,大致對齊

- **型錄欄位與樣本標記**:欄位順序、`(無)`、`—`、出處放網址再加驗證筆記的寫法,跟第二批一致。樣本標記格式是行尾 `// HIT CS-n` / `// MISS CS-n`,同 `choice.cs`。
- **測試結構**:
  - 測試用 `t_cs_choice_b3_*` 命名,結構對應 `t_cs_choice_biz_*`:列的形狀、樣本、不引新詞、候選逐列。
  - 文件字串用「[計劃 S#] … 判準來源 … 翻紅釘」格式。
  - 釘值表用 sha256 前 16 字,算法沿用 `_csb_segs`。
- **既有測試的調整**:既有測試裡寫死 69 的地方都改成 114。原本拿 CS-99、CS-98 當假列號的測試,改成 CS-9999、CS-9998,避免撞到新列。這是必要的,不算分歧。
- **規則寫法**:
  - CS-88 到 95 的列舉成員寫法照 CS-41(`not: inside: not:` 加正則),再加指派左邊排除,同 CS-60。
  - CS-97 到 120 的被呼叫成員名照 CS-19。
  - CS-104、105 的整個呼叫照 CS-64。

## 問 3:第二種做法

- 沒有發現會讓兩處說法分岔的做法。
- CS-76 到 80 與 CS-101 用「沒被呼叫的成員名」新形狀,`api.yml` 開頭註解已說明跟 CS-19 不同的理由。
- CS-81 沒有收 `while` 條件和 `&&`/`||`,跟 Kotlin C-17 不同,理由寫在規則註解和型錄。
- ⚠ 交編排者:第二批的測試輔助函式(`_csb_new_hits`)與兩處負向檢查仍是無上界的「CS-48 起」。這三處是:
  - `scripts/test_lumos.py:172950` 的 `_csb_new_hits`(其中 `scripts/test_lumos.py:173133` 的負向檢查直接寫 `>= 48`)。
  - `scripts/test_lumos.py:173165` 的 `no_same_node`。
  - `scripts/test_lumos.py:173452` 的 S12 `對應決策表` 檢查。

  作者只把 `rows_wellformed` 與 `no_new_vocab` 兩支改成 `48 <= … <= 75`,處理不一致。目前我用 ast-grep 掃 `samples/`,同節點命中 0 對,沒有紅,所以不列為 finding。我沒有跑那幾支測試(派工詞不准)。

## 發現

### a1 候選欄不是引擎實際換出來的字面
severity: minor
blocking: 否
引句:「候選欄的 `$A - $B` 實際換出來是 `$A -= $B`(引擎只換運算子記號的第一個字元,後面的 `=` 留著)」
file: `skills/csharp-idioms/checks-catalog.md:158`(CS-83 在 :159)
- **不一致**:前 69 列的「候選壞法」欄都是引擎照字面套用的樣板。只有 CS-82、83 的欄位寫 `$A - $B`,實際換出來是 `-=`。
- **失敗場景**:有人看 `lumos choice-points` 或型錄的候選欄,會以為壞法是把 `+=` 換成 `a - b`。要讀規則欄才知道是 `-=`。
- **已有緩解**:規則欄已寫明,測試 `t_cs_choice_b3_candidates`(CS-82、83 的釘值)也釘住實際換出來的行。所以只是說法分岔的風險,不會讓行為出錯。
- **判不準的點**:要不要為此另開新的候選寫法,是設計取捨,交編排者決定。

### a2 CS-77 到 80 照抄 CS-76 的例子,例子裡的成員名對不上
severity: minor
blocking: 否
引句:「①引數就是這個成員存取(Math.Ceiling(ts.TotalMinutes));②引數是一個二元運算式」
file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:944`(CS-76 的 TotalDays 規則,CS-77、78、79、80 在 :989、:1034、:1079、:1124 同一句)
- **不一致**:`TotalDays`、`TotalHours`、`TotalSeconds`、`TotalMilliseconds` 四條規則的註解,例子都寫 `ts.TotalMinutes`。
- **同樣的問題在型錄**:`checks-catalog.md:152-156` 的 CS-76、77、79、80 規則欄也都寫「(`ts.TotalMinutes / 60`)」。
- **失敗場景**:只讀 CS-76 那一列的人會以為例子對應 `TotalMinutes`。
- **影響範圍**:規則的正則本身是對的(`^TotalDays$` 等),只有說明文字不一致。

### a3 批次說明註解的位置跟第二批不同
severity: minor
blocking: 否
引句:「# 第三批(CS-76 起,2026-12-08,常見業務寫法的兄弟互換):照類別接在這支檔尾端。」
file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:918`;對照第二批在 `configs/ast-grep/csharp-choice/rules-choice/api.yml:1-3` 與 `configs/ast-grep/csharp-choice/rules-choice/sbr.yml:1`
- **不一致**:第二批把「這批規則接在檔尾、有哪些列號」寫在檔頭。第三批改成寫在檔中間第一條新規則前。
- **失敗場景**:`api.yml:1-2` 仍寫「接在這支檔尾端(CS-48、… CS-73 到 CS-75)」。只讀檔頭的人看不出檔尾還有第三批的 CS-76 到 CS-120。
- **影響範圍**:不影響行為,只影響說法一致。
