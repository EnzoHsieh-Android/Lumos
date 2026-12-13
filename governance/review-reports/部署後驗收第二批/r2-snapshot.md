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
2. **兩段流程涵蓋觀測項**:工作負載有觀測項(不論有沒有佇列)時,`start` 記基準、`finish` 過了觀察秒數才判;沒有佇列也沒有觀測項的目標照舊 `start` 一次判完。收工鉤子擋下訊息裡 `finish` 那行的說明跟著改成「有宣告佇列或觀測項的目標才需要」(只改這句字,不改鉤子的判斷)。
3. **Application Insights 判讀**:`finish` 用 Azure 命令列查觀察窗內這個角色名的請求加權筆數與失敗加權筆數(預設排除健康檢查路徑),照門檻判;資料還沒到齊回「還不能判」;查不到、沒登入、沒裝、逾時算「驗不了」。
4. **Prometheus 判讀**:清單有宣告才查;叢集內的接埠到本機再查,代管的拿 Azure 權杖打查詢網址;查詢式回的單一數字不小於門檻才算過;查不到資料先等、等過寬限算「驗不了」。
5. **多來源一起判**:同一個目標的佇列、Application Insights、Prometheus 各判各的,合併規則沿用第一批;收據的檢查清單記做了哪幾項。
6. **對外讀取的整段時間上限**:新增一支共用的讀取函式,從連線到讀完本文整段不超過上限;Prometheus 查詢與第一批讀佇列管理介面都走它(收掉第一批那條 REVISIT)。
7. **實驗專案走一遍**:在 AKS 上部署一個 .NET 服務加一個背景工作,接 Application Insights 與 Prometheus,重演「部署成功但沒在工作」,看驗收抓不抓得到;結果寫成調研筆記。[noclause:實驗與紀錄,不是程式行為]
8. **Azure DevOps 踩坑整理**:用實驗專案建一條流水線部署到 AKS,把踩到的坑寫成一篇調研筆記。[noclause:實驗與紀錄,不是程式行為]
9. **說明同步**:驗收子指令的說明文字、技能指令速查裡驗收那一行、守檔筆記 [[Systems/部署後驗收]] 的負責範圍與「沒有佇列就不用 finish」「讀管理介面的時間上限」兩處敘述、第一批計劃 [[Projects/部署後驗收_計劃]] 的「整段時間上限做成共用一支」回頭條件與對應的已知限制,都在同一個提交改成現況。[noclause:文件同步,沒有程式行為]

## 不做

- 不自動幫專案加監控程式碼。沒有 HTTP 入口的背景工作用內建的自動收集不會產生請求紀錄,要專案自己加;驗收只在查不到資料時印這個提示。
- 不接 Datadog、New Relic、Loki、Sentry 等其他來源;`kind` 寫別的值算格式錯。
- 不判業務正確性、不看延遲、不跟部署前的失敗比例比(使用者 2026-12-12 裁,見〈要人裁〉第 4 項)。
- 不在流水線裡自動跑驗收;要不要接進公司流程到職後再說。
- 不建 Azure DevOps 組織、不產生個人存取權杖:要使用者本人做。
- 不改收工那支鉤子的判斷(只改它印的一句說明,見範圍 2)。〈要人裁〉第 1、2 項(收工時比叢集版本當保底、清單沒列的服務要另一張收據)改的是鉤子,另開一份計劃做,這份完成後接著開。
- 代管 Prometheus 只認主機名結尾是 `.prometheus.monitor.azure.com` 的 https 網址;其他網址算格式錯。主權雲(中國、美國政府)的網域不支援。
- 不替查詢式把關內容:代管 Prometheus 規定每個查詢恰好要有一個指標名比對,不合會被它拒絕(HTTP 422),驗收照「驗不了」印出來,由專案改查詢式。
- 一個目標底下所有工作負載的觀測項合計最多 8 項;超過算格式錯(一段的總時限 90 秒裝不下更多,見〈實務隱患〉效能)。

## 做法

### 清單格式

工作負載多一個選填欄位 `observe`(陣列),頂層多一個選填欄位 `ingest_grace_seconds`:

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

欄位表裡的「英數」一律指 ASCII 的 A 到 Z、a 到 z、0 到 9;「空白」只指半形空格(不含換行與定位字元);整個字串都要符合(結尾多一個換行也算不符)。

| 欄位 | 必填 | 說明 |
|---|---|---|
| `ingest_grace_seconds` | 否(預設 180) | 延遲寬限,整數 0 到 900;不是整數(含布林、字串、小數)或超出範圍算格式錯 |
| `observe` | 否 | 陣列;同一個目標(叢集代號加 namespace)底下所有工作負載的項數合計超過 8 算格式錯 |
| `observe[].kind` | 是 | `app-insights` 或 `prometheus`;其他值算格式錯並印「不支援」 |
| app-insights 的 `app`、`resource_group` | 是 | 監控資源名與資源群組;英數、底線、連字號、點、括號,1 到 260 字,不能用連字號開頭 |
| app-insights 的 `subscription` | 否 | 訂閱名稱或識別碼;字元限制同上再加空白,不能用連字號開頭;沒寫用命令列目前的訂閱 |
| app-insights 的 `role` | 是 | 角色名;英數、底線、連字號、點、冒號、斜線、空白,1 到 200 字(會放進查詢式的字串裡,所以不收引號與反斜線) |
| app-insights 的 `min_requests` | 否(預設 1) | 觀察窗內至少幾筆請求,整數 1 到 1000000(布林不算整數) |
| app-insights 的 `max_failure_ratio` | 否(預設 0.5) | 失敗比例上限,0 到 1 的數字(整數 0、1 也收;布林與字串不收);失敗比例**大於**它才算沒過 |
| app-insights 的 `exclude_urls` | 否(預設 `/health`、`/healthz`、`/ready`、`/readyz`、`/live`、`/livez`、`/metrics`) | 陣列,最多 10 個字串;網址含其中任何一個的請求不算進筆數(排除 Kubernetes 健康檢查與指標抓取);每個字串是英數、底線、連字號、點、斜線,1 到 100 字;寫空陣列表示不排除 |
| prometheus 的 `service` | `service` 與 `endpoint` 二擇一 | 叢集內 Prometheus 的 Service 名,要是合法的 Kubernetes 名稱(沿用第一批驗名稱的規則) |
| prometheus 的 `port` | 寫 `service` 時必填 | 1 到 65535 的整數(布林不算);寫 `endpoint` 時不能出現 |
| prometheus 的 `namespace` | 否 | 合法的 Kubernetes 名稱;沒寫用驗收目標的;寫 `endpoint` 時不能出現 |
| prometheus 的 `endpoint` | 同 `service` | 代管 Prometheus 的查詢網址:`https://` 開頭;主機名轉小寫後結尾是 `.prometheus.monitor.azure.com`;不帶帳密、不帶埠、不帶查詢字串與片段;路徑只能是空的或單一個 `/` |
| prometheus 的 `query` | 是 | 查詢式,1 到 2000 字,不能有任何控制字元(換行與定位字元也不收,查詢式寫成一行);裡面的字面 `$window` 會換成觀察窗秒數(例如 `75s`) |
| prometheus 的 `min_value` | 否(預設 1) | 查詢結果不小於它才算過;有限的數字,布林與字串不收 |

