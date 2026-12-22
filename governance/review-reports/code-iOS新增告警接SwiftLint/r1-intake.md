# 代碼審 r1 收貨紀錄(2026-12-22)

兩席:正確性、架構對齊,都是 sonnet。編號:f=正確性、a=架構對齊,數字照各席報告的順序。環境:SwiftLint 0.65.1、同一台 Mac,場地是編排者另建的小 git repo。

## 重現

| 編號 | 怎麼試 | 結果 |
|---|---|---|
| f1 | 讀技能文件三步:沒有一步叫人先提交宣告檔,第 3 步提交後退回一個提交 | HIT,照做時宣告檔若被一起提交就會被退掉 |
| f2 | parent_config 指到不存在的檔、指到被 git 忽略的檔,比直接跑與經過閘 | HIT。席報告寫「SwiftLint 沒有報錯、看不到任何警告」不精確:帶 --quiet 仍印一行「was not found. Ignoring this part of the configuration」,結束碼 0;是閘在成功時不顯示那一行。席說沒證實的「被 git 忽略」那一種也 HIT |
| f3 | 同一組改動分別用主線版(沒有檔案位置小修)與這個分支的工具跑 lint-new | HIT,主線版 clean、這個分支 blocked |
| f4 | 讀提交掛鉤「改程式沒動筆記」那道 | HIT(採信席的輸出,跟本 repo 實際遇過的擋下一致) |
| f5 | 把依技術棧指路那句的節名改壞,跑 t_swift_lint_template | HIT,修前那支測試沒有看這一句;補斷言後改壞會紅 |
| f6 | 開補棧計劃那一行 | HIT |
| a1 | 對照兩支測試骨架輔助 | HIT |
| a2 | 對照 C# 技能同名節 | HIT |

## 先查世界

- f1、f4、a2(驗接法的步驟)
  PRIOR-ART: git 官方文件寫 git stash create 只建一個提交物件、印出編號、不存進任何參照,說明是給腳本用的(https://git-scm.com/docs/git-stash);採用。C# 那節的「開一個分支」不採:初始化過的專案有提交掛鉤,只改程式沒動筆記的提交會被擋。沒查到有人把它拿來驗檢查工具接法的現成文件,所以自己實測:擋得下、工作目錄與歷史都沒變。
- f2(上層設定)
  PRIOR-ART: SwiftLint 說明寫 parent_config、child_config 相對設定檔所在資料夾解析、遠端設定抓不到時用快取(https://github.com/realm/SwiftLint);找不到本機檔會怎樣,查「was not found Ignoring this part of the configuration」沒有查到文件,以實測為準。採用:文件寫明要提交進 repo。不採:在閘裡解讀 SwiftLint 設定檔。
- f3(舊版內附工具)
  PRIOR-ART: 本專案 C# 技能同名節第一條就是「先更新工具再加宣告」;沿用。沒有另外上網查,這是本工具自己的版本問題。
- f5、f6、a1:補斷言、改文字、抽共用輔助,沒有做法要查。

## 處置

八條全部折入。沒有改新增告警閘或「沒接」的判斷;改的是健檢印的建議文字、技能文件、兩篇計劃與測試。f2 沒有另做偵測,理由寫在計劃〈不做〉,回頭條件一條。
