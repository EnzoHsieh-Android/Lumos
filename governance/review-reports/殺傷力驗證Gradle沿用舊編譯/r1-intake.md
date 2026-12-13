preflight-4: ran

# r1 收貨紀錄

## 前掃(派審前,sonnet 一席,固定四項清單)

未定義的詞、壞引用、範圍矛盾三類命中直接修計劃真檔,不算 findings:補〈名詞〉節(壞法、逐支流程與合併快篩、弱證據與跑不出結果、旁路欄、Gradle 任務狀態與變體);新函式與測試名照計劃新增(實作前本來就不存在);白話段與第一層「一律關掉」補上 `--watch-fs` 例外;Java、其他副檔名、非 Gradle 指令補進條款與預期值表。

語意類命中(讀程式驗證計劃斷言,沒有動到核心裁定;逐條改前→改後):

1. 弱證據的計算位置
   - 改前:「收尾重算 `weak` 時算進去……choice-kill 已有的判法……不用改」
   - 程式:弱證據理由在 `cmd_guard_kill` 收尾蓋章與 `_KillHooks.flush` 各寫一份;choice-kill 吃的是 flush 交給 `on_row` 的那份,只改收尾蓋章對選擇點無效。
   - 改後:抽 `_kill_weak_whys(mk, node_dirty, res)` 兩處共用;S5 要求 `result_out` 與 `on_row` 兩邊都含新理由。
2. 「推不出來當根專案」
   - 改前:「用 `_gradle_module_candidate(根, target)` 推出模組路徑(推不出來當根專案,任務前綴是 `:`)」
   - 程式:`_gradle_module_candidate` 在根專案與「資料夾名字不合規」兩種情況都回 None。
   - 改後:回 None 時往上找有沒有 `build.gradle*`,有 → 判不了回 False;沒有 → 根專案。S4 加「模組資料夾名字不合規」。
3. `-p` 與多段指令
   - 改前:「由 `_gradle_task_list(cmd)` 第一個 Gradle 段的 `-p` 值(有的話)定出 Gradle 根」
   - 程式:回 `[(專案目錄, [任務…]), …]`,`-p` 可能是相對路徑;既有呼叫端用 `_under_root` 逐段處理;非 Gradle 指令回空清單。
   - 改後:逐段、`_under_root(run_dir, -p 值)`、空清單回 False;預期值表加 `-p sub` 一列。
4. 合併快篩插入點
   - 改前:「`_kill_merge_screen` 合併那次全綠、準備交存活之前……回 `"single"`」
   - 程式:`_choice_merge_classify` 之後依序記 `mg.kinds`、斷路器計數、才分 pass 與否;在交存活前才插,帳上會記 pass、斷路器照 pass 清零。用哪條指令判讀也沒寫。
   - 改後:classify 回 pass 之後、記 `mg.kinds` 之前判,為真改成 `unclean`、原因「編譯已是最新」,走既有沒跑乾淨的路;用合併指令判讀。S6 要求帳上記沒跑乾淨。
5. 殺掉那條路
   - 改前:「不改判 killed 的路……沒重編卻紅……既有的歸因與弱證據已處理」
   - 程式:沒有任何機制處理「沒重編卻紅」,綁定測試剛好紅就判強殺掉。
   - 改後:一條規則不分判定——判讀為真就記 `_build_stale`、帶弱證據;S5 加紅的那一列。
6. `extra_env` 的語意
   - 計劃原句「以它為底再接」與程式(`run_env.update(extra_env)`,同名覆蓋)一致;改後措辭寫明「取代環境原值後照同樣規則接上」,S2 同步。

## 席報告收貨

四席(正確性、邊界、整合、架構對齊,皆 sonnet)從逐字稿存檔;quote-check 全數錨定、refcheck 全 ok;seat-check 只觀測(三席沒提到快照檔名,不擋)。正確性席有一段原本沒有 severity,請該席重交後重存;架構對齊席跑過 report-normalize --write,只搬格式。

編號:c=正確性 F1–F6,b=邊界 Finding 1–5,i=整合 Finding 1–6,a=架構對齊「不對齊」1–7(依報告出現順序)。

## 先查世界

