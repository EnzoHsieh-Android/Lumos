severity: major

## F1 只接這支新指令時,健檢與 init 不再提醒 SwiftLint 沒接,也拿不到 SwiftLint 範本
severity: major
blocking: 是。照字面做,既有的「SwiftLint 沒接要講」會靜默失效,文件教的接法走不通。

引句:「宣告怎麼寫(只列這一條命令,SwiftLint 那條照舊指到健檢印的範本;並列時 SwiftLint 放前面)」

file: `scripts/lumos:44574`:`_swift_lint_wired` 的判法是 `"swift" in project or …`,只要整專案宣告有 `swift` 鍵就算接了 SwiftLint。

實測:建一個臨時 repo,有 `A.swift`,`.lumos/lint-project.json` 只寫 `{"swift":["{LUMOS} xcodebuild-sarif …"]}`。結果 `_swift_lint_unwired` 回 False,`_swift_pack_unwired` 回 True。

情境:使用者照新小節先存了只有 xcodebuild 那條的宣告,再依指示跑 `lumos doctor` 找 SwiftLint 範本。
- 健檢不印「SwiftLint 沒接」,也不印範本;`init` 收尾那行提醒同樣消失。
- `skills/swift-idioms/SKILL.md:223` 已寫明:宣告檔有 `swift` 鍵就不印範本。
- 同一份技能又不准另抄 SwiftLint 命令(`t_swift_rulepack_docs` 與 `t_swift_lint_template_valid` 守著),使用者沒有別的地方可拿。
- 結果是專案以為 SwiftLint 在推送前有擋,其實沒有,而且沒人提醒。

會跟著變錯的地方:
- `Systems/lint-declaration-health` 第 40、41 行:「缺的是沒人告訴使用者要接」那則 WHY,以及「SwiftLint 看整專案宣告」的判法。
- `_swift_lint_wired` 的說明文字。

範圍 3 說範本不變,〈不做〉說健檢不加新提醒,兩句都沒碰「有沒有接」的判法。要補的是:整專案宣告的判法改成看命令內容,至少 `xcodebuild-sarif` 不算 SwiftLint;再加一條條款與測試。

## F2 沒有 Xcode 的機器上,轉接指令的報告能不能被閘讀進去完全沒驗
severity: minor
blocking: 否。屬測試涵蓋缺口,有 Xcode 的機器跑 S7 仍抓得到。

引句:「真的跑 Xcode 的那支測試在沒有 Xcode 的機器上照實說沒驗到,其餘用假的執行檔餵實測抄來的輸出。」

只有 S7 讓這支指令的報告走完整道閘。S1 到 S6、S10 只看轉接指令自己的輸出。S9 測的是閘的涵蓋邏輯,不是這支指令。

具體風險:`scripts/lumos:57207` 遇到沒有 `tool.driver.name` 的 run 會整個略過,而規格沒有任何一句要求寫工具名。實作漏寫時,每次都是乾淨;S1 只檢查規則代號、級別、行號,線上 CI 照樣全綠。

C# 有 `t_cs_gate_dotnet_sarif_bridge` 用假 dotnet 走過整道閘。建議 S7 同樣加一支假 xcodebuild 版本,並在範圍 1 寫明工具名。

## F3 範圍裡有幾個行為沒有任何條款
severity: minor
blocking: 否。缺的是驗收精度。

引句:「兩個專案參數都不給時,照 xcodebuild 自己的規矩找目前資料夾裡的專案或套件;兩個都給就擋下。目的地不給時用 `generic/platform=iOS Simulator`(只編譯,不開模擬器)。」

以下行為做錯時,假執行檔的測試全都不會紅:
- 預設目的地沒帶。
- 沒關簽署。
- `--project`、`--workspace` 沒傳下去。
- `--` 後的額外參數沒接在最後。
- swift 棧別建議那句沒改。S8 只查技能文件與指令說明表,`scripts/lumos` 的 `_LINT_STACK_ADVICE["swift"]` 仍寫「接兩支」。

