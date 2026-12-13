severity: blocker

審查範圍:逐節讀完 r3 快照與 AKS 逃逸帳。已用 `kubectl options`、`kubectl rollout status --help`、`kubectl apply --help`、`helm --help`、`helm upgrade --help` 核對旗標。已對照 `scripts/hooks/claude/bypass-ask-hook.py`、`_hookshared.py`、`stop-lint-hook.py`、`scripts/lumos` 和 `Claude-mod第二批_計劃`。

交叉引用核對:
- 文內〈審計修正紀錄〉r1/r2、〈實務隱患〉、〈要人裁〉、〈收工擋怎麼接〉、〈做法〉子代理 REVISIT、〈處理數與送入數〉、〈驗收指令怎麼判〉最後一點,目標都在。
- 外部的 `Systems/回合結束寫法檢查` 〈登記點〉、`Projects/進度從提交推導_計劃`、`Codex工作流整合_調研`、`K8s與RabbitMQ代理操作實驗_調研` 存在。
- `Systems/部署後驗收` 目前不存在,是計劃要新增的節點,不算壞連結。

**F1 StatefulSet 設了 partition 時,「部署完成」判法與預期值 G 自相矛盾**
severity: blocker
blocking: 是。照字面實作,金絲雀分段的 StatefulSet 永遠判不出完成,與 S5 G 的預期相反。
- 位置:〈驗收指令怎麼判〉第一列「部署完成」,以及 S5 與預期值 S5 的 G。
- 引句:「StatefulSet 的 `currentRevision` 不等於 `updateRevision`(設了 `rollingUpdate.partition` 的改看 `updatedReplicas` 不小於 `spec.replicas` 減 partition)」
- 問題:partition 的替換只套在最後一個條件(revision 比對)。前面「`updatedReplicas` 小於 `spec.replicas`」與「`status.replicas` 大於 `updatedReplicas`」兩條沒有排除 StatefulSet。
- 重現:輸入是 S5 G,即 partition=1、spec.replicas=3、updatedReplicas=2、availableReplicas=3。
  - 字面實作下 2<3 且 3>2,判「部署還在進行」,結束碼 3。
  - 預期值卻寫「G 部署完成這項通過」。
  - 金絲雀停在 partition 的 StatefulSet 因此永遠回 3,收工擋只能靠放棄指令放行。
- 補充:StatefulSet 另有兩處沒定義:
  - `updateStrategy: OnDelete` 沒有 `rollingUpdate` 欄,`currentRevision` 在手動刪 Pod 前永遠不等於 `updateRevision`,同樣永遠回 3。`kubectl rollout status` 對它直接報錯。
  - 舊版叢集的 StatefulSet 沒有 `status.availableReplicas`。照「欄位不存在當 0」會永遠判「還在進行」。

**F2 卡住跡象會抓到舊 ReplicaSet 的壞 Pod,而且卡住優先於還在進行**
severity: major
blocking: 是。修好重部署後立刻驗,會先寫一張沒過收據並印「不要自己退版,先問人」。
- 位置:第一列「部署完成」的「卡住跡象另取工作負載選擇器選到的 Pod」,以及 S5「而沒有卡住跡象時」才回 3。
- 引句:「卡住跡象另取工作負載選擇器選到的 Pod」
- 問題:選擇器會選到所有 ReplicaSet 的 Pod,不只新版。
- 重現:agent 先升了 `ImagePullBackOff` 的壞版,再重新部署修好版。
  - 滾動更新中,壞 ReplicaSet 的 Pod 要等新 Pod 可用才會縮掉。
  - 此時立刻跑 `start`,會看到舊壞 Pod 的 `ImagePullBackOff`,判卡住,結束碼 1,寫沒過收據。
  - 控制器還沒讀到新 generation 時,舊的 `ProgressDeadlineExceeded` 條件也可能還在,同樣判成卡住。
