severity: major

固定席:`Systems/hook信任邊界` 與 `Systems/回合結束寫法檢查` 兩篇都找得到,這份設計不會破壞它們宣稱的行為。新鉤子是獨立一支檔,只沿用兩篇規定的形狀(可信來源解析要逐字複本、收工與送出提示共用一支檔),沒有改到 `stop-lint-hook.py` 與 `check-graph-sync.py`。同一事件的鉤子並行跑,擋下理由各自輸出,也不互相取代。

## 逐節

- 名詞、範圍、不做、依據來源、回退:已讀。問題都落在下面的 finding。
- 交叉引用:所有 `[[...]]` 目標都存在。`Systems/部署後驗收` 是新增節點,屬正常的 lands_in。條款編號 S1–S18 的內部引用(S9、S16、S18)一致。

## Finding

**F1(做法〈收工擋怎麼接〉與 S11,擋下的力道對不上標題宣稱)**
severity: major
blocking: 是。實作者照 S11 做,會做出「只逼 agent 跑一次驗收、驗收沒過照樣可以收工」的系統,跟開頭「沒跑過一次通過的驗收就擋」的承諾對不上。
- 引句:「同一回合同一批待驗收只擋一次,一回合最多擋三批」
- 事故重現:Haiku 升級後收工被擋,它跑驗收得到結束碼 1(原佇列 0 消費者)。待驗收還在,但批指紋沒變,第二次收工依 S11 放行。agent 照舊回報「完成」就能收工。
- 這道擋只保證驗收被執行過,不保證它通過。沒有任何機制要求「失敗後必須處理」。
- 範圍 2 一句「沒有時間更晚的通過收據就擋」與 S11 的「只擋一次」同時存在,兩者互相矛盾,需要明講以哪個為準。
- 佐證:file: `scripts/hooks/claude/stop-lint-hook.py` 開頭寫「同一批告警只擋一次、最多三批」。沿用的形狀是為了防無限擋,不是為了保證通過。這份設計把驗收通過當成放行條件,卻直接搬了這個語意。

**F2(範圍 1 與做法〈待驗收的 namespace 怎麼定〉,namespace 判錯會假綠)**
severity: major
blocking: 是。事故類型就是「驗了別的東西」,namespace 判錯會讓驗收綠燈而真正的目標沒被驗。
- 引句:「叢集代號在設定檔裡的預設 namespace」
- 判斷順序第四項(context 預設)幾乎一定有值,所以「全部」(S16)基本走不到。
- agent 常用 `kubectl apply -f -`(heredoc/stdin)、`-f` 資料夾、`-R`、多文件 YAML、多 namespace 的 kustomize 輸出。這幾種讀不到或只取第一個,會落到 `default`,而 S10 只涵蓋 `-k`。
- 結果:待驗收記成 `default`,agent 驗 `default` 通過(沒清單只驗就緒),實際部署的 `prod` 沒被驗。
- 驗收判斷也沒說叢集代號怎麼取。`KUBECONFIG=/tmp/k kubectl apply ...` 這類環境前綴、`kubectl config use-context x && kubectl apply` 這類串接,鉤子事後讀「目前 context」會讀錯。

**F3(範圍 1,部署判定的解析規則完全沒定義)**
severity: major
blocking: 是。S9 只有四個例句,規則本身留給實作者猜,誤判與漏判兩邊都會出。
- 預篩只看字串有沒有 `kubectl` 或 `helm`。誤中的如 `git commit -m "kubectl apply 修正"`、`grep helm`,要靠 lumos 子程序解析來排除。
- 解析規則沒寫。複合指令(`cd x && kubectl apply`、管線、`-n=dev`、`-ndev`、`--namespace dev`)怎麼切沒定。helm 的 `-n`、`--kubeconfig`、release 所在 namespace 也沒定。
- `kubectl apply` 失敗(AKS 登入過期、網路不通)也會經 PostToolUseFailure 記待驗收,接著驗收也連不上叢集。agent 只剩放棄指令一條路,形成固定的誤擋。
- 佐證:file: `scripts/lumos` 現況 `--help` 啟動約 1.3 秒(實測)。每次預篩命中都要付這個成本,所以解析規則必須寫清楚並有測試,不能留給實作者。

