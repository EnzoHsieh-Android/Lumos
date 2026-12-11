severity: major

本席只審第 3 輪修補差異,完整分支改動沒有逐行重讀。對照的是修後版 `scripts/lumos`(28822d5b)。

### C1 設定鍵打錯提醒另開了第三支近名判準
severity: major
blocking: 是
引句:「return a == b or difflib.SequenceMatcher(None, key.lower(), known).ratio() >= 0.75」
歸因:有證據的修復回歸。修前版沒有 `_ss_cfg_near`,修補差異把它新增進來,對應第 2 輪 s2 的修補。查證命令:`git show 9d55dc7b:scripts/lumos | grep -c _ss_cfg_near` 得 0,`git show 28822d5b:scripts/lumos | grep -c _ss_cfg_near` 得 5。
- 新增的 `_ss_cfg_near`(`scripts/lumos:59144` 起)要做的事,是設定鍵很像已知鍵時印「是不是要寫 X」。
- 專案已經有同功能的兩支工具:
  - `_levenshtein_le1`(`scripts/lumos:12848`)。`cmd_lint` 用它處理開頭欄位鍵打錯,訊息也是「是不是想寫 …」(`scripts/lumos:12933`)。
  - `_el_near_name` / `_el_near_ratio`(`scripts/lumos:24278`),給節點名用。
- `scripts/lumos:24321` 附近的註解和 `scripts/lumos:94506` 附近的註解都明寫「要記住的是不要再開第三支」。94506 那處還記了第一版自建 difflib 被架構審當第二種做法抓到,已收斂。
- `_ss_cfg_near` 又自己用 `difflib.SequenceMatcher` 加 0.75 門檻,並自帶一套「去掉大小寫、底線、連字號再比」的正規化。判準、門檻和 `_levenshtein_le1`(只判差一字)、`_el_near_ratio`(0.6 門檻)都不同,等於專案裡第三套。
- 失敗場景:鍵名 `gat`、`budjet_sec`、`Secret-Scan` 這類輸入,秘密掃描的提醒和 lint 開頭欄位的提醒,對「像不像」的判斷不一致。
- 對照組:`_levenshtein_le1` 在 `scripts/lumos:12933` 的用法(同樣是只提醒、不擋)。
- 同一處的合規部分:「只提醒、不升 error」的立場跟 `scripts/lumos:12925` 一致,結構沒問題。問題只在近名判準自建。

## 三問

**問 1 分層與依賴方向:對齊。**
- `_ss_extra`、`_ss_prefix_peer`、`_ss_cfg_hint`、`_ss_spans` / `_ss_overlaps`、`_ss_ml_cands` 都在 `_ss_*` 這一族,由 `_ss_scope` / `_ss_settings` / `_ss_multiline` 往下呼叫,跟鄰居 `_lint_new_*`、`_choice_sg_*` 的分層一樣。沒有跨層直呼。
- `_ss_added_lines` 改成重用 `_notelines_parse_hunks`(`scripts/lumos:55602`)和 `_DIFF_PIN_HUNK_ARGS`(`scripts/lumos:55681`)。消費端還有 `scripts/lumos:44838`、`56013`、`57421`、`58815` 幾處,這一改把原本自寫的 `_SS_HUNK_RE` 拿掉,收斂回專案唯一那份,方向正確。`--no-ext-diff` 也照該處註解的規矩直接寫在 git diff 那一行。
- `_ss_spawn_wait` 繼續走 `_lint_spawn` 的 `fail_info`(`scripts/lumos:47559`、`47612` 的 too_long 機制)和 `_lint_wait`,沒有另開子程序與收尾。新增的 `cwd` 參數是 `_lint_spawn` 本來就有的 `repo_root` 位置。
- 這次修補沒動 `scripts/hooks/pre-push`。

**問 2 命名與錯誤處理:對齊。**
- 新常數和函式沿用 `_SS_` / `_ss_` 前綴。
- 錯誤一律走 `_SsNotScanned`。`toolong`(E2BIG)與 `nospawn` 分開,和 `_lint_run_and_parse` 的 `too_long` 做法同形(`scripts/lumos:49222` 的 `too-long` / `env`)。
- 訊息都用 `_out_clean` 去控制字元。

**問 3 第二種做法:有一條不對齊,就是 C1。**
- `--not --remotes=<遠端名>` 加 `_ss_prefix_peer`,取代第 1 輪逐條列追蹤分支編號的 `_ss_remote_shas`。這是修補收斂,沒有新增第二種做法。
- 補掃的 ml 暫存資料夾、`_ss_ml_cands` 預篩、`_ss_spans`:
  - `_ss_spans` 是補掃專用的區間索引,內部用 `bisect`,沒有鄰居可對。⚠ 專案沒有既有的區間重疊索引,交編排者判定。
  - ml 暫存資料夾與 PEM 關鍵字預篩是專案內獨有的需求,沒有鄰居可對。

不對齊共 1 條,其中 major 1 條。

未驗範圍:
- 完整分支改動(`r3-pkgA-程式.patch`,1901 行)沒有逐行對照。
- 測試檔與筆記的修補差異沒讀。
- 沒有真跑 gitleaks 或測試。我只用 grep 和 `git show` 對照了固定版本的程式碼,所以修補的行為效果和修前修後的行為證據都屬未判定。
- 我的暫存目錄已刪除。

severity: major
