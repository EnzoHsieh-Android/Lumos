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
  PITFALL:接上判準不看 scripts/hooks、取 git 根會吃掉目錄名的結尾換行、enforcement 在 docs/ 讀不了時 traceback,三個小邊界在新專案接入修補代碼審第 4 輪延後未修 [出處:2026-12-04 新專案接入修補代碼審第 4 輪邊界、通才、合約、資源、架構對齊、正確性席] [根因:_project_wire_cmd 只看圖譜、scripts/lumos、CLAUDE.md;取 git 根用 rstrip 而非只去一個換行;cmd_enforcement 呼叫判準沒包 OSError] [repro:專案有圖譜、scripts/lumos、CLAUDE.md 但沒有 scripts/hooks,跑 lumos bootstrap 看 core.hooksPath 被設到不存在的目錄]
---
# 接上判準與取git根的剩餘小毛病

## 症狀

新專案接入修補代碼審第 4 輪的 minor,人裁不在那次改(改程式就要再審一輪),集中記在這裡:
- 有圖譜、`scripts/lumos`、CLAUDE.md 但沒有 `scripts/hooks` 的半裝專案:bootstrap 把 `core.hooksPath` 設到不存在的目錄並印成功(修補前用 merge-claude-settings.py 判,會教補齊)。
- 取 `git rev-parse --show-toplevel` 用 `rstrip("\n")`,目錄名以換行結尾時被吃掉;install 提示與 bootstrap 改了,cmd_init、cmd_teardown、cmd_deinit 仍用 `.strip()`,同一目錄可能算出不同的根。
- `lumos enforcement` 在 `docs/` 讀不了時,接上判準的呼叫沒包 OSError,traceback 回 1(install 提示有包)。
- 已 vendor 的舊專案只缺 CLAUDE.md 時,bootstrap 從接 hooks 變成教 init --force(刻意的判準改變,沒有測試釘住)。
- 開場掛鉤提醒只寫「缺工具檔的是 init --force」,沒提缺 CLAUDE.md;Systems/lumos-cli-lifecycle 的 bootstrap 分流 KEY 行與 Projects/bootstrap一鍵對稱_計劃 仍寫舊判準(看 merge-claude-settings、中間態教 lumos init)。

## 根因

見摘要。卷證在 governance/review-reports/code-新專案接入修補/r4-intake.md〈建議修法〉。

## 現在怎麼繞

半裝專案跑 `lumos init --force` 補齊工具檔與掛鉤;其他幾項不影響一般專案。

## 什麼條件算修好

接上判準把 `scripts/hooks` 算進缺什麼;取 git 根全檔統一只去一個結尾換行;enforcement 判準呼叫包 OSError;補缺 CLAUDE.md 的 bootstrap 案例;提醒與筆記說法照現行判準改寫。每項各補一個會翻紅的案例。
