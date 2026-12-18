---
type: issue
status: open
created: 2026-12-18
updated: 2026-12-18
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:Gradle 專案放子資料夾的專案,帶 --repo 指到子資料夾跑推送前檢查,或站在子資料夾跑實機驗收的設定檢查,都不會講站錯資料夾 [出處:2026-12-18 [[Projects/子資料夾裡的Gradle根_計劃]] 設計審第一輪正確性、邊界、整合三席] [根因:code-loop check 帶 --repo 時把給的資料夾原樣當 repo 根、不往上找;macrobench --check-config 只看給的資料夾有沒有設定檔] [repro:設定放 git 根的專案,在 android/ 裡跑 lumos macrobench --check-config 印「這個專案沒有 .lumos/macrobench.json;門檻檔合格」回 0;lumos code-loop check --repo android 的實機驗收那一道判成不用驗]
related:
  - "[[Projects/子資料夾裡的Gradle根_計劃]]"
---
# 站錯資料夾時code-loop_check與設定檢查不出聲

## 症狀

- 設定(`.lumos/macrobench.json`)放 git 根、Gradle 專案放 `android/` 的專案:
  - `lumos code-loop check --repo android`:實機驗收那一道在子資料夾讀不到設定,判成不用驗;其他每一道算的範圍也是錯的(它把子資料夾當成整個 repo)。
  - 在 `android/` 裡跑 `lumos macrobench --check-config`:印「這個專案沒有 .lumos/macrobench.json;門檻檔合格」、回 0。它有講出沒有設定檔,但沒講 git 根有。
- `lumos android-e2e` 的六個子指令已經會擋(計劃 [[Projects/子資料夾裡的Gradle根_計劃]]);這篇記的是沒一起處理的兩條路。

## 根因

- `code-loop check` 不帶 `--repo` 時自己往上找 `.git`,帶了就原樣用。
- 設定檢查只看給的資料夾。

## 現在怎麼繞

- 推送前掛鉤與不帶 `--repo` 的 `code-loop check` 不受影響(都從 git 根算)。手動跑時不要把 `--repo` 指到子資料夾。
- 範本腳本在子資料夾跑時,設定檢查那一步會過、下一步讀設定會擋(訊息是讀不了設定)。

## 什麼條件算修好

- `code-loop check --repo <子資料夾>` 在給的資料夾不是 git 工作樹最上層時講出來(擋下或自己改用最上層,要先決定哪一種)。
- `macrobench --check-config` 在給的資料夾沒有設定檔、而它所在的 git 根有時,訊息點名 git 根。
