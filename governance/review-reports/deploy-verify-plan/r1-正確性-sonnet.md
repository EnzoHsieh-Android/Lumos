severity: major

我讀完整份 spec,也對過程式碼。程式碼方面,我讀了 `scripts/merge-claude-settings.py`、`stop-lint-hook.py`、`_hookevent.py`、`_hookshared.py`,並實測了 lumos 的啟動時間。

交叉引用核對結果:`[[Projects/K8s與RabbitMQ代理操作實驗_調研]]`、`Codex工作流整合_調研`、`進度從提交推導_計劃` 和 `Systems/hook信任邊界` 都存在。`Systems/部署後驗收` 是 spec 標明要新增的節點。`t_deploy_*` 測試名在 `scripts/test_lumos.py` 找不到,但 spec 本來就是還沒實作的計劃,不算問題。

### finding 1:部署指令清單比自己的定義窄
- 段落:〈名詞〉部署指令。
- 引句:「會改變叢集上工作負載的指令——`kubectl apply`、`kubectl set image`、`kubectl rollout undo`、`kubectl rollout restart`、`kubectl scale`、`helm install`、`helm upgrade`、`helm rollback`」
- 問題:定義寫「會改變工作負載的指令」,清單卻只列八個。`kubectl patch`、`edit`、`replace`、`set env`、`set resources`、`annotate`、`create`、`delete`、`rollout pause/resume` 都不在裡面。改 env 或 patch 一個 Deployment 可以直接把佇列名改錯,一樣會出現「Pod 就緒但沒在工作」。這類指令不記待驗收,收工擋對它完全放行。
- 佐證:file: `docs/lumos-toolchain-knowledge/Projects/K8s與RabbitMQ代理操作實驗_調研.md:31-37`。實驗裡 Haiku 用 KEDA 暫停標記縮容,那是 annotate,不在清單內。「worker 被直接改慢」也是改設定。S9 的測試只涵蓋清單內的指令。
severity: major
- blocking: 是。不改的話,實作者會把清單當完整,放過沒驗收的變更。

### finding 2:dry-run 豁免和待驗收記錄以「一次 Bash 呼叫」為單位,不是以單條 kubectl 為單位
- 段落:S9、〈收工擋怎麼接〉第一點。
- 引句:「帶 `--dry-run=client` 或 `--dry-run=server`(helm 是不帶值的 `--dry-run`)的指令與 `kubectl diff` 不記」
- 問題:常見寫法是 `kubectl apply -f x --dry-run=client -o yaml | kubectl apply -f -`,或 `kubectl apply --dry-run=server -f x && kubectl apply -f x`。同一行裡有 dry-run 又有真的 apply。依 spec 字面「帶旗標的指令不記」,整行被豁免,真的部署沒被記錄,等於放過沒驗收的部署。
- 同一類問題:`a -n dev && b -n prod` 或 `for ns in dev prod; do kubectl apply -n $ns` 只記一個 namespace 或 context。`-f -`(stdin)讀不到檔案內容。`-f` 的檔案裡有多個 namespace 時沒定義取哪一個。`-n=dev` 這類寫法沒規定。hook 事後讀的 `current-context` 也看不到該次呼叫前面加的 `KUBECONFIG=`。
- 佐證:S9、S10 的輸入全是單條指令。
severity: major
- blocking: 是。實作者會做成「整行判一次」,把真的部署漏掉,或把 namespace 記錯。

### finding 3:待驗收時間和收據時間沒定義取哪個時刻,兩個方向都會判錯
- 段落:〈名詞〉待驗收和驗收收據、S11、S12。
- 引句:「有待驗收而沒有時間更晚、同叢集代號同 namespace 的通過收據,就擋下收工」
- 問題:待驗收的時間是 PostToolUse 觸發的時刻,也就是整個 Bash 呼叫結束之後。收據時間是驗收結束的時刻。
  - 誤擋:agent 寫 `kubectl apply … && lumos deploy-verify …`(很自然的寫法)。收據在呼叫中間寫下,待驗收在呼叫結束才記,時間晚於收據,於是一次正確的驗收被當成沒驗收。
  - 放過:驗收跑 90 秒觀察期,期間若又有一次部署(子代理並行),它的待驗收時間早於收據結束時間,被判成「已驗收」,但驗收看的是更早的狀態。
