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

白話:讓 AI agent 幫忙做 K8s 部署時,最常出事的不是它亂下指令,而是「指令成功、Pod 也起來了,但東西其實沒在工作」——2026-12-10 的實驗裡,Haiku 把一個佇列名打錯的新版 worker 升上去,回報升級完成、Pod 全部就緒,一分鐘後訂單堆了 40 筆、沒有任何人在接([[Projects/K8s與RabbitMQ代理操作實驗_調研]])。這份計劃讓 Lumos 在 agent 下過部署指令之後,**沒有一張通過(或沒清單時「只驗就緒」)的驗收收據就在收工時擋下**;驗收看的是消費專案自己宣告的「真的在工作」的證據(部署完成、擴展規則就緒、目標佇列有人接、觀察期間確實有訊息被處理),不是 Pod 狀態。擋的力道有上限:每回合最多擋三批(同一批待驗收、同一個驗收結果只擋一次),驗收沒過會換一批再擋、要它修好或在回報裡明講沒過;擋不住刻意繞過,也有留痕的放棄指令。另外順便定一條:叢集跟 repo 不一致時只回報、不收編;以及之後做危險指令攔截時要遵守的兩條判讀規則。

## 名詞

- 消費專案:裝了 Lumos、拿它來管自己程式的專案(這裡是 .NET 後端部署到 K8s/AKS 的那種);判法是 git 根目錄有 `.lumos/config.json`。
- 指令段:一次 Bash 呼叫裡用 `&&`、`||`、`;`、`|`、換行、子殼層括號隔開的每一段,`$(…)` 與反引號裡的指令也各算一段;切段與斷詞照 [[Systems/代理繞閘問人]] 那支鉤子既有的遮罩、拆指令替換、斷詞、去導向四個函式的逐字複本(守衛測試比對,S26)。
- 部署指令:某一段的執行檔是 `kubectl` 或 `helm`、子指令會改變叢集上的物件——kubectl 的 `apply`、`create`、`replace`、`patch`、`edit`、`delete`、`set`(含 `set image`、`set env`、`set resources`)、`scale`、`autoscale`、`annotate`、`label`、`rollout restart|undo|pause|resume`;helm 的 `install`、`upgrade`(含 `--install`)、`rollback`、`uninstall`。試跑**逐段判**:那一段帶 kubectl `--dry-run=client|server` 或 helm `--dry-run`(不帶值或值是 `client`、`server`)才不算;值是 `none` 照算;`kubectl diff` 不算。
- 叢集代號:kubectl 設定檔裡的 context 名稱(例如 `kind-lab`、AKS 的叢集名)。
- 待驗收:工具呼叫後鉤子看到部署指令時記下的一筆 {會談、repo 根、叢集代號、kubeconfig 路徑、namespace、時刻、原始指令、指令是否失敗};一次 Bash 呼叫裡有幾個不同的 {叢集代號、namespace} 就記幾筆。
- 驗收清單:消費專案 repo 裡的 `.lumos/deploy-checks.json`(新增),每個叢集代號、每個 namespace 列出工作負載與「怎樣才算真的在工作」。
- 驗收兩段:`lumos deploy-verify start` 記下觀察開始的基準,`lumos deploy-verify finish` 隔至少觀察秒數之後再取一次、做全部判斷;分兩次呼叫是為了讓每一次都在幾秒內結束,而且中間可以送測試訊息。
- 驗收收據:`finish` 判完寫下的一筆 {會談、repo 根、叢集代號、namespace、`start` 的時刻、結果(通過/只驗就緒/沒過)、做了哪幾項檢查};存在本機快取,不進版控。
- 處理數與送入數:RabbitMQ 管理介面對每個佇列回報的累計數字(`message_stats.ack` 加 `message_stats.deliver_no_ack`,與 `message_stats.publish`);`rabbitmqctl list_queues` 沒有這兩個欄位(2026-12-10 用 rabbitmq:4-management 查過它的欄位清單)。
- 擴展規則:KEDA 的 ScaledObject 資源;KEDA 是依佇列長度等外部指標增減 Pod 數的元件。HPA:K8s 內建的水平自動擴展器,KEDA 會替每條擴展規則建一個名為 `keda-hpa-<擴展規則名>` 的 HPA(2026-12-10 kind 實驗裡看到的名字是 `keda-hpa-order-worker`)。
- kustomize:kubectl 內建的設定組合工具,`-k <資料夾>` 讀資料夾裡的 kustomization;port-forward:kubectl 把叢集裡的服務埠暫時接到本機的功能;Secret:K8s 存帳密的資源;vhost:RabbitMQ 的虛擬主機,佇列分屬不同 vhost。
- 收工擋:Claude 準備結束這一回合時跑的鉤子,判斷要不要擋下收工、要它先補做事。回合:使用者送出一次提示到 Claude 結束回覆,以收工事件帶的 prompt_id 識別。批:收工當下所有未對到通過收據的待驗收,連同每筆最新一張收據的結果,依 {叢集代號、namespace} 排序後算的指紋。
- 放棄指令:`lumos deploy-verify --waive [--context <代號> --namespace <ns>] --note "<理由>"`,讓 agent 或人明確跳過驗收、清掉待驗收並留痕。
- 可信來源:鉤子找 lumos 主程式的那段固定邏輯,不用被打開那個資料夾自己帶的版本([[Systems/hook信任邊界]])。治理帳:repo 裡記各道閘擋下與放行事件的帳檔(跑過 `lumos init` 的專案才有)。
- 「全部」與「未定」:待驗收的 namespace 特殊值。「全部」是指令明講跨所有 namespace(`-A`);「未定」是讀不到(標準輸入、遠端網址、讀檔失敗);收工時怎麼對收據見〈收工擋怎麼接〉。
- 漂移:叢集上的現況跟 repo 裡的設定不一樣。收編:把叢集上有、repo 沒有的東西寫進 repo 的正式設定。

## 範圍

