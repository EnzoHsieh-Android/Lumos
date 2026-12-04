---
type: issue
status: open
created: 2026-12-04
updated: 2026-12-04
aliases: []
about_code:
  - scripts/lumos
  - scripts/hooks/claude/lumos-entry-hook.py
tags:
  - type/issue
  - status/open
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:scripts/lumos 取 git 根已統一只去一個結尾換行(_git_line),但四支 Claude 掛鉤檔取根仍用 strip/rstrip,目錄名以換行結尾的 repo 裡開場提醒讀不到專案、靜默略過;另有三處 git 路徑旗標與結構守衛的縫 [出處:2026-12-04 代碼審 code-接上判準小毛病 r1 正確性席 F2、F3,架構對齊席 A1–A3,放行延後] [根因:掛鉤是獨立複本、匯入不到 _git_line;結構守衛只掃 scripts/lumos 的雙引號 --show-toplevel 字面、往後看 8 行、只認 strip/rstrip] [repro:建目錄名 nl 加一個換行的 git repo,載入 lumos-entry-hook.py 呼叫 _repo_root 得到去掉換行的不存在路徑]
---
# 取git路徑去尾寫法剩餘不一致

## 症狀

[[Issues/接上判準與取git根的剩餘小毛病]] 把 scripts/lumos 的取 git 根統一走 `_git_line`(只去 git 加的那一個換行),代碼審 r1 點出還沒統一的幾處,這次不修(人交代修補只修被點名的 major、不擴範圍):

- 四支掛鉤檔取根仍用 strip 或 rstrip:`scripts/hooks/claude/lumos-entry-hook.py` 的 `_repo_root`、`ci-status-hook.py`、`_hookevent.py`、`check-graph-sync.py` 的取根段。目錄名以換行結尾的 repo 裡,開場提醒算出的根不存在、靜默略過。
- scripts/lumos 另有三處 git 路徑旗標用 strip 或 rstrip:`_events_root` 的 `--git-common-dir`、lint 工作樹判「正在合併/變基」的 `--git-path`、`cmd_spec_freeze` 的 `--show-prefix`。輸出結尾固定是 `.git`、狀態檔名或 `/`,strip 跟只去一個換行結果相同,目前沒有行為差別,只是寫法兩套。
- `t_git_toplevel_keeps_dir_name_trailing_newline` 的結構守衛只掃 scripts/lumos、只認雙引號字面 `"--show-toplevel"`、往後看 8 行、只認 strip/rstrip;改成 `splitlines()[0]` 或拖過 8 行才去尾的寫法照綠。行為測試只蓋 install 提示、init、deinit、teardown、bootstrap 五個指令。

## 根因

見摘要。卷證在 governance/review-reports/code-接上判準小毛病/r1-intake.md。

## 現在怎麼繞

目錄名不要以換行或空白結尾;一般專案不受影響。

## 什麼條件算修好

掛鉤檔取根各自改成只去一個換行(`_wt_changed_nofilter` 那對逐字複本兩份要一起改);三處路徑旗標統一寫法;結構守衛涵蓋掛鉤檔與 splitlines 這類寫法,或改成行為測試。每項各補一個會翻紅的案例。