- PRIOR-ART:查 Gradle 官方檔案監看文件(https://docs.gradle.org/current/userguide/file_system_watching.html):`org.gradle.vfs.watch=false` 與 `--no-watch-fs` 都能關;關掉後每次建置結束丟檔案狀態。採用屬性寫法放進 `GRADLE_OPTS`,不改指令字串。
- PRIOR-ART:查屬性優先順序(https://docs.gradle.org/current/userguide/build_environment.html),另有第三方文章說使用者家目錄的 `gradle.properties` 會壓過 `GRADLE_OPTS` 的系統屬性;本機 Gradle 8.13 實測三種位置(專案設定寫 true、家目錄設定寫 true、指令帶 `--watch-fs`),只有指令旗標壓得過環境變數。以實測為準,指令硬開改記錯誤。
- PRIOR-ART:突變測試工具 PIT(https://pitest.org/faq/)在記憶體裡換位元組碼、不靠建置工具增量判斷;同樣「讀建置工具的 UP-TO-DATE 判沒重編」的做法沒找到先例,而三席實際舉出它在同一壞法第二支測試時合法出現。排除:第二層整層拿掉。
- 方向:不適用(第一輪,不是連兩輪同一組)。

## 處置(全部折入,無放行、無重現不到)

| id | 一句 | 去向 |
|---|---|---|
| c1 b1 i1 | 同一壞法第二支測試或合併交回重跑時 UP-TO-DATE 合法,第二層會把真結果降級 | 折:第二層整層拿掉 |
| b2 c4 | 多變體、多 flavor 時任一行比對會誤判 | 折:同上 |
| c2 i6 a1 | 合併快篩改判沒跑乾淨時斷路器計數與原因字串沒定義 | 折:同上,合併快篩不改 |
| c3 b3 | Android 的 JavaWithJavac、KMP 任務名對不上 | 折:同上 |
| b4 a4 | 輸出被截斷時任務行可能被砍 | 折:同上 |
| c5 a5 | weak 布林會成第三份邏輯 | 折:同上,不抽 `_kill_weak_whys` |
| c6 | `cd 子目錄 && ./gradlew` 時根推定偏移 | 折:同上 |
| a2 | 往上找模組會多一份迴圈 | 折:同上 |
| a3 | 「同一次只印一行提醒」範圍不明 | 折:同上,提醒拿掉 |
| b5 | 測試指令自己寫 `-D…watch=true` 會蓋掉環境變數 | 折:新增「硬開監看就記錯誤」與 S4 |
| i2 a7 | 加在共用函式會波及合約測試閘、程式檢查;落點只列一篇太窄 | 折:改成「殺傷力驗證進行中」一個開關,只在那一趟期間生效,S3 釘合約測試閘與結束後不受影響;lands_in 加規格閘,那條環境的 WHY 旁補指向;合約測試閘行為不變,bound-tests-gate 不用改、不列 |
| i3 | 舊計劃明文不改合約測試閘,新計劃沒承接 | 折:〈問題與最小解〉與〈不做〉寫明照舊成立;做法要求在舊計劃那句旁補指向 |
| a6 | 程式檢查另一條開程序的路不經過 `_kill_run` | 折:程式檢查不在殺傷力驗證期間內,〈做法〉寫明 |
| i4 | 第二層只接兩處,依據卻說涵蓋全部 | 折:依據來源改寫,〈做法〉列明現在吃到的九處 |
| i5 | RETIRE-IF 與 REVISIT 要看的原因欄不存在 | 折:改成開、關監看對照實驗與耗時觀察 |

## 鏡像核對(sonnet 一席,唯讀)

報 5 條,編排者逐條查程式屬實,全修進計劃:
1. 呼叫端清單把覆蓋分析標成合批編譯,漏了真正的合批編譯(`_KillCompileCore.compile`)與感染觀測(`_InfectPrep._call`)。HIT:`grep -n "self.runner(" scripts/lumos` 兩處都經 `self.runner = _kill_run`。改成一個開關,殺傷力驗證期間全部吃到。
2. 驗收只釘兩處。S3 加選擇點打開合併、合批、覆蓋時每次都要吃到,與例外結束後不吃到。
3. lands_in 沒跟上:加 Systems/規格閘;舊計劃那句旁補指向寫進做法。
4. 修正紀錄條數 22 改 24(c6+b5+i6+a7)。
5. 硬開監看判斷用切詞會漏引號裡的 `--watch-fs`:改成看整串字面,預期值表加一列。
