severity: major

這輪審查對象是 `d612ad008964637ddb094fe9e3c6b1313c50def5` 到 `467985a73d040b4908a8441f79eab22392df0e0b`。HEAD 目前是 `4ea70904f`,和 `467985a73` 相差只有審查材料,`scripts/` 沒有差別。binding 寫明這份差異含修補提交與帳本提交,所以我沒有把任何發現直接算成修復造成,都附了兩版對照。

## Findings

**1. 目錄名只認 test/tests 的正則,把常見的測試目錄名擋掉了**

severity: major
blocking: 是
引句:「DIR_TEST_WORD = re.compile(r'(?:(?:^|[._-])(?i:tests?)|(?<=[a-z0-9])Tests?)(?=$|[._-])')」
file: `scripts/test_quality_scan.py`(`DIR_TEST_WORD` 與 `discover` 的 `own = DIR_TEST_WORD.search(...)`,補丁 r2-repair.patch 第 585 至 611 行)

失敗場景:
- 這個正則有兩種匹配方式,都不認「全小寫連在一起」或「大寫字母緊接 Tests」的目錄名。
- 輸入是 `Acme.UITests`、`MyAppUITests`(Xcode 預設的 UI 測試名)、`APITests`、`XMLTests`、`unittests`、`apitests`、`e2etests`、`TestProject1`。
- 流程走到 `discover`,`own` 為 False。裡面的 `app.ts` 不含 test 字樣,於是不被收集。輸出變成 `no_tests`、rc 2。
- 這正是 ticket ⑤ 要修的症狀(「C# 測試專案目錄回沒有測試」),在這幾種常見命名上又出現。
- 單元測試 `test_dir_name_needs_test_word_not_letters` 的 hit 清單只有 5 個名字,沒有這些,所以抓不到。

歸因:有證據的修復回歸。

兩版查證(`tqs_before.py` 取自 d612ad0,`tqs_after.py` 取自 467985a,各對 `case/<名>/app.ts` 跑 `--json` 看 inputs 的 status):

| 目錄名 | 修前 | 修後 |
|---|---|---|
| APITests | unsupported | no_tests |
| MyAppUITests | unsupported | no_tests |
| Acme.UITests | unsupported | no_tests |
| unittests | unsupported | no_tests |
| apitests | unsupported | no_tests |
| TestProject1 | unsupported | no_tests |
| XMLTests | unsupported | no_tests |
| e2etests | unsupported | no_tests |
| OrderTests | unsupported | unsupported |
| Acme.API.Tests | unsupported | unsupported |
| ViewModelTests | unsupported | unsupported |
| Tests.Unit | unsupported | unsupported |
| __tests__ | unsupported | unsupported |
| IntegrationTest | unsupported | unsupported |

修前這幾個名字的檔都有被列出,不是「沒有測試」。這個錯誤是明講「沒有測試」並回 rc 2,不是被說成乾淨。

**2. dotnet-sarif 的暫存目錄,在命令逾時或被中斷時仍會漏刪**

severity: major
blocking: 是
引句:「dn_tmp = _dotnet_child_tmp(["dotnet"])   # 自己開的 dotnet build 也給它自己的暫存目錄、跑完整個刪(外層命令字面是 dotnet-sarif,認不到)」
file: `scripts/lumos`(`cmd_dotnet_sarif`,r2-repair.patch 第 1315 至 1345 行;整專案命令在 `_lint_project_run_one` 以 `_kill_run` 啟動)

失敗場景:
- 新增告警閘的整專案命令是 `lumos dotnet-sarif ...`,由 `_kill_run` 啟動。
- 逾時,或第一個中斷訊號,會讓 `_kill_run` 用 `_kill_proc_group` 對整個程序群組 SIGKILL。
- dotnet-sarif 自己的 finally 不會跑,它開的 `lumos-dotnet-tmp-*` 就留在系統暫存區。
- 這和修補的宣稱不符。修補的測試註解說「這支轉接指令本身沒有逾時,中斷是它唯一的不正常出口」,但實際上外層逾時就是一條。測試只用 `subprocess.run` 丟 `KeyboardInterrupt` 模擬,沒走這條路。

歸因:有證據的原有漏查。修前修後兩版結果一樣。

查證:假 `dotnet` 放進 PATH 且睡 30 秒,`TMPDIR` 指到私有目錄,執行:
`_kill_run("( python3.14 <lumos> dotnet-sarif --project App.sln --out-dir <out> ) </dev/null", cwd, 4, nowatch=False)`
- 修後版(467985a):回 `(None, True)`,私有 `TMPDIR` 留下 `lumos-dotnet-tmp-eaf8x6vm`。
- 修前版(d612ad0):同樣回 `(None, True)`,留下 `lumos-dotnet-tmp-47v8w2t2`。

**3. 證據包第二個中斷訊號強制結束時,借用暫存目錄先刪、程序後殺**

severity: minor
blocking: 否
引句:「_LINT_WT_REG["borrowed_dirs"].add(tmp)」
file: `scripts/lumos`(`_evidence_pack_on_force`,約第 85855 行;`_situation_rule_force_exit`,約第 90483 行)

失敗場景:
- 證據包裡的 lint-new 整專案命令用 `_kill_run` 開 dotnet,專屬暫存目錄現在登記在 `borrowed_dirs`。
- 第二個訊號時,`on_force` 先 `_lint_wt_reap_borrowed` 刪暫存目錄,然後才輪到 `_KILL_RUN_LIVE` 殺程序。
- 這顛倒了 `_lint_wt_reap` 自己寫明的「先收工具、再刪暫存」順序。
- 這兩個動作之間,還活著的 dotnet 可能把目錄重新建出來(.NET 的 `CreateDirectory` 會補建上層)。
- 未能重現:時間窗是毫秒級,我沒法穩定造出來。

歸因:有證據的修復回歸。`borrowed_dirs` 登記是這次補丁新增的,登記表原本只放秘密掃描的目錄。兩版對照:修前版不登記,所以沒有這個順序問題。

## 修補配對案例結果

**repair(修了什麼):**

| 項目 | 結果 |
|---|---|
| `t_dotnet_child_tmpdir_cleaned_on_abort` | 26 條全過 |
| `t_lintcheck_undeclared_say_shared` | 過 |
| `test_test_quality_scan.py` | 36 個全過,含 `test_dir_name_needs_test_word_not_letters` |
| 逾時、開程序丟例外、中斷、工作樹模式收 SIGTERM | 測試都通過。我讀過 `_lint_wt_on_term` 先收程序再刪 `borrowed_dirs`,與測試一致 |
| 目錄名 latest-web、contest、attest、testdata | 判為非測試目錄 |
| lint-check 與放行小結「沒宣告」那句 | 共用同一個常數 `_LINT_UNDECLARED_SAY`。repo 內沒有其他地方讀取這句原文 |

**preserve(沒壞什麼):**
- OrderTests、Order.Tests、tests、UnitTest、e2e-tests、`__tests__` 都仍被認出。我另外驗證了 Acme.API.Tests、ViewModelTests、Tests.Unit、IntegrationTest 也仍被認出。
- 上層目錄名不影響底下目錄(單元測試的 `latest/Src`、`Billing.Tests/Src` 兩例通過)。
- 副檔名規則:Python 的 `own` 判斷與舊邏輯等價,非 Python 的行為除了第 1 條的正則差異外相同。
- 用 .NET 9 實跑 `_kill_run("dotnet build")`:rc 0,私有 `TMPDIR` 跑完是空的,沒有殘留的編譯伺服器程序。
- 非工作樹模式:`_LINT_WT_REG is None` 時 `_dotnet_child_tmp` 與 `_dotnet_child_tmp_drop` 行為與修前相同。
- 檔名慣例 `foo.test.ts`、`FooTest.kt` 沒有改動,我也沒有另外驗證。

## 三問

- **①原問題的修復效果有何行為證據?** 假 dotnet 與 .NET 9 實跑,正常路徑和被測試覆蓋的逾時、開不了程序、SIGTERM 路徑都乾淨。但 dotnet-sarif 在外層逾時的路徑沒有清乾淨(第 2 條)。
- **②修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** `_kill_run`、`_lint_run_and_parse` 的正常與錯誤路徑成立。相鄰的「被外層 SIGKILL 的 dotnet-sarif」路徑不成立(第 2 條)。證據包的強制結束順序有顧慮(第 3 條)。
- **③新發現的同一案例在修前、修後各是什麼結果?** 第 1 條修前列出、修後 `no_tests`。第 2 條兩版都留下目錄。第 3 條修前不登記、修後登記,未能重現。

## 其他範圍

- 範圍 ③ 的 `--capped`:我讀過程式,硬性段落的 `warn` 預設 `cap=None`,不會被截斷。掛鉤用 grep 探旗標,舊版 lumos 會略過。沒有發現問題。
- 範圍 ④ 的 `_lint_project_build_fail` 與 `_lint_project_uncovered` 重構:邏輯與原版等價,我只讀過沒有實跑,沒有發現問題。
- pitfalls manifest 我沒有讀。r1-manifest.json 只有 1 行,我沒打開,所以那個鏡頭沒做。
- 圖譜鏡頭裡的殘留問答那一題:派工詞說殘留索引算不出來,我沒有翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,沒有查證。
- 未讀 03-寫回圖譜.md 〈實作測試品質〉。

我的暫存目錄已用字面指令 `rm -rf /tmp/lumos-seat-work/code-CSharp問題單輸出批/正確性-sonnet-r2` 刪除。

總結:整份最高等級 major