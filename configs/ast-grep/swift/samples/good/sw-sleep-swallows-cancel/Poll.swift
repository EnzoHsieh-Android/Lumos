func poll(_ refresh: () async -> Void) async throws {
    while true {
        await refresh()
        try await Task.sleep(for: .seconds(5))
    }
}

func pollUntilCancelled(_ refresh: () async -> Void) async {
    while !Task.isCancelled {
        await refresh()
        try? await Task.sleep(for: .seconds(5))
    }
}
