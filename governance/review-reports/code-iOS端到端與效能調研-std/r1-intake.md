# r1 收貨

兩席共十一條,全部開檔或重跑指令對照過,全部成立、全部折入。

| id | 內容 | 重現 | 處置 |
|---|---|---|---|
| c1 | triage 只列卡住,看不到小幅變慢 | HIT:xctrace help triage 寫 report the hangs,style 只有 hangs | 折:改以 System Trace 為主、triage 當捷徑,實驗 2 改成短於門檻的兩種 |
| c2 | 模擬器台數寫錯 | HIT:simctl 列出 12 台 | 折:拿掉台數 |
| c3 | 總路線沒排除 Xcode Organizer | HIT:總路線搜 Organizer 0 筆 | 折:分開寫 |
| c4 | instances 不能用差集 | HIT:man heap 寫 Show only the new objects | 折:拆成兩列 |
| c5 | 異常退出在模擬器只看得到崩潰類 | HIT:Apple 文件說模擬器不會因記憶體被砍 | 折:寫明看不到的 |
| c6 | 要換的零件漏了執行腳本與指紋排除 | HIT:android-e2e-run.sh 用 adb、_e2e_default_excluded 只認 Android 測試資料夾 | 折:各補一列 |
| d1 | 分類標籤掛錯 | HIT:工具分類_計劃 第 7、8 類定義 | 折:改 stack-knowledge |
| d2 | 判不了的項目照 Android 規則會一直擋 | HIT:那張表寫沒判到也擋 | 折:第一版不要求、每次印沒檢查 |
| d3 | 同 c4 | HIT:Android記憶體與穩定性驗收_計劃 instances 那列 | 折:同 c4 |
| d4 | 前後版比對沒說沿用既有指令 | HIT:Android 走 lumos macrobench | 折:改成轉格式後沿用,實驗 1 加驗 |
| d5 | 缺 PRIOR-ART 與 RETIRE-IF | HIT:對照兩篇鄰居 | 折:兩篇各補 |

## 先查世界

- PRIOR-ART: 「在算還是在等」查本機 Xcode 27.3 的 xctrace 說明:triage 只支援卡住;內建範本有 System Trace(看執行緒狀態)與 Time Profiler(取樣呼叫樹),show 可以從兩者讀出表與呼叫樹。採用內建範本,不另找工具;實際讀不讀得出來列進實驗 2。
- 記憶體工具可以直接看模擬器的程序:https://developer.apple.com/videos/play/wwdc2021/10180/
