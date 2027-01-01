# r1 收貨紀錄

preflight-4: ran

前掃由編排者自己做(沒有另派代理):壞引用、未定義的詞、範圍矛盾三類在凍結前排掉;「某函式會做什麼」這類宣稱只核了一部分,席位抓到的 F1 類(回合結束掛鉤不印)就是前掃漏的。

四席全部交回之後才寫進卷證,正文取自子代理逐字稿。收貨前後工作目錄的差異指紋相同(346821fc…)。四席都是 claude-sonnet-5-6。

## 機械收貨

- 引句:35 句錨定 34 句;正確性席 F5 那句是席位引句裡有巢狀引號、被切短成不到 10 個字,原句在快照裡找得到,內容另外重現。
- 檔案位置:正確性與邊界兩席提到的 `openapi.json`、`appsettings.json`、`BannedSymbols.txt` 這些是假設的消費專案檔,不是引用,不存在是預期。

## 分組與重現(編號:a=正確性、b=邊界、c=整合回滾、d=架構對齊)

| 組 | 發現 | 重現 | 折法 |
|---|---|---|---|
| 1 回合結束沒人看得到 | a1 b4 c2 | HIT:讀掛鉤,離開碼不是 1 就直接結束,子程序的輸出都被收走 | 掛鉤加一段,用只給人看的欄位印,同一批一次 |
| 2 判真假繞得過 | a2 b5 c8 b7 | HIT:讀放行指令,規則編號選填、缺了只提醒 | 改在讀的那一邊判:指紋、編號、開頭三件都對才算 |
| 3 數字的母體不同、帳記哪本 | a3 a6 b6 c3 d2 | HIT:放行檔進版控、帳不進;總表不認得的種類算沒查成 | 提示過=帳上的加判過的;種類、哪本帳、分筆都寫明 |
| 4 雲端可能根本不跑 | a4 b2 | HIT:官方文件寫明路徑過濾、略過字樣會整支不跑 | 逐項看觸發、過濾、條件、提交訊息、遠端;判不出照跑 |
| 5 彙總新狀態 | a8 b3 c5 d1 d5 | HIT:掛鉤只收兩種狀態、總表只認通過與略過 | 不加新狀態,沿用「這次沒檢查」加理由;落點補一篇 |
| 6 只讀本機帳 | a9 c4 d4 | HIT:通過寫本機帳、擋下寫版控帳 | 兩本照時間合併;例外的理由寫明 |
| 7 純文件的定義太寬 | a11 b1 b10 | HIT(b1):席位抽出函式實跑,docs 底下的 json、txt 都算純文件 | 再過一道窄的;首推照跑寫明是刻意 |
| 8 第九條規則 | c1 | HIT:自己用 ast-grep 0.51.2 跑兩支樣本,`LazyColumn { items(l) }` 由 `kt-lazy-items-no-key` 報、`LazyRow` 由 `-ext` 報 | 第九條照擋(主人只裁八條),預期值表改輸入並加一列;告訴 Oreo |
| 9 措辭、上限、型錄、版本並存、代價 | a5 a7 b8 c6 c7 c9 d3 | HIT:讀印出函式與型錄 | 沿用既有上限與印出函式;只有提示時換句話;型錄與自檢改準 |
| 10 合併保護的邊界 | a10 b9 | HIT:讀計劃,原本只分有沒有 | 分四種講法;主線名稱問 GitHub;合計 3 秒 |

## 先查世界

- 第 1 組 PRIOR-ART: Claude Code 官方文件:`systemMessage` 只顯示給人;停止事件的 `additionalContext` 會讓對話繼續。採前者;後者排除(等於變相擋)。https://code.claude.com/docs/en/hooks
- 第 2、3 組 PRIOR-ART: Google Tricorder 把「有沒有用」記在每一筆告警上再算比例,分子一定來自看過的告警;採這個觀念,判過併進提示過。https://research.google/pubs/lessons-from-building-static-analysis-tools-at-google/
- 第 4、10 組 PRIOR-ART: GitHub 官方文件:路徑過濾、分支過濾、提交訊息的略過字樣會讓整支不跑;用 `if:` 略過的工作會回報成功。採「判不出就照跑」。https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks 、https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs
- 第 7 組 PRIOR-ART: MSBuild 允許專案檔把任何檔當建置輸入(內嵌資源、分析器的附加檔),所以副檔名白名單要窄。https://learn.microsoft.com/en-us/visualstudio/msbuild/common-msbuild-project-items
- 第 5、6、8、9 組是我們自己帳與掛鉤的接法,外面沒有對應的做法可查,沿用 repo 既有寫法。
