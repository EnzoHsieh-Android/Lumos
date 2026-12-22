# r1 收貨紀錄

preflight-4: ran

## 前掃(派工前,sonnet 一位)

報 11 條:未定義詞 3、壞引用 0、自相矛盾 4、語意 4。編排者逐條開檔重現,全部 HIT。

| 類 | 修改前 | 修改後 |
|---|---|---|
| 語意 | 沒提既有兩支測試寫死「恰一份範本」 | 〈範圍〉2 寫明兩支測試哪幾項要改 |
| 語意 | 「初始化收尾不加新的一行:既有那行已經叫人跑健檢」 | 寫明只接了 SwiftLint 的專案初始化不會提,靠健檢 |
| 語意 | 「檢查本身的程式一行都不改」 | 改成判定不改;〈範圍〉1 加樣本排除兩處要補 .swift |
| 語意 | 沒寫自檢不守略過清單 | 〈範圍〉1 寫明不帶那個開關、由 S5 守 |
| 矛盾 | 空 catch 用看過的五個 App 當樣本外 | 收窄後另抓五個沒看過的 App 重量(25 處、1 處冤枉),三批分開寫 |
| 矛盾 | S7「已有 swift 鍵不印」沒說哪一支 | 限定逐檔宣告 |
| 矛盾 | 降級門檻跟 C# 不同 | 照 C# |
| 矛盾 | R13 引得不全 | 補上只 print 那一半與本規則不抓 |
| 未定義 | 覆核、兩支宣告檔、工作樹模式 | 〈白話〉補一段定義 |

## 席位收貨

四席報告機械收貨:格式不用改、引句全部錨定。正確性席引的 `configs/ast-grep/swift/` 是本計劃要新增的路徑,不算壞引用。整合席與邊界席沒在報告裡寫出快照路徑,只觀測;兩席引句都錨得到。

## 重現表

| id | 內容 | 重現 | 處置 |
|---|---|---|---|
| A1 | 略過清單守得比鄰居弱 | HIT:讀原型四條規則,三條漏一項 | 折 |
| A2 | 樣本排除掛哪個來源沒寫 | HIT:讀程式 | 折 |
| C1 | 有綁定的空 catch 不報 | HIT:自造片段實掃 0 筆,型別檢查通過 | 折 |
| C2 | 錯誤到不了的 catch 照報 | HIT:片段實掃;編譯器同時警告 catch 到不了 | 折 |
| C3 | 教的改法編不過 | HIT:swiftc 報 enclosing catch is not exhaustive | 折 |
| C4 | for try await 漏抓 | HIT:片段實掃 0 筆 | 折 |
| C5 | 略過清單只守一條規則 | HIT:同 A1 | 折 |
| C6 | ObservedObject 其他建立寫法不報 | HIT:讀規則,只認裸名字 | 折(寫明只認裸名字、列不做) |
| C7 | 只有 swiftlint 時規則包提醒不印 | HIT:讀判法 | 折 |
| C8 | ast-grep 命令沒定義、值不是清單 | HIT:讀判法 | 折 |
| C9 | 提醒理由不實 | HIT:讀程式常數 | 折 |
| I1 | 文件那一項沒有守衛 | HIT:讀自檢,不帶參數就不比 | 折 |
| I2 | 技能文件與提醒幾句失準 | HIT:讀技能文件 | 折 |
| I3 | 規則包沒接只看有沒有鍵 | HIT:同 C7 | 折 |
| I4 | 略過清單只驗三種檔名、SpeedTest 沒講 | HIT:同 A1 | 折 |
| I5 | kotlin 規則包筆記與註解要同步 | HIT:讀筆記與註解 | 折 |
| B1 | 有綁定的空 catch 不報 | HIT:同 C1 | 折 |
| B2 | Pods 與建置資料夾會被擋 | 採信:席位實跑;略過清單只有檔名,讀規則相符 | 折(先決條件與放行法,不加資料夾略過) |
| B3 | 指到舊的那一處 | HIT:臨時專案兩種順序實跑,新的在上方時指到舊的 | 折(改預期值、開問題單) |
| B4 | 略過清單守不住 | HIT:同 A1 | 折 |
| B5 | ObservedObject 其他寫法 | HIT:同 C6 | 折 |
| B6 | ast-grep 命令沒定義 | HIT:同 C8 | 折 |

## 先查世界

- PRIOR-ART: 空 catch 的綁定形與傳播 — Swift 官方書寫明沒有樣式的 catch 接住任何錯誤並綁成 error(https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/ErrorHandling.md );採用,判法改成認所有接住一切的形狀。typed throws 提案(https://github.com/apple/swift-evolution/blob/main/proposals/0413-typed-throws.md )沒查到 for try await 與閉包傳播的明文,改用編譯器型別檢查與「catch 到不了」警告當判準。
- PRIOR-ART: 第三方與建置資料夾 — 開源專案普遍在 SwiftLint 設定排除 Pods、.build、DerivedData(例:https://www.github.com/web3swift-team/web3swift/blob/develop/.swiftlint.yml );排除:照資料夾名略過,ast-grep 比的是絕對路徑,專案放在同名資料夾底下整條規則會失效。採用 .gitignore 先決條件加放行指令。
- PRIOR-ART: 同文字告警分不出哪一處是新的 — GitHub 的指紋用那一行的內容算(https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support ),同內容一樣分不出;本塊不改閘,開問題單。
- 略過清單、提醒判法、文件守衛三組是本專案自己的接線,沒有外部做法可查,比照 C# 那一包。

## 判法改寫後的重量

新判法凍住後:前三批 17 個 App 新舊各掃一次,空 catch 報的位置完全相同(76/23/25);停放的睡眠那條少 1 處,是略過清單統一後的測試檔。另抓第四批五個沒看過的 App,空 catch 24 處逐一看過全是真的吞掉,ObservedObject 2 處全對。舊表第一批寫 80,重跑兩次都是 76,已更正,差距原因沒查出來。
