severity: major

### F1 既有測試 `test_recycled_pid_is_detected_by_start_time` 在 Linux 上變紅,這次沒改到它
severity: major
blocking: yes
位置:`scripts/test_autonomous_loop.py:1598`(測試函式從 1579 行起),影響 `governance/autonomous-loop.sh` 的 `lock_holder_alive`。

失敗場景:
- 這條測試用一個活著的無關行程冒充 pid。鎖裡的 `start` 寫成 ps 格式的假值 `"Mon Jan  1 00:00:00 2001"`,鎖齡 30 秒。它要驗的是「pid 活著但身分對不上,就接管」。
- 在 Linux 上,`lock_holder_alive` 現在拿到 `want` 是 ps 格式(`wk=ps`),`got` 是 `linux:<boot_id>:<ticks>`(`gk=linux`)。
- 兩邊格式不同,所以回 2,走鎖齡兜底。鎖齡 30 秒小於 3600 秒,腳本印出「身分驗不出,本次退出讓行」,不印「接管」。
- 測試的 `assertIn("接管", ...)` 因此失敗。
- 這條測試的用途是驗證「身分確定不是 → 接管」這條路,而這次改動把 Linux 上的這條路在測試裡走不到了。
- 同檔的 `test_lock_not_yielded_to_recycled_pid` 已經改成「Linux 寫同格式不同值」,這一條漏改。
- 這條測試在 macOS 上走 ps 格式,所以本機不會紅,只有 Linux 的 CI 會紅。
- 這與 diff 附帶的 anchor-approve 說明「兩條既有鎖測試改用跟腳本同格式的身分」對不上。

引句:「(lock / "start").write_text(ident.rsplit(":", 1)[0] + ":0" if ident.startswith("linux:")」
(這是同檔已修的那條。未修的 1598 行不在 diff 內,所以拿鄰近已修處當錨點。)

依據: repro: 在 `python:3.14` 容器、repo 根目錄、commit 928387cbf 執行 `python3 -B -m unittest scripts.test_autonomous_loop.TestLoopShellTrapR1Folds scripts.test_autonomous_loop.TestLoopShellTrap`
```
FAIL: test_recycled_pid_is_detected_by_start_time (scripts.test_autonomous_loop.TestLoopShellTrapR1Folds.test_recycled_pid_is_detected_by_start_time)
AssertionError: '接管' not found in '[2026-12-21 18:37:03] 另一份 autonomous-loop 疑似剛起步(鎖存在 30s、身分驗不出),本次退出讓行\n'
Ran 23 tests in 42.828s
FAILED (failures=1)
```
file: `scripts/test_autonomous_loop.py:1598`

修法方向:跟 `test_lock_not_yielded_to_recycled_pid` 一樣,Linux 上用 `_lock_identity(imp.pid)` 取同格式、改最後一欄的值,其他系統維持 ps 假值。

### 其他逐項判讀(非 finding)
- **新測試修前紅、修後綠:成立(Linux 容器實測)。**
  - 修後:`-k t_daily_wrapper` 47 passed,`-k identity` OK。
  - 把兩支腳本還原成修前版本(其餘不動),新測試翻紅:`t_daily_wrapper_lock_matches_source` 4 條斷言失敗,整體 38 passed、9 failed;`-k identity` FAILED。
  - 「格式不同回 2」那一行被拿掉時,舊格式檢查會紅,理由是 want(ps 格式)與 got(linux 格式)不等時會回 1 而接管。
  - 這個結果是從推理與修前版本重跑得到的,我沒有另外做只拿掉那一行的變異。
- **(a) 兩支腳本同源:**
  - `lock_proc_start`、`lock_holder_alive` 逐行一致,回傳碼語意也一致,差別只在縮排與函式名。
  - 同源守衛 `t_daily_wrapper_lock_matches_source` 新增兩項特徵,是子字串比對,只防兩邊漂移、不驗行為,行為由兩支新測試負責。
- **(b) 正常路徑不會永遠走兜底:**
  - `write_pid` 與 `lock_holder_alive` 用同一個 `lock_proc_start`,寫入和讀出都是 `linux:<boot_id>:<field22>`。
  - `$$` 的 `/proc/$$/stat` 一定讀得到。`${s##*) }` 取最長前綴,程式名含空白或 `) ` 時仍從最後一個 `) ` 之後切。`f[19]` 對應第 22 欄,索引正確。
  - 容器實測持鎖者走到「正在跑」那條,不是兜底。
- **其他邊界:**
  - pid 已消失時 `cat` 失敗回空字串,回 2。
  - `[ -z A ] || [ -z B ] && {...}` 在 bash 是 `(A||B)&&{...}`,語意正確,在 `set -e` 下沒有問題。
  - `read` 的 here-string 自帶換行,回傳碼為 0。
  - 重開機後 boot_id 變了,會回 1 並接管,這是合理的。
  - 寫一半被中斷的情況沿用原本的先 start 後 pid 暫存改名流程,沒有被動到。
- **時間倒退:** field 22 是開機後的時脈數,不受牆上時鐘影響,符合修補意圖。
- **pitfalls manifest:** 證據包寫「pitfalls 正規式層 0 筆」,所以沒有落在改動行上的條目需要判。
- **圖譜固定席:** 本次派工沒附固定席節點(鏡頭計算超時),也沒有殘留段,所以沒有逐條答的項目。
- **diff 內自帶的筆記:** `Systems/autonomous-iteration-loop.md` 的 d11 標為被 d13 取代,內容與程式一致。`Issues/整跑鎖持鎖者身分跟著校時飄.md` 寫「改壞驗過」,我只驗證了「還原修前版本會紅」這一半,沒有單獨驗證「拿掉兜底那一行」。

我已刪除自己的臨時目錄 `/tmp/lumos-seat-work/code-整跑鎖身分校時/正確性-sonnet`。

總結:整份最高嚴重度為 major
