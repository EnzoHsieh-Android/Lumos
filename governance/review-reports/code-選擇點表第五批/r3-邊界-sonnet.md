severity: minor

我用 ast-grep 0.51.2 對修補後的樣本檔跑了 C-56 到 C-71,另外自造了兩份邊界檔(共約 190 行)。樣本檔核對結果是 0 個不符。有一條 minor 發現,四種漏判寫法都確認真的漏判。

## 樣本核對
- 樣本 `configs/ast-grep/kotlin-choice/samples/choice-batch5.kt` 每一行的 HIT/MISS 標註,都用 `ast-grep scan --json=stream` 的命中行比對過。
- 所有 HIT 行都命中,所有 MISS 行都不命中,包括 r2 新補的近似名稱:`rememberSaveableX`、`MyOnConflictStrategy`、`REPLACE_X`、`inclusiveX`、`popUpToX`、`popBackStackX`、`launchSingleTopX`、`MyExistingWorkPolicy`、`KEEP_X`、`MyResult`、`retryX`、`failureX`。
- 命中行裡有些是別批規則(C-5、C-17、C-18、C-54、C-64)的,不是這批 16 條的。

## 天花板第 2 條新補的四種寫法
四種都實跑確認漏判,規則沒有命中:
1. `androidx.compose.runtime.saveable.rememberSaveable { 0 }` 不命中。
2. `this.rememberSaveable { 0 }` 不命中,`this?.rememberSaveable` 也不命中。
3. `launchSingleTop = (true)` 不命中。
4. `builder.launchSingleTop = true` 不命中,`this.launchSingleTop = true` 也不命中。

## 自造邊界寫法的結果
- **名稱前後加底線或數字**:`_rememberSaveable`、`rememberSaveable1`、`_OnConflictStrategy`、`OnConflictStrategy1`、`REPLACE1`、`_REPLACE`、`_Result`、`Result1`、`retry1`、`_launchSingleTop`、`launchSingleTop1`、`_inclusive`、`inclusive1`、`KEEP2`、`_KEEP`、`_doWork` 全部不命中。
- **反引號識別字**:型別名、常數名、`Result`、`retry`、`inclusive`、`launchSingleTop`、`rememberSaveable`、`doWork` 加上反引號後全部漏判。
- **換行斷在點號前後**:`OnConflictStrategy\n.REPLACE` 和 `OnConflictStrategy.\nREPLACE` 都命中,`Result\n.retry()` 和 `Result.\nretry()` 也都命中,`inclusive =\ntrue` 命中。
- **註解夾在中間**:`.` 與常數名之間夾註解不命中,型別名與 `.` 之間夾註解命中,都符合計劃的說法。
- **引數中的註解**:`rememberSaveable(/* c */ saver = S)` 不命中(具名引數,排除正確)。`Result.failure(/* c */)` 命中,`Result.failure(/* c */ d)` 不命中,都對。
- **具名引數辨認**:`rememberSaveable("=")` 和 `rememberSaveable(k1 == 0)` 命中,`rememberSaveable(foo(a = 1))` 命中,`rememberSaveable { mutableStateOf(x = 1) }` 命中。這些沒有被 `=` 記號誤判。
- **安全呼叫 `?.`**:`OnConflictStrategy?.REPLACE`、`ExistingWorkPolicy?.KEEP`、`Result?.retry()`、`x?.popUpTo(…)`、`n?.popBackStack(…)` 都命中。
- **完整套件名與完整限定**:`androidx.room.OnConflictStrategy.REPLACE`、`androidx.work.ExistingWorkPolicy.KEEP`、`ListenableWorker.Result.retry()`、`androidx.work.ListenableWorker.Result.retry()` 都不命中,符合天花板。

## Finding

1. 計劃的「同型寫法一律漏判」說法不完整
severity: minor
blocking: 否
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點表Android業務寫法_計劃.md:193`(天花板第 2 條結尾)
- 場景:這句寫「同型的寫法(加接收者、完整套件名、包括號、改別名)一律漏判」。實跑有三處對不上字面。
  - 加接收者在呼叫名上會命中:`x.popUpTo("l") { inclusive = true }`、`x?.popUpTo(…)`、`n?.popBackStack("l", inclusive = true)` 都命中 C-60。規則特意收了 `navigation_suffix` 形式的 `popUpTo` 與 `popBackStack`。
  - 加接收者在賦值左邊會漏判:`b.inclusive = true` 與 `builder.launchSingleTop = true` 不命中。
  - 反引號識別字(`` `OnConflictStrategy`.REPLACE ``、`` `inclusive` = true `` 等)也漏判,但不在括號列舉裡。
- 照這句寫的人會以為「加接收者」是整類漏判。實際上只有賦值左邊、型別名位置的接收者才漏,呼叫名的接收者會命中。
- 歸因:未判定。我沒有跑修前版本;這是第二輪補的措辭,規則本身修前修後沒改。
引句:「同型的寫法(加接收者、完整套件名、包括號、改別名)一律漏判」

## 記錄在案,不構成 finding
- `launchSingleTop = true` 沒有限定在 `navigate { }` 之類的情境。獨立的 `class Cfg { fun f() { launchSingleTop = true } }` 和頂層裸 `launchSingleTop = true` 都命中 C-62。`inclusive` 有 `popUpTo` 限定,`launchSingleTop` 沒有。這和計劃寫的「命中賦值 `launchSingleTop = 字面值` 的右邊」一致,屬已記錄的取捨,只是兩條規則寬嚴不對稱。
- C-70、C-71 對任何名為 `doWork` 的最近一層函式都命中,包括 `fun <T> doWork()`、`fun doWork(a: Int)`,以及非 Worker 物件裡的 `override fun doWork()`。這屬於計劃已承認的同名分不出,不另報。
- 本席沒有寫入 repo。

## 三問
1. **原問題的修復效果**:近似名稱的 MISS 樣本都有實跑證據,不命中成立。
2. **修補處的正常、錯誤與相鄰路徑**:正常 HIT 與錯誤輸入(引數形式、換行、註解)都如預期,沒有發現修補造成的新誤命中。
3. **新發現的同一案例在修前、修後各是什麼結果**:上面那條 minor 是文字精度問題,規則行為修前修後沒有分別,我沒有跑修前版本。

未驗範圍:我沒有跑 lumos 本體的 `_choice_also` 與測試。大型巢狀輸入的效能與記憶體本席也沒有量。

我的暫存目錄 `/tmp/lumos-seat-work/code-選擇點表第五批/邊界-sonnet/` 留給編排者刪除。

最嚴重 severity:minor;blocking 共 0 條
