severity: clean

整份 diff 沒有「第二種做法」,也沒有跨層直呼。我對照鄰居檔後沒找到不一致。

## 問 1 分層與依賴方向:對齊

- 新增的 `_CDIFF_GETTERS`、`_CDIFF_SEQ_ENDS`、`_content_diff_unguarded` 放在測試總檔的模組層,緊貼被改測試之前。
  - 鄰居的寫法一樣:模組層常數加專題前綴(`_RC_`、`_MR_`、`_ARCH_`、`_NOTE_REREAD_`),輔助函式放在使用它的測試前面。
  - 對照:`scripts/test_lumos.py:4558`、`:9115`、`:15800`。
- 輔助函式在函式內寫 `import ast as _ast`,跟既有的 ast 守衛測試一致。對照 `scripts/test_lumos.py:17514`、`:15655`、`:72699`。
- 掃描對象仍然只有 `Path(GRAPHCTL)`,也就是 `scripts/lumos`,跟修前一樣。
- 輔助函式只呼叫標準庫 `ast`,被改寫的那一支測試呼叫它。
- `scripts/lumos` 的 39 處補旗標都留在原來的包裝器裡,沒有繞過包裝器直呼。
  - 包裝器有 `_nodehome_git`、`_ns_git`、`_lens_git`、`_fix_git_z`、`_testmap_git` 和直接 `subprocess.run`。
  - 旗標位置跟既有帶旗標的呼叫相同,緊接在 `"diff"` 後面。對照 `scripts/lumos@51b8c7b11:43483`、`:75129`、`:60845`。

## 問 2 命名與錯誤處理:對齊

- 命名沿用專題前綴加大寫常數、底線開頭的小寫函式。
- 斷言用 `check(名稱, 條件, 細節)`,`print("  ✓ t_...")` 收尾,跟 `t_sync_nudge_blocks_every_listed_unsafe_git_config`(約 `:83700-83775`)同形。
- 「真實程式拿掉旗標就翻紅」的做法是改寫原始碼字串再重掃,專案其他守衛也有類似的翻紅釘。
- 判法函式回傳 `[(行號, 摘要)]`,不丟例外、不印日誌,跟既有的掃描輔助函式一樣。

## 問 3 第二種做法:對齊

- 旗標補法:39 處都寫成 `"diff", "--no-ext-diff", ...`,跟既有的 `_lens_git(..., "diff", "--no-ext-diff", ...)` 同形。
  - 只補 `--no-ext-diff`、不補 `--no-textconv`,是議題與 WHY 裡寫明的取捨(只取檔名的呼叫不需要)。
  - 既有的 `--no-ext-diff --no-textconv` 成對寫法保持不變。
- 筆記作廢行:四篇 Systems 的舊 PITFALL 都換成 `[防回歸:無 已作廢] [status:superseded] [被取代:[[…]]]`。
  - 對照 `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:33`、`Systems/test-guard.md:23`、`Systems/kotlin規則包.md:80`。
  - 前綴表的規定也符合:`[被取代:]` 有填,`[防回歸:]` 補上取代 `[test:]` 的位置。
  - `[防回歸:無 …]` 在修前提交的 `Systems/規格閘.md:244` 已有用例。
- 新 WHY 行(`Systems/guard-kill.md`)帶 `[出處:][因:][不選:][代價:][test:]`,符合前綴表。
- 新 Issue 筆記用 `FLAG:TECHNICAL` 加 `PITFALL:`,Issues 目錄下已有 123 處 `FLAG:TECHNICAL`,不是新寫法。
- `Systems/hook信任邊界.md` 的正文保留舊說法並註明改了什麼,跟既有「正文記做法改了」的寫法一致。
- `scripts/lumos` 的 `_situation_rule_check` docstring 改了一句,跟周圍的註解風格沒有衝突。

## 修補鏡頭(修前 1b4373d5 → 修後 e3e16a59)

- 修補引入的新寫法:沒有。
  - 修後的 `guarded(owner, n)` 取代了修前的 `header()` 加 `guarded(scope)`,是同一個輔助函式內部的改寫,沒有新增第二套判法。
  - 文件字串、Issue、WHY 行和 Systems 筆記同步改了說法。
- 修補處相鄰的既有寫法:仍然一致。
- 同一處在修前與修後:
  - 修前:旗標只要出現在範圍內任何位置就算有防護。
  - 修後:旗標要排在 `"diff"` 之後,並直接掛在 `"diff"` 所在的清單或呼叫上。
  - 這是判法收緊,不是新增做法;本輪沒有 finding 需要寫歸因。

## 備註

我沒有執行任何測試或指令。「`scripts/lumos` 裡每處 git diff 都已補上旗標」的論述只對照了 diff 文字,沒有重跑掃描。

## 我在 repo 跑過的 git 指令(全部唯讀)

- `git show 51b8c7b117873db4a1e26568724cf2b912221d1d:scripts/lumos`
- `git grep -n ... 51b8c7b117873db4a1e26568724cf2b912221d1d -- docs ...`
- `git grep -c 'PITFALL:' 51b8c7b117873db4a1e26568724cf2b912221d1d -- docs/lumos-toolchain-knowledge/Issues`
- `git diff --stat 51b8c7b117873db4a1e26568724cf2b912221d1d e3e16a59d00ccc08c6aed88ad69769b79f6fe8d7 -- scripts`

臨時目錄 `/tmp/lumos-seat-work/code-git-diff一律關外部驅動器/架構對齊-sonnet` 已刪。

不對齊共 0 條,其中 major 0 條
