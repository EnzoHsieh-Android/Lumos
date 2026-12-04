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
  PITFALL:第一次 lumos init 結尾一定印「結尾自癒:補齊 installer 漏的 34 檔」,看起來像安裝器有漏 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T3] [根因:_vendor_toolchain 的結尾自癒迴圈其實是唯一的複製步驟,_scaffold_project 不複製工具檔;訊息沿用 bash 安裝器還在時的舊說法] [repro:新 git repo 跑 lumos init,看最後幾行] [修法:2026-12-04 第一次裝說裝入工具檔 N 支、既有專案分補齊缺的與換新,見 Systems/lumos-cli-lifecycle] [test:t_vendor_message_first_init_vs_refill]
---
# init印installer漏檔讓人以為安裝出錯

## 症狀

新 repo 跑 `lumos init`,輸出「結尾自癒:補齊 installer 漏的 34 檔 → scripts/lumos …」。第一次跑的人會以為安裝壞了一半。

## 根因

- 複製工具檔本來就只在 `_vendor_toolchain` 的「結尾自癒」迴圈做,每個新專案都會走到。
- 印那一行的字樣是安裝器還是 bash 腳本時代的說法,現在不成立。

## 現在怎麼繞

不用繞,行為正常;只是訊息誤導。

## 什麼條件算修好

第一次 init 的那一行改說「裝入工具檔 N 支」;只有既有專案補檔時才說「補齊缺的檔」。

## 修法(2026-12-04)

`_vendor_toolchain` 結尾的複製迴圈先看專案裡有沒有工具本體 `scripts/lumos`:沒有就是第一次裝,印「裝入工具檔 N 支」;既有專案分開印「補齊缺的 N 支工具檔 → …」與「換新 N 支工具檔 → …」;都一致時印「工具檔都跟來源一致」。`t_update_dry_run_lists_vendored_changes` 改成收這兩行比對預覽清單。測試:`t_vendor_message_first_init_vs_refill`。「第一次裝」看專案裡有沒有 `scripts/lumos`(工具本體),不看任一工具檔路徑在不在——專案自己剛好有一支同路徑的檔(例 `scripts/hooks/pre-commit`)時照樣說裝入,另一行講蓋掉了哪幾支。印這三種說明的那段在 `_print_vendored_copy`(從 `_vendor_toolchain` 抽出,免得主流程的分支數過新增告警閘的上限)。
