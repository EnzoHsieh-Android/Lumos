# r1 收貨紀錄

preflight-4: ran

## 前掃(2026-12-23,派工前)

| 編號 | 修改前 | 修改後 | 核對 |
|---|---|---|---|
| p1 | `_gradle_has_build`、`_gradle_build_dirs_fs` 都多一個選填參數 | `_gradle_has_build` 不動;另一支沒給參數時照舊叫它 | HIT:既有測試三處把它換成只收一個參數的替身 |
| p2 | 其他呼叫端寫了「實機驗收」 | 只寫情境規則推模組候選 | HIT:實機驗收走提交樹版的另一支 |
| p3 | 篩選寫法跟初始化現在印的那條不同,沒說明 | 納入範圍 4,改常數 | HIT:實跑帶參數的測試,舊寫法 0 支、新寫法 1 支 |
| p4 | 「不能寫表」那句照舊 | 改字並列出三種格式,保留 Gradle 字樣 | HIT:讀程式與既有斷言 |
| p5 | 綁到下載資料夾的合約「變成找不到」 | 被判成不是真的測試 | HIT:讀程式 |
| p6 | 跑 0 支「不會假綠」沒分是哪一道 | 分開寫:合約測試閘與規格閘判證不出、殺傷力驗證不看 | HIT:讀程式 |
| p7 | 名詞節缺共用查法、平台格式等 | 補上 | HIT |

## 發現彙整與重現(2026-12-23)

| 編號 | 席 | 等級 | 內容 | 重現 | 去向 |
|---|---|---|---|---|---|
| c1 | 正確性 1 | major | 正式碼的 `func test…` 被當成測試,跟套件測試同名就判證不出 | HIT:21 個專案有 38 支這種檔 | 折:看 import 或路徑 |
| c2 | 正確性 2 | minor | 鍵指到被略過的資料夾,檢查放行、永遠對不到 | HIT(讀程式) | 折:不再按名字略過 |
| c3 | 正確性 3 | minor | 讀提交樹的存在性檢查不套略過 | HIT(讀程式) | 折:寫進相容 |
| c4 | 正確性 4 | minor | 說明文件的「其他兩處」找不到 | HIT:grep 只有一處 | 折:逐處列名 |
| c5 | 正確性 5 | minor | 巢狀括號等寫法認不到 | HIT:五種都回空;漏約 22% | 折:寫進〈不做〉並立 Issue |
| b1 | 邊界 1 | major | 按名字略過會丟掉專案自己的測試,同名時假綠 | HIT(讀程式) | 折:改看同層狀態檔,Carthage 拿掉 |
| b2 | 邊界 2 | minor | 下載資料夾換名字就略過不到 | HIT:兩種工具都能自取名字 | 折:同 b1 |
| b3 | 邊界 3 | minor | 同 c5 | HIT | 折:同 c5 |
| b4 | 邊界 4 | minor | 同 c3 | HIT | 折:同 c3 |
| i1 | 整合 1 | minor | 篩選字面照抄進設定檔會解析失敗 | HIT:JSON 解析丟錯 | 折:設定例寫兩個反斜線、核對時解析一次 |
| i2 | 整合 2 | minor | S8 的測試只比字面 | HIT(讀測試) | 折:新增正規式比對斷言 |
| i3 | 整合 3 | minor | 兩篇舊計劃與函式說明會過期 | HIT(讀筆記) | 折:列進 S6 與做法 |
| i4 | 整合 4 | minor | 照舊提示設好的專案沒有遷移說明 | HIT | 折:列進 S6 |
| i5 | 整合 5 | minor | 同 b2 | HIT | 折:同 b1 |
| a1 | 架構 1 | major | 看建置檔變成兩份寫法 | HIT(讀程式) | 折:抽底層函式 |
| a2 | 架構 2 | minor | `_gradle_*` 也服務 Swift | HIT | 折:留舊名、說明寫明 |
| a3 | 架構 3 | minor | 落點漏初始化那一篇 | HIT | 折:補 lands_in |

## 先查世界

PRIOR-ART:(c1 b1 b2 組)套件工具原始碼把 `checkouts` 與 `workspace-state.json` 寫死在同一個資料夾(https://github.com/swiftlang/swift-package-manager/blob/main/Sources/Workspace/Workspace%2BConfiguration.swift );採用,因為跟資料夾叫什麼無關。蘋果的語言服務用語法樹看外層類別有沒有繼承(https://github.com/swiftlang/sourcekit-lsp/blob/main/Sources/SwiftLanguageService/SyntacticSwiftXCTestScanner.swift );不採語法樹(要多一個工具),用 import 加路徑近似並以 21 個專案量過。
PRIOR-ART:(c5 組)同上那支掃描器走語法樹,不會有巢狀括號問題;留給下一塊,屆時用 Xcode 列出的清單核對。
排除:只看 import(會漏 56 支路徑像測試的檔);按資料夾名略過(b1 打穿)。
PRIOR-ART:(a1、i 組)沿用專案既有做法,沒有外部查詢。
