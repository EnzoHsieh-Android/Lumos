# r2 收貨紀錄(code-CSharp問題單輸出批)

一席:正確性-sonnet(全新席,帶修補鏡頭;固定席筆記由編排者預算後貼進派工詞,因為派工鏡頭這個範圍一次要算約兩分鐘、超過掛鉤 45 秒上限)。引句 3 句錨 2 句:第 3 句把快照裡相鄰兩行接成一句,兩行各自在快照第 732–733 行,編排者讀程式確認問題成立。整輪最高 major,共 3 條。

## 發現與去向

| id | 嚴重度 | 一句 | 歸因 | 去向 | 重現 |
|---|---|---|---|---|---|
| q1 | major | 測試品質掃描的目錄名正則把 APITests、MyAppUITests、unittests、TestProject1 等常見測試目錄判成非測試目錄,回 no_tests | 上一輪修補造成(席位兩版實跑:修前列出、修後 no_tests) | 折入 | HIT:編排者用修後正則跑 APITests/MyAppUITests/Acme.UITests/unittests/TestProject1/e2etests 全回 False,OrderTests 回 True |
| q2 | major | dotnet-sarif 被外層 _kill_run 逾時或中斷時整群組 SIGKILL,它自己開的 lumos-dotnet-tmp-* 留在系統暫存區 | 原有漏查(修前修後同樣留下) | 折入 | HIT:修補者新測試 t_dotnet_child_tmpdir_sarif_outer_timeout 修前紅「外層逾時後私有暫存區不剩 lumos-dotnet-tmp-*」 |
| q3 | minor | 第二個中斷訊號強制結束時,先刪 borrowed_dirs、後收 _KILL_RUN_LIVE 的程序,顛倒「先收工具、再刪暫存」 | 上一輪修補造成(登記 borrowed_dirs 是上一輪新增) | 折入 | HIT:讀 _evidence_pack_on_force 確認先 reap 後由別處殺;修補者新測試修前紅 [('kill','lint-tool'),('reap',None),('kill','kill-run')] |

regression_set:q1、q3。

## 先查世界

- PRIOR-ART:q1 這組(測試目錄判讀)連兩輪出現且本輪 major。查 .NET 怎麼認測試專案:官方以專案檔的 IsTestProject、引用 Microsoft.NET.Test.Sdk 或用 MSTest.Sdk 判(https://learn.microsoft.com/dotnet/core/testing/unit-testing-mstest-sdk 、https://learn.microsoft.com/dotnet/core/testing/unit-testing-platform-integration-dotnet-test );Jest 預設只認 __tests__ 目錄,其他靠檔名(https://archive.jestjs.io/docs/en/configuration )。採用:結構判優先,名字改拆詞當備援;正則字表整個拿掉。
- 方向:要換 — 名字字面判讀連兩輪被新命名打穿,改成以專案宣告為主的結構判(兩個來源同上:.NET 官方以專案屬性判、Jest 以固定目錄與檔名格式判,都不靠任意目錄名子字串)。換形狀屬修法層級,不改功能目標,編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核。
- PRIOR-ART:q2 SIGKILL 不能被接住(https://docs.python.org/3/library/signal.html ),清理只能放外層:外層認得 dotnet-sarif 也給專屬暫存目錄、整棵刪。不採「dotnet-sarif 自己接訊號」。
- PRIOR-ART:q3 比照 repo 內 _lint_wt_reap 自己寫明的「先收工具、再刪暫存」,在共用收尾 _situation_rule_force_exit 裡先收 _KILL_RUN_LIVE。

## 修補自己的驗證

修補提交 d5efa3414。改壞 15 條全紅(紀錄 r2-mutate.txt)。子集:dotnet 98、evidence_pack 332、situation_rule 426、lint_wt 9、secret_scan_sigterm 8、kill_run 12、t_cs_gate 291、test_test_quality_scan.py、test_test_quality_cli 全綠;t_tq_ 553 過 1 紅(S11 規則階段截止時間,靠計時,碰的函式這次沒改,單獨重跑兩次全過,判偶發)。

## 未涵蓋

- 席位自述沒讀 pitfalls manifest、沒查殘留問答、沒讀〈實作測試品質〉;下一輪新席補看。
