severity: clean

這一輪沒有發現。三問、本案特定鏡頭與已驗範圍如下。

**鏡頭 4:排序前後是不是同一個(正向主張)**
- claim:`_situation_rule_clause_lines` 取的行跟舊版 `_situation_rule_clause_line` 一樣。同編號重複定義或被遮蔽的不收,編號不重複就取第一個。
- 讀碼推演:新舊兩版都是「跳過 duplicate、shadowed,取第一筆符合的列」。行號超出檔尾時兩版都回 None。同分仍照條款號排,排序鍵沒動。
- input:修後版 9c26790 的 `scripts/lumos`,計劃含 `S1` 重複定義、`S2`。
- expected:`S1` 取不到行、`S2` 取得到。
- 修後實跑:`_situation_rule_clause_lines(t)` 回 `{'S2': …}`,`_situation_rule_clause_line(t,'S1')` 回 None。`_situation_rule_rank(t,['S1','S2'],'當丙 系統 做丙')` 回 `['S2','S1']`。重複定義的 S1 沒有行文字,得 0 分,排在後面。
- 修前:我沒有另跑修前版,只靠讀碼比對舊 helper 的邏輯。能不能比較、歸因都是未判定;沒看到行為差異。
- 讀寫界線:我沒讀 `_situation_rule_clause_line` 其他呼叫端的行為。

**鏡頭 4:拿掉 `parent_cands` 後有沒有人還在讀**
- 命令:`git grep parent_cands 9c26790 -- scripts/lumos`。
- 結果:剩下 `_GOV_FIELD_TYPES` 的字串型別登記、`_situation_rule_event_sub` 的寫入,以及 `_situation_rule_point_parent` 的回傳與文件字串。`_gov_row` 與 `--stats` 的讀端沒有任何地方還讀它。原始帳裡該欄仍在,所以舊帳與新帳都讀得動。
- 修前:在 604e032 時只有 `_gov_row` 把它帶進 row。我沒找到有程式取用那個值。修前實跑沒做。
- 測試:`-k gov_situation` 在修後版 15 案全綠。

**修補宣稱補上的案例**
- `-k situation_rule_rank`:修後 7 案綠。含長條款扣分,以及 200 條只讀一次(`calls == 1`)。
- `-k parent_list_edges`:修後 6 案綠。
- `-k choice_cov_partial`:修後 9 案綠。
- `-k kill_measure_singles_partial`:修後 6 案綠。這一組含剛好一半的案例。
- `_situation_rule_src_same`:最外層 try/except 回 False,所以讀 git 丟例外判成「變了」。S1 ⑪(讀不到的提交)、⑫(短碼)、⑬(丟例外)都走得到那些分支。
- 以上測試是在我自己的修後版複本裡跑的。修前版沒有逐案對跑,「修前紅」的證據沒有,歸因是未判定。

**未判定與未驗**
- `-k parent_csharp`:我的複本只用 `git archive` 取了 `scripts/`,缺 `configs/` 的規則包自檢程式,所以修後版、修前版都以「找不到 Kotlin 規則包自檢程式」失敗。這是我的環境問題,不是程式的問題。C# 範圍事件帶 `parent_cands == "ok"` 這個修補宣稱沒驗到。
- `-k parent_reach_tests_changed` 沒有單獨跑通,其中 S1 ⑪⑫⑬ 只靠讀碼確認。
- 沒測 `lumos gov --stats` 在真實帳上的輸出,只確認讀端沒有取用 `parent_cands`。
- 沒審的檔案:`docs/.governance-log.jsonl`、`governance/anchor-baseline.json` 是工具留痕。

最高嚴重度:clean
