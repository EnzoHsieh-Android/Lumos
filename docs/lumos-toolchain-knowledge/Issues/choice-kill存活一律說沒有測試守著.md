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
  PITFALL:choice-kill 跑了 22 支守的測試都沒殺掉,仍報「存活:沒有測試守著這個選擇」 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T15] [根因:_ChoiceKillRun.finish 對所有真跑過的存活印同一句固定字串,手上有跑過哪些測試的清單沒用上] [repro:帶兩支候選測試跑 lumos choice-kill --only <檔>:<行>,讓壞法存活] [修法:2026-12-05 印跑了幾支守的測試都沒抓到,見 [[Projects/選擇點變異回報修補_計劃]]] [test:t_choice_kill_survived_ran_n_tests]
---
# choice-kill存活一律說沒有測試守著

## 症狀

反證時同一次執行跑了 22 支測試,兩行都報「沒有測試守著這個選擇」。讀的人會以為要補測試,其實是現有測試抓不到這個壞法。

## 根因

`_ChoiceKillRun.finish` 的判定對訊息表:依覆蓋判的存活已另有說法,真跑過的存活只有一句。

## 現在怎麼繞

看 choice-kill 的逐支輸出判斷有沒有跑到測試。

## 什麼條件算修好

跑過測試但沒殺掉時說「跑了 N 支守的測試都沒抓到」,跟沒有測試經過分開;有一支測試釘住兩種訊息。

## 修法

2026-12-05 照 [[Projects/選擇點變異回報修補_計劃]]〈做法〉3 修:`_ChoiceKillRun.finish` 對真跑過的存活印「存活:跑了 N 支守的測試都沒抓到這個壞法」(N 是這個壞法真的跑完的守的測試數,扣掉基準不綠拿掉的);依覆蓋判的存活照舊「沒有條款綁的測試經過這一行」。帳上 verdict 不變。測試 `t_choice_kill_survived_ran_n_tests`(S6)。
