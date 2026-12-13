severity: minor

## 發現

1. 另一處倒數秒數仍用舊進位法,剩餘不到 0.001 秒時印「還要等 0 秒」
severity: minor
blocking: 否
引句:「print(f"還不能判:觀察時間未到,還要等 {int(observe - age + 0.999)} 秒再跑 finish")」
file: `scripts/lumos:48563`
歸因:有證據的原有漏查。這一行修前修後都沒動,不是修補造成的。修補只改了 `_dv_wait_left`,漏掉同一種算法的這一處。
1. 輸入:`observe=60`、基準距今 59.9995 秒,也就是 finish 的 `age < observe` 剩餘 0.0005 秒。
2. 這一行算 `int(0.0005+0.999)=0`,印出「還要等 0 秒」。這正是修補要消除的壞數字(S5 G 的類型)。
3. 同樣輸入走 `_dv_wait_left(60,59.9995)=ceil(0.0005)=1`。我在副本直接呼叫過:舊算法得 0,新函式得 1。
4. 兩版查證:修前與修後這行字面相同,所以結果相同(⚠ 沒另外切到修前版跑)。
5. 影響:只有 finish 剛好落在期限前 1 毫秒內才會出現,代理會馬上重跑。
6. 建議改成 `_dv_wait_left(observe, age)`。
7. 另有一點:`base["ts"]` 型別檢查收 NaN 和 Infinity。基準檔是工具自己寫的,所以我不當成發現,只列為備註。
   - 若 ts 是 Infinity,這一行 `int()` 會丟 OverflowError。
   - 若 ts 是 NaN,觀察期檢查會被整個略過。

## 清單網址與逾時歸類查證

- 我用 `_dv_validate_observe` 實跑代管網址,下列都被擋:
  - 全形點、`%2e`、克耳文符號 K(U+212A)、ʼ(U+02BC)。
  - 結尾的換行、空白、反斜線、`//`。
  - 沒有工作區標籤、301 字以上。
- 這些照收:大小寫混寫、結尾單一 `/`、punycode(`xn--…`,本來就是 ASCII)。
- 改壞一:拿掉 `isascii`。`-k t_deploy_observe_checklist_malformed` 跑出 93 過、2 紅,正是 (83)(84)。所以這道守衛的測試有效。
- 改壞二:把逾時判斷縮成只認 `TimeoutError`(不認包在 URLError 裡的)。`-k t_deploy_observe_http_total_deadline` 跑出 15 過、1 紅。所以測試有效。
- `_dv_wait_left` 的輸入實跑結果:
  - 正常、小數、負數、0.0004 都不丟例外;剩 0.0004 秒進位成 1。
  - 負值(已過期)會印出負數,但兩個呼叫端都先判 `elapsed < limit`,不會走到。
  - 傳入 NaN 會丟 ValueError,傳入 Infinity 會丟 OverflowError。呼叫端的 `now`、`base_ts` 都來自時鐘與基準檔,正常不會是這兩種值。
  - Prometheus 路徑 `wait` 是在 `elapsed < limit` 判斷之前就先算。基準 ts 是 Infinity 時,這一行也會丟例外。但修前的 `int(inf)` 同樣會丟,所以不是新問題。
- 逾時歸類:
  - 歸成逾時的有 `TimeoutError`(含 `socket.timeout`,3.10 起是別名)、`ssl` 逾時,以及 `URLError.reason` 是 `TimeoutError` 的。
  - 作業系統回的 ETIMEDOUT(errno 110)也會變成 `TimeoutError` 子類,所以會被說成「逾時(超過 N 秒…)」。實際上可能沒等到 N 秒,訊息稍不精確。我當成措辭問題,不列發現。
  - `ConnectionRefusedError`、`RemoteDisconnected` 這類仍照例外名。
  - 更深一層包的 URLError(URLError(URLError(Timeout)))不會被認,屬極端情形,不報。

## manifest 判定
- 第 1 條(`open(` 資源,`scripts/lumos:48138`)。這個行號落在我讀的 diff 之外。diff 裡驗收相關的檔案存取是 `read_text` 與 `urlopen`,都有 with 或 close,所以判誤報。⚠ 我沒有去核那一行的實際內容。
- 第 2 條(併發,`scripts/lumos:48156`)。它是 `_dv_http_get` 的執行緒與 box,屬併發類,依規則判範圍外、誤報。

## 圖譜鏡頭回答
- 固定席節點 `Systems/部署後驗收.md` [家]:diff 只改摘要裡的「佇列或觀測項分兩段」,與程式一致,不破壞合約。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop` 這幾篇的 ★INVARIANT★:diff 只動 `_dv_*` 驗收函式與該區測試,沒碰 code-loop check、guard kill、re-inject、search、處置閘。不影響。
- `pitfalls-code-loop` [家] 的 ★RISK★:diff 沒改 pitfalls 與代碼審邏輯,不影響。
- 其他只列名的節點:與驗收無關,不影響。
- 「這次新增的殘留」那題:我跑了 `git diff 44174e385be86eb9d0cef33579341fbd6b4ce1cb..b520d6df5e5cec2290325811a4b0cbe415dd7f6d --stat -- governance/residual-index.json`,輸出為空,沒有改動。所以沒有新增殘留、也沒有換編號重問的問答。

## 三問回答
1. 原問題的修復效果:
   - 代管網址:上面兩次改壞,測試都翻紅;實跑非 ASCII 字元全被擋。
   - `_dv_wait_left`:改用 `math.ceil` 後,0.0004 到 0.9995 這一段都印 1。
   - 逾時歸類:直接丟與包成 URLError 兩種都說逾時,測試有效。
2. 修補處的相鄰路徑:
   - 兩個呼叫端都在 `elapsed < limit` 之下呼叫,無負數問題。
   - 另一處手算倒數(`scripts/lumos:48563`)沒有跟著改,見發現 1。
   - 合法網址(大小寫混寫、結尾 `/`)沒被誤擋。
3. 新發現的修前修後結果:發現 1 的字面在兩版相同,所以修前修後行為相同,未由修補造成。

我已刪掉自己建的暫存目錄(`gctl-run-*` 兩份與 `邊界-sonnet`)。

總結:最高等級 minor
