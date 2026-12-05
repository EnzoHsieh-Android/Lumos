severity: clean

我把「程式包」那份 diff 逐 hunk 讀完。主程式、規則包、測試總檔和型錄都是拿 `0596675213` 的真檔案對上下文查的。沒找到會做出錯行為、破壞合約或損壞資料的洞,所以沒有 blocker 或 major finding。

**本案四個特定鏡頭**

① **choice-layer 模式互斥表。**
- 我把 `_CHOICE_LAYER_READS` 四個模式逐格對照計劃〈做法〉1 的表,四格都一致。
- 主模式先後(撤回、取份、出材料、記判讀)與現行 `cmd_choice_layer` 的先後相同。
- 我走了這幾個輸入,結果都對:
  - 結果檔加 `--part 1` 或 `--part 0`:主模式是取份,印「--part 是印材料用」。
  - `--withdraw` 加 `--part`:印「撤回不用 --part」。
  - `--template` 加 `--reason`:印「出材料不用 --reason」。
  - 單給 `--list`、`--reason` 或 `--redo`、沒有任何模式時:回 None,走原本的用法提示。
- 訊息組裝裡,「結果檔」那條路已把模式開關濾掉,`say` 不會是空字串。
- 取份加 `--diff`、`--branch`、`--redo` 的 stderr 提示條件,以及 `--part` 與 `--template` 並用不擋,都符合計劃。
- 手冊 `commands/06` 與 `lumos-code-loop` 裡出現的 choice-layer 下法,全部不會被新規則擋。

② **`_choice_kill_judge` 多回一個元素。**
- 真檔案裡唯一的呼叫端是 `_ChoiceKillRun.finish`,它已改成解 6 個。
- 測試檔裡其他 5 處(`t_choice_kill_no_result` 與三處 `_choice_kill_judge(...)`)用索引讀,不受影響。
- 帳上逾時 reason 的冒號前段等於 `_CHOICE_TIMEOUT_WHY`。治理帳統計用 ASCII 冒號切(`18764` 一帶),新字串沒有混進全形冒號。
- 程式裡沒有任何地方比對舊的「測試掛住」字串,只剩註解。舊帳的「測試掛住」照舊統計成另一個鍵。

③ **優先候選與既有處置。**
- `_choice_pick_iter` 只在 ROR、`pref` 在候選裡、且 `pref != cands[0]` 時才檢查換上去是否唯一。邊界候選帶不出唯一就整列照舊打亂,行為與計劃一致。
- `pref == cands[0]` 且帶不出唯一時,行會變 not_unique。這跟改之前同一行挑到 `cands[0]` 的結果相同,不是新退化。
- 全程式只有 `_choice_file_points` 一處呼叫 `_choice_pick`,而且已帶 `first`,沒有「換候選時漏帶」的第二個呼叫端。
- 規則包舊版沒有 `first` 時 `tables.get("first")` 回 None,退回舊挑法。
- 新規則包配舊 lumos 時,多出來的 `first` 鍵會被忽略。
- 型錄 C-1 到 C-4 的候選清單都含對應的邊界樣板,對映正確:`>`→`>=`、`<`→`<=`、`>=`→`>`、`<=`→`<`。

**實作者自報:三支釘值測試改成「沒有優先表」算原釘值、另加 `_crb_pin_first_check`**
- 這樣改沒有放寬原釘值。釘值那一道改用 `first=None` 算,逐項與原釘值相同。
- 新那道的限制很嚴:
  - 不在 C-1 到 C-4 的行必須逐項相同。
  - C-1 到 C-4 的行只准「原樣」或「同一列、樣板等於邊界候選、狀態是 mutant」。
  - 至少要有一行真的換上去,否則整道紅。
- `new_sha` 與 `also` 在「換上去」的那些行沒被驗。我試著想改壞但找不到實際後果:
  - 換上去的行,`edits`、`identity`、`new_sha` 都由迴圈裡同一條路徑算,優先邏輯只動候選順序。
  - ROR 列的 `also` 恆為 None。
  - 合成輸入那支 `t_choice_pick_ror_boundary_first` 另外驗了四列的 `identity["new"]` 文字。
- 所以講不出具體改壞,不構成 finding。
- 我實跑了 `t_choice_pick_ror_boundary_first`(17 項)、`t_choice_layer_mode_conflict`(15 項)、`t_choice_kill_timeout`(14 項)、`t_guard_kill_timeout`(7 項)、`t_choice_kill_survived_ran_n_tests`(3 項)、`t_choice_tables_first_cand`(8 項)、`t_choice_pick_boundary_first`(7 項)、`t_choice_points_batch5_stable`(3 項),全部綠。

**逾時與存活的其餘檢查**
- `timeout_s` 只在 `m_to` 為真時帶。
- `math.ceil` 回 int,過得了 `_kill_timeout_field` 的 `type(v) is int and v > 0`。
- 三處白名單(`on_row`、`result_out`、kill-log)都帶了。
- 帳本多一個欄位,舊讀者都是 `.get`,不受影響。
- 存活印的 N 是 `len(p["order"]) - len(aborted)`。能走到 survived 時至少有一支真跑完的測試,N ≥ 1。

**角色卡**
- be-api-compat:這份是 CLI 選項與帳列欄位,不是 HTTP API。
  - 舊下法 `--template --list X` 與「記判讀多帶 `--diff`」現在會 rc 2,這是計劃〈實務隱患〉明寫的刻意行為,訊息會給正確下法。
  - 帳列新增的欄位舊讀法看不到,也不報錯。
  - 規則包新舊與 lumos 新舊的四種錯位,都靜默退回舊挑法或忽略多餘鍵。
- be-authz:不適用,這次沒有新增端點。

**未提交的小疑慮(沒有具體失敗場景,不列為 finding)**
- `LUMOS_KILL_TIMEOUT_FLOOR=inf` 會讓 `math.ceil(m_timeout)` 丟 OverflowError。但 `inf` 逾時根本不會觸發 `m_to`,走不到那行。

我已用字面指令刪掉自己那一層臨時目錄 `/tmp/lumos-seat-work/code-選擇點變異回報修補/正確性-sonnet`,刪前確認沒有程序正開著它。

總結:max severity clean,blocking 共 0 條。
