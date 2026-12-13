severity: major

以下是第 2 版修訂稿的審查。主要的洞有三個。批指紋沒涵蓋「驗證失敗後又重新部署」。鉤子的子程序用量和時限衝突。「未定」的放行條件太寬。

### 範圍、名詞、做法與收工擋各節

**1. 失敗收據之後再部署:批指紋沒變,收工直接放行**
severity: major
blocking: 是(收工擋可被一次正常操作靜默繞過,違反「驗證沒過會再擋」)
引句:「依 {叢集代號、namespace} 排序後算的指紋」
重現順序:
- 部署 dev,出現待驗收 p1,沒有收據,擋第 1 批。
- 跑 `start` 和 `finish`,寫下沒過收據。
- 指紋含「沒過」,擋第 2 批。
- agent 修好後重新部署,出現待驗收 p2,但沒有再跑驗收就收工。

p2 的 {叢集代號、namespace} 沒變,最新收據仍是沒過,指紋和第 2 批完全相同。同回合同一指紋已佔過名額,所以放行。
批的定義只列叢集代號、namespace 和收據結果,沒有待驗收時刻或筆數。S11 的 C 只測「多一張沒過收據」,沒測「沒過之後又部署」。
修法方向:指紋要納入最新待驗收時刻。

**2. 鉤子裡的 kubectl 子程序和時限衝突**
severity: major
blocking: 是(待驗收可能整批寫不出來)
引句:「鉤子時限表給工具呼叫後與工具呼叫失敗後各 15 秒、收工 10 秒」
引句:「未定」「逾時(10 秒)記「未定」」
- 一次 Bash 呼叫有 N 段帶 `-k`,每段各有一次 10 秒上限的 dry-run,另外每段還要 `kubectl config current-context`,這個沒有寫逾時。
- 2 段慢叢集就是 20 秒以上,超過 15 秒時限。
- file: `scripts/merge-claude-settings.py:100-135` 附近的註解寫明內層預算是外層乘 0.7,15 秒只剩約 10.5 秒。
- 超時時,外層 SIGKILL 會讓 try/except 跑不到。pending.jsonl 可能一筆都沒寫。
- 同檔的 bypass-ask-hook 預算是 5 秒,因為「每條 Bash 都會叫」。這支也每條 Bash 都啟動,但命中時的子程序工作量大一個量級。
- spec 的效能節只提預篩,沒有總預算分配。

**3. 「未定」門檻太低,讓 dev 收據放行 prod 部署**
severity: major
blocking: 是(閘可被一個無關的收據通過)
引句:「「未定」要同叢集代號任一 namespace 一張」
- 我實測 `kubectl apply --dry-run=client -o json -k <dir>`,叢集不可達時直接報 `failed to download openapi: ... localhost:8080/openapi/v2?timeout=32s`。
- 所以 dry-run 要連 API server 取 openapi 或做 mapping。
- 連得上但慢(AKS)時,10 秒上限很容易爆。CRD 沒裝時,ScaledObject 之類也會失敗。
- 失敗一律記「未定」。
- 場景:`kubectl apply -k k8s/overlays/prod` 在 10 秒內沒跑完 dry-run,記成「未定」。agent 之前驗過 dev 並有通過收據,prod 部署就被這張 dev 收據放行。
- 「不可逆」節寫「`--dry-run=client` 不送到伺服器」,與實測不符(送出的是 openapi 與 discovery 請求)。
- 另外,範圍裡「`--context` 帶不帶進 dry-run」只寫了 `--kubeconfig`。順序是先定 namespace 再定叢集代號,dry-run 可能打到錯的叢集。

**4. 指令辨識的前綴和全域旗標沒定義**
severity: minor
blocking: 否(已知記不到清單可再補,且寫明不宣稱擋得住)
- 名詞定義「某一段的執行檔是 `kubectl` 或 `helm`」。
- `timeout 60 kubectl apply ...`、`sudo kubectl ...`、`env KUBECONFIG=x kubectl ...`、`xargs -n1 kubectl delete`、`command kubectl ...`、`/usr/local/bin/kubectl ...`,執行檔都不是第一個詞。
- 已知記不到清單沒列這些。
- 「kubeconfig 路徑」只認段首 `KUBECONFIG=`,不認 `env KUBECONFIG=`。
- 全域旗標在子指令前有值的情況沒說怎麼略過:`kubectl --context kind-lab apply`、`helm --kube-context x upgrade`。naive 取第一個非 `-` 詞會取到 `kind-lab`。
- S9 只測 `-n dev set image`。

**5. 動詞清單漏改叢集的子指令**
severity: minor
blocking: 否
- 我用 `kubectl --help` 查,清單沒列這些會改叢集的子指令:`run`、`expose`、`cordon`、`uncordon`、`drain`、`taint`、`cp`、`debug`、`certificate approve`。
- `kubectl delete namespace prod` 的目標 namespace 是參數,不是 `-n`。待驗收會記成 context 預設 namespace,收據對不到 prod。

**6. helm 與 kubectl 的 `--dry-run` 值沒窮舉**
severity: minor
blocking: 否
引句:「helm `--dry-run`(不帶值或值是 `client`、`server`)才不算」
- `helm uninstall --help` 的 `--dry-run` 是布林旗標,只有 `--dry-run`、`--dry-run=true`、`--dry-run=false` 三種寫法。
- `--dry-run=true` 不在「client/server/不帶值」裡,會被當成真部署,誤記待驗收。
- `--dry-run=false` 也沒規則。

**7. S10 的第 5 個輸入是不存在的指令**
severity: minor
blocking: 否
- 輸入:`kubectl rollout restart deploy -A`。
- 我實測 `kubectl rollout restart` 和 `kubectl scale` 都回 `unknown shorthand flag: 'A'`。這個輸入會走工具呼叫失敗後事件,不是成功路徑。
- 會記成「全部」的真實指令形狀要重選,例如 `kubectl delete ... -A`、`kubectl label ... -A`。

