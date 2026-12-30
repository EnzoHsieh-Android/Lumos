severity: major

以下在 3ba0d177 的複本上實測,機器負載約 10。沒有資安類發現。

### F1 一次提交很多檔後,掛鉤超過外層 30 秒,之後沒改檔的指令也每條卡 30 秒

severity: major
blocking: 是
依據: repro: 5 萬支 `.py`(500 個資料夾)加一篇圖譜筆記並提交。跑一次指令前掛鉤,全部各加一行並 `git commit -qam`,再以 `--budget 30` 跑指令後掛鉤,之後再跑兩條什麼都不改的指令
```
改 2 萬支並提交:指令後掛鉤 10.92 秒
  cProfile:only_in_commits tottime 4.137s,commits tottime 2.417s
改 5 萬支並提交,外層限 30 秒:第 1 次被砍,stdout 空,存檔沒變;第 2 次也被砍,stdout 空
不設外層限制:30.88 秒,「還有 49999 支檔沒看完,下一條指令接著看。」
下一條(什麼都沒改):31.01 秒,「還有 49998 支檔沒看完」
再下一條(什麼都沒改):30.61 秒,「還有 49997 支檔沒看完」
存檔裡的 head 一直停在舊提交
```
引句:「if b != "" and p not in self.cand and p not in self.gone:」

`cand` 和 `gone` 是清單。`only_in_commits`(`_changedfiles.py:666`)和 `commits` 裡的 `shift`(第 571 行)對每支自己提交過的檔做清單成員查找,是二次方。`shift` 那行的原文是 `p in self.mine and p not in self.cand`。這兩段也不受 `until` 限制。

後果有四層:
- `commits()` 先把 5 秒的找變動時限用完,`contents()` 每次只看 1 支檔。
- `left` 大於 0 就不推進 `head`,所以下一條指令整套重算,走不到 `idle()`。
- 每條指令約 30 秒,照這個速度要約 5 萬條指令才會收斂。
- 被外層砍掉時沒有任何訊息,也不會累計 `find_fail`,所以「停 10 分鐘」的保護不會啟動。

這違反「沒改檔的指令不能變慢」和「內層逾時要小於外層」。

最小改法:
- `cand`、`gone` 另存成 set 供成員查找。
- `commits` 和 `only_in_commits` 也看時限。
- 自己提交的檔超過上限時,直接推進基準,只列檔名並講明沒逐支看。
- 補一條大量提交的耗時考題。

### F2 舊版內容和待推的檔沒有大小上限,92 MB 的檔讓掛鉤吃掉 816 MB 記憶體

severity: major
blocking: 是
依據: repro: 提交一支 91,888,890 位元組、300 萬行的 `dump.sql`,跑指令前掛鉤,把它改寫成 `select 1;`,再跑指令後掛鉤,量子程序的最大常駐記憶體
```
指令後掛鉤 2.35 秒,正常推出 sql 效能檢核
peak RSS MB 816.185344
```
引句:「new = got.get(it["new"]) if it["new"] else _read(root, it["p"]) or b""」

`BIG_FILE`(20 MB,註解寫「超過就不讀內容」)只擋工作目錄裡目前的檔。`added_text` 有三個地方不看大小:
- `cat-file --batch` 把 `base` 和 `new` 的整個物件收進記憶體,之後再切片、`replace`、`split` 出幾百萬個物件。
- 待推列的 `new` 為 None 時,推的當下用 `_read` 讀現在的檔。待推期間它可能已經長大。
- `only_in_commits` 給的提交版本從來沒量過大小。

實測約是檔案大小的 9 倍。依此推估,500 MB 的傾印檔約需 4.5 GB(這個數字沒實跑)。表態裡 py-memory 寫 satisfied,這條路沒有被涵蓋。

