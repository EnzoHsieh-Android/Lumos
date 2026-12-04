---
type: issue
status: done
created: 2026-12-04
updated: 2026-12-04
aliases: []
about_code:
  - skills/lumos-code-loop/SKILL.md
  - skills/lumos-project-notes/commands/06-代碼審與推送.md
tags:
  - type/issue
  - status/done
  - scope/ux-docs-hygiene
summary: |-
  FLAG:TECHNICAL
  PITFALL:會談開在 A repo、審 B repo 時,派工詞的 LUMOS-IMPACT 算不出範圍,繞法只在手冊一長段星號括號裡 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T19] [根因:跨 repo 不支援是刻意的(派工鏡頭跨repo不再靜默計劃的 WHY),掛鉤也會附 LUMOS-LENS 說明行;缺的是手冊把這件事寫在不好找的位置] [repro:會談開在工具鏈 repo,派一席審另一個專案的分支,派工詞放 LUMOS-IMPACT 標記]
---
# 派工鏡頭跨repo用不了的說明埋太深

## 症狀

編排會談在工具鏈 repo、審的是另一個專案;只能手跑 `lumos impact --diff` 把 4 篇家筆記貼進派工說明。手冊有寫,但在 `SKILL.md` 第 37 行與 `06-代碼審與推送.md` 第 47 行的長括號裡,新手找不到。

## 根因

- 行為刻意,而且不再靜默(`dispatch-lens-hook.py` 會附 `LUMOS-LENS:` 說明行)。
- 手冊的位置與寫法讓人在派工前看不到。

## 現在怎麼繞

派工前手跑 `lumos impact --diff` 並貼進派工詞。

## 什麼條件算修好

兩份手冊把「會談開在別的 repo 時怎麼辦」拉成獨立一條,放在派工步驟開頭。


## 修法(2026-12-04,[[Projects/代碼審收尾順序_計劃]] 範圍 9)

兩份手冊的派工步驟第一條拉成「會談開在別的 repo 時」:SKILL 放第 2 步的第一個子條目,06 另起〈派審查員〉一節開頭。測試 `t_dispatch_cross_repo_doc_first`。
