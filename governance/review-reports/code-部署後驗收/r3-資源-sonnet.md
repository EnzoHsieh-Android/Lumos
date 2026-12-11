severity: minor

三條 finding 都是 minor。子程序收掉、HTTP 回應大小上限、讀檔、判讀成本這幾項,實測都過關。

### R1 設定檔掃描後的去重迴圈是平方級,不受時限管,逾時被砍時待驗收整筆丟失
severity: minor
blocking: 否
引句:「if kind == "Deployment" and name and name not in names:」
file: `scripts/hooks/claude/deploy-verify-hook.py:1243`
1. 輸入是 `kubectl apply -f big.yaml`,沒帶 `-n`,檔案在 4MB 讀取上限內,裡面有約 9 萬個 `---` 分隔的小 Deployment 文件。
2. `_scan_path` 掃描本身只要 0.6 秒,每支檔前也有 `_left()` 檢查。但掃完之後,`_namespaces` 對 `found` 逐筆做 `name not in names`(list 比對)和 `ns not in nss`。這段沒有時限檢查,是 O(n²)。
3. 實測 `names` 迴圈 50.7 秒,`nss` 迴圈(6.4 萬個不同 namespace)23.1 秒。整支鉤子跑 49 到 54 秒,預算是 15 秒(內層 10.5 秒)。
4. Claude Code 在外層 15 秒砍掉鉤子後,`~/.cache/lumos/deploy-verify/` 底下沒有任何待驗收檔,這次部署不會被收工擋攔到。這違反節點 `hook逾時預算` 的 FLOW 行:內層走自己的 fail-open,不是被外面砍掉。
重現:`python3.14 run.py x "kubectl apply -f big2.yaml" 15` 跑 49 到 54 秒。另起程序在 15 秒時 kill,結果是 `killed at 15s`,`pending files: []`。大小接近實務的對照:200 個 4MB 檔加 `-R` 時,鉤子 10.8 秒結束並記成未定,每支檔前的時限檢查有效。
歸因:有證據的原有漏查。修前(`dv-r2-reviewed`,用 `git show` 取出同一支鉤子,只改輸入路徑)跑 `kubectl apply -f big2.yaml`:49.6 秒,同一問題。修後:54 秒。這段迴圈修補沒碰,只有上游掃描被快取與逐檔計時包住。

### R2 鉤子只接 SIGTERM,收到 SIGHUP 時 kubectl 與它的子孫變孤兒
severity: minor
blocking: 否
引句:「except (ValueError, OSError):」
file: `scripts/hooks/claude/deploy-verify-hook.py:1793`(`_on_bash` 內的 `signal.signal(signal.SIGTERM, _bye)` 那段,引句取自它的 except 行)
1. 輸入是鉤子跑 `kubectl apply -k k`,假 kubectl 睡 300 秒並另開子程序,在鉤子執行中途送 SIGHUP。
2. kubectl 在自己的 session 與程序群組,鉤子被 SIGHUP 預設行為直接終止,不走 `except BaseException: _kill_group`。
3. 結果 kubectl 加它的子孫(`sh -c 'trap "" TERM; sleep …'`)留在 ppid=1,直到自己結束。
4. 同一個修補在主程式 `lumos deploy-verify` 裡,SIGHUP 與 SIGINT 都走了正常收尾,鉤子沒有對齊。
重現:送 SIGTERM,鉤子 rc 0 且 `ps` 沒有殘留。送 SIGHUP,鉤子 rc -1,`ps` 看到 kubectl 與 `sleep 7771` 或 `sleep 7772` 殘留。送 SIGINT,`ps` 沒有殘留,但鉤子印出 KeyboardInterrupt traceback。
歸因:有證據的原有漏查。修前版只收 SIGTERM 之外的情況也同樣不處理;這輪只加了 SIGTERM。修前與修後我只實測了修後一版,修前版 SIGTERM 路徑未跑,所以歸因只算部分查證。
實務上 Claude Code 逾時送的是 SIGTERM,SIGHUP 情境要關終端才會發生,所以降為 minor。

