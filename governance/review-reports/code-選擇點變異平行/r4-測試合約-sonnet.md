severity: major

## T1 `_lint_wt_end` 的收尾(reap)沒有任何測試守,拿掉整段仍全綠
severity: major
blocking: 是

判準理由:能指出具體合理的改壞(拿掉 `_lint_wt_end` 內的 reap)而測試照綠。被保護的是必要行為,也就是計劃寫的「佔住期間開的工具程序照登記,離開時一起收」。這輪修補又把 hold 的收尾整個交給 `_lint_wt_end`,所以這道收尾現在沒有任何驗證守著,符合 major,不只是覆蓋可以更完整。

file: `scripts/lumos` 的 `_lint_wt_end`(由 `_choice_shard_hold_lint_reg` 的 finally 呼叫)

失敗場景:
- 這輪修補把 `_choice_shard_hold_lint_reg` 的收尾,從直接呼叫 `_lint_wt_reap` 改成走 `_lint_wt_end(handler=False)`。
- 之後「離開時一起收」完全靠 `_lint_wt_end` 內的 `_lint_wt_reap(reg)`。
- 我把那段 `if reg is not None: _lint_wt_reap(reg); _lint_wt_write_pgids()` 整段拿掉。
- `-k choice_kill_shard_early_signal` 回 `6 passed, 0 failed`,`-k lint_new_worktree` 回 `96 passed, 0 failed`。
- 若真的拿掉,離開 hold 後檢查工具程序會變孤兒。

重現:
- 用 `importlib` 載入三版 `lumos` 跑同一支探針:在 hold 內 `_lint_spawn("sleep 30")`,離開後用 `ps -o stat=` 看那個程序。
- 修前 3b10b455:stat 是 `Z`(已收)。
- 修後 8b1a18d7d:stat 是 `Z`(已收)。
- 拿掉 reap 的版本:stat 是 `Ss`(還活著)。
- 所以正常路徑成立,缺的是測試。

歸因:有證據的原有漏查,不是這輪修補造成的回歸。我把修前版 hold 的 finally 裡 `_lint_wt_reap(reg)` 改成 `pass`,跑修前的 `-k choice_kill_shard_early_signal` 也是 `4 passed, 0 failed`。

建議改法:在 `t_choice_kill_shard_early_signal` 的 hold 區塊內開一支 `sleep` 工具程序,離開後斷言它不在了。

引句:「`_lint_wt_end(handler=False)   # 收尾跟開頭對稱走同一支、不設回 SIGTERM 預設動作(代碼審 r3 B2)`」

## T2 `_choice_shard_scrub_env` 的前綴放寬到 `LUMOS_CHOICE` 仍全綠
severity: minor
blocking: 否

file: `scripts/lumos` 的 `_choice_shard_scrub_env`

失敗場景:
- 把前綴改成 `startswith("LUMOS_CHOICE")`,`-k choice_kill_shard_env_not_inherited` 回 `6 passed, 0 failed`。
- `scripts/lumos` 裡確實有另一個以 `LUMOS_CHOICE` 開頭的變數 `LUMOS_CHOICE_SINCE`(測試覆寫生效日,`_choice_since` 與推送閘都讀它)。
- 放寬後,測試程序與檢查工具都會被去掉它。
- 測試的 base 字典只放了 `X_LUMOS_CHOICE_SHARD`、`LUMOS_KILL_TIMEOUT_FLOOR` 這類保留項,沒放 `LUMOS_CHOICE_SINCE`,所以抓不到。
- 前綴放寬到 `LUMOS_`、改成 `in`、漏掉裸 `LUMOS_CHOICE_SHARD` 都會紅,只有這一側沒被釘。

建議改法:base 字典加 `LUMOS_CHOICE_SINCE`,預期它被保留。

引句:「`return {k: v for k, v in (os.environ if base is None else base).items() if not k.startswith("LUMOS_CHOICE_SHARD")}`」

## 其他變異的結果

下列都有紅:
- `_choice_shard_scrub_env`:
  - 條件反過來
  - 不過濾
  - 前綴多一個底線(漏掉裸 `LUMOS_CHOICE_SHARD`)
  - 前綴放寬到 `LUMOS_`
  - 前綴改成 `in`
  - 忽略 `base` 參數
  - 不複本、直接改 `base`
- 三個開程序處,各自拿掉 `env=`:
  - `_kill_run`
  - `_lint_spawn` 的參數清單開法
  - `_lint_spawn` 的 shell 開法
- `_choice_shard_cpus` 的覆蓋判斷:
  - 拿掉 `+?`
  - `>=1` 改 `>1` 或 `>=0`
  - 拿掉 `int>=1` 子句
  - `fullmatch` 改 `match`
  - 拿掉 `strip`
- `_lint_wt_end(handler=...)`:
  - `if handler` 反向
  - 改成無條件設回
  - 改成永不設回
  - 預設值改成 `False`
  - 不清 `_LINT_WT_REG`
- `_choice_shard_hold_lint_reg`:
  - 收尾改回 `_lint_wt_end()`
  - 收尾不清登記
  - 拿掉「已有登記」分支

照綠但不算缺口:
- 覆蓋判斷的正則允許 `-`:`-4` 本來就過不了 `int>=1`,這是等價變異。
- 覆蓋判斷的正則改成 `\d`:輸出行為沒有差別,不算缺口。

## 其他開程序的路徑會不會繼承 `LUMOS_CHOICE_SHARD*`

`scripts/lumos` 裡共約 94 處開程序。我讀過的路徑,沒有找到會讓測試或工具程序繼承 `LUMOS_CHOICE_SHARD*` 的:
- 所有跑測試或檢查工具的路徑都走 `_kill_run`、`_lint_spawn` 或 `_choice_shard_popen`。`_kill_run` 包含合約測試閘用的 `_bt_run_workers`(約 77274 行)。前兩者已去變數。
- `_choice_shard_popen`(約 84782 行)是刻意帶變數的子程序入口。
- 其餘的 `git`、`gh`、`curl`、`claude` 呼叫會繼承環境。它們只有在 git hook 會呼叫 lumos 時才有影響。`git worktree add`(`_isolated_worktree`,約 28978 行)會在子程序裡跑,但 `scripts/hooks` 沒有 `post-checkout`,所以目前沒有實際路徑。
- 兩處 `pitfalls` 子程序呼叫(約 86422、86571 行)和 `_lens_spawn_warmer`(約 74806 行)不在 choice-kill 子程序裡執行,而且它們本來就該繼承環境。
- 我只靠讀碼判斷這些路徑,沒有逐一跑。

## 三問

1. 原問題的修復效果:
   - `_kill_run` 與 `_lint_spawn` 兩種開法的環境去變數,各自拿掉就紅,有行為證據。
   - 在子程序裡佔住登記後,SIGTERM 處理器沒被蓋掉,修前修後的探針都成立(處理器保留,登記清成 `None`)。
2. 正常、錯誤與相鄰路徑:
   - `PYTHON_CPU_COUNT` 在 `+4`、`1`、`+0`、`0`、`default`、`+`、`4x` 各案的表現成立。
   - 缺口只有 T1 與 T2。
3. 同一案例的修前修後:
   - T1 的探針三版結果如上。
   - 未判定:T2 在修前版沒有對應的覆蓋判斷,不比較。

最嚴重 severity:major;blocking 共 1 條
