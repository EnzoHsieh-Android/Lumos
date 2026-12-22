---
type: issue
status: open
created: 2026-12-22
updated: 2026-12-22
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  PITFALL:lumos 有些取「改了哪幾行」的 git diff 呼叫只帶 --no-ext-diff、沒帶 --no-textconv,被審 repo 的 .gitattributes 指定 diff 驅動、使用者設定又有那個驅動的 textconv 時,lumos 會替它執行那支程式 [出處:2026-12-22 審查發現收成檢查規則代碼審 r1 資安席] [根因:守衛測試 t_lumos_content_diffs_all_disable_external_drivers 只要求 --no-ext-diff] [repro:臨時 repo 設 .gitattributes `*.kt diff=x` 與 diff.x.textconv 為會建記號檔的指令,用 _rg_hunks 那組參數(-M -U0 --no-color --no-ext-diff)取 .kt 差異,記號檔出現;加 --no-textconv 就不出現(2026-12-22 實跑)]
  REVISIT:2027-03-31 把全檔取內容差異的呼叫逐支補 --no-textconv(或改走 _ns_diff),守衛測試同時要求兩個旗標
---
# 取內容的差異呼叫沒全帶不執行textconv

## 症狀

`git diff` 有兩種會替使用者執行外部程式的設定:外部比對程式(`diff.external`、`diff.<驅動>.command`)與內容轉換(`diff.<驅動>.textconv`)。lumos 的守衛測試只要求取差異帶 `--no-ext-diff`,擋得到前一種、擋不到後一種。git 官方的安全邊界文件把 textconv 列為「會執行設定裡的指令」的路徑,對不信任的 repo 取差異要自己關掉。

全檔取差異的呼叫大約 52 處,絕大多數只取檔名(`--name-only`、`--name-status`),不經過 textconv;真正取內容、又沒帶 `--no-textconv` 的是少數,例:`_rg_hunks` 算 Kotlin／Java 改到哪幾行的那支呼叫。

## 根因

守衛測試只要求 `--no-ext-diff`,只帶一個旗標的取差異寫法不會被擋。工具鏈有現成的 `_ns_diff`(`_NS_DIFF_ARGS` 已含 `--no-textconv`),但不是每處都改用它。

## 現在怎麼繞

lumos 的威脅模型是單人自用:被審 repo 是自己的,`.gitattributes` 與 git 設定也是自己寫的,實際被利用的前提很窄。審查發現收成檢查規則那個功能自己的取差異已改走 `_ns_diff`;其他地方等這篇修。

## 什麼條件算修好

- 取內容的差異呼叫全部帶 `--no-textconv` 或改走 `_ns_diff`。
- 守衛測試 `t_lumos_content_diffs_all_disable_external_drivers` 同時要求兩個旗標,拿掉任一處的 `--no-textconv` 會紅。

來源:git 安全邊界文件 https://man7.org/linux/man-pages/man7/gitsecurityboundary.7.html
