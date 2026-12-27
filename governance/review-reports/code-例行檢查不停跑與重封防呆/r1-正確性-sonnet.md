severity: minor

逐段讀完審材,沒找到 blocker 或 major。下面三條是小問題。

### F1 大小寫寫法不同的路徑,能把保留題封進 repo 裡

severity: minor
blocking: 否
引句:「if any(folder.resolve().is_relative_to(t) for t in worktrees()):」
依據: repro: `python3.14 -B probe.py <臨時目錄>`(呼叫 `run.check_seal`,`stacks.REPO` 指向臨時 repo,`folder` 分別給 `repo/in` 與 `REPO/in`)
```
.../正確性-sonnet/repo/in -> 擋 ... 在這個 repo 裡,保留題不能放這裡
in .../正確性-sonnet/REPO/in -> 放行
```
- **輸入**:macOS 預設不分大小寫的磁碟上,`--holdout` 用不同大小寫指到 repo 內的資料夾。
- **走到哪**:`resolve()` 保留使用者打的大小寫,`is_relative_to` 只比字串,所以判成在 repo 外。
- **壞在哪**:保留題被寫進工作樹,計劃範圍第 6 點的「不在任何工作樹裡」沒守住。Unicode 正規化寫法不同時應是同一類問題,這一點我沒實測。
- **修法**:比資料夾的裝置編號加檔案編號,逐層往上比,跟 `run_lock_path` 的做法一致。
- 要打錯大小寫才會中,之後還得有人 `git add` 那個檔才會外流,所以列 minor。

### F2 備份寫到一半後,之後每次重封都被擋,訊息沒說要刪哪個檔

severity: minor
blocking: 否
引句:「if spare.read_bytes() != old:」
依據: repro: 同一支 `probe.py`,先把備份檔名放成舊題的前 5 個位元組,再呼叫 `run.keep_old`
```
舊題備份不成,csharp-舊題-1c73a865d676.sealed 的內容對不上;沒有換掉舊題
```
- **輸入**:`keep_old` 寫備份時磁碟滿了,或程序被殺掉。
- **走到哪**:半截的 `spare` 留在原地。下次重跑時 `open("xb")` 丟 `FileExistsError` 被吞掉,接著內容比對失敗。
- **壞在哪**:磁碟修好後照樣封不了。要手動刪掉那個半截檔才行,訊息沒有這樣說。
- **另外**:寫入失敗當下的 `OSError` 沒被 `main` 接住(它只接 `CaseError`、`StackError`),會印堆疊。`replace_file` 換題目檔那一步也一樣。舊題本身不受影響。
- **修法**:備份也走「先寫暫存檔再改名」;或寫失敗時刪掉半截檔,並在訊息裡寫明怎麼處理。

### F3 交接期間,看門狗看不到還在跑的上一版每日治理

severity: minor
blocking: 否
引句:「old="${HOME%/}/.local/state/lumos/run-locks/${file##*/}"      # 2026-12-28 以前的位置」
依據: file: `governance/wrapper-watchdog.sh:195`(`wrapper_running` 只用 `run_lock_path` 算出的新位置)
- **輸入**:上一版的每日治理正在跑、握著舊位置的鎖,這時新版看門狗起跑,而健康紀錄已超過 36 小時。
- **走到哪**:舊位置只有 `run_lock_take` 會探。`wrapper_running` 讀新位置,讀到 `- -`,回 1(沒在跑)。
- **壞在哪**:看門狗喊「超過 36 小時沒跑完」,而它其實正在跑。這正是該函式註解說要避免的誤報。
- 只在更新當下那一次會發生。我只讀了程式,沒有實跑這條。

### 查過、沒問題的部分
- **bash 3.2**:用 `/bin/bash` 在 `set -u` 下實跑「資料夾是捷徑」,`${why%%$'\n'*}` 正確拆出原因與修法,回傳 2。
- **離開碼與出口**:
  - 舊位置探測的 0、判不出、15 三條路,描述子都有收。
  - 「握著」不寫健康紀錄,只有 `unusable` 走只跑健檢。
  - `run_partial` 後的 `return` 帶得出 3。
- **健康紀錄新舊互讀(be-api-compat)**:舊版看門狗與 doctor 讀到 `partial` 紀錄,會看到 `lock: 3`、`total: 1`,判成步驟失敗,不會當成沒事。新版讀舊紀錄時沒有 `mode`,行為照舊。
- **授權(be-authz)**:這次沒有新增或改動任何端點,不適用。
- **系統內建 python 3.9**:`env -i` 下印中文正常,`read_health` 多出的那行中文不會讓它變成「讀不動」。
- **治理帳**:`scripts/lumos` 裡只有 `_ledger_heal_locked` 這一處 `flock`,改走 `heal=True` 沒有自己卡自己的路徑。
- **資安背書**:`_secev_gk_backing` 只有 `_secev_judge_guard_kill` 一個呼叫端,回傳型別改成清單沒有漏接。
- **測試**:計劃 S7 綁的 `t_route_benchmark_holdout_stays_sealed` 存在,分組裡已包含新測試。本席沒有跑測試套件。

### 證據包判讀
誤報: E066946fc2d0e, E008902253bf6, Ede33d44ac6e9 理由:分別是短命子程序裡的 `json.load(open(...))`、`with` 區塊裡的開檔、有 `finally: os.close` 的 `os.open`,都不會漏資源。

`E0f0c12916df8`、`Efd5da2dd1c6e` 是棧別提示題。表態記錄的三個答案,我讀碼沒有找到可反駁之處。

### 固定席筆記
- **排程整跑鎖、每日治理看門狗、從零專案考題**:行為變更與計劃一致,只有 F1、F3 這兩個邊角。
- **design-loop、測試假綠形態、guard-kill 的 INVARIANT**:這份 diff 沒有碰到它們守的路徑。
- **其餘只列名的節點**:沒有逐篇讀,不下判斷。

臨時目錄 `/tmp/lumos-seat-work/code-例行檢查不停跑與重封防呆/正確性-sonnet` 已刪除,沒有寫任何檔到 repo。

最高等級:minor
