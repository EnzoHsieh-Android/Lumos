severity: minor

整份看下來沒有比檔首等級更高的問題。推送範圍改動走過你列的各形狀,沒看到推送閘變鬆。以下是我走過的路徑和兩條發現。

### F1 沒帶主線也沒帶遠端的分支,本機 check 與 pass 改從空樹算(作者自報的那條,已查證屬實)
severity: minor
blocking: 否
file: `scripts/lumos:86686`
引句:「if start == _EMPTY_TREE_SHA:」
場景:repo 只有 `develop`、沒有 remote、沒有 main/master,在 develop 或 feat 上跑 `lumos code-loop check`。
- `_codeloop_local_push_old` 回全零,`_push_range_start` 找不到主線就回空樹。
- 我實跑的 `_codeloop_default_range` 回 `('4b825dc6…', '4b825dc6…..HEAD', None)`。這在原本 `_lens_default_base` 回 None 時是 fail-open。
- 後果是每次本機 check 或 pass 的機械兩道,都對整個 repo 做 pitfalls 與 lint-new。我的 2 個提交的小 repo 結果是 OK。像 lumos 這種 1900 多個提交的 repo,在只有 develop、沒有遠端的狀態下,這次本機 check 的範圍會變成全 repo。
- 推送閘本來就這樣算(新分支首推從空樹),所以這是「本機跟推送一致」的取捨,不是洞。我沒能量出大 repo 的實際耗時。⚠ 交編排者裁:計劃有沒有寫明這個形狀可接受。

### F2 簿記檔白名單的說明註解被新區塊隔開
severity: minor
blocking: 否
file: `scripts/lumos`,新增 `_FINISH_ORDER` 的那一段,diff 約 279–306 行
引句:「# 代碼審收尾的順序(Projects/代碼審收尾順序_計劃 範圍 2):單一來源。」
場景:原本「簿記檔白名單(單一源,兩個消費者…)這些檔是紀錄不是要合入的碼。」緊接在 `_TEST_DURATIONS_REL` / `_BOOKKEEPING_FILES` 前面。新區塊插在中間,白名單註解現在掛在 `_FINISH_ORDER` 上方,`_BOOKKEEPING_FILES` 前面沒有說明。純可讀性問題,行為沒變。

### 走過的路徑(判不影響)
- **推送範圍,逐形狀**
  - 一般增量:`pp_block_range_for` 現在也問 push-range。我實跑 `_push_range_start`,結果跟原本的「遠端舊值..頂端」等價或更寬(合過主線時是 `主線分岔點..頂端`,是頂端與遠端舊值之間所有改動的超集),沒有變少。
  - force-push 且舊值本機找不到:`git cat-file -e` 失敗就 `return 0`,照舊用 `pp_range_for` 從空樹算,沒變。
  - force-push 且舊值找得到:分岔點是舊值的祖先時用舊值,結果同原本;否則取歷史最長的分岔點,是超集。
  - 新分支首推、推標籤、只有 develop:沒有改變。推標籤跳過;只有 develop 的 repo 沒有主線候選,用遠端舊值;新分支首推走原本的路。
  - 刪除 ref 在迴圈前面就 `continue`。
  - 頂端已在某個主線候選上時,push-range 回 `頂端..頂端`,推送閘看到空範圍(新增的放行形狀):
    - 例如把別的 ref 推成已在 `origin/main` 或 `origin/HEAD` 的提交。
    - 被推的分支自己的遠端追蹤 ref 在 `_push_mainlines` 會被跳過。
    - 空範圍代表沒有新內容,不算變鬆。
- **資源鏡頭**
  - 每次 git 呼叫都經 `_lens_git`,預設 20 秒逾時,`subprocess.run(timeout)` 逾時會收掉子程序,新加的 `rev-parse @{push}`、`for-each-ref`、`merge-base` 沒有孤兒問題。
  - 掛鉤的 push-range 接了 `pp_stop_if_signaled`,rc 128 以上會整支停下。
  - 時間預算:一次推 N 個 ref,每個 ref 多一次 lumos 啟動,我量到約 1 秒一次(90802 行單檔)。推 50 個分支多約 50 秒,可以接受。
  - 記憶體:`_kt_bj_read` 有後備分支時,把 23MB 的治理帳多掃一次(只解碼命中的行),成本約倍增,不是二次方。`_fix_changed_tests` 只在「標已修卻沒改動」時才走,每次核對只走一次,而且同一函式裡 `_platform_test_index` 本來就走同一套測試檔,沒有新增量級。
- **其他**
  - `_codeloop_default_range` 回傳改成三元組,三個呼叫端(`79827`、`86870` 與盲判)都已更新。
  - `_kt_sit_shift_evidence` 的邊界(舊答案沒有材料起點、證據不在舊材料內、平移後出了段範圍)都回空字串加重填註記,不會寫出錯的行號。
  - `carried_from` 的檢查(要是字串、等於寫入分支就拿掉、對方分支要有表態紀錄)接得起來。
- **圖譜鏡頭**:這次沒附固定席節點,不逐條答。從 diff 看,表態與留痕過期的規則沒有放寬,只加了點名原因句與順序提示。

我的暫存目錄已刪(只刪自己那一層),沒有改動被審 repo。

總結:整份最高等級同檔首那一行
