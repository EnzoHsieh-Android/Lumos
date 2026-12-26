# r2 收貨

複看第一輪修補,一席。四條都開檔對照過,全部成立、全部折入。

| id | 內容 | 重現 | 處置 |
|---|---|---|---|
| b1 | 對照只剩 UI 流程一塊,漏了會擋推送的截圖與記憶體 | HIT:Android端到端驗收_計劃〈一次驗收跑什麼〉四塊 | 折:照四塊重寫,記憶體另列一張檢查項對照 |
| b2 | 裝置上那份 App 的雜湊不是「只記錄」 | HIT:scripts/lumos 的 _e2e_tool_problems 比三份,不同就算沒跑成;第一輪修補造成 | 折:改寫成三份要一樣 |
| b3 | 毫秒類何時改成擋,跟 Android 不同卻沒說明 | HIT:Android 那篇的 REVISIT:2027-03-31 | 折:跟著 Android,另寫明 iOS 多要的條件 |
| b4 | 摘要沒有結論與外部事實 | HIT:對照 CSharp架構與流程補強_調研 | 折:兩篇各補 WHY 與 FACT |

編排者另外找到:記憶體快照的保存規則 Android 已經裁過(Android記憶體與穩定性驗收_計劃),原本列在「要人決定」是錯的,已改成沿用。

## 先查世界

- 根因「轉述 Android 現況寫錯或寫漏」連兩輪都有 major。
- PRIOR-ART: 文件寫作的通行做法是每件事只有一個正本、其他地方連過去,不放會漂移的近似摘要;採用:兩篇改成連到 Android 那幾篇的對應段落,只列 iOS 換掉什麼。 https://madewithlove.com/blog/why-you-should-invest-in-consolidating-your-documentation.md ; https://grafana.com/docs/writers-toolkit/write/reuse-content/
- 方向:要換 — 不再逐句轉述 Android,改成連結加 iOS 差異表。來源同上兩個網址。
- 出現重大問題後照設計審手冊的升級規則,開原編號加 -std 的一般級迴圈審整份修訂稿。
