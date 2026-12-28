severity: clean

沒有找到能交的發現。讀完了整包修補後的程式差異,查了下面這些地方,結果跟原本的 git 一致,或與宣稱相符。

**查了什麼**

1. **索引複本(`_git_diff_env`、`_lens_git`)**:在臨時 repo 上,把經過 `_lens_git` 的輸出和直接打 git 逐一比對,全部一致。涵蓋的情況:
   - split index
   - 從子目錄呼叫
   - 相對路徑的 `GIT_INDEX_FILE`(repo 根與子目錄)
   - 選項值分開寫(`-U 0`、`-G x`)
   - 帶路徑但沒寫 `--`
   - 還沒有索引的新 repo、不是 git 的目錄
   - `add -N` 加 `assume-unchanged`

   連結工作樹、子模組內外、稀疏索引、合併衝突、另指索引檔,由 `t_git_entry_env_diff_same_in_odd_layouts` 蓋到(14 過 0 紅)。
2. **改壞驗證**:把 `_git_diff_env` 裡的 `diff.autoRefreshIndex=true` 改成空值,`t_git_entry_env_own_project_same_result` 變成 2 過 2 紅。還原前是 4 過 0 紅,這條斷言抓得到錯。
3. **凍結計劃(`_spec_freeze_build`)**:我只讀了程式,沒有另外跑它的測試。
   - 中間層是一般檔或子模組時回 None。
   - 非 NFC 的路徑在呼叫端就被擋掉。
   - 既有測試 `t_git_entry_env_spec_freeze_same_tree` 有拿舊做法當獨立判準。
4. **環境的接與還原**:
   - 主程式裡每一處再叫一層 lumos,都有用 `_git_user_env`。
   - 會叫起專案掛鉤的 git 都走 `_git_hook_env` 或 `hooks=True`。
   - `memory-sweep` 的看門子行程拿使用者原本的環境,子行程自己再設一次防護。
   - `stop-lint` 掛鉤叫的 `lint-new --worktree` 只跑白名單內的 ast-grep。
5. **原始碼守衛**:`t_git_entry_env_source_guard` 45 過 0 紅。第一次跑出 1 紅,是我的稀疏取出少了 `configs/`,補上後重跑才是這個結果。

**固定席與 pitfalls 清單**
- 固定席筆記:系統這次沒附(鏡頭計算超時),沒有可逐條判的內容。
- pitfalls 唯一的風險型樣(開檔有沒有確定關):`_git_diff_env` 裡建 `index.lock` 用的是 `with open(..., "x")`,會關,不成立。
- 工具的風格提醒:沒有對應到行為錯誤。

**修訂輪三問**
1. **原問題的修復有什麼行為證據?** 上面第 2、5 點的測試與改壞結果,加上第 1 點的比對。指令如下,都在固定版本 `6ee44bb14` 的副本上跑:
   - `python3.14 scripts/test_lumos.py -k t_git_entry_env_source_guard`:45 過 0 紅。
   - `-k t_git_entry_env_own_project_same_result`:4 過 0 紅。
   - `-k t_git_entry_env_diff_same_in_odd_layouts`:14 過 0 紅。
2. **修補處的正常、錯誤與相鄰呼叫路徑還成立嗎?**
   - 索引複本與主程式的環境接法:就上述實跑與讀碼看成立。
   - 開場清掃抓遠端、`decision-amend` 抓遠端、體檢新增的提醒句:只讀了程式,沒實跑對應測試,未判定。
   - 整個 `-k t_git_entry_env` 一組:第一次因機器上的測試排隊超過 100 秒被我中止,之後只挑單支跑,其餘各支未判定。
3. **新發現的同一案例在修前、修後各是什麼結果?** 這輪沒有新發現,所以沒有對照。我也沒有在修前版本 `5458bd4d` 上跑任何東西,修前行為未判定。

我只靠讀碼看資安面,沒有跑任何攻擊;沒看到作者已聲明不防的兩類(內容過濾器、抓取遠端)以外的漏接。

臨時副本與我跑紅時留下的測試現場都已刪除。
