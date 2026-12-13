---
type: project
status: doing
created: 2026-12-12
updated: 2026-12-12
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/部署後驗收
---
# 部署後驗收第二批_計劃

白話:第一批([[Projects/部署後驗收_計劃]])讓 agent 部署完要拿到一張「真的在工作」的收據才能收工,但「在工作」的證據只會看 RabbitMQ 佇列。公司路線是 .NET 部署到 AKS,多數服務的「在工作」證據不在佇列管理介面,而在觀測系統:有沒有請求進來、有沒有被處理、失敗比例有沒有變高。這一批把觀測系統接進驗收:預設讀 Application Insights(Azure 的應用程式監控服務),Prometheus(開源的指標收集系統)有宣告就一起判;做完用實驗專案在 AKS 上從頭走一遍,並把走 Azure DevOps(微軟的建置與部署流水線服務)部署時踩到的坑整理成一篇。

## 為什麼

- 使用者 2026-12-11 裁:觀測來源預設 Application Insights;Prometheus 與它一起收集判讀;做完用實驗專案走一遍模擬流程;順便整理 Azure DevOps 的坑(公司有自己的流程,但流程不會差太多,先走過一遍)。
- 第一批留下三個回頭條件指到這一批:對外請求的整段時間上限做成共用的一支、清單沒列的 Deployment 要不要另一張收據、收工時要不要比叢集上的版本前後差當保底。

PRIOR-ART:①Argo Rollouts 的分析範本同時支援多個指標來源(Prometheus、Datadog、New Relic 等),每個指標各自判成功、失敗、無法判斷,任一失敗整體失敗、無法判斷不當成功——多來源「一起判讀」借這個合法;②Flagger 的金絲雀分析固定看請求成功率與延遲兩個指標,門檻由使用者宣告——借「成功率加處理量」當預設檢查項,不引進 Flagger 本身(消費專案不一定用,Lumos 零依賴);③Azure 命令列工具有現成的 Application Insights 查詢子指令,代管 Prometheus 沒有、要自己拿權杖打查詢網址——兩個來源都只呼叫消費專案本來就有的 `az` 與 `kubectl`,不加依賴;④Azure Pipelines 的 Kubernetes 部署任務自己會等物件穩定才判成功,等的是就緒、不是「在工作」——所以流水線綠不能取代驗收,驗收照舊是部署後另一步。

RETIRE-IF:看治理帳連續 8 週沒有任何一張收據用到觀測來源檢查項,或觀測來源檢查的「驗不了」(查不到、沒權限、資料還沒進來)多過「判得出」——就把觀測來源這段撤掉,退回第一批只看佇列與就緒。

## 名詞

- 觀測項:驗收清單裡某個工作負載底下 `observe` 陣列的一項,宣告「去哪個觀測系統、看什麼、門檻多少」。
- 角色名:Application Insights 每筆遙測帶的服務名稱欄位(cloud_RoleName);同一個監控資源收好幾個服務時靠它分。
- 加權筆數:Application Insights 開了取樣(只留一部分紀錄)時,每筆紀錄帶一個「我代表幾筆」的欄位 itemCount;把它加總才是真實筆數。
- 觀察窗:`start` 記下基準的時刻到 `finish` 執行當下。
- 延遲寬限:觀測資料從服務送出到查得到有延遲;觀察期滿之後再多等的秒數,這段時間內查到 0 筆不判沒過。
- 代管 Prometheus:Azure 代管的 Prometheus 服務,查詢要帶 Azure 身分的權杖;叢集內 Prometheus 指自己裝在叢集裡、用 Service 連的。
- 結束碼沿用第一批:0 通過、1 沒在工作、2 驗不了、3 還不能判;各項結果取 1 > 2 > 3 > 0 的第一個。

## 範圍

