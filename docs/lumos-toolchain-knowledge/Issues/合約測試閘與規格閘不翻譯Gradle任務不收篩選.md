---
type: issue
status: done
created: 2026-12-19
updated: 2026-12-19
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/done
  - scope/guards-gates
related:
  - "[[Projects/模組種類看旁證與任務不收篩選要講_計劃]]"
summary: |-
  FLAG:TECHNICAL
  PITFALL:Android 模組的測試指令寫成「模組:test 帶 --tests」而事前認不出它是 Android 時,合約測試閘與規格閘只把那一次當成紅,不講 Gradle 那句話的意思與該改成哪一種任務 [出處:[[Projects/模組種類看旁證與任務不收篩選要講_計劃]]〈不做〉,設計審第二輪邊界席] [根因:翻譯只接在殺傷力驗證「基準不綠」的兩處;合約測試閘與規格閘判紅走另一支判「這一次有沒有測試結果」的函式,它對 Kotlin 測試平台一律答判不出、照舊當紅] [repro:測試指令寫 ./gradlew :feat:test --tests '*{method}',feat 模組的建置檔只有自家外掛名、資料夾裡沒有清單檔、資源資料夾與裝置測試原始碼集;跑 lumos bound-tests,輸出只有 Gradle 原句、沒有改法] [修法:2026-12-19 照 Projects/測試沒跑或跑壞時輸出講原因_計劃 範圍 1、2 修好,判紅說明與規格閘都先講改法那一句]
---
# 合約測試閘與規格閘不翻譯Gradle任務不收篩選

> 白話:Gradle 說「這個任務不收 `--tests`」時,殺傷力驗證那條路會多講一句「改成帶變體的單元測試任務」;另外兩條也會跑測試指令的路(推送前跑合約綁的測試、規格閘跑條款的測試)還不會講。

## 症狀

Android 模組的 `test` 是把各變體的單元測試串起來的總任務,不收 `--tests`。測試指令寫成 `./gradlew :<模組>:test --tests '*{method}'` 時,Gradle 回兩行:

```
Problem configuring task :<模組>:test from command line.
> Unknown command-line option '--tests'.
```

- 殺傷力驗證(合約配方、人裁、選擇點)在基準不綠時,說明欄與失敗摘錄會帶一句翻譯(哪個任務、改成什麼)。
- 合約測試閘與規格閘碰到同一段輸出,只當成一次紅,照舊印輸出的最後幾行,不講改法。

這一段是照程式讀出來的(2026-12-19),上面的重現步驟沒有實際跑過。

## 根因

翻譯那支函式只在殺傷力驗證的兩個「基準不綠」出口被叫到。合約測試閘與規格閘判紅之後會問「這一次是不是測試指令自己沒跑起來」(`_run_no_result`);它目前只認 C# 的結果檔與 Python 的輸出樣式,Kotlin 測試平台一律答判不出,所以不會改判、也不會多講話。

## 現在怎麼繞

看到上面那兩行就把測試指令的任務改成帶變體的單元測試任務(例 `test<Variant>UnitTest`;有 flavor 時 `test<Flavor>DebugUnitTest`;`./gradlew tasks --all` 看實際名稱)。事前認得出是 Android 的模組(建置檔有 Android 外掛字樣,或模組資料夾有清單檔、資源資料夾、裝置測試原始碼集),人裁與選擇點在跑之前就會擋下並講改法。

## 什麼條件算修好

合約測試閘與規格閘的輸出碰到那兩行時,也印同一句翻譯(共用殺傷力驗證那支函式,不另寫一套);規格閘那條路另要決定這種「指令沒跑起來」算不算弱證據。

## 怎麼修好的(2026-12-19)

照 [[Projects/測試沒跑或跑壞時輸出講原因_計劃]] 範圍 1、2 修:

- 合約測試閘判紅時,說明欄從「輸出最後 120 字」改成先放共用的失敗原因(Gradle 說篩選對不到那一行、任務不收 `--tests` 時的改法那一句),再接挑出的關鍵行與結尾;翻譯共用殺傷力驗證那支函式,沒有另寫一套。
- 規格閘(條款、相依回歸、推送前)與修正關卡:Gradle 系平台的輸出裡有「任務不收 `--tests`」或「No tests found for given includes」、而且沒有任何逐支測試結果行時,判成「測試指令自己沒跑起來」,改判弱證據、不再當紅;說明同樣先放改法那一句。有逐支結果行(例如真的有一支紅)時照舊判紅。
- 測試:`t_bound_tests_red_why_excerpt`、`t_run_no_result_gradle`。