建議在 S1 加上核對假 xcodebuild 收到的參數清單。

## F4 範圍 2 與新指令會讓幾句圖譜敘述過時,規格沒列要改
severity: minor
blocking: 否。知識同步與措辭。

引句:「兩邊都沒交過涵蓋清單的命令,它的告警全部進比對,不受同副檔名別條命令的清單影響。」

- `Systems/pitfalls-lint-adapter` 第 37 行寫「改到的檔不在清單裡就算沒被檢查、不算乾淨;命令一份清單都沒交時不核對涵蓋(SwiftLint 的範本就是這種)」。改後同副檔名並列時,沒交清單那條在清單外的檔上照樣比、照樣擋,那支檔同時又列在沒檢查到。要改成逐命令的說法。
- 同篇第 7 行的負責範圍寫「四支 SARIF 轉接(含 dotnet-sarif)」,會變成五支。
- `ARCHITECTURE.md:131` 的圖列了各支轉接指令;`skills/lumos-project-notes/reference.md` 第 85 行的橋接表也一樣。範圍 4 只提到命令總數。

附加節點的判定:
- `pitfalls-lint-adapter` 沒有合約行,時限、差集、放行不受影響,只有上面兩句要改。
- `lint-declaration-health` 會被破壞,見 F1。

我在臨時副本模擬了範圍 2 的改法,`-k cs_gate_project` 159 條全過,C# 既有測試不會因此紅。

## F5 指令索引已經卡在字數上限,照範圍 4 往索引加一個名字就紅
severity: minor
blocking: 否。守衛測試會當場抓到。

引句:「swift 的棧別建議那句、project-notes 技能的安裝維運子檔與索引」

file: `scripts/test_lumos.py:11514` 要求 `len(idx) <= 4500`。`skills/lumos-project-notes/commands/INDEX.md` 現在正好 4500 字。

守衛只要求 `lumos xcodebuild-sarif` 出現在 `commands/` 任一檔。要列進索引就得先刪等量的字,規格沒提。

模擬新增子指令後實際會紅的測試:
- `t_command_index_complete`:缺 `xcodebuild-sarif`。
- `t_docs_command_count`:`ARCHITECTURE.md` 與 `reference.md` 仍寫 113,實數 114。這兩處範圍 4 有列。

## F6 文件要講的沒檢查到情形漏了沒進版控的建置設定
severity: minor
blocking: 否。文件完整度,閘本身仍會說沒檢查到。

引句:「把總時限調到多少、怎麼驗有接上、哪些情形閘會說沒檢查到。」

閘建的是取出來的提交樹。iOS 專案常把 `*.xcconfig`、`GoogleService-Info.plist`,或 XcodeGen、Tuist 產生的 `.xcodeproj` 排除在 git 外。

這種專案本機建得過,閘裡兩版都建失敗,相同的錯誤互相抵掉,每次推送只印沒檢查到。使用者從零照文件做會卡在這裡,卻找不到原因。

另外兩種每次都會列成沒檢查到的情形也該一併講:改 `Package.swift`(它不在原始檔清單裡);`build` 不編測試目標,改 `MyAppTests/` 底下的檔也一樣。S8 的三種情形只有建置失敗、逾時、沒編到,文件照做仍看不出是這些原因。

## 逐節結果
- 白話、需求原話、為什麼:已讀,無 finding。
- 實測、依據來源:已讀,無 finding。實機數字我沒有重跑。
- 範圍:見 F1、F3、F4、F5、F6。
- 驗收條款、預期值表:見 F2、F3。
- 不做:見 F1,其餘已讀,無 finding。
- 實務隱患、回退、審計修正紀錄:已讀,無 finding。

實驗用的臨時目錄已刪,repo 沒動;沒跑整套測試,沒開模擬器。

最嚴重等級:major;blocking 共 1 條(F1)。
