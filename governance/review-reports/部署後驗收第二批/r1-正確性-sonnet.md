severity: major

審查範圍:逐節讀完 r1-snapshot.md。程式碼與工具查證了 `scripts/lumos` 的 `_dv_*` 常數與 `cmd_deploy_verify`、`az monitor app-insights query --help`,以及已安裝的 application-insights 擴充套件原始碼。另外核對了第一批計劃的各節名稱與 REVISIT。我沒有對真實的 Application Insights 或 Prometheus 資源下過查詢,只用文件、說明文字與程式推演,依賴實際遙測行為的地方都標 ⚠。

1. 「觀察期已涵蓋抓取週期」不成立,Prometheus 在典型設定下會被判成「沒過」。
   - spec:〈不做〉最後一條、〈Prometheus 怎麼查、怎麼判〉的「0 筆的 vector → 沒過」。
   - 引句:「它的抓取週期通常 15 到 60 秒,觀察期(最少 15 秒、預設 60 秒)已經涵蓋」
   - 引句:「0 筆的 `vector` → 沒過,印」
   - 壞在哪:`$window` 等於觀察窗,下限只有 15 秒,預設 60 秒。Prometheus 的 `increase()` 和 `rate()` 要窗內至少兩個樣本才有輸出,實務上窗長要大於兩倍抓取間隔。抓取間隔 60 秒(Prometheus 全域預設)配預設窗 60 到 75 秒,常常只有一個樣本,回空 vector。
   - 重現輸入:範例查詢 `sum(increase(orders_processed_total[$window]))`,`observe_seconds=15`,抓取間隔 30 秒。`sum()` 包空 vector 還是空,走「0 筆 → 沒過」,結束碼 1、寫 fail 收據。
   - 另一個輸入:計數器序列在窗內才第一次出現(例如 prometheus-net 在第一次計數時才建序列)。第一次增量被吃掉,可能剛好回空。
   - 後果:這是擋錯人。非正式環境還會印「可以退版」,agent 可能把好的部署退掉。
   - 同一份 spec 對 Application Insights 的 0 筆是「還不能判」加寬限,對 Prometheus 的 0 筆卻是直接判沒過,兩邊不對稱。
   - 預期值表 S7、S8 只用假伺服器回固定值,抓不到這個問題。
   - 佐證:file: `scripts/lumos:47717` 的 `observe_seconds` 下限是 15。
severity: major
   - blocking: 是,照字面實作會對常見設定做出誤判守衛。

2. 請求筆數可能被 Kubernetes 健康探測灌滿,判成「在工作」(⚠ 依賴 .NET 遙測預設行為,未實測)。
   - spec:〈Application Insights 怎麼查、怎麼判〉的查詢式與判法 4 到 7。
   - 引句:requests | where cloud_RoleName == "<role>" | summarize total=sum(itemCount), failed=sumif(itemCount, success == false)
   - 壞在哪:查詢式只依角色名彙總所有 `requests`,沒有排除探測路徑。kubelet 的就緒與存活探測每 10 秒左右打 `/health` 一類端點。ASP.NET Core 的自動收集預設會把這些記成 request,除非專案自己過濾。
   - 重現輸入:部署成功但背景處理壞掉、沒有真實流量的 HTTP 服務。預設 `min_requests=1`,60 秒內有約 6 筆探測請求,全部 success,total≥1、失敗比例 0,走判法 7,結束碼 0、寫通過收據。
   - 後果:這是放錯人。它正是此功能要抓的「部署成功但沒在工作」。失敗比例也被探測稀釋。
   - spec 沒有提供排除探測的欄位(例如額外的 `where url !has "/health"`),也沒在〈誤判風險〉提到。
severity: major
   - blocking: 是,預設行為會讓守衛對最常見的失敗情境放行。

