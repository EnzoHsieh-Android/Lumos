# deploy-verify-plan r2 收貨紀錄

preflight-4: ran(首輪 r1 已跑;本輪照手冊只做機械排乾:refcheck、prose-lint、pitfalls --check)

## r2 收貨(2026-12-10)

四席全數交回後一次存檔;通才與邊界兩席的格式問題(首行寫 blocker 並在結尾更正、單項寫 `severity: clean(此項)`)由該席本人重交,編排者沒改他們的字;四份都過 report-normalize。refcheck 四席引的檔與行都對得上。seat-check 各標一份派工材料「沒提到」,只觀測不擋。git reflog 只有編排者自己的 amend,席位沒動工作樹。

編號:正確性 c1–c17、邊界 b1–b14(第 15 項是「無 finding」)、通才 g1–g11、架構對齊 a1–a5,共 47 條;blocking 15(正確性 5、邊界 3、通才 6、架構對齊 1,來源是各席總結句)。

### 機械重現(quote-check 錨不到的引句)

五句都是引句裡有巢狀「」,quote-check 在內層引號處截斷成不到 10 字。改用完整原句在凍結快照 r2-snapshot.md 做字面比對(`grep -cF`):

| 席 | 條目 | 完整原句 | 命令輸出 | 判定 |
|---|---|---|---|---|
| 邊界 | b3 | 「未定」要同叢集代號任一 namespace 一張 | 1 | HIT |
| 邊界 | b2 | 逾時(10 秒)記「未定」 | 1 | HIT |
| 正確性 | c3 | 「全部」要清單裡那個叢集代號的每個 namespace 都對到 | 1 | HIT |
| 通才 | g2 | 「未定」要同叢集代號任一 namespace 一張 | 1 | HIT |
| 通才 | g6 | 驗收只做「部署完成」(namespace 裡全部 Deployment 與 StatefulSet) | 1 | HIT |

refuted:無。

### 編排者自查(佐證通道)

| 項目 | 命令/做法 | 結果 |
|---|---|---|
| 鉤子裡的 `--dry-run=client` 會不會連叢集(b3 c5) | 兩席各自在本機實測,離線時報 `failed to download openapi` | HIT:採信;鉤子改成只跑 `config view` 與 `kustomize` |
| KEDA HPA 名可改(c12) | 讀 KEDA 原始碼 ScaledObject 狀態型別 | HIT:有 `hpaName` 欄 |
| `rollout restart -A` 不合法(c9 b7) | 兩席實測回 `unknown shorthand flag: 'A'` | HIT:範例改成 `kubectl delete pods -l app=worker -A` |
| 存活清單是依事件還是依鉤子名(c17) | 讀主程式寫死列舉的存活清單 | 依鉤子名;計劃改寫成「加一行這支鉤子」,合併與清理對事件名是泛用迴圈 |
| 映像檔拉不到時建立指令回報什麼(c1 的卡住分類) | AKS 實測 `kubectl create deployment` 指向拉不到的映像檔 | 指令成功、Pod 停在 ErrImagePull、可用副本欄位不存在 |

### 分組與去向

