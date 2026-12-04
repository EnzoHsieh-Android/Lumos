---
type: issue
status: open
created: 2026-12-04
updated: 2026-12-04
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:第一次 lumos init 結尾一定印「結尾自癒:補齊 installer 漏的 34 檔」,看起來像安裝器有漏 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T3] [根因:_vendor_toolchain 的結尾自癒迴圈其實是唯一的複製步驟,_scaffold_project 不複製工具檔;訊息沿用 bash 安裝器還在時的舊說法] [repro:新 git repo 跑 lumos init,看最後幾行]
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
