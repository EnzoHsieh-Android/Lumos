severity: clean

我沒有找到會做出錯行為的輸入,所以沒有 finding。查證方式是逐 hunk 走一遍程式,再對照計劃〈預期值表〉S3–S9。我也在 `--shared` 副本裡跑了 `-k deploy_observe`(170 項全過)和 `-k deploy_stop`(74 項全過)。

## 逐項檢查結果

1. **時間取整與觀察窗**
   - 起往下取整、訖往上取整,與 S3 一致:基準 14:00:00.4、finish 14:01:04.2 得到 14:00:00 與 14:01:05。
   - `_dv_utc` 用 `fromtimestamp(ts, timezone.utc)`,不受本機 `TZ` 影響。
   - 邊界與 S5 一致:`elapsed < limit` 是還在寬限內,剛好等於期限就照過了寬限判。
   - 時鐘倒退被 `age < observe` 擋成 3。
2. **三條 az 與 Prometheus 路徑**
   - 逾時、找不到 `az`、非 0 結束碼都只讓那一項回 2。
   - 24 小時對照查詢前有檢查總時限。
   - `kind != "ok"` 在寬限判斷之前就回 2,與計劃第 1 步一致。
   - 權杖只拿一次:失敗時 `tok["why"]` 會讓字典非空,不會重拿;`short` 不快取,下一項會再試。
3. **`spawn` 抽出對 kubectl 的影響**
   - 逾時、`OSError`、`BaseException` 時 `_dv_reap` 與原版相同。
   - `_DvAbort` 的訊息字面與 `diff` 的 rc 1 分支都沒變。
4. **`_dv_mgmt_get` 改走 `_dv_http_get`**
   - 404 回 `notfound`;其他非 200 回「管理介面拒絕(HTTP n)」。
   - 逾時與過大的字樣由前綴對回原文,本文剛好等於上限仍成功。
   - 只有一處行為差異:回 2xx 非 200(如 204)時,舊版會讀本文再判 JSON 壞,新版直接回「拒絕(HTTP 204)」。計劃〈共用讀取函式〉明寫這樣處理,測試 S10 J 也有守,所以不算 finding。
5. **新舊互讀**
   - 第一批只有佇列的基準檔在新程式讀得出來(`queues` 欄照舊)。
   - 只有觀測項的 start 寫出的基準,`queues` 是 `{}`。
   - 舊程式讀到帶 `observe` 或 `ingest_grace_seconds` 的清單,只是當成一般欄位,不會誤判。
6. **寫一半**
   - 基準寫入走 `_home_cache_write`,是暫存加改名。
   - `spawn` 收到 `BaseException` 會先收掉程序組再往外丟。
   - 背景讀取執行緒是 daemon,例外全部自己接住,不會印到錯誤輸出。
7. **清單格式檢查**
   - 只認 `\Z` 整串比對的正規式;`role`、`app`、排除路徑都排除了能跳出 KQL 字串或被 az 當旗標的字元。
   - 代管 Prometheus 的網址規則擋得住 `user:pass@`、`:port`、`\`、結尾 `?` `#` `:` 與換行。
   - `_dv_validate_observe` 對怪型別(陣列、數字、null、巨大整數、NaN、Infinity、孤立代理字元)都只記錯、不丟例外。
8. **測試品質**
   - 關鍵守衛有行為層測試:Prometheus 在寬限邊界(`after=240`)有案例;`$window` 的值、`Authorization` 標頭、不走代理與走代理、標頭與本文慢送、轉址不跟、例外不當逾時都由假伺服器或假 `az` 驗行為。
   - 我沒有逐條改壞程式重跑。

附帶但不構成 finding 的小事:
- AI 路徑用命令開頭取的 `cx["now"]` 算「還要等 N 秒」,Prometheus 則在送出前才取時鐘,所以前面幾項慢時 AI 的 N 會偏大幾秒。這只影響提示文字,不影響判定。
- `_dv_wait_left` 在離期限不到 1 毫秒時會印「還要等 0 秒」,不可能在實務上碰到。

## pitfalls manifest

- **claim 1(`scripts/lumos` 約 48138 行,`open(` 檔案 handle):誤報。** 命中的是 `urllib.request.build_opener(*handlers).open(req, ...)`,而且包在 `with ... as resp:` 裡。非 200 與例外路徑都會走 `__exit__`;`HTTPError` 另有 `e.close()`。
- **claim 2(約 48156 行,`threading.` 共享狀態有沒有鎖):誤報(併發類在本 repo 範圍外)。** `box` 是單一寫入者的 list append,主執行緒只在 `join` 之後或逾時之後讀。唯一的競爭窗口是主執行緒的 `if box` 與 `th.is_alive()` 之間剛好完成,結果只是多回一個「讀取執行緒沒有交回結果」的失敗,不會判成通過。

## 圖譜鏡頭

- 這次派工沒有附固定席節點(鏡頭計算超時),也沒有「這次新增的殘留」段,所以沒有節點或殘留問答要逐條答。
- 我自己對照被改的兩篇筆記與程式:`Systems/部署後驗收` 新增的七條 WHY 都帶 `[test:…]`,而且測試名都存在於 `scripts/test_lumos.py`。計劃筆記只是加註與把「已知限制」改成已處理,沒有改動合約行。

## 角色卡

- **be-api-compat:** 對外介面只有 CLI 結束碼與清單格式。`observe` 與 `ingest_grace_seconds` 是新增的選填欄位,不改既有欄位的預設值;結束碼語意不變;舊的佇列基準檔照舊可讀。
- **be-authz:** 沒有新增端點。代管 Prometheus 的權杖只送到整串比對過的 `*.prometheus.monitor.azure.com`,不跟轉址,不印也不寫檔。

severity: clean
