severity: major

我從不正常輸入的角度讀完整份 spec,並用 `az`(只做唯讀查詢)、標準函式庫小實測和程式碼對照。實測用的臨時目錄已刪。

**1. Prometheus 查詢式怎麼放進網址沒寫,照字面做,常見查詢全部驗不了**
- 段落:〈Prometheus 怎麼查、怎麼判〉
- 引句:「打 `/api/v1/query`(即時查詢),參數 `query`。」
- 問題:spec 沒說要做網址編碼。S7 的測試查詢 `sum(increase(x_total[75s]))` 沒有空白,所以測試過得了,實際使用會壞。
- 佐證:file: `scripts/lumos:47992` 現行寫法是直接組網址再交給 urllib。
- 實測(Python 3.14):
  - 查詢式有空白,例如 `sum by (job) (x)`,拋 `http.client.InvalidURL`。
  - 查詢式有中文,例如 `{a="訂單"}`,拋 `UnicodeEncodeError`。
  - `+`、`&`、`#` 會被原樣吃掉或截斷。用 `urllib.parse.urlencode` 才都正常。
- 這些例外都被歸成「連不上」(驗不了),所以結果是永久驗不了。
- 另外,spec 沒定義 GET 網址長度。`query` 上限 2000 字,中文編碼後約 18KB,可能被代管端點拒絕。
severity: major
blocking: 是。照字面實作會讓含空白或中文的查詢永遠驗不了。

**2. App Insights 的 `--start-time` / `--end-time` 沒定格式與時區**
- 段落:〈Application Insights 怎麼查、怎麼判〉
- 引句:「--start-time <基準時刻> --end-time <現在> --only-show-errors --output json」
- 問題:基準時刻存的是 epoch 浮點數,spec 沒說轉成什麼字串。
- 佐證:file: `/Users/enzo/.azure/cliextensions/application-insights/azext_applicationinsights/util.py:46` 把兩個字串原樣串成 `start/end` 的 timespan。
- 實測:`az` 說明只列 `yyyy-mm-dd hh:mm:ss.xxxxx +/-hh:mm`。這台機器的本地時區是 CST(UTC+8)。
- 如果實作者用 `datetime.fromtimestamp(ts).isoformat()`,會產生沒有時區的本地時間。⚠ 我沒有資料可實測伺服器怎麼解讀沒時區的字串,但 ISO 8601 慣例是當 UTC。
- 若真如此,窗口會落在 8 小時後的未來,查到 0 筆。過了寬限再查 24 小時有請求,就判「沒過」並印「不要自己退版」,是假失敗。
- 另一個缺漏:spec 沒說 24 小時那次查詢怎麼給範圍。`--offset 24h` 我實測可用。
severity: major
blocking: 是。時間字串格式沒釘,實作者容易做出時區偏移的假失敗。

**3. 代管 Prometheus 的權杖指令輸出帶換行,spec 沒說要去掉**
- 段落:〈Prometheus 怎麼查、怎麼判〉
- 引句:「再打 `<endpoint>/api/v1/query`,標頭帶權杖;不跟轉址」
- 實測:`az account get-access-token --resource https://prometheus.monitor.azure.com --query accessToken --output tsv` 輸出 2357 字元,結尾是一個 `\n`。
- 實測:`http.client` 對 `Bearer <token>\n` 拋 `ValueError: Invalid header value`。
- 佐證:S7 的 C 用的假權杖 `tok123` 沒有換行,測試不會發現。
- 這個 `ValueError` 在現行讀取程式碼會被歸成「連不上或回應不完整」(驗不了),訊息誤導,而且代管路徑會每次都壞。
- 另外,多個 tenant 時要不要帶 `--tenant`、每個 prometheus 項是否重複拿權杖,spec 都沒提。
severity: major
blocking: 是。照字面直接用 stdout 當權杖,代管路徑必壞。

