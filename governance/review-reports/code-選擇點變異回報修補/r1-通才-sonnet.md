severity: minor

我讀完整份程式包(規則包、`scripts/lumos`、測試總檔、型錄,筆記類只掃過)。在 `0596675213` 的 `--shared` 副本上跑了本次新增的七支測試和 `-k choice_points_batch` 子集,全綠(15、7、14、3、17、8、7、79 條)。我沒找到會做出錯行為的缺陷,只有兩條 minor。

另外兩件事:
- 鎖檔 `…/b39e495a….json.warming` 不存在,沒有東西要處理。
- 補充:`-k guard_kill`、`-k kill_log`、`-k choice_layer` 三個子集後來都跑完,全綠(344、29、77 條通過,0 失敗)。既有 guard-kill 測試沒有被新增的 `timeout_s` 欄位或改過的 detail 字樣弄紅,沒有漏改的測試。我只用 `-k` 子集跑測試,沒跑全套。

1. 同一個候選的身分算兩次
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_pick_iter`(新增 `pref` 區塊,約 81790 行)
情境:`pref != cands[0]` 時先呼叫一次 `_choice_identity` 判唯一,接著 `for tpl in cands` 對同一個 `pref` 再算一次。這個身分算兩次,多算的次數跟 C-1 到 C-4 的比較運算數成正比。我沒量到實際耗時,只是看得出可以省。
引句:「pe = _choice_edits(b, n, row, n["op"], pref)」

2. 釘值補驗沒比對換成邊界候選後的 `new_sha` 和 also
severity: minor
blocking: 否
file: `scripts/test_lumos.py` 的 `_crb_pin_first_check`
情境:C-1 到 C-4 的行只要 `x[3]` 同列、`x[4]` 等於優先樣板、`x[2] == "mutant"`,就算合格,不比 `x[5]`(new_sha)和第五批的 also。
- 實際不構成漏洞:優先候選的編輯文字由 `t_choice_pick_ror_boundary_first` 逐列驗(`new in identity["new"]`),ROR 列也沒有 also。
- 只有樣板標籤對、編輯文字壞的改壞,會從釘值這一道漏過去,而且必須同時漏過那支測試。
- 這項歸「覆蓋面可以更完整」,講不出必要行為被放行的具體改壞。
引句:「if x[3] == old[3] and x[4] == first[old[3]] and x[2] == "mutant":」

**逐項回答(實作者自報與指定檢查)**
- 三支釘值測試放寬了判準嗎:沒有實質放寬。
  - 不帶優先表那一道(`first=None`)仍逐項相同,所以舊挑法的改壞照樣紅。
  - 帶優先表那一道只准 C-1 到 C-4 的行,換成同列的邊界樣板且狀態是 mutant,或維持原值。
  - 其他行必須逐項相同,至少一行真的換了才算數。
  - 未驗的只有 new_sha 和 also,見第 2 條。
  - 每列是否真的排第一,另有 `t_choice_pick_ror_boundary_first` 驗,邊界候選帶不出唯一時不排第一也有專案例。
- 舊字樣測試有沒有漏改:
  - `grep` 舊字樣「測試掛住」「沒有測試守著」,測試裡剩下的「測試掛住」都是自己手造的帳上 reason(`test_lumos.py` 約 147415、147467、147480 行),沒有跟實際輸出對照,所以不會紅,也不是漏改。
  - 治理帳 `reason.split(":")[0]` 的統計鍵,新舊字樣會分成兩個鍵(`scripts/lumos` 18764 行),只影響歷史統計,不構成錯誤。
- 圖譜鏡頭:派工尾端沒有附固定席筆記,所以沒有逐條要答的節點。

**其他沒找到問題的追查**
- `_choice_kill_judge` 只有一個呼叫端 `finish`,六元組解構一致。
- `choice_tables` 的 `first` 經 `_choice_tables` 進到 `tables`;`_choice_pick` 只有 `_choice_file_points` 一處傳 `first`,沒有哪條路徑少帶而造成新舊壞法不一致。
- `math.ceil(m_timeout)` 只在逾時成立時才算。
- `_choice_layer_mode_conflict` 我走了 `--part 0`、結果檔加 `--template`、撤回加 `--part`、`--template --list` 幾種組合,訊息和 rc 都符合測試所述。

總結:整份最高等級 minor,blocking 共 0 條。
