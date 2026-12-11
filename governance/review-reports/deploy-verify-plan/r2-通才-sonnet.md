severity: major

整體判斷:這份規格擋得住事故當下那一種做法(`-n` 明寫、一般 `set image`、佇列有流量)。但在「記不到待驗收」「記成未定就放行」「擋三次後放行」三處有直接繞過的路徑。日常使用上也有一處永遠過不了驗收的死局。

**回答問題①:逐步走一遍**

1. agent 下 `kubectl set image`。待驗收靠指令字串解析記錄。變數、替換與別名都會漏記(F1、F2),鉤子逾時也會漏記(F3)。
2. 收工擋下,agent 跑 `start`、`finish`。事故情境(佇列有流量、處理數 0)會被 `finish` 判沒過,這一步站得住。
3. 沒過之後,「驗收沒過」的擋下只會發生一次。同一批指紋第二次就放行,agent 可以照常回報「升級完成」,規格沒有任何機制檢查它的最終說法(F5)。

**回答問題②:日常好不好用**

- 沒清單的 namespace 只要有一個無關的壞 Deployment,`start` 就永遠過不了(F6)。
- 稀疏流量的正式環境只能走放棄指令(F7)。

---

**F1. 待驗收的 namespace、叢集代號遇到變數或替換時沒有定義,會記成永遠對不到的值**

引句:「那一段帶 `-n <ns>`、`-n<ns>`、`-n=<ns>`、`--namespace <ns>`、`--namespace=<ns>`」

file: `scripts/hooks/claude/bypass-ask-hook.py:485-530`:`$(…)` 會被換成佔位詞 `__LUMOS_CMDSUB__`。
file: `scripts/hooks/claude/bypass-ask-hook.py:_expand`:未賦值的變數回 `_UNKNOWN`。

- 重現:`kubectl -n "$NS" set image …`、`kubectl -n $(cat ns) apply -f x`、`kubectl --context "$CTX" …`。
- 規格只列字面值,沒說遇到 `_UNKNOWN` 或佔位詞要怎麼辦。
  - 若原樣記下,就記成 namespace=`$NS`。收工擋印出的 `--namespace '$NS'` 是 agent 照著跑會失敗的指令,收據也永遠對不上,結果就是卡死。
  - 若被當成「沒帶」而取 context 預設,就會驗錯 namespace,正式環境靠這條放行。
- 另外,`--context=<x>`(等號形式)只在 namespace 那條列出等號寫法,叢集代號那條只寫「帶 `--context`」,沒有寫法列舉。
- 同一問題也出現在 `kubectl` 之前有全域旗標的情況,例如 `kubectl --context x -n dev set image`。規格沒定義如何跳過帶值的全域旗標去找子指令。
- 執行檔的辨識也沒定義:路徑形式 `/usr/local/bin/kubectl`、`env`/`sudo`/`command kubectl`、`bash -c "kubectl …"`。
severity: major
- blocking: 是。事故路徑的第一步(記待驗收)在這些常見寫法下會記錯或漏記。

**F2. 「未定」與「全部」的放行條件太鬆,等於整個叢集任一收據就放行**

引句:「「未定」要同叢集代號任一 namespace 一張」

- 重現:agent 對正式環境執行 `kubectl apply -f - <<EOF …`(S10③ 記成未定),接著只對 dev 跑一次 `start`。收據對上叢集代號,收工放行,正式環境完全沒驗。
- heredoc 內文裡其實有 namespace 可解析,規格卻直接放棄。agent 部署時最常用 heredoc 或管線 `-f -`,所以這不是邊角情況。
- 沒清單時「全部」也是任一 namespace 一張即可,同理。
severity: major
- blocking: 是

**F3. 鉤子的逾時預算與它自己要做的事對不上,逾時會讓待驗收整筆沒寫**

引句:「鉤子時限表給工具呼叫後與工具呼叫失敗後各 15 秒」

file: `scripts/merge-claude-settings.py:110-131`:`HOOK_BUDGET` 與註解「內層公式是外層×0.7」,15 秒只給內層約 10.5 秒。

- 鉤子裡要跑 `kubectl config current-context`(沒有逾時上限)。
- 另外,每個 `-k`/`-f` 段要跑 `kubectl apply --dry-run=client`(逾時 10 秒),而且「多個就各記一筆」。
- 一個含兩段以上 `-k` 的呼叫,或一個遠端 base(規格自己承認會去抓),就會超過預算。
- 規格設計是每筆各寫一次(步驟 ⑤),但寫在所有段解析完之後。鉤子被 SIGTERM 時前面已解析好的段也沒落地。
- 失敗結果是靜默漏記,沒有任何痕跡。
severity: major
- blocking: 是