**4. Prometheus 查到 0 筆直接判沒過、不給寬限,「觀察期已涵蓋抓取週期」的前提不成立**
- 段落:〈不做〉、〈Prometheus 怎麼查、怎麼判〉
- 引句:「它的抓取週期通常 15 到 60 秒,觀察期(最少 15 秒、預設 60 秒)已經涵蓋」
- 問題:`increase()` / `rate()` 的範圍內至少要有 2 筆樣本才有值。
- `observe_seconds=15` 搭配 30 或 60 秒的抓取週期時,範圍內不到 2 筆,回空 vector。
- spec 把空 vector 判成結束碼 1(沒過),會寫 fail 收據並在正式環境印「不要自己退版,先問人」。這是假失敗。
- App Insights 同樣是 0 筆,卻有寬限,兩邊不一致。
- 補一個子點:每次重跑 `finish`,`$window` 會變長,所以重跑能自癒。但 spec 只在〈不做〉寫了一句,沒進判法,也沒進預期值表。
severity: major
blocking: 是。實作者會把「空結果」一律當沒在工作,短窗口時會做出誤擋的守衛。

**5. 回退段落沒考慮「已寫了 observe 的清單」**
- 段落:〈回退〉
- 引句:「清單不寫 `observe` 就完全是第一批的行為;整批要拿掉時還原這批的提交即可」
- 佐證:file: `scripts/lumos:47696-47788`(`_dv_validate_checklist`)不檢查未知欄位,`observe` 會被默默忽略。
- 佐證:file: `scripts/lumos:48166,48363` 只有觀測項、沒有佇列的目標算 `declared`、沒有 `queues`,舊版一次判完就寫 `pass` 收據,checks 只有「部署完成」。
- 結果:專案若已在清單寫了 `observe`,照 spec 還原提交後,觀測項被忽略,卻拿到 pass 收據。收工鉤子認 `pass`,等於守衛靜默失效。
- 還原需要同時處理清單,或讓舊版對未知的 `observe` 報錯。spec 都沒提。
severity: major
blocking: 是。回滾路徑讓守衛靜默變弱。

**6. 共用讀取函式對「外部 HTTPS 主機」也強制不走代理 ⚠**
- 段落:〈共用讀取函式〉、S10
- 引句:「不走代理、不跟轉址、本文超過上限算失敗——沿用第一批讀管理介面的三條」
- 問題:第一批的「不走代理」是為了打 127.0.0.1(接埠到本機)。代管 Prometheus 的網址是公網的 `*.prometheus.monitor.azure.com`。
- `az` 會照 `HTTPS_PROXY` 走代理,所以權杖和 App Insights 查詢可通,唯獨 Prometheus 查詢直連。在必須經代理才能出網的公司網路,代管路徑永遠連不上,又沒有開關可調。
- ⚠ 我不知道公司網路是否強制代理;spec 自己也寫「到職後公司實際…可能跟實驗不同」。
- S10 的 E 只測了 127.0.0.1 的目標,沒測外部目標。
severity: major
blocking: 是。只要公司網路強制代理,代管 Prometheus 就整條不可用。

**7. Prometheus 回應的壞形狀沒列全,未處理例外的結束碼 1 會和「沒在工作」撞號**
- 段落:〈Prometheus 怎麼查、怎麼判〉、S8
- 引句:「結果要是單一數字:`scalar`,或恰好一筆的 `vector`;多筆 → 驗不了」
- 沒定義的輸入:
  - JSON 頂層是陣列或 null。
  - `data` 缺漏。
  - `resultType` 是 `matrix` 或 `string`。
  - vector 元素沒有 `value` 鍵,例如 native histogram 只有 `histogram`。
  - `value` 不是兩元素。
  - `value[1]` 不是字串。
- 另外,`float()` 會接受 `"1_0"`、全形 `"１２"`、`" 12 "`。
- 佐證:file: `scripts/lumos:48337-48377` 的 `cmd_deploy_verify` 只接 `_DvAbort`,沒有兜底 `except Exception`。未處理例外會讓程序以結束碼 1 退出,和「1 = 沒在工作」同號,雖然不寫收據。
- 第一批同類程式(`_dv_queue_numbers`)是逐一防護的,所以 spec 該明講「其他形狀一律驗不了」。
severity: major
blocking: 是。漏掉形狀會讓實作者做出會崩潰且結束碼誤導的守衛。

