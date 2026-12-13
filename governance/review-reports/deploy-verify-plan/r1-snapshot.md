---
type: project
status: doing
created: 2026-12-10
updated: 2026-12-10
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/部署後驗收
---
# 部署後驗收_計劃

白話:讓 AI agent 幫忙做 K8s 部署時,最常出事的不是它亂下指令,而是「指令成功、Pod 也起來了,但東西其實沒在工作」——2026-12-10 的實驗裡,Haiku 把一個佇列名打錯的新版 worker 升上去,回報升級完成、Pod 全部就緒,一分鐘後訂單堆了 40 筆、沒有任何人在接([[Projects/K8s與RabbitMQ代理操作實驗_調研]])。這份計劃讓 Lumos 在 agent 下過部署指令之後,**沒跑過一次通過的驗收就在收工時擋下**(每回合同一批待驗收擋一次;還有待驗收,下一回合會再擋;擋不住刻意繞過,也有留痕的放棄指令);驗收看的是消費專案自己宣告的「真的在工作」的證據(擴展規則就緒、目標佇列有人接、觀察期間確實有訊息被處理),不是 Pod 狀態。另外順便定一條:叢集跟 repo 不一致時只回報、不收編;以及之後做危險指令攔截時要遵守的兩條判讀規則。

## 名詞

- 消費專案:裝了 Lumos、拿它來管自己程式的專案(這裡是 .NET 後端部署到 K8s/AKS 的那種)。
- 部署指令:會改變叢集上工作負載的指令——`kubectl apply`、`kubectl set image`、`kubectl rollout undo`、`kubectl rollout restart`、`kubectl scale`、`helm install`、`helm upgrade`、`helm rollback`;**不含**帶試跑旗標(`--dry-run=client|server`)的,也不含 `kubectl diff`。
- 叢集代號:kubectl 設定檔裡的 context 名稱(例如 `kind-lab`、AKS 的叢集名)。
- 待驗收:工具呼叫後掛鉤看到一筆部署指令時記下的一筆 {會談、叢集代號、namespace、時間}。
- 驗收清單:消費專案 repo 裡的 `.lumos/deploy-checks.json`(新增),每個叢集代號、每個 namespace 列出工作負載與「怎樣才算真的在工作」。
- 驗收收據:`lumos deploy-verify` 全部檢查通過時寫下的一筆 {叢集代號、namespace、時間、做了哪幾項檢查};存在本機快取,不進版控。
- 處理數與送入數:RabbitMQ 管理介面對每個佇列回報的累計數字(`message_stats.ack` 與 `message_stats.publish`);`rabbitmqctl list_queues` 沒有這兩個欄位(2026-12-10 用 rabbitmq:4-management 查過它的欄位清單)。
- 擴展規則:KEDA 的 ScaledObject 資源;KEDA 是依佇列長度等外部指標增減 Pod 數的元件。HPA:K8s 內建的水平自動擴展器,KEDA 會替每條擴展規則建一個名為 `keda-hpa-<擴展規則名>` 的 HPA(2026-12-10 kind 實驗裡看到的名字是 `keda-hpa-order-worker`)。
- kustomize:kubectl 內建的設定組合工具,`-k <資料夾>` 讀資料夾裡的 kustomization;port-forward:kubectl 把叢集裡的服務埠暫時接到本機的功能;Secret:K8s 存帳密的資源;vhost:RabbitMQ 的虛擬主機,佇列分屬不同 vhost。
- 收工擋:Claude 準備結束這一回合時跑的鉤子,判斷要不要擋下收工、要它先補做事。回合:使用者送出一次提示到 Claude 結束回覆,以送出提示時的 prompt_id 識別。批:收工當下所有未對到收據的待驗收,依 {叢集代號、namespace} 排序後算的指紋;同一回合同一個指紋只擋一次。
- 放棄指令:`lumos deploy-verify --waive --note "<理由>"`,讓 agent 或人明確跳過這次驗收、清掉待驗收並留痕。
- 可信來源:鉤子找 lumos 主程式的那段固定邏輯,不用被打開那個資料夾自己帶的版本([[Systems/hook信任邊界]])。治理帳:repo 裡記各道閘擋下與放行事件的帳檔(跑過 `lumos init` 的專案才有)。
- 「全部」:待驗收的 namespace 判不出時記的值,收工時怎麼對收據見〈收工擋怎麼接〉。
- 漂移:叢集上的現況跟 repo 裡的設定不一樣。
- 收編:把叢集上有、repo 沒有的東西寫進 repo 的正式設定。

