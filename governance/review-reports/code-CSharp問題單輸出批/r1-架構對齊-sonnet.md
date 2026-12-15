severity: minor

**問 1 分層與依賴方向:對齊**
- 新的 dotnet 暫存輔助(`_dotnet_cmd_hit`、`_dotnet_child_tmp`、`_dotnet_env_apply`、`_dotnet_child_tmp_drop`)放在 `_kill_run` 上方的 kill 區,`scripts/lumos:30890` 一帶。它們只依賴 `tempfile`、`shutil`、`re`,沒有往上呼叫。
- `_lint_spawn`(`scripts/lumos:50707`)與 `cmd_dotnet_sarif` 去呼叫 kill 區的輔助,方向與既有一致。`_lint_spawn` 本來就叫 `_kill_proc_group`、`_choice_shard_scrub_env`(`scripts/lumos:96502`,定義在更後面)。
- 環境改法是「先 `_choice_shard_scrub_env()` 再套 `_dotnet_env_apply`」,接在既有環境組裝之後,沒另起一份。
- 建暫存加刪除用 mkdtemp 加 `shutil.rmtree(ignore_errors=True)` 放在 finally,跟既有的 `scripts/lumos:63835`(secret-scan)、`scripts/lumos:31187`、`scripts/lumos:30796` 是同一套做法。
- 推送前掛鉤的 `grep -q -- '"--capped"' "$GRAPHCTL"` 探旗標,跟 `scripts/hooks/pre-push:521`、`scripts/hooks/pre-push:724` 一樣。
- `doctor --capped` 沿用 `_verbose = verbose or ci` 那行,只是在它上面加條件。
- lint-new 與代碼審收尾的「沒比過」直接用既有的 `_unseen_files` 與 `_unseen_guard_lines`(`scripts/lumos:98766`、`scripts/lumos:98854`),跟 `scripts/lumos:66430` 的 test-guard 同一組。這裡沒有跨層直呼。

**問 2 命名與錯誤處理:大致對齊,有兩處小偏差**
- 命名:`_dotnet_*` 前綴跟既有的 `_DOTNET_BUILD_LOG_*`、`_dotnet_sarif_listing` 同族,新常數也是全大寫加底線。
- 錯誤處理:rmtree 不往外丟,跟鄰居一致。
- 消毒:`_lint_project_build_fail` 用 `_kill_esc(..., wide=True, hidden=True)`,跟 `scripts/lumos:9202`、`scripts/lumos:16118` 一致。lint-check 與 `_cl_say_lint_ok` 新印的句子只拼常數,沒有使用者可控的字,不需要消毒。
- 偏差一:「沒宣告檢查工具」同一句話在三處各寫了一次。lint-new 那邊既有的做法是用具名常數 `_LINT_NEW_CLI_NO_CONFIG`(`scripts/lumos:47667`),新增的兩處是內嵌 f-string。
- 偏差二:暫存資料夾的擁有者不一致。`_kill_run` 在內部自己建、自己刪。`_lint_spawn` 靠呼叫端傳 `dn_tmp`,呼叫端另外刪。`cmd_dotnet_sarif` 傳假命令 `["dotnet"]` 去觸發命中判斷。結構沒問題,只是三個出口三種接法。

**問 3 第二種做法:未發現**
- 沒有另一套暫存目錄或清理方式,也沒有另一套環境變數組裝。
- 「沒檢查要講」沒有另立函式,直接叫既有共用的。
- `_lint_project_build_fail` 是 lint-new 專屬的新判斷,不跟既有工具函式重複。
- `test_quality_scan.py` 的 `discover()` 只在既有迴圈裡加判斷,結構沒變。常數 `NAME_ONLY_SUFFIXES`、`NO_CANDIDATES` 跟檔內 `EXCLUDED`、`DOTNET_OUTPUT_DIRS` 同風格。

**發現**

1.
severity: minor
blocking: 否
引句:「print(f"lint-check: 沒宣告檢查工具(.lumos/lint.json、{_LINT_PROJECT_REL} 都沒有),這次沒有檢查任何東西")」
佐證行 file: `scripts/lumos:47667`(鄰居用具名常數 `_LINT_NEW_CLI_NO_CONFIG`;同一句另一處在 `scripts/lumos:100199`)

2.
severity: minor
blocking: 否
引句:「dn_tmp = _dotnet_child_tmp(["dotnet"])   # 自己開的 dotnet build 也給它自己的暫存目錄」
佐證行 file: `scripts/lumos:30896`(`_kill_run` 內部自建自刪的做法)與 `scripts/lumos:50707`(`_lint_spawn` 靠呼叫端傳 `dn_tmp`)

不對齊共 2 條,其中 major 0 條
