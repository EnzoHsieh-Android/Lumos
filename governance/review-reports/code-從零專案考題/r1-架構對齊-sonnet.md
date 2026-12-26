severity: minor

## 問一:分層與依賴方向 — 對齊

- **落點**:量尺放在 `governance/eval/route-benchmark/`,跟 `skills-no-regression/` 同層同形(`run.py`、`score.py`、`selftest.py` 分檔)。
- **呼叫方向**:它只用子程序呼叫 `scripts/lumos`、git 和模型指令,沒有反向讓主程式依賴它。
- **整套測試的接法**:`scripts/lumos_tests/test_route_benchmark.py` 用子程序帶跑 `selftest.py`,前面加 `_need_src`。這跟 `scripts/lumos_tests/test_071_loop_next.py:866-874` 的 `t_skills_no_regression_selftest` 做法相同。分檔檔頭也跟 `test_141_fix_recheck.py:1-5` 一致。
- **並行**:`reviewer.py` 用 `cf.ThreadPoolExecutor`,跟 `skills-no-regression/run.py` 的 `run_jobs` 一致。

## 問二:命名與錯誤處理 — 大致對齊,一條不一致(F3)

- 命名、argparse、`say()` 進度輸出、離開碼和自訂例外類別,跟鄰居沒有結構上的差別。
- 測試函式沿用 `t_` 前綴。

## 問三:有沒有第二種做法 — 沒有引入,兩處沒沿用鄰居慣例(F1、F2)

子程序加時限這件事,eval 資料夾本來就有兩種寫法:`historical_*.py`、`test_quality_corpus.py:50` 直接用 `subprocess.run(timeout=)`,`skills-no-regression` 則收整組程序。所以新碼不算另開第三套。

### F1 逾時只殺直接子程序,沒沿用共用的收整組程序做法
severity: minor

引句:「return subprocess.run(cmd, text=True, capture_output=True, check=False, timeout=LIMIT, **kw)」

- **檔與行**:`governance/eval/route-benchmark/stacks.py:24-28`(`finish`)。
- **鄰居寫法**:`skills-no-regression/run.py:33` import `scripts/test_quality.py:48` 的 `terminate_group`,註解寫「收整組程序也只留一份」。`run.py:215` 的 `run_group` 和 `tasks.py:36-41` 都用 `start_new_session=True` 起程序,再整組收掉。
- **失敗場景**:`finish` 跑的是 `dotnet test`、`gradle`、`git push`(推送閘底下還會再開子程序)。到 1800 秒時只有直接子程序被殺,孫程序留著繼續吃機器。接著 `run.py` 的 `finally` 會刪掉暫存目錄。
- **依據**:以上為讀碼對照,沒有實際造逾時驗孫程序殘留。

### F2 叫模型時少了鄰居都帶的不存逐字稿旗標
severity: minor

引句:「"--strict-mcp-config", "--output-format", "json"],」

- **檔與行**:`governance/eval/route-benchmark/reviewer.py:36-37`。
- **鄰居寫法**:`scripts/scenario_probe.py:1163`、`governance/eval/test_quality_handbook.py:242`、`governance/eval/skills-no-regression/run.py:271` 三處都帶 `--no-session-persistence`。
- **失敗場景**:`reviewer.ask` 沿用真實的家目錄。預設每個語言跑 3 輪 × 2 組 × 4 個版本,共 24 場,每場都會在使用者的會談紀錄裡多留一份,裡面是考題程式碼。
- **依據**:三處鄰居逐一對過;逐字稿實際落在哪裡沒有實跑驗證。

### F3 讀 lumos 版本的 git 呼叫沒洗 git 環境變數
severity: minor

引句:「r = subprocess.run(["git", "-C", str(tool), "log", "-1", "--format=%H"], text=True, capture_output=True, check=False)」

- **檔與行**:`governance/eval/route-benchmark/run.py:65-67`(`tool_version`)。
- **鄰居寫法**:`skills-no-regression/run.py:53`、`:317` 和 `fixtures.py:9` 一律用 `scripts/scenario_probe.py:612` 的 `_git_env()`,註解寫「git 環境都只留探針那一份」。
- **失敗場景**:在帶 `GIT_DIR` 的環境(例如 git 掛鉤裡)跑量尺,`-C` 會被蓋掉。`--tool` 指到另一份 lumos 時,結果檔和保留題使用紀錄記下的版本就是別的 repo 的提交。
- **依據**:`_git_env` 的 docstring 說明了同一個形狀。
- **影響範圍**:`stacks.env` 是另組的乾淨環境,走路線那一段不受影響。

## ⚠ 交編排者(不列入計數)

- **寫檔方式**:`run.py` 的 `seal_holdout` 和 `--prove` 用 `write_text` / `write_bytes` 直接寫 `holdout.json`、封存檔和證明檔。`skills-no-regression` 與 `ablation_lumos_first.py` 用共用的 `_atomic_write_text`,`build_goldset.py`、`historical_*.py` 則直接寫。鄰居本身不一致,不硬判。

## 表態記錄

沒有 `tension` 題。`py-parallel` 的寫法跟鄰居一致。

不對齊共 3 條,其中 major 0 條。
