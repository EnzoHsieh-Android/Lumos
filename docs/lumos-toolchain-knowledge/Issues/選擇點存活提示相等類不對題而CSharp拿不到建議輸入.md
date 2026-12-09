---
type: issue
status: open
created: 2026-12-09
updated: 2026-12-09
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/loop-engineering
summary: |-
  FLAG:TECHNICAL
  PITFALL:選擇點變異把「等於」換成「不等於」還存活時,提示講的是「門檻 100 就測 100 與它兩側」,跟相等判斷對不上;C# 的比較類壞法永遠拿不到建議輸入 [出處:2026-12-08 C# 真實專案實跑,另一個會談讀工具鏈主線的程式查根因;草稿與重現輸出見 [[Verification/2026-12-09_CSharp分析器配方實跑]] 所指的卷證 evidence 資料夾] [根因:提示是一個類別一句(_choice_hint_lines),相等與大小比較歸在同一類;建議輸入只認 Kotlin 型錄的列號樣式(_choice_boundary_hint),C# 的列號對不上] [repro:對一段把 == 換成 != 的 C# 改動跑選擇點變異,看存活那一筆的提示]
related:
  - "[[Projects/CSharp分析器配方_計劃]]"
---
# 選擇點存活提示相等類不對題而CSharp拿不到建議輸入

## 症狀

- 「等於」被換成「不等於」還存活時,提示講的是「門檻 100 就測 100 與它兩側」,那是給大小比較的話。
- C# 的比較類壞法永遠拿不到「建議輸入」。

## 根因

都在 `scripts/lumos`:

- 提示是一個類別一句(`_choice_hint_lines`),相等與大小比較被歸在同一類。
- 「建議輸入」只認 Kotlin 型錄的列號樣式(`_choice_boundary_hint`),C# 的列號對不上。

把握:確定。

## 現在怎麼繞

存活的是相等類時不要照提示補邊界值;自己造一筆兩邊相等、一筆不相等的輸入。

## 什麼條件算修好

相等類另給一句提示(造一筆兩邊相等、一筆不相等的輸入);提示可以按列號覆寫;列號樣式放寬到 C# 的。各有測試:C# 的相等列存活時印新的那一句、C# 的大小比較列存活時有建議輸入。
