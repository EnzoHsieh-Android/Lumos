severity: major

**1. `start` 在滾動更新還在跑時回結束碼 1,會寫一張「沒過」收據並印「不要自己退版」**
- 走到哪一段:〈驗收指令怎麼判〉的「部署完成」列、S5、範圍 1 的結束碼定義。
- 引句:「`start` 應以結束碼 1 結束且不記基準」
- 引句:「updatedReplicas 小於 spec.replicas」
- 壞在哪:agent 的標準動作是 `apply` 後馬上跑 `start`。這時 `updatedReplicas < spec.replicas` 或 `status.replicas > updatedReplicas` 都是正常的滾動中狀態。
  - 規格把它歸成「沒在工作」(結束碼 1)。S11 的 C 列證實 `start` 失敗會留下一張「沒過」收據。
  - 清單沒標 `production` 時,agent 會看到「不要自己退版,先問人」,批指紋也改變而多耗一批名額。
  - 結束碼 3「還不能判」就是為「還沒好」設計的。規格沒有區分「還在滾動(可重試)」與 `ProgressDeadlineExceeded`(真失敗),`start` 也沒有等待或輪詢。
- 補充:`start` 失敗時收據的「`start` 時刻」沒有定義,因為此時沒有基準。
severity: major
- blocking: 是(不改,實作者會讓最常見的操作順序產生假的沒過收據與退版誤導)

**2. 批指紋沒有納入待驗收的時刻,「修好重部署但沒重驗」會被放行**
- 走到哪一段:名詞〈批〉、〈收工擋怎麼接〉擋下段、S11。
- 引句:「依 {叢集代號、namespace} 排序後算的指紋」
- 引句:「同一筆待驗收的最新收據從沒有變成沒過時,批指紋應改變而再擋一次」
- 重現:
  1. 同一回合部署 v1,收工被擋(指紋 F0,收據無)。
  2. 跑 `start` 得到「沒過」收據,再收工被擋(F1,最新收據=沒過)。
  3. agent 重部署 v2 修好但不驗,再收工。未對到收據的待驗收仍是 {ctx, ns},最新收據仍是「沒過」,指紋 = F1。
  4. F1 的名額已被佔,放行。
- 壞在哪:這正是範圍 2 說要防的「要它修好」情境。S11 只定義了「從沒有變成沒過」會改指紋,沒定義「沒過到沒過但有新部署」。
- 相關的第二個洞:收據是否只納入 `start` 時刻不早於待驗收的才算「最新」,規格沒說。
  - 若不限,前一次部署遺留的舊「沒過」收據會讓新部署的訊息誤印「驗收沒過」。
severity: major
- blocking: 是

**3. 「全部」遇到清單沒列該叢集代號時,空集合會讓條件自動成立而放行**
- 走到哪一段:S16、〈收工擋怎麼接〉對收據那點。
- 引句:「「全部」要清單裡那個叢集代號的每個 namespace 都對到」
- 重現:有清單但清單裡沒有該叢集代號(或該叢集 `namespaces` 為空),待驗收是 `{該叢集, 全部}`。「每個 namespace 都對到」在空集合上成立,收工放行,沒有任何收據。
- 壞在哪:規格只定了「有清單」與「沒清單」兩種情況。S13 也承認「清單沒列那個 namespace」仍要驗就緒,所以放行不一致。
  - 同理,清單列了 dev、prod,但實際動到的是未列的 staging,也只需對到 dev、prod。
severity: major
- blocking: 是

**4. 驗收裡 kubectl 呼叫本身失敗、或清單指名的資源不存在時,結束碼沒有定義**
- 走到哪一段:範圍 1 結束碼、〈驗收指令怎麼判〉、S5 與 S2、S20。
- 引句:「2 驗不了(清單格式錯、讀不到 Secret、管理介面連不上或拒絕、計數倒退)」
- 重現:
  - 叢集不可達、context 不存在、kubectl 20 秒逾時、RBAC Forbidden。
  - 清單的 `deployment: order-worker` 在叢集上不存在(agent 改名最常見)。
  - KEDA CRD 沒裝而清單有寫 `scaledobject`。
  - 管理介面對佇列回 404(worker 起不來、沒機會宣告佇列)。
