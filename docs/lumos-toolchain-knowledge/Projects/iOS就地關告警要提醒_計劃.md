---
type: project
status: doing
created: 2026-12-23
updated: 2026-12-23
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/swift規則包
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/iOS規則包接回合結束檢查_計劃]]"
  - "[[Projects/iOS新增告警接SwiftLint_計劃]]"
  - "[[Projects/iOS編譯器告警進新增告警閘_計劃]]"
  - "[[Projects/行內忽略註解要留紀錄_計劃]]"
---
# iOS就地關告警要提醒_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 第 1 層的第四塊,也是最後一塊。在 Swift 程式裡加一行註解或一個標記,就能把某條告警關掉;關掉之後前三塊做的檢查全都看不到它。這一塊在 Swift 規則包加一條規則:這次新加的關告警,旁邊有寫理由就放行,沒寫理由就擋下、教人補一句。

## 需求原話

- 2026-12-22(編排者列出「第 1 層剩下的三塊:對話結束前自動檢查 Swift 寫法、把編譯器警告轉成檢查報告、有人就地關掉警告時提醒」並建議先做這三塊,使用者答):「照建議，再做多模組」
- 2026-12-23:「我要授權你做這些決定」

## 為什麼

- SwiftLint 與編譯器告警兩道檢查都靠報告;就地關掉的告警兩份報告都不列(〈實測〉),AI 為了過閘順手關掉一條,沒有任何人會知道。
- 原先打算只提醒,2026-12-23 量過之後改成「沒寫理由才擋」:只提醒要在閘的程式裡替檔案命令多接一條通道,而這兩個工具本來就有寫理由的正式位置,擋下之後補一句話就能過,理由也留在程式旁邊給下一個人看。

PRIOR-ART: 最小解在規則這一層:沿用已接好的 Swift 規則包多加一條規則,閘的程式不動。寫理由的位置用工具自己的:SwiftLint 文件教人用「空格減號空格」替關閉指令加說明,Swift 的 diagnose 標記有 reason 參數。「關告警要附理由」這種規則 ESLint 社群外掛的 require-description 已有。不另建各工具忽略寫法的對照表,沿用 [[Projects/行內忽略註解要留紀錄_計劃]] 的方向。

RETIRE-IF: SwiftLint 內建了「關閉指令要附理由」的規則,註解那一半刪掉改由 SwiftLint 管;或上線後三個月內,抽查放行與補上的理由有一半以上是沒有內容的空話,就收回這條規則。

## 實測(2026-12-23,SwiftLint 0.65.1、Swift 6.4.4、ast-grep 0.51.2)

- SwiftLint 的 SARIF 報告對用 `swiftlint:disable` 關掉的告警一條都不列,也沒有標「已抑制」。
- `// swiftlint:disable:next force_try - 理由` 照樣關得掉那條告警;`reason:` 參數寫在 diagnose 標記裡,編譯器收、照樣不印那條告警。標 `as: warning` 的照印。
- 哪些寫法真的關得掉,拿 28 種註解逐一跑 SwiftLint:只有 `//` 開頭的行註解有效(寫在行尾、前面先寫別的字都可以);`/* */`、`/** */`、`///` 都不認。`swiftlint:` 後面有空白照樣有效;變體後面接 tab、大小寫不同、沒寫規則名都無效。跟它的原始碼(只收行註解、從 `swiftlint:` 起取到第一個空格)一致。
- 拿 35 種 diagnose 標記逐一跑編譯器:各段之間夾註解照樣關得掉;理由寫成多行字串、以跳脫引號開頭都收;原始字串(井字號加引號)編不過;標記名前後有空白時照樣關得掉(Swift 6 模式才是編譯錯誤)。語法樹把註解、群組名、ignored、理由字串各拆成一個節點,所以規則看節點、不比整段文字:註解裡的逗號、引號或 reason 字樣都不影響。
- ast-grep 用註解節點抓得到單行與行尾註解,字串裡的同樣文字不抓;diagnose 標記是屬性節點,抓得到。
- 拿原型掃前兩塊用過的開源 App 複本:報 1,712 處,其中 731 處關當行、446 處關下一行、25 處關上一行、510 處關一段。寫了正式理由的 1 處。正式規則略過測試檔名之後是 978 處。上一行是註解的 136 處,抽看 14 處,2 處看得出是在講關告警的理由,其他是函式說明;所以上一行的註解不算理由。
- 關得最多的規則:file_name 300、line_length 224、file_length 182、type_body_length 169。都是排版與大小類;只擋新加的,舊的不動。

