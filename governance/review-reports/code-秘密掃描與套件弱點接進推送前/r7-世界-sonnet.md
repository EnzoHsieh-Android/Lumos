severity: clean

我沒找到問題。三件修補都跟規格與成熟工具的行為對得上。我跑了相關測試和幾組輸入,結果在下面。

### 世界對照(三件修補逐件)

**① 乾淨行接「先 git fetch --prune」提醒:不報**
- git 文件 pre-push 一節(https://git-scm.com/docs/githooks):stdin 每行是 `<local-ref> <local-object-name> <remote-ref> <remote-object-name>`。遠端 ref 不存在時,遠端物件名是全零;刪除時,本地 ref 寫 `(delete)`。我們的 `_ss_leaned_on_others` 兩條分支(舊值全零、舊值非全零)與這個語意一致。
- 舊值非全零時,`_ss_remote_trust` 已要求本機同名追蹤分支等於舊值。所以多出來的排除只可能來自本機其他追蹤分支。用舊值加 extra 再數一次 `rev-list --count`,比 n 大就印提醒。這個判法正確。
- n 來自 `_ss_count` 的 `rev-list --parents` 行數,跟 `--count` 同口徑,不會因算法不同而誤差。
- 提醒的失敗方向偏向多印:git 失敗、逾時、回非數字、舊值格式怪,都照印。
- 三種相鄰形狀都走得通:
  - 新分支或 tag:舊值全零、排除筆數大於 0 就印。
  - refs/notes 或 `--mirror` 帶來的非 heads ref:不走分支檢查,但仍走舊值那條,結果正確。
  - 推到另一個遠端:`--remotes=<遠端名>` 只看那個遠端,網址與前綴檢查在 `_ss_remote_trust` 已有。
- 全部提交都被過期追蹤分支排除(n 為 0)時,「沒有要掃的」與「只有合併提交」兩行本來就帶 `_SS_STALE_NOTE`(`push` 時),沒有漏接。
- 已知的多印:同一次推送裡,前面 ref 已掃過的提交(done_tips)會算進排除筆數,所以新分支的乾淨行會多印提醒。這只是多講,不影響擋與不擋。
- 「沒掃到卻說乾淨」的反方向,我找不到能重現的輸入。

**② 設定鍵近名加相鄰兩字對調:不報**
- Wikipedia 的 Damerau-Levenshtein 條目(https://en.wikipedia.org/wiki/Damerau%E2%80%93Levenshtein_distance):OSA 距離與 Damerau-Levenshtein 距離都把相鄰兩字對調算一次編輯,兩者的差別只在「同一段能不能再編輯」。
- 我們的 `_ss_swapped` 要求長度相同、恰好兩個相鄰位置不同、互換後相同。這剛好就是「距離為 1 的對調」,跟兩種定義在距離 1 時一致,沒有差異。
- 先去掉底線與連字號再比。對調跨過底線時,攤平後兩邊相等,舊判法本來就抓得到。
- 實跑 `_ss_cfg_hint`:`secert_scan`、`secret_scna`、`gtae`、`gaet`、`budgte_sec`、`bduget_sec` 都出提醒,措辭正確。
- 本 repo `.lumos/config.json` 的頂層鍵有 `test_profile`、`test`、`ci`、`scope`、`note_lint`、`note_shape`、`bound_tests`、`lint_new`、`node_home`。其他讀設定的程式碼用到的鍵(例如 `run_cmd`、`mainline`、`drift_check`)也沒有一個跟 `secret_scan`、`gate`、`budget_sec` 差一個對調。所以沒有常見合法鍵被誤報。

**③ 補掃窗口的區間去重:不報**
- 區間是 `(int, int)` 元組,可雜湊。`_ss_ml_window` 對每個區間做「前後各留 K 行」的覆蓋,等於聯集,所以去重加排序不會改變窗口。
- 同一對舊新物件的區間本來就是同一份(`_ss_touched` 同一對只記一次),不存在「同一區間在不同提交內容不同」。
- `_ss_touched_at` 查不到時回 `[(1, n_lines)]`,也是元組,去重後行為不變。
- 不同提交的內容不同時,鍵是 (舊物件, 新物件),不會被誤併。
- gitleaks 本身沒有規格會讓同一區間重複給出不同結果。

### 已跑的驗證
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k secret_scan_stale_other`:25 通過、0 失敗。
- `-k secret_scan_adjacent_swap`:32 通過、0 失敗。
- `-k ml_window_ranges`:4 通過、0 失敗。
- 修補後固定版本 e6eb8fd6dc 的 `_ss_cfg_hint` 用上述輸入實跑過。
- 沒另跑修前版本的對照:這三件都是新增行為,沒有「修前同一輸入結果不同」的 finding 可歸因。

### 回答三問
1. **原問題的修復效果**
   - ① 有測試 `t_secret_scan_stale_other_tracking_clean_note` 與 `t_secret_scan_stale_tracking_ref_real`。
   - ② 有 `t_secret_scan_adjacent_swap_key_hint`。
   - ③ 有 `t_secret_scan_ml_window_ranges_dedup` 與 `t_secret_scan_multiline_dedupe`。
   - 以上都已在修後版本跑綠。
2. **修補處的正常、錯誤與相鄰路徑**
   - 正常:一般增量推送(沒合進其他遠端分支)兩邊筆數一樣,不印提醒。
   - 錯誤:git 失敗或逾時時,照印提醒,不改判沒掃。
   - 相鄰:n 為 0、只有合併提交、遠端不在清單、不信追蹤分支這幾條路徑,要嘛本來就帶提醒,要嘛不走排除,都沒被破壞。
3. **新發現的同一案例修前與修後**:沒有新發現。

### 未驗範圍
- 沒用真實遠端被強推、被刪的情境端到端跑 pre-push。
- 沒查 pre-commit、prek、ggshield、trufflehog 對過期追蹤分支的做法。這件事沒有能對我們函式講出具體錯誤的規則,所以沒有可報的東西。
- 圖譜固定席:
  - 這份差異沒動 `bound-tests-gate` 與 `guard-kill` 的 rc 優先序,也沒動 `--json` 輸出的合約。
  - 我只讀了修補差異,沒逐條讀合約全文,所以這一條判定可信度有限。
  - 殘留段的「算不出來」我沒補算,留給編排者。

severity: clean
