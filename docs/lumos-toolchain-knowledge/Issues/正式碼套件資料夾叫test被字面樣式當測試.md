---
type: issue
status: open
created: 2026-12-17
updated: 2026-12-17
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:正式碼的套件資料夾剛好叫 test 或 tests(例 app/src/main/kotlin/com/x/test/Foo.kt)時,整支檔被當成測試:不掃風險型樣、不算進風險分級、不出題、不要求守檔筆記 [出處:2026-12-17 [[Projects/原始碼集專案宣告_計劃]] 設計審第二輪正確性席] [根因:字面樣式只看路徑裡有沒有 test/ 或 tests/ 這一段,不分它是原始碼集還是套件名] [repro:在程序內對 app/src/main/kotlin/com/x/test/Foo.kt 問 _PITFALL_DIFF_TEST_PAT、_stack_changed_ok、_nodehome_is_test,三支都當它是測試] [影響:這種檔裡的危險寫法不會讓推送升成高風險]
---
# 正式碼套件資料夾叫test被字面樣式當測試

## 症狀

Kotlin、Java 專案的正式碼裡有個套件剛好叫 `test` 或 `tests`(例:`app/src/main/kotlin/com/x/test/Foo.kt`,像是放 A/B 測試功能或測驗題功能的套件)時,那個資料夾底下的每支檔都被工具當成測試:

- 風險掃描不掃它的風險型樣,所以裡面的危險寫法(裸用全域協程、直接下 SQL)不會讓推送升成高風險、不會要求代碼審。
- 不出棧別題與情境題、不進角色鏡頭。
- 每支檔有家不要求它有守檔筆記。

2026-12-17 實測:對上面那條路徑,字面樣式說是測試、送檢範圍判斷說不送檢、每支檔有家說是測試。套件叫 `testing`、`abtest` 的不受影響。

## 根因

風險掃描、送檢範圍與測試地圖用的字面樣式,只看路徑裡有沒有 `test/` 或 `tests/` 這一段,不分那一段是原始碼集(`src/test`)還是原始碼根底下的套件資料夾。這個樣式比 Gradle 原始碼集的名字規則早很多,各棧共用。

專案宣告([[Projects/原始碼集專案宣告_計劃]])蓋不到:把資料夾宣告成正式碼只更正名字規則那一步,字面樣式照舊。那份計劃刻意這樣裁——送檢範圍與風險分級不讀宣告,只在提問類蓋掉字面樣式會變成半套生效。

## 現在怎麼繞

沒有設定可以繞。把套件改名(不叫 `test`、`tests`)是唯一的辦法。

## 什麼條件算修好

- 路徑裡 `src/<正式碼原始碼集>/<語言資料夾>/` 之後才出現的 `test`、`tests` 段,不再讓 Kotlin、Java 檔被當成測試;對上面那條路徑,風險型樣照掃、照算分級、照出題、照要求有家。
- 改之前認得的測試路徑一條都不能變成不認得(版型語料那支對照測試照綠)。
- 這會改風險分級與送檢範圍(`_stack_changed_ok`、`_is_code_file`),要過高風險的設計審;其他棧(Python、Node 的 `tests/` 是真的測試資料夾)不能受影響,所以條件要綁 Gradle 版面。
