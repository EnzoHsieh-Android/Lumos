import Foundation

final class Ticker {
    private var timer: Timer?

    func start() {
        timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in
            self?.tick()
        }
    }

    func once() {
        timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: false) { _ in
            self.tick()
        }
    }

    private func tick() {}
}