| 組(根因) | 條目 | 去向 |
|---|---|---|
| 判不出部署到哪裡時放得太寬(「未定」「全部」、放棄怎麼指名) | b3 g2 c3 c16 b12 | 折:指名綁定 `--pending`;「全部」沒清單或沒列那個叢集時當「未定」;放棄可指名編號(S14、S16) |
| 鉤子連叢集、時限與漏記 | b2 c5 a3 g3 | 折:鉤子只跑本機的 `config view` 與 `kustomize`;總預算照 `_inner_budget`;判好一筆就寫一筆;預算用完記「未定」(S29) |
| 批指紋漏「沒過後又部署」、舊收據誤導 | b1 c2 | 折:批指紋含組內最新待驗收時刻;有效收據只算 start 不早於它的(S11) |
| 擋滿或去重放行後,使用者看不到沒過 | g5 | 折:放行時有沒對到的組就輸出 systemMessage(S28);〈不做〉寫明不比對回報文字 |
| start 在滾動中回 1、start 記基準的結束碼 | c1 b9 c10 | 折:還在進行回 3、卡住(含 Pod 等待原因)回 1 寫收據;記基準回 3(S5、S19) |
| kubectl 失敗與資源不存在、多佇列與結束碼優先、新環境 404、https | c4 b10 g8 | 折:連不上與沒權限回 2;宣告的資源或佇列不存在回 1;優先序 1>2>3>0;只有部分佇列沒流量不算沒過;https 與前綴列進〈不做〉(S3、S27) |
| 基準生命週期 | b8 | 折:沒會談用 nosession 當鍵;超過 30 分鐘或 generation 變了回 3(S19) |
| 指令辨識:前綴、全域旗標、動詞、試跑值、help、變數、use-context 在後、範例錯 | g1 b4 b5 b6 c7 c8 c9 b7 | 折:名詞〈執行檔辨識〉〈部署指令〉;變數與指令替換、後段 use-context、`bash -c` 類記「未定」;`delete namespace` 取參數(S9、S10) |
| 拉取式消費者的處理數 | b11 | 折:處理數加 get_no_ack;處理增量 > 0 時不判消費者 0(S2、S17) |
| 沒清單時驗整個 namespace | g6 c15 | 折:`--workload` 縮範圍,擋下訊息帶從指令讀出的名字;StatefulSet partition 另判(S13、S5) |
| 漂移只在 finish 做 | c11 | 折:在寫收據的那一段做(S15) |
| 清單欄位缺口、HPA 名、observe_seconds 型別與邊界 | c12 b14 | 折:欄位表補齊必填與 Secret 的 namespace;HPA 名讀 `status.hpaName`;S20 補 9、10、600、601、"60"、true(S4、S20) |
| 收工端與驗收端找 repo | c13 | 折:收工用待驗收記的 repo 根;驗收加 `--repo`(S30) |
| 待驗收檔併發、長度、快取目錄層數與保存 | g9 c14 b13 a1 c17 | 折:放棄只附加一行;原始指令截到 1000 字;單層 `~/.cache/lumos/deploy-verify/`、檔名以會談開頭、沿用既有快取函式與 7 天清理 |
| 切段複本範圍與守衛 | g4 c6 a2 | 折:複本是 `_Normalizer` 與依賴閉包,守衛加「恰好一個定義」;cd 只追字面 `cd <路徑>`(S26) |
| 預篩順序、存活清單說法 | c17 | 折:預篩排在任何寫檔與存活事件之前(S23);登記點改成依鉤子名加一行 |
| 放棄與擋下共用閘名 | a4 | 折:擋下用 `deploy-stop`,放棄用 `deploy-verify`(S24) |
| lands_in 只有一篇、範圍 4 落點 | a5 | 折:lands_in 補時限表、Codex、主程式存活清單、信任邊界、繞閘的家;範圍 4 留在新節點,在繞閘節點補一行連結 |
| 子代理收尾與背景子代理 | g10 | 折:〈實務隱患〉守衛面寫明子代理自己收尾與背景子代理不受收工擋;session_id 照原 REVISIT 實測 |
| 擴展規則哪一段做、gate 設定沒條款 | g11 | 折:擴展規則 start 與 finish 都做(S4);gate warn/off 進 S28;試跑帶 context 的問題因鉤子不再試跑而消失 |
| 稀疏流量正式環境只能等或放棄 | g7 | 放行:使用者已裁「沒流量算沒過」與「正式環境不送測試訊息」;第一個 REVISIT 看放棄次數,誤擋多過真擋就調判準 |

## 先查世界(r2)

