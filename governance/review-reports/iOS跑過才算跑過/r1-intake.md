# r1 收貨紀錄

preflight-4: ran

## 首輪前掃(sonnet 代理,固定清單四項)

- ①未定義的詞:「純套件」沒有定義 → 已在〈範圍〉第 3 項補定義(存在類,直接修)。
- ②壞引用:無。
- ③範圍自相矛盾:綁定測試有多平台骨架那一格、條款沒寫 → S6 與〈範圍〉第 3 項補上;〈依據來源〉的「七種跑法」沒列是哪七種 → 補列。
- ④機械宣稱驗語意(語意類,修真檔並留痕):
  - 〈實務隱患〉原寫略過目錄清單的讀者是「找測試、掃程式碼」,實際共九個讀者 → 改成逐一列出,並寫明為什麼改共用清單。
  - 〈範圍〉第 3 項原落點寫測試 profile 那篇,初始化骨架實際由安裝與初始化那篇管 → 落點改掉、lands_in 加一項。
  - 其餘宣稱(Swift 樣式現在只認 XCTest、jest 與 vitest 共用一條樣式、初始化對 Swift 只給 xcodebuild、C# 改讀結果檔)查證屬實。
- 沒有動到核心裁定。

## 席報告收貨(四席,2026-12-18)

四席報告原樣存檔。三席第一次交回時沒有引句行,退回原席只補引句(內容、嚴重度、條數不變),重交後四席引句全數錨定;refcheck 四席合計 47 條檔案行號宣稱全部對得上。

| 編號 | 發現 | 嚴重度 | 哪幾席報的 | 編排者重現 | 去向 |
|---|---|---|---|---|---|
| a1 | 純套件預設換成不開模擬器的指令,iOS 專用套件會編譯失敗、被當成紅 | major | 正確性 F2、邊界 F1、整合 F1 | HIT:自造宣告只支援 iOS、import UIKit 的套件跑 swift test,輸出 `unable to resolve module dependency: 'UIKit'`、`error: Build failed` | 折:預設指令不換,改成只在說明裡多一句替代指令提示(S6、S7 改寫) |
| a2 | 篩選字串沒寫死,照文字描述寫會對不到 Swift Testing;測試沒驗 | major | 正確性 F1、邊界 F2、整合 F5 | HIT:編排者先前實測 `[./]name(\(\)\|$)` 對得到、`name\(\)$` 對不到 | 折:字面寫進〈範圍〉3 與預期值表,測試釘字面 |
| a3 | 被停用的測試也算跑過 | minor | 正確性 F3、邊界 F3 | 採信(兩席各自實跑、輸出一致) | 折:寫進〈實務隱患〉並附回頭條件 |
| a4 | 樣式有兩個讀者,逐行不去色的那個認不得帶色碼的總結行;新前綴放哪、有沒有上限沒寫 | minor | 正確性 F4、整合 F4、架構對齊 | HIT:讀程式確認截斷用的讀者逐行比、不去色 | 折:〈範圍〉1 寫明具名常數、前綴收色碼與符號並限個數;加 S8 與測試 |
| a5 | 修法提示的要求與常數名只存在於測試 | minor | 正確性 F5 | HIT:對照條款與測試 | 折:S2 與〈範圍〉補上 |
| a6 | 「九個讀者全部不再進」不精確,選擇點覆蓋掃描只在 src 以外略過 | minor | 邊界 F4 | HIT:讀程式確認 | 折:〈實務隱患〉改寫 |
| a7 | 總路線第 0 層的重驗補棧沒交代 | minor | 整合 F2 | HIT:對照總路線分層表 | 折:〈範圍〉加第 5 項寫驗證紀錄 |
| a8 | 落地後會過時的註解與筆記沒列 | minor | 整合 F3 | HIT:開那幾處確認 | 折:〈範圍〉加第 4 項 |
| a9 | 升級後綁到假測試名的合約會變懸空;回退句不精確 | minor | 整合 F6 | HIT:推理成立(略過後找不到那些名字) | 折:〈實務隱患〉與〈回退〉改寫 |

沒有放行、沒有重現不到的發現。

## 先查世界

PRIOR-ART:a1(iOS 專用套件怎麼跑測試)——查了 Swift 論壇多篇討論與一篇常被引用的部落格:swift test 只在主機(macOS)上建置與執行,套件宣告只支援 iOS 也一樣,用到 UIKit 就編不過;通行做法是在套件目錄直接用 xcodebuild 加模擬器目的地。採用:預設指令維持 xcodebuild 那一條。排除:用 swift build 加目標平台參數硬編 iOS(論壇明講不可靠)。來源:https://forums.swift.org/t/i-made-a-little-spm-package-that-uses-uikit-how-can-i-run-tests-from-command-line/50399 ;https://forums.swift.org/t/unable-to-run-unit-tests-with-swift-test-when-building-for-ios/64212 ;https://www.jessesquires.com/blog/2021/11/03/swift-package-ios-tests/
PRIOR-ART:a1 不加「看套件宣告的平台或 import 來判斷」這個機制——不加它的最小解(預設不換、只給提示)就夠:判斷用字面看平台宣告或 import,條件編譯與相依套件會讓它判錯,而判錯的代價是預設指令必死;提示判錯的代價只是使用者多讀一句。
PRIOR-ART:a2(篩選寫法)——沒有查到官方文件講 Swift Testing 的篩選比對對象長什麼樣(查了「swift test --filter Swift Testing regex」「swift-testing filter test ID」);以實測為準:編排者與兩席各自在 Swift 6.4.4 實跑,結果一致。
PRIOR-ART:a4(行首前綴)——沿用專案裡 jest 那條樣式的做法(行首錨、前綴限個數、色碼算進前綴),只是前綴的成員不同,不另查。
