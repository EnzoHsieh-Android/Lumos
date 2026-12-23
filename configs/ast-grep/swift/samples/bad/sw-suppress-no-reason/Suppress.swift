import Foundation

// swiftlint:disable:next force_try
let config = try! JSONSerialization.data(withJSONObject: [1])

@diagnose(DeprecatedDeclaration, as: ignored)
func legacy() { oldCall() }
