severity: minor

## F1 既有三處測試斷言語言表沒有 Swift,照計劃做完會紅,計劃沒寫要改
severity: minor
blocking: 否。這是交接缺漏,跑子集就會看到,不會做出錯的行為。
引句:「語言表加 Swift 一列:列出選擇點、跑壞法、推送前判定、放行、存活判讀材料、人裁補條款都認得」

- 照計劃加一列後,以下三處會紅:
  - file: `scripts/test_lumos.py:162842`(在 `t_swift_rulepack_ignores_filename_only` 裡):斷言任何語言都不認 `.swift`。
  - file: `scripts/test_lumos.py:189511`(`t_cs_choice_lang_table`):斷言語言表恰好是 `["kotlin", "csharp"]`。
  - file: `scripts/test_lumos.py:190462`:拿掉 C# 那列再復原後,斷言仍是兩列。
- 第一處那支測試綁著 [[Projects/iOS規則包接回合結束檢查_計劃]] 的 S5。那份計劃的〈範圍〉寫過刻意不把 Swift 加進選擇點語言表,理由是會讓 Swift 被當成有選擇點支援。新計劃等於翻掉這個決定,但沒有交代。
- 建議在計劃寫明:
  - 三處斷言怎麼改。改測試總檔要重新簽章。
  - 在 [[Systems/swift規則包]] 記下翻案。
  - 該節點的負責範圍目前只寫 Swift 告警規則包,要加上選擇點型錄與 `configs/ast-grep/swift-choice/`。

## F2 編不過樣式沒寫接在哪,語言表裡那個欄位對 Swift 不會被讀
severity: minor
blocking: 否。S9 若端到端測會抓到;只寫清楚接點即可。
引句:「XCTest 的斷言失敗沒有欄,不會誤中。」

- 語言表每列都有 `compile_err_re` 與 `keep_re`。接手的人最自然的做法是在 Swift 那列填這兩格。
- 但 `compile_err_re` 只有 C# 跑法(讀結果檔那條)與合批編譯會讀。計劃明寫 Swift 不走 C# 跑法、也不做合批編譯。
- 原本那條路判編不過,用的是另一個寫死的 `_KILL_COMPILE_RE`:file: `scripts/lumos:35768`、`scripts/lumos:37014`。
- 只填語言表的話,編不過的壞法會被記成弱證據的殺掉,跟 S9 相反。
- 同一條路呼叫 `_kill_run` 沒帶 `keep_re`,輸出超過 256KB 就丟中段(file: `scripts/lumos:35897`)。xcodebuild 輸出很長,錯誤行有沒有落在中段我沒有實測。
- 建議計劃寫明:
  - Swift 樣式併進 `_KILL_COMPILE_RE`。
  - 跑 Swift 壞法時帶上保留錯誤行的 `keep_re`。
  - S9 的測試加一個超過上限、錯誤行在中段的輸入。

## F3 加一列之後,寫死 Kotlin 與 C# 的話術與說明會對 Swift 講錯
severity: minor
blocking: 否。屬文件與訊息精度。
引句:「當照說明文件設定一個 Swift 專案時,說明 應 寫明怎麼打開、生效日、哪些檔不挑、編不過怎麼處置、用轉接指令跑」

- 程式訊息:
  - file: `scripts/lumos:111861`:缺紀錄的附加出口句套在每個非 Kotlin 的列上。Swift 使用者會看到「套件還原不了、開跑前檢查過不了」這類 C# 的話,而 Swift 沒有開跑前檢查。
  - file: `scripts/lumos:111402`、`scripts/lumos:111404`:父條款說明只講 Kotlin 與 C#,沒講 Swift 走哪一種(照程式是照計劃範圍)。
  - `choice-kill` 的指令說明只講 Android 與 C# 兩種平台,沒講 Swift 強制跑一份與時限放寬。
- 說明文件,S12 的清單沒點到或容易漏:
  - file: `skills/lumos-code-loop/tiers.md:11`:觸發條件寫改到 `.kt`、`.cs` 正式碼才做。照這句做的代理在 Swift 專案不會跑選擇點,推送時才被擋。
  - file: `skills/lumos-code-loop/choice-points.md:5`
  - file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:23`
  - file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:101`
  - file: `README.md:216`,以及 `README.en.md` 的對應段。
- 建議把上面這些列進範圍第 6 項。附加出口句改成依語言表的欄位決定。

## F4 swift-idioms 入口頁只剩約 58 個 token 額度,照 S12 加說明就超標
severity: minor
blocking: 否。健檢只提醒。
引句:「逐篇打開 README、swift-idioms、代碼審手冊與指令手冊核對」

- `skills/swift-idioms/SKILL.md` 照 `_skill_token_estimate` 的係數算約 5942。
- 它的上限是 6000(file: `scripts/lumos` 的 `_SKILL_TOKEN_LIMITS`)。
- 把打開方式、生效日、不挑清單、編不過處置寫進入口頁,健檢會報超標。
- 建議計劃指定寫進附檔(例如比照 C# 另開 `choice-points.md`),入口頁只放一行指路。

其他核對過、沒發現問題:
- Swift 那列 `run_env` 為空,開跑前檢查與 C# 跑法不會誤開。
- 規則包樣本排除已含 `.swift`。
- 告警型錄自檢只讀自己那一節,同檔加選擇點表不會撞。
- 治理統計的列號排序對 `SW-` 可用。
- init 的預告會自動涵蓋 Swift。

最嚴重等級為 minor,blocking 0 條。
