severity: minor

做法:用 importlib 載入修前版 `5c479c7c1`(`lumos_before.py`)和修後版 `50fe9fdcb`(`lumos_after.py`),在臨時目錄逐項實跑。沒有 Kotlin 專案可用,所以完整的端對端子程序流程沒跑,以下都是函式層的證據。鎖檔 `…58c.json.warming` 我只讀(內容 PID 76933),沒動它。臨時目錄已用派工詞給的那行指令刪掉。

## 發現

## B1 殘留的整組子程序環境變數,會讓一般 choice-kill 約 1 秒後無聲自停
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_shard_env` 與 `_ChoiceShardWatch.gone`
歸因:有證據的原有漏查。修前修後結果相同,不是這輪修補造成的。

- 失敗場景:殼層留著 `LUMOS_CHOICE_SHARD=1/2:abcdef012345`、`LUMOS_CHOICE_SHARD_OUT=<存在的資料夾>/shard-1.json`、`LUMOS_CHOICE_SHARD_SECS=600` 三個變數(例如從別的程序帶進來)。`_choice_shard_env` 認定這是合法的子程序模式,但資料夾裡沒有 RUN 標記。監看執行緒第一次檢查就觸發,印「主程序要求停止」,正在跑的壞法跑完就停。
- 訊息沒提環境變數殘留。使用者只會看到一次平白無故的「主程序要求停止」。
- 重現(`_ChoiceShardWatch` 單元層,兩版相同):
  - `w.tick()` 回 True,`seen=True`,回呼已觸發。
  - 對照:RUN 存在時 `gone()` 為 False,getppid 改變時為 True,RUN 是資料夾時為 False。
- 端對端沒重現(沒有 Kotlin 專案)。
- 建議:殘留判斷改成 RUN 不存在就不當子程序模式(照 `ok:false` 印原因),或在停止訊息裡提 `LUMOS_CHOICE_SHARD_*`。
- 引句:「(主程序死了、被別的程序接手)。任一成立、還沒觸發過、st.got 也還是空的 → 設 seen(看過停止)」

## B2 `PYTHON_CPU_COUNT=default` 也印「來自環境覆蓋」
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_shard_cpus`
歸因:有證據的原有漏查。修前修後結果相同。

- 實跑 `PYTHON_CPU_COUNT=default` 時,`os.process_cpu_count()` 是真實的 10,函式回 `(10, ['可用核數來自環境覆蓋 PYTHON_CPU_COUNT=default'])`。這個值等於沒有覆蓋,提示說反了。
- 值是 `0` 或 `abc` 時,Python 啟動就 Fatal 中止,到不了這裡。值是 `3` 或 `" 4"` 時正確。
- 建議:只在 `os.process_cpu_count()` 與 `os.cpu_count()` 不同、或值是正整數時才印這行。
- 引句:「可用核數來自環境覆蓋 PYTHON_CPU_COUNT=」

## 已驗正向主張

以下都是同一個輸入、修前修後各跑一次。

**1. `--max-seconds` 的 inf 與 nan(本輪修復)**
- case_source:r1 E2,用 `_choice_kill_base` 跑,見 `t3.py`。
- 輸入:inf、-inf、nan、-1、0。
- 預期:全部 rc 2,而且說明「有限數」。

| 輸入 | 修前 | 修後 |
|---|---|---|
| inf | 通過驗證 | rc 2「要是大於 0 的有限數」 |
| nan | 通過驗證 | rc 2 |
| -inf、-1、0 | rc 2(訊息沒提有限) | rc 2「要是大於 0 的有限數」 |

- 修前 nan 的後果:`_choice_shard_plan(…, nan)` 回 2 份,nan 會被往下傳給子程序。
- 修前 inf 的後果:`_choice_shard_plan(…, inf)` 丟 `OverflowError: cannot convert float infinity to integer`。
- 修後這兩條都被上游擋住。`_choice_shard_plan` 本身沒有 `isfinite` 防線,單靠 `_choice_kill_base` 擋,目前呼叫順序下碰不到。
- 時限邊界 30、30.9、31、31.0001、1e-9、1e308、1e3、`float('1_0')` 修前修後都通過驗證。

