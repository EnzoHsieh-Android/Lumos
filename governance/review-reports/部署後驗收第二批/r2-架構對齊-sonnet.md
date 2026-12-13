severity: minor

整份設計的大結構跟第一批一致:同樣的四種結束碼、同一份清單檔、同一套 `_DvRun` 與 `_dv_` 做法、同樣的名稱驗法。沒有引入第二套做法,也沒有跨層直呼,不對齊的三條都是 minor。

## 1. 分層與依賴方向:對齊,但有一處說法跟現況對不上
- 設計沒有點名新函式放哪裡,我照字面推測是同一帶的 `_dv_*` 模組層函式,加上 `cmd_deploy_verify` 裡的內層步驟。
- 對照既有寫法:模組層有 `_dv_*` 函式,`cmd_deploy_verify` 裡有 `step_rollout`、`step_queues` 等內層步驟,最後用 `add(code, text)` 收進同一個結果清單,再由 `_dv_combine` 合併。file: `scripts/lumos:48202-48203`、`scripts/lumos:48205`、`scripts/lumos:48292`、`scripts/lumos:48357`。
- 設計寫的「每個觀測項的結果進同一個結果清單,合併規則不變」跟這個做法一致。
- 叢集內 Prometheus 沿用 `run.forward`(file: `scripts/lumos:47930`),也一致。
- 對不上的一處:設計說「跟第一批呼叫 kubectl 用同一支開程序的底層」。
  - 引句:「跟第一批呼叫 kubectl 用同一支開程序的底層:參數用陣列傳、不經殼層,自成一個程序群組」
  - 現況裡沒有這樣一支獨立的底層。`Popen` 直接寫在 `_DvRun.kubectl` 裡,綁著 `base()` 的 kubeconfig、context、namespace 前綴,還有 `_DvAbort`。file: `scripts/lumos:47906-47917`。
  - 真正能共用的只有 `_dv_reap` 與 `_kill_proc_group`。file: `scripts/lumos:47975`、`scripts/lumos:30064`。
  - 設計沒說要抽出一支還是另寫一份。照字面實作很可能變成第二份 `Popen` 區塊。
severity: minor
  - blocking: 否
- ⚠ 新增的 Azure 命令列呼叫要掛在 `_DvRun` 上(例如 `_DvRun.az`),還是獨立函式?設計沒寫,我不硬判。

## 2. 命名與錯誤處理:大致對齊,一處範圍不一致
- 清單欄位全是蛇形命名,跟 `observe_seconds`、`user_key` 同一種。file: `scripts/lumos:47717`、`scripts/lumos:47782`。
- 驗法跟 `_dv_validate_checklist` 一致:
  - 整數排除布林,寫法同 `isinstance(v, bool) or not isinstance(v, int)`。file: `scripts/lumos:47717`、`scripts/lumos:47785`。
  - 整串比對用 `\Z`,對應既有的結尾換行教訓。file: `scripts/lumos:47684`。
  - 不支援的 `kind` 印「不支援」。file: `scripts/lumos:47772`。
  - Kubernetes 名稱直接沿用 `_DV_K8S_NAME`。
  - 出錯路徑與鍵名走 `_kill_esc`。file: `scripts/lumos:47723`。
- 結束碼 0/1/2/3 與取 1>2>3>0 同 `_dv_combine`。file: `scripts/lumos:48080`。
- 印外來字串:設計把結果放進同一個結果清單,最後仍經過截 600 字加 `_kill_esc` 的輸出段。file: `scripts/lumos:48358-48360`。
- 有寫明理由的差異,都算對齊,不另計:
  - `ResourceNotFound` 算 2,而叢集上的 scaledobject 找不到算 1。file: `scripts/lumos:48249-48250`。這是使用者 2026-12-12 的裁定(要人裁第 3 項)。
  - Azure 呼叫逾時或時間不夠只讓單項驗不了,而 kubectl 是整段中止。file: `scripts/lumos:47902`、`scripts/lumos:48355`。設計明講了原因。
