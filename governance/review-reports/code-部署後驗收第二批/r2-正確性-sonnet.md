severity: minor

## 發現

1. 觀察時間未到的提示仍會印出「還要等 0 秒」(同一個進位毛病,這次只修了一半)

severity: minor
blocking: 否
引句:「print(f"還不能判:觀察時間未到,還要等 {int(observe - age + 0.999)} 秒再跑 finish")」
file: `scripts/lumos:48563`
歸因:有證據的原有漏查(這一行修前修後都沒動,批次一的 44174e385 在 48184 行就有)。

1. 輸入:兩段目標,observe_seconds=60,start 之後 59.9995 秒跑 finish。
2. 走到 `age < observe` 那段:`int(60 - 59.9995 + 0.999)` 等於 `int(0.9995)`,結果是 0。
3. 輸出「還要等 0 秒再跑 finish」,結束碼 3。這就是本輪 `_dv_wait_left` 改用 `math.ceil` 要消滅的那種輸出,但這一行還留著舊寫法。
4. 查證:我在副本的測試檔加了一支臨時探針,`lab.clock(_DV_T0 + 59.9995)` 後跑 finish,印出 `PROBE 3 '還不能判:觀察時間未到,還要等 0 秒再跑 finish\n'`。同一輪對 App Insights 項(寬限 10 秒、已過 69.9995 秒)印的是「還要等 1 秒」,所以只有這一行沒修到。
5. 修前修後的這一行相同(grep 兩版都在),所以兩版結果相同。
6. 影響:代理可能早 1 毫秒重跑,所以標 minor。

2. 共用讀取函式把底層丟出的逾時例外一律說成「逾時」,跟條款 S10 的字面相反

severity: minor
blocking: 否
引句:「if isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError):」
file: `scripts/lumos:48156`
歸因:有證據的修復造成(行為變更),不算功能回歸。

1. 條款 S10 和〈共用讀取函式〉都寫「請求過程丟出例外應回失敗加例外類別名、不當成逾時」。
2. 輸入:把 `urllib.request.OpenerDirector.open` 換成直接丟 `TimeoutError("timed out")`,再呼叫 `_dv_http_get(..., 5.0, ...)`。
3. 修前(8a7e496)回 `('fail', None, 'TimeoutError:timed out')`。
4. 修後(b520d6d)回 `('fail', None, '逾時(超過 5 秒還沒送完)')`。
5. 包成 `URLError(socket.timeout)` 的情況也一樣:修前是 `URLError:<urlopen error x>`,修後是「逾時」。
6. 其他例外沒有被誤歸:`ConnectionRefusedError` 包成 URLError 仍照例外名,`InvalidURL` 仍照例外名,DNS 失敗(gaierror 包成 URLError)也仍照例外名。
7. 我沒找到會把非逾時例外誤歸成逾時的輸入,也沒找到漏歸的逾時。Python 3.10 起 `socket.timeout` 就是 `TimeoutError`。
8. 這個改法合理,但計劃書(條款 S10、預期值表 S10 H)沒同步。照條款字面實作會跟現行測試 S10 K 相反。這是措辭與精度層級的文件不一致,標 minor。

3. 「只驗就緒」訊息改了字,與計劃書「沿用第一批的字」和條款 S11 的 [keeps] 不一致

severity: minor
blocking: 否
引句:「f"補 {_DV_CHECKLIST} 才會驗佇列有沒有人接、觀測系統有沒有在處理請求")」
file: `scripts/lumos:48774`
歸因:有證據的修復造成(行為變更)。

1. 計劃書〈結果怎麼合〉寫「『只驗就緒』的提醒文字都沿用第一批的字」。S11 寫「清單沒有任何觀測項,驗收的行為應跟第一批相同」,並標 [keeps]。
2. 輸入:沒有驗收清單的目標跑 start。修前印「…才會驗佇列有沒有人接」,修後多了「、觀測系統有沒有在處理請求」。
3. 修前修後各印一版,輸出不同。
4. 這是使用者看得到的字,沒有功能影響。綁定測試 t_deploy_verify_pass_writes_receipt 沒斷言這句,所以不擋測試。
5. 計劃書的兩處(第 160 行與範圍 9)互相衝突,而且沒更新。

4. 新清單被第一批的程式讀到時,只有觀測項的目標會被判成一次通過並寫通過收據

severity: minor
blocking: 否
引句:「if "observe" in w:」
file: `scripts/lumos:47783`
歸因:有證據的原有漏查(新格式沒有版本標記)。這不是本輪修補造成的。

