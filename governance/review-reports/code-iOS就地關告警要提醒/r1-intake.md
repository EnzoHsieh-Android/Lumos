# r1 收貨紀錄

兩席:正確性-sonnet 1 條 major、3 條 minor;架構對齊-sonnet 2 條 minor。六條都重現得到,全折。

| id | 內容 | 重現 | 處置 |
|---|---|---|---|
| c1 | 冒號後面有空白的關閉指令照樣關掉告警,規則不報 | HIT:SwiftLint 0.65.1 真跑,一個空白、三個空白、tab 都關得掉;開源 App 舊碼裡真有一處(homeassistant 的 ImprovDiscoverView.swift) | 折:照 SwiftLint 原始碼的解析重寫註解那一半 |
| c2 | reason 用多行字串或以跳脫引號開頭,有理由卻被擋 | HIT:編譯器收、舊規則報 | 折:理由那段分多行與單行兩種字串認 |
| c3 | as 與 ignored 之間夾註解,關掉了但不報 | HIT:編譯器照樣不印告警 | 折:各段之間可夾空白與註解,而且從標記開頭往後認 |
| c4 | 區塊註解與三條斜線的註解關不掉告警,規則卻擋 | HIT:SwiftLint 真跑,告警還在 | 折:只認兩條斜線的行註解;計劃條款、預期值表、型錄、技能頁同步改 |
| a1 | 兩節搬到新頁後,程式訊息與型錄筆記沒點到新檔名 | HIT:grep 到程式訊息四處、筆記與手冊六處 | 折:全部補上 gates.md |
| a2 | 新頁超過一百行沒有目錄 | HIT:C# 同類附檔開頭都有「目錄:」 | 折:照同樣寫法補目錄 |

根因分組:c1、c4 是「哪些註解算關掉」憑印象寫;c2、c3 是「標記的語法」只認最常見一種寫法;a1、a2 是搬頁沒掃所有指過來的地方。
修法:先拿真工具當標準答案,28 種註解、16 種標記寫法各跑一次 SwiftLint 與編譯器,再逐一對照規則;實際關掉又沒寫理由的全報、沒關掉的全不報。規則改壞 41 種,39 種有測試翻紅,剩兩種結果相同(區塊註解已被「兩條斜線開頭」擋掉;放寬標記開頭那種會被理由那條排除)。20 個開源 App 重掃 978 處,比修前多 1 處,就是 c1 那種寫法。

## 先查世界

PRIOR-ART: c1、c4 讀 SwiftLint 0.65.1 原始碼:只收行註解,從第一個 swiftlint: 起、略過空白、取到第一個空格當動作,說明的分隔是「空格減號空格」。採用,規則照這個定義寫。https://github.com/realm/SwiftLint/blob/0.65.1/Source/SwiftLintCore/Visitors/CommandVisitor.swift https://github.com/realm/SwiftLint/blob/0.65.1/Source/SwiftLintCore/Models/Command.swift
PRIOR-ART: c2、c3 讀 Swift 提案 SE-0522 的語法:reason 收靜態字串、而且只能放最後。採用;原始字串編不過,不另外認。https://github.com/swiftlang/swift-evolution/blob/main/proposals/0522-source-warning-control.md
PRIOR-ART: a1、a2 是本 repo 自己的文件慣例,不上網查;對照 skills/csharp-idioms 的附檔。
