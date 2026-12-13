# r1 收貨紀錄(2026-12-13,standard,2 席)

席位:審查-sonnet(正確性,單 reviewer)、架構對齊-sonnet。兩席報告收齊後一次寫進卷證;quote-check 全數錨定、refcheck 5/5 對得上、seat-check 只有「報告沒提材料檔名」的觀測提醒。
審查席報告原交的最後一行總結句含 severity 字樣被格式檢查擋,退回該席兩次重交(第一次我給的「嚴重度:」寫法也被擋),最終只換掉那一行,其餘照原交內容;完成通知把 `>` 轉成 `&gt;`,存檔時照原字還原(memory:席報告從逐字稿存)。
圖譜鏡頭:派工前暖快取時「外部碼表補選因時間上限中止」,審查席回報這次沒附到固定席筆記,只依 diff 裡的筆記改動作答。

## 發現與去向

| id | 席 | 嚴重度 | 一句 | 去向 |
|---|---|---|---|---|
| c1 | 審查-sonnet | minor | 規則二遇到 `sh -c "… =\"false\" …"` 的跳脫引號取到空值,誤擋並把訊息印成「設成「」」 | 折入:引號前可帶一個反斜線;值寫 0 那半條不改(見下) |
| c2 | 審查-sonnet | minor | 「只有四處傳 False」靠逐行文字掃描,換行寫法與 partial 包一層抓不到 | 折入:改用語法樹找所有帶 nowatch 關鍵字參數的呼叫,含模組層 |
| c3 | 審查-sonnet | minor | 三支新測試每次留 4 個暫存資料夾 | 折入:每支測試 finally 刪自己建的暫存(含 `_mk_attr_env` 的根) |
| a1 | 架構對齊-sonnet | minor | `_kill_run` 內部預設改環境,跟其他選填參數「不傳不動作」方向相反 | 放行:設計審第二輪架構席判「模組層開關是第二種做法」後改成參數預設,方向相反是刻意的(漏傳時偏向關監看=安全方向),docstring 已標★;席位自己標 ⚠ 判不準 |
| a2 | 架構對齊-sonnet | minor | `_kill_nowatch_problem` 回單一字串、位置離 `_choice_cs_cmd_problem` 三百多行 | 放行:唯一的呼叫端 `_kill_err_all` 吃一句理由字串,回清單要多一層合併;放在 `_kill_run`/`_cs_trx_run` 旁邊是因為它守的就是這兩支接上的環境;規則三不加 re.I 是因為環境變數名分大小寫 |

## 重現

| id | 指令 | 結果 |
|---|---|---|
| c1 | 載入模組呼叫 `_kill_nowatch_problem('sh -c "./gradlew -Dorg.gradle.vfs.watch=\"false\" t"')` | HIT:回「設成「」,工具關不掉」 |
| c1 | 同上,值寫 `0` | HIT:擋下(屬多擋方向,不改) |
| c2 | 拿舊掃描式判斷跑一段含換行 `nowatch=False` 與 `functools.partial(_kill_run, nowatch=False)` 的假原始碼 | HIT:抓到 0 處(應為 2) |
| c3 | 修補前 `-k nowatch_` 跑完看暫存區 | HIT:審查席回報;修補後同指令跑完暫存區 0 個新資料夾 |

## 先查世界

- PRIOR-ART:c1 shell 雙引號裡的跳脫——GNU Bash 手冊〈Double Quotes〉:雙引號裡反斜線只在後面接 `$`、反引號、`"`、`\`、換行時有特殊意義,所以 `\"` 是使用者在 `sh -c "…"` 裡寫引號的標準寫法,Gradle 實際收到的是 `"false"`。採用:值前面允許一個反斜線再接引號。來源 https://www.gnu.org/software/bash/manual/html_node/Double-Quotes.html 。不採:完整解析 shell(計劃〈不做〉已排除:要處理包裝腳本與多段指令)。
- PRIOR-ART:c1 值寫 `0`——Gradle 官方檔案監看文件只列 `org.gradle.vfs.watch=true|false`,沒寫其他值怎麼解讀;查不到 Gradle 解析這個屬性的原始碼(查了 `StartParameterBuildOptions`、`WatchFileSystemOption`)。不改:擋下只讓那組記成跑不出結果,不會誤判存活,是計劃已承認的多擋方向。來源 https://docs.gradle.org/current/userguide/file_system_watching.html 。
- PRIOR-ART:c2 呼叫端掃描——Python 官方 `ast` 模組:語法樹的 Call 節點帶 keywords,不受換行與排版影響;semgrep 這類結構式比對也是同一思路(比語法不比文字)。採用:`ast.parse` 整支工具找所有帶 `nowatch=` 的呼叫,記所在函式完整名。來源 https://docs.python.org/3/library/ast.html 。不採:改成行為測試把合併快篩、合批編譯、覆蓋、感染觀測各跑一次——要搭 Gradle 平台與選擇點整道,成本遠高於守的東西(這幾處吃預設、語法樹已證明沒人傳 False)。
- PRIOR-ART:c3 測試暫存——Python 官方 `tempfile`/`shutil.rmtree`;本測試檔既有 176 處 `shutil.rmtree` 收尾,沿用同寫法。來源 https://docs.python.org/3/library/tempfile.html 。

## 修補後自己改壞

在複本上各改壞一處跑 `-k nowatch_`(改完還原,比對原檔一致):
- 規則二不認反斜線 → 2 條斷言紅(跳脫 false 被擋、訊息印「設成「」」)。
- 合併快篩那次換行傳 `nowatch=False` → 「恰好四處」斷言紅,列出 `_kill_merge_screen`。
- 模組層 `functools.partial(_kill_run, nowatch=False)` → 「恰好四處」斷言紅,列出 `<模組層>`。
- 冒煙探針拿掉 False → 行為斷言與四處斷言各紅一條。
第一次改壞時兩處的改法本身寫錯(語法不通、缺匯入),紅燈不算數,改正改法後重驗才算。