## 範圍

1. 規則包加一條接閘級規則 `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml`(新增),型錄代號 SGS-5,帶好例與壞例樣本。報兩種寫法:
   - `//` 開頭的註解(自成一行或在行尾)裡有 SwiftLint 會照做的 `swiftlint:disable`,冒號後面有空白也算,含 `:next`、`:this`、`:previous` 三種變體,而規則名後面沒有「空格減號空格」加上至少一個文字。規則名寫 all 的也一樣要理由。區塊註解與三條斜線的文件註解 SwiftLint 不認,不報。
   - 標記 diagnose 而且 `as:` 是 ignored,沒有 `reason:` 或 reason 是空字串。`as: warning` 與 `as: error` 不報。
   - 略過清單跟同一包其他規則相同(七種檔名)。
2. 文件:swift-idioms 的回合結束檢查那一節加這條怎麼改、已知抓不到的;型錄加一列;家筆記 [[Systems/swift規則包]] 加這條規則管什麼。既有測試裡寫死的規則數(接閘 2、共 4)跟著改成接閘 3、共 5。
3. swift-idioms 入口頁把〈回合結束檢查〉〈檢查閘接法〉兩節搬到同資料夾的另一頁 `skills/swift-idioms/gates.md`(新增),入口頁留一段指路;內容不改寫。讀這兩節的既有測試改讀新頁。
4. 總路線第 1 層標上這篇、把那條到期提醒關掉;第三塊計劃標成完成。

## 不做

- 設定檔層的關閉(`.swiftlint.yml` 的停用清單、編譯參數裡關掉整個專案的告警):不是就地關,改設定檔本來就會在差異裡單獨出現。
- 理由寫得好不好不判,只看有沒有寫。
- 其他語言的就地關告警:歸 [[Projects/行內忽略註解要留紀錄_計劃]]。

## 驗收條款

