severity: clean
**

我這一席審的是 `r3-pack-code.patch` 和 `r3-repair-code.patch`。八個角度都做完,沒有找到講得出具體失敗情境的候選,所以零 finding。

引句:「LUMOS_CHOICE_SHARD_PARENT 是主程序的 pid(正整數,主程序開子程序時放進去;代碼審 r2 A1、R1)」

### 三問的回答

**1. 原問題的修復效果有何行為證據?**

- claim:子程序模式能認出殘留的 `LUMOS_CHOICE_SHARD_*` 環境變數,不再把它們當成真的主程序開出來的子程序。
- input:我自建一個暫存資料夾,放或不放 RUN 標記,`LUMOS_CHOICE_SHARD_PARENT` 給對、給錯或不給,`getppid` 用注入值。
- case_source:我自己造的案例,不取自 r3-behavior-cases.md。
- expected:RUN 不在且 `getppid` 不等於 PARENT 時回 `ok=False`;沒帶 PARENT 時回 `ok=False`;其餘回 `ok=True`。

| 輸入 | 修前 50fe9fdcb | 修後 3b10b4558 |
|---|---|---|
| RUN 在、parent 對 | True | True |
| RUN 在、parent 錯 | True | True |
| RUN 無、parent 對 | True | True |
| RUN 無、parent 錯(殘留) | True | False |
| 沒帶 PARENT | True | False |

- comparison:修後只有「殘留」與「沒帶 PARENT」兩種被擋下,其餘維持原樣,歸因為有證據的修復。
- 「RUN 在、parent 錯」修後仍回 True,這是設計:主程序在監看建好前就死,交給監看第一次看就停。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**

- 正常路徑:`_choice_shard_cmd` 用 list 直接 `Popen`,中間沒有 shell 或 wrapper。子程序的 `getppid()` 因此等於主程序的 `os.getpid()`。
- 主程序先死:子程序被接手後,RUN 還在,所以環境判斷放行;監看用 `getppid() != parent`,第一次檢查就判停。修前記的是建立當下的 `getppid`,這個情境永遠看不出來,所以修補有補到。
- 巢狀情境:子程序底下的工具程序繼承了環境,若又跑一次 choice-kill,`getppid` 不等於 PARENT,會立刻停。這比修前安全,可接受。
- 相鄰簽名:`_choice_shard_child_env` 和 `_ChoiceShardWatch.__init__` 的簽名改了,呼叫端 `cmd_choice_kill` 已同步改。
- `_kill_proc_group` 對不開新 session 的子程序走退回路徑,這是 r1 就有的已知行為,這次只補了文件說明。

**3. 新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現,不適用。

### 額外驗證

- `_choice_shard_cpus` 的 `PYTHON_CPU_COUNT` 判斷:輸入 `4` 與 `" 3 "`,兩版都印覆蓋行。
- 輸入 `default`、`0`、`-1`:修前印出覆蓋行,修後不印,符合修補宣稱。
- 測試:`python3.14 scripts/test_lumos.py -k choice_kill_` 結果 780 passed, 0 failed。我等測試跑完才交這份報告。

### 未驗範圍

- 沒做真實多程序壓力或對主程序送 SIGKILL 的端對端實驗,只靠單元級行為加上述測試通過。
- 併發類的 manifest 題目依派工說明視為範圍外,未驗。
- pid 重用的極小機率沒有驗證。
- `_BtProcs.reap` 的最後手段路徑沒有實跑。

臨時目錄已用派工詞給的那一行刪掉。

最嚴重 severity:clean;blocking 共 0 條
