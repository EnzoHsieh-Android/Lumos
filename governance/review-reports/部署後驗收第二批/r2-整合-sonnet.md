severity: minor

我沒找到會讓照字面實作就做出錯行為的 major。以下 8 條都是文件精度、說明同步列漏或依據來源撐不住的問題。固定席節點(`Systems/部署後驗收`)只在凍結提交裡,會談目錄沒有,我讀的是會談目錄裡的舊版。

**1. 「跟 kubectl 共用同一支開程序的底層」現況沒有這支底層**
引句:「跟第一批呼叫 kubectl 用同一支開程序的底層:參數用陣列傳、不經殼層,自成一個程序群組,逾時把整組收掉再等掉」
file: `scripts/lumos:47898`。開程序、逾時收組、分類全部寫死在 `_DvRun.kubectl` 裡。
- 命令前綴由 `base()` 固定為 `kubectl --context -n`。
- 逾時與「總時限剩不到 5 秒」都是丟 `_DvAbort` 中止整段,正是 spec 要 Azure 命令列避開的行為。
- 沒有可重用的底層。spec 範圍沒列這次抽出共用函式的重構,也沒指定第一批現有測試怎麼當回歸。這些測試包括 `t_deploy_verify_kubectl_call_limits`,它直接呼叫 `_DvRun.kubectl` 並改 `_DV_MIN_LEFT`、`_DV_CALL_TIMEOUT`。
- 動手的人得自己決定要抽共用函式,還是另寫一份。
- spec 沒說 Azure 命令列碰到總時限不足時,是丟 `_DvAbort`(會中止整段)還是只標這一項驗不了。只有「每項前先看餘額」那句,沒涵蓋 Application Insights 一項內的第二次呼叫(24 小時那次)。
severity: minor
blocking: 否,是現況描述不準,實作者查程式就能補。

**2. 收工鉤子有三處「有佇列的目標才…finish」字樣,spec 只列了一處**
引句:「收工鉤子擋下訊息裡 `finish` 那行的說明跟著改成「有宣告佇列或觀測項的目標才需要」(只改這句字,不改鉤子的判斷)」
file: `scripts/hooks/claude/deploy-verify-hook.py:1646` 與 `:1652` 還有「(有佇列的目標隔觀察秒數接著跑 finish…)」「(有佇列的目標隔觀察秒數再跑同樣參數的 finish…)」,分別在「讀不出部署到哪裡」與「全部 namespace」兩種擋下訊息。
- 只有 `:1664` 那行被 S12 與預期值表涵蓋。
- 只有觀測項的目標碰到前兩種訊息時,仍會被告知只有佇列才要 `finish`。
- 擋下規則是同一批只擋一次,漏掉說明有放行沒驗過的風險,但 `start` 自己會印「基準已記…秒後跑 finish」,風險有限。
severity: minor
blocking: 否,是說明同步清單列漏,S12 範圍窄於實際字樣位置。

**3. 「通過時的訊息…沿用第一批,不改字」照字面做,只有觀測項的目標 `finish` 通過後會印「不用跑 finish」**
引句:「沒過時的退版提示、通過時的訊息、「只驗就緒」的提醒文字都沿用第一批,不改字」
file: `scripts/lumos:48373`。條件是 `if not queues or phase == "start": print("不用跑 finish")`。只有觀測項沒有佇列的目標,`finish` 通過時 `queues` 為空,會印出這句。
- 這句在已經跑完 `finish` 的輸出裡自相矛盾。
- spec 的「不改字」與範圍 2 的兩段流程互相衝突,而且同一個檔案另有兩處沒進說明同步清單:`scripts/lumos:97472` 的 HELP_WHEN(spec 說的「說明文字」應是這處,但沒點名)與 `skills/lumos-project-notes/commands/04-自檢與健康.md:8`(spec 有列「指令速查那一行」)。
severity: minor
blocking: 否,是輸出措辭不一致,不影響結束碼與收據。

**4. 說明同步沒涵蓋守檔筆記與第一批計劃裡其他「只有佇列才要 finish」的敘述**
引句:「守檔筆記 [[Systems/部署後驗收]] 的負責範圍與「沒有佇列就不用 finish」「讀管理介面的時間上限」兩處敘述」
- file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:16` 的 WHY(「有宣告佇列的目標分 start、finish 兩次呼叫」,綁 `t_deploy_verify_two_phase_timing`)與 `:81` 的有被處理說明沒被點名。
- file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:32、:84、:85` 也寫「沒有宣告佇列的目標只要 start」。spec 只改該計劃的回頭條件與已知限制兩處。
- 同一個提交改完後,這些敘述會成為跟程式矛盾的舊話。
severity: minor
blocking: 否,是同步清單列漏。