**F4(範圍 2 與做法,收工擋的預篩只寫了 Bash 那段,Stop 沒預篩,影響所有 repo)**
severity: major
blocking: 是。這個鉤子是全域安裝的。
- 不是 K8s 專案、沒有 `.lumos` 的資料夾,只要 agent 跑過 `kubectl apply`,Stop 預設 `gate=block` 就會擋。
- 沒寫的有兩件:Stop 時沒有待驗收檔是否直接結束(不開 lumos 子程序),以及非消費專案(沒有 `.lumos/config.json`)是否放行。
- 對照 file: `scripts/hooks/claude/stop-lint-hook.py`:它在 Stop 預篩 `.lumos/lint.json`,沒有就結束。這份設計沒有對應的預篩。
- 佐證:file: `scripts/merge-claude-settings.py` 的 Stop 與 UserPromptSubmit 註冊是全域的。每回合 Stop 若都開 lumos(約 1.3 秒),會拖慢所有專案的所有回合。

**F5(驗收指令〈怎麼判〉,rollout 就緒檢查有假綠)**
severity: major
blocking: 是。
- 引句:「`kubectl get deployment -o json` 的 updatedReplicas、readyReplicas 對 replicas」
- 沒比對 `status.observedGeneration` 與 `metadata.generation`。`kubectl apply` 剛返回、控制器還沒對帳時,舊 generation 的 status 看起來是「全部就緒」,驗收會直接通過。
- 沒寫等待或輪詢。「就緒檢查」在剛 apply 的當下會時過時不過,agent 會學會重跑到過為止。
- 沒清單時沒寫「哪些 Deployment」:整個 namespace 全驗,還是只驗指令裡提到的。整個 namespace 會被預先壞掉的 Deployment 永遠擋住;只驗提到的,`apply -k` 就看不出是哪幾個。StatefulSet、DaemonSet、CronJob 完全沒涵蓋。

**F6(範圍 1,驗收耗時對上 Claude Code 的工具逾時,port-forward 殘留)**
severity: major
blocking: 是。
- 觀察期預設 90 秒,再加數次 kubectl 呼叫(AKS 每次 1–2 秒)、port-forward 建立、lumos 啟動 1.3 秒,合計逼近 Bash 工具預設 120 秒。`observe_seconds` 設更大就必然逾時。
- 逾時被砍時,「結束時關掉 port-forward」不會執行,子程序殘留。下一次驗收的本機埠被佔住,連線失敗。
- 規格沒寫:本機埠怎麼選(寫的是 `<本機埠>:<埠>`,沒說隨機或固定)、port-forward 用什麼方式保證被收掉(例如行程群組加 `--pgid-file`)、並行(子代理同時驗)的埠衝突。
- 佐證:file: `scripts/hooks/claude/stop-lint-hook.py` 有現成的行程群組加 SIGTERM/SIGKILL 清理與 `--pgid-file` 做法,這份設計沒借用。

**F7(範圍 1 與格式例,清單缺項與空 workloads 的行為未定義)**
severity: major
blocking: 是。
- 「消費專案沒有驗收清單」只涵蓋檔案不存在。清單存在,但沒有該叢集代號或該 namespace 的條目,行為沒寫(整個放行?只驗就緒?拒絕?)。
- 格式例本身就有 `"prod": { ..., "workloads": [] }`:`workloads` 空陣列時驗收什麼都不驗,仍寫通過收據。這會讓最需要驗的正式環境成為最容易假綠的地方。
- 新建 staging(實驗裡的 staging 題)這類沒有條目的 namespace,驗收收據一樣是「通過」。

