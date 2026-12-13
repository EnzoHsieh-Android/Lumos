severity: minor

我逐 hunk 讀完整份 diff(889 行)。需要查證的地方,我都對照了 repo 的真代碼。需要時我另把 `scripts/lumos` 複製到臨時目錄,用真實計劃檔實跑。臨時目錄已用字面指令刪掉。

### c1 筆記宣稱「覆蓋設定沒變」,但 `_situation_rule_src_same` 沒比對覆蓋設定
severity: minor
blocking: 否
引句:「(這一行、壞法、覆蓋設定都沒變,_situation_rule_src_same 五項)」
位置:`docs/lumos-toolchain-knowledge/Systems/guard-kill.md` 新增的 WHY 行(stale 那條),對應函式 `_situation_rule_src_same`(`scripts/lumos`)。
file: `scripts/lumos:91037`(`_choice_cov_sha` 的輸入是守的測試雜湊、壞法所在檔 blob、new_sha、覆蓋初始化腳本版本 `_CHOICE_COV_INIT_VER`)
具體失敗場景:
- 帳上那筆覆蓋回指,是在工具的覆蓋初始化腳本舊版時量的。
- 量測之後有新提交(HEAD 變了),腳本又剛好換版。
- 指紋對不上,但 `_situation_rule_src_same` 的五項(cov_sha 非空、new_sha 相同、head_sha 讀得到且不等於現在、那支檔的物件編號相同)全過。
- 於是判成 `stale`,訊息說「覆蓋回指是守的測試變動之前量的」。實際原因是腳本換版,不是測試變動。
- 計劃〈不做〉第 101 行已承認這個缺口(只有量測提交就是現在的提交時才判得出來),候選也只列給人挑、不自動帶。
- 所以行為上只是訊息不準、不會寫錯條款。但圖譜 WHY 把「覆蓋設定」寫成程式有檢查的條件,與程式不符。
建議修法:把圖譜那句改成程式實際檢查的項目(指紋非空、壞法相同、量測提交讀得到且不是現在的提交、那支檔內容相同),並註明初始化腳本換版在量測之後換的判不出來。

我查過、判定沒問題的項目:
- **`_situation_rule_cand_list` 邊界**:候選 0、1、5、6、35、36 條都對。5 條是全文、其餘列編號,31 個其餘時「另 1 條」。`clause=None` 或空字串時,`_rank_tokenize` 回空,分數 0,照條款號排;例外已被 `except Exception` 接住。
- **`_situation_rule_tops`**:`_situation_rule_parent_problem(...)[0] is not None` 的語意正確,成功時回 `(row, None)`,子條款回 `(None, 原因)`。我拿 122 條的真計劃跑過,回 122 個頂層、排序與限量輸出正確。
- **效能**:排序時每個候選都重新 `_clause_rows_noindex(text)`,是 O(N²)。122 條要約 2.7 秒,目前計劃規模可接受。
- **`_kill_measure_singles` 的 `partial`**:
  - `go_on` 只放寬兩道估算收手。
  - 到剩餘時限的一半就回 False。
  - 被截斷的那支仍當場收手。
  - 總時限到時仍由 `hk.between()` 丟 `_KillHalt`。
  - `start<=0` 時 `go_on` 不會恆真。
- **`_KillPrep._measure` 的續跑條件**:`keep` 與 `_cache_path`、`store` 的快取規則一致。「24 小時」是每個檔案各自的修改時間,與 `_choice_cov_fresh` 一致。快取資料夾以內容指紋為鍵,不是以提交為鍵。
- **`_situation_rule_cands_reach` 的順序調整**:`why` 先於 `r is None` 的行為,與 docstring、計劃都一致。
- **新舊互讀**:舊帳沒有 `parent_cands` 時,`_situation_rule_event_sub` 判空就略過;`_GOV_FIELD_TYPES` 型別是 str,寫入值也一定是 str。`gov --stats` 仍數舊事件的 `no-reach`、`no-scope`,新程式不再產生這兩值,無影響。
- **`cmd_choice_points` 的提醒**:`_choice_range` 兩條路徑回的 at_sha 都是完整提交編號。`--branch` 指到別的分支時才印提醒,同一提交不誤報。
- **`_analyze` 的新輸出**:`max(0, ceil(rem))` 處理了負數,`_kill_esc` 也有套。
- **擋下訊息教的下一步**:`--parent S<n>` 指的是 `_situation_rule_tops` 篩過的頂層,而且父條款合格檢查是同一支函式,照做走得通。`--parent none` 確實寫成最後一條,擋下時計劃與治理帳都沒動,重跑冪等。
- **測試**:跑了 `-k t_situation_rule_parent_reach_tests_changed`,12 passed, 0 failed。

圖譜鏡頭:派工詞說這次沒附固定席筆記,我照指示未逐條答。已看的 `Systems/guard-kill` 與 `Systems/規格閘` 的新 WHY 與程式行為一致,只有 c1 那一處過度宣稱。角色卡沒附,略過。

共 1 條、major 0 條。
