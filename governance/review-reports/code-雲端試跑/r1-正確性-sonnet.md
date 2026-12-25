severity: major

## F1 — 估時只算目標那一支，但 `-k` 是子字串比對，跑不完的請求照樣送出（be-api-compat 不涉及）
severity: major
blocking: 是
引句:「need = max(sum(secs.get(s["unit"], 0.0) + START_SECS for s in steps) for steps in plan(req))」
依據: rule:Projects/雲端試跑_計劃#S3

- **哪個輸入**：`send --test t_guard --repeat 20 --machines 1`。`t_guard` 是真的存在的測試函式（`scripts/lumos_tests/test_006_guard_plan.py`），所以名字檢查會過。
- **走到哪**：`_run_step` 跑的是 `-k t_guard`，實際撈到 85 支。`too_long` 只算 `t_guard` 自己的 11 秒。
- **出什麼錯**：估 7 分鐘就送出，照耗時表實際要約 400 分鐘。雲端跑滿 41 分鐘才停手，回「判不出」。S3 要求「算起來跑不完時不送」。
- **範圍**：同型的還有 `t_lint`（130 支）、`t_canary`（53 支）、`t_codeloop_check`（24 支）。用現有耗時表掃到 15 個名字會這樣翻盤。
- **最小修法**：`too_long` 對每個單位，把耗時表（或 `known_tests`）裡名字含該子字串的全部加總。補一支「名字是別支前綴」的測試。

重現（repo 根目錄；輸入為 `units=["t_guard"]`、`repeat=20`、`machines=1`，直接叫 `too_long` 與耗時表加總）:
```
too_long -> [] (沒丟 Stop)
-k t_guard 實際撈到 85 支;20 次照表要 400 分;上限 38
```

## F2 — 改壞後「一條斷言都沒跑到」的紅被當成斷言失敗，報「抓得到」
severity: major
blocking: 是
引句:「return "逾時" if f"✗ TIMEOUT {unit}:" in text else "例外" if f"✗ {unit} EXCEPTION:" in text else "斷言"」
依據: rule:Projects/雲端試跑_計劃#S7

- **哪個輸入**：被測測試是 `for x in 解析(): check(...)` 這種形狀，改壞讓 `解析()` 回空清單。
- **走到哪**：真執行器印 `✗ t_x: 跑完了但一條斷言都沒有(…)` 並記成 `[0, 1]`。`_how` 只認逾時和例外，其餘一律當「斷言」。
- **出什麼錯**：判成「抓得到（原樣都過、改壞都紅）」。實際上沒有任何斷言失敗，S7 要求「改壞全部因斷言失敗而紅」才能這樣說。
- **最小修法**：`_how` 多認這一行（或用 `per[unit][0]==0` 且沒有失敗斷言行來認），歸到 `NOT_ASSERTION`。測試的小執行器目前不模擬這條路，要一起補。

重現：把上面那行寫進 log，叫 `_how(log,"t_x")`，再把結果餵進 `judge`（break 模式，原樣過、改壞 `[0,1]`）:
```
how= 斷言
('過', [])
```
這裡的「過」在 break 模式就是「抓得到」。

## F3 — 新增行內容以 `++ ` 開頭時，本機路徑與 email 檢查整行略過
severity: major
blocking: 是
引句:「if ln.startswith("+++ "):」
依據: rule:Projects/雲端試跑_計劃#S9

- **哪個輸入**：新增的一行原文是 `++ /Users/<本人>/secret/path`，例如存進 repo 的 diff 或 patch 檔。在差異裡它變成 `+++ /Users/…`。
- **走到哪**：`scan` 把它當成檔頭，只更新 `now`，不檢查內容。
- **出什麼錯**：帶家目錄路徑或 email 的行被公開，而且收不回來。秘密掃描本身不受影響。觸發面窄，但後果不可逆。
- **最小修法**：照 `published_text` 的做法記「是否已進到 `@@` 之後」。進到段落內後，`+` 開頭的一律當新增行；遇 `diff --git ` 才重置。

重現：我用假的 `secret-scan` 回傳「掃完、零命中」，patch 是 `@@ -0,0 +1 @@` 後接 `+++ <家目錄>/secret/path`，叫 `scan()`:
```
放行了
```

## F4 — 同名字串撈到的別支紅，結果裡完全沒註明
severity: minor
blocking: 否
引句:「一次執行 → (過|紅|判不出, 原因)。單支測試只看目標那一支;分片看整份。」
依據: rule:Projects/雲端試跑_計劃#S1

- **哪個輸入**：`--test t_x`，`t_x` 過、`t_x_more` 紅。
- **出什麼錯**：`judge_row` 回 `('過', '')`，畫面與結果檔都不提別支紅了。使用者只看到整趟「過」。計劃〈判定〉寫的是「同名字串撈到的別支紅只註明」。
- **最小修法**：單支模式回傳 PASS 時，把其他紅的名字放進原因或另一個欄位，`report` 印出來。

重現：`judge_row({"runs":[{"rc":1,"per_test":{"t_x":[1,0],"t_x_more":[0,1]},"skipped":[]}]},"t_x")`
```
('過', '')
```

## 附帶逐條回答

**角色鏡頭**
- **be-api-compat**：`cmd_secret_scan` 只多了預設 `False` 的參數。證據包那個呼叫端（只傳 `as_json=True`）行為不變。請求格式是新的（`v=1`），沒有舊版讀者。
- **be-authz**：觸發要有 repo 寫入權限，流程只有讀取權限，沒看到問題。

**證據包**
- **E2311b831ff0b、Ec276da665982（資源）**：兩處都用 `with open` 關檔，是誤報。
- **E6a36cfcb7a7a、Ee3cb74f7dd90（效能）**：是有上限的 20 秒輪詢，是誤報。
- **py-eventloop**：沒有事件迴圈，不適用。
- **py-external**：`gh` 呼叫有逾時，`git` 是本機呼叫，沒看到問題。
- **py-hotpath、py-memory**：`_tail`、`_how` 整份讀 log，只在一次性的雲端機器上，無實害。
- **py-parallel**：分片子程序各自成一個程序群組，跑完收掉，沒看到問題。

**其他**
- 派工詞沒附固定席節點（鏡頭計算超時），沒有可逐條回答的筆記。
- `--even-if-off` 在推送前模式回用法錯，手動與 `--json` 兩條路都有傳到 `_ss_main`，沒發現洞。
- 重現用的是直接呼叫函式，沒有跑測試總檔，也沒有真的送到 GitHub。
- 我自己的臨時目錄 `/tmp/lumos-seat-work/code-雲端試跑/正確性-sonnet` 已刪。

共 4 條,blocking 3 條
