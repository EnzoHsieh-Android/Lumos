severity: major

### F1 run.py 的 replace_file 另寫了一份原子寫入,repo 裡已有共用的那一支
severity: major
blocking: 是
引句:「tmp = path.with_name(path.name + ".tmp")」
依據: repro: python3.14 -B u.py <臨時目錄>(目標檔先設 0600,並在 `<目標>.tmp` 預放一個指向別檔的捷徑,分別呼叫 `run.replace_file` 與 `scenario_probe._atomic_write_bytes`)
```
replace_file mode=755 target_is_link=True other=b'new'
_atomic_write_bytes mode=600 target_is_link=False other=b'keep'
```
(`mode=755` 是目標變成捷徑後 lstat 讀到的捷徑權限。)

- **既有的那一支**:`scripts/scenario_probe.py:109` 的 `_atomic_write_bytes`,說明明寫「消融腳本也 import 這一份,不另抄」。`governance/eval/route-benchmark/run.py:26` 本來就從這個模組 import `_git_env`,註解也是「只留探針那一份」,直接拿得到。
- **新寫的那一支**:`run.py` 的 `replace_file`(約 184 行)用固定暫存檔名,沒有獨佔建檔,失敗時不清暫存檔,也不沿用原檔權限。
- **走到哪、壞在哪**:用 `--replace` 重封時,舊的 `.sealed` 和 `holdout.json` 都經過這支。主人若把保留題檔設成 0600,換上去的新檔會照 umask 變寬。改動前的 `write_bytes` 是保留原權限的。上面重現的捷徑情形是同一個差異的極端例子:內容寫進別的檔,目標本身變成捷徑。
- **維護面**:repo 裡現在有兩套行為不同的原子寫入,下一個改這裡的人要猜該用哪套。讀回核對若要保留,可以在呼叫共用那支之後補。
- **keep_old**:我沒找到同功能的既有函式。它是用內容指紋命名、獨佔建檔的備份,不算重做。

### F2 換題那一步的寫檔失敗,沒照同資料夾的錯誤回報方式走
severity: minor
blocking: 否
引句:「raise OSError(f"{tmp.name} 寫進去的內容對不上")」
依據: repro: 在 `zz.sealed.tmp` 的位置放一個資料夾,呼叫 `run.seal_holdout`(`check_seal` 換成空函式)
```
escapes main(): IsADirectoryError [Errno 21] Is a directory: '.../f/zz.sealed.tmp'
```
- 這個資料夾的慣例是丟 `CaseError` 或 `StackError`,由 `main()` 印一句「封存沒做完:…」、離開碼 2。
- `seal_holdout` 只把寫索引那一步的 `OSError` 轉成 `CaseError`。`keep_old` 和換題目檔那次 `replace_file` 的 `OSError` 會直接噴堆疊,包括 `replace_file` 自己丟的那個。

### F3 測試新增的 _rl_old_place 照抄了 name_lock 的建目錄寫檔
severity: minor
blocking: 否
引句:「def _rl_old_place(sc, text="1\n1\n"):」
依據: file: `scripts/lumos_tests/test_run_lock.py:249`
- `_RunLockScene.name_lock` 已經做同一串事:逐層用 0700 建目錄、寫內容、改 0600。
- 新函式只是把路徑換成 `sc.old_lock()`。之後改建目錄的權限規則時,兩處要一起改;讓 `name_lock` 收一個路徑參數就能共用。

### 證據包逐筆判讀
誤報: E066946fc2d0e, E008902253bf6, Ede33d44ac6e9 理由:依序是跑完即結束的 `python3 -c` 裡的 `json.load(open())`(鄰居同寫法)、有 `with` 的開檔、有 `finally: os.close` 的描述子。
- E0f0c12916df8、Efd5da2dd1c6e 是棧別檢核題,不是架構對齊的問題。表態記錄裡沒有 tension 題。

### 三問

**1. 分層與依賴方向:對齊。**
- `run-lock.sh` 仍只給人載入。`daily-governance.sh` 只多讀它的 `RUN_LOCK_KIND/WHY/FIX`。
- 看門狗和 `lumos doctor` 照舊讀同一份健康檔,沒有跨層直呼。
- `_append_governance_log` 改走 `_local_ledger_append(heal=True)` 與 `_ledger_write_once(heal=True)`,跟 `_gate_event`(`scripts/lumos:3094` 起)同一條路。這是收斂成一種寫法。

**2. 命名與錯誤處理:大致對齊,一處例外(F2)。**
- 新的 `handover` 種類、離開碼 15、`_run_lock_problem` 的三參數,都照 `run-lock.sh` 原有格式。
- `partial` 有登進 `_GOV_LOCAL_PAIRS`(`scripts/lumos:2014` 起)。doctor 那段的 `warn_soft` 加 `gov_events` 跟鄰近分支一樣。
- `python3 -I -c` 的寫法跟 `run-lock.sh` 一致。
- `worktrees()` 用 `stacks.finish` 加 `_git_env`,跟同資料夾一致。

**3. 第二種做法:不對齊(F1),另有 F3 的測試重複。**
- `_run_lock_mkdir` 是改寫原本那支 `_run_lock_mkdirs`,跟 `_mkdir_trusted_under_home` 的對照測試仍在。
- `partial_health` 用 python 組 JSON,`full_health` 用 `printf`。前者要放自由文字、需要跳脫,我不算第二種做法。

不對齊共 3 條,其中 major 1 條。

實驗只在 `/tmp/lumos-seat-work/code-例行檢查不停跑與重封防呆/架構對齊-sonnet` 做,做完已用字面路徑刪掉。沒寫任何檔到 repo,沒碰保留題資料夾,沒跑測試套件。
