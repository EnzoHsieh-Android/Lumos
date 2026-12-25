# 代碼審 r3 收貨紀錄(複看第二輪修補)

## 派工

- 兩席:正確性(只看第二輪的修補,667 行)、資安(整條分支的差異,5701 行)。引句全部錨得到。
- 兩席各引到一個不存在的檔(殘留索引),是它們在說「那支檔不存在」,不影響發現。
- 第二輪修補的修正關卡這時沒過:一支綁定的合約測試逾時(當時機器負載約 298)。補跑結果寫在下一輪的收貨紀錄。

## 重現

「新測試對舊版」指新測試先寫好、跑在還沒修的程式上(8 條紅),修完全綠。

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| u1 | 正確性 F1 | 新測試對舊版:`sut.sync`、`map`、`compactMap`、`filter`、`allSatisfy`、`sync(id:)` 的回呼裡通知,拿掉等待 | 六種都不列 | HIT |
| u2 | 正確性 F2 | 新測試對舊版:先存成變數、區域函式、方法參照、`.done{ }.ensure{ }`、`handleEvents`、`onFinish =` 六種,回呼外另有斷言再各一遍 | 都不列 | HIT |
| u3 | 正確性 F3 | 新測試對舊版:`@Test(ConditionTrait.disabled("x"))`、換條件 | 各列兩筆 | HIT |
| v1 | 資安 F1 | `swiftc -typecheck` 省略點的寫法;新測試對舊版 | 編譯通過;不列 | HIT |
| v2 | 資安 F2 | 新測試對舊版:大括號放下一行、三元分行 | 不列 | HIT |

資安席順帶提的 `some ConditionTrait` 用編譯器跑過確實編不過,測試裡那一格換成編得過的寫法。

## 歸因

- u1、u2、u3:第二輪的修補造成(席位附同一對檔的兩版結果)。
- v1、v2:第二輪新加的功能本來就沒涵蓋,不是把原本好的改壞。

## 根因分組與折法

- **等待被拿掉的判法**(u1、u2):連三輪都有 major,每次都是「先收再用名字扣掉」。這次把扣掉那一步拿掉,改成沿著通知的位置往外看每一層:
  - 一定當場跑完的、把等待也包在裡面的外層包裝不算回呼,其餘每層都收。
  - `map`、`sync` 這種有歧義的名字,只在整路沒有別的名字時才算,收最外面那個。
  - 通知寫在別處時,改看等待之前的斷言在哪個閉包;等待之後的閉包本來就沒有人等,一定是當場跑完的。
  - 自己先攻時另外抓到兩個洞一起補:兩層回呼只收內層會漏;整路都是歧義名字時收最內層會漏。
- **自訂特徵的定義**(u3、v1、v2):範圍改成照續行規則往下接;定義範圍裡點可以省;寫在測試屬性裡的跳過。同族一起測:宣告行、布林值 `if enabled {`、選用型別的問號、`where` 換行、條件只是換行。
- 大輸入:新加四種形狀(收完一層才有斷言、通知外面包很多層、定義後面很多空行、定義跨很多行),都是線性。

真實專案重量:四批專案 1400 多個提交與全檔掃描,各規則列出的筆數跟修前完全一樣。

## 先查世界

- 等待拿掉 `PRIOR-ART:` Jest 的 valid-expect-in-promise 正面認「會晚一點才跑」的地方(`.then`、`.catch`、`.finally`),不列舉當場跑完的函式(https://github.com/jest-community/eslint-plugin-jest/blob/main/docs/rules/valid-expect-in-promise.md );no-done-callback 只看有沒有接通知的參數(https://github.com/jest-community/eslint-plugin-jest/blob/v28.5.0/docs/rules/no-done-callback.md )。Swift 沒查到現成規則。採用「從通知往外找」。
  - 排除:照閉包有沒有標 `@escaping` 判。Swift 論壇說明它不保證什麼時候跑(https://forums.swift.org/t/does-future-init-guarantee-its-trailing-closure-is-called-before-return/36088 ),而且要有型別資訊,這支工具只看文字。
  - 方向:對 — 比兩版、從通知認回呼,跟上面兩個規則同一個方向;要換的是「用名字扣掉」這一步,這次整步拿掉,名字只剩分辨用途。
- 自訂特徵 `PRIOR-ART:` 官方特徵文件列出 `enabled(if:)`、`disabled(_:)` 是靜態方法(https://developer.apple.com/documentation/testing/conditiontrait ),同型別裡呼叫可以省略點;實際用編譯器確認。採用。
  - 方向:對 — 官方文件(https://developer.apple.com/documentation/testing/enablinganddisabling )把停用條件都收在這兩個方法,看定義裡有沒有呼叫它們就夠,不必認自訂的名字。
