severity: minor

## F1 代碼審手冊「推送前會挑哪些檔」那一段仍只寫 Kotlin、C#,核對表卻記成有
severity: minor
blocking: 否
引句:「`tiers.md`、`choice-points.md`、手冊 05、`README.md`、`README.en.md` | 有」
依據: file: `skills/lumos-code-loop/choice-points.md:7`

- **壞在哪:** 第 7 行寫「改到的 `.kt`、`.cs` 正式碼每行用 ast-grep 語法樹挑一個壞法」,沒有 `.swift`。同一檔第 3、5 行與 `tiers.md` 都已寫三種語言,所以同一份手冊前後不一致。
- **為什麼跟這次有關:** 這次的 S12 逐處核對把 `choice-points.md` 記成「有」,驗證紀錄也寫漏掉的都補上了,這一處沒抓到。
- **怎麼改:** 第 7 行改成「`.kt`、`.cs`、`.swift`」。`r1-intake.md` 的核對表同時記上這一處。

## 核對過、沒有問題的部分

- **指令說明:** `choice-kill` 的兩處說明都寫成「C# 與 Swift 平台不支援合批編譯」,兩處一致,句式沿用原本 C# 的寫法。
- **其他手冊:** 代碼審入口表、`finish.md`、手冊 06 的改法,跟旁邊 Kotlin、C# 的寫法一致。
- **卷證目錄:** light 一席出重大發現後另開 `-std` 迴圈,有先例(`code-CSharp分析器配方-std`)。實跑輸出放子目錄也有先例,既有名稱有 `evidence/`、`experiment/`、`validation/` 等,沒有統一名稱,所以 `live/` 不算第二種做法。
- **驗證紀錄:** 合進主線後的重跑接在原本那篇後面,原始輸出與核對表用路徑指過去,沒有整份重抄。
- **計劃結案:** `status`、`updated`、狀態標籤三處一起改,跟其他已完成的選擇點計劃一致。總路線第 2 層那一列本來就寫「實作完成」並指向這份計劃。

最嚴重等級:minor;blocking 0 條。