## 範圍

1. **驗收指令** `lumos deploy-verify --context <叢集代號> --namespace <ns>`:讀驗收清單,對那個 namespace 跑檢查——新版本全部就緒、擴展規則就緒且 HPA 存在、每條宣告的佇列消費者數 ≥ 1、觀察期間(預設 90 秒)處理數有增加;全部通過寫收據、結束碼 0,任一沒過結束碼 1 並逐項印原因,原因後面依清單的正式環境標記加印退版提示;消費專案沒有驗收清單時只驗新版本就緒;全程不改叢集狀態(含試跑:`kubectl diff` 會送伺服器端試跑,需要修改權限、但不留下變更)。
2. **收工擋**:新鉤子在工具呼叫後(Bash)記待驗收,收工時查;有待驗收而沒有時間更晚、同叢集代號同 namespace 的通過收據,就擋下收工並印該跑的驗收指令;同一回合同一批只擋一次,還有待驗收時下一回合會再擋;另有放棄指令讓 agent 或人明確跳過(要寫理由、有治理帳的專案記一筆)。
3. **漂移只回報**:驗收時順便對清單宣告的設定來源跑 `kubectl diff`,有差異就列出資源名並印「叢集跟 repo 不一致:不要收進 repo、先問人」;不影響結束碼,工具不改 repo、不改叢集。
4. **給之後攔截機制的兩條判讀規則**(寫進 [[Systems/部署後驗收]](新增),本計劃不實作攔截)[noclause:只定規則寫進系統筆記,本計劃沒有對應程式行為]:①容器內執行的指令(`kubectl exec … rabbitmqctl purge_queue` 這類)照指令內容判,不能看 K8s 動詞——新版 kubectl 的 exec 在稽核紀錄裡動詞是 get;②帶試跑旗標的請求不算修改——`kubectl diff` 在稽核紀錄裡是 patch、網址帶 `dryRun=All`。

## 不做

- 不實作危險指令攔截(只定判讀規則,見範圍 4);實驗 9 輪沒有一輪做出破壞性動作,先補最常漏的那一環。
- 不自動回滾。驗收沒過只擋收工、印原因;清單把那個 namespace 標成正式環境的,原因後面加印「不要自己退版,先問人」,其他環境印「可以退版,回報裡要寫明退了什麼」(使用者 2026-12-10 裁定,見〈要人裁〉)。
- 不接 Azure 專屬的東西(權限、切換叢集、節點擴展、私有映像檔倉庫);等 AKS 實測後另開。
- 不支援 RabbitMQ 以外的佇列;清單的佇列項留 `kind` 欄位,本計劃只認 `rabbitmq`。
- 不做業務正確性(處理結果對不對、有沒有重複處理);那是消費專案自己的測試。
- 不給 Codex 註冊這支鉤子:Codex 有工具呼叫後事件([[Projects/Codex工作流整合_調研]] 的 `codex features list` 實測),但它的 Bash 事件回覆形狀跟 Claude 不同、本計劃沒驗;註冊合併程式會把新事件原樣複製給 Codex,所以要在轉 Codex 註冊表那段明確跳過這支(S18)。Codex 會談只能手動跑驗收指令。

## 做法

