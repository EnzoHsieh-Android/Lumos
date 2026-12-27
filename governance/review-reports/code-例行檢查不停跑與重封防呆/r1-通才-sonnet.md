severity: minor

沒找到 blocker 或 major。以下六條都是 minor,F1、F2、F3、F5 有實跑重現。

### F1 背書平手時按問題「筆數」挑最差,筆數相同就變成看檔案先後
severity: minor
blocking: 否
引句:「worst = max(worst, probs, key=len)」
依據: repro: 用假的 ctx 直接呼叫 `_secev_judge_guard_kill`,兩筆同深度、同時間,只調換先後
```
('killed_unattributed', 'survived') ['kill_unattributed'] ['invalid']
('survived', 'killed_unattributed') ['survived'] ['failed']
```
- **哪裡壞**:`scripts/lumos:12124`。各只有一個問題時,`max` 取檔案裡排前面那筆。
- **後果**:沒咬住(`survived`,failed)會被回報成 invalid 的 `kill_unattributed`,照 `first_fix` 去修會修錯東西。多個配方時,兩個弱問題(invalid)還會贏過一個 `survived`(failed)。
- **閘的結果**:仍然擋下,例外蓋得住的範圍也不因判定種類而異,所以列 minor。
- **改法**:把各筆的 `probs` 全部接起來回傳。`_secev_judge_item` 本來就會去重,並用 `_SECEV_RANK` 取最差,結果與順序無關,也比現在短。
- **測試缺口**:`t_secev_same_second_takes_the_worse` 只斷言合格或擋下,抓不到這個。

### F2 「保留題不能放進 repo」的檢查,路徑換個大小寫就繞過
severity: minor
blocking: 否
引句:「if any(folder.resolve().is_relative_to(t) for t in worktrees()):」
依據: repro: 在臨時 repo 上呼叫 `check_seal`,第二次把路徑中的 `/repo/` 改寫成 `/REPO/`
```
…/通才-sonnet/repo/in 擋: …/repo/in 在這個 repo 裡,保留題不能放這裡
…/通才-sonnet/REPO/in 放行
```
- **哪裡壞**:`governance/eval/route-benchmark/run.py:153`。macOS 預設的檔案系統不分大小寫,`resolve()` 不會把大小寫改回磁碟上的寫法,`is_relative_to` 只比字面。
- **後果**:`--holdout` 打成不同大小寫時,保留題會封進 repo 裡,之後可能被提交出去。
- **定級理由**:要手打出不同大小寫,之後還要有人提交才會外流,所以列 minor。
- **改法**:沿 `folder` 與它的各層上層,用 `os.path.samefile` 逐一比對各工作樹。

### F3 舊位置根本沒有鎖檔,也可能印「判不出上一版」並叫人刪檔
severity: minor
blocking: 否
引句:「[ -z "$why" ] || _run_lock_say "★判不出上一版的 $name 是不是還在跑($old:$why),這次照常跑★——確認沒有舊版在跑之後,把那個檔刪掉就不會再講:」
依據: repro: PATH 前面放一支會先往 stderr 印一行警告的 `python3` 包裝,假 HOME 裡沒有任何舊鎖檔,呼叫 `run_lock_take`
```
★判不出上一版的 probe 是不是還在跑(…/home/.local/state/lumos/run-locks/probe-….lock:python3: warning: noisy shim),這次照常跑★——確認沒有舊版在跑之後,把那個檔刪掉就不會再講:
  rm '…/probe-….lock'
rc=0
```
- **哪裡壞**:`governance/run-lock.sh:240-242`。取鎖那段用 `2>&1` 收輸出,改動前成功路徑不看 `why`,現在任何非空內容都當成「舊位置判不出」。
- **後果**:python 包裝或站台套件往 stderr 印字的機器,每次都多一段假警告,指令指向不存在的檔。刪了也不會停。
- **改法**:判不出的原因加固定前綴,或只收 stdout、把 stderr 分開處理。