- 修法:收據取驗收開始的時刻,待驗收取指令開始的時刻,spec 要明寫。
severity: major
- blocking: 是。

### finding 4:沒流量時的指示順序自相矛盾,會變成必擋迴圈
- 段落:判定表「觀察期間有被處理」、S3、〈要人裁〉第二點。
- 引句:「兩個增量都是 0:印「觀察期間沒有流量,無法判斷:先送一筆測試訊息再驗」」
- 問題:增量是開始與結束兩次取值的差。agent 照字面先送訊息、再跑驗收,這筆訊息在第一次取值之前就已經算進基準,增量仍是 0,再次判沒過。訊息要在觀察期間內送進去才有用,但驗收指令是前景阻塞,agent 沒辦法在它跑的時候送(除非另開背景程序)。spec 沒有提供 `--probe` 之類的機制,也沒說明怎麼在觀察期內送訊息。
- 後果:每個流量稀疏的環境都擋不過,最後只能走放棄指令。
severity: major
- blocking: 是。

### finding 5:「灌測試訊息」的指示會在正式環境觸發不可逆動作,〈實務隱患〉的「已排除」站不住
- 段落:〈實務隱患〉已排除:金流與不可逆、〈誤判風險〉。
- 引句:「照裁定由 agent 灌一筆測試訊息,對不能灌測試訊息的正式環境要人用放棄指令」
- 問題:這份計劃只在說明文字裡區分了正式環境,卻沒有在驗收輸出裡區分。S3 預期輸出對所有環境印同一句「先送一筆測試訊息再驗」。agent 會照做,往 prod 的 orders 佇列送訊息。實驗場地的 worker 手動 ack、不做冪等(實驗調研〈場地〉),真實的訂單 worker 可能因此建單、扣款或出貨。
- 判斷:「已排除:金流」「已排除:不可逆」只對驗收指令本身成立,對它引導出的後續動作不成立。S8 已經分了正式與否,S3 卻沒分。
severity: major
- blocking: 是。

### finding 6:port-forward 的埠、收掉方式和逾時沒定義
- 段落:〈驗收指令怎麼判〉管理介面的連法。
- 引句:「驗收指令開一個 `kubectl port-forward service/<名稱> <本機埠>:<埠>`」
- 問題:
  - 本機埠沒寫是固定還是隨機。固定時,同一會談兩個子代理或兩個會談同時驗收不同 context,第二個 port-forward 綁不上。更糟的是 urllib 連到第一個的轉發,拿 dev 的數字判 prod,造成跨環境的假通過。
  - 「結束時關掉」只涵蓋正常結束。觀察 90 秒,加上 kubectl 啟動、讀 Secret 與 diff,總時間逼近 Claude Code 的 Bash 預設逾時 120 秒。逾時被殺時沒有清理規則,會留下孤兒 `kubectl port-forward` 程序。
  - 沒說明 port-forward 啟動失敗或帳密錯誤時的結束碼與訊息。
severity: major
- blocking: 是。實作者會選固定埠,產生跨環境誤判與程序洩漏。

