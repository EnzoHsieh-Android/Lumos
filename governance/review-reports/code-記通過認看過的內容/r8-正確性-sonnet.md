severity: major

兩條發現，都是這次修補（`3635fc65` → `ef1e2bce`）帶進來的回歸，兩版都實跑對照過。最嚴重的一條會讓工具刪掉使用者原專案裡別的工作樹的登記和暫存區。

## F1 凍結、記通過時會對使用者原專案跑 `git worktree prune`，別的工作樹的登記與暫存內容被刪掉
severity: major
blocking: 是
引句:「_isolated_worktree_sweep(root, _REVIEW_COVER_BOX)」
依據: repro: `lumos code-loop freeze`（暫存資料夾裡有一個超過一天的 `lumos-cover-*`，專案有一棵路徑暫時不在的工作樹）
```
== 3635fc6 before: disk-wt
材料寫好了:governance/review-reports/x/m.patch(8 行,…)
after: disk-wt
A  s.py
== ef1e2bc before: disk-wt
材料寫好了:governance/review-reports/x/m.patch(8 行,…)
after: ls: …/c-ef1e2bc/p/.git/worktrees: No such file or directory
fatal: not a git repository: (null)
```
重現步驟（每版各建一個新的假專案）：
1. `git worktree add --detach ../disk-wt`，在裡面 `git add s.py`（不提交）。
2. 主目錄開 `feat` 分支並提交一次。
3. `mv ../disk-wt ../disk-away`，模擬外接碟沒掛上，或資料夾被手動搬走。
4. 在 `TMPDIR` 放一個 `lumos-cover-stale`，`touch -t 202601010000`。
5. 跑 `code-loop freeze`，再 `mv` 回來跑 `git status`。

**原因**：`_ReviewCoverBox.__init__` 借用的清殘骸函式 `_isolated_worktree_sweep(repo, prefix)`，只要清到任何一個舊資料夾，就對 `repo` 跑 `git worktree prune`。這裡傳的是使用者原專案。隔離環境從不建工作樹，這個 prune 完全多餘。

**後果**：
- 路徑暫時不在、又沒上鎖的工作樹，登記整個被刪，包括它的 HEAD 和暫存區。
- 游離 HEAD 上的提交會變成沒人指到。
- 同一段的 docstring 寫「不碰原專案」，與實際行為相反。
- 就算指令後面因 `--out` 不合法而失敗，prune 也已經跑完（第一次試跑就是這樣）。

**觸發條件很容易成立**：
- 任何被強殺或收到 SIGTERM 的執行都會留下資料夾，一天後任一專案的下一次執行就觸發。
- 舊版的暫時索引資料夾用的是同一個前綴。這台機器的系統 `TMPDIR` 現在就有三個（`lumos-cover-fnc2hq8p`、`-qmes6xy_`、`-rxpi83gs`，時間 12-27 17:07–17:38），約今天傍晚起就算過期。我沒有動它們。

**測試缺口**：`t_cover_freeze_box_is_removed` 只看資料夾有沒有刪，不看原專案的工作樹登記。

**建議**：只刪資料夾，不跑任何對原專案的 git 指令，並補一條「工作樹登記不變」的測試。

歸因：有證據的修復回歸（上面兩版同一案例）。

## F2 二進位檔換成子模組指標（或反過來）時，凍結與判定永遠判不出
severity: major
blocking: 是
引句:「self._have(set(asked))」
依據: repro: 主線有含 NUL 的 `tool.bin`，分支 `git rm` 後用 `git update-index --add --cacheinfo 160000,1111111111111111111111111111111111111111,tool.bin` 換成子模組並提交，再跑 `code-loop freeze`
```
== 3635fc6
材料寫好了:governance/review-reports/x/m.patch(15 行,…)
== ef1e2bc
code-loop freeze:這份 repo 少了一部分內容,補抓不到(檔案 1 份,例如 111111111111)。連得上遠端時再跑一次;還是缺就重新 clone 完整的一份(不帶 --filter)
```
**原因**：
- `_opaque` 把被 git 當成二進位的檔的新舊兩個編號都丟給 `_kinds` → `_read`，其中子模組那一邊是「提交編號」。
- 子模組的提交本來就不在上層專案裡。
- 舊版把查不到大小的當 0 處理，讀不到就留預設值 `bin`。新版一律走 `_have`，直接丟 `Stop("lost")`。
- `raw()` 有排除 160000，這條路徑沒有。

