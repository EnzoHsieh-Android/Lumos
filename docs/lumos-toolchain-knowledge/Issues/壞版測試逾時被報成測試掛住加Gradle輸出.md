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
  - scope/loop-engineering
summary: |-
  FLAG:TECHNICAL
  PITFALL:Compose 畫面在壞版當掉時,choice-kill 報「跑不出結果:測試掛住:CompileDebug UP-TO-DATE …」,看不出是逾時、上限幾秒 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T14] [根因:_choice_kill_judge 對 timed_out_weak 只印固定字樣加輸出摘錄;cmd_guard_kill 判逾時時沒把上限秒數寫進細節] [repro:Compose 專案 lumos choice-kill --only <畫面檔>:<會讓畫面當掉的行>]
---
# 壞版測試逾時被報成測試掛住加Gradle輸出

## 症狀

壞版讓畫面當掉,Compose 測試框架等滿 60 秒閒置才丟錯,超過每個壞法的時限(基準 5 倍、最少 20 秒)。訊息像編譯問題,真因要自己追。

## 根因

- 逾時算弱證據、不算殺掉是刻意的(`Systems/guard-kill` 的 KEY)。
- 缺的是訊息:沒寫「超過時限 N 秒」,也沒提示 Compose/Espresso 的等待上限可以縮短。

## 現在怎麼繞

自己對照逾時上限判斷;必要時調 `LUMOS_KILL_TIMEOUT_FLOOR`。

## 什麼條件算修好

逾時印「壞版測試跑超過時限(N 秒)」;Android 專案另提示 Compose/Espresso 的閒置等待上限;有一支測試用會逾時的假測試命令看到秒數。