- 不對齊:「判一個觀測項時沒預料到的例外記驗不了」只加在觀測項上。
  - 引句:「判一個觀測項的過程中出現沒預料到的例外(程式錯)時,這一項記「驗不了:內部錯誤」加例外類別名」
  - 同一支指令裡既有的步驟(`step_rollout`、`step_scaler`、`step_queues`)只接 `_DvAbort`。其他例外會直接崩出去,結束碼變成 1。file: `scripts/lumos:48355`。
  - 設計給的理由「不讓整支指令帶著跟沒在工作一樣的結束碼 1 崩掉」同樣適用於舊步驟。同一支指令因此有兩套政策。
  - 「內部錯誤加類別名」的格式本身有先例,對齊 `cmd_secret_scan` 最外層。file: `scripts/lumos:61912-61918`。
  - 設計沒寫接的是 `Exception` 還是 `BaseException`。`on_term` 會丟 `KeyboardInterrupt` 與 `SystemExit(143)`。file: `scripts/lumos:48195-48198`。接成 `BaseException` 會吞掉中斷。
severity: minor
  - blocking: 否

## 3. 第二種做法:沒有新增第二套,只有一個理由說得不完整
- 開外部命令列程序:設計明講沿用 kubectl 那套,即陣列參數、自成程序群組、逾時整組收掉、`stdin` 接空裝置。這是同一種做法,疑點見第 1 問的第一條。
- 驗 Kubernetes 名稱:沿用 `_DV_K8S_NAME`,對齊。
- 收子程序:沿用 `_dv_reap` 的邏輯,對齊。
- 找不到 `az`:設計沒指定用 `shutil.which` 還是捕捉 `OSError`。kubectl 既有寫法是捕捉 `OSError`。file: `scripts/lumos:47908`。設計寫的「找不到 az 執行檔」不衝突。
- 發 HTTP 請求與整段逾時:
  - 對方的整段時間上限用背景執行緒加等待,是這個專案裡沒有的做法。專案裡只有 `_dv_mgmt_get` 的逐塊檢查時間。file: `scripts/lumos:47997-48009`。
  - 引句:「標準函式庫的高階請求介面也拿不到底下的連線物件,沒辦法像收子程序那樣「到時間就關掉它」,所以用放棄執行緒的做法」
  - 設計把 `_dv_mgmt_get` 一起改成呼叫新函式,所以收尾時不會有兩套。這點對齊。
  - daemon 執行緒也有先例,不用 `ThreadPoolExecutor`,避免程式結束時等它。file: `scripts/lumos:84558`、`scripts/lumos:84657`。
  - 理由只講了高階介面(`urllib.request`)。第一批計劃的已知限制寫的方向卻是「標準函式庫沒有管整段標頭時間的參數,要改得換掉發請求的寫法」。file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:256`。
  - 低階的 `http.client` 連線可以自己設逾時並關連線。`_dv_mgmt_get` 已經匯入 `http.client`。file: `scripts/lumos:47987`。設計沒說為什麼不選低階連線,而這是第一批留下的指引。
  - 設計也沒提既有的 `_http_get_text` 與 `_http_get_json`(file: `scripts/lumos:50988`、`scripts/lumos:51017`),沒說它們不能重用的原因(沒有本文上限、不擋轉址、不能控制代理與標頭)。
  - 收尾後專案裡會有兩種「GET 一個網址」的做法。
severity: minor
  - blocking: 否
  - ⚠ 這條我標 minor,不標 major。理由是設計確實有寫理由,而且把舊的那支併進來,沒有留下兩套給 `deploy-verify` 用。如果審查員認為「放棄執行緒」本身就是第二種做法,可以升級。

## 4. 落點:夠,不必另開
- 守檔筆記 `Systems/部署後驗收` 的 `about_code` 已列 `scripts/lumos` 與 `scripts/hooks/claude/deploy-verify-hook.py`。計劃動到的兩支程式(含鉤子那一句字)都在這個家裡。file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:8-10`。
- 範圍第 9 項列的同步項目齊全。我搜到提到 `deploy-verify` 的非計劃文件只有守檔筆記與 `skills/lumos-project-notes/commands/04-自檢與健康.md`。說明文字在 `scripts/lumos:97472` 與 `scripts/lumos:98639`,也在 `scripts/lumos` 內。
- 第一批計劃裡要改的兩處也列到了:`REVISIT` 在第 70 行,已知限制在第 256 行。
- 範圍 7 與 8 寫的是實驗調研筆記,屬於 `Projects/*_調研`,不算 `lands_in` 的現況落點,不需要加列。
- 守檔筆記已經很長(摘要有數十行)。要不要把「觀測來源」拆成獨立的 Systems 筆記是取捨,規則上沒有要求。

不對齊共 3 條,其中 major 0 條
