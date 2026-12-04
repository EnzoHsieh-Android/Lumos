---
type: issue
status: open
created: 2026-12-04
updated: 2026-12-04
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/stack-knowledge
summary: |-
  FLAG:TECHNICAL
  PITFALL:doctor 的技術棧對照說專案有 3 個 .kts 檔但測試設定只認 .kt、掃不到這些檔裡的測試 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T8] [根因:_profile_stack_mismatch 只按副檔名數檔(_stack_ext_counts),沒排除 build.gradle.kts、settings.gradle.kts 這類建置腳本] [repro:新 Android 專案(3 支 .kts 建置腳本)lumos init 後 lumos doctor]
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
