---
type: issue
status: done
created: 2026-12-04
updated: 2026-12-04
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/done
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:新專案根跑 lumos install 只裝全域,不提專案要 lumos init;enforcement 再建議 install --force,兩處都沒指到 init [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T1、T2] [根因:cmd_install 不看目前目錄是不是沒接上的專案;cmd_enforcement 結尾只要有一層沒生效就固定建議 install --force,不分沒 init 與沒裝機器層] [repro:新 git repo 根跑 lumos install 再 lumos enforcement] [修法:2026-12-04 install 結尾與 enforcement 都改指 lumos init,見 Systems/lumos-cli-lifecycle] [test:t_install_hints_init_in_uninit_repo]
---
# 新專案跑install不會提示要init

## 症狀

新專案在根目錄跑 `lumos install`,只印全域技能、外掛、掛鉤;專案沒有 CLAUDE.md、沒裝 pre-commit/pre-push,enforcement 5/10。接著 enforcement 結尾建議「在專案根跑一次 `lumos install --force`」,照做仍然沒接上。提醒要跑 `lumos init` 的那句只在 `cmd_bootstrap` 裡。

## 根因

- `cmd_install` 只做全域捷徑、技能、全域掛鉤與 PATH 檢查,不判斷目前目錄。
- `cmd_enforcement` 結尾的修法建議是固定一句,不看缺的是專案層(沒 CLAUDE.md、沒專案掛鉤)還是機器層。

## 現在怎麼繞

新專案一律跑 `lumos init`。

## 什麼條件算修好

在還沒 init 的 git repo 根跑 `lumos install` 會多印一句「這個專案還沒接上,跑 lumos init」;enforcement 在沒有 CLAUDE.md、專案掛鉤 inactive 時建議 `lumos init`。各有一支測試釘住。

## 修法(2026-12-04)

`cmd_install` 結尾呼叫 `_install_project_hint`:目前目錄在還沒接上的 git 專案裡(沒圖譜或沒 vendored `scripts/lumos`)就印「這個專案還沒接上…lumos init」;`cmd_enforcement` 在 `_project_unwired` 或沒 CLAUDE.md、且兩道 git 掛鉤 inactive 時改建議 `lumos init`。測試:`t_install_hints_init_in_uninit_repo`、`t_enforcement_suggests_init_when_project_unwired`。脈絡寫在 [[Systems/lumos-cli-lifecycle]]。