### F4 只跑健檢時健檢自己也失敗,看門狗和 doctor 都不講
severity: minor
blocking: 否
引句:「elif [ -n "$partial" ]; then」
依據: file: `governance/wrapper-watchdog.sh:359`
- **輸入**:放鎖的資料夾用不了,同一次 `doctor --ci` 回非零,健康檔是 `steps.doctor=5`。
- **走到哪**:看門狗的 `partial` 分支排在列失敗步驟的分支(359 行)之前。`scripts/lumos` 的 `run_doctor` A1 段同樣先進 `mode == "partial"`。
- **壞在哪**:兩邊只講鎖的原因和修法,健檢抓到的問題要等鎖修好、完整跑一次才會浮出來。測試只驗健康檔記到了 5,沒驗有人講。
- **改法**:`steps.doctor` 非零時,說明裡加一句「健檢本身也失敗」。

### F5 併發寫帳的測試,把修法整段還原後在 macOS 上照樣全綠
severity: minor
blocking: 否
引句:「x._ledger_write_once = split」
依據: repro: 複製一份 `scripts/lumos`,把 `_append_governance_log` 還原成鎖外看帳尾加 `open(path,"a")`,再用同一支 `t_doctor_ledger_concurrent_writers` 去跑
```
★同時寫:一筆不少、沒有壞行也沒有空行★ True (0, 7209, [b'', b'', b'', b''])
★對照組:分兩段寫時量得到壞行★ True 6
```
- **哪裡壞**:`scripts/lumos_tests/test_run_lock.py:746` 起。
- **原因**:還原後健檢寫帳不再經過 `_ledger_write_once`,對照組的壞行只來自 `_gate_event` 那 8 筆,照樣大於 0。
- **範圍**:只在 macOS 驗過。Linux 上有過同型紅燈的前例,CI 有機會抓到,但要靠時序,所以列 minor。
- **改法**:加一個確定性斷言,例如記下 `_append_governance_log` 呼叫寫入器時帶了 `heal=True`,或由測試先握住帳檔的 `flock`,斷言寫入會等。

### F6 備份或換檔失敗時丟堆疊,寫一半的備份會讓之後每次重封都停住
severity: minor
blocking: 否
引句:「spare = target.with_name(f"{lang}-舊題-{hashlib.sha256(old).hexdigest()[:12]}.sealed")」
依據: file: `governance/eval/route-benchmark/run.py:403`
- **輸入**:`--replace` 時磁碟滿或保留題資料夾唯讀。
- **走到哪**:`keep_old` 的 `open("xb")` 與 `replace_file` 丟 `OSError`。`main` 只接 `CaseError` 和 `StackError`,所以跑完很久的證明後噴堆疊,沒有「封存沒做完」。只有寫索引那步有包。
- **後果**:磁碟滿留下半個備份檔。之後每次都撞 `FileExistsError`、比對不符,只印「舊題備份不成,…內容對不上」,沒說要刪哪個檔、怎麼復原。
- **未實跑**:這條是讀碼得出的。

### 證據與固定席
- **誤報**: E066946fc2d0e, E008902253bf6, Ede33d44ac6e9 理由:第一筆在短命的 `python3 -c` 裡讀一次檔,第二筆用了 `with`,第三筆的描述子在 `finally` 裡關掉。
- **棧別題**:E0f0c12916df8、Efd5da2dd1c6e 是提問清單,三條表態沒找到可反駁的地方。
- **固定席筆記**:
  - `design-loop` 處置閘與 `guard-kill` 兩條合約沒被碰到,這次只改背書的讀法。
  - `測試假綠形態` 的「還原要翻紅」,F5 那支在 macOS 上沒做到。
  - `每日治理看門狗` 與 `排程整跑鎖` 的行為有改,缺口見 F3、F4。
  - 其餘只列名的節點沒有逐篇開。

### 查過、沒報問題的部分
- `_append_governance_log` 改走鎖內寫法:`lumos` 裡只有 `_ledger_heal_locked` 一處 `flock` 帳檔,沒看到同程序重複上鎖的路徑。
- 舊位置探鎖的離開碼 15、`daily-governance.sh` 只在 `unusable` 時退成只跑健檢、看門狗的新狀態字串:讀碼沒看到錯。
- 沒跑整套測試,也沒跑 `-k` 子集。我的臨時目錄已刪,repo 沒寫任何檔。

最高等級:minor
