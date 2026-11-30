// 第五批選擇點樣本([[Projects/選擇點表Android業務寫法_計劃]] 範圍 2、S5):不插進既有樣本檔(行指紋含前後各兩行,插進去會改到既有行的指紋)。
// HIT 標在節點開始的那一行(樣本核對只看節點起始行):rememberSaveable 是識別字那一行,列舉常數與 Result 是 `.常數`、`.方法名` 那一行,
// inclusive、launchSingleTop 是布林字面值那一行。
package sample

@Composable
fun SaveableSample(k1: Int) {
    var a by rememberSaveable { mutableStateOf("") } // HIT C-56
    var b by rememberSaveable(k1) { mutableStateOf(0) } // HIT C-56
    var t by rememberSaveable<String> { mutableStateOf("") } // HIT C-56
    // 具名引數(remember 沒有這些參數,換了編不過)、沒有尾隨 lambda、反方向 remember 都不收
    var c by rememberSaveable(saver = S) { mutableStateOf("") } // MISS C-56
    var d by rememberSaveable(stateSaver = T) { mutableStateOf("") } // MISS C-56
    var e by rememberSaveable(key = "x") { mutableStateOf("") } // MISS C-56
    var f by rememberSaveable(inputs = arrayOf(1)) { mutableStateOf("") } // MISS C-56
    var h by rememberSaveable(k1, key = "x") { mutableStateOf("") } // MISS C-56
    val i = rememberSaveable(init = { 0 }) // MISS C-56
    var g by remember { mutableStateOf("") } // MISS C-56
    x.rememberSaveable { 0 } // MISS C-56
    val j = rememberSaveable({ 0 }) // MISS C-56
    // 近似名稱(代碼審 r2 e1):名稱錨定 ^…$ 被改鬆時這幾行會中
    var k by rememberSaveableX { mutableStateOf("") } // MISS C-56
    var l by rememberSaveable(k1 == 0) { mutableStateOf("") } // HIT C-56
}

@Dao
interface SampleDao {
    @Insert(onConflict = OnConflictStrategy.REPLACE) // HIT C-57
    fun put(u: U)
    @Insert(onConflict = OnConflictStrategy.IGNORE) // HIT C-58
    fun add(u: U)
    @Update(onConflict = OnConflictStrategy.ABORT) // HIT C-59
    fun edit(u: U)
    // 型別名限定:別的型別的同名常數不收
    @Insert(onConflict = Other.REPLACE) // MISS C-57
    fun other(u: U)
    @Insert(onConflict = Other.IGNORE) // MISS C-58
    fun other2(u: U)
    @Update(onConflict = Other.ABORT) // MISS C-59
    fun other3(u: U)
    // 近似名稱(代碼審 r2 e1):名稱錨定 ^…$ 被改鬆時這幾行會中
    @Insert(onConflict = MyOnConflictStrategy.REPLACE) // MISS C-57
    fun myreplace(u: U)
    @Insert(onConflict = OnConflictStrategy.REPLACE_X) // MISS C-57
    fun xreplace(u: U)
    @Insert(onConflict = MyOnConflictStrategy.IGNORE) // MISS C-58
    fun myignore(u: U)
    @Insert(onConflict = OnConflictStrategy.IGNORE_X) // MISS C-58
    fun xignore(u: U)
    @Update(onConflict = MyOnConflictStrategy.ABORT) // MISS C-59
    fun myabort(u: U)
    @Update(onConflict = OnConflictStrategy.ABORT_X) // MISS C-59
    fun xabort(u: U)
}

fun nav(n: NavController, flag: Boolean) {
    n.navigate("home") { popUpTo("login") { inclusive = true } } // HIT C-60
    n.navigate("home") { popUpTo("login") { inclusive = false } } // HIT C-61
    n.popBackStack("login", inclusive = true) // HIT C-60
    n.popBackStack("login", inclusive = false) // HIT C-61
    n.navigate("home") {
        popUpTo<Login> {
            inclusive = true // HIT C-60
        }
    }
    // inclusive 只收 popUpTo 裡的賦值與 popBackStack/popUpTo 的具名引數;位置引數不收
    val inclusive = true // MISS C-60
    other { inclusive = true } // MISS C-60
    other(inclusive = false) // MISS C-61
    other(inclusive = true) // MISS C-60
    other { inclusive = false } // MISS C-61
    n.popBackStack("login", true) // MISS C-60
    n.popBackStack("login", false) // MISS C-61
    n.navigate("d") { launchSingleTop = true } // HIT C-62
    n.navigate("d") { launchSingleTop = false } // HIT C-63
    val launchSingleTop = true // MISS C-62
    n.navigate("d") { restoreState = true } // MISS C-62
    n.navigate("d") { restoreState = false } // MISS C-63
    n.navigate("d") { launchSingleTop = flag } // MISS C-62 C-63
    // 近似名稱(代碼審 r2 e1):名稱錨定 ^…$ 被改鬆時這幾行會中
    n.navigate("home") { popUpTo("login") { inclusiveX = true } } // MISS C-60
    n.navigate("home") { popUpToX("login") { inclusive = true } } // MISS C-60
    n.navigate("home") { b.popUpToX("login") { inclusive = true } } // MISS C-60
    n.popBackStack("login", inclusiveX = true) // MISS C-60
    popBackStackX("login", inclusive = true) // MISS C-60
    n.popBackStackX("login", inclusive = true) // MISS C-60
    n.navigate("home") { popUpTo("login") { inclusiveX = false } } // MISS C-61
    n.navigate("home") { popUpToX("login") { inclusive = false } } // MISS C-61
    n.navigate("home") { b.popUpToX("login") { inclusive = false } } // MISS C-61
    n.popBackStack("login", inclusiveX = false) // MISS C-61
    popBackStackX("login", inclusive = false) // MISS C-61
    n.popBackStackX("login", inclusive = false) // MISS C-61
    n.navigate("d") { launchSingleTopX = true } // MISS C-62
    n.navigate("d") { launchSingleTopX = false } // MISS C-63
}

