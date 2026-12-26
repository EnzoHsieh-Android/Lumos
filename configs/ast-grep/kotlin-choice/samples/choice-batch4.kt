// 第四批選擇點樣本([[Projects/選擇點表第四批常用語法_計劃]] 範圍 2、S5)。HIT 標在節點開始的那一行;
// 一行只認最後一個標記,同一種寫法要同時標該中與不該中時寫成相同的兩行。
package sample

// ── 回傳值換成預設值 ──
fun a(xs: List<Int>): Boolean = xs.isNotEmpty() // HIT C-72
fun b(xs: List<Int>): Boolean { return xs.any { it > 0 } } // HIT C-72
fun c(): Boolean { return true } // MISS C-72
fun c2(): Boolean = false // MISS C-72
fun total(xs: List<Int>): Int { return xs.sum() } // HIT C-73
fun big(): Long { return 5L } // HIT C-73
fun zero(): Long { return 0L } // MISS C-73
fun z(): Int { return 0x0 } // MISS C-73
fun zn(): Int { return -0 } // MISS C-73
fun zb(): Int = 0b0 // MISS C-73
fun ten(): Int { return 10 } // HIT C-73
fun at(m: Map<Int, Int>): Int { return m[1]!! } // HIT C-73
fun hex(): Int { return 0xFF } // HIT C-73
fun names(xs: List<String>): List<String> { return xs.map { it.trim() } } // HIT C-74 C-89
fun none(): List<Int> { return emptyList<Int>() } // MISS C-74
fun empty1(): List<Int> { return mutableListOf() } // MISS C-74
fun empty2(): List<Int> { return arrayListOf<Int>() } // MISS C-74
fun empty3(): Set<Int> { return mutableSetOf() } // MISS C-75
fun empty4(): Set<Int> { return hashSetOf() } // MISS C-75
fun empty5(): Set<Int> { return linkedSetOf() } // MISS C-75
fun empty6(): Map<Int, Int> { return mutableMapOf() } // MISS C-76
fun empty7(): Map<Int, Int> { return hashMapOf() } // MISS C-76
fun empty8(): Map<Int, Int> { return linkedMapOf() } // MISS C-76
fun full1(): List<Int> { return mutableListOf(1) } // HIT C-74
fun empty9(): List<Int> { return ArrayList() } // MISS C-74
fun empty10(): List<Int> { return java.util.LinkedList<Int>() } // MISS C-74
fun empty11(): List<Int> = kotlin.collections.emptyList() // MISS C-74
fun empty12(): Set<Int> { return HashSet() } // MISS C-75
fun empty13(): Set<Int> { return LinkedHashSet<Int>() } // MISS C-75
fun empty14(): Set<Int> { return java.util.TreeSet() } // MISS C-75
fun empty15(): Set<Int> = kotlin.collections.sortedSetOf() // MISS C-75
fun empty16(): Map<Int, Int> { return HashMap() } // MISS C-76
fun empty17(): Map<Int, Int> { return LinkedHashMap<Int, Int>() } // MISS C-76
fun empty18(): Map<Int, Int> { return java.util.TreeMap() } // MISS C-76
fun empty19(): Map<Int, Int> = kotlin.collections.sortedMapOf() // MISS C-76
fun full2(xs: List<Int>): List<Int> { return ArrayList(xs) } // HIT C-74
fun full3(xs: List<Int>): Set<Int> { return HashSet(xs) } // HIT C-75
fun full4(m: Map<Int, Int>): Map<Int, Int> { return HashMap(m) } // HIT C-76
// 建了有內容的集合再接一個帶型別參數、空括號的呼叫:不是空集合
fun copy1(xs: List<Any>): List<Int> { return ArrayList<Any>(xs).filterIsInstance<Int>() } // HIT C-74
fun copy2(x: Any): List<Int> { return listOf<Any>(x).filterIsInstance<Int>() } // HIT C-74
fun copy3(xs: List<Any>): Set<Int> { return HashSet<Any>(xs).castTo<Set<Int>>() } // HIT C-75
fun copy4(m: Map<Int, Any>): Map<Int, Any> { return HashMap<Int, Any>(m).toSortedMap<Int, Any>() } // HIT C-76
fun copy5(): List<Int> { return ArrayList(load()) } // HIT C-74
fun copy6(): Set<Int> { return HashSet(load()) } // HIT C-75
fun copy7(): Map<Int, Int> { return HashMap(load()) } // HIT C-76
fun blocks1(): List<() -> Unit> { return ArrayList<() -> Unit>() } // MISS C-74
fun blocks2(): Set<() -> Unit> { return HashSet<() -> Unit>() } // MISS C-75
fun blocks3(): Map<Int, () -> Unit> { return HashMap<Int, () -> Unit>() } // MISS C-76
// 括號裡的註解不是引數:有引數的照收(註解以左括號結尾也一樣),只有註解的算空集合
fun note1(x: Int): List<Int> { return listOf( // HIT C-74
    x // same as size(
) }
fun note2(xs: Set<Int>): Set<Int> { return HashSet( // HIT C-75
    xs // copy, see load(
) }
fun note3(m: Map<Int, Int>): Map<Int, Int> { return HashMap( // HIT C-76
    m // was emptyMap(
) }
fun note4(): List<Int> { return listOf(/* none */) } // MISS C-74
fun note5(): Set<Int> { return HashSet<Int>(/* none */) } // MISS C-75
fun note6(): Map<Int, Int> { return mapOf(/* none */) } // MISS C-76
fun typed1(x: Int): List<Int> { return listOf<Int>(x) } // HIT C-74
fun typed2(x: Int): Set<Int> { return setOf<Int>(x) } // HIT C-75
fun typed3(p: Pair<Int, Int>): Map<Int, Int> { return mapOf<Int, Int>(p) } // HIT C-76
fun tail1(): List<Int> { return listOf<Int>() { load() } } // HIT C-74
fun tail2(): Set<Int> { return setOf<Int>() { load() } } // HIT C-75
fun tail3(): Map<Int, Int> { return mapOf<Int, Int>() { load() } } // HIT C-76
fun own1(): List<Int> { return repo.listOf() } // HIT C-74
fun own2(): Set<Int> { return repo.setOf() } // HIT C-75
fun own3(): Map<Int, Int> { return repo.mapOf() } // HIT C-76
// 名稱清單外的空集合照收(多問不漏)
fun other(): List<Int> { return CopyOnWriteArrayList() } // HIT C-74
// 運算式只有一頭是預設值
fun part1(xs: List<Int>): List<Int> { return xs + listOf() } // HIT C-74
fun part2(xs: List<Int>): List<Int> { return listOf() + xs } // HIT C-74
fun part3(xs: Set<Int>): Set<Int> { return xs + setOf() } // HIT C-75
fun part4(xs: Set<Int>): Set<Int> { return setOf() + xs } // HIT C-75
fun part5(m: Map<Int, Int>): Map<Int, Int> { return m + mapOf() } // HIT C-76
fun part6(m: Map<Int, Int>): Map<Int, Int> { return mapOf() + m } // HIT C-76
fun part7(a: Boolean?): Boolean { return a == true } // HIT C-72
fun part8(a: Boolean): Boolean { return true && a } // HIT C-72
fun part9(n: Int): Int { return n - 0 } // HIT C-73
fun part10(n: Int): Int { return 0 + n } // HIT C-73
fun part11(n: Int): Int? { return pick(n, null) } // HIT C-77
fun part12(n: Int?): Int? { return n ?: null } // HIT C-77
fun part13(n: Int?): Int? { return nullIf(n) } // HIT C-77
fun zeros(): Int { return 0x00 } // MISS C-73
// 回傳型別的名字只是含有目標字樣:換了編不過
fun Int.isEven(): Boolean = check(this) // MISS C-73
fun Set<Int>.first1(): Int = check(this) // MISS C-75
fun Map<Int, Int>.first2(): Int = check(this) // MISS C-76
fun List<Int>.first3(): Int = check(this) // MISS C-74
fun untyped(xs: List<Int>) = xs.isEmpty() // MISS C-72
fun like1(xs: List<Int>): MutableList<Int> { return xs.toMutableList() } // MISS C-74
fun like2(xs: List<Int>): MutableSet<Int> { return xs.toMutableSet() } // MISS C-75
fun like3(m: Map<Int, Int>): MutableMap<Int, Int> { return m.toMutableMap() } // MISS C-76
fun like4(xs: List<Int>): List<Boolean> { return xs.map { it > 0 } } // MISS C-72
fun like5(xs: List<Int>): List<Int> { return xs.map { it + 1 } } // MISS C-73
fun like6(n: Int): BooleanArray { return make(n) } // MISS C-72
fun like7(n: Int): IntArray { return make(n) } // MISS C-73
fun like8(n: Int): MyInt { return make(n) } // MISS C-73
fun like9(n: Int): MyBoolean { return make(n) } // MISS C-72
fun like10(n: Int): Int? { return make(n) } // MISS C-73
fun like11(): Listing<Int> { return make() } // MISS C-74
fun like12(): List<Int?> { return make() } // MISS C-77
// 記號之間有空白
fun sp1(): List <Int> { return load() } // HIT C-74
fun sp2(): Set <Int> { return load() } // HIT C-75
fun sp3(): Map <Int, Int> { return load() } // HIT C-76
fun sp4(): List<Int> { return listOf <Int> ( ) } // MISS C-74
fun sp5(): Set<Int> { return setOf <Int> ( ) } // MISS C-75
fun sp6(): Map<Int, Int> { return mapOf <Int, Int> ( ) } // MISS C-76
fun none2(): List<Int> = listOf() // MISS C-74
fun one(): List<Int> = listOf(1) // HIT C-74
fun mine(): ListLike<Int> = make() // MISS C-74
fun ids(xs: List<Int>): Set<Int> { return xs.toSet() } // HIT C-75
fun noIds(): Set<Int> = emptySet<Int>() // MISS C-75
fun noIds2(): Set<Int> { return setOf() } // MISS C-75
fun idx(xs: List<Int>): Map<Int, Int> { return xs.associateWith { it } } // HIT C-76
fun noIdx(): Map<Int, Int> = emptyMap() // MISS C-76
fun noIdx2(): Map<Int, Int> { return mapOf<Int, Int>() } // MISS C-76
fun d(s: String?): String? { return s?.trim() } // HIT C-77 C-89
fun e(s: String?): String? { return null } // MISS C-77
fun e2(): Int? = null // MISS C-77
fun flag(): Boolean? { return false } // HIT C-77
fun flag(): Boolean? { return false } // MISS C-72
fun rate(): Double? { return 1.5 } // HIT C-77
fun mark(): Char? { return 'x' } // HIT C-77
fun maybe(): List<Int>? { return load() } // HIT C-77
fun maybe(): List<Int>? { return load() } // MISS C-74
fun Boolean.toBit(): Int { return if (this) 1 else 0 } // HIT C-73
fun Boolean.toBit(): Int { return if (this) 1 else 0 } // MISS C-72
fun String?.len(): Int = size(this) // HIT C-73
fun String?.len(): Int = size(this) // MISS C-77
fun f() = 1 // MISS C-73
fun boom(): Boolean { throw IllegalStateException() } // MISS C-72 C-79
fun lam(): Boolean = { true } // MISS C-72
fun outer(xs: List<Int>): Boolean {
    val g = fun(): Boolean { return xs.isEmpty() } // MISS C-72
    xs.forEach { return@forEach } // MISS C-72 C-78 C-79
    val h = xs.map { return@map it > 1 } // MISS C-72
    return check(g, h) // HIT C-72
}
fun outer3(xs: List<Int>): Boolean {
    fun inner(): Int { return size() } // MISS C-72
    val p = object { val n: Int get(): Int { return size() } } // MISS C-72 C-73
    val q = object { var n = 0; set(v) { return log(v) } } // MISS C-72
    if (xs.isEmpty()) throw boom("return x") // MISS C-72
    return check(p, q) // HIT C-72
}
fun preset(a: Boolean = load()): Boolean { return true } // MISS C-72
fun outer2(): Int {
    val o = object { val s: String get() = "a" } // MISS C-73
    val p = object { val n: Int get() { return size() } } // MISS C-73
    return 1 // HIT C-73
}

