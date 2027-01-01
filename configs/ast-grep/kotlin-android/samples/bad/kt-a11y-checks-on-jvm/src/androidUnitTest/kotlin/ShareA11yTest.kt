package bad

import androidx.compose.ui.test.junit4.accessibility.enableAccessibilityChecks
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.tryPerformAccessibilityChecks
import org.junit.Rule
import org.junit.Test

class ShareA11yTest {
    @get:Rule
    val composeTestRule = createComposeRule()

    // 壞例三:跨平台專案的電腦測試
    @Test
    fun share_isReadable() {
        composeTestRule.enableAccessibilityChecks()   // BAD
        composeTestRule.setContent { ShareScreen() }
    }
}