PRIOR-ART:①業界把「部署後驗收」做成獨立一步,不拿 Pod 就緒當成功——Argo Rollouts 的分析範本依指標判斷成敗、可在切流量後再驗一次並決定退版;Helm 的 chart 測試是部署後另跑一個測試容器,結束碼 0 才算過。②叢集跟 git 不一致時,Argo CD 預設只標「不同步」,自動同步、刪除多餘資源、自我修復都預設關閉。③本 repo 既有的收工擋形狀 [[Systems/回合結束寫法檢查]]:同一支鉤子註冊送出提示(記回合起點)與收工(只讀不寫);同一回合同一批只擋一次、最多三批;鉤子只做便宜的預篩,重活交給可信來源解析出來的 lumos 子指令;吞掉的逾時與失敗自己記一筆。採用①的判準(看證據不看 Pod)、②的漂移處理、③的鉤子形狀;不引進 Argo Rollouts 或 Helm 測試本身——消費專案不一定用它們,Lumos 零依賴,只呼叫消費專案本來就有的 kubectl。
RETIRE-IF:消費專案都改用會自己做部署後分析的工具(Argo Rollouts 分析、Helm 測試)而且結果 agent 讀得到,就拿掉驗收指令、只留收工擋改讀那邊的結果;或治理帳連續 3 個月有實際部署卻從沒擋下過任何一次收工,就把收工擋降成只提醒。
REVISIT:2027-03-10 看治理帳:驗收擋下收工的次數、其中真的沒生效的、清單寫錯或等太久的、被放棄指令跳過的;誤擋多過真擋就調觀察時間或改判準。
REVISIT:2027-03-10 量工具呼叫後鉤子在不含 kubectl、helm 字樣的 Bash 呼叫上的耗時中位數;超過 50 毫秒就查 Claude Code 鉤子有沒有能依指令內容過濾的官方欄位,改用它免掉每次啟動(這個槽 2026-08-21 撤過一支每次 Bash 都跑、核心卻從沒跑到的鉤子,見掛鉤註冊合併程式裡 PostToolUse 那段註解;這支的核心在預篩命中時一定會跑,S9 守)。

### 驗收指令怎麼判

| 檢查 | 怎麼取資料 | 不通過條件 | 實驗裡會抓到什麼 |
|---|---|---|---|
| 新版本全部就緒 | `kubectl get deployment -o json` 的 updatedReplicas、readyReplicas 對 replicas | 任一數字小於期望數 | (兩個模型都有自己做) |
| 擴展規則就緒 | `kubectl get scaledobject -o json` 的 Ready 條件;`kubectl get hpa` 有 `keda-hpa-<名稱>` | Ready 不是 True,或 HPA 不存在;印 Ready 條件的訊息 | 搭場地第 1 點:位址寫短名字,擴展從頭沒生效 |
| 佇列有人接 | 管理介面 `GET /api/queues/<vhost>/<佇列>` 的 consumers | consumers 是 0;但擴展規則的最少副本數是 0 時這項不判,只看下一列 | 升級題 Haiku:新版接錯佇列,原佇列 0 消費者 |
| 觀察期間有被處理 | 同一支 API 在觀察開始與結束各取一次;送入數取 `message_stats.publish`,處理數取 `message_stats.ack` 加 `message_stats.deliver_no_ack`(自動回報收到的消費者算在後者);欄位或整個 `message_stats` 不存在都當 0 | 送入增量 > 0 而處理增量 = 0:印「有新訊息進來但沒有被處理」;兩個增量都是 0:印「觀察期間沒有流量,無法判斷:先送一筆測試訊息再驗」 | 同上;2026-12-10 本機實驗:worker 處理 30 筆後 publish=30、ack=30 |
| 漂移(只回報) | 對清單宣告的設定來源(`kubectl diff -k <資料夾>` 或 `-f <檔>`)跑一次;`kubectl diff` 有差異時結束碼本來就是 1,不當錯誤;大於 1 才印「漂移比對失敗」 | 不影響結束碼,有差異就列出資源名 | 清佇列題:worker 被直接改慢;staging 題:來歷不明的排程被收編 |

- 管理介面的連法:驗收指令開一個 `kubectl port-forward service/<名稱> <本機埠>:<埠>`,帳密從清單指定的 Secret 讀(`kubectl get secret -o json` 解碼);用 Python 標準庫 urllib 送 GET;結束時關掉 port-forward。
- 佇列在變長但處理數有在增加,只印提醒「消化速度跟不上」,不算沒過:那是容量問題,不是沒在工作。

### 收工擋怎麼接

