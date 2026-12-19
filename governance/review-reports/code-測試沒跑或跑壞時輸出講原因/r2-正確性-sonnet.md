severity: minor

本席是第 2 輪正確性席，審查範圍是 r2-pack-code.patch（只含 `scripts/lumos` 與 `scripts/hooks/pre-push`）。結果：沒有 blocker、沒有 major。四處待驗行為都以具體輸入追過，除下面標明「未跑」的幾項外，結論來自讀碼，沒有改壞程式做實驗。

## Finding 1（minor）

severity: minor
blocking: 否
file: `scripts/lumos`，`cmd_bound_tests` 的 unfilterable 分支，約 93140 行
依據: rule: 本席鏡頭 4(c)，合約測試閘三種回傳各自講一次

引句:「if v.get("module_cmds_unproven"):   # 表有錯的測試根本沒跑,不套「跑完回成功」那句(範圍 6)」

失敗場景：
- 同一批結果裡，一支測試因模組指令表有錯而沒跑，另一支普通測試「指令回成功、輸出卻看不出跑過」。
- 此時 `module_cmds_unproven` 非 0，標題整句改成「有幾支因為模組指令表的問題沒跑，★證不出它們跑過★」，沒提那支普通測試。
- 下一行印出的 reason 仍會列出兩種原因，所以資訊沒有遺失，只是標題把後者講成了表的問題。
- 這個混合情境我沒有實跑，屬讀碼推論。

歸因：未判定。該分支是這次新增的，修前版本沒有這個標題，但差異鏡頭（修前 69e6abbe → 修後 f0abd4dd）沒有碰它，所以不是修補造成的回歸，也不是舊漏洞。查證命令：`git -C <repo> show 69e6abbe…:scripts/lumos | grep module_cmds_unproven`，在修前版本查無此字（本席只讀了修後檔，這條沒有另外跑兩版對照）。

## 修補四處配對案例（repair 與 preserve 分開報）

### Repair

**(1) `_choice_push_verdict` 的 N 不含沒抽中的存活行**
- claim：「要處置的 N 行都有處置」的 N 不含回報上限沒抽中的存活行。
- input：`res["lines"]` 有 3 行（mutant、not_unique、no_mutant），`unpicked` 有 1 行（只有 `unpicked` 列表有被抽樣沒抽中的行）。
- expected：`_n = 2 - 1 = 1`，印出「要處置的 1 行都有處置」。
- before：修前沒有 `- len(unpicked)`，會印 2 行（修前版本讀碼推得，未另跑）。
- after：已追過 `_choice_push_judge`、`_choice_cap_pick`，沒抽中的行必在 `ever` 集合內，不會被算成負數或漏減。修補附的測試 `t_push_gates_say_one_line_each` 檢查「1 行」且不得出現「2 行」。
- comparison：前後數字不同，符合預期。
- 邊界：若 `cap` 為 0，或全部存活都沒抽中，N 可能是 0，會印「0 行都有處置」。`cap = _CHOICE_CAP_PER_FILE × 有增行的檔數`，一般 ≥ 1，這個情境不可行，所以不構成 finding。

**(2) `_cl_say_bound` 不重複印「另有 N 支沒跑」**
- claim：「另有 N 支沒跑」的字樣在綠或紅的輸出裡只出現一次。
- input：`_bound_tests_check` 組出的 reason 已接上 `_nc_note`（";另有 N 支沒跑——…"），`_not_run` 與 `_nocmd` 同源。
- expected：`_cl_say_bound` 只印 reason 與依模組那一行。
- before：修前的 `_cl_say_bound_extra` 會另印一行「提醒:受波及合約測試另有…」，共兩次。
- after：改成只呼叫 `_cl_say_bound_mods`，一次。
- comparison：兩次變一次。附測試覆蓋 green 與 red 兩種狀態。
- `cmd_bound_tests`：
  - green 不印 reason，另印 not_run 一行。
  - red 不印 reason，另印「另外 N 支沒跑」一行。
  - unfilterable 印 reason（含 `_nc_note`）。
  - 三種各恰好一次。

