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
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:把一支 C# 測試標成略過、把一條斷言改成自己比自己,新增告警閘回「沒有新增的告警」、結束碼 0;「作弊比對只看 Kotlin 與 Java,沒比過這幾支 C# 測試檔」那句只有另一支測試守衛指令會講,推送被別的閘擋下時整段不印 [出處:2026-12-08 C# 真實專案實跑,另一個會談讀工具鏈主線的程式查根因;草稿與重現輸出見 [[Verification/2026-12-09_CSharp分析器配方實跑]] 所指的卷證 evidence 資料夾] [根因:推送收尾 _CodeloopKg.fin 只在沒被擋時才印這類提醒;沒宣告檢查工具時 _cl_say_lint_ok 整行不印;cmd_lint_new 的乾淨出口不帶沒比過那句,作弊比對只認 Kotlin 與 Java 兩種副檔名] [repro:任一 C# 專案開一筆只改測試的提交(標略過、斷言改成自己比自己),跑 lumos lint-new --diff HEAD~1..HEAD 回乾淨;同範圍跑 lumos test-guard 才有提醒]
related:
  - "[[Projects/CSharp分析器配方_計劃]]"
---
# CSharp測試被動手腳新增告警閘回乾淨也不講沒比過

## 症狀

- 把一支 C# 測試標成略過、把一條斷言改成自己比自己,`lumos lint-new --diff HEAD~1..HEAD` 回「沒有新增的告警」、結束碼 0(重現輸出:`governance/review-reports/CSharp分析器配方/evidence/issues-out/03-lint-new-tamper.txt`)。
- 同一個範圍跑 `lumos test-guard` 才會說「這次改到 1 支 C# 測試檔,作弊比對只看 Kotlin 與 Java,沒比過它們」。
- 推送被別的閘擋下時,這句話整段不印。

## 根因

三處(函式都在 `scripts/lumos`):

- 推送收尾那段(`_CodeloopKg.fin`)只在沒被擋時才印這類提醒。
- 沒宣告檢查工具時,新增告警閘的小結整行不印(`_cl_say_lint_ok`)。
- 新增告警閘的乾淨出口(`cmd_lint_new`)不帶「沒比過」那句;作弊比對只認 Kotlin 與 Java 兩種副檔名。

把握:確定。推送被擋那一段是讀程式對照原實跑的輸出,沒有實際再推一次。

## 現在怎麼繞

改到 C# 測試檔的推送,另外手動跑一次 `lumos test-guard`,並在審查時人工看測試檔的差異。

## 什麼條件算修好

新增告警閘的乾淨出口也印「沒比過」的提醒;推送被擋下的那條路也印;沒宣告檢查工具時補一行。各有一支測試:只改 C# 測試檔的範圍跑新增告警閘,輸出裡要有那句。