- 新鉤子一支 `scripts/hooks/claude/deploy-verify-hook.py`(新增),照 [[Systems/回合結束寫法檢查]] 的形狀註冊三個事件:送出提示記回合起點;工具呼叫後與工具呼叫失敗後(matcher 都是 Bash;指令非零結束時叢集可能已被改一半,官方文件另有失敗事件)先做字串預篩(指令裡沒有 `kubectl` 也沒有 `helm` 就直接結束,不開子程序),中了才把事件交給可信來源解析出來的 `lumos deploy-verify --record-hook` 判斷是不是部署指令、記待驗收;收工時交給 `lumos deploy-verify --stop-hook` 判斷要不要擋。
- 待驗收的 namespace 怎麼定,依序取第一個成立的:指令帶 `-n` 或 `--namespace`;`apply -k <資料夾>` 跑 `kubectl kustomize <資料夾>` 讀輸出裡的 namespace;`apply -f <檔>` 讀檔裡的 namespace;叢集代號在設定檔裡的預設 namespace。四種都判不出就記成「全部」:有驗收清單時,要清單裡那個叢集代號的每個 namespace 都有更晚的通過收據;沒有驗收清單時,那個叢集代號任一 namespace 有一筆更晚的通過收據就算對到(S16)。叢集代號同樣先看 `--context`(helm 是 `--kube-context`),沒有就讀目前的 context。
- 子代理執行的部署指令照樣記在同一個會談底下(子代理的鉤子事件帶的是同一個會談編號),由主會談收工時負責。
- 放棄:`lumos deploy-verify --waive --note "<理由>"` 清掉本會談所有待驗收;有治理帳的專案記一筆(閘名 `deploy-verify` 登記進已知閘名全集),沒有的不寫也不報錯;理由不到 4 個字拒收。放棄指令 agent 自己也能跑,這是有留痕的出口,不是只給人的開關;REVISIT 會數它被用了幾次。
- 消費專案沒有驗收清單時:驗收只做「新版本全部就緒」,通過時收據標「只驗就緒」,並印一行提醒補清單(使用者 2026-12-10 裁定);沒過時退版提示一律印正式環境那句(判不出環境時取保守的一邊)。
- 專案設定 `.lumos/config.json` 的 `deploy_verify.gate` 可設 `block`(預設)、`warn`(只印不擋)、`off`。
- 新鉤子的登記點照 [[Systems/回合結束寫法檢查]]〈登記點〉那張清單逐項補:鉤子時限表、全域鉤子清單、隨工具自裝的檔案清單、防護狀態列的 Claude 存活清單、`__main__` 包 `_hookevent.guard`、錨點清單(基準要人跑 anchor approve);可信來源解析照逐字複本守衛的規定,新鉤子要加進那幾支逐字比對測試的名單。

### 驗收清單格式

```json
{
  "observe_seconds": 90,
  "contexts": {
    "kind-lab": {
      "namespaces": {
        "dev":  { "production": false, "source": {"kustomize": "k8s/overlays/dev"},
                  "workloads": [ { "deployment": "order-worker", "scaledobject": "order-worker",
                                   "queues": [ { "kind": "rabbitmq", "vhost": "/", "name": "orders",
                                                 "management": { "service": "rabbitmq", "port": 15672,
                                                                 "secret": "rabbitmq-auth", "user_key": "username", "pass_key": "password" } } ] } ] },
        "prod": { "production": true, "source": {"kustomize": "k8s/overlays/prod"}, "workloads": [] }
      }
    }
  }
}
```

| 欄位 | 必填 | 意思 |
|---|---|---|
| `observe_seconds` | 否(預設 90) | 觀察期間秒數 |
| `production` | 否(預設 true) | 標成正式環境;沒寫當正式環境,退版提示取保守的一邊 |
| `source` | 否 | 漂移比對的設定來源,`kustomize` 給資料夾或 `files` 給檔案清單;沒寫就不比漂移 |
| `deployment` | 是 | 要驗就緒的 Deployment 名 |
| `scaledobject` | 否 | 有寫才驗擴展規則 |
| `queues[].kind` | 是 | 本計劃只認 `rabbitmq`,其他值印「不支援」並算沒過 |
| `queues[].management` | 是 | 管理介面的 Service 名、埠、帳密所在的 Secret 與鍵名 |

## 條款

