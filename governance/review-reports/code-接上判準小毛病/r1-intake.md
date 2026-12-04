# code-接上判準小毛病 r1 收貨紀錄

範圍:ae80b1b949d1acf0a1c54b33165879ebc7adfa94..ffe59f32017feb17aa76eca8dae6e707eedabfe3(凍結 r1-snapshot.patch,sha256 b97c11f38c74cb3fa380af93edc1cdfb2a7378b4648c417e9492d539e71452a3,1142 行)。tier standard:正確性-sonnet(載體)+ 架構對齊-sonnet。外家席未派,結論為單家族視角。

派審前編排者自我變異(臨時複本,10 處改壞全數翻紅):_git_line 去全部換行/不去換行、判準拿掉 scripts/hooks、enforcement 不包 OSError、init/install 提示/_kill_plat_top/_wt_changed_nofilter/bootstrap 取根改回 strip 或 rstrip、開場提醒拿掉「掛鉤」。同時發現新測試前置斷言在 macOS 恆紅(/var 是 /private/var 的捷徑),先修並提交 ffe59f320,再凍結本輪材料。

收貨檢查:兩份報告由逐字稿原樣存;正確性席末行原寫成 severity 字樣的總結,退回該席只改那一行後重交。quote-check:正確性席 3/3 錨定;架構對齊席 4 句引自凍結快照外的既有行(未改動的程式),錨不到,改以 refcheck 機械重現(全部 ok),見下表。seat-check 只觀測。席位未動 repo(git status、reflog 核對)。

## 重現表

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| 正1 | 正確性-sonnet | major(F1) | HIT:`-k verbatim` 修前 1 紅(r1-repro.txt) | 折入 |
| 正2 | 正確性-sonnet | minor(F2) | HIT:refcheck 四支掛鉤取根行 ok | 放行,延後 |
| 正3 | 正確性-sonnet | minor(F3) | HIT:讀守衛原文,正則只認 strip/rstrip、雙引號字面、8 行 | 放行,延後 |
| 架1 | 架構對齊-sonnet | minor(A1) | HIT:refcheck scripts/lumos:41320 ok | 放行,延後 |
| 架2 | 架構對齊-sonnet | minor(A2) | HIT:refcheck scripts/lumos:45079、76454 ok | 放行,延後 |
| 架3 | 架構對齊-sonnet | minor(A3) | HIT:refcheck 四支掛鉤 ok(同正2) | 放行,延後 |

重現不到(refuted):無。

## 先查世界

- 組 G1(正1:逐字複本只改一份):PRIOR-ART:查「test that two copies of a function stay identical / vendored duplicate drift」。Adam Johnson〈Python: Diffing unit tests to keep a copy-pasted code in sync〉用 inspect.getsource 比對兩份原始碼(https://adamj.eu/tech/2024/04/26/python-diffing-unit-test/);Mozilla verify-vendored-library.py 重跑 vendoring 比對複本(https://searchfox.org/firefox-main/source/taskcluster/scripts/misc/verify-vendored-library.py)。本專案已有同形守衛 t_lwt_r3_nofilter_verbatim(ast.get_source_segment 比全文)。採用:修法是讓兩份回到一致,不動守衛;兩份一起改寫會擴到掛鉤檔(人交代不擴範圍),所以選還原主程式那兩行(原本就只去一個換行,語意與 _git_line 相同)。

## 出處清單(G1:同一說法的全部出處)

- 程式:scripts/lumos `_wt_changed_nofilter` 兩行(還原);scripts/hooks/claude/check-graph-sync.py 同名複本(未動,本來就是手寫只去一個換行)。
- `_git_line` docstring「全檔取 git 根一律過這支」→ 改為 scripts/lumos 範圍並寫明 _wt_changed_nofilter 例外。
- `_git_toplevel` docstring 已寫明 _wt_changed_nofilter 是逐字複本、自己取根(不用改)。
- Issues/接上判準與取git根的剩餘小毛病〈修法〉列了「收工找改動」改走 _git_line → 改成例外說明。
- Systems/lumos-cli-lifecycle 的 PITFALL 行 [修法:全檔取 git 根一律過 _git_line] → 改成 scripts/lumos 範圍加例外。
- 反向案例:取根結構守衛(t_git_toplevel_keeps_dir_name_trailing_newline)對還原後的手寫寫法應放行(無 strip)——實跑 12/12 綠。

## 行為案例(repair / preserve)

- repair:t_lwt_r3_nofilter_verbatim 修前紅、修後綠。
- preserve:t_git_toplevel_keeps_dir_name_trailing_newline(目錄名帶換行五指令行為 + 結構守衛)修前修後皆綠;`-k lwt` 171 條修後綠(收工找改動整族)。

## 放行理由(原報 minor,同輪有 major,逐條指回原條)

- 正2、架3:四支掛鉤檔是獨立複本、匯入不到 _git_line,不在本議題「scripts/lumos 全檔」範圍;人交代修補只修被點名的 major、不擴範圍。延後到 Issues/取git路徑去尾寫法剩餘不一致。
- 架1、架2:--git-common-dir、--git-path、--show-prefix 輸出結尾固定是 .git、狀態檔名或 /,strip 與只去一個換行結果相同,無行為差;寫法統一延後到 Issues/取git路徑去尾寫法剩餘不一致。
- 正3:結構守衛的縫要刻意改寫(splitlines、拖過 8 行)才走得過,不是照抄 strip 的意外;補強延後到 Issues/取git路徑去尾寫法剩餘不一致。

## 歸因

首輪,無上一輪修補,不填 regression-set。
