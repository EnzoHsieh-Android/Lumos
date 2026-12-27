# r1 收貨紀錄

分級 light,一席架構對齊(claude-sonnet-5-6)。1 條 minor,成立,折。

| 編號 | 席與報告編號 | 重現 | 處置 |
|---|---|---|---|
| a1 | 架構對齊-sonnet F1 | HIT:同檔輔助函式都是 _sg_ 開頭 | 折:改叫 _sg_stale_push |

- 審查員核對過:斷言與前置一條沒少,拿掉的還原步驟只為了同一支裡跑第二輪。
- 耗時表兩個 110 是估計:一趟約 40 到 60 秒,各推兩趟;之後換耗時表時用雲端秒數蓋掉。

## 先查世界

PRIOR-ART:照專案既有做法(同樣因超時拆過的 t_prepush_checkout_mismatch_not_branch),見 [[Systems/測試執行器]]。
