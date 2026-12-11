severity: minor

整份已對照鄰居讀過。三問的結論都是「結構對得上鄰居」:沒有設計明文要引入第二套原子寫入、第二套路徑檢查,也沒有跨層直呼。找到的 6 條都是 minor,全部不擋。

**逐問結論**
- 第 1 問(分層與依賴方向):已讀,結構無發現,只有 C1 一個層次細節。
  - 快照純讀收在共用的一支,`_prov_read` 與回放完整性檢查都叫它。對照:`scripts/lumos:41308`(`_prov_read`)、`scripts/lumos:1511`(回放 ② 現況)。
  - 資安席一步改叫 `_prov_read`,有先例:`scripts/lumos:41481` 的 `_report_reader` 也直接用。
  - 讀帳走 `_canary_ledger_scan`(`scripts/lumos:23993`),分輪走 `_disposal_round_groups`(`scripts/lumos:41362`)。
  - 判定檔讀法抽自 `_codeloop_pass_read_verdict`(`scripts/lumos:79818`)。
  - 路徑片段從 `_spec_freeze_out_path`(`scripts/lumos:79329`)抽輔助。
  - 子指令登記三處(add_parser `scripts/lumos:93683` 一帶、分派 `scripts/lumos:95168` 一帶、說明表 `scripts/lumos:93097` 一帶)都對得上。
- 第 2 問(命名與錯誤處理):有 C2、C3、C6。
  - 常數命名 `_EVIDENCE_XZ_OUT_MAX`、`_CANARY_EVIDENCE_SOFT_CAP_BYTES` 照鄰居(`scripts/lumos:23812`、`scripts/lumos:650`),無發現。
  - 狀態值只用 ok、mismatch、unreadable,加上 `_prov_read` 原有的 missing,沒有新增,無發現。
- 第 3 問(第二種做法):有 C4、C5。
  - 原子寫入、路徑檢查、讀帳、判定檔讀取都重用既有函式,無發現。
  - 兩種路徑檢查並用(`_spec_freeze_out_path` 與 `_repo_path_unsafe`),各有理由,而且兩支都是既有的。
- 記帳提醒節:已讀,無發現。印在記帳成功之後、不寫帳上欄位,跟鄰居 `scripts/lumos:21028` 的位置與欄位不同,但〈做法〉有寫取捨理由,屬明文取捨。

### C1 讀取輔助自己印標準錯誤,跟鄰居「讀函式只回狀態、由呼叫端印」不一樣
severity: minor
blocking: 否
引句:「匯入失敗(少數自編的 Python 沒帶 liblzma)回讀不到,並在標準錯誤印一行」
- 鄰居:`_prov_read` / `_prov_check`(`scripts/lumos:41308`、`scripts/lumos:41323`)不印任何字,訊息都由各呼叫端的 `[disposal]` 行印。
- 照字面實作,缺 lzma 的環境下,處置閘每筆引用壓縮快照的帳列都會各印一行;S5 要求的處置閘輸出逐字相同在缺 lzma 時也對不上。
- 判斷:這是讀取層直接輸出,跟既有分層不同。

### C2 離開碼切法跟鄰居不同:處理時出錯回 1,多檔時 1 優先於 2
severity: minor
blocking: 否
引句:「總離開碼:有任何一個 rc1 就回 1,否則有任何一個 rc2 就回 2,否則 0」
- 鄰居:`spec-freeze` 連建提交失敗(git_failed)都是 rc2(見 `cmd_spec_freeze` 說明,`scripts/lumos:79464`)。
- 鄰居:`cmd_loop_compress` 讀不到檔也是 rc2(`scripts/lumos:22234`)。
- 鄰居:`loop replay` 的 rc1 專指「判定紅」(`scripts/lumos:1306` 一帶說明)。
- 這支指令把 rc1 當「已動手但失敗」、並定下 rc1 蓋過 rc2 的多檔彙總規則,loop 子指令裡沒有先例。
- 結構上說得通(〈做法〉有講理由),但這是新的離開碼慣例。

### C3 刪原檔的指令是 loop 子指令裡唯一不寫治理帳的寫入類
severity: minor
blocking: 否
引句:「壓縮指令本身不是閘,刪原檔前的指紋比對就是它的留痕」
- 鄰居:`loop rewrite` 呼叫 `_loop_gov_mark(env, ..., "rewrite", ...)`(`scripts/lumos:1585`)。
- 鄰居:`replay --freeze` 重凍會寫 `replay-refreeze`(`scripts/lumos:1485` 一帶)。
- 鄰居:`loop escape` 也記帳。
- 這支指令會不可逆地刪檔,卻不留事件。
- ⚠ 設計有講理由(可從壓縮檔無損解回),我判不準算不算「跟鄰居不一致」,交編排者定。

### C4 〈做法〉重用 `_write_refusal_reason`,超出它自己文件寫明的適用範圍
severity: minor
blocking: 否
引句:「原檔過 `_write_refusal_reason`(不是符號連結、是一般檔、沒有多重硬連結),不過就拒絕」
- 該函式的說明寫「筆記與簽核帳的換檔／追加寫入共用(其他帳檔各有自己的守衛,不在此列)」(`scripts/lumos:34974`)。
- 行為上適用(lstat 一次判完),但〈範圍〉沒列出要同步改那段說明文字。
- 不改的話,說明會跟用法脫節。

### C5 一份解壓判法在規格裡有兩份實作:讀側與回退腳本
severity: minor
blocking: 否
引句:「這段跟讀側用同一種判法(只收 xz 容器、有記憶體與輸出上限、要走到串流結尾、不准多餘資料)」
- 回退腳本是手抄一份迴圈,19 條條款裡沒有任何一條綁它的行為。
- 讀側日後調整判法(例如改塊大小或不再接受某種串流)時,腳本不會跟著動。
- 專案鄰居是「同一種規則只有一份」的做法(例如 `scripts/lumos:61911` 說明的 `_repo_path_unsafe`)。
- 另外,落盤的 fsync 另寫在指令自己那一步,不併進 `_write_bytes_atomic`。〈不做〉有明講原因(引句:「不另寫第二套原子寫入、不改 `_write_bytes_atomic`(落盤由壓縮指令自己那一步做)」),我判不是第二套,只是旁邊多一步,不列為發現。

### C6 訊息出口沒指明走既有的單一出口
severity: minor
blocking: 否
引句:「訊息裡的檔名與帳上字串一律過 `_out_clean`。」
- 規格只寫過 `_out_clean`,沒寫擋下訊息的前綴與輸出管道。
- 鄰居拒絕類訊息是 stderr 加「擋下:」前綴,例如 `_say_block`(`scripts/lumos:22935` 一帶)、`cmd_loop_rewrite`、`cmd_loop_compress`。
- 新增的共用解壓、判定檔純讀、取片段輔助三支函式也沒給名字。
- 這是命名與印法的小漏洞,實作時照鄰居補即可。

總結:最高等級 minor,blocking 0 條。