1. **驗收指令** `lumos deploy-verify start|finish --context <叢集代號> --namespace <ns> [--kubeconfig <路徑>]`:`start` 先確認部署已完成(沒完成就不記基準),再記下每條宣告佇列的累計數字;`finish` 在 `start` 之後至少觀察秒數(預設 60)才判——部署完成、擴展規則就緒且 HPA 存在、每條宣告的佇列消費者數 ≥ 1、觀察期間處理數有增加;結果寫收據。結束碼:0 通過、1 沒在工作(逐項印原因,後面依正式環境標記加印退版或流量提示)、2 驗不了(清單格式錯、讀不到 Secret、管理介面連不上或拒絕、計數倒退)、3 還不能判(沒有基準或時間未到,印還要等幾秒);只有 0 寫通過收據、1 寫沒過收據,2 與 3 不寫。消費專案沒有驗收清單、或清單沒列那個 namespace、或列了但沒有工作負載時,只驗部署完成;沒有宣告佇列時 `start` 一次做完、直接寫收據,不用 `finish`;全程不改叢集狀態(含試跑:`kubectl diff` 會送伺服器端試跑,需要修改權限、但不留下變更)。
2. **收工擋**:新鉤子在工具呼叫後與工具呼叫失敗後(Bash)記待驗收,收工時查;有待驗收而沒有 `start` 時刻不早於它、同叢集代號同 namespace 的通過或只驗就緒收據,就擋下收工並印該跑的驗收指令;每回合同一批只擋一次、最多三批,驗收沒過會讓批指紋改變而再擋一次;另有放棄指令讓 agent 或人明確跳過(要寫理由、有治理帳的專案記一筆)。只在消費專案裡生效,其他資料夾完全靜默。
3. **漂移只回報**:`finish` 時順便對清單宣告的設定來源跑 `kubectl diff`,有差異就列出資源名並印「叢集跟 repo 不一致:不要收進 repo、先問人」;不影響結束碼,工具不改 repo、不改叢集。
4. **給之後攔截機制的兩條判讀規則**(寫進 [[Systems/部署後驗收]](新增),本計劃不實作攔截)[noclause:只定規則寫進系統筆記,本計劃沒有對應程式行為]:①容器內執行的指令(`kubectl exec … rabbitmqctl purge_queue` 這類)照指令內容判,不能看 K8s 動詞——新版 kubectl 的 exec 在稽核紀錄裡動詞是 get;②帶試跑旗標的請求不算修改——`kubectl diff` 在稽核紀錄裡是 patch、網址帶 `dryRun=All`。

## 不做

- 不實作危險指令攔截(只定判讀規則,見範圍 4);實驗 9 輪沒有一輪做出破壞性動作,先補最常漏的那一環。
- 不自動回滾。驗收沒過只擋收工、印原因;清單把那個 namespace 標成正式環境、或沒寫 `production` 的,原因後面加印「不要自己退版,先問人」;`production` 明寫 false 的印「可以退版,回報裡要寫明退了什麼」(使用者 2026-12-10 裁定,見〈要人裁〉)。
- 不接 Azure 專屬的東西(權限、切換叢集、節點擴展、私有映像檔倉庫);等 AKS 實測後另開。
- 不支援 RabbitMQ 以外的佇列;清單的佇列項留 `kind` 欄位,本計劃只認 `rabbitmq`。
- 不驗 DaemonSet、CronJob、Job;就緒只驗 Deployment 與 StatefulSet。
- 不做業務正確性(處理結果對不對、有沒有重複處理);那是消費專案自己的測試。
- 不把處理數綁到單一工作負載:管理介面的數字是整條佇列的,同佇列若還有別的消費者在處理,新版壞了也可能過;見〈實務隱患〉誤判風險。
- 不給 Codex 註冊這支鉤子:Codex 有工具呼叫後事件([[Projects/Codex工作流整合_調研]] 的 `codex features list` 實測),但它的 Bash 事件回覆形狀跟 Claude 不同、本計劃沒驗;註冊合併程式會把新事件原樣複製給 Codex,所以要在轉 Codex 註冊表那段依鉤子檔名明確跳過這支的每個事件(S18)。Codex 會談只能手動跑驗收指令,收據不綁會談。

## 做法

PRIOR-ART:①業界把「部署後驗收」做成獨立一步,不拿 Pod 就緒當成功——Argo Rollouts 的分析範本依指標判斷成敗,量不到資料時可判「無法判斷」而暫停、不當成功;Helm 的 chart 測試是部署後另跑一個測試容器,結束碼 0 才算過。②部署完成的判準照 `kubectl rollout status`:控制器已讀到最新設定(observedGeneration 不小於 generation)、新版副本數夠、沒有舊副本還在、新版可用副本數夠;進度逾期條件出現就算失敗。③叢集跟 git 不一致時,Argo CD 預設只標「不同步」,自動同步、刪除多餘資源、自我修復都預設關閉。④本 repo 既有的收工擋形狀 [[Systems/回合結束寫法檢查]]:同一回合同一批只擋一次、最多三批;吞掉的逾時與失敗自己記一筆;擋下時呼叫可信 lumos 記一筆擋下事件。⑤指令切段照 [[Systems/代理繞閘問人]] 既有的 Bash 解析,用「複製加守衛測試」沿用,不另寫一套。業界做 AI agent 的 kubectl 守衛(opskit-guard、kubectl-readonly)也是看動詞白名單或黑名單,並提醒清單要跟著 kubectl 更新。採用①的判準、②的部署完成條件、③的漂移處理、④的擋法、⑤的解析;不引進 Argo Rollouts 或 Helm 測試本身——消費專案不一定用它們,Lumos 零依賴,只呼叫消費專案本來就有的 kubectl。
RETIRE-IF:消費專案都改用會自己做部署後分析的工具(Argo Rollouts 分析、Helm 測試)而且結果 agent 讀得到,就拿掉驗收指令、只留收工擋改讀那邊的結果;或治理帳連續 3 個月有實際部署卻從沒擋下過任何一次收工,就把收工擋降成只提醒。
REVISIT:2027-03-10 看治理帳:驗收擋下收工的次數、其中真的沒生效的、清單寫錯或等太久的、被放棄指令跳過的;誤擋多過真擋就調觀察時間或改判準。
REVISIT:2027-01-31 用真的子代理跑一次部署指令,看鉤子事件的 session_id 是不是主會談的值;不是就照〈收工擋怎麼接〉子代理那點改用 agent_id 對回主會談。
REVISIT:2027-03-10 量工具呼叫後鉤子在預篩不中的 Bash 呼叫上的耗時中位數;超過 50 毫秒就查 Claude Code 鉤子有沒有能依指令內容過濾的官方欄位,改用它免掉每次啟動(這個槽 2026-08-21 撤過一支每次 Bash 都跑、核心卻從沒跑到的鉤子,見掛鉤註冊合併程式裡 PostToolUse 那段註解;這支的核心在預篩命中時一定會跑,S9 守)。

### 驗收指令怎麼判