`service` 與 `endpoint` 兩個都寫或都沒寫算格式錯。

### 兩段流程

- 目標底下任何一個工作負載有佇列或觀測項,就是「要兩段」的目標:`start` 在部署完成、擴展規則就緒都通過時記基準(時刻、各 Deployment 的版本註記、佇列數字、綁定的待驗收編號),回結束碼 3;`finish` 在基準之後至少觀察秒數才判,基準不存在、時間未到、過期、版本註記變了的處理都沿用第一批。
- 只有觀測項、沒有佇列時基準的佇列數字是空的,其他不變。
- 下面兩節的「已過時間」指 `finish` 執行當下減基準時刻;「期限」指觀察秒數加延遲寬限;已過時間小於期限叫「還在寬限內」,等於或大於叫「過了寬限」。

### 呼叫 Azure 命令列的共同規則

- 跟第一批呼叫 kubectl 用同一支開程序的底層:參數用陣列傳、不經殼層,自成一個程序群組,逾時把整組收掉再等掉;標準輸入接空裝置(命令列想問問題時直接失敗,不會停住)。單次逾時上限沿用第一批單一呼叫的上限,也受一段總時限管。
- 跟 kubectl 刻意不同的一點:kubectl 逾時或連不上會中止整段(後面的檢查都靠它);Azure 命令列逾時或失敗只讓「這一個觀測項」驗不了,其他項照做。
- 每做一個觀測項之前先看總時限剩多少;剩不到第一批定的最低餘額(5 秒)時,這一項與後面的項都記「驗不了:時間不夠,這一項沒做」,不開新呼叫。
- 失敗分類(看結束碼不是 0 時的錯誤輸出,依序比對,第一個符合的算):
  1. 含「az login」或「AADSTS」→ 印「沒登入 Azure,人來跑 az login」。
  2. 含「requires the extension」或「misspelled or not recognized」→ 印「少裝 Azure 命令列的擴充套件,跑 az extension add --name application-insights」(2026-12-12 審查席實測:沒裝時依設定不同會出現這兩種句子之一)。
  3. 含「ResourceNotFound」或「ResourceGroupNotFound」→ 印「找不到 Application Insights 資源,檢查清單的 app 與 resource_group;專案還沒接 Application Insights 的話先接,或把這個觀測項從清單拿掉」。
  4. 含「AuthorizationFailed」或「Forbidden」→ 印「這個身分沒有讀取權限」。
  5. 其他 → 附錯誤輸出第一行。
- 找不到 `az` 執行檔 → 印「沒有 Azure 命令列工具」。以上全部是「驗不了」。

### Application Insights 怎麼查、怎麼判

- 呼叫:`az monitor app-insights query --apps <app> --resource-group <resource_group> [--subscription <subscription>] --analytics-query <查詢式> --start-time <起> --end-time <訖> --only-show-errors --output json`。
- 時間參數一律用世界協調時間、帶偏移的寫法 `YYYY-MM-DDTHH:MM:SS+00:00`(例:`2026-12-12T06:00:00+00:00`);起是基準時刻往下取整秒,訖是現在往上取整秒。不帶偏移的時間會被服務當成世界協調時間,本機在別的時區時整個觀察窗會偏掉,所以不准用本機時間字串。
- 查詢式:`requests | where cloud_RoleName == "<role>" | where not(url contains "<排除字串 1>" or url contains "<排除字串 2>" …) | summarize total=sum(itemCount), failed=sumif(itemCount, tobool(success) == false)`;`exclude_urls` 是空陣列時沒有排除那一段。(2026-12-12 實測:這個寫法對一組假資料算出總數 9、失敗 5,大小寫不同的失敗值都算到;0 筆時回一列 `[0, 0]`、結束碼 0。)
- 取值:輸出要是 JSON 物件,`tables` 第一個元素的 `rows` 第一列恰好兩個非負整數(布林不算),而且失敗不大於總數;不是就算「驗不了:輸出不是預期的形狀」。
- 判法(依序):
  1. 呼叫失敗或輸出形狀不對 → 驗不了(見上一節)。
  2. total 小於 `min_requests`,或 failed 除以 total 大於 `max_failure_ratio`,而還在寬限內 → 還不能判,印「資料可能還沒到齊,還要等 N 秒再跑 finish」(N 是期限減已過時間、無條件進位)。
  3. 過了寬限、total 是 0 → 再查一次這個角色名過去 24 小時的請求(起是現在減 24 小時、訖是現在,不套排除字串):也是 0 → 驗不了,印「這個角色名一天內沒有任何請求紀錄:多半還沒接、角色名寫錯,或是沒有 HTTP 入口的背景工作(內建收集不會產生請求,要程式自己加)」;大於 0 → 沒過,印「觀察期間沒有請求(健康檢查不算)」加提示——正式環境(含沒寫 `production`):「不要往正式環境打測試請求:等真實流量進來再跑 finish,或問人後用放棄指令並寫明人怎麼說」;`production` 明寫 false:「對這個服務打一筆真實請求(不是健康檢查路徑),等大約 <延遲寬限> 秒讓資料進來,再跑一次 finish(不用重跑 start)」。
  4. 過了寬限、total 大於 0 但小於 `min_requests` → 沒過,印實際筆數與門檻。
  5. 過了寬限、failed 除以 total 大於 `max_failure_ratio` → 沒過,印失敗筆數、總筆數與門檻。
  6. 其餘 → 這一項通過。

