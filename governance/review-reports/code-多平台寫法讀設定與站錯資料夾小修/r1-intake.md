# r1 收貨紀錄

- 兩席(正確性-sonnet、架構對齊-sonnet)報告從逐字稿取最後一則回答存檔;report-normalize 已是正規化格式、quote-check 全數錨定、refcheck 6/6。
- 正確性席回報派工詞尾端是鏡頭計算超時、沒附固定席節點(派工前暖過快取,算一次約 64 秒;hook 仍超時)。固定席由編排者對照:這次只在入口多擋、讀設定改走平台資料,不動 guard-kill、bound-tests-gate 的合約行。
- 席位都沒改 repo:`git status` 只多出卷證資料夾。

## 發現編號

- 正確性席 k1(單平台寫法下副檔名不屬於 profile 的測試檔改成不抽)、k2(例外路徑還原記號沒有測試)。
- 架構對齊席 a1(同函式擋下訊息新舊混用)、a2(歸屬判法跟選擇點細節不同:單歸屬、副檔名不分大小寫)、a3(⚠ 讀別版設定並還原記號的寫法第三處手寫)。

## 重現與採信

| 編號 | 怎麼核 | 結果 | 採信 |
|---|---|---|---|
| k1 | 讀 `_lens_test_method_re`:副檔名不在那個平台的 exts 就回 None;單平台寫法也走這條 | HIT(讀碼) | 採信,折(寫明行為變化) |
| k2 | 讀 `t_lens_fallback_multiplatform` ⑤:只在成功路徑比對記號 | HIT(讀碼) | 採信,折(補例外路徑斷言) |
| a1 | 讀 `cmd_code_loop` 入口:前一行舊擋下用 print | HIT | 放行 |
| a2 | 讀 `_choice_test_blobs`:逐平台過濾、副檔名分大小寫;`_testmap_is_test` 判副檔名轉小寫 | HIT | 放行 |
| a3 | 讀 `_unseen_decl`、`_choice_gkeys`:同一套行內寫法 | HIT | 放行 |

## 先查世界

- PRIOR-ART:測試檔要先過「副檔名屬於這個測試工具」才算——Jest 預設的 testMatch 只認 js/ts 系列副檔名(https://jestjs.io/docs/configuration#testmatch-arraystring ),pytest 只收 test_*.py 或 *_test.py(https://docs.pytest.org/en/stable/explanation/goodpractices.html#conventions-for-python-test-discovery )。採用:鏡頭照 profile 的副檔名過濾,跟本 repo `_walk_test_files` 一致;單平台寫法因此少抽工具本來就不會跑的檔,寫明是行為變化。
- PRIOR-ART:保存與還原全域狀態要連例外路徑一起驗——本 repo 既有寫法就是 try/finally,補一條餵壞設定的斷言即可,不另造機制。

## 處置

- 折:k1(計劃〈範圍〉1 與派工鏡頭筆記寫明單平台也照副檔名過濾)、k2(測試補「設定寫錯丟例外時記號照樣還原」)。
- 放行:
  - a1:新擋下用專案單一出口 `_say_block` 才對;同函式舊的兩行是既有寫法,改它超出這次範圍。
  - a2:單歸屬是這份計劃的設計(每支檔只抽一次,設計審 r1 定的);副檔名轉小寫跟鏡頭用的 `_testmap_is_test` 同一套,選擇點那支是另一條路徑、不共用。
  - a3:鄰居本來就各處手寫(`_unseen_decl`、`_choice_gkeys`),這次照鄰居寫;抽共用要改另外兩個呼叫端,超出這次範圍。
- refuted:無。
