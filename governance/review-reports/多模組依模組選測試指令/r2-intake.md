# r2 收貨紀錄

## r2 收貨(2026-12-15,七席全部交回後才落地)

- 七席:正確性、邊界、整合、資源併發、回滾、架構對齊、世界(都是 sonnet)。報告從各席的逐字稿取最後一則文字存檔,沒有改寫。
- 機械檢查:七份都已是正規化格式(`report-normalize` 沒有要改的);`quote-check` 對 `r2-snapshot.md`,引句全部錨定,只有正確性席第 2 條的引句不滿 10 個字(內容在快照裡找得到);`refcheck` 無缺(回滾席一筆只寫檔名沒寫路徑的引用列成 missing,檔案實際存在);`seat-check` 只有觀測提示。
- 條數:30 條。編號:正確性 c1–c5、邊界 b1–b5、整合 i1–i3、資源併發 r1–r4、回滾 k1–k4、架構對齊 a1–a3、世界 w1–w6(各席報告裡的 F 序號照順序對應)。
- blocking:原報 6 條(c1、b1、i1、i2、k1、k2);c1 與 i1 是同一件事,去重後 5 件。

## 編排者重現表

| 編號 | 怎麼驗的 | 結果 |
|---|---|---|
| c1、i1 | 讀 `scripts/lumos` 的 `_spec_gate_verdict`:讀不出支數、判定值是紅時回紅;`_spec_gate_push_one`:沒過的原因不在 `_ENV_MISSING_WHYS` 就記漏網。靜態判紅沒有輸出尾巴,走的就是這兩支 | HIT |
| b1、c3 | 在臨時 git 專案實跑 `git ls-files -z --cached --others --exclude-standard`:子模組只列出 `vendor/sub` 一筆,裡面的測試檔不在清單;巢狀的另一個 git 專案只列出資料夾一筆 | HIT |
| b2、r1、a2、w4 | 同一次實跑另試 `git check-ignore -z --stdin`:碰到子模組裡的路徑整個指令失敗(fatal: Pathspec … is in submodule)。問版控這條路的呼叫細節沒定是事實;機制已整個拿掉 | HIT(採信,機制拿掉) |
| i2 | 讀 `cmd_guard_kill` 記基準不綠的那一段(說明是 `baseline 非綠(rc=…)`)、人裁印「殺傷力判定是 基準不綠——」的那一行、選擇點印「基準不綠沒跑」的那一行:三處都不經 r1 指定的四處 | HIT |
| c5 | 讀 `cmd_guard_kill` 開頭「沒設定指令」那一段:所有呼叫端共用、有表必有 `run_cmd` 所以走不到。`_choice_cs_precheck` 沒有另外讀 | HIT(後半採信) |
| c2 | 讀合約測試閘印「證不出」的兩處(`cmd_bound_tests` 的那個分支、`_cl_say_bound`):只拿到彙總字典,沒有平台與模組 | HIT |
| c4 | 讀 `cmd_guard_kill`:起點記號在迴圈裡才記,迴圈前寫進結果的列不在蓋章區間 | HIT |
| k1 | 讀 `_run_bound_tests`:指令沒有 `{method}` 時整套跑、照結束碼判;Kotlin 不在跑過證據表(`_RAN_EVIDENCE`)是先前盤點已確認的 | HIT |
| k2 | 讀 `_backing_kill_rows`、`_backing_judge_groups`、`_secev_gk_group`:只比配方身分與提交有效性;有一筆非弱的「殺掉」就算強證據,之後的錯誤列不會把它蓋掉 | HIT |
| k3 | 讀 `_spec_gate_push_one` 的自動記漏網那一段(存在);修正關卡沒有自動記這一點沒有另外讀 | HIT(後半採信) |
| i3 | 在 `docs/lumos-toolchain-knowledge/Systems/` 全文找 `cmd_loop_fix_check`、`_spec_gate_runnable`:0 筆 | HIT |
| b3 | 讀 `load_platforms`:各鍵一律用 `spec.get(...)` 取 | HIT |
| b4 | 確認 `_out_clean` 與 `_kill_esc` 存在;只有 `_e2e_relpath_err` 的訊息過消毒是席位實跑的,採信 | 採信 |
| b5 | macOS 預設檔案系統不分大小寫是已知事實;沒有另外實跑 | 採信 |
| a1、a3 | 讀 `load_platforms` 裡平台根不存在的警告與 `_PLATFORM_ROOT_WARNED`(先例存在) | HIT |
| r2、r3、r4 | 次數是資源席照呼叫鏈數的,沒有逐一重數;重複印未提交提醒從 `cmd_guard_kill` 每組都查一次 `git status` 看得出來 | 採信(r4 HIT) |
| k4 | 讀計劃自己的兩行 REVISIT 與〈回退〉最後一條:措辭確實不同 | HIT |
| w1–w6 | 見下面〈先查世界〉;w1、w2 的網址我另派代理打開核對過 | HIT(w3、w5、w6 採信) |

重現不到的:0 條。

## 先查世界