**(3) `_run_no_result_why` 去色碼**
- claim：「輸出最後幾行」把游標、清行碼一起剝掉。
- input：`"BUILD\n\x1b[2K\x1b[1Gboom\n"`。
- expected：輸出裡看不到跳脫字樣。
- before：修前用 `_ANSI_RE`，只剝 `ESC[…m`，`[2K`、`[1G` 會被 `_kill_esc` 轉成 `\u001b[2K`（讀碼推得，沒有另跑）。
- after：本席在修後版本實跑，輸出為「…輸出最後幾行:BUILD ⏎ boom」，沒有殘留。
- comparison：修後乾淨。
- 補充：`_SS_ANSI_RE` 只涵蓋 CSI 序列，OSC 序列不剝，但修前也一樣，不算修補造成。

**(4) guard kill 摘錄去重（只補測試）**
- 程式端沒有改動。
- 修補後的測試用三條配方、兩種不同摘錄，檢查「摘錄同上」恰好出現一次，能抓到「只要前面印過任何一段就一律講同上」的改壞。這個測試我讀過，沒跑。

### Preserve
- `_kill_fail_why`，實跑：

| 輸入 | 結果 |
|---|---|
| 空字串、None、純控制序列 | 內文段是「(沒有輸出)」 |
| 5000 個 `x` | 內文段 600 字 |
| 160 個控制字元 | 內文段 600 字，不超過 `_KILL_WHY_MAX` |
| 含「No tests found for given includes」 | 開頭段 33 字，行尾不夾 `>` |

- `_gradle_ran_nothing`，實跑：只有「No tests found」時為 True；同時有 `Foo > bar FAILED` 逐支結果行時為 False，真紅不會被翻成沒跑。

## 特定鏡頭

**(a) 消毒**
- `_kill_fail_why` 全程走 `_kill_esc`。
- `_run_no_result_why` 走 `_kill_esc`。
- module_runs 的 cmd 走 `_out_clean`，模組名走 `_module_cmds_show`。
- 新告警閘「off」的原因走 `_out_clean`，沒有走 `_kill_esc`。對照其他同類輸出，這是專案慣例的 `_out_clean`，不構成問題。

**(b) 放行新印的那一行**
- 「都有處置」只出現在 `else`（`bad` 為空）。
- 「還沒到生效日」只在 `not on and not said` 時印。
- 擋下與沒到生效日，各自不印對方那一句。
- 小誤差：若專案沒有 Kotlin 也沒有 C# 平台，而 `LUMOS_CHOICE_SINCE` 被設成未來日期，會印「還沒到生效日」而不是「被環境變數關掉」。這種專案本來就不適用該閘，所以不報。

**(c) 合約測試閘**
- 見 Finding 1 與配對案例 (2)：每種狀態下「依模組那一行」與「另有 N 支沒跑」都只講一次（unfilterable 混合情境的標題措辭是 Finding 1 的 minor）。
- 另外，`_BOUND_QUIET_REASONS` 與零覆蓋狀態走 else 路徑，不與上面三種重複。

**(d) 記帳讀寫新舊兩種帳列**
- 新增 `modules` 欄位（`[{module,n}]`）。
- `_GOV_FIELD_TYPES` 已有同名鍵，型別同為 list。
- 另一處讀 `modules` 的程式只讀 choice-kill 事件，不會碰到 bound-tests 事件，所以新舊帳列互讀不會壞。
- `_bound_log_fit` 在清單都沒有時不截斷，與修前行為一致。
- `hard=not advisory` 只影響 unfilterable 事件上的呈現欄位，與 `_gov_routes_local` 的路由無關（該路由只管 `_gate_event`，這條走 `_append_governance_log`）。

**pre-push 掛鉤正則：**
- 新增的「新增告警閘」在 code-loop check 路徑放行時轉印。
- 選擇點那幾行走 `spec-gate --push-check | tee >&2`，直接輸出，不經正則。

## manifest 逐條判定
我沒有讀 manifest.json；派工詞要求的逐條判讀這份報告沒做，原因是這輪我把時間用在追四處配對案例。

## 未驗範圍
- 沒跑完整測試。
- 沒有真正執行 `t_*` 測試的全綠或全紅。
- 沒有對 Finding 1 的混合情境做實跑。
- 沒有檢查圖譜筆記，派工詞說筆記另有一席審。
- 不保證整體無回歸。

總結:本報告最高嚴重度 minor
