---
type: issue
status: open
created: 2026-12-15
updated: 2026-12-23
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  PITFALL:工作樹模式收到 SIGTERM 時,處理器只收檢查工具群組、不收 _kill_run 開的建置程序群組就刪借用暫存目錄;非工作樹模式第二個中斷訊號強制結束時,_kill_run 開的 dotnet 專屬暫存目錄沒人刪 [出處:代碼審 code-CSharp問題單輸出批 r3 第 3、4 條] [根因:專屬暫存目錄只在工作樹登記表存在時才登記,SIGTERM 處理器與強制結束收尾各自只顧一半] [repro:載入 scripts/lumos,執行緒跑 _kill_run("sleep 25; : dotnet", 私有暫存, 60, nowatch=False),主執行緒呼叫 _lint_wt_on_term(15, None) 或 _situation_rule_force_exit;前者程序還活著暫存已刪,後者 rc130 後暫存還在]
---
# 中斷收尾沒先收建置程序也沒刪dotnet暫存

## 症狀

- 推送閘在工作樹模式跑整專案命令(`_kill_run` 開 `lumos dotnet-sarif` 或 dotnet build)時收到 SIGTERM:處理器 `_lint_wt_on_term` 只收登記表裡的檢查工具程序,不收 `_KILL_RUN_LIVE` 裡的建置程序群組,接著刪掉借用暫存目錄、`os._exit(3)`;建置程序還活著,印的卻是「已收掉檢查工具」。
  `lumos xcodebuild-sarif` 走同一條路,一樣碰到(2026-12-23 用睡 40 秒的子程序重現)。
- guard kill、choice-kill 這類非工作樹模式的 `_kill_run` 跑 dotnet 命令,第二個中斷訊號走 `_situation_rule_force_exit` 的 `os._exit`:finally 不跑,`lumos-dotnet-tmp-*` 留在系統暫存區。

## 根因

dotnet 專屬暫存目錄(`_dotnet_child_tmp`)只在工作樹登記表存在時才登記進 `borrowed_dirs`;SIGTERM 處理器與強制結束收尾各自只處理一半(一個不收 `_KILL_RUN_LIVE`,一個在沒有登記表時沒東西可刪)。代碼審 code-CSharp問題單輸出批 第二輪已把強制結束收尾改成先收 `_KILL_RUN_LIVE` 再刪暫存,這兩條路沒改到。

## 現在怎麼繞

殘骸是系統暫存區的空目錄或建置中間檔,手動刪 `lumos-dotnet-tmp-*` 即可;不影響推送閘的判定結果。

## 什麼條件算修好

- SIGTERM 處理器先收 `_KILL_RUN_LIVE` 的程序群組,再刪借用暫存目錄;有測試記下先後並在舊順序翻紅。
- 非工作樹模式也有一份會在強制結束時刪的專屬暫存清單;上面 repro 跑完私有暫存區不剩 `lumos-dotnet-tmp-*`。
