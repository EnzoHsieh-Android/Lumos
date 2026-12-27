severity: minor

## 發現

### F1. 走真掛鉤時,併跑的子程序拿到的 SIGCHLD 跟逐次不同;新測試驗的是假主程式自己注入的狀態

severity: minor

blocking: 否

引句:「was[signal.SIGCHLD] = signal.signal(signal.SIGCHLD, signal.SIG_DFL)      # 上層把它設成忽略的話,系統會自己收走子程序,母程序等不到」

依據: repro: 用父行程把 SIGCHLD 設成忽略,再跑真掛鉤;在臨時複本的 `_cli` 開頭插一行,印出當下的 SIGCHLD(1=忽略,0=系統預設)

```
== /bin/bash                      (併跑)
['commit-checks'] 0
== /bin/bash seq                  (逐次)
['python-path'] 1
['cochange'] 1
['delguard'] 1
['lint'] 1
== /opt/homebrew/bin/bash         (併跑)
['commit-checks'] 0
== /opt/homebrew/bin/bash seq
['python-path'] 1 / ['cochange'] 1 / ['delguard'] 1 / ['lint'] 1
```

**位置**:`scripts/lumos` 的 `_commit_checks_fork`;測試在 `scripts/lumos_tests/test_commit_batch.py` 的 `t_commit_batch_no_carry_over`。

**哪個輸入、走到哪裡**:
- 上層忽略 SIGCHLD 時,掛鉤是在 `$(… 5< <(_lumos_checks_list))` 裡叫主程式。在 macOS 的 bash 3.2 和 5.3 上,這個寫法讓主程式看到的是系統預設。
- 所以 `was[SIGCHLD]` 記到的是系統預設,子程序也「還原」成系統預設。
- 逐次跑的每一道檢查看到的卻是忽略。兩條路不一樣。
- 新測試是在假主程式開頭自己設忽略,斷言「檢查看到的還是忽略」。真掛鉤這條路不會出現這個狀態。

**實際影響**:我沒有觀察到輸出或離開碼的差別,併跑這邊的狀態反而比較正常。理論上的差別在忽略狀態下:Python 的 `subprocess` 會把失敗的子指令當成成功(實測 `false` 回 0,系統預設時回 1),受影響的是逐次那條路。這在單人使用的威脅模型裡很冷僻。

**另一點**:症狀 1 的「掛鉤卡住」,我用真掛鉤在修前版本上重現不出來。修前照常跑完,離開碼 1 是我故意放的格式錯筆記擋的。只有在主程式內部注入忽略時才卡住。Linux 的 bash 我沒試,未判定。

**可考慮**:不用改程式。把計劃與測試的說法改成「主程式若拿到忽略狀態才需要」即可。

**歸因**:有證據的原有漏查(僅限「兩條路看到的狀態不同」)。修補差異沒有動 `pre-commit`,修前修後走的是同一支掛鉤。上面的狀態值我只在修後版本量過,修前只量了「不卡住」。

## 證據與 manifest 逐條判定

四條「檔案 handle」都是誤報。

誤報: E9728dcc12b9c, E18b9c74a9264, E4f6522dbd20a, E356d17c9d556 理由:`os.open` 的空裝置在 `dup2` 後立刻 `os.close`;描述子 5、就緒管道、輸出管道三處都用 `with open(...)` 收掉。

manifest 其餘是原有的 ruff 提示。秘密掃描「部分沒檢查」(1 支檔太大或讀不到),我沒有另外補查。

## 固定席筆記

- **lumos-cli-read、guard-kill、design-loop 的合約**:不影響。併跑入口只在第一個參數是 `commit-checks` 時分派,搜尋、guard kill、處置閘的路徑沒動。
- **slim-gen**:剝除行為現在有測試守著,我改壞生成器確認會紅。
- **每支檔有家、筆記內容閘**:這次修補沒有改掛鉤,上線點字樣的守衛改用模組屬性後仍通過。
- **測試執行器、測試假綠形態**:新的「沒有主程式」測試有前置斷言證明現場成立。
- **其餘只列名的節點**:沒有逐篇讀。

## 三問

### ① 原問題修好了嗎(行為證據)

| 症狀 | 我跑的 | 結果 | 判定 |
|---|---|---|---|
| 1. SIGCHLD 卡住 | 修後的測試配修前的 `scripts/lumos`,`-k t_commit_batch_no_carry_over` | 修前 `timed out after 60 seconds`,4 passed 1 failed;修後 `7 passed, 0 failed` | 注入情境已修;真掛鉤見 F1 |
| 2. 永遠不紅的斷言 | 修後掛鉤拿掉 `-f "$REPO_ROOT/scripts/lumos" &&`,`-k t_commit_batch_without_lumos_calls_nothing` | 原樣 `2 passed`;改壞 `1 passed, 1 failed` | 新測試抓得到。舊斷言「永遠不紅」我沒有實跑 |
| 3. 改用模組屬性 | `-k t_commit_batch_single_check_list` | `28 passed, 0 failed` | 修後成立;修前沒跑 |
| 4. 精簡版剝除沒測試 | 拿掉 `_FULL_ONLY` 的 commit-checks 那格,`-k t_slim_gen` | 原樣 `46 passed`;改壞 `45 passed, 1 failed` | 已修 |
| 5. 文件不符 | 讀 `slim/hooks/pre-commit` 與 `_py_floor_gate` | 精簡版掛鉤只在註解提到 lumos;版本不夠時用 `os.execv` 重跑(Windows 另走) | 改過的句子與程式相符 |

精簡版產物裡仍留著 `commit-checks` 的說明字串和 `_cli` 的 docstring。指令本身已剝掉,我沒列為發現。

### ② 修補處的正常、錯誤與相鄰路徑

- **中斷**:`-k t_commit_batch_interrupt_stops` 結果 `14 passed, 0 failed`,涵蓋 Ctrl-C、SIGTERM、忽略 SIGINT 與 SIGHUP。
- **退回逐次**:`-k t_commit_batch_fallback_sequential` 結果 `29 passed, 0 failed`。
- **訊號還原**:一般情況成立。上層忽略 SIGCHLD 時的差異見 F1。
- **檢查自己再開子程序**:走真掛鉤時子程序拿到系統預設,`subprocess` 離開碼正常。
- **Windows 沒有 SIGCHLD**:只讀了程式,沒在 Windows 上跑。掛鉤在 msys、cygwin、win32 不併跑;就算直接叫,也會先在「不能開子程序」那裡丟例外,走不到取 `signal.SIGCHLD` 那行。
- **取 SIGCHLD 那行排在寫 `start` 之後**:若它丟例外,印的是「沒有啟動」,掛鉤卻會擋下。我找不到能讓它丟例外的實際輸入,沒列為發現。

### ③ 同一案例在修前、修後

| 案例 | 修前 | 修後 |
|---|---|---|
| 主程式內注入忽略 SIGCHLD | 掛鉤卡住,60 秒逾時 | 放行,跟逐次相同 |
| 父行程忽略 SIGCHLD、走真掛鉤(bash 3.2 與 5.3) | 不卡,離開碼 1(格式錯) | 不卡,離開碼 1,文字相同 |

## 我做過的清理

- 跑 `slim-gen.py --outfile` 時,它另外把交付包寫到我臨時目錄的上一層 `/tmp/lumos-seat-work/code-提交檢查併成一次啟動/`。那些檔都是我那次產生的,已逐一刪除;迴圈目錄現在是空的,我沒刪目錄本身。
- 我自己的臨時目錄,以及三個紅燈留下的 `gctl-run-*` 現場,確認沒有程序開著後已刪。
- repo 沒有改動。