**5. 「既有測試會在執行中改這兩個常數」與現況不符**
引句:「整段秒數上限與本文上限在每次呼叫時才讀常數(既有測試會在執行中改這兩個常數)」
file: `scripts/test_lumos.py:196826-196874`。既有測試只改 `_DV_HTTP_TIMEOUT`,從沒改 `_DV_HTTP_MAX`;大小上限那段是靠假伺服器一直送來測的。
- 「在每次呼叫時讀」對 `_DV_HTTP_TIMEOUT` 成立,對 `_DV_HTTP_MAX` 只是新的要求。
- 同一節沒給 Prometheus 查詢要傳的兩個上限值,只說「共用」。它沿用 10 秒與 4 MiB,還是另訂,spec 沒講。
- 也沒說這個整段秒數要不要跟 `run.left()` 取小。第一批 kubectl 有取小,Prometheus 查詢沒寫。
- 結果:剩 5 秒起算還可能開一次 10 秒的請求,一段最多超過 90 秒總時限約 5 秒。仍在 Bash 的 120 秒內,所以不到 major。
severity: minor
blocking: 否,是常數歸屬與取小規則沒寫清楚。

**6. 〈依據來源〉兩列撐不住旁邊的宣稱**
- (a)「用命令列查 Application Insights」那列,出處是 data-model 頁。那頁講資料表,沒講 `az monitor app-insights query` 子指令與 `--start-time`、`--end-time` 的格式。
  - 本機 `az monitor app-insights query --help` 確認這些參數存在,格式為 `yyyy-mm-dd hh:mm:ss.xxxxx +/-hh:mm`。
  - 但 spec 沒把 az 官方文件列成出處。
- (b)「代管 Prometheus 規定每個查詢恰好要有一個指標名比對,不合會被它拒絕(HTTP 422)」。
  - 官方頁 https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/prometheus-api-promql 的「API limitations」只說每個查詢要有一個 `__name__` 比對、且只能有一個,沒說違反時回什麼碼。
  - 422 是該頁在「Avoiding duplicate time series」另一節的重複時間序列錯誤。
  - 預期值表 S8⑱用 422 當例子沒問題,但〈不做〉把 422 寫成這條限制的結果,依據不支撐。
severity: minor
blocking: 否,是引用精度問題,行為不變(非 200 都算驗不了)。

**7. 失敗分類第 4 條「沒有讀取權限」只比對 `AuthorizationFailed` 與 `Forbidden`** ⚠
引句:「含「AuthorizationFailed」或「Forbidden」→ 印「這個身分沒有讀取權限」」
- 我沒能實測 Application Insights 查詢介面的權限錯誤句。
- 印象中它回的是 `InsufficientAccessError`(provided credentials have insufficient access),判不準。
- 若是這樣,身分沒權限會落到第 5 條「附錯誤輸出第一行」,結果碼仍是 2,只是少了專用提示。
severity: minor
blocking: 否,因為落到第 5 條仍是驗不了,不會誤判。

**8. 24 小時查詢刻意不套排除字串,跟「健康檢查不算」的語意不一致** ⚠
引句:「再查一次這個角色名過去 24 小時的請求(起是現在減 24 小時、訖是現在,不套排除字串):也是 0 → 驗不了」
- 有 `/health` 探針的 HTTP 服務(含帶健康端點的 .NET 背景工作),24 小時內永遠大於 0。
- 這類服務在觀察窗內沒真實請求時,會落在「沒過」(結束碼 1、寫沒過收據、被要求打一筆真實請求)。
- 純背景工作碰到這個,提示的「打一筆真實請求」做不到。
- 這跟〈不做〉第一條「沒有 HTTP 入口的背景工作…驗不了」不是同一類,算新增邊界,spec 沒處理。
severity: minor
blocking: 否,影響窄且 spec 在〈實務隱患〉已承認誤判面。

**固定席節點 `Systems/部署後驗收`**:只在凍結提交裡,我讀的是會談目錄的舊版,所以只能就舊版判。
- 設計不破壞它宣稱的行為:`finish` 的結果碼規則、收據欄位與格式、不走代理與不跟轉址的合約都沒變。
- 其 `Systems:16` 的 WHY「有宣告佇列的目標分兩次」與 `:50`、`:87` 的管理介面讀取敘述,在實作後會變成過時的描述,見第 4 條。
- 這是文件同步問題,不是合約被破壞。

**核對過、沒有問題的部分**
- 文件內交叉引用的目標(〈要人裁〉第 4 項、〈實務隱患〉效能、〈驗收指令怎麼判〉、〈審計修正紀錄〉r1 等)都存在。
- 預期值表的時間算式(S2 的「還要等 30 秒」、S5 的 175 秒與 1 秒)跟正文判法一致。
- S1 的編號 ①到㊿ 沒有缺號,對照組㊱到㊹ 與壞值組分開。
- 〈審計修正紀錄〉r1 說改了的事,正文都有對應。
- 本機 `az account get-access-token --resource` 與 `az monitor app-insights query` 的參數確實存在。
- 代管 Prometheus 權杖對象 `https://prometheus.monitor.azure.com` 與 `/api/v1/query` 路徑,官方頁都有寫。

本機已確認有 Azure 命令列 2.94.1 與 `application-insights` 擴充套件。我只跑了 `--help`,沒有執行任何查詢,也沒有建立或修改任何 Azure 資源。

最嚴重等級:minor,blocking 0 條。
