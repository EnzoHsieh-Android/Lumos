severity: minor

審查範圍:邊界與輸入(派工詞指定的鏡頭)。每個邊界都用 importlib 載入 `scripts/lumos`(HEAD=5c479c7c)實際跑過。實驗只放在指定的臨時目錄,收尾已照派工詞那一整行刪除指令清掉。你點名要查的鎖檔 `~/.cache/lumos/dispatch-lens/966ca241….json.warming` 不存在,所以沒有鎖要處理。

## E1 `--max-seconds` 不到約 31 秒時,平行模式一個壞法都不跑,提示卻叫人「再跑一次」
severity: minor
blocking: 否
file: `scripts/lumos`,函式 `_choice_shard_parent`,開頭的「剩不到 1 秒」那段(`_choice_shard_remaining(ms, ck["entry"]) < 1`)。

失敗場景:設了 `choice_kill.parallel` ≥ 2(而且份數算出來 ≥ 2),又給小的 `--max-seconds`。主程序先扣 `_CHOICE_SHARD_TAIL_SECS`(30 秒收尾預留),剩不到 1 秒就直接 rc 2。單份模式在同一個 `--max-seconds` 下至少會跑第一條配方。

重現:我用 `_choice_shard_parent` 餵 3 個壞法、n=2,`--max-seconds` 分別給 10、30、30.9,輸出都一樣:
```
還有 3 個沒跑(--max-mutants 30、--max-seconds 10),再跑一次 lumos choice-kill
rc 2
```
- 30.9 會被印成 `--max-seconds 30`(`int()` 截斷)。
- 同樣旗標再跑一次結果相同,永遠沒進度。
- 訊息沒說這是 30 秒預留造成的。
- 這裡印的是 `len(todo)`,不是截斷後的 `todo[:mm]`。

這個行為對應計劃 S17(時限不夠就不跑)的設計,所以只算提示誤導,不算行為錯。
建議改法:這個分支另印一句「平行模式要預留 30 秒收尾,--max-seconds 至少要大於 31,或把 choice_kill.parallel 設成 1」。
引句:「_choice_kill_unrun_hint(False, len(todo), mm, ms)」

## E2 `--max-seconds inf` 在平行設定下於 `_choice_shard_plan` 就丟 OverflowError,`nan` 會讓子程序全落到單份備援
severity: minor
blocking: 否
file: `scripts/lumos`,函式 `_choice_shard_plan`(印「超過 … 秒」那句)與 `_choice_shard_child_env`。

失敗場景:`argparse` 的 `type=float` 收 `inf` 和 `nan`,`_choice_kill_base` 的 `max_seconds <= 0` 擋不住它們。

重現(`parallel: 4`,`_choice_shard_plan(rr, 10, x)`):
- `x=float('inf')` 丟 `OverflowError('cannot convert float infinity to integer')`,出在 f-string 裡的 `int(max_seconds)`。
- `x=float('nan')` 照常回 `(2, …)`。
  - 主程序走到開子程序,`_choice_shard_child_env` 寫出 `LUMOS_CHOICE_SHARD_SECS=nan`。
  - `_choice_shard_env` 對 nan 回 `{'ok': False, 'why': '…SECS 要是正數…'}`,所以每份子程序退回單份模式。
  - `_choice_shard_cmd` 裡 `max(1.0, nan)` 是 1.0,子程序只剩 1 秒。
  - 子程序不寫結果檔,主程序把每份當異常結束。這一段我是分別驗過各函式,沒有端到端跑。

