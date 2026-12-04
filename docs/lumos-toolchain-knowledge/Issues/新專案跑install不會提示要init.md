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

`cmd_install` 結尾呼叫 `_install_project_hint`,`cmd_enforcement` 在兩道 git 掛鉤都 inactive 時,兩處共用 `_project_wire_cmd` 判「還要跑哪一句才接得上」:沒有圖譜給 `lumos init`;有圖譜、但缺 vendored `scripts/lumos` 或 CLAUDE.md 給 `lumos init --force`(不帶 --force 的 init 在既有圖譜上只刷紀律區塊就結束,`init --no-hooks` 只建圖譜的專案照 `lumos init` 做會原地打轉);都齊了不提示,enforcement 照舊建議 install --force。根目錄本身就是圖譜的獨立圖譜 repo 不算沒接上(叫它 init --force 會在裡面再長一個圖譜)。install 這句是 ⚠ 提醒,跟同一指令的 PATH 提醒一樣走 stderr,印出的專案路徑過 `_kill_esc`(目錄名帶換行或控制碼不能偽造出假指令行);目前目錄已被刪掉時不提示、install 照舊回 0。`lumos bootstrap` 的「有圖譜、缺工具檔」中間態也改用同一判準教 `lumos init --force`(獨立圖譜 repo 說本身就是圖譜、不教);bootstrap 第 2 步的 install 子行程改在來源目錄跑,不再對同一個專案另印一次提示。開場掛鉤的「防護沒生效」提醒改成叫人看 `lumos enforcement` 給的那一句,不再一律說 install --force。測試:`t_install_hints_init_in_uninit_repo`、`t_enforcement_suggests_init_when_project_unwired`、`t_enforcement_suggestion_follows_each_condition`(每個條件單獨決定結果)、`t_wire_suggestion_actually_wires_half_project`(照建議的那句真跑一次,要真的接上)、`t_wire_cmd_edges_standalone_vault_and_odd_paths`(獨立圖譜、怪名路徑、目前目錄被刪)、`t_bootstrap_autoinit`(中間態教 --force、獨立圖譜、--init 不重複提示)、`t_entry_hook_enforcement_alert`。脈絡寫在 [[Systems/lumos-cli-lifecycle]]。
