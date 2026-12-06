---
type: issue
status: open
created: 2026-12-06
updated: 2026-12-06
aliases: []
about_code:
  - scripts/test_lumos.py
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:選擇點平行的停止測試在忙碌的 CI 上取新暫存資料夾時清單是空的而拋例外,本機與重跑都綠 [出處:2026-12-05 PR 266 CI run 47544778360 第 9、10 份] [根因:等兩份開始最多 120 秒、等不到也照樣取資料夾;是還沒建還是已收掉沒查清] [repro:CI 忙時跑 t_choice_kill_parallel_run_marker_gone]
---
# 選擇點平行停止測試在CI等不到暫存資料夾

## 症狀

2026-12-05 PR #266 的 CI 第 9、10 份紅在 `t_choice_kill_parallel_run_marker_gone`:`EXCEPTION: list index out of range`(run 47544778360 第一次跑)。同一份提交本機跑綠、只重跑失敗那份也綠;那次改動(git diff 補旗標)沒碰選擇點變異的程式。同一份 CI 第 9 份耗時 1899 秒,機器很忙。

## 根因

還沒查清,只知道例外出在測試的回呼:`do` 用 `sorted(_ckp_shard_dirs() - before)[0]` 取新建的 `lumos-ckshard-*` 暫存資料夾,清單是空的。`_ckp_sig_case` 先用 `_ckp_wait` 等「兩份都開始」或主程序結束,最多 120 秒,**等不到也照樣呼叫 `do`**。兩種可能都會讓清單是空的:機器太忙 120 秒內兩份還沒開始(資料夾也許還沒建);或主程序已經結束、暫存資料夾被收掉。例外把是哪一種蓋掉了。

## 現在怎麼繞

只重跑失敗那一份。

## 什麼條件算修好

先讓失敗訊息分得出是哪一種(`_ckp_wait` 回傳值、主程序 poll、目錄清單一起印),再對症:等不到就讓那條斷言帶原因判紅、不拋例外;是主程序太早結束就查它為什麼結束。同一份 CI 再撞到時,訊息要能直接判斷是哪一種。
