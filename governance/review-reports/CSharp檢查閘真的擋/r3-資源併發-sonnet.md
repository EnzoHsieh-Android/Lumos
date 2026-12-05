severity: major

# 設計審 r3:資源併發席(sonnet)

整份 spec 我從頭讀到尾。有三條 finding:兩條 major、一條 minor。要先說的是,範圍 2 的時間預算和中斷收尾,照字面實作都會做出和 spec 自己宣稱不符的行為。

## Finding 1:第二個終止訊號強制結束時,整專案命令的建置程序群組不會被收

severity: major
blocking: 是。照字面實作,S5 只測單一 SIGTERM 會綠,但雙訊號時程序群組與工作樹都會殘留,且與 spec 宣稱的「程序群組已先收掉」矛盾。

- spec 段落:範圍 2「中斷」與「收尾」。spec 用 `_situation_rule_signals()`,且明講「不另寫處理器」。第一個訊號會轉成 `KeyboardInterrupt`,走 finally 補整組強殺。第二個訊號走強制結束。
- 問題:強制結束只收「已登記」的程序群組,而整專案命令用的 `_lint_spawn` 沒有登記。
  - `_situation_rule_force_exit` 只對 `_KILL_RUN_LIVE` 裡的程序做 `_kill_proc_group`,然後直接 `os._exit`。
  - `_KILL_RUN_LIVE` 只在 `_kill_run` 裡寫入。
  - `_lint_spawn` 開程序後呼叫的 `_lint_wt_register` 只在工作樹模式(`_LINT_WT_REG` 不是 None)才登記。推送判定那條路 `_LINT_WT_REG` 是 None,等於空動作。
- 具體時序:
  1. 推送判定跑到整專案命令的 `dotnet build`。
  2. 使用者連按兩次 Ctrl-C。或對話工具、外層 `timeout` 在幾毫秒內對同一個程序送兩個 SIGTERM。`_situation_rule_signals` 的 `debounce` 預設是 0,第二個同號訊號立刻算成「再按一次」。
  3. 此時第一個 `KeyboardInterrupt` 的收尾可能還沒跑到 killpg,主程序已經 `os._exit(2)`。
  4. 建置程序群組(`start_new_session=True`,自己一個 session)變孤兒,工作樹加登記留到一天後的清掃。
- 對照:spec 資源段只承認「SIGKILL、斷電」時程序不會被收,沒有承認這條。S5 的預期值表也只送一個 SIGTERM。
- 修法:
  - 開程序後把 `proc` 寫進 `_KILL_RUN_LIVE`,finally 裡拿掉。
  - 或對這一段傳 `debounce`,並把雙訊號案例加進 S5。
- 引句:「第一個 SIGTERM、SIGHUP、Ctrl-C 轉成 `KeyboardInterrupt`,第二個強制結束。」
- file: `scripts/lumos:80176`(`_situation_rule_force_exit` 只掃 `_KILL_RUN_LIVE`)
- file: `scripts/lumos:29126`(唯一寫入 `_KILL_RUN_LIVE` 的地方是 `_kill_run`)
- file: `scripts/lumos:46200`(`_lint_spawn`)
- file: `scripts/lumos:45309`(`_lint_wt_register`)

## Finding 2:某一邊逾時(env)後,沒寫明要跳過另一邊,第二邊會變成 budget 而擋下推送

severity: major
blocking: 是。實作者會做出「單邊逾時本該自動放行,卻變成擋下」的行為,和 S4 以及 spec 自己的 env 語意矛盾。

- spec 段落:範圍 2「時間」與「記 env 的情況」、〈實務隱患〉的效能那條。
- 問題:既有檔案命令路徑的逾時值是整條剩餘預算。`_lint_new_run_one` 傳 `timeout=max(1, int(budget_end - now))`,而且某一邊失敗就立刻 `return None, "env"`,不跑第二邊。spec 說「判法跟檔案命令相同」,但整專案命令這邊沒有寫「第一邊失敗就跳過第二邊」。
- 具體輸入:`budget_sec` 預設 300,`per_cmd_floor_sec` 預設 30。
  1. 改動前那一邊的建置要 400 秒,被切在 300 秒逾時,記一筆 `env`。
  2. 照字面往下,輪到「現在」那一邊。取出前的預算檢查看到剩餘約 0,小於 30,於是記 `budget`。
  3. `undone` 同時有 `env` 和 `budget`。`budget` 是擋的種類,整次推送被擋。
  4. spec 對逾時的承諾是「逾時記 env(自動放行)」,結果不是。
- 〈實務隱患〉的效能段說「單邊建置超過總預算一半的專案,第二邊會逾時落到環境不可用」。這句描述只在第一邊用掉預算的 50% 到 90% 之間成立。
  - 第一邊用到 270 秒以上,剩餘不足 30 秒,第二邊是 `budget`(擋)。
  - 第一邊自己逾時,也是 `budget`(擋)。
  - 三種情況的結果不同,spec 只寫了一種。
- S4 只覆蓋「第一邊睡到剩餘低於保底」這一列,沒有覆蓋「第一邊逾時」。
- 修法:
  - 明寫任一邊記 `env` 就不再取出、不再跑另一邊。
  - 補一列預期值:第一邊逾時時,`undone` 只有一筆 `env`,假建置工具只執行 1 次。
  - 效能段改成準確敘述。
