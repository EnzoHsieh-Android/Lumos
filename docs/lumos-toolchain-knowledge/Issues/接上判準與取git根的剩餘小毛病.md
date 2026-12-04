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
  PITFALL:接上判準不看 scripts/hooks、取 git 根會吃掉目錄名的結尾換行、enforcement 在 docs/ 讀不了時 traceback,三個小邊界在新專案接入修補代碼審第 4 輪延後,2026-12-04 已修(見〈修法〉) [出處:2026-12-04 新專案接入修補代碼審第 4 輪邊界、通才、合約、資源、架構對齊、正確性席] [根因:_project_wire_cmd 只看圖譜、scripts/lumos、CLAUDE.md;取 git 根用 rstrip 而非只去一個換行;cmd_enforcement 呼叫判準沒包 OSError] [repro:專案有圖譜、scripts/lumos、CLAUDE.md 但沒有 scripts/hooks,跑 lumos bootstrap 看 core.hooksPath 被設到不存在的目錄]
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

## 修法(2026-12-04)

- **接上判準看掛鉤目錄**:`_project_wire_cmd` 的缺項多一個「沒有掛鉤目錄 scripts/hooks」。install 結尾提示、enforcement 建議、bootstrap 分流與 bootstrap auto-init 後的完整性檢查都走這一支,一起跟上;半裝專案改教 `lumos init --force`,不再把 core.hooksPath 設到不存在的目錄。測試:`t_wire_judgment_counts_missing_hooks_dir`。
- **取 git 根只去一個換行**:新增 `_git_line`(字串與位元組都收,只去 git 加的那一個結尾換行),scripts/lumos 裡每個 `--show-toplevel` 取用點(install 提示、bootstrap、cmd_init、cmd_teardown、cmd_deinit,以及派工鏡頭、筆記形狀、測試對照表、接手視圖等)一律改走它;`_git_toplevel` 原本就只去一個換行,也改用同一支。例外是 `_wt_changed_nofilter`:它跟收工點名鉤子裡那份是逐字複本(`t_lwt_r3_nofilter_verbatim` 比全文,鉤子匯入不到 `_git_line`),兩份都留原本同語意的手寫去尾,不改走它(代碼審 code-接上判準小毛病 r1 正確性席 F1:只改主程式那份,逐字守衛翻紅)。掛鉤檔與其他 git 路徑旗標的去尾寫法見 [[Issues/取git路徑去尾寫法剩餘不一致]]。測試:`t_git_toplevel_keeps_dir_name_trailing_newline`(含已知例子、五個指令在目錄名以換行結尾的 repo 上的行為,與「取用點後面不再出現 strip/rstrip」的結構守衛;前置斷言拿解開捷徑後的路徑比 git 印的根——macOS 暫存目錄 /var 是 /private/var 的捷徑,git 印解開後的路徑,直接拿暫存路徑比在本機恆紅)。
- **enforcement 判準呼叫包 OSError**:比照 install 提示,讀不了 `docs/` 時退回一般建議、不 traceback。測試:`t_enforcement_survives_unreadable_docs`。
- **只缺 CLAUDE.md 的 bootstrap 釘住**:已 vendor 的舊專案只缺 CLAUDE.md 時教 `lumos init --force`、不接 hooks(刻意的判準改變)。測試:`t_bootstrap_vendored_project_missing_only_claude_md`。
- **提醒與筆記說法**:開場掛鉤提醒改成「有圖譜但缺工具檔、掛鉤目錄或 CLAUDE.md 的是 lumos init --force」(測試:`t_entry_hook_enforcement_alert` 加一條);[[Systems/lumos-cli-lifecycle]] 的 bootstrap 分流 KEY 行與 WHY 行、[[Projects/bootstrap一鍵對稱_計劃]] 的分流 KEY 行與分流表照現行判準改寫。
- 既有測試的「已接上」現場(`t_install_hints_init_in_uninit_repo`、`t_wire_cmd_edges_standalone_vault_and_odd_paths`、`t_enforcement_suggestion_follows_each_condition` 第 ③ 組)補建 scripts/hooks,斷言不變。
