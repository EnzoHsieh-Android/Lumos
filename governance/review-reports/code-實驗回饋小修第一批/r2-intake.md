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

## r2 席報告收貨(兩席同輪收齊才落地,從逐字稿存)

席:正確性-sonnet(major,c1–c3)、架構對齊-sonnet(minor,a1)。兩席各有一句引句錨不到快照(同一行:缺仲裁訊息那行沒改到、不在差異上下文裡),編排者機械重現見下表,採信。

| id | 一句 | 重現 | 歸因 | 去向 |
|---|---|---|---|---|
| c1 | 盲判其餘份提示的 `--disagreements` 旗標與 `--branch` 沒測試守:拿掉旗標字典的 disagreements 鍵、或拿掉其餘份的 `+ br`,146 支照綠 | 席位實跑兩個改壞 146 passed,引句錨定 | 未判定(新功能的覆蓋缺口) | 折:補 disagreements 模式與帶 --branch 的斷言,先紅後綠 |
| c2 | 缺仲裁擋下訊息仍印 `--disagreements{br} > /tmp/bj-arb.json`,沒分份、沒說先全部印出 | HIT:`grep -n` 在 scripts/lumos 第 77607 行找到;`git show f5e8711f5:scripts/lumos` 同行也在 | 原有漏查(同族路徑修補沒掃到) | 折:改用同一份步驟字串 |
| c3 | 其餘份示範只寫 `--missing --part 2 > …`,前面缺指令本體,照抄跑不起來 | 席位引句錨定 | 未判定 | 折:其餘份示範寫成完整指令 |
| a1 | 同 c2(同一程式裡仲裁示範兩套寫法) | 同 c2 HIT | 原有漏查 | 折(與 c2 同修) |

正確性席發現 2 的引句原本引了沒改到的既有程式,退回原席改引快照裡步驟④那行(內容與等級未改),重存後全錨定,改由它當載體。