1. **清單新增觀測項**:驗收清單每個工作負載可以寫 `observe` 陣列,每項 `kind` 是 `app-insights` 或 `prometheus`;格式錯照第一批的清單格式錯處理(結束碼 2、印欄位、不寫收據)。落在 [[Systems/部署後驗收]]。
2. **兩段流程涵蓋觀測項**:工作負載有觀測項(不論有沒有佇列)時,`start` 記基準、`finish` 過了觀察秒數才判;沒有佇列也沒有觀測項的目標照舊 `start` 一次判完。
3. **Application Insights 判讀**:`finish` 用 Azure 命令列查觀察窗內這個角色名的請求加權筆數與失敗加權筆數,照門檻判;資料還沒進來回「還不能判」;查不到、沒登入、沒裝、逾時算「驗不了」。
4. **Prometheus 判讀**:清單有宣告才查;叢集內的接埠到本機再查,代管的拿 Azure 權杖打查詢網址;查詢式回的單一數字不小於門檻才算過。
5. **多來源一起判**:同一個目標的佇列、Application Insights、Prometheus 各判各的,合併規則沿用第一批;收據的檢查清單記做了哪幾項。
6. **對外讀取的整段時間上限**:新增一支共用的讀取函式,從連線到讀完本文整段不超過上限;Prometheus 查詢與第一批讀佇列管理介面都走它(收掉第一批那條 REVISIT)。
7. **實驗專案走一遍**:在 AKS 上部署一個 .NET 服務加一個背景工作,接 Application Insights 與 Prometheus,重演「部署成功但沒在工作」,看驗收抓不抓得到;結果寫成調研筆記。[noclause:實驗與紀錄,不是程式行為]
8. **Azure DevOps 踩坑整理**:用實驗專案建一條流水線部署到 AKS,把踩到的坑寫成一篇調研筆記。[noclause:實驗與紀錄,不是程式行為]

## 不做

- 不自動幫專案加監控程式碼。沒有 HTTP 入口的背景工作用內建的自動收集不會產生請求紀錄,要專案自己加;驗收只在查不到資料時印這個提示。
- 不接 Datadog、New Relic、Loki、Sentry 等其他來源;`kind` 寫別的值算格式錯。
- 不判業務正確性、不看延遲、不跟部署前的失敗比例比(使用者 2026-12-12 裁,見〈要人裁〉第 4 項)。
- 不在流水線裡自動跑驗收;要不要接進公司流程到職後再說。
- 不建 Azure DevOps 組織、不產生個人存取權杖:要使用者本人做。
- 不改收工那支鉤子。〈要人裁〉第 1、2 項(收工時比叢集版本當保底、清單沒列的服務要另一張收據)改的是鉤子,另開一份計劃做,這份完成後接著開。
- 代管 Prometheus 只認網域結尾是 `.prometheus.monitor.azure.com` 的 https 網址;其他網址算格式錯(權杖不送到別的地方)。主權雲(中國、美國政府)的網域不支援。
- Prometheus 查不到資料不給延遲寬限:它的抓取週期通常 15 到 60 秒,觀察期(最少 15 秒、預設 60 秒)已經涵蓋;誤判時重跑 `finish` 即可。

## 做法

### 清單格式

工作負載多一個選填欄位 `observe`(陣列,最多 8 項),頂層多一個選填欄位 `ingest_grace_seconds`:

```json
{ "observe_seconds": 60, "ingest_grace_seconds": 180,
  "contexts": { "aks-dev": { "namespaces": { "dev": { "production": false,
    "workloads": [ { "deployment": "order-api",
      "observe": [
        { "kind": "app-insights", "app": "orders-ai", "resource_group": "orders-rg",
          "role": "order-api", "min_requests": 1, "max_failure_ratio": 0.5 },
        { "kind": "prometheus", "service": "prometheus-server", "port": 9090, "namespace": "monitoring",
          "query": "sum(increase(orders_processed_total[$window]))", "min_value": 1 }
      ] } ] } } } } }
```