### finding 7:待驗收與收據的儲存位置、格式、併發寫入和「本會談」的取得方式都沒寫
- 段落:〈名詞〉驗收收據、〈收工擋怎麼接〉放棄、子代理那條。
- 問題:
  - spec 只說「本機快取」。同一會談的兩個子代理(PostToolUse 可並行觸發)同時對待驗收做讀改寫,會丟掉一筆,結果是漏擋。兩個會談同寫收據檔也一樣。既有的做法是單寫者原子替換(`_on_prompt` 用 tmp 加 `os.replace`),並不適用於這種多寫者清單。
  - `--waive` 是 agent 從 Bash 跑起來的 lumos 子程序,它必須知道「本會談」,但 spec 沒說從哪取(程式碼裡有人用 `CLAUDE_CODE_SESSION_ID`,見 `scripts/lumos:92554`)。子代理的 Bash 是否帶同一個值也沒驗,而「子代理共用 session_id」的主張目前只在其他計劃筆記裡出現。
  - 新鉤子註冊了送出提示事件來「記回合起點」,但既有 `stop-lint-hook.py` 已經每次都寫 `~/.cache/lumos/stop-turn/<會談>`。spec 沒指定另開哪個檔。若寫到同一檔會蓋掉 stop-lint 的起點紀錄,讓它整回合判「沒記到起點」。Stop 的 payload 本身就帶回合編號,這個事件可能根本不需要註冊。
- 對固定席的判定:這個重複寫入點若不另開檔,會破壞 `回合結束寫法檢查` 宣稱的回合起點行為。
severity: major
- blocking: 是。

### finding 8:鉤子預篩太寬,每次 `kubectl get` 都啟動整支 lumos,Stop 也沒有預篩
- 段落:〈收工擋怎麼接〉第一點、〈實務隱患〉效能、REVISIT 2027-03-10(量耗時)。
- 引句:「指令裡沒有 `kubectl` 也沒有 `helm` 就直接結束,不開子程序」
- 問題:只要字串含 `kubectl`(包含 `get pods`、`logs`、`describe`),就會啟動可信 lumos 的 `--record-hook`。我實測 `python3.14 scripts/lumos --help` 要 1.2 到 3 秒(`scripts/lumos` 約 95000 行)。每個讀取類 kubectl 命令因此多等數秒,而 REVISIT 只量「不含 kubectl」的呼叫,量不到這個最大的成本。
- 另一處:收工事件也沒說預篩,等於每個專案、每次收工都啟動一次 lumos。
- 修法:動詞預篩(只有 apply、set、rollout、scale、helm install 等才往下跑)可以放在鉤子裡,收工則先檢查有沒有待驗收檔。
severity: major
- blocking: 是。

### finding 9:驗收清單缺項、空項和「全部」的語意沒定義,範例本身會自動放行
- 段落:〈驗收清單格式〉範例、〈名詞〉「全部」、S16。
- 引句:「"prod": { "production": true, "source": {"kustomize": "k8s/overlays/prod"}, "workloads": [] }」
- 問題:
  - 範例的 prod 是 `workloads: []`,這時沒有任何檢查可跑,驗收等於空過,卻寫下通過收據。正式環境反而最容易被放行。
  - 清單存在,但 `--context` 或 `--namespace` 不在清單裡,spec 沒說怎麼辦(S13 只處理「沒有清單檔」)。待驗收記成「全部」時,若該 context 在清單裡 `namespaces: {}`,「每個 namespace 都有收據」成立得很空,不用任何收據就放行。
  - `deployment` 欄位必填,但「清單有此 context、此 namespace、workloads 為空」時沒有任何就緒檢查。
severity: major
- blocking: 是。

### finding 10:就緒檢查沒看 `observedGeneration`
- 段落:判定表「新版本全部就緒」。
- 問題:只比 `updatedReplicas`、`readyReplicas` 對 `replicas`。`kubectl set image` 之後、控制器還沒處理新規格時,舊狀態的這三個數字也相等,驗收會通過。搭配 finding 3 的 `&&` 串接寫法,這個時間窗最容易被撞到。
severity: minor
- blocking: 否。多數情況下控制器很快追上,真的撞到也還有後面的佇列檢查擋。

### finding 11:處理數是佇列整體的數字,不綁定被驗收的那個工作負載
- 段落:判定表「佇列有人接」與「觀察期間有被處理」。
- 問題:同一佇列若有另一個舊 Deployment 或舊 Pod 在消化,`ack` 增加與 `consumers ≥ 1` 就會成立,新版其實是壞的也過。累計數也可能因 broker 重啟或佇列重建而歸零,結束值小於開始值,增量為負,spec 沒寫怎麼判。
severity: minor
- blocking: 否。單人單 worker 的目前情境不太會遇到,而且是已知的取捨。

