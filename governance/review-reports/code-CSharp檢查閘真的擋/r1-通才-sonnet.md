severity: major

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/91f5805463d4f0ad404a1141bec60c67f1a37be6993081827b31d67249d30323.json.warming` 已不存在，我沒有刪任何鎖。圖譜鏡頭：派工詞標記後沒有附固定席筆記（hook 寫「這次沒附固定席節點」），所以沒有節點可逐條判。

我跑了 `python3.14 scripts/test_lumos.py -k cs_gate`，145 項全過。我也把 `scripts/` 複製到臨時目錄做了兩組改壞實驗，原 repo 沒動，臨時目錄已用字面指令刪掉。

## g1 涵蓋清單「取聯集」沒有被任何測試釘住
severity: major
blocking: 是
引句:「S3 兩條命令、只被其中一條的清單列到:算有涵蓋、新告警照擋」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:47765`（`_lint_project_cov_union` 的 `return set().union(*sets) if sets else None`）
失敗場景：
- 這支測試宣告兩條命令。cmd1 涵蓋 `Backend/A.cs`，cmd2 涵蓋 `Other/O.cs`，被改的檔 `Backend/A.cs` 剛好在排第一的 cmd1 的清單裡。
- 把聯集改成只取第一條命令的清單，這支測試仍綠，因為被改的檔本來就在第一條的清單裡。
- 真正會出錯的情況是被改的檔只在第二條命令的清單裡。改壞後它會被判成「沒檢查到」，新增告警不擋，狀態變成 not-checked。
- 計劃 S3 與測試檔的說明都寫了「多條命令取聯集」，但 145 項裡沒有任何一項會因此變紅。作者自報 52 道改壞裡 51 道紅，這一道在那 51 道裡沒有被抓到。

重現：在 `scripts/lumos` 複本裡把 `return set().union(*sets) if sets else None` 改成 `return set(sets[0]) if sets else None`，跑 `python3.14 scripts/test_lumos.py -k cs_gate`，結果 `145 passed, 0 failed`。
修法建議：加一組被改的檔只出現在第二條命令清單裡的案例。

## g2 轉接指令的「注入檔消毒」與「固定參數」只用子字串比對，改壞照綠
severity: major
blocking: 是
引句:「S7 注入檔裡的專案名經過正則消毒」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`（`_DOTNET_SARIF_TARGETS` 的 `Regex::Replace('$(MSBuildProjectName)', '[^A-Za-z0-9_.-]', '_')`；`cmd_dotnet_sarif` 組 `argv` 的那一行）
失敗場景：
- 斷言只檢查注入檔文字裡有沒有 `"Regex"`、`"Replace"`、`"MSBuildProjectName"` 三個字串，不看正規式內容。
- 把字元類改成永遠比不到任何字元，消毒等於失效，三個子字串還在，測試照綠。
- 實際後果：專案名含逗號（例如 `Foo,Bar.csproj`）時，ErrorLog 路徑會被編譯器從逗號切開，那個專案沒有報告。
- 測試檔的說明把「注入檔少消毒那段」列為翻紅釘，只有整段刪掉才紅，不是在釘消毒行為本身。
- 實機驗收文件也寫明只驗了一個專案，沒有驗特殊專案名。
- 同一支測試的 `want` 只用 `in argv` 檢查成員。實作多帶的 `-v q` 沒被釘住，拿掉它也綠。

重現：在複本裡把 `[^A-Za-z0-9_.-]` 改成 `[^A-Za-z0-9_.-]x{999}`，並從 `argv` 拿掉 `"-v", "q"`，跑 `python3.14 scripts/test_lumos.py -k cs_gate_dotnet_sarif_bridge`，結果 `11 passed, 0 failed`。
修法建議：至少斷言注入檔裡的字元類字面值。更好的做法是用同一條正規式對 `A,B;C%D` 之類的名字實跑 `re.sub`。

## g3 假建置工具不經過 URI 百分號編碼，URI 解碼路徑沒被這包測試走到
severity: minor
blocking: 否
引句:「r = {"ruleId": rule, "message": {"text": msg},」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:`（`_lint_rel_to_root`，約在 `_lint_sarif_claims` 之前）
失敗場景：
- `_CSG_FAKE` 用 `"file://" + ab` 直接拼原始路徑，沒做百分號編碼。真的 csc 會把空白寫成 `%20`、`%` 寫成 `%25`。
- S3 的 `a%20b.cs` 案例該檔沒有任何告警，只驗涵蓋清單（一般路徑、不解碼）這一邊。
- 所以「檔名含 `%` 或空白時報告 URI 解碼後要對得回涵蓋清單的路徑」這條沒有用整專案路徑驗到。
- 這包測試的 `a%20b.cs` 案例若給它一條告警，假工具寫出的 URI 解碼後會變成 `a b.cs`，對不上，反而是假工具自己的形狀不對。

## g4 沒掃的檔改名時，只有「有涵蓋清單」那一邊守住
severity: minor
blocking: 否
引句:「S13 沒掃的檔改了名、那條 error 改動前就有:新路徑不在改動前的清單,不比、不算新增」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`（`_lint_project_cross` 內 `_comparable` 的 `cov_h is None or cov_b is None` 分支）
失敗場景：
- 改名對照 `now2old` 只收會掃的檔，沒掃的測試檔改名後在改動前找不到舊路徑。
- 涵蓋清單存在時由清單把它擋掉，測試只釘這一邊。
- 若報告沒帶 `.covered`（例如自寫的整專案命令），`_comparable` 退到「兩邊都有報告就比」，改名測試檔上本來就有的 error 會被當成新增而擋下。
- 這是計劃已知的「新增或改名的沒掃檔不比」只在有清單時成立，另一半沒有測試，也沒有文件講明。
- 實際代價只在「報告沒帶清單、又改名一支本來就編不過的測試檔」時出現，所以不升級。

## 其他角度與作者三項宣稱
- 作者宣稱 (a)（宣告檔有任何格式問題就整支不跑）：`_lint_project_load` 的實作與 `t_cs_gate_project_decl_validate`、`t_cs_gate_project_budget_and_failures` 的對應斷言一致，我沒找到反例。
- 作者宣稱 (b)（連帶編譯錯誤涵蓋所有沒掃的檔）：實作與 `t_cs_gate_project_cross_file_errors` 一致，測試資料夾那一例有釘住。
- 作者宣稱的第 52 道等價改壞：我沒有獨立重做這一道，不下判斷。
- 時序型的中斷測試 `t_cs_gate_project_interrupt_cleanup`：治理帳那條斷言並不空轉。測試 repo 有 `docs/`，`_gate_event` 會寫帳，我實跑看到帳確實為空，所以該斷言有效。
- `git diff` 範圍內的 `_lint_new_changed_files` 重構：R/C/A/M/D 各分支與舊碼等價，沒看到被刪掉的行為。
