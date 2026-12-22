# 代碼審 r1 收貨紀錄

## 派工前編排者自己變異

對這次新寫的規則與判斷逐條改壞 30 處、各跑相關測試:首跑 25 處翻紅、1 處改壞套不上、4 處存活。存活的三處補案例後翻紅(巢狀型別裡的 try、`catch var e`、同一條命令裡規則包與 swiftlint 都跑),套不上的那處改寫後翻紅。剩一處(範本路徑改成別的環境變數)存活是因為改壞用的複本不在家目錄底下、走不到那一行。

文件照做一遍:在全新小專案照初始化提醒、健檢範本、三步接法做,收工前那道擋下新加的空 catch,約 2 秒。

機械已查:新增告警檢查 rc0、狀態 clean;檢核題沒有觸發。

## 重現

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| a1 | 架構對齊 F1 | 讀 `t_swift_rulepack_ignores_filename_only` 與共用自檢的 `alert_load_rules` | 測試逐行找 `ignores:` 再 json.loads;C# 對應測試用共用讀取函式 | HIT |
| a2 | 架構對齊 F2 | 比對 `_swpack_hits`/`cli` 與 `_cspack_lines`/`_cspack_cli` | 同一段邏輯各一份,只差路徑與前綴 | HIT |
| c1 | 正確性 F1 | 接閘設定掃三段引數或字串含 sleep 的 do/catch | `[]`(三段都漏) | HIT |
| c2 | 正確性 F2 | 接閘設定掃 `catch /* ignore */ {}` | `[]` | HIT |
| c3 | 正確性 F3 | `_stack_changed_ok("Tests/AppTests/Helpers.swift")` | False(閘整支略過);`MyAppTests/Helpers.swift` 是 True | HIT |

## 根因分組與折法

- 用文字判斷呼叫(c1):改成看語法樹上被呼叫者的名字;同族的停放規則 sw-sleep-swallows-cancel 看過,見下。
- 說明寫在哪裡算數(c2):理由寫在大括號外也是理由,維持不報,寫進型錄、規則檔、計劃,並用測試釘住現況。
- 文件沒講閘自己的規矩(c3):健檢第三步與技能文件都補「Tests 資料夾底下整支略過」,健檢那句有斷言。技能文件舊句講 `MyAppTests/Helpers.swift` 會被檢查,核過是對的,留著。
- 測試自造第二份(a1、a2):改用共用讀取函式;C# 兩支輔助加參數給 Swift 用,Swift 那份刪掉。

## 先查世界

- c1 `PRIOR-ART:` ESLint 的選擇器用 `CallExpression[callee.name=…]` 比對被呼叫者,`new-cap` 也是讀 callee 節點(https://eslint.org/docs/v9.x/extend/selectors );ast-grep 用 has/inside 在語法樹上表達同一件事(https://ast-grep.github.io/guide/rule-config/relational-rule.html )。採用:字串與引數不會變成被呼叫者,整類消失。排除:把正則收成不准跨括號與引號——還是字面判斷,`Task<Never, Never>.sleep` 這類要另外開洞。
- c2 `PRIOR-ART:` Checkstyle 預設「區塊裡有任何註解就接受」(https://checkstyle.sourceforge.io/checks/blocks/emptycatchblock.html ),沒講大括號外的註解。大括號外的算不算是編排者推定。
- c3、a1、a2:文件漏一句與測試重複,不查。

## 修後自查

- 新判法三層(裸名字、帶點的、await 直包)與括號前半段那條逐條改壞都翻紅;多寫的「另一種剖法」改壞仍綠、走不到,已刪掉。
- 17 個開源 App 約 5.2 萬支 .swift、所有略過清單拿掉後新舊兩版各掃一次:都是 220 處、位置完全相同;兩版合計約 22 秒。