| 欄位 | 必填 | 說明 |
|---|---|---|
| `ingest_grace_seconds` | 否(預設 180) | 延遲寬限,整數 0 到 900;不是整數(含布林、字串、小數)或超出範圍算格式錯 |
| `observe[].kind` | 是 | `app-insights` 或 `prometheus`;其他值算格式錯並印「不支援」 |
| app-insights 的 `app`、`resource_group` | 是 | 監控資源名與資源群組;只能用英數、底線、連字號、點、括號,1 到 260 字,不能用連字號開頭 |
| app-insights 的 `subscription` | 否 | 訂閱名稱或識別碼,字元限制同上再加空白;沒寫用命令列目前的訂閱 |
| app-insights 的 `role` | 是 | 角色名;只能用英數、底線、連字號、點、冒號、斜線、空白,1 到 200 字(會放進查詢式的字串裡,所以不收引號與反斜線) |
| app-insights 的 `min_requests` | 否(預設 1) | 觀察窗內至少幾筆請求,整數 1 到 1000000 |
| app-insights 的 `max_failure_ratio` | 否(預設 0.5) | 失敗比例上限,0 到 1 的數字(整數 0、1 也收;布林與字串不收);失敗比例**大於**它才算沒過 |
| prometheus 的 `service`、`port`、`namespace` | `service` 與 `endpoint` 二擇一 | 叢集內 Prometheus 的 Service 名、埠(1 到 65535 的整數)、namespace(沒寫用驗收目標的) |
| prometheus 的 `endpoint` | 同上 | 代管 Prometheus 的查詢網址;要是 `https://` 開頭、主機名結尾是 `.prometheus.monitor.azure.com`、不帶帳密、不帶查詢字串與片段 |
| prometheus 的 `query` | 是 | 查詢式,1 到 2000 字;裡面的字面 `$window` 會換成觀察窗秒數(例如 `75s`) |
| prometheus 的 `min_value` | 否(預設 1) | 查詢結果不小於它才算過;有限的數字,布林與字串不收 |

`service` 與 `endpoint` 兩個都寫或都沒寫算格式錯。

### 兩段流程

- 目標底下任何一個工作負載有佇列或觀測項,就是「要兩段」的目標:`start` 在部署完成、擴展規則就緒都通過時記基準(時刻、各 Deployment 的版本註記、佇列數字、綁定的待驗收編號),回結束碼 3;`finish` 在基準之後至少觀察秒數才判,基準不存在、時間未到、過期、版本註記變了的處理都沿用第一批。
- 只有觀測項、沒有佇列時基準的佇列數字是空的,其他不變。

### Application Insights 怎麼查、怎麼判

- 呼叫:`az monitor app-insights query --apps <app> --resource-group <resource_group> [--subscription <subscription>] --analytics-query <查詢式> --start-time <基準時刻> --end-time <現在> --only-show-errors --output json`;參數用陣列傳、不經殼層;標準輸入接空裝置;環境變數設成不自動安裝擴充套件(少裝時直接報錯,不停下來問);單次逾時沿用第一批的單一呼叫上限,也受一段總時限管。
- 查詢式:`requests | where cloud_RoleName == "<role>" | summarize total=sum(itemCount), failed=sumif(itemCount, success == false)`。時間範圍由 `--start-time`、`--end-time` 給(2026-12-12 實測這兩個參數有效、0 筆時回一列 `[0, 0]`、結束碼 0)。
- 判法(依序):
  1. 找不到 `az` 執行檔 → 驗不了,印「沒有 Azure 命令列工具」。
  2. `az` 結束碼不是 0:錯誤輸出含「az login」或「AADSTS」→ 驗不了,印「沒登入 Azure,人來跑 az login」;含「ResourceNotFound」或「ResourceGroupNotFound」→ 驗不了,印「找不到 Application Insights 資源,檢查清單的 app 與 resource_group;專案還沒接 Application Insights 的話先接,或把這個觀測項從清單拿掉」;含「extension」→ 驗不了,印安裝擴充套件的指令;含「AuthorizationFailed」或「Forbidden」→ 驗不了,印「這個身分沒有讀取權限」;其他 → 驗不了,附錯誤輸出第一行。
  3. 輸出不是預期形狀(不是 JSON、沒有一列兩欄、欄位不是非負整數)→ 驗不了。
  4. total 是 0:離基準時刻還不到「觀察秒數加延遲寬限」→ 還不能判,印還要等幾秒;已經超過 → 再查一次「這個角色名過去 24 小時有沒有任何請求」,一筆都沒有 → 驗不了,印「這個角色名一天內沒有任何請求紀錄:多半還沒接、角色名寫錯,或是沒有 HTTP 入口的背景工作(內建收集不會產生請求,要程式自己加)」;有 → 沒過,印「觀察期間沒有請求」加上第一批同一套提示(正式環境等真實流量或問人,非正式環境自己打一筆請求再跑 `finish`)。
  5. total 大於 0 但小於 `min_requests`:還在寬限內 → 還不能判;超過 → 沒過,印實際筆數與門檻。
  6. failed 除以 total 大於 `max_failure_ratio` → 沒過,印失敗筆數、總筆數與門檻。
  7. 其餘 → 這一項通過。

