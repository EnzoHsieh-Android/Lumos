severity: major

審查鏡頭:資源併發。已對照 `deploy-verify-hook.py`、`_hookshared.py`、`_hookevent.py` 與 `merge-claude-settings.py` 實際查證。

1. 〈做法〉收工:每回合結束都連叢集、而且是逐個目標序列讀
   - 引句:「待驗收檔與快照檔兩個都沒有才直接結束」
   - 問題:現在的 `_stop_entry` 在沒有待驗收檔時直接 `return 0`(`deploy-verify-hook.py` 的 `_stop_entry`),所以每次收工只付一次檔案存在檢查。改成「快照檔也算」之後,消費專案只要有驗收清單,第一個提示送出就會留下快照檔。從此每個回合的每次 Stop 都會進 `_guard`,對最多 6 個目標逐個跑 `kubectl get deployment`。正常叢集約 6 秒,慢叢集吃到內層預算。
   - 這個延遲落在使用者每個回合結束之前,包含完全沒部署的回合。`stop_hook_active` 續做時,同一回合的每次 Stop 都再讀一輪。
   - 〈實務隱患〉效能那條只寫「多最多 6 次 kubectl」,沒有承認這是每回合的使用者可見延遲。RETIRE-IF 也只量擋下事件,沒有量延遲。
   - 預算算術:內層 10.5 秒(15×0.7)。單次取 min(3, 剩餘−3)、剩餘−3 小於 1 秒就停,所以三次逾時就停,約 7.5 秒。但 `_kill_group` 殺掉後還會 `proc.wait(timeout=2)`,這個寬限沒算進預算。最壞約 9.5 秒,「留 3 秒」不成立。之後 `_record_block` 的逾時是 `min(5, _inner_budget)`,`_inner_budget` 有 1 秒下限,所以只剩約 1 秒。
   - 總時間仍在外層 15 秒內。擋下輸出在記帳之前(`_emit` 先於 `_record_block`),所以記帳被砍不會漏擋。
   - 佐證:``file: `scripts/hooks/claude/deploy-verify-hook.py:1774` `` 的 `_stop_entry`;``file: `scripts/hooks/claude/deploy-verify-hook.py:1085` `` 的 `_kill_group` 有 2 秒等待。
   - 修法方向:各目標並行起 kubectl 再統一收,或規定寬限也要計入預算。
severity: major
   - blocking: 是(每回合的使用者可見延遲沒有被設計吸收,預算算術在寬限下也不成立)

2. 〈做法〉收工與背景子程序:被砍、關終端時 kubectl 變孤兒,spec 沒寫訊號處理
   - 引句:「鉤子被砍不會連帶砍它,它最多再跑 30 秒」
   - 問題:現有 `_spawn` 把 kubectl 開在 `start_new_session=True` 的獨立群組。`_on_bash` 因此特地接 SIGTERM/SIGHUP/SIGINT 才收掉,註解寫明「鉤子被砍時不會跟著死」。
   - 新增的收工比對在 `_on_stop` 路徑,spec 沒要求同樣的處理。使用者按 Esc 中斷 Stop 鉤子、或關終端(SIGHUP,Python 預設直接結束)時,正在跑的 kubectl 脫離群組繼續活著。
   - spec 只對背景子程序說「最多再跑 30 秒」,但 kubectl 本身沒有 `--request-timeout`。API 伺服器不回應時,孤兒不受 30 秒上限約束,而且每個回合、每次收工都會再產生新的。
   - 背景子程序自己被 SIGKILL 或隨機器關機時,同樣沒有任何收尾。
   - 佐證:``file: `scripts/hooks/claude/deploy-verify-hook.py:1066` `` 的 `_spawn` 用 `start_new_session=True` 且沒帶 `--request-timeout`;``file: `scripts/hooks/claude/deploy-verify-hook.py:1795` `` 附近 `_on_bash` 的訊號處理在 `_on_stop` 沒有對應;`_read_capped` 逾時才殺群組。
