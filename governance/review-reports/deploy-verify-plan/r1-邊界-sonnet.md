severity: major

我讀完整份 spec,並對照 `scripts/merge-claude-settings.py`、`scripts/hooks/claude/stop-lint-hook.py` 和 `scripts/lumos` 查證。kubectl 和 helm 的 `--help` 我直接跑過。

交叉引用都核對過。`Systems/hook信任邊界` 在凍結提交 4661be15 裡存在,我用 `git cat-file` 確認。工具附的「找不到」是會談目錄的問題。`Systems/部署後驗收` 是計劃要新增的節點。

固定席:附上的只有兩個連結節點,沒有固定席。我判這份設計不會破壞「回合結束寫法檢查」的行為。
- 它只是照同樣形狀另開一支鉤子,沒有改 `stop-lint-hook.py`。
- 它的擋下紀錄是自己的指紋,和 `stop-lint-hook.py` 各算各的。

### F1 部署指令的辨識規則沒有定義
severity: major
blocking: 是,不改的話實作者必須自己發明解析規則,不同實作會漏記或誤記部署。
- 段落:範圍/名詞「部署指令」、〈收工擋怎麼接〉、S9。
- 引句:「`kubectl rollout restart`、`kubectl scale`、`helm install`、`helm upgrade`、`helm rollback`」
- 問題:spec 只給了動詞清單,沒說怎麼把一整串 Bash 切成指令。以下情況照 spec 寫都無法確定結果:
  - 管線、`&&`、`;`、子殼層、`$(…)`、變數,例如 `$KC apply`。
  - `kubectl apply --dry-run=client -o yaml -f x | kubectl apply -f -`:試跑旗標要整串判還是逐段判。整串判會漏記真正的第二段。
  - 動詞清單漏了常見的改負載指令:`patch`、`edit`、`replace`、`create`、`delete`、`set env`、`set resources`、`autoscale`、`annotate`、`label`、`helm uninstall`。實驗裡「worker 被直接改慢」多半就是 patch 或 set env。
  - `helm upgrade --install` 沒被點名。
- 佐證:
  - file: `scripts/merge-claude-settings.py:299-323` 的 `_codex_entries` 沒有任何指令解析可借用。
  - `helm upgrade --help` 的 `--dry-run` 是 `string[="unset"]`,可帶 `none`、`client`、`server`。S9 只寫了 kubectl 的 `--dry-run=none` 照記,helm 的 `--dry-run=none` 沒寫。
  - `kubectl rollout restart --help` 顯示可吃多個資源、`-f`、`-k`、`--selector`。spec 沒說多資源怎麼記。

### F2 驗收清單的空值與缺項沒有定義,範例本身會空過
severity: major
blocking: 是,會做出空過的閘(收據寫了「通過」卻什麼都沒驗)。
- 段落:〈驗收清單格式〉、S6、S13。
- 引句:「"prod": { "production": true, "source": {"kustomize": "k8s/overlays/prod"}, "workloads": [] }」
- 問題:範例裡的 prod 是 `workloads: []`。照 spec 它「全部檢查通過」,會寫出一筆沒驗任何東西的收據,收工就放行。這跟「沒清單只驗就緒」那條裁定矛盾。其他沒定義的情況:
  - 待驗收的 context 或 namespace 不在清單裡。這很可能發生,因為 namespace 判定有「context 預設」、「全部」等回退。這時算沒清單、算失敗、還是算通過?退版提示取哪一句?
  - 清單 JSON 損壞,或 `observe_seconds` 為 0、負數、字串、極大。`observe_seconds=0` 時兩次取樣同一瞬間,必然兩個增量都 0,永遠判「沒有流量」。
  - `queues: []`、`queues[].kind` 缺漏、`deployment` 空字串。

### F3 「新版本全部就緒」的判準有三個洞
severity: major
blocking: 是,會做出「剛 apply 就誤判通過」或「舊 Pod 還在 ack」的假陽性。
- 段落:〈驗收指令怎麼判〉第一列、S5。
- 引句:「`kubectl get deployment -o json` 的 updatedReplicas、readyReplicas 對 replicas」
- 問題:
  - 沒比 `metadata.generation` 與 `status.observedGeneration`。apply 後控制器還沒處理時,status 仍是舊版的全就緒,會立刻通過。`kubectl rollout status` 就是為此才檢查這個欄位。
  - 沒說「replicas」是 `spec.replicas` 還是 `status.replicas`。只對 `spec.replicas` 比的話,滾動更新中舊 Pod 還在時也過得了。此時舊 Pod 仍在 ack,觀察期的處理數增量可能來自舊版,正好蓋掉「新版接錯佇列」這個要抓的情境。
  - Deployment 的 status 欄位為 0 時 JSON 會省略(`updatedReplicas` 缺席)。spec 沒說缺欄位當 0,只有 S17 對 `message_stats` 講了。
  - `spec.replicas=0` 時 0 對 0 直接通過。
