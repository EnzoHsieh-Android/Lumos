severity: minor

這包是測試檔的改動(r1-pack-tests.patch,1146 行),我逐 hunk 讀完。測試造的 repo 形狀大多貼近真實:pre-push stdin 四欄、SHA-256 空樹、`@{push}` 解到 fork 或別的分支、刪除 ref、標籤。我只找到一條 minor,圖譜鏡頭見文末。

### F1 證據行號平移的邊界沒有測試守住
severity: minor
blocking: 否

file: `scripts/lumos:_kt_sit_shift_evidence`(被測的兩條範圍判斷 `lo <= ln <= hi` 與 `start <= new <= end`)

引句:「check("④對照:材料起點差 12、平移後 67 在新段內 → 平移、不加 note", r.get("evidence") == "a.kt:67" and "note" not in r, str(r))」

具體改壞:把兩條範圍判斷都改成嚴格不等式(`lo < ln < hi`、`start < new < end`),執行 `python3.14 scripts/test_lumos.py -k kt_sit_carry` 仍是 11 passed, 0 failed。
- 「平移」的所有案例(②、②b、③、④)用的行號都離邊界至少 2 行(20、75、77、67、55),「證據剛好在材料第一行或最後一行、平移後剛好在新段第一行或最後一行」沒有任何一條。
- 新段第一行(`start`)就是命中窗的第一行,是最常見的證據位置。改壞後這個證據會被清空並要求重填,而且沒有任何測試變紅。
- 影響只是多一次重填,不會放行錯的答案,所以我判 minor。
- 重現:在 `scripts/lumos` 的 `_kt_sit_shift_evidence` 套用上述兩處改動後跑 `-k kt_sit_carry`,上面是實測輸出。

補測建議(實作者要補測時用):在 `t_kt_sit_carry_clears_unknown_where` 加兩例。證據 40 與 60,對應舊材料 30-70、新段 52-72、位移 12,預期分別平移成 52 與 72,不加 note。

### 看過、判不成 finding 的形狀
- **推送閘變鬆的各形狀**:
  - 遠端舊值找不到時的退回,由 `t_prepush_incremental_main_merge_start` ② 守住,斷言是不問 push-range、起點為空樹;去掉 hook 裡 `git cat-file -e` 那道判斷,這條會紅。
  - 合過主線再推、推 main 本身,以及分支自己也新增高風險檔(仍擋)都有案例。
  - 刪除 ref 在 hook 的兩個迴圈都先被 `_lsha == _ZERO` 跳過(`scripts/hooks/pre-push:201` 附近),不會進 push-range。
  - 標籤不進 `pp_block_range_for`(開頭先判 `refs/heads/*`)。
- **hook 層沒有專案測試的形狀(都不構成 finding)**:
  - force-push 後遠端舊值本機找得到,且舊值不是新頂端的祖先。
  - 分離 HEAD。
  - 只有 develop 的 repo。
  - 一次推多個 ref。
  - 我只讀 diff 與 hook 原始碼,沒有對這幾種形狀逐一跑 hook,所以沒有「掛鉤實測不會變鬆」的結論。
- **推送範圍的單元測試**:這幾種在 `t_codeloop_check_local_range_matches_push` 的範圍單元層有覆蓋(合過主線、增量、在主線上沒遠端、上游設成 origin/main 並搭配 push.default=upstream、pushRemote 指到 fork、本機 main 領先遠端、SHA-256、頂端已在主線),各自對照 git 直接查到的提交。
- **遞迴**:`_FO_WRAP` 用 `sys.executable` 直接跑真的 lumos、記錄寫在 `.git/fo-argv.log`,不會叫回 git 掛鉤,沒有遞迴風險。
- **作者自報的兩點**:「本機 check 從空樹算」對應 `t_codeloop_govlog_with_docs`、`t_codeloop_pass_requires_clean_mechanical` 的 ⑤ 與 `t_codeloop_check_local_range_matches_push` ③,測試已跟著改,是一致的。後備盲判票的合併由 ⑥ 案例守住。

### 圖譜鏡頭
本次沒附固定席筆記(鏡頭計算超時)。依派工詞,備援段不要求逐條答。這包只改測試,沒有動筆記或合約行,我不判任何節點「被破壞」,也無法對節點逐條作答。

總結:整份最高等級同檔首那一行
