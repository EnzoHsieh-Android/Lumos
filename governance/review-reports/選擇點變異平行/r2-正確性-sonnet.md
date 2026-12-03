severity: major

## C1 現場清單只在建樹成功後才記 `wt`,建樹中被收的份留下永遠清不掉的鎖定登記
severity: major
blocking: 是

照字面實作,`wt` 這行是在 `_isolated_worktree` 登記 `_KILL_WT_LIVE` 的同一處寫的。那一處在 `git worktree add` 成功之後。而 `mkdtemp` 與 `worktree add` 之間(大 repo 要幾秒到幾十秒),子程序被 SIGKILL 或第二段強制結束時,主程序的現場清單裡沒有這棵樹。

我實測了 20000 檔的 repo:`git worktree add` 跑到一半被 killpg 殺掉,結果如下。
- 登記資料夾裡留下 `locked`,內容是 `initializing`。
- `git worktree remove --force <樹>` 失敗,訊息是 `cannot remove a locked working tree ... use 'remove -f -f'`。
- 先刪掉資料夾,再跑 `git worktree prune -v`,什麼都沒清。`worktree list` 仍永遠列著那筆 locked 登記。

這會造成三個問題。
- 第三段 `reap()` 收子程序整個群組時,正在跑的 `git worktree add` 也在同一群組,必被殺。這個情境是第三段本身造成的。
- 第三段寫的「`worktree remove --force` → 刪資料夾 → `worktree prune`」對這種殘骸無效。
- 一天後的 `_isolated_worktree_sweep` 同樣用 `remove --force` 加 `prune`,也清不掉。每次被殺就多一筆永久殘骸。

違反 S9、S10「結束後應沒有殘留的工作樹」。

`wt_end` 也有同類空窗。`_KILL_WT_LIVE.pop` 在 finally 的最前面,在 `worktree remove`、`rmtree`、`prune` 之前。若 `wt_end` 寫在 pop 那處,收樹到一半被殺的樹會被當成已結束。

file: `scripts/lumos:28829`(`_KILL_WT_LIVE.update` 在 `git worktree add` 之後)、`scripts/lumos:28835`(`_KILL_WT_LIVE.pop` 在移除之前)。

建議改法:
- `wt` 意圖行在 `mkdtemp` 之前或之後立刻寫,記上層暫存資料夾與 repo,不等 `worktree add` 成功。
- `wt_end` 在 `rmtree` 與 `prune` 都做完之後才寫。
- 第三段收樹改成 `worktree remove --force --force`,失敗再刪資料夾,最後 `prune`。
- S23 補一案:子程序卡在 `worktree add` 時被殺。

引句:「每開一支測試程序群組、每建一棵隔離工作樹,就追加一行」

## C2 停止段數的「先送、再改段數」不是原子動作,使用者訊號與異常收尾交疊時會送出第二個 SIGTERM
severity: major
blocking: 是

第二個 SIGTERM 在子程序眼裡就是強制結束。它會直接 `os._exit`,不寫 interrupted 的 run,也不寫結果檔。見 `scripts/lumos:79076`:`if len(st.got) >= 2` 就呼叫 `_situation_rule_force_exit`。

計劃寫的順序是「檢查、送、再改段數」。這樣的 `send` 有兩個漏洞。
- 使用者訊號的處理器跑在主執行緒,會插進同一個執行緒的異常收尾或第一段迴圈。處理器在 `os.kill` 與段數更新之間重入,檢查照樣通過,同一份被送兩次 TERM。`_BtProcs._cond` 是 RLock,重入不會被擋。
- 跨執行緒也一樣。讀取執行緒在就緒時補送第一段 TERM,同時主執行緒的 `on_first` 也在送,中間沒有任何互斥。

「popen 進行中」那份的補送正好落在這個競態上。這違反 S7「每份恰好一個 SIGTERM」,也違反〈用詞〉停止段數寫的「每份最多收到一個第一段」。

另一個問題:〈範圍〉4 只說共用等待函式收「出錯時的收尾函式」。`_run_bound_tests` 的出錯是例外,放進 `errs`。「某份異常結束」是正常回傳,不是例外。字面照做,別份不會被停,會跑到截止時間。計劃沒寫由誰、在哪條執行緒觸發停止流程。這也直接決定 C2 的競態發生在主執行緒還是工作執行緒。