- [S1] 當 Swift 程式有一個關掉 SwiftLint 告警的註解,規則名後面沒有用「空格減號空格」接文字,系統應在接閘設定下報 sw-suppress-no-reason;自成一行與行尾的 `//` 註解、四種變體、冒號後面有空白的都算,接了理由的、寫在 SwiftLint 不認的區塊註解或三條斜線註解裡的、重新打開的(enable)、只出現在字串裡的不報 [scope:1] [test:t_swift_rulepack_suppress_comment]
- [S2] 當 Swift 宣告標了 diagnose 而且 as 是 ignored、沒有 reason 或 reason 是空字串(各段之間夾註解也算),系統應在接閘設定下報 sw-suppress-no-reason;有理由的(含多行字串)、as 是 warning 或 error 的不報 [scope:1] [test:t_swift_rulepack_suppress_diagnose]
- [S3] 當專案照健檢印的範本接了規則包,而且這一回合在已提交的 .swift 檔新加一個沒寫理由的關告警,系統應在工作樹模式擋下恰好一條;補上理由後放行;檔裡原本就有的舊關告警不算 [scope:1] [test:t_lint_new_worktree_swift_suppress]
- [S4] 當對 Swift 規則包帶齊參數跑共用自檢,系統應以 0 結束並印出 5 條規則(接閘 3、覆核 0、停放 2) [scope:1] [scope:2] [test:t_swift_rulepack_samples]
- [S5] 當讀 swift-idioms 的入口頁,系統應找得到指向檢查接法那一頁的連結,而且兩節的內容在新頁、入口頁不再重複 [scope:3] [test:t_swift_rulepack_docs]
- [S6] 當這一塊提交,總路線應標上這篇、第三塊計劃應是完成 [scope:4] [manual:讀總路線第 1 層那一段與第三塊計劃的狀態欄]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `// swiftlint:disable:next force_try` | 報 1 條 | 使用者 2026-12-22「照建議」(就地關掉警告時提醒) |
| S1 | `// swiftlint:disable:next force_try - 內建資源一定讀得到` | 不報 | SwiftLint 文件的說明寫法 |
| S1 | `// swiftlint:disable all` | 報 1 條 | 同第一列;關全部更該講理由 |
| S1 | `// swiftlint:disable:this force_try -` 後面沒有字 | 報 1 條 | 沒有理由 |
| S1 | `// swiftlint: disable:next force_try`(冒號後有空白) | 報 1 條 | SwiftLint 照樣關掉(〈實測〉) |
| S1 | `/* swiftlint:disable:next force_try */` 與 `/// swiftlint:disable:next force_try` | 不報 | SwiftLint 不認,告警還在(〈實測〉) |
| S1 | `// swiftlint:enable force_try` | 不報 | 打開不是關掉 |
| S2 | `@diagnose(DeprecatedDeclaration, as: ignored)` | 報 1 條 | 同第一列 |
| S2 | `@diagnose(DeprecatedDeclaration, as: ignored, reason: "舊系統要用")` | 不報 | Swift 提案的 reason 參數 |
| S2 | `as:` 與 `ignored` 之間夾一段註解、沒有理由 | 報 1 條 | 編譯器照樣關掉(〈實測〉) |
| S2 | reason 寫成多行字串、裡面有字 | 不報 | Swift 提案:reason 收靜態字串 |
| S2 | `@diagnose(DeprecatedDeclaration, as: error)` | 不報 | 升級不是關掉 |
| S3 | 檔裡已有一個舊的、這回合又加一個沒理由的 | 擋恰好 1 條 | 新增告警閘只擋新增 |
| S4 | 帶齊參數跑共用自檢 | 離開碼 0;接閘 3、覆核 0、停放 2 | 上一塊的規則數 4 加這一條 |
| S5 | 讀入口頁與新頁 | 入口頁有連到新頁;兩節標題只在新頁 | 範圍 3 |
| S6 | 讀總路線與第三塊計劃 | 第 1 層標上這篇;第三塊狀態是完成 | 範圍 4 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| SwiftLint 關閉指令的理由寫法 | 官方規則頁:要說明一條關閉指令就用「空格減號空格」 | https://realm.github.io/SwiftLint/superfluous_disable_command.html |
| 哪些註解寫法算關掉 | SwiftLint 0.65.1 原始碼:只收行註解,從 `swiftlint:` 起解析 | https://github.com/realm/SwiftLint/blob/0.65.1/Source/SwiftLintCore/Visitors/CommandVisitor.swift ;https://github.com/realm/SwiftLint/blob/0.65.1/Source/SwiftLintCore/Models/Command.swift |
| 標記那一半看語法樹節點、不用整段文字比對 | ast-grep 官方:用 has 限定子節點;Semgrep:文字比對分不出註解與程式 | https://ast-grep.github.io/guide/rule-config/relational-rule.html ;https://semgrep.dev/blog/2020/semgrep-stop-grepping-code |
| Swift 就地控制告警 | 已通過的 Swift 提案 SE-0522 | https://github.com/swiftlang/swift-evolution/blob/main/proposals/0522-source-warning-control.md |
| 規則放在規則包、不自建對照表 | 既有決策 | [[Projects/行內忽略註解要留紀錄_計劃]] |
| 有寫說明就放行、不判寫得好不好 | 同一包的空 catch 規則已這樣做 | [[Systems/swift規則包]] |

## 實務隱患

- 冤枉人:團隊慣例常關排版類規則而不寫理由。只擋新加的、補一句話就過;樣本外沒有「冤枉」可判,因為沒寫理由本身就是要報的東西。
- 搬動舊的關告警到別的檔會算新增:照新增告警閘既有的比對規則,補一句理由即可。
- SwiftLint 改版後認的寫法變了:規則會跟著失準;對照的兩份原始碼連結釘在 0.65.1,升版時重跑〈實測〉那組寫法。
- 已排除:金流:只有規則檔、文件與測試,不碰錢。
- 已排除:對外送出:掃描在本機跑,不連網路。
- 已排除:不可逆:不刪、不改使用者的任何檔。
- 已排除:守衛面:閘怎麼判、怎麼擋的程式一行不改;規則寫錯最多是多擋(可逐條放行)或跟現在一樣抓不到,拿掉那支規則檔就回到現況。

## 回退

拿掉那支規則檔與樣本、型錄那一列,其他規則不受影響;文件搬頁可以單獨保留。
