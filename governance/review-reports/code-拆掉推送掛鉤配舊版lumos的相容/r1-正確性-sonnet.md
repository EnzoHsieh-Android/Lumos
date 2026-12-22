severity: minor

我逐 hunk 讀完整份 diff,也在臨時目錄實跑了 `hook-api` 和 `push-summary`。握手判讀、逐 ref 九道閘的記帳、N 與 M 的計數都沒找到 major 以上的錯。只有兩條 minor。

**1. 擋下檔讀不到或沒有四欄行時,沒擋下那一行寫成「12 道閘沒有擋下(沒擋 0)」**
- 路徑:掛鉤寫檔失敗(磁碟滿、暫存目錄被刪),`pp_record_gate` 的寫入錯誤被靜默吞掉。接著 `push-summary --count 0` 讀到空檔,`any4` 為 False,`status = []`,走到 `_push_summary_quiet_line`。
- 輸出:`len(status) or len(_PUSH_GATES)` 退回 12,`missing` 也是空的,所以不會列「沒留下結果」。
- 重現:`push-summary --blocks-file /nonexistent --count 0 --refs 1` 印出 `全套測試之前 12 道閘沒有擋下(沒擋 0)`。
- 差別:有擋下的路徑在同樣情況會把 12 道閘全列成「? 沒留下結果」,沒擋下這條卻沒有。
- 影響:只是顯示誤導。擋不擋只看掛鉤記憶體裡的純量,不受影響。

引句:「    return f"全套測試之前 {len(status) or len(_PUSH_GATES)} 道閘沒有擋下({inner})"」

severity: minor
blocking: 否
依據: file: `scripts/lumos:_push_summary_quiet_line(r1-pack-code.patch 第 978 行)`

**2. 握手版本號超過 9 位數時,說成「版本對不上」**
- 輸入:`LUMOS-HOOK-API: 1234567890`(10 位數)。regex 是 `{1,9}`,所以不吻合,判成 `_ha_ok=0`,rc 為 0,走「版本對不上」那句。
- 實際:這個數字比掛鉤要求的還新,說法不對。
- 重現:用 `/bin/bash` 實測,10 位數是 `nomatch`,`007` 會正確變成 7。
- 範圍:`_HOOK_API_VERSION` 是程式碼常數,現實不會到這個值。我只確認它不會溢位或誤放行,錯也是往擋下那邊錯。

引句:「if [[ "$ha_rc" -eq 0 && "$_ha_first" =~ ^LUMOS-HOOK-API:\ ([0-9]{1,9})$ ]]; then」

severity: minor
blocking: 否
依據: file: `scripts/hooks/pre-push:握手判讀(r1-pack-code.patch 第 202 行)`

**逐項核對**
- **握手**
  - rc 0 且第一行吻合才放行。
  - rc 0 或 2 但格式不對、空輸出、版本太小,都走「版本對不上」。
  - 其他非零走「lumos 跑不起來」。
  - 128 以上由 `pp_stop_if_signaled` 停下。
  - `\r` 用 `tr -d '\r'` 去掉,只取第一行。
  - 握手在 `_PP_TMP` 建立之前,擋下時沒有暫存檔要收。
- **逐 ref 九道閘各恰好一筆**
  - 空樹算不出:九道各記 skipped,再 `continue`。
  - `_hrange` 為空:home 與 note-shape 各記 skipped。
  - spec-gate 沒有知識庫:記 skipped。
  - code-loop 分支路徑:rc 1 記 blocked(每種類一筆,至少一筆)、rc 0 記 passed、其他記 skipped。
  - code-loop 標籤路徑:記 blocked 或 passed。
  - drift、room-guard、secret-scan、contract-diff、reread:各是 blocked、skipped、passed 三擇一。
  - 推送行全是刪除,或手動跑沒有標準輸入:`_PP_NREFS` 為 0,九道各記 skipped,ref 寫 `-`。
  - 刪除行沒有 `continue` 之外的路徑,不會重複記。
- **push-summary 計數**
  - N 取 `max(count, blocked 行數)`。
  - M、`lost`、帳的閘名清單都只數 blocked。
  - 同一閘在多個 ref 上取最重結果:擋 > 沒檢查 > 沒擋。已實跑確認,某閘在 ref a 擋下時不會重複出現在「其他閘」。
  - 全是三欄的舊檔:`any4` 為 False,不印「其他閘」,代碼審句子原樣印。
  - 四欄的 code-loop 行:空字串、`?` 或表上沒有的種類,換成通用句。
  - 行尾的 `\r` 被 `.strip()` 吃掉。
- **新舊互讀**
  - 舊掛鉤配新 lumos:只吃三欄,翻譯與其他閘都不啟動,相容。
  - 新掛鉤配舊 lumos:握手回 2,整次擋下、不寫檔、不叫彙總。
- **寫一半被中斷**
  - 寫入錯誤整組靜默,擋不擋只看記憶體純量,所以不會把擋下變成放行。
  - 被訊號殺掉,`push-summary` 被加進 `pp_stop_if_signaled`,不會往下跑全套。
- **時間**:沒有時間判斷,無。
- **測試**:派工說測試另有別席看,我沒審 `scripts/test_lumos.py`。

**圖譜鏡頭**
- 這次派工沒附固定席筆記(鏡頭計算超時),也沒有「這次新增的殘留」段,所以沒有節點可逐條判。
- 我只依 diff 內提到的合約判斷:代碼審擋下句子搬進 `_CL_KIND_SAY`、閘名中文只在 `_PUSH_GATES`,都與掛鉤內的「中斷就停」清單一致,沒看到互相矛盾。

**角色鏡頭**:這次改動沒有前端或後端角色卡,略過。

總結:max severity = minor
