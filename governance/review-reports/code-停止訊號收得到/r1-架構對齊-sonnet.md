severity: minor

**1 分層與依賴方向:沒有不一致。**
- `governance/eval/route-benchmark/reviewer.py:84-88` 仍然只經由 `stacks.stop_live()` 收尾,依賴方向沒變,訊號處理仍在 `run.py:350-363`。
- `.github/actions/test-tools/action.yml:17` 讀的還是原本那支 `configs/ast-grep/VERSION`,只改了定位方式。

**2 命名與錯誤處理:有兩條小的不一致,見 F1、F2。**
- `selftest.py` 新增的逾時收尾沿用原本 `_left_over` 加 `SIGKILL` 清殘留的流程,沒有另開一套。
- `GITHUB_ACTION_PATH` 用環境變數的寫法,跟同一支動作裡的 `$RUNNER_TEMP`、`$GITHUB_ENV` 一致。

**3 有沒有引入第二種做法:程式主體沒有。**
- 每半秒醒一次的等法 `cf.wait(..., timeout=0.5).not_done`,跟 `governance/eval/skills-no-regression/run.py:255` 是同一個慣用寫法,連註解用語都一樣。
- 改成逐場等而不是等整批,註解有說明理由,不算另一種做法。

另有一條筆記歸屬的不一致,見 F3。

### F1 考題跑流程步驟的 bash 旗標跟同一支檔的既有寫法不同
severity: minor
blocking: 否
引句:「r = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", "echo " + line], cwd=d」
依據:file: `scripts/lumos_tests/test_choice_cloud.py:49`、`:788` 跑流程片段都用 `["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", …]`;新增的 `:923` 省了 `--noprofile --norc`。
情境與建議:被測步驟寫的是 `shell: bash`,同一支檔已經固定用上面那組旗標模擬它。新寫法少兩個旗標,後人照抄就會有兩套模擬方式。建議改成跟 `:788` 一樣。

### F2 取動作步驟沒用專案既有的切步驟函式,另寫一條正則
severity: minor
blocking: 否
引句:「line = re.search(r"(?m)^      run: python (-m pip install .*ast-grep-cli.*)$", act).group(1)」
依據:file: `scripts/lumos_tests/test_056_drift_code.py:1362` 的 `_ci_test_tools_steps()` 會回傳各步驟名與原文。`test_128_deploy_verify.py:161`、`test_secret_scan_guard.py:729` 和 `:1540` 都用它讀同一支動作。
情境與建議:這一步如果改成多行的 `run: |`,新正則找不到東西,`.group(1)` 會丟 `AttributeError`,看不出是哪條檢查不成立。建議先用 `_ci_test_tools_steps()[1]["裝釘版本的 ast-grep"]` 取出該步,再從裡面抓 `run:`。

### F3 共用動作的踩坑紀錄沒寫進那支檔的家
severity: minor
blocking: 否
引句:「PITFALL:共用的裝測試工具動作換個地方用就裝不起來,雲端試跑每一台都沒有結果」
依據:`.github/actions/test-tools/action.yml` 列在 `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md` 的 `about_code`,該篇第 62 行也已有這支動作的 WHY。這行 PITFALL 卻加在 `Systems/測試執行器.md:69`,而該篇的 `about_code` 只有 `scripts/test_lumos.py`。
情境與建議:專案 `CLAUDE.md` 鐵則 5 要求程式的說明寫進改到那支檔的家。現在改 `action.yml` 的人查它的家,看不到「不能用相對路徑讀專案檔」這個坑。建議把這行移到 `bound-tests-gate`,`測試執行器` 需要的話只留連結。

我只做了讀檔比對,沒有跑任何測試,也沒有建立暫存檔。

不對齊共 3 條,其中 major 0 條