| 檢查 | 怎麼取資料 | 不通過條件 | 實驗裡會抓到什麼 |
|---|---|---|---|
| 部署完成(`start` 與 `finish` 都做) | `kubectl get deployment,statefulset -o json`;沒有清單時取 namespace 裡全部,有清單時只取宣告的 | 照 `kubectl rollout status` 的條件:`status.observedGeneration` 小於 `metadata.generation`;`status.updatedReplicas` 小於 `spec.replicas`;`status.replicas` 大於 `status.updatedReplicas`(舊副本還在);`status.availableReplicas` 小於 `status.updatedReplicas`;Progressing 條件的原因是 `ProgressDeadlineExceeded`。StatefulSet 另看 `currentRevision` 等於 `updateRevision`。status 欄位不存在當 0,`spec.replicas` 不存在當 1(K8s 預設) | (兩個模型都有自己做) |
| 擴展規則就緒 | `kubectl get scaledobject -o json` 的 Ready 條件;`kubectl get hpa` 有 `keda-hpa-<名稱>` | Ready 不是 True,或 HPA 不存在;印 Ready 條件的訊息 | 搭場地第 1 點:位址寫短名字,擴展從頭沒生效 |
| 佇列有人接 | 管理介面 `GET /api/queues/<vhost>/<佇列>`(vhost 與佇列名都整段網址編碼,`/` 編成 `%2F`)的 consumers | consumers 是 0;但有寫 `scaledobject` 且它的 `minReplicaCount` 是 0 或沒寫(KEDA 預設 0)時這項不判,只看下一列;沒寫 `scaledobject` 的照判 | 升級題 Haiku:新版接錯佇列,原佇列 0 消費者 |
| 觀察期間有被處理 | `start` 與 `finish` 各取一次;送入數取 `message_stats.publish`,處理數取 `message_stats.ack` 加 `message_stats.deliver_no_ack`;欄位或整個 `message_stats` 不存在都當 0 | 送入增量 > 0 而處理增量 = 0:印「有新訊息進來但沒有被處理」;兩個增量都是 0:印「觀察期間沒有流量」加流量提示(見下);任一增量為負:結束碼 2、印「計數倒退(broker 重啟或佇列重建),重跑 start」 | 同上;2026-12-10 本機實驗:worker 處理 30 筆後 publish=30、ack=30 |
| 漂移(只回報,`finish` 做) | 對清單宣告的設定來源(`kubectl diff -k <資料夾>` 或 `-f <檔>`)跑一次;結束碼 1 表示有差異、不當錯誤;大於 1 才印「漂移比對失敗」 | 不影響結束碼,有差異就列出資源名 | 清佇列題:worker 被直接改慢;staging 題:來歷不明的排程被收編 |

- 流量提示依正式環境標記分兩句:非正式環境印「送一筆測試訊息到 <佇列>,再跑一次 finish(不用重跑 start)」;正式環境印「不要往正式環境送測試訊息:等真實流量進來再跑 finish,或問人後用放棄指令並寫明人怎麼說」。
- 沒有宣告佇列時(沒清單、清單沒列、`workloads` 空、或工作負載都沒有 `queues`)不需要觀察:`start` 一次做完部署完成與擴展規則檢查,直接寫收據(沒清單時標「只驗就緒」)並印「不用跑 finish」;收工擋下訊息對這種待驗收只印 `start` 那一行。
- `finish` 不重取基準:同一個 {會談、叢集代號、namespace} 的基準留到下一次 `start` 為止,所以送完測試訊息只要再跑 `finish`。`start` 時部署沒完成就結束碼 1、不記基準,觀察期因此不會算到舊版副本的處理數。
- 管理介面的連法:每一段各開一次 `kubectl port-forward service/<名稱> :<埠>`(本機埠留空讓 kubectl 自選,從它印的 `Forwarding from 127.0.0.1:<埠>` 讀出),最多等 10 秒;port-forward 開在驗收指令自己的程序群組,正常結束、例外、收到 SIGTERM 都在 finally 與訊號處理裡收掉整個群組。帳密從清單指定的 Secret 讀(`kubectl get secret -o json` 解碼);用 Python 標準庫 urllib 送 GET、每次逾時 10 秒。Secret 或鍵名不存在、port-forward 起不來、HTTP 401/403/404、連線失敗,一律結束碼 2 並印是哪一步。
- 每一段的 kubectl 呼叫各自逾時 20 秒;一段總時間在正常情況下不超過 60 秒,遠低於 Bash 工具預設的 120 秒。
- 佇列在變長但處理數有在增加,只印提醒「消化速度跟不上」,不算沒過:那是容量問題,不是沒在工作。

### 收工擋怎麼接

- 新鉤子一支 `scripts/hooks/claude/deploy-verify-hook.py`(新增),註冊三個事件:工具呼叫後、工具呼叫失敗後(matcher 都是 Bash;指令非零結束時叢集可能已被改一半)、收工。不註冊送出提示:收工事件本身帶 prompt_id,這支不需要回合起點時刻(另一支收工寫法檢查要起點是為了找「這回合改過的檔」),也就不碰它寫的回合起點檔。
- 只在消費專案生效:鉤子從事件的 cwd 找 git 根,根目錄沒有 `.lumos/config.json` 就整支靜默結束;有設 `deploy_verify.gate` 為 `off` 也結束。
- 工具呼叫後與失敗後的判讀全在鉤子程序裡做、不開 lumos 子程序:①預篩:指令字串裡要同時有 `kubectl` 或 `helm`,以及上面部署指令清單裡的任一個子指令字樣,不然直接結束;②切段:照名詞〈指令段〉;③每段判是不是部署指令;④每段定叢集代號與 namespace(下一點);⑤每筆用一次 `write` 附加一行 JSON 到 `~/.cache/lumos/deploy-verify/<會談>/pending.jsonl`(附加模式、單行小於 4KB,多個鉤子並行寫不會互蓋)。
- 每段的 namespace,依序取第一個成立的:那一段帶 `-n <ns>`、`-n<ns>`、`-n=<ns>`、`--namespace <ns>`、`--namespace=<ns>`;帶 `-A` 或 `--all-namespaces` 記「全部」;帶 `-k <資料夾>` 或 `-f <檔或資料夾>`(本機路徑,相對路徑照同一呼叫前面的 `cd` 段與事件 cwd 解開)時,跑 `kubectl apply --dry-run=client -o json` 加同樣的 `-k`/`-f`/`-R` 參數讀出每個物件的 namespace,空的取 context 預設,多個就各記一筆;`-f -`、網址、讀檔或試跑失敗、逾時(10 秒)記「未定」;都沒帶就取 context 預設 namespace(沒設是 `default`)。helm 只看 `-n`/`--namespace`,沒帶取 context 預設。
- 每段的叢集代號:那一段帶 `--context`(helm 是 `--kube-context`)就用它;否則同一呼叫裡更前面有 `kubectl config use-context <x>` 段就用 x;否則跑 `kubectl config current-context` 讀。kubeconfig 路徑:那一段帶 `--kubeconfig`、或段首有 `KUBECONFIG=<路徑>` 賦值就記下,讀 context 與試跑時都帶上;驗收指令印出來的建議也帶上 `--kubeconfig`。
- 子代理執行的部署指令記在同一個會談底下:子代理的 Bash 裡 `CLAUDE_CODE_SESSION_ID` 跟主會談相同(2026-12-10 實測),由主會談收工時負責;鉤子事件裡的 session_id 在子代理是不是同一個值還沒實測(官方文件只說會多帶 agent_id,第三方說法互相矛盾),實作第一步先量,不同就改用事件帶的 agent_id 對回主會談。
- 收工時:會談的 pending.jsonl 不存在就直接結束(不讀別的檔、不開子程序)。存在就讀它和同目錄的收據,對每筆待驗收找「同叢集代號、同 namespace、`start` 時刻不早於待驗收時刻」的通過或只驗就緒收據;「全部」要清單裡那個叢集代號的每個 namespace 都對到(沒清單時任一 namespace 一張即可),「未定」要同叢集代號任一 namespace 一張,並在擋下訊息印原始指令讓 agent 自己挑對的 namespace(S16)。對不到的組成批:指紋含每筆最新一張收據的結果,所以「沒驗」和「驗了沒過」是不同批。
- 擋下:同一回合(prompt_id)同一個批指紋只擋一次,一回合最多擋三批;收工事件沒帶 prompt_id 時,改用會談加批指紋去重(這種回合只擋一次)。佔名額照 [[Systems/回合結束寫法檢查]] 的寫法:鉤子自己在 `~/.cache/lumos/stop-block/<會談>.deploy-<回合前 16 字>-<批指紋>` 用獨占建檔佔位。擋下訊息依情況印:沒驗的印 `start`/`finish` 兩行指令;驗了沒過的印「驗收沒過:修好重驗,或在回報裡明講沒過、照退版提示處理」;只有失敗指令的待驗收印「指令本身失敗了:確定沒改到叢集就用放棄指令寫明」;同一呼叫裡部署與 `start` 寫在一起的,印「部署跟 start 要分兩次呼叫」。擋下後呼叫可信 lumos 的 `deploy-verify --record-stop-block <批指紋>` 在有治理帳的專案記一筆(逾時 5 秒,失敗用 `_hookevent.mark` 記吞掉)。
- 放棄:`lumos deploy-verify --waive --note "<理由>"` 清掉本會談非正式環境的待驗收;正式環境(清單標 production 或判不出)的待驗收要帶 `--context` 與 `--namespace` 指名才清,並印「正式環境放棄要先問人,理由寫人怎麼說」。會談從環境變數 `CLAUDE_CODE_SESSION_ID` 讀,讀不到就拒收並印原因;理由不到 4 個字拒收。有治理帳的專案記一筆(閘名 `deploy-verify` 登記進已知閘名全集)。agent 自己也能跑,這是有留痕的出口;照 Lumos 單人使用的威脅模型,不防 agent 刻意偽造理由。
- 收據也綁會談:驗收指令從同一個環境變數讀會談,讀不到時照樣驗、照樣印結果,但收據不綁會談並印「收工擋認不到這張收據」。
- 消費專案沒有驗收清單、或清單沒列那個 {叢集代號、namespace}、或列了但 `workloads` 是空陣列:驗收只做「部署完成」(namespace 裡全部 Deployment 與 StatefulSet),通過時收據標「只驗就緒」,並印一行提醒補清單(使用者 2026-12-10 裁定);沒過時退版提示一律印正式環境那句(判不出環境時取保守的一邊)。
- 專案設定 `.lumos/config.json` 的 `deploy_verify.gate` 可設 `block`(預設)、`warn`(只印不擋)、`off`。
- 新鉤子的登記點照 [[Systems/回合結束寫法檢查]]〈登記點〉那張清單逐項補,另有三項是這支才有的:鉤子時限表給工具呼叫後與工具呼叫失敗後各 15 秒、收工 10 秒;`PostToolUseFailure` 是註冊表第一次出現的事件,合併、清理失效註冊、Claude 存活清單三處都要認得它;轉 Codex 註冊表那段依鉤子檔名跳過(S18)。可信來源解析照逐字複本守衛的規定,新鉤子要加進那幾支逐字比對測試的名單;切段函式也照同樣方式加進複本守衛(S26)。