3. `--start-time` 與 `--end-time` 沒規定時區格式,照預期值表字面實作會讓窗口偏移。
   - spec:〈Application Insights 怎麼查、怎麼判〉呼叫段、S3 預期值表。
   - 引句:`--start-time <基準時刻> --end-time <現在>`
   - S3 預期值表寫「`--start-time` 是 14:00:00」「`--end-time` 是 14:01:05」,沒有時區。
   - 佐證:file: `~/.azure/cliextensions/application-insights/azext_applicationinsights/util.py:36-46` 的 `get_timespan` 把兩個字串原樣組成 `f'{start_time}/{end_time}'` 當 timespan。不帶偏移的時間會被 API 當成 UTC。
   - 重現輸入:使用者在 UTC+8,實作用本機 naive 的 `time.localtime` 字串。start 比真實 UTC 晚 8 小時,晚於 end 或落在未來,窗內永遠 0 筆。接著 24 小時查詢可能有資料,於是判「沒過」。
   - 這個設計沒指定 UTC,也沒指定 24 小時那次查詢的做法:`--offset 24h` 還是 `--start-time` 減 24 小時。
   - 佐證:file: `scripts/lumos:48170` 的 `now` 是 `time.time()` 的 epoch,轉字串格式是實作者自己的決定。
severity: major
   - blocking: 是,spec 沒寫、說明文字又要求帶時區,實作者很可能做錯。

4. 「8 項上限」是每個工作負載,而效能與總時限的算式把它當整個目標,多服務 namespace 會永遠「驗不了」。
   - spec:〈清單格式〉第一句、〈實務隱患〉效能。
   - 引句:`8 項上限下最壞約 80 秒,受一段總時限 90 秒管`
   - 壞在哪:`observe` 上限是每個 workload 8 項,不是每個目標。一個 namespace 可列很多 workload。
   - 佐證:file: `scripts/lumos:47665` 的 `_DV_TOTAL = 90.0`,這 90 秒也要分給 `kubectl get`、擴展規則、port-forward 等步驟;file: `scripts/lumos:47666` 的 `_DV_CALL_TIMEOUT = 20.0`。
   - 重現輸入:20 個服務各一個 app-insights 項,每次 az 約 3 到 5 秒,循序呼叫,再扣掉 kubectl 時間就超過 90 秒。`finish` 沒有跨次續做或快取,每次重跑都從頭開始,所以每次結果都是「驗不了」,agent 無法靠重跑通過。
   - 每個項目各查一次,同一個資源上的多個角色名也不合併。可以用同一資源一次查多個角色名來緩解,但 spec 沒要求。
   - spec 沒定義預算耗盡時,已經是通過的前面幾項怎麼處理。S9 D 又要求「某一項驗不了其他項照做」。第一批超時是 `_DvAbort`,會中止後面全部,見 file: `scripts/lumos:48355` 的 `except _DvAbort`。兩邊的語意衝突沒釐清。
severity: major
   - blocking: 是,spec 自己的容量算式在合理規模下失效,照做會做出無法收斂的驗收。

5. 失敗比例沒有等寬限就判,在資料還沒進完時可能判錯。
   - spec:判法第 6 步。
   - 引句:`failed 除以 total 大於 `max_failure_ratio` → 沒過,印失敗筆數、總筆數與門檻`
   - 壞在哪:判法第 5 步在寬限內筆數不足會回「還不能判」,但第 6 步沒有寬限條件。預設 `min_requests=1`,所以第 5 步幾乎不會觸發。
   - 重現輸入:剛啟動的暖機階段打到 1 筆 503,其餘 40 筆還沒進來。az 回 [1, 1],比例 1.0 大於 0.5,在 65 秒就寫 fail 收據。小樣本也會被單筆失敗帶偏。
severity: minor
   - blocking: 否,可以由實作者用提高 `min_requests` 或補規則緩解。⚠ 實際資料進入的順序沒有實測。

6. 判法第 4 步與預期值表 S5、S4 的邊界相等沒有定義。
   - spec:判法第 4、5 步用「還不到」「已經超過」,S5 條款用「還不到觀察秒數加延遲寬限」。
   - 引句:`而離基準時刻還不到觀察秒數加延遲寬限`
   - 預期值表只測 241 秒(超過)與 65 秒(未到)。恰好 240 秒時兩種寫法(`<` 或 `<=`)都符合,但會得到不同結束碼(3 或 1)。
   - 預期值表 S5 的算式是對的:60+180−65=175。S4 B 的 20/40 不算超過,也是對的。
severity: minor
   - blocking: 否,差一個等號,實作者容易補齊且不致做出壞系統。