- PRIOR-ART:測試檔該不該算進來(b1、c3、b2、r1、a2、w3、w4;r1 的 b2 同根因,連兩輪、這一輪有 major)。查了 git 列檔與查忽略兩支指令的文件與實際行為、Gradle 對「一個建置的邊界」的定義。Gradle 的設定檔是每個建置的進入點、定義建置的結構(https://docs.gradle.org/current/userguide/settings_file_basics.html);各自有設定檔的建置不共用設定,跑另一個建置的任務要在任務路徑前加那個建置的名字(https://docs.gradle.org/current/userguide/composite_builds.html);git 列檔對子模組只列一筆連結(https://git-scm.com/docs/git-ls-files ,世界席取得)。採用:不問版控,改看 Gradle 自己的邊界——不在表裡、往上到平台根之間有設定檔的檔不算;列進表的模組一律算數。排除:問版控(列檔或查忽略)——文件寫明對子模組不列裡面的檔,實跑查忽略的指令碰到子模組路徑整個失敗。
  方向:要換 — 過濾的依據從「版控看不看得到」換成「是不是同一個 Gradle 建置」;兩個來源是上面兩頁 Gradle 文件(2026-12-15 打開核對過原文)。「在子資料夾執行時 Gradle 往上找設定檔」這個說法在三頁文件裡都沒找到,沒有拿來當依據。要換方向照規定攤給人裁;使用者 2026-12-15 的原話是「無人值守，我授權你全權決定，直到這個議題搞定為止」,這一項由我代裁,記在這裡等使用者回來看。
- PRIOR-ART:表有錯時該給什麼判定(c1、i1、a1、a3、b3、b4、w2;r1 的 b1、k1、i2、c5 同根因,連兩輪、這一輪有 major)。查了「檢查自己出錯」與「檢查沒過」在別的系統是不是同一種狀態。GitHub 的提交狀態把 error 與 failure 分成兩個值(https://docs.github.com/en/rest/commits/statuses);Kubernetes 的准入掛鉤預設是呼叫出錯就拒絕(https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/ ;它講的是呼叫失敗,不含設定內容無效,類比只到一半);GitHub 的 CODEOWNERS 是壞的那一行略過(https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)。採用:照擋,但狀態從「紅」改成「證不出」並帶固定標記,比照本工具既有的撞名處理。不採 CODEOWNERS 的略過:略過一列會讓那個模組安靜落回平台指令。r1 引的兩個網址(一個已失效、一個是部落格)當時沒有打開核對,這次拿掉。
  方向:對 — 「設定壞了要擋」的方向不變,要改的是狀態類別(出錯與沒過分開);兩個來源是上面 GitHub 提交狀態與 Kubernetes 兩頁(2026-12-15 打開核對過原文)。
- PRIOR-ART:空窗期提示放哪裡(i2、c5、c2、k4;r1 的 i4、k 組同根因,連兩輪、這一輪有 major)。查了錯誤訊息的寫作通則:要在訊息裡講明哪裡出錯(https://developers.google.com/tech-writing/error-messages/identify-the-cause)、講完原因接著講怎麼修(https://developers.google.com/tech-writing/error-messages/show-fix)。採用:提示接在使用者實際看到的那一則失敗訊息上(殺傷力驗證記基準不綠的那一列),四處改成一處。
  方向:對 — 該提示的方向不變,位置從「印設定鍵的地方」換到「失敗發生的那一列」;兩個來源是上面兩頁(2026-12-15 打開核對過原文)。選擇點批次的終端輸出不帶這一列的說明,這一半不改,寫明殘留。
- PRIOR-ART:回退與舊帳本殘留的說法(k1、k2、k3)。這三條是計劃的說法跟本工具程式行為對不上,外面沒有對應做法可查;沒有上網查,照讀到的程式改寫。
- PRIOR-ART:依據來源對不上(w1、w5、w6)。w1 改引 Gradle 的 Javadoc(https://docs.gradle.org/current/javadoc/org/gradle/api/tasks/testing/TestFilter.html ;打開核對:有這個設定、預設 true,設成 false 的行為頁面沒有明寫);w5、w6 照世界席的說法改措辭。
- PRIOR-ART:其餘小項(c4、i3、b5、r2、r3、r4)。本工具內部的資料形狀、筆記位置與成本說明,沒有上網查。

## 處置

- 折入 29 條:c1、c2、c3、c4、c5、b1、b2、b3、b4、b5、i1、i2、i3、r1、r2、r4、k1、k2、k3、k4、a1、a2、a3、w1、w2、w3、w4、w5、w6。
  - 三處換形狀:濾檔(b1、c3、b2、r1、a2、w3、w4)、表有錯的判定(c1、i1)、空窗期提示(i2、c5)。
  - k2 的折法:殘留本身留著,改的是說法與理由(原文說背書只提醒不擋,漏了資安背書這個會擋的讀者);計劃〈不做〉最後一條寫明兩個讀者與接受的理由。
  - c2 的折法:拿掉「證不出兩處印模組設定鍵」的承諾(那兩處拿不到平台與模組),寫明理由。
- 附理由接受 1 條:r3(同名測試的指令數沒有上限)——一支測試最多「表的列數加一」條指令,每一條都是被綁的測試,少跑一條就是有一份沒人守;同名跨多個模組本身少見。計劃〈合約測試閘〉已寫明不設上限與理由。
- 重現不到:0 條。
- 折入後重跑:筆記檢查 0 問題、引用檢查無缺、模糊措辭掃描無命中、隱患節檢查通過、規格閘(風險高;依據來源 22 列;範圍覆蓋通過;預期值表 73 列;七條綁的測試還沒寫所以懸空;相依回歸 3 支全綠)。
- 這一輪沒有另派便宜代理只看差異核對鏡像段;改用腳本逐處取代(每處要求原文恰好出現一次)加全文搜舊說法,下一輪驗收席看的是整份。
