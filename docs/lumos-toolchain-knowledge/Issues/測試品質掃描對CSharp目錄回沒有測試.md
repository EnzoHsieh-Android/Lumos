---
type: issue
status: done
created: 2026-12-09
updated: 2026-12-09
aliases: []
about_code:
  - scripts/test_quality_scan.py
tags:
  - type/issue
  - status/done
  - scope/evals
summary: |-
  FLAG:TECHNICAL
  PITFALL:給測試品質掃描一個裡面有 4 支 C# 測試的目錄,回「沒有測試」、結束碼 2;建置產物資料夾裡的檔也被列進去;直接給那支檔則回不支援 [出處:2026-12-08 C# 真實專案實跑,另一個會談讀工具鏈主線的程式查根因;草稿與重現輸出見 [[Verification/2026-12-09_CSharp分析器配方實跑]] 所指的卷證 evidence 資料夾] [根因:找測試檔是看相對於給的目錄的路徑裡有沒有 test 字樣,目錄本身叫什麼不算;排除清單沒有 C# 的建置資料夾 obj、bin;C# 本來就不在支援的語言裡,訊息卻說沒有測試] [repro:在一個 C# 專案跑 lumos test-quality scan <某個資料夾名含 Tests、裡面檔名不含 test 的測試目錄>]
related:
  - "[[Projects/CSharp分析器配方_計劃]]"
---
# 測試品質掃描對CSharp目錄回沒有測試

## 症狀

- 給一個裡面有 4 支測試的目錄(目錄名含 Tests,裡面的檔名不含 test),`lumos test-quality scan <目錄>` 回「沒有測試」、結束碼 2。
- 建置產物資料夾(obj、bin)裡的檔也被列進去。
- 直接給那支檔則回「不支援」。

## 根因

都在 `scripts/test_quality_scan.py`:

- 找測試檔是看「相對於你給的目錄」的路徑裡有沒有 test 字樣;目錄本身叫什麼不算,裡面的檔名沒有 test 就一支都找不到。
- 排除清單沒有 C# 的建置資料夾。
- C# 本來就不在支援的語言裡,但訊息說的是「沒有測試」而不是「這個語言不支援」。

把握:確定(已重現)。

## 現在怎麼繞

C# 專案先不要用這支掃描;測試品質靠審查與選擇點那一層。

## 什麼條件算修好

比對改用完整路徑;排除清單加 obj、bin;找不到時訊息寫明「這個目錄底下沒有檔名含 test 的檔」;對 C# 明講不支援。各有測試。要不要讓這支掃描支援 C# 是另一件事,不在這篇。

## 修補(2026-12-15)

- **目錄名算不算**:不改成比對完整絕對路徑(上層資料夾名含 test 字樣,例如 latest、contest,會把整棵都算進來)。改成非 Python 的檔另把「給的目錄自己的名字」算進去(給 `.` 也取得到):xUnit/NUnit 的測試專案慣例叫 `*.Tests`、`*Tests`,裡面的檔名不一定含 test。Python 照 pytest 預設的檔名規則,只看目錄裡的相對路徑——不然給 `tests/` 時旁邊的 helpers.py 會被列成沒有測試、整次變不完整。現在給 `OrderTests/` 會列出裡面的 .cs、標不支援並講要裝 Semgrep。
- **找不到時的訊息**:改成「這個目錄底下沒有檔名或路徑含 test 的已知語言檔……要掃就直接給測試檔,或給名字含 test 的測試目錄」。
- obj、bin 排除與 C# 講不支援是前一批(C# 實驗小修第二批)修好的,這次沒動。
- 測試在 `scripts/test_test_quality_scan.py`(`test_dotnet_test_project_dir_name_counts`、`test_python_dir_name_does_not_pull_in_helpers`、`test_no_candidates_message_says_what_was_looked_for`),由 `t_test_quality_scan_cli` 跑。改了這支檔要同步更新工具裡的配套指紋(`_TEST_QUALITY_BUNDLE_DIGESTS`),否則測試品質指令會回「配套版本不一致」。