最小改法:取內容前先用 `cat-file --batch-check` 或 `ls-tree -l` 量大小,超過 `BIG_FILE` 就不取,照「舊版拿不到」講明。`_read` 前同樣先看大小。`--batch-check` 要加進 `_GIT_ALLOW`。

### F3 多個工作區共用同一個 5 秒時限,排後面的只剩 0.1 秒

severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/command-notes-hook.py:283`
引句:「outs.append(p.communicate(timeout=max(0.1, until - time.monotonic()))[0])」

`find_until` 在 `Run.__init__` 只算一次,之後傳給每個工作區。第一個工作區把時間用完(大量變更時 `contents()` 本來就會用到時限),第二個工作區的三個 git 只剩 0.1 秒。大一點的 repo 會報「列檔逾時」並累計 `find_fail`,連續三次後停 10 分鐘。這會有訊息,不是默默漏掉。未能重現,這是讀碼推得的。行號是我依呼叫位置估的,請以 `Run.__init__` 裡設 `self.find_until` 那行為準。

最小改法:每個工作區各給一段時限,同時受 `deadline` 限制。

### F4 每個子代理各存一份整棵樹的快照,7 天內只增不減

severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/_hookshared.py:51`
引句:「"""一個會談(子代理各算一個)在一個 repo 的紀錄:每個工作區一份存檔,加一個只加行的時段檔。」

5 萬支檔的 repo 實測,一份存檔是 2.5 到 4.0 MB。每個新子代理的第一條指令要重拍一次(實測 1.18 秒),並另存一份。100 個子代理約 250 到 400 MB。清理只看 7 天期限,沒有總量上限。每條指令建 `Book` 時還會把這個資料夾裡的檔逐支 `stat` 一遍。

最小改法:子代理沿用主會談的快照當起點,或替快取資料夾設總量上限,超過就刪最舊的。

## 固定席筆記逐條判

| 筆記 | 判定 |
|---|---|
| hook逾時預算(只列名) | 會被破壞,見 F1:內層實際耗時超過外層 30 秒 |
| 改檔前推播 | 我這包只搬共用判斷,並借用 `notes_for_changed`,沒看到推播行為改變 |
| lumos-cli-lifecycle(re-inject 保留框外內容) | 不影響,我這包沒碰 CLAUDE.md 注入 |
| lumos-cli-read(search 排除 superseded) | 不影響,沒碰搜尋 |
| guard-kill(離開碼與 JSON 純度) | 不影響,沒碰該指令 |
| bound-tests-gate | 不影響,沒碰 `code-loop check` |
| 測試假綠形態 | 我沒審考題檔,不判 |
| 測試執行器、pitfalls-code-loop 及其餘只列名的節點 | 我這包沒碰它們的邏輯;`scripts/lumos` 的改動在別包,沒判 |

## 看過、判為沒問題的

- `_list` 三個 git 依序收輸出不會互等:stderr 丟棄,各自只有 stdout。逾時、例外、Ctrl-C 都走 `finally` 殺掉並等待。
- 掛鉤被 SIGKILL 時,git 和 lumos 子程序會成孤兒,但 stdin 來自暫存檔或 DEVNULL,看不到互卡的路。認領 35 秒後到期,可以接手。這點是讀碼判的。
- 5 萬支檔、沒改檔時,指令前約 0.05 秒,指令後約 0.45 秒。
- 一次改 2000 支是 2.2 到 2.6 秒,待推上限 20 有講明剩下的沒排進去。
- `_log_mark` 只讀尾端 8 KB。10 MB 的動作紀錄只在有變動時整份讀一次,我沒單獨量。
- 拿不到存檔鎖時會講明。`note()` 沒檢查有沒有拿到鎖,但持鎖時間很短,我沒找到具體的失敗場景。

我的實驗資料夾已用指定的字面指令刪掉。

**總結**:兩個 major。大量提交後掛鉤會持續卡 30 秒且不收斂(F1),大檔的舊版內容沒有記憶體上限(F2)。
