severity: minor

## F1 新舊鎖測試在 umask 002 的機器上會紅
severity: minor
blocking: 否
引句:「p.parent.mkdir(parents=True, exist_ok=True)」
依據: repro: `(umask 002; python3.14 scripts/test_lumos.py -k t_run_lock_released_on_kill)` 與 `(umask 002; python3.14 scripts/test_lumos.py -k t_wrapper_watchdog_unknown)`
```
✗ t_run_lock_released_on_kill EXCEPTION: [Errno 3] No such process
1 passed, 1 failed
(umask 022 同一支:6 passed, 0 failed)
✗ ★而且講出看門狗自己的鎖也上不了★ … 放鎖檔的資料夾用不了(…/_quiet_home/.local 別人也寫得進去),這次不跑。
```
- 位置:`scripts/lumos_tests/test_043_hook_event.py:758`,以及 `scripts/lumos_tests/test_run_lock.py:72`(`d.mkdir(parents=True)` 建出 `home/.local/bin`)。
- 原因:測試用預設權限建出假家目錄的 `.local`。umask 002 時它是群組可寫,`_run_lock_mkdirs` 因此拒用。
- 失敗情境:開發者的 umask 是 002(部分 Linux 發行版的一般帳號預設),本機跑這些測試會紅。`released_on_kill` 的訊息是 `No such process`,看不出原因。看門狗那支則是紅在 python 那條斷言,理由卻是資料夾權限。
- `t_run_lock_*` 裡建 `_RunLockScene` 的測試都走同一段建目錄程式,我只實跑了上面這一支。`_wrapper_sandbox` 那支在 002 下仍綠。
- ⚠ Linux 檢查機的 umask 我沒查。

## F2 鎖檔路徑比對那一句拿掉,換鎖的兩支測試照綠
severity: minor
blocking: 否
引句:「"t_run_lock_replaced_midrun_is_failure": 7.0,」
依據: repro: 在臨時 clone 把 `governance/run-lock.sh:235` 的 `if [ "$(run_lock_path …)" = "$RUN_LOCK_FILE" ]; then` 改成 `if true; then`,再跑 `-k t_run_lock_replaced_midrun` 與 `-k t_run_lock_same_dir`
```
18 passed, 0 failed
10 passed, 0 failed
```
- 這一句守的是:治理資料夾在執行中被整個換掉(刪掉重抓)時,別份算到的是另一把鎖,收尾要講出來。
- 計劃〈實務隱患〉寫明這種情況「收尾時看得出來」。驗收條款 S8 只涵蓋鎖檔被刪或被換,沒有測試建「資料夾編號變了」的現場。
- 失敗情境:有人把這個比對簡化掉,舊鎖檔還在原地,檔案比對回 0。兩份同時寫紀錄,而收尾不出聲、離開碼 0。

## 刪掉的測試
我對過〈測試對照〉表,沒找到「原本守住、現在沒人守」的必要行為。我只讀了對照和新測試,沒有逐條做改壞實驗,實跑的改壞只有 F2 那一個。

- **呼叫端:** `_wrapper_sandbox` 回傳改成三件,兩個呼叫點都改了。`_watchdog_quiet_env` 與 `_daily_lock_file` 的呼叫點也對得上。
- **被刪的輔助函式:** `scripts`、`governance`、`Systems` 筆記裡沒有殘留引用。
- **真的家目錄:** 我查到會執行三支腳本的測試都換了 `HOME`。`t_autoloop_pause_only_stops_dispatch` 原本就設成沙盒。
- **「不彈真的桌面通知」守衛:** 放寬後仍要求現場帶安靜環境,起程序只有一處,沒看到放太寬到會漏掉現有呼叫點。

## 固定席筆記
- **測試假綠形態:** 合約要求翻紅釘配前置斷言。新測試有「★前置★」和拿掉上鎖那行的對照,沒看到破壞。
- **授權與歸屬:** 新的 `run-lock.sh` 與 `test_run_lock.py` 帶 SPDX 檔頭。這份 diff 沒動我看到的 vendored 白名單或 deinit 行為。
- **測試執行器、test-quality-handbook、arch-alignment-lens:** 只牽連到兩支分檔測試的內容改寫,不影響它們宣稱的行為。
- **autonomous-iteration-loop、anchor-integrity、cross-family-audit:** 三支腳本只換取鎖與放鎖。`autonomous-loop.sh` 仍只有一個收尾器,裝在取鎖之前。錨點要不要重簽由推送閘判,我沒驗。
- **只列名的其餘節點:** 沒有展開讀,不下判斷。

## 表態記錄
六條我沒找到能反駁的。`infra-portable` 要留意 F1:引用的那支測試同樣建 `_RunLockScene`,在 umask 002 下不成立。證據包的 E 項沒有附位置,沒有可逐筆判的內容。

我沒跑整套測試。自己的臨時目錄 `/tmp/lumos-seat-work/code-run-lock/通才-sonnet` 已刪。

最高嚴重度:minor

claude-sonnet-5-6
