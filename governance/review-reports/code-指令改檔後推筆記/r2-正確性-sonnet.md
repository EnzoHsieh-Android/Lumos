severity: major

三條重大都是考題缺口:把必要行為改壞,`-k t_cmdpush` 的結果跟不改時一樣。讀碼沒有找到現行程式在這三處做錯。

整組考題我跑出 388 過、3 紅。三條紅都是部分複製那組(`t_cmdpush_failure_is_told_and_retried`)。換回 `3ba0d1771` 的掛鉤與考題,同一支也是 3 紅、第一條紅的名稱相同,所以不是這輪修補弄壞的。在我的環境裡,`clone --filter=blob:none` 印出 `filtering not recognized by server, ignoring`,缺物件的情境沒有成立。原因我沒查出來,推測跟我的中文臨時路徑有關,⚠ 未證實。

下面 F1 到 F3 的重現,都是在 `f4ef6691d` 的複本改 `scripts/hooks/claude/command-notes-hook.py`,三處一起改後跑整組考題:

```
(1) flush:  st["owed"] = [e for e in st["owed"] if e["by"][0] != os.getpid()]  →  st["owed"] = []
(2) resay:  拿掉 `if time.time() > e["by"][1] or not self.cf.alive(e["by"][0])`
(3) shoot:  st = old or self.cf.new_state(root)  →  st = self.cf.new_state(root)
$ lockf -k <one-test.lock> python3.14 scripts/test_lumos.py -k t_cmdpush
388 passed, 3 failed      ← 紅的只有上述那三條部分複製,跟不改一樣
```

### F1 印完清掉別人還沒講的話,考題照綠
severity: major
blocking: 是
依據: repro: 上方改壞 (1);單獨只改這一處跑 `t_cmdpush_killed_midway`、`t_cmdpush_parallel_commands`,紅 0 條
引句:「st["owed"] = [e for e in st["owed"] if e["by"][0] != os.getpid()]」

- **情境**:指令 A 存了「沒排進去、太大」的檔名,還在查筆記。同會談的指令 B 對同一工作區存了自己的話,接著印完清掉。
- **改壞後**:B 會連 A 那筆一起清。A 之後被砍,快照早已往前,那些檔名永遠沒人講。
- **缺口**:現行的 pid 過濾是對的,但沒有考題讓兩條指令的 `owed` 同時存在。
- **最小改法**:補一題,先放一筆活著的別人的 `owed`,讓本條存話並印完,斷言別人那筆還在。
- **歸因**:有證據的修復回歸(新機制帶進的考題缺口)。`git show 3ba0d1771:scripts/hooks/claude/command-notes-hook.py | grep owed` 沒有任何結果。

### F2 接手別人的話不看那條是否還活著,考題照綠
severity: major
blocking: 是
依據: repro: 上方改壞 (2);單獨只改這一處跑 `killed_midway`、`parallel_commands`,紅 0 條
引句:「lost = [e for e in st["owed"] if time.time() > e["by"][1] or not self.cf.alive(e["by"][0])]」

- **情境**:A 還活著、正在查筆記,同會談的 B 跑到 `resay`。
- **改壞後**:B 把 A 的話接走印一次,A 自己再印一次。「別的會談改的」「沒排進去」這些名單會重複出現。
- **缺口**:`killed_midway` 只驗「被砍的要接手」,沒驗「活著的不可接手」。卷證那批改壞只試過整段不接手。
- **最小改法**:補一題,`owed` 的 pid 填一個活著的程序、到期時間在未來,跑一條指令,斷言不印、那筆還在。
- **歸因**:有證據的修復回歸(考題缺口)。查法同 F1。

### F3 重拍時丟掉待推與沒講的話,考題照綠
severity: major
blocking: 是
依據: repro: 上方改壞 (3)
引句:「self.first(root, self.book.load(root), cur)」

- **情境**:快照記的提交不見了(`BaseGone`),當時待推清單裡還有排隊的檔,或 `owed` 裡還有話。
- **現行行為**:`first` 把舊存檔傳給 `shoot`(`command-notes-hook.py:356`),所以 `pending`、`owed`、`told`、`lost` 都留著。
- **改壞後**:換成全新存檔,排隊的筆記默默不推。重拍訊息只列未提交的檔,已提交的那些連名字都不出現。
- **另一個改法**:把引句那行的 `self.book.load(root)` 換成 `None`,單跑 `t_cmdpush_broken_state` 紅 0 條。這一個我沒跑整組。
- **最小改法**:在提交不見的考題裡,先塞一筆待推,斷言重拍後仍推出來。
- **歸因**:`shoot` 那行是有證據的原有漏查(`git show 3ba0d1771:…command-notes-hook.py` 第 323 行已有同一行)。`BaseGone` 那條路是這輪新增的。

