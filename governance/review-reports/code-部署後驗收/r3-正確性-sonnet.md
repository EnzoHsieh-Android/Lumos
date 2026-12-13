severity: minor

### C1 管理介面的總時限只管回應本文,慢慢吐標頭不受限
severity: minor
blocking: 否
引句:「不跟轉址(帳密不能跟著送到別的位址);整段讀取不超過逾時秒數(逾時參數只管單次收資料,慢慢吐的回應要自己算)。」
file: `scripts/lumos:47849`(`_dv_mgmt_get`)
1. 輸入:管理介面(或 port-forward 後面的東西)收到請求後,把狀態行和標頭一小段一小段慢慢送,每次間隔小於單次逾時,而且標頭一直不收尾。
2. 走到哪一段:`opener.open(req, timeout=_DV_HTTP_TIMEOUT)` 還在讀標頭。程式在 open 之前算好 `end`,但只在 `while size <= _DV_HTTP_MAX` 迴圈裡比對。進不了迴圈就沒有任何總時限檢查。
3. 壞在哪:docstring 和新測試 `t_deploy_verify_mgmt_slow_redirect_deep` 都說整段讀取受時限管,實際只有本文受管。標頭慢吐時,單次讀取每次都重新計時,不會逾時。
   - 就算標頭很快送完,最後一次 `read1` 也可能多等一個單次逾時,所以最多約兩倍時限。
   - 呼叫端 `_dv_queue_numbers` 在每條佇列開頭會呼叫 kubectl,這道檢查會擋住總時限用完之後的下一條。但單條佇列內卡住時,這道檢查擋不到。
4. 範圍:本機的使用者自己的叢集和管理介面,這個 repo 的威脅模型不重視這種情境,所以只算 minor。
重現:探針腳本。伺服器先送 `HTTP/1.1 200 OK\r\n`,再每 0.4 秒送一段不收尾的標頭(`X-A: b`)。用同樣的 opener(`ProxyHandler({})` 加不跟轉址的處理器),設 `timeout=1.0`。結果印出 `opened`、`took 4.8`,約為上限的 5 倍,而且只要伺服器繼續吐就不會停。
歸因:有證據的原有漏查。修前 `resp.read(_DV_HTTP_MAX+1)` 同樣沒有總時限,這次修補只補了本文那一段。修前:讀碼確認同樣的開頭路徑沒有總時限檢查,沒有另外跑修前版本。修後:上述探針。

### 檢核清單
`/private/tmp/claude-501/s/874871383547/scratchpad/code-dv-r3-manifest.json` 我沒有逐條讀。這份檔不在我讀的那包 patch 範圍內,所以不判那 5 條。

### 圖譜固定席
尾端說這次沒附固定席節點(鏡頭計算超時)。我沒有另外讀 `code-dv-r3-lens.txt`,所以沒有材料逐條回答,也不判有沒有破壞合約。

### 角色鏡頭
- be-api-compat(舊版呼叫端是否相容):
  - 收據新增的 `workloads` 欄,舊收據沒有這欄。讀收據的一側用 `.get`,沒有這欄時看起來是「整個 namespace 都驗過」。
  - 退出碼 0、1、2、3 的語意沒變。
  - 名字規則改成 `\Z` 之後,只會多拒結尾帶換行的名字。
- be-authz:本次沒有新增對外端點。管理介面不跟轉址,帳密不會送到別的位址,這是新增的保護,我另外實測確認了轉址不會被跟隨。

### 本案特定鏡頭走查
- 名字規則:`\Z` 讓 `dev\n` 被拒。單字元名字 `a` 能通過,最長 253 字元的邊界沒問題。
- kubectl 子程序:
  - 逾時:`_dv_reap` 砍整個程序群組、再 communicate 收尾,不留殭屍,錯誤訊息是「逾時」。
  - 被中斷:SystemExit 和 KeyboardInterrupt 走 `except BaseException`,先收掉子程序再往上丟。
  - kubectl 不存在:Popen 丟 OSError,變成「跑不起來」,結束碼 2。
  - 輸出很大:communicate 邊收邊存,不會卡住管線。
  - 回傳值:三元組形狀沒變,所有呼叫端照舊可用。
- 管理介面:
  - 正常回應:通過。
  - 分塊回應:3.14 的 `read1` 支援分塊,通過。
  - 剛好等於上限:再讀一次得到空內容就 break,不被判過大。
  - 超過上限:判過大。
  - 轉址:變成 HTTPError(302),判「管理介面拒絕」。
  - 慢送本文:判「回應太慢」。
  - 例外:`return` 發生在 `with` 區塊內,連線會正常關閉。
- 訊號處理:
  - 進來前被忽略的訊號(nohup 的 SIGHUP、背景執行的 SIGINT)不接手。
  - Ctrl-C 變成 KeyboardInterrupt,SIGTERM 與 SIGHUP 變成 SystemExit(143)。
  - `finally` 先收 port-forward,再把訊號處理器還原;原本是 None 的還原成 SIG_DFL。
  - 安裝發生在 `try` 之前,中間只有函式定義。
- `--workload`:
  - 重複的名字在 `_dv_parse_workloads` 就去重了。
  - 有任何一個名字不存在,整次回 2,訊息列出前 5 個缺的名字。
  - 沒指名時用 `sorted(deps)`,沒有 Deployment 就回 2。
  - 有清單時 `--workload` 被完全忽略,這是修補前就有的行為,這次沒動它。

### 三問
本席只審主程式 `scripts/lumos` 那包修補;`r3-behavior-cases.json` 與 attribution_limits 沒有另外讀。
1. 原問題的修復效果(行為證據):
   - 我用 `HOME` 與 `XDG_CACHE_HOME` 指到臨時目錄,跑了 `python3.14 scripts/test_lumos.py -k t_deploy_verify_`,結果 168 項通過、0 失敗。
   - 其中包含這次新增或改動的 `t_deploy_verify_mgmt_slow_redirect_deep`、`t_deploy_verify_hangup_ignored_stays_ignored`、`t_deploy_verify_kubectl_call_limits`。
   - 我沒有跑修前版本,也沒有把守衛改壞看測試會不會紅,所以「修前紅、修後綠」與改壞抓錯的證據是未判定。
2. 修補處的正常、錯誤與相鄰呼叫路徑:都仍成立,依據是上面的走查和 168 項通過。
3. 新發現 C1 在修前的結果:修前 `resp.read(_DV_HTTP_MAX+1)` 同樣沒有總時限,所以修前修後行為相同,不是修復造成的回歸。

最高等級是 minor:這輪修補的行為都站得住,只剩一個本機單人情境下很少會發生的時限缺口,沒有擋住合併的問題。
