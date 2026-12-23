severity: major

審的是 `governance/eval/skills-no-regression/` 對照 `scripts/scenario_probe.py`、`governance/eval/ablation_lumos_first.py`、`governance/eval/historical_handbook_trial.py`,另查了它們實際引用的 `test_quality_handbook.py` 與 `scripts/test_quality.py`。以下都是讀碼比對,沒有執行這批程式。

## 問一:分層與依賴方向

**對齊。**
- 新碼放在 `governance/eval/` 底下的子資料夾,跟 `stale-ref/` 等既有評測同層。
- 依賴方向是 `setup_arms → run、sabotage`,`run → fixtures、tasks`,`tasks → fixtures`。
- 對 lumos 本體只走命令列(`tasks.py:30-31` 的 `Run.tool`)。
- 沒有看到正式碼反向依賴這批檔,也沒有跨層直呼。
- `run.py:28` 用 `sys.path.insert` 載同層模組,跟 `ablation_lumos_first.py`、`test_quality_handbook.py:23` 的做法相同。
- 登記檔交代了為什麼不沿用情境探針的執行方式(要換兩版手冊、要隔離),自寫執行器本身不列不對齊。
- `sandbox-exec` 在 repo 既有 py、sh 檔裡沒有前例,沒有可對照的做法,也不列。

## 問二:命名與錯誤處理

**大致對齊,有 1 條不對齊(第 4 條)。**
- 函式與常數命名、`raise SystemExit`、用 `print` 當日誌、解析事件流時跳過壞行(`run.py:129-136`,對照 `test_quality_handbook.py:195-202`),都跟鄰居一致。
- ⚠ 結果檔用 `write_text` 直接寫(`run.py:207`),而 `run.py:185` 看到檔案存在就略過那一場。鄰居不一致:`ablation_lumos_first.py:39` 沿用探針的原子寫入,`test_quality_handbook.py:401` 直接寫。交編排者判。

## 問三:第二種做法

**不對齊,有 3 條(第 1–3 條)。**

### 1. 額度/限流的判斷字樣另寫一份

引句:「if s.get("is_error") and re.search(r"limit|429|overloaded|529|credit", s["final"] + err, re.I):」

- 位置是 `run.py:201`。
- 既有做法是 `scripts/scenario_probe.py:473` 的 `LIMIT_RE` 配 `is_limit_hit`(`:476`)。
- `ablation_lumos_first.py:35-39` 明寫這個判準從探針 import,「不在這裡重抄一份字面」。
- 新寫法的字樣集合不同:裸的 `limit`、`529`、`credit` 是新的,`too many requests` 反而沒列,判定條件也不同。
- 之後限流訊息改版,接手的人要分別改兩處,還得猜兩處的差異是不是刻意的。

severity: major
blocking: 是

### 2. 程序群清理自己又抄一份

引句:「os.killpg(p.pid, signal.SIGKILL)」

- 位置是 `run.py:154-165` 的 `run_group`。
- 既有的 `scripts/test_quality.py:48-54` 有 `terminate_group(proc)`,做的就是殺整組、吞掉 `ProcessLookupError` 與 `PermissionError`、再 `wait`。
- `test_quality_handbook.py:22-24` 明寫「模型程序與 CLI 收證共用同一個程序群清理實作,不另抄一份」。
- 整支 `run_capture_command` 不能直接拿來用:它在 `:78` 掛 `signal.signal`,只能在主執行緒呼叫,而 `run.py` 用執行緒池;它也只收進記憶體,上限 10 MiB。
- 可以沿用的是 `terminate_group` 這一段,`run_group` 的 `finally` 可以換成呼叫它。
- 表態記錄 `py-external satisfied`(指向 `run.py:154`)只回答了有沒有逾時與收程序,沒回答跟既有實作重複。寫成張力形狀:既有是 `terminate_group` 共用;隱患是清理邏輯分兩份、日後修一漏一;這次在 `run.py` 重寫;不一致 1 檔。因為屬於引入第二份實作,照本席的錨仍列最高一級。

severity: major
blocking: 是

### 3. Wilson 區間另寫一份

引句:「def wilson(k, n):」

- 位置是 `score.py:16-21`。
- 既有的 `scripts/lumos:27716` 是 `_wilson_interval(k, n, z=1.96)`,公式相同,傳 `z=1.645` 就是這裡要的單側 95%。
- `scripts/scenario_probe.py:1298-1303` 的作法是「借 scripts/lumos 的 _wilson_interval(單源)」。
- 唯一行為差別是 `n=0` 時,既有回 `None`,新版回 `(0.0, 1.0)`。
- `newcombe`(`score.py:24`)在查過的 `governance/`、`scripts/` py 檔裡沒有前例,自寫沒問題,但底下的 Wilson 應沿用既有那支。

severity: major
blocking: 是

### 4. 子程序的環境清洗沒沿用既有的 git 變數清單

引句:「env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA", "LUMOS"))}」

- 位置是 `run.py:169`;`fixtures.py` 的 `sh` 也是直接 `{**os.environ, **ENV}`。
- 既有的 `scripts/scenario_probe.py:612-624` 有 `_git_env()`:拔掉 `GIT_DIR`、`GIT_WORK_TREE`、`GIT_CONFIG*`、`GIT_TRACE*` 等,並把全域與系統 git 設定指到空檔。理由寫在註解裡:這些變數一設,`cwd=副本` 就不算數。
- 新碼同樣是在臨時副本裡跑受測模型與 git,卻沒套這份清單。
- 結構沒問題,屬於環境隔離寫法跟鄰居不一致。

severity: minor
blocking: 否

不對齊共 4 條,其中 major 3 條。

實驗目錄沒有用到,收尾時跑過指定的刪除指令(目錄本來就不存在)。