- 補充:KEDA 的 `minReplicaCount` 預設就是 0,欄位缺席時要當 0。S17 與第三列的「最少副本數是 0」沒講缺席怎麼讀。

### F4 namespace 四步判定在怪輸入下沒有結果
severity: major
blocking: 是,判錯會記錯待驗收,收據永遠對不上、擋工變成死局或誤放行。
- 段落:〈收工擋怎麼接〉第二點、S10。
- 引句:「指令帶 `-n` 或 `--namespace`;`apply -k <資料夾>` 跑 `kubectl kustomize <資料夾>` 讀輸出裡的 namespace;`apply -f <檔>` 讀檔裡的 namespace」
- 問題,逐項:
  - `-f -`(標準輸入,常搭 heredoc)讀不到檔,會掉到 context 預設,記成錯的 namespace。
  - `-f <目錄>`、多文件 YAML、`kustomize` 輸出含多個 namespace:spec 寫「讀 namespace」是單數,沒說取哪個或全記。
  - 沒涵蓋 `-n=dev`、`-ndev`、`--namespace dev` 等寫法,也沒涵蓋 `-A`。
  - `-n` 與檔內 namespace 衝突時,kubectl 會報錯。spec 照樣取 `-n`。
  - Bash 內先 `cd` 再用相對路徑時,鉤子的 cwd 不是指令執行時的 cwd。
  - `-f` 或 `-k` 指到遠端網址時,鉤子要跑 `kubectl kustomize <遠端>`,會在 PostToolUse 內連網路。逾時怎麼辦沒寫。連失敗時是記「全部」還是放棄記錄,也沒寫。spec 只在〈實務隱患〉「對外送出」處提到 `diff -k` 的遠端 base。
  - 資料夾路徑若以 `-` 開頭,直接丟給 `kubectl kustomize` 會被當旗標。
  - 叢集代號讀「目前的 context」,不理 `--kubeconfig` 或行內 `KUBECONFIG=… kubectl`。驗收時又用預設 kubeconfig,可能連到別的叢集。
  - 單一指令改了多個 namespace(`kubectl rollout restart deploy -A`)的判定沒寫。
- 預算:`HOOK_BUDGET` 表要給這支鉤子一個值(file: `scripts/merge-claude-settings.py:110`),spec 只說「鉤子時限表」要補,沒說這種呼叫的上限。

### F5 `--waive` 不知道自己是哪個會談
severity: major
blocking: 是,放棄指令無法實作成 spec 寫的樣子。
- 段落:名詞「放棄指令」、〈收工擋怎麼接〉放棄一條、S14。
- 引句:「`lumos deploy-verify --waive --note "<理由>"` 清掉本會談所有待驗收」
- 問題:待驗收按會談記,會談編號只在鉤子 payload 的 `session_id` 裡。agent 在 Bash 裡跑 `lumos deploy-verify --waive` 沒有 payload,spec 沒說怎麼取得會談編號。
- 佐證:file: `scripts/lumos:92549-92554` 已有用環境變數 `CLAUDE_CODE_SESSION_ID` 讀自己會談編號的先例。spec 沒指它,Codex 或沒這個變數時退回什麼也沒說。

### F6 待驗收永不過期,收據只比「寫入時間」
severity: major
blocking: 是,會有擋不掉也過不了的死局,也會有被舊驗收蓋掉新部署的漏洞。
- 段落:名詞「待驗收」「驗收收據」、S11、S12。
- 問題:
  - 待驗收沒有到期、沒有去重。叢集已刪、不可達、不在清單裡的待驗收,每回合都擋,只能 waive。agent 可以隨手 waive(只要 4 個字),等於一個無意義的儀式。
  - 「收據時間更晚」比的是收據寫入時間(驗收結束時)。90 秒觀察期間若又下了新部署,收據時間會晚於那筆新待驗收,新部署被舊驗收當作已驗。收據應記驗收開始時間,拿它跟待驗收比。
  - 子代理的部署記在主會談:spec 說子代理的 hook 事件帶同一 session 編號,但沒有查證來源,我也沒在 repo 找到佐證。

