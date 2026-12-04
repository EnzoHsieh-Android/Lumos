---
type: issue
status: done
created: 2026-12-04
updated: 2026-12-04
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/done
  - scope/stack-knowledge
summary: |-
  FLAG:TECHNICAL
  PITFALL:doctor 的技術棧對照說專案有 3 個 .kts 檔但測試設定只認 .kt、掃不到這些檔裡的測試 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T8] [根因:_profile_stack_mismatch 只按副檔名數檔(_stack_ext_counts),沒排除 build.gradle.kts、settings.gradle.kts 這類建置腳本] [repro:新 Android 專案(3 支 .kts 建置腳本)lumos init 後 lumos doctor] [修法:2026-12-04 數副檔名時跳過 *.gradle.kts,見 Systems/lumos-cli-lifecycle] [test:t_doctor_stack_skips_gradle_build_scripts]
---
# doctor把gradle建置腳本算成掃不到的測試檔

## 症狀

小 Android 專案跑 `lumos doctor`:「專案裡有 3 個 .kts 檔,但測試設定認的是 ['.kt']——掃不到這些檔裡的測試」。那 3 支是 Gradle 建置腳本,不是測試來源。

## 根因

`_profile_stack_mismatch` 用 `_stack_ext_counts` 按副檔名數;小專案 3 支就過門檻(至少 3 支且不少於最大宗的四分之一)。

## 現在怎麼繞

忽略這則。

## 什麼條件算修好

Gradle 建置腳本(`*.gradle.kts`)不計入;有一支測試用含 3 支建置腳本的專案跑 doctor 不唸。

## 修法(2026-12-04)

`_stack_ext_counts` 跳過檔名以 `.gradle.kts` 結尾的檔;一般 `.kts` 腳本照算。改在共用的計數函式,init 骨架推測與筆記內容審派工詞的技術棧也一起不被建置腳本灌水。連帶的行為:專案裡只有 Gradle 建置腳本、還沒有任何 .kt 原始碼時,init 骨架推測從「猜 Android / Kotlin」變成「偵測不到已知的技術棧」(建置腳本不再當成程式碼),骨架照舊提示手填;有 .kt 原始碼的專案照常猜得出來。測試:`t_doctor_stack_skips_gradle_build_scripts`(含三支建置腳本跑 doctor 不唸;三支一般 .kts 照唸)。
