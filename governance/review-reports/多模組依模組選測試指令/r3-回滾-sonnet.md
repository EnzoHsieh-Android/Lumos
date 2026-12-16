severity: minor

我沒有找到會讓退版後留下收拾不了的東西、舊紀錄被錯當有效佐證、或舊版讀新資料崩潰的問題。以下 4 條都是 minor。

我驗過、說法與程式相符的部分:
- **撤回指令**:`lumos loop escape --withdraw <token> --reason --withdrawn-by` 三個參數都必填。
- **修正關卡**:`cmd_loop_fix_check` 裡沒有呼叫 `_auto_escape`。
- **推送閘自動記漏網**:`_spec_gate_push_one` 對紅燈會自動記「推送閘擋下」,說法正確。
- **過濾探針快取**:保鮮期是 14 天,快取鍵是 `realpath|run_cmd|schema`,舊版查不到模組指令的鍵。
- **整套跑的假綠**:Kotlin 沒有 `_RAN_EVIDENCE` 條目,而 `{method}` 不在指令裡時探針直接放行,所以假綠說法成立。
- **舊帳本列**:兩個背書讀者都經 `_backing_valid_rows` 驗提交,只認同版本或純簿記增量,理由成立。
- **固定標記的去向**:`模組指令表:` 這串字沒有寫進規格閘留痕(只存測試名與計數)、治理帳(`bound-tests` 的 note 是固定句)或紅燈版素材(弱證據不收)。殺傷力帳本也不記 `detail`,舊版讀不到這串字。
- **升級方向**:全 repo 沒有任何既有程式或設定用過 `module_cmds` 這個鍵,所以「既有專案沒有表」成立。大小寫與建置檔檢查只在有表時才跑。

### F1 REVISIT 要數的「同名拒跑」次數,帳本裡查不到
severity: minor
blocking: 否;只影響日後回頭看的量測,不影響上線與退版。
- **spec 位置**:範圍 5 與最後一行 REVISIT 要回頭看「同名多模組、配方被拒」出現過幾次。
- **問題**:同名多模組的拒跑列是 `verdict: error`。`_kill_log_rows` 只寫 `note`(配方的備註)、`tail`,以及 `abort` 等三種判定的 `fail_excerpt`。`error` 列的 `detail`(列出模組資料夾的那句)沒寫進 `.kill-log.jsonl`。這種列也不帶 `module` 欄,因為它不屬於任何模組組。所以它和「配方漂移」「file 開不了」等其他 `error` 列無法區分。
- **重現**:讀 `_kill_err_all` 和 `_kill_log_rows`,即可確認 `detail` 不進帳。
- **後果**:REVISIT 的回頭條件無從量測。RETIRE-IF 只看 `module` 欄,不受影響。
引句:「REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 回頭看有表的專案裡」
引句:「綁的測試同名落在多個模組時那條配方 應 記成錯誤、訊息列出模組資料夾,其他配方照跑」
file: `scripts/lumos:32009`(`_kill_log_rows` 逐欄寫入,沒有 `detail`)
file: `scripts/lumos:29948`(`_KILL_EXCERPT_VERDICTS` 只含 `killed_unattributed`、`timed_out_weak`、`abort`)

### F2 〈回退〉要求「先找出消費專案並通知」,但沒有人或機制做得到
severity: minor
blocking: 否;措辭與說明不足,上線前就有的假綠沒有因此變壞。
- **spec 位置**:〈回退〉「設定」那一條的第二種情形。
- **問題**:程式裡沒有消費專案清單(grep 不到清單或 registry,`~/.lumos` 只有 `config.json`)。RETIRE-IF 自己也承認要人打開設定檔看。退版的人沒有辦法列出「平台 `run_cmd` 不帶 `{method}` 而且寫了表」的專案。漏掉的專案退版後會在高風險推送的合約測試閘靜默假綠。
- **兩個說法不完整**:
  - 這條只對高風險推送成立。低風險推送在 `_bound_tests_split_by_filterable` 就把這類測試延後給 CI,不會判綠。
  - 這條提的出口「回到每模組一個平台」,spec 的〈為什麼〉自己說模組數十個時不可行。
- **⚠ 交編排者**:要不要把這一步改成新版上線期間可機械留下的記號,由編排者決定。
引句:「退版前要先找出這種設定(平台 `run_cmd` 沒有 `{method}` 而且寫了表的消費專案),通知它們把平台指令改成帶 `{method}`」
file: `scripts/lumos:87471`(`_bound_tests_filter_probe` 在 `{method}` 不在指令裡時直接回「整套跑,不靠過濾」)
file: `scripts/lumos:88246`(`_bound_tests_split_by_filterable` 把「有設但沒有 `{method}`」的測試延後)

### F3 後半計劃的檔名只是猜的,到期動作也和〈回退〉最後一條的觸發條件不同
severity: minor
blocking: 否;只影響收尾提醒會不會準時出現。
- **spec 位置**:最後一行 REVISIT。
- **問題**:`when-file:` 寫死了 `Projects/多模組選擇點與人裁依模組選指令_計劃.md`。這個檔名只出現在這份 spec 裡,總路線與 Issue 都沒有指定。後半計劃若用別的名字,事件永遠不觸發。到期後的提醒會叫人改寫提示成「不支援」,但那時後半計劃其實已經存在。
- **兩個條件對不上**:〈回退〉最後一條的觸發條件是「後半計劃被否決」。REVISIT 的動作卻掛在「到期還沒出現」。兩者不是同一件事,沒有機器可查的連接。
- **查證**:`docs/lumos-toolchain-knowledge/Projects` 底下目前沒有這個檔名。
引句:「到期還沒出現:在總路線記原因,並照〈回退〉最後一條把提示改寫成」

### F4 〈不做〉第五條沒給使用者出口,「跟上線前相同」對用過繞法的專案不成立
severity: minor
blocking: 否;屬說明缺口,選擇點那道本來就會擋,不是新增的假綠。
- **spec 位置**:〈不做〉第五條。
- **等價性**:這句話等於「寫了表的專案在後半做完之前,推不了改到表內模組的行」。對沒用過繞法的專案,這確實和上線前一樣。
- **對用過繞法的專案不成立**:這些專案過去每個模組一個平台,選擇點能對各模組用各自的指令。照 spec 改成表、拿掉模組平台之後,選擇點會退回只用平台 `run_cmd`。改成表之後,選擇點只剩 `run_cmd`,所以對它們是退步。
- **出口沒寫**:現有程式的出口是每行放行。`_choice_kill_pick` 把放行過的行判成 `waived` 並跳過,對 `no_result` 的行同樣適用。spec 沒提這個出口。空窗期提示那句只說「不要為此改 run_cmd」,沒說該怎麼辦。
引句:「所以有表的專案在後半做完之前,改到表內模組的行在選擇點那一道會被擋(跟上線前相同,不是新增的)」
file: `scripts/lumos:93868`(`_choice_kill_pick`:`disp in ("waived", "killed")` 就略過)

最嚴重等級 minor,blocking 共 0 條。
