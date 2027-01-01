severity: major

### F1 漏洞資料庫那台主機連不上時,混合專案的 .NET 查漏整個不跑〔be-api-compat 不適用;混著 C# 與 Android〕
severity: major
blocking: 是
引句:「已經有一個等到時間到了,後面的不再等。」
file: `scripts/lumos:76603`
依據: repro: `python3.14 -B r.py`(在複本載入 `scripts/lumos`;探測函式對 googleapis 回連不上、對 nuget 回連得上,漏洞資料庫那次呼叫逾時)
```
osv    (None, '', '')
dotnet (None, '', '')
calls  [('osv', 20)] offline True gave_up True
```
1. 輸入:repo 同時有 `.csproj` 和 `gradle.lockfile`。公司防火牆擋 `storage.googleapis.com`,NuGet 正常。
2. `_vs_work` 先跑 Gradle。`online()` 只在 `self.offline is None` 時探一次,探的是第一個網址(OSV)。
3. osv 下載資料庫逾時,`gave_up=True`。
4. 之後 `dotnet restore` 走到 `if self.gave_up` 直接回 `(None,"","")`,一次都沒被叫到(上面 `calls` 只有 osv)。
5. 每個 .NET 專案都記成「連不上官方來源:時間到了,沒有再等」。沒有紅、`looked=0`,離開碼 3,本機放行。
6. 改動前同一個環境,.NET 那一半照常查、有洞就擋。帶 `--ci` 時會紅,所以雲端看得到,本機那道擋等於沒了。
7. 計劃〈做法〉6 寫的是「先對要去的那個官方網址試一次」。`offline` 與 `gave_up` 應該照網址分開記。
8. 既有的 `t_vuln_offline_does_not_wait` 把探測換成一律連不上,抓不到這個錯。

### F2 探測用 Python 的憑證庫,憑證有問題時把連得上判成連不上
severity: minor
blocking: 否
引句:「連不上、代理拒絕、憑證不對:都當成連不上,只會縮短等待」
file: `scripts/lumos:76651`
依據: repro: `SSL_CERT_FILE=/dev/null SSL_CERT_DIR=/nonexistent python3.14 -B c.py`(對照組不設這兩個變數)
```
--- normal
https://api.nuget.org/v3/index.json True
https://osv-vulnerabilities.storage.googleapis.com/Maven/all.zip True
--- no CA bundle
https://api.nuget.org/v3/index.json False
https://osv-vulnerabilities.storage.googleapis.com/Maven/all.zip False
```
1. 輸入:公司代理做 TLS 攔截(CA 只裝在系統鑰匙圈),或 python.org 版 Python 沒跑過裝憑證那一步。dotnet 與 osv-scanner 自己連得上。
2. 探測判成離線,每個連網指令被壓到 20 秒。
3. 冷快取的 `dotnet restore` 超過 20 秒就 `gave_up`,其餘全部不跑,本機離開碼 3 放行。訊息還說「連不上官方來源」。
4. 「只會縮短等待」這句不成立:縮短加上 `gave_up` 會變成沒查。
5. ⚠ 實際環境多常見我沒驗;上面只模擬了「Python 找不到 CA」。

### F3 有提示命中時,推送小結仍說「沒有新增的告警」
severity: minor
blocking: 否
引句:「乾淨那一句;有只提示的命中時不能講成一筆都沒有。」
file: `scripts/lumos:125312`
依據: file: `scripts/lumos:125312`
1. 輸入:推送只帶進一筆 `kt-test-real-time-wait`,結論是 `clean`。
2. `_cl_say_lint_ok` 的 `_head` 沒走 `_lint_new_clean_said`,預設字串照舊是「沒有新增的告警」。
3. 同一段輸出先由 `_cl_say_lint_ok_suppressed` 列出「有 1 筆只提示」,接著印「新增告警閘:沒有新增的告警(…)」,前後打架。
4. 治理帳與 `lint-new` 指令兩處已改,只漏推送這條。

