severity: major

### 1. `lint-new --worktree` 跑專案宣告的檢查命令時,沒有還原使用者的 git 環境

severity: major

blocking: 是

引句:「if fn in _GEE_TOOL_SPAWNS or (fn == "_lint_spawn" and "shell=False" in text):   # 參數清單版是 Lumos 挑的工具,照帶防護」

依據: repro: 在臨時目錄載入被審版 `scripts/lumos`,先呼叫 `m._git_entry_env()`,再用同一支印環境並跑 `git diff` 的小腳本,分別走 `_lint_spawn` 的殼層版與參數清單版
```
shell(lint-new) locks=unset params=unset
git-diff-rc=0

argv(lint-new --worktree) locks=0 params='core.fsmonitor=' 'diff.external=' 'diff.autoRefreshIndex='
git-diff-rc=128
```

「參數清單版是 Lumos 挑的工具」這個前提不成立。`scripts/lumos:61748` 把專案宣告的檢查命令經 `_lint_wt_argv(cmd, batch, …)` 轉成 argv,交給 `_lint_spawn`。`scripts/lumos:59932` 的 argv 分支仍用 `_choice_shard_scrub_env()`,沒有套 `_git_user_env`。

後果:
- 使用者宣告的檢查工具拿到入口的防護環境。工具裡只要叫一次裸的 `git diff`,就會以 `fatal: external diff died`(rc 128)失敗,因為 `diff.external` 被設成空字串。
- 同一條命令在 `lint-new` 與 `lint-new --worktree` 兩種模式下結果不同,違反必守條件①。
- 守衛 `t_git_entry_env_source_guard` 把這個分支整個豁免,所以測試抓不到(`scripts/lumos_tests/test_git_entry_env.py:346`)。
- `t_git_entry_env_user_commands_see_their_own` 只走了殼層版。

改法:使用者宣告命令的 argv 路徑要還原環境。gitleaks、ast-grep、oasdiff 這些 Lumos 自己挑的工具,由呼叫端明確表態照帶防護,不要用 `shell=False` 當判準。守衛的豁免要跟著改,並補一條走 argv 的測試。

### 2. 收工鉤子先設防護、再叫 lumos,lumos「還原」回去的是鉤子改過的環境

severity: minor

blocking: 否

引句:「os.environ["GIT_OPTIONAL_LOCKS"] = "0"」

依據: repro: 先呼叫 `_hookshared._harden_git_env()`,再開子行程跑 `m._git_entry_env()`,接著走會還原環境的殼層版 `_lint_spawn`
```
locks=0 params='core.fsmonitor=' 'diff.external=' 'diff.autoRefreshIndex='
git-diff-rc=128
```

`stop-lint-hook.py:445` 呼叫 `sh._harden_git_env()` 之後才開 `lumos lint-new --worktree`。入口把這份已改過的值記成「使用者原本的」,所以 `_git_user_env` 還原不掉。

因此只修第 1 條還不夠:經收工鉤子跑的使用者檢查命令,仍然看到鉤子的設定。`diff.external=` 是改前就有的,這次新增的是 `diff.autoRefreshIndex=` 與 `GIT_OPTIONAL_LOCKS=0`。

改法:鉤子開 lumos 那個子行程時,用加防護之前的環境(主程式入口自己會設)。或者鉤子把原值交給主程式。

### 3. 索引複本的暫存目錄只靠 `atexit` 清,程序被 SIGTERM 收掉就留下

severity: minor

blocking: 否

引句:「atexit.register(lambda: os.getpid() == me and shutil.rmtree(box, ignore_errors=True))」

依據: repro: `TMPDIR` 指到空目錄,呼叫 `m._git_diff_env(<repo>, ['HEAD'])` 後對自己送 SIGTERM,再列出該目錄
```
rc=143
lumos-idx-v6nswyo0
```

Python 收到預設處置的 SIGTERM 不會跑 `atexit`,`os._exit` 也不會。任何跟工作目錄比差異的指令,被逾時機制或外層終止時,都會在系統暫存區留下一份完整的索引複本(含專案的全部檔名),之後沒有人清。檔內已經有同類問題的處理方式:`_LINT_WT_REG` 的 `borrowed_dirs`,以及 `_ss_tmp_register`。

改法:比照上述登記方式清理。或改成每次差異呼叫用完就刪。

### 圖譜固定席與 pitfalls 清單逐條判定

固定席(對照改動判斷,沒有逐篇重讀全文):
- **lumos-cli-lifecycle**:重新注入只覆蓋標記之間內容的合約,這次沒碰。環境清理的決定已在該篇改寫;圖譜改動不在我這包,沒審。
- **lumos-cli-read**:search 的濾網沒動,不影響。
- **guard-kill**:回傳碼優先序與 `--json` 單行輸出沒動。`_kill_run` 有還原環境,不影響。
- **bound-tests-gate**:綁定測試經 `_kill_run` 跑,環境有還原,擋下邏輯沒改,不影響。
- **測試假綠形態**:新測試多數有前置斷言。守衛的豁免漏洞見第 1 條。
- **pitfalls-code-loop、code-loop 守衛事故篇**:只換了取差異時的環境,分級與留痕判定沒改。
- **測試執行器**:存回清單已加兩個變數,不影響。
- **其餘只列名的節點**:改動沒有碰它們描述的行為邏輯,未逐篇開讀。

pitfalls 清單:
- **開檔有沒有關(`scripts/lumos` 98810 附近)**:是 `with open(..., "x"): pass`,會關,沒問題。
- **其餘**:工具的風格提醒,沒有行為影響。

其他查過的部分:
- 我跑了三支新測試,都通過:`own_project_same_result`(4 項)、`diff_worktree_index_untouched`(6 項)、`spec_freeze_same_tree`(10 項)。
- `t_git_entry_env_source_guard` 排隊超過我的單次時限,**沒有跑成**。
- 掃過主程式裡的 git diff 呼叫點,沒找到「跟工作目錄比卻漏帶 `_git_diff_env`」的地方。
- 舊版 git(條件④)**沒有驗**,本機只有 2.54。
- 沒有發現「在別人給的資料夾裡仍會執行對方指令」的新路徑,所以沒有寫私下細節檔。

我的臨時目錄裡,程式副本與實驗資料夾已刪。
