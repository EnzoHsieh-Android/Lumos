# 代碼審 r5 收貨紀錄(複看第四輪修補,最後一輪)

## 派工

- 三席:正確性(只看第四輪的修補與隨後的文件改動,714 行)、世界(同一份,上網對照官方文件)、資安(整條分支的差異,6035 行)。引句全部錨得到。
- 第四輪修補的修正關卡通過(2026-12-26);它提醒重跑的殺傷力配方也重跑過,有殺掉。
- 資安席說明測試檔、帳本、文件沒有逐行讀完,主程式的差異分段讀過。
- 三席共報 13 條,合併成 9 條。

## 重現

「新測試對舊版」指新測試先寫好、跑在還沒修的程式上(兩支都紅),修完全綠。

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| z1 | 正確性 F1、資安 F2、世界 F1 | 新測試對舊版:沒寫點的 `enabled { on }` 寫在 `(`、`[`、`,`、`case .ci:`、`default:`、閉包的 `in` 後面 | 認不到 | HIT |
| z2 | 世界 F4 | 新測試對舊版:`await t.value` 改成 `await t.result` | 列成等待拿掉 | HIT |
| z3 | 正確性 F4 | 看測試:`for await case`、`for try case` 與三元後接大括號沒有案例 | 拿掉那幾個分支照綠 | HIT |
| z4 | 正確性 F2、資安 F3、世界 F3 | 直接呼叫判讀函式:`case .run(mode: .ci)` 換成 `_` | 身分相同、不列 | HIT |
| z5 | 世界 F2 | 直接呼叫判讀函式:`default` 裡跳過,換前面的 `case` | 身分相同、不列 | HIT |
| z6 | 正確性 F3 | 直接呼叫判讀函式:`await waitUntil { done in … }` 整個拿掉 | 不列 | HIT |
| z7 | 資安 F1 | 直接呼叫判讀函式:原本直接 `try await`,整段包進 `Task` | 不列 | HIT |
| z8 | 世界 F5 | 直接呼叫判讀函式:`withKnownIssue` 的 `when:` 換成 `true` | 身分相同、不列 | HIT |
| z9 | 資安 F4 | 沒有另外重跑;席位附兩版輸出,計劃本來就寫只看字面的參數 | 不列 | 採信 |

## 歸因

- z1、z2:第四輪的修補造成(席位附同一輸入的兩版結果)。
- z3:第四輪新程式的測試缺口。
- z4 到 z9:兩版都不列,原本就有。

## 根因分組與折法

- **修補弄壞的**(z1、z2),修:
  - z1:直接寫在小括號或中括號裡的大括號只能是尾隨閉包,用一層括號堆疊認,不再靠前一個字;`case …:`、`default:` 的冒號、閉包的 `in` 也收。`if a, enabled { … }` 與 `for x in enabled { … }` 照舊不算。
  - z2:`.result` 跟 `.value` 同樣算等待。
- **測試缺口**(z3):補案例。
- **原本就有的漏看**(z4 到 z9):照使用者 2026-12-25 的裁定(選項原文:「那一輪若又找到原本就有的漏洞,就記成問題單、寫進『抓不到的』清單,不再加輪」)記成 `Issues/Swift測試包進Task後斷言沒人等看不到`,六種都寫進工具印的「抓不到的」與測試品質標準。z7 是重大,問題單裡附可能的修法與先量誤報的提醒,有回頭日期。
- 大輸入:新函式放大四倍,時間約四倍;耗時測試加兩種形狀。

## 先查世界

- z1 `PRIOR-ART:` 官方的停用條件有尾隨閉包的寫法,能出現在任何運算式的位置(https://developer.apple.com/documentation/testing/conditiontrait )。實測 2026-12-26 用 `swiftc -typecheck`:陣列裡的 `enabled { … }`,`enabled` 是布林值時編譯器照樣當成呼叫而報錯,所以在括號裡不會是布林值。採用。
  - 方向:對 — 停用條件官方都收在 `enabled`、`disabled` 兩個方法(https://developer.apple.com/documentation/testing/enablinganddisabling ),看定義裡有沒有呼叫它們不變;這次換掉的是「靠前一個字猜」,改成看括號結構。
- z2 `PRIOR-ART:` `Task.result` 是非同步屬性,讀它會等到任務完成(https://developer.apple.com/documentation/swift/task/result )。採用。
  - 方向:對 — 遷移指南同樣以「有沒有等」區分(https://raw.githubusercontent.com/swiftlang/swift-testing/main/Sources/Testing/Testing.docc/MigratingFromXCTest.md ),缺的是一個屬性名。
