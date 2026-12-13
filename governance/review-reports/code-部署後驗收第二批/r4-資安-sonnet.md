severity: minor

1. 基準檔時刻是超大整數時 `math.isfinite` 會丟 OverflowError 而崩掉
severity: minor
blocking: 否
引句:「or not isinstance(base.get("ts"), (int, float)) or not math.isfinite(base["ts"]):」
file: `scripts/lumos:cmd_deploy_verify(finish 讀基準那段)`
歸因:有證據的修復回歸(本輪新加的檢查,沒有蓋到整數這條路)
1. 誰:手改過基準檔的人(推論,屬刻意偽造,落在系統天花板)。
2. 從哪:`lumos deploy-verify finish`。
3. 送什麼:`~/.cache/lumos/deploy-verify/base.*.json` 裡 `ts` 寫成 `1` 後面接 400 個 0。這是 JSON 整數,不是浮點。
4. 拿到什麼:`isinstance(..., (int, float))` 會過,`math.isfinite(10**400)` 隨即丟 `OverflowError: int too large to convert to float`。我在本機直接跑過這一步,確認會丟。
5. 後果:finish 帶著 Traceback 以結束碼 1 結束。這是往「沒過」那一邊失敗,不是被放行,所以沒有繞過守衛。
6. 前提:基準檔在使用者家目錄的快取裡,repo 裡的清單寫不到它,所以不是外部可控的輸入。
7. 順帶:修補前的 `now - base["ts"]` 也有同樣的崩法。
8. 建議:把檢查包進 `try/except (OverflowError, ValueError)`,或先排除 `bool`、整數超範圍的值,再當成「沒有基準」處理。

三類逐類的「已看」結論
- ①提示注入:已看,無。
  - 印給 AI 的外部文字有 `str(e)[:200]`、`body` 說明、`_dv_az_why` 的 `splitlines()[0][:200]`、工作負載名、`role`、`service`。
  - 清單來的欄位(role、app、resource_group、subscription、service、workload)都先過整串比對的正規式,不含換行與控制字元。
  - 例外訊息是函式庫產生的:BadStatusLine 用 repr,JSONDecodeError 與 UnicodeDecodeError 不帶內容。
  - 唯一可能帶外部字的是環境代理回的 `Tunnel connection failed: <狀態文字>`。它來自使用者自己設定的代理,攻擊路徑要有中間人,我只算縱深防禦。
  - 這一點沒有收進發現,理由是 `_dv_http_get` 已經截斷在 200 字、不跨檔,而且不是 repo 作者能控制的路徑。
  - BaseException 分支只交回 `type(e).__name__`。類別名由程式與函式庫決定,外部服務的字帶不進來。
- ②讀寫與執行越界:已看,無。
  - az 參數:`app`、`resource_group`、`subscription` 的首字元不是 `-`。`subscription` 允許以空白開頭,但 argparse 不會把空白開頭的字串當旗標。
  - 查詢式:`role` 不收引號與反斜線,`exclude_paths` 只收 `/[A-Za-z0-9_.-]+`,`query` 的 `$window` 換成整數秒。KQL 與 PromQL 都跳不出字串。
  - 權杖目的地:endpoint 先要求整串是英文字元,再用 `^https://(?:[A-Za-z0-9-]+\.)+prometheus\.monitor\.azure.com/?\Z` 比對。
  - 逐一試過這些寫法:
    - 大小寫:靠 IGNORECASE 放行,主機名本來就不分大小寫。
    - 結尾點:`\Z` 擋掉。
    - 百分比編碼:`%` 不在字元集。
    - IDN 與 Kelvin 符號、長 s:isascii 擋掉。
    - `@`、`\`、`:`、`?`、`#`:不在字元集。
    - 空標籤:正規式要求每個標籤至少一個字元。
  - 轉址:`_NoRedirect` 回 None,不會把權杖帶到別的主機。
  - 殘餘:任何 `*.prometheus.monitor.azure.com` 的主機都會收到權杖,但主機由 Azure 管,攻擊者看不到 Azure 服務端收到的標頭,所以不構成外洩。
  - 權杖本身:不印、不存檔,只在形狀錯時印固定句子;`_DV_TOKEN` 的字元集不含空白與換行,不能拿來注入標頭。
  - port-forward:`service` 與 `namespace` 先過 K8s 名稱檢查,首字元不是 `-`。
  - 收據與基準:收據的檢查清單只放固定字串,基準寫在 `~/.cache`,不寫進 repo。
- ③非刻意、一步就能繞過的守衛:已看,只有上面那一條 minor。
  - 基準時刻:無限大、負無限大、NaN 都會被擋成「沒有基準」。過期的基準由 `age > _DV_BASE_TTL` 擋,時刻在未來的會被「觀察時間未到」擋。
  - 結束程序類例外:`SystemExit` 與 `KeyboardInterrupt` 在背景執行緒被接住、交回失敗,不會被當成通過。
  - 殘餘的 `LUMOS_SKIP_*` 與 `PYTHONPATH`:這批改動沒有新讀取它們。
  - `_dv_http_get` 的 `except Exception` 之後接 `except BaseException`,順序正確,不會讓逾時分類被蓋掉。

總結:最高等級 minor