### F4 0 個套件的鎖定檔算「查過一份」,工具沒裝時整道仍記成通過
severity: minor
blocking: 否
引句:「工具列的跟自己讀到的逐份對帳;隨 App 出去的有洞套件交給 add」
file: `scripts/lumos:76937`
依據: repro: `python3.14 -B p.py`(直接呼叫 `_gl_judge`:一份只寫 `empty=` 的檔、一份有套件的檔,原因給「找不到 osv-scanner」)
```
lock_checked 1 unknown 1 rc 0
```
1. 輸入:函式庫根放手寫的 `empty=releaseRuntimeClasspath`(訊息教的做法),App 那份有套件,本機沒裝 osv-scanner。
2. 空的那份讓 `lock_checked=1`,`partial` 判定 `looked>0`,離開碼 0。
3. 掛鉤記 passed,推送彙總列「沒擋」而不是「這次沒檢查」。實際沒有任何套件比對過。畫面上仍有印「沒查到——1 項」。

### 機械清單與證據包
- 4 條非 lint 全判誤報:
  - `kotlin-hints.yml:29` 是 `with open`。
  - `lumos:76653` 的背景執行緒只往自己的區域清單 append,`join` 後才讀。
  - `76662` 是 `with urlopen`。
  - `76897` 是 `open(conf,"w").close()`。
- 誤報: E849b47a95498, Eef62e1761833, E1f3e55bb0047, Ee998e51ef311 理由:檔案都有關閉,執行緒沒有需要上鎖的共享狀態,併發類本 repo 範圍外。
- secret-scan 有 1 支太大或讀不到的檔沒看,我沒有補查。

### 圖譜固定席
- **bound-tests-gate、lumos-cli-read、guard-kill 的合約**:這一包沒動合約測試執行、search 濾網、guard kill 的離開碼與輸出,不影響。
- **code-loop 守衛 main-direct 事故**:`pre-push` 只多了起點檢查離開碼 4 的分支和註解,不動 main 直推判定。
- **回合結束寫法檢查**:擋停條件(rc1、blocked、new 非空)改寫後等價,只多一段給人看的 `systemMessage`。
- **kotlin規則包**:提示名單按「來源加規則編號」完全比對,別條規則不會跟著變鬆。
- **套件漏洞閘**:F1、F4 削弱「沒查到要講成沒查到」這件事,見上。
- **pitfalls-code-loop 與只列名的節點**:pitfalls 分級邏輯這包沒動;只列名的那些我沒逐篇讀。

### 資料狀態五問
- **新舊互讀**:舊掛鉤收到離開碼 4 會寫成「離開碼 4」,彙總有認。新帳種類 `not-run`、`rule-hint` 與新欄位我沒看到會讓舊讀者出錯的路徑;專案總表那段不在這包,沒驗。`lint-new --json` 只加欄位。
- **寫一半**:提示帳分批寫,中斷只會少幾筆統計,不影響放行或擋下。放行檔沿用既有的上鎖原子寫。
- **衍生資料**:「上次完整通過」取兩本帳裡時間最新的一筆(排除 `not-run`),同時刻要全部好。失敗、略過、放寬延後排在後面就照跑。跨分支沿用時還要求到 tip 只差文件,我沒找到能讓程式改動被跳過的輸入。
- **時間**:漏洞放行到期日沿用 `_secinv_today()`。兩台機器時鐘不一致可能讓舊的通過排到後面,但仍受「只差文件」限制。
- **不可逆**:提示規則的放行用 `rewrite=True` 覆寫同一指紋,只換那一筆,不連動別筆。

### 其他
- **角色卡**:這包沒有對外端點,be-authz 不適用;be-api-compat 見「新舊互讀」。
- **沒跑的東西**:沒跑任何測試檔,也沒跑 `dotnet`、`gradle`、`osv-scanner`。重現都是在複本裡直接呼叫函式,其中 F2 的兩次探測有實際連到兩個官方網址。
- **清理**:我自己的臨時目錄已刪。工作樹裡的兩個未追蹤項在我開工前就有。

最高等級:major
