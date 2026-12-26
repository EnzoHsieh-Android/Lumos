severity: minor

### d1
severity: minor
blocking: 否
引句:「  - scope/platform」
兩篇調研都掛 `scope/platform`。這一類的定義是「平台、分發與生命週期」,管怎麼裝到機器上、跟 Claude/Codex 怎麼接、怎麼更新怎麼拆,不是手機平台。技術棧的工具調研,鄰居掛的是 `scope/stack-knowledge`。
file: `docs/lumos-toolchain-knowledge/Projects/工具分類_計劃.md:46`
file: `docs/lumos-toolchain-knowledge/Projects/工具分類_計劃.md:47`
file: `docs/lumos-toolchain-knowledge/Projects/Maestro截圖基準比對_調研.md`(開頭欄位 tags)

### d2
severity: minor
blocking: 否
引句:「模擬器沒有裝置的上限可比,這項在模擬器上判不了」
調研寫「擋不擋也照那張表」。Android 那張表是「沒判到也擋」,而 `stability_checks` 的預設清單含 `peak_vitals` 和 `strictmode`。清單裡每一項還要有門檻條目,缺一個就回 2。

iOS 這兩項一個「判不了」,一個「沒找到直接對應」。照預設走會一直擋推送。篇內沒說要把它們移出清單、改成只提醒,還是別的做法,和 Android 的差異沒交代完。
file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:64`
file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:80`

### d3
severity: minor
blocking: 否
引句:「兩份記憶體快照,`heap -diffFrom` 比」
這一列把 `java_growth` 和 `instances` 併成同一個做法。Android 兩者判法不同:`java_growth` 比兩份快照的增加量;`instances` 只數 N 輪後那一份的實例數有沒有超過宣告上限,不做差集。照這列實作,`instances` 容易被做成差值判定。下一段雖然寫了檢查項以 Android 那篇為準,但沒點出這個差別。
file: `docs/lumos-toolchain-knowledge/Projects/Android記憶體與穩定性驗收_計劃.md:56`
file: `docs/lumos-toolchain-knowledge/Projects/Android記憶體與穩定性驗收_計劃.md:57`

### d4
severity: minor
blocking: 否
引句:「讀逐輪數字,自己比對前後版,也比對人裁的門檻」
Android 的前後版比對和門檻判定走既有的 `lumos macrobench`,包含基準、退步、輪數不足這些判法。iOS 這裡只寫「自己比對」,沒說是把逐輪數字接進同一支指令,還是另寫比對器,也沒說為什麼不能沿用。接手的人可能做出第二套比對器。後文的「同一套統計判法也接上了」只講到改成擋的條件。
file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:81`

### d5
severity: minor
blocking: 否
引句:「建議 iOS 端到端驗收用 Maestro、只在模擬器跑,備援是 XCUITest」
兩篇的摘要都是「建議採用某工具」,但都沒有 `PRIOR-ART:` 行,也沒有撤除條件 `RETIRE-IF:`。指定對照的兩篇調研摘要裡都有 `PRIOR-ART:`,CSharp 那篇和 Android 診斷證據接入調研還有 `RETIRE-IF:`。不是所有調研都寫,CLAUDE.md 的要求也是針對計劃筆記,所以只算和近鄰寫法不一致。
file: `docs/lumos-toolchain-knowledge/Projects/CSharp架構與流程補強_調研.md:28`
file: `docs/lumos-toolchain-knowledge/Projects/Android診斷證據接入_調研.md:23`

### 三問結論

1. **分層與依賴方向:對齊。** 兩篇調研放在 `Projects/*_調研`,總路線用 `related` 和正文連過去,兩篇互相用 `SEE:` 連,並指回 Android 計劃作單一來源、不重抄。計劃改成 `done` 時,`status` 欄位和 `status/done` 標籤一起改,和其他已完成的 iOS 計劃一致。
2. **命名與欄位:大致對齊。** `WHY:` 有 `[出處:]` 和 `[因:]`,`FACT:` 有 `[來源:]` 和 `[confirmed:]`,回頭條件是帶日期的 `REVISIT:`。不一致的是分類標籤(d1),以及缺 `PRIOR-ART:` 和 `RETIRE-IF:`(d5)。
3. **第二種做法:沒有明確引入第二套流程。** 四塊(UI 流程、截圖比對、記憶體與穩定性、毫秒類效能)和七種檢查(`native_unreachable`、`java_growth`、`instances`、`peak_vitals`、`exits`、`strictmode`、`frozen`)都有列到。我抽查的 Android 說法屬實,包括毫秒類只提醒與改成擋的條件、`frozen` 只提醒、快照保存 7 天、重跑與不錄影、四層的往下條件。需要補交代的是 d2 到 d4。

不對齊共 5 條,其中 major 0 條。

我沒有開模擬器、沒有改 repo 任何檔,也沒有建臨時目錄,所以沒有要清的東西。外部網址和本機 Xcode 說明的內容不在這次的審查範圍,沒有查核。
