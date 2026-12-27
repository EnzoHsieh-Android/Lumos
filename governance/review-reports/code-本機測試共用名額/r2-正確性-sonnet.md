severity: major

修補本身我沒找到會做錯事的回歸。問題在上一輪的 b 項只修了一半：兩個呼叫端的「還名額」拿掉，相關測試照樣全綠。

## F1　兩個呼叫端的 `slot.close()` 拿掉，測試照樣全綠（上一輪 b 項沒補齊）

severity: major
blocking: 是
依據: repro: 在修後版 b171b302 的臨時 clone，把 `scripts/lumos` 裡僅有的兩處 `slot.close()`（`cmd_guard_kill` 約 37263 行、`_run_bound_tests` 約 103362 行）改成 `pass`，再跑三支相關測試
```
$ git diff --stat   →  scripts/lumos | 4 ++--（2 insertions, 2 deletions）
$ python3.14 scripts/test_lumos.py -k t_slots_parallel_follows_grant        → 3 passed, 0 failed
$ python3.14 scripts/test_lumos.py -k t_slots_wait_never_counts_as_timeout  → 7 passed, 0 failed
$ python3.14 scripts/test_lumos.py -k t_slots_wait_not_in_recorded          → 3 passed, 0 failed
```
引句:「check("S10 還了之後別的程序馬上領得滿", _slot_got(again) == f"got {full}", "")」

- **測試缺口**：這條新斷言只直接呼叫 `_TestSlot(...).close()`，沒有走任何一個呼叫端。
- **其他測試為何抓不到**：S9 那兩支跑的是子程序，程序一結束鎖自然放掉。`t_slots_parallel_follows_grant` 雖在同一個程序裡呼叫 `_run_bound_tests`，但漏掉 1 張後還有 3 張可用，「同時至少 2 支」仍然成立。
- **失敗場景**：日後有人拿掉或搬錯這行。`code-loop check` 跑完合約測試後，同一個程序還要跑分級、表態、新增告警（會跑 linter）等關卡，這段時間會一直佔著最多 4 張長名額，別的會談只能排隊。「上層領過」標記也留著，高風險路徑第二次跑合約測試時就不再領名額，也不照張數限制同時支數。後半段是讀程式推得，沒有實跑。
- **已經守住的部分**：單獨拿掉 `workers = min(...)` 那行，S4 第一條紅。單獨拿掉 `_TestSlot.close` 裡的 `self._grant.close()`，S10「領得滿」紅。
- **嚴重度說明**：如果上一輪說的「還名額那兩行」指的就是這兩處，b 項等於沒修。實際傷害限於該程序結束前，編排者若認為可接受，可以降為 minor。
- **建議**：在同一個程序裡呼叫 `_run_bound_tests` 之後，立刻斷言別的程序領得滿、環境裡沒有 `LUMOS_PUSH_QUEUE_HELD`。`guard kill` 那一處也用同樣方式補。
- **歸因**：未判定。修前版本我沒跑這個變異。

## 三問

**① 原問題的修復有沒有行為證據**

- **a（排隊程式壞掉會當掉）：已修好。** 我另寫腳本，分別載入修前、修後的主程式，餵三種壞掉的 `push_queue.py`，各跑「自己要領」與「上層領過」：

  | 情況 | 修前 47a19b49 | 修後 b171b302 |
  |---|---|---|
  | 語法錯 | `SyntaxError` 當掉（兩種都是） | `n=3` |
  | 少函式 | `AttributeError` 當掉（兩種都是） | `n=3` |
  | 丟例外 | `RuntimeError` 當掉（兩種都是） | `n=3` |

  我實測到的是 `_TestSlot` 這一層。兩個呼叫端都只透過它進排隊。
- **b：部分修好**，見 F1。
- **c（自己寫載入程式）：已修好。** 讀碼確認改用 `_load_hook_file`，必備函式列了 `queue`；缺 `LONG` 會落進同一個 `try`。
- **暫停的排隊者擋住後面：已修好。** 修後 4/4 綠。把 `_live` 改回「鎖著就算活著」，「後面的拿得到」那條轉紅。
- **判別改用 `_is_toolchain_repo`、傳 `load_lumos`：** 讀碼確認已改。
- **測試從啟動就倒數：** 讀碼確認改成看到「在等」才倒數，S9 兩支在高負載下實跑綠（機器一分鐘負載約 28–42）。

**② 修補有沒有弄壞別的行為**（沒發現）

- **整份 `globals()` 包成物件：** 排隊程式只用 `_in_ci`、`_mkdir_trusted_under_home`、`_regular_own_fd`、`_home_cache_append_line`，都在裡面。函式仍讀真正的全域變數。S4、S10 實跑走得通。
- **例外後設「上層領過」：** `close()` 會拿掉它。雲端路徑提早返回、不設；上層已領過時提早返回、`close()` 不動它。
- **等待秒數：** 現在含載入排隊程式的時間，差距很小。「秒數不含排隊」那支實跑綠。
- **60 秒沒更新票：**
  - 活人被跳過只影響先後，不會多給名額。他的票不會被刪，醒來後下一次 `ahead()` 就更新時間，照樣排得到；暫停再繼續的情境實跑綠。
  - 電腦睡眠剛醒時，所有票會暫時都顯得過期，先後可能亂一下。這是讀碼推得，沒實跑。
- **Ctrl-C：** `except Exception` 不會吞掉 `KeyboardInterrupt`，排隊中按下時由 `_wait_slots` 的 `finally` 收票和鎖。這段是讀碼推得，沒實跑。
- **角色鏡頭：**
  - be-api-compat：舊呼叫端跑 `bound-tests --json`，欄位沒變，`_run_bound_tests` 與 `queue` 的簽名也沒變。
  - be-authz：這次沒有新增或改動端點，不適用。

**③ 新發現的案例在修前、修後各是什麼結果**

F1 是修後版實跑全綠；修前版沒跑，未判定。

## 固定席筆記（這次修補會不會破壞合約）

- **bound-tests-gate：** 不會。紅綠判定沒動，排隊程式壞掉時照常跑完測試。
- **guard-kill：** 不會。結束碼與 `--json` 輸出沒動，排隊的訊息走 stderr。
- **測試假綠形態：** 合約本身沒受影響。F1 是同一類「拿掉修法測試照綠」的缺口。
- **lumos-cli-read、lumos-cli-lifecycle：** 不會。修補沒碰搜尋與重新注入。
- **測試執行器、推送排隊、pitfalls-code-loop：** 沒看到行為衝突。這幾篇筆記的全文我沒讀。

## 其他

- **證據包 `py-eventloop`：** 同意表態為不適用，這幾支是同步的命令列程式。
- **測試耗時：** `t_slots_broken_queue_never_blocks` 實跑 98 秒，上限 180 秒。當時機器很忙，我又關了位元組快取，所以不列為發現。
- **清理：** 我的臨時目錄已用指定的整行指令刪除，沒有改動 repo。

總結：上一輪 a、c 和小問題已修好，b 只守住一半；兩個呼叫端的還名額仍沒有測試守著（F1，major）。
