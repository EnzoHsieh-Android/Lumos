---
type: issue
status: open
created: 2026-12-09
updated: 2026-12-09
aliases: []
about_code:
  - scripts/test_quality_scan.py
tags:
  - type/issue
  - status/open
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
