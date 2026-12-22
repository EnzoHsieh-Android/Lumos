import Foundation

func save(_ data: Data, to url: URL) {
    do {
        try data.write(to: url)
    } catch {}
}

func load(_ url: URL) -> Data? {
    do {
        return try Data(contentsOf: url)
    } catch let error {
    }
    return nil
}

func listen(_ url: URL) async {
    do {
        for try await line in url.lines {
            print(line)
        }
    } catch _ {
    }
}
