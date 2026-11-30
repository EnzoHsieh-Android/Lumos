# code-實驗回饋小修第一批 r2 收貨紀錄

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | 配方層橫幅只在 choice-kill 來源不印;情境規則來源(明寫或經 recipes_override 推成)照印「全部弱證據」並回 1 | r1 c2 | `t_choice_kill_no_recipe_survived_banner`(改壞成 `not src_tag` 兩案紅) |
| G1 | preserve | 直接跑 `guard kill` 照印兩句橫幅、回傳碼不變 | 計劃 S5 | `-k guard_kill` 全組 |
| G2 | repair | 盲判與仲裁材料多份時,示範每份輸出到不同檔名 | r1 c3 | `t_blind_judge_steps_use_missing` |
| G2 | preserve | 步驟仍帶 `--missing`、仍說先全部印出再寫回 | 計劃 S4 | `t_blind_judge_steps_use_missing`、`-k blind_judge` |
| G3 | repair | 時限與盲判測試改成功能前綴,`-k choice_kill_merge`、`-k blind_judge` 子集跑得到;計劃與筆記 [test:] 同步 | r1 a2、a3 | 子集實跑、`lumos lint` 兩篇筆記 |
| G3 | repair | `_kill_merge_need` 說明寫明與合併基準上限只共用已量耗時、算法不同 | r1 a4 | 對照 `_choice_merge_base_cap` |

編排者自驗(派工前):把第二份盲判材料的輸出檔名改成跟第一份一樣,`-k blind_judge_steps` 紅一支;還原後逐位元組一致。