### Prometheus 怎麼查、怎麼判

- 查詢式先把 `$window` 換成已過時間的整數秒數(無條件捨去)加 `s`,用即時查詢介面:網址是「基底加 `/api/v1/query?` 加上把 `query` 參數做過網址編碼的字串」(空白、中文、`+`、`&`、`#` 都要編碼;不編碼時標準函式庫會直接拒絕含空白或中文的網址)。
- 叢集內:用第一批既有的接埠功能把 Service 接到本機隨機埠,基底是 `http://127.0.0.1:<埠>`;不走代理、不帶權杖。
- 代管:基底是 `endpoint` 去掉結尾的 `/`;先跑 `az account get-access-token --resource https://prometheus.monitor.azure.com --query accessToken --output tsv` 拿權杖(一次驗收只拿一次,幾個代管項共用;失敗照〈呼叫 Azure 命令列的共同規則〉分類);輸出去掉頭尾空白(實測結尾帶一個換行,直接放進標頭會被標準函式庫拒絕)後要是 20 到 8192 個「英數與 `.` `_` `~` `+` `/` `=` `-`」字元,不是就算「驗不了:拿到的權杖不是預期的形狀」;請求標頭帶 `Authorization: Bearer <權杖>`;權杖不印出來、不寫進任何檔。代管的請求照環境變數走代理(公司網路常常要經代理才出得去,Azure 命令列自己也照環境變數走),不跟轉址。
- 兩種都走共用讀取函式;連不上、逾時、HTTP 狀態不是 200(印狀態碼)、本文不是 JSON → 驗不了。
- 回應形狀:要是 JSON 物件、`status` 是 `success`、`data` 是物件;`data.resultType` 是 `scalar` 時 `data.result` 要是兩個元素的陣列、第二個是字串;是 `vector` 時 `data.result` 要是陣列,每個元素是物件、`value` 是兩個元素的陣列、第二個是字串。數字字串要完全符合「可有負號的 ASCII 數字 0 到 9、可有小數、可有指數」(全形數字、底線、頭尾空白都不算)而且轉出來是有限值。其他一律「驗不了:回應不是預期的形狀」——包括 `resultType` 是 `matrix` 或 `string`、少了鍵、元素只有直方圖沒有 `value`、數字是 `NaN` 或 `+Inf`。
- `vector` 超過一筆 → 驗不了,印「查詢式要回單一數字,用 sum() 包起來」。
- `vector` 是 0 筆(查不到資料):還在寬限內 → 還不能判,印還要等幾秒;過了寬限 → 驗不了,印「查詢沒有回任何資料:指標名或標籤寫錯、這個指標還沒被抓到,或查詢視窗比抓取間隔的兩倍短(increase 與 rate 要視窗內至少兩個樣本;觀察秒數建議設成抓取間隔的四倍以上)」。
- 拿到數字、小於 `min_value`:還在寬限內 → 還不能判;過了寬限 → 沒過,印數字與門檻。
- 數字不小於 `min_value` → 這一項通過。

### 共用讀取函式

- 輸入:網址、標頭、整段秒數上限、本文位元組上限、要不要照環境變數走代理。回(分類、HTTP 狀態、本文或說明);分類是成功、對方回了非 200、失敗三種。
- 整段上限的做法:請求放在一條背景執行緒裡跑(標成隨程序結束),主執行緒最多等整段秒數,等不到就回「逾時」、不再理那條執行緒。標準函式庫的逾時參數只管單次收發,對方連標頭都慢慢送時管不到(第一批代碼審第三輪實測可拖到一百多秒);標準函式庫的高階請求介面也拿不到底下的連線物件,沒辦法像收子程序那樣「到時間就關掉它」,所以用放棄執行緒的做法。被放棄的執行緒最多再讀到本文上限就停,驗收指令幾秒後結束時它跟著結束。
- 整段秒數上限與本文上限在每次呼叫時才讀常數(既有測試會在執行中改這兩個常數)。
- 不跟轉址、本文超過上限算失敗,兩種都一樣;失敗的說明文字裡,等不到寫「逾時」、本文超過上限寫「過大」;走不走代理由呼叫端指定(連本機一律不走)。
- 第一批讀管理介面那支改成呼叫它,行為不變(既有測試當回歸)。

### 結果怎麼合、收據記什麼

- 每個觀測項的結果進同一個結果清單,合併規則不變;某一項驗不了不擋其他項照做。
- 判一個觀測項的過程中出現沒預料到的例外(程式錯)時,這一項記「驗不了:內部錯誤」加例外類別名,不讓整支指令帶著跟「沒在工作」一樣的結束碼 1 崩掉。
- 收據的檢查清單加上「觀測:Application Insights」「觀測:Prometheus」(有做才加);收據不新增欄位。
- 沒過時的退版提示、通過時的訊息、「只驗就緒」的提醒文字都沿用第一批,不改字。

PRIOR-ART:見〈為什麼〉;修訂時補查的三項見〈審計修正紀錄〉r1。

## 驗收條款

