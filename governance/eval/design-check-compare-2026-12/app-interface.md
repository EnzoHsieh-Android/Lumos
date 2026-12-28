# 畫面程式的接口(寫畫面席照這份交;蒐集程式照這份接)

## Android(Compose,套件名 `lab`)
交一個資料夾:`java/lab/*.kt`、`assets/`(圖片,用 AssetManager 讀)。必須有:
```kotlin
data class LabEnv(val width: Int = 390, val height: Int = 760, val fontScale: Float = 1f, val dark: Boolean = false)
fun labEnv(case: String, state: String): LabEnv   // font2 回 2f;dark 回 true
@Composable fun LabScreen(case: String, state: String)
```
可用套件只有 compose-bom 2025.10.01 的 foundation、ui 與 activity-compose(沒有 material、沒有 coil)。JVM 17、compileSdk 36、minSdk 26。
每個不以 `_` 開頭的節點設 `Modifier.testTag(節點名)`,`screen` 是最外層。動畫要停在固定的一格。

## iOS(SwiftUI)
交一個資料夾:`*.swift` 與圖片檔(平放,用 `UIImage(named:)` 讀)。要有 `@main` App,從 `ProcessInfo.processInfo.environment` 讀 `LAB_CASE`(空字串是正確版)與 `LAB_ENV`(情境名)。畫面放進 390x760 的框、貼齊安全區左上角。`font2` 用 `.dynamicTypeSize(.accessibility3)`,其餘 `.large`;深淺色用 `.preferredColorScheme`。部署版本 iOS 26,不用任何套件。
每個不以 `_` 開頭的節點設 `.accessibilityIdentifier(節點名)`。容器要加 `.accessibilityElement(children: .contain)` 才找得到;圖片也要找得到。按鈕裡的文字節點會被系統併進按鈕,不用處理。
