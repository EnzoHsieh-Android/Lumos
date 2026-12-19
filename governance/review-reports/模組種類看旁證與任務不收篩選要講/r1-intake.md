# r1 收貨紀錄(模組種類看旁證與任務不收篩選要講)

preflight-4: ran

## 首輪前掃(2026-12-19,一個 sonnet 代理,唯讀)

四項:①未定義的詞 ②壞引用 ③範圍自相矛盾 ④機械宣稱驗語意。壞引用 0;其餘修進計劃真檔(都不動核心裁定):

| 類 | 修改前 | 修改後 |
|---|---|---|
| ③ | 範圍 3 只寫「測試指令是 Gradle 指令時」接補充句,做法另排除 C# 平台 | 範圍 3 補上「不是 C# 平台」 |
| ④ 語意 | 名詞「建置檔字樣」寫「libs.plugins.android 開頭的別名、頂格的 android { 區塊」 | 照正則實際的意思寫:有 libs.plugins.android 這串字;一行以 android { 開頭、前面只能有空格或 tab |
| ④ 語意 | 〈不做〉寫「另外兩處用建置檔字樣的地方」 | 實際是三處,補上 Android 現成檢查提醒(_lint_android_ci_advisories)與不改的理由 |
| ④ 語意 | 語料那一段把要改的「判斷名」說成「表名」 | 改成判斷名,寫明表名不變、已知清單兩格的鍵一起改 |
| ① | 事後翻譯、選擇點、情境題人裁、結果列欄位、平台根、模組指令表與 module_dir、骨架的佔位字、變體、mg.plats、覆蓋、合批編譯、批與根因沒解釋 | 〈名詞〉與開頭白話補上 |
| 附註 | 開頭寫「根因三的後兩處」,讀起來像兩處都修 | 寫明前一處改成失敗時講明、後一處確認已有講不改 |

相符的宣稱(代理逐項開程式核對):擋 test 任務的判法與呼叫鏈、guard kill 不經過事前檢查、基準不綠只在兩處組結果列且都有 fail_excerpt、C# 跑法用分號多接原因、失敗摘錄會摘 What went wrong 段、合併不成立時的原因字串與 C# 補充句、_gradle_task_list 對非 Gradle 指令回空清單、裝置測試原始碼集名的正則與排序、不存在的資料夾讀到空清單、擋下訊息各行順序與「模組候選」原文、_kill_esc、三支既有測試名、已知答錯清單的格子、guard scaffold 找不到測試資料夾時擋下要 --out。

## 收貨(2026-12-19,四席同輪全部交回才寫進卷證)

- 四席:正確性-sonnet(6 條,最高 major)、整合-sonnet(7 條,最高 major)、邊界-sonnet(5 條,minor)、架構對齊-sonnet(2 條,minor);合計 20 條。
- 報告從逐字稿取最後一則回覆原樣存檔,只跑過格式正規化(等級搬成獨立行),沒改內容。
- 引句錨定:正確性、架構對齊兩席全數錨到凍結快照。邊界、整合兩席沒有寫成「引句:」格式行,機械抽不到引句;不改席報告,改由下面逐條機械重現決定採不採信。載體選正確性-sonnet。
- 引用的檔案與行號檢查、派工材料涵蓋檢查:四席都過。

## 逐條重現

指令都在工作樹根用 python3.14 載入 `scripts/lumos` 後直接叫函式,或用 grep 讀程式。

| id | 席位講的 | 怎麼重現 | 結果 |
|---|---|---|---|
| c1 | 選擇點先讀失敗摘錄,翻譯句只放說明欄看不到 | 讀 `_choice_kill_judge`:`fail_excerpt` 有值就不讀 `detail` | HIT |
| c2 | 擋下訊息固定一行字,看不出是哪種旁證 | 叫 `_gradle_blocked_tasks([":app:test"], 根)` 只回任務名清單,沒有依據;原因句是固定字串 | HIT |
| c3 | 終端色碼夾住第二行就對不上 | 色碼行跟乾淨字樣整行比對不相等,用 `_ANSI_RE` 剝掉後相等 | HIT |
| c4 | 任務不是 test 時回的句子還在講 test | 讀快照〈事後翻譯〉:句子不分任務名 | HIT |
| c5 | 頂層 test 印旁證會誤導;`-p <模組> test` 繞過 | 讀 `_gradle_blocked_tasks`:頂層 test 看平台根的建置檔,跟模組資料夾無關 | HIT |
| c6 | 句子太長,人裁那裡被截在 300 字 | 讀情境題人裁印說明欄的地方:截 300 字 | HIT |
| i1 | 同 c1;另指覆蓋那條路記「基準不綠」 | 前半同 c1;後半讀程式:那是覆蓋的可達原因欄,不是結果列,翻譯句不經過它 | HIT(前半);後半採信為待實跑確認,寫進 S10 選擇點那一列 |
| i2 | 同 c2 | 同 c2 | HIT |
| i3 | 同步清單漏了幾篇筆記與說明 | grep 快照〈同步清單〉對照 lands_in 三篇與語料計劃 | HIT |
| i4 | 語料計劃的回頭條件假設已知答錯清單會清空 | 讀語料計劃的 RETIRE-IF 與 REVISIT 兩行 | HIT |
| i5 | 依據來源有幾列的頁面不直接支持那個機制 | 逐列開頁面對照 | HIT |
| i6 | 任務名擷取的字元集、非 test 任務、300 字上限 | 同 c4、c6 | HIT |
| i7 | 「回報」沒說往哪裡回報;誤擋沒有出口 | 讀快照〈實務隱患〉 | HIT |
| b1 | 沒錨定的跨行正則對病態輸入是平方級 | 同一個正則對 64KB 重複字樣跑 0.66 秒(席位量 256KB 是 11 秒,符合平方成長) | HIT |
| b2 | 同 c3 | 同 c3 | HIT |
| b3 | 模組名含空白或中文時連給了模組資料夾也不擋 | 叫 `_gradle_blocked_tasks([":模組:test"], 根, module_dir=<有 Android 外掛的資料夾>)` 回空清單 | HIT |
| b4 | 同 c4 | 同 c4 | HIT |
| b5 | 手驗步驟照寫的做不出來 | 讀快照 S10:沒寫設定檔、合約筆記、指令 | HIT |
| a1 | 判裝置測試資料夾該用共用分類函式,不直接拿正則 | 讀 `_srcset_name_kind`:已有共用函式 | HIT |
| a2 | 翻譯函式的名字與位置分屬兩家 | 讀快照:名字帶 gradle、位置在殺傷力那一帶 | HIT |

20 條全部成立、全部折入計劃;沒有放行、沒有重現不到的。

## 先查世界

- PRIOR-ART:(c3、b2)Gradle 的主控台輸出模式:rich 模式會輸出 ANSI 色碼,auto 在沒接終端時才是純文字;專案可以在設定檔固定成 rich。採用:比對前先剝色碼。來源 https://docs.gradle.org/current/javadoc/org/gradle/api/logging/configuration/ConsoleOutput.html
- PRIOR-ART:(c1、c4、i6)Android 官方:帶變體的單元測試任務才收 --tests,頂層 test 是彙總任務。採用:翻譯句照官方講法點名帶變體的任務。來源 https://developer.android.com/studio/test/command-line
- PRIOR-ART:(c2、i2、b3)Android 專案結構:模組的 src/main 底下有 AndroidManifest.xml 與 res;裝置測試原始碼集叫 androidTest 或 androidTest 加變體名。採用:這三樣當旁證,訊息點名是哪一樣。來源 https://developer.android.com/studio/projects 與 https://developer.android.com/studio/test/advanced-test-setup
- PRIOR-ART:(c2 的另一條路)Gradle Tooling API 可以問出模組套了哪些外掛,但要真的跑一次 Gradle 設定階段。不採:事前檢查不跑 Gradle(慢、還要專案能設定成功)。來源 https://docs.gradle.org/current/userguide/tooling_api.html
- PRIOR-ART:(b1)Python 正則的回溯:沒錨定又帶懶惰量詞的跨行樣式在重複前綴上是平方級。採用:逐行切開整行比對,不用跨行正則。來源 https://docs.python.org/3/howto/regex.html
