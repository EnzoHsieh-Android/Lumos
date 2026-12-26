severity: minor
審的材料是 r1-snapshot.patch

沒找到會讓檢查安靜變鬆的 blocker 或 major,下面兩條都是 minor。我跑了四組 `-k`,全綠:`t_old_version_bytes` 4 條、`t_no_adhoc_normalizer` 5 條、`t_evslim_ci_shards` 8 條、`t_ci_yml_matrix` 22 條。

**四題的回答**

1. **兩種事件與後續步驟:看不出會壞。**
   - 我讀了 actions/checkout v4 的原始碼:給了稀疏清單就用 `blob:none` 抓;非資料夾模式是把規則寫進 `info/sparse-checkout` 後再取出。
   - `/*` 涵蓋 `.github`,所以本地共用動作在磁碟上。`git branch --track main origin/main` 不需要檔案內容。
   - `prep` 與 `gates` 沒動,仍抓完整。
   - 這一題沒有在真的 CI 上跑過。
2. **會安靜通過或略過的測試:沒找到新的。**
   - 掃證據腳本那條已改成磁碟加版控清單一起看。
   - `ls-files` 後讀內容的 `t_nogo_light_review_text_gone` 本來就跳過 `governance/`。
   - 直接讀證據檔的 `governance/eval/historical_case_corpus.py` 沒有測試匯入它。
   - 沒有測試 clone 真專案。
   - 第三個讀舊版的地方是 `t_secev_r2_golden_capture_reproduces`,沒改用新函式。抓不到 `lumos` 時後面載入會炸成紅(這是讀碼推論,沒實跑)。
   - 變慢的部分見 F2。
3. **改壞會不會紅:**
   - 拿掉 `_old_version_bytes` 的 `check`,或讓掃描只看磁碟、只看版控,新測試的斷言會紅(讀斷言推得,沒有改檔實跑)。
   - 對流程檔判定函式在記憶體裡改壞:`gates` 或 `prep` 改成 `fetch-depth: 1`,新測試的判定函式回空清單。`t_ci_yml_matrix_and_gates_shape` 另有守 `prep`、`shards`、`gates` 的完整歷史,所以不列為發現。
   - 呼叫端沒被守住,見 F1。
4. **新函式的邊界行為:**
   - `_review_report_scripts`:沒有 `.git` 時只掃磁碟;`.git` 是檔時照樣走 `ls-files`;git 失敗時 `check=True` 丟例外、測試紅。中文與非 UTF-8 檔名走 `-z` 加 `os.fsdecode`,沒問題。
   - `_old_version_bytes`:提交在、內容拿不到會判紅。`cat-file -e` 本身因任何原因失敗都回 None,跟改動前的行為同一類,沒有變鬆。
   - 新測試建臨時 repo 不會打到真專案,因為測試執行器入口已清掉 `GIT_DIR` 等變數。

## F1 兩個新函式的呼叫端沒有測試守住,改回舊寫法不會紅
severity: minor
blocking: 否
引句:「bad = _review_report_scripts(root)」
依據: file: `scripts/lumos_tests/test_042_update_dry.py:743`

新測試只直接呼叫輔助函式,沒有守住「真正的檢查有用它」。以下兩種改壞都不會讓任何新測試紅:

- 把 `t_no_adhoc_normalizer_in_review_reports` 改回只用 `rr.rglob` 掃磁碟。雲端沒取出證據,這條會回到永遠通過。
- 把 `_ts_old_lumos`(`test_142_secgap_diff.py:899`)改回直接 `git show`、失敗回 None。它的呼叫端是 `if old:`,內容抓不到就安靜略過舊版那幾條。

另外,把 `_review_report_scripts` 的 `check=True` 改成 `check=False` 也沒有案例會紅:git 失敗時版控清單變成空的。

建議補一條守衛:在沒取出證據的臨時 repo 上跑那個檢查本體,或斷言那兩處的原始碼呼叫了這兩個函式。

## F2 雲端那份變成用到才抓後,跑真專案 doctor 的測試會逐提交連網,超時的查詢會安靜當成沒有
severity: minor
blocking: 否
引句:「lumos 的指令讀到時會自己補取、補不到就擋」
依據: repro: 臨時小 repo,6 個提交都改同一支檔,`git clone --filter=blob:none` 後跑 `GIT_TRACE=1 git log --format=%h -Smark -- hook 2>&1 | grep -c "built-in: git fetch"`
```
log -S 期間的抓取次數:
5
```

缺舊內容的不只是審查證據,所有歷史版本的內容都沒抓下來。CI 註解只講了證據那一半。

在真專案跑 doctor 的測試,例如 `t_claude_block_matches_template` 和 `t_doctor_summary_admits_soft_reminders`,照呼叫關係會走到:

- `_nodehome_golive`:做 `log -S`,上限 20 秒。逾時回 None,也就是當成「這道檢查還沒上線」,沒有任何訊息。動過 `pre-commit` 的提交有 26 個,`pre-push` 有 76 個。
- `_plan_first_days`:全歷史 `log -M`,上限 60 秒,有 14 個提交同時有新增與刪除。逾時會印一行提示後降級。
- doctor 入口的補取:把 2032 份 intake 與 cap-retro(約 9.9 MB)抓進同一台機器兩個分片共用的工作目錄。

這兩支測試的斷言不依賴上面那兩項,`gates` 仍用完整歷史跑 doctor,所以不算檢查變鬆。影響是測試變慢,且結果多了網路這個變因。上面的呼叫路徑是靜態追出來的,實際耗時我沒有在 CI 或同等環境量過。

建議看這次 PR 各分片的耗時與這兩支測試的秒數。註解也改成「所有舊版本內容都是用到才抓」。

總結:最高等級 minor,blocking 0 條。