- 這正是實驗裡「出事、修好、重驗」的主流程,而修好那一步會被誤判成沒過。
- 缺口:沒有要求「卡住只看目前版本的 Pod(`pod-template-hash`)」,也沒有要求先確認 `observedGeneration` 已追上。

**F3 S3 建議的補救動作在縮到 0 的 KEDA 工作負載上必然誤判沒過**
severity: major
blocking: 是。非正式環境照提示操作,第一次 `finish` 幾乎必定寫出沒過收據並印退版提示。
- 位置:流量提示「送一筆測試訊息到 <佇列>,再跑一次 finish(不用重跑 start)」,以及 S1 的判法。
- 引句:「送一筆測試訊息到 <佇列>,再跑一次 finish(不用重跑 start)」
- 問題:觀察期從 `start` 起算,`finish` 沒有「測試訊息送出後至少等多久」的條件。
- 重現:minReplicaCount=0 的 worker,agent 送出測試訊息後立刻跑 `finish`。
  - KEDA 預設 pollingInterval 是 30 秒,Pod 還要時間起來。
  - RabbitMQ 管理介面的統計預設每 5 秒才更新。
  - `finish` 讀到送入 +1、處理 +0,命中 S1「有新訊息進來但沒有被處理」,結束碼 1,寫沒過收據。
- 同一個缺口還有一處:`observe_seconds` 允許 10 秒。這低於統計更新週期,publish 和 ack 可能落在不同次更新。⚠ 這部分是推論,未實測。

**F4 驗收證據在連不上叢集時可能超過 Bash 的 120 秒上限**
severity: major
blocking: 是。叢集不通(VPN 斷、私有叢集)時,驗收被 SIGKILL,沒有結束碼、沒有輸出,也留下孤兒 port-forward。
- 位置:〈驗收指令怎麼判〉「每一段的 kubectl 呼叫各自逾時 20 秒;一段總時間在正常情況下不超過 60 秒,遠低於 Bash 工具預設的 120 秒」。
- 引句:「一段總時間在正常情況下不超過 60 秒,遠低於 Bash 工具預設的 120 秒。」
- 問題:只定了單次呼叫逾時,沒有總時限,也沒有「第一次逾時或連不上就中止」。
- 重現:網路黑洞(無回應而非拒絕連線)下,依序會跑 `get deploy`、`get scaledobject`、`get hpa`、`get pods`、`diff`、`get secret`、port-forward 等呼叫。
  - 每個各等 20 秒,加起來超過 120 秒。
  - 「多項檢查各有結果取 1>2>3>0」這條規則反而鼓勵繼續跑完全部檢查。
- S27 A 只測了「立即失敗」,沒測「逾時」。

**F5 鉤子遇到過長指令或切詞失敗時的行為沒定義,會靜默漏記**
severity: major
blocking: 是。漏記不留痕,收工擋完全不知道有過這次部署。
- 位置:名詞〈指令段〉(複製 `_Normalizer`)、〈收工擋怎麼接〉第 ③ 步。
- 引句:「切段與斷詞用 [[Systems/代理繞閘問人]] 那支鉤子既有的指令正規化類別(`_Normalizer`)與它依賴的全部函式、類別與常數的逐字複本」
- 問題:既有 `bypass_reasons` 在 `len(command) > MAX_LEN`(`bypass-ask-hook.py:97`,20000)時直接走 `_literal`,不做結構分類。`_tokens` 遇到未閉合引號會丟 `ValueError`,同樣走 `_literal`。計劃沒說這兩種情形該記「未定」還是略過。
- 重現:`cat <<EOF | kubectl apply -f -` 後面接 25KB 的 manifest。
  - 超過 MAX_LEN,若照既有結構,就是靜默略過。
  - 計劃的原則是「判不出不放行」,但這條路沒有落實。
- 另一處小缺口:`_tokens`、`_split_cmdsubs`、`_strip_redirects` 是 `_Normalizer` 輸出的消費者,不是它的依賴。S26 的「依賴閉包」守衛不涵蓋它們,「切段與斷詞」的複本範圍因此不明。

