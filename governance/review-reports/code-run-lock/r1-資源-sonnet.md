severity: minor

## F1 持有者檢查用的 `lsof` 沒有時間上限,它卡住時看門狗連每日治理都不判,也不出任何訊息
severity: minor
blocking: 否
引句:「list="$(lsof -nP -- "$1" 2>/dev/null || true)"」
依據: repro: 在臨時目錄複製 `run-lock.sh` 與 `wrapper-watchdog.sh`;健康檔設成 37 小時前;用 python 先 `flock` 住看門狗的鎖檔,檔內寫不存在的程序編號;`PATH` 前面放假的 `lsof`(`exec sleep 40`)與假的 `osascript`、`open`;用 `/bin/bash` 跑看門狗,12 秒後觀察。
```
alive after 12s: True
state file exists: False notes exists: False
out: ''
```
- **位置**:`governance/run-lock.sh:142`,在 `_run_lock_orphan` 裡。
- **順序**:`lsof` 跑在 `_run_lock_problem` 之前,所以它卡住時連「這次不跑」那句都還沒印。
- **看門狗**:`run_lock_take` 排在判每日治理之前。卡住就永遠走不到判定,排程也不會再起第二份。這跟腳本註解「自己的鎖壞掉時照樣把該看的看完」相反。
- **每日治理與自主迴圈**:原本應該回離開碼 3,變成掛住不結束。每日治理掛住後,握鎖的子程序就算結束了,排程也不會再起新的一份。看門狗 36 小時後仍會喊逾期。
- **觸發條件**:要同時有「子程序握著鎖」和「`lsof` 卡住」(例如掛著失聯的網路磁碟)。第二項我是用假的 `lsof` 模擬的,沒有在真的失聯磁碟上重現。兩個條件都少見,所以列 minor。
- **表態記錄**:`infra-timeout satisfied — governance/run-lock.sh:219` 只涵蓋重試迴圈的 2 秒上限。`lsof` 和上鎖用的 `python3` 都沒有時間上限。

## 其他鏡頭的逐項結果(沒有另立發現)

**子程序與鎖描述子**
- 看門狗的通知在子殼裡關掉了 7 號,`t_run_lock_watchdog_own_lock` 有對應斷言。
- 每日治理的 9 號、自主迴圈的 8 號會傳給 bash 直接叫的子程序。這是計劃寫明的刻意行為,留下時回離開碼 3 而不是安靜讓行。
- 我讀了 `ai-governance-research.sh`,沒有背景執行或常駐程序的寫法。`claude -p` 自己會不會留下握鎖的子程序,我沒有實測。

**時間預算**
- 最多等 2 秒那段,超時的結果是回報有問題、不進場,不會放行。
- 60 秒容許在時鐘往前調時只會誤報,筆記已寫明。
- 10 分鐘與 36 小時兩個門檻,我沒找到慢機器上的具體失敗場景。

**記憶體**:改動沒有整份讀大檔的地方。鎖檔只讀兩行。

**測試起的程序**
- `_RunLockScene.close()` 對每個程序群組送 KILL。停在插入點、持鎖探針和 `sleep 120` 都有上限,測試中斷後最多殘留約兩分鐘。
- `_rl_hogs` 的忙碌迴圈沒有上限,只靠 `finally` 或整組被殺來收。改動前的舊測試是同一種寫法,所以不列發現。

**證據包與 manifest**
- E0f0、E728、Ee7b、E2bc、Efac 是棧別提問,不是具體缺陷。Ec50(逾時)的判讀併入 F1。
- manifest 的 183 筆全是測試檔的 ruff 風格類告警,跟資源鏡頭無關,我沒有逐行開檔判。

**固定席筆記**
- `測試假綠形態`:新測試有 `★前置★` 斷言,沒看到破壞。
- `授權與歸屬`:`run-lock.sh` 帶了 SPDX 兩行,也沒動授權檔白名單。
- `autonomous-iteration-loop` 與看門狗:除 F1 那個情況外,資源面不影響它們宣稱的行為。
- `anchor-integrity`、`cross-family-audit`、`arch-alignment-lens`、`test-quality-handbook`、`測試執行器`:跟程序、時間、記憶體這個鏡頭無關。其餘只列名的節點我沒有打開。

**沒做的事**:我沒有跑 `scripts/test_lumos.py` 的任何子集,上面的重現只用了複製出來的兩支腳本。臨時目錄 `/tmp/lumos-seat-work/code-run-lock/資源-sonnet` 已刪。

最高嚴重度:minor

claude-sonnet-5-6
