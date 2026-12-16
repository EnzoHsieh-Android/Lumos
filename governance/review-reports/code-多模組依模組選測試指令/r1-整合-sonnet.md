severity: minor

這一包文件逐句對過程式,沒有 major。結論先講:兩份 README、技能參考檔新增的整節、Systems 各篇新增的 WHY 與表,所講的行為都和 `scripts/lumos` 對得上。下面兩條是對不上的地方。

我做過的驗證:
- 用 `load_platforms` 載入參考檔的範例 JSON,表正常載入、沒有錯誤。
- 把「寫表的規矩」逐條造錯跑過:大小寫、上層資料夾、冒號、重複鍵、空值、沒有 `run_cmd`、非 Gradle profile,每一條的訊息都和文件一致。
- 十支改過的筆記與計劃都跑過 `lumos lint`,0 問題。
- 文件裡綁的 `[test:]` 名稱在 `scripts/test_lumos.py` 都存在,新增筆記的 `[[連結]]` 指到的節點都在。`t_platform_cmd_key` 確實驗人裁的提示常數與 `_situation_rule_module_gap`,不是空綁。
- `-k readme` 的測試 9 條全過。
- 同步清單十二項都找得到改動。參考檔的兩處(壞法與指令那一項、`platforms` 多平台那段)都補了,〈回退〉要求的退版自查也有照寫。
- 其餘對照結果:兩份 README 講的是同一件事。lint-waive 的「不適用:」加十個實字,對得上 `_CHOICE_WAIVE_LABELS` 與 `_CHOICE_WAIVE_MIN=10`。同名測試取最差的順序(紅、證不出、沒指令、綠)與 `_BT_VERDICT_RANK` 一致。

### i1 回頭條件綁錯事件:寫「第一批後半做完」,條件卻是整份總路線 done
文件有四處 `REVISIT` 寫成「第一批後半(選擇點與人裁依模組換指令)做完之後」要拿掉空窗期的說明和程式。這四處是 test-profile-multiplatform、guard-kill、棧別提問表態閘,加上計劃自己的第三行。機器條件卻是 `[when-status:Projects/Android多模組支援總路線_計劃=done]`。

總路線的 `RETIRE-IF`(`Projects/Android多模組支援總路線_計劃.md` 第 49 行)要求「六批都完成、而且第零批語料連續 12 週沒有新增認不得的列」才改 done。後半一做完,這個條件不會成立。實際上只剩 `[by:2027-01-31]` 的日期在擋。

具體情境:後半在 2026-12 底做完,但總路線仍是 `doing`。到 2027-01-31 之前,「選擇點與人裁還不依模組換指令」那些說明,加上人裁的兩句提示常數,都不會被點名。這段時間照文件做的人會被誤導,以為還不能改成表。

引句:「REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-01-31] 第一批後半(選擇點與人裁依模組換指令)做完之後,刪掉〈哪些路還不依模組換指令〉這一小節」
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:49`

### i2 S9 驗收條款沒有交付,〈實作紀錄〉也沒交代,〈回退〉卻當它已存在
S9 要求在實驗專案實跑兩道指令、寫成驗證紀錄,並用 `plan_refs` 連回本計劃。這份 diff 沒有新增任何 Verification 筆記。

`lumos spec-trace` 只把 S9 列為「靠人」,沒擋。〈實作紀錄〉只交代了 S8 十二項同步,對 S9 一個字都沒有,計劃 status 也還是 `doing`。

〈回退〉卻寫「S9 的驗證紀錄不會被 revert 帶走」,把它當成已存在。Issue 的〈什麼條件算修好〉標「已達成」,依據只是假專案的單元測試,沒有實驗專案實跑的紀錄。三個月後接手的人會找一份不存在的驗證紀錄,也分不出 S9 是做了漏記,還是沒做。

引句:「[S9] 當實驗專案寫好模組指令表時,合約測試閘對四個模組各一支綁定測試 應 全綠」
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md`(`lumos spec-trace` 輸出 `[S9] 靠人`;`docs/lumos-toolchain-knowledge/Verification/` 下沒有以本計劃為 `plan_refs` 的新紀錄)

### 固定席筆記逐條判定
這次機器沒附固定席節點(鏡頭計算超時),沒有逐條可答。我自己對照過這份 diff 牽連到的既有節點:
- `Systems/gradle模組認法`:沒有違反。它只回答「這支檔屬於哪個模組」,`_gradle_module_candidate` 抽出 `_gradle_build_dirs_fs` 後行為不變,文件也寫明不讀表。
- `Systems/bound-tests-gate`、`Systems/guard-kill`:沒有違反。沒有表的專案,判定、輸出、帳本列都不變,程式在 `table` 為空時直接回 `[(None, run_cmd, False, ())]` 且不讀檔,文件這樣寫是對的。
- `Systems/棧別提問表態閘`:沒有違反。人裁提示只在判定是基準不綠(`abort`)時才換,文件也這樣寫。

共 2 條,blocking 0 條,max severity minor
