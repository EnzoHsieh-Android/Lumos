severity: minor

### g1
severity: minor
blocking: 否
引句:「只用下面兩層找慢在哪一行」

- **哪裡不一樣:** iOS 效能篇開頭說,每層問什麼、什麼條件才往下,以 Android 逐層診斷為準。Android 的入口條件是 L0 報出退步或沒達門檻,「都沒有就停」;它也明寫不採「每次都錄」。
- **缺什麼:** iOS 把 L0 整層不判,卻沒說改用什麼條件進第二層。接手寫實作計劃的人照 Android 規則會永遠停在 L0,否則就得自己發明入口條件。
- **出處寫法:** 〈使用者的決定〉把「所以先不判、只用下面兩層」跟使用者原話「沒有」寫在同一條,看起來像使用者裁的。端到端那篇對同類推論有寫明「編排者推的」。
- file: `docs/lumos-toolchain-knowledge/Projects/Android逐層診斷_計劃.md:35`
- file: `docs/lumos-toolchain-knowledge/Projects/Android逐層診斷_計劃.md:20`
- file: `docs/lumos-toolchain-knowledge/Projects/iOS效能檢查工具_調研.md:35`
- file: `docs/lumos-toolchain-knowledge/Projects/iOS效能檢查工具_調研.md:104`

### g2
severity: minor
blocking: 否
引句:「已在 2026-12-26 對話裡攤開講,等使用者確認。」

- **哪裡不一樣:** 模擬器例外偏離了使用者舊裁定 d2,內文有講明,這點沒問題。但「等使用者確認」只是一句散文。
- **缺少的掛鉤:** 鄰居的做法是放進 `pending_questions` 或掛一行 `REVISIT:`,CLAUDE.md 鐵則 4 也這樣要求。本篇兩條 `REVISIT` 管的是實作計劃與 Maestro 3,都不會叫人回頭確認這件事。
- **其他位置看不到待確認:** 同篇摘要的 `WHY:`、開頭的「定案」和總路線的「工具定案」,都讀不出這一點還沒確認。
- file: `CLAUDE.md:64`
- file: `docs/lumos-toolchain-knowledge/Projects/模擬器自動開關與裝置分工_計劃.md:18`
- file: `docs/lumos-toolchain-knowledge/Projects/iOS端到端驗收工具_調研.md:80`

### g3
severity: minor
blocking: 否
引句:「現在只提醒;那邊改成擋的條件成立時,iOS 要有實機、而且同一套統計判法也接上了才跟著改。」

- **哪裡不一樣:** 對 Android 的描述屬實,毫秒類在那邊是照跑、只提醒。
- **兩篇說法不一:** 這句寫 iOS 跟著「只提醒」。同一篇的使用者決定寫「先不判」,端到端那篇的四塊表寫「不判」。
- **影響:** 接手的人分不出 iOS 第一版該在模擬器上照跑、印提醒,還是整塊不跑。
- file: `docs/lumos-toolchain-knowledge/Projects/iOS效能檢查工具_調研.md:90`
- file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:81`

## 三問結論

**1. 分層與依賴方向**
- 兩篇調研放在 `Projects/`,總路線的 `related` 與內文指向它們,調研再指回 Android 各計劃,方向跟既有一樣。
- 截圖工具包的 `PITFALL` 放在 `Systems/android-e2e-acceptance` 可以接受。該節點聲明不負責截圖比對的實作(同檔第 6 行),但這個症狀出在它的驗收流程呼叫截圖腳本、收差異圖這一段。
- 不對齊共 0 條,其中 major 0 條。

**2. 命名與欄位**
- `WHY:` 有出處與因,`FACT:` 有來源、確認日、`recheck` 週期與查法。
- `PITFALL:` 有出處、根因、觸發、不適用、修法與 `repro`。
- `REVISIT:` 帶日期,「使用者的決定」這種節名在鄰近筆記也有。
- 只有待確認事項沒掛回頭條件(g2)。
- 不對齊共 1 條,其中 major 0 條。

**3. 第二種做法與對 Android 的說法**
- 對 d1、d2、記憶體快照保存規則、指紋排除的測試資料夾、四塊擋法的描述,我對照後沒看到不屬實的地方。
- 模擬器跑操作流程與截圖的偏離有寫明。
- 剩下效能層略過 L0 後的入口條件沒說(g1),以及「只提醒」與「不判」並存(g3)。
- 不對齊共 2 條,其中 major 0 條。

我沒有建立任何暫存檔或臨時 repo,也沒改 repo 裡的檔。