- [S1] 當驗收清單的 `observe` 不是陣列、同一個目標的觀測項合計超過 8 項、某項 `kind` 不是 `app-insights` 或 `prometheus`、app-insights 項缺 `app`、`resource_group`、`role` 或這三個與 `subscription` 含不允許的字元、`min_requests` 不是 1 到 1000000 的整數、`max_failure_ratio` 不是 0 到 1 的數字、`exclude_urls` 不是最多 10 個合法字串的陣列、prometheus 項 `service` 與 `endpoint` 同時有或同時沒有、`service` 或 `namespace` 不是合法的 Kubernetes 名稱、寫 `service` 而 `port` 缺漏或不是 1 到 65535 的整數、寫 `endpoint` 而又寫了 `port` 或 `namespace`、`endpoint` 不符合欄位表的網址規則、`query` 是空的或超過 2000 字或含控制字元、`min_value` 不是有限數字、`ingest_grace_seconds` 不是 0 到 900 的整數,驗收應以結束碼 2 結束、印出錯的欄位,且不寫收據 [test:t_deploy_observe_checklist_malformed] [scope:1]
- [S2] 當目標的工作負載只有觀測項、沒有佇列,`start` 在部署完成後應記下基準並以結束碼 3 結束、不寫收據;基準之後不到觀察秒數跑 `finish` 應以結束碼 3 結束並印還要等幾秒,且不呼叫 Azure 命令列 [test:t_deploy_observe_two_phase] [scope:2]
- [S3] 當 Application Insights 觀測項在觀察窗內的請求加權筆數不小於 `min_requests` 且失敗比例不大於 `max_failure_ratio`,`finish` 應以結束碼 0 結束、寫通過收據,收據的檢查清單含「觀測:Application Insights」;查詢應帶清單的資源名、資源群組、角色名、排除字串,起訖時間應是帶 `+00:00` 的世界協調時間 [test:t_deploy_observe_appinsights_pass] [scope:3]
- [S4] 當過了寬限而 Application Insights 觀測項的失敗比例大於 `max_failure_ratio`、或請求筆數小於 `min_requests`(筆數是 0 時這個角色名過去 24 小時要有請求),`finish` 應以結束碼 1 結束、寫沒過收據並印筆數與門檻;筆數是 0 時另依正式環境標記印等真實流量、或打一筆真實請求並等延遲寬限秒數的提示 [test:t_deploy_observe_appinsights_fail] [scope:3]
- [S5] 當 Application Insights 觀測項的請求筆數小於 `min_requests` 或失敗比例大於 `max_failure_ratio`,而已過時間小於觀察秒數加延遲寬限,`finish` 應以結束碼 3 結束、不寫收據並印還要等幾秒;已過時間剛好等於時應照過了寬限判 [test:t_deploy_observe_appinsights_grace] [scope:3]
- [S6] 當找不到 Azure 命令列工具、沒登入、找不到監控資源、少裝擴充套件、沒有讀取權限、呼叫逾時、輸出不是預期形狀,或過了寬限請求筆數是 0 而這個角色名過去 24 小時也沒有任何請求,`finish` 應以結束碼 2 結束、不寫收據,並印對應的原因與下一步;呼叫逾時應把 Azure 命令列連同它的子程序收掉 [test:t_deploy_observe_appinsights_unverifiable] [scope:3]
- [S7] 當 Prometheus 觀測項的查詢結果是單一數字且不小於 `min_value`,`finish` 應算這一項通過、收據的檢查清單含「觀測:Prometheus」;送出的查詢式裡 `$window` 應換成已過時間的整數秒數並做網址編碼;叢集內的經接埠查詢、不帶權杖,代管的帶去掉頭尾空白的 Azure 權杖查詢 [test:t_deploy_observe_prometheus_pass] [scope:4]
- [S8] 當過了寬限而 Prometheus 觀測項的查詢結果小於 `min_value`,`finish` 應以結束碼 1 結束並印數字與門檻;當連不上、逾時、HTTP 狀態不是 200、回應不是預期的形狀、回多筆、接埠起不來、拿不到權杖或權杖形狀不對,或過了寬限仍查不到資料,應以結束碼 2 結束、不寫收據;當還在寬限內而查不到資料或數字小於 `min_value`,應以結束碼 3 結束、不寫收據 [test:t_deploy_observe_prometheus_fail_or_unverifiable] [scope:4]
- [S9] 當同一個目標同時宣告佇列、Application Insights 與 Prometheus,`finish` 應每一項都判、結果取 1 > 2 > 3 > 0 的第一個;其中一項驗不了(含 Azure 命令列逾時、判讀時出現沒預料到的例外)時其他項應照做並印各自的結果;總時限剩不到最低餘額時,還沒做的觀測項應記驗不了並說明是時間不夠 [test:t_deploy_observe_combined] [scope:5]
- [S10] 當對方在整段秒數上限內沒有送完回應(含連標頭都慢慢送),共用讀取函式應在上限加 1 秒內回逾時;回應本文超過位元組上限應回失敗;對方回轉址應回失敗且不連過去;指定不走代理時即使環境變數設了代理也應直連,指定照環境變數時應經代理 [test:t_deploy_observe_http_total_deadline] [scope:6]
- [S11] 當清單沒有任何觀測項,驗收的行為應跟第一批相同 [test:t_deploy_verify_pass_writes_receipt] [keeps] [scope:6]
- [S12] 當收工鉤子擋下收工並印出該跑的驗收指令,`finish` 那一行的說明應寫「有宣告佇列或觀測項的目標才需要」 [test:t_deploy_hook_finish_hint_mentions_observe] [scope:2]

## 預期值表