### Prometheus 怎麼查、怎麼判

- 查詢式先把 `$window` 換成「現在減基準時刻」的整數秒數加 `s`,打 `/api/v1/query`(即時查詢),參數 `query`。
- 叢集內:用第一批既有的接埠功能把 Service 接到本機隨機埠,打 `http://127.0.0.1:<埠>/api/v1/query`。
- 代管:先跑 `az account get-access-token --resource https://prometheus.monitor.azure.com --query accessToken --output tsv` 拿權杖(失敗照 Application Insights 判法第 1、2 步分類),再打 `<endpoint>/api/v1/query`,標頭帶權杖;不跟轉址。
- 兩種都走共用讀取函式;連不上、逾時、HTTP 狀態不是 200、回的不是 JSON 或 `status` 不是 `success` → 驗不了。
- 結果要是單一數字:`scalar`,或恰好一筆的 `vector`;多筆 → 驗不了,印「查詢式要回單一數字,用 sum() 包起來」;0 筆的 `vector` → 沒過,印「查詢沒有回任何資料(指標不存在或觀察期間沒有樣本)」;數字不是有限值 → 驗不了。
- 數字小於 `min_value` → 沒過,印數字與門檻;否則通過。

### 共用讀取函式

- 簽名大意:給網址、標頭、整段秒數上限、本文位元組上限,回(分類、HTTP 狀態、本文或說明)。
- 整段上限的做法:請求放在一條背景執行緒裡跑,主執行緒最多等整段秒數,等不到就回逾時、不再理那條執行緒(標成隨程序結束);標準函式庫的逾時參數只管單次收發,對方連標頭都慢慢送時管不到,所以不能只靠它(第一批代碼審第三輪實測可拖到一百多秒)。
- 不走代理、不跟轉址、本文超過上限算失敗——沿用第一批讀管理介面的三條;第一批那支改成呼叫它,行為不變(既有測試當回歸)。

### 結果怎麼合、收據記什麼

- 每個觀測項的結果進同一個結果清單,合併規則不變;某一項驗不了不擋其他項照做(同一段裡能做的都做)。
- 收據的檢查清單加上「觀測:Application Insights」「觀測:Prometheus」(有做才加)。
- 沒過時的退版提示、通過時的訊息沿用第一批;「只驗就緒」的提醒文字改成「補清單才會驗佇列或觀測」。

PRIOR-ART:見〈為什麼〉。

## 驗收條款

