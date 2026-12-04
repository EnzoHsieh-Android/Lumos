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
  PITFALL:專案層齊了(有圖譜、scripts/lumos、CLAUDE.md)但 core.hooksPath 沒設(例:剛 clone 下來,git 設定不跟著 clone)時,lumos enforcement 建議 lumos install --force,照做兩道 git 掛鉤仍 inactive [出處:2026-12-04 新專案接入修補代碼審第 2 輪正確性席] [根因:cmd_enforcement 在專案層齊了時固定建議 install --force,install 只裝機器層、不設專案的 core.hooksPath] [repro:接上過的專案 git config --unset core.hooksPath 後跑 lumos enforcement,照建議跑 lumos install --force 再跑一次 enforcement]
---
# enforcement對新clone專案教install--force接不上掛鉤

## 症狀

接上過的專案在另一台機器 clone 下來、或有人 `git config --unset core.hooksPath` 之後,`lumos enforcement` 列出兩道 git 掛鉤 inactive,結尾建議 `lumos install --force`。照做之後掛鉤仍是 inactive。

## 根因

`cmd_enforcement` 只在專案層沒接上(`_project_wire_cmd` 回指令)時改建議 init;專案層齊了就固定建議 install --force,而 install 只裝機器層,不碰專案的 `core.hooksPath`。這是新專案接入修補之前就有的行為,那次修補沒有改它。

## 現在怎麼繞

在專案根跑 `lumos bootstrap`(已是專案時會重設 `core.hooksPath`)或 `lumos update`。

## 什麼條件算修好

專案層齊了、兩道掛鉤都 inactive 時,enforcement 給的那一句照做之後掛鉤會變 active。要注意:不能改成一律教 `lumos init --force`——專案自己設了別的 `core.hooksPath`(例 `.husky`)時,init 會不出聲地蓋掉它。
