severity: major

我是照三個月後的接手者角度審的。每一節都讀過;除了下面各條,其餘各節已讀,無 finding。機械 refcheck 之外,我另核對了內部交叉引用:〈要人裁〉第 4 項、〈驗收條款〉S6、〈清單格式〉、〈兩段流程〉等目標都存在。

固定席節點只有 `Systems/部署後驗收`,它只在凍結提交裡,會談目錄沒有。這份設計不會破壞它宣稱的合約:收據格式、結束碼合併規則和基準檔位置都沿用。但它有兩處敘述會過期,見 finding 8。

1. 共用讀取函式一律不走代理,對代管 Prometheus 不成立(〈共用讀取函式〉)
   引句:「不走代理、不跟轉址、本文超過上限算失敗——沿用第一批讀管理介面的三條」
   - 第一批「不走代理」的理由只對本機連線成立。`_dv_mgmt_get` 的註解寫的是「預設 opener 會照 HTTP_PROXY 連 127.0.0.1 也送去代理」。
   - 代管 Prometheus 是公網 https 網址。公司環境多半要經代理才出得去,而 `az` 本身會遵守代理。
   - 照字面實作,這條路在要代理的網路上永遠回「連不上」,結果碼 2。S10 的 E 案例只測 127.0.0.1,抓不到這件事。
   - file: `scripts/lumos:47985` 與 `scripts/lumos:47995`,`ProxyHandler({})` 是為連本機而寫。
severity: major
   blocking: 是。照字面實作會做出在公司網路上用不了的代管路徑。

2. Application Insights 沒請求時沿用的提示,在資料延遲下會誘導出重複的沒過收據(〈判法〉第 4 步、S4 的 C、D)
   引句:「加上第一批同一套提示(正式環境等真實流量或問人,非正式環境自己打一筆請求再跑 `finish`)」
   - 第一批非正式環境的提示,是「送一筆測試訊息到 <佇列名>(kubectl exec…),等 30 秒再跑一次 finish」。
   - Application Insights 的資料延遲是分鐘級,而且寬限是從基準時刻算起。走到這一步時寬限已過。
   - agent 打一筆請求,30 秒後重跑,還是查到 0 筆。這時已超過寬限,所以直接判沒過(結束碼 1),不是「還不能判」。每次重跑都再寫一張沒過收據,收工鉤子取最新的一張,於是持續擋。
   - 提示的「佇列名」「30 秒」對這種觀測項都不適用。spec 只說「沿用」,沒說要改寫。
   - file: `scripts/lumos:48332` 到 `scripts/lumos:48334`,提示字串寫死佇列名與 30 秒。
severity: major
   blocking: 是。字面實作會給出錯的下一步,並製造連續的沒過收據。

3. 少裝擴充套件的偵測字串與 `az` 實際輸出對不上(〈Application Insights 怎麼查〉的呼叫與判法第 2 步)
   引句:「環境變數設成不自動安裝擴充套件(少裝時直接報錯,不停下來問)」
   - spec 沒寫是哪個環境變數、設什麼值,卻要靠錯誤輸出含 `extension` 來分類。
   - 我用空的 `AZURE_EXTENSION_DIR` 模擬沒裝擴充套件,實測兩種值的輸出:
     - `AZURE_EXTENSION_USE_DYNAMIC_INSTALL=no` 時,輸出是 `'app-insights' is misspelled or not recognized by the system.`,不含 `extension`。實作會落到「其他」,印出 misspelled,而不是安裝指令。
     - 預設的 yes_prompt 加上標準輸入接空裝置時,輸出是 `The command requires the extension application-insights... Run 'az config set extension.use_dynamic_install=yes_without_prompt'`。這句提示的指令不是 spec 想印的 `az extension add`。
   - S6 的 ④ 用的假字串只對應第二種,所以測試會綠、真機不一定。
   - file: 上述 `az` 輸出為我本機 azure-cli 2.94.1 實測。
severity: major
   blocking: 是。spec 的偵測規則與它自己要求的環境設定矛盾,實作者會挑錯值。