- [S1] 當驗收清單的 `observe` 不是陣列、超過 8 項、某項 `kind` 不是 `app-insights` 或 `prometheus`、app-insights 項缺 `app`、`resource_group`、`role` 或含不允許的字元、`min_requests` 不是 1 到 1000000 的整數、`max_failure_ratio` 不是 0 到 1 的數字、prometheus 項 `service` 與 `endpoint` 同時有或同時沒有、`endpoint` 不是結尾為 `.prometheus.monitor.azure.com` 的 https 網址、`query` 是空的或超過 2000 字、`min_value` 不是有限數字、`ingest_grace_seconds` 不是 0 到 900 的整數,驗收應以結束碼 2 結束、印出錯的欄位,且不寫收據 [test:t_deploy_observe_checklist_malformed] [scope:1]
- [S2] 當目標的工作負載只有觀測項、沒有佇列,`start` 在部署完成後應記下基準並以結束碼 3 結束、不寫收據;基準之後不到觀察秒數跑 `finish` 應以結束碼 3 結束並印還要等幾秒 [test:t_deploy_observe_two_phase] [scope:2]
- [S3] 當 Application Insights 觀測項在觀察窗內的請求加權筆數不小於 `min_requests` 且失敗比例不大於 `max_failure_ratio`,`finish` 應以結束碼 0 結束、寫通過收據,收據的檢查清單含「觀測:Application Insights」;查詢應帶清單的資源名、資源群組、角色名與觀察窗的起訖時間 [test:t_deploy_observe_appinsights_pass] [scope:3]
- [S4] 當 Application Insights 觀測項的失敗比例大於 `max_failure_ratio`,或過了延遲寬限請求筆數仍小於 `min_requests`(而這個角色名過去 24 小時有請求),`finish` 應以結束碼 1 結束、寫沒過收據並印筆數與門檻;請求筆數是 0 時另依正式環境標記印等真實流量或自己打一筆請求的提示 [test:t_deploy_observe_appinsights_fail] [scope:3]
- [S5] 當 Application Insights 觀測項的請求筆數小於 `min_requests` 而離基準時刻還不到觀察秒數加延遲寬限,`finish` 應以結束碼 3 結束、不寫收據並印還要等幾秒 [test:t_deploy_observe_appinsights_grace] [scope:3]
- [S6] 當找不到 Azure 命令列工具、沒登入、找不到監控資源、少裝擴充套件、沒有讀取權限、呼叫逾時、輸出不是預期形狀,或過了延遲寬限請求筆數是 0 而這個角色名過去 24 小時也沒有任何請求,`finish` 應以結束碼 2 結束、不寫收據,並印對應的原因與下一步 [test:t_deploy_observe_appinsights_unverifiable] [scope:3]
- [S7] 當 Prometheus 觀測項的查詢結果是單一數字且不小於 `min_value`,`finish` 應算這一項通過、收據的檢查清單含「觀測:Prometheus」;送出的查詢式裡 `$window` 應換成觀察窗的整數秒數;叢集內的經接埠查詢,代管的帶 Azure 權杖查詢 [test:t_deploy_observe_prometheus_pass] [scope:4]
- [S8] 當 Prometheus 觀測項的查詢結果小於 `min_value`、或回 0 筆,`finish` 應以結束碼 1 結束並印數字與門檻;當連不上、逾時、HTTP 狀態不是 200、回的不是成功的 JSON、回多筆、數字不是有限值、接埠起不來、拿不到權杖,應以結束碼 2 結束、不寫收據 [test:t_deploy_observe_prometheus_fail_or_unverifiable] [scope:4]
- [S9] 當同一個目標同時宣告佇列、Application Insights 與 Prometheus,`finish` 應每一項都判、結果取 1 > 2 > 3 > 0 的第一個;其中一項驗不了時其他項應照做並印各自的結果 [test:t_deploy_observe_combined] [scope:5]
- [S10] 當對方在整段秒數上限內沒有送完回應(含連標頭都慢慢送),共用讀取函式應在上限加 1 秒內回逾時;回應本文超過位元組上限、對方回轉址、環境變數設了代理時,應分別回失敗、不跟轉址、不走代理 [test:t_deploy_observe_http_total_deadline] [scope:6]
- [S11] 當清單沒有任何觀測項,驗收的行為應跟第一批相同 [test:t_deploy_verify_pass_writes_receipt] [keeps] [scope:6]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 合法清單逐項改壞:①`observe` 寫成物件;②9 項;③`kind`=`datadog`;④缺 `role`;⑤`role`=`a"b`;⑥`app`=`-x`;⑦`min_requests`=0;⑧`min_requests`=true;⑨`max_failure_ratio`=1.5;⑩`max_failure_ratio`="0.5";⑪prometheus 同時寫 `service` 與 `endpoint`;⑫兩個都沒寫;⑬`endpoint`=`http://x.prometheus.monitor.azure.com`;⑭`endpoint`=`https://evil.example.com`;⑮`endpoint`=`https://u:p@x.prometheus.monitor.azure.com`;⑯`query`=空字串;⑰`query` 2001 字;⑱`min_value`=true;⑲`ingest_grace_seconds`=901;⑳`ingest_grace_seconds`=-1。對照:㉑`max_failure_ratio`=0;㉒`max_failure_ratio`=1;㉓`ingest_grace_seconds`=0;㉔`ingest_grace_seconds`=900;㉕`query` 2000 字 | ①到⑳結束碼 2、輸出含出錯的欄位名、收據沒新增,③另含「不支援」;㉑到㉕不因這個欄位報錯 | 本篇〈清單格式〉欄位表 |
| S2 | 目標只有一個工作負載、一個 app-insights 觀測項、沒有佇列,部署已完成、observe_seconds=60。A:14:00:00 跑 start。B:14:00:30 跑 finish | A:結束碼 3、輸出含「基準已記」、基準檔存在、收據沒新增。B:結束碼 3、輸出含「還要等 30 秒」、沒有呼叫 az | 本篇〈兩段流程〉;使用者 2026-12-11「用這個來當預設」 |
| S3 | S2 的 A 之後 14:01:05 跑 finish,az 回一列 [40, 2],清單 app=orders-ai、resource_group=orders-rg、role=order-api、門檻用預設 | 結束碼 0;新增一張 result=pass 的收據,checks 含「觀測:Application Insights」;az 的參數含 `--apps orders-ai`、`--resource-group orders-rg`、查詢式含 `cloud_RoleName == "order-api"` 與 `sum(itemCount)`、`--start-time` 是 14:00:00、`--end-time` 是 14:01:05 | 本篇〈Application Insights 怎麼查、怎麼判〉;實測 2026-12-12 查詢輸出形狀 |
| S4 | 同 S3 的時刻設定。A:az 回 [40, 21]。B:az 回 [40, 20]。C:ingest_grace_seconds=0、az 回 [0, 0]、24 小時查詢回 5、production=false。D:同 C 但 production 沒寫。E:min_requests=10、ingest_grace_seconds=0、az 回 [3, 0] | A:結束碼 1、輸出含「21」「40」、收據 result=fail。B:結束碼 0(剛好一半不算超過)。C:結束碼 1、輸出含「觀察期間沒有請求」與「再跑一次 finish」。D:結束碼 1、輸出含「不要往正式環境送測試」。E:結束碼 1、輸出含「3」與「10」 | 使用者 2026-12-12「第二批照建議實作」(失敗超過一半才算沒過、不跟部署前比);第一批〈要人裁〉沒流量算沒過 |
| S5 | observe_seconds=60、ingest_grace_seconds=180、14:00:00 start。A:14:01:05 finish、az 回 [0, 0]。B:14:04:01 finish、az 回 [0, 0]、24 小時查詢回 5。C:min_requests=10、14:01:05 finish、az 回 [3, 0] | A:結束碼 3、輸出含「還要等 175 秒」、收據沒新增、沒有做 24 小時查詢。B:結束碼 1。C:結束碼 3 | 本篇〈做法〉判法第 4、5 步;官方文件說資料通常幾分鐘內可查 |
| S6 | finish 時刻已過寬限。①PATH 裡沒有 az;②az 結束碼 1、錯誤輸出「Please run 'az login' to setup account.」;③結束碼 3、錯誤輸出含「(ResourceNotFound)」;④錯誤輸出含「The command requires the extension application-insights」;⑤錯誤輸出含「(AuthorizationFailed)」;⑥az 睡超過單次逾時;⑦az 輸出「not json」;⑧az 回一列 [-1, 0];⑨az 回 [0, 0] 且 24 小時查詢回 0;⑩az 結束碼 1、錯誤輸出「BadArgumentError: x」 | 全部結束碼 2、收據沒新增;①含「沒有 Azure 命令列工具」;②含「az login」;③含「找不到 Application Insights 資源」;④含「az extension add」;⑤含「沒有讀取權限」;⑥含「逾時」;⑦⑧含「輸出不是預期的形狀」;⑨含「一天內沒有任何請求紀錄」與「背景工作」;⑩含「BadArgumentError」 | 實測 2026-12-12:資源名寫錯回結束碼 3 與 ResourceNotFound、查詢式錯回 BadArgumentError;使用者 2026-12-12 照建議(沒接算驗不了) |
| S7 | A:叢集內 prometheus 項、query=`sum(increase(x_total[$window]))`、min_value 預設、14:00:00 start、14:01:15 finish、假伺服器回 scalar 值 "12"。B:同 A 但回一筆 vector 值 "1"。C:代管 endpoint、az 權杖指令回 `tok123`、假伺服器回 scalar "5" | A、B、C 這一項通過、checks 含「觀測:Prometheus」;A 送出的 query 是 `sum(increase(x_total[75s]))`;A 有對清單的 service 與 port 做接埠;C 的請求帶標頭 `Authorization: Bearer tok123`、權杖指令的 `--resource` 是 `https://prometheus.monitor.azure.com` | 本篇〈Prometheus 怎麼查、怎麼判〉;代管 Prometheus 查詢文件 |
| S8 | ①回 scalar "0";②回空 vector;③min_value=10、回 "9.5";④連線被拒;⑤HTTP 500;⑥回 `{"status":"error"}`;⑦回兩筆 vector;⑧回 "NaN";⑨接埠起不來;⑩權杖指令結束碼 1、錯誤輸出含「az login」;⑪回的不是 JSON | ①②③結束碼 1、收據 result=fail,①③輸出含數字與門檻,②含「沒有回任何資料」;④到⑪結束碼 2、收據沒新增,⑦含「用 sum() 包起來」,⑩含「az login」 | 本篇〈Prometheus 怎麼查、怎麼判〉 |
| S9 | 目標有一條佇列(觀察期間送入 +5、處理 +5)、一個 app-insights 項、一個 prometheus 項,已過寬限。A:az 回 [40, 0]、prometheus 回 "3"。B:az 回 [40, 30]、prometheus 回 "3"。C:az 錯誤輸出含「az login」、prometheus 回 "0"。D:az 錯誤輸出含「az login」、prometheus 回 "3" | A:結束碼 0、checks 同時含佇列兩項與兩個觀測項。B:結束碼 1。C:結束碼 1、輸出同時有 az login 的說明與 Prometheus 沒過的說明。D:結束碼 2、收據沒新增、輸出仍有 Prometheus 那項的查詢紀錄(有對假伺服器送出請求) | 第一批〈驗收指令怎麼判〉結果怎麼合;使用者 2026-12-11「應該會一起收集判讀吧」 |
| S10 | 整段上限設 2 秒。A:假伺服器每 0.5 秒送一個標頭位元組。B:假伺服器送完標頭後每 0.5 秒送一個本文位元組。C:本文上限 1000、假伺服器回 2000 位元組。D:假伺服器回 302 指到另一個會記錄來訪的位址。E:環境變數 HTTP_PROXY 指到一個會記錄來訪的位址,目標是 127.0.0.1 的假伺服器回 200 | A、B:3 秒內回來、分類是失敗、說明含「逾時」或「太慢」。C:分類失敗、說明含「過大」。D:分類失敗、另一個位址沒有被連。E:分類成功、代理位址沒有被連 | 第一批〈實務隱患〉已知限制(標頭慢送不受上限管)與它的 REVISIT;第一批代碼審第三輪實測 |

