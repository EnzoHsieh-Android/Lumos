# code-實驗回饋小修第一批 r3 收貨紀錄

## 先查世界(r2 修補前)

- PRIOR-ART:不適用——這組是工具自己印的示範指令字串散成三份手寫、修補只改一份;做法是收成單一函式產字串(專案既有的單一來源原則,Systems/棧別提問表態閘 既有 WHY 同形),沒有外部規格或業界工具可對照,沒上網查。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | 盲判步驟①④每份示範都是以 `lumos code-loop blind-judge --template` 開頭的整條指令;推別名分支時每份帶 `--branch` | r2 c1、c3 | `t_blind_judge_steps_full_commands` |
| G1 | repair | 只缺仲裁時的擋下訊息跟步驟④同一份字串:每份不同檔名、寫明先全部印出再寫回、不再出現 `/tmp/bj-arb.json` | r2 c2、a1 | `t_blind_judge_steps_full_commands` |
| G1 | repair | `--template --disagreements` 分份時 stderr 其餘用提示帶 `--disagreements --part 2` | r2 c1 | `t_blind_judge_steps_full_commands`(建 35 段實跑) |
| G1 | preserve | 「其餘用」提示仍是旗標片段(接在使用者剛跑的指令後面,保留原本的 `--diff`/`--at-sha`) | 計劃範圍 3 | `t_blind_judge_steps_use_missing` |
| G1 | preserve | 第一輪的三項(時限估算、橫幅、盲判帶 --missing)行為不變 | 計劃 S2–S5 | `-k choice_kill_merge_need`、`-k choice_kill_no_recipe`、`-k blind_judge` |

編排者自驗(派工前):把仲裁示範裡「分份時同樣先把每一份都印出來」那句拿掉,`t_blind_judge_steps_full_commands` 紅一條;還原後逐位元組一致。合併主線(第五批)後跑 `-k blind_judge` 160、`-k choice_kill_merge_need` 15、`-k batch5` 120、`-k choice_kill_no_recipe` 8,全過。

## r3 席報告收貨(兩席同輪收齊才落地,從逐字稿存)

席:正確性-sonnet(minor,c1–c2)、架構對齊-sonnet(minor,a1–a2)。引句全錨定,無格式退回。正確性席自述在主 repo 起過一次 `-k blind_judge` 後轉背景、沒讀結果;編排者核對收貨時已無殘留測試程序。

| id | 一句 | 歸因 | 去向 |
|---|---|---|---|
| c1 | `--branch` 的值裸接沒加引號,分支名含 `$`、`;` 時照抄會被 shell 截斷 | 原有漏查(席位兩版實跑同樣裸接;同族 `_bflag` 等處也裸接) | 放行:單人自用、常見分支名不受影響;同族一起加引號另開議題,這批不擴範圍 |
| c2 | 新測試沒斷言步驟③帶 `--branch` | 原有漏查(步驟③修補前就有,其他盲判測試也沒斷言) | 放行:修補沒動步驟③;併入同一議題補 |
| a1 | skill 文件仲裁示範檔名前綴 `/tmp/<分支>-bj-arb-1.json` 與程式 `/tmp/bj-arb-1.json` 不同 | 修補回歸(④整條指令是這次新寫) | 放行:`<分支>-` 前綴是 skill 既有慣例(步驟①同樣),兩者都能跑 |
| a2 | 「其餘用」提示另用字典組模式旗標,沒重用 `_kt_bj_template_cmd` | 原有(第一輪實作就有) | 放行:提示刻意只印旗標片段(保留使用者原本的 --diff/--at-sha),跟整條指令的組法用途不同 |
