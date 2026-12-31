# r1 收貨紀錄(2026-12-31,七席)

被審版本 410d2eac9。七席報告從逐字稿原樣存檔;引句都錨在快照上,引的檔案與行號都存在。
邊界席分到第 2 包,有一句引的是第 3 包或第 1 包裡的守門測試檔(它自己開檔讀的),所以它那筆帳的快照與行數填整份,不是那一包。
編號:正確性 F1–F2 記 c1–c2,邊界 F1–F5 記 b1–b5,整合 F1–F5 記 i1–i5,通才 F1–F5 記 g1–g5,資安 F1–F2 記 s1–s2,資源 F1–F3 記 r1–r3,架構對齊 F1–F5 記 a1–a5。

## 重現表

重現方法「新測試跑舊版」:把補好的測試檔放到 410d2eac9 的乾淨工作樹跑,斷言紅的那一條寫在表裡;同一支在修補後的版本是綠的。

| 編號 | 原報 | 重現 | 怎麼試的 | 去向 |
|---|---|---|---|---|
| c1 | major | HIT | 新測試跑舊版:t_dotnet_checks_scope_edges「專案都在子模組裡是沒查到」rc=0 | 折 |
| c2 | major | HIT | 真 .NET:測試專案編兩個框架、固定檔名時印 Overwriting results file,紅的那份不見;新測試跑舊版:t_dotnet_checks_every_framework 紅 3 條 | 折 |
| b1 | major | HIT | 真 .NET、新測試跑舊版:t_guard_tests_catch「印出來的每一個名字都放得掉,泛型的也是」紅 | 折 |
| b2 | minor | HIT | 同 c2 那支的「測試指令說沒過」一條 | 折 |
| b3 | minor | HIT | 真 .NET、新測試跑舊版:`List<double> Fees` 不在列出的名單裡 | 折 |
| b4 | minor | HIT | 新測試跑舊版:t_guard_waiver_named 用路徑當鑰匙不收;讀碼確認舊鑰匙只取檔名 | 折 |
| b5 | minor | HIT | 讀碼:整條放行那一支沒收到期日參數;t_dotnet_gate_budget_and_errors 末段 | 折 |
| i1 | major | HIT | 新測試跑舊版:t_newproj_ci_has_vuln_and_probe「沒有雲端檔:寫出來的含那兩步」 | 折 |
| i2 | minor | HIT | 新測試跑舊版:t_starter_never_half「再跑一次:講兩道檢查已經開著」 | 折 |
| i3 | minor | HIT | 真 .NET 的 `dotnet new gitignore` 寫的是 [Bb]in/;新測試跑舊版:「官方範本的寫法算有」 | 折 |
| i4 | minor | HIT | 開檔看:指令參考的開關表沒有這兩列 | 折 |
| i5 | minor | HIT | 開檔看:README 沒寫要先裝工具 | 折 |
| g1 | major | HIT | 新測試跑舊版:t_starter_never_half 三種自己的設定檔都照寫 | 折 |
| g2 | major | HIT | 開檔看:雲端沒有任何一步設那個環境變數 | 折 |
| g3 | minor | HIT | 同 i2 | 折 |
| g4 | minor | HIT | 同 i3 | 折 |
| g5 | minor | HIT | 開檔看:13 對 15 | 折 |
| s1 | minor | HIT | 新測試跑舊版:外面的資料夾多出 Probe.cs、Probe.csproj | 折 |
| s2 | minor | HIT | 真 .NET、新測試跑舊版:印的是 `api:公開:GET /list`,沒有專案 | 折 |
| r1 | minor | HIT | 席位有實跑輸出;讀碼確認第二個訊號直接結束程序 | 放行 |
| r2 | minor | HIT | 新測試跑舊版:沒有上限這個常數 | 折 |
| r3 | minor | HIT | 新測試跑舊版:「排在前面的慢專案吃不掉守門測試的時間」rc=3 | 折 |
| a1 | minor | HIT | 讀碼確認;t_dotnet_gate_budget_and_errors 的「內部錯誤也記一筆」 | 折 |
| a2 | minor | HIT | 新測試跑舊版:「雲端不受那個短上限影響」rc=1 | 折 |
| a3 | minor | HIT | 讀碼確認 | 折 |
| a4 | minor | HIT | 讀碼確認 | 折 |
| a5 | minor | HIT | 讀碼確認 | 放行 |