## 要人裁

四項都已裁定(使用者 2026-12-12:「第二批照建議實作」,對象是下面四項的起草者建議):

1. **收工時比叢集上 Deployment 的版本前後差當保底:做最小版**——回合開始記一次、收工再讀一次,有變而沒有收據就當成一筆待驗收;連不上叢集就照舊只靠讀指令。改的是收工鉤子,另開一份計劃做(見〈不做〉)。
2. **清單沒列的 Deployment 被部署時,要另一張指名它的收據**(只驗就緒也行)。同上,另開計劃。
3. **清單有宣告而 Application Insights 查不到資料(沒接、資源名或角色名寫錯)算「驗不了」**,印怎麼接;清單沒宣告就照第一批只驗就緒並提醒補清單(S6)。
4. **失敗比例預設門檻是一半、大於才算沒過,不跟部署前比**(S4)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 預設觀測來源用 Application Insights、Prometheus 可選並一起判 | 使用者裁定 | 使用者 2026-12-11:「我也猜是Application Insights，如果可以我們就用這個來當預設」「Prometheus跟Application Insights應該會一起收集判讀吧」 |
| 用命令列查 Application Insights | Azure 命令列工具有查詢子指令;資料表在應用程式資源下叫 requests、dependencies、exceptions | https://learn.microsoft.com/azure/azure-monitor/app/data-model |
| 有取樣時筆數用加權後的數字 | 取樣開啟時每筆紀錄帶它代表的筆數欄位,直接數列數會低估 | https://learn.microsoft.com/en-us/azure/azure-monitor/essentials/app-insights-metrics |
| 查不到請求時提示「背景工作要自己加」 | 沒有 HTTP 入口的背景服務用內建儀器不會產生請求紀錄;角色名來自服務命名空間加服務名 | https://learn.microsoft.com/azure/azure-monitor/app/worker-service ;https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-enable |
| 代管 Prometheus 用權杖打查詢網址 | 代管 Prometheus 沒有命令列查詢子指令,官方做法是拿權杖打工作區的查詢端點 | https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/prometheus-api-promql |
| 多來源各判、取最嚴重、判不出不當成功 | Argo Rollouts 分析範本多指標來源的合併方式 | https://argo-rollouts.readthedocs.io/en/stable/features/analysis |
| 流水線綠不取代驗收 | Azure Pipelines 的 Kubernetes 部署任務等的是物件穩定 | https://learn.microsoft.com/en-us/azure/devops/pipelines/tasks/reference/kubernetes-manifest-v1 |
| 流水線連 AKS 用 Azure Resource Manager 型的服務連線 | 官方建議;私有叢集或停用本機帳號時只有這種可行 | https://devblogs.microsoft.com/devops/service-connection-guidance-for-aks-customers-using-kubernetes-tasks/ |