**8. az 逾時是否中止整段,和 S9 的「驗不了不擋其他項」衝突**
- 段落:〈Application Insights 怎麼查、怎麼判〉、〈結果怎麼合〉
- 引句:「某一項驗不了不擋其他項照做(同一段裡能做的都做)」
- 佐證:file: `scripts/lumos:48355` 第一批的逾時走 `_DvAbort`,會中止整段後面的檢查。
- 如果實作者沿用 `run.kubectl` 的模式處理 az 逾時,一個慢的 App Insights 項會讓後面的 Prometheus 與佇列都不做,和 S9 矛盾。spec 沒說 az 逾時是中止整段還是只算這一項。
severity: minor
blocking: 否。S9 已寫明要照做,條款可作判準,但要在實作時留意。

**9. 「少裝擴充套件」的訊息與環境變數都沒對上實況**
- 段落:判法第 2 步、S6 的④
- 實測:這台機器預設會靜默自動安裝擴充套件(我的臨時 `AZURE_EXTENSION_DIR` 被自動裝進了 `application-insights`)。
- 實測:設 `AZURE_EXTENSION_USE_DYNAMIC_INSTALL=no` 且缺擴充時,`az 2.94.1` 回 `ERROR: 'app-insights' is misspelled or not recognized by the system.`,結束碼 2。
- spec 的 S6 ④用的是「The command requires the extension application-insights」,實際不會出現這句,所以分類永遠落到「其他→附第一行」。
- spec 也沒寫出環境變數的名稱。
- 同一步還有一個順序問題:`AuthorizationFailed` 的訊息會帶資源路徑。若 app 名含 `extension`,會先被「含 extension」那條攔走。
severity: minor
blocking: 否。結果仍是驗不了,只是提示文字錯。

**10. 失敗筆數的條件依賴隱含轉型 ⚠**
- 段落:〈Application Insights 怎麼查、怎麼判〉
- 引句:「requests | where cloud_RoleName == "<role>" | summarize total=sum(itemCount), failed=sumif(itemCount, success == false)」
- 實測(`requests | getschema`):`success` 是 `System.String`。
- 實測(`datatable` 模擬):`success == false` 只比對字串 `"False"`,把 `"false"` 與空字串算成不失敗(筆數 2,對照 `tobool(success) == false` 是 6)。
- 標準 SDK 送 `"True"` / `"False"` 時沒問題。⚠ 我沒有真實資料,不確定別的 SDK 是否會送小寫。
- 失敗被少算時會假通過。
severity: minor
blocking: 否。主流 SDK 大小寫一致,改成 `tobool(success)` 即可。

**11. 效能數字把「每個工作負載最多 8 項」當成「每個目標最多 8 項」**
- 段落:〈清單格式〉、〈實務隱患〉效能
- 引句:「8 項上限下最壞約 80 秒,受一段總時限 90 秒管」
- 問題:上限是每個工作負載 8 項,目標底下工作負載數不限。5 個工作負載各 2 項,每項 2 到 5 次呼叫,就會超過總時限。
- 90 秒還要分給 kubectl、接埠(最多 10 秒)和漂移比對,所以後面的項會被「超過總時限,沒跑」,變成結果碼 2。
- spec 也沒說相同的 (app, resource_group, role) 是否去重。
severity: minor
blocking: 否。總時限會兜底,但該寫明限制是整個目標,還是會誤判。

**12. 欄位字元規則含糊,以及 Prometheus 欄位的格式與交叉組合沒定**
- 段落:〈清單格式〉欄位表
- `role` 與 `app` 寫「英數」,沒說是 ASCII 還是 Unicode。第一批用 `[a-z0-9]` 搭配 `\Z`。`role` 允許「空白」,若實作成 `\s` 會放行換行。
- 實測:查詢式的字串字面含換行時,Kusto 回 `BadArgumentError`。引號則用 `\"` 轉義是可行的,所以「不收引號」只是保守,不是必要。
- Prometheus 的 `service` 與 `namespace` 沒說要符合 Kubernetes 命名規則,第一批為這點專門驗過(`scripts/lumos:47681-47684`)。
- `port` 在用 `service` 時是否必填沒寫。`endpoint` 搭配多餘的 `port` 是否算格式錯也沒寫。
- `endpoint` 的路徑或結尾斜線沒寫。實測 `https://x.prometheus.monitor.azure.com/` 加 `/api/v1/query` 會變成 `//api/v1/query`。
- `endpoint` 的埠錯誤如 `:abc`,用 `urlsplit().port` 取值會拋 `ValueError`。
- S1 的 25 個案例都沒覆蓋上述情況。
severity: minor
blocking: 否。多半落到驗不了或格式錯,不會做出危險行為,但實作者要自己猜。

