severity: minor

## F1 回退節的「只關 Swift」開關關不掉跑壞法那一側的改動

severity: minor

blocking: 否(生效日只管選擇點要不要求;照字面實作時行為符合設計,是回退說明寫得不全)

引句:「只想關掉 Swift:`LUMOS_CHOICE_SINCE_SWIFT=9999-12-31`。」

- **輸入**:已在用 `swift-xctest` 的專案升級後,把 Swift 生效日設到未來,再跑一般的 `guard kill` 或合約測試閘。
- **走到哪**:
  - `FAILED` 那一行、隔離工作樹裡加 `-derivedDataPath`、時限跟最久基準取大,三項都不看生效日。
  - 時限那一處是一般 `guard kill` 的路。file: `scripts/lumos:36774`
  - 隔離樹也是一般 `guard kill` 開的。file: `scripts/lumos:36663`
- **壞在哪**:
  - 半升級的人以為設了環境變數就回到舊行為,實際上自訂顯示名稱的測試已經從弱證據變成強證據。
  - 建置資料夾注入出問題時,只能自己在額外參數給 `-derivedDataPath`,或還原整個提交。
- **建議**:回退節寫明環境變數只關選擇點,列出不受它管的三項,並寫上建置資料夾的個別出口。

## F2 語言表沒定 Swift 的出口句,型錄表壞而擋推送時訊息可能沒出口

severity: minor

blocking: 否(環境變數本身仍有效,缺的是訊息與計劃的交代)

引句:「出口是補 `lands_in`、逐行放行,或把 Swift 生效日往後設。」

- **輸入**:工具鏈的 Swift 型錄或規則包壞了,iOS 專案推送被「表壞」擋下。
- **走到哪**:
  - 非 Kotlin 的列一律接上 `row["hint_exit"]`。file: `scripts/lumos:106690`
  - C# 那句寫死 `LUMOS_CHOICE_SINCE_CSHARP`,Kotlin 是空字串。file: `scripts/lumos:106486`
- **壞在哪**:計劃〈語言表那一列〉沒提這個欄位,S1 到 S13 也沒驗。
  - 照 Kotlin 填空字串:訊息以分號收尾,沒告訴使用者怎麼出去。
  - 照抄 C#:指到錯的環境變數。
- **順帶**:「缺紀錄」的出口句對非 Kotlin 列都會附上,括號裡的「套件還原不了、開跑前檢查過不了」是 C# 專屬說法。沒裝 Xcode 的後端同事看到的 Swift 版會讀不懂。file: `scripts/lumos:111807`
- **建議**:語言表那一節補上 Swift 的 `hint_exit`(指 `LUMOS_CHOICE_SINCE_SWIFT`),缺紀錄的括號改成依語言取,並在 S2 或 S4 加一條斷言。

## F3 大型 App 的編譯錯誤行可能被輸出截斷砍掉,認不出編不過

severity: minor

blocking: 否(只在輸出超過 256KB 且錯誤行落在中段時發生;我沒有跑 Xcode,未實測)

引句:「判法與轉接指令的 `_XCT_COMPILE_RE` 一致。XCTest 的斷言失敗沒有欄,不會誤中。」

- **輸入**:真 App 的壞法編不過,`xcodebuild` 輸出超過 256KB,錯誤行後面又接了超過 128KB 的建置紀錄。
- **走到哪**:
  - Swift 走的非 C# 那條路呼叫 `_kill_run` 時沒帶 `keep_re`。file: `scripts/lumos:36774`
  - `_kill_cap` 只留頭尾各半,中段丟掉。file: `scripts/lumos:35932`
  - 編不過是在截斷後的輸出上比對。file: `scripts/lumos:37014`
- **壞在哪**:不會記成「壞法編不過」,會落到殺掉但歸不了因的弱證據,交人處置的理由是錯的。語言表裡填 `keep_re` 也沒用,這條路不讀它。S9 用短輸出測,抓不到。
- **建議**:Swift 列在這個呼叫點帶 `keep_re`(只對 Swift,Kotlin 不動);S9 加一個超過上限、錯誤行在中段的案例。

## 查過、沒發現問題

- **舊版讀帳**:不認得的列號只排到統計最後。放行檔只按 `key` 字串解,舊版讀得下。
- **推送前與 CI**:選擇點那一道只在推送前掛鉤與 `code-loop pass` 跑,我沒看到消費專案的 CI 範本跑它。版本不一時是舊版不查,沒有看到兩端判定互打。
- **總開關**:`LUMOS_CHOICE_SINCE` 經 `_choice_lang_since` 一樣關得掉 Swift;自己的 `_SWIFT` 變數設了過去日期才會蓋過它,跟 C# 相同。
- **對 Kotlin、C# 判定**:時限限定在 `swift-xctest`,編不過樣式要 `.swift:行:欄`,多印的行只有轉接指令會印,沒看到既有判定會改變。混合批次被強制跑一份只影響速度。
- **沒裝 ast-grep 或型錄缺檔**:只提醒、放行。

最嚴重等級:minor;blocking 0 條。