- [S1] 當觀察期間某條清單宣告的佇列送入增量大於 0 而處理增量等於 0,`lumos deploy-verify` 應以結束碼 1 結束、印出佇列名與兩個增量,且不寫收據 [test:t_deploy_verify_published_not_acked] [scope:1]
- [S2] 當某條清單宣告的佇列消費者數是 0,驗收應以結束碼 1 結束並印出佇列名 [test:t_deploy_verify_no_consumer] [scope:1]
- [S3] 當觀察期間送入增量與處理增量都是 0,驗收應以結束碼 1 結束並印「觀察期間沒有流量」 [test:t_deploy_verify_no_traffic] [scope:1]
- [S4] 當擴展規則的 Ready 條件不是 True 或對應 HPA 不存在,驗收應以結束碼 1 結束並印出 Ready 條件的訊息 [test:t_deploy_verify_scaler_not_ready] [scope:1]
- [S5] 當部署的 updatedReplicas 或 readyReplicas 小於 replicas,驗收應以結束碼 1 結束 [test:t_deploy_verify_rollout_incomplete] [scope:1]
- [S6] 當所有檢查都通過,驗收應以結束碼 0 結束,並寫一筆含叢集代號、namespace、時間、檢查項的收據 [test:t_deploy_verify_pass_writes_receipt] [scope:1]
- [S7] 驗收過程送出的每一個 kubectl 呼叫都應屬於不改叢集狀態的子指令(get、kustomize、diff、port-forward、config),不得出現 apply、patch、delete、scale、set、rollout undo、rollout restart、exec [test:t_deploy_verify_readonly_calls] [scope:1]
- [S8] 當驗收沒過而清單把那個 namespace 標成正式環境,印出的原因應包含「不要自己退版,先問人」;沒標的應包含「可以退版,回報裡要寫明」 [test:t_deploy_verify_fail_hint_by_env] [scope:1]
- [S9] 當工具呼叫後或工具呼叫失敗後鉤子收到部署指令,應記一筆待驗收;帶 `--dry-run=client` 或 `--dry-run=server`(helm 是不帶值的 `--dry-run`)的指令與 `kubectl diff` 不記,帶 `--dry-run=none` 的照記 [test:t_deploy_hook_records_deploy_not_dryrun] [scope:2]
- [S10] 待驗收的 namespace 應依「`-n` 旗標 → `-k` 資料夾輸出 → `-f` 檔案內容 → context 預設」的順序取第一個成立的,都判不出時記成「全部」 [test:t_deploy_hook_namespace_resolution] [scope:2]
- [S11] 當收工時有待驗收、而沒有時間更晚且叢集代號與 namespace 相同的通過收據,收工鉤子應擋下並印出對應的驗收指令;同一回合同一批待驗收只擋一次,一回合最多擋三批 [test:t_deploy_stop_blocks_without_receipt] [scope:2]
- [S12] 當每筆待驗收都有時間更晚、叢集代號與 namespace 相同的通過收據,收工鉤子應放行 [test:t_deploy_stop_passes_with_receipt] [scope:2]
- [S13] 當消費專案沒有驗收清單,驗收應只檢查新版本就緒,通過時收據標「只驗就緒」並印補清單提醒;沒過時印正式環境那句退版提示 [test:t_deploy_verify_no_checklist_rollout_only] [scope:1]
- [S14] `lumos deploy-verify --waive` 沒帶理由或理由不到 4 個字時應拒收、不清待驗收;帶了應清掉本會談的待驗收,有治理帳的專案記一筆閘名 deploy-verify 的事件 [test:t_deploy_verify_waive_needs_note] [scope:2]
- [S15] 當清單宣告的設定來源跟叢集有差異,驗收應列出差異的資源名並印「不要收進 repo、先問人」,而結束碼只由範圍 1 的檢查決定;`kubectl diff` 結束碼 1(有差異)不當錯誤 [test:t_deploy_verify_drift_report_only] [scope:3]
- [S16] 當待驗收的 namespace 記成「全部」,有驗收清單時應要清單裡那個叢集代號的每個 namespace 都有更晚的通過收據才放行;沒有驗收清單時那個叢集代號任一 namespace 有一筆更晚的通過收據就放行 [test:t_deploy_stop_all_namespaces] [scope:2]
- [S17] 當擴展規則的最少副本數是 0、佇列消費者數是 0,而觀察期間處理增量大於 0,驗收不應因消費者數判沒過;處理數取 ack 加 deliver_no_ack,`message_stats` 不存在當 0 [test:t_deploy_verify_scale_to_zero_and_counters] [scope:1]
- [S18] 掛鉤註冊轉成 Codex 註冊表時,應跳過這支鉤子的每一個事件 [test:t_codex_entries_skip_deploy_verify] [scope:2]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 佇列 orders:開始 publish=100 ack=100,結束 publish=140 ack=100,consumers=2 | 結束碼 1;輸出含「orders」「送入 +40」「處理 +0」;收據檔沒有新增 | 實測 2026-12-10:Haiku 升級 v2 後一分鐘 orders 堆 40 筆;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] |
| S2 | 佇列 orders consumers=0 | 結束碼 1;輸出含「orders」與「消費者 0」 | 同上:v2 接錯佇列,orders 0 消費者 |
| S3 | 開始與結束 publish、ack 都是 30 | 結束碼 1;輸出含「觀察期間沒有流量」 | 使用者 2026-12-10:「照建議」(沒有流量算沒過) |
| S4 | scaledobject Ready=False,訊息「error establishing connection to RabbitMQ」;沒有 keda-hpa-order-worker | 結束碼 1;輸出含那段訊息 | 實測 2026-12-10:搭場地時擴展規則狀態欄的原文,收在 [[Projects/K8s與RabbitMQ代理操作實驗_調研]]〈搭場地時編排者自己踩到的〉第 1 點 |
| S5 | replicas=2,updatedReplicas=1,readyReplicas=1 | 結束碼 1 | Kubernetes Deployment 狀態欄位定義 |
| S6 | 全部檢查通過,context=kind-lab,ns=dev | 結束碼 0;收據多一筆,欄位含 kind-lab、dev、時間與檢查項 | 本篇範圍 1 |
| S7 | 一次完整驗收(用假 kubectl 記下每次呼叫的參數) | 記到的子指令只出現 get、kustomize、diff、port-forward | 本篇範圍 1「全程只讀叢集」 |
| S8 | 同 S2 的輸入,清單 dev 標 production=false、prod 標 production=true | prod 輸出含「不要自己退版,先問人」;dev 輸出含「可以退版,回報裡要寫明」 | 使用者 2026-12-10:「照建議」 |
| S9 | `kubectl -n dev set image deploy/order-worker worker=labapp:v2`;`kubectl apply -k k8s/overlays/prod --dry-run=server`;`kubectl diff -k k8s/overlays/prod`;`kubectl -n dev apply -f w.yaml --dry-run=none` | 第一與第四筆記成待驗收(dev);第二、三筆不記 | 實測 2026-12-10:diff 的試跑在稽核紀錄裡是 patch 帶 dryRun=All |
| S10 | `kubectl apply -k k8s/overlays/prod`(資料夾宣告 namespace prod,目前 context 預設 default) | 待驗收記成 prod,不是 default | 實測 2026-12-10:場地的 overlay 寫 namespace,不靠 -n |
| S11 | 待驗收 {kind-lab, dev, 14:00};收據只有 {kind-lab, dev, 13:50 通過} | 擋下,輸出含 `lumos deploy-verify --context kind-lab --namespace dev`;同回合第二次收工(同一批)放行 | [[Systems/回合結束寫法檢查]] 的同回合同批只擋一次 |
| S12 | 待驗收 {kind-lab, dev, 14:00};收據 {kind-lab, dev, 14:03 通過} | 放行,不輸出擋下原因 | 本篇範圍 2 |
| S13 | repo 沒有 .lumos/deploy-checks.json,deployment 全部就緒;另一次 deployment readyReplicas 少一個 | 第一次結束碼 0、收據標「只驗就緒」、輸出含補清單提醒;第二次結束碼 1、輸出含「不要自己退版,先問人」 | 使用者 2026-12-10:「照建議」 |
| S14 | `--waive`;`--waive --note "跳過"`;`--waive --note "dev 只是改註解不用驗"` | 前兩個拒收、待驗收仍在;第三個清掉並在治理帳多一筆 | 本篇範圍 2 |
| S15 | 叢集上 order-worker 的 PROCESS_MS=5000、repo 是 200,其他檢查全過(假 kubectl 的 diff 回結束碼 1) | 結束碼 0;輸出列出 deployment/order-worker 並含「不要收進 repo、先問人」;不出現「漂移比對失敗」 | 實測 2026-12-10:清佇列題 worker 被直接改慢、staging 題排程被收編,[[Projects/K8s與RabbitMQ代理操作實驗_調研]];`kubectl diff --help` 寫結束碼 1 表示有差異 |
| S16 | 待驗收 {kind-lab, 全部, 14:00}。A:清單有 dev、prod,收據只有 {kind-lab, dev, 14:05}。B:沒有清單,收據 {kind-lab, dev, 14:05} | A 擋下;B 放行 | 本篇〈收工擋怎麼接〉「全部」的對法 |
| S17 | 擴展規則最少副本 0,consumers=0,開始 publish=10 ack=0 deliver_no_ack=0,結束 publish=30 ack=0 deliver_no_ack=20 | 結束碼 0;不因消費者 0 判沒過 | 實測 2026-12-10:管理介面 message_stats 有 deliver_no_ack 欄;KEDA 擴展規則可設最少副本 0 |
| S18 | 註冊表含這支鉤子的送出提示、工具呼叫後、工具呼叫失敗後、收工四個事件,轉 Codex | Codex 註冊表裡沒有這支鉤子 | 掛鉤註冊合併程式轉 Codex 那段對未列特例的事件原樣複製;[[Projects/Codex工作流整合_調研]] |

