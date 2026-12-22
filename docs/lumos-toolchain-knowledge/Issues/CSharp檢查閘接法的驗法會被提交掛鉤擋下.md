---
type: issue
status: open
created: 2026-12-22
updated: 2026-12-22
aliases: []
about_code:
  - skills/csharp-idioms/SKILL.md
  - scripts/hooks/pre-commit
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:照 C# 技能文件〈檢查閘接法〉最後一條驗接法(開分支、加一條沒用到的變數、提交、跑新增告警閘),在裝了提交掛鉤的專案會在提交那一步被擋 [出處:2026-12-22 [[Projects/iOS新增告警接SwiftLint_計劃]] 代碼審兩輪的審查員] [根因:提交掛鉤擋「改了程式、沒動筆記」的提交,不分分支;初始化預設會裝這道掛鉤] [repro:在初始化過、裝了掛鉤的 C# 專案只改一支 .cs 後提交]
related:
  - "[[Projects/iOS新增告警接SwiftLint_計劃]]"
  - "[[Projects/CSharp檢查閘真的擋_計劃]]"
---
# CSharp檢查閘接法的驗法會被提交掛鉤擋下

## 症狀

照技能文件驗接法時,實驗用的提交被擋,訊息說改了程式碼但筆記沒動。擋得響亮,不會靜默出錯,但照文件走不下去。

## 根因

那道掛鉤看的是這次提交的檔案,開哪個分支都一樣。Swift 那邊同樣的步驟由代碼審第 1 輪的審查員實跑過會被擋;C# 這邊是讀掛鉤的副檔名清單判的(含 .cs),沒有另外實跑。

## 現在怎麼繞

不要提交,直接拿還沒提交的改動去比:

```
lumos lint-new --diff "HEAD..$(git stash create)"
```

Swift 的〈檢查閘接法〉已經這樣教,2026-12-22 用 SwiftLint 實測擋得下。C# 這條路沒有實測過。

## 什麼條件算修好

在 C# 專案實跑一次上面那條確認擋得下,再把 C# 技能文件那一條改成同樣的教法。
