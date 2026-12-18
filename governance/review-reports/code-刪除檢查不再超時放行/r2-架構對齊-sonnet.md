severity: clean

**問 1:分層與依賴方向——對齊**
- 新碼全放在原本的 `_delguard_confidence`(`scripts/lumos:79316`)內部,只加了內層小函式 `_any_alive`。
- 它還是被 `cmd_delguard_check` 呼叫(`scripts/lumos:79492`)。簽名沒變:`timeout=rem` 是剩餘秒數。
- 呼叫端的 `except` 降級還是原來那一條,沒有跨層直呼。
- 同層鄰居 `_delguard_vault_scan`(`scripts/lumos:79352`)用 `deadline_check` 回呼,這支用 `timeout` 數字。兩者在同一個函式家族裡早就並存,這份 diff 沒新增。

**問 2:命名與錯誤處理——對齊**
- 時限算法是「進函式記 `t0 = time.monotonic()`,每問前算 `left = timeout - (time.monotonic() - t0)`,`left <= 0` 就丟 `subprocess.TimeoutExpired`」。
- `cmd_delguard_check` 用同一套:`timeout=max(0.1, deadline - (time.monotonic() - t0))`(`scripts/lumos:79475`、`scripts/lumos:79491`)。
- 同檔其他「共用截止時間」的寫法(`scripts/lumos:149`、`scripts/lumos:175`、`scripts/lumos:1359`)是先算一個絕對 `deadline` 再 `left = deadline - time.monotonic()`。算式是等價的,函式內自己記 `t0` 也是既有寫法。
- 錯誤回傳:`rc>1` 丟 `RuntimeError`、逾時丟 `TimeoutExpired`,都落進呼叫端既有的 `except`。這跟 `git diff rc` 失敗那段的做法一致(`scripts/lumos:79480`)。
- 命名 `_any_alive`、`t0`、`left` 都是專案常見用語。

**問 3:第二種做法——無**
- lumos 本身沒有自創工具函式。時限、`subprocess.run` 呼叫都沿用鄰居的寫法。
- 新增的測試第 ⑪ 條:
  - 換掉模組函式的方式是 `real_run, real_mono = m.subprocess.run, m.time.monotonic`,換上替身,在 `try/finally` 裡還原。既有的 `scripts/test_lumos.py:160343`(換 `m.subprocess.run` 記錄呼叫)、`scripts/test_lumos.py:77638`(`spy` 換掉再還原)、`scripts/test_lumos.py:22814`(`_t.monotonic = fake_mono` 配 finally 還原)、`scripts/test_lumos.py:113276`(`_time.monotonic = lambda: next(ticks, 61)` 假時鐘)都是這個寫法。
  - 專案沒有共用的替身輔助函式,每支測試都自己手寫,所以這裡自寫替身不算第二種做法。
  - 斷言用 `check("⑪…", 條件, 訊息)`,編號延續 ①–⑩,訊息帶實際值(`scripts/test_lumos.py:70320`)。
  - 「翻紅釘」說明也按原來格式加進 docstring(`scripts/test_lumos.py:70232` 附近)。
- 筆記:改動只在 Issue 正文的「修了什麼」那段,補了一句共用時限與假時鐘。沒有動摘要行,所以沒有摘要行寫法的問題。

不對齊共 0 條,其中 major 0 條
