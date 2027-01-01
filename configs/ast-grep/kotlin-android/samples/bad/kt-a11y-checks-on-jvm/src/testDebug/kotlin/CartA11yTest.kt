package bad

import androidx.compose.ui.test.junit4.accessibility.enableAccessibilityChecks
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.tryPerformAccessibilityChecks
import org.junit.Rule
import org.junit.Test

class CartA11yTest {
    @get:Rule
    val composeTestRule = createComposeRule()

    // 壞例二:除錯版的電腦測試,寫在 with 裡
    @Test
    fun cart_isReadable() {
        with(composeTestRule) {
            enableAccessibilityChecks()   // BAD
            setContent { CartScreen() }
            onRoot().tryPerformAccessibilityChecks()
        }
    }
}
