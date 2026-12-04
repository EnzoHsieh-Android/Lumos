severity: clean

範圍:工具鏈本 repo,只看〈工具鏈三類〉。DoS 與併發歸資源席,不報。鎖檔 `.warming` 在 `/Users/enzo/.cache/lumos/dispatch-lens/` 下已不存在,無需處理。

## 對照紀錄(不是發現)

**問題一:清理會不會漏掉讓子程序模式在不該成立時成立的路徑**

結論:沒有漏。我逐一查了 8b1a18d7d 版 `scripts/lumos` 在 choice-kill 路徑上所有開程序的點。

- 開測試程序與檢查工具的三處 Popen 都帶 `env=_choice_shard_scrub_env()`:
  - `_kill_run`:`scripts/lumos:29073`。
  - `_lint_spawn` 的 argv 版與 shell 版:凍結 diff 的 hunk 內有兩處。
- 所有 `_kill_run` 呼叫端(基準、合併、`--cov-audit`、探針等,行號 29371、29419、30061、30938、31202、31256、31404、77063、77274)都經由 `_kill_run`,所以自動吃到清理。
- 其餘 `subprocess.run` 只有 `git worktree`、`git status`、`git rev-parse`、`git checkout`。它們會繼承 `LUMOS_CHOICE_SHARD*`,但 git 不會再叫 lumos,不構成讓子程序模式成立的路徑。
- 唯一刻意帶這組變數的 Popen 是 `_choice_shard_popen`(`scripts/lumos:84782`),用的是主程序明確組好的 env,屬設計內。

引句:「return subprocess.Popen(cmd, shell=True, cwd=str(cwd), start_new_session=True, env=_choice_shard_scrub_env(),」

**問題二:有沒有順手清掉別的安全相關環境變數**

結論:沒有。我用 `python3.14 -I` 載入修後版跑了一次。輸入環境含 `LUMOS_CHOICE_SHARD`、`_OUT`、`_PARENT`、`LUMOS_SKIP_FOO`、`PYTHONPATH`、`LUMOS_CHOICE_SHARDX`、小寫 `lumos_choice_shard`。

- 輸出只剩 `LUMOS_SKIP_FOO`、`PYTHONPATH`、`lumos_choice_shard`。
- `startswith("LUMOS_CHOICE_SHARD")` 會連帶清掉 `LUMOS_CHOICE_SHARDX`,但那不是任何安全變數,可忽略。
- 小寫變體沒被清掉,但防遞迴與子程序模式只讀大寫名,所以沒有影響。
- `_choice_shard_scrub_env({})` 回 `{}`,不會 crash。

**問題三:這輪新增路徑的其他三類檢查**

- ①提示注入:這次改動沒有新增自由文字進 AI 派工詞或 hook 的路徑。
- ②讀寫越界:`LUMOS_CHOICE_SHARD_OUT` 要求是「已存在的資料夾裡的路徑」才成立,而且只有使用者自己的 shell 或主程序能設它。這屬刻意手法或使用者自設,不報。
- ③非刻意繞過:殘留的 `LUMOS_CHOICE_SHARD_*` 由 `_choice_shard_env` 的殘留判斷擋下(沒有 PARENT、或 RUN 不在且 PARENT 不是父程序),不會把一般 choice-kill 當成子程序。這是殘留變數被擋下的安全方向,不是新洞。

**三問回答(資安鏡頭範圍內)**

- 原問題(測試程序繼承協調變數)的修復行為證據:上面的單元實跑,以及三個 Popen 都帶清理。同一案例是環境含 `LUMOS_CHOICE_SHARD*`。修前版這三處 Popen 沒有 `env=`,必然繼承,見 r4-snapshot.patch 的 `-` 行;修後 `LUMOS_CHOICE_SHARD*` 全被去掉。修前沒有另外載入實跑,這一項靠讀碼比對。
- 相鄰呼叫路徑:`_kill_run`、`_lint_spawn` 的其他呼叫端都經同一函式,沒有繞過的分支。
- 未驗範圍:沒有跑 `t_choice_kill_shard_env_not_inherited` 等測試,也沒有實際開 Gradle 等背景程序再叫 lumos 的端到端案例。計劃自己也寫明「經 Gradle 背景程序開的測試行程拿不拿得到,看專案的測試設定;本案不保證」。

收尾刪除指令已照派工詞跑完,臨時目錄已刪。

最嚴重 severity:clean;blocking 共 0 條