// 回傳的運算式每一種語法節點各一個(種類清單漏一種,那種寫法就整個挑不到)
fun k1(a: Int, b: Int): Int { return a + b } // HIT C-73
fun k2(x: Any): Int { return x as Int } // HIT C-73
fun k3(): Int { return 0b11 } // HIT C-73
fun k4(x: Any): Boolean { return x is Int } // HIT C-72
fun k5(a: Int, b: Int): Boolean { return a > b } // HIT C-72
fun k6(a: Boolean, b: Boolean): Boolean { return a && b } // HIT C-72
fun k7(a: Boolean, b: Boolean): Boolean { return a || b } // HIT C-72
fun k8(x: Int?): Int { return x ?: 1 } // HIT C-73
fun k9(a: Int, b: Int): Boolean { return a == b } // HIT C-72
fun k10(xs: List<Int>): Int { return xs[0] } // HIT C-73
fun k11(a: Int): Int { return a shl 1 } // HIT C-73
fun k12(a: Int): Int { return a * 2 } // HIT C-73
fun k13(xs: List<Int>): Int { return xs.size } // HIT C-73
fun k14(a: Int): Int { return (a) } // HIT C-73
fun k15(a: Boolean): Boolean { return !a } // HIT C-72
fun k16(n: Int): IntRange? { return 1..n } // HIT C-77
fun k17(a: Int): Int { return a } // HIT C-73
fun k18(): String? { return "a" } // HIT C-77
fun Int.k19(): Int { return this } // HIT C-73
fun k20(): Int { return try { load() } catch (e: Exception) { 1 } } // HIT C-73
fun k21(): UInt? { return 5u } // HIT C-77
fun k22(n: Int): Int { return when (n) { 1 -> 2 else -> 3 } } // HIT C-73
fun k23(): Int? { return nullable() } // HIT C-77
fun k24(): Int { return zero0() } // HIT C-73

