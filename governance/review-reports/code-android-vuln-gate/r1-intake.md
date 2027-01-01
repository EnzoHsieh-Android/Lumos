# r1 收貨紀錄(2026-12-31,七席)

被審版本 b5f22af41。七席報告從逐字稿原樣存檔;引句都錨在整份快照上,引的檔案都存在。
邊界席與整合席各有幾句引的是別包的內容(派工詞准許它們去看),所以那兩筆帳的快照與行數填整份,不是那一包。
編號:正確性 F1–F4 記 c1–c4,邊界 F1–F4 記 b1–b4,整合 F1–F5 記 i1–i5,資源 F1–F3 記 r1–r3,通才 F1–F4 記 g1–g4,架構對齊 F1–F5 記 a1–a5,資安 F1–F2 記 s1–s2。

## 重現表

重現方法「新測試跑舊版」:把補好的測試檔放到 b5f22af41 的複本跑,斷言紅的那一條寫在表裡;同一支在修補後的版本是綠的。

| 編號 | 原報 | 重現 | 怎麼試的 | 去向 |
|---|---|---|---|---|
| c1 | major | HIT | 新測試跑舊版:t_vuln_offline_per_source「漏洞資料庫連不上:.NET 的洞照擋」rc=3 | 折 |
| c2 | minor | HIT | 新測試跑舊版:t_vuln_probe_what_counts_as_reachable「加密那一層談不攏」回連不上 | 折 |
| c3 | minor | HIT | 新測試跑舊版:t_push_says_hints_not_none「1 筆提示」紅 | 折 |
| c4 | minor | HIT | 新測試跑舊版:t_vuln_empty_lock_is_not_a_pass rc=0、記成通過 | 折 |
| b1 | major | HIT | 在修補後的複本把「查不成就對半分開」改成不分開,新測試 t_vuln_gradle_one_bad_file 會紅;舊測試沒有這種案例 | 折 |
| b2 | minor | HIT | 同 c4 | 折 |
| b3 | minor | HIT | 真 Gradle:只套 java-library 的最小專案跑 verifyDependencyLocks,回「Task 'verifyDependencyLocks' not found in root project」;改完同一個專案離開碼 0 | 折 |
| b4 | minor | HIT | 新測試跑舊版:t_newproj_ci_android_vuln 用官方掃描動作那一格 | 折 |
| i1 | major | HIT | 新測試跑舊版:自己的雲端檔只點名兩步;範本裡沒有「核對鎖定檔」那一步 | 折 |
| i2 | minor | HIT | 同 b3 | 折 |
| i3 | minor | HIT | 開檔看:README 與手冊〈安裝維運〉那兩句只寫 C# | 折 |
| i4 | minor | HIT | 開檔看:統計行的口徑含那八條 | 折 |
| i5 | minor | HIT | 開檔看:英文版沒寫要先裝 | 折 |
| r1 | major | HIT | 同 c1 | 折 |
| r2 | major | HIT | 同 c2;雲端也縮短那一半:新測試跑舊版「雲端:不試連線、不縮短」紅 | 折 |
| r3 | minor | HIT | 讀碼確認一份一次;新測試數一百份的詢問次數 | 折 |
| g1 | major | HIT | 同 i1 | 折 |
| g2 | minor | HIT | 新測試跑舊版:t_newproj_kotlin_locking「閘沒開就不能說雲端會紅」 | 折 |
| g3 | minor | HIT | 同 b3 | 折 |
| g4 | minor | HIT | 開檔看:訊息寫的是專案裡沒有的路徑 | 折 |
| a1 | major | HIT | 讀碼確認兩套解析;t_dc_github_repo_from_url 八種網址 | 折 |
| a2 | minor | HIT | 讀碼確認;改用既有的共用讀取函式,自己那份執行緒拿掉 | 折 |
| a3 | minor | HIT | 讀碼確認 | 折 |
| a4 | minor | HIT | 讀碼確認 | 折 |
| a5 | minor | HIT | 讀碼確認 | 放行 |
| s1 | major | HIT | 新測試跑舊版:t_vuln_folder_name_cannot_speak 三條紅(推送兩處、初始化一處) | 折 |
| s2 | minor | HIT | 同 c2 | 折 |

放行理由:
- a5:既有的做法是超過一行上限就從尾端丟;這裡要數每條規則提示過幾筆,一筆都不能丟,所以分成幾筆寫。3000 是留給其他欄位的餘裕,單筆超長有測試(t_lint_new_hint_counts)。只有這一處需要「分筆」,先不做成共用。

