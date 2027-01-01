package good

import androidx.compose.ui.test.junit4.ComposeContentTestRule
import androidx.compose.ui.test.junit4.accessibility.enableAccessibilityChecks

// 好例二:兩邊共用的測試輔助碼,裝置上的測試也用得到
fun ComposeContentTestRule.withA11y(): ComposeContentTestRule {
    enableAccessibilityChecks()
    return this
}
