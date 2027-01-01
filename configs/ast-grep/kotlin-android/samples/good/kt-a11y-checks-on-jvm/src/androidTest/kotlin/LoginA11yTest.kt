package good

import androidx.compose.ui.test.junit4.accessibility.enableAccessibilityChecks
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.tryPerformAccessibilityChecks
import org.junit.Rule
import org.junit.Test

// 好例一:同樣的寫法放在裝置上跑的測試,會真的檢查
class LoginA11yTest {
    @get:Rule
    val composeTestRule = createComposeRule()

    @Test
    fun login_buttonsAreLargeEnough() {
        composeTestRule.enableAccessibilityChecks()
        composeTestRule.setContent { LoginScreen() }
        composeTestRule.onRoot().tryPerformAccessibilityChecks()
    }
}