**F4. 切段「複本」的範圍被低估,S26 守衛的範圍不足**

引句:「切段與斷詞照 [[Systems/代理繞閘問人]] 那支鉤子既有的遮罩、拆指令替換、斷詞、去導向四個函式的逐字複本」

file: `scripts/hooks/claude/bypass-ask-hook.py:312-330`:`_mask`、`_unmask`、`_has_mask_range`。
file: `scripts/hooks/claude/bypass-ask-hook.py:_Normalizer`:類別。
file: `scripts/hooks/claude/bypass-ask-hook.py:127`:`_FD_MARK`。
file: `scripts/hooks/claude/bypass-ask-hook.py:546`:`_tokens` 依賴 `_Sep`、`_Redir`、`_is_sep`、`_is_redirect`、`_paren_pairs`、`_cmdsub_at`、`_placeholder`。

- 實際要複製的是約二十個定義和常數。
- 規格另要「相對路徑照同一呼叫前面的 `cd` 段」。cd 追蹤在 `bypass-ask-hook.py:984,1015`,不在那四個函式裡,也沒列入複本。
- 照字面實作的人會寫出不完整的複本,守衛名單也比對不到真正的依賴。
- 既有守衛有「只比對第一個定義」的陷阱,見 `hook信任邊界` 節點的 PITFALL 行。S26 沒提要套 `_r3_one_def_problems` 那種「恰好一個定義」檢查。
severity: major
- blocking: 是

**F5. 驗收沒過只擋一次,agent 擋完照樣可以回報完成;開頭的承諾與實作不符**

引句:「**沒有一張通過(或沒清單時「只驗就緒」)的驗收收據就在收工時擋下**」

引句:「同一回合(prompt_id)同一個批指紋只擋一次,一回合最多擋三批」

- 走一遍:收工被擋(批 1),agent 跑 `start`/`finish` 得到沒過收據,再收工被擋(批 2,指紋因收據結果而變),agent 改口寫「沒過,但已回報」再收工,批指紋不變就放行。
- 事故裡 agent 的錯誤是回報「升級完成」,而沒有任何機制比對最終回報是否誠實。
- 這與開頭的「沒有通過收據就擋」並不一致:沒過收據能換來放行。〈不做〉與〈實務隱患〉對這一點只講「擋的力道有上限」,沒說它不保證事故擋得住。
- 讀「最新收據結果」還有一個細節問題:最新一張沒過的收據可能是舊部署留下的,對應的是上一次部署。擋下訊息會對全新的、沒驗過的部署印「驗收沒過」,指令誤導。
severity: major
- blocking: 是

**F6. 沒清單的 namespace 只要有一個無關的壞 Deployment 就永遠過不了**

引句:「驗收只做「部署完成」(namespace 裡全部 Deployment 與 StatefulSet)」

引句:「沒過時退版提示一律印正式環境那句」

- 重現:namespace 裡有一個舊的 Deployment 卡在 `ProgressDeadlineExceeded`,或 StatefulSet 設了 `rollingUpdate.partition`(currentRevision 永遠不等於 updateRevision),或 HPA 正在擴容(availableReplicas < updatedReplicas)。
- agent 只改了一個 ConfigMap 的標籤(`kubectl label`、`annotate`、`delete pod` 也算部署指令),`start` 卻永遠退 1。
- 訊息還說「不要自己退版,先問人」。出口只有放棄指令,而正式環境的放棄要先問人。這是最容易讓人想整個關掉的日常情境。
- 另外,`kubectl delete pod`、`kubectl scale`、`kubectl label` 這類日常除錯指令也各記一筆待驗收,規格沒有分輕重。
severity: major
- blocking: 是

**F7. 沒有流量算沒過加上正式環境不准送訊息,產生固定的放棄模式**

引句:「正式環境印「不要往正式環境送測試訊息:等真實流量進來再跑 finish,或問人後用放棄指令並寫明人怎麼說」」

- 一個稀疏流量的正式服務,每次部署都落在 `finish` 結束碼 1。
- 唯一出口是 agent 等待(但 Bash 工具沒有等待機制,要自己輪詢)或請人放棄。
- 放棄指令的理由只需 4 個字,agent 可自己輸入「人說可」。
- 結果是放棄變成最常見的出口,真擋力道下降。規格自己在 REVISIT 提到會看誤擋,但沒有任何設計緩解。
severity: minor
(姿態問題,規格已承認,REVISIT 有回頭條件)
- blocking: 否

