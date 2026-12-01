# code-主線CI兩支紅測試 r2 收貨紀錄

兩席(架構對齊、正確性)同輪收齊才落地,從逐字稿存;兩份全錨定。r2 審材是 r1 修補之後的差異(f4749cca8..afce6bd12),含第三支主線紅測試(seat-check 自寫絕對路徑判斷)的修正。

| id | 席 | 等級 | 重現 | 處置 |
|---|---|---|---|---|
| A1 | 架構對齊 | minor | HIT:`diff_image` 是截圖差異圖路徑,不是同族 | 折:PITFALL 修法改寫成「git 範圍的慣用名;同一守衛先前也靠改名避開」 |
| A2 | 架構對齊 | minor | HIT:規格閘 WHY 仍寫「放行事件記 diff」;負向斷言仍查舊鍵 | 折:WHY 改 diff_range;負向斷言見 C1 |
| C1 | 正確性 | minor | HIT,而且比報告更糟:主線上不帶 --diff 本來就被擋、不寫事件,ev2[1:] 是空集合,負向斷言改名前也恆真;編排者把條件改壞(拿掉 diff is not None)跑 S8 那支照綠 | 折:負向斷言搬到會放行成功的 t_choice_waive(改壞條件 → 紅,已驗);S8 那條改成照實檢查擋下且不寫事件 |
| C2 | 正確性 | minor | HIT:同 A2,另 S8 測試 docstring 寫「記 diff」 | 折:docstring 改 diff_range |
