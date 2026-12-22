import SwiftUI

final class CounterModel: ObservableObject {
    @Published var count = 0
}

struct CounterView: View {
    @ObservedObject private var model = CounterModel()

    var body: some View {
        Text("\(model.count)")
    }
}