1. 輸入:`.lumos/deploy-checks.json` 的 workload 只寫 `observe`、沒有 `queues`,由安裝版的舊 lumos(44174e3)執行。
2. 我把 44174e3 的 `_dv_validate_checklist` 拿來跑同一份清單,回 `[]`,代表它不拒絕未知欄位。
3. 舊程式會把 `observe` 當不存在,`two_phase` 為假,`start` 一次判完,印「✓ 驗收通過」並寫 `result=pass` 的收據。
4. 這會讓沒驗過觀測系統的部署拿到通過收據。反方向(新程式讀舊基準檔、舊收據)我走過一遍,沒問題:舊基準沒有新欄位,新程式用 `.get` 讀。
5. 計劃書沒處理版本相容。範圍上我只標 minor:單人使用,而且得是舊安裝版碰到新清單才會發生。⚠ 我沒有真的用舊版跑完整個指令,只驗了驗證函式。

## 三問回答

① 原問題的修復效果,有行為證據的:
- 長 s 網址:`https://x.prometheuſ.monitor.azure.com` 修前被收、修後被擋。
- 無點 i 網址:`prometheıus` 修前修後都被擋,是原本的規則本來就擋住。
- 進位:`_dv_wait_left(240, 239.9995)` 回 1,`_dv_wait_left(240, 65.00000001)` 回 175。
- 底層逾時歸類:見發現 2 的前後對照。
- 只驗就緒訊息:見發現 3。
- 我另外跑了 `-k deploy_observe_http`(16 條通過)和 `-k deploy_observe_appinsights_grace`(9 條通過)。
- 沒跑的:S1 共用場地的 67 壞 11 好案、權杖 19/8193 字界線、讀取時限取較小者,這些是未判定。
- 測試通過不等於原問題已解決。

② 修補處的正常、錯誤與相鄰呼叫路徑:
- `_dv_http_get` 的相鄰路徑:連線被拒、InvalidURL、DNS 失敗、伺服器收了連線不回應,走過都對。
- 伺服器不回應的情況,1 秒上限約 1.03 秒回「逾時」。
- `_dv_mgmt_get` 的 404、非 200、過大、壞 JSON,翻譯層沒變。
- 小差異:非 200 的 2xx(例如 204)修前走 JSON 解析失敗,現在走「管理介面拒絕(HTTP 204)」,符合 S10 J。
- `spawn` 與修前的 kubectl 寫法逐項對過,等價。

③ 新發現同一案例的修前修後:
- 發現 1:修前修後相同。
- 發現 2:修前說例外類別名,修後說逾時。
- 發現 3:修前修後各印各的字。
- 發現 4:修前修後的程式都沒有版本閘。

## 逐案對照〈預期值表〉

- 判法順序:App Insights 與 Prometheus 的寬限內外分支都對得上,包括剛好等於期限照過了寬限判、多筆回應先於寬限判斷。
- 本輪四處的相鄰路徑:無條件進位、只收英文字元、逾時歸類都走過,大小寫混寫的合法網址(S1 ㊷)我沒另外跑,判未判定。
- `_dv_mgmt_get`:走共用函式後的對外說法與第一批相同。唯一差別是 socket 逾時的字,修前修後都是「回應太慢」,不是這次修補造成的。

## pitfalls manifest

- 第 1 條(檔案 handle,`open(`)是誤報:`_dv_http_get` 的 `.open(req, ...)` 在 `with` 內,離開時會關。
- 第 2 條(併發、共享狀態)是誤報:這個 repo 判範圍外。`box` 只有一條背景執行緒在寫,被放棄的執行緒受 `time.monotonic() <= end` 與本文上限限制,會自己結束。

## 圖譜鏡頭

- 部署後驗收 [家]:這次改動就是它的範圍。程式與筆記摘要同步,摘要裡標的 `[test:t_deploy_verify_two_phase_timing]` 等沒被破壞。
- bound-tests-gate、guard-kill、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read、design-loop:不影響。diff 的 `scripts/lumos` 只動 deploy-verify 區塊(`_DV_*`、`_DvRun`、`_dv_*`、`cmd_deploy_verify`)、`HELP_WHEN` 與 `main` 的 deploy-verify 說明行,沒碰那些節點宣稱的函式。
- pitfalls-code-loop:不影響,只改了 deploy-verify 區塊,沒碰 pitfalls 流程。
- 超出上限只列名的節點:我沒有逐篇讀。
- 「這次新增的殘留」:我跑了 `git diff 44174e3..b520d6d --stat -- governance/residual-index.json`,輸出為空,表示沒有改動,與編排者說法一致。

## 清理

- 我已刪掉自己留下的臨時目錄,包括測試探針留下的 `gctl-run-6wgmvdln`(`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-6wgmvdln`)和 `/tmp/lumos-seat-work/code-部署後驗收第二批/正確性-sonnet`。

總結:最高等級 minor
