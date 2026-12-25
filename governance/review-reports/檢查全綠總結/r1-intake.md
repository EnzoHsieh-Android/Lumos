# r1 收貨

preflight-4: ran

## 前掃修正(修改前 → 修改後)

- 「推分支」→「推主線」:推送事件只觸發主線與標籤。
- 「只有照設計的三種判過」→ 補註原型沒分事件、正式測試分開算四種。
- 「跟收到的清單比」→ 補「扣掉 all-green 自己」。
- 「每趟多十幾秒」→「沒量過,上線後看」。
- 補:四個工作的代稱對照、範圍是空的或其他值算紅、推主線全套的預期值列、跳過整份流程的提交訊息。

## 先查世界

PRIOR-ART: 推標籤的範圍與狀態判定(正確性#F1/#F3、邊界#F3/#F4、整合#F1)— 官方只列出四種結果、沒寫被略過的工作輸出長怎樣(https://docs.github.com/en/actions/reference/workflows-and-actions/contexts),所以缺鍵當空、依觸發情況列出全部合法組合,其他都紅。
PRIOR-ART: 同名綠燈(正確性#F2)— 官方要求工作名稱唯一,同名會讓結果不明確(https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches);同頁與狀態檢查說明寫明略過的工作算成功(https://docs.github.com/en/pull-requests/reference/status-checks),所以採另取名字,不採略過。
PRIOR-ART: 切工作與漏接(邊界#F1/#F5、架構#F1)— re-actors/alls-green 沒有這道(https://github.com/re-actors/alls-green);沿用主程式既有的切法。
PRIOR-ART: 紅燈被吞、誰守檢查自己(邊界#F2、架構#F2、整合#F6/#F7)— 沿用專案既有的簽章清單與流程檔形狀測試。
PRIOR-ART: 散佈、失敗輸出、上線順序、說明過期(整合#F2–F5、正確性#F4/#F5、邊界#F6)— 必要檢查會擋直接推送、管理者預設可繞過(https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)。

## 重現

| 條 | 怎麼重現 | 結果 |
|---|---|---|
| 正確性#F1、整合#F1、邊界#F3 | 對讀計劃「空的算紅」與預期值表推標籤那列 | HIT |
| 正確性#F2 | 流程檔的標籤觸發與官方「同名會不明確」 | HIT(誰算數沒實測,官方沒寫) |
| 邊界#F1、#F2 | 對讀測試:新工作都直接接在檔尾;接線測試沒查總結自己的步驟 | HIT |
| 整合#F2 | 守門只要求流程檔存在,安裝清單沒有新腳本 | HIT |
| 架構#F1 | 主程式已有切工作的迴圈 | HIT |
| 其餘 minor | 對讀引到的檔案 | HIT |

機檢:test-gap 邊界-sonnet#F1,邊界-sonnet#F2
機檢:dup-impl 架構對齊-sonnet#F1