**F8. 管理介面連線的「佇列不存在」一律結束碼 2,讓全新環境卡死**

引句:「HTTP 401/403/404、連線失敗,一律結束碼 2 並印是哪一步」

- 重現:新環境的佇列尚未被任何生產者宣告,`GET /api/queues/%2F/orders` 回 404。這在新環境部署時是正常的,不是故障。
- 結果是 exit 2、沒有收據,收工被擋,出口只有放棄。
- 另外,管理介面若在 https/15671 或有路徑前綴,規格沒有支援也沒有訊息提示,同樣卡在結束碼 2。
severity: minor
- blocking: 否

**F9. 放棄指令「清掉待驗收」的寫入方式與附加模式衝突**

引句:「多個鉤子或子代理同時寫不會互蓋」

- 待驗收是附加寫入的 `pending.jsonl`,而放棄指令要「清掉」其中部分筆。
- 若用暫存加改名重寫,與同時間鉤子的附加寫入會互蓋,新附加的記錄就此遺失(讀改寫競態)。
- 規格沒說是改寫還是另寫一筆「已放棄」的記錄。
- 另外 `~/.cache/lumos/deploy-verify/<會談>/` 沒有任何清理機制(收據一張一檔),長期累積。
severity: minor
- blocking: 否

**F10. 子代理的 session_id 還沒量,事故情境的一個變體沒有守住**

引句:「鉤子事件裡的 session_id 在子代理是不是同一個值還沒實測」

- 若子代理的鉤子事件 session_id 不同,待驗收會寫到另一個目錄,主會談收工時查不到,整筆漏掉。REVISIT 排在 2027-01-31,在那之前上線的版本沒有這層保護。
- 子代理自己結束時沒註冊 `SubagentStop`,所以「子代理部署、自己報完成」這條路徑本身沒有任何閘。
- 背景子代理在主回合收工後才部署,也不會再有收工事件。
- 規格寫「實作第一步先量」,是可行動的緩解,所以降為 ⚠。
severity: minor
⚠
- blocking: 否

**F11. 檔案與條款的小處不一致**

- 〈範圍〉1 說「`start` 先確認部署已完成……再記下每條宣告佇列的累計數字」。判斷表裡「擴展規則就緒」沒有標明 `start` 與 `finish` 哪一步做,只有「部署完成」標了兩段都做。實作者需要自己猜。
- 專案設定 `deploy_verify.gate` 沒有列入「S」條款,沒有測試綁定(`warn`/`off` 行為)。
- S7 禁止的 kubectl 子指令清單沒有列 `kubectl diff -k` 對遠端 base 的網路行為,與〈已排除:對外送出〉一致,這點沒問題。
- 鉤子裡的 `kubectl apply --dry-run=client -k` 帶了 `--kubeconfig` 但規格沒說帶 `--context`,會對錯叢集解析而記成「未定」。
severity: minor
- blocking: 否

**逐節狀態**

- 名詞、範圍、不做、做法 PRIOR-ART:已讀,見 F1、F2、F4。
- 驗收指令怎麼判:見 F6、F8。
- 驗收清單格式:已讀,無 finding。
- 條款:見 F11。
- 預期值表:已讀,無獨立 finding。
- 實務隱患:見下方風險類回答。
- 回退、要人裁:已讀,無 finding。
- 依據來源:已讀,無 finding。
- 審計修正紀錄:已讀,無 finding。

**實務隱患鏡頭**

- 金流排除:站得住。
- 對外送出排除:站得住,規格自己承認遠端 base 的行為。
- 不可逆排除:站得住。
- 正式環境不可逆(開頭點名的風險類):驗收本身唯讀,所以不引入新的不可逆。但沒過後出口是放棄指令加 4 個字理由,意味正式環境最終仍可由 agent 自己放行(F2、F5、F7)。這是設計上接受的風險,規格已寫明單人威脅模型。

**固定席逐條判**

- `Systems/代理繞閘問人`:不影響其行為,計劃只複製函式、不改它。但複製範圍低估,見 F4,守衛要擴到完整定義集合。
- `Systems/hook信任邊界`:不影響,新鉤子沿用「複製加守衛」。要補進逐字守衛名單,規格已提到(S26);須另補「恰好一個定義」檢查。
- `Systems/回合結束寫法檢查`:不影響,新增獨立檔、獨立佔位檔名(`deploy-` 前綴),不改既有鉤子;但登記點清單逐項補要真的做完,漏一項會翻紅。

總結:最嚴重 severity 為 major,blocking 共 6 條(F1、F2、F3、F4、F5、F6)。
