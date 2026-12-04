severity: minor

審查結果:這輪修補沒找到 blocking 級問題,只有一條 minor。-k honest 子集跑完 90 個案例全過。

1. 紅燈版內嵌測試路徑的錯誤訊息仍寫死 .kt 或 .java
severity: minor
blocking: 否
引句:「(要 repo 相對的 .kt 或 .java)」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:58060-58061`
失敗場景:這輪把副檔名判斷改成讀 `_TG_SRC_EXTS`,但訊息字面沒跟著改。日後常數加入 .cs 後,拿 .rs 之類的路徑會被擋,訊息卻說「要 .kt 或 .java」,會誤導使用者。現況常數只有 .kt 和 .java,所以目前訊息是對的。
歸因:有證據的修復回歸。修前該行判斷是字面 (".kt", ".java"),訊息與判斷一致;修後只換了判斷,訊息沒換。查證命令:`git -C /Users/enzo/harness/lumos-csharp-port show 40a011ec5515c87ea256583d0712340c29859938:scripts/lumos | grep -n '要 repo 相對的 .kt'`,與修前版本 `dc25635b` 對照。

圖譜鏡頭:派工詞說鏡頭計算超時、沒有附固定席節點,所以這項我沒有逐條判固定席。檔尾「這次新增的殘留」那題也因此沒有答案可答。

三問答覆:

1. 原問題的修復效果有什麼行為證據?
   - `t_honest_unseen_step_edges` 新增了「分支頂端已在主線、帶明確範圍」的案例,以及 `choice.skip_dirs` 的案例,兩個都過。
   - 另一個新案例斷言 skip_dirs 底下的 .cs 不進選擇點那格,但仍進作弊比對那格。
   - `t_honest_test_guard_unseen_list_capped` 補上剛好 20 支不印「另 N 支」的案例,並釘住上限就是 20。
   - `t_honest_tg_rb_entry_reads_src_exts` 驗證換 `_TG_SRC_EXTS` 後判斷跟著變。
   - 這些案例都在 -k honest 的 90 個裡通過。

2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?
   - 改用 `_git_timeout` 之後,沒有截止時間時仍是 20 秒上限,與修前行為相同。
   - 有截止時間時,剩餘秒數取 20 與剩餘預算的較小者。`_UNSEEN_BUDGET` 也是 20.0,所以這個上限沒有造成新的提早逾時。
   - `_sc_numstat` 沒有截止時間時仍不設逾時。
   - `_sc_numstat` 只有兩個呼叫端(約 17296 與 85473 行),都沒帶 deadline,所以行為不變。
   - `_unseen_choice_lines` 去掉 rr 參數後,全 repo 只剩一個呼叫端(約 81772 行),已同步改成單參數。
   - `disarm_unseen()` 取代原本直接設 `on_ok = None`。搜尋後 `scripts/lumos` 裡沒有其他直接寫 `on_ok` 的地方。

3. 新發現的案例在修前、修後各是什麼結果?
   - 上面那條 minor:修前判斷與訊息一致,修後判斷改讀 `_TG_SRC_EXTS`、訊息仍寫死。
   - 目前常數沒有變動,所以表面上沒有可見差異。

未驗範圍:
- 沒有對修補做逐條變異翻紅。
- 沒有跑 pre-push 掛鉤轉印的端對端流程,只看測試過了。
- 計劃、圖譜筆記與 `governance/anchor-baseline.json` 的同步內容,我只掃過 diff,沒有逐字核對。

總結:最高 minor,共 1 條,blocking 0 條
