severity: minor

## 發現 1:計劃沒記下這次修補造成的併跑與逐次差別,「傳不進來」那句也只對併跑成立

severity: minor

blocking: 否

引句:「signal.signal(signal.SIGCHLD, signal.SIG_DFL)      # 被忽略的話系統會自己收走子程序:母程序等不到;檢查叫 git 失敗也會讀成成功,所以子程序不還原」

依據: repro: 用 `sig.py`(先把 SIGCHLD 設成忽略,再 execv)起掛鉤。`scripts/lumos` 換成假程式,記下收到的 `getsignal(SIGCHLD)` 與 `subprocess.run(['sh','-c','exit 7']).returncode`;掛鉤用 `git show d313c92d:scripts/hooks/pre-commit` 取出。

```
== seq= /opt/homebrew/bin/bash
['commit-checks'] SIGCHLD=0 rc7=7
== seq= /bin/bash
['commit-checks'] SIGCHLD=0 rc7=7
== seq=1 /bin/bash
['cochange', 'check'] SIGCHLD=1 rc7=7
['delguard', '--staged'] SIGCHLD=1 rc7=7
['lint', 'Systems/a'] SIGCHLD=1 rc7=7
['home', 'check'] SIGCHLD=1 rc7=7
['note-shape', '--staged'] SIGCHLD=1 rc7=7
== via git commit
['commit-checks'] SIGCHLD=0 rc7=7
== inherited across exec      (輸出欄位:getsignal、returncode)
1 7
== set in process
1 0
```

位置:`scripts/lumos:123739`,以及 `docs/lumos-toolchain-knowledge/Projects/提交檢查併成一次啟動_計劃.md:113`、`:192`。

- **差別沒寫進計劃**:派工說「併跑讀得到真的離開碼、逐次讀成 0」這個刻意差別寫在〈中斷〉。第 113 行只寫了子程序不還原的理由,沒說跟逐次不同。〈跟現在不同的字〉的例外清單也沒有這一條,開頭還寫「擋不擋都不變」。在忽略狀態真的生效的系統上,某道 gate 叫 git 失敗時,兩條路可能一擋一放,之後的人查不到這是刻意的。
- **「傳不進來」只對併跑成立**:逐次那條路在 macOS 上收得到忽略狀態(`SIGCHLD=1`),併跑那條收不到。
- **macOS 上「逐次讀成 0」不成立**:忽略狀態經 exec 繼承下來時,子程序不會被自動收走,結果仍是 7。只有在行程內自己呼叫 `signal.signal(..., SIG_IGN)` 才讀成 0,也就是第二輪修掉的那個情況。第 192 行「跨執行傳下來,系統自己收走子程序」在 macOS 上同樣沒有重現。
- **Linux**:沒有驗,未判定。

建議在第 113 行補一句「只有逐次那條路可能讀成成功,屬刻意差別」,並寫明實測指的是併跑那條路。

歸因:有證據的修復回歸(只限文件)。修前子程序會還原,跟逐次一致;修後行為分岔,文件沒有跟上。兩版查證命令是 `git show <版本>:docs/…_計劃.md | grep -n SIGCHLD`:

```
== 6cb0f5a59
113:  - SIGCHLD 被上層設成忽略時會一路傳進來,…;母程序改回系統預設,子程序還原。
== 09e3da856
113:  - 主程式拿到的 SIGCHLD 要是被忽略,…子程序刻意不還原…macOS 的 bash 走真掛鉤時傳不進來(實測 2026-12-28),Linux 沒有驗,所以留著這道保險。
```

## 三問

以下在臨時 clone(`09e3da856`)上跑。每支測試的指令都是 `lockf -k /private/tmp/sharedbuild.WL6d/seat.lock python3.14 scripts/test_lumos.py -k <測試名>`。

**① 修復效果有何行為證據**

症狀 1 有行為證據,用 `-k t_commit_batch_no_carry_over`:

| 版本 | 結果 |
|---|---|
| 修前主程式(`6cb0f5a59`)+ 修後測試 | 紅:`✗ …檢查叫別的程式失敗時讀得到失敗  [0]`,6 passed, 1 failed |
| 修後 | 7 passed, 0 failed |
| 把母程序設 `SIG_DFL` 那行改成 `pass` | 紅:`timed out after 60 seconds`,4 passed, 1 failed |

- 這支測試是在行程內設忽略,不是經 exec 繼承。它守得住第二輪的回歸,但不代表 macOS 上繼承進來會出錯(見發現 1)。
- 症狀 2:macOS 走真掛鉤與 `git commit` 時,併跑那條路量到 `SIGCHLD=0`,跟症狀相符。Linux 未判定。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**

| 項目 | 結果 | 證據 |
|---|---|---|
| SIGINT 還原 | 成立 | 拿掉 `signal.signal(signal.SIGINT, was)` 後 `no_carry_over` 紅(最後一道看到 `default_int_handler` 對 `'0'`),6 passed, 1 failed |
| 原本被忽略的 SIGINT 維持忽略 | 成立 | `-k t_commit_batch_interrupt_stops`:14 passed, 0 failed |
| 母程序等得到子程序 | 成立 | `no_carry_over` 7 passed;`-k t_commit_batch_own_failure_blocks`:24 passed, 0 failed |
| 檢查留下背景程序 | 成立 | `-k t_commit_batch_background_child_no_hang`:1 passed, 0 failed |
| Windows | 未實跑,只讀碼 | 掛鉤在 msys/cygwin/win32 不進併跑。手動叫 `commit-checks` 時,取 `signal.SIGCHLD` 的那行在 `try` 裡,會落到「沒有啟動」、離開碼 2 |

**③ 新發現的同一案例在修前、修後各是什麼結果**

發現 1 是文件問題。修前第 113 行寫「子程序還原」,跟當時程式一致。修後寫「刻意不還原」,但沒寫跟逐次的差別。行為面的修前與修後對照就是 ① 的 `[0]` 對 `[7]`。

## manifest 與固定席節點

**四條「檔案 handle」:全部誤報**

誤報: E9728dcc12b9c, Eec723fa487c3, Eca17673633d1, Eb4b780002825 理由:`os.devnull` 那個描述子在 `dup2` 後立刻 `close`,中途失敗則整個子程序 `os._exit`;其餘三處都用 `with open(...)`。

**固定席節點(針對這次修補)**

- `lumos-cli-read`、`design-loop`、`guard-kill` 的合約:修補沒碰搜尋、處置閘或 guard kill,不影響。
- `測試假綠形態`:`no_carry_over` 對修前程式實跑翻紅,注入點又由 `_cb_swap` 要求剛好出現一次,現場確實成立。
- `slim-gen`、`每支檔有家`、`筆記內容閘`、`測試執行器`:修補沒改剝除記號、檢查表或執行器,不影響。
- 其餘只列名的節點:修補只動子程序的訊號還原與那支測試,沒看到牽連。

`r3-repair.patch` 的程式部分沒有找到會擋錯或放錯的行為問題。

**清理**:已刪自己的臨時目錄,以及自己三次翻紅留下的 `gctl-run-p5rkfzg8`、`pbnp8815`、`zkm6kuff`(第一個是依建立時間認出的)。同一暫存區的 `gctl-run-wh8gluk5` 也含修前版本,時間對不上我的任何一次執行,沒有動。
