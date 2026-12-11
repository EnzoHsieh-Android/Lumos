severity: minor

### R1 `kubectl kustomize` 逾時只殺 kubectl 本身，它底下的子程序變孤兒
severity: minor
blocking: 否
引句:「r = subprocess.run(["kubectl", *args], capture_output=True, timeout=left, cwd=cwd or self.cwd0,」
file: `scripts/hooks/claude/deploy-verify-hook.py:903`
1. 指令是 `kubectl apply -k k`，而 `k` 裡的 kustomize 要呼叫別的程序。kustomize 抓遠端 base 時會呼叫 `git`。
2. 鉤子走 `_namespaces`，再走 `_kubectl(["kustomize", path])`，用 `subprocess.run` 並設 `timeout=left`。這裡沒有 `start_new_session`，也沒有程序群組擊殺。逾時時 `subprocess.run` 只對直接子程序 `kubectl` 送 SIGKILL。
3. kubectl 的子程序留成孤兒，繼續吃資源，還握著管線。
重現:我用假 kubectl 實跑，`kustomize` 子指令會啟動 `sleep 300` 再睡 300 秒。鉤子在 10 秒收場（預算 10.5 秒，這部分正常），寫了「未定」的待驗收。收場後 `pgrep` 仍看得到兩個 `sleep 300`（pid 70099、70100），已手動清掉。真實的 git clone 子程序我沒跑；孤兒存在是靠這個假劇本重現的。

### R2 lumos 被 SIGKILL 或 SIGHUP 殺掉時，`kubectl port-forward` 永遠留著
severity: minor
blocking: 否
引句:「stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,」
file: `scripts/lumos:47262` 附近（`_DvRun.forward`，開 port-forward 的那一段）
1. 有宣告佇列的目標跑 `lumos deploy-verify start`。管理介面的 HTTP 卡住，或呼叫端用 SIGKILL（或關終端的 SIGHUP）結束 lumos。
2. `forward()` 用 `start_new_session=True` 開 port-forward，所以終端的訊號與 Bash 工具殺程序群組都碰不到它。清理只靠 `finally: run.close()`。程式只攔 SIGTERM（轉成 `SystemExit(143)`），SIGKILL 與 SIGHUP 沒有。
3. `kubectl port-forward` 自己不會結束，所以會一直活著。它佔著本機埠，也佔著一條連到 API server 的連線。
重現:我用假 kubectl 加一個永不回應的本機 HTTP 伺服器。`start` 跑到卡住後 `kill -9`，之後 `pgrep` 仍看到 `kubectl ... port-forward service/rmq :15672`（pid 73088），已手動清掉。SIGTERM 的對照組是乾淨的：rc=143，沒有殘留。SIGINT 我沒有測成，因為背景工作會忽略 SIGINT。

### R3 `-R -f <資料夾>` 先走完整棵目錄樹才檢查檔數上限，不看預算
severity: minor
blocking: 否
引句:「for base, dirs, names in os.walk(path):」
file: `scripts/hooks/claude/deploy-verify-hook.py:957`
1. 指令是 `kubectl apply -R -f .`，目標是有大量子目錄的樹，例如帶 `node_modules` 的 monorepo。
2. `_read_files` 用 `os.walk` 掃整棵樹，要掃完才檢查 `len(files) > _FILES_MAX`。走訪中沒有看 `_left()`，也沒有深度或目錄數上限。
3. 外層上限是 15 秒，超過就被砍。待驗收要等整段解析完才寫，所以被砍時這次部署一筆都沒記，之後收工不會擋。
重現:60,301 個目錄的樹，鉤子花 2.2 秒，裸走一趟 `os.walk` 要 1.87 秒，約 30 微秒一個目錄。約 50 萬個目錄就會超過 15 秒，這是推算，我沒有造出那麼大的樹。結果：被砍的那次沒有待驗收紀錄，部署沒人擋。

### R4 待驗收檔超過 2MB 時只讀開頭，最新的待驗收與放棄紀錄被丟掉，收工不擋
severity: minor
blocking: 否
引句:「return fh.read(_READ_MAX).decode("utf-8", "replace")」
file: `scripts/hooks/claude/deploy-verify-hook.py:1193`
1. 同一個會談的 `<會談>.pending.jsonl` 累積超過 `_READ_MAX`（2MB）。一行最多約 1.4KB，所以大約 1,500 筆以上。
2. `_read_pending` 呼叫 `_read_text`，只讀前 2MB，新的行都在檔尾。
3. 檔尾的新部署看不到，收工時整個放行。同一個檔尾的 `waived` 行也看不到，已放棄的舊筆反而會復活。lumos 端的 `_dv_read_pending` 是整檔讀，兩邊看到的內容不一致。
重現:我造了 1,700 筆 nsA 待驗收，接一筆放棄紀錄，再接一筆 `prod` 待驗收，檔案 2,039,834 位元組。對它跑 Stop 鉤子，rc=0 且沒有任何輸出，prod 沒被擋。只留最後一行的對照檔會正常輸出 `decision: block`。

### 資源面其餘項目（不構成 finding）
- ② 時間預算
  - 鉤子的 `_kubectl` 與 `_record_block` 都用「天花板×0.7 減已耗時」當 timeout，預算有傳到每一次外呼。假 kubectl 睡 300 秒時，鉤子 10 秒收場，結果是放行並記成「未定」。
  - `deploy-verify` 單次 kubectl 上限是 `min(20, left)`。假 kubectl 睡 60 秒時，21 秒收場，結束碼 2，訊息是「逾時（已中止）」。這個方向是對的（驗不了，不當成通過）。
  - 多目標、多佇列時，kubectl 的呼叫受 `left()` 約束。
  - 唯一沒綁 `left()` 的是 `_dv_mgmt_get`。`urllib` 的 10 秒是每次 socket 操作的逾時，不是整體上限；`resp.read()` 也沒有大小上限。我沒有重現（沒造慢速滴漏的伺服器）。對方是自己叢集裡的 RabbitMQ 管理介面，場景偏牽強，所以只記為 ⚠，不升級成 finding。
  - `--record-stop-block` 啟動 lumos 實測 1.3 秒，上限 5 秒，慢機器有餘裕。
- ③ 記憶體與工作量
  - `kubectl kustomize` 的輸出先整包讀進記憶體再切 4MB。`_read_files` 最壞 200 檔乘 4MB 同時駐留，約 800MB。這兩條都是理論上限，實際不會到那個量。
  - 收據與待驗收檔不是只增不減。鉤子寫待驗收時走 `_cache_dir_under_home`，會順手刪 7 天以前的檔。`_read_receipts` 只讀最新 400 張，沒有二次方的迴圈。
- ④ 檔案
  - 我讀到的資源類開檔都有關：`open` 在 `with` 裡，`os.open` 在 `finally: os.close`，`opener.open` 在 `with` 裡，port-forward 的 stdout 在 `close()` 裡關。
  - `_home_cache_write` 用 mkstemp，ENOSPC 時會留 `.tmp` 殘骸，但這支 helper 不在這份 diff 裡，7 天清理會掃掉。

### pitfalls 檢核清單 5 條
1. `deploy-verify-hook.py:87` 的 global `_BUDGET_START`（共享狀態有沒有鎖）：誤報。鉤子是單程序單執行緒，沒有 threading，且併發在這個 repo 判範圍外。
2. `deploy-verify-hook.py:962` 的 `open(`：誤報。是 `with open(f, "rb") as fh`，會確定 close。
3. `deploy-verify-hook.py:1082` 的 `os.open`：誤報。寫入後 `finally: os.close(fd)`，且帶 O_NOFOLLOW。
4. `deploy-verify-hook.py:1186` 的 `open(`：誤報。是 `with open(path, "rb")`。
5. `scripts/lumos:47262` 的 `opener.open(...)`：誤報。是 `with ... as resp`，會 close。但同一行附近的逾時與讀取大小問題見上面的 ⚠。

### 圖譜鏡頭
這次派工沒附固定席節點（「鏡頭計算超時」），不必逐條答。我只確認了一件事：鉤子預算的算法與 `HOOK_BUDGET["deploy-verify-hook.py"] = 15`（內層 10.5 秒）一致，實跑沒有超過。

最高等級是 minor：沒有發現會做出錯行為的資源問題，但有兩處孤兒程序（R1、R2）和兩處讀不全或走不完的邊界（R3、R4）。實驗用的臨時目錄已刪，我開的孤兒程序也已手動清掉。