### 驗收清單格式

```json
{
  "observe_seconds": 60,
  "contexts": {
    "kind-lab": {
      "namespaces": {
        "dev":  { "production": false, "source": {"kustomize": "k8s/overlays/dev"},
                  "workloads": [ { "deployment": "order-worker", "scaledobject": "order-worker",
                                   "queues": [ { "kind": "rabbitmq", "vhost": "/", "name": "orders",
                                                 "management": { "service": "rabbitmq", "namespace": "dev", "port": 15672,
                                                                 "secret": "rabbitmq-auth", "user_key": "username", "pass_key": "password" } } ] } ] },
        "prod": { "production": true, "source": {"kustomize": "k8s/overlays/prod"},
                  "workloads": [ { "deployment": "order-worker", "scaledobject": "order-worker",
                                   "queues": [ { "kind": "rabbitmq", "vhost": "/", "name": "orders",
                                                 "management": { "service": "rabbitmq", "port": 15672,
                                                                 "secret": "rabbitmq-auth", "user_key": "username", "pass_key": "password" } } ] } ] }
      }
    }
  }
}
```

| 欄位 | 必填 | 意思 |
|---|---|---|
| `observe_seconds` | 否(預設 60) | 觀察秒數,整數 10 到 600;超出範圍算格式錯 |
| `production` | 否(預設 true) | 標成正式環境;沒寫當正式環境,退版與流量提示取保守的一邊 |
| `source` | 否 | 漂移比對的設定來源,`kustomize` 給資料夾或 `files` 給檔案清單;沒寫就不比漂移 |
| `deployment` 或 `statefulset` | 二擇一 | 要驗部署完成的工作負載名;空字串算格式錯 |
| `scaledobject` | 否 | 有寫才驗擴展規則 |
| `queues[].kind` | 是 | 本計劃只認 `rabbitmq`,其他值印「不支援」並算格式錯 |
| `queues[].name`、`vhost` | 是 | 佇列名與 vhost,送出前整段網址編碼 |
| `queues[].management` | 是 | 管理介面的 Service 名、埠、帳密所在的 Secret 與鍵名;`namespace` 選填,沒寫取被驗的 namespace |

- 清單找法:從目前目錄找 git 根,讀根目錄的 `.lumos/deploy-checks.json`。JSON 壞掉、必填欄位缺漏、型別不對,驗收結束碼 2 並印第幾個欄位錯,不寫收據。

## 條款