## 實務隱患

- 對外送出:這批對外只送「查詢」——查詢式、觀察窗時間、Azure 身分的權杖;不寫入任何資料。權杖只會送到結尾是 `.prometheus.monitor.azure.com` 的 https 主機(清單驗格式時擋別的網域)、不跟轉址;叢集內 Prometheus 的請求只打本機接埠、不帶權杖。Application Insights 的查詢由 Azure 命令列自己送,Lumos 不經手權杖。清單裡的查詢式會原樣送給 Prometheus,清單是專案自己的檔、照 Lumos 的單人威脅模型不另外過濾,但組指令一律用參數陣列、不經殼層。
- 已排除:不可逆:全程只查詢、不改叢集也不改 Azure 資源;收據與基準在本機快取,刪掉就回到沒驗過。
- 已排除:金流:不碰付款與帳務。
- 守衛面:觀測項沒過或驗不了時不寫通過收據,收工擋會照第一批的規則擋(同一批只擋一次、有放棄指令)。誤擋風險主要來自資料延遲與門檻;兩個都能在清單調,而且只有專案自己在清單寫了觀測項才會生效。
- 誤判風險:請求筆數看的是整個角色名,不分新舊版本;滾動更新期間舊版還在處理請求時,新版壞了也可能過(第一批的佇列檢查有同樣限制)。第一批已先確認部署完成(舊副本走光)才記基準,所以基準記下時舊副本已經不在;觀察窗內才又部署的,基準的版本註記會對不上、`finish` 回「還不能判」要求重跑 `start`。
- 效能:`finish` 每個 Application Insights 觀測項多一到兩次 Azure 命令列呼叫(實測一次約 2 到 5 秒),8 項上限下最壞約 80 秒,受一段總時限 90 秒管;超過就以「驗不了」結束、不寫收據。
- 還沒查到:Azure DevOps 環境核可與檢查的坑、佇列消費者怎麼讓每筆訊息變成一筆請求紀錄;走實驗時補。
- Application Insights 的資料延遲沒有保證上限,「延遲寬限」設太短會把正常部署判成沒過,設太長會讓真的沒流量的部署等很久才被判出來。
REVISIT:2027-02-28 實驗專案走完後,用實測的資料延遲分布校正延遲寬限的預設值(現在的 180 秒是照官方「通常幾分鐘內」估的)。
- 查詢式是清單裡的字串,會原樣交給 Azure 命令列或 Prometheus;清單是專案自己的檔,照 Lumos 的單人威脅模型不另外消毒,但組指令時一律用參數陣列、不經殼層。
- 到職後公司實際用哪一套觀測、流水線長什麼樣,可能跟實驗不同;這批的預設值到職後要校正一次。

## 回退

- 清單不寫 `observe` 就完全是第一批的行為;整批要拿掉時還原這批的提交即可,收據多出來的欄位舊版讀的時候略過。
