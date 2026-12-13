severity: major

## 發現

### C1 補掃的 PEM 預篩讓非私鑰的跨行命中漏掉,修前會擋的真金鑰現在放行
severity: major
blocking: 是
引句:「_SS_PEM_HINT_RE = re.compile(rb"-----begin", re.I)」
歸因:有證據的修復回歸

修補新增的預篩只放行內容含 `-----begin` 的檔去補掃。它的前提是「工具內建的多行規則是私鑰」,這個前提不成立。gitleaks 8.30.1 的 `generic-api-key` 正規式在鍵名和值之間允許換行與縮排。

壞掉的場景:
- 既有檔 `c.yml` 是 `api_key:` 加一行 `  "short"`。
- 一筆提交只把第二行換成 32 字元的假金鑰。
- 提交模式只看新增行,第二行單獨看不到鍵名,回乾淨。
- 以前補掃會抓到這種命中,現在檔裡沒有 PEM 字樣,補掃被預篩掉了。

兩版查證:
- 目錄模式直接掃那個檔:`gitleaks dir ... ml` 回 1 筆 `generic-api-key`,起訖第 1 到 2 行。
- 修後版(`28822d5bd`):`python3.14 scripts/lumos secret-scan --repo <暫存repo> --diff HEAD~1..HEAD` 印「秘密掃描:乾淨」,離開碼 0。
- 修前版(`9d55dc7bf`,同一個暫存 repo):印「擋下:秘密掃描——…1 筆命中」,`c.yml 第 1 到 2 行 [generic-api-key]`,離開碼 1。

預篩本身有行為證據,但它的依據不夠。計劃〈依據來源〉只引 TruffleHog 的私鑰偵測器,沒有驗過 gitleaks 的全部規則。這個預篩要嘛改成認「報告裡會跨行的規則」,要嘛撤掉,改用別的辦法解決六萬筆提交的速度問題。

### C2 每個 ref 一律記時間,推很多 tag 時後面的 ref 被誤判沒掃
severity: minor
blocking: 否
引句:「return time.monotonic() - t0」
歸因:有證據的修復回歸(對照 `9d55dc7bf`)

我在小 repo 用同一個狀態檔連跑 6 個「沒有要掃的」tag ref:
- 修後版狀態檔的 `used` 累計到 5.66 秒,約每個 ref 1.1 秒。
- 修前版同樣 6 個 ref,`used` 是 0.0。

照這個速度,`git push --tags` 推 55 個以上指向遠端已有提交的 tag,就會用完預設 60 秒。後面的 ref 被擋,訊息是「沒掃:這次推送的秘密掃描時間已經用完」。我把狀態檔設成 `used: 61` 驗過這條訊息。出路是 `LUMOS_SKIP_SECRET_SCAN=1` 或調高 `budget_sec`,所以不算資料損壞。

這是第 1 輪發現 r1 r2 的翻回:第 1 輪改成只記叫了工具的 ref,第 2 輪又改回全記。沒有人解決「沒東西要掃的 ref 也各花一秒多」的根因,兩輪只是在兩個症狀之間來回。

### C3 設定鍵打錯的提醒會對不相關的鍵出聲
severity: minor
blocking: 否
引句:「difflib.SequenceMatcher(None, key.lower(), known).ratio() >= 0.75」
歸因:未判定(新增行為,沒有修前版可比)

我算過 `security_scan`、`secrets_scan`、`gates`、`budget` 都會被認成打錯字,比 `.lumos/config.json` 其他功能的頂層鍵。這只是提醒、不擋,而且只對被推那一版出聲,所以雜訊風險低。我沒有找到本 repo 有這類鍵。

## 三問回答

1. **原問題的修復效果**
   - 遠端名前綴:我加了遠端 `origin/old` 後跑推送前模式,訊息講出互為前綴、不信追蹤分支、改整段掃(修後有效)。
   - 常數長度排除:不加遠端時真 gitleaks 照樣掃 1 筆、排除了 2 筆已有的提交,這條成立。
   - 沒看內容的檔:我只讀了 `_ss_fingerprints` 的 `unread` 路徑,沒有另外造大檔實測。
   - 補掃的相對路徑 `ml`:這個路徑我只確認真工具報的檔名是 `ml/0/c.yml`,對得回 `where` 的鍵。
   - 預篩(C1)讓補掃對非私鑰的跨行命中失效,這是修補自己新造的缺口。
2. **修補處的正常、錯誤與相鄰路徑**
   - `_ss_cfg_parse`、`_ss_cfg_at` 的呼叫端都已改成四元組(grep 確認只有 `_ss_settings` 與測試)。
   - `_lint_spawn` 確實支援 `fail_info` 與 `too_long`。
   - `_notelines_parse_hunks` 收位元組,`_ss_added_lines` 傳的是位元組,型別對得上。
   - `ctx["called"]` 已無其他讀取者。
   - `_ss_remote_shas` 已無呼叫者。
   - 相鄰的 `_ss_spent` 路徑出現 C2。
3. **新發現同一案例的修前與修後**
   - C1:修前擋(rc=1)、修後放(rc=0)。
   - C2:修前 `used`=0.0、修後約每 ref 1.1 秒。
   - C3:沒有修前版可比,標未判定。

## 圖譜鏡頭
- **bound-tests-gate、guard-kill、測試假綠形態、lumos-cli-read、lumos-cli-lifecycle 的合約**:這份修補差異沒動這些合約的行為。
- **未驗範圍**:我沒跑過 `t_bound_tests_g` 等綁定測試,「不影響」是靠讀差異與符號搜尋,不是靠跑測試。
- **殘留段**:派工詞寫算不出來,我沒去翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`。所以「這次新增的殘留」那幾問我沒答,留給編排者。
- **pitfalls 清單**:我沒跑 `lumos pitfalls --diff`,這個鏡頭沒做。

## 未驗範圍
- 沒跑 `scripts/test_lumos.py` 的任何子集,也沒做變異翻紅。
- 沒測大型輸入的效能與記憶體。
- 沒獨立審 `scripts/hooks/pre-push` 與測試補丁的細節。
- 暫存目錄已按指定的字面指令刪掉。

severity: major
(最高為 C1)