時刻一律寫世界協調時間;「過了寬限」的案例沒另外寫時,observe_seconds=60、ingest_grace_seconds=0、14:00:00 start、14:01:05 finish。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 合法清單逐項改壞:①`observe` 寫成物件;②同一個目標兩個工作負載各 5 項;③`kind`=`datadog`;④缺 `role`;⑤`role`=`a"b`;⑥`app`=`-x`;⑦`min_requests`=0;⑧`min_requests`=true;⑨`max_failure_ratio`=1.5;⑩`max_failure_ratio`="0.5";⑪prometheus 同時寫 `service` 與 `endpoint`;⑫兩個都沒寫;⑬`endpoint`=`http://x.prometheus.monitor.azure.com`;⑭`endpoint`=`https://evil.example.com`;⑮`endpoint`=`https://u:p@x.prometheus.monitor.azure.com`;⑯`query`=空字串;⑰`query` 2001 字;⑱`min_value`=true;⑲`ingest_grace_seconds`=901;⑳`ingest_grace_seconds`=-1;㉑`role` 結尾多一個換行;㉒`role`=`訂單`;㉓`subscription`=`a;b`;㉔`exclude_urls`=`["/a b"]`;㉕`exclude_urls` 11 項;㉖`service`=`Prom_Server`;㉗寫 `service` 沒寫 `port`;㉘`port`=70000;㉙prometheus 的 `namespace`=`-x`;㉚寫 `endpoint` 又寫 `port`;㉛`endpoint`=`https://x.prometheus.monitor.azure.com:8443`;㉜`endpoint`=`https://x.prometheus.monitor.azure.com/api`;㉝`endpoint`=`https://x.prometheus.monitor.azure.com?a=1`;㉞`query` 含控制字元 U+0007;㉟`min_value`="1";㊺`query` 中間有換行;㊻`ingest_grace_seconds`=true;㊼`ingest_grace_seconds`="180";㊽`ingest_grace_seconds`=180.0;㊾`resource_group`=`a b`;㊿寫 `endpoint` 又寫 `namespace`。對照:㊱`max_failure_ratio`=0;㊲`max_failure_ratio`=1;㊳`ingest_grace_seconds`=0;㊴`ingest_grace_seconds`=900;㊵`query` 2000 字;㊶同一個目標合計剛好 8 項;㊷`endpoint`=`https://X.Prometheus.Monitor.Azure.Com/`;㊸`exclude_urls`=`[]`;㊹`role`=`order api:v2/x` | ①到㉟與㊺到㊿結束碼 2、輸出含出錯的欄位名、收據沒新增,③另含「不支援」;㊱到㊹不因這個欄位報錯 | 本篇〈清單格式〉欄位表;〈審計修正紀錄〉r1 |
| S2 | 目標只有一個工作負載、一個 app-insights 觀測項、沒有佇列,部署已完成、observe_seconds=60。A:14:00:00 跑 start。B:14:00:30 跑 finish | A:結束碼 3、輸出含「基準已記」、基準檔存在、收據沒新增。B:結束碼 3、輸出含「還要等 30 秒」、沒有呼叫 az | 本篇〈兩段流程〉;使用者 2026-12-11「用這個來當預設」 |
| S3 | 基準時刻 14:00:00.4、14:01:04.2 跑 finish,az 回一列 [40, 2],清單 app=orders-ai、resource_group=orders-rg、role=order-api、門檻與排除字串用預設 | 結束碼 0;新增一張 result=pass 的收據,checks 含「觀測:Application Insights」;az 的參數含 `--apps orders-ai`、`--resource-group orders-rg`;查詢式含 `cloud_RoleName == "order-api"`、`sum(itemCount)`、`tobool(success) == false`、`url contains "/health"`;`--start-time` 是 `<當天日期>T14:00:00+00:00`、`--end-time` 是 `<當天日期>T14:01:05+00:00`;把本機時區改成 UTC+8 重跑,兩個時間參數不變;`exclude_urls` 改成 `[]` 重跑,查詢式不含 `url contains` | 本篇〈Application Insights 怎麼查、怎麼判〉;實測 2026-12-12 查詢輸出形狀與時間格式 |
| S4 | 過了寬限。A:az 回 [40, 21]。B:az 回 [40, 20]。C:az 回 [0, 0]、24 小時查詢回 [5, 0]、production=false、ingest_grace_seconds 改 120(14:00:00 start、14:03:05 finish)。D:同 C 但 production 沒寫。E:min_requests=10、az 回 [3, 0] | A:結束碼 1、輸出含「21」「40」、收據 result=fail。B:結束碼 0(剛好一半不算超過)。C:結束碼 1、輸出含「觀察期間沒有請求」「打一筆真實請求」「120 秒」;24 小時查詢的 `--start-time` 比 `--end-time` 早 24 小時、查詢式不含 `url contains`。D:結束碼 1、輸出含「不要往正式環境打測試請求」。E:結束碼 1、輸出含「3」與「10」 | 使用者 2026-12-12「第二批照建議實作」(失敗超過一半才算沒過、不跟部署前比);第一批〈要人裁〉沒流量算沒過;〈審計修正紀錄〉r1 |
| S5 | observe_seconds=60、ingest_grace_seconds=180、14:00:00 start。A:14:01:05 finish、az 回 [0, 0]。B:14:04:01 finish、az 回 [0, 0]、24 小時查詢回 [5, 0]。C:min_requests=10、14:01:05 finish、az 回 [3, 0]。D:14:01:05 finish、az 回 [1, 1]。E:14:04:00 整 finish、az 回 [1, 1]。F:14:03:59 finish、az 回 [1, 1] | A:結束碼 3、輸出含「還要等 175 秒」、收據沒新增、沒有做 24 小時查詢。B:結束碼 1。C:結束碼 3。D:結束碼 3、收據沒新增。E:結束碼 1(剛好等於期限照過了寬限判)。F:結束碼 3、輸出含「還要等 1 秒」 | 本篇〈做法〉判法第 2 步;官方文件:資料從產生到查得到有延遲(見〈依據來源〉) |
| S6 | 過了寬限。①PATH 裡沒有 az;②az 結束碼 1、錯誤輸出「Please run 'az login' to setup account.」;③結束碼 3、錯誤輸出含「(ResourceNotFound)」;④錯誤輸出「The command requires the extension application-insights.」;⑤錯誤輸出「'app-insights' is misspelled or not recognized by the system.」;⑥錯誤輸出含「(AuthorizationFailed)」而且資源路徑裡有 `extension-rg` 字樣;⑦az 自己再開一個子程序、兩個都睡超過單次逾時;⑧az 輸出「not json」;⑨az 回一列 [-1, 0];⑩az 回 [3, 5];⑪az 回 [true, 0];⑫az 回 [0, 0] 且 24 小時查詢回 [0, 0];⑬az 結束碼 1、錯誤輸出「BadArgumentError: x」;⑭az 輸出 `{"tables": []}` | 全部結束碼 2、收據沒新增;①含「沒有 Azure 命令列工具」;②含「az login」;③含「找不到 Application Insights 資源」;④⑤含「az extension add --name application-insights」;⑥含「沒有讀取權限」、不含「az extension add」;⑦含「逾時」、指令結束後那兩個程序都不在了;⑧到⑪與⑭含「輸出不是預期的形狀」;⑫含「一天內沒有任何請求紀錄」與「背景工作」;⑬含「BadArgumentError」 | 實測 2026-12-12:資源名寫錯回結束碼 3 與 ResourceNotFound、查詢式錯回 BadArgumentError;審查席同日實測沒裝擴充套件的兩種錯誤句;使用者 2026-12-12 照建議(沒接算驗不了) |
| S7 | 過了寬限。A:叢集內 prometheus 項、query=`sum by (job) (increase(x_total{a="訂單"}[$window]))`、min_value 預設、基準 14:00:00、14:01:15.9 finish、假伺服器回 scalar 值 "12"。B:同 A 但回一筆 vector 值 "1"。C:代管 endpoint=`https://x.prometheus.monitor.azure.com/`、權杖指令輸出 40 個字元的假權杖後面跟一個換行、假伺服器回 scalar "5"。D:同一個目標兩個代管項 | A、B、C 這一項通過、checks 含「觀測:Prometheus」;A 假伺服器收到的 `query` 參數解碼後是 `sum by (job) (increase(x_total{a="訂單"}[75s]))`;A 有對清單的 service、port、namespace 做接埠,請求沒有 Authorization 標頭;C 的請求路徑是 `/api/v1/query`(沒有連續兩個斜線)、標頭是 `Authorization: Bearer <那 40 個字元>`(沒有換行)、權杖指令的 `--resource` 是 `https://prometheus.monitor.azure.com`、整段輸出不含那 40 個字元;D 權杖指令只跑一次 | 本篇〈Prometheus 怎麼查、怎麼判〉;代管 Prometheus 查詢文件;審查席 2026-12-12 實測權杖輸出結尾帶換行、未編碼的網址被標準函式庫拒絕 |
| S8 | 沒另外寫的過了寬限。①回 scalar "0";②min_value=10、回 "9.5";③回空 vector;④連線被拒;⑤HTTP 500;⑥回 `{"status":"error"}`;⑦回兩筆 vector;⑧回 "NaN";⑨回 "+Inf";⑩接埠起不來;⑪權杖指令結束碼 1、錯誤輸出含「az login」;⑫回的不是 JSON;⑬`resultType`=`matrix`;⑭vector 元素沒有 `value`;⑮`value` 第二個元素是數字 12 不是字串;⑯回的 JSON 頂層是陣列;⑰權杖指令輸出 `a b`;⑱HTTP 422;⑲還在寬限內(observe 60、寬限 180、已過 65 秒)回空 vector;⑳同⑲的時間、回 "0";㉑回 "1_0";㉒回全形的 "１２" | ①②結束碼 1、收據 result=fail、輸出含數字與門檻;③到⑱與㉑結束碼 2、收據沒新增,③含「沒有回任何資料」與「抓取間隔」,⑤含「500」,⑦含「用 sum() 包起來」,⑪含「az login」,⑰含「權杖不是預期的形狀」且不含 `a b`,⑱含「422」,⑧⑨⑬到⑯與㉑㉒含「回應不是預期的形狀」(㉒也是結束碼 2、收據沒新增);⑲⑳結束碼 3、收據沒新增、輸出含「還要等 175 秒」 | 本篇〈Prometheus 怎麼查、怎麼判〉;〈審計修正紀錄〉r1(查不到資料改成先等、過寬限算驗不了) |
| S9 | 目標有一條佇列(觀察期間送入 +5、處理 +5)、一個 app-insights 項、一個 prometheus 項,過了寬限。A:az 回 [40, 0]、prometheus 回 "3"。B:az 回 [40, 30]、prometheus 回 "3"。C:az 錯誤輸出含「az login」、prometheus 回 "0"。D:az 錯誤輸出含「az login」、prometheus 回 "3"。E:az 睡超過單次逾時、prometheus 回 "3"。F:把判讀 Application Insights 輸出的函式換成會丟 RuntimeError 的,prometheus 回 "3"。G:總時限在做第一個觀測項之前就只剩 1 秒 | A:結束碼 0、checks 同時含佇列兩項與兩個觀測項。B:結束碼 1。C:結束碼 1、輸出同時有 az login 的說明與 Prometheus 沒過的說明。D:結束碼 2、收據沒新增、假伺服器有收到 Prometheus 的請求。E:結束碼 2、輸出含「逾時」、假伺服器有收到 Prometheus 的請求。F:結束碼 2、輸出含「內部錯誤」與「RuntimeError」、假伺服器有收到 Prometheus 的請求。G:結束碼 2、輸出含兩次「時間不夠」、沒有呼叫 az、假伺服器沒有收到請求 | 第一批〈驗收指令怎麼判〉結果怎麼合;使用者 2026-12-11「應該會一起收集判讀吧」;〈審計修正紀錄〉r1 |
| S10 | 整段上限設 2 秒。A:假伺服器每 0.5 秒送一個標頭位元組。B:假伺服器送完標頭後每 0.5 秒送一個本文位元組。C:本文上限 1000、假伺服器回 2000 位元組。D:假伺服器回 302 指到另一個會記錄來訪的位址。E:環境變數 HTTP_PROXY 指到一個會記錄來訪的位址,目標是 127.0.0.1 的假伺服器回 200,指定不走代理。F:同 E 的環境變數,目標是 `http://example.invalid/x`,指定照環境變數。G:執行中把整段上限常數從 2 改成 1,假伺服器 1.5 秒後才回 | A、B:3 秒內回來、分類是失敗、說明含「逾時」。C:分類失敗、說明含「過大」。D:分類失敗、另一個位址沒有被連。E:分類成功、代理位址沒有被連。F:代理位址有收到這個請求。G:2 秒內回來、分類失敗 | 第一批〈實務隱患〉已知限制(標頭慢送不受上限管)與它的 REVISIT;第一批代碼審第三輪實測;〈審計修正紀錄〉r1(代管要走代理) |
| S12 | 消費專案裡下一次 `kubectl apply`、收工鉤子擋下 | 擋下原因裡 `finish` 那一行含「有宣告佇列或觀測項的目標才需要」 | 本篇範圍 2;〈審計修正紀錄〉r1 |