severity: major
   - blocking: 是(同一支鉤子已有明確先例,新增的兩條 kubectl 路徑沒承接,孤兒上限沒有硬界線)

3. 〈做法〉快照檔:暫存檔名未定義唯一,同一會談的併發子程序會互相踩
   - 引句:「整份寫成暫存檔再換名;超過 256 KB 不寫。每回合覆蓋同一支。」
   - 問題:spec 沒寫暫存檔名怎麼取。同一會談連續兩次送出提示時,兩個子程序併行。
   - 若暫存名是固定的(例如 `<sid>.snap.json.tmp`),兩邊 `open(..., "w")` 互相截斷並交錯寫入。接著各自 `os.replace`,第二個會 ENOENT,或把交錯的內容換成正式檔。
   - 結果是壞 JSON。收工會當成「快照壞掉」整段跳過,等於保底被靜默關掉,而 spec 說這種情形「漏一次」。
   - 對照:收據寫檔用 `rcpt.<毫秒>-<token_hex(4)>.json` 帶隨機尾碼(`_dv_write_receipt`),spec 沒有照辦。
   - 另一個序問題:舊回合的子程序比新回合的慢完成時,後寫的舊快照蓋掉新快照。收工比 `prompt_id` 對不上,整回合保底被跳過。spec 把這個接受成「後寫的那個贏」,但可以用 `ts` 比較避免:寫入前讀現檔,現檔 `ts` 較新就不覆蓋。
   - 佐證:``file: `scripts/lumos:48554` `` 收據檔名帶隨機尾碼;spec 對快照暫存檔名沒有任何規定。
severity: major
   - blocking: 是(暫存名不唯一在併發下會直接寫出壞檔,而「連續快速送出」正是審查點名要驗的時序)

4. 〈做法〉背景子程序:連續送出時沒有互斥、沒有上限,每回合各起一個
   - 引句:「鉤子叫起來就結束(不等它)」
   - 問題:每次送出提示都起一個新的子程序,完全不看上一個結束沒有。慢叢集下每個子程序可活滿 30 秒、發最多 6 次 kubectl。
   - 30 秒內連送 N 個提示(佇列提示、自動化送出)就有 N 個並行、最多 6N 個 kubectl 打同一個 API 伺服器。上限只靠時間,不靠數量。
   - 沒有鎖或 pid 檔,也沒有「同會談已有活著的子程序就取消舊的」。
   - 同一個 `~/.cache/lumos/deploy-verify` 目錄的 `_cache_dir_under_home` 每次還會列目錄,並對每個檔做 `stat()` 清理。收據最多可累積到 `_RCPT_SCAN` 級的量,每個子程序都重做一遍。
   - 佐證:``file: `scripts/hooks/claude/_hookshared.py:52` `` 每次呼叫都迭代目錄並 `stat`。
severity: minor
   - blocking: 否(有 30 秒時間硬上限,量不會無限成長,但應補同會談一次一個)

5. 〈做法〉背景子程序:「整個子程序 30 秒」不是硬上限
   - 引句:「單次逾時 8 秒,整個子程序 30 秒(到了就把還沒讀的記成讀不到、照樣寫檔)」
   - 問題:第 29 秒才起的 kubectl 帶 8 秒單次逾時,最晚到第 37 秒、再加 `_kill_group` 的 2 秒才結束。要寫成「單次逾時取 8 秒與剩餘秒數的小者」,否則「最多再跑 30 秒」是錯的。
severity: minor
   - blocking: 否(超出不到 10 秒,不致發散)

6. 〈做法〉背景子程序的失敗無人看見
   - 引句:「叫不起來記一筆存活事件(出錯)、照常結束」
   - 問題:存活事件只涵蓋「叫起來失敗」。子程序本身(不走 `_guard`)發生的錯誤,例如 kubectl 找不到、快取目錄不可信、寫檔失敗、全部目標 `ok:false`,沒有任何紀錄。
   - 收工時,沒有待驗收檔也沒有快照檔就直接 `return 0`,完全不記。快照從來沒產生成功的專案,保底永遠不運作,治理帳上也看不到。
   - 〈名詞〉的存活事件說的是「鉤子吞掉的失敗靠它看得見」,這條不成立。
