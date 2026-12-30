---
type: issue
status: open
created: 2026-12-28
updated: 2026-12-28
aliases: []
about_code: []
tags:
  - type/issue
  - status/open
  - scope/platform
summary: |-
  PITFALL:照 Windows 支援那篇筆記做,會以為沒裝 python 就沒有跳過帳 [出處:代碼審 code-跳過說實話 第一輪通才席 F2] [根因:提交後掛鉤 2026-12-28 起不叫 python,那篇的已知限制與「git hooks」兩段還是 2026-06 的寫法;同一段說推送前找不到 python 會放行也早已過期] [觸發:要在 Windows 上查跳過帳或掛鉤行為] [不適用:查其他安裝細節] [repro:讀 [[Systems/native-windows-support]] 的「git hooks」與「已知限制」兩段,對照 scripts/hooks/post-commit]
---
# Windows筆記還說提交後掛鉤要用Python

## 症狀
[[Systems/native-windows-support]] 有兩處說提交後掛鉤要靠 python 才寫得了跳過帳,現在相反:那支完全不叫 python。

## 根因
[[Projects/跳過說實話_計劃]] 把寫帳改成純 shell。那篇不是任何一支掛鉤檔的家,跟著改會被「每支檔有家」擋下,而且同一段還有別的過期說法,要整段一起對。

## 現在怎麼繞
以掛鉤程式與 [[Systems/reversibility-governance-ledger]] 為準。

## 什麼條件算修好
那兩段照現在的掛鉤行為重寫(或改成只連到各支掛鉤的家)。
