---
type: issue
status: resolved
created: 2026-12-27
updated: 2026-12-27
aliases: []
about_code:
  - scripts/templates/android-e2e-run.sh
tags:
  - type/issue
  - status/resolved
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:Android 端到端驗收的建置其實失敗、指令卻回 0 時,會拿上次留下的舊 APK 驗過並記成通過 [出處:2026-12-27 iOS 端到端驗收代碼審 r1 執行腳本席;同一天在 Android 腳本上重現] [根因:腳本建置前沒把舊 APK 移開,只看回傳碼與檔在不在] [觸發:build 接了管線把失敗吃掉,或產物改放別處而 apk 沒跟著改] [不適用:建置指令真的回非 0,那會記成建置沒成、不給通過] [test:t_android_e2e_stale_apk] [修法:建置前先移開 apk 指的檔,它要是 git 忽略的產物]
  SEE:[[Systems/android-e2e-acceptance]]
related:
  - "[[Projects/iOS端到端驗收_計劃]]"
  - "[[Systems/ios-e2e-acceptance]]"
---
# Android端到端驗收建置沒成也可能拿舊APK驗過

白話:驗收會說「這一版通過」,但手機上跑的其實是上一次建的 App。

## 症狀

- `build` 接了管線(例如接一支整理輸出的工具)而沒加 `set -o pipefail`,編譯失敗時指令照樣回 0;上次的 APK 還在,就被裝上去驗,紀錄寫通過。
- 產物換了資料夾、設定的 `apk` 沒改,也一樣。

## 根因

- 腳本跑完 `build` 只看回傳碼與 `apk` 指的檔在不在,分不出那個檔是不是這次建的。三份雜湊只證明裝上去的跟那個檔相同。

## 同一支腳本另外兩處

iOS 那支同一輪改了,Android 沒改:

- 還在開跑前檢查時被中斷,會印一長串錯誤堆疊、回 1;說明寫的是回 2。
- 有截圖的專案在流程途中被中斷,結果是「沒過」而不是「沒判完」(判定把沒跑到的截圖算沒過)。按功能跑時,這會蓋掉同一版先前的通過。

## 怎麼修的

- 建置前先把設定的 APK 移到這次的產物資料夾,建成了才刪;建不出來就記沒判完,不安裝、不跑流程。
- 開跑前被中斷回 2、說沒寫任何東西。
- 截圖沒跑到算沒判完。先前的通過留不留改成一條規則:看過紅就不留,還沒看到紅就被中斷才留([[Projects/Android端到端驗收_計劃]] 決策 d2)。
- 修的時候另外找到的:整套跑被中斷也會蓋掉先前的通過;第一次沒過、重跑被中斷會記成沒過;建置回失敗還是裝舊檔跑完流程;跑紅了沒提交紀錄,推送照放。前兩個與最後一個 iOS 也有,一起修了。

## 還留著的

- 建置指令自己把舊檔複製到設定的位置時抓不到,寫法見 [[Systems/android-e2e-acceptance]] 與技能說明。
