severity: minor

**1. 分層與依賴方向:對齊。**
- `_pitfall_lint_not_in_tier_line` 放在 `_pitfall_tier_review_lines` 前面,同樣是 pitfalls 人讀輸出的小輔助函式(`scripts/lumos:69748` 對照 `scripts/lumos:69771`)。
- 它只由 `_pitfall_diff_mode` 呼叫(`scripts/lumos:70559`),呼叫方式跟 `_pitfall_tier_review_lines`(`scripts/lumos:70562`)一樣。
- 它讀設定用同檔的 `_lint_new_config(repo_root)["mode"]`,跟 `_lint_new_verdict`(`scripts/lumos:47610`)和 `_lint_new_wt_verdict`(`scripts/lumos:45752`)是同一個入口。
- 沒有跨層直呼,也沒有另一條讀設定的路。
- `_pitfall_diff_collect` 的改動(`scripts/lumos:70480` 附近)沿用原有的 `_push_gate_covers` 標記,JSON 欄位 `lint_not_in_tier` 放在 `lint_ran`、`lint_skipped` 旁邊。

**2. 命名與錯誤處理:大致對齊,有一處回傳形狀不同。**
- 函式名用 `_pitfall_` 前綴,跟同族一致。
- 函式內 `import os` 是本檔慣例,同樣寫法有 22 處(grep `^    import os$`)。
- 環境變數寫成 `os.environ.get("LUMOS_SKIP_LINT_NEW") == "1" or mode == "off"`,跟 `scripts/lumos:45755` 逐字同形,而且只認 `"1"`(`scripts/lumos:47613`)。
- 印給人看的路徑用 `_kill_esc(diff_range)`,跟同一支函式裡其他輸出一致(`scripts/lumos:70529`)。
- 測試改環境變數的寫法(先存舊值、`try/finally` 還原、舊值為 None 就 pop)跟 `scripts/test_lumos.py:75698` 的 S12 案例同一套。
- 不一致只有一處,見 F1。

**3. 第二種做法:沒有新增的第二套邏輯,只有一處測試輔助可能重複(F2)。**
- 環境變數與模式判斷是同一套 `LUMOS_SKIP_LINT_NEW`,加上 `_lint_new_config` 的 `mode`。這條判斷原本就在兩個 verdict 函式裡各寫一份,沒有共用函式,所以這是第三份行內寫法,不算另一種做法。
- 假檢查工具與臨時 repo 的寫法,最近的鄰居 `t_pitfalls_lint_gets_the_changed_files` 也是各自在函式內做,見 `scripts/test_lumos.py:17050`、`scripts/test_lumos.py:17105`。
- 圖譜筆記的前綴與必填鍵齊全:
  - WHY 行有 `[出處:]`、`[因:]`、`[不選:]`、`[代價:]`、`[test:]`。
  - PITFALL 行有 `[出處:]`、`[根因:]`、`[test:]`。
  - REVISIT 行寫法是 `REVISIT:2027-03-06 …`。
  - 跟 `CLAUDE.md` 的筆記前綴表一致。

## F1 新輔助函式回傳 str 或 None,鄰居回傳 list
severity: minor
blocking: 否
引句:「沒有沒算進去的命中回 None。後半句照新增告警閘的實際模式講」
file: `scripts/lumos:69748`、對照 `scripts/lumos:69771`
說明:`_pitfall_tier_review_lines` 是「沒東西就回 `[]`,呼叫端 `for _ln in … print`」。新函式改成回 `None`,呼叫端要多寫 `_lnt = …; if _lnt: print(_lnt)`(`scripts/lumos:70559-70561`)。結構沒錯,只是同一個位置的兩個兄弟輔助函式回傳形狀不一樣。

## F2 測試自己造假檢查工具與臨時 repo,沒用檔內已有的 `_lng_*` 輔助(⚠ 交編排者)
severity: minor
blocking: 否
引句:「def mkrepo(rel, cmd, prefix="gctl-tierlint-"):」
file: `scripts/test_lumos.py:75389`(`_lng_repo`)、`scripts/test_lumos.py:75401`(`_lng_fake_linter`)、`scripts/test_lumos.py:75429`(`_lng_declare`)
說明:
- 檔內已有「帶 git 的臨時 repo」與「寫 `.lumos/lint.json`」的輔助。
- 但這些輔助只認空白佔位 `{LINT_FILES}`,而新測試要驗逗號佔位 `{LINT_FILES_CSV}`,假檢查工具也要固定報第 1、2 行,所以不能直接套用。
- 最近的鄰居 `t_pitfalls_lint_gets_the_changed_files`(`scripts/test_lumos.py:17050`、`scripts/test_lumos.py:17105`)也是各自在函式內做。
- 我判成 minor:函式內自寫有鄰居可比,且 `_lng_*` 在檔案後段、屬 lint-new 測試組。
- 若編排者認為「已有輔助卻另造」要算第二種做法,那這條要升級成 major。我判不準,所以標 ⚠ 交你裁。

不對齊共 2 條,其中 major 0 條。(F2 標 ⚠ 交編排者裁)

我沒有動過 git,也沒有在任何既有工作樹跑 commit、reset、restore、checkout、switch、stash、branch。我只用 Read、grep 和 sed 讀檔,最後照字面指令把我的臨時目錄 `/tmp/lumos-seat-work/code-手跑分級跟推送閘一致/架構對齊-sonnet` 刪掉了。