## 要人裁

四項都已裁定(使用者 2026-12-12:「第二批照建議實作」,對象是下面四項的起草者建議):

1. **收工時比叢集上 Deployment 的版本前後差當保底:做最小版**——回合開始記一次、收工再讀一次,有變而沒有收據就當成一筆待驗收;連不上叢集就照舊只靠讀指令。改的是收工鉤子,另開一份計劃做(見〈不做〉)。
2. **清單沒列的 Deployment 被部署時,要另一張指名它的收據**(只驗就緒也行)。同上,另開計劃。
3. **清單有宣告而 Application Insights 查不到資料(沒接、資源名或角色名寫錯)算「驗不了」**,印怎麼接;清單沒宣告就照第一批只驗就緒並提醒補清單(S6 管有宣告而查不到的,S11 管沒宣告的)。
4. **失敗比例預設門檻是一半、大於才算沒過,不跟部署前比**(S4)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 預設觀測來源用 Application Insights、Prometheus 可選並一起判 | 使用者裁定 | 使用者 2026-12-11:「我也猜是Application Insights，如果可以我們就用這個來當預設」「Prometheus跟Application Insights應該會一起收集判讀吧」 |
| 用命令列查 Application Insights | Azure 命令列工具有查詢子指令;資料表在應用程式資源下叫 requests、dependencies、exceptions | https://learn.microsoft.com/azure/azure-monitor/app/data-model |
| 有取樣時筆數用加權後的數字 | 取樣開啟時每筆紀錄帶它代表的筆數欄位,直接數列數會低估 | https://learn.microsoft.com/en-us/azure/azure-monitor/essentials/app-insights-metrics |
| 查不到請求時提示「背景工作要自己加」 | 沒有 HTTP 入口的背景服務用內建儀器不會產生請求紀錄;角色名來自服務命名空間加服務名 | https://learn.microsoft.com/azure/azure-monitor/app/worker-service ;https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-enable |
| 代管 Prometheus 用權杖打查詢網址 | 代管 Prometheus 沒有命令列查詢子指令,官方做法是拿權杖打工作區的查詢端點 | https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/prometheus-api-promql |
| 資料還沒到齊先回「還不能判」、預設延遲寬限 180 秒 | 官方文件:記錄資料從產生到查得到有延遲,平台處理本身不到 10 秒,但應用程式端批次上傳與管線各段加起來是分鐘級;文件的不同語言版本給的平均值不一致(一版寫 20 秒到 3 分鐘),所以取 3 分鐘當預設、實驗後校正 | https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-ingestion-time |
| 預設排除健康檢查路徑的請求 | 官方文件把「濾掉健康檢查遙測」列為常見需求,範例濾的是健康、就緒、存活端點;沒濾的專案這些請求會記成成功的請求 | https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-filter |
| Prometheus 查不到資料先等、過寬限算驗不了;建議觀察秒數是抓取間隔四倍以上 | increase 與 rate 要視窗內至少兩個樣本;業界建議視窗至少是抓取間隔的四倍(Grafana 的自動視窗變數也是取四倍) | https://www.robustperception.io/what-range-should-i-use-with-rate/ ;https://grafana.com/blog/2020/09/28/new-in-grafana-7.2-__rate_interval-for-prometheus-rate-queries-that-just-work/ |
| Prometheus 即時查詢的網址與回應形狀 | 官方介面文件:`/api/v1/query`,回 `status`、`data.resultType`、`data.result`,樣本值是「時間、字串」兩個元素 | https://prometheus.io/docs/prometheus/latest/querying/api/ |
| 整段時間上限用背景執行緒加等待 | 標準函式庫的逾時只管單次收發(第一批實測可拖到一百多秒);高階請求介面拿不到連線物件 | 第一批 [[Projects/部署後驗收_計劃]]〈實務隱患〉已知限制;https://docs.python.org/3/library/socket.html#socket-timeouts |
| 多來源各判、取最嚴重、判不出不當成功 | Argo Rollouts 分析範本多指標來源的合併方式 | https://argo-rollouts.readthedocs.io/en/stable/features/analysis |
| 流水線綠不取代驗收 | Azure Pipelines 的 Kubernetes 部署任務等的是物件穩定 | https://learn.microsoft.com/en-us/azure/devops/pipelines/tasks/reference/kubernetes-manifest-v1 |
| 流水線連 AKS 用 Azure Resource Manager 型的服務連線 | 官方建議;私有叢集或停用本機帳號時只有這種可行 | https://devblogs.microsoft.com/devops/service-connection-guidance-for-aks-customers-using-kubernetes-tasks/ |