**F6 全域旗標白名單不全,前綴指令選項也沒處理**
severity: major
blocking: 是。命中就漏記部署,沒有「未定」兜底。
- 位置:名詞〈執行檔辨識〉。
- 引句:「再跳過子指令前帶值的全域旗標(kubectl 的 `--context`、`--kubeconfig`、`-n`、`--namespace`、`--cluster`、`--user`、`-s`、`--server`、`--as`、`--request-timeout`;」
- 問題:本機 `kubectl options` 還有這些帶值旗標沒列入:
  - `--token`、`--username`、`--password`
  - `--certificate-authority`、`--client-certificate`、`--client-key`
  - `--cache-dir`、`--as-group`、`--as-uid`、`--tls-server-name`
  - `-v` / `--v`、`--vmodule`、`--profile`、`--kuberc`
- helm 的 `--kube-apiserver`、`--kube-token`、`--kube-as-user`、`--kube-ca-file`、`--qps`、`--burst-limit` 也沒列。
- 前綴指令只有 `timeout` 與 `env` 說明了選項處理。`sudo -u x`、`nice -n 10` 的選項怎麼跳過沒說明。
- 重現:`kubectl --token $T apply -f x.yaml`、`kubectl -v 6 apply -f x.yaml`、`sudo -u deploy kubectl apply -f x.yaml`。
  - 第一個非旗標詞被當成子指令,判不是部署,不記待驗收。
- 計劃沒定義「清單外的帶值旗標」怎麼處理(整體記「未定」,或視為布林旗標)。

**F7 `--workload` 比對不到任何物件時驗證空集合,照樣通過**
severity: major
blocking: 是。S13 預期值 A、C、D、E 的結束碼 0 因此可能是空驗收。
- 位置:第一列「部署完成」的取資料欄,以及〈收工擋怎麼接〉「工作負載名」。
- 引句:「沒有清單時帶了 `--workload` 只取那幾個,沒帶取 namespace 裡全部」
- 問題:`--workload` 的種類寫法(`deploy` / `deployment`、`sts` / `statefulset`)沒定義正規化。名字不存在時的結果也沒定義,只有清單宣告的物件才有 NotFound 判 1 的規則(〈kubectl 呼叫失敗的分法〉)。
- 重現:指令是 `kubectl set image deploy/order-worker …`。
  - 擋下訊息會把讀出的名字印成 `--workload deploy/order-worker`。若實作只認 `deployment/`,`get` 結果過濾後為空。
  - 同樣地,名字打錯、namespace 裡本來就沒有工作負載,都會導致零個物件被檢查,結束碼 0,寫「只驗就緒」通過收據。
- 缺口:沒有要求「過濾後為空算錯誤」。

**F8 `未定`待驗收綁定在 `finish` 這一步沒有交代**
severity: major
blocking: 是。有佇列的未定部署,agent 照擋下訊息操作就拿不到可用收據。
- 位置:〈收工擋怎麼接〉「未定」條。
- 引句:「要 agent 判斷部署到哪裡後跑 `start --context <代號> --namespace <ns> --pending <編號>`」
- 問題:未定組的擋下訊息只印 `start` 一行。有宣告佇列的目標,收據在 `finish` 才寫,而基準檔記錄的欄位沒有包含綁定的編號,`finish` 的參數也沒說明。
- 重現:未定待驗收 p3、目標有佇列。agent 跑 `start … --pending p3`(結束碼 3),再跑 `finish`(沒帶 `--pending`)。
  - 收據不綁 p3,收工擋「只認有綁它編號」的規則永遠不成立。
  - 擋三批後放行,只顯示給使用者看。
- 要補:說明基準是否承接 `--pending`,或擋下訊息是否同時印 `finish --pending <編號>`。

**F9 收工鉤子用 hook 事件的 `session_id`,驗收與放棄指令用環境變數,兩邊相等沒有驗證也沒有退路**
severity: major
blocking: 是。若兩個值不等,收據永遠對不上待驗收,每回合白擋三批,放棄指令又因讀不到有用的編號而拒收。
- 位置:〈收工擋怎麼接〉子代理那一點、〈放棄〉、〈收據也綁會談〉,以及 REVISIT 2027-01-31。
- 引句:「會談從環境變數 `CLAUDE_CODE_SESSION_ID` 讀,讀不到就拒收並印原因」
- 問題:實測只證明「子代理 Bash 的環境變數跟主會談相同」,沒有證明「主會談 hook 事件的 `session_id` 等於主會談 Bash 的環境變數」。
- repo 內的反例:`Claude-mod第二批_計劃.md` 與 `Verification/2026-10-06_會談編號外掛實測.md` 記載,遠端橋接加壓縮後接續的會談,環境變數停在舊值,見 `Issues/會談編號環境變數接續後停在舊值`。
- 計劃只處理「讀不到」,沒處理「讀到舊值」。
- 要補:使用同一個來源,或在不一致時有對得回來的退路。

**F10 `_cache_dir_under_home` 不擋不可信目錄,計劃卻寫成「取得並檢查」**
severity: minor
blocking: 否。單人威脅模型下影響小,但字面照做的寫入沒有信任檢查。
- 位置:〈收工擋怎麼接〉快取那一點。
- 引句:「鉤子端用既有的 `_cache_dir_under_home` 取得並檢查目錄(它也負責清掉 7 天以上的檔)」
- 問題:`_hookshared.py:27` 的函式在目錄不可信時只印警告,仍回傳路徑。檢查要靠呼叫端再呼叫 `_stop_dir_ok`(`_claim_mark` 內部會做)。待驗收檔的附加寫入是自己的 `open`,沒有經過這道檢查。

**F11 沒有 `prompt_id` 時,三批上限會變成整個會談共用**
severity: minor
blocking: 否。
- 位置:〈收工擋怎麼接〉「擋下」條與 S25 B。
- 問題:既有 `_claim` 用 `(_mark_name(pid) or '_')` 當前綴(`stop-lint-hook.py:391`),並以前綴計數檔案。沒有 `prompt_id` 時所有回合共用同一前綴,「最多三批」變成整個會談(7 天內)累計三批。計劃寫「這種回合只擋一次」,語意不清。
- 重現:同會談先擋三批,之後任何缺 `prompt_id` 的回合都不再擋。

**F12 rollout 判法還有幾處邊界沒定義**
severity: minor
blocking: 否。
- 位置:〈驗收指令怎麼判〉第一列。
- Deployment 被 `rollout pause`(列在部署指令裡):`updatedReplicas` 小於 `spec.replicas`,永遠回 3,只能靠放棄。
- 「超過 5 分鐘」「超過 30 分鐘」剛好等於邊界時的處理沒寫(S5 H 6 分鐘、I 2 分鐘,S19 E 40 分鐘,都沒有踩邊界)。
- 卡住跡象只看 `containerStatuses`,不含 `initContainerStatuses`,Init 容器崩潰要等 `ProgressDeadlineExceeded`。
- 選擇器用 `matchExpressions` 時,怎麼轉成 `kubectl get pods` 的篩選沒定義。
- `ErrImagePull` 一出現就判卡住、沒有寬限。計劃自己的實測證據(AKS 接上權限後約 10 秒自己恢復)顯示它可能是暫態,結果是先寫一張沒過收據,再靠重跑 `start` 蓋掉。
- 剛部署完新 ScaledObject 時 Ready 與 HPA 尚未就緒,也會被判 1,而不是 3。

**F13 `kubeconfig` 路徑的邊界**
severity: minor
blocking: 否。
- 位置:〈收工擋怎麼接〉「每段的叢集代號」。
- 問題:KUBECONFIG 環境變數可以是冒號分隔的多檔(AKS 使用者常見),但計劃把它記成單一路徑,並以 `--kubeconfig` 帶入。`--kubeconfig a:b` 不會合併多檔,而是找不到檔案。
- 帶變數的路徑(`$HOME/.kube/x`)沒被標「未定」,相對路徑也沒說明相對於哪個 cwd。
- 重現:`KUBECONFIG=~/.kube/a:~/.kube/b kubectl apply -f x.yaml` 之後,擋下訊息印出的驗收指令會直接結束碼 2。

**F14 其他小項**
severity: minor
blocking: 否。
- 驗收中途又有不改範本的部署(`kubectl scale`、`label`、`patch` replicas 等):
  - 基準的 revision 不變,`finish` 回 0 並寫通過收據。
  - 但這張收據的 start 時刻早於新待驗收的時刻,收工擋仍然擋下。
  - agent 會看到「驗收通過卻仍被擋」,要重跑 `start`,計劃沒說明這個情況。
- 有效收據的排序鍵沒定義:收據檔名的 `<時刻>` 是 start 時刻還是寫入時刻?
  - 「找通過或只驗就緒收據」是任一張有效通過收據就放行,「有效最新收據的結果」只用於批指紋。
  - 同一個 start 時刻下先通過、後沒過,會被判放行。
- urllib 預設走 `HTTP_PROXY`,連 127.0.0.1 也會經 proxy。有 proxy 的環境下管理介面永遠「連線失敗」,結束碼 2。
- `.lumos/config.json` 壞掉,或 `deploy_verify.gate` 是 `block/warn/off` 以外的值時,鉤子該怎麼辦沒寫。
- `--dry-run client` 這種空格寫法:kubectl 與 helm 的 `--dry-run` 都帶有預設值,空格後的 `client` 不會被當成值。字面實作會把 `--dry-run none`(空格)誤判成真部署。這是多記,不會漏記。
- `kubectl delete pod`、`label node`、`create configmap` 等都算部署指令,容易在除錯時造成多餘的擋下。

**隱患鏡頭**
- 金流:無。驗收只讀叢集與管理介面。
- 對外送出:無(已有說明)。唯一例外是遠端 kustomize base,計劃已接受。
- 不可逆:無。驗收全程唯讀(S7)。
- 守衛面:有 F5、F6、F7,都是漏記或空驗收,會讓收工擋形同虛設。
- 誤判風險:有 F2、F3、F12,都是把正常流程判成沒過,並印「不要自己退版」。
- 併發:單行附加寫入與暫存加改名的做法沒問題。已讀,無新 finding。
- 資源:port-forward 在 SIGKILL 下會殘留(F4),計劃已承認。
- 權限:無新 finding。
- 信賴:無新 finding。
- 效能:F5 的 MAX_LEN 邊界與 F4 的總時限是此類。
- 憑證:無新 finding。

**固定席節點判定**
- `Systems/代理繞閘問人`:不影響。本計劃只複製 `_Normalizer`、不改動它,新鉤子也不與繞閘鉤子共用狀態。這條成立的前提是 F5 與 F6 修正後的複本仍由 S26 守衛逐字比對。
- `Systems/hook信任邊界`:不影響。新鉤子也走可信來源解析的複本。F10 提醒複本之外的寫入端要自己呼叫 `_stop_dir_ok`。
- `Systems/回合結束寫法檢查`:不影響。`stop-block/<會談>.deploy-…` 與既有的 `<會談>` 和 `<會談>.lint-…` 命名不衝突。F11 是共用前綴計數的邊界。
- `Systems/hook逾時預算`:不影響。15 秒與 10 秒的時限表照既有 `_outer_budget`、`_inner_budget` 算。
- `Systems/codex-harness`:不影響。S18 的跳過是明確依檔名,沒有改動既有轉換邏輯。

總結:最嚴重 severity 為 blocker(F1)。blocking 共 9 條(F1 到 F9),minor 共 5 條(F10 到 F14)。
