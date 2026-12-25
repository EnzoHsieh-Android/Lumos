# 代碼審 r1 收貨紀錄

## 派工

- 材料 3164 行,拆三包;標準級兩席(正確性、架構對齊),編排者另加一席邊界(這道會擋推送)。
- 圖譜固定席筆記:算一次要三分多鐘,超過掛鉤的等待上限,由編排者先算好交給各席。「外部碼表」那段沒算出來;「新增的殘留」由編排者看差異:沒有殘留索引檔、治理帳沒有殘留問答列,這次沒有新增殘留。
- 派工前編排者自己改壞約 60 處,存活的都補測試或刪掉多餘條件。

## 重現

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| c1 | 正確性 F1 | 複本上合約測試閘只傳建置資料夾、不傳連子孫收的參數,跑新測試 | 照綠 | HIT |
| c2 | 正確性 F2 | 真掃 `save(); done()` | 刪第一個留下 `; done()` | HIT |
| c3 | 正確性 F3 | 真的 repo 放 `Sources/ABTesting/Variant.swift` | 沒挑、沒提示 | HIT |
| b1 | 邊界 F1 | 樣本加鏈接在 `#if` 裡的呼叫,跑自檢 | 指令起頭的行都被挑 | HIT |
| b2 | 邊界 F2 | 同 c3;另在開源語料找到真的 `AB Testing` 資料夾 | 沒挑、沒提示 | HIT |
| b3 | 邊界 F3 | 真的 repo 放叫 `Package.swift` 的一般程式 | 沒挑、沒提示;檔數上限也不算它 | HIT |
| b4 | 邊界 F4 | 同 c2 | 同 c2 | HIT |
| b5 | 邊界 F5 | 真掃 `self.init(n: 1)` | 被挑成刪掉 | HIT |
| a1 | 架構對齊 F1 | 讀 `_kill_run` 說明 | 寫只有整專案檢查要 | HIT |
| a2 | 架構對齊 F2 | 讀 `_kill_lang_kw` 與 `_isolated_worktree` | 用路徑反推上層夾 | HIT |
| a3 | 架構對齊 F3 | 比對三處樣式 | 後半段寫了三次 | HIT |
| a4 | 架構對齊 F4 | 讀 `_run_bound_tests` | 另開一本字典 | HIT |
| a5 | 架構對齊 F5 | 讀 lumos-cli-lifecycle | 只列兩個語言 | HIT |
| a6 | 架構對齊 F6 | 讀 kotlin規則包 負責範圍 | 寫兩個語言共用 | HIT |

b3 後半(編譯錯誤落在叫 Package.swift 的檔會被當殺掉)只重現到樣式不認它,沒有整條實跑;改成認得,往不誤判殺掉的方向走。

## 根因分組與折法

- 只看名字就略過正式碼(c3、b2、b3):資料夾只有整段叫 Testing、或以 TestingSupport 等輔助字尾結尾才算測試;清單檔加看檔頭。同族看過:自動產生的檔會印「略過」一行,不是靜默。
- 刪掉一句必定編不過(c2、b4、b1、b5):分號一起刪(只有 Swift 開)、鏈接在 `#if` 裡的與 self.init 不收。
- 收子孫程序沒有測試守(c1):合約測試閘那條路加一支真的生子程序的測試。
- 寫法與說明(a1–a6):全部照改;登記表的值改成上層暫存夾,既有測試那條斷言跟著改。

## 先查世界

- 清單檔 `PRIOR-ART:` SwiftPM 規定清單檔開頭寫 `// swift-tools-version`,5.4 起前面可以有空白(https://developer.apple.com/documentation/packagedescription/package 、https://sources.debian.org/src/swiftlang/6.0.3-2/swiftpm/Documentation/ReleaseNotes/5.4.md )。採用。手上語料 204 支清單檔全都有這一行。
- 資料夾名 `PRIOR-ART:` Muter 用子字串比對排除 `/Tests/`、`Tests.swift`、`/Package.swift`(https://github.com/muter-mutation-testing/muter )。只看名字會漏正式碼,排除;改收窄字尾。
- `#if` 裡的鏈 `PRIOR-ART:` SE-0308(https://forums.swift.org/t/accepted-se-0308-postfix-if-config-expressions/47780 );swift-format 也踩過這種語法(https://github.com/swiftlang/swift-format/pull/554 )。採用「整串不收」,不自己把鏈接回去。
- 分號、self.init、測試缺口、說明不一致:語言基本規則與本專案寫法,不查。

## 修後自查

- 新判斷逐處改壞 29 處:殺掉 26。存活三處:整段 Testing 那一支跟共用詞表重複(刪掉)、分號後的空白(刪掉)、清單檔不看檔名(補案例)。