// ── 刪掉跳出 ──
fun jumps(xs: List<Int>, c: Boolean, n: Int, x: Int?, s: String?) {
    for (y in xs) { count++; if (y > 10) break } // HIT C-79
    for (y in xs) { if (y < 0) { count--; break } } // HIT C-78
    for (y in xs) { count++; if (y > 9) return } // HIT C-79
    if (c) { log(); return } // HIT C-78
    if (c) return // HIT C-79
    if (x == null) return // MISS C-79
    if (s.isNullOrEmpty()) return // MISS C-79
    if (s.isNullOrBlank()) return // MISS C-79
    if (s == null) { log(); return } // MISS C-78
    if (x !is Int) { log(); return } // MISS C-78
    if (!c) return // MISS C-79
    if (c) if (n > 1) return // MISS C-79
    if (n !in 1..3) return // MISS C-79
    for (y in xs) { if (x == null) continue; log() } // MISS C-79
    for (y in xs) { if (x != null) { use(x); continue }; log() } // MISS C-78
    if (n == 3) return else count = 1 // MISS C-79
    if (n == 3) { log(); return } else { count = 1 } // MISS C-78
    val v = s ?: return // MISS C-78 C-79
    val w = try { load() } catch (e: Exception) { log(); return } // MISS C-78 C-79
    when { n > 3 -> { log(); return } } // MISS C-78 C-79
    when { n > 3 -> return } // MISS C-78 C-79
    if (n < 0) throw IllegalStateException() // MISS C-79
    if (n < 0) { log(); throw IllegalStateException() } // MISS C-78
    xs.forEach { if (it == 1) { log(); return@forEach }; log() } // HIT C-78
    for (y in xs) { if (y > 3) continue; log() } // HIT C-79
    xs.forEach { if (it == 2) return@forEach; log() } // HIT C-79
    // 標籤指到外層:拿掉會多做事,照樣收
    scope.launch { xs.forEach { if (it == 3) return@launch }; log() } // HIT C-79
    scope.launch { xs.forEach { if (it == 3) { log(); return@launch } }; log() } // HIT C-78
    // 內層自己寫了標籤:return@forEach 指的是外層那個 forEach
    rows.forEach { row -> row.forEach me@{ if (it == 8) return@forEach }; log() } // HIT C-79
    rows.forEach { row -> row.forEach me@{ if (it == 8) { log(); return@forEach } }; log() } // HIT C-78
    // 自己寫的標籤、放在括號裡的 lambda 認不出是不是這一層,照收(多問不漏)
    xs.forEach me@{ if (it == 4) return@me } // HIT C-79
    // 跳了等於沒跳:拿掉後走到同一個地方
    scope.launch(ctx) { if (n == 5) return@launch } // MISS C-79
    x?.let { if (it == 6) return@let } // MISS C-79
    coroutineScope { if (n == 7) return@coroutineScope } // MISS C-79
    coroutineScope { if (n == 7) { log(); return@coroutineScope } } // MISS C-78
    xs.forEach { log(); if (it == 1) return@forEach } // MISS C-79
    xs.forEach { log(); if (it == 1) { log(); return@forEach } } // MISS C-78
    for (y in xs) { if (y > 0) { count++; continue } } // MISS C-78
    for (y in xs) { if (y > 0) { count++; continue }; log() } // HIT C-78
    while (c) { step(); if (n > 0) continue } // MISS C-79
    do { step(); if (n > 0) continue } while (c) // MISS C-79
    while (c) { step(); continue } // MISS C-78 C-79
    s.let { log(); return@let } // MISS C-78 C-79
    // 拿掉會多做事:只有「這一層的最後一個陳述」才算跳了等於沒跳
    outer@ for (a in xs) { for (b in xs) { if (b > a) continue@outer }; log() } // HIT C-79
    outer@ for (a in xs) { for (b in xs) { if (b > a) { log(); continue@outer } }; log() } // HIT C-78
    for (y in xs) { if (c) { log(); if (y > 1) continue }; log() } // HIT C-79
    for (y in xs) { if (c) { log(); if (y > 1) { log(); continue } }; log() } // HIT C-78
    for (y in xs) { when (y) { 1 -> { log(); if (c) continue } }; log() } // HIT C-79
    for (y in xs) { when (y) { 1 -> { log(); if (c) { log(); continue } } }; log() } // HIT C-78
    if (c) { log(); if (n > 1) return } // HIT C-79
    if (c) { log(); if (n > 1) { log(); return } } // HIT C-78
    scope.launch { repeat(3) { if (n == 3) return@launch }; log() } // HIT C-79
    scope.launch { repeat(3) { if (n == 3) { log(); return@launch } }; log() } // HIT C-78
    xs.map { log(); if (it == 1) return@map 0 } // HIT C-79
    xs.map { log(); if (it == 1) { log(); return@map 0 } } // HIT C-78
    // 標籤指到自己這層迴圈的 continue 拿掉也一樣,認不出、照收(多問不漏)
    self@ for (y in xs) { if (c) continue@self } // HIT C-79
    self@ for (y in xs) { if (c) { log(); continue@self } } // HIT C-78
    // 條件的排除只看條件、只認整個字
    if (c) { use(null); return } // HIT C-78
    if (c) { use(!c); return } // HIT C-78
    if (elsePath) return // HIT C-79
    if (elsePath) { log(); return } // HIT C-78
    if (orelse) return // HIT C-79
    if (orelse) { log(); return } // HIT C-78
    if (nullable) return // HIT C-79
    if (nullable) { log(); return } // HIT C-78
    if (isnull) return // HIT C-79
    if (isnull) { log(); return } // HIT C-78
    if (isNullOrEmptyList(xs)) return // HIT C-79
    if (isNullOrEmptyList(xs)) { log(); return } // HIT C-78
    if (thisNullOrEmpty) return // HIT C-79
    if (theisNullOrEmpty(xs)) return // HIT C-79
    if (theisNullOrEmpty(xs)) { log(); return } // HIT C-78
    if (s.isNullOrEmpty()) { log(); return } // MISS C-78
    if (s.isNullOrBlank()) { log(); return } // MISS C-78
    if (c) if (n > 1) { log(); return } // MISS C-78
    if (c) return bad("throw") // HIT C-79
    if (c) { log(); return bad("throw") } // HIT C-78
    // 三種迴圈的尾端
    for (y in xs) { step(); if (n > 0) continue } // MISS C-79
    while (c) { step(); if (n > 0) { log(); continue } } // MISS C-78
    do { step(); if (n > 0) { log(); continue } } while (c) // MISS C-78
    log()
    return // MISS C-78 C-79
}
fun tail1(bad: Boolean) { write(); if (bad) return log() } // HIT C-79
fun tail2(bad: Boolean) { write(); if (bad) { log(); return log() } } // HIT C-78
fun save(bad: Boolean) { write(); if (bad) { log(); return } } // MISS C-78
fun save2(bad: Boolean) {
    write()
    if (bad) return // MISS C-79
    // 後面只有註解,不算陳述
}
fun save3(bad: Boolean) {
    write()
    if (bad) return /* 後面只有註解 */ // MISS C-79
    // 區塊註解後面還有註解
}
fun save4(bad: Boolean) {
    write()
    if (bad) { log(); return } // MISS C-78
    // 後面只有註解
}
fun save5(bad: Boolean) {
    write()
    if (bad) { log(); return } /* 後面只有註解 */ // MISS C-78
    // 區塊註解後面還有註解
}
fun early(n: Int): Int {
    if (n > 100) return 100 // HIT C-79 C-73
    if (n < 0) { log(); return 0 } // HIT C-78
    if (n < 0) { log(); return 0 } // MISS C-73
    return n // HIT C-73
    return n // MISS C-78 C-79
}
fun find(n: Int): String? {
    if (n > 100) return null // HIT C-79
    if (n > 100) return null // MISS C-77
    return name(n) // HIT C-77
}
fun hasAny(xs: List<Int>): Boolean { return xs.isNotEmpty() } // HIT C-72
fun hasAny(xs: List<Int>): Boolean { return xs.isNotEmpty() } // MISS C-78 C-79