- 壞在哪:這些都不在結束碼 2 的名單裡。歸成 1 就會寫「沒過」收據並印退版提示;歸成 2 又失去「worker 沒起來」這個真失敗。規格也把 404 一律當 2。
- 補充:實測本機 kubectl 指向 AKS 但缺 `kubelogin` 時,所有 kubectl 呼叫都以憑證錯誤失敗。
severity: major
- blocking: 是

**5. 工具呼叫後鉤子的總時間預算沒定義,多段指令會超過 15 秒時限而整筆記不到**
- 走到哪一段:〈收工擋怎麼接〉namespace 與叢集代號兩點、登記點的時限表。
- 引句:「逾時(10 秒)記「未定」」
- 引句:「給工具呼叫後與工具呼叫失敗後各 15 秒」
- 壞在哪:每個 `-k`/`-f` 段各跑一次最長 10 秒的 `kubectl apply --dry-run=client`,每段還要一次沒有逾時上限的 `kubectl config current-context`。
  - 兩個 `-f` 段加上 context 讀取就超過 15 秒,鉤子被殺。
  - 步驟 ⑤ 的寫入排在最後,所以前面已判好的段也全部沒記。結果是靜默漏記,沒有任何提示。
  - 現有鉤子用 `_inner_budget` 做總預算,這份規格沒採用。
- 實測:
  - 本機 `kubectl apply --dry-run=client -f` 會去下載 openapi,離線或缺憑證外掛時整個失敗,這是 10 秒逾時的實際來源。
  - 這也讓實務隱患那句「`--dry-run=client` 不送到伺服器」與事實不符(minor)。
  - AKS 的 exec 憑證外掛(kubelogin)在鉤子裡可能觸發登入流程,這是「對外送出已排除」站不住的一處。
severity: major
- blocking: 是

**6. S26 的「四個函式」不是封閉集合,而且既有鉤子沒有獨立的「切段函式」**
- 引句:「遮罩、拆指令替換、斷詞、去導向四個函式的逐字複本」
- file: `scripts/hooks/claude/bypass-ask-hook.py:329`
  - 實際入口是 `_Normalizer(command).run()`(類別)。
  - 它依賴 `_MASK_CHARS`、`_MASK_BASE`、`_FD_MARK`、`_LIT_DOLLAR`、`_Sep`、`_Redir`、`_unmask` 等模組層名稱。
- file: `scripts/hooks/claude/bypass-ask-hook.py:909`
  - 依 `_Sep` 切成段的邏輯在 `_Walker.run`,與 git 的 cd 與變數追蹤綁在一起,不是獨立函式。
- 壞在哪:照字面只複製四個函式會缺類別與常數,NameError 被鉤子吞掉就變成靜默不記。
  - 規格也沒說 `_Walker` 裡的 cd 追蹤是否沿用。〈收工擋怎麼接〉要「相對路徑照同一呼叫前面的 `cd` 段」解開,這部分沒有現成函式。
- 補充:`hook信任邊界` 的 PITFALL 指出逐字複本守衛只比對第一個定義(`_r3_one_def_problems`),S26 應明寫套用它。
severity: minor
- blocking: 否

**7. 叢集代號在整個呼叫結束後才讀,同一呼叫尾端的 `use-context` 會讓前面的部署記錯叢集**
- 引句:「否則同一呼叫裡更前面有 `kubectl config use-context <x>` 段就用 x」
- 重現:`kubectl apply -f a.yaml; kubectl config use-context staging`。第一段沒有更前面的 `use-context`,所以去讀 `current-context`。但鉤子是在整個呼叫之後跑,讀到的是 staging。
severity: minor
- blocking: 否

**8. 部署指令判讀的誤判與漏判**
- 引句:「那一段帶 kubectl `--dry-run=client|server` 或 helm `--dry-run`」
- 重現(誤判):`kubectl apply --dry-run` 與 `--dry-run=true`。實測 kubectl 1.36 仍接受並視同 client(只印棄用警告),規格卻當成真部署記待驗收。
- 重現(誤判):`kubectl apply --help`、`kubectl scale -h`、`helm upgrade --help` 沒有帶試跑旗標,也會被記。agent 查旗標很常見,會誤擋收工。
- 重現(漏判):`kubectl run`、`expose`、`debug`、`drain`、`cordon`、`taint` 會改叢集,不在清單,也不在已知記不到的名單。
severity: minor
- blocking: 否

