severity: clean

我沒發現 major 或 minor 的不對齊。這份 diff 沒有引入第二種做法，也沒有跨層直呼。下面的行號都是 repo 目前版本的行號。

**1. 分層與依賴方向：對齊**
- 新的 `_keeps_*` 那一群放在規格閘區。呼叫鏈是 `_spec_gate_front`（`scripts/lumos:19019`）→ `_spec_gate_twoway_gate`（`:19132`）→ `_spec_gate_twoway_static`（`:17912`）→ `_keeps_low_lines`。「判定函式回傳行清單、由閘或前段印出」的分工跟原本一樣。
- 往下呼叫的都是既有共用入口：
  - 到舊版本找測試走 `_test_in_tree`（`scripts/lumos:102427`），筆記測試綁定（`:70119`）和表態閘（`:102419`）也走這支。
  - 淺複製判斷走 `_plan_head`（`scripts/lumos:16720`），計劃日期那幾個呼叫端也用它。
- 子模組判定是從 `_NsTrJudge` 抽成 `_tree_gitlinks`（`scripts/lumos:70151`）和 `_root_on_gitlink`，兩邊共用，沒有另抄一份。
- `_plan_first_commit` 原本直接開 `subprocess`，現在改走 `_lens_git`（`scripts/lumos:95013`），比原本更一致。
- 選擇點那一群只改 `bound` 和 `keeps` 的資料與分支，層次沒有變。

**2. 命名與錯誤處理：對齊**
- `_plan_first_commit_ex` 回「代碼 + 值」，`_ex` 後綴有先例（`_split_test_ref_ex`）。
- `_keeps_find` 回 `found/notfound/error`，跟 `_test_in_tree` 同一套代碼。
- 逾時只接 `TimeoutExpired`，接到後記下原因、之後不再問，跟 `_NsTrJudge._tree` 的寫法一樣（`scripts/lumos:70118-70124`）。
- 訊息沿用 `[spec-gate]` 前綴。測試名和原因用 `_kill_esc`（`scripts/lumos:34391`）跳脫。
- 用 `.git` 是否存在來判斷另一個 repo，跟 `_vault_repo_root`（`scripts/lumos:25674`）是同一種判法。

**3. 第二種做法：沒有**
- git 呼叫沒有另寫包裝。
- `:(glob)` 路徑的跳脫是直接加在 `_test_in_tree` 裡。我 grep 過 `glob.escape` 和含 glob、pathspec 的函式名，沒有找到可重用的跳脫輔助。
- 測試新增的 `_kep_git`、`_kep_commit`、`_kep_line`、`_kep_rm`，功能和既有的 `_sg_commit`（`scripts/test_lumos.py:91102`）、`_honest_line`（`:199315`）、`_ck_cleanup`（`:171897`）重疊。不過測試總檔本來就是各主題自帶一套帶前綴的小輔助（例如 `_nh_git`、`_nh_commit`，`scripts/test_lumos.py:82750`），新寫法跟這個慣例一致，不列為發現。

**⚠ 交編排者（不計數）**
- `_keeps_find` 和 `_keeps_uncheckable` 借用了筆記測試綁定那一道的常數 `_NS_TR_GREP_CAP`（`scripts/lumos:69826`，8 秒、不讀環境變數）。
- 既有做法本身不一致：
  - 表態閘用可由環境變數調整的 `_disp_git_timeout()`（`scripts/lumos:102371`），其他幾道閘也借用它。
  - `_plan_head` 寫死 20 秒。
- 所以我不判哪一種才算對齊。

**沒做到的部分**
- `python-idioms` 技能被審查席的守衛擋下（不能用 `Skill`），我沒讀到，上面只比對同檔的鄰居。
- 我沒有實跑任何指令或測試，也沒有建立暫存目錄，所以沒有東西要刪。
- 帳本和圖譜筆記那幾段 diff 不在架構比對範圍，我沒有細讀。

不對齊共 0 條，其中 major 0 條。