- 引句:「每一邊在取出之前、以及取出之後開程序之前,各看一次剩餘預算,不足 `per_cmd_floor_sec` 就不跑、整條記 `budget`(擋);開跑後逾時記 `env`(自動放行)。」
- file: `scripts/lumos:47300`(`_lint_new_run_cmds` 的 budget 判斷)
- file: `scripts/lumos:47355`(`_lint_new_run_one`:`timeout=max(1, int(budget_end - ...))`,失敗即 return)

## Finding 3:收尾與清掃的小洞

severity: minor
blocking: 否。都是殘骸留一天的程度,不影響判定正確性。

- 收尾可被第一個訊號打斷:`_isolated_worktree` 的 finally 依序是 `worktree remove --force`、`rmtree`、`prune`。範圍 2 把整段放進 `_situation_rule_signals()`,第一個訊號轉成的 `KeyboardInterrupt` 在這三步中間也會丟出來。
  - 例:Ctrl-C 落在大樹(4.8 萬檔約 3.7 秒)的 `rmtree` 期間。`rmtree` 和 `prune` 被跳過,樹與登記留到下次清掃。
  - spec 只承認第二個訊號會留樹,這種單一訊號的情況沒寫。
  - 建議收尾那段暫時 mask 訊號,或在 spec 裡一併承認。
- `Popen` 回傳到指派 `proc` 的空窗:`_lint_spawn` 在工作樹模式有 `pthread_sigmask` 擋 SIGTERM 防這個空窗,推送判定模式沒有擋,而且 SIGINT、SIGHUP 在這段本來就不擋。窗口極小,若發生,finally 沒有 `proc` 可殺。可選擇承認或擋訊號。
- 清掃不看擁有者:`_isolated_worktree_sweep` 對 `tempfile.gettempdir()` 底下所有同前綴資料夾動手,不檢查 uid。macOS 的暫存目錄是每個使用者各一個,所以影響限於 Linux 共用的 `/tmp`。同檔 `_lint_new_clean_stale` 清 sarif 檔時有 `st_uid` 檢查,這邊沒有。
- file: `scripts/lumos:29057`(`_isolated_worktree_sweep`)
- file: `scripts/lumos:29003`(`_isolated_worktree` 的 finally 三步)
- 引句:「清掃只收資料夾,那種情況下還活著的建置程序不會被收(範本命令已關掉常駐程序,建置自己會結束)。」

## 已查、無 finding 的項目

- `remove -f -f` 補強:我在臨時 repo 模擬「登記存在、鎖內容為 initializing、工作樹資料夾已被 rmtree」。`git worktree remove -f -f <已不存在的路徑>` 回 rc=0,之後 `prune` 清乾淨,`.git/worktrees` 整個消失。所以現有程式先 `rmtree` 再補 remove 的順序可行(git 2.39.2)。
- 兩個會談同時推同一個版本庫:各自 `mkdtemp`,git 的 worktree 登記名以 `mkdir` 保留。另一個會談的 `prune` 不會動鎖定中(`initializing`)或目錄還在的樹。spec 的「互不相干」成立。
- 清掃會不會掃到別人正在用的樹:判準是資料夾 mtime 超過一天,而整專案建置的預算只有秒級,所以正常情況不會誤掃。
- 逾時整組殺:`_kill_proc_group` 在 `communicate` 逾時後、`wait` 之前呼叫,pid 尚未被收,安全。spec 收尾裡的補殺發生在 reap 之後。只要群組裡還有存活的子程序,pgid 就不會被重用;沒有存活者時 `killpg` 丟 `ProcessLookupError`,退回的 `proc.kill()` 對已收的程序是空動作。
- 推送判定的訊號處理器:`_codeloop_lint_new_step` 在主執行緒執行,處理器會裝上。`except Exception` 接不到 `KeyboardInterrupt`,spec 這點的說法正確。
- 磁碟與記憶體:一次一棵樹、報告逐份解析,spec 的敘述一致。報告不套 `_LINT_SARIF_MAX_BYTES` 是 spec 明講的取捨,我不另報。

## 計劃牽連節點逐條判

- `Systems/pitfalls-code-loop`:Finding 1、2 的修法會落在這個節點管的 `_codeloop_lint_new_step` 與判定輸出。spec 對這個節點宣稱的「出例外放行」語意沒有破壞,`KeyboardInterrupt` 不經 `except Exception`。
- `Systems/pitfalls-lint-adapter`:不影響既有行為。整專案路徑是新增路徑,檔案命令路徑 `_lint_new_run_one` 沒動。唯一的連動是 Finding 2 要求整專案路徑也照該路徑「失敗即停」。
- `Systems/lint-declaration-health`:不影響。範圍 1 只新增宣告檔驗證,既有 `.lumos/lint.json` 的驗證只多擋一種新寫法。
- `Systems/linter精選目錄`:不影響,只是文件同步。

總結:最嚴重是 major,共 2 條 blocking(Finding 1、Finding 2),1 條 minor 不 blocking。

臨時目錄 `/tmp/lumos-seat-work/CSharp檢查閘真的擋/資源併發-sonnet` 已用指定的字面指令刪除。
