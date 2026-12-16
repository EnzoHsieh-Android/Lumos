severity: minor

我在假專案上量了五項。一般大小的專案和計劃已接受的成本上，都沒找到會讓閘錯放、留下孤兒程序或工作樹的洞。只有一條可以交的發現：同名測試遍佈很多模組時，合約測試閘的說明字串長度沒有上限。

### r1 同名測試跨多個表內模組時，合約測試閘的說明字串隨模組數線性長大，沒有上限

`_run_bound_tests` 在一支測試對到多條指令時，會為每一項寫「模組、檔、結果、各自的尾巴」，全部串成一個 `detail`。`_module_cmds_some` 只限制每一項裡檔路徑的個數，項數本身沒有限制。計劃已接受「指令數不設上限」，但沒討論說明字串的長度。

- **輸入**：我造了 300 個表內模組，每個模組都有一支同名測試 `useAppContext`（Android 範本預設就是這個名字），每條指令不同且都 `exit 1`。
- **走到的行**：`results.append((node, plat, method, verdict, detail, secs))` 這一段，其中 `detail` 是 `";".join(...)` 組出來的。
- **量到的數字**：`detail` 長度是 37499 個字元，每個模組約 125 字。`_bound_tests_check` 紅燈時會取 `red[:6]` 接成 `reason`，所以六支這樣的測試約 225KB，整串印到終端。
- **規模**：100 個模組約 12KB，一支測試六份約 75KB。修正關卡會把 `reason` 截成 200 字，所以那邊不受影響。
- **殺傷力驗證**：`_kill_module_group` 的 `where = ";".join(...)` 同樣沒有項數上限。`same_why` 是每條配方各算一份，300 個模組時每份約幾十 KB。這條路徑我只讀了程式，沒有實跑。

引句:「+                      + ";".join(f"模組 {_module_cmds_show(j[0]) if j[0] is not None else '平台根'}(檔 {_module_cmds_some(list(j[2]))})"」
severity: minor
blocking: 否
依據: repro: `python3.14 r.py`（300 個表內模組，各有一支 `useAppContext`，指令不同且都 `exit 1`；`_run_bound_tests` 的 `detail` 長度）
```
secs 5.25 None 1 detail len 37499 red
```

### 其餘審過但不交的項目

- **沒有表的專案**：`_module_cmd_items` 在 `not table` 時直接回傳，量到 0 次 `listdir`、0 次索引建立，沒有多讀檔或多走樹。`cmd_spec_gate` 多一次 `load_platforms`，沒表時近 0 秒。`guard kill` 的 `_kill_module_group` 在沒有表時也直接回 `(None, None)`。
- **子程序與工作樹**：這份 diff 沒有新開子程序或執行緒。多條指令仍走原本的 `jobs` 去重加 `_BtProcs`／`_bt_run_workers` 的收尾。殺傷力驗證每組的 `_isolated_worktree` 仍是 `with` 區塊，`dirty_seen` 只減少查詢，不影響收尾。
- **時間預算**：每條指令各自一個 `per_test` 上限，沒有共用的整體截止時間。計劃明寫接受，所以不重報。300 條指令的最壞情況是依序跑，不會留下孤兒。
- **載入設定的重複檢查與索引次數**：
  - 300 個鍵、300 個同層模組時，一次 `load_platforms` 約 0.066 秒（600 次 `listdir`），連叫十次共 0.615 秒。
  - 索引建一份約 0.27 秒（6000 個測試檔）。
  - 我另外造了一個極端輸入：同一層有 5000 個資料夾、表有 300 列，每次載入 0.65 秒，連叫三十次共 20 秒。
  - 這些就是計劃〈實務隱患〉成本那兩條已寫的「每次重查、成本隨鍵數平方成長」和「每份快取各建一次索引」。一般專案幾十到一兩百個模組下是毫秒級，所以只算常數倍浪費，不交。
- **例外**：`_module_cmds_key_issue` 與 `_module_cmd_items` 都已接 `OSError`。64 層的深度由 `_e2e_relpath_err` 擋住。我沒另外造 60 層深的專案實測。

### 固定席筆記

這次沒附固定席節點（鏡頭計算超時），所以沒有逐條筆記可判。我只對照了計劃〈實務隱患〉的成本、逾時、快取三條說法，程式與那三條一致。

共 1 條、blocking 0 條、max severity minor

臨時目錄 `/tmp/lumos-seat-work/code-多模組依模組選測試指令/資源-sonnet` 已照派工詞的字面指令刪除。
