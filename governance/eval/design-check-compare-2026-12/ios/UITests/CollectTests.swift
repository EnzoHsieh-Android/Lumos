import SwiftUI
import UIKit
import XCTest

/// 只蒐集證據,不判對錯。LAB_TABLE 是設計對照表(量文字框要用它的字級);LAB_CASES、LAB_STATES 逗號分隔。
final class CollectTests: XCTestCase {
    @MainActor func testCollect() throws {
        continueAfterFailure = false   // 畫面沒出來、按鈕沒按到就停,不寫半套證據
        let e = ProcessInfo.processInfo.environment
        let out = URL(fileURLWithPath: e["LAB_OUT"]!)
        let table = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: e["LAB_TABLE"]!))) as! [String: Any]
        let fonts = table["fonts"] as! [String: [String: Double]]          // 節點名 → 字級、字重
        let buttonText = table["buttonText"] as! [String: String]          // 按鈕裡的文字節點 → 按鈕(系統會併掉)
        for c in e["LAB_CASES"]!.split(separator: ",").map(String.init) { for state in e["LAB_STATES"]!.split(separator: ",").map(String.init) {
            let dir = out.appendingPathComponent("\(c)-\(state)")
            if FileManager.default.fileExists(atPath: dir.appendingPathComponent("nodes.json").path) { continue }
            let app = XCUIApplication()
            app.launchEnvironment = ["LAB_CASE": c.hasPrefix("BASE") ? "" : c, "LAB_ENV": state]
            let a = Date(); app.launch()
            XCTAssertTrue(app.descendants(matching: .any)["screen"].firstMatch.waitForExistence(timeout: 30))
            let tap = (e["LAB_TAP"] ?? "").split(separator: ":").map(String.init)   // 情境:要按的節點
            if tap.count == 2, tap[0] == state { app.buttons[tap[1]].tap(); Thread.sleep(forTimeInterval: 0.5) }
            let t0 = Date()
            let cat: UIContentSizeCategory = state == "font2" ? .accessibilityExtraLarge : .large
            let k = UIFontMetrics(forTextStyle: .body).scaledValue(for: 1000, compatibleWith: UITraitCollection(preferredContentSizeCategory: cat)) / 1000
            var nodes: [String: [String: Any]] = [:], full = ""
            func generic(_ id: String) -> String { id.replacingOccurrences(of: #"^([a-z]+)\d+"#, with: "$10", options: .regularExpression) }
            func measure(_ id: String, _ text: String, _ width: CGFloat) -> [String: Any] {
                guard let f = fonts[id] ?? fonts[generic(id)] else { return [:] }
                let w = f["weight"]!, weight: Font.Weight = w >= 800 ? .heavy : w >= 700 ? .bold : w >= 600 ? .semibold : w >= 500 ? .medium : .regular
                let t = Text(text).font(.system(size: f["size"]! * k, weight: weight))
                func fit(_ v: some View, _ w: CGFloat) -> CGSize { UIHostingController(rootView: v).sizeThatFits(in: CGSize(width: w, height: 9000)) }
                let one = fit(t.fixedSize(), 9000), wrap = fit(t.fixedSize(horizontal: false, vertical: true), width + 0.5)
                return ["one": [one.width, one.height], "wrapHeight": wrap.height]
            }
            func walk(_ s: any XCUIElementSnapshot, _ depth: Int) {
                full += String(repeating: " ", count: depth) + "\(s.elementType.rawValue) \(s.identifier) \(s.label) \(s.frame) \(s.isEnabled) \(s.isSelected) \(s.value ?? "")\n"
                if !s.identifier.isEmpty {
                    var o: [String: Any] = ["frame": [s.frame.minX, s.frame.minY, s.frame.width, s.frame.height], "type": s.elementType.rawValue, "enabled": s.isEnabled, "click": s.elementType == .button]
                    if s.elementType == .staticText { o["text"] = s.label; o.merge(measure(s.identifier, s.label, s.frame.width)) { a, _ in a } } else { o["label"] = s.label }
                    if nodes[s.identifier] == nil { nodes[s.identifier] = o } else { nodes[s.identifier]!["dup"] = true }
                }
                s.children.forEach { walk($0, depth + 1) }
            }
            walk(try app.snapshot(), 0)
            for (t, b) in buttonText where nodes[t] == nil {
                guard let n = nodes[b], let f = n["frame"] as? [CGFloat], let s = n["label"] as? String else { continue }
                var o = measure(t, s, f[2]); let one = o["one"] as? [CGFloat] ?? [f[2], f[3]]
                let w = min(f[2], one[0] + 24), h = min(f[3], one[1] + 4)      // 併掉的文字沒有框,取按鈕正中央
                o["frame"] = [f[0] + (f[2] - w) / 2, f[1] + (f[3] - h) / 2, w, h]; o["text"] = s; o["synth"] = true; nodes[t] = o
            }
            let t1 = Date(); let shot = XCUIScreen.main.screenshot(); let t2 = Date()
            try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
            try shot.pngRepresentation.write(to: dir.appendingPathComponent("shot.png"))
            try full.write(to: dir.appendingPathComponent("tree.txt"), atomically: true, encoding: .utf8)
            let j: [String: Any] = ["platform": "ios", "scale": shot.image.scale, "fontScale": k, "nodes": nodes,
                                    "ms": ["launch": t0.timeIntervalSince(a) * 1000, "tree": t1.timeIntervalSince(t0) * 1000, "shot": t2.timeIntervalSince(t1) * 1000]]
            try JSONSerialization.data(withJSONObject: j, options: [.prettyPrinted, .sortedKeys]).write(to: dir.appendingPathComponent("nodes.json"))
        } }
    }
}
