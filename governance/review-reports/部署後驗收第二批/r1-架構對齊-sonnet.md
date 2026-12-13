severity: minor

整體判斷:設計大致沿用第一批的做法。沒有發現第二套呼叫外部工具、收子程序或判結束碼的寫法,但有一處要標 ⚠,另有兩條 minor。

## 1. 分層與依賴方向:對齊
- 新函式放在 `scripts/lumos` 的 `_dv_` 一帶,由 `cmd_deploy_verify` 呼叫,依賴方向跟第一批一樣。file: `scripts/lumos:48141`
- Prometheus 叢集內的路徑重用 `_DvRun.forward` 開接埠,再用共用讀取函式打 `127.0.0.1`。這跟 `_dv_queue_numbers` 呼叫 `run.forward` 再呼叫 `_dv_mgmt_get` 的順序完全一致。file: `scripts/lumos:47930`、`scripts/lumos:48020`
- 基準與收據仍走 `_dv_cache_dir` 與 `_home_cache_write`,沒有另立存放位置。file: `scripts/lumos:48052`、`scripts/lumos:79695`
- 清單欄位 `service`、`port`、`namespace` 與既有 `management` 區塊同名同義。file: `scripts/lumos:47984`
- 沒有跨層直呼。

## 2. 命名與錯誤處理:大致對齊,有一條 minor
對齊的部分:
- 結束碼沿用 0、1、2、3,合併規則沿用 `_dv_combine`(1 > 2 > 3 > 0)。file: `scripts/lumos:48080`
- 結果沿用「結果清單加一筆 `(code, text)`」的做法。外來字串(az 錯誤第一行、Prometheus 回的字)最後都經 `_kill_esc(text[:600], hidden=True, wide=True)` 才印出。file: `scripts/lumos:48358`
- 函式名用 `_dv_` 前綴,常數用 `_DV_` 前綴,都跟鄰居一致。

不對齊的一條:
- 設計寫 az 逾時是「這一項驗不了、其他項照做」(S9、S6)。第一批的 `_DvRun.kubectl` 逾時是丟 `_DvAbort`,整段中止、後面的檢查不做。file: `scripts/lumos:47898`、`scripts/lumos:48355`
- 計劃沒寫 az 呼叫走哪條路。第一批是先檢查 `self.left() < _DV_MIN_LEFT`,再用 `Popen(start_new_session=True)`、`communicate(timeout=min(_DV_CALL_TIMEOUT, left))`,逾時用 `_dv_reap` 收程序群組。
- 設計只寫了「參數陣列、stdin 接空裝置、環境變數、單次逾時」,沒提程序群組與 `_dv_reap`。az 也會叫起子程序,少了這兩項就是第二套呼叫外部命令的寫法。
- 引句:「呼叫:`az monitor app-insights query --apps <app> --resource-group <resource_group> [--subscription <subscription>] --analytics-query <查詢式> --start-time <基準時刻> --end-time <現在> --only-show-errors --output json`;參數用陣列傳、不經殼層;標準輸入接空裝置」
- 建議:計劃明講 az 與 kubectl 共用同一支「開程序、逾時、收群組」的底層。逾時走 `_DvAbort` 還是個別驗不了,要寫清楚是刻意的差異。

severity: minor
blocking: 否

## 3. 第二種做法:有一處 ⚠,不判 major
⚠ 整段逾時改用「背景執行緒加主執行緒等待、逾時就放棄那條執行緒」。
- 專案裡的整段逾時目前有兩種做法:
  - `_dv_mgmt_get` 在讀取迴圈裡檢查 `time.monotonic() > end`。file: `scripts/lumos:47999`
  - 外部程序用 `threading.Timer` 到時間就呼叫 `_kill_proc_group`,收掉程序後讀取才結束。file: `scripts/lumos:61408`
- 設計的做法是這兩種之外的第三種:請求放在放棄式的背景執行緒,逾時不收連線。
- 專案裡有 `daemon=True` 的工作執行緒,但那是平行工作池,不是整段逾時。file: `scripts/lumos:84657`
- 判成 ⚠ 的理由:HTTP 沒有程序群組可殺,迴圈檢查管不到連標頭都慢慢送的情況。第一批自己也寫了要改的話得「換掉發請求的寫法」。計劃第 256 行的已知限制與第 70 行的 REVISIT 都預告了這個方向。
- 若要貼近鄰居的 Timer 慣例,可以用 Timer 到時間關掉 socket 或連線物件,而不是放棄執行緒。這是取捨,我不判它是第二套做法。
- 其他三項(HTTP 呼叫、收程序、發請求)對齊第一批:
  - 讀取函式沿用「不走代理、不跟轉址、本文有上限」三條,第一批那支改成呼叫它,沒有兩套並存。file: `scripts/lumos:47984`
  - 發請求仍用標準函式庫 `urllib`。
  - 叢集內 Prometheus 用既有的接埠功能。

## 4. 落點:大致合理,一條 minor
- `Systems/部署後驗收` 現在 121 行、約 32 KB,已經很大,而且處理兩種東西:驗收指令,和記錄部署的鉤子與收工擋。
- 這批新增的觀測判讀(az、Prometheus、共用讀取)全是驗收指令那一側。第一批同類的內容也放在這篇(「讀管理介面」在第 87 行,對應的 WHY 在第 50 行)。所以不另開新節點,跟既有慣例一致。
- 不對齊的是這篇的 `responsibility:` 現在寫「唯讀查叢集與佇列」,沒有觀測系統,也沒有「對外查 Azure 與 Prometheus、權杖只送到 `.prometheus.monitor.azure.com`」。lands_in 只列一篇,但實作時這行負責範圍必須改。
- 第 50 行那條 WHY(管理介面整段上限)與第 87 行的敘述要改成指向共用函式。
- 第一批計劃 `Projects/部署後驗收_計劃` 的 REVISIT(第 70 行)與已知限制(第 256 行)要同次關掉。這些不是 lands_in 要加列的節點,但計劃沒有寫成待辦。
- 逾時預算的筆記 `Systems/hook逾時預算` 管的是鉤子(15 秒),這批不改鉤子,不需要加列。
- 兩份調研筆記(實驗專案、Azure DevOps 踩坑)是新開的 `Projects/*_調研`,依既有做法不用列進 lands_in。

severity: minor
blocking: 否

不對齊共 2 條,其中 major 0 條(另有 1 條 ⚠:整段逾時用放棄式執行緒,是鄰居沒有的第三種寫法,不硬判)。