放行理由:
- r1:強制結束時不收暫存是共用的跑法(守門合約那邊同一支),第一次中斷就會收乾淨;只有連按兩次才留,系統會清暫存資料夾。要改得改共用函式,不在這次範圍。
- a5:起點檢查會看版本庫裡每一個專案檔,`vendor` 底下的也算。這裡用寬鬆的清單,會變成「說沒有專案檔、寫了起點、第一次推送卻被那個專案擋下」。兩份清單問的是不同的事。

沒有全照席位說法做的:
- a3 另提「提醒讀工作目錄、判定讀被推那一版」:照舊。提醒的用處是叫人去看還沒看過的放行,還沒提交的也該叫。
- a4 的日期字串轉日期沒有合併:既有那支多一道年份範圍,用途是資安例外;這支只比今天。
- 架構席「不計」的那條(dotnet 的叫法):守門與合約測試跑 dotnet 就是這樣叫,不動。

## 依根因分組

| 組 | 根因 | 發現 |
|---|---|---|
| G1 | 「看不到」被當成「沒有」或「通過」 | c1 c2 b2 |
| G2 | 放行的名字對不回去,或一把鑰匙開兩道門 | b1 b4 s2 b5 |
| G3 | 起始檔在專案自己有設定時的行為 | g1 i1 i2 g3 i3 g4 |
| G4 | 資源:時間分配、輸出上限、寫到外面 | r2 r3 a2 s1 |
| G5 | 金額只看單一數字 | b3 |
| G6 | 真的 .NET 只在本機驗過 | g2 |
| G7 | 跟鄰居閘的寫法不同 | a1 a3 a4 |
| G8 | 文件 | i4 i5 g5 |

## 先查世界

- G1 PRIOR-ART: 測試工具自己的問題單就在講這件事:指定結果檔名時,多框架的後一份蓋掉前一份;官方的處理是印警告並建議不指定或改用前綴。採用不指定。https://github.com/microsoft/vstest/issues/880 、https://github.com/microsoft/vstest/pull/1877 。子模組:git 自己的測試把「新工作樹加好就有子模組內容」標成預期失敗,所以隔離工作樹裡看不到是常態,只能講沒查到。https://sources.debian.org/src/git/1%3A2.53.0-1/t/t2405-worktree-submodule.sh
- G2 PRIOR-ART: C# 官方的識別字串用「型別名加反引號加參數個數」表示泛型,不帶實際型別,照用。https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/xmldoc/ 。微軟的相容性檢查在放行檔裡除了目標成員還寫是哪一份組件,所以端點前面也帶專案。https://learn.microsoft.com/en-us/dotnet/fundamentals/apicompat/diagnostic-ids
- G3 PRIOR-ART: 查了產生器遇到既有設定檔時怎麼做(eslint 初始化、`dotnet new`),沒有找到官方講「既有設定少東西」要怎麼辦的文件,只看到有的工具拒絕蓋、有的直接蓋。沿用我們「要嘛全寫、要嘛不寫並講明」的既有做法。
- G4 PRIOR-ART: 可預測的暫存名字會被人先放一個捷徑;建議用會產生隨機名字的函式。採用。https://security.openstack.org/guidelines/dg_using-temporary-files-securely.html
- G5、G6、G7、G8:沒有另外查;G5 是同一支函式漏拆一層,G6 是把既有測試接上雲端,G7 改成跟鄰居同一支函式,G8 是文件漏寫。

## 機檢標記

機檢:exit-code 正確性-sonnet#F2,邊界-sonnet#F2
機檢:name-collision 邊界-sonnet#F4,資安-sonnet#F2
機檢:path-boundary 資安-sonnet#F1
機檢:substring-match 整合-sonnet#F3,通才-sonnet#F4
機檢:test-gap 通才-sonnet#F2
機檢:dup-impl 架構對齊-sonnet#F3,架構對齊-sonnet#F4