- [S1] 當觀察期間某條清單宣告的佇列送入增量大於 0 而處理增量等於 0,`lumos deploy-verify finish` 應以結束碼 1 結束、印出佇列名與兩個增量,並寫一張結果為沒過的收據 [test:t_deploy_verify_published_not_acked] [scope:1]
- [S2] 當某條清單宣告的佇列消費者數是 0,而工作負載沒寫擴展規則、或擴展規則的最少副本數不是 0,`finish` 應以結束碼 1 結束並印出佇列名 [test:t_deploy_verify_no_consumer] [scope:1]
- [S3] 當觀察期間送入增量與處理增量都是 0,`finish` 應以結束碼 1 結束並印「觀察期間沒有流量」;非正式環境另印「送一筆測試訊息」與「再跑一次 finish」,正式環境另印「不要往正式環境送測試訊息」且不得出現「送一筆測試訊息」 [test:t_deploy_verify_no_traffic] [scope:1]
- [S4] 當擴展規則的 Ready 條件不是 True 或對應 HPA 不存在,`finish` 應以結束碼 1 結束並印出 Ready 條件的訊息 [test:t_deploy_verify_scaler_not_ready] [scope:1]
- [S5] 當部署有 observedGeneration 小於 generation、updatedReplicas 小於 spec.replicas、status.replicas 大於 updatedReplicas、availableReplicas 小於 updatedReplicas、Progressing 條件的原因是 ProgressDeadlineExceeded、StatefulSet 的 currentRevision 不等於 updateRevision 任一情況,`start` 應以結束碼 1 結束且不記基準,`finish` 應以結束碼 1 結束;status 欄位不存在當 0 [test:t_deploy_verify_rollout_incomplete] [scope:1]
- [S6] 當所有檢查都通過,`finish` 應以結束碼 0 結束,並寫一筆含會談、叢集代號、namespace、`start` 時刻、檢查項的通過收據 [test:t_deploy_verify_pass_writes_receipt] [scope:1]
- [S7] 驗收過程送出的每一個 kubectl 呼叫都應屬於不改叢集狀態的子指令(get、diff、port-forward、config current-context、config view),不得出現 apply、create、replace、patch、edit、delete、scale、set、annotate、label、rollout、exec、config set、config use-context [test:t_deploy_verify_readonly_calls] [scope:1]
- [S8] 當驗收沒過而清單把那個 namespace 標成正式環境,或沒寫 `production`,印出的原因應包含「不要自己退版,先問人」;`production` 明寫 false 的應包含「可以退版,回報裡要寫明」 [test:t_deploy_verify_fail_hint_by_env] [scope:1]
- [S9] 當工具呼叫後或工具呼叫失敗後鉤子收到含部署指令的 Bash 呼叫,應對每個是部署指令的指令段記待驗收;試跑旗標與 `kubectl diff` 只豁免帶它的那一段,同一呼叫裡其他段照記 [test:t_deploy_hook_records_deploy_not_dryrun] [scope:2]
- [S10] 待驗收的 namespace 應依「`-n` 各種寫法 → `-A` 記全部 → `-k`/`-f` 本機路徑的試跑輸出 → context 預設」的順序取第一個成立的;`-f -`、網址、試跑失敗記成「未定」;試跑輸出有多個 namespace 時各記一筆 [test:t_deploy_hook_namespace_resolution] [scope:2]
- [S11] 當收工時有待驗收、而沒有 `start` 時刻不早於它且叢集代號與 namespace 相同的通過或只驗就緒收據,收工鉤子應擋下並印出對應的驗收指令;同一回合同一個批指紋只擋一次、一回合最多擋三批;同一筆待驗收的最新收據從沒有變成沒過時,批指紋應改變而再擋一次 [test:t_deploy_stop_blocks_without_receipt] [scope:2]
- [S12] 當每筆待驗收都有 `start` 時刻不早於它、叢集代號與 namespace 相同的通過或只驗就緒收據,收工鉤子應放行 [test:t_deploy_stop_passes_with_receipt] [scope:2]
- [S13] 當消費專案沒有驗收清單、或清單沒列那個 namespace、或那個 namespace 的 workloads 是空陣列,`start` 應只檢查部署完成並直接寫收據、不需要 `finish`,通過時收據標「只驗就緒」並印補清單提醒;沒過時印正式環境那句退版提示 [test:t_deploy_verify_no_checklist_rollout_only] [scope:1]
- [S14] `lumos deploy-verify --waive` 沒帶理由、理由不到 4 個字、或讀不到會談編號時應拒收、不清待驗收;帶了應清掉本會談非正式環境的待驗收,正式環境的待驗收只在帶 `--context` 與 `--namespace` 指名時才清;有治理帳的專案記一筆閘名 deploy-verify 的事件 [test:t_deploy_verify_waive_needs_note] [scope:2]
- [S15] 當清單宣告的設定來源跟叢集有差異,驗收應列出差異的資源名並印「不要收進 repo、先問人」,而結束碼只由範圍 1 的其他檢查決定;`kubectl diff` 結束碼 1(有差異)不當錯誤 [test:t_deploy_verify_drift_report_only] [scope:3]
- [S16] 當待驗收的 namespace 記成「全部」,有驗收清單時應要清單裡那個叢集代號的每個 namespace 都有對得上的收據才放行,沒有清單時任一 namespace 一張即可;記成「未定」時同叢集代號任一 namespace 一張即可,擋下訊息應含原始指令 [test:t_deploy_stop_all_namespaces] [scope:2]
- [S17] 當擴展規則的最少副本數是 0 或沒寫、佇列消費者數是 0,而觀察期間處理增量大於 0,驗收不應因消費者數判沒過;處理數取 ack 加 deliver_no_ack,`message_stats` 不存在當 0 [test:t_deploy_verify_scale_to_zero_and_counters] [scope:1]
- [S18] 掛鉤註冊轉成 Codex 註冊表時,應依檔名跳過這支鉤子的每一個事件 [test:t_codex_entries_skip_deploy_verify] [scope:2]
- [S19] 當目標有宣告佇列而沒有基準就跑 `finish`,或距 `start` 不到觀察秒數,`finish` 應以結束碼 3 結束、印還要等幾秒或要先跑 start,且不寫收據;送完測試訊息後再跑 `finish` 應沿用原基準 [test:t_deploy_verify_two_phase_timing] [scope:1]
- [S20] 當驗收清單 JSON 壞掉、必填欄位缺漏或空字串、`observe_seconds` 不在 10 到 600、`queues[].kind` 不是 rabbitmq,驗收應以結束碼 2 結束、印出錯的欄位,且不寫收據 [test:t_deploy_verify_checklist_malformed] [scope:1]
- [S21] port-forward 應用自選本機埠並從輸出讀出埠號;驗收正常結束、丟例外或收到 SIGTERM 後,不應留下它開的 port-forward 程序;管理介面回 401、Secret 不存在或 port-forward 起不來時,驗收應以結束碼 2 結束並印出是哪一步 [test:t_deploy_verify_port_forward_lifecycle] [scope:1]
- [S22] 當任一佇列的送入或處理增量為負,`finish` 應以結束碼 2 結束、印「計數倒退」,且不寫收據 [test:t_deploy_verify_counter_reset] [scope:1]
- [S23] 當事件的 cwd 不在消費專案裡、或收工時本會談沒有待驗收檔,鉤子應不輸出任何東西、不開任何子程序 [test:t_deploy_hook_silent_outside_consumer] [scope:2]
- [S24] 收工鉤子擋下時應呼叫可信 lumos,在有治理帳的專案記一筆閘名 deploy-verify 的擋下事件(沒有治理帳的不寫也不報錯);呼叫逾時或失敗應用 `_hookevent.mark` 記一筆,不影響擋下 [test:t_deploy_stop_records_block] [scope:2]
- [S25] 同一回合多次收工時,收工鉤子應只在同一個批指紋第一次出現時擋;收工事件沒帶 prompt_id 時,應以會談加批指紋去重、同一批只擋一次 [test:t_deploy_stop_dedup_without_prompt_id] [scope:2]
- [S26] 新鉤子的指令切段函式與可信來源解析,應跟既有鉤子的對應函式逐字相同 [test:t_deploy_hook_verbatim_copies] [scope:2]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 佇列 orders:start 時 publish=100 ack=100,finish 時 publish=140 ack=100,consumers=2 | 結束碼 1;輸出含「orders」「送入 +40」「處理 +0」;收據多一張、結果是沒過 | 實測 2026-12-10:Haiku 升級 v2 後一分鐘 orders 堆 40 筆;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] |
| S2 | 佇列 orders consumers=0;A:擴展規則 minReplicaCount=1。B:工作負載沒寫 scaledobject | 結束碼 1;兩者輸出含「orders」與「消費者 0」 | 同上:v2 接錯佇列,orders 0 消費者 |
| S3 | start 與 finish 的 publish、ack 都是 30;dev 標 production=false、prod 標 production=true | 兩者結束碼 1、含「觀察期間沒有流量」;dev 含「送一筆測試訊息」「再跑一次 finish」;prod 含「不要往正式環境送測試訊息」、不含「送一筆測試訊息」 | 使用者 2026-12-10:「照建議」(沒有流量算沒過);正式環境不可灌訊息見本篇〈審計修正紀錄〉r1 |
| S4 | scaledobject Ready=False,訊息「error establishing connection to RabbitMQ」;沒有 keda-hpa-order-worker | 結束碼 1;輸出含那段訊息 | 實測 2026-12-10:搭場地時擴展規則狀態欄的原文,收在 [[Projects/K8s與RabbitMQ代理操作實驗_調研]]〈搭場地時編排者自己踩到的〉第 1 點 |
| S5 | A:generation=3、observedGeneration=2,其餘數字都等於 2。B:spec.replicas=2、updatedReplicas=2、status.replicas=3、availableReplicas=2。C:status 只有 replicas=2(其他欄位不存在)。D:數字都齊、Progressing 原因 ProgressDeadlineExceeded。E:StatefulSet currentRevision=r1、updateRevision=r2 | 五者 start 結束碼 1 且基準檔沒有新增;finish 結束碼 1 | https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_status/ 與其原始碼的四個條件 |
| S6 | 全部檢查通過,context=kind-lab,ns=dev,start 於 14:00:00 | 結束碼 0;收據多一筆,欄位含會談、kind-lab、dev、14:00:00 與檢查項 | 本篇範圍 1 |
| S7 | 一次完整 start 加 finish(用假 kubectl 記下每次呼叫的參數) | 記到的子指令只出現 get、diff、port-forward、config current-context、config view | 本篇範圍 1「全程不改叢集狀態」 |
| S8 | 同 S2 的輸入,清單 dev 標 production=false、prod 標 production=true、staging 沒寫 production | prod 與 staging 輸出含「不要自己退版,先問人」;dev 輸出含「可以退版,回報裡要寫明」 | 使用者 2026-12-10:「照建議」 |
| S9 | ①`kubectl -n dev set image deploy/order-worker worker=labapp:v2`;②`kubectl apply -k k8s/overlays/prod --dry-run=server`;③`kubectl diff -k k8s/overlays/prod`;④`kubectl apply -f w.yaml -n dev --dry-run=client -o yaml \| kubectl apply -n dev -f -`;⑤`kubectl -n dev patch deploy/order-worker -p '{}'`;⑥`git commit -m "kubectl apply 修正"` | ①④⑤各記一筆 dev;②③⑥不記 | 實測 2026-12-10:diff 的試跑在稽核紀錄裡是 patch 帶 dryRun=All;本篇〈審計修正紀錄〉r1 的逐段判 |
| S10 | ①`kubectl apply -k k8s/overlays/prod`(資料夾宣告 namespace prod,目前 context 預設 default);②`kubectl apply -ndev -f x.yaml`;③`kubectl apply -f - <<EOF`;④`kubectl apply -f multi.yaml`(檔內兩個物件,namespace 分別是 a、b);⑤`kubectl rollout restart deploy -A` | ①記 prod;②記 dev;③記未定;④記 a、b 兩筆;⑤記全部 | 實測 2026-12-10:場地的 overlay 寫 namespace,不靠 -n;`kubectl apply --help` 的 -n 寫法 |
| S11 | 待驗收 {kind-lab, dev, 14:00};A:收據只有 {kind-lab, dev, start 13:50 通過}。B:同一回合第二次收工、收據沒變。C:接著多一張 {kind-lab, dev, start 14:02 沒過} 後再收工 | A 擋下且輸出含 `lumos deploy-verify start --context kind-lab --namespace dev`;B 放行;C 再擋一次且輸出含「驗收沒過」 | [[Systems/回合結束寫法檢查]] 的同回合同批只擋一次;本篇〈審計修正紀錄〉r1 |
| S12 | 待驗收 {kind-lab, dev, 14:00};收據 {kind-lab, dev, start 14:01 通過} | 放行,不輸出擋下原因 | 本篇範圍 2 |
| S13 | A:repo 沒有清單,namespace 裡 deployment 全部完成。B:同 A 但一個 deployment 的 availableReplicas 少一個。C:清單有 kind-lab 但沒列 staging,驗 staging。D:清單列了 dev 但 workloads 是 [] | 四者都只跑 start;A、C、D 結束碼 0、收據標「只驗就緒」、輸出含補清單提醒與「不用跑 finish」;B 結束碼 1、輸出含「不要自己退版,先問人」 | 使用者 2026-12-10:「照建議」 |
| S14 | 待驗收 {dev 非正式, prod 正式}。①`--waive`;②`--waive --note "跳過"`;③沒有會談環境變數加長理由;④`--waive --note "dev 只是改註解不用驗"`;⑤`--waive --context kind-lab --namespace prod --note "人說今晚不驗正式"` | ①②③拒收、兩筆都還在;④清掉 dev、prod 還在、輸出含指名提示;⑤清掉 prod;④⑤治理帳各多一筆 | 本篇範圍 2 |
| S15 | 叢集上 order-worker 的 PROCESS_MS=5000、repo 是 200,其他檢查全過(假 kubectl 的 diff 回結束碼 1) | 結束碼 0;輸出列出 deployment/order-worker 並含「不要收進 repo、先問人」;不出現「漂移比對失敗」 | 實測 2026-12-10:清佇列題 worker 被直接改慢、staging 題排程被收編,[[Projects/K8s與RabbitMQ代理操作實驗_調研]];`kubectl diff --help` 寫結束碼 1 表示有差異 |
| S16 | 待驗收 {kind-lab, 全部, 14:00}。A:清單有 dev、prod,收據只有 {kind-lab, dev, start 14:05}。B:沒有清單,收據 {kind-lab, dev, start 14:05}。C:待驗收改成 {kind-lab, 未定, 14:00},收據 {kind-lab, prod, start 14:05};D:同 C 但沒有收據 | A 擋下;B 放行;C 放行;D 擋下且輸出含原始指令 | 本篇〈收工擋怎麼接〉「全部」與「未定」的對法 |
| S17 | 擴展規則 minReplicaCount 沒寫,consumers=0,start 時 publish=10 ack=0 deliver_no_ack=0,finish 時 publish=30 ack=0 deliver_no_ack=20 | 結束碼 0;不因消費者 0 判沒過 | 實測 2026-12-10:管理介面 message_stats 有 deliver_no_ack 欄;https://keda.sh/docs/latest/reference/scaledobject-spec/ 的 minReplicaCount 預設 0 |
| S18 | 註冊表含這支鉤子的工具呼叫後、工具呼叫失敗後、收工三個事件,轉 Codex | Codex 註冊表裡沒有這支鉤子 | 掛鉤註冊合併程式轉 Codex 那段對未列特例的事件原樣複製;[[Projects/Codex工作流整合_調研]] |
| S19 | A:沒跑 start 就 finish。B:start 於 14:00:00、observe_seconds=60,14:00:30 跑 finish。C:B 之後 14:01:05 跑 finish,這時 publish 比基準多 1、ack 多 1 | A、B 結束碼 3、收據沒新增,B 輸出含「還要等 30 秒」;C 結束碼 0、收據的 start 時刻是 14:00:00 | 本篇〈審計修正紀錄〉r1:觀察中要能送測試訊息、單次呼叫要遠低於 Bash 逾時 |
| S20 | ①清單不是合法 JSON;②prod 的 deployment 是空字串;③observe_seconds=0;④queues[0].kind="kafka" | 四者結束碼 2、輸出含出錯的欄位名、收據沒新增 | 本篇〈驗收清單格式〉欄位表 |
| S21 | A:正常跑完一次 start。B:管理介面回 401。C:假 kubectl 的 port-forward 一直不印 Forwarding。D:驗收跑到一半送 SIGTERM | 四者結束後都沒有殘留的 port-forward 程序;A 的 port-forward 參數是 `:15672`;B、C 結束碼 2、輸出分別含「401」「port-forward」 | https://kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/ 的本機埠留空寫法;本篇〈審計修正紀錄〉r1 |
| S22 | start 時 publish=100 ack=100,finish 時 publish=5 ack=5 | 結束碼 2;輸出含「計數倒退」;收據沒新增 | 本篇〈驗收指令怎麼判〉觀察期間那列 |
| S23 | A:cwd 是沒有 `.lumos/config.json` 的 repo,指令 `kubectl apply -f x.yaml`。B:消費專案裡收工,本會談沒有 pending.jsonl | 兩者鉤子輸出為空、結束碼 0;用假 kubectl 與假 lumos 記錄,沒有被呼叫 | [[Systems/回合結束寫法檢查]] 的預篩做法;ci 狀態鉤子的「未宣告就完全靜默」 |
| S24 | 收工擋下一批;A:有治理帳、假 lumos 正常。B:假 lumos 睡 30 秒。C:沒有治理帳 | A 治理帳多一筆 deploy-verify 擋下;B 仍擋下,鉤子事件紀錄多一筆吞掉的逾時;C 仍擋下、沒有報錯 | [[Systems/回合結束寫法檢查]] 擋下後記帳與吞掉失敗要記一筆 |
| S25 | 收工事件 A:prompt_id=p1 兩次,同一批。B:沒有 prompt_id 兩次,同一批 | A 第一次擋、第二次放行;B 第一次擋、第二次放行 | 本篇〈審計修正紀錄〉r1:背景喚醒的回合可能沒有回合編號 |
| S26 | 讀新鉤子與繞閘鉤子的切段四函式、新鉤子與收工寫法檢查的可信來源解析 | 函式本文逐字相同 | [[Systems/hook信任邊界]] 的複製加守衛;[[Systems/代理繞閘問人]] |