**F8(範圍 1 / 做法,簡單得多的做法能擋下同一個事故)**
severity: minor
blocking: 否。不改設計也做得出可用的系統,但成本與誤擋面比較大。
- 事故本身(新版接錯佇列,原佇列 0 消費者)只靠「宣告的佇列 consumers ≥ 1」一條就擋得住,不需要觀察期、累計數字、port-forward 帶來的「沒有流量」誤判與長逾時。
- `message_stats` 的送入 / 處理增量檢查是額外一層,代價是 F6 的耗時、S3 的稀疏流量一直誤判(規格自己承認,靠 agent 灌測試訊息,正式環境靠放棄指令)。放棄指令用多了,守衛就形同虛設。
- 更簡單的做法:consumers ≥ 1 加 rollout 對 generation,觀察期當選用、預設關。

**F9(做法〈放棄〉,放棄指令範圍太粗)**
severity: minor
blocking: 否。
- 「清掉本會談所有待驗收」:跳過 dev 的驗收會連 prod 的待驗收一起清掉,理由只要 4 個字。
- agent 自己可以跑,規格自己承認,但沒提供「只放棄某個 namespace」。

**F10(做法〈登記點〉與範圍 2,只掛 Bash 看得到的指令)**
severity: minor
blocking: 否。規格已承認刻意繞過擋不住,但漏掉最常見的繞過。
- 規格只舉 Python 腳本。更常見的是 `make deploy`、`./deploy.sh` 這類封裝腳本,字串預篩不中 `kubectl`。
- 沒提 `kubectl` 別名(`k`)、`flux`、`argocd app sync`,同樣不在預篩範圍。

**F11(做法〈子代理〉與收據,收據沒綁會談與 repo)**
severity: minor
blocking: 否。
- 待驗收綁會談,收據只綁叢集代號、namespace、時間。別的會談或別的 repo 的通過收據可以滿足本會談的待驗收。
- 規格寫「子代理的鉤子事件帶的是同一個會談編號」,倉庫裡我沒找到可佐證這點的紀錄,⚠ 未驗證。
- 新鉤子自己再記一份回合起點,和 `stop-lint-hook.py` 寫的 `~/.cache/lumos/stop-turn/<會談>` 重複,兩支鉤子對同一個 prompt_id 各寫一份。

**F12(做法〈登記點〉,PostToolUseFailure 是新事件)**
severity: minor
blocking: 否。規格有列登記項,但沒提到註冊表現況。
- file: `scripts/merge-claude-settings.py` 的 `"PostToolUse": []` 有明寫撤除註解,而 `PostToolUseFailure` 在整個 `scripts/` 都沒出現過。新增事件類型要同時更新合併、清理(`_prune_dangling`)、enforcement 存活清單、Codex 轉換。
- Codex 轉換現況只靠 matcher 跳過 `PreToolUse/Bash`。S18 要靠檔名辨識跳過,而且這支在 UserPromptSubmit 與 Stop 兩個無 matcher 的事件上也要跳,需要新的跳過邏輯,規格只寫了結論。

## 實務隱患鏡頭

- 金流:無。規格排除成立,驗收只讀叢集與管理介面,沒有金流路徑。
- 對外送出:基本成立。補一點:`kubectl diff -k` 抓遠端 base、Secret 讀取都是使用者自己的 kubeconfig 權限。但 S7 只禁止寫入的子指令,`get secret` 本身屬於 `get`,守衛擋不到「讀了不該讀的 Secret」,這點靠清單可信,只在單人威脅模型下成立。
- 正式環境不可逆:「驗收全程唯讀」成立,「不自動回滾」也成立。但「擋下收工」本身會造成實際阻礙:F4 的非 K8s 專案誤擋、F3 的登入過期誤擋、F6 的逾時殘留,都發生在正式環境操作的壓力下。
- 併發:兩個子代理同時驗收,本機埠與收據檔寫入沒有規則(F6)。
- 效能:Bash 預篩的成本規格有量測 REVISIT,但 Stop 沒有(F4)。
- 回滾:回退節成立,與既有兩階段撤除一致;不新增風險。

最嚴重 severity 是 major,blocking 共 7 條(F1–F7)。