建議改法:
- `send` 改成先「認領」再送:在持鎖狀態下判斷並把段數改成目標段,之後才 `os.kill`。
- 這個鎖要能在處理器重入時不死結,例如認領只用單一原子操作。
- 寫明「異常結束」怎麼觸發共用函式的出錯路徑,以及停止流程跑在哪條執行緒。
- S7 補一個讓處理器在 `send` 中途重入的案例。

引句:「只在 這份已就緒、程序還活著(`poll()` 是 None)、而且記的段數小於要送的段 時才送一次 SIGTERM,送完把段數改成那一段」

## C3 `on_force` 沒有保證一定走到 `os._exit`,第三次訊號還會重跑一次強制流程
severity: major
blocking: 是

現行 `_situation_rule_force_exit` 的設計是「不等收尾(收尾卡住時這是唯一的出口)」。計劃把第二段與第三段整套塞進 `on_force`,並在它之前呼叫。有三個問題。

1. **沒有 try/except 保護。** `_on` 對 `on_first` 有 `except Exception`,計劃沒說 `on_force` 也有。`on_force` 裡任何例外都會從處理器噴進主執行緒的任意位置,`os._exit` 沒機會跑。可能的例外來源有現場清單、`rmtree`、OSError。
2. **會卡住且沒有時限。** 等 EOF 加等結束最多 10 秒,`reap` 最多等 30 秒。每份每棵樹的 `git worktree remove` 與 `prune` 都是無逾時的 `subprocess.run`。使用者看到卡住會再按一次。
3. **第三次訊號會重入。** `_on` 在 `len(st.got) >= 2` 時每次都叫 `_situation_rule_force_exit`,所以第三個訊號會巢狀進來,把 `on_force` 再跑一遍(再等 10 秒、再 reap),而不是直接 `os._exit`。

「呼叫一次」靠的是字面,程式沒有守衛。S8 的「15 秒內 rc 2」在 git 掛住或重入時不成立。

建議改法:
- `on_force` 外包 `try/finally`,保證 `os._exit`。
- `on_force` 加「已在強制中」旗標,第三次起直接 `os._exit`。
- 第三段的 git 呼叫加逾時。
- 補一個強制中再按一次的測試。

引句:「主程序在這裡做停止流程第二段與第三段,再用 `shutil.rmtree` 刪掉自己的 `lumos-ckshard-` 暫存資料夾,之後照現行印訊息、`os._exit`」

## C4 沒開或沒結果檔的份,「還有 N 個沒跑」與統計的沒跑數會少算
severity: minor
blocking: 否

合計的 `unrun` 只來自各份結果檔。三種情況在結果檔裡都沒有數字:
- 停止中旗標下記成「沒開、算中斷」的份。
- 異常結束的份。
- 在子程序 `os._exit` 之前被強制結束的份。

這些份分到的壞法數沒有進任何地方。使用者收到的「還有 N 個沒跑」比實際少,可能少到 0。rc 仍是 2,所以只是數字與提示失真。主程序其實知道每份分到幾行。

建議改法:這三種份的沒跑數改用主程序自己分到的行數,減去能從帳讀到的已判完數。至少用「分到的行數」當上界。

引句:「用整批數字印一次「還有 N 個沒跑」(各份 `unrun` 加 left」

## C5 被主程序自己收掉、沒收到 TERM 的份,可能被當成「異常結束」再觸發一輪停止流程
severity: minor
blocking: 否

計劃只說「已送過中斷訊號後才異常結束的份,算中斷」。第一段對「已開完、還沒就緒」的份和「期限到了仍沒就緒」的份用的是 `_kill_proc_group`(SIGKILL),沒送任何訊號。這些份的回傳碼是 -9,也沒有結果檔。字面照做會:
- 印「第 k 份異常結束(rc=-9)」。
- 啟動第二套停止流程。那套流程的第一段期限是「至少 60 秒」,跟使用者那條「不設期限」的第一段打架。
- 在使用者只按一次時就進第二段強制 TERM。

建議改法:在 `_BtProcs` 記每份「主程序已動過手」(送過 TERM 或收過群組),判斷異常結束時看這個旗標,不看有沒有送過訊號。

引句:「主程序自己已送過中斷訊號後才異常結束的那幾份,算中斷、不印異常那句(現場清單照收)」

最嚴重 severity:major;blocking 共 3 條