// ── 刪掉賦值 ──
class Holder {
    private val name: String
    var count = 0 // MISS C-80
    init { name = "a" } // MISS C-80
    init { run { count = 1 } } // MISS C-80
    constructor(x: Int) : this() { count = x } // MISS C-80
    fun set(v: State, n: Int, xs: List<Int>) {
        this.count = 3 // HIT C-80
        count += 2 // HIT C-80
        _state.value = v // HIT C-80
        val y = 1 // MISS C-80
        if (n > 0) count = 0 // MISS C-80
        if (n > 0) { count = 0 } // HIT C-80
        xs.forEach { count = it } // HIT C-80
    }
}

// ── 範圍邊界、屬於與不屬於 ──
fun ranges(n: Int, size: Int, xs: List<Int>) {
    for (i in 0..n) { } // HIT C-81
    for (i in 0..n) { } // MISS C-82 C-83 C-84 C-85
    for (i in 0 until n) { } // HIT C-83
    for (i in 0 until n) { } // MISS C-81
    for (i in 0 until n step 2) { } // HIT C-83
    val r = 0..<n // HIT C-82
    val r = 0..<n // MISS C-81
    for (i in size shr 1 until size) { } // MISS C-83
    for (i in 0 until (size shr 1)) { } // HIT C-83
    await until { ready } // MISS C-83
    val d = 0.0..1.0 // MISS C-81
    val e = -1.0..-0.5 // MISS C-81
    val f = -1..5 // HIT C-81
    val ok = 3 in 1..n // HIT C-84 C-81
    val ok = 3 in 1..n // MISS C-85
    val b = 3 !in xs // HIT C-85
    val b = 3 !in xs // MISS C-84
    when (n) {
        in 1..3 -> a() // HIT C-86
        in 1..3 -> a() // MISS C-84
        !in 5..6 -> b() // MISS C-86 C-85
        in 1..last!! -> d() // HIT C-86
        4 -> c() // MISS C-86
    }
    for (x in xs) { } // MISS C-84 C-85 C-86
}

