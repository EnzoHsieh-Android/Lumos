severity: minor

### F1 按 Ctrl-C 時掛鉤不等子程序收尾就結束
severity: minor
blocking: 否
引句:「signal.signal(signal.SIGINT, signal.SIG_DFL)      # 按 Ctrl-C 時當場被訊號結束,掛鉤才會跟著停」
依據: repro: python3.14 -I exp2.py(臨時腳本,已隨臨時目錄刪除。做法:用本分支的 `_commit_checks_*`、`_cli` 原文加假的 `main()`,讓 `home` 那道在收到 KeyboardInterrupt 後收尾 3 秒再寫記號檔,然後對整個程序群組送 SIGINT)
```
batch INT-group rc -2 hook ended after 0.01s left at exit 1 cleanup-marker True later note-shape ran False
seq INT-group rc -2 hook ended after 3.03s left at exit 0 cleanup-marker True later note-shape ran False
```
- **位置**:`scripts/lumos:123461`,`_commit_checks_fork`。
- **路徑**:Ctrl-C 送到整個群組,母程序當場死掉。子程序關掉了描述子 3,所以 `$(…)` 馬上讀到結尾,掛鉤和 git 隨即結束;正在跑的那道檢查還在背景收尾。
- **跟逐次的差別**:逐次時 bash 會等那支 lumos 收完才結束。併跑時,它的錯誤堆疊可能印在提示字元之後,提交指令回來時還有程序活著。
- **跟條款的差別**:計劃的 S7 寫「不留下子程序」。`t_commit_batch_interrupt_stops` 用睡眠型的假檢查,而且給最多 4 秒讓程序消失,抓不到這個情形。
- **實際影響**:現有的檢查收到中斷後很快就結束,這個空窗通常很短;上面的 3 秒是刻意放大的。我沒有找到會因此損壞資料的真實檢查。

### F2 只有掛鉤的 bash 被殺掉時,母程序會把剩下的檢查跑完
severity: minor
blocking: 否
引句:「for kind, label, args in jobs:」
依據: repro: python3.14 -I exp2.py(同上,改成只對掛鉤的 bash 送 SIGTERM)
```
batch TERM-bash-only rc -15 hook ended after 0.00s left at exit 3 cleanup-marker False later note-shape ran True
seq TERM-bash-only rc -15 hook ended after 0.00s left at exit 1 cleanup-marker False later note-shape ran False
```
- **位置**:`scripts/lumos:123470` 的迴圈。母程序不檢查掛鉤還在不在。
- **輸入**:只有掛鉤那支 bash 收到 SIGTERM 或 SIGKILL,例如工具只殺直接子程序,不是整個群組。
- **結果**:逐次時只剩當下那一支 lumos 跑完,後面的不會啟動。併跑時母程序成為孤兒,繼續開後面每一道,在提交已經中止後還往終端機印字;筆記很多時會跑很久。
- **範圍**:整個群組一起收到訊號時沒有這個問題。

### 固定席筆記
- **lumos-cli-read(★INVARIANT★ search 預設排除 superseded)**:不影響,這份 diff 沒碰搜尋或濾網。
- **測試假綠形態(★INVARIANT★ 翻紅釘要有前置斷言)**:沒看到違反。新測試多半先斷言現場成立,例如「真的是併跑」「真的擋了」「真的印了 3 MB」。
- **guard-kill(兩條 ★INVARIANT★)、design-loop(★INVARIANT★ 處置閘第五步)**:不影響,那兩塊程式沒改。它們牽連到的兩支既有測試只改了掛鉤接線的斷言。
- **slim-gen 生成器**:第三對起訖記號包住 `_cli` 裡的呼叫,開頭與結尾成對。我沒有實跑生成器。
- **每支檔有家、筆記內容閘**:`home check --staged` 與 `note-shape --staged` 兩個上線點字樣仍連著寫在非註解行。逐次與併跑兩條路都在 Gate 3 之前。
- **測試執行器**:背景程序那支測試會自己殺掉它留下的程序。
- **只列名的其餘節點**:沒有逐篇讀。

### 證據與 pitfalls 四條「檔案 handle」
誤報: E8dc08cf51d62, E8bbbfa3a9ce0, Ec9f29fb53050, E20d53cc68137 理由:123367 的空裝置描述子在 `dup2` 後立刻 `close`;123389、123427、123432 三處都用 `with`。

### 查過而沒列為發現的
- **清單大於管道緩衝、主程式又沒讀就退出**:用 700 篇長檔名實跑,沒有卡住,正常退回逐次。忽略 SIGPIPE 時多出一行 `echo: write error: Broken pipe`,出自掛鉤原有的 `echo | grep -q`,不是這次引入的。
- **描述子**:併跑時每道檢查多繼承一個 63 號描述子,是 bash 3.2 行程替代留下的清單讀端,逐次沒有。清單此時已寫完讀完,看不出危害。
- **管道互等**:就緒管道先讀、輸出管道讀到結尾才 `waitpid`,順序正確。
- **開子程序之後母程序出例外**:只有記憶體不足或讀管道出錯才走得到,會留下未收的子程序。沒有重現,不列。
- **時間預算**:沒看到以模組載入時刻起算的期限。刪除傳播的期限在它自己的函式內起算,子程序不會吃到前面幾道花掉的時間。
- **記憶體**:格式檢查的輸出在母程序會有數份副本,逐行還各一個物件。要到百萬行等級才可觀,實際的 lint 輸出到不了,不列。

我沒有跑 `test_lumos.py`(開始時負載約 90,超過 60)。實驗用臨時小 repo 和假主程式。自己的臨時目錄已刪除。