4. Prometheus 查不到資料直接判沒過、不給寬限,依據不成立(〈不做〉、〈Prometheus 怎麼查〉、S8 的 ②)
   引句:「Prometheus 查不到資料不給延遲寬限」
   - 理由寫「抓取週期通常 15 到 60 秒,觀察期已經涵蓋」。但預設範例 `increase(x[$window])` 至少要窗內有 2 個樣本。
     - 觀察期下限 15 秒。
     - 抓取週期若是 60 秒,窗約 65 秒只有約 8% 機率含 2 個樣本。
     - 結果是空 vector,被判成結束碼 1「沒在工作」,並寫沒過收據。
   - 代管 Prometheus 從抓取到可查還有寫入延遲,spec 沒提。
   - 這跟〈要人裁〉第 3 項不一致:Application Insights「查不到資料」算驗不了並印怎麼接。Prometheus 的指標名寫錯,卻變成「沒在工作」。
   - 理由的依據是「通常」,沒有出處,見 finding 9。
severity: major
   blocking: 是。字面實作會在資料還沒到或查詢寫錯時產生假的沒過,而且收工鉤子會擋。

5. 「某一項驗不了不擋其他項」與既有的中止機制、90 秒總時限互相打架(〈結果怎麼合〉、〈實務隱患〉效能、S9 的 D)
   引句:「某一項驗不了不擋其他項照做(同一段裡能做的都做)」
   - 第一批 `run.kubectl` 逾時或連不上會丟 `_DvAbort`,外層整段中止,後面的檢查全不做。spec 的 `az` 呼叫說「沿用第一批的單一呼叫上限」。照同樣寫法實作,`az` 逾時就會跳過其餘觀測項,違反 S9 的 D。spec 沒說 `az` 逾時要不要丟 `_DvAbort`。
   - 效能段寫「8 項上限下最壞約 80 秒,受一段總時限 90 秒管」。但同一個 `_DvRun` 的 90 秒,已先被 `kubectl get`、讀 Secret、port-forward(最多等 10 秒)花掉。
   - 實際上 8 項填滿時,尾端的項目大多會因剩不到 5 秒而驗不了。上限 8 項名存實亡,而且驗不了的原因不是資料問題。
   - file: `scripts/lumos:48898` 到 `scripts/lumos:48914`(`kubectl` 的逾時與中止處理),`scripts/lumos:47665` 到 `scripts/lumos:47667`(`_DV_TOTAL`、`_DV_CALL_TIMEOUT`、`_DV_MIN_LEFT`)。
severity: minor
   blocking: 否。S9 的 D 已寫明期望,實作者會注意到衝突,只是要自己決定做法。⚠ 實際會不會踩到 90 秒上限要看叢集反應時間。

6. 查詢的時間格式與輸出取值路徑沒定義(〈Application Insights 怎麼查〉)
   引句:「`--start-time <基準時刻> --end-time <現在> --only-show-errors --output json`」
   - 擴充套件的 `get_timespan` 直接把兩個字串接成 `start/end` 交給 API,沒帶時區的當 UTC。基準的 `ts` 是 epoch 秒,若用本機時區的 naive 字串轉出來,台灣機器會偏 8 小時,窗落在未來,永遠查到 0。
   - 第 4 步要求「過去 24 小時」,但沒寫要帶 `--offset 24h` 還是 `1d`。預設 offset 只有 1h。
   - 真實輸出是 `tables[0].rows[0]` 的形狀,spec 與測試只寫「一列兩欄」,沒寫路徑。
   - file: `/Users/enzo/.azure/cliextensions/application-insights/azext_applicationinsights/util.py:36`(`get_timespan`),以及 `az monitor app-insights query --help` 的 `--offset` 說明。
severity: minor
   blocking: 否。spec 沒寫、不算字面錯,但實作者容易做錯時區。

7. 清單欄位的驗證不齊,漏掉第一批刻意擋的那一類(〈清單格式〉欄位表、S1)
   引句:「叢集內 Prometheus 的 Service 名、埠(1 到 65535 的整數)、namespace(沒寫用驗收目標的)」
   - 第一批對會變成 kubectl 參數的名字,一律走 `_DV_K8S_NAME`,理由寫在 `scripts/lumos:47681` 到 `scripts/lumos:47683`。
   - spec 沒要求 Prometheus 的 `service`、`namespace` 合 Kubernetes 命名規則,也沒要求 `port` 是 1 到 65535 的整數。S1 的列舉也不含這幾項。
   - 另外 `subscription` 與 `resource_group` 的失敗案例沒有對應的預期值列。
   - 結果碼不是 2 的清單格式錯,會在實作時被各自補或漏掉。
severity: minor
   blocking: 否。條款漏列,實作者照慣例大概會補,但沒條款綁住。