// ── 反向保留與漏一個鏈式呼叫 ──
fun chains(s: String, xs: List<Int>) {
    val t = s.takeIf { it.isNotBlank() } // HIT C-87
    val t = s.takeIf { it.isNotBlank() } // MISS C-88
    val t2 = s.takeUnless { it.isBlank() } // HIT C-88
    val t2 = s.takeUnless { it.isBlank() } // MISS C-87
    val t3 = s.takeIfX { it.isBlank() } // MISS C-87
    val t4 = s.takeUnlessX { it.isBlank() } // MISS C-88
    val v = s.trim() // HIT C-89
    val w = s.trim { it == 'x' } // MISS C-89
    val w2 = s.trim('x') // MISS C-89
    val w3 = s.trimEnd() // MISS C-89
    val u = xs.distinct().sorted() // HIT C-90 C-91
    val u2 = xs.distinctBy { it } // MISS C-90
    val u5 = xs.distinct { it } // MISS C-90
    val u6 = xs.sorted(byName) // MISS C-91
    val u3 = xs.sortedDescending() // MISS C-91
    val u4 = xs.map(List<Int>::sorted) // MISS C-91
    val n1 = s?.takeIf { it.isNotBlank() } // HIT C-87
    val n2 = s?.takeUnless { it.isBlank() } // HIT C-88
    val n3 = xs?.distinct()?.sorted() // HIT C-90 C-91
    val n4 = s?.trim() // HIT C-89
    val n5 = s. takeIf { it.isNotBlank() } // HIT C-87
    val n6 = s. takeUnless { it.isBlank() } // HIT C-88
    val n7 = xs. distinct( ). sorted( ) // HIT C-90 C-91
    val n8 = s. trim( ) // HIT C-89
    // 不是呼叫:同名的屬性
    val p1 = rule.takeIf // MISS C-87
    val p2 = rule.takeUnless // MISS C-88
    val p3 = use(rule.takeIf) // MISS C-87
    val p4 = use(rule.takeUnless) // MISS C-88
    val p5 = rule.takeIf.name // MISS C-87
    val p6 = rule.takeUnless.name // MISS C-88
    // 空括號後面還接 lambda 的是另一個函式
    val q1 = s.trim() { it == 'x' } // MISS C-89
    val q2 = xs.distinct() { it } // MISS C-90
    val q3 = xs.sorted() { it } // MISS C-91
    val q4 = flow.distinctUntilChanged() // MISS C-90
    val q5 = xs.trimmed().predistinct().presorted() // MISS C-89 C-90 C-91
}
