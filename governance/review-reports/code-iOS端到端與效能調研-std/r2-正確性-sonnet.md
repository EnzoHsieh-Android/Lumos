severity: minor

重大問題已經解決。主路徑改成 System Trace，triage 只當超過門檻時的捷徑，最小實驗第 2 項也改成兩種短於預設門檻的情況。查到的結果：

- `xcrun xctrace list templates` 有 System Trace。
- `xcrun xctrace record --template 'System Trace' --show-recording-options` 印出 Hangs（`"hangsThreshold" : 250`）與 Time Profiler。
- `xcrun xctrace help triage` 寫明只報 hang，錄製檔要有 Hangs 與 Time Profiler。
- 能否用 `xctrace show` 從 System Trace 讀出在算還是在等，我沒有錄製驗證。審材也寫明這仍是候選做法。

其他修補對照 Android 計劃與 `scripts/lumos`，下面四點以外沒有發現不實或互相矛盾：

- 「要求了卻沒判到就擋」屬實（`Android端到端驗收_計劃.md:80`）。
- 指紋預設只排除 `src/test/` 與 `src/androidTest/`，屬實（同檔 `:57`）。
- `lumos macrobench` 有退步、門檻、輪數不足的判法，屬實。

### e1
severity: minor
blocking: 否
引句:「`xctrace triage` 只列出卡住,慢了幾十毫秒的退步它一筆都不會列」

這句只在預設的 250 毫秒門檻下成立，寫得太絕對。

- Xcode 內附的 `/Applications/Xcode.app/Contents/PlugIns/IDEPerformanceToolsSkill.framework/Versions/A/Resources/xctrace-ref-xctrace-hangs-triage.md.packaged` 寫明，`triage --style hangs` 的最輕一級是「Potential Interaction Delay — above 33ms」。同檔也提到 triage 要分辨在忙還是被擋住。
- 錄製選項裡的 `hangsThreshold` 是可設定的欄位。
- 所以調低門檻後，50 毫秒的情況可能列得出來。表格寫「超過 250 毫秒才用」，實驗 2 也沒試調低門檻，會漏掉一條更省事的路。
- 調低後實際列不列得出來，我沒有錄製驗證。

建議改成「預設門檻下不會列」，並在實驗 2 順手試一次調低門檻。

### e2
severity: minor
blocking: 否
引句:「Time Profiler 比前後兩版的呼叫樹」

這是「在算還是在等」那一層的備援，但預設看不到在等的部分。

- `--show-recording-options` 印出 Time Profiler 的 `"recordWaitingThreads" : false`。
- 因此等鎖多出 50 毫秒時，前後兩棵呼叫樹可能看不出差別，容易被讀成沒有退步或沒有主嫌。這和本次要修的 triage 盲點是同一類。

建議註明要打開 `recordWaitingThreads`，或註明這個備援只看得到在算的部分。

### e3
severity: minor
blocking: 否
引句:「第 2 項指不到埋的那一行,就重選」

實驗 2 改版後有三個判準：不卡死、分得出在算還是在等、指得到行。

- `RETIRE-IF` 只在指不到行時觸發。
- System Trace 分不出算與等時（正文自己說由實驗 2 驗），撤除條件不會觸發。
- 同篇的 `REVISIT:2027-02-28` 又寫「跑了就把建議改成定案」。

建議把「分不出在算還是在等」也列進 `RETIRE-IF`。

### e4
severity: minor
blocking: 否
引句:「只看後面那份快照,用 `heap` 數那個類別總共幾個」

不用差集是對的，但「只看後面那份」漏了 Android 的防拼錯規則。

- `docs/lumos-toolchain-knowledge/Projects/Android記憶體與穩定性驗收_計劃.md:28` 寫：第二份快照沒有算 0 個，兩份快照都沒有則列成跳過，並說類別不在快照（拼錯或被混淆）。
- 照 iOS 這一列只看後面那份，類別名拼錯會數到 0，上限檢查就假通過。
- 同節開頭說檢查項以 Android 計劃為準，所以不算改變決定。

建議補一句：兩份都沒有這個類別就算沒判到。

我自己那一層臨時目錄已用指定的那行指令刪掉。repo 沒有改動，沒開模擬器，也沒有錄製任何追蹤檔。
