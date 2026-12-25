severity: minor

## F1 預設權限放寬(umask 002)的機器上,鎖測試仍有 5 條紅
severity: minor
blocking: 否
引句:「(self.home / ".local").chmod(0o700)      # 預設權限放寬的機器(umask 002)上,鎖不收別人也寫得進的資料夾」
依據: repro: `umask 002; python3.14 scripts/test_lumos.py -k t_run_lock`(修後 e44d3621b)

```
✗ ★已經在:兩邊判得一樣,而且是對的★  上鎖程式=2 主程式=0 應該=1
✗ FAILED t_run_lock_trust_matches_lumos(1 條斷言)
✗ 修好之後離開碼 0  3
✗ 修好之後離開碼 0  3
✗ ★修好後只講一次恢復★
✗ ★同一天換了原因(含同一種類裡換原因)就再通知一次,同原因不重複★  [1, 1, 2]
✗ FAILED t_run_lock_watchdog_own_lock(4 條斷言)
414 passed, 5 failed
```

- **原因:** `t_run_lock_watchdog_own_lock` 先用 `sc.lock().mkdir(parents=True)` 建出 `state/lumos/run-locks`,這幾層是 775,鎖不收。`scripts/lumos_tests/test_run_lock.py` 第 935–936 行只改最後一層的權限。
- **後果:** 在這種機器上,跑到這兩支測試的推送閘會被擋。腳本本身的行為沒問題。
- ⚠ 交編排者:我不知道 GitHub 檢查機的 umask。如果它是 002,CI 會紅,這條要升一級。
- **歸因:有證據的原有漏查(修了大半,沒修完)。** 同一指令把 `governance`、`scripts` 換回 15ca31e97,結果是 `210 passed, 74 failed`;修後剩 5 條。

## F2 驗收條款說「時間在未來就說判不出」,持有者已死時程式講「已經不在」
severity: minor
blocking: 否
引句:「持有者資料讀不懂或寫的時間在未來時,應離開碼 3 並說判不出」
依據: file: `governance/run-lock.sh:run_lock_holder_state`(先做 `kill -0`,之後才比未來時間)

- **現象:** 在 /bin/bash 3.2 下,`run_lock_holder_state 999999 <現在+3600>` 回 1(不在),不是 2(判不出)。鎖被子程序握著時,訊息會走「原本那份已經不在」。
- **影響:** 兩條路都是離開碼 3、不進場。程式的講法合理,是條款少寫了「程序還在」這個前提。
- **歸因:未判定。** 修前沒有這句條款,沒有可比的版本。

## F3 表態寫「不殺任何程序」,修補加了一個 `p.kill()`
severity: minor
blocking: 否
引句:「p.kill()        # 不等它收尾:卡在核心裡的 lsof 殺了也不會馬上走」
依據: Efaccb9a9035f

- **現象:** `infra-pid` 那題答「na — 這批只用編號零的訊號問程序在不在,不殺任何程序」,跟現在的程式不符。
- **影響:** 殺的是自己剛開、還沒回收的 `lsof` 子程序,不會誤殺別人。要改的只有表態的文字。
- **歸因:有證據的修復回歸(只是文字過期)。** `p.kill()` 是修補差異裡新增的行。

## 三個問題的回答

### ① 上一輪兩條重大問題:都修好了
我在臨時 clone 裡逐一改壞,同樣的改壞在舊測試照綠、新測試會紅。

| 改壞 | 舊測試(15ca31e97) | 新測試(e44d3621b) |
|---|---|---|
| 甲:治理資料夾換掉時 `rc=21` 改成 `rc=0` | 18 過 0 紅 | 紅,`rc=0` |
| 甲:拿掉路徑比對(`if true`) | 沒跑 | 紅 |
| 乙:被卡住超過 10 分鐘時直接 `return 3` | 16 過 0 紅 | 紅,沒有判每日治理 |
| 乙:同一處改 `return 0` | 沒跑 | 紅,2 條 |

### ② 修補有沒有弄壞別的行為:跑過的範圍內沒看到
- **整組鎖測試:** macOS、umask 022、修後版本,`-k t_run_lock` 是 419 過 0 紅。umask 002 下 `-k t_wrapper_watchdog` 23 過 0 紅;鎖測試的紅見 F1。
- **參數位置:** 三處 python 加 `-I` 後位置仍正確。上鎖與比對由測試走過,列名單那段由卡住與一般情況走過。
- **判持有者(bash 3.2、`set -euo pipefail`):**

| 輸入 | 回傳 |
|---|---|
| 現在、+59 秒 | 0 |
| +3600 秒、0、12 位或 13 位大數、`- -` | 2 |
| 開始時間為 1、程序不存在 | 1 |

- **列名單:** `lsof` 找不到或列出空的,會印「列不出來」,`set -e` 下不中止。
- **其他改壞都會紅:**
  - 拿掉 `-I`、拿掉未來時間檢查、把 10 秒逾時改成 300 秒。
  - 通知比對拿掉原因、`lock_fine` 改回 `-s`、恢復時不清狀態。
  - `save_state` 拿掉資料夾檢查或拿掉喊話。
  - 「已經不在」與「判不出」兩句對調。
- **狀態檔:** `lock_fine` 現在留下空檔而不是刪掉,該檔在 `governance/.gitignore` 裡。

### ③ 配對案例在修前、修後的結果
修前的做法是只把 `run-lock.sh` 與 `wrapper-watchdog.sh` 換回 15ca31e97,測試用新版。

| 類別 | 測試 | 修前 | 修後 |
|---|---|---|---|
| 修復 | `t_run_lock_ignores_modules_in_cwd` | 3 紅(拿到 2 份) | 綠 |
| 修復 | `t_run_lock_unsure_is_failure` | 紅(含未來時間、卡住逾時) | 綠 |
| 修復 | `t_run_lock_watchdog_own_lock` | 3 紅 | 綠 |
| 保留 | `yields_to_live_holder`、`orphan_is_failure`、`watchdog_reads_holder`、`replaced_midrun` | 全綠 | 全綠 |

## manifest 與圖譜
- **manifest:** 183 條全是 ruff 的風格類,落在 `test_autonomous_loop.py`、`test_042`、`test_043`。`test_run_lock.py` 沒有命中,修補改到的那幾行也沒有。整組判為跟這次修補無關。
- **圖譜:** 「排程整跑鎖」「每日治理看門狗」兩篇改動的敘述,跟我讀到和跑到的行為一致。「測試假綠形態」「授權與歸屬」的合約沒看到被破壞。

## 沒驗到的
- 沒跑 Linux。`fcntl` 在本機三個 python 都不是內建模組,`cwd` 那支測試在本機有效;如果某個 Linux 的 python 把 `fcntl` 編成內建,它會假綠。
- 沒跑整套測試,沒真的調機器時鐘,沒有卡住的網路磁碟。
- 列名單那處的 `-I` 沒改壞測過。讀碼判斷 `cwd` 那支測試走不到它,而且它不影響互斥。

我自己的臨時目錄已刪,repo 沒有改動。整體只有三條小問題,上一輪兩條測試缺口都已補上。

claude-sonnet-5-6
