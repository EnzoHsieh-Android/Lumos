# r2 收貨

複看輪,一席。第一輪的重大問題確認解決;四條小問題全部折入。

| id | 內容 | 重現 | 處置 |
|---|---|---|---|
| e1 | triage 看不到小幅變慢只在預設門檻成立 | HIT:--show-recording-options 印 hangsThreshold 250,是可調的欄位 | 折:寫明是預設,實驗 2 順便試調低 |
| e2 | Time Profiler 預設不記在等的執行緒 | HIT:--show-recording-options 印 recordWaitingThreads false | 折:備援那格註明要打開 |
| e3 | 撤除條件沒涵蓋分不出在算還是在等 | HIT:RETIRE-IF 原文只寫指不到行 | 折:補進去 |
| e4 | 類別名拼錯會數到 0 而假通過 | HIT:Android記憶體與穩定性驗收_計劃 instances 那條 WHY | 折:兩份都沒有就算沒判到 |

修補因果:e1、e2、e3、e4 都落在第一輪修補新寫的句子上。

## 先查世界

- PRIOR-ART: 四條都是照本機 Xcode 27.3 的錄製選項與 Android 既有規則改字句,沒有新做法要選。
