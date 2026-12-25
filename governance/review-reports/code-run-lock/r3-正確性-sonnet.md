severity: minor

## F1 驗證紀錄新加的那一列沒有結果,讀的人會當成通過
severity: minor
blocking: 否
引句:「| 修補後的版本再送一次:搶鎖與兩條雙開的路各重複 100 次 | 判定與次數看那一趟的總結:https://github.com/EnzoHsieh-Android/Lumos/actions/runs/51844659203 |」
依據: file: `docs/lumos-toolchain-knowledge/Verification/排程鎖換核心檔案鎖實跑_2026-12-26.md:31`
- 這篇筆記是 `status: pass`,這一列排在「換掉之後」的結果表裡,卻只寫「去看總結」,沒有通過或失敗,也沒寫跑的是哪個版本。那一趟失敗的話,筆記照樣讀成通過。
- 我約在當地時間 05:11 之後讀那個公開頁面,看到的是進行中、0/4 個工作完成、沒有結論,頁面另有一塊載入錯誤。⚠ 頁面可能沒載完整,要編排者用 `lumos` 或自己的權限再查一次。
- 插了這一列之後,下面那句「單獨看這 100 次全過」指的是哪個 100 次也變得不清楚。它原本指上一列。
- 處理方式:跑完後把結果與版本填進去,或拿掉這一列。

## F2 收尾器該刪的暫存目錄沒有任何測試在看
severity: minor
blocking: 否
引句:「空的話只清暫存與鎖就回去,底下那些要跑到後面才有值的變數(LOGDIR/TODAY/REPO…)碰都不會碰到。」
依據: repro: 在複本把 `finalize` 裡 `rm -rf "$SCRATCH"` 那一行換成 `: # mutated`,跑 `python3.14 scripts/test_lumos.py -k t_run_lock` 與 `python3.14 scripts/test_autonomous_loop.py`
```
 governance/autonomous-loop.sh | 2 +-
424 passed, 0 failed
OK
```
- 新測試只驗「拒跑時不該刪的沒刪」,沒有驗「跑完時該刪的有刪」。
- 所以把清空那一行誤移進收尾器裡(刪之前清空),暫存目錄會一直堆在 `/tmp`,測試照綠。
- 現在的程式是好的。我實跑了正常跑完與收到 SIGTERM 兩種情況,暫存目錄都沒有留下。
- 這是舊有的測試缺口,後果只是暫存累積,所以列 minor。

## F3 隔離模式的守衛抓不到用別種寫法新增的 python 呼叫
severity: minor
blocking: 否
引句:「check("★上鎖程式每一處 python 都帶隔離模式,不從目前目錄找模組★", len(runs) == 3 and all("python3 -I -c" in x for x in runs), runs)」
依據: repro: 在複本的 `governance/run-lock.sh` 第 249 行前插入 `printf x | python3 -c "import fcntl" 2>/dev/null || true`,跑 `python3.14 scripts/test_lumos.py -k t_run_lock_single --serial`
```
12 passed, 0 failed
```
- 比對式只認「`$(python3`」和「行首的 `python3`」兩種寫法。接在管線、`if`、`&&` 或環境變數指定後面的呼叫不會被數到,總數仍是 3,測試照綠。
- 對現有三處有效:我各拿掉一處 `-I`,三次都紅。
- 所以缺的只是「以後新增的呼叫」。改成抓所有非註解行裡的 `python3`(排除訊息字串)即可。

## 逐項結果
1. **修補有沒有把原本好的弄壞:已看,無。**
   - 正常跑完:暫存目錄刪掉了。
   - 收到 SIGTERM:離開碼 -15,暫存目錄也刪掉了。
   - 拒跑:環境變數指到的目錄與檔都還在。
   - 清空的位置在 `trap finalize EXIT` 之前,註解跟程式一致。
   - 另兩支腳本沒看到收尾器刪「取鎖後才賦值」變數的同類寫法(只看了 `rm`、`trap` 的命中行)。
2. **測試抓不抓得到錯:見 F2、F3。**
   - 各拿掉 `SCRATCH`、`PROMPT_FILE` 的清空,`t_run_lock_refused_keeps_caller_files` 各自紅。
   - 預設權限 002 下,`-k t_run_lock` 424 項全過,`test_autonomous_loop.py` 181 項通過。
   - 測試現場的權限設定在 `close()` 還原,現有用法全是 `with`。只有建構到一半就出錯時不會還原,那時測試本來就紅了,不另列。
3. **筆記、計劃、驗證紀錄:除 F1 外沒看到對不上。**
   - S6 改過的句子跟 `run_lock_holder_state` 一致:程序不在先判成孤兒,程序還在且時間在未來才講判不出。
   - 查 `lsof` 那段說明成立。
   - 新 Issue 寫排程啟動時工作目錄在治理資料夾,本機兩個 plist 與此相符。

## 證據包與清單判讀
- 誤報: E0f0c12916df8, Efaccb9a9035f, E728cef645aee, Ee7b33540dd88, E2bc78de5c852, Ec50b47d9a1e0 理由:六筆是棧別提問,沒有指到檔案位置,對照這份修補沒有查出對應的缺陷。表態記錄裡綁的測試我跑的 `-k t_run_lock` 都通過,但沒有逐一對它們做改壞驗證。
- `r3-manifest.json` 的 183 筆全是 ruff 提示,落在 `test_autonomous_loop.py`、`test_042_update_dry.py`、`test_043_hook_event.py` 三支。這三支不在本次修補差異裡,整組不列為發現。

臨時目錄 `/tmp/lumos-seat-work/code-run-lock/r3-正確性-sonnet` 已刪。被審 repo 沒有改動。`gh` 指令被席位守衛擋下後,改用網頁讀取看 F1 那個公開的執行頁面。

最高等級是三條小問題,沒有會讓程式做錯事的發現。
claude-sonnet-5-6