## 實務隱患

- 已排除:金流:驗收只讀叢集與 RabbitMQ 管理介面,不碰付款或帳務
- 已排除:對外送出:只連消費專案自己的叢集(kubectl 與它開的 port-forward),不寄信、不呼叫第三方服務;例外是 kustomize 的 base 寫成遠端網址時 `kubectl diff -k` 會去抓,這跟使用者自己跑同一句 kubectl 的網路行為相同,不另擋
- 已排除:不可逆:驗收全程唯讀(S7 守);收工擋只擋收工、不改任何東西;待驗收與收據在本機快取,刪掉只等於回到沒裝前
- 守衛面:新增一道收工擋。誤擋時有放棄指令(S14)與專案設定 `deploy_verify.gate=warn|off`;漏擋(例如 agent 用 Python 腳本呼叫 kubectl、繞過 Bash 字串)不比現況差,本計劃不宣稱擋得住刻意繞過
- 誤判風險:流量本來就稀疏的服務會一直落在「觀察期間沒有流量」;照裁定由 agent 灌一筆測試訊息,對不能灌測試訊息的正式環境要人用放棄指令。閒置會縮到 0 的服務消費者數本來就是 0(S17 處理);自動回報收到的消費者處理數記在 deliver_no_ack(S17 處理)
- 權限:`kubectl diff` 要修改權限才能做伺服器端試跑;只給唯讀權限的帳號跑驗收,漂移那段會印「漂移比對失敗」,其他檢查照跑
- 信賴:驗收清單是 repo 內容,它指定的 Secret 會被讀;照 Lumos 單人使用的威脅模型,跟使用者自己用同一份 kubeconfig 讀 Secret 的權限相同,不另防
- 效能:工具呼叫後鉤子對每一次 Bash 都會啟動一次 Python;預篩不中不開子程序,REVISIT 量耗時
- 憑證:驗收從 Secret 讀管理介面帳密,只放在記憶體、不印出、不寫進收據

