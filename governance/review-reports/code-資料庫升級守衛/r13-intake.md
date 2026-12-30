# 第 13 輪收貨紀錄(補看:暫存路徑的寫法收成一支)

兩席(正確性、資安)都交回之後才存檔與動手,原文照存。兩席用的都是 claude-sonnet-5-6(查過逐字稿)。資安席沒有發現;正確性席一條重大、一條小問題。

## 重現表

| 發現 | 結果 | 說明 |
|---|---|---|
| P1 | HIT | 既有考題 t_lint_rel_to_root_keeps_real_relative 對被審版跑會紅(macOS 才跑得到那一格),改完綠 |
| P2 | HIT | 斷言只看「判不出」,lumos 自己壞掉也印同一個詞 |

## 處理

- P1:合併四處時把「路徑還存在才認」一起拿掉了。這個條件只有認少了斜線那支需要(少了斜線的絕對路徑跟相對位置長得一樣),已恢復,而且只放在那一支。計劃與考題寫的行為沒有變,不用改。
  為什麼沒先抓到:我跑子集時用的關鍵字沒對到這支考題的名字。之後派席前改跑推送前那道閘自己挑的整批測試。
- P2:改驗的那一條多要求講到 dotnet、而且不是內部錯誤。把 .NET 拿掉實跑過,綠。

證據包多 1 筆密鑰命中,兩席都判是遮蔽考題的假帳密。

機檢:other 正確性-sonnet#P1、正確性-sonnet#P2

## 修前選例(repair=原問題,preserve=要維持的行為)

| 組 | repair | preserve |
|---|---|---|
| 認少了斜線 | t_lint_rel_to_root_keeps_real_relative | t_lint_rel_to_root_slashless_abs、t_cs_gate_project_error_unified、t_kill_log_fail_excerpt |
| 沒有 .NET 時的斷言 | t_efg_real_in_memory | t_efg_undecided_blocks |
