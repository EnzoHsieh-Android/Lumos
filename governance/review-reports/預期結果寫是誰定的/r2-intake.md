# 第 2 輪收貨

六席到齊,模型都是 claude-sonnet-5-6。引句全數錨定,引用的程式位置都在。33 條、blocking 20,沒有重現不到的。
「照建議開卡」「可以退款」等九句用現有的同意判法實跑過,跟席位說的一致。

## 分組(根因 → 發現)

| 組 | 根因 | 上一輪也有 | 發現 | 處置 |
|---|---|---|---|---|
| C | 靠字面猜一句話是不是同意 | 是 | 邊界F1 正確F3 正確F4 整合F5 | 折:只認整筆就是同意,其他交給沒參與的 AI;有明確對象的回答不受限 |
| G | 人的回答靠比對文字追蹤 | 是 | 資源F1 整合F2 正確F2 正確F6 | 折:改看「有沒有一列引它、當時那一列還在不在」 |
| A | 讀表另寫一支、編號怪的列掉出去 | 是 | 邊界F2 回滾F2 架構F1 | 折:報告用現有逐列讀,確認過用現有整表檢查 |
| N | 取代不能接在回答後面 | 是 | 邊界F3 資源F1 整合F3 正確F1 | 折:獨立的尾巴,整筆失效 |
| I | 推定問過 | 是 | 整合F4 | 折:新計劃不宣稱問過,改說列過 |
| P | 收件「沿用」其實裝不進去 | 是(上一輪叫它沿用) | 整合F1 資源F2 資源F3 資源F4 架構F3 正確F7 | 折:只沿用小函式,種類、收件、讀檔另寫;只加不改 |
| D | 一列放行,整份計劃的同一個值都放行 | 是 | 回滾F1 | 折:只到同一條條款 |
| T | 條款原句比表多寫的值 | 否 | 回滾F3 | 折:條款裡每個值都要找得到依據 |
| U | 被推版本的讀法沒講 | 否 | 整合F6 架構F2 回滾F4 整合F7 | 折:取位元組與解析拆開,三個建構處都改 |
| V | 調研算不算新計劃 | 否 | 正確F5 | 折:這一道不看檔名,一律看日期 |
| W | 文字與清單 | — | 架構F4 架構F5 回滾F5 資源F5 正確F8 | 折 |

## 先查世界

- C PRIOR-ART: 判含糊用語時,關鍵字規則一致率 57.5%、誤報 33.3%、漏報 70%;採用:機器只認整筆同意,其餘交給看得懂語意的那一半並留證據。https://arxiv.org/pdf/2611.32122
  方向:要換 — 從「猜說法」換成「機器只查引句在不在,支不支持另外判」。https://arxiv.org/pdf/2611.32122 https://arxiv.org/html/2408.12398v1
- G PRIOR-ART: GitHub 的審查對話要有人按下解決才算,可設成全部解決才能合;採用:要有明確的一列引它才算寫進去。
  方向:要換 — 從比對文字換成明確的記號。https://github.blog/changelog/2021-06-16-new-tools-to-discover-and-resolve-pull-request-conversations-now-generally-available/ https://best.openssf.org/SCM-BestPractices/github/repository/no_conversation_resolution.html
- N PRIOR-ART: 決策紀錄被取代就是整份失效並連到新的一份,不拆段;採用。
  方向:對 — 標記的方向沒錯,錯在位置與效力沒講完。https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html
- A、P、I、D 方向:判準是專案裡現有函式的實際行為,世界上沒有對應可查;沒有上網查,照實寫。A 與 I 換成不新增規則,P 與 D 收窄範圍。
- 查法的限制:搜尋結果只讀摘要,沒有逐篇打開原文。

機檢:無。這一輪都是計劃文字。
