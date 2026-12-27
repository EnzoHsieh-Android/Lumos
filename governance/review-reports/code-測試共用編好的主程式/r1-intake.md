# r1 收貨紀錄

七席都交回、逐字稿原樣存檔;引句、引用、材料三道檢查都過(資安席沒有發現,所以沒有引句)。邊界、整合、通才三席原稿檔尾多一行檔級等級,退回該席拿掉重交,內容沒改。原報 15 條(重大 4、次要 11),合併重複後 12 條,全部折入,沒有放行也沒有駁回。

## 出處清單

- 「做事的函式丟 SystemExit」:`scripts/shared_build.py` 的 `_build` 兩處(不載入啟動檔、編譯有警告),都改;測試裡直接在測試程序呼叫 `_build` 的只有 `_SbBox`,改開子程序。
- 「測試跑在什麼 Python、帶什麼環境變數」:新測試裡開 Python 的每一處都改用同一支與同一份清過的環境。
- 「回報說有、實際沒有」:`start` 的三個出口、彙總端一處,逐處看過。
- 「匯入那一半沒有正向斷言」:匯入沒改過的、匯入改過的、指定最佳化等級、執行器自己的程序,四處都補。

## 先查世界

- 做事的函式丟 SystemExit 弄死執行器:PRIOR-ART: pytest 討論裡講同一件事,在被測程式裡結束程式會牽連其他測試與執行器本身,離開碼應該留給命令列入口;採用。https://www.python.org/pipermail/pytest-commit/2015-January/007002.html https://github.com/pytest-dev/pytest/issues/3702
- 虛擬環境裡測不到使用者啟動檔:PRIOR-ART: CPython 自己的 venv 測試用 `sys._base_executable` 判斷原本的那支 Python;採用。3.11 測試版曾在某些工具底下給錯值(後來修好),本專案最低 3.14,不受影響。不採略過:來源 repo 的略過上限是 0。https://chromium.googlesource.com/external/github.com/python/cpython/+/66b4d9c9f0b8a935b5d464abd2f6ee0253832fd9/Lib/test/test_venv.py https://www.python.org/pipermail/python-bugs-list/2021-December/500189.html
- 怎麼證明匯入沒有重新編譯:PRIOR-ART: Python 官方稽核事件表列有 `compile`(原始碼、檔名);採用,比把內建函式包一層可靠。https://docs.python.org/3/library/audit_events.html
- 欄位位置有兩種關法:PRIOR-ART: 官方提交同時加了參數與環境變數,兩種都會讓程式物件少掉欄位表;所以不逐一列設定名稱,改看編出來的結果。https://www.python.org/pipermail/python-checkins/2021-July/171220.html
- 說有共用、實際沒用到:查「寫完讀回來驗」沒有另外搜,是一般做法;用跟之後每支 Python 同一個讀法讀一次。
- 其餘(狀態值、命令列入口)照鄰居 `scripts/push_queue.py`、`scripts/cloud_run.py` 的寫法。

## 逐條處置

「改壞」= 把修正拿掉後,對應測試變紅,結果在 `r1-改壞結果.txt`。

| 編號 | 席與報告編號 | 等級 | 重現 | 處置 |
|---|---|---|---|---|
| c1 | 邊界-sonnet F1、整合-sonnet F1、通才-sonnet 1 | major | HIT:虛擬環境與停用使用者目錄各跑一次,都是離開碼 1、沒有總數 | 折:`_build` 丟一般例外、離開碼只由命令列入口決定;測試開子程序編,改用原本的 Python 與清過的環境。三種環境都 82 條全過 |
| c2 | 正確性-sonnet F1 | major | HIT:拿掉掛上匯入那一行,舊測試照綠 | 折:用編譯稽核事件補正向斷言;改壞會紅 |
| c3 | 正確性-sonnet F2 | minor | HIT:路徑快取那一項,新斷言在修前紅五條 | 折:路徑快取改成跟直接執行一樣;結束時的回呼與警告層數兩項主程式碰不到,寫進計劃與筆記 |
| c4 | 邊界-sonnet F2、整合-sonnet F3 | minor | HIT:改成小於等於,舊測試照綠 | 折:補剛好 10 支;改壞會紅 |
| c5 | 邊界-sonnet F3 | minor | HIT:新斷言在修前紅兩條 | 折:看編出來的結果有沒有欄位;三種組合各一條 |
| c6 | 整合-sonnet F2 | minor | HIT:讀筆記確認 | 折:執行器筆記補查法、連結,並講清楚哪幾種會講 |
| c7 | 整合-sonnet F4 | minor | HIT:兩次對照量的都是原型 | 折:計劃寫明正式版在合併請求的正式檢查跑完後逐支比,結果寫進這個資料夾,比完才合併 |
| c8 | 整合-sonnet F5 | minor | HIT:兩處寫法不同 | 折:統一成上萬次,寫明是估算與怎麼算 |
| c9 | 資源-sonnet F1 | minor | HIT:讀註解確認;約 10 GB 是推算,沒有實跑 16 片 | 折:片數上限旁與計劃都補上這一筆 |
| c10 | 通才-sonnet 2 | minor | HIT:多印一行、內部函式改名,新斷言在修前都紅 | 折:編完照之後的讀法讀一次,路徑只取最後一行 |
| c11 | 架構對齊-sonnet 1 | minor | HIT:讀程式確認 | 折:補 `main(argv)` 決定離開碼;不用 argparse,因為這支檔每支 Python 啟動都會載入 |
| c12 | 架構對齊-sonnet 2 | minor | HIT:把說明換一句話,彙總就不印 | 折:回傳「有沒有共用」與說明兩個值,彙總看前者 |

資源席另外提到:只對單一程序的執行器送停止訊號時,編譯的子程序會自己跑完(約 12 秒)並留下暫存。這跟執行器開的其他子程序相同,由既有的一天修剪收掉,沒有列為發現,也不改。

## 沒有折的旁枝

執行器只接一般例外:任何一支測試丟 SystemExit 都會弄死整輪。這是執行器本來就有的行為,不在這次範圍,只修掉這次新測試會踩到的;寫進回報給協調者。

機檢:crash-uncaught 邊界-sonnet#F1,整合-sonnet#F1,通才-sonnet#1
機檢:test-gap 正確性-sonnet#F1,邊界-sonnet#F2,整合-sonnet#F3
