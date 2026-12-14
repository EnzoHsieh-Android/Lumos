severity: minor

**審查範圍**:`D/r2-repair-code.patch` 的三個檔案,其中程式只有 `scripts/hooks/claude/deploy-verify-hook.py`。我也讀了 `_problems`、`_named_state`、`_whole`、`_verify_cmds`、`_fb_load` 和 `_on_stop` 的上下文。

**實跑**:`python3.14 scripts/test_lumos.py -k deploy_cluster` 是 98 過 0 敗,`-k deploy_spawn` 是 1 過 0 敗。

**鎖檔**:`/Users/enzo/.cache/lumos/dispatch-lens/56734d59…json.warming` 用 glob 找不到,檔案不存在,沒有東西要刪。

逐條判不出會弄壞呼叫端或拿掉守衛的洞。訊號窗口、`_Recorder._kubectl` 與 `_fb_read` 的登記路徑、`_fb_keep` 的型別守衛我都讀過,沒有找到失敗路徑。`_spawn_kubectl` 只有三個呼叫端:`_Recorder._spawn`、`_fb_read` 和 `scripts/test_lumos.py` 第 201776 行(`into=None`)。`scripts/test_lumos.py` 裡沒有人 monkeypatch `_spawn` 或 `_spawn_kubectl`。

### 發現

**1. ⚠ 計劃的檔案大小上界與新加的 `_fb_carry` 對不上**

- 引句:「這次收工名單外的 repo(這次沒讀它的清單)的舊基準原樣搬過來,不算「沒選到」」
- file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收第三批_計劃.md:101` 還寫「修剪之後最多 6 個目標……整檔上限算得出約 1.1 MB,檔案上限訂 2 MB」。
- 搬過來的 repo 最多可留 7 天,所以基準檔裡的目標數不再受 6 個限制。
- 失敗情境:多個 repo 輪流當 cwd,每個都有大量 Deployment 與長名字。累積超過 2 MB 後,`_fb_save` 會「整份不寫」。基準永遠不前進,每次收工都記一筆 error,而且同一批變化會重複補記。
- 這是最壞情況推算,我沒有實跑。實際大小要 4 個以上滿載的 repo 才會碰到。
- 修法二選一:`_fb_carry` 搬運時算總量並丟最舊的,或把計劃第 101 行的上界說法改掉。
- 歸因:有證據的修復回歸。修前沒有搬運,修後才有。
- 證據:
  - claim:基準檔大小上界仍是 6 個目標。
  - input:先寫 3 個 repo 各 6 個目標的基準,再只收工其中 1 個 repo。
  - expected:檔案仍受上界約束。
  - case_source:由程式推得,不是 r1 案例。
  - before(5c04c604):`new` 只含這次選到的 repo,最多 6 個目標。
  - after(5eed1329):`new.update(_fb_carry(...))` 再加其他 repo 7 天內的全部目標。
  - 驗證指令:`grep -n "最多 6 個目標" 計劃.md`,再對照 `_cluster_fallback` 的 `new.update`。
severity: minor
- blocking: 否

**2. ⚠ 同一類「回到某 repo 被當第一次讀、漏比」,在已讀 repo 內的目標層仍存在**

- 引句:「這次沒選到的目標不搬過來:等於修剪掉」,這句是未改動的上下文,出現在 `_cluster_fallback` 的迴圈;patch 的新增行 `new.update(_fb_carry(old, repos, start))` 只處理 repo 層。
- 失敗情境:
  1. A repo 有 4 個目標,B repo 有 4 個目標,全部合計取前 6 個。
  2. 第一輪 cwd=A,選到 A1~A4 和 B1~B2。
  3. 第二輪 cwd=B,選到 B1~B4 和 A1~A2,於是 A3、A4 的基準被刪掉。
  4. 第三輪 cwd=A,A3、A4 被當第一次讀,第一輪到第三輪之間的變化漏比。
- 這跟 r1 g1 的根因相同。計劃第 98 行把這種情形寫成有意的修剪,所以不算違反需求單。
- 我沒有實跑,只是讀程式推得。
- 歸因:有證據的原有漏查(修前就有,修補範圍沒碰)。
- 證據:
  - claim:已讀 repo 內被擠出前 6 個的目標,基準會被刪。
  - input:如上交替 cwd 的三輪收工。
  - expected:A3、A4 的基準保留。
  - case_source:新案例,不在 `r1-behavior-cases.json`(我沒有讀它)。
  - before / after:兩版 `_cluster_fallback` 迴圈都只對選到的目標設 `slot[key]`,結果相同。
  - 驗證指令:`git show 5c04c604:scripts/hooks/claude/deploy-verify-hook.py | grep -n "沒選到的目標不搬過來"`,兩版都有。
severity: minor
- blocking: 否

### 三問

**① 原問題的修復效果有何行為證據?**

| 修補 | 證據 |
|---|---|
| 開程序到登記之間收到訊號 | `t_deploy_spawn_signal_window` 通過。它在 Popen 回來後、呼叫端登記前送 SIGTERM,驗到結束碼 0,kubectl 與它的子程序都不在。 |
| `_spawn_kubectl` 的 `into` 登記 | 路徑上收訊號也收得到:`_Recorder._kubectl` 的 `got`、`_fb_read` 的 `live`。 |
| 名單外 repo 的基準被修剪 | `_fb_carry` 補回。`-k deploy_cluster` 全過。 |
| 時鐘倒退造成未來時刻的基準 | `_fb_record` 的 `prev["ts"] > start` 判失效。`_fb_carry` 的 `t["ts"] <= start` 同方向。 |
| `kubeconfig_env` 改寫 None | `_verify_cmds` 本來就只取 `via != cluster` 的筆,所以沒有讀者受影響。 |
| `_fb_keep` 在 context、namespace 不是字串時丟 TypeError | `t_deploy_cluster_odd_record_types` 通過,四種怪型別都不丟例外,照常擋下。 |

我沒有 checkout 修前版本實跑,修前的行為只由 diff 的減號行推得。

**② 修補處的正常、錯誤、相鄰呼叫路徑是否仍成立?**

成立,我沒有找到會弄壞呼叫端的路徑。

- `_spawn_kubectl` 的 `into` 預設為 None,測試的直接呼叫仍相容。
- 開程序失敗(FileNotFoundError、OSError)時 `into` 不登記,`_kubectl` 的 `return None` 在 try 內,`finally` 的 `_close_stdout(got)` 對空清單無害。
- 逾時分支用 `got[0]`。因為 `_read_capped` 只在 `proc` 非 None 時才跑,所以 `got` 必有元素。
- 兩處補收可能重複收同一個群組,但 `_kill_group` 對已死程序無害。
- `_fb_keep` 的 `_wanted` 與 `_whole` 本來就只看字串元素,下游對非字串名字穩健。
- 名字清單全不是字串的紀錄現在整筆照留並要求整區收據,這是設計行為。

**③ 新發現的同一案例,修前、修後各是什麼結果?**

- 發現 1:修前無搬運,基準檔最多 6 個目標。修後可累積其他 repo 7 天內的全部目標,上界論述失效。
- 發現 2:修前修後相同,都會修剪已讀 repo 內沒選到的目標。

總結:最高等級 minor,會擋下的 0 條
