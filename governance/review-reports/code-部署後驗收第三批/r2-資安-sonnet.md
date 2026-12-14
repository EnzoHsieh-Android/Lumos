severity: minor

我逐行讀了整份 patch,也查了 hook 裡 `_K8S_NAME`、`_CTX_NAME`、`_claim`、`_load_json` 與 PATH 清洗那幾處的原文。結論是沒有 blocker 或 major,只有 3 條縱深防禦的 minor,都不阻擋。

## ① 提示注入

已看,無可利用的洞。

- 叢集回來的名字要先過 `_K8S_NAME`(小寫英數開頭與結尾,最長 253)。uid 要過 `_FB_UID`,版本註記只收 1 到 20 個阿拉伯數字,其他一律記空字串。名字裡不可能有空白、引號或換行。
- 清單來的叢集代號要過 `_CTX_NAME`(不能用 `-` 開頭),namespace 要過 `_K8S_NAME`。
- 組給 AI 的指令都用 `shlex.quote`,另有 `_plain` 把關。`--context`、`-n` 都是獨立參數,值不會被當成旗標。
- 補記的 `command` 欄位是寫死常數 `(收工時比叢集版本發現)`,沒有叢集或使用者的自由文字。
- 擋下訊息裡的 `oldrev` 版本字串來自收據,收據是 lumos 用 `_dv_norm_rev` 正規化成數字寫的,不會夾自由文字。
- 逐筆放棄指令 `--waive --pending {safe(r["id"])}` 的 id 沒有 shlex.quote 或 `_plain`。補記的 id 是鉤子自己產的 `os.urandom(4).hex()`,要能改待驗收檔才能塞怪字,屬刻意偽造,見 minor 3。

## ② 讀寫與執行越界

已看,無越界,只有 1 條縱深防禦。

- 寫檔:基準檔走 `mkstemp(dir=d)` 加 `os.replace`,不跟捷徑。待驗收檔走 `O_NOFOLLOW`,並先過 `_stop_dir_ok`。檔名用的 sid 經 `_mark_name`,沒有路徑穿越。
- 執行:`kubectl` 用清過的 PATH(只剩絕對路徑項)找,參數是陣列,沒有 shell 插值。記帳子程序的 argv 是陣列。測試檔沒有真憑證,也沒有 `shell=True`。
- 密鑰:新增程式、範本、說明裡沒有密鑰或信箱。

1. 不信任的專案能讓收工鉤子連使用者本機的叢集 ⚠ 推論
severity: minor
   blocking: 否
   引句:「平行讀清單列的目標(全部 repo 合計最多 6 個)上 Deployment 的名字、uid 與版本註記」
   引句:「proc, _missing = _spawn_kubectl(["--context", ctx, "-n", ns, "get", "deployment", "--request-timeout=3s", "-o", _FB_JSONPATH],」
   - 誰:使用者本人,在別人給的、帶有 `.lumos/` 並寫了 `cluster_fallback: true` 的專案裡開一輪會談並收工。
   - 從哪:收工鉤子讀專案自己的 `.lumos/deploy-checks.json`,它決定要連哪個 context 與 namespace,kubectl 的工作目錄也是那個專案。
   - 送什麼:清單裡寫上使用者本機真實存在的 context 名稱(例如 prod)。
   - 拿到什麼:唯讀地列出 Deployment 名字與 uid,可能順帶執行使用者 kubeconfig 裡的憑證外掛。補記一旦發生,這些名字會進擋下訊息,也就是進到 AI 的視野。
   - 說明:只唯讀,context 必須是使用者本機已有的,也沒有寫入或密鑰外洩。這是自用工具、單人模型,所以只標縱深防禦。
   - 可補的做法:開關要求使用者的專案層設定也同意,或同一個專案第一次開啟時先問人。
   - 材料外佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1565`(讀清單用 `_load_json`,沒有信任判斷)

## ③ 非刻意、一步就能繞過的守衛

兩個你點名的路徑我都走過一遍。

- 名單外 repo 的基準搬移:`_fb_carry` 只搬時刻不到 7 天、又不晚於這次開始的目標。名單外 repo 重新開啟時會跟舊基準比,補記的時刻是舊基準的時刻(往回倒)。這樣是多擋,不是少擋。照常操作下,保底不比對的情況我沒找到。
- 收到訊號時記下不丟例外的那段:`_SPAWNING["sig"]` 在開程序期間置位,`_spawn_kubectl` 開完當場收掉程序群組並丟 `SystemExit(0)`。程序都有登記進 `into`,不會變孤兒。但這個結果會帶出下面的 minor 2。

2. 收工讀叢集的 5 秒內按 Ctrl-C,這一次收工的擋下被跳過
severity: minor
   blocking: 否
   引句:「raise SystemExit(0)」
   引句:「接住 SIGTERM、SIGHUP、SIGINT 改成正常結束(外層逾時、關終端、Ctrl-C)」
   - 誰:使用者本人,開了叢集保底的專案裡,收工鉤子正在讀叢集時按 Ctrl-C,或終端被關。
   - 從哪:`_cluster_fallback` 先裝好 `_exit_on_signals`,再開 `kubectl` 讀叢集,最長 5 秒。
   - 送什麼:一個 SIGINT 或 SIGHUP,送到 `_fb_read` 等待期間。
   - 拿到什麼:`SystemExit(0)` 讓整個 `_on_stop` 結束,後面的 `_problems` 與擋下判斷沒跑。就算待驗收檔裡早有指令記下的未驗收部署,這一次收工也放行。
   - 說明:基準沒前進,`_claim` 也沒消耗,下一次收工會重判,所以只是延後。舊版收工只讀本機快取(毫秒級),沒有這個時間窗,這是這批新增的。
   - 可補的做法:例外處理時先對已知待驗收做一次不連叢集的比對,或收到訊號時改記存活事件並放行。
   - 材料外佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1916`(`_claim`)

3. 放棄指令的 id 沒再過 `_plain` 與 shlex.quote(縱深防禦,推論)
severity: minor
   blocking: 否
   引句:「lines = [f'    lumos deploy-verify --waive --pending {safe(r["id"])} --note "<理由>"' for r in cluster[:10]]」
   - 誰:能改 `~/.cache/lumos/deploy-verify/<sid>.pending.jsonl` 的人。
   - 從哪:把某筆 `via` 是 cluster 的紀錄的 id 改成含空白或分號的字串。
   - 送什麼:怪 id。
   - 拿到什麼:擋下訊息裡出現含怪字的可抄指令,給 AI 照抄。
   - 說明:要先改檔才行,屬刻意偽造,範圍外,所以標推論。補記的 id 本來就是鉤子產的 hex。可補的做法:讀入待驗收時就驗 id 只含 `[0-9a-f]`,或輸出前過 `_plain` 並 quote。

總結:最高等級 minor,會擋下的 0 條