**8. 正式的基準與收據生命週期有缺口**
severity: minor
blocking: 否
- 讀不到 `CLAUDE_CODE_SESSION_ID` 時「收據不綁會談」。基準檔鍵怎麼取沒寫。兩個不同會談對同一 {叢集代號、namespace} 可共用基準。
- 基準「留到下一次 `start` 為止」,沒有逾期。昨天 `start` 之後今天只跑 `finish`,累計數字差距涵蓋一整天。
- `finish` 不重取 deployment generation。若在 `start` 與 `finish` 之間重新部署,`finish` 可通過,收據 start 時刻早於新待驗收,收工擋仍擋。agent 會看到「finish 通過卻還在擋」,spec 沒有對應訊息。

**9. 部署剛 apply 完立刻 `start`,會寫「沒過」收據並印不要退版**
severity: minor
blocking: 否
- 擋下訊息在部署後印「`start` 兩行指令」,agent 跟著立刻跑 `start`。
- 此時 rollout 通常還沒完成,結束碼 1,印出「不要自己退版,先問人」,並依範圍 1 寫下沒過收據。
- 範圍 1 的收據規則與 S5 的「不記基準」沒明說 `start` 失敗要不要寫收據。
- 「還沒完成」更像結束碼 3。

**10. 多佇列與混合結束碼的優先序沒寫**
severity: minor
blocking: 否
- 同一工作負載有兩條佇列(例如主佇列加死信佇列),其中一條兩個增量都是 0。S3 沒說是逐條還是合併判。逐條判會讓這個 workload 永遠結束碼 1。
- 同時出現「某佇列計數倒退(2)」和「另一個佇列沒在處理(1)」時,結束碼優先序與收據寫不寫都沒寫。
- 範圍 1 寫「只有 0 寫通過收據、1 寫沒過收據,2 與 3 不寫」。

**11. RabbitMQ 取數的邊界**
severity: minor
blocking: 否
- 用 `basic_get` 輪詢的 worker,處理數在 `get` 或 `get_no_ack`,不在 `ack` 或 `deliver_no_ack`。
- 這種 worker 的 consumers 恆為 0,處理增量恆為 0。S17 沒涵蓋。
- 「Secret 或鍵名不存在、...、HTTP 401/403/404」一律結束碼 2。宣告的佇列在 broker 上不存在(404)等同「新版沒在處理」,卻歸類成驗不了,收工擋只能靠放棄指令跳過。

**12. 放棄指令與 pending.jsonl 的併發、與「全部/未定」的指名**
severity: minor
blocking: 否
- 併發節只保證附加。放棄指令「清掉待驗收」要重寫或截斷檔案。`read` 到 `rewrite` 之間若有鉤子附加,那一筆會丟,待驗收靜默消失。
- 待驗收是「全部」或「未定」時,放棄指令要帶什麼 `--namespace` 才能清,沒寫。
- 「判不出」環境的待驗收只能指名清除,但訊息要印出可指名的值,spec 沒保證。

**13. 4KB 單行上限與原始指令欄位**
severity: minor
blocking: 否
- 「單行小於 4KB」,但每筆含「原始指令」。
- 長指令(內嵌 base64 或長 `-p` JSON)超過上限時,沒寫截斷或轉義規則,原子附加的前提不成立。

### 驗收清單格式、條款、預期值表與其他節

**14. `observe_seconds` 邊界只測了 0**
severity: minor
blocking: 否
- S20 只用 0,沒測 9、10、600、601。
- 沒寫非整數(`60.0`、`"60"`、`true`)怎麼處理。Python 的 `bool` 是 `int` 子類別,實作可能放行。

**15. 交叉引用與其他**
已讀,無 finding:
- 交叉引用中 `Projects/K8s與RabbitMQ代理操作實驗_調研`、`Projects/Codex工作流整合_調研`、`Projects/進度從提交推導_計劃`、`Systems/代理繞閘問人`、`Systems/hook信任邊界`、`Systems/回合結束寫法檢查` 都存在。
- `Systems/部署後驗收` 是新增節點,符合 lands_in 的「將新增」。

### 實務隱患鏡頭

- 金流、對外送出:已讀,「已排除」站得住。只多一點:#3 說明 dry-run 會連叢集,但那是使用者自己的叢集。
- 正式環境不可逆:「驗收全程唯讀」站得住,S7 守。但「`--dry-run=client` 不送到伺服器」這句不成立(#3),請改寫。
- 回滾:兩階段撤除的描述與 `merge-claude-settings.py` 的現有機制一致。
- helm 本機有。`kubectl diff` 沒有 `--dry-run` 旗標(`--help` 查過),與規則一致。

### 固定席判讀

**代理繞閘問人 / hook信任邊界**
- 判不影響。新鉤子只複製切段函式與可信來源解析,不改既有檔。
- 前提是 S26 的守衛名單確實涵蓋新檔。spec 已寫。
- 注意:既有鉤子的切段只處理遮罩、拆指令替換、斷詞、去導向,不處理 #4 的前綴(`timeout`、`sudo`、`env`、`xargs`)。複製不補這個洞。

**回合結束寫法檢查**
- 判不影響。名額標記用不同前綴 `.deploy-`,`_claim_mark` 共用同一目錄。
- `_claim_mark` 遇任何 OSError 回 False,也就是不擋。
- spec 用的「同批只擋一次」與既有鉤子相同,語意一致。
- 前述 #1 是新鉤子自己的指紋定義問題,不是既有節點被破壞。

最嚴重 severity 是 major,blocking 共 3 條(#1、#2、#3)。