fun work(wm: WorkManager, req: OneTimeWorkRequest, preq: PeriodicWorkRequest) {
    wm.enqueueUniqueWork("sync", ExistingWorkPolicy.KEEP, req) // HIT C-64
    wm.enqueueUniqueWork("sync", ExistingWorkPolicy.REPLACE, req) // HIT C-65
    wm.enqueueUniqueWork("sync", ExistingWorkPolicy.APPEND_OR_REPLACE, req) // HIT C-66
    wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.KEEP, preq) // HIT C-67
    wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.UPDATE, preq) // HIT C-68
    wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.CANCEL_AND_REENQUEUE, preq) // HIT C-69
    // 型別名分開寫:一次性工作的 KEEP 不算週期工作那一列,反過來也是;不存在的組合不收
    wm.enqueueUniqueWork("sync", ExistingWorkPolicy.KEEP, req) // MISS C-67
    wm.enqueueUniquePeriodicWork("p", ExistingPeriodicWorkPolicy.KEEP, preq) // MISS C-64
    val u = ExistingWorkPolicy.UPDATE // MISS C-68
    val r = ExistingPeriodicWorkPolicy.REPLACE // MISS C-65
    val ap = ExistingPeriodicWorkPolicy.APPEND_OR_REPLACE // MISS C-66
    val oc = OnConflictStrategy.KEEP // MISS C-64 C-67
    val cr = Other.CANCEL_AND_REENQUEUE // MISS C-69
    // 近似名稱(代碼審 r2 e1):名稱錨定 ^…$ 被改鬆時這幾行會中
    val m64 = MyExistingWorkPolicy.KEEP // MISS C-64
    val x64 = ExistingWorkPolicy.KEEP_X // MISS C-64
    val m65 = MyExistingWorkPolicy.REPLACE // MISS C-65
    val x65 = ExistingWorkPolicy.REPLACE_X // MISS C-65
    val m66 = MyExistingWorkPolicy.APPEND_OR_REPLACE // MISS C-66
    val x66 = ExistingWorkPolicy.APPEND_OR_REPLACE_X // MISS C-66
    val m67 = MyExistingPeriodicWorkPolicy.KEEP // MISS C-67
    val x67 = ExistingPeriodicWorkPolicy.KEEP_X // MISS C-67
    val m68 = MyExistingPeriodicWorkPolicy.UPDATE // MISS C-68
    val x68 = ExistingPeriodicWorkPolicy.UPDATE_X // MISS C-68
    val m69 = MyExistingPeriodicWorkPolicy.CANCEL_AND_REENQUEUE // MISS C-69
    val x69 = ExistingPeriodicWorkPolicy.CANCEL_AND_REENQUEUE_X // MISS C-69
}

class SampleWorker(c: Context, p: WorkerParameters) : CoroutineWorker(c, p) {
    override suspend fun doWork(): Result {
        if (x) return Result.retry() // HIT C-70
        if (y) return Result.failure() // HIT C-71
        if (z) return Result.failure(data) // MISS C-71
        val w = withContext(io) { if (q) Result.retry() else Result.success() } // HIT C-70
        fun helper(): Result { return Result.failure() } // MISS C-71
        fun helper2(): Result = Result.retry() // MISS C-70
        val o1 = other.retry() // MISS C-70
        val o2 = other.failure() // MISS C-71
        // 近似名稱(代碼審 r2 e1)
        val m1 = MyResult.retry() // MISS C-70
        val m2 = MyResult.failure() // MISS C-71
        val m3 = Result.retryX() // MISS C-70
        val m4 = Result.failureX() // MISS C-71
        return Result.success()
    }
    fun k() = Result.failure() // MISS C-71
    fun r() = Result.retry() // MISS C-70
    fun doWorkHelper(): Result = Result.retry() // MISS C-70
    fun doWorkHelper2(): Result = Result.failure() // MISS C-71
}
