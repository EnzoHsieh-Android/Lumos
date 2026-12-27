# 代碼審 r1 收貨紀錄(2026-12-27)

四席:正確性、執行腳本、測試與計劃、架構對齊。報告從子代理逐字稿原文存檔,格式、引用路徑都過;引句除了 t1 那一句都對得上(那句引的是設計階段的真跑輸出檔,不在這次的差異裡,下面改用自己重現)。席位沒有動過 repo(提交紀錄與工作目錄都查過)。正確性席說固定席鏡頭計算逾時、沒有附上;其他席附的說沒有固定席筆記。

## 重現

| id | 席與編號 | 重現 | 看到什麼 | 處置 |
|---|---|---|---|---|
| b1 | 執行腳本 F1(major) | HIT | 假工具:`build/` 留著上次的 App,`build` 寫 `false | cat` 或把產物放到別處,終端印「通過」、回 0 | 折:建置前先刪掉舊套件夾 |
| b2 | 執行腳本 F2 | HIT | 問 Maestro 版本途中送 TERM,印堆疊、回 1 | 折:開跑前也接住,回 2 |
| b3 | 執行腳本 F3 | HIT | `MAESTRO=` 指到別的資料夾,截圖工具叫到 `PATH` 上的另一份 | 折:那一份的資料夾排到 `PATH` 最前面;檔名不叫 maestro 就擋 |
| b4 | 執行腳本 F4 | HIT | 流程開頭寫別的 `appId`,照樣通過 | 折:開跑前比對 |
| b5 | 執行腳本 F5 | HIT | 說明那句跟同一行前半矛盾 | 折:改寫 |
| b6 | 執行腳本 F6 | HIT | 手冊那一列兩欄、表頭四欄 | 折:補齊 |
| b7 | 執行腳本 F7 | HIT | 第一次接入沒說腳本與工具包從哪來 | 折:補 |
| c1 | 正確性 F1 | HIT | 被推送提交的設定檔不是 JSON,主線是 iOS,訊息仍寫 Android | 折:照主線的平台給字 |
| c2 | 正確性 F2 | HIT | 計劃已列為漏擋,說明頁沒寫 | 折:說明頁寫明 |
| t1 | 測試與計劃 F1(major) | HIT | 有截圖的專案在流程途中送 TERM,結果是「沒過」 | 折:iOS 沒跑到的截圖算沒判完 |
| t2 | 測試與計劃 F2(major) | HIT | 改成 `booted`,測試照綠 | 折:假工具改成每台各裝各的 |
| t3 | 測試與計劃 F3(major) | HIT | 挪到截圖前,測試照綠 | 折:補截圖階段換 App 的案例 |
| t4 | 測試與計劃 F4(major) | HIT | 只擋一個方向,測試照綠 | 折:補反方向 |
| t5 | 測試與計劃 F5(major) | HIT | 放寬成任一段,測試照綠 | 折:補反向案例 |
| t6 | 測試與計劃 F6 | HIT | 拿到鎖馬上放,測試照綠 | 折:假工具記下當時的鎖 |
| t7 | 測試與計劃 F7 | HIT | 掛鉤別行加 Android 字樣,測試照綠 | 折:整支掛鉤印的字都查 |
| t8 | 測試與計劃 F8 | HIT | Android 也帶子模組旗標,測試照綠 | 折:補兩個平台對照 |
| t9 | 測試與計劃 F9 | HIT | 數出來是 24 支 | 折:重簽時改正 |
| t10 | 測試與計劃 F10 | HIT | 職責句插在列舉中間 | 折:改寫 |
| a1 | 架構對齊 A1 | HIT | 同一條判式兩份 | 折:抽成一支,兩個平台共用 |
| a2 | 架構對齊 A2 | HIT | 同一句出路寫了兩份 | 折:收成常數 |
| a3 | 架構對齊 A3 | HIT | 產物資料夾拼了三次 | 折:收成一支 |
| a4 | 架構對齊 A4 | HIT | 計劃 S5 明寫只認結尾是 Tests | 折:註解寫明為什麼不用既有那支 |

修前的紅、修後的綠與逐道改壞的輸出在 `r1-repro.txt`。

## 根因分組與出處清單

1. **分不出驗的是不是這次建的、是不是這個 App**(b1、b3、b4、t2、t3)。出處:`install`、`accept`、`installed_sha`、`preflight`;說明頁〈設定〉、計劃〈做法〉執行腳本第 2、4、5、7 步、S8、S10、S22。
2. **沒跑完被講成別的結果**(b2、t1)。出處:`main` 的收尾、`_e2e_judge_visual`(整套與按功能兩條路共用);S11、S16。`_e2e_judge_ui` 本來就分開記。
3. **還沒認出平台就印字**(c1)。出處:`_e2e_gate_evaluate`(開頭、逾時、內部出錯)、`_e2e_gate_uses`。
4. **測試只走一個方向或假工具太寬**(t2 到 t8)。逐條補反向案例。
5. **同一條規則寫兩份**(a1 到 a3)。
6. **文件說法**(b5 到 b7、c2、t9、t10、a4)。

Android 那支有組 1 的 b1 與組 2 的 b2、t1 同樣的寫法。這張任務要求 Android 行為不變,所以不改,另立 [[Issues/Android端到端驗收建置沒成也可能拿舊APK驗過]]。

## 先查世界

- 組 1。PRIOR-ART:Bazel 執行每個動作之前,先清掉它可能產出的檔,免得撿到上次留下的(https://bazel.googlesource.com/bazel/+/a790c172fbc15bafc20417a6e6a235f4abd9fc9a)。採用。xcbeautify 與 xcpretty 都要人自己加 `set -o pipefail`(https://github.com/cpisciotta/xcbeautify);只靠這個不採:忘了加就漏,也管不到產物放到別處。GNU make 的 `.DELETE_ON_ERROR` 看回傳碼,回 0 時沒用,排除(https://gnu.org/s/make/manual/html_node/Special-Targets.html)。Maestro 的 `launchApp` 沒給 `appId` 時開流程開頭那個、也可以逐步另給(https://docs.maestro.dev/reference/commands-available/launchapp),所以只比開頭那個,用變數的不管。
- 組 2。PRIOR-ART:Playwright 把沒執行到的測試跟失敗分開記(https://currents.dev/posts/test-status-translation-guide,第三方整理);Mozmill 把「中途關掉就全算失敗」當缺陷修掉(https://bugzilla.mozilla.org/show_bug.cgi?id=604648)。採用。
- 組 3 到 6 是 repo 自己的字樣、測試與重複,照程式現況改,沒有另外上網查。

## 規則候選

機檢:test-gap 測試與計劃-sonnet#F2,測試與計劃-sonnet#F3,測試與計劃-sonnet#F4,測試與計劃-sonnet#F5

## 記帳說明

- 執行腳本席有兩筆:一筆是它自己的留痕,另一筆是全輪的彙整。原本打算拿測試與計劃席當彙整,但它有一句引的是設計階段的真跑輸出、不在這次的差異裡,工具不收;其他三席已經先記了。兩筆用的是同一份報告,算席數時只算一席。
- 修補後新開兩支測試(`t_ios_e2e_stale_app`、`t_ios_e2e_preflight_target`):原本塞在同一支裡,忙的時候單支跑到 130 秒,離 180 秒上限太近。
- 修補後在模擬器上重跑過,輸出在 `s16-真跑輸出.txt`。真跑另外看到一件席位沒報的事:真的 Xcode 建置失敗會留下半個套件夾,訊息原本只說讀不到識別碼;已補提示與測試。
