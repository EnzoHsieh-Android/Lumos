# r2 收貨紀錄

## 發現彙整與重現(2026-12-23)

| 編號 | 席 | 等級 | 內容 | 重現 | 去向 |
|---|---|---|---|---|---|
| c1 | 正確性 1 | minor | 像不像測試會跟著結帳資料夾名變 | HIT(讀程式):暫存工作樹的路徑結尾固定是 wt、單平台的根是呼叫端傳的原樣 | 折:只看相對平台根的路徑 |
| c2 | 正確性 2 | minor | 真測試被排除而別處有同名時安靜只跑別處那支 | HIT(讀程式):索引沒有那支檔,只剩一項 | 折:寫進相容並給例子;沒加提示,21 個專案沒有這種檔 |
| c3 | 正確性 3 | minor | 沒講縮排與檔頭標記 | HIT:縮排寫法在自造套件實跑通過 | 折:做法寫明、預期值表加列 |
| b1 | 邊界 1 | minor | 縮排、檔頭標記、同一行兩個 import 會漏 | HIT:同 c3 | 折:同 c3 |
| b2 | 邊界 2 | minor | 同 c1,另有相對路徑時名字是空字串 | HIT(讀程式) | 折:同 c1,預期值表加相對路徑一列 |
| i1 | 整合 1 | major | 被排除時說明指錯方向 | HIT(讀程式):說明只印 `func test*` 的寫法 | 折:寫法提示補檔案條件,自設寫法時也接上 |
| i2 | 整合 2 | major | 同 c1,席位判得更重 | HIT:同 c1 | 折:同 c1 |
| i3 | 整合 3 | minor | 說明文件清單漏兩處,整節還有兩條對 Swift 是假的 | HIT(讀文件) | 折:清單改成整節逐條、補兩處 |
| i4 | 整合 4 | minor | 只支援 iOS 的套件沒有能照抄的指令 | HIT:`swift test` 編譯失敗;先進套件資料夾再叫 xcodebuild 跑 1 支 | 折:寫進實測、清單與驗收 |
| i5 | 整合 5 | minor | 同 c3 | HIT:同 c3 | 折:同 c3 |
| i6 | 整合 6 | minor | 指令路徑的基準是平台根,不是專案根 | HIT(讀程式) | 折:改字並列進清單 |
| a1 | 架構 1 | major | 又寫了一套路徑判法 | HIT:用三套既有判法各重跑 21 個專案,C# 那支相符 | 折:沿用 C# 那支,寫明不用另兩支的理由 |
| a2 | 架構 2 | minor | 被排除的檔沒有找不到的提示 | HIT(讀程式) | 折:同 i1 |
| a3 | 架構 3 | minor | 要寫明容許縮排 | HIT:同 c3 | 折:同 c3 |

計劃原寫法與三套既有判法在 21 個專案的結果(有 import 且像、有 import 不像、沒 import 像、都沒有):計劃原寫法 11106/8/55/38;`_cs_choice_test_name` 11108/6/56/37;`_testmap_is_test` 10653/461/51/42;`_nodehome_in_stack_test_dir` 2623/8491/8/85。r1 量到的 11105/56 與邊界席的 11106/55 差一支,來自路徑字尾的比法,換成共用那支後以 11108/6/56/37 為準。

## 先查世界

PRIOR-ART:(c1 b2 i2 a1 組,認測試檔)蘋果的語言服務用語法樹看類別有沒有繼承,不看資料夾(https://github.com/swiftlang/sourcekit-lsp/blob/main/Sources/SwiftLanguageService/SyntacticSwiftXCTestScanner.swift );SwiftLint 的測試類規則要專案自己列出基底類別名(https://realm.github.io/SwiftLint/balanced_xctest_lifecycle.html )。都不採:前者要多一個語法工具,後者要使用者多填一份設定。採用專案既有的路徑判法。
方向:對 — 兩家都靠檔案內容或專案內的結構判,沒有人看結帳資料夾名;這輪改成只看平台根以內,跟他們同向。來源 https://github.com/swiftlang/sourcekit-lsp/blob/main/Sources/SwiftLanguageService/SyntacticSwiftXCTestScanner.swift ;https://realm.github.io/SwiftLint/balanced_xctest_lifecycle.html
PRIOR-ART:(i4 組)沒有專案檔的套件資料夾可以直接 `xcodebuild -scheme` 測試(https://www.jessesquires.com/blog/2021/11/03/swift-package-ios-tests/ );採用並實跑過。
PRIOR-ART:(c3 b1 i5 a3 組)專案既有的 Swift import 比對本來就允許行首空格與 tab,照用;沒有外部查詢。
PRIOR-ART:(i1 a2、i3 i6、c2 組)改說明文字,沿用既有提示管道,沒有外部查詢。
排除:只看 import(會漏 56 支);看平台根的名字(這輪打穿);按繼承判(只繼承自家基底類別的要跨檔追)。
