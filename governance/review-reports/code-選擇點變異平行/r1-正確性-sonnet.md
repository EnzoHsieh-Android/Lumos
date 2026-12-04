severity: minor

兩條 minor。份數切分、合計回傳碼優先序、主程序先死與子程序先死兩條路徑,都沒找到會做錯的行為。

## A1 平行批只剩部分份數的帳,淨秒數被高估
severity: minor
blocking: 否
file: `scripts/lumos`,`_gov_choice_merge_batches` 與 `_gov_choice_net`。

失敗場景:一批 4 份,其中 2 份的 run 沒寫進帳,例如子程序被 SIGKILL 或 OOM。帳上其他兩份有同一個 batch,於是被合成 `_batch_n=2` 的一筆。`_gov_choice_net` 取「最大 secs ÷ 只加到存活兩份的 ran」,不會發現份數不齊。每份帳上其實有 `shard` 欄位 "k/N",可以核對有沒有湊齊,但程式沒用。

重現:用 importlib 載入 scripts/lumos,餵 4 筆同 batch、各 secs=110、base_secs=10、ran=10 的 run 列。
- 4 份齊全:`_net` 為 2.5。
- 只餵 2 份:`_net` 為 5.0。

缺份的批被當成合格樣本,會讓 `gov --stats` 那行的「平行批每壞法淨秒數中位數」偏高,也就污染計劃 RETIRE-IF 拿來比較的數字。

建議:合成時解析各份的 `shard`,只有取到的份數等於 N 才算 net_batch,否則 `_net` 設 None。

引句:「淨秒數 = 各份 (secs - base_secs - cov_secs) 取最大 ÷ 各份 ran 加總(單份就是自己那一份;Projects/選擇點變異平行_計劃 範圍 8)。」

## A2 `--max-seconds` 小於等於約 31 秒時,設了 parallel 永遠一條都不跑
severity: minor
blocking: 否
file: `scripts/lumos`,`_choice_shard_parent` 開頭,以及 `_choice_shard_plan`。

失敗場景:`choice_kill.parallel=4`,使用者下 `--max-seconds 30`(或任何不超過 `_CHOICE_SHARD_TAIL_SECS`+1 的值)。`_choice_shard_plan` 只在 `max_seconds` 太大時退回單份,太小時照常給 n≥2。進到主程序後,`_choice_shard_remaining(ms, entry) < 1` 成立,主程序直接印「還有 N 個沒跑…再跑一次」並回 2。同一個設定下單份本來會跑,每次重跑結果都一樣,不會有進展。

重現:`_choice_shard_remaining(30, time.monotonic())` 回 -5e-07;`_choice_shard_remaining(60, time.monotonic())` 回 29.99999937。這條沒有端到端跑過。

建議:`_choice_shard_plan` 加一道,`max_seconds - _CHOICE_SHARD_TAIL_SECS` 過小(例如小於 60)就回 1 份並附原因。

引句:「if _choice_shard_remaining(ms, ck["entry"]) < 1:   # 剩不到 1 秒:不開子程序,照單份「時限到」的說法」

## 對照紀錄(不是發現)
- 份數切分:`todo_c[i::n]` 的各份聯集等於 `todo_c`,互不重複。`todo` 每行一個壞法(`_choice_kill_pick` 以 `(檔, fp)` 為鍵),所以不會有同一行落在兩份。子程序的 `only` 是 `{(檔, 行)}`,`keep=set(only)` 對得上型別。
- 合計回傳碼:`_choice_kill_rc` 與單份共用。主程序把 `unrun` 初值設成被 `--max-mutants` 截掉的數量,再加各份沒開的行數、異常份的 `_choice_shard_abn_unrun`、各份結果檔的 unrun。`interrupted` 把 abn、st.got、main_err 都併進來,優先序與單份一致。
- 異常份的沒跑數:欄位名 `file`、`fp` 與 `_choice_ledger_index` 一致,從偏移 `off` 之後讀,帳變短時全算沒跑。
- 主程序先死:`_choice_shard_drop_run` 的訊號路徑會先刪 RUN,子程序靠 getppid 變動在 1 秒內停下。管線斷了由 `_ChoiceShardSafeOut` 吞掉,不會讓收尾丟例外。第二個訊號走強制離開時,RUN 已被第一個訊號刪掉。
- 子程序先死:`r["res"] is None or r["rc"] < 0` 判為異常,它判完的靠帳、沒判完的算沒跑,其他份照常。
- 寫一半被殺:結果檔用 `_write_bytes_atomic`,讀端要求恰好七個鍵且型別正確;不合就當異常。
- 舊帳沒有 shard 或 batch 欄位:`ck.get("batch")` 是 None 時走單筆,`_GOV_FIELD_TYPES` 有補型別。
- `_ledger_write_once`:`_regular_own_fd(path, flags, mode)` 的簽名吻合。短寫與開不了都回 `(False, 原因)`,不外丟。
- `_bt_run_workers` 抽出:`_one(key)` 回傳的 key 與傳入的 job 相同,`seen.update` 的鍵不變。

引句:「return 2 if (nores or nu or unrun or interrupted or wrote_fail or unverified) else (1 if surv else 0)」

臨時目錄已用派工詞指定的那一整行刪除指令清掉。

最嚴重 severity:minor;blocking 共 0 條
