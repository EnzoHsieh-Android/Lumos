severity: minor

## 結論

我主審測試包。13 支 `t_cs_gate_*` 在 HEAD `7c46de2ee` 全綠,`python3.14 scripts/test_lumos.py -k t_cs_gate` 跑出 212 passed、0 failed。我沒找到會做出錯行為的問題。

我另外用 `_csg_case` 加 `_csg_verdict` 寫探針,在臨時目錄跑過下面幾件事:

- 同一條 cross error 在改動前 1 條、現在 2 條(不同行)時,判定是 blocked,只多算 1 條。
- 位置寫在被掃的 `Lib/Foo.cs` 上、兩邊都有的 error,判定是 clean。
- error 訊息裡內嵌的行號在兩版不同,會算新增。這是刻意寧可多擋的行為,不報。
- `_lint_show_item` 與 `_lint_show` 對中文、emoji、é、反斜線、引號、`%s`、`{x}` 原樣印出;tab、CR、LF、零寬字元會轉成 `\uXXXX`。正常的中文與路徑沒被印壞。

## g1 取 error 的身分是否算重複次數,沒有專屬測試

severity: minor
blocking: 否
引句:「check("S13 沒改的乙檔在現在那邊多一條 error:擋下、新增 1 條、檔是 Lib/Bar.cs"」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:47919`

- **缺口**:`_lint_new_diff_claims(pr["xbase"], pr["xhead"], {}, {})` 是 error 抵掉改動前的核心。13 支測試只驗「改動前有 1 條、現在有 1 條」(抵掉)與「改動前 0 條、現在 1 條」(新增),沒驗「同一身分(規則、檔、訊息)改動前 1 條、現在 2 條」。
- **探針結果**:我在修後版跑這個案例,結果正確(blocked,只多算 1 條)。
- **風險**:如果有人把 xnew 改成純集合差,所有 `t_cs_gate_*` 都不會紅。身分相同的第二條真 error 會被改動前那一條抵掉。這裡也不是靠 `_lint_new_diff_claims` 的共用測試兜住,因為我沒看到它對無檔案內容(`{}`)的身分有專屬案例。
- **建議**:在 `t_cs_gate_project_error_unified` 補一例:`base={"extra":[err]}, head={"extra":[err, dict(err, line=5)]}`,預期新增 1 條。
- **歸因**:未判定。修前版沒有統一規則,連帶 error 的行為本來就不同,所以不能算修復造成的回歸。

## 三問

**①原問題的修復效果有何行為證據?**
- **claim**:連帶的編譯 error(落在別的副檔名的檔、沒有位置、空樹起點、改動前零報告、不掃的測試檔)現在都算新增。
- **input**:`_csg_case` 配 `head={"extra":[page|nl|terr]}`,涵蓋清單有或沒有。
- **expected**:blocked,新增 1 條。
- **case_source**:`t_cs_gate_project_error_unified`、`t_cs_gate_project_locless_errors`、`t_cs_gate_project_cross_file_errors`(以及這幾支測試下的各個案例)。
- **after**:全綠。
- **before**:我沒跑修前版(未驗)。理由是修前版沒有這套假工具與新的 `_lint_sarif_text` 參數,整份測試放不上去,所以只列修後行為證據。
- **comparison / attribution**:只見修後通過,不能證明修前會紅,歸因未判定。

**②修補處的正常、錯誤與相鄰路徑是否仍成立?**
- 正常路徑:兩邊都有的 error 不算新增(`MSB3073` 帶各自取出樹的絕對路徑也一樣),兩邊都有的被掃檔 error 判 clean。
- 錯誤路徑:改名(含 `.cs` 改成 `.txt`、不掃的檔改名)對回舊路徑後不誤判。
- 相鄰的檔案命令路徑:`_lint_sarif_claims(doc, "/r")` 不帶 `locless` 時,訊息原樣(`bad /r/a.sh here`),沒被 `_lint_sarif_text` 改到。1.0 版字串訊息照取。
- 以上都有測試斷言且全綠;我另外親跑了一個案例做佐證。

**③新發現的同一案例,修前、修後各是什麼結果?**
- g1 的案例只有修後結果:blocked,新增 1 條。
- 修前:未驗。

## 未驗範圍

- 修前版整套 repair 與 preserve 對照。
- 逐道改壞實驗:我只做了乘次數這一個探針,沒對 13 支測試逐一改壞。
- 假工具與真 dotnet 報告的形狀:我讀了假工具的 BOM、百分號編碼 URI、1.0 版 `resultFile`,形狀看起來合理。沒有對照實機驗收文件逐項核對。

我已刪除 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/通才-sonnet`,沒碰 `lumos-csharp-port` 內的任何檔。
