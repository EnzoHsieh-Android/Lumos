severity: minor

主要問題修好了:執行器排過隊就重新啟動自己,改壞主程式或測試會變紅。我沒找到會讓紅變綠的具體路徑,只有三個 minor。

## F1 排隊中改檔的「請重跑」原因,在規格閘那條路被蓋掉,合約測試閘的訊息也講錯
severity: minor
blocking: 否
依據: repro: 載入修後的 `scripts/lumos`,呼叫 `_spec_gate_verdict(None, False, "unproven", "排隊期間專案被改了(x),…請重跑一次")`
```
('weak', '弱證據:一支都沒跑到(匯入錯、檔名錯、環境缺?)')
```
引句:「why = f"排隊期間專案被改了({moved}),要跑哪些是排隊前算的,這次沒跑;請重跑一次"」

- **規格閘那條路**:`_spec_gate_verdict` 只對撞名、C#、模組指令表、Swift 這幾種標記保留原說明。這句沒有標記,整句被丟掉。用 `_spec_gate_judge_items` 的規格閘條款、相依回歸、推送前與修正關卡,使用者會去查匯入錯或檔名錯,看不到「重跑就好」。
- **合約測試閘那條路**(讀碼判斷,未實跑):這個結果會落到 `unfilterable`。訊息會先說「指令跑完回成功」,實際上一支都沒跑。接著叫人查 `.lumos/config.json` 的 `test.run_cmd`,還附上 `--skip` 的跳過指令。帳本也記成「證不出測試真的跑過」的擋下。
- 三條路都沒有把它當成綠。
- **歸因:有證據的修復回歸。** 這句話和這條分支是本次才加的。`git show 40b0d241e2fc:scripts/lumos | grep -c "def moved\|排隊期間"` 得 0;修後的行為見上面的重現。

## F2 `moved()` 抓不到 `git rm`,也抓不到刪掉的未追蹤檔
severity: minor
blocking: 否
依據: repro: 臨時 repo 裡建 `_TestSlot`,設 `waited=5.0`,改動後呼叫 `moved()`
```
rm(未暫存) -> 'a.py'
git rm(已暫存) -> ''
刪未追蹤檔 -> ''
git checkout 舊內容後改回索引外 -> 'a.py'
```
引句:「目前的提交,加上每支檔的狀態時間(工具自己一直在寫的帳本與寫到一半的暫存檔不算)。刪掉的檔看它原本那層資料夾有沒有動過。」

- 清單來自 `ls-files --cached --others`。`git rm` 之後那支檔已不在清單裡,提交也沒變,所以根本沒走到「看資料夾」那一步。
- 排隊中有人 `git rm` 或刪掉未追蹤檔,會回「沒改」,照排隊前算的清單跑。這跟說明文字不一致。
- 我推想不會變綠(未實跑):測試是對現在的磁碟跑,綁的測試不見時,本 repo 的 `-k` 會因 0 支而紅。
- 新測試的「刪了檔」只蓋到未暫存的 `rm`。
- **歸因:有證據的原有漏查。** 修前完全沒有偵測(同上,grep 得 0),修後仍漏這兩種。

## F3 選擇點那條路,排隊中多了提交不會被發現
severity: minor
blocking: 否
依據: file: scripts/lumos:112113(`_infect_head_moved`);`cmd_guard_kill` 裡呼叫 `slot.moved` 的那段
引句:「# 排隊前讀的只有設定,與從筆記讀的壞法;程式與測試在隔離樹裡,那時才從提交取」

- 這句對 `recipes_override` 的呼叫端(choice-kill)不成立。它的壞法是排隊前依 `self.head` 的內容算好的,而 `moved()` 在這條路只看 `config.json`,不看 HEAD。
- **失敗場景(未能重現)**:排隊中有人提交了一支新測試。隔離樹取新的 HEAD,某個原本存活的壞法變成被殺掉,結果卻記在舊的 `self.head` 名下。
- 只有觀測那一段有查「HEAD 已變」。新 HEAD 那邊看起來會把舊 `at_sha` 的紀錄當過期(讀碼,未驗),所以影響有限。
- **歸因:有證據的原有漏查。** `_infect_head_moved` 在修前版本就有(`git show 40b0d241e2fc:scripts/lumos | grep -c _infect_head_moved` 得 2),主判定路徑修前沒查 HEAD,這次也沒補。實際行為未跑。

## 兩問

**① 問題修好了嗎?** 執行器這邊修好了,主程式兩條路大致修好,剩 F2、F3 兩個邊角。

實跑結果(修後版本,拋棄式 HOME):
- `t_slots_waited_run_reads_again`:9 過 0 紅。改壞主程式會紅,改壞測試會紅,後來新增的測試也跑到。
- `t_slots_changed_while_waiting`:27 過 0 紅。

重新啟動那一步(讀碼判斷,沒另做 `-m`、`-c`、`-u` 的實驗):
- `sys.orig_argv[1:]` 保留直譯器旗標與原參數。目前目錄在重啟前沒換過,相對路徑可用。程序編號不變。
- 不會無限重啟,也不會再排一次:`carried()` 回的名額 `waited=0`。
- 對話擋全套的判斷不會重複記帳:`CLAUDECODE` 在重啟前已從環境拿掉,重啟後不判。
- 等到上限時 `missed` 會帶過去,既有的 S7 有斷言,這次沒跑那支。
- 子程序預設 `close_fds=True`,帶不走名額。`CARRY` 有比對程序編號。
- 被硬砍時鎖隨程序結束釋放,這點沒實測。

**② 弄壞別的嗎?** 沒找到行為上的破壞,只有 F1 的訊息問題。
- 合約測試閘、規格閘、修正關卡都不會把「證不出」當綠。
- `kill-add --try` 遇到擋下回傳 2,原因會印在 stderr。
- `moved()` 排除了帳本與暫存檔,沒看到會大量誤報的來源。
- 新測試這次沒假紅。但 `reads_again` 在負載約 118 時跑了 63.3 秒,上限 180 秒,執行器標了「餘裕不足 3 倍」。
- Linux 沒測。`keeps_slot` 與 `grant_rules` 沒跑。

**角色卡**
- be-api-compat:`Grant` 新增的 `waited` 有預設值,舊呼叫端不受影響。
- be-authz:這次沒有端點,不適用。

**證據包** Efd5da2dd1c6e(py-eventloop):同意不適用,改動都是同步的命令列程式。

**固定席筆記**
- `bound-tests-gate`:「證不出就擋」沒被破壞,只是訊息見 F1。
- `guard-kill`:回傳碼優先序不受影響。新的提早回 2 不印 JSON,符合它明列的 rc2 例外。
- `測試假綠形態`:新測試有前置斷言證明真的排過隊,符合。
- `lumos-cli-read`、`lumos-cli-lifecycle`:改動沒碰搜尋過濾和 re-inject。
- `測試執行器`、`推送排隊`、`pitfalls-code-loop`:沒看到宣稱的合約受影響。

**備註**:派工詞寫的修前版本 `40b0d241ed9d` 在 repo 裡查不到,我用的是 `r4-repair-binding.json` 裡的 `40b0d241e2fc`。我的臨時目錄已照指定指令刪除。

總結:三個 minor,分別是重跑原因被蓋掉、`git rm` 與未追蹤刪檔漏偵測、choice-kill 沒查 HEAD。
