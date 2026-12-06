severity: minor

**1. 分層與依賴方向:對齊。**
- 新碼留在原來的位置,`_pitfall_diff_collect` 的分級決定段(`scripts/lumos:70446-70447`)。它沿用同一段已有的 `_push_gate_covers` 標記(`scripts/lumos:70411`),那個標記來自 `_lint_gate_covers`(`scripts/lumos:46838`)。
- 沒有新增函式,也沒有新增呼叫關係。
- 人讀輸出加在 `_pitfall_diff_mode` 的 `tier:` 行下面(`scripts/lumos:70536-70538`),跟鄰居一樣只讀 `data[...]`,沒有跨層直呼。
- 指向 `lumos lint-new --diff` 的提示,跟既有的說法一致(`scripts/lumos:45928`)。

**2. 命名與錯誤處理:大致對齊,有一處測試寫法不一致。**
- JSON 欄位 `lint_not_in_tier` 跟 `lint_ran`、`lint_skipped` 同屬 `lint_` 前綴,放在同一列(`scripts/lumos:70457`)。
- 人讀輸出裡的 `diff_range` 有過 `_kill_esc`,跟同函式其他行的做法一致。
- 命中數是用 `data.get("lint_not_in_tier")` 判斷有沒有,0 時不印,沒有新增例外或錯誤路徑。
- 不一致只有一處,見下面 F1(測試呼叫方式)。

**3. 第二種做法:沒有引入。**
- 判「推送閘接得住」仍然用 `_lint_gate_covers` 那份標記,沒有另寫一套。
- 測試的假 linter 跟 `t_pitfalls_lint_gets_the_changed_files` 是同一個形狀(SARIF 輸出、第 2 行報一條,`scripts/test_lumos.py:16965` 起)。
- 清理暫存用 `try/finally` 加 `shutil.rmtree`,比鄰居(`gctl-lintfiles-*` 不清)更好。
- 唯一的分歧是測試怎麼呼叫 CLI,見 F1。

## F1 測試繞過 `run()` 輔助函式,自己用 `sp.run` 呼叫並自寫 JSON 解析
severity: minor
blocking: 否
引句:「r = sp.run([_sys.executable, GRAPHCTL, *args, "--repo", str(root)], capture_output=True, text=True, check=False)」
file: `scripts/test_lumos.py:166`(`run(vault, *args)` 輔助函式)、`scripts/test_lumos.py:17002`(鄰居測試用 `run(root, "pitfalls", ..., "--json")` 加 `next(ln for ...)` 解析)

- 這個專案沒有專門的 `--repo` 輔助函式,另外還有 14 處測試直接用 `[sys.executable, GRAPHCTL...]`,所以屬於鄰居本身就混用的範圍。
- 結構是對的,只是呼叫方式與最近的同區鄰居不同,因此判 minor。
- 判不準的部分:新測試內的 `js()` 內嵌函式是自創的 JSON 解析包裝,專案裡沒有現成共用的版本可對,⚠ 交編排者決定要不要收斂到 `run()`。

不對齊共 1 條,其中 major 0 條

我沒有動過 git。我只用 Read 讀了 patch,再用 Bash 做唯讀的 grep 和 sed 查對照。我沒有改動 `/Users/enzo/harness/lumos-tier-sync` 裡的任何檔。臨時目錄已用字面指令 `rm -rf /tmp/lumos-seat-work/code-手跑分級跟推送閘一致/架構對齊-sonnet` 刪掉。
