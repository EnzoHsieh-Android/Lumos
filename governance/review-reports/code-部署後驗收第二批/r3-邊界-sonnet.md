severity: minor

1. 基準時刻是無限大或 NaN 時,「觀察時間未到」那句會炸或放行
severity: minor
blocking: 否
引句:「print(f"還不能判:觀察時間未到,還要等 {_dv_wait_left(observe, age)} 秒再跑 finish")」
file: `scripts/lumos:48561`
歸因:未判定(程式能被餵到這個值,但修前同一行也會炸,比較接近有證據的原有漏查,不是這輪修補造成的回歸)

1. 輸入:基準檔 `base.<hash>.json` 的 `ts` 是 `Infinity` 或 `NaN`。`json.loads` 接受這兩個值,`isinstance(base.get("ts"), (int, float))` 也放行。
2. `ts=Infinity`:`age=-inf`,`age < observe` 成立,走進 `_dv_wait_left`,`math.ceil(inf)` 丟 OverflowError,finish 以追蹤輸出結束,不是結束碼 3。我直接呼叫函式驗過:`_dv_wait_left(60, float('-inf'))` 丟 OverflowError。
3. `ts=NaN`:`age=NaN`,`NaN < observe` 和 `age > _DV_BASE_TTL` 都是 False,兩道關卡都放行,finish 把「還不能判」的情況當成已過觀察期往下驗。`_dv_wait_left(60, nan)` 也會丟 ValueError。這條我沒跑完整的 `cmd_deploy_verify`,是從程式推的。
4. 修前的 `int(observe - age + 0.999)` 對無限大同樣 OverflowError,所以不是修補造成的。基準檔只有本工具自己寫,要手動改過才會出現。想補的話,在讀基準時加一道 `math.isfinite(ts)`。
5. 沒跑修前版本,也沒跑 finish 全流程,所以標「未判定」。

## manifest 判定
- 第 48138 行,`open(` 資源類:誤報。那是 `urllib.request.build_opener(...).open(req, ...)`,外面有 `with`,離開時會關閉。
- 第 48156 行,`threading.` 併發類:誤報。這個 repo 把併發題目判為範圍外。而且結果現在只經 `queue.SimpleQueue` 交回,沒有共享狀態。

## 圖譜鏡頭
- 驗證用的 `git diff --stat -- governance/residual-index.json` 在 44174e38..2d8ecdf2 之間沒有輸出,所以沒有新增殘留。
- `Systems/部署後驗收.md`(這支檔的家):修補內容跟筆記字句一致,沒破壞它的行為。它的兩條外部事實(子代理 session_id、systemMessage)講的是鉤子,這輪沒動鉤子。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop` 的合約:不影響。這些合約管的是 code-loop 綁定測試、guard kill 的結束碼、re-inject、測試假綠、search 與處置閘,這輪只動 `_dv_http_get`、`_dv_wait_left` 的呼叫端與文件字句。
- `pitfalls-code-loop`(RISK)與列名的其餘節點:不影響。diff 沒碰 pitfalls 的規則表。
- 我沒有逐篇讀完列名但「超出上限」的那幾篇,判斷依據是它們管的行為和 diff 範圍無關。

## 三問
- 原問題的修復效果:
  - 「結果剛好在兩次檢查之間交回會被丟掉」這個問題,現在由 `queue.get(timeout)` 直接取結果解決,不再有「等完再看執行緒還在不在」的空檔。
  - `-k t_deploy_observe_http` 在副本跑 17 支全過。我沒有改壞做翻紅,所以只能說測試通過,沒有證明測試守得住這個修補。
- 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立:
  - `_dv_http_get` 的兩個呼叫端都會先把秒數壓在有限範圍內:管理介面用固定的 `_DV_HTTP_TIMEOUT`,Prometheus 用 `min(_DV_HTTP_TIMEOUT, max(run.left(), 0.1))`。
  - 我另外直接餵極端值:0、負數、1e-9 都在 0.1 秒內回「逾時」。
  - NaN、1e10、inf 會丟 ValueError 或 OverflowError。這是修前就有的 `th.join(max(total, 0))` 同樣會碰到的限制,現在兩個呼叫端都不會傳這種值,所以只是備註。
  - `_dv_wait_left` 對 `age=-5`(時鐘倒退)印 65,對 0.5 秒印 1,對剛好整數(60 - 0)印 60,都是無條件進位,不會出現「還要等 0 秒」。`60.0000001` 秒給 0 是因為已超過 `observe`,實際不會走到。
- 新發現同一案例在修前、修後各是什麼結果:只有 finding 1,修前修後都炸,見該條。
- 計劃〈清單格式〉欄位表的「不收」條件:
  - 我跑了 `_dv_validate_checklist` 的 `observe_seconds` 邊上輸入:0、-1、1e308、True、1.5、NaN、10**30、"60"、None。
  - 九個輸入全部回「要是 15 到 600 的整數」。
  - 我沒有逐列驗其他欄位。

總結:最高等級 minor
