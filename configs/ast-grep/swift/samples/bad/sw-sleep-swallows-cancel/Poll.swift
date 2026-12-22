func poll(_ refresh: () async -> Void) async {
    while true {
        await refresh()
        try? await Task.sleep(for: .seconds(5))
    }
}
