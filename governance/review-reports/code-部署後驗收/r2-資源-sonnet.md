severity: minor

### R1 管理介面回應慢慢吐資料時,不受 10 秒讀取逾時,也不受驗收總時限約束
severity: minor
blocking: 否
引句:「body = resp.read(_DV_HTTP_MAX + 1)」
file: `scripts/lumos:47842`
1. 輸入:port-forward 另一端的管理介面回 `Content-Length: 1000000`,之後每 4 秒送 1 個位元組。
2. 走到 `_dv_mgmt_get`。`timeout=_DV_HTTP_TIMEOUT` 只管單次 recv。`read(n)` 會一直讀到湊滿 n 個位元組或連線結束。
3. 壞在這條路不看 `_DV_TOTAL`(90 秒)。修補只加了位元組上限,沒加時間上限。上限超過時落到 `"fail"`,也就是結束碼 2「驗不了」,這個落點正確。
重現:假 HTTP 伺服器依上述方式送資料,對 `m._dv_mgmt_get(port,"u","p","/","q")` 設 `signal.alarm(40)`。40 秒時仍卡在讀取,被 alarm 打斷(rc=142)。
歸因:有證據的原有漏查。修前:`resp.read()` 同樣沒有時間上限,只是連位元組上限也沒有。修後:同一個假伺服器,仍卡滿 40 秒。

### R2 `_DvRun.kubectl` 逾時或收到 SIGTERM 時只殺 kubectl 本身,它叫起來的子程序殘留
severity: minor
blocking: 否
引句:「r = subprocess.run(self.base(namespace) + args, capture_output=True, text=True, errors="replace",」
file: `scripts/lumos:47770`
1. 輸入:kubectl 會再開子程序(例如 exec 憑證外掛),而且這個子程序會睡很久。
2. 走到 `subprocess.run(timeout=…)` 的逾時路徑,或 `on_term` 丟出 SystemExit 時 run 的 `except` 路徑。
3. 壞在 run 沒有 `start_new_session`,而且只 `kill()` 直接子程序,孫程序殘留。同一支程式裡 port-forward 已用新程序群組加整組砍,這條沒對齊。
重現:`_DV_CALL_TIMEOUT=2`,假 kubectl 是 `( trap '' TERM; exec sleep 300 ) & exec sleep 300`。`run.kubectl(["get","pods"])` 在 2.1 秒丟出 `_DvAbort`(逾時),`ps` 看到孫程序 `LUMOSFAKEGC sleep 300` 還在。我手動清掉了。
歸因:有證據的原有漏查。這幾行修補沒動,只改了 `first` 那一行。修前與修後是同一段程式,行為相同。

### R3 鉤子的 kubectl kustomize 輸出整段先進記憶體才截斷,逾時殺掉後清緩衝還會超出預算
severity: minor
blocking: 否
引句:「out, _err = proc.communicate(timeout=left)」
file: `scripts/hooks/claude/deploy-verify-hook.py:994`
1. 輸入:`kubectl apply -k <目錄>`,kustomize 輸出無限(假 kubectl 是 `exec yes "apiVersion: v1"`)。
2. `communicate` 把 stdout 全部收進記憶體,之後才 `out[:_OUT_MAX]`;`_OUT_MAX` 沒有在讀取當下生效。
3. 壞在記憶體隨 `left` 線性成長。實測 `--budget 3`(left 約 2.1 秒)時 maxrss 約 2.2 GB。預設 `--budget 15` 時 left 約 10.5 秒,約等於 11 GB,而且沒有上限。殺掉群組後的 `communicate(timeout=2)` 還要清緩衝,實測整段 4.68 秒,超過 left。群組有收掉,事後 `ps` 沒有殘留。
重現:如上。修前版本同樣方式跑,maxrss 約 0.9 GB、4.03 秒。
歸因:有證據的原有漏查。修前 `subprocess.run(capture_output=True)` 也是整段緩衝,修補沒改這一點。修補後記憶體數字比修前高,但我只跑了一次,時間與機器負載不同,不能比;未判定是否更糟。

### R4 鉤子讀設定檔的迴圈沒有時間與總量限制
severity: minor
blocking: 否
引句:「texts.append(fh.read(_OUT_MAX).decode("utf-8", "replace"))」
file: `scripts/hooks/claude/deploy-verify-hook.py:1068`
1. 輸入 A:`-f <目錄>` 內有 200 個各 4 MB 的 yaml,剛好踩在 `_FILES_MAX` 邊界,不會被拒。輸入 B:一條不超過 20000 字的指令,裡面 600 段 `kubectl apply -f big4.yaml; …`,指向同一個 4 MB 檔。
2. `_read_files` 讀檔、`_scan_manifest` 掃檔,迴圈裡沒有檢查剩餘時間。只有 `_list_files` 與 `_kubectl` 有檢查。
3. 壞在輸入 A 讀檔 1.08 秒加掃檔 14.99 秒,maxrss 約 505 MB。輸入 B 共 26 秒。兩者都超過內層 10.5 秒,也超過外層 15 秒。鉤子被外層殺掉後,後面那幾段的待驗收永遠沒寫,也沒有 mark 事件,漏記沒有任何痕跡。每段約 43 毫秒,線性成長。
重現:`_Recorder(...).run()` 實測,n=1、10、100、600 依序約 0.43、0.4、4.0、25.9 秒。
歸因:未判定。修補只在 `_list_files` 加時間檢查,讀檔迴圈在修前修後都沒有;只在修後版本量過,沒跑修前版本。

### R5 鉤子自己沒有 SIGTERM 處理,被外層逾時殺掉時,新開的程序群組裡的 kubectl 不會跟著死
severity: minor
blocking: 否
引句:「stdin=subprocess.DEVNULL, cwd=cwd or self.cwd0, env=env, start_new_session=True)」
file: `scripts/hooks/claude/deploy-verify-hook.py:963`
1. 輸入:鉤子正在 `communicate` 等 kubectl,外層送 SIGTERM。
2. 預設的 SIGTERM 直接結束程序,`except BaseException: self._kill_group(...)` 不會執行。
3. 壞在 kubectl 現在在自己的 session,殘留的 pgid 是 4340,不是鉤子的群組。修前殘留的 pgid 是 4142,跟鉤子同組。如果外層是整組殺,修前會被帶走,修後不會;如果只殺鉤子 pid,兩版相同。外層到底怎麼殺我沒有材料,所以歸因未判定。
重現:假 kubectl 忽略 TERM 並睡 300 秒。對鉤子送 SIGTERM 後,`ps` 兩版都看到 kubectl 殘留(修前 pgid 4142,修後 pgid 4340)。已手動清掉。
歸因:未判定。

