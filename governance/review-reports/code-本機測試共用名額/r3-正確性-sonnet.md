severity: minor

上一輪的重大問題已經修好:兩個呼叫端的 `slot.close()`,拿掉任何一個,新測試都會紅。這次修補沒有改到三支程式。我只找到一個新斷言抓不到錯的小問題。

## F1 「單一程序跑整套:摘要也有記號」這條讀到的是上一次執行留下的舊摘要檔

severity: minor
blocking: 否
依據: repro: 在 4358d75b 的臨時 clone 執行 `sed -i '' '1394s/if _args.json_summary:/if _args.json_summary and _args.shard:/' scripts/test_lumos.py`(讓單一程序不寫摘要),再跑 `HOME=<臨時目錄> LUMOS_PUSH_QUEUE_HELD=1 python3.14 scripts/test_lumos.py -k t_runner_full_suite_queues`
```
  ✓ S9 切片跑整套:總結果與合併摘要都留下「沒排到就跑」
  ✓ S9 單一程序跑整套:在換假家目錄之前就排(看得到真家目錄那把鎖)
  ✓ S9 單一程序跑整套:結果與摘要都留下「沒排到就跑」
13 passed, 0 failed
```
引句:「check("S9 單一程序跑整套:結果與摘要都留下「沒排到就跑」", marked(r), r.stdout[-300:])」

- **失敗場景**:`run()` 兩次都寫同一個 `box / "sum.json"`,中間只刪 `held-*`。`--serial` 那次就算完全沒寫摘要,`marked()` 仍讀到切片那次留下的檔,裡面本來就有「等到上限」。
- **為什麼只算 minor**:同一個改壞跑 `-k t_slots_runner_waits_then_runs_all` 會紅(`EXCEPTION: ... sum.json`,3 passed, 1 failed),這個行為另有測試守著。
- **修法(已驗)**:在 `run()` 裡加一行 `(box / "sum.json").unlink(missing_ok=True)`。加上後同一個改壞會紅(12 passed, 1 failed)。
- **歸因**:有證據的原有漏查。
  - 修前 5956a1c5 套同一條 `sed`、跑同一支:11 passed, 0 failed,當時沒有摘要斷言。
  - 修後 4358d75b:13 passed, 0 failed,新斷言沒有補上這個洞。

## 三問

**① 原問題有沒有修好:有。** 以下都在 4358d75b 的 `scripts/lumos` 上改壞,跑 `-k t_slots_callers_give_back`。

| 改法 | 結果 |
|---|---|
| 原樣 | 4 passed |
| 拿掉 `cmd_guard_kill` 的 `slot.close()`(第 37263 行) | 2 紅(殺傷力驗證兩條) |
| 拿掉 `_run_bound_tests` 的(第 103362 行) | 4 紅(洩漏的鎖也波及後面兩條) |
| 兩處改成「只在沒丟例外時才還」 | 3 紅,兩邊的例外路徑都抓得到 |

修前 5956a1c5 兩處都拿掉,我挑跑的三支舊測試全綠:`t_slots_wait_not_in_recorded_secs` 3 過、`t_slots_parallel_follows_grant` 3 過、`t_slots_other_projects` 7 過。沒有跑修前的全部名額測試。

**② 新測試可不可信:除 F1 外沒找到問題。**
- **忙碌假紅**:機器負載約 50–116 時,`callers_give_back`、`line_tickets`、`grant_rules`、`broken_queue`、`other_projects`、`runner_full_suite_queues` 原樣都全綠。票齡判斷多半換成假的,等待上限設 0。
- **描述子計數**:`/dev/fd` 前後相減。理論上,別的測試遺留的檔案在中途被垃圾回收會讓數字對不上,我沒有觀察到,不列發現。Linux 上 `/dev/fd` 指向 `/proc/self/fd`,照理成立,但我沒在 Linux 實跑。
- **家目錄與 git 設定**:新增的同程序段落用 `patch.dict(clear=True)` 換假 HOME。讀程式沒看到改全域 git 設定的地方。
- **還原**:換掉的函式與屬性都用 context manager 還原。`other.dir` 是手動還原的區域物件,不影響別人。
- **單跑與切片**:只驗了單跑,切片沒跑。
- **`broken_queue` 改成同程序跑**:原有斷言(張數、環境標記、有沒有印「排隊」)都保留,還多了兩種情境。少掉的只是「全新程序載入主程式,旁邊放壞掉的排隊程式」這個端到端角度,例如有人把排隊程式改成在模組載入時就匯入,這支測不到。我沒看到現行程式有這種寫法,不列發現。
- **原斷言**:`test_088` 原本的斷言沒有拿掉或放寬,只在 `run()` 多帶 `--json-summary`。

**③ 新發現在修前修後**:只有 F1,結果見上面的歸因。

## 證據包、角色鏡頭、固定席
- **Efd5da2dd1c6e(py-eventloop)**:這幾支是同步的命令列程式,修補只加測試,不適用。
- **be-api-compat、be-authz**:修補沒有改任何介面、欄位、預設值或端點,沒有對上的輸入。
- **固定席合約**
  - `bound-tests-gate`、`guard-kill`:不會破壞,產品程式沒改,而且歸還名額現在有測試守著。
  - `測試假綠形態`:不會破壞它綁的測試。F1 是同類的假綠形狀(斷言讀到舊現場),建議順手修掉。
  - `lumos-cli-read`、`lumos-cli-lifecycle`:不會破壞,這次修補沒有碰搜尋與重注入。
  - 其餘只列名的節點:沒有逐篇讀。

repo 沒有改動;我的臨時目錄 `/tmp/lumos-seat-work/code-本機測試共用名額/正確性-sonnet` 已刪。

總結:上一輪重大問題確實修好,這次只有一個 minor(F1,補一行刪舊摘要檔即可),不擋。
