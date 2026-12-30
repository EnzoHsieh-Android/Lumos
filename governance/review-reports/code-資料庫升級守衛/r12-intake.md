# 第 12 輪收貨紀錄(補看:推送前測試抓到的四處、簽章與放行)

兩席(正確性、資安)都交回之後才存檔與動手,原文照存。兩席用的都是 claude-sonnet-5-6(查過逐字稿)。兩席各自獨立指出同一個漏修處。

## 重現表

| 發現 | 結果 | 說明 |
|---|---|---|
| P1、S1 | HIT | 餵解開後的樹路徑、訊息帶沒解開的寫法,剝不掉;加考題,修前紅、修後綠 |
| P2、S2 | HIT | 三支測試檔簽完之後又改過。本來就排在收尾重簽,這次先補簽 |
| P3、S3 | HIT | 拿掉 /private/tmp 那半邊,原考題照綠;補考題後會紅 |
| P4 | HIT | 沒有 .NET 的機器跑整套會因為跳過數超過 0 支判紅,只跑這幾支反而回 0 |

## 處理(照根因分組)

- 路徑寫法(P1、S1、P3、S3):程式裡有四處各寫各的「拿掉 /private」(遮摘錄、剝訊息、認少了開頭斜線的位置、遮建置資料夾),收成一支共用的,舊的三份刪掉。`/var`、`/tmp` 兩半各有考題,兩個呼叫端都有案例;各拿掉一次都會紅。
  做法來源:Apple 的 standardizingPath 本來就會拿掉開頭的 /private,所以用系統函式整理路徑的工具會印這種寫法;專案先前用 SwiftLint 實測過。
- 沒有 .NET 的機器(P4):照專案既有的 Xcode 考題做法,不跳過,改成照推同一個專案、驗「擋下並講明判不出」。實跑:本機把 .NET 拿掉 → 綠而且真的驗了一條;模擬雲端 → 紅。
- 簽章(P2、S2):重簽。

證據包比上一輪多 3 筆密鑰命中,兩席都判是遮罩考題的假帳密,推送前逐筆放行。

機檢:other 正確性-sonnet#P1、正確性-sonnet#P2、正確性-sonnet#P3、正確性-sonnet#P4、資安-sonnet#S1、資安-sonnet#S2、資安-sonnet#S3

## 修前選例(repair=原問題,preserve=要維持的行為)

| 組 | repair | preserve |
|---|---|---|
| 路徑寫法 | t_cs_gate_project_error_unified、t_kill_log_fail_excerpt | t_lint_rel_to_root_slashless_abs、t_xcodebuild_sarif_build_dir_paths |
| 沒有 .NET | t_efg_real_in_memory | t_efg_undecided_blocks |