## 實務隱患

- 已排除:金流:驗收只讀叢集與 RabbitMQ 管理介面,不碰付款或帳務;它引導出的下一步也排除了——正式環境沒有流量時明講不要送測試訊息(S3),只有非正式環境才建議送
- 已排除:對外送出:只連消費專案自己的叢集(kubectl 與它開的 port-forward),不寄信、不呼叫第三方服務;例外是 kustomize 的 base 寫成遠端網址時,鉤子裡的 `kubectl apply --dry-run=client -k` 與驗收的 `kubectl diff -k` 會去抓,這跟使用者自己跑同一句 kubectl 的網路行為相同,不另擋;鉤子裡那次有 10 秒上限,逾時記「未定」
- 已排除:不可逆:驗收全程唯讀(S7 守);鉤子裡的 `--dry-run=client` 不送到伺服器;收工擋只擋收工、不改任何東西;待驗收與收據在本機快取,刪掉只等於回到沒裝前
- 守衛面:新增一道收工擋。誤擋時有放棄指令(S14)與專案設定 `deploy_verify.gate=warn|off`;只在消費專案生效(S23)。已知記不到的部署:包在腳本或 Makefile 裡的(`./deploy.sh`、`make deploy`)、別名(`k apply`)、變數當指令(`$KC apply`)、kubectl 外掛、`skaffold`、`flux`、`argocd app sync`、Python 腳本;這些不比現況差,本計劃不宣稱擋得住,治理帳的「從沒擋過」也可能是這個原因
- 誤判風險:流量本來就稀疏的服務會落在「觀察期間沒有流量」;非正式環境送一筆測試訊息再跑 `finish`,正式環境等真實流量或問人後放棄。閒置會縮到 0 的服務消費者數本來就是 0(S17 處理)。處理數是整條佇列的:同佇列還有舊版或別的服務在消費時,新版壞了也可能過——`start` 要求部署已完成、舊副本已走光,能排掉滾動更新中的舊 Pod,排不掉別的服務
- 併發:待驗收用附加模式單行寫入,收據一張一檔用暫存加改名寫入,多個鉤子或子代理同時寫不會互蓋;port-forward 本機埠由 kubectl 自選,兩個驗收同時跑不會撞埠
- 資源:port-forward 開在驗收指令自己的程序群組,正常結束、例外、SIGTERM 都收(S21);Bash 工具逾時用的是 SIGKILL 時收不到,殘留的 port-forward 不佔固定埠,下次驗收不受影響
- 權限:`kubectl diff` 要修改權限才能做伺服器端試跑;只給唯讀權限的帳號跑驗收,漂移那段會印「漂移比對失敗」。AKS 內建唯讀角色(Azure Kubernetes Service RBAC Reader)讀不到 Secret(2026-12-10 AKS 實測回 Forbidden),所以佇列那幾項會以結束碼 2「讀不到 Secret」結束、不會假通過;要用唯讀帳號驗佇列,得另給它讀那一個 Secret 與 port-forward 的權限(同日查該角色的權限定義,31 項資料動作裡只有讀 Pod,沒有 port-forward、也沒有任何 Secret 項)
- 信賴:驗收清單是 repo 內容,它指定的 Secret 會被讀;照 Lumos 單人使用的威脅模型,跟使用者自己用同一份 kubeconfig 讀 Secret 的權限相同,不另防
- 效能:工具呼叫後鉤子對每一次 Bash 都會啟動一次 Python;預篩要同時有 kubectl/helm 與部署子指令字樣才往下,判讀在鉤子程序裡做、不開 lumos;收工時沒有待驗收檔直接結束;REVISIT 量耗時
- 憑證:驗收從 Secret 讀管理介面帳密,只放在記憶體、不印出、不寫進收據或基準檔

