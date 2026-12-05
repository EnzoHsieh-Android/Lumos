---
type: issue
status: done
created: 2026-12-04
updated: 2026-12-05
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/done
  - scope/loop-engineering
summary: |-
  FLAG:TECHNICAL
  PITFALL:Compose 畫面在壞版當掉時,choice-kill 報「跑不出結果:測試掛住:CompileDebug UP-TO-DATE …」,看不出是逾時、上限幾秒 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T14] [根因:_choice_kill_judge 對 timed_out_weak 只印固定字樣加輸出摘錄;cmd_guard_kill 判逾時時沒把上限秒數寫進細節] [repro:Compose 專案 lumos choice-kill --only <畫面檔>:<會讓畫面當掉的行>] [修法:2026-12-05 列帶 timeout_s、訊息講上限秒數與 Gradle 提示,見 [[Projects/選擇點變異回報修補_計劃]]] [test:t_choice_kill_timeout_reason_secs]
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

逾時印「壞版測試跑超過時限:上限 N 秒」(2026-12-05 改字樣:治理帳「跑不出結果原因」統計用冒號前段當鍵,秒數放在前段的括號裡會讓每種秒數拆成一個鍵,所以秒數放冒號後,見 [[Projects/選擇點變異回報修補_計劃]]〈做法〉2);Android 專案另提示 Compose/Espresso 的閒置等待上限;有一支測試用會逾時的假測試命令看到秒數。

## 修法

2026-12-05 照 [[Projects/選擇點變異回報修補_計劃]]〈做法〉2 修:`cmd_guard_kill` 逾時的列多帶 `timeout_s`(逾時上限無條件進位的整數秒)、detail 以「逾時:壞版測試跑超過時限 N 秒」開頭,on_row、result_out、殺傷力帳本三處都帶;choice-kill 那一行印「跑不出結果:壞版測試跑超過時限:上限 N 秒:輸出摘錄:…」(冒號前段是常數 `_CHOICE_TIMEOUT_WHY`,摘錄不退回 detail,沒有輸出寫「(沒有輸出)」),平台 run_cmd 有 Gradle 段時多一行 Compose/Espresso 閒置上限的提示。逾時仍是弱證據、不算殺掉。測試 `t_guard_kill_timeout_detail_secs`(S3)、`t_choice_kill_timeout_reason_secs`(S4)、`t_choice_kill_timeout_gradle_hint`(S5)。
