import Foundation

func save(_ data: Data, to url: URL) throws {
    do {
        try data.write(to: url)
    } catch {
        print("寫入失敗", error)
        throw error
    }
}

func cleanUp(_ url: URL) {
    do {
        try FileManager.default.removeItem(at: url)
    } catch {
        // 暫存檔清不掉沒關係,系統會自己清
    }
}

func waitThenRefresh(_ refresh: () async -> Void) async {
    do {
        try await Task.sleep(for: .seconds(3))
        await refresh()
    } catch {}
}
