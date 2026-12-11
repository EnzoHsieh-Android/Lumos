# 部署後驗收:真叢集實跑紀錄(2026-12-11)

目的:自動測試用的是假 kubectl 與假管理介面,這一份拿真的 AKS、真的 RabbitMQ 與 KEDA 跑同一支指令,看有沒有假環境測不到的落差。

## 環境

- AKS(japaneast,Kubernetes v1.36.6,一台 arm64 節點),開 KEDA 附加元件。
- RabbitMQ 4(StatefulSet、管理介面 15672)、訂單 worker(Deployment `order-worker`)、ScaledObject(佇列長度 20 擴一台、最多 5 台)。
- 驗收清單:叢集代號 `dvlab`、namespace `dev`、`production: false`、觀察 30 秒、宣告佇列 `orders`。
- 驗收指令版本:分支 `k8s-deploy-verify` 工作樹(第一批提交 5a2a2e28b 之後)。
- 跑完整組資源已刪。

## 結果

| 情境 | 叢集表面狀態 | 驗收輸出(逐字) | 結束碼 | 跟預期 |
|---|---|---|---|---|
| 正常(v1),送 100 筆 | worker 1→4 台,全 Running | `✓ 驗收通過:dvlab/dev(部署完成、擴展規則就緒、佇列有人接、觀察期間有被處理)` | 0 | 一致 |
| 換版滾動到一半就跑 start | 新版 2/4 | `order-worker:部署還在進行(新版 2/4、可用 3、總數 5)` | 3 | 一致 |
| 觀察時間沒到就跑 finish | — | `還不能判:觀察時間未到,還要等 27 秒再跑 finish` | 3 | 一致 |
| 佇列名打錯的 v2,送 60 筆 | 4 個 Pod 全 1/1 Running | `✗ 佇列 orders 有新訊息進來但沒有被處理(送入 +60、處理 +0);…` `驗收沒過。可以退版,回報裡要寫明退了什麼` `叢集跟 repo 不一致:不要收進 repo、先問人。有差異的資源:deployment/order-worker` | 1 | 一致 |
| 連線密碼錯(沒人接),不送訊息 | 4 個 Pod 全 1/1 Running(程式在重試連線) | `✗ 佇列 orders 沒有人接(消費者 0)` `✗ orders 有 60 筆積壓、觀察期間沒有被處理` | 1 | 一致 |
| 最少 0 台、已縮到零、沒流量 | Deployment 0/0,ScaledObject Ready | `✗ 觀察期間沒有流量。送一筆測試訊息到 orders(…),等 30 秒再跑一次 finish(不用重跑 start)` | 1 | 一致 |
| 同上,送 40 筆後 6 秒再跑 finish | 0→4 台擴展中(2/4 可用) | `提醒:佇列 orders 消化速度跟不上(送入 +40、處理 +3)` `✓ 驗收通過:…` | 0 | 一致 |

## 假環境測不到、這次才看到的

- **KEDA 剛部署的前幾十秒規則是「沒就緒」**:RabbitMQ 還沒開始收連線時,ScaledObject 的 Ready 是 False(訊息 `error establishing connection to RabbitMQ … connection refused`),約 40 秒內自己轉好。另開一個全新的 namespace、部署完每 8 秒跑一次 start 實測:前三次(0、8、16 秒)都是結束碼 1,印 `✗ 擴展規則 order-worker 沒就緒:… connection refused` 與「驗收沒過。可以退版」,第 24 秒起正常。計劃〈實務隱患〉原本就寫了「剛建好會先判一次沒過,重跑就蓋過」,判定沒改;只在那一行原因後面加一句「剛部署完的話 30 秒後重跑 start 確認」,免得代理照字面把沒問題的部署退掉。
- **手動 `kubectl set env` 之後漂移比對被 API 伺服器拒絕**:同一個環境變數叢集上是直接值、repo 裡是引用 Secret,伺服器端試算合併時回 `may not be specified when value is not empty`。驗收指令印 `漂移比對失敗:kubectl diff -k …:<伺服器原話>`,結束碼不受影響(照設計只回報)。
- **擴展中不算「部署還在進行」**:從 0 擴到 4、只有 2 台可用時 finish 直接判通過。版本沒變、已有 Pod 在處理訊息,判通過合理;「還在進行」只針對換版。
- **只差副本數的提醒每次都出現**:有自動擴縮的目標,repo 裡寫了 `replicas: 1`,每次驗收都印那句建議。內容正確,但會變成固定雜訊。

## 鉤子與收工擋的端到端(真 kubectl、真的家目錄快取、手送事件給鉤子)

| 步驟 | 結果 |
|---|---|
| `kubectl apply -k k8s/overlays/aks`(環境變數指到獨立的 kubeconfig)後送工具呼叫後事件 | 記一筆:叢集 dvlab、namespace dev(從 kustomize 組出的內容讀到)、Deployment order-worker;鉤子 0.17 秒 |
| `kubectl -n dev rollout restart deploy/order-worker && kubectl get pods -n dev` | 記第二筆,同一組 |
| `kubectl get pods -A` | 不記,0.05 秒 |
| 收工 | 擋下;原因列 dvlab/dev 兩個編號與 start、finish 兩行指令;1.27 秒 |
| 照抄那兩行跑(中間用 `kubectl exec` 進 RabbitMQ 送一筆測試訊息;worker 當時縮在 0 台) | start 結束碼 3、finish 結束碼 0 通過 |
| 再收工(同回合、新回合各一次) | 都不出聲 |
| `KUBECONFIG=<路徑> kubectl delete namespace dev2 --wait=false` | 記一筆 dvlab/dev2,帶下 KUBECONFIG 的值 |
| 收工 | 擋下;兩行指令都以 `KUBECONFIG=<路徑> ` 開頭 |
| 放棄,理由一個字 | 拒收、結束碼 2 |
| 放棄,理由寫明整個刪掉 | `已放棄:dvlab/dev2(編號 …)`;再收工不出聲 |

- 看到的一個小地方:目標以前驗過(收據不分會談)、這次還沒驗時,擋下原因會多一行「驗收之後又部署了,要重驗」。字面沒錯,但對第一次在這個會談部署的代理有點突兀。
- 沒在真的 Claude Code 會談裡跑(事件是照量測過的欄位手送的);記帳那一步在這個臨時 repo 沒有治理帳可寫。

## 沒做的

- 正式環境(`production` 預設值)的提示語沒有在真叢集跑。
- 驗不了的那幾類(連不上、憑證過期)沒有在真叢集造。
