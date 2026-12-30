severity: major

### F1 指令前補拍成功、指令後比對又失敗時,訊息說「恢復正常」,這條沒看到卻可能完全不講,而且之後每條重講

severity: major
blocking: 是
依據: repro: 見下方(臨時 git 專案;PATH 放一支假 git 照模式檔讓指定子指令回 1;依序送 PreToolUse、跑指令、送 PostToolUse)
```
1 模式 ls-files,跑 ls        → 「這條指令改了哪些檔沒看到(列檔的 git 失敗)…」  state: shot=False find_fail=1
2 模式 diff-tree,跑 echo 2 > src/f1.py; git commit -qam a
  修後 → 只有「先前改了哪些檔沒看到(…),這條指令之前已經重新記下當時的樣子,這條起恢復正常。當時沒有還沒提交的程式檔。」
         state: shot=True find_fail=2 reshot=[[],0]      ← 沒有任何一句講這條沒看到
  修前(2f3bd20ef) → 「這條指令改了哪些檔沒看到(…),已經重新記下現在的樣子…」
3 仍是 diff-tree,跑 ls(修後)→ 又講一次「先前…這條起恢復正常」,緊接「連續 3 次看不到改了哪些檔…先停 10 分鐘」

另一輪:ls-files 連敗 3 次 → 把停止時間改成過期 → 模式 diff-tree,跑同一條改檔並提交的指令
  同一則裡有「這條起恢復正常」和「這條指令改了哪些檔沒看到(git 離開碼 1)」
  再把 git 修好跑 ls → 「先前…這條指令之前已經重新記下…這條起恢復正常」又講一次
```
引句:「先前改了哪些檔沒看到({why}),這條指令之前已經重新記下當時的樣子,這條起恢復正常。」

歸因:有證據的修復回歸。我用 `git archive 2f3bd20ef scripts/hooks/claude` 解到自己的實驗夾,同一支腳本跑修前與修後,第 2 步輸出如上。第二個情境(停完之後)只跑了修後。

- **走法:**`before()` 補拍成功,磁碟上存了 `reshot`,`find_fail` 保留舊值。
- **失敗時丟掉的改動:**`advance()` 先呼叫 `tell_reshot(st, before=True)`,那句「恢復正常」進了 `say`,接著把記憶體裡的 `find_fail` 清成 0,再呼叫 `scan`。`scan` 丟出 `FindFail` 後,`look()` 從磁碟重讀,兩個改動都不見了。
- **結果一:這條沒看到卻不講。**第一次沒拍成(`find_fail=1`),下一條就變成 2。程式只在 `==1` 和 `>=3` 時講話,所以畫面上只剩「恢復正常」。
- **結果二:重複講。**`reshot` 還留在磁碟,之後每條都再講一次,跟新考題要的「只講一次」相反。
- **沒有永久漏掉:**快照基準還在,git 好了會補看。壞的是告知內容說反了。
- **跟成熟做法的差別:**斷路器停完後放的試探,要整個操作成功才算恢復,失敗就回到「停」的狀態並照實回報([Azure Circuit Breaker](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)、[Arrow](https://arrow-kt.io/learn/resilience/circuitbreaker/))。這裡補拍成功就先宣布恢復,當時比對還沒跑。
- **最小改法:**
  - 「恢復正常」等 `scan` 成功後才講,或在 `look()` 的失敗路徑清掉 `st["reshot"]`,並把那句改成不宣稱恢復。
  - 這條沒看到的說明在 `find_fail==2` 時也要講。
  - 補一題:假 git 只讓 `diff-tree` 失敗。`t_cmdpush_retaken_before_command` 只讓 `ls-files` 失敗,而且恢復後都成功,走不到這條路。

同一根因的另一面(讀碼推得,沒實跑):指令後經 `first()` 恢復成功時,`find_fail` 也沒歸零。若緊接著的下一條就比對失敗,同樣會落在 2 而不講話。這段修前就有。

### 固定席筆記
派工詞指明圖譜鏡頭由別席做,我沒做。

### 看過判為沒問題
- **停止期間:**指令前不補拍、指令後直接返回;停下那次已講明會不會補看。停完需再連敗 3 次才停,比斷路器「一次試探失敗就重開」寬,但不會因此漏掉,不算發現。
- **`before()` 帶 `old=st` 重拍:**依 `shoot()` 的註解與程式,待推清單與各計數保留,只換基準,`reshot` 依 `tell` 設定。停下時 `find_fail` 已歸零。
- **`_gee_hardened_first`:**`from __future__` 只准排在說明文字、註解與其他 future 匯入之後([Python 文件](https://docs.python.org/3/reference/simple_stmts.html));這裡放行一般匯入,規則不同但目的也不同。
  - 匯入別的模組會執行它的最外層,但那時本檔的函式還沒定義,別人叫不到,被匯入的檔也各自受掃描。
  - [Ruff E402](https://docs.astral.sh/ruff/rules/module-import-not-at-top-of-file) 另外放行 `sys.path`、`os.environ` 的修改;這支守衛會擋,方向是偏嚴,不會漏放。
  - `_changedfiles.py` 現在的寫法(匯入之後第一句就是 `_harden_git_env()`)符合。
- **監看工具那一側:**我沒讀到 Watchman 官方對漏看期間的說明(頁面已搬移),不拿它當依據。

### 三問(限我跑到的範圍)
1. **m1 修好了嗎:**本席沒跑它的考題。我的實驗裡補拍確實發生(第 2 步 `shot` 由 False 變 True),但「改的檔照推」沒有自己驗。
2. **有沒有弄壞別的:**有,F1。
3. **新函式與同類做法:**`unshot()` 沒看出問題;`tell_reshot(before=True)` 的問題見 F1。

沒驗:考題一支都沒跑、搶鎖與多會談並行、忙碌機器上的時紅時綠。實驗目錄已刪。

總結:一條 major,補拍後比對失敗時告知內容是錯的。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/notes-on-any-edit/scripts/hooks/claude/command-notes-hook.py`(`look`、`advance`、`tell_reshot`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/notes-on-any-edit/scripts/lumos_tests/test_command_notes.py`
