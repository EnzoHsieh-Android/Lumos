---
type: issue
status: resolved
created: 2026-12-04
updated: 2026-12-06
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/resolved
  - scope/stack-knowledge
summary: |-
  FLAG:TECHNICAL
  PITFALL:Kotlin/Android 專案跑完 lumos init 沒有任何 Kotlin 規則在跑,init 與 doctor 都沒具體說這一層沒接 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T12] [根因:_init_lint_hint 讀的 _LINTER_CONFIG_MARKERS 只收 eslint 一列;doctor 的 detekt 與 Android 檢查提醒要先有 lint.json 才跑] [repro:新 Android 專案 lumos init 後 lumos doctor,再寫一支 kt 檔提交]
  PRIOR-ART:①工具鏈裡已有同形狀:init 收尾對根目錄的 eslint 設定印一行提醒、指令另起一行 lumos doctor,健檢 F 段印可貼的 lint.json 範本(_init_lint_hint 與 _linter_config_hits),這次照抄形狀、多一支看副檔名的 Kotlin 判斷 ②世界解:cargo init、npm init 都不替人裝 linter;Android Studio 新專案只帶隨 AGP 的 Android Lint,detekt 要自己套外掛或跑它的產生設定指令(使用者選擇加入)——init 只提醒不代寫,跟本工具不寫 lint.json 的既定裁決一致 ③裁定=借用既有提醒形狀,零新依賴
  RETIRE-IF:Kotlin 專案的 lint.json 改由 init 以外的機制自動備好並驗過跑得動(例如安裝時裝好 ast-grep 與 detekt 並冒煙),或 Kotlin 提醒連續三個月被回報是誤報(非 Kotlin 專案被唸、已接的專案還被唸)多過真的提醒到人
---
# 新Android專案init不講Kotlin規則沒接

## 症狀

寫 Kotlin 時掛鉤只附效能檢核與寫法決策表的參考;doctor 只印通用的「這個 repo 沒有接 linter」;寫完當下的檢查與新增告警閘都沒跑過任何 Kotlin 規則。

## 根因

- init 不替專案寫 `lint.json` 是刻意的(宣告跑不動的工具會讓健檢一直唸,見 `Projects/消費專案接入靜默失效_計劃`)。
- 缺的是提醒:`_LINTER_CONFIG_MARKERS` 只有 eslint,Kotlin 專案連一句都沒有;Kotlin 規則包的接法只在 `Systems/linter精選目錄` 要人手抄。

## 現在怎麼繞

照 `Systems/linter精選目錄` 的樣板手寫 `.lumos/lint.json`。

## 什麼條件算修好

偵測到 Kotlin/Android 時 init 結尾明講「Kotlin 規則包與 detekt 沒接」並給樣板位置;有一支測試在 Kotlin 骨架上跑 init 看到這句。

## 進度

- 2026-12-06 修好:init 收尾多一支 Kotlin 判斷——repo 有 `.kt` 檔、`.lumos/lint.json` 與 `.lumos/lint-project.json` 都沒有 `kt` 鍵時,印「⚠ Kotlin 規則包與 detekt 沒接」加樣板位置(工具鏈圖譜 `Systems/linter精選目錄` 的〈Kotlin 寫法規則包標準接法〉與〈detekt 標準接法〉),下一行獨立印 `lumos doctor`。健檢 F 段開頭用同一個判斷判一次、成立就印這句(沒宣告、有宣告但沒 `kt`、根目錄另有 eslint 設定都印;沒宣告時取代通用的「沒有接 linter」),附可貼的 `lint.json` 範本(規則包的 ast-grep 那條加 detekt 推送前那條,設定檔路徑指這支 lumos 用的工具鏈)。init 仍不寫 `lint.json`。工具鏈本體(kt 檔是規則包樣本)與宣告檔壞掉時不印。測試 `t_init_kotlin_lint_hint`(真跑 init)、`t_doctor_lint_kotlin_hint`、`t_doctor_lint_templates_pass_lint_check`(健檢印的每份範本照字解析後過 lint-check 的格式校驗);脈絡寫在 [[Systems/lint-declaration-health]] 的 WHY 行。