沒有全照席位說法做的:
- r2 提的「代理或替代來源只寫在 NuGet 自己的設定檔」:照舊會縮短等待。查漏洞固定問官方來源,那台連不上時本來就查不出來;雲端不縮短。限制寫進計劃與家節點。
- b3 情形一(還沒接上那一行就紅):照舊。計劃本來就定成漏接要紅;改的是初始化印的話,講清楚哪兩步會紅,而且建置與測試不再被它拖累(分成兩步)。
- g4:計劃原本要訊息直接印那一段;專案裡沒有範本檔、主程式也不該再抄一份,改成附範本的網址。計劃那句跟著改。

另外自己發現的:「少一個條件就照跑」那支測試在機器忙的時候超過單支 180 秒上限,拆成兩支(內容沒少)。

## 依根因分組

| 組 | 根因 | 發現 |
|---|---|---|
| G1 | 試連線的結果被用過頭:一個來源代表全部、Python 連不上代表工具也連不上、雲端也縮短 | c1 r1 c2 r2 s2 |
| G2 | 「看不到」被當成「沒有」或「通過」 | c4 b2 c3 |
| G3 | 整批查不成的退路沒有測試守、而且沒有上限 | b1 r3 |
| G4 | 雲端少了核對鎖定檔那一步沒人講,只有函式庫的專案又叫不到 | i1 g1 b3 i2 g3 b4 g2 g4 |
| G5 | 專案裡的名字原樣印出來 | s1 |
| G6 | 專案已經有的函式又寫了一份 | a1 a2 a3 a4 |
| G7 | 說明沒跟上 | i3 i4 i5 |

## 先查世界

- PRIOR-ART(G1):查「斷網偵測、憑證錯誤、NuGet 還原」。微軟文件把代理、憑證不受信任、連不到主機列成不同的原因,而且各工具的代理與憑證設定不一定相同,所以拿一支程式的憑證錯誤當斷網沒有根據。採用:有任何回應都算連得上;來源分開記。https://learn.microsoft.com/en-us/nuget/consume-packages/package-restore
- PRIOR-ART(G3):找出一批裡壞的那一個,照 git bisect 的對半分;多了次數上限,因為每問一次都要重讀資料庫。https://git-scm.com/docs/git-bisect
- PRIOR-ART(G4):Gradle 官方文件只有「解析到才核對」與自己寫工作逐一解析的做法,沒有現成的只核對不重寫的工作;照既有的自訂工作改成每個模組都登記。https://docs.gradle.org/current/userguide/dependency_locking.html
- PRIOR-ART(G5):gitoxide 同類公告(路徑裡的換行與控制碼原樣印到終端)。採用:出口統一過既有的 `_out_clean`,不逐處補。https://rustsec.org/advisories/RUSTSEC-2024-0364
- G2、G6、G7 是對齊專案自己的做法與說明,沒有外部可查的。

機檢:control-char 資安-sonnet#F1
機檢:dup-impl 架構對齊-sonnet#F1,架構對齊-sonnet#F2,架構對齊-sonnet#F3,架構對齊-sonnet#F4
機檢:test-gap 邊界-sonnet#F1

## 待驗行為(給下一輪核對)

修補前 b5f22af41,修補後 519806b99。每組列原問題與要維持的既有行為,都是可單獨跑的測試。

| 組 | 原問題 | 要維持的 |
|---|---|---|
| G1 | t_vuln_offline_per_source、t_vuln_gave_up_is_per_source、t_vuln_probe_what_counts_as_reachable | t_vuln_offline_does_not_wait(連不上時照樣只等 20 秒、剛抓過的照擋) |
| G2 | t_vuln_empty_lock_is_not_a_pass、t_push_says_hints_not_none | t_vuln_gradle_unknown_is_said |
| G3 | t_vuln_gradle_one_bad_file | t_vuln_gradle_blocks_and_waives、t_vuln_gradle_never_sends_list |
| G4 | t_newproj_ci_android_vuln、t_newproj_kotlin_locking | t_newproj_ci_has_vuln_and_probe |
| G5 | t_vuln_folder_name_cannot_speak | t_vuln_gradle_and_dotnet |
| G6 | t_dc_github_repo_from_url | t_dc_skip_says_merge_protection、t_dc_docs_only_skips |

修後改壞 20 處,每處都有測試會紅(第一次有 3 處沒紅,補了 t_vuln_gave_up_is_per_source 與空鎖定檔的對照)。鎖定設定改完後,樣本 App 與一般 JVM 程式各重跑七種情形,結果相同。
