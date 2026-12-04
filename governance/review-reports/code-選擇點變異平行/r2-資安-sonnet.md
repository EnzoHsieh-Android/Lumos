severity: clean

（鎖檔 `45b3dd0e…json.warming` 檢查時已不存在，沒有東西要處理。）

## 對照紀錄(不是發現)

鏡頭：資安，只看〈工具鏈三類〉。材料：`r2-snapshot.patch` 整份加 `r2-repair.patch`。修前 5c479c7c1，修後 50fe9fdcb。

**① 提示注入：已看，無。**
- 子程序輸出由 `_choice_shard_emit` 轉印，加 `[k/N]` 前綴。
- 子程序自己印的作者可控文字，原本就先過 `_kill_esc`。單份模式下同樣會印到標準輸出。
- 轉印沒有增加新的外來文字進給 AI 的路徑。
- 引句：「s = raw.decode("utf-8", "replace")」

**② 讀寫與執行越界：已看，無。**
- 組 argv 這一步沒有 shell 插值。`_choice_shard_cmd` 用 list 傳 argv，`--only=`、`--diff=`、`--branch=` 都連寫成單一項。
- 我用修前與修後兩版載入，對 `_choice_shard_cmd` 與 `_choice_shard_split` 跑同一個案例：
  - 輸入：檔名 `-rf --vault=/x\n;touch pwn`，加上 `--diff=--upload-pack=x`、`--branch=b;rm`。
  - 預期：全部原樣留在單一 argv 項，沒有被拆開。
  - 結果：修前、修後相同，`cmd` 裡是單一項 `--only=-rf --vault=/x\n;touch pwn:3`，split 後回 `[2, 2]` 且沒有原因。
  - 歸因：不是修復造成的，兩版一致。
- `_choice_shard_env` 的 OUT 路徑：
  - `../x/o.json` 與不存在的資料夾，修前、修後都回 `ok=False`，不會進子程序模式。
  - 存在的資料夾回 `ok=True`，RUN 標記放在同一個資料夾。
- `_choice_cgroup_cpu_limit` 讀 `/proc/self/cgroup`：
  - 內容含 `..` 時退回掛載點的 `cpu.max`，不照路徑讀。
  - 我用 `/dev/null` 當 proc_cgroup 跑，兩版都回 `(None, '')`。
  - 這支函式不在 cd87c1188 裡，是這個變更新加的。守衛本身成立。
- 暫存資料夾：
  - `tempfile.mkdtemp` 建出來權限是 0700。
  - RUN 以 0o600 建立。
  - 清舊用的 `_isolated_worktree_sweep` 是既有函式，這次只多傳一個前綴 `lumos-ckshard-`。
  - 它對捷徑形式的資料夾會讓 `rmtree` 出錯，而 `ignore_errors=True` 吞掉，所以不會跟著捷徑刪到別處。
- 帳檔寫入 `_ledger_write_once`：
  - 版控分支改用 `os.open`，行為同舊的 `open(path, "a")`，都跟隨捷徑，新建權限都是 0o666 經 umask。
  - 本機帳仍用 `_regular_own_fd`，開檔就擋捷徑、管線、別人的檔。
  - 沒有放寬。
- 修補差異（`_lint_wt_begin(handler=False)`、`_config_block`、`_gov_choice_shards_complete`）只動訊號登記、設定讀取、統計判斷，沒有新的檔案路徑或外來字串進入點。
  - `_gov_choice_shards_complete` 的 regex 有位數上限 `{0,3}`，帳上的 `shard`、`batch` 欄位是外來資料，也只用在統計。

**③ 非刻意、一步就能繞過的守衛：已看，無。**
- 防遞迴只看 `LUMOS_CHOICE_SHARD` 在不在。環境殘留讀不懂的值，也會走單份、不再開子程序。
- 沒有發現一個照常操作就能走過去的路徑，能讓子程序再開子程序，或讓結果檔寫到暫存資料夾以外。
- 子程序模式要 `LUMOS_CHOICE_SHARD`、`LUMOS_CHOICE_SHARD_OUT`、`LUMOS_CHOICE_SHARD_SECS` 三個變數同時在、而且讀得懂。我沒看到平常操作會殘留出這樣的組合。
  - 刻意手法（自己設環境變數把結果檔指到別處、測試程式偽造結果檔）屬〈工具鏈範圍外〉，不報。
  - 子程序跑的測試會繼承這三個變數。如果測試裡又呼叫 `lumos choice-kill`，會進子程序模式、把結果寫到同一個 OUT。但真正的子程序最後才寫結果，會蓋回正確內容。除非那一份在寫結果前崩潰，這時主程序可能讀到被巢狀呼叫寫入的結果。這個情境我寫不出四件齊全的攻擊路徑，所以不列為發現。
  - 這個巢狀情境我沒實跑，只靠讀碼推論。

## 三問回答
1. **原問題的修復效果：** 資安面沒有新的行為證據，因為我沒有發現與修復相關的資安問題。`_choice_shard_hold_lint_reg` 改成呼叫 `_lint_wt_begin(handler=False)`，只在登記表建立的方式上不同，沒有讓訊號處理器被蓋掉的資安意義。
2. **修補處的正常、錯誤與相鄰路徑：** 上面三組案例（argv、OUT 路徑、cgroup 路徑）是正常加惡意輸入，修前、修後結果相同。
3. **同一案例修前、修後：** 見上面「歸因」，兩版一致。

**未驗範圍：**
- 巢狀 choice-kill 這個情境（見上面③）。
- 真實 Linux cgroup 掛載環境（我只驗了 `..` 守衛與 `/dev/null` 輸入，沒有掛真 cgroup）。
- `_gov_choice_merge_batches` 吃惡意帳列的記憶體與效能面，屬資源席。

臨時目錄已用派工詞給的那一整行刪除。另外，探針為了測 `_choice_shard_env` 的 OUT 路徑，在系統暫存位置建了兩個 `seatp-` 開頭的暫存資料夾，我也以字面絕對路徑刪掉了。

最嚴重 severity:clean;blocking 共 0 條