### F7 沒有回合編號時,「擋一次」無法執行
severity: major
blocking: 是,可能做出無限擋或永不擋的鉤子。
- 段落:名詞「收工擋/批」、S11。
- 引句:「同一回合同一個指紋只擋一次」
- 問題:去重靠回合編號(`prompt_id`)。背景任務或排程喚醒的回合沒有記到起點,spec 沒說這時怎麼辦。
- 佐證:file: `scripts/hooks/claude/stop-lint-hook.py:421-433` 在沒記到起點時直接放行並印「不檢查」。這支新鉤子若照抄,背景喚醒的回合就放行(漏擋)。若不抄、改成每次都擋,則沒有回合編號就沒法去重,Claude 一直被續跑。spec 必須明寫取哪一邊。

### F8 觀察期間對上 Bash 工具逾時,多佇列時間沒算
severity: major
blocking: 是,預設 90 秒加 port-forward 與 `kubectl get` 容易超過 Bash 工具預設的 120 秒,驗收會被砍掉。
- 段落:範圍 1、〈驗收清單格式〉`observe_seconds`。
- 問題:
  - 驗收指令在 agent 的 Bash 裡同步跑。預設 90 秒觀察,加上 `kubectl get deployment`、`scaledobject`、`hpa`、讀 Secret、`kubectl diff`,很容易超過 Bash 工具預設的 120 秒逾時。逾時後驗收被殺,不會寫收據,port-forward 變孤兒。
  - 沒說多個佇列或多個 workload 是「一次全取樣、睡一次、再全取樣」,還是逐個各睡 90 秒。寫成後者,N 個佇列要 N×90 秒。
  - 被 SIGTERM 時要關 port-forward 並避免寫半份收據,spec 只說「結束時關掉」。
  - `observe_seconds` 極長(例如 3600)沒有上限。

### F9 管理介面連線的失敗路徑沒定義
severity: major
blocking: 是,這是驗收的核心資料來源,每一種失敗都會落在 spec 沒說結果的地方。
- 段落:〈驗收指令怎麼判〉「管理介面的連法」、〈驗收清單格式〉`management`。
- 引句:「驗收指令開一個 `kubectl port-forward service/<名稱> <本機埠>:<埠>`,帳密從清單指定的 Secret 讀」
- 問題:
  - 本機埠被占用:spec 寫的是 `<本機埠>:<埠>`,沒說本機埠怎麼選。同時跑兩個驗收(兩個會談、兩個 namespace)必撞埠。要用 `:<埠>` 讓 kubectl 自選並解析 `Forwarding from` 輸出,或自己找空埠。
  - port-forward 起來要等就緒才送 GET,沒寫。
  - port-forward 綁在單一 Pod 上,Pod 被換掉後連線斷,觀察中途會失敗。
  - Secret 不存在、鍵名缺漏、`kubectl get secret` 無權限:結果是失敗(印原因)、略過、還是通過,沒寫。
  - RabbitMQ 管理外掛未啟用、回 401/403、需要 TLS、帳號沒有 monitoring 標籤:同上,沒寫。
  - `management.service` 沒有 namespace 欄位,預設跟 workload 同 namespace,但 RabbitMQ 常在另一個 namespace。
  - vhost 為 `/` 時 API 路徑要編成 `%2F`,spec 的 `GET /api/queues/<vhost>/<佇列>` 沒提。
  - 佇列名稱含特殊字元要編碼。
  - 兩次取樣之間 broker 重啟時累計數字會歸零,增量變負。spec 沒說遇到負增量怎麼判。

### F10 「沒有流量」的提示會叫 agent 往正式佇列塞測試訊息
severity: major
blocking: 是,會誘導不可逆的動作,而且「已排除」那幾條沒涵蓋到。
- 段落:〈驗收指令怎麼判〉第四列、S3、〈實務隱患〉「已排除:金流/不可逆」「誤判風險」。
- 引句:「印「觀察期間沒有流量,無法判斷:先送一筆測試訊息再驗」」
- 問題:這句提示沒有受 `production` 旗標控制,任何環境都印。對正式環境的訂單或付款佇列,agent 照做會真的觸發下游處理。〈實務隱患〉說「對不能灌測試訊息的正式環境要人用放棄指令」,但這需要人事先知道,而提示本身在引導 agent 去灌。
- 「金流」「不可逆」的排除理由只講驗收本身唯讀,這成立。但整個流程的下一步(灌測試訊息)沒被排除。

