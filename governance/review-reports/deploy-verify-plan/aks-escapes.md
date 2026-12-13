# 部署後驗收計劃:r2 放行後 AKS 實測抓到的四條(2026-12-10)

場地:AKS 叢集一個節點池(Standard_B2pls_v2,自動擴展 1–2 台)、KEDA 外掛;實驗場地的 RabbitMQ、worker、擴展規則照原設定搬上去,映像檔放在 ACR。

1. 只改副本數、Pod 排不進節點:空殼部署 2 副本各要 400m CPU,第二個 Pod Unschedulable,自動擴展約 2 分鐘開好第二台(t+126s 兩個都可用)。再擴到 8 副本(節點已達上限),每 15 秒記一次,約 4 分鐘內 Progressing 原因一直是 NewReplicaSetAvailable,事件寫 `pod didn't trigger scale-up: 1 max node group size reached`。改範本觸發換版後 65 秒出現 ProgressDeadlineExceeded(progressDeadlineSeconds 調成 60)。→ 計劃原判法對「只改副本數」會永遠回 3。
2. generation 被擴容推動:`kubectl scale` 後 generation 4→5、`deployment.kubernetes.io/revision` 仍是 2。重演事故(升級成佇列名打錯的 v2,送 40 筆)時,觀察的 60 秒內 KEDA 把副本從 4 擴到 5,generation 5→6。→ 計劃原寫「generation 變了就回 3 要求重跑 start」,事故會永遠判不出沒過。
3. 死信佇列:worker 正常時 orders.dlq consumers=0、沒有 message_stats。→ 清單若列它,「佇列有人接」永遠不過。
4. 漂移誤報:叢集是 v2、repo 是 v1 時 `kubectl diff -k` rc=1,差異含 image v2→v1(真漂移)以及 replicas 5→1、generation(擴展規則造成)。→ 有擴展規則的工作負載每次驗收都會被報漂移。

同場也確認計劃判法的正面結果:事故當下部署完成四條件全過、擴展規則 Ready 且 `status.hpaName=keda-hpa-order-worker`、port-forward 印 `Forwarding from 127.0.0.1:<埠>`;orders 送入 +40、處理 +0、consumers 0,S1 與 S2 都會判沒過。`kubectl config view --minify -o json` 在本機讀到 current-context。
