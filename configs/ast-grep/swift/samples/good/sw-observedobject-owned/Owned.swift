import SwiftUI

final class CounterModel: ObservableObject {
    static let shared = CounterModel()
    @Published var count = 0
}

struct OwnerView: View {
    @StateObject private var model = CounterModel()

    var body: some View {
        ChildView(model: model)
    }
}

struct ChildView: View {
    @ObservedObject var model: CounterModel
    @ObservedObject var global = CounterModel.shared

    var body: some View {
        Text("\(model.count)")
    }
}