PRIOR-ART:判不出部署到哪裡怎麼辦——查「AI agent kubectl guard allowlist unknown command」;opskit-guard 對沒列到的寫入一律擋、要人確認;allowlisted read-only agent actions 模式把清單外的動作一律當危險;最小權限做法(kodekloud 的 RBAC least privilege)是預設拒絕、明確授權。採用「判不出就要明確指名」(`--pending`),不採「同叢集任一收據就放行」的寬鬆猜法。來源:https://github.com/runopskit/opskit-guard ;https://sysdesign-wiki.pages.dev/patterns/allowlisted-read-only-agent-actions/ ;https://notes.kodekloud.com/docs/Certified-Kubernetes-Security-Specialist-CKS/System-Hardening/Least-Privilege-Principle ;https://kubernetes.io/docs/concepts/security/rbac-good-practices
方向:對 — 判讀這組(部署指令判讀與 namespace 判定)連續兩輪有 major,但兩輪的洞都是「判不出時往放行那邊猜」,業界同類守衛都用白名單加預設拒絕,不改用 RBAC 或稽核紀錄另起爐灶;改的是判不出時的處理,方向不換。來源同上兩個網址。
PRIOR-ART:鉤子能不能跑試跑——兩席實測 `kubectl apply --dry-run=client` 離線時下載 openapi 失敗;kubectl 官方 `kubectl kustomize` 只在本機組出結果。採用本機組出加讀檔掃 namespace,排除鉤子裡任何連 API 伺服器的指令。來源:https://kubernetes.io/docs/reference/kubectl/generated/kubectl_kustomize/
PRIOR-ART:滾動中與卡住怎麼分——kubectl rollout status 本身是等待,只有進度逾期算失敗;K8s 文件列出 ImagePullBackOff、CrashLoopBackOff 這類等待原因;AKS 實測映像檔拉不到時建立指令照樣成功。採用「進行中回 3、卡住回 1」。來源:https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_status/ ;https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/
PRIOR-ART:放行後怎麼讓使用者知道——Claude Code 鉤子文件共用輸出欄位 systemMessage 是「顯示給使用者的警告訊息」;收工事件那段沒逐字寫,計劃加 REVISIT 實測。來源:https://code.claude.com/docs/en/hooks
PRIOR-ART:拉取式消費者的計數——RabbitMQ 管理介面統計說明:get_no_ack 是不確認的拉取數,deliver_get 是四種投遞的總和。採用 ack 加 deliver_no_ack 加 get_no_ack。來源:https://cdn.jsdelivr.net/gh/rabbitmq/rabbitmq-management@v3.7.9/priv/www/doc/stats.html
PRIOR-ART:HPA 名——KEDA 原始碼 ScaledObject 狀態型別有 hpaName。來源:https://github.com/kedacore/keda/blob/main/apis/keda/v1alpha1/scaledobject_types.go

## 新機制與不加它的最小解為什麼不夠

寫在計劃〈審計修正紀錄〉r2 第二行:給使用者的提示、指名綁定、`--workload`、`--repo`、結束碼 3 的新含義、閘名分開,各附一句最小解為什麼不夠。

## 折入後鏡像核對(r2)

派一個 sonnet 代理只看本輪計劃差異、凍結快照、四席報告與本檔去向表:20 組「折」都找得到改動,凍結版被改掉的舊說法沒有殘留;另抓 14 條不一致(major 2:S19 預期值把剩餘秒數算成 35、S3 死信佇列例子沒寫消費者數會被「佇列有人接」判沒過),已全部改進計劃——S19 改回 30 秒;S3 的死信佇列寫明 consumers=1;S16 與「全部」那點補「namespaces 空也當未定」與收據時刻規則,`-A` 動到清單沒列的 namespace 明寫不另要求;S14 寫明「全部」「未定」只能用 `--pending`;S10 補 `bash -c`、後段與前段 `use-context`、字面與非字面 `cd`、`KUBECONFIG=` 六個案例;S5 補 StatefulSet partition 判法與案例;待驗收單行改成依 UTF-8 位元組截到 3500 內(S29 補案例);S27 E 補送入增量;「記一筆」統一成每個呼叫每個 {叢集代號、namespace} 一筆;S23 限定工具呼叫後與失敗後事件;`config view` 遇指定 context 改帶 `--context`;S17 A 改 minReplicaCount=1 隔離驗「處理增量 > 0 不判消費者 0」;`certificate approve|deny` 寫法統一、依據來源閘名那列更新;「部署跟 start 要分兩次呼叫」補偵測條件(待驗收標「同呼叫含 start」)與 S11 案例 E。
