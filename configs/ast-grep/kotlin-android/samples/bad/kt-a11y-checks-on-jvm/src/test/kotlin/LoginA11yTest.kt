package bad

import androidx.compose.ui.test.junit4.accessibility.enableAccessibilityChecks
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.tryPerformAccessibilityChecks
import org.junit.Rule
import org.junit.Test

class LoginA11yTest {
    @get:Rule
    val composeTestRule = createComposeRule()

    // 壞例一:電腦上跑,開了也不檢查
    @Test
    fun login_buttonsAreLargeEnough() {
        composeTestRule.enableAccessibilityChecks()   // BAD
        composeTestRule.setContent { LoginScreen() }
        composeTestRule.onRoot().tryPerformAccessibilityChecks()
    }
}
