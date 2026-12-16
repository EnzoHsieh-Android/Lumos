severity: minor

## 文件對來源

- **「預設開」:對得上。**
  - 來源:https://kotlinlang.org/docs/gradle-compilation-and-caches.html
  - 那一頁寫:「The Kotlin Gradle plugin supports incremental compilation, which is enabled by default for Kotlin/JVM and Kotlin/JS projects.」
- **`kotlin.incremental=false` 可關:對得上。**
  - 同一頁寫:「Set `kotlin.incremental=false` for Kotlin/JVM.」
- **「每次建置都要帶」:寫得比來源寬,見 sj1。**
  - 來源是:「Use `-Pkotlin.incremental=false` ... as a command line parameter. The parameter should be added to each subsequent build.」
  - 這句只掛在命令列 `-P` 寫法上。放進 gradle.properties 的寫法,那一頁沒說要每次帶。
- **「問題有時隔幾輪才浮現」:對得上。**
  - 同一頁寫:「Sometimes problems with incremental compilation become visible several rounds after the failure occurs.」
- **「快取在建置資料夾、沒有版控是我們自己的觀察,那一頁沒有講」:誠實標對了。**
  - 我確認那一頁沒講增量快取放哪,也沒提版控。頁面只在建置報告處提到 `build/reports/kotlin-build/`。
- **「它們重跑」對 Swift 工具那串討論:站得住。**
  - 來源:https://github.com/ericodx/swift-mutation-testing/discussions/59
  - 維護者寫:「Removed test files invalidate `.killed` entries whose killer was in the deleted file.」
- **對 StrykerJS:站得住。**
  - 來源:https://stryker-mutator.io/docs/stryker-js/incremental/
  - 該頁寫殺掉的結果只在「the culprit test still exists, and it didn't change」時沿用。殺掉它的測試不在了,就不沿用,也就是重跑。
  - 文件沒有逐字寫「測試被移除就重跑」,這是從上面那句推出來的。
- **對 PIT:文件沒明講。**
  - 來源:https://pitest.org/quickstart/incremental_analysis/
  - 該頁只說殺掉它的測試沒變時視為仍被殺掉。殺掉它的測試改了,會把上次殺掉它的測試排到最前面,沒說是否重跑。測試被移除的情形,該頁沒寫。
  - 計劃那一列只在「旁證」處引 Swift 討論串,沒有把 PIT 列為這個概括的依據。所以這一點不構成錯誤。我只是標明:PIT 不能拿來佐證「它們重跑」。

### sj1
severity: minor
blocking: 否
依據: rule:https://kotlinlang.org/docs/gradle-compilation-and-caches.html
引句:「可用 `kotlin.incremental=false` 關(每次建置都要帶;gradle-compilation-and-caches 頁」
來源:https://kotlinlang.org/docs/gradle-compilation-and-caches.html。我實際看到的話是「Use `-Pkotlin.incremental=false` or `-Pkotlin.incremental.js=false` as a command line parameter. The parameter should be added to each subsequent build.」

「每次建置都要帶」只對命令列 `-P` 寫法成立。寫進 gradle.properties 的 `kotlin.incremental=false` 是持久設定,那一頁沒說要每次帶。

回頭條件那行(「`kotlin.incremental=false`,每次建置都要帶」)是同一個寬化。照字面做的人可能以為屬性檔要重寫。

建議把兩處都改成「用 `-P` 命令列帶時每次建置都要帶」。

## 世界對照

這一輪沒有新做法,我只確認(2)那一格的分歧寫法。

- **相反在哪:** 計劃說同類工具在殺掉它的測試不見時重跑,這裡照舊當已處置。我查到的做法支持這個對比。
  - Swift 工具和 StrykerJS 在殺掉它的測試被移除時,都不沿用殺掉的結果。
  - PIT 沒有明講,但也沒有相反的說法。
- **沒有誇大或說錯:** 計劃在這一格明說「旁證不是官方規格」,又用自己的情形和代價去對比,沒有宣稱各工具文件都這樣寫。
- **可改進處:** 「這類工具」若要更準,可以把 PIT 排除在概括之外,或註明它沒講。我不當作 finding 標。

方向:對 — 兩列引的來源大致站得住,只有「每次建置都要帶」多推了一步;來源:https://kotlinlang.org/docs/gradle-compilation-and-caches.html、https://stryker-mutator.io/docs/stryker-js/incremental/