**2. 收尾預留邊界(`_choice_shard_remaining`,修補只改了訊息)**
- 預期:剩餘秒數小於 1 就 rc 2,不開子程序。
- 實測剩餘秒數(entry=now):

| `--max-seconds` | 剩餘秒數 |
|---|---|
| 30 | 0.0 |
| 30.9 | 0.9 |
| 31 | 1.0 |
| 31.0001 | 1.0001 |
| 1e300 | 1e300 |

- 31.0 剛好不被擋(1.0 不小於 1),30.9 被擋,兩版邏輯相同。修後訊息明講預留 30 秒、要加大到大於 31 秒。
- 只有 30 秒以下的 `--max-seconds` 搭配平行設定會直接 rc 2,不降成單份。這是 S17 的設計,修前也是 rc 2。
- `_choice_shard_plan` 的 82800 與 82800.5 邊界:82800 時 2 份,82800.5 時降成 1 份並附原因。修前修後一致。

**3. 設定值(`_choice_kill_parallel`,修補把讀檔抽成 `_config_block`)**
- 輸入:0、1、2、16、17、-1、`"4"`、`"auto"`、3.0、2.5、True、False、None、`[4]`、1e30、inf。
- 預期:只有 2 到 16 的整數有效,其餘一律 1,有寫但不合法時出聲。
- 結果:修前修後逐項相同。2 和 16 有效,其餘都是 1,不合法的有印提醒,None 與 1 不印。
- 設定檔形狀:設定檔的 `choice_kill` 區塊是 list 或字串時提醒後回 1;是 null、壞 JSON、空檔、最上層是 list 時無聲回 1,各項與修前相同。
- 對照組 `bound_tests` 區塊:13 種設定(含 BOM、尾端 NUL、設定檔是資料夾、非 UTF-8 位元組)修前修後輸出完全相同,所以抽共用沒有讓合約測試閘退步。
- `share_cpus` 的 0、-1、`"2"`、2.0、True、None 都回預設 5,1 和 2 有效,修前修後相同。

**4. cgroup `cpu.max`(`_choice_cpu_max_parse` 與 `_choice_cgroup_cpu_limit`,修前修後相同)**
- 輸入與結果:
  - `max 100000` 不限;前後帶空白、結尾兩個換行也能解。
  - `200000 100000` 為 2;`150000 100000` 為 2;`50000 100000` 為 1。
  - 只有 `max`、只有一欄、`0 100000`、`100000 0`、`-1 100000`、`max max`、`1e5 100000`、全形數字、空字串、三欄、19 位數都回 bad,整次只開一份。
- cgroup 目錄樹:
  - 葉層 max、上層 3 核,取 3。
  - 葉層 2 核,取 2。
  - 葉層 0 或亂碼,回 None 加原因。
  - 路徑含空白與中文,取 2。
  - `0::/../../etc` 退到掛載點,讀不到就回原因。
  - cgroup v1 回不限,根層限 1 核回 1,自己那層不存在退到掛載點。
  - `cpu.max` 是資料夾時回 `IsADirectoryError` 原因。
- 觀察、未列為發現:cgroup 巢狀超過 64 層時,迴圈在 `range(64)` 耗盡,靜默當「不限」。深 70 層、根層限 1 核的實測回 `(None, '')`。真實 cgroup 深度碰不到,所以不標。

**5. 份數與切分**
- `_choice_shard_count` 九組輸入:
  - 壞法 0 或 1 時一律 1 份,2 時最多 2 份。
  - `cores=None` 回 1 份加原因。
  - `share=10**30` 回 1 份。
  - 沒有出現空份。
- `_choice_shard_split` 的 n=1、2、4 都正常;n=5 配 4 行時會有空份,但 `_choice_shard_plan` 以 `min(want, mutants, cap)` 擋住,實際到不了。
- 往返檢查:`a:1.kt`、`中文 空白.kt`、`-x.kt`、`a\tb.kt`、`a\nb.kt`、`é.kt`、`../x.kt`、`a\b.kt` 在第 1 行都通過。
- 會退回單份的只有:前後有空白的檔名、空字串檔名、行號 0 或負數或 10**12。退回走既有的 `⚠ … 經 --only 解析回來不是原本的檔與行` 路徑。

