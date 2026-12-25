# 代碼審 r4 收貨紀錄(複看第三輪修補)

## 派工

- 三席:正確性(只看第三輪的修補,482 行)、世界(同一份,上網對照官方文件與同類工具)、資安(整條分支的差異,5815 行)。引句全部錨得到。
- 第二輪與第三輪修補的修正關卡都補跑過,全部通過。
- 資安席說明三支 Swift 測試檔與一部分筆記、帳本只看截斷預覽加關鍵字掃描,沒有逐行讀完;主程式的差異整段讀完。

## 重現

「新測試對舊版」指新測試先寫好、跑在還沒修的程式上(8 條紅),修完全綠。

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| w1 | 正確性 F1 | 新測試對舊版:`if !enabled {`、`&&`、`,`、`\|\|`、`switch`、`==`、`guard` 後面的布林值 | 多列一筆停用條件 | HIT |
| x1 | 資安 F1 | 直接呼叫判讀函式:有條件、無條件、`guard` 三種跳過 | 三種身分都一樣,所以改了不列 | HIT |
| y1 | 世界 F1 | 直接呼叫判讀函式:接續、號誌、一般等待各拿掉一次 | 前兩種不列、第三種列 | HIT |
| y2 | 世界 F2 | 新測試對舊版:條件閉包寫在括號裡,換條件 | 身分相同、不列 | HIT |

正確性席另外提到的「外層有明確名字、內層是同名的 `sync`」少見寫法不修,寫法跟計劃一致。

## 歸因

- w1:第三輪的修補造成(席位附同一對檔的兩版結果)。
- x1、y1、y2:一開始就漏,不是修補造成。

## 人裁

2026-12-25 使用者在選項題選「修好再加開一輪」。選項寫明:那一輪若又找到原本就有的漏洞,記成問題單、寫進「抓不到的」清單,不再加輪。

## 根因分組與折法

- **跳過與提早離開只看呼叫本身,不看外面包的條件**(x1):身分帶上由外到內的每一層條件。同族一起改:六種跳過、提早 `return`、`else` 前面那幾段、`switch` 所在的 `case`、函式裡的 `#if`;整支檔外面的 `#if` 不算,另一條規則在看。
- **等待只認 XCTest 自己的寫法**(y1):接續那四個函式跟 `confirmation` 同一套;號誌、群組的 `.wait()` 算舊版的等待。只靠 `sleep`、`RunLoop` 等的不算,寫進「抓不到的」。
- **停用條件的邊角**(w1、y2):省略點又接大括號的,只在一句或一個值的開頭才算;括號裡的條件閉包也收。
- 大輸入:新加四種形狀(外面包很多層條件、很長的 else if 鏈、很長的條件裡很多跳過、`switch` 很多 `case`),都是線性。

真實專案重量:四批專案 1400 多個提交,各規則列出的筆數跟修前完全一樣;跳過那條印出來的理由多了外面的條件。

## 先查世界

- 跳過外面的條件 `PRIOR-ART:` Jest 的 no-conditional-in-test 直接不准測試裡有條件(https://raw.githubusercontent.com/jest-community/eslint-plugin-jest/HEAD/docs/rules/no-conditional-in-test.md );ESLint 的 no-constant-condition 抓恆成立的條件(https://eslint.org/docs/rules/no-constant-condition )。沒查到「比兩版的跳過條件」的現成工具(查過 disabled tests、conditional skip、XCTSkip lint)。不採前者:真實專案很多跳過本來就要看系統版本。採用的是自己既有的做法:`XCTSkipIf` 與提早離開本來就把條件算進身分,這次讓其他跳過一致。
- 等待 `PRIOR-ART:` Swift Testing 的遷移指南教用 `withCheckedContinuation` 包回呼式的函式(https://raw.githubusercontent.com/swiftlang/swift-testing/main/Sources/Testing/Testing.docc/MigratingFromXCTest.md );實務文章在回呼裡寫斷言再接續(https://useyourloaf.com/blog/swift-testing-completion-handlers/ )。採用。
  - 方向:對 — 「從通知或等待往外找回呼」不變,漏的是等待的種類,上面兩個來源列的就是官方與實務的寫法。
- 停用條件 `PRIOR-ART:` 官方原始碼的簽章,條件閉包是沒有標籤的最後一個參數(https://raw.githubusercontent.com/swiftlang/swift-testing/main/Sources/Testing/Traits/ConditionTrait.swift )。採用。
  - 方向:對 — 官方把停用條件都收在 `enabled`、`disabled` 兩個方法(https://developer.apple.com/documentation/testing/enablinganddisabling ),認這兩個就夠。
