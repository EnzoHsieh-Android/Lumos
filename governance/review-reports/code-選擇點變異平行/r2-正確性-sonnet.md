severity: minor

我只找到一條 minor 發現,沒有 blocker 或 major。下面三問的回答和已驗主張的證據排在發現之後。實驗都在 `/tmp/lumos-seat-work/code-選擇點變異平行/正確性-sonnet/` 做,收尾刪除指令已跑。

## A1 子程序啟動時主程序已被 SIGKILL,監看執行緒永遠不會觸發
severity: minor
blocking: 否
歸因:有證據的原有漏查。這段 `_ChoiceShardWatch` 不在 r2 修補差異內,修前修後同一份程式。

file: `scripts/lumos:84636`(`_ChoiceShardWatch.__init__`、`gone`)。

失敗場景:
- 主程序被 SIGKILL 時,`finally` 沒機會跑,所以暫存資料夾與 RUN 標記都還在。
- 如果這發生在子程序 Python 啟動、載入約 8.5 萬行的 `scripts/lumos` 期間,子程序在 `__init__` 記下的 `self.ppid` 已經是 1。
- 之後 `os.getppid()` 永遠等於 1,RUN 標記又一直在,`gone()` 恆為 False。
- 這份子程序不會被停下,會一路跑到 `LUMOS_CHOICE_SHARD_SECS` 給的時限,輸出被 `_ChoiceShardSafeOut` 吞掉,沒人看管。
- 這條路徑就是派工詞要驗的「主程序先死」。窗口只在子程序啟動那一段,所以機率低。

重現(修前、修後都用同一份類別,輸出相同):
- 指令:`_ChoiceShardWatch(St(), run_path, getppid=lambda: 1)`,RUN 檔存在,連續呼叫 `tick()` 五次。
- 輸出:`ppid at init 1 tick x5: [False, False, False, False, False] seen False`

建議改法:主程序把自己的 pid 放進子程序環境(例如加在 `LUMOS_CHOICE_SHARD_OUT` 旁邊),`gone()` 比對這個 pid,不用「啟動時的 getppid」。

引句:「啟動時記下 os.getppid(),之後每 interval 秒看一次 RUN 標記在不在、getppid 有沒有變」

## 逐項驗證結果(正向主張,不是發現)

**合計回傳碼優先序**
- `_choice_kill_rc` 的規則:有 nores、nu、unrun、interrupted、wrote_fail、unverified 任一項為真就是 2,否則有存活是 1,否則 0。
- 平行主程序與單份共用這一支。
- 主程序把各份的 killed、survived、no_result、unrun、wrote_fail、interrupted 加總。nu 與 unverified 只從主程序自己的 `ck` 取一次,所以不會被重複加。
- 分不到、被中斷、異常的各種路徑,`unrun` 與 `interrupted` 都會算進去:沒開的份加行數,異常的份用 `_choice_shard_abn_unrun` 算。
- 結論:優先序與單份一致,沒找到壞法被漏算成 0 的路徑。

**份數切分**
- `todo_c[i::n]` 對 i 從 0 到 n-1,每行恰好分到一份,不丟行也不重複。
- `_choice_cgroup_cpu_limit` 回傳天花板取整數,份數不會變成小數。
- 沒開子程序時,分到的行會進 `unrun`。

**份號湊齊檢查 `_gov_choice_shards_complete`**
- 修補入口是 `_gov_choice_merge_batches`。
- 我用修後版本實跑,結果如下:
  - 湊齊 `1/3`、`2/3`、`3/3`:True。
  - 重複份號、缺份、N 不一致、缺 shard 欄位、非字串、`0/2`、`3/2`、空清單、尾端空白:全部 False。
  - `1/10000`、`2/10000`:False。
  - 全形數字 `１/2`:False。
- 合成實測:兩份 secs 100 與 60、base 10、ran 各 6,淨秒數 `(100-10)/12 = 7.5`,與預期相符。
- 單份的批次回 `_batch_n=1`、`_net=None`。
- 舊帳沒有 batch 或 shard 欄位時走單筆路徑,淨秒數 15.0,不當掉。
- 淨秒數不是各份加總,而是取最大再除以 ran 合計,與計劃第 145 行一致。
- 每份 `ran` 不低於 5 的門檻與計劃文字一致,不當成缺陷。

**主程序先死與子程序先死**
- 子程序先死:`p.wait()` 之後讀結果檔,檔案缺或 `rc<0` 就算異常,`unrun` 由治理帳偏移算出,最後 `interrupted` 設為真,回傳碼 2。
- 主程序先死:除了 A1 的窗口外,正常情況下 `getppid` 變化加 RUN 消失都會讓子程序停下。
- `_ChoiceShardSafeOut` 吞掉管線斷掉的 `OSError` 與 `ValueError`,所以子程序的收尾與 run 寫帳不會被打斷。

**修補兩處**
- `_choice_shard_hold_lint_reg` 改呼叫 `_lint_wt_begin(handler=False)`:這個函式建出的登記表字典和原本手寫的相同,`_lint_wt_write_pgids` 在 `pgid_file` 為 None 時直接返回。這是讀碼推論。差異只在不換 SIGTERM 處理器,與修補意圖一致。
- `_choice_kill_base` 用 `math.isfinite` 擋掉 inf 與 nan:原本 `nan <= 0` 為 False 會放行。這也是讀碼推論,我沒有實跑單份路徑的前後對照。

**資料狀態五問**
- 寫一半:結果檔用 `_write_bytes_atomic` 寫,讀端要求恰好七個鍵且型別正確,所以半個檔會被當作沒有。
- 治理帳整行一次 `os.write`:短寫回 `(False, 原因)`,但已寫進去的位元組會留下。這和舊的 `_local_ledger_append` 行為相同,不是新增問題。
- 時間:`_choice_shard_remaining` 與 `_choice_shard_child_max` 的單位都是秒,算式前後呼應。
- 不可逆:暫存資料夾的刪除在 `finally`,RUN 的刪除走 `_choice_shard_drop_run`,刪不掉會印原因,不會吞掉。

## 回答三問
1. 原問題的修復效果:
   - `_gov_choice_shards_complete` 缺份與重複回 False,已用同一批輸入實跑確認。這項沒有修前版本的對照,我沒有另取修前版本比較。
   - 其餘兩處修補(handler=False 與 isfinite)沒有用修前版本實跑對照,只有讀碼推論,對應歸因為未判定。
2. 修補處的正常、錯誤與相鄰呼叫路徑:正常路徑、單份舊帳路徑、缺份路徑都成立。相鄰的 `_lint_wt_begin` 預設參數 `handler=True` 不變,`lint-new` 仍照舊裝處理器。
3. 新發現 A1 在修前與修後的結果:同一案例兩版相同,因為這段程式沒有被修補動到。

未驗範圍:
- 沒有跑真實的多程序 choice-kill(需要 Gradle 與 ast-grep 環境)。
- 沒有驗證測試程序是否繼承 stdout 管線,進而讓 `readline` 等不到 EOF。
- 終端連按兩次 Ctrl-C 時,主程序去抖 2 秒而各份沒有去抖,兩者的差異屬設計取捨,我沒有列為發現。

最嚴重 severity:minor;blocking 共 0 條
