severity: minor

圖譜鏡頭:派工詞尾端的 LUMOS-LENS 寫「鏡頭計算超時、沒附固定席節點」,是備援段,不是合約,我沒有逐條可答的節點。我另外查了 hook 與推送範圍的改動有沒有讓推送閘變鬆,結論見下。我在副本跑了 `-k finish_order`(11 條)與 `-k push_range`(24 條),全部通過。

## 推送範圍改動會不會讓推送閘變鬆

我拿 `lumos push-range` 與 `_push_range_start` 的真代碼逐形狀走,結論是沒有變鬆。

- **一般增量(遠端舊值本機找得到)**:起點是遠端舊值(`_push_pick_base`:每個分岔點都是舊值的祖先就用舊值)。範圍跟原本的 `舊值..頂端` 一樣。
- **force-push 後舊值本機找得到**:分岔點是舊值祖先時起點是舊值,跟原本一樣。分岔點不是舊值祖先時(重定基底)起點變成分岔點,範圍只會變大。
- **force-push 後舊值本機找不到**:`pp_block_range_for` 在 `git cat-file -e` 失敗時直接 `return 0`,維持 `pp_range_for` 的空樹,沒有變鬆。
- **新分支首推**:全零舊值會往下走到 push-range,跟原本一致。
- **合過主線再推**:起點移到主線分岔點,不再把主線帶進來的別人改動算成這次的。範圍比 `舊值..頂端` 多出的是已推過的分支提交,所以只會多擋,不會少擋。
- **推標籤**:`refs/heads/*` 條件不成立,照 `pp_range_for`。
- **一次推多個 ref**:每個 ref 各自呼叫一次,`_PP_BR` 逐次覆寫,沒有串用。
- **repo 只有 develop、沒有 main/master**:`_push_no_mainline` 在舊值找得到時用舊值,找不到時用空樹,沒有變鬆。
- **分離 HEAD**:本機預設範圍的條件 `branch == "HEAD"` 走回原本的 `_codeloop_default_base`。
- **頂端已在主線上**:回傳 `頂端..頂端`,空範圍。這只發生在沒有新東西可推的情況。
- **提醒檔(範圍 8)**:`read -r _ _lsha _rref _` 的欄位對得上,只提醒、不擋。

## 作者自報兩句的查證

**「非 main 分支、沒有主線也沒有遠端時,本機 check 從空樹算」不完整,在 main 上也一樣。** 我拿 `430c319e` 的舊版與新版對同一個 repo 跑 `_codeloop_default_range`,見 F1。

**「後備盲判票的合併放在 `_kt_bj_read`」屬實。** 只有 check 的路徑(`_kt_sit_verdict_one`)吃得到後備票,見 F4。

### F1 本機只有 main、沒有遠端時,check 從放行變成整段歷史從空樹算
severity: minor
blocking: 否
file: `scripts/lumos:86686`(`_codeloop_default_range`)、`scripts/lumos:73179`(`_push_range_start`、`_push_no_mainline`)
引句:「分離 HEAD、或版本不是 HEAD,照舊 _codeloop_default_base。」
場景:本機 repo 簽出 `main`,沒有遠端也沒有 `refs/remotes/*/main`。
- 舊版:`_lens_default_base` 把本機 `refs/heads/main` 當候選,`merge-base == HEAD`,回傳 `(HEAD, None)`,放行。
- 新版:`_local_mainline_extras` 把目前分支拿掉,沒有主線候選,舊值是全零,`_push_no_mainline` 回空樹,範圍變成 `4b825dc6..HEAD`。`code-loop check` 與 `code-loop pass` 的機械兩道會拿整段歷史去判 tier 與新增告警。
重現:我建了 `git init -b main` 加兩個提交的 repo,舊版輸出 `('accec76c…', None)`,新版輸出 `('4b825dc6…', '4b825dc6…..HEAD')`。
說明:這跟第一次推送 main 時推送閘從空樹算是同一個口徑,所以是刻意一致,但計劃沒寫這一點。

### F2 `_codeloop_bookkeeping_code` 變成死碼
severity: minor
blocking: 否
file: `scripts/lumos:78839`
引句:「簿記資料夾底下這幾支裡有沒有程式檔(有就不算簿記)→ 布林;判不了回 unknown。判法在 _codeloop_bookkeeping_code_files。」
場景:`_codeloop_record_valid_ex` 改呼叫 `_codeloop_bookkeeping_code_files` 之後,布林版在 `scripts/lumos` 和 `scripts/test_lumos.py` 都搜不到呼叫者。留著會讓人以為有人用它,而且兩支的判法得同步維護。建議刪掉,或讓 `_codeloop_record_valid_ex` 繼續呼叫它。

### F3 `_codeloop_pass_mech` 的擋下訊息仍寫舊範圍
severity: minor
blocking: 否
file: `scripts/lumos:76968` 附近
引句:「代碼審還不能記通過:新增告警與表態兩道要先過(跟推送前同一份判定;範圍是跟主線的分岔點到 HEAD)。」
場景:這次改動後,分支已經推過時本機範圍是「本機的遠端舊值..HEAD」,不是「主線分岔點..HEAD」。照訊息理解範圍的人會判斷錯。這是內部不一致。

### F4 盲判的 CLI 讀票沒帶後備分支,樣板與重複判斷會跟 check 不一致
severity: minor
blocking: 否
file: `scripts/lumos:79862`(`cells = _kt_bj_read(repo_root, branch)`)
引句:「cells = _kt_bj_read(repo_root, branch, bj_raw, fallback=_cf if isinstance(_cf, str) else None)」
場景:表態帶 `carried_from`、目標分支沒有盲判票時,check 會用來源分支的票放行。但 `lumos code-loop blind-judge --template` 與寫入前的 `skipped` 判斷只讀目標分支,所以樣板還是叫人重判已被後備票滿足的格。結果是白做一輪盲判,不會變鬆。

### F5 舊答案沒有 material 時,證據一律清空,即使段材料起點沒動
severity: minor
blocking: 否
file: `scripts/lumos:86569`(`_kt_sit_shift_evidence`)
引句:「估不到的三種都清空:舊答案沒有 material(本案之前寫的)、evidence 不在舊材料內、平移後不在新段的 where 內。」
場景:升級後第一次 `--carry`,舊答案都沒有 `material` 欄,位移其實是 0、證據本來還對,現在仍被清空並加註記,要全部重填一次。這是一次性的過渡成本,計劃有寫,所以只列為 minor。

## 沒有找到問題的部分

- 修正關卡的 `test-gap` 類別與 `_fix_changed_tests`:有包 `try/except`,只在「標了已修但沒改動」時才算。
- `reread-record` 的 `--report` 預設路徑:檢查 `is_file`,擋下訊息有講預設路徑。
- `_FINISH_ORDER` 與 `_finish_order_hint` 五處:`_disp_expired` 比對的字串 `表態記錄過期` 與 `scripts/lumos:86407` 實際產生的字串一致。
- 過期原因句點名:檔名經 `_kill_esc` 跳脫,最多五支。

我只在副本讀碼與跑測試,沒動 `/Users/enzo/harness/lumos-finish-order`。依派工詞,臨時目錄 `/tmp/lumos-seat-work/code-代碼審收尾順序/通才-sonnet` 之後交給編排者用 `rm -rf /tmp/lumos-seat-work/code-代碼審收尾順序/通才-sonnet` 刪。

總結:整份最高等級同檔首那一行