**6. 子程序環境變數(`_choice_shard_env` 與 `_choice_shard_may_spawn`,修前修後相同)**
- 只殘留 `LUMOS_CHOICE_SHARD_OUT` 時回 None,可以正常平行。
- 只要 `LUMOS_CHOICE_SHARD` 存在(包含空字串),`may_spawn` 一律 False,不再往下開子程序。
- k=N 成立。k>N、k=0、N=0、前導零、空字串、缺批次冒號、N 為 5 位數都回 `ok:false` 加原因。
- 批次編號為空字串時成立,`batch=None`。
- `SECS` 的 0、-1、nan、inf、1e400、空字串、abc、缺少都不成立;1e2 與 `" 5 "` 成立。
- `OUT` 的不存在資料夾與空字串不成立;含空白與中文的路徑、相對路徑成立。

**7. 修補點 `_gov_choice_shards_complete`(r1 A1)**
- case_source:`t4.py`,用 `_gov_choice_merge_batches` 跑 21 種情況。
- 修前,缺份的批次照算淨秒數:

| 情況 | 修前淨秒數 | 修後 |
|---|---|---|
| 只剩 `1/2` | 8.5(高估一倍) | None |
| `1/2`、`1/2` 重複 | 4.25 | None |
| `1/2`、`2/3` N 不一致 | 4.25 | None |
| 沒有 shard 欄位 | 4.25 | None |
| `01/2`、`02/2` 前導零 | 4.25 | None |
| `1/3`、`3/3`(三缺一) | 4.25 | None |
| 結尾帶換行 | 4.25 | None |
| 全形數字 | 4.25 | None |

- 完整批次兩版結果相同:`1/2`、`2/2` 為 4.25;三份 `1/3`、`2/3`、`3/3` 為 2.833;兩批交錯各自為 4.25。
- ran 過低、interrupted 為真、ran 為 0 的批次兩版皆為 None。
- 只有一行的 `1/1` 批次仍算 8.5,但 n 至少為 2,實際不會出現。

**8. 修補點 `_choice_shard_hold_lint_reg`(`handler=False`,r1 B1)**
- case_source:`t6.py`。
- 預先裝上 SIGTERM 哨兵處理器,進入 context 前後哨兵都還在;登記表的字典鍵正確;已有登記時不動它。修前修後相同。
- 這條只能證明登記表與處理器互動沒壞,本席沒有重現掃描途中收到 SIGTERM 的端對端情境。

**9. 修補點 `_ChoiceShardSafeOut`(管線斷掉就靜默)**
- 管線斷掉(BrokenPipe)與檔案已關閉都被吞掉,`dead=True`,不再丟例外。
- 觀察、未列為發現:若 stdout 是 ascii 編碼(例如 `PYTHONIOENCODING=ascii`),寫入中文丟的 `UnicodeEncodeError` 也是 `ValueError`,會被吞掉並讓該份此後永遠靜默,且 flush 被跳過,之前已緩衝的內容也丟了。這是修前就有、只影響顯示的行為。專案全程中文輸出,不會在 ascii 環境下運作,所以不標。

## 三問
1. 原問題的修復效果:最有證據的是 inf 與 nan(第 1 項)和分批缺份(第 7 項),都是修前錯、修後對。其餘修補(`_config_block`、`handler=False`、訊息改寫、docstring)在邊界輸入上與修前一致,沒有行為退步。
2. 修補處的正常、錯誤與相鄰路徑:仍成立。`bound_tests` 的 13 種設定修前修後完全一致;`_parallel_knob` 與 `share_cpus` 的所有形狀一致;`hold_lint_reg` 的已有登記與無登記兩路徑都正常。
3. 新發現:B1 與 B2 修前修後相同,都是原有漏查,沒有修復造成的回歸。

未驗範圍:完整端對端平行流程、真實 cgroup 容器、Windows 路徑、第 8 項所說掃描中收到 SIGTERM 的情境。

最嚴重 severity:minor;blocking 共 0 條
