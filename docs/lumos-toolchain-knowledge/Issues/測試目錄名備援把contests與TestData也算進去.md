---
type: issue
status: open
created: 2026-12-15
updated: 2026-12-15
aliases: []
about_code:
  - scripts/test_quality_scan.py
tags:
  - type/issue
  - status/open
  - scope/stack-knowledge
summary: |-
  PITFALL:測試品質掃描的目錄名備援把 contests、protests、TestData、TestUtils 也當成測試目錄,裡面的正式碼被列成測試候選 [出處:代碼審 code-CSharp問題單輸出批 r3 第 1、2 條] [根因:名字拆詞規則「整段全小寫以 tests 結尾」與「駝峰任一詞是 Test」為了收 unittests、TestProject1 而放寬] [test:t_test_quality_scan_cli]
---
# 測試目錄名備援把contests與TestData也算進去

## 症狀

`lumos test-quality-scan contests --json` 把 `contests/src/app.ts` 列成測試候選(修前回 no_tests);`TestData`、`TestUtils`、`protests`、`attests` 同樣。小寫的 `testdata` 照舊不算,大小寫不同結果不一致。

## 根因

代碼審 code-CSharp問題單輸出批 第二輪把目錄判讀換成「.NET 專案檔宣告為主、名字拆詞為備援」;備援為了收 unittests、apitests、e2etests 與 TestProject1,用了「整段全小寫以 tests 結尾」與「駝峰任一詞是 Test」兩條,連帶收進上面那些名字。名字判讀本質是啟發式,連三輪各從一邊被打穿。

## 現在怎麼繞

方向是多算候選(多掃幾支檔),不會把有測試的目錄講成沒有測試;給掃描的目錄若是 .NET 測試專案,結構判會先認到,不靠名字。

## 什麼條件算修好

- 先決定名字備援要偏哪一邊:收 unittests 這類連寫名、或擋 contests 這類一般詞;兩邊要的話改成只在沒有任何專案檔可判時才用名字,並把 TestData、TestUtils 列進反例。
- 正反語料(含本篇與上面引的名字)放進 test_test_quality_scan.py,改判法時會翻紅。
