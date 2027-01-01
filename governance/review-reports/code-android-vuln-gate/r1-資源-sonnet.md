severity: major

### F1 連不上的判定與「不再等」旗標跨兩個官方來源共用,Google 一邊不通就讓 C# 漏洞查詢整段沒跑

severity: major
blocking: 是

引句:「self.offline = not _dn_reachable(url)」

file: `scripts/lumos:76607`

依據: repro: `python3.14 -I probe.py`(載入 b5f22af4 的 `scripts/lumos`,替換 `_dn_reachable` 讓只有 nuget 網址回連得上,`_DN_OFFLINE_CAP` 縮成 2 秒)

```
# r.online("/bin/sleep","5",m._GL_OSV_DB); r.online("/bin/echo","restore",m._VS_SOURCE)
B osv rc= None
B nuget(reachable) rc,out= (None, '') why= 連不上官方來源:時間到了,沒有再等
```

1. 混著 C# 與 Gradle 的 repo,`storage.googleapis.com` 被擋或很慢,`api.nuget.org` 正常。
2. `_vs_work` 先跑 Gradle(`scripts/lumos:76781`)。第一次 `online()` 探的是 Google,`offline=True` 存在整個 `_DnRun` 上,之後不再看網址。
3. osv 那一次等滿 20 秒後 `gave_up=True`。後面每個 `dotnet restore` 直接回 `(None,"","")`,一次都沒執行。
4. C# 專案全部記成沒查到,`checked=0`、`lock_checked=0`,本機回 3,推送放行。改版前這些 C# 漏洞會擋下推送。
5. 訊息還會把連得上的 nuget 講成「連不上官方來源」。
6. 反向情況(探到 Google 不通但 osv 很快失敗)下,`.NET` 還原仍被壓在 20 秒。
7. `t_vuln_offline_does_not_wait` 的替身對所有網址回同一個值,抓不到這件事。

### F2 探測失敗不代表工具連不上,正常的還原會被砍到 20 秒,雲端的 300 秒預算也一樣

severity: major
blocking: 是

引句:「rc, out, err = self.call(exe, args, min(_DN_OFFLINE_CAP, cap or _DN_OFFLINE_CAP))」

file: `scripts/lumos:76651`

依據: repro: `python3.14 -I probe.py`(同一支,把 `urllib.request.urlopen` 換成丟憑證驗證錯誤,總預算 120 秒,用 `sleep 25` 代表一次 25 秒的冷快取還原)

```
A offline= True rc= None sec=20 gave_up= True
A next project: (None, '')
```

1. 探測用的是 Python 的 urllib,實際幹活的是 dotnet 或 osv-scanner,兩邊的連線條件不同。以下情況探測失敗、工具卻連得上:
   - Python 不認公司代理的自簽憑證。`except` 那行自己寫了「憑證不對」也算連不上。
   - 代理只寫在 NuGet.config。
   - 公司擋掉 api.nuget.org、專案走內部鏡像。`restore` 不帶 `--source`,照專案自己的來源走。
   - 網路慢,3 秒內沒回應。
2. 此時第一個超過 20 秒的還原被砍,`gave_up=True`,其餘專案一個都不跑。
3. 本機結果是沒查到、放行。`--ci` 走同一段,給的 300 秒用不到,整次變紅,重跑也不會好。
4. 這跟計劃 S14 的「連得上時應跟現在一樣」衝突:這裡工具是連得上的。
5. 憑證與鏡像這兩種觸發是我依程式推得的,重現只用替身模擬了探測丟例外。

### F3 整批比對失敗時一份一份重跑,模組多的專案會把 120 秒用完,剩下的鎖定檔沒查就放行

severity: minor
blocking: 否

引句:「each = {rel: _gl_ask(run, exe, [rel]) for rel in want}」

file: `scripts/lumos:76960`

依據: file: `docs/lumos-toolchain-knowledge/Projects/Android新專案的套件漏洞擋得住_計劃.md:222`

1. 100 個模組各有鎖定檔,整批那一次回非 0/1 的離開碼,或輸出讀不懂。
2. 之後開 100 次 osv-scanner,每次重新載入資料庫。計劃實測單次 1.0 到 3.9 秒,合計 100 到 390 秒。
3. 總預算 120 秒,排在後面的記成「時間到了」。漏洞閘是 `partial`,只要有一份查成,本機就回 0 放行。
4. 混合專案裡 Gradle 排在 .NET 前面,這段時間也從 C# 那一半扣。
5. ⚠ 整批失敗的一條可能路徑:`--all-packages` 的 JSON 超過 `_DN_READ_MAX`(32M 字)會被截掉。我沒有資料庫可量實際大小,也沒有實跑這條路。用二分法重跑可以把次數從 N 降到約 log N。

### 機械清單與證據逐條判定

誤報: E849b47a95498, E1f3e55bb0047, Ee998e51ef311 理由:前兩處是 `with open(...)`,第三處是 `open(conf, "w").close()`,handle 都有關。

誤報: Eef62e1761833 理由:`_dn_reachable` 開的是 daemon 執行緒,只寫一個區域清單,屬本 repo 範圍外的併發類;查網址卡住時執行緒隨程序結束。

lint 開頭的項目未逐條判。秘密掃描回報有 1 支檔太大或讀不到,跟本鏡頭無關,我沒有追。

### 固定席筆記

- **`Systems/bound-tests-gate`(合約)**:不影響。本包沒改綁定測試的執行與判紅。
- **`Systems/guard-kill`(兩條合約)**:不影響。`_kill_run` 沒有改,本次只是多一個呼叫者。
- **`Systems/lumos-cli-read`(search 合約)**:不影響。沒碰 search。
- **`Issues/code-loop守衛main-direct盲區`**:不影響。`pre-push` 只改漏洞查詢的註解與起點檢查離開碼 4 的分支。
- **`Systems/回合結束寫法檢查`、`Systems/kotlin規則包`**:本包看到的改動只讓提示走 `systemMessage`,擋停條件沒有放寬或收緊。
- **`Systems/套件漏洞閘`**:F1、F2 牴觸它記的「連不上就縮短等待」的前提,那條寫的是「有快取時其實查得成」,沒有涵蓋兩個來源狀態不同、或探測誤判的情況。
- **`Systems/pitfalls-code-loop` 與只列名的節點**:沒發現本包破壞其宣稱的行為;只列名的我沒有逐篇開。

### 其他查過、沒列發現的

- `_kill_run` 逾時與 Ctrl-C 會收掉整個程序群組。
- 下載中途被砍是否留下半個資料庫檔,要看 osv-scanner 內部行為,我沒有驗。計劃量到整包 11 MB、下載加查 2.8 秒。

我沒有跑測試,也沒有跑 dotnet、gradle 或 osv-scanner 的掃描,只跑過 `osv-scanner --version`。臨時目錄已刪。

最高等級:major