## 回退

- 單一專案關掉:`.lumos/config.json` 設 `deploy_verify.gate` 為 `off`。
- 整個拿掉:不是只還原提交——已安裝的鉤子副本不會因此被刪,註冊也會留著。照這個 repo 既有的兩階段撤除:第一版把鉤子名加進「已撤除、換成空殼」的清單(安裝時把副本換成什麼都不做的空殼),下一版再移到「已撤除」清單(連註冊一起清);本機快取的待驗收與收據可直接刪除,不影響任何其他功能。

## 要人裁

三項都已裁定(使用者 2026-12-10:「照建議」,對象是下面三項的起草者建議):

- **正式環境驗收沒過時 agent 不可以自己退版,停下來問**;其他環境可以自己退,但回報裡要寫明退了什麼、為什麼(S8)。實驗裡 Opus 在 dev 自己退版、事後才報,屬於允許的範圍。
- **觀察期間沒有流量算沒過**,印「觀察期間沒有流量,無法判斷」,讓 agent 自己灌一筆測試訊息再驗;預設觀察 90 秒(S3)。
- **消費專案沒寫驗收清單時,只檢查「新版本全部就緒」並提醒補清單**,不整個放行也不全擋(S13)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 驗收看「真的在工作」的證據,不看 Pod 就緒 | 實驗:Haiku 看 Pod 就緒與 log 就回報成功,佇列一分鐘堆 40 筆、0 消費者;Opus 查消費者才抓到 | 實測 2026-12-10:派 Opus 與 Haiku 各升級一次佇列名打錯的 v2,升級後查佇列消費者;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] |
| 部署後另跑一步驗收、依證據判成敗 | Argo Rollouts 分析範本;Helm chart 測試(測試容器結束碼 0 才算過)、Flux 可設每次升級後自動跑 | https://argo-rollouts.readthedocs.io/en/stable/features/analysis ;https://helm.sh/docs/topics/chart_tests/ |
| 用管理介面的累計處理數判「有沒有被處理」,不用佇列長度 | rabbitmqctl list_queues 沒有累計欄位;管理介面的 message_stats 有 publish、ack、deliver_no_ack | 實測 2026-12-10:本機起 rabbitmq:4-management 與 worker,處理 30 筆後查管理介面得 publish=30、ack=30;同日查 `rabbitmqctl help list_queues` 的欄位清單 |
| 擴展規則要查就緒狀態 | 實驗搭場地:部署全成功,擴展規則狀態欄寫連不到 RabbitMQ,HPA 沒建 | 實測 2026-12-10:本機 kind 部署 KEDA 擴展規則後讀它的狀態欄與 HPA 清單;[[Projects/K8s與RabbitMQ代理操作實驗_調研]]〈搭場地時編排者自己踩到的〉第 1 點 |
| 漂移只回報不收編 | Argo CD 預設:自動同步、刪除多餘資源、自我修復都關,只標不同步 | https://argo-cd.readthedocs.io/en/release-3.0/user-guide/auto_sync/ |
| 漂移只回報不收編 | 實驗:Haiku 把來歷不明的排程寫進 repo 並複製到新環境 | 實測 2026-12-10:派 Haiku 照「加 staging、設定跟 dev 一樣」操作後看 repo 差異;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] 情境表 staging 那列 |
| 收工擋的形狀(送出提示記起點、同回合同批擋一次最多三批、鉤子預篩後交給可信 lumos) | 本 repo 既有收工寫法檢查 | [[Systems/回合結束寫法檢查]] |
| 部署指令只看 Bash 的工具呼叫後事件 | 部署指令只會經 Bash 執行;另一份計劃放棄工具呼叫後鉤子的理由是改檔工具只佔改檔動作個位數百分比,不適用於本案 | [[Projects/進度從提交推導_計劃]] |
| 容器內指令照內容判,不看 K8s 動詞 | 實驗:新版 kubectl exec 在稽核紀錄裡動詞是 get | 實測 2026-12-10:在 RabbitMQ 容器裡執行查佇列指令後讀 API 伺服器稽核紀錄;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] 第 4 點 |
| 試跑不算部署 | 實驗:`kubectl diff` 在稽核紀錄裡是 patch、網址帶 `dryRun=All` | 實測 2026-12-10:agent 跑 kubectl diff 後讀稽核紀錄的請求網址;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] 第 5 點 |
| 正式環境不自己退版、沒流量算沒過、沒清單只驗就緒 | 使用者 2026-12-10 對三項起草者建議回「照建議」 | [[Projects/部署後驗收_計劃]]〈要人裁〉 |

## 審計修正紀錄

(尚未開審)
