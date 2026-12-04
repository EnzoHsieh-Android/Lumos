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
  PITFALL:Kotlin/Android 專案跑完 lumos init 沒有任何 Kotlin 規則在跑,init 與 doctor 都沒具體說這一層沒接 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T12] [根因:_init_lint_hint 讀的 _LINTER_CONFIG_MARKERS 只收 eslint 一列;doctor 的 detekt 與 Android 檢查提醒要先有 lint.json 才跑] [repro:新 Android 專案 lumos init 後 lumos doctor,再寫一支 kt 檔提交]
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
