# code-主線CI兩支紅測試 r1 收貨紀錄

兩席(正確性、架構對齊)同輪收齊才落地,從逐字稿存。quote-check:架構對齊全錨定;正確性 clean 無引句。

| id | 席 | 等級 | 重現 | 處置 |
|---|---|---|---|---|
| A1 | 架構對齊 | major | HIT:讀 Systems/棧別提問表態閘(參數鍵改叫 diff_range)與 Systems/android-e2e-acceptance(欄位改叫 diff_image),既有做法是改欄位名;`scripts/lumos` 鄰近 `_gate_event_or_warn` 的 extra 全用字典字面,`dict(...)` 是第二種造法 | 折:欄位改名 `diff_range`;讀端只有測試 t_lint_waive_choice_with_diff_on_main(一併改),帳上沒有帶舊鍵的事件;計劃 S8 條款與預期值表、規格閘 PITFALL 修法同步改 |

正確性席 clean:查了行為不變、PR #245 其他改簽名函式沒有測試替身、守衛未弱化、新舊事件互讀。
