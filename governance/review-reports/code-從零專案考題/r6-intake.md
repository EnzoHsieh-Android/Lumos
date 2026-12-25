# r6 收貨紀錄(code-從零專案考題,複看輪,多派一席查外面做法)

三席都收齊後才存檔。三席都沒有改 repo 的檔,臨時目錄已自己刪掉。上一輪三條小修補,三席都量到有效。

## 重現表

| id | 席 | 報告編號 | 原報 | 重現 | 發現 | 去向 |
|---|---|---|---|---|---|---|
| C27 | 正確性 | F1 | major | HIT | 新的按停測試在背景執行時一定誤紅(產品程式沒錯) | 折:借主流程的測試一律先把訊號設回預設、離場還原 |
| C28 | 正確性 | F2 | minor | HIT | 保留題的使用紀錄寫不進去時,錯誤原文會被印出來 | 折:記帳移到錯誤處理區塊外 |
| C29 | 正確性 | F3 | minor | HIT | 筆記與說明檔新加的兩行寫到題目在考什麼 | 折:只留題數與在哪裡看 |
| S14 | 資安 | F1 | minor | HIT | 同 C28 | 折:同 C28 |
| W7 | 世界 | F1 | minor | HIT | 同 C28 | 折:同 C28 |
| W8 | 世界 | F2 | minor | HIT | 量的是改過沒提交的 lumos 時,版本紀錄看不出來 | 折:版本後面標出來,報告也講 |

沒有駁回、沒有放行:6 條全折。

## 歸因

- **第 5 輪修補造成的:C27、C29。**
- **原本就有的漏查:C28、S14、W7、W8。**

## 先查世界

PRIOR-ART:C28 — 在處理一個錯誤的區塊裡再出錯,Python 會自動把前一個錯誤掛上去一起印;離開那個區塊再做事,就沒有前一個錯誤可掛。 https://docs.python.org/3/library/exceptions.html
PRIOR-ART:W8 — 評測工具 pytest-benchmark 的版本資訊除了提交編號,也記工作目錄有沒有改過;git 自己的 describe 就能標。 https://raw.githubusercontent.com/ionelmc/pytest-benchmark/master/tests/test_utils.py https://git-scm.com/docs/git-describe
方向:對 — 停止流程的規矩沒有再被點到,這輪的重大問題在測試借用主流程的方式,改在共用的那一支。

機檢:exception-context-leak 資安-sonnet#F1,正確性-sonnet#F2,世界-sonnet#F1
機檢:test-inherits-ignored-signal 正確性-sonnet#F1