severity: minor
   - blocking: 否(fail-open、不誤擋,但 RETIRE-IF 的量測口徑會因此低估)

7. 〈做法〉收工:存活事件是單一槽位,一次收工多件事只留最後一筆
   - 引句:「來不及比、或讀失敗的目標記一筆存活事件(逾時)說明幾個沒比,不擋」
   - 問題:`mark()` 是全域覆寫,`_MARKED` 只有一個 kind 和 note。一次收工可能先「比版本逾時」,再「回合編號對不上」,最後「擋下記帳逾時」。guard 結尾只記最後一筆,前面的說明被蓋掉。
   - 回合很短的情形更常見:Stop 比該回合的子程序寫完還早,看到的是上一回合的快照,每次都記一筆「沒比」。這會在治理帳灌出每回合一筆的雜訊。spec 沒說這種「預期內的略過」該用 ok 還是 error,也沒說是否值得記。
   - 佐證:``file: `scripts/hooks/claude/_hookevent.py:160` `` 的 `mark` 覆寫 `_MARKED["kind"]` 與 `["note"]`。
severity: minor
   - blocking: 否

8. 〈做法〉背景子程序:⚠ 叢集認證外掛可能被每回合反覆觸發互動式登入
   - 引句:「用的是使用者本機 kubectl 設定的身分」
   - 問題:kubectl 的 exec 認證外掛(例如 oidc-login、部分雲端登入)在 token 過期時可能開瀏覽器或佔本機固定埠。
   - 子程序標準輸入接空也擋不住這類外掛。每個回合起一個背景子程序,連送 N 次提示就可能開 N 個瀏覽器分頁或搶同一個埠。
   - 〈實務隱患〉對外送出只寫「唯讀查詢」,沒有提這個副作用。我沒有實際重現,判準不確定。
severity: minor
   - blocking: 否

9. 其餘節
   - 檢查範圍是三份:〈為什麼〉與 PRIOR-ART、〈名詞〉與〈範圍〉、〈驗收條款〉與預期值表。已讀,無 finding。
   - 併發:兩個會談同一個 repo 時,快照與待驗收檔都以會談編號分檔,不互踩。收據一張一檔且檔名帶隨機尾碼。待驗收用 `O_APPEND` 單次 `os.write`,每行上限 3500 位元組,在原子寫入範圍內。
   - 去重讀的是待驗收檔尾 2 MB(`_READ_MAX`),遠大於單行上限,同回合補記不會因視窗太小而重複。
   - 7 天懶清理(⑤):快照每個回合都被重寫,mtime 永遠是新的,不會被刪到。刪到暫存檔也要超過 7 天,不可能。只有閒置超過 7 天的會談檔會被刪,而那些本來就是現況行為。收工時 `_read_receipts`、`_read_pending` 打開後被別的程序 `unlink` 也安全,POSIX 下已開的 fd 不受影響。已讀,無 finding。
   - 送出提示延遲(④):不連叢集,只有 Python 啟動、`_repo_root` 往上找、讀一支設定檔和一支清單,外加 `Popen`,通常十幾毫秒。沒有輸出,不會污染模型脈絡。無 finding。
   - 註:鉤子註冊的 15 秒天花板與這個延遲無關,因為鉤子本身立刻結束。
   - 擋下會不會漏:擋下輸出(`_emit`)在記帳之前,記帳逾時不影響擋下。只有在「比版本期間」被外力砍掉(Esc、關終端)時才可能漏擋。這是 finding 2 的同源問題,不另外開條。`_claim` 在 `_emit` 之前佔名額,若在兩者之間被砍會吃掉該批的名額,屬現況既有窗口,這批沒有放大它。

最嚴重 severity:major,blocking 共 3 條(第 1、2、3 條)。
