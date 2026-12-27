---
type: issue
status: open
created: 2026-12-27
updated: 2026-12-27
aliases: []
about_code:
  - scripts/templates/android-e2e-run.sh
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:Android 端到端驗收的建置其實失敗、指令卻回 0 時,會拿上次留下的舊 APK 驗過並記成通過 [出處:2026-12-27 iOS 端到端驗收代碼審 r1 執行腳本席;同一天在 Android 腳本上重現] [根因:腳本建置前不清掉舊 APK,只看回傳碼與檔在不在] [觸發:build 接了管線把失敗吃掉,或產物改放別處而 apk 沒跟著改] [不適用:建置指令真的回非 0,那會記成建置沒成、不給通過] [repro:build 寫 `false | cat`、build/app.apk 放一份舊檔,跑 android-e2e-run.sh 印「通過」回 0] [修法:照 iOS 那支,建置前先刪掉 apk 指的檔,它要是 git 忽略的產物]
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

## 現在怎麼繞

- `build` 不接管線,或在前面加 `set -o pipefail;`。

## 什麼條件算修好

- `build` 回 0 而這次沒有產生新的 APK 時,驗收不給通過。
- 沒一起改是因為 iOS 那次的範圍寫明 Android 行為不變;要另開一次改動,並在實機上重跑過。
REVISIT:2027-01-31 Android 腳本要不要照 iOS 補上「建置前先刪舊 APK」與上面兩處