**9. S10 的 ⑤ 範例本身不是合法的 kubectl 指令**
- 引句:「`kubectl rollout restart deploy -A`」
- 實測:本機 `kubectl rollout restart deploy -A --dry-run=client` 回 `error: unknown shorthand flag: 'A'`,`--all-namespaces` 也是 unknown flag。
- 壞在哪:這會走到失敗鉤子,不是「全部」的好範例,且沒有一個列在部署清單裡、真能接受 `-A` 的範例。
severity: minor
- blocking: 否

**10. `start` 在有宣告佇列且成功記下基準時的結束碼沒有定義,與「0 通過」衝突**
- 引句:「0 通過、1 沒在工作」
- 引句:「只有 0 寫通過收據、1 寫沒過收據,2 與 3 不寫」
- 壞在哪:成功的 `start`(有佇列)回 0 會被 agent 當成通過卻沒有收據;回 3 又與「還不能判」語意混雜。
  - S21 的 A「正常跑完一次 start」也沒寫結束碼。
  - 沒有佇列的目標,agent 若多跑 `finish`,會因沒有基準拿到「先跑 start」的 3,造成迴圈。
severity: minor
- blocking: 否

**11. 漂移比對只在 `finish` 做,沒有宣告佇列的目標永遠跑不到**
- 引句:「沒有宣告佇列時 `start` 一次做完、直接寫收據,不用 `finish`」
- 引句:「`finish` 時順便對清單宣告的設定來源跑 `kubectl diff`」
- 壞在哪:範圍 3 與 S15 宣稱「驗收時」回報漂移,但沒有佇列的目標從不跑 `finish`,所以永遠不會回報漂移。
severity: minor
- blocking: 否

**12. 清單欄位缺口**
- `management.secret` 在哪個 namespace 讀沒定義(是 `management.namespace` 還是被驗的 namespace)。
- 欄位表沒有 `workloads`、`contexts`、`namespaces`、`management.service/port/secret/user_key/pass_key` 的必填欄。S20 要求「必填欄位缺漏」報錯,沒法實作。
- HPA 名寫死為 `keda-hpa-<名稱>`,但 KEDA 可由 `advanced.horizontalPodAutoscalerConfig.name` 改名,會誤判「HPA 不存在」。
severity: minor
- blocking: 否

**13. 收工端與驗收端依 cwd 找 repo,與待驗收記的 repo 根可能不一致**
- 引句:「鉤子從事件的 cwd 找 git 根,根目錄沒有 `.lumos/config.json` 就整支靜默結束」
- 壞在哪(⚠ Stop 事件的 cwd 是否跟著 Bash `cd` 走,規格沒量):
  - 若 Stop 的 cwd 不同,gate 設定讀錯 repo(含 `gate=off`),或整支靜默,待驗收白記。
  - 待驗收明明記了「repo 根」,收工時卻沒用。
  - 驗收指令「從目前目錄找 git 根」,cwd 在 repo 外時等於「沒清單」,會寫一張「只驗就緒」通過收據。擋下訊息印的指令也沒帶路徑。
severity: minor
- blocking: 否

**14. 待驗收單行「小於 4KB」是期望,不是機制**
- 引句:「附加模式、單行小於 4KB,多個鉤子並行寫不會互蓋」
- 壞在哪:原始指令(例如 heredoc 內嵌整份 manifest)可以遠超 4KB,規格沒說截斷,S16 的 D 還要把它整段印進擋下訊息。
- 另外,`--waive` 要「清掉待驗收」是讀改寫整個 `pending.jsonl`,會跟鉤子的附加寫入競爭,可能吃掉新記的一筆。這與併發段「不會互蓋」的宣稱不符。
severity: minor
- blocking: 否

