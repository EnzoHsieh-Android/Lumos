// 乾節點規則樣本(標記寫法同 choice.swift)
func noise(a: Int) async throws {
    print(a > 1) // HIT SA-1
    logger.debug("x") // HIT SA-1
    self.logger.info("x") // HIT SA-1
    os_log("x") // HIT SA-1
    printer.run() // MISS SA-1
    login.start() // MISS SA-1
    assert(a > 0) // HIT SA-2
    precondition(a > 0, "x") // HIT SA-2
    fatalError("x") // HIT SA-2
    assertUser(a) // MISS SA-2
    try await Task.sleep(for: .seconds(1)) // HIT SA-3
    try await Task<Never, Never>.sleep(nanoseconds: 1) // HIT SA-3
    Task.detached { run() } // MISS SA-3
}
struct Item: Hashable {
    static func == (l: Item, r: Item) -> Bool { l.id == r.id } // HIT SA-4
    func hash(into h: inout Hasher) { h.combine(id) } // HIT SA-4
    func hashes(into h: Int) { use(h) } // MISS SA-4
    static func < (l: Item, r: Item) -> Bool { l.id < r.id } // MISS SA-4
    var description: String { a > 1 ? "x" : "y" } // HIT SA-5
    var descriptionLength: Int { a + 1 } // MISS SA-5
}
#Preview { V(a: 1 > 2) } // HIT SA-6
struct ItemPreviews: PreviewProvider { static var previews: some View { V() } } // HIT SA-6
struct ItemView: View { var body: some View { V() } } // MISS SA-6
