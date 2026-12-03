severity: minor

鎖檔 `…601fb262….json.warming` 不存在,沒有要處理的鎖,照派工詞審查。

## G1 測試 docstring 還寫著舊分類,跟同一支測試的斷言相反
severity: minor
blocking: 否
file: `scripts/test_lumos.py`,`t_choice_infect_too_many_suspects` 的 docstring(r3-repair.patch 該 hunk 的 context 行)
失敗場景:這輪把「嫌疑太多」從「時間與環境」改歸「套不上」。函式裡的斷言已改成 `== "套不上"`,docstring 第一行仍寫「時間與環境類,不算進 RETIRE-IF 的套不上」。讀測試的人照 docstring 做會把分類改回去,然後被自己這支測試擋下。
重現:我只靠讀 r3-repair.patch 和 `git show 1e219a35…:scripts/test_lumos.py` 對照發現,沒有跑測試。
建議改法:docstring 改成「套不上類,要算進 RETIRE-IF 的分母」。計劃筆記與 `Systems/guard-kill.md` 的對應段落這輪已經改過,只有這支測試漏掉。
歸因:有證據的修復回歸。docstring 在修前(d9f43b1f)是對的,修後才不一致。查證:`git show 1e219a35…:scripts/test_lumos.py | sed -n 157963,157970p` 可見 docstring 與斷言並排矛盾。
引句:「(時間與環境類,不算進 RETIRE-IF 的套不上),不逐個單獨編。」

## G2 `_KillCompileCore` 改成文字模式後,還原比對看不出位元組(CRLF 行尾)不同
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_file_text` 與 `_KillCompileCore.restore`(r3-repair.patch 約 30160 到 30180 行區段)
失敗場景:`restore` 在 `git checkout` 失敗後會直接把 `orig[t]` 寫回,再用 `_choice_file_text(t) != orig[t]` 驗證。兩邊現在都走文字模式,CRLF 會被正規化成 `\n`。CRLF 檔被寫回成純 LF,內容比對照樣過,不會丟 `_KillPrepAbort`。隔離樹裡該檔位元組跟 HEAD 不同,git 會看到它被改過。撤回前的 `newline=""` 版本會擋下這個差異。
影響範圍小:只在 `git checkout` 還原失敗時出現,而且只在隔離樹。文字模式讀寫是 `_kill_merge_apply` 既有的慣例,r1 之前也是這樣。
重現:未能重現。我沒有造出 checkout 失敗的環境。本席也沒能把 `t_choice_infect_crlf_apply` 的翻紅實驗跑起來:我把 `scripts/lumos` 與 `scripts/test_lumos.py` 取到臨時目錄,但缺 `skills/kotlin-idioms/checks-catalog.md`,測試以 EXCEPTION 結束。
歸因:未判定。修前(newline="")與修後行為不同是從 diff 讀出來的,沒有兩版實跑證據。
建議改法:要補的話,在 `restore` 的直接寫回分支後,用 `newline=""` 讀位元組再比一次。或者在計劃裡記下「文字模式下還原比對只保證換行正規化後相等」。
引句:「    with open(t, "w", encoding="utf-8") as fh:」

## 修補鏡頭三問
1. **原問題修復效果**:這輪撤回 r1 的 `newline=""`,前提是真實管線的身分 `old` 已換行正規化成 `\n`。我讀到的證據支持這個前提:
   - `_kt_sit_read_many` 的 docstring 寫「換行統一成 \n」,用的是 `_kt_sit_read_many` 的 docstring。
   - `choice-points` 的 `text` 就是它回傳的值,即 `scripts/lumos` 約 80696 行 `texts = _kt_sit_read_many(...)`。
   - 新測試 `t_choice_infect_crlf_apply` 走真實的 `_choice_pick_iter` 取壞法。
   
   前提成立,但我沒有實跑修前與修後兩版比對,所以修復效果只算讀碼確認。
2. **相鄰路徑**:
   - `_infect_head_moved` 改用 `_lens_full_sha(rr, "HEAD")`,內部是 `rev-parse --verify -q HEAD^{commit}`。無提交、讀不到時回 None,`not now` 為真,仍判為 HEAD 已變,語意維持。
   - 「嫌疑太多」改歸「套不上」,其他消費者是 `_gov_choice_count_infect`(未知原因預設「套不上」)與 `_CHOICE_INFECT_WHY` 表本身,沒有其他硬編碼分類。計劃與 guard-kill 筆記已同步,只有 G1 的測試 docstring 漏掉。
   - 未驗:lone `\r` 行尾。`_kt_sit_read_many` 只認 `\r\n`,文字模式則會把單獨的 `\r` 也轉成 `\n`,兩邊對不上。這是極罕見輸入,我沒實測,所以不列為 finding。
3. **同一案例修前與修後**:CRLF 檔加多行 `old` 的案例,依 diff 推論修前(`newline=""`)套不上,修後可以套上。這是讀碼推論,沒有實跑證據。

最嚴重 severity:minor;blocking 共 0 條

收尾刪除指令已跑,臨時目錄已清,另外清掉我跑測試時留在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下的三份 `gctl-run-*` 暫存現場。