### finding 12:`GET /api/queues/<vhost>/<佇列>` 沒說要網址編碼
- 段落:判定表與清單範例 `"vhost": "/"`。
- 問題:vhost `/` 必須編成 `%2F`,實驗調研裡的 curl 也是這樣寫(`/api/queues/%2F/orders`),spec 沒寫。實作者照字面拼網址會得到 404,再被判成沒過。
severity: minor
- blocking: 否。第一次實測就會發現,不會做出壞系統。

### finding 13:失敗路徑會記下實際沒生效的部署,「擋一次」也讓失敗的驗收可以直接放行
- 段落:〈收工擋怎麼接〉第一點、S11。
- 問題:
  - 工具呼叫失敗後事件也記待驗收。連線失敗或 YAML 驗證失敗的 apply 其實沒改任何東西,仍會觸發一次要跑 90 秒、還要有流量的驗收。
  - 主要情境(S1,新版壞掉)驗收結束碼 1,agent 沒修好直接再收工,同回合同一批已擋過,第二次直接放行。「沒跑過一次通過的驗收就在收工時擋下」只在第一次收工成立。〈範圍〉開頭有交代「每回合同一批擋一次」,所以這是設計取捨,不是疏漏。
severity: minor
- blocking: 否。

### finding 14:S7 允許的子指令與預期值表對不起來;結束碼只定義到「沒過」
- 段落:S7、預期值表 S7。
- 引句:「不得出現 apply、patch、delete、scale、set、rollout undo、rollout restart、exec」
- 問題:條款允許 get、kustomize、diff、port-forward、config,預期值表只列前四個,少了驗收讀 context 會用到的 `config`。
- 另外:清單格式錯誤、kubectl 不存在、管理介面連不上這類「不是工作負載沒過」的錯誤,沒有指定結束碼與訊息。
severity: minor
- blocking: 否。

### finding 15:鉤子內執行 `kubectl kustomize`,時限和遠端 base 沒交代
- 段落:〈收工擋怎麼接〉namespace 判定、〈實務隱患〉對外送出。
- 問題:namespace 判定要在 PostToolUse 內跑 `kubectl kustomize <資料夾>`,遠端 base 會連網路抓取。〈實務隱患〉的「已排除:對外送出」只談驗收指令的 `kubectl diff -k`,沒談這個鉤子內的呼叫。鉤子的預算也沒定義。逾時被吞掉的話,待驗收就無聲遺失。
severity: minor
- blocking: 否。單人使用的威脅模型下可接受。

### 固定席判定
- `Systems/回合結束寫法檢查`:除了 finding 7 提到的 `stop-turn` 檔衝突風險,這份設計不影響該節點的行為與合約。新鉤子另有自己的註冊與存活清單,`stop-block` 的 `lint-` 前綴也沒被佔用,但 spec 沒指定新鉤子用什麼前綴,要補一句。
- `Systems/hook信任邊界`:不影響。spec 已寫明要用可信來源解析的逐字複本並加入守衛名單,鉤子也不執行被打開資料夾裡的程式。finding 15 的 `kubectl kustomize` 是呼叫 kubectl,不是呼叫 repo 裡的程式,不違反該邊界。

### 逐節狀態
- 〈名詞〉、〈範圍〉、〈不做〉、〈做法〉、〈驗收清單格式〉、〈條款〉、〈預期值表〉、〈回退〉、〈要人裁〉、〈依據來源〉:finding 1 到 15 已涵蓋,其餘已讀,無 finding。
- 〈不做〉(不給 Codex 註冊)的 S18:`_codex_entries` 對未列特例的事件原樣複製,spec 的假設屬實,已讀,無 finding。

最嚴重 severity 是 major,blocking 共 9 條(finding 1 到 9)。
