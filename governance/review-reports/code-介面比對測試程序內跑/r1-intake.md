# code-介面比對測試程序內跑 r1 收貨

preflight-4: ran

- 分級 light,規定派架構對齊一席;編排者自願加派正確性一席(sonnet)看程序內跑法。兩份報告引句全數錨定。
- 首輪派審前的自我變異:拿掉環境變數還原、把命令列入口換成直接回 0,兩處都翻紅(另一處訊號還原沒翻紅,見下面 C2)。

## 重現表

| id | 席 | 一句 | 重現 | 結果 |
|---|---|---|---|---|
| C1 | 正確性 | 拿掉 t_codeloop_guard_prepush 個別上限,單跑就逾時 | 席位在負載約 5 時單跑 `-k t_codeloop_guard_prepush` 逾時;刪掉的註解本身寫合併前主線也要 187 到 236 秒 | HIT(依席位實跑與被刪註解的數字採信) |
| C2 | 正確性 | 訊號處理還原那條檢查是空的,拿掉還原照綠 | 讀碼:contract-diff 路徑沒有任何 signal.signal 呼叫,三種訊號從頭到尾沒變;席位刪還原兩行後 5 passed | HIT |
| C3 | 正確性 | 程序內跑時逾時例外被 lumos 的 except Exception 吞掉 | 先寫 t_contract_diff_inproc_runner_keeps_test_timeout:修前 2 紅(沒拋 TestTimeout、拖到 20.2 秒) | HIT |
| C4 | 正確性 | 沒接的例外與輸出順序跟子程序版不同 | 讀碼確認:只接 SystemExit;redirect 兩路寫進同一個緩衝 | HIT(說明性) |
| A1 | 架構對齊 | 環境變數整包還原與執行器既有的入口變數保護重疊 | 讀碼確認重疊、是超集、不衝突 | HIT |
| A2 | 架構對齊 | 新增切換跑法的模組旗標,檔裡沒有先例 | 讀碼確認 | HIT |
| A3 | 架構對齊 | SystemExit 處理是檔裡第三種寫法 | 讀碼確認 | HIT |

## 先查世界

- PRIOR-ART:C3 查 pytest 的例外階層——pytest 的 OutcomeException(skip、fail、exit 用的那一族)繼承 BaseException,就是為了不被受測程式的 `except Exception` 接住(https://docs.pytest.org/en/stable/reference/reference.html 、https://github.com/pytest-dev/pytest/blob/main/src/_pytest/outcomes.py)。Python 官方也把 KeyboardInterrupt、SystemExit 放在 BaseException 底下,理由相同(https://docs.python.org/3/library/exceptions.html#exception-hierarchy)。採用:TestTimeout 改繼承 BaseException,一條規則蓋住所有在程序內叫 lumos 的測試,不只介面比對這批。lumos 裡接 BaseException 的 13 處逐一看過,都是收尾後往外丟。
- PRIOR-ART:C2 照代碼審手冊「存活落在碰不到的分支就刪掉那段程式,不補測試」;程式碼跟對應檢查一起刪,說明寫明這條路徑不裝訊號處理。
- PRIOR-ART:C1 不查世界——是本專案自己的量測數字,被刪的註解已經寫明單支本身就超過 180 秒。

## 處置

- C1 折:個別上限表加回 t_codeloop_guard_prepush 360 秒,註解改寫成「這支本身慢,不是被擠的」並附兩次量測;測試執行器筆記的支數改回三支。原本 contract-diff 筆記的回頭條件(做完就拿掉這列上限)前提不成立,不加回。
- C2 折:刪掉存訊號、還原訊號的程式與那條空檢查,說明寫明路徑不裝訊號處理。
- C3 折:先紅後綠。TestTimeout 改繼承 BaseException;新增測試;測試執行器筆記加一行踩坑紀錄。
- C4 放行:說明性,席位自己也沒找到會假綠的案例;已把兩種差別寫進跑法函式的說明與 contract-diff 筆記的代價欄。
- A1 放行:整包還原是執行器既有保護的超集,兩層互不衝突;只還原四個變數不夠,因為這裡整包換掉了環境。
- A2 放行:旗標是刻意保留的對照開關(守衛測試用它比兩種跑法),說明已寫在旗標上方。
- A3 放行:新寫法照子程序的離開碼語意轉換,鄰居那兩種是「不在乎離開碼」的載入用法,用途不同。
- 代裁:編排者依使用者「無人值守,你代簽」「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核。