### F4 新工作區快照先存、變動後算,中間失敗就永遠不推,訊息卻說會補看
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/command-notes-hook.py:416`
引句:「self.sort_out(root, st, cur, self.cf.fresh_tree(st, root, self.sub, dirty, cur["t0"], self.find_until()))」

- **情境**:同一條指令新開工作區並提交,`shoot` 已經把現在的樣子存檔,接著 `fresh_tree` 裡的 git 逾時。
- **結果**:`look` 印出「下一條指令會補看」。但快照已經是改完的樣子,下一條比不出任何東西。
- **最小改法**:這條路失敗時改講「沒看到」,或等 `fresh_tree` 算完才存快照。
- **歸因**:未判定。這是讀碼推得,沒有注入逾時實跑。舊版同樣是先 `shoot` 再 `fresh_tree`。

### F5 清存檔時可能刪掉還有待推的那份,待推的檔名不會再出現
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/_changedfiles.py:1052`
引句:「被刪的那個會談下一條會重拍並講明。」

- **情境**:全部存檔超過 200 MB,最舊的那份是某個子代理的,裡面還有排隊的待推。
- **結果**:它下一條只講「改了哪些檔沒看到」加未提交清單。排隊中而且已提交的檔沒有任何地方列出。
- **最小改法**:`trim` 跳過 `pending` 或 `owed` 非空、而且近期動過的存檔,或在計劃裡寫明這個限制。
- **歸因**:有證據的修復回歸。`trim` 是這輪新增的,讀碼推得,沒實跑。

### F6 「一次取的內容不超過 20 MB」沒算工作目錄那份
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/_changedfiles.py:838`
引句:「超過就不讀內容,只列檔名;推筆記時一次取的內容加起來也不超過這個」

- **情境**:5 支各約 19 MB 的未提交改動。`new` 是空值時走 `_now_text`,不進 `_fitting` 的額度。
- **結果**:逐支最多各讀 20 MB,新增行的文字可累積到約 100 MB。
- **影響**:註解與計劃的「總量上限」只管 git 取出的舊版。
- **最小改法**:把現檔大小也從同一個額度扣,或改寫那句話。
- **歸因**:有證據的原有漏查。`git show 93e259177` 的 `added_text` 同樣只量物件。沒量記憶體。

## 固定席筆記

| 筆記 | 判定 |
|---|---|
| lumos-cli-lifecycle(re-inject 合約) | 不影響。`scripts/lumos` 只改叫合併器時的編碼環境變數,沒碰 CLAUDE.md 注入。 |
| 改檔前推播 | 冷卻標記改取真路徑。同一支檔經捷徑與真路徑改到會共用冷卻,符合意圖;其餘只是抽出 `_voice_path`。 |
| 測試假綠形態 | 本輪考題對 F1 到 F3 沒有守住,見上。合約綁定的考題本身沒動到。 |
| guard-kill、lumos-cli-read、bound-tests-gate、pitfalls-code-loop | 不影響。`scripts/lumos` 的改動只在 `_sync_global_hooks`。 |
| 測試執行器 | 不影響。新增的是一般考題。 |
| 只列名的那些 | 沒有逐篇打開。 |

## 查過、判為沒問題

- **拆函式**:`_fitting`、`_contents`、`_now_text`、`_added` 對照 `93e259177` 的 `added_text`,`want` 順序、「大」與「缺」的判法、`new==""` 的處理讀起來一致。
- **`resay`**:在工作區鎖內,兩條不會同時接手。接手那條再被砍,會以新 pid 存回,下一條能再接。
- **35 秒到期**:外層 30 秒先砍,正常不會搶到活著的那條。電腦睡眠後最多重講一次。
- **`flush` 拿不到鎖**:那筆留著,到期後重講一次,不會漏。
- **舊存檔**:版本號沒加,但欄位集合不同,`load` 回 `None`,走重拍並講明。舊的待推會丟,但這功能還沒進主線。時段檔的舊 `s` 行被忽略,舊版提示可能多講一次。
- **`_width`**:git 失敗走一般的找變動失敗路徑。
- **`_own_commits`**:找不到上次那一行回 `None`,當判不出。
- **`_ops` 與 `_racy`**:互動式變基停在編輯時行為沒變;超過 20 MB 的檔保留時間,不會重講。
- **時限**:超過 21 秒後的工作區,git 只給 0.1 秒,所以 `LOOK_SEC` 不會疊到外層 30 秒。這是讀碼推得,沒量。
- **沒改檔的路**:`resay` 在 `owed` 空時不做事,不寫存檔。
- **表態記錄**:`py-memory` 的 satisfied 只涵蓋大量檔案,總量宣稱見 F6。其餘沒有推翻。
- **證據包**:併發與資源的命中,我讀到的位置沒有另外的缺陷;`_list` 的子程序有收掉。沒有逐編號寫判讀。

## 三問

1. **第一輪重大問題修好了嗎**:`t_cmdpush` 除環境性的 3 紅外全過。我沒有逐條重現 32 條,也沒有核 `r1-red.txt` 的對應。部分複製那組在我這裡沒有行為證據。
2. **有沒有弄壞別的行為**:讀過的路徑沒找到回歸,缺口是 F1 到 F3 的考題。
3. **新函式跟鄰居一致嗎**:`trim` 刪別人的存檔不拿鎖、不看內容,見 F5。其他沒看到不一致。

**沒驗**:`test_git_entry_env.py` 的守衛規則、第二包的其餘內容、Windows、Codex 實機。沒有資安發現。自己的實驗資料夾已刪,沒有留下程序。

**總結**:程式本身沒找到會漏推的現行錯誤,但「話跟快照一起存」與「重拍保留待推」改壞了考題不會紅,建議補三題再放行。