**後果**：明明沒缺任何東西，卻整份凍不出材料，記通過也過不去。訊息教的「重新 clone」救不回來。

**建議**：`_opaque` 收 `oids` 時排除模式 160000 的那一邊。

歸因：有證據的修復回歸。這個輸入很少見，但撞到就沒有出路。

## 證據包逐條
- **密鑰命中 42 筆**（清單裡列出的全部 `E…` 編號）：逐行讀過命中位置，欄位都是 `token`，值是審查帳的 `CANARY-xxxxxxxx` 探針字串或純十六進位雜湊，不是任何服務的密鑰。
  - 誤報：清單中所有 `docs/.ledger/canary/*` 與 `docs/.ledger/governance/*` 的 `E…` 項。理由：探針字串與雜湊。
- 誤報: Ea6f3bdba04a6　理由：`scripts/lumos:102711` 是 `with open(...)`，離開區塊就關。
- **棧別題**：
  - `py-eventloop`、`py-parallel`：沒有非同步或併發，不適用。
  - `py-external`：git 呼叫都有逾時，補抓另有 `GIT_TERMINAL_PROMPT=0`，不影響。
  - `py-memory`：分批讀取有上限，不影響。
  - `py-hotpath`：輪次很少，不影響。
- **秘密掃描沒看到的部分**（大檔 1 支、合併提交 3 筆）：我沒有另外掃，未判定。

## 固定席筆記
- **`design-loop`（處置閘合約）**：這次修補只動代碼審的材料與判定，不碰設計審第五步，不影響。
- **`lumos-cli-read`（search 排除 superseded）**：沒有改搜尋路徑，不影響。
- **`測試假綠形態`（翻紅釘要有前置斷言）**：新測試有前置斷言，不違反；F1、F2 兩個情境沒有測試蓋到。
- **`loop-convergence-recording`、`pitfalls-code-loop`**：記帳與收斂流程沒改，除 F2 造成的卡住之外不影響。
- **`測試執行器`**：沒改執行器，不影響。
- **兩篇事故筆記**（`canary-record` 未落盤、vendored 測試假紅）：這次修補沒碰相關路徑，不影響。
- **只列名的節點**：沒有逐篇開讀，未判定。
- **新增殘留**：用 `git diff` 複核，`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 在這個範圍沒有變動，帳本差異裡 `residual-ask` 出現 0 次，所以沒有要逐條答的殘留。

## 角色鏡頭
- **be-api-compat**：走了「舊材料第一行由新版重新產生」。格式仍是 `v1`，但產生法換了；生效日（12-31）之前沒有要相容的正式材料，沒有發現。
- **be-authz**：沒有對外端點，不適用。

## 修補鏡頭三問
1. **原問題修好了嗎**：
   - 環境影響材料：`t_cover_freeze_ignores_git_settings` 24 過 0 紅，`t_cover_freeze_ignores_committed_settings` 3 過 0 紅。
   - 提示句打架：`t_cover_freeze_mixed_sides` 21 過 0 紅。
   - 以上只跑了修後版，沒有自己重跑修前的紅燈。
2. **正常、錯誤、相鄰路徑仍成立嗎**：不完全成立，見 F1、F2。`t_cover_freeze_box_is_removed` 3 過 0 紅，但它蓋不到 F1。
3. **新發現在修前、修後的結果**：F1、F2 都是修前正常、修後壞，兩版輸出已附上。

**未驗範圍**：
- **部分複製的補抓**：`t_cover_freeze_fetches_missing` 在我的席位目錄下 8 過 6 紅。紅的原因是環境：暫存路徑含中文時，本機 git 2.54 的 `upload-pack` 沒宣告支援 `filter`，複本沒有真的缺內容。這條路徑因此未判定，不算程式發現。
- **沒跑的部分**：沒跑全套測試。

「審查員沒看到、材料沒寫、工具卻當成看過」的情況，在我查過的輸入裡沒有找到，不代表保證沒有。

我自己那一層暫存目錄已照指定指令刪掉。被審的工作樹只讀未改。