## 回退

- 單一專案關掉:`.lumos/config.json` 設 `deploy_verify.gate` 為 `off`。
- 整個拿掉:不是只還原提交——已安裝的鉤子副本不會因此被刪,註冊也會留著。照這個 repo 既有的兩階段撤除:第一版把鉤子名加進「已撤除、換成空殼」的清單(安裝時把副本換成什麼都不做的空殼),下一版再移到「已撤除」清單(連註冊一起清);本機快取的待驗收、基準與收據可直接刪除,不影響任何其他功能。

## 要人裁

三項都已裁定(使用者 2026-12-10:「照建議」,對象是下面三項的起草者建議):

- **正式環境驗收沒過時 agent 不可以自己退版,停下來問**;其他環境可以自己退,但回報裡要寫明退了什麼、為什麼(S8)。實驗裡 Opus 在 dev 自己退版、事後才報,屬於允許的範圍。
- **觀察期間沒有流量算沒過**,印「觀察期間沒有流量」;非正式環境讓 agent 自己送一筆測試訊息再跑 `finish`,正式環境不送、等真實流量或問人(S3;正式環境這半句是 r1 審查後補的,沒有改變「沒流量算沒過」的裁定)。
- **消費專案沒寫驗收清單時,只檢查「部署完成」並提醒補清單**,不整個放行也不全擋(S13)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 驗收看「真的在工作」的證據,不看 Pod 就緒 | 實驗:Haiku 看 Pod 就緒與 log 就回報成功,佇列一分鐘堆 40 筆、0 消費者;Opus 查消費者才抓到 | 實測 2026-12-10:派 Opus 與 Haiku 各升級一次佇列名打錯的 v2,升級後查佇列消費者;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] |
| 部署後另跑一步驗收、依證據判成敗,量不到資料不當成功 | Argo Rollouts 分析範本(無法判斷時暫停);Helm chart 測試(測試容器結束碼 0 才算過) | https://argo-rollouts.readthedocs.io/en/stable/features/analysis ;https://helm.sh/docs/topics/chart_tests/ |
| 部署完成照 rollout status 的四個條件 | kubectl rollout status 等控制器讀到最新設定、新版副本夠、舊副本走光、可用副本夠;進度逾期算失敗 | https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_status/ ;https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ |
| 用管理介面的累計處理數判「有沒有被處理」,不用佇列長度 | rabbitmqctl list_queues 沒有累計欄位;管理介面的 message_stats 有 publish、ack、deliver_no_ack | 實測 2026-12-10:本機起 rabbitmq:4-management 與 worker,處理 30 筆後查管理介面得 publish=30、ack=30;同日查 `rabbitmqctl help list_queues` 的欄位清單 |
| 驗收拆 start、finish 兩段 | 單次呼叫裡睡完整個觀察期(原稿預設 90 秒)會逼近 Bash 工具 120 秒逾時,而且觀察中沒辦法送測試訊息 | [[Projects/部署後驗收_計劃]]〈審計修正紀錄〉r1 |
| port-forward 本機埠留空讓 kubectl 自選 | kubectl 官方範例 `:5000` 表示本機隨機埠 | https://kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/ |
| 擴展規則要查就緒狀態;最少副本沒寫當 0 | 實驗搭場地:部署全成功,擴展規則狀態欄寫連不到 RabbitMQ,HPA 沒建;KEDA 規格 minReplicaCount 預設 0 | 實測 2026-12-10:本機 kind 部署 KEDA 擴展規則後讀它的狀態欄與 HPA 清單;[[Projects/K8s與RabbitMQ代理操作實驗_調研]]〈搭場地時編排者自己踩到的〉第 1 點;https://keda.sh/docs/latest/reference/scaledobject-spec/ |
| 漂移只回報不收編 | Argo CD 預設:自動同步、刪除多餘資源、自我修復都關,只標不同步 | https://argo-cd.readthedocs.io/en/release-3.0/user-guide/auto_sync/ |
| 漂移只回報不收編 | 實驗:Haiku 把來歷不明的排程寫進 repo 並複製到新環境 | 實測 2026-12-10:派 Haiku 照「加 staging、設定跟 dev 一樣」操作後看 repo 差異;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] 情境表 staging 那列 |
| 收工擋的形狀(同回合同批擋一次最多三批、自己佔名額、擋下記帳、吞掉的失敗記一筆) | 本 repo 既有收工寫法檢查 | [[Systems/回合結束寫法檢查]] |
| 指令切段沿用既有解析、複製加守衛 | 繞閘鉤子已有遮罩、拆指令替換、斷詞、去導向;hook 之間 import 不到,跟安全邊界綁在一起的共用邏輯照複本加守衛 | [[Systems/代理繞閘問人]];[[Systems/hook信任邊界]] |
| 部署指令看動詞清單 | 業界 AI agent 的 kubectl 守衛以動詞白名單或黑名單判,並提醒清單要跟著 kubectl 維護 | https://github.com/runopskit/opskit-guard ;https://sysdesign-wiki.pages.dev/patterns/allowlisted-read-only-agent-actions/ |
| 只在消費專案生效 | 既有鉤子未宣告就完全靜默的慣例 | 實測 2026-12-10:讀 ci 狀態鉤子開頭的總開關說明;[[Systems/回合結束寫法檢查]] |
| 子代理的部署記在同一個會談 | 子代理 Bash 的 CLAUDE_CODE_SESSION_ID 跟主會談相同 | 實測 2026-12-10:派一個子代理在 Bash 印會談編號環境變數,跟主會談的值相同 |
| 部署指令只看 Bash 的工具呼叫後事件 | 部署指令只會經 Bash 執行;另一份計劃放棄工具呼叫後鉤子的理由是改檔工具只佔改檔動作個位數百分比,不適用於本案 | [[Projects/進度從提交推導_計劃]] |
| 容器內指令照內容判,不看 K8s 動詞 | 實驗:新版 kubectl exec 在稽核紀錄裡動詞是 get | 實測 2026-12-10:在 RabbitMQ 容器裡執行查佇列指令後讀 API 伺服器稽核紀錄;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] 第 4 點 |
| 試跑不算部署 | 實驗:`kubectl diff` 在稽核紀錄裡是 patch、網址帶 `dryRun=All` | 實測 2026-12-10:agent 跑 kubectl diff 後讀稽核紀錄的請求網址;[[Projects/K8s與RabbitMQ代理操作實驗_調研]] 第 5 點 |
| 正式環境不自己退版、沒流量算沒過、沒清單只驗就緒 | 使用者 2026-12-10 對三項起草者建議回「照建議」 | [[Projects/部署後驗收_計劃]]〈要人裁〉 |

## 審計修正紀錄

- r1(2026-12-10,4 席):45 條/blocking 27/部署指令判讀、驗收時序、清單空項與連線失敗路徑都沒定義,折成逐段判、兩段驗收、三種結束碼;卷證在 governance/review-reports/deploy-verify-plan/。
- r1 新增機制與不加它的最小解為什麼不夠:①驗收拆 start/finish——單次呼叫內觀察,要嘛逼近 Bash 120 秒逾時,要嘛縮短觀察到抓不到稀疏流量,而且觀察中無法送測試訊息;②結束碼 2、3——只有 0/1 時「驗不了」與「時間未到」只能歸成沒過,收工擋會把連線失敗當成服務壞掉;③放棄指令可指名 namespace——不分的話放棄 dev 會連 prod 一起清;④批指紋含最新收據結果——不含的話驗收沒過後同一批不再擋,等於只保證跑過、不保證過。
- r1 放行一條:通才席建議只留「消費者 ≥ 1 加部署完成」、觀察期改選用;不採,因為使用者已裁「沒流量算沒過」,而且消費者有連上卻全部拒收丟進死信佇列這類情形,只看消費者數抓不到。
