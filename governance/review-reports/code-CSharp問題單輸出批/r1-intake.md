# r1 收貨紀錄(code-CSharp問題單輸出批)

三席:正確性-sonnet(整份 snapshot)、測試-sonnet(測試包)、架構對齊-sonnet(程式包)。引句全錨(正確性席對整份 snapshot 核)、行號全對。整輪最高 major。

## 發現與去向

| id | 嚴重度 | 一句 | 原報 | 去向 | 重現 |
|---|---|---|---|---|---|
| p1 | major | dotnet 專屬暫存目錄在逾時、例外路徑的清理沒有測試守,逾時漏刪照綠 | 正確性#1、測試#1 | 折入 | HIT:修補者改壞 N1–N4(逾時分支丟掉目錄、只在正常路徑末尾刪)修前測試照綠,補 t_dotnet_child_tmpdir_cleaned_on_abort 後全紅 |
| p2 | minor | 工作樹模式收到 SIGTERM 時,dotnet 專屬暫存目錄沒登記進處理器的清理清單 | 正確性#2 | 折入 | HIT:修前紅「工作樹模式 SIGTERM:處理器 os._exit 前刪掉專屬暫存目錄」 |
| p3 | minor | 測試品質掃描用子字串找 test,latest-web、contest 這類目錄名被誤判成測試目錄 | 正確性#3、測試#2 | 折入 | HIT:修前紅 miss='latest-web' 回 unsupported 而非 no_tests |
| a1 | minor | 「沒宣告檢查工具」那句在 lint-check 與放行小結各寫一次、說法已分歧,鄰居用具名常數 | 架構對齊#1 | 折入 | HIT:兩處字面不同(「沒有檢查任何東西」對「沒有檢查告警」) |
| a2 | minor | 三個出口建刪專屬暫存目錄的方式不一 | 架構對齊#2 | 放行 | — |
| t3 | minor | 幾支新測試 mkdtemp 後沒 rmtree,每跑留暫存 | 測試#3 | 重現不到 | MISS:測試執行器把每輪的 TMPDIR 設在 gctl-run- 拋棄式根底下(t_isolation 系列 test_lumos.py 約 597 行斷言暫存落在 gctl-run- 下),全綠時整個根刪掉,不會逐輪累積 |

regression_set:不適用(首輪)。

## 先查世界

- PRIOR-ART:p1/p2 Python 程序被訊號直接終止時 finally 不跑、暫存不會被刪,建議裝 SIGTERM 處理器清理(Python bug 追蹤 issue 4928 討論 https://www.python.org/pipermail/python-bugs-list/2016-February/293104.html ;signal 模組文件 https://docs.python.org/3/library/signal.html )。採用:沿用既有處理器與 borrowed_dirs 登記格(同秘密掃描 _ss_tmp_register),不另立機制。
- PRIOR-ART:p3 pytest 預設只認 test_*.py、*_test.py 檔名(https://docs.pytest.org/en/9.0.x/example/pythoncollection.html );.NET 測試專案慣例是 AccountsTests 連寫或 Project.Tests(https://learn.microsoft.com/visualstudio/test/unit-test-basics 、https://www.ssw.com.au/rules/follow-naming-conventions-for-tests-and-test-projects )。採用:目錄名只認 test/tests 這個詞(分隔符邊界或駝峰邊界),只看給的那一層。
- PRIOR-ART:a1 沿用 repo 內 _LINT_NEW_CLI_NO_CONFIG 的具名常數慣例,沒查外部。

## 修補自己的驗證

修補提交 4fad2ed08。改壞 16 條全紅(N1–N16,紀錄在修補者交回的改壞表)。子集:dotnet 95、lintcheck 35、code_loop 124、t_tq_ 554、lint_wt 9、lint_new_worktree 110、evidence_pack 330、secret_scan_sigterm 8、honest 117、t_cs_gate 291 全綠。

## 放行理由

- a2:三個出口的呼叫形狀本來就不同(同步跑完刪、等非同步程序結束才刪、整專案命令經 _kill_run),共用的是建與登記的兩支函式 _dotnet_child_tmp/_dotnet_child_tmp_drop,刪的時機跟著各出口的生命週期走;硬統一會把非同步那處改成同步。不修。

## 已知未修(範圍外)

- 修補者回報:工作樹模式的 SIGTERM 處理器不收 _KILL_RUN_LIVE 裡的程序,整專案命令被中止時建置程序可能留在背景(目錄已會刪)。原有問題,不在這批問題單範圍。
