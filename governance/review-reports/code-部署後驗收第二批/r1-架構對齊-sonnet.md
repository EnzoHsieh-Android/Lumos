severity: minor

我只讀了 `r1-code.patch`,並對照 `scripts/lumos`(頭 8a7e496f)的既有寫法,沒有改任何檔。

## 問 1:分層與依賴方向 — 對齊
- 新碼全放在 `scripts/lumos` 第一批 `_dv_*` 區段(`scripts/lumos:47685-48950`),沒有新模組,也沒有跨層。
- 呼叫方向跟第一批一樣:`cmd_deploy_verify` 內的 `step_observe` 呼叫 `_dv_observe_ai` / `_dv_observe_prom`,它們再呼叫 `run.az`、`run.forward`、`_dv_http_get`。
- 對照:`step_queues` 呼叫 `_dv_queue_numbers`(`scripts/lumos:48188`),再呼叫 `run.kubectl` 和 `_dv_mgmt_get`。形狀相同,都是 `step_*` 呼叫 `_dv_*` 判讀函式,再呼叫 `_DvRun` 方法。
- 「有佇列或觀測項才分兩段」改成 `two_phase`,分支跟 `step_queues` 並列,沒有另開流程。
- 鉤子 `scripts/hooks/claude/deploy-verify-hook.py` 只改說明文字,不涉及分層。

## 問 2:命名與錯誤處理 — 有一條 minor 不一致
- 命名對齊:`_dv_` 前綴、`_DV_` 常數、`_DvRun`、`_DvAbort` 都沿用。判讀函式回 `(結果碼 0/1/2/3, 說明)`,跟 `_dv_queue_numbers` 的 `(結果碼, 數字或說明)` 同一套。
- 給人看的文字消毒:新增說明都走 `cmd_deploy_verify` 輸出前那一次 `_kill_esc(text[:600], hidden=True, wide=True)`(`scripts/lumos:48755`),跟第一批一樣集中在輸出口,沒有新增旁路。
- `kubectl` 失敗取 `err.splitlines()[0][:200]`,`az` 失敗原因 `_dv_az_why` 也取 `[:200]`,寫法一致。
- 例外處理:`step_observe` 對 `_DvAbort` 只算該項驗不了,跟 `kubectl` 的 `_DvAbort` 外層中止不同。這是新增的一層,diff 內有明寫理由。
- 不一致見 finding 1。

## 問 3:第二種做法 — 沒有 major
- **開程序**:`_DvRun.spawn` 是把 `kubectl` 內的 Popen 與 `_dv_reap` 原樣抽出,供 `kubectl` 和 `az` 共用。收程序群組仍走 `_dv_reap`,再走 `_kill_proc_group`(`scripts/lumos:30064`),沒有第二套收法。
  - `forward()` 仍用自己的 Popen,那是長駐程序,屬舊有行為,不算新增。
- **HTTP**:`_dv_http_get` 是第一批 `_dv_mgmt_get` 內那套(`_NoRedirect`、`ProxyHandler({})`、`read1` 加整段時限)抽成共用函式。`_dv_mgmt_get` 改成呼叫它,所以是同一套做法被泛化,不是新增一套。
- **設計規格的理由查證屬實**:
  - 既有 `_http_get_text` / `_http_get_json`(`scripts/lumos:51383-51440`)用 `urlopen(timeout=10)`,沒有 `ProxyHandler`,不擋轉址。
  - 兩者都用 `resp.read()`,沒有本文上限。
  - 它們都吞掉所有例外、只回 `None`,沒有狀態碼和失敗原因,而驗收需要。
  - `_fetch_text`(`scripts/lumos:35102`)用 curl 且只有 `-fsSL`,不能指定走不走代理,也不能擋轉址。
  - 結論:沒有可直接重用的既有函式。
- **執行緒**:用背景執行緒加 `join` 做整段時限,在 `scripts/lumos` 是第一次用在取網頁上,但別處已有 `daemon=True` 執行緒(`scripts/lumos:85052`、`scripts/lumos:93627`)。⚠ 這是否算新做法,請編排者斟酌。
  - 我傾向不算,因為它是為了補第一批迴圈式時限管不到「標頭送得很慢」這個缺口,而且集中在同一個函式。

## Findings

### 1. `_dv_clock` 是只有這個區段才有的時間取得包裝
severity: minor
blocking: 否
引句:「+def _dv_clock():」
file: `scripts/lumos:48220`
- 專案其他地方直接用 `time.time()`(例如 `scripts/lumos:30047`、`scripts/lumos:25400`),沒有「取現在時刻」的包裝函式。
- 第一批 `cmd_deploy_verify` 也是直接 `now = time.time()`,diff 把它改成 `_dv_clock()`。
- 結構沒錯,只是跟鄰居寫法不同。如果它是測試用的替換點,建議在註解寫明;不是的話,改回 `time.time()` 即可。

不對齊共 1 條,其中 major 0 條
總結最高等級:minor