8. 被這次改動牽連、但沒列入範圍的讀者與敘述(〈不做〉、〈回退〉)
   引句:「不改收工那支鉤子。」
   - 鉤子擋下訊息會對每個目標印 `start` 與 `finish` 兩行,`finish` 後面固定註明「← 有宣告佇列的目標才需要」。只有觀測項、沒有佇列的目標,agent 會被誤導成不用跑 `finish`。
   - 另外有四處文字或指令說明會過期:
     - skill 指令說明 `skills/lumos-project-notes/commands/04-自檢與健康.md` 第 8 行,寫「有宣告佇列的目標隔觀察秒數再跑 finish」與「要驗佇列先寫」。
     - 子指令說明 `scripts/lumos:98639` 的 help 字串,只列部署完成、擴展規則、佇列。
     - `Systems/部署後驗收.md` 第 84 行,寫「沒有宣告佇列時…不需要觀察…對這種目標跑 finish 也照 start 一樣一次判完」。這與 S2 衝突,要改寫。
     - 第一批計劃的 REVISIT 2027-01-31「做成共用的一支」。它在 `Projects/部署後驗收_計劃.md`,但 spec 的 `lands_in` 只有 `Systems/部署後驗收`,沒寫誰去關這一條。
   - 〈回退〉說「收據多出來的欄位」,但 spec 沒新增欄位,只多了 `checks` 的字串。
   - file: `scripts/hooks/claude/deploy-verify-hook.py:1664`。鉤子沒有讀 `checks` 或基準檔,所以讀寫邊界沒壞,只是文字過期。
severity: minor
   blocking: 否。agent 跑 `start` 時結果碼 3 與「基準已記」會自己更正,影響限於文字。

9. 〈依據來源〉的缺列與撐不住的出處(整表)
   引句:「官方文件說資料通常幾分鐘內可查」
   - 這句出現在 S5 的來源欄,但〈依據來源〉表沒有對應列,也沒有網址。
   - 預設 180 秒寬限、Prometheus 的 `/api/v1/query` 回應形狀(`scalar`、`vector` 是 `[ts,"字串"]`),以及整段時間上限的執行緒做法,表裡都沒有出處。
   - 「Prometheus 不給寬限」那條只有「通常 15 到 60 秒」,沒有出處。
   - 代管 Prometheus 那列的出處我核對過:權杖是 `https://prometheus.monitor.azure.com`、角色要 Monitoring Data Reader,與 spec 一致。但同一頁還寫了兩件 spec 沒提的限制:
     - 查詢必須恰好含一個 `__name__` 比對,所以兩個指標相除的查詢式會被 422 擋下,在 spec 裡變成「驗不了」。
     - 官方範例只示範 Entra 應用程式的 client credentials,spec 用的是 `az` 使用者權杖,出處沒涵蓋。
   - 結果型別(`matrix`、`string`)在判法裡也沒定義。
   - 網頁:https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/prometheus-api-promql
severity: minor
   blocking: 否。文件精度問題,而且 finding 4 已涵蓋最嚴重的一處。

10. 共用讀取函式的執行緒做法(〈共用讀取函式〉)
    引句:「請求放在一條背景執行緒裡跑,主執行緒最多等整段秒數,等不到就回逾時、不再理那條執行緒」
    - 逾時後那條執行緒還握著帳密或權杖,繼續讀到本文上限(4 MB)為止才結束。程序會在命令結束時退出,這個風險有限。
    - 既有測試 `t_deploy_verify_mgmt_slow_redirect_deep` 會直接改 `lab.m._DV_HTTP_TIMEOUT`(`scripts/test_lumos.py:196826`)。新函式若在匯入時就讀死常數,這條回歸測試會失效。spec 沒寫要在呼叫時才讀。
severity: minor
    blocking: 否。

實務隱患逐類(這份 spec 碰「對外送出」與「守衛面」):
- 對外送出:權杖只送 https 且網域限制為 `.prometheus.monitor.azure.com`、不跟轉址,這方向正確。缺口是 finding 1(代理)。
- 守衛面:`az` 驗不了不寫收據,所以專案宣告了觀測項但還沒接 Application Insights 時,收工鉤子會持續擋到放棄為止。這是〈要人裁〉第 3 項已裁的取捨,記一筆。
- 併發:基準檔不分會談,spec 沿用第一批的「後記蓋先記」說法。我沒找到新的衝突,無。
- 效能:見 finding 5。
- 資源釋放:`az` 子程序沿用程序群組收尾,無新增問題。執行緒見 finding 10。
- 回滾:revert 提交即可。基準檔格式沒變,舊基準仍可讀,無。

總結:最嚴重是 major,blocking 共 4 條(finding 1、2、3、4)。
