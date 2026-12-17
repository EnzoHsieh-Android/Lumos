---
type: issue
status: open
created: 2026-12-17
updated: 2026-12-17
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:C# 專案跑 choice-kill,68 處跑了約 2 小時 53 分;自己寫的「改壞一處、跑整套測試」一處約 8 秒 [出處:2026-12-17 用一個舉例功能在 C# 實驗專案從計劃走到代碼審通過] [根因:Kotlin 有的合併快篩(先一次跑完判全部存活)C# 沒做,每一處都照條款綁的測試一支一支開測試指令] [repro:在有 68 處待判、整套測試幾秒跑完的 C# 專案跑 lumos choice-kill,跟每處改壞後跑一次整套 dotnet test 的時間比]
related:
  - "[[Projects/選項代號回答與沒答的題_計劃]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp改壞檢查只能逐支測試跑太慢

## 症狀

C# 專案跑 choice-kill,68 處跑了約 2 小時 53 分;自己寫的「改壞一處、跑整套測試」一處約 8 秒。慢到只能放著跑一個下午,中途改一行又要重來。

## 現在怎麼繞

先用自己的小腳本逐處改壞、跑整套測試,找出沒人抓到的地方補測試,最後才跑正式的 choice-kill 記帳。

## 什麼條件算修好

整套測試一次跑完就判得出「全部存活」的處,不再逐支跑;同一個專案前後各量一次時間,存活與殺掉的結論要一致。
