---
type: issue
status: resolved
created: 2026-12-07
updated: 2026-12-07
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/resolved
  - scope/stack-knowledge
summary: |-
  PITFALL:測試比對子三(第 3 層)合進主線前,選擇點這邊有四件要跟著改:回退段補退法順序、C# 跑法抽成共用函式、兩個呼叫端改走共用函式、TreatNoTestsAsError 偵測改共用判斷 [出處:從 [[Issues/CSharp選擇點代碼審末輪放行待修]] 搬來(2026-12-07,那篇 resolved 時分出);子三設計審 r3、r4 定案] [根因:子三依賴語言表 C# 那一列的 run_env,兩邊各寫一份會漂] [repro:讀本篇〈症狀〉各條,對照 scripts/lumos 的 _ChoiceCsRun.run 與 _choice_run_row]
related:
  - "[[Issues/CSharp選擇點代碼審末輪放行待修]]"
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp選擇點子三連帶改動待辦

## 症狀

第 3 層測試比對子三依賴語言表 C# 那一列的 `run_env`。下面四件原本記在 [[Issues/CSharp選擇點代碼審末輪放行待修]] 末段,那篇的 11 條在第 2 層後半分支修完、改成 resolved 時搬來這裡(不在那次修補範圍):

- 計劃 [[Projects/CSharp選擇點回指_計劃]]〈回退〉「改程式退:語言表 csharp 那一列拿掉」補一句「拿掉前先退測試比對子三,或同時退」;子三那邊已折成列不在就判沒證據、不丟例外。
- C# 跑法裡「建結果夾、填 run_env、結束刪夾」抽成共用函式 `_cs_trx_run`,讓子三與壞法批次不各寫一份(子三設計審 r3 代裁定案,在子三實作分支做)。
- `_ChoiceCsRun.run` 改走 `_cs_trx_run`;`_choice_run_row` 改走 `_cs_lang_row`(子三設計審 r4 收斂後,2026-12-07)。
- TreatNoTestsAsError 偵測改共用判斷,選擇點遇到 `=false` 不再提醒。這是現有行為改變:選擇點綁的測試 `t_cs_choice_run_env` 的斷言與計劃〈回退〉要一起改。

## 根因

子三與選擇點共用語言表 C# 那一列;兩邊各寫一份跑法會漂,所以由子三實作分支一起改、一起過代碼審。

## 現在怎麼繞

選擇點這邊照現況跑,不受影響(四件都是子三合進主線時才要改的)。

## 什麼條件算修好

子三實作分支合進主線時,上面四件都改了並過那個分支的代碼審;`_ChoiceCsRun.run` 與子三都呼叫同一支 `_cs_trx_run`。

REVISIT:2027-01-31 子三實作分支合併時確認這四件都做了,沒做的寫明原因 [closed:2026-12-08 四件都隨子三合進主線做完]
