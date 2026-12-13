# code-介面比對測試程序內跑-std r1 收貨

preflight-4: ran

- 由輕量編號 code-介面比對測試程序內跑 升級而來(那邊 r1 正確性席抓到兩條 major,已折,見那個目錄的收貨紀錄;輕量規則依設計永久失效)。
- 分級 standard:一位審查員(正確性)加架構對齊一席,都是全新代理;材料排除 governance/review-reports,席位沒讀到前一輪結論。兩份報告引句全數錨定、seat-check 通過。
- 表態樣板沒有適用題;lint-new 狀態 no-files(只改測試總檔與筆記)。
- 正確性席自己做了五種改壞,全部翻紅(逾時例外改回 Exception、拿掉環境變數、sys.argv、工作目錄還原各一、命令列入口換成直接回 0),並逐一讀過兩支檔共 21 處 except BaseException,全是收尾後往外丟。

## 重現表

| id | 席 | 一句 | 重現 | 結果 |
|---|---|---|---|---|
| A1 | 架構對齊 | TestTimeout 是同檔唯一繼承 BaseException 的自訂例外 | 讀碼確認 _SrcOnly、_Hung 都繼承 Exception | HIT |
| A2 | 架構對齊 | 程序內跑法另寫一套存還原樣板,沒跟 _cd_inproc 共用 | 讀碼確認 | HIT |
| A3 | 架構對齊 | 模組級布林旗標加 global 切換跑法,檔裡沒先例 | 讀碼確認 | HIT |
| C1 | 正確性 | 新增的逾時測試沒登進分片耗時表 | grep 耗時表沒有那一列 | HIT |
| C2 | 正確性 | 新測試巢狀用 run_with_timeout,會取消執行器外層鬧鐘 | 讀碼確認:內層 alarm(2) 取代外層、finally alarm(0) | HIT |

## 先查世界

- PRIOR-ART:A1 同上一輪——pytest 的 OutcomeException 繼承 BaseException,理由正是不被受測程式的 except Exception 接住(https://github.com/pytest-dev/pytest/blob/main/src/_pytest/outcomes.py 、https://docs.python.org/3/library/exceptions.html#exception-hierarchy)。_SrcOnly、_Hung 是測試自己丟、自己接的例外,不會穿過受測程式,不需要同樣處理。
- C1、C2、A2、A3 是本專案內部寫法問題,不查世界。

## 處置

- C1 折:實測 3.1 秒,登進分片耗時表(只登這一列)。
- C2 放行:鬧鐘被取消後,那支測試只剩三條純比對斷言,不會卡住;同檔既有的逾時輔助函式測試也是同樣寫法。要根治得讓 run_with_timeout 支援巢狀(存外層剩餘秒數、結束時補回),屬執行器改動,超出這次範圍。
- A1 放行:差異有理由並寫在類別註解,有綁定測試;另兩個自訂例外用途不同(不穿過受測程式)。
- A2 放行:兩支函式存還原的東西不同(新函式多 sys.argv、工作目錄與 SystemExit 轉換),硬抽共用輔助會讓 _cd_inproc 的三十多個呼叫端一起改,這次範圍不值得。
- A3 放行:旗標是刻意保留的對照開關,只有守衛測試會切,改用 try/finally 還原;換成替換模組屬性的寫法不適用,因為旗標在測試總檔、不在 lumos 模組。
- 代裁:編排者依使用者「無人值守,你代簽」「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核。
