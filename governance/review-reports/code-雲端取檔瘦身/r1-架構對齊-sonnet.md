severity: major

## F1 「卷證目錄不得有腳本」這道檢查,在雲端跑全套的機器上變成永遠通過
severity: major
blocking: 是
引句:「跑測試用不到;真的讀到時 lumos 會自己補取,補不到就擋。」
依據: file: `scripts/lumos_tests/test_042_update_dry.py:715-719`(`t_no_adhoc_normalizer_in_review_reports` 直接對磁碟上的 `governance/review-reports` 做 `rglob`)

依據: repro: 用 mktemp 建小 repo,提交 `governance/review-reports/code-x/normalize.py`,把該測試第 715–718 行的判定邏輯原樣跑兩次,第二次先套上這份 diff 的兩條稀疏規則
```
full:
bad = ['governance/review-reports/code-x/normalize.py'] -> check FAIL
sparse:
bad = [] -> check PASS
S governance/review-reports/code-x/normalize.py
```

**問題**
- 有人把臨場腳本提交進某個迴圈資料夾後,以前雲端全套會紅。現在那個資料夾不取出,`rglob` 掃不到任何東西,檢查照樣綠,也不算略過。
- 這支測試不走 lumos 指令入口,所以不會觸發補取。CI 註解說「真的讀到時 lumos 會自己補取」,只對 lumos 子指令成立,直接讀檔的測試不適用。
- 功能分支推送前只跑子集,全套靠雲端,所以這道守衛在雲端等於沒了。這踩到「不讓任何檢查安靜變鬆」的底線。

**建議修法**
- 清單改成兩者聯集:`git ls-files -z -- governance/review-reports`(沒取出的檔仍列得到,上面的 `S` 那行就是)加上原本的 `rglob`(保留抓未追蹤檔的能力)。
- 補一個「稀疏取出的小 repo 裡已提交的腳本要抓到」的案例。
- 同時把 CI 註解改成「lumos 指令讀到時會補取;測試直接讀檔的不會」。

## F2 舊版本現在要到跑的時候才抓,其中一支抓不到會安靜改走替代路
severity: minor
blocking: 否
引句:「代價:測試若開始讀真專案的舊版本,會在跑到時才連網抓,斷線就紅」
依據: file: `scripts/lumos_tests/test_142_secgap_diff.py:893-900`(`_ts_old_lumos` 在 `git show` 失敗時回 `None`,`t_tsplit_old_tool_told` 改用手寫的替代清單,照樣通過)

**問題**
- 這句有兩處不對。測試不是「若開始」讀舊版本,現在就有:`_ts_old_lumos`、`t_dispatch_lens_hook_old_with_new_lumos`、`t_secev_r2_golden_capture_reproduces`。
- 「斷線就紅」也不全對。雲端若補抓 `9cab01e4:scripts/lumos` 失敗,`t_tsplit_old_tool_told` 不紅也不記略過,只是不再拿真的舊版去驗。
- 另外兩支會紅:前者記略過,超過略過上限 0 而判紅;後者缺檔而失敗。
- 這條是讀程式碼推得的,沒有模擬斷網,所以列 minor。

**建議修法**
- `_ts_old_lumos` 比照 golden 那支:`GITHUB_ACTIONS=true` 時拿不到就判紅。
- 筆記改寫成現況。

## F3 新測試讀稀疏規則時遇到空行就停,空行後面多加的排除規則抓不到
severity: minor
blocking: 否
引句:「block = re.search(r"(?m)^          sparse-checkout: \|\n((?:            .*\n)+)", s + "\n")」
依據: repro: 把 `_evsl_ci_fetch_problems` 抽出來,在 shards 的規則後插入一個空行再加 `!/docs/`
```
extra rule after blank True []
```
(`True` 表示內容確實改到了,`[]` 表示沒抓到任何問題。)

**問題**:YAML 的 `|` 區塊會把空行之後的縮排行一起算進去,取檔時 `docs/` 真的會被排除,測試卻照綠。

**建議修法**:區塊比對允許空行,例如 `((?:(?:            .*)?\n)+)`,再濾掉空字串後比對。

## 逐問回答

1. **一致性**:用的是 checkout 內建參數,沒有另寫取檔步驟。跟 `cloud-run.yml` 的差別是那邊明寫 `filter: blob:none`,這邊靠隱含行為,而且新測試禁止明寫。註解有交代,不另列 finding。規則在 `ci.yml` 與 `SLIM_RULES` 各一份,有測試綁住。
2. **取檔行為**:屬實。我用 `gh api` 讀了 v4 的 `git-source-provider.ts`:沒給 `filter` 而有 `sparseCheckout` 時會設 `blob:none`,`fetch-depth: 0` 走抓全部歷史那支,同樣帶這個過濾。非資料夾模式是把規則附加到 `info/sparse-checkout`。兩條規則寫法正確,小 repo 實測只排除迴圈資料夾。
3. **讀真專案證據或舊內容的測試**:
   - 安靜變鬆的是 F1。
   - `t_evsp_samples_live_in_fixtures` 只用 `ls-files -s` 讀索引,結果不變。
   - `t_docs_command_count` 本來就排除 `review-reports/`。
   - `test_051` 的全檔掃描跳過 `governance/`。
   - 讀舊版本的三支見 F2。
   - 這是靜態 grep 的結果,沒有建整個專案的部分複製實跑,不保證窮盡。
4. **新測試改壞照綠**:有,見 F3。它自己的 7 個案例本機全過。
5. **筆記與註解**:CI 註解的補取說法見 F1,代價那句見 F2。

我只建過一個 mktemp 小 repo 和一支暫存腳本,用完已刪;repo 沒有改動,也沒讀別席報告。

總結:最高等級 major,blocking 1 條(F1),另有 2 條 minor。
