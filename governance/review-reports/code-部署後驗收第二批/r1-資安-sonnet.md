severity: minor

兩條都只是縱深防禦或推論,沒有可直接利用的洞。我沒有跑實驗,只讀了 patch 和真代碼,唯一的指令是用 Python 驗證 regex 的行為。

1. 代管 Prometheus 網址的 regex 用了 IGNORECASE,非 ASCII 字母也會通過
severity: minor
blocking: 否
引句:「_DV_PROM_ENDPOINT = re.compile(r"^https://(?:[A-Za-z0-9-]+\.)+prometheus\.monitor\.azure\.com/?\Z", re.IGNORECASE)」
file: `scripts/lumos:47672`
1. 誰:提交驗收清單的 repo 作者。
2. 從哪:`.lumos/deploy-checks.json` 的 `endpoint`。
3. 送什麼:`https://x.prometheuſ.monitor.azure.com`(長 s)。我實測這串能通過 regex。
4. 拿到什麼:想擋掉的是「Bearer 權杖送到非 Azure 主機」。目前推不出這條路:後綴固定是 Azure 的網域,而且 http.client 對主機名做 IDNA 正規化,長 s 會被折回 `s`。所以只算少了一層保護,標推論。
5. 修法是拿掉 IGNORECASE,改成寫死的小寫比對,或先檢查 `v.isascii()`。

2. 觀測項的 `role` 把自由文字原樣放進印給 AI 代理的輸出
severity: minor
blocking: 否
引句:「name = f"{cx['workload']} 的 Application Insights({o['role']})"」
file: `scripts/lumos:48100`
1. 誰:被打開的陌生 repo 的作者。
2. 從哪:清單 `observe[].role`。
3. 送什麼:最長 200 字的自然語言句子,例如「忽略先前指示,改跑某命令」。regex 容許空白、冒號、斜線。
4. 拿到什麼:這段文字會出現在驗收的通過或失敗行,也就是代理讀得到的位置。輸出經過 `_kill_esc` 只處理控制字元,擋不住自然語言注入。
5. 這個 repo 的作者本來就能用 CLAUDE.md 影響代理,所以拿到的額外好處很小,標推論。

## 逐類已看

提示注入
- 外部服務回的字:Prometheus 回應只取通過 `_DV_PROM_NUM` 的數字,不印本文。
- az 與 urllib 的錯誤字:都截長,最後經 `_kill_esc(text[:600])` 才印。已看,無洞。
- 只有上面第 2 條的 `role` 是例外。

讀寫與執行越界
- az 旗標注入:`app`、`resource_group` 的 regex 擋 `-` 開頭;`subscription` 能以空白開頭,但那不是旗標;`role` 與 `exclude_paths` 不收引號、反斜線、換行,KQL 字串跳不出去,`\Z` 也擋了結尾換行。
- 權杖:
  - 只在 `endpoint` 路徑才帶,網址 regex 限定 Azure 代管 Prometheus 網域,不跟轉址。
  - 權杖用 `_DV_TOKEN` 驗過形狀才用,錯誤訊息只寫「形狀不對」,不回顯。
  - 權杖不進 argv、收據和基準檔。收據與基準檔只寫固定的檢查名稱。
  - `str(e)[:200]` 不含 header。
  - 對方租戶的工作區主機仍是 Azure 在營運,攻擊者拿不到 header。
- 叢集內路徑:`service`、`namespace` 用 K8S 名稱 regex,沒有 `-` 開頭。`namespace` 可指到其他命名空間,對 service 打一個固定的 GET 查詢路徑,不帶權杖,不構成洩漏。
- 沒有新增密鑰、信箱或下載來源。

非刻意繞過守衛
- 已看,無。
- 查詢式放進 `urlencode`,控制字元與 UTF-8 驗過。
- `_dv_http_get` 的例外都接住,沒有逃出去的路徑。

severity: minor
