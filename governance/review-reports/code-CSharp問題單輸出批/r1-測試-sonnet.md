severity: major

1. dotnet 暫存目錄的測試沒守逾時路徑,逾時漏刪照綠
severity: major
blocking: 是
引句:「_kill_run:跑完那個資料夾連同 dotnet 留下的空目錄整個不在了」
file:line: `scripts/test_lumos.py` 的 `t_dotnet_child_tmpdir_cleaned`(patch 第 99–158 行)。被測碼在 `scripts/lumos:30938` 起的 `_kill_run`。
失敗場景:`_kill_run` 的註解寫明「逾時、中斷都刪」,清理靠 `finally` 保證。測試用的假 dotnet 一律 `sys.exit(0)`,只走正常結束。三個出口都沒有任何一條走逾時(`timeout` 很小、假 dotnet 睡著)或中斷。清理是這批問題單要守的資源守衛,逾時又是最容易漏刪的路徑。
最小重現:我在複本 `scripts/lumos` 的 `_kill_run` 做了一個改壞。在 `except subprocess.TimeoutExpired` 分支的 return 前加 `dn_tmp = None`,讓逾時不刪暫存。跑 `-k dotnet_child_tmpdir` 得到「12 passed, 0 failed」。
補法:加一個假 dotnet 睡到逾時的案例,斷言逾時後 `TMPDIR` 不在。

2. 測試品質掃描沒擋住「用完整絕對路徑比對 test」的改壞
severity: minor
blocking: 否
引句:「不用完整絕對路徑:上層資料夾名含 test 字樣(latest、contest)會把整棵都算進來」
file:line: `scripts/test_test_quality_scan.py` 新增的 `test_no_candidates_message_says_what_was_looked_for`(patch 第 437–449 行);被測碼在 `scripts/test_quality_scan.py:225`(`own = path.resolve().name`)。
失敗場景:被測碼的註解明講不用完整絕對路徑,是怕上層資料夾名含 test 時整棵被算進來。三支新測試的目錄都在 `tempfile` 底下(`/tmp/tmpXXXX/Src`、`OrderTests`、`tests`),上層不含 test 字樣,所以沒有一支守這條。
最小重現:把 `own = path.resolve().name` 改成 `own = str(path.resolve())`。`python3.14 -m unittest scripts/test_test_quality_scan.py` 的結果和未改壞時一樣,都是 35 個測試、4 個 error。這 4 個 error 是既有的 semgrep 相關測試,與本次無關。
補法:加一個 `.../latest/Src/Order.cs` 的案例,斷言回 `no_tests`。因為重現是我改壞複本、實跑後得出的,但被保護的只是邊角行為,所以降為 minor。

3. 暫存目錄沒清
severity: minor
blocking: 否
引句:「td = Path(tempfile.mkdtemp(prefix="gctl-lcu-"))」
file:line: `scripts/test_lumos.py` 的 `t_lintcheck_undeclared_says_so`(patch 第 23 行);`t_init_scaffold_reported_once` 的 `gctl-init1-home-`、`gctl-init1-proj-`、`gctl-init1-proj3-`(patch 第 40–41、56 行);`_dnt_setup` 的 `gctl-dnt-`(patch 第 83 行)。
失敗場景:這幾處都用 `mkdtemp`,測試結束沒有 `rmtree`,每跑一次就留下好幾份暫存。全域暫存清理規則要求跑完刪除。
補法:加 `try/finally` 與 `shutil.rmtree`。

其餘測試我讀過,沒挑出具體的改壞。

總結:整份最高等級 major
