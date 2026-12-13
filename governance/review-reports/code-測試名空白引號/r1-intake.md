# code-測試名空白引號 r1 收貨紀錄

範圍:b5b9207ce59a481174956b6db9fdd932f3379f2a..3fd609771cd957dac209fcc9c8d7cffcc20d0b4f,快照 r1-snapshot.patch 390 行(sha256 6a7eafc0c2d56a6baf98d2283162289401c409beb878399d815ac57cd9a848cd)。
分級:standard(pitfalls --diff),派一位正確性審查員加一席架構對齊,兩席都是 sonnet。

## 收貨檢查

- 兩份報告都在同輪全部交回後才寫進卷證;`ls` 確認四份檔都在。
- 正確性席第一次交件末行是英文總結,report-normalize 判不合規,退回該席重交(只改末行措辭),照重交版存檔;編排者沒改它的報告。
- quote-check:正確性席引句全錨定;架構對齊席 3 句裡 2 句不在快照(它自己標成審材外,引的是這次沒改到的既有程式碼)。那兩件事編排者在工作樹機械重現都成立(見下表),採信。
- refcheck 全 ok;seat-check 只有觀測提醒。
- 兩席都沒有動 git。

## 發現與處置

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| z1 | 正確性-sonnet | minor:佔位符前緊接反斜線(`\{method}`)時,掃描器把反斜線連同下一個字元吃掉,佔位符不再代換,字面 `{method}` 留在指令裡;舊的整串取代會換掉 | HIT:`_run_cmd_expand("x --tests \\{method}", "aCase")` 回 `x --tests \{method}` | 折:反斜線後面緊接佔位符時只輸出反斜線、讓佔位符照常代換;補案例 ⑥(改之前紅) |
| j1 | 架構對齊-sonnet | minor:`_cmd_arg_quote` 說明仍寫 {method} 共用它,實際 POSIX 已改走新函式;`_run_cmd_expand` 說明也還寫「照舊用 shell 引號」 | HIT:讀兩支函式的說明字串 | 折:兩處說明改寫成 POSIX 照引號狀態、Windows 用 `_cmd_arg_quote` |
| j2 | 架構對齊-sonnet | minor:合併指令那邊 `_choice_merge_shape` 用引號奇偶數判成對,跟新寫的引號狀態掃描並存兩套判法 | HIT:兩支都在 | 放行:兩者職責不同——`_choice_merge_shape` 只決定「這條指令能不能安全合併」,判得比真殼層嚴只會多擋(退回逐支跑)、不會漏放;改成共用掃描器要動合併判定的所有既有案例,超出這次修補範圍 |
| j3 | 架構對齊-sonnet | minor:`{python}` 仍一律包 shlex 引號,樣板寫 `'{python}'` 時跟原本 {method} 同一種兩層引號抵消 | HIT:直譯器路徑換成 `/opt/my py/python3`、樣板 `'{python}'`,殼層切成兩個參數 | 折:POSIX 上 `{python}` 也走引號狀態掃描;補案例 ⑦(單引號、雙引號、不加引號三種寫法,改之前紅) |

本輪沒有 major,原報 minor 依規可放行;j2 放行附理由。

## 先查世界

PRIOR-ART: 查 POSIX 殼層引號規格(Shell Command Language 2.2 Quoting)https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html ——單引號內沒有任何跳脫、雙引號內只有 \ " $ ` 與換行受反斜線影響、引號外反斜線保留下一個字元的字面值。採用:掃描器的三種狀態與跳脫規則照這一節;z1 的修法只改「反斜線後緊接佔位符」這一種,佔位符本來就不是殼層字元,讓它照常代換等於維持舊的整串取代行為。
PRIOR-ART: Python 標準庫 shlex.quote 文件 https://docs.python.org/3/library/shlex.html#shlex.quote ——只保證「產出的字串在引號外是一個參數」,沒處理已在引號裡的情形;這正是兩層引號抵消的根因,所以引號外照舊用它,引號裡改用規格的跳脫寫法。j3 套同一條規則到 {python}。
PRIOR-ART: j2 不改:同類工具(例如 Python shlex.split 的 posix 模式)判成對時本來就有比真殼層嚴的情形,作為「能不能合併」的保守判斷可接受;不採共用掃描器,理由見上表。
