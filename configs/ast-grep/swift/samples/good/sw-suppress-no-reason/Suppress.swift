import Foundation

// swiftlint:disable:next force_try - 內建資源,讀不到就是打包壞了
let config = try! JSONSerialization.data(withJSONObject: [1])

@diagnose(DeprecatedDeclaration, as: ignored, reason: "後台還沒換新介面")
func legacy() { oldCall() }