7. 「清單沒有觀測項時行為同第一批」(S11)與〈結果怎麼合〉改動提醒文字互相矛盾。
   - spec:〈結果怎麼合、收據記什麼〉最後一點與 S11。
   - 引句:`當清單沒有任何觀測項,驗收的行為應跟第一批相同`
   - spec 另寫要把「只驗就緒」的提醒文字改掉。
   - 佐證:file: `scripts/lumos:48371-48372` 現有文字是「補 .lumos/deploy-checks.json 才會驗佇列有沒有人接」。我在 `scripts/test_lumos.py` 與 `docs` 搜尋沒有找到斷言這句的既有測試,所以不會立即紅,但規格上自相矛盾。
severity: minor
   - blocking: 否,文字層級衝突,實作者改文字時可自行處理。

8. 欄位表有但條款 S1 與預期值表沒涵蓋的驗證項。
   - spec:〈清單格式〉欄位表、S1。
   - 引句:`` `service` 與 `endpoint` 兩個都寫或都沒寫算格式錯。 ``
   - S1 條款與 ⑪ 到 ⑮ 沒列 `port` 範圍、`port` 缺漏、`service` 名稱是否合 Kubernetes 命名、`subscription` 字元、`namespace` 合法性。
   - 佐證:file: `scripts/lumos:47705-47711` 與 `scripts/lumos:47780-47787`。第一批對 service 與 namespace 用 `need_name` 驗,實作者若不照做,`service` 會直接拼進 kubectl 的 `service/<名>`。
   - 「`service` 有、`port` 沒有」算不算格式錯,spec 沒說。
severity: minor
   - blocking: 否,補條款即可。

9. Prometheus 結果型別只定義了 `scalar` 與 `vector`。
   - spec:〈Prometheus 怎麼查、怎麼判〉。
   - 引句:`結果要是單一數字:`scalar`,或恰好一筆的 `vector``
   - 即時查詢還可能回 `matrix`、`string`,例如查詢式寫了範圍向量 `x[5m]`。這些不在「多筆」或「0 筆」範圍內,沒寫歸哪個結束碼。
severity: minor
   - blocking: 否,歸 2 是顯然做法,補一句即可。

10. 「權杖只會送到 `.prometheus.monitor.azure.com`」的安全宣稱略強。
    - spec:〈實務隱患〉對外送出。
    - 引句:`權杖只會送到結尾是 `.prometheus.monitor.azure.com` 的 https 主機`
    - 任何人在自己的 Azure 訂閱建立的 Azure Monitor 工作區都符合這個網域尾碼,所以清單被改成別人的工作區時,這個權杖也會送過去。
    - 依 Lumos 單人威脅模型這不構成需要處理的問題,但「不送到別處」不是字面上的保證。
    - 主機名稱大小寫是否正規化(`X.PROMETHEUS.MONITOR.AZURE.COM`)、有沒有檢查連接埠,spec 沒寫。
severity: minor
    - blocking: 否,措辭精度問題。

已讀、無 finding 的部分:
- 範圍、不做、要人裁、依據來源、回退。
- 兩段流程:基準只記佇列數字(沒佇列則為空),`finish` 的前置檢查順序與第一批一致。
- 預期值表 S2、S3、S6(各列與條款對得上)、S7、S8、S9(結束碼 1>2>3>0 的算式都對)、S10。
- 跨引用:〈要人裁〉第 4 項、〈為什麼〉、第一批〈驗收指令怎麼判〉〈實務隱患〉〈要人裁〉與其 REVISIT 都存在。

實務隱患逐類:
- 併發:同一個目標兩個會談同時跑 `finish`,各自獨立查詢、各寫收據,不互相覆蓋。無新增隱患。
- 資源釋放:背景執行緒標成隨程序結束,`finish` 結束時 port-forward 由 `run.close()` 收掉,與第一批 file: `scripts/lumos:48378-48379` 一致。無新增隱患。
- 效能:見第 4 條。
- 回滾:只靠還原提交,收據多的欄位舊版略過,無問題。
- 對外送出:查詢內容僅限 spec 列的範圍(查詢式、時間窗、權杖)。第 3 條的時間格式會影響送出的時間窗。第 10 條是措辭精度。
- 守衛面,判錯時擋或放:第 1、5 條會擋錯人,第 2 條會放錯人,第 4 條會因「驗不了」永遠擋住收工。

總結:最嚴重 severity 是 major,blocking 共 4 條(第 1、2、3、4 條)。
