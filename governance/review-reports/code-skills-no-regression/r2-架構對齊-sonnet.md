severity: minor

## 一、分層與依賴方向:對齊

- **依賴方向**:依賴都是 `governance/eval/` 指向 `scripts/`,跟 `ablation_lumos_first.py:28-31` 一樣。
  - `run.py:30-31` 借 `scenario_probe` 的額度判斷、原子寫入、git 環境,並借 `test_quality.terminate_group`。
  - `score.py:16` 借 `_load_lumos` 取 Wilson 區間,也就是 `scripts/scenario_probe.py` 的 `_load_lumos()` 這個單一來源。
- **反向依賴**:沒有 `scripts/` 反過來依賴這套評測。唯一掛點是 `scripts/test_lumos.py` 的 `t_skills_no_regression_selftest`,用子程序跑自測,寫法跟相鄰的 `t_test_quality_handbook_controls` 一樣。
- **歸屬筆記**:`Systems/技能檔改版評測` 的 `about_code` 列了這七支檔。

## 二、命名與錯誤處理:一處不一致

錯誤回傳用 `SystemExit(訊息)`、`ap.error`、回傳碼,跟鄰居沒有結構上的差別。

### F1:`setup_arms.py` 呼叫 git 沒有洗環境變數

severity: minor
blocking: 否

引句:「repo = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"], text=True, capture_output=True, check=True, timeout=60).stdout.strip()」

- **位置**:`governance/eval/skills-no-regression/setup_arms.py:19-20`,`rev-parse` 與 `archive` 兩個呼叫都沒帶 `env=`。
- **同一套程式的寫法**:`run.py:52`、`run.py:296`、`fixtures.py` 的 `sh()`、`tasks.py` 的 `Run.sub` 都經過 `_git_env()`。
- **專案的寫法**:`scripts/scenario_probe.py:612` 的 `_git_env` 說明寫明,`GIT_DIR` 這類變數會蓋過指定的目錄。
- **重現方式**:帶著指向別的 repo 的 `GIT_DIR` 跑 `setup_arms.py`,這兩個 git 呼叫會去讀那個 repo,而不是 `HERE` 所在的 repo。
- **鄰居並非全部如此**:`historical_test_quality.py:27` 也沒洗環境,所以這條主要是跟本批其他檔不一致。

## 三、第二種做法:沒有引入

- **收程序群組**:`run.py:214` 的 `run_group` 看起來跟 `scripts/test_quality.py:68` 的 `run_capture_command` 重疊,但後者不能直接用。
  - 它在函式內呼叫 `signal.signal`,只能在主執行緒用,而這裡是在執行緒池裡跑。
  - 它直接強制收掉,沒有「先請它收尾、等幾秒」這一段。
  - 收整組程序仍沿用 `terminate_group`。
- **其他共用件**:原子寫結果、額度判斷、git 環境清洗、Wilson 區間都沿用既有那一份。
- **事件流解析**:`run.py` 的 `read_events`、`note_message`(149、174 行)自己解析 stream-json。
  - 專案裡本來就有兩份:`scripts/scenario_probe.py` 的 `tool_calls_from_stream`,以及 `governance/eval/test_quality_handbook.py:195-215` 的 `events`、`tool_calls`。
  - 本批還要抓技能載入路徑與讀到的章節,既有兩份都不提供。`read_events` 跟 `events()` 幾乎相同,屬小重複,我不另列。

## 判不準,交編排者(不計入條數)

- ⚠ **自測的跑法與檔名**
  - `selftest.py` 用自寫的 `t_` 函式加 `main()` 跑器(461 行起)。
  - 同層的 `governance/eval/test_test_quality_handbook.py`、`test_review_convergence.py` 用 `unittest`,檔名是 `test_*.py`。
  - 但 `scripts/test_lumos.py` 本身就是 `t_` 函式加自寫跑器,專案既有兩種寫法,所以不硬判。
- ⚠ **輸出檔的寫法**
  - `score.py:225-237` 用裸 `write_text`(沒指定編碼)寫彙總、有效清單、逐場摘要;同一套的 `run.py:266` 用 `_atomic_write_text`。
  - 鄰居不一致:`ablation_lumos_first.py:220` 用原子寫入,`historical_handbook_trial.py:238,281` 用裸 `write_text`。

第四問只在設計審時回答,本次是代碼審,不答。派工詞沒附表態記錄,沒有 tension 欄位要核。

我只讀檔,沒有跑實驗,指定的臨時目錄沒有建立,所以沒有東西要刪;repo 沒有改動。

不對齊共 1 條,其中 major 0 條。
