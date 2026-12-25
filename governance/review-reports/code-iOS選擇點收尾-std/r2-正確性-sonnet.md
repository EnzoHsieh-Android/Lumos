severity: minor

## F1 Swift 還有三處漏寫,收貨紀錄卻寫沒有其他要改的
severity: minor
blocking: 否
引句:「也用副檔名搜過,沒有其他要改的」
依據: file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:27`

- **漏寫一:推送手冊 06 第 27 行(`situation-rule --point`)。** 父條款只寫了 Kotlin 照覆蓋回指、C# 照計劃範圍。「沒有候選來源也擋下」那句同樣只列這兩種。Swift 跟 C# 走同一套,`skills/swift-idioms/choice-points.md:53` 已寫明;`_situation_rule_point_parent` 是看有沒有逐測試覆蓋來分,Swift 沒有。
- **漏寫二:同檔第 25 行。** 測試骨架寫成「Kotlin JUnit、C# xUnit」。`_choice_draft_skel` 對 `swift` 也會產 Swift Testing 骨架。
- **漏寫三:`README.en.md:388`。** 父條款來源只寫「coverage in Kotlin」和「scope links in C#」。
- **來源:** 三處漏寫是原本就有的。「沒有其他要改的」是這次修補寫進 `r1-intake.md` 的,跟事實不符。驗證紀錄的「漏寫的都補上了」後面雖然只列了幾處,讀起來也像全部補完。
- **附帶(這次修補造成):** 同一段「漏掉的原因」只解釋得了 f1(提到 Swift 但說法過時)。f2 那一行根本沒提 Swift,只寫了副檔名。
- **影響:** 這幾處沒有把 Swift 寫成不支援,工具實際行為與擋下訊息也不受影響,所以不擋。
- **怎麼改:** 第 27 行的兩處「C#」改成「C# 與 Swift」,第 25 行加上 Swift Testing,`README.en.md:388` 改成「in C# and Swift」。`r1-intake.md` 那句跟著改。

## 核對過、沒問題的

- **上一輪三條都修到了:**
  - 手冊第 23 行已改用 Dart 當例子。
  - `choice-points.md` 第 7 行已補 `.swift`。
  - `live/4` 的說明已寫進 `-std/r1-intake.md`,跟該檔輸出(切分支被擋、後面判殺掉、檔尾是程序清單)對得上。當時的腳本不在卷證裡,「取回設定與測試檔、清帳、提交」那幾步我無法獨立核對。
- **手冊第 23 行逐句實跑:** 我載入 `scripts/lumos`,用臨時設定呼叫 `_unseen_choice_lines`。
  - 只宣告 `dart`:印出「提醒:這次改到 1 支 .dart 正式碼,選擇點只看 Kotlin,沒看過它們」,跟手冊逐字相符。
  - 加上 C#、Swift,今天(Swift 未生效):`.swift` 印「對 Swift 還沒生效(生效日 2026-12-26)」,`.dart` 那行印「只看 Kotlin、C#」。
  - 把 `LUMOS_CHOICE_SINCE_SWIFT` 提前:印「只看 Kotlin、C#、Swift」,`.swift` 不再另印。
  - C# 還沒生效走同一段迴圈,我只讀了程式,沒有實跑。
- **第 7 行:** 語言表有三列,副檔名與所寫一致。
- **驗證紀錄改過的那句:** 「核對之後審查又找到的兩處」與 `-std/r1-intake.md` 的 f1、f2 相符。列出的補寫位置與上一版加這次修補相符。
- **技能檔與 README:** 用關鍵字搜過,除上面三處外沒看到把 Swift 寫成選擇點不支援或漏掉的句子。`test-tools --stack` 只列 `kotlin|csharp` 是對的,實跑 `--stack swift` 會回建議表沒有這個棧。

測試總檔、模擬器、`xcodebuild` 都沒有跑。臨時目錄 `/tmp/lumos-seat-work/code-iOS選擇點收尾-std/r2` 已刪掉。

總結:最嚴重等級 minor,blocking 0 條。
