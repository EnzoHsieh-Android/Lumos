// 選擇點規則樣本:行尾 `// HIT <列號…>` = 那條規則有節點從這一行開始;`// MISS <列號…>` = 沒有節點從這一行開始。
// Swift 型錄〈選擇點表〉每一列至少一個 HIT 與一個 MISS;核對見 configs/ast-grep/kotlin-android/check.py 的 --choice-pack。
import Foundation

final class Relational {
    func run(a: Int, b: Int, x: Node, y: Node, on: Bool) {
        let gt = a > b // HIT SW-1
        let lt = a < b // HIT SW-2
        let ge = a >= b // HIT SW-3
        let le = a <= b // HIT SW-4
        let eq = a == b // HIT SW-5
        let ne = a != b // HIT SW-6
        let same = x === y // HIT SW-7
        let diff = x !== y // HIT SW-8
        let empty = xs.first == nil // HIT SW-5
        let ge2 = a >= b // MISS SW-1 SW-2 SW-4 SW-5
        let le2 = a <= b // MISS SW-2 SW-3
        let same2 = x === y // MISS SW-5 SW-8
        let diff2 = x !== y // MISS SW-6 SW-7
        let shift = a >> b // MISS SW-1 SW-3
        let list: [Int] = Array<Int>() // MISS SW-1 SW-2
        let mixed = a > 0 && on // HIT SW-1 SW-11
        for i in 0..<a { use(i) } // HIT SW-9
        for i in 0...a { use(i) } // HIT SW-10
        for i in 0..<a { use(i) } // MISS SW-10 SW-2
        let tail = xs[1...] // MISS SW-9 SW-10
    }
}

func logical(p: Bool, q: Bool, flags: Int, s: String?) {
    let both = p && q // HIT SW-11
    let either = p || q // HIT SW-12
    let both2 = p && q // MISS SW-12
    let either2 = p || q // MISS SW-11
    let no = !p // HIT SW-13
    let force = s! // MISS SW-13
    let ne = p != q // MISS SW-13
    if p { use(1) } // HIT SW-14
    if model.isReady { use(1) } // HIT SW-14
    if s.isValid() { use(1) } // HIT SW-14
    if a == 1, p { use(1) } // HIT SW-14
    guard p, q else { return } // HIT SW-14
    if !p { use(1) } // MISS SW-14
    if let t = s { use(t) } // MISS SW-14
    if case .ok = state { use(1) } // MISS SW-14
    if #available(iOS 17, *) { use(1) } // MISS SW-14
    while p { use(1) } // MISS SW-14
    if a > b { use(1) } // MISS SW-14
}

func arithmetic(a: Int, b: Int, n: Int) {
    let add = a + b // HIT SW-15
    let sub = a - b // HIT SW-16
    let mul = a * b // HIT SW-17
    let div = a / b // HIT SW-18
    let rem = a % b // HIT SW-19
    let neg = -a // MISS SW-16
    let pos = a - b // MISS SW-15 SW-17
    let quo = a / b // MISS SW-17 SW-19
    let mo = a % b // MISS SW-18
    total += a // HIT SW-20
    total -= a // HIT SW-21
    total *= a // MISS SW-20 SW-21 SW-17
    while i < n, p {
        i += 1 // MISS SW-20
        total += i // HIT SW-20
    }
    while p, i < n { i -= 1 } // MISS SW-21
    repeat { i += 1 } while i < n // MISS SW-20
}

func nullable(s: String?, u: User?) {
    let name = s ?? "guest" // HIT SW-22
    let deep = u?.name ?? "guest" // HIT SW-22
    let tern = s == nil ? "a" : "b" // MISS SW-22
}

func statements() async throws {
    save(1) // HIT SW-23
    self.store.save(2) // HIT SW-23
    try await store.save(3) // HIT SW-23
    Analytics.track("x") // HIT SW-23
    super.viewDidLoad() // MISS SW-23
    Text("x").padding() // MISS SW-23
    let r = save(4) // MISS SW-23
    if ready { save(5) } // MISS SW-23
    items.forEach { $0.run() } // HIT SW-23
}

// 鏈接在 #if 裡:語法樹拆成幾句,從 #if、#else、#endif 起頭的那幾句不收;第一句規則照收,由主程式排除
func postfixIf(v: V) {
    begin() // HIT SW-23
    v.a() // HIT SW-23
    #if os(iOS) // MISS SW-23
        .b()
    #elseif os(macOS) // MISS SW-23
        .g()
    #else // MISS SW-23
        .c()
    #endif // MISS SW-23
        .d()
    end() // HIT SW-23
    v.e() // HIT SW-23
    // 註解夾在中間
    #if DEBUG // MISS SW-23
        .f()
    #endif
}

func plainIf() {
    save(1) // HIT SW-23
    #if DEBUG
    save(2) // HIT SW-23
    #endif
    save(3) // HIT SW-23
}

final class Order {
    convenience init(s: String) {
        self.init(n: s.count) // MISS SW-23
        self.initialize() // HIT SW-23
        log(s) // HIT SW-23
    }
}

func siblings(xs: [Int], s: String) {
    let a1 = xs.first // HIT SW-24
    let a2 = xs.last // HIT SW-25
    let a3 = s.hasPrefix("a") // HIT SW-26
    let a4 = s.hasSuffix("a") // HIT SW-27
    let a5 = xs.dropFirst() // HIT SW-28
    let a6 = xs.dropLast(2) // HIT SW-29
    let a7 = min(a, 3) // HIT SW-30
    let a8 = xs.max() // HIT SW-31
    let a9 = s.lowercased() // HIT SW-32
    let b1 = s.uppercased() // HIT SW-33
    let first = xs[0] // MISS SW-24
    let last = xs[1] // MISS SW-25
    let b4 = s.hasPrefix // MISS SW-26
    let b5 = s.hasSuffix // MISS SW-27
    let b6 = other.dropFirstItem() // MISS SW-28
    let b7 = other.dropLastItem() // MISS SW-29
    let min = range.min // MISS SW-30
    let max = range.max // MISS SW-31
    let b8 = lowercased // MISS SW-32
    let b9 = uppercased // MISS SW-33
}