說明:單份路徑本來就有 `總時限 {int(max_seconds)} 秒` 這句,對 inf、nan 同樣會丟例外,所以不是新增的錯誤,只是平行模式讓壞值多走了一段才出事。
建議改法:`_choice_kill_base` 加 `math.isfinite(max_seconds)` 檢查(單份與平行一起修)。
引句:「info["lines"] = [f"--max-seconds {int(max_seconds)} 超過 {int(_ISOLATED_WT_STALE_SEC - 3600)} 秒」

## 對照紀錄(不是發現):以下邊界我實際跑過,行為都符合設計或計劃

- **設定值**:`choice_kill.parallel` 給 0、1、17、-1、-4、`"4"`、`"auto"`、4.0、2.5、True、`[2]`、`""`、1e3、10**30 全部回 1。
  - 除 1、None 以外都會印一行提醒,同一個值只印一次。
  - 2、16 回原值。
  - `choice_kill` 本身不是物件(5、`"x"`、`[1]`)回 1 並提醒。
  - `share_cpus` 給 0、-1、`"2"`、2.5、True 照預設 5 並提醒,給 3 收下。
  - 引句:「2 到 16 的整數才算數,其他(沒寫、1、布林、小數、字串、超出範圍、設定讀不了)一律 1」。
- **份數**:`_choice_shard_count` 在 1 個壞法、cores=0、cores=None、share=10**9 時都夾到至少 1。
  - 份數永遠不超過截斷後的壞法數,所以「行數少於份數」不會出現空份。
  - 只有 1 行時回 1 份,走單份。
- **cpu.max**:`max 100000`、帶前後空白與多個空白、tab、結尾換行都能解析。
  - `50000 100000` 算 1 核,`250000 100000` 算 3 核。
  - 缺第二欄、空檔、`0 100000`、`100000 0`、`max 0`、`max max`、`-1 …`、`1.5 …`、全形數字、20 位數、多出的欄位、`MAX` 都回「讀不出來」,整次 1 份並印原因。
  - cgroup 路徑帶空白與中文、路徑指向不存在的目錄(退到掛載點)、`(deleted)` 後綴、`..` 路徑、符號連結迴圈、檔案沒讀取權限都走得通,沒有例外。
  - 子層是 `max` 而父層限 0.5 核時,取最小值 1 核。
- **核數**:`process_cpu_count` 回 None、0、負數、True、8.0、字串、丟 OSError 都回 None 並印原因。`PYTHON_CPU_COUNT` 含 ESC 字元時印出來已跳脫(`\u001b`)。Windows 直接 1 份。
- **份號與環境變數**:`1/2`、`2/2`(k=N)、`1/1:`(沒有批次編號)可進子程序模式。
  - `3/2`(k>N)、`0/2`、`1/10000`、空字串、缺 OUT、SECS 為 0、-5、nan、inf、abc、OUT 資料夾不存在,都退回單份並印一行原因。
  - 只有 `LUMOS_CHOICE_SHARD` 在就不再開子程序。
  - OUT 路徑帶空白與中文可用,相對路徑被轉成絕對路徑。
  - 批次編號不是 12 碼十六進位或含換行,批次欄位為 None,不會寫進帳。
- **`--only` 切分**:檔名含空白、中文、開頭 `-`、含冒號、含換行都能切。
  - 檔名前導空白、NFD 組合字(例如 `é` 寫成 `e` 加組合符)、行號 0 或 10**9,解析回來不等於原本,正確退回單份並印原因。
  - 子程序指令是 `--only=<檔>:<行>` 連寫成一項,`-o.kt` 這種檔名安全。
- **時限**:`_choice_shard_remaining` 在 ms=1、10、30 回負數或 0,ms=31 回 1.0。`_choice_shard_child_max(5, t, t+20)=-15`(前置花的時間比剩下的多,子程序一條配方都不跑,是設計)。
  - 82800 秒可平行,82801 秒退回 1 份並說明原因。
- **主程序合計**:我用假子程序驗過 4 種情況,暫存資料夾都沒殘留。
  - 兩份正常,合計正確。
  - 一份輸出無結尾換行,印成 `[1/2] hello 中文 no newline`。
  - 一份靜默 rc 0 但沒結果檔、一份 SIGKILL(rc=-9)、一份結果檔壞掉,都算異常,沒跑數與 rc 2 正確。
  - 一份收到 1.5 秒預留。
- **沒跑數與結果檔**:`_choice_shard_abn_unrun` 在 off 超過帳長、帳檔不存在且 off 大於 0 時,整份算沒跑並印原因。它依 (檔, 行指紋) 去重、略過壞行與別檔,off 落在行中間也不崩。
  - `_choice_shard_read_result` 對 rc 為 True、負數、float、interrupted 為 0、多一個鍵、NaN、二進位、list、資料夾都回 None。
- **監看執行緒**:RUN 消失與 getppid 變了都會觸發,觸發後 `attach` 補叫回呼。`st.got` 已有訊號就不觸發。RUN 是資料夾時刪不掉,印原因。
- **帳檔寫入**:`_ledger_write_once` 在目錄、不存在的上層目錄、路徑含 NUL、opener 回 None、opener 丟 OSError、8MB 一次寫入、空資料時都回 `(False, 原因)` 或 `(True, '')`,不丟例外。傳 str 會丟 TypeError,但呼叫端都先編成位元組。
- **`gov --stats` 合批**(`_gov_choice_merge_batches`):合成時 `bool`、`float ran`、空字串與整數 batch 不會併進批次。
  - 任一份 `ran` < 5、為 0 或為負,`_net` 都是 None。
  - 有一份 `interrupted` 為真則整批為真。
  - 同一列物件重複三次可合成 `_batch_n=3`。
  - `has_batch` 為真但沒有合格樣本時,印行正常。
  - 合格樣本需要每份 ran ≥ 5,份數多而壞法少時「平行批」那行會一直是 0 批,屬設計。
  - 帳上有 NaN 的 secs 會讓中位數印 nan,但寫帳端一律 `ceil` 成整數,只有手改帳才會碰到,所以不報。

最嚴重 severity:minor;blocking 共 0 條
