# 設計審 r1 收貨紀錄

preflight-4: ran

前掃 1 席(sonnet),8 條,全部改進計劃。編排者讀 `_lint_project_cov_union`、`_lint_project_collect`、`_lint_project_budget_ok` 核實第 1、2 條。

| 項 | 修改前 | 修改後 |
|---|---|---|
| 1 語意 | 閘不改;兩條命令並列 | 沒交涵蓋清單的命令不受別人的清單影響(範圍 2、S9、S11) |
| 2 語意 | 逾時一律放行 | 開跑後逾時放行、時間不足沒開跑會擋;SwiftLint 排前面 |
| 3 語意 | 沒講建置資料夾路徑 | 落在裡面的錯誤改成沒有位置、訊息換固定字樣(S10) |
| 4 語意 | 太久改放線上檢查 | 宣告檔只有一支,改成不要接 |
| 5 矛盾 | 「範本」指哪份不清楚 | 文件只列這一條命令,放在該節最後 |
| 6 矛盾 | 照字面去重 | 先解成真實路徑再去重 |
| 7 語意 | 離開碼「照 C# 慣例」 | 逐種情形自己寫清楚 |
| 8 語意 | 只同步兩處 | 列出新增子指令要改的地方 |

## 逐條處置(4 席 21 條,合併成 19 條,全部折入)

重現:編排者自造兩模組套件(路徑含空白與單引號),Xcode 27.3,`xcodebuild build` 成功一次、放型別錯誤一次。

| id | 出處 | 現象 | 重現 | 折法 |
|---|---|---|---|---|
| c1 | 正確性 F1、邊界 F2 | 失敗的建置清單照列沒編到的檔 | HIT:離開碼 65,B 的告警不見、B.SwiftFileList 照列 | 離開碼不是 0 就寫空清單(S3、S7) |
| c2 | 正確性 F2、邊界 F1 | 清單的空白與引號有反斜線 | HIT:清單寫 `My\ App`、`it\'s` | 用 shlex 解(S3) |
| c3 | 正確性 F3 | 改動前逾時後 SwiftLint 沒時間跑而擋 | HIT:讀 `_lint_project_budget_ok` 與 `_lint_project_side`,兩版共用截止時間 | 閘行為不改(沒跑就擋是既有取捨),文件與隱患講明 |
| c4 | 正確性 F4 | 沒改到的檔上的告警不比 | HIT:讀 `_lint_project_keep` | 寫進不做與文件 |
| b3 | 邊界 F3 | 預覽區塊告警位置在暫存區 | HIT:位置是 swift-generated-sources | 用 swift-demangle 對回(S13) |
| b4 | 邊界 F4 | C 系檔不在清單 | 採信席位實測 | 寫進不做 |
| b5 | 邊界 F5 | 重複參數每次失敗又抵掉 | 採信席位實測 | 開跑前擋(S5) |
| b6 | 邊界 F6 | 關掉告警仍算檢查過 | 採信席位實測 | 寫進文件 |
| b7 | 邊界 F7 | 編譯子程序不同組 | 採信席位實測 | 寫進隱患、改依據那列 |
| i1 | 整合 F1 | 只接這支時不提醒 SwiftLint | HIT:讀 `_swift_lint_wired`,有 swift 鍵就算接 | 改判法(S14) |
| i2 | 整合 F2 | 沒 Xcode 的機器沒驗到整道閘 | HIT:讀條款 | 加假 xcodebuild 走整道閘的測試(S7) |
| i3 | 整合 F3 | 參數沒條款 | HIT:讀條款 | 加 S12;棧別建議句歸 S8 |
| i4 | 整合 F4 | 兩句圖譜敘述會過時 | HIT:讀筆記 | 列進範圍 4 |
| i5 | 整合 F5 | 索引已到上限 | HIT:4500 字 | 不加進索引 |
| i6 | 整合 F6 | 沒檢查到的情形漏列 | HIT:讀範圍 3 | 列齊 |
| a1 | 架構 F1 | 組報告該共用、工具名要固定 | HIT:讀 `_dotnet_build_sarif_doc` | 照做 |
| a2 | 架構 F2 | 沒清舊檔、沒講寫一半 | HIT:讀 `_dotnet_sarif_prepare` | 照做 |
| a3 | 架構 F3 | 去路徑字首該共用 | HIT:讀 `_lint_tree_prefixes` | 照做(S10) |
| a4 | 架構 F4 | 同步清單漏兩處 | HIT:grep | 照做 |

## 先查世界

- c2 PRIOR-ART:官方建置工具原始碼逐條路徑加跳脫後才寫進清單檔(https://github.com/swiftlang/swift-build/blob/main/Sources/SWBCore/SpecImplementations/Tools/SwiftCompiler.swift),讀回反應檔的那支照命令列規則拆(https://github.com/swiftlang/swift-build/blob/main/Sources/SWBUtil/ResponseFiles.swift)。採用:Python 標準函式庫 `shlex`,不自寫解法。
- c1 PRIOR-ART:查了「failed build、executionSuccessful、not analyzed、coverage」,找到的只講報告裡執行成功的旗標(https://jetbrains.com/help/qodana/2021.3/qodana-sarif-output.html),沒有講失敗時哪些檔算檢查過。照本專案 C# 轉接的規矩:證明不了編過就不算。
- b3 PRIOR-ART:查了 `@__swiftmacro` 與 demangle;編譯器自己的測試確認診斷會指到展開檔(https://sources.debian.org/src/swiftlang/6.0.3-2/swift/test/Macros/macros_diagnostics.swift),沒有文件講怎麼對回去。採用 Xcode 自帶的還原工具,實測印得出模組、檔名、行。
- i1 與其餘:本專案自己的判法、文件與測試範圍,沒有外部對應;沒查。

## 折入後的差異核對(1 席 sonnet,5 條,記帳前全部改完)

| 項 | 問題 | 改法 |
|---|---|---|
| 1 major | 清單檔名用目標名、還原出來的是模組名,`my-lib` 對不到(該席實測) | 先跨全部清單找同名檔,多支才用正規化後的模組名分 |
| 2 minor | 還原前要去掉檔名前綴 | 〈實測〉寫清楚 |
| 3 minor | 隱患還寫「逾時不擋」 | 限定成只接這一條時 |
| 4 minor | 棧別建議句沒進 S8 | 補進 S8 |
| 5 minor | 等級要逐條帶 | 寫清楚 |
