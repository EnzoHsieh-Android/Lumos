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
  PITFALL:lumos choice-layer <結果.json> --list <編號> --part 1 不記帳、只印整份判讀材料,沒有一句沒記,rc 0 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T13] [根因:cmd_choice_layer 先判 --part 就交給 _choice_layer_part_cmd,後面的結果檔完全沒看,也沒擋這種組合] [repro:lumos choice-layer <結果.json> --list <編號> --part 1]
---
# choice-layer給結果檔又帶part時不記帳也不說

## 症狀

記帳時順手多帶 `--part 1`,輸出是整份判讀材料與作答規則,看起來像被退回;實際上結果沒記進去。

## 根因

`cmd_choice_layer` 分支順序:有 `--part` 就走印材料,不檢查有沒有給結果檔。

## 現在怎麼繞

記帳時不要帶 `--part`。

## 什麼條件算修好

同時給結果檔與 `--part` 時,要嘛照記並說明 `--part` 被忽略,要嘛 rc 2 明講「--part 是印材料用」;有一支測試釘住。