**13. 本機時鐘與 Pod 時鐘的偏差沒處理**
- 段落:〈Application Insights 怎麼查、怎麼判〉
- App Insights 的 `timestamp` 由 Pod 端 SDK 寫,窗口邊界用的是本機時鐘。
- 本機慢了或快了數十秒,窗口 60 秒的邊界請求會被排除或多算。
- 窗口只有 15 到 60 秒時,這個偏差影響比較明顯。
severity: minor
blocking: 否。有寬限與重跑兜底,影響只限邊界,但至少該在〈實務隱患〉寫一句。

**14. 判法第 4 步引用「第一批同一套提示」,但第一批提示是佇列專用**
- 段落:判法第 4 步、S4
- 佐證:file: `scripts/lumos:48332-48334` 的 hint 內含「送一筆測試訊息到 {names}(用 kubectl exec 或 kubectl run…」。只有觀測項的目標沒有佇列,`names` 是空的。
- S4 已寫了「自己打一筆請求」,但判法第 4 步寫「同一套提示」,兩邊不一致。
severity: minor
blocking: 否。S4 可作判準,實作時要拆成兩套文字。

**交叉引用核對**
- 〈要人裁〉第 4 項、判法第 1、2 步、判法第 4、5 步、S6、第一批〈要人裁〉等引用都存在。
- S11 的 `t_deploy_verify_pass_writes_receipt` 存在於 `scripts/test_lumos.py:194845`。
- 其餘 `t_deploy_observe_*` 是新測試,尚未存在,屬正常。

**已讀無 finding 的節**
- 〈為什麼〉、〈名詞〉、〈範圍〉、〈不做〉:已讀,無 finding(代管網域後綴規則另見第 12 條)。
- 〈兩段流程〉:已讀,無 finding。檢查了 `start` / `finish` 邊界(S2 B 的「等 30 秒」、S5 A 的「等 175 秒」算式)和基準 TTL 1800 秒大於觀察 600 加寬限 900 的組合,都成立。
- 〈要人裁〉、〈依據來源〉:已讀,無 finding。

**固定席節點**
- 附的 `Systems/部署後驗收` 在會談目錄沒有那篇,無法對照它宣稱的合約。
- 我另外讀了 `scripts/hooks/claude/deploy-verify-hook.py:1500-1545`。鉤子只讀 `result in ("pass","ready-only")` 與清單的 namespace 結構,不讀 `observe`,所以〈不做〉裡「不改鉤子」成立,這份設計不影響鉤子的行為。
- 唯一關聯是第 5 條:還原提交後舊版產生的 pass 收據,鉤子照放行。

**實務隱患逐類**
- 併發:無新增風險。收據一張一檔,基準用原子寫,兩個 `finish` 同時跑只是各寫各的收據。
- 效能:見第 11、4 條。
- 資源釋放:背景執行緒逾時後不回收,標為隨程序結束。但對方慢送時,它握著接埠的連線到程序結束或接埠被收掉為止。這在一次性命令列可接受,但 spec 沒寫 az 子程序逾時是否殺整個程序群組。
- 回滾:見第 5 條。
- 對外送出:權杖只送到網域後綴相符的 https 主機,但「不走代理」見第 6 條,權杖尾端換行見第 3 條。
- 守衛面:假失敗見第 2、4 條,假通過見第 5、10 條。

總結:最嚴重為 major,共 7 條 blocking(第 1 到 7 條),另有 7 條 minor(第 8 到 14 條)。
