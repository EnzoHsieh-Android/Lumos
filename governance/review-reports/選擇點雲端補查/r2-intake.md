# 選擇點雲端補查 r2 收貨

preflight-4: ran

## 收貨(6 席,25 條,blocking 9)

代號:cor=正確性、edge=邊界、int=整合、res=資源、rb=回滾、arch=架構對齊;數字是該席報告裡的 F 編號。

- 引句:六份全數錨定。回滾席提到的安裝版工具庫路徑不在本 repo,路徑檢查標成不存在,是正常的。
- 「重現」是編排者自己查過或跑過;「採信」是讀程式與計劃原文核對。沒有剔除,沒有附理由放行。
- 邊界席有一次實驗落在工作目錄、自己清掉。編排者核對過工作目錄、最近的提交與快照指紋,都沒變。
- 資源席提到一次沒定因的管線卡住:主程式的批次查詢都用會邊寫邊讀的 `subprocess.run`,沒有先寫完才讀的寫法,不是程式缺陷。

| 組 | 發現 | 核對 | 折到計劃哪裡 |
|---|---|---|---|
| 範圍變寬反而變鬆 | cor-F1 | 重現 HIT:空清單回要求、一份舊計劃回不要求 | 〈要不要求處置,改成看每一支檔〉、S14 |
| 主線設定讀不到 | cor-F2 | 採信:主線判法只認本機 main、master | 〈看哪一段〉〈接線〉、S1 |
| 事件與提交 | cor-F3 edge-F1 | 採信,官方文件證實合併請求給的是合併提交 | 〈看哪一段〉、S7 |
| 記下的提交 | rb-F2 edge-F2 | 重現 HIT:這台的工具庫超前遠端 21 個提交、落後 23 個 | 〈規則檔與工具〉、S6 S7 |
| 更新要兩次 | rb-F1 int-F6 | 採信:席位實跑兩次,第二次才寫出來 | 〈規則檔與工具〉、S7 S11 |
| 回退 | rb-F3 | 採信 | 〈回退〉 |
| 總表與登記 | int-F1 int-F2 int-F3 int-F4 int-F5 arch-F1 arch-F2 | 採信 | 〈接線〉、`lands_in`、S10 S11 |
| 下一步的說法 | cor-F4 rb-F4 res-F2 res-F4 edge-F4 arch-F3 | 採信 | 〈下一步的說法〉〈指令〉、S13 |
| 時限與殼層 | res-F1 res-F3 edge-F3 | 採信 | 〈時限〉〈接線〉、S7 S9 |

## 先查世界

- PRIOR-ART: 事件與提交——GitHub 文件寫明合併請求事件的提交是合成的合併提交,要分支頂端用另一個欄位(https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows )。採用。
- PRIOR-ART: 殼層——Windows 執行器預設 PowerShell(https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax )。採用:那一步寫明 bash。
- PRIOR-ART: 記下的提交——vendir 記的是遠端實際取得到的提交(https://carvel.dev/vendir/docs/v0.29.0/vendir-lock-spec/ )。採用同一個原則:只記遠端主線上有的。
- PRIOR-ART: 下一步的說法這一組連兩輪都有,根因是同一段字散在各處、逐處補會漏。方向:對 — 收成一支依場合給字的函式,用七種紅燈的實際輸出驗,不再靠列舉;本專案內部寫法,沒有外部來源可引,查的是秘密掃描雲端那道的既有寫法。
- PRIOR-ART: 其他組——本專案自己的慣例對齊,沒有另外上網查。
