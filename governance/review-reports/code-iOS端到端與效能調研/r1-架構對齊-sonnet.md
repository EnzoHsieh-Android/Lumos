severity: major

### a1
severity: major
blocking: 是

引句:「有沒有可用的實體 iPhone。這決定」

效能調研把「有沒有變慢」那一層寫成:有實體 iPhone 就能真的擋推送。Android 即使在實機上,毫秒類效能也只提醒、不擋,要等統計化計劃的第 1、3、4 條上線才改成擋:
- file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:30`、`:81`、`:286`
- file: `docs/lumos-toolchain-knowledge/Projects/Android逐層診斷_計劃.md:119`(不把任何一層的毫秒數字當推送閘)

調研沒有提到這條。總路線要求比照 Android,接手的人照這句會設計出一道用毫秒數字擋推送的 iOS 閘。建議改成「第一版比照 Android 只提醒」;若刻意要不同,就寫明理由。

### a2
severity: major
blocking: 是

引句:「產物目錄、畫面結構、`simctl io` 錄影」

「Android 每一項對到什麼」的失敗現場這一列加了錄影,Android 既有做法明寫不錄影:file: `docs/lumos-toolchain-knowledge/Projects/E2E紅燈現場與不穩帳_計劃.md:50`。

那邊的理由有兩個:`maestro record` 要多跑一次,而且現場截圖與逐步記錄已經夠定位。`simctl io` 可以避開第一個理由,避不開第二個。表裡沒說這是刻意跟 Android 不同,接手的人會以為 Android 也留影片,並在 iOS 多做一套現場收集。建議拿掉錄影,或標明「Android 不錄影,iOS 要加的理由是什麼」。

### a3
severity: minor
blocking: 否

引句:「| 有沒有變慢 | Macrobenchmark | Release 組建的 XCUITest 效能測試」

這篇對 Android 第一層的描述(白話段與本表)只講「變慢才往下」。實際的 L0 是「報出退步,或任一指標沒達人裁的門檻」就往下,記憶體類檢查沒過則直接到 L3:file: `docs/lumos-toolchain-knowledge/Projects/Android逐層診斷_計劃.md:35`。

iOS 欄只寫「自己比對」,沒交代人裁門檻檔這一路要不要對應。

### a4
severity: minor
blocking: 否

引句:「| 產物指紋 | 對 .app 目錄內所有檔排序後算雜湊 |」

Android 的「指紋」是專指一個東西:提交檔案樹裡的 App 原始碼加驗收素材,查證紀錄與推送判定都用它當鍵(file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:123`)。建出的 APK 與裝置上那份的雜湊,在紀錄裡另記為 sha256。

這一列把建置產物雜湊叫做指紋,容易讓人拿它當紀錄的鍵。建議改叫「產物 sha256」,指紋沿用原始碼樹那一套。

### a5
severity: minor
blocking: 否

引句:「updated: 2026-12-25」

`iOS測試防竄改_計劃` 在 2026-12-26 把狀態改成 done,`updated` 仍停在 12-25。同一批改的總路線有跟著改日期。用 `lumos set` 改開頭欄位會同時把 `updated` 改成當天(file: `scripts/lumos:42173` 一帶的說明),看起來這次是手改,不符 repo 根 `CLAUDE.md` 鐵則 2。

### 三問結論

1. **分層與依賴方向:對齊。** 調研放調研、順序與連結放總路線,調研裡沒寫條款。總路線的 `related` 指向兩篇調研,調研的 `related` 指回總路線與 Android 計劃,方向跟既有筆記一樣(對照 `docs/lumos-toolchain-knowledge/Projects/CSharp架構與流程補強_調研.md:9-12`)。
2. **命名與欄位:大致對齊。** 檔名、`type`、`status`、標籤、`summary` 裡的 `FLAG`/`SEE`/`REVISIT` 都有前例(同上檔 `:17-31`,以及 `Maestro截圖基準比對_調研.md`)。兩篇新調研跑 `lumos lint` 都是 0 問題。只有 a5 的日期欄位不一致。
3. **第二種做法:有。** a1 的毫秒數字擋推送與 a2 的錄影,跟 Android 既有決定不同,而且沒有說明;a3、a4 是對 Android 的描述不完整與用詞撞名。功能對照表、查證紀錄、不穩帳(第二次才過、沿用外層重跑)、逐項讀出檢查有沒有跑過這幾句,跟 Android 現況對得上。

不對齊共 5 條,其中 major 2 條。

我沒有改 repo,沒有開模擬器,也沒有在 `/tmp/lumos-seat-work/` 建任何東西,所以沒有要清的。