### R3 管理介面讀取的整體時限不管標頭階段,慢慢吐標頭的回應可以拖過總時限
severity: minor
blocking: 否
引句:「end, parts, size = time.monotonic() + _DV_HTTP_TIMEOUT, [], 0」
file: `scripts/lumos:47862`
1. 輸入是 port-forward 後面的服務先回 `HTTP/1.1 200 OK`,之後每 4 秒補一點標頭。
2. `opener.open(req, timeout=10)` 的 10 秒只管單次 socket 收資料。`end` 這個整體時限要到進了 `with` 之後的 body 迴圈才檢查,標頭階段沒有。
3. 實測「標頭慢吐」在 160.2 秒後才回 `fail`,超過 `_DV_TOTAL=90` 與 Bash 的 120 秒。
4. 修補要擋的「body 慢吐」案例有生效:12.1 秒回 fail,訊息是「管理介面的回應太慢」。回應過大的案例 0.0 秒回 fail「回應過大」。
重現:`http_t.py header` 輸出 `('fail', '管理介面的回應太慢(超過 10 秒還沒送完)') 160.2s`。
歸因:標頭階段的缺口是有證據的原有漏查。`opener.open(req, timeout=…)` 這行修補前後都沒動,我沒另跑修前版。body 階段是這次修補的對象,修補有效。
觸發要有一個故意慢吐標頭的服務在叢集內,威脅模型是單人自用,所以只給 minor。

### 檢核清單(資源類 4 條與併發 1 條)
- `deploy-verify-hook.py:1140`(`_scan_path` 的 `with open`):誤報。`with` 確定關閉,先 `os.stat` 擋非一般檔,再 `read(_OUT_MAX)` 有上限。
- `deploy-verify-hook.py:1280`:誤報。`os.open` 緊接 `try/finally: os.close(fd)`。
- `deploy-verify-hook.py:1402`(`_read_text`):誤報。用 `with`,尾端讀取有 `_READ_MAX` 上限。
- `scripts/lumos:47863`:誤報。`with opener.open(...)` 在提前 return 或例外時都會關。
- 併發題(鎖):範圍外,誤報。

### 圖譜固定席
- 固定席列出的 `guard-kill`、`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle`、`design-loop`、`測試假綠形態` 等合約,這份 diff 沒有碰到它們宣稱的行為。
- 與這次最相關的是「超出上限只列名」的 `hook逾時預算`,我讀了原文。它的 FLOW 與 WHY 要求內層一律取「天花板×0.7 減已耗」,逾時走自己的 fail-open。部署後驗收鉤子的 15 秒、內層 10.5 秒設定與修補本身一致。例外就是 R1:去重迴圈不看時限,違反該節點宣稱的行為。
- 「這次新增的殘留」一段寫算不出來,我沒有材料可答。

### 三問
1. 原問題的修復效果:
   - 鉤子 kustomize 路徑(假 kubectl 會開子程序、忽略 SIGTERM、睡很久、輸出爆量、慢慢吐、關掉 stdout):逾時、輸出爆量、SIGTERM、SIGINT 之後 `ps` 都沒有殘留。
     - 逾時 4.3 秒結束、輸出爆量 0.2 秒結束,兩者都記成未定。
     - 這些主張只跑了修後版;修前版只對 R1 一個案例跑了。
   - 驗收指令的 kubectl(睡很久、忽略 SIGTERM):SIGTERM 與 SIGHUP 回 143,SIGINT 回 -2,`ps` 都沒有殘留。
   - 管理介面回應過大 0.0 秒回 fail,body 慢吐 12.1 秒回 fail。
2. 修補處的正常、錯誤與相鄰路徑:
   - 快取鍵是 `(路徑, bool(recursive))`,分得出遞迴與不遞迴。
   - 200 支 4MB 檔加 `-R`:10.8 秒內結束並記成未定。
   - 單行 4MB 無換行:0.3 秒。
   - 兩萬字的指令:`_redact` 與 `_shell_code_unknown` 各種最壞形狀都在 0.003 秒以下。
   - 700 段 `apply -f`:0.1 秒。
   - 1800 個 `--set`:0.2 秒。
   - 900 段 `apply -k`:被預算在 10.5 秒收掉,未超過 15 秒。
   - 有問題的是 R1 的去重迴圈、R2 的 SIGHUP、R3 的標頭階段。
3. 新發現的同一案例修前修後:只有 R1 兩版都跑了,修前 49.6 秒、修後 54 秒,同樣超時。R2 與 R3 只跑了修後版,都判為原有漏查。

最高等級 minor:這輪修補要擋的子程序殘留、輸出爆量、慢吐 body 都有效,剩下三個只在極端輸入、關終端或惡意慢吐的服務下才發生。
