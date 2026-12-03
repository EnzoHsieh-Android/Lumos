severity: minor

審查範圍:r3-repair.patch 全部(我另外直接去讀 `scripts/lumos` 的 `_kill_merge_apply`、`_kt_sit_read_many`、`_kill_revert`、`_gov_choice_count_infect`)。r3-pack-code.patch 我沒有逐 hunk 讀完。治理帳、`--only` 等沒碰的路徑不在驗過範圍。

## C1 撤回 newline="" 後,「git 還原失敗改直接寫回」會把 CRLF 檔默默寫成 LF
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_KillCompileCore.restore`(修補後 `open(t, "w", encoding="utf-8")` 與 `_choice_file_text` 都改成文字模式)

- **失敗場景:** 目標檔是 CRLF,套壞法時被寫成 LF。還原時 `git checkout` 失敗(例如 index.lock),就進「直接寫回原文」的退路。這條退路用文字模式寫 `orig[t]`,位元組變成全 LF。
- **為何沒被擋住:** 比對也是文字模式(換行已正規化),所以判定「還原成功」,不丟 `_KillPrepAbort`。檔案位元組跟 HEAD 其實不同,但沒人發現。
- **影響範圍:** 改的是隔離樹,而且要 `git checkout` 失敗才會走到。我沒有端到端走過完整管線,所以降到 minor。
- **為何算新增:** `_kill_merge_apply` 只在 `git checkout` 成功時還原,沒有這條退路。
- **重現:** 我直接呼叫 `core.restore([f], {f: orig})`,工作目錄不是 git repo,讓 checkout 失敗。原檔位元組是 `b'a\r\nif (x === y) go()\r\nb\r\nc\rd\r\n'`。
- **修後(3f823069)結果:** 還原後位元組是 `b'a\nif (x === y) go()\nb\nc\nd\n'`,CRLF 和孤立 `\r` 都沒了,也沒丟例外。
- **修前(d9f43b1f)結果:** 沒有同一案例的結果。我這支腳本是用文字模式讀 `orig`,不貼合修前的 `newline=""` 讀法,修前的輸出不能當對照。
- **歸因:** 未判定。這是撤回 `newline=""` 後暴露的取捨,不是修補時才寫出的錯。
- **測試缺口:** `t_choice_infect_crlf_apply` 只走 `git checkout` 成功的還原,沒走過這條退路。
- **建議改法:** 退路要寫回位元組級原文,例如多讀一份 `rb` 位元組當還原依據,或退路改用 `newline=""` 寫回再比對。
- 引句:「with open(t, "w", encoding="utf-8") as fh:」

## 對照紀錄(不是發現)

**問題一:原問題(多行 old 在 CRLF 檔套不上)的修復效果**
- claim:多行 old 在 CRLF 檔現在套得上。
- 證據:新版 `t_choice_infect_crlf_apply` 用真實管線(`_choice_pick_iter`)產生身分,前置檢查確認 old 含 `\n` 不含 `\r`。
- 結果:`python3.14 scripts/test_lumos.py -k choice_infect` 得到 139 passed, 0 failed。
- 修前:我沒有另外跑修前版本。
- 引句:「`def _kt_sit_read_many`」那段把換行統一成 `\n`,所以文字模式讀檔才對得上。

**問題二:修補處的正常、錯誤與相鄰路徑是否仍成立**
- `git checkout` 成功的路徑沒問題:`git checkout` 還原成 HEAD 原位元組。
- 讀 HEAD 改用 `_lens_full_sha`:讀不到就算 HEAD 已變,路徑成立。
- 原樹對照組紅、寫檔圍欄的新測試都在上面那 139 筆裡通過。
- 小限制:`_kt_sit_read_many` 只把 `\r\n` 轉成 `\n`,孤立 `\r` 不動;文字模式讀檔會把孤立 `\r` 也轉成 `\n`。含孤立 `\r` 的檔,身分 old 會套不上,但它是歸成保守的「重疊/套不上」,我想不出實際輸入,不另列 finding。

**問題三:新發現案例在修前、修後的結果**
- C1 的修前結果未判定,見上。

**嫌疑太多改歸「套不上」(新舊互讀)**
- 類別不存進事件,`_gov_choice_count_infect` 讀的時候才用 `_CHOICE_INFECT_WHY.get(why, "套不上")` 查表。
- 舊帳裡的「嫌疑太多」事件,新版統計時會整批算成「套不上」,不是靜默漏算。
- 未知原因本來就預設「套不上」,兩邊一致,所以不是 bug。
- 這批功能還在這條分支上、沒有已發佈的帳,所以影響很小。
- 引句:「`**dict.fromkeys(("觀測式編不過", "嫌疑太多", "觀測式沒套上"`」

**圖譜鏡頭與角色卡**
- 後端卡 be-api-compat:沒有對外 API 欄位或預設值改動。
- 後端卡 be-authz:沒有端點。
- 這次沒有固定席節點,所以沒有逐條必答的項目。

最嚴重 severity:minor;blocking 共 0 條
