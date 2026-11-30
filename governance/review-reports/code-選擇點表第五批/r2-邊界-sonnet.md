severity: minor

鎖檔 `.warming` 不存在,沒有可處理的鎖。實驗檔都在 `/tmp/lumos-seat-work/code-選擇點表第五批/邊界-sonnet/`,對 repo 只讀,沒改檔。repo 的 `git status` 只多出別人的 `r2-dispatch.json`。

## 已實跑,與計劃相符的部分

`check.py` 回報規則 228 條、問題 0 個。`-k choice_points_batch5` 共 31 項全過。

**〈天花板〉第 2 條**,逐項實跑一致:
- 以下寫法都不命中:`this.inclusive`、`this.launchSingleTop`、`popBackStack<Login>(true)`、`androidx.room.OnConflictStrategy.REPLACE`、`import … as OCS` 後的 `OCS.REPLACE`、裸 `KEEP`、`ListenableWorker.Result.retry()`、`RxWorker.createWork()` 裡的 `Result.retry()`。
- `.` 與常數名之間夾註解不命中,型別名與 `.` 之間夾註解照樣命中。

**〈天花板〉第 6、7 條與 `_choice_also`**:我用 C-56 和 Flow 的 C-19 呼叫 `_choice_also`,檔頭各種寫法的結果如下。

| 檔頭寫法 | 結果 |
|---|---|
| 單獨 import | 補 |
| `saveable.*` | 補 |
| Tab 分隔、行尾 Tab、`;` 同行兩句 | 補 |
| CRLF、BOM、`@file:` 在前、結尾沒換行 | 補 |
| `java.util.*`、`org.junit.*`(第 6 條所述取捨) | 補 |
| `runtime.*` | 不補 |
| `androidx.compose.*`(上層萬用) | 不補 |
| 沒有 import | 不補 |
| `remember as rem`(第 7 條所述) | 不補,壞法確實編不過 |
| 檔頭只有註解掉的 import | 不補 |
| import 出現在程式碼之後 | 不補 |

**第 8 條**:
- 一行放 3000 個 `launchSingleTop = true`,輸出 831,831,532 位元組,修前規則是 415,927,759。
- 一行放 3000 個 doWork 裡的 `Result.retry()`,輸出 250,705,914 位元組,修前規則是 0。
- 3000 個單獨的 `val x = true;` 輸出 0 位元組。「`true`/`false`、`Result.` 這類常見觸發詞」說得過寬,只有落在規則情境裡才會爆。這是措辭精度,不影響行為。

**巢狀深度**:400 層巢狀約 0.4 秒,400 層 `popUpTo` 加 2000 個 `inclusive = true` 約 1.4 秒,輸出 1.2MB,都沒爆。

## 發現

### 發現 1:樣本沒有近似名稱的 MISS,放鬆名稱錨定,`check.py` 與測試照綠

severity: minor
blocking: 否
引句:「            has: {kind: simple_identifier, regex: '^doWork$'}」

- 位置:`configs/ast-grep/kotlin-choice/rules-choice/api.yml` 的 C-57、C-70、C-71,以及 `samples/choice-batch5.kt`。
- 失敗場景:我在 `/tmp/lumos-seat-work/code-選擇點表第五批/邊界-sonnet/mut/ast-grep` 的規則複本裡,各拿掉一次 `^…$` 錨定(`^doWork$`、`^Result$`、`^OnConflictStrategy$`)。三個改壞版本跑 `check.py`,樣本相關抱怨都是 0 條。
- 三種改壞同時存在時,探針 `/tmp/lumos-seat-work/code-選擇點表第五批/邊界-sonnet/in/p.kt` 多出命中:
  - `fun doWorkHelper(): Result = Result.retry()` 命中 C-70。
  - `MyResult.retry()` 命中 C-70。
  - `MyOnConflictStrategy.REPLACE` 命中 C-57。
  - 原規則在同一探針上是 0 命中。
- 原因:樣本的 MISS 只有 `other.retry()`、`Other.REPLACE`、`helper()`、`k()`、`r()`,名字都不含被限定的詞。
- 對照:拿掉 `stopBy: end`、`stopBy: {kind: function_declaration}`、具名引數排除、空引數限定這四種改壞,樣本都會紅。
- 判成 minor 是因為規則現況是對的,風險在日後被改鬆。依判準第二種寫法,「doWork 本體限定」「型別名限定」是條款,也可判 major,請收貨時裁。
- 補法:各加一行近似名稱的 MISS,例如 `fun doWorkHelper() = Result.retry()`、`MyResult.retry()`、`MyOnConflictStrategy.REPLACE`。
- 歸因:有證據的原有漏查。`git diff 01f2a8179..4b45f2d9c` 顯示樣本只改第一行註解,規則只改 message,錨定與樣本兩版相同。

### 發現 2:〈天花板〉第 2 條「漏判」清單不全

severity: minor
blocking: 否
引句:「語法樹沒有型別:同名自訂函式或型別分不出;以下寫法漏判(不產壞法、不留痕):位置引數的 `inclusive`」

- 位置:計劃〈天花板〉第 2 條。
- 實跑發現以下寫法同樣漏判,但清單沒列:
  - `androidx.compose.runtime.saveable.rememberSaveable { 0 }`
  - `this.rememberSaveable { 0 }`
  - `launchSingleTop = (true)`
  - `builder.launchSingleTop = true`
- 這些寫法在規則認「第一個識別字」或「賦值左邊整段字串」的設計下一律漏判。清單的 `this.` 與完整套件名只是舉例,不是窮盡。
- 補法:加一句「接收者限定、完整套件名、括號包住的字面值亦同」。
- 歸因:有證據的原有漏查。這段計劃文字與這幾條規則,修前修後都沒動。

## 三問

1. **原問題的修復效果**:
   - 修補只動 `_choice_also` 的 `lower` 條件(拿掉 `p[:-2] != pkg`)、抽出 `_situation_rule_import_path`,以及 message 前綴。
   - 我載入修前版(`01f2a8179`)與修後版,對同一批 30 種 C-56 檔頭寫法與 8 種 Flow 檔頭比較回傳值,兩版完全一致(`diff` 為空)。
   - 所以修補沒有改變行為,也沒引入新差異。與批前(`1e565ed`)的差別是補 import 的範圍變寬,由測試釘住,屬設計取捨。
2. **修補處的相鄰路徑**:
   - 前三批 Flow 列的「沒有 import」「`kotlinx.coroutines.*`」「`kotlinx.coroutines.flow.*`」照舊不補。
   - 單獨 import 與別名 import 照舊補。
3. **新發現的同一案例修前修後**:兩條都是修前修後同結果,見各條歸因。

## 未驗範圍

- 沒跑完整的 `lumos choice-points` 端到端:臨時 repo 缺知識圖譜(`docs/*-knowledge`),被擋下。端到端只靠 `_choice_also` 直呼加 ast-grep 實跑涵蓋。
- `import … as\n  rs` 與 import 路徑折行,實跑都回 None,但我不確定 Kotlin 是否允許這種寫法,沒列為發現。
- 效能:`_choice_also` 每次呼叫要剝整份檔的註解,3.7MB 約 297 毫秒,1.2MB 約 98 毫秒,100KB 約 5 毫秒。批前的 Flow 列就有同樣做法,我沒量到會超過每提交 10 秒預算的實際檔案,所以不列發現。

最嚴重 severity:minor;blocking 共 0 條
