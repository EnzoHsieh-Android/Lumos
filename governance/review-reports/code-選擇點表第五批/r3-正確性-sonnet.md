severity: minor

固定席沒附(鏡頭超時),我沒有算圖譜節點,下面只回答派工詞的鏡頭。

實驗在 /tmp 複本(`ab7f1a8fa` 檢出)做,做完已刪。每次改完都實跑 `python3.14 scripts/test_lumos.py -k choice_samples_batch5`,基準是 57 passed。

### Finding 1:名稱錨定被改鬆後,測試仍綠的缺口
severity: minor
blocking: 否
file: `configs/ast-grep/kotlin-choice/rules-choice/api.yml:715,782,787,799,846,960,980`(以及 `739,872,954,973` 等型別名行)
場景:我把 C-56 到 C-71 每條 `regex` 的 `^` 與 `$` 各拿掉一次,共 78 個變異。沒被殺掉的有兩類,補樣本行就能殺掉:
- 去掉左 `^` 的變異,對應的「前綴近似名」沒有樣本行,測試仍綠。
  - 名稱是 `rememberSaveable`、`inclusive`、`popUpTo`、`popBackStack`、`launchSingleTop`、`doWork`。
  - 具體輸入:`fun redoWork(): Result { return Result.retry() }` 會被改鬆後的 `doWork$` 命中。`xrememberSaveable { … }` 和 `xinclusive = true` 也一樣。
  - 型別名的左側有 `My…` 樣本,所以 `^Result`、`^OnConflictStrategy`、`^ExistingWorkPolicy` 去掉 `^` 都會紅。
- 去掉右 `$` 的變異,型別名沒有「後綴近似名」樣本,測試仍綠。
  - 型別名是 `OnConflictStrategy`、`ExistingWorkPolicy`、`ExistingPeriodicWorkPolicy`、`Result`。
  - 具體輸入:`ResultX.retry()` 或 `OnConflictStrategyX.REPLACE`。
  - 樣本有 `REPLACE_X`、`retryX` 這類常數與方法後綴,但沒有型別名後綴。
- 其餘存活的變異是等價變異,不算缺口:
  - `^(\?\.|\.)\s*NAME$` 去 `^`,因為節點文字本來就以 `.` 開頭。
  - `^true$`、`^false$` 去任一側,因為 `boolean_literal` 只有這兩個值。

引句:「("MISS", "C-62", "{ launchSingleTopX = true }"), ("MISS", "C-60", "{ popUpTo(\"login\") { inclusiveX = true } }"),」

歸因:未判定。這一類缺口在修前 `4b45f2d9c` 與修後都存在,修補只加了後綴型與 `My` 前綴型。我沒有逐項跑修前版本,所以不判回歸或原有。

### Finding 2:`_choice_also` 對無關萬用 import 的行為,與計劃「前三批行為不變」的說法不符
severity: minor
blocking: 否
file: `scripts/lumos:79552`(`lower = [p for p in paths if … (p.endswith(".*") and not pkg.startswith(p[:-1]))]`)
場景:C-19(`filter` 換成 `filterNot`,補 `kotlinx.coroutines.flow.filterNot`)作用在 List 上。檔頭只有 `import java.util.*`,或只有 `import com.x.ext.filter`。
- 輸入:`text="package a\n\nimport java.util.*\n\nfun f(l: List<Int>) = l.filter { it > 0 }\n"`,直接呼叫 `_choice_also`。
- 基準 `1e565ed85` 回 `None`;`4b45f2d9c` 與 `ab7f1a8fa` 都回 `[{'old': 'import java.util.*\n', 'new': 'import java.util.*\nimport kotlinx.coroutines.flow.filterNot\n'}]`。
- 沒有協程依賴的模組會因此多出一行編不過的 import。
- 計劃〈天花板〉第 6 條已承認這個取捨,所以降為 minor。
- 但 `選擇點表Android業務寫法_計劃.md` 預期值表那一列寫「前三批行為不變」,範圍 3 又說「沒有協程依賴的專案編不過」是要避免的,兩處與實測矛盾。

引句:「lower = [p for p in paths if p.endswith("." + orig) or (p.endswith(".*") and not pkg.startswith(p[:-1]))]」

歸因:有證據的原有漏查。指令是 `git show <sha>:scripts/lumos` 取三版後呼叫上面那個輸入:`1e565ed85` 回 `None`,`4b45f2d9c` 與 `ab7f1a8fa` 回補一行。r3 修補(`4b45f2d9c` 到 `c50f0f1f9`)沒有碰這段,不是修補回歸。

### 三問
1. **原問題的修復效果**:近似名稱的不命中行有行為證據。
   - 去掉 `^OnConflictStrategy$`、`^ExistingWorkPolicy$`、`^ExistingPeriodicWorkPolicy$`、`^Result$` 的左 `^`,測試都紅。
   - 去掉 `^rememberSaveable$`、`^REPLACE$` 這類方法名的右 `$`,測試也紅。
   - 殘缺見 Finding 1。
2. **相鄰路徑**:
   - HIT 行 `rememberSaveable(k1 == 0) {` 確實靠 `has: {regex: '^=$'}` 一條守住。
     - 改成 `'='` 後,該行變成「規則沒有節點從這一行開始」,測試紅。
     - 改成 `'^ZZ$'` 後,第 12 到 16 行的 MISS 全部變成「規則卻有節點」,測試紅。
   - C-70 把 `^Result$` 改成 `Result` 後,`MyResult.retry()` 那行紅。
   - 新加的 MISS 行沒有一行被現行規則命中。真規則實跑全過,57 passed。
   - `_CB5_S5_MARKS` 每個片段都在樣本裡對得上標記。
   - `_choice_also` 的 saveable 萬用 import 路徑正確:
     - `import androidx.compose.runtime.saveable.*` 會補 `remember`。
     - `import androidx.compose.runtime.*` 不補。
     - 完全沒有 import 時不補。
   - `_situation_rule_import_path` 抽出共用,`_situation_rule_has_import` 的行為與修前等價。
3. **同一案例修前、修後**:
   - Finding 2 的輸入,`4b45f2d9c` 與 `ab7f1a8fa` 結果相同,所以 r3 修補沒有讓它變好或變壞。
   - Finding 1 的變異我只在修後版本跑。修前版本沒有跑,判未判定。

未驗範圍:我沒有核對 `_choice_also` 之外的 `_choice_identity`,也沒有在 CI 的 ast-grep 0.51.1 上跑。

最嚴重 severity:minor;blocking 共 0 條