## 實務隱患

- 對外送出:這批對外只送「查詢」——查詢式、觀察窗時間、Azure 身分的權杖;不寫入任何資料。權杖只送到清單 `endpoint` 寫的那台主機,而清單驗格式時只收主機名結尾是 `.prometheus.monitor.azure.com` 的 https 網址、不跟轉址(這個網域底下任何人都能開工作區,所以擋的是打錯字與亂填,不是刻意把清單改成別人工作區的人——那在單人威脅模型之外);叢集內 Prometheus 的請求只打本機接埠、不帶權杖。Application Insights 的查詢由 Azure 命令列自己送,Lumos 不經手權杖。清單裡的查詢式會原樣送給 Prometheus,清單是專案自己的檔、照 Lumos 的單人威脅模型不另外過濾,但組指令一律用參數陣列、不經殼層。
- 已排除:不可逆:全程只查詢、不改叢集也不改 Azure 資源;收據與基準在本機快取,刪掉就回到沒驗過。
- 已排除:金流:不碰付款與帳務。
- 守衛面:觀測項沒過或驗不了時不寫通過收據,收工擋會照第一批的規則擋(同一批只擋一次、有放棄指令)。誤擋風險主要來自資料延遲與門檻;兩個都能在清單調,而且只有專案自己在清單寫了觀測項才會生效。
- 誤判風險:請求筆數看的是整個角色名,不分新舊版本;滾動更新期間舊版還在處理請求時,新版壞了也可能過(第一批的佇列檢查有同樣限制)。第一批已先確認部署完成(舊副本走光)才記基準,所以基準記下時舊副本已經不在;觀察窗內才又部署的,基準的版本註記會對不上、`finish` 回「還不能判」要求重跑 `start`。
- 效能:`finish` 每個 Application Insights 觀測項一到兩次 Azure 命令列呼叫(實測一次約 2 到 5 秒),每個 Prometheus 項一次查詢(代管的整次驗收多一次拿權杖);一個目標最多 8 項,正常情況 8 項約 40 秒,加上第一批原有的叢集查詢仍在一段總時限 90 秒內。呼叫變慢時靠兩道收尾:單次逾時只讓那一項驗不了,總時限剩不到 5 秒時後面的項記「時間不夠」;兩種都不寫收據,重跑 `finish` 即可。
- 寬限內不判失敗的代價:部署後服務真的整個壞掉(每筆請求都失敗)時,要等到觀察秒數加延遲寬限(預設 4 分鐘)才判得出沒過;換來的是資料還沒到齊時不會把好的部署判成壞的、讓 agent 去退版。
- 時鐘偏差:觀察窗用執行驗收那台機器的時鐘,遙測的時間是服務那邊寫的;兩邊差幾十秒時,窗邊上的請求會被多算或少算。有延遲寬限與重跑可以補,不另外處理。
- 資源:被放棄的讀取執行緒在驗收指令結束前可能還握著一條連線;指令是一次性的,結束時一起釋放。
- 還沒查到:Azure DevOps 環境核可與檢查的坑、佇列消費者怎麼讓每筆訊息變成一筆請求紀錄;走實驗時補。
- Application Insights 的資料延遲沒有保證上限,「延遲寬限」設太短會把正常部署判成沒過,設太長會讓真的沒流量的部署等很久才被判出來。
REVISIT:2027-02-28 實驗專案走完後,用實測的資料延遲分布校正延遲寬限的預設值(現在的 180 秒取自官方文件其中一版寫的平均上限 3 分鐘,各版本數字不一致,見〈依據來源〉)。
- 已知不處理的小事:同一個目標裡兩個觀測項寫了一樣的資源與角色名時各查各的、不合併(最多 8 項,多查幾次在時限內);代管 Prometheus 的查詢式編碼後放在網址裡,很長的中文查詢式可能被對方拒絕,照「驗不了」印狀態碼;一個帳號有多個租戶時權杖用 Azure 命令列目前的租戶,不對就由人切換後重跑;官方文件示範拿權杖用的是應用程式身分,這裡用的是登入者自己的身分,能不能查要看那個人有沒有工作區的讀取角色,實驗走一遍時確認。
- 到職後公司實際用哪一套觀測、流水線長什麼樣,可能跟實驗不同;這批的預設值到職後要校正一次。

