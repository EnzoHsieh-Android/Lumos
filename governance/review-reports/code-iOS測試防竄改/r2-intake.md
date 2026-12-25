# 代碼審 r2 收貨紀錄(複看輪)

## 派工

- 兩席:正確性(只看第一輪的修補,1593 行)、資安(整條分支的差異,5399 行)。引句全部錨得到。
- 修正關卡(第一輪的修補)全過。
- 資安席引的檔有 1 個對不上:它把帳本檔名縮寫了,不影響發現。

## 重現

「新測試對舊版」指新測試先寫好、跑在還沒修的程式上(14 條紅),修完全綠。

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| q1 | 正確性 F1 | 新測試對舊版:改成 await,旁邊有八種當場跑完的閉包 | 八種都誤列 | HIT |
| q2 | 正確性 F2 | 新測試對舊版:回呼裡再包 `forEach`、`runActivity` | 不列 | HIT |
| q3 | 正確性 F3 | `swiftc -typecheck`:`a<b==c`、`i<n == true` | 兩句都編譯不過:adjacent operators are in non-associative precedence group | MISS |
| z1 | 資安 F1 | 新測試對舊版:改自訂特徵的定義、同檔新增定義並掛上 | 都不列 | HIT |
| z2 | 資安 F2 | 新測試對舊版:兩種 UTF-16 的檔拿掉斷言;`swiftc -typecheck` 一支 UTF-16 檔 | 不列;編譯通過 | HIT |
| z3 | 資安 F3 | 新測試對舊版:計劃檔名稱帶隱形控制字元,跑 `--json` | 原樣印出 | HIT |

## 歸因

- q1:第一輪的修補造成(席位附同一對檔的兩版結果:修前不列、修後誤列)。
- q2、z1、z2、z3:原本就漏,不是修補造成。

## 根因分組與折法

- **靠列舉名字判閉包會不會當場跑完**(q1、q2):清單列不完,兩個方向都錯。換形狀:從舊版找「負責通知做完了的是哪個回呼」,新版斷言還在那個回呼裡才列。連帶改了一列舊預期:把 `load { … }` 換成名字完全不同的 `forEachAsync { … }` 時看不到,已寫進「抓不到的」。
- **停用條件寫在別的地方**(z1):定義也看。同族一起測:六種擴充寫法、八種型別寫法各配變數與函式、換行寫法、不相干的 `.disabled`。
- **文字進出**(z2、z3):帶位元組順序記號的 UTF-16 照它解;JSON 輸出改用專案既有的跳脫函式。
- 大輸入:新加的六種形狀量過,都是線性;自己先抓到一條樣式在長空白上是平方級,已改。

真實專案重量:四個專案 1400 個提交,各規則列出的筆數跟修前完全一樣;全檔掃描多認出 4 支自訂特徵的定義檔,其中一支帶停用條件。

## 先查世界

- 等待拿掉 `PRIOR-ART:` 官方文件的寫法就是在回呼裡呼叫 fulfill、測試端等它(https://developer.apple.com/documentation/xctest/asynchronous-tests-and-expectations ),所以「誰呼叫 fulfill」就是等待的對象。採用。Swift 這邊搜不到現成規則;Jest 的同類規則 valid-expect-in-promise 是正面認「會晚一點才跑」的地方(`.then`、`.catch`、`.finally`),不列舉當場跑完的函式(https://github.com/jest-community/eslint-plugin-jest/blob/main/docs/rules/valid-expect-in-promise.md )。
  - 方向:對 — 比兩版、正面認出「會晚一點才跑」的回呼,跟上面兩個來源同一個方向;要換的只是認法。
- 自訂特徵 `PRIOR-ART:` 官方特徵文件(https://developer.apple.com/documentation/testing/trait )沒有寫這種包法;真實專案有(WordPress iOS)。採用看定義。
