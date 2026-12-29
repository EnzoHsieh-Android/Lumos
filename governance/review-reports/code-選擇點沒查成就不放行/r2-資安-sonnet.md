severity: clean

沒有找到能被利用的洞,這次修補沒有新增或放大資安面,所以不列發現。

**複看三問**(修前 74c41332、修後 6477181f;實驗是把兩版主程式載成模組直接呼叫)

①原問題有沒有修好(只列我跑過的)

| 組 | 輸入 | 修前 | 修後 |
|---|---|---|---|
| G2 | 臨時 repo 加子模組指標 `Sub.kt`、檔名非 UTF-8 的 `bad\xff.kt`、一般的 `Ok.kt`,叫 `_kt_sit_hunks` | 三支都列,含子模組 | 只列 `Ok.kt` 與 `bad\xff.kt` |
| G2 | 同一 repo 叫 `_choice_push_entries` | 非 UTF-8 那支沒標原因 | 標「檔名不是 UTF-8,記不進帳;改檔名」,`Ok.kt` 照常 |
| G3 | 連到版本庫外、裡面有 `FooTest.kt` 的資料夾連結,叫 `read_outside` | 整棵讀,抓到 `secretCase` | 不讀,記進 `unread` |
| G5 | 平台名帶 ESC、root 不存在,叫 `load_platforms` | 警告含原始 ESC | 已跳脫 |
| G7 | 遠端已有舊 `Old.kt`,新分支只加文件,跑新版備用判斷那條 `git log` | 依程式碼是從空樹比,會列出舊檔(沒實跑) | 輸出 0 位元組;再提交 `New.kt` 後列出 `New.kt` |

G7 只跑了掛鉤裡那條 git 指令,沒跑整支掛鉤。G1、G3 的 60 秒共用時限、G4、G6 沒有實跑,未判定。

②有沒有弄壞別的行為
- 子模組指標換成一般 `.kt` 檔時,帶 `--ignore-submodules=all` 的 diff 仍列得出新內容(實跑),沒有因此漏查。
- `_choice_compute` 只有 `done` 裡的檔會記成「挑不出壞法」,型錄中途壞掉走 `table_down` 記成沒查成。這是讀碼結果,方向是多擋,沒實跑。
- 掛鉤的新插值 `"--remotes=$_PP_REMOTE"` 與 `"$_lsha"` 都在引號內,走陣列展開。重跑指令裡的外來字串經 `pp_q`。
- `_choice_declared_here` 改用 `_platform_declares`,例外照舊吞掉(讀碼,沒實跑)。

③新案例修前、修後結果:見上表,沒有新發現的案例。

**工具鏈三類**
- ①提示注入:已看,無。修補新增或改動的輸出(`unread`、`outside`、`subs`、`big` 清單,查不了的檔名與原因,平台警告,讀不懂設定的原因)都過 `_kill_esc`。帳裡的 `outside` 只記個數,不寫本機路徑。
- ②讀寫與執行越界:已看,無新增。版本庫外的資料夾連結改成不跟,範圍比修前小。單一檔連結照讀、平台根在版本庫外照走磁碟,是原有行為,與這次修補無關;讀到的內容只用來比對測試名。
- ③一步就繞過的守衛:已看,無。單次略過要帳真的寫成功才算(`must=True`)。`LUMOS_CHOICE_SINCE*` 與 `LUMOS_TTY` 只有測試執行器認。掛鉤備用判斷列不出檔名時照擋。
- 與這次修補無關的一句:`load_platforms` 在 `coverage`、`compile_check` 填錯時,丟出的例外訊息仍帶原始平台名。我查到的選擇點那幾條路印出前有跳脫,其他呼叫端沒逐一查。

**慣例 R15、R16、R18**:已看,無。沒有新增反序列化、`shell=True` 或秘密寫入;檔名與設定在進入判定前有形狀檢查。

**固定席筆記**(分組答)
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read`、`測試假綠形態`(五篇帶合約):修補沒動合約測試的真跑判定、guard kill 的離開碼與 JSON 輸出、re-inject、search 過濾,判不影響。假綠那條的前置斷言我沒逐支查測試,交給測試席。
- `code-loop守衛main-direct盲區`:掛鉤改動只在選擇點的備用判斷,沒改代碼審守衛的範圍判定,不影響。
- `測試執行器`、`pitfalls-code-loop` 與只列名的其餘節點:修補沒改它們宣稱的資安相關行為。只列名的那些我沒逐篇打開。
- 新增殘留:工具沒算出來。我在 `r2-snapshot.patch` 的檔案清單裡沒看到 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`,所以答「沒有新增」。分片帳本 `docs/.ledger/governance/*` 的內容我沒逐列讀。

**證據包 Ea97204f59877**(資源類,`scripts/lumos:49074`):這份 diff 在那裡只把 `LUMOS_TTY` 的讀法換成 `_env_test_only`,開檔旗標與回傳不變。這是收緊,資安上不構成問題。

實驗目錄 `/tmp/lumos-seat-work/code-選擇點沒查成就不放行/r2-資安-sonnet` 已刪。另外我一開始有一道指令在它外面建了暫存檔 `/tmp/lumos-seat-work-tmp`,同一道指令裡就刪掉了。repo 沒有改動。

最高等級:clean