## 回退

- 單一專案不想用:清單不寫 `observe` 就完全是第一批的行為。
- 整批拿掉:還原這批的提交。**還原前先確認沒有消費專案的清單還寫著 `observe`**——第一批的清單檢查不認得的欄位是直接略過的,還原後這些清單會被當成「只有就緒與佇列要驗」,照樣發通過收據,等於觀測這道檢查不出聲地消失。還原時在提交訊息與守檔筆記寫明這件事;收據與基準檔的格式沒有變,不用清。

## 審計修正紀錄

- r1(2026-12-12,四席):36 條/blocking 15/計劃的判讀在資料延遲、健康檢查請求、時區、查詢式編碼與代理五處照字面做會判錯,全部折入;席報告在 `governance/review-reports/部署後驗收第二批/`。
- r1 折入重點(修前先查世界,來源在〈依據來源〉):
  - PRIOR-ART:Prometheus 視窗——業界建議視窗至少是抓取間隔四倍、increase 要兩個樣本;採用:查不到資料改成寬限內先等、過寬限算驗不了(跟「Application Insights 查不到算驗不了」的裁定同一個方向),拿掉原本「不給寬限」那條。
  - PRIOR-ART:健康檢查請求——官方文件建議在應用程式端濾掉;不能假設專案都濾了,所以驗收這邊預設在查詢式排除常見路徑,清單可改。不加這個欄位的最小解(只寫進文件)不夠:預設值下最主要的情境(服務壞了但健康檢查照過)會被判通過。
  - PRIOR-ART:資料延遲——官方文件各版本數字不一,取 3 分鐘當預設;失敗比例與筆數不足在寬限內一律先回「還不能判」。
  - 其餘:時間參數釘成帶偏移的世界協調時間;查詢式做網址編碼;權杖去頭尾空白並驗形狀;代管走環境代理、連本機不走;Azure 命令列共用開程序底層、失敗只算那一項;一個目標合計最多 8 項、時間不夠時明講;回應形狀列全、沒預料到的例外算那一項驗不了;少裝擴充套件改比對實測到的兩種錯誤句、不設環境變數;沒請求的提示改成觀測專用的字;欄位字元規則寫明 ASCII 與整串比對、補 Kubernetes 名稱與埠的檢查;回退補「清單還寫著觀測項時還原會不出聲失效」;範圍補說明同步與鉤子那一句字;依據來源補五列。