**15. 沒有清單時驗全 namespace 的 Deployment,別組的壞 Deployment 會讓你的驗收永遠沒過**
- 引句:「沒有清單時取 namespace 裡全部」
- 壞在哪:共用 namespace 裡任何不相關、本來就沒就緒的 Deployment,都會讓這次驗收失敗,並印「不要自己退版,先問人」。agent 只能放棄。
severity: minor
- blocking: 否

**16. 放棄指令對「全部」與「未定」的待驗收怎麼指名,沒有定義**
- 引句:「正式環境(清單標 production 或判不出)的待驗收要帶 `--context` 與 `--namespace` 指名才清」
- 壞在哪:`--namespace` 無法指名「全部」或「未定」。沒有清單時一切都「判不出」,等於光桿 `--waive` 永遠清不掉任何東西。S14 沒覆蓋這兩種。
severity: minor
- blocking: 否

**17. 與 `hook信任邊界`、`代理繞閘問人` 節點宣稱的行為相關但規格沒承接**
- 新增的 `~/.cache/lumos/deploy-verify/<會談>/` 是新的家目錄寫入點(待驗收、收據、基準)。`hook信任邊界` 的 KEY 要求逐層建逐層檢查(`_mkdir_trusted_under_home`)。
  - 規格只寫了「附加模式」,沒說用共用模組那套,也沒說用 O_NOFOLLOW。
- `代理繞閘問人` 的 PITFALL:預篩若放進 `guard` 之內,每條 Bash 都寫存活事件,會把其他鉤子的紀錄擠出 2000 行窗。
  - 這支鉤子也在每條 Bash 上跑,規格只說「預篩不中直接結束」,沒說預篩要在 `guard` 與存活事件之前。
- 規格說 `PostToolUseFailure` 要讓「合併、清理失效註冊、Claude 存活清單三處」認得。
  - 查 `scripts/merge-claude-settings.py`:合併與 `_prune_dangling` 對事件名是泛用迴圈,沒有事件名單。
  - 「Claude 存活清單」在 `scripts/lumos` 裡我沒找到事件名單。(⚠ 這一處宣稱查無對應程式,實作者無從落實。)
severity: minor
- blocking: 否

**各節核對**
- 名詞、範圍 4、不做:已讀,無 finding。
- 內部交叉引用(〈要人裁〉、〈實務隱患〉誤判風險、〈審計修正紀錄〉r1、〈驗收清單格式〉欄位表、〈收工擋怎麼接〉子代理那點、S9、S16、S18、S26):目標都存在。
- 預期值表 S1–S4、S6–S8、S12、S14、S17–S25:與條款句式一致,沒找到額外矛盾。
- 回退、要人裁、依據來源:已讀,無 finding。

**實務隱患鏡頭**
- 金流:站得住。
- 對外送出:大致站得住,但 kubelogin 類 exec 憑證外掛在鉤子裡的 `--dry-run=client` 可能觸發登入流程(見 finding 5)。「不送到伺服器」的措辭不實。
- 正式環境不可逆:站得住。驗收唯讀,且 finding 1、2 的方向是多擋或漏擋,不是多改。
- 併發:`--waive` 讀改寫與附加寫入競爭(finding 14)。
- 回滾:規格沒定義整個回滾過程中 receipts/pending 殘留的清理,但 `回退` 節已寫可直接刪。
- 資源:port-forward 放在「自己的程序群組」,Bash 工具逾時用 SIGKILL 時收不掉,規格已承認。

**固定席逐條判**
- `代理繞閘問人`:不影響其對外行為。這份設計只複製函式,不改它的預篩與判定。但新增鉤子若不複製預篩順序,會重蹈它記載的 PITFALL(見 finding 17)。
- `hook信任邊界`:不破壞既有宣稱,但規格漏掉新寫入點的逐層信任建目錄,以及逐字複本守衛的單一定義檢查,會讓該節的承諾在新鉤子上不成立(finding 6、17)。
- `回合結束寫法檢查`:不破壞。沿用同一個 `stop-block` 目錄與 `_claim_mark`,前綴 `.deploy-` 與 `.lint-` 不衝突,各自的批數統計互不干擾。

最嚴重 severity 是 major,blocking 共 5 條(findings 1 到 5)。
