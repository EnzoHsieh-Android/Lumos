severity: major

## F1 推送手冊同一列仍把 swift-xctest 寫成選擇點不支援的語言

severity: major

blocking: 是

引句:「宣告了 Kotlin、C# 或 Swift 測試平台的專案記通過前會先做選擇點預判」

依據: file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:23`

- **壞在哪**:這次在同一份手冊補了 Swift,但第 23 行(`choice-points` 那一列)還寫著「測試平台宣告了選擇點不支援的程式語言(例如 swift-xctest)時……印『這次改到 N 支 .swift 正式碼,選擇點只看 Kotlin,沒看過它們』」。同一格前面卻寫 Swift 明寫 `swift-xctest` 才列。
- **實際行為**:`scripts/lumos` 的 `_unseen_choice_lines` 照語言表判。宣告 `swift-xctest` 且已生效時,`.swift` 會被看,不印這行。還沒生效時印的是「對 Swift 還沒生效」。「只看哪些語言」也會含 Swift。
- **影響**:讀者會以為 Swift 專案的選擇點沒人看。`r1-intake.md` 與驗證紀錄「都已補上 Swift」的結論也因此不成立。
- **怎麼改**:例子換成仍不支援的語言(例如 Dart)。「只看 Kotlin、C#」那段改成依語言表列出已宣告且已生效的語言,含 Swift;「還沒生效」那句一併寫 C# 與 Swift。

## F2 代碼審的選擇點章節仍寫推送前只挑 `.kt`、`.cs`

severity: minor

blocking: 否

引句:「改到 `.kt`、`.cs`、`.swift` 正式碼(Kotlin 專案,或明寫」

依據: file: `skills/lumos-code-loop/choice-points.md:7`

- **壞在哪**:入口表現在把改 `.swift` 的人指到這一章。第 7 行卻寫「改到的 `.kt`、`.cs` 正式碼每行用 ast-grep 語法樹挑一個壞法……沒有有效處置的行會擋」,漏了 `.swift`。同檔第 3 行有寫,所以不致完全看錯。
- **連帶**:`r1-intake.md` 的核對表把 `choice-points.md` 記成「有」。
- **怎麼改**:第 7 行補上 `.swift`。

## F3 卷證 `live/4` 開頭是切換失敗的錯誤,沒有任何說明

severity: minor

blocking: 否

引句:「error: Your local changes to the following files would be overwritten by checkout:」

依據: file: `governance/review-reports/code-iOS選擇點收尾/live/4-mac-還原後重跑.txt:1`

- **壞在哪**:檔名是「還原後重跑」,第一段卻是 `git checkout` 中止(`Aborting`),後面又判「殺掉」。單看這份檔,無法知道跑的是哪個版本、斷言是否真的還原。檔尾另混進一行本機 shell 的程序清單。
- **目前影響**:驗證紀錄的表沒有引用這份的數字(35 秒),結論不靠它。
- **怎麼改**:在 `r1-intake.md`〈`live/` 是什麼〉補一句當時怎麼還原、這份能證明什麼;證明不了就註明不採用。那行程序清單刪掉。

## 核對過、沒問題的

- **合批編譯**:語言表 Swift 的 `compile_batch` 是 False,`_platform_compile_flag` 寫 true 也當關。指令說明兩處「C# 與 Swift 不支援」屬實。
- **通過前預判**:`_codeloop_pass_choice` 走 `_choice_push_round`,語言判定逐列掃 `_CHOICE_LANGS`,涵蓋 swift-xctest。
- **入口表宣告條件**:C# 與 Swift 要在設定檔明寫(`declared_by: config`),Kotlin 看平台載入結果,與表述一致。
- **驗證紀錄數字**:31、102、26、27 秒與四個判定,對得上 `live/1`、`2`、`3`、`5`。39、29 秒與擋下、放行、生效日前不要求,對得上 `live/6` 到 `9`。
- **沒能核對的**:intake 說 1 到 9 都帶 `LUMOS_CHOICE_SINCE_SWIFT`。卷證只有輸出、沒有指令,從 `live/` 看不出來。
- **結案**:計劃沒有 `REVISIT` 回頭條件,`lumos lint` 0 問題。S13 有對應輸出。S12 清單列的各處都提到了 Swift,剩下的漏寫是 F1、F2。

## 固定席逐條

`scripts/lumos` 這次只改兩個說明字串,沒動任何判斷。

| 節點 | 合約 | 是否違反 |
|---|---|---|
| guard-kill | 回傳碼優先序 | 否 |
| guard-kill | `--json` 的 stdout 恰一行 JSON | 否 |
| bound-tests-gate | 合約綁的測試逐支真跑、紅就擋 | 否 |
| lumos-cli-read | search 預設排除 superseded | 否 |
| lumos-cli-lifecycle | re-inject 保留標記外內容 | 否 |
| design-loop | 處置閘第五步 | 否 |
| pitfalls-code-loop、reversibility-governance-ledger、loop-convergence-recording | 只標 RISK,沒列合約行 | 相關行為沒改 |

只列名的節點沒有逐篇打開。測試總檔照指示沒有跑。

總結:最嚴重等級 major,blocking 1 條。