### 檢核清單
- 資源類 4 條都是誤報:
  - `deploy-verify-hook.py:1067` 的 `open` 在 `with` 內。
  - `:1204` 的 `os.open` 在 `finally: os.close(fd)`。
  - `:1326` 的 `open` 在 `with` 內。
  - `scripts/lumos:47841` 的 `opener.open` 在 `with` 內;HTTPError 路徑沒有 resp 要關。
- 併發類 1 條(`:90`)是範圍外,不審。

### 第 1 到 5 點的逐項結論
- 子程序,正向:鉤子 `_kubectl` 逾時時整組(含孫程序)都被收掉。我用假 kubectl(會再開孫程序、忽略 TERM)跑,2.11 秒返回,`ps` 沒有殘留。
- 子程序,正向:`kill_group` 開在 `start_new_session` 的群組,pgid 等於 pid;砍前 leader 還沒被 wait 收走,所以不會重用 pid 砍到別人,砍的只會是自己開的程序。
- 子程序,正向:殺完有等 `communicate(timeout=2)`,沒有殭屍;群組已不在時 `killpg` 丟 OSError,會退回 `proc.kill()`。
- 子程序,正向:port-forward 在 SIGHUP 路徑會被收掉,`t_deploy_verify_port_forward_lifecycle` 在修後版本綠。
- 時限與預算:未涵蓋的路徑是 R1(HTTP 慢送)與 R4(讀檔、掃檔迴圈)。收據讀取最壞 2000 張,我測了 50k 張小收據,0.28 秒,可接受。
- 檔案與記憶體,正向:只讀檔尾。300 MB 沒有換行的單行檔讀取很快,結果是被丟棄的半行。
- 檔案與記憶體:收據掃描上限邊界,另一個 repo 的收據超過 2000 張且都比本 repo 新時,本 repo 的收據讀不到。這個情境不太可能發生,所以不列 finding。
- 大輸入判讀成本:近兩萬字的最壞輸入(`xargs kubectl get` 重複、`_loose_deploy` 用 3900 個 `helm`、多段、指令替換、巢狀 `bash -c`、多行輸入)都在 0.4 秒以內,沒有平方級退化。
- 圖譜鏡頭:這次沒附固定席節點,不逐條答。

### 三問
1. 原問題的修復效果:
   - 鉤子收掉子程序:修後 `_kubectl` 逾時整組收掉,假 kubectl 實測無殘留。
   - port-forward:SIGHUP 路徑修後測試綠。
   - 修前版本的子程序與 SIGHUP 路徑沒有重跑,未判定。
2. 修補處的正常、錯誤與相鄰呼叫路徑:
   - 逾時與例外路徑都成立。
   - 相鄰的 `_DvRun.kubectl`(R2)、HTTP 讀取(R1)、設定檔讀取(R4)仍有缺口。
3. 新發現同案例修前修後:
   - R1:修後卡滿 40 秒。
   - R2:修前修後同一段程式,行為相同。
   - R3:修前 maxrss 約 0.9 GB、4.03 秒;修後約 2.2 GB、4.68 秒。
   - R5:修前殘留 pgid 4142(同組);修後殘留 pgid 4340(獨立組)。
   - R4:只有修後數據,未判定。

整體最高等級是 minor:資源面沒有找到會讓驗收或鉤子做出錯結論的洞,殘留的缺口都需要刻意構造的輸入才會碰到。