### F11 agent 自己能對正式環境放棄驗收
severity: minor
blocking: 否,spec 已自述這是有留痕的出口,實作不會因此做錯;只是正式環境的「先問人」不具約束力。
- 段落:〈收工擋怎麼接〉放棄一條、〈要人裁〉第一項。
- 引句:「放棄指令 agent 自己也能跑,這是有留痕的出口,不是只給人的開關」
- 問題:正式環境「不要自己退版,先問人」只是印字,agent 隨時可以用 4 個字的理由放棄。這跟「不自動回滾」是兩回事,但沒有把 `production` 為 true 的放棄動作區分出來。

### F12 待驗收與收據的儲存:併發、位置
severity: minor
blocking: 否,實作者可以用 append-only 或原子寫入自行解決;但 spec 沒要求,有漏記風險。
- 段落:名詞「待驗收」「驗收收據」。
- 問題:
  - Claude 可能同時跑多個 Bash,多個 PostToolUse 鉤子對同一會談的待驗收並行讀改寫,會丟更新。
  - 收據存「本機快取」,沒說是否以 repo 區分。兩個 repo 用同一個 context 與 namespace 名稱(例如 `kind-lab`/`dev`)時,A 專案的通過收據會讓 B 專案的待驗收放行。
  - `.lumos/deploy-checks.json` 在哪個目錄找(cwd 或 git 根)也沒寫。

### F13 預篩只認「kubectl」「helm」字樣,常見包裝呼叫完全不經過
severity: minor
blocking: 否,spec 已寫「不宣稱擋得住刻意繞過」;但「非刻意」的包裝也漏了,範圍描述沒如實列出。
- 段落:〈實務隱患〉守衛面、〈收工擋怎麼接〉預篩。
- 問題:`./deploy.sh`、`make deploy`、`skaffold run`、別名 `k apply`、kubectl 外掛 `kubectl argo rollouts`、`kubectl-foo` 都不含可辨識的動詞組合或根本不含字樣,記不到。「Python 腳本」之外還有這些常見路徑,建議在已知漏洞裡列出,免得治理帳的 REVISIT 把「從沒擋下」誤當成沒部署。

### F14 S7 與預期值表不一致
severity: minor
blocking: 否,只是測試期望文字不一致,實作者看得出以哪個為準。
- 段落:S7、預期值表 S7。
- 問題:S7 條款允許 `get、kustomize、diff、port-forward、config`,預期值表只寫「get、kustomize、diff、port-forward」。S7 同時禁了 `set`,但 `kubectl config set-context` 屬 `config`,邊界沒說明。

### 逐節狀態
- 名詞、範圍、不做、做法、PRIOR-ART、RETIRE-IF、REVISIT:已讀,沒有 finding(另見 F1、F13 對範圍與預篩的補充)。
- 與程式碼現況的對照:
  - 「PostToolUse 那段註解」存在,位於 file: `scripts/merge-claude-settings.py:256-259`,且該事件目前是空陣列。
  - `_codex_entries` 對未列特例的事件確實原樣複製,所以 S18 需要的跳過邏輯是真的缺口。
  - repo 裡沒有現成的 `PostToolUseFailure` 註冊。
  - 「已撤除、換成空殼」兩階段撤除在 `scripts/test_lumos.py:815` 有對應測試,我沒有逐字核對 spec 描述的清單名稱。
- 實務隱患鏡頭逐類:
  - 併發:有隱患(F6、F9、F12)。
  - 效能:有隱患。預篩不中不開子程序(spec 已處理),但預篩一中就要跑 Python 加 `kubectl kustomize`,時限見 F4。
  - 資源:有隱患(F8、F9),port-forward 子程序可能變孤兒、本機埠被占。
  - 回退:`gate=off` 與兩階段撤除寫得清楚,沒有 finding。
  - 金流:排除理由只在驗收本身站得住,不涵蓋 F10 的後續動作。
  - 對外送出:大致站得住,但遠端 kustomize base 也會在鉤子裡被抓(F4),不只 `diff -k`。
  - 正式環境不可逆:驗收唯讀站得住,但 F10 的測試訊息和 F11 的放棄出口沒有被排除。

最嚴重 severity 是 major,blocking 共 10 條(F1 到 F10),minor 4 條(F11 到 F14,blocking 否)。
