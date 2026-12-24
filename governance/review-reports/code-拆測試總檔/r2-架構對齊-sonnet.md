severity: minor

## F1 推送掛鉤查 git 失敗時，同一道閘先記擋下、又記通過
severity: minor
blocking: 否
依據: file: `scripts/hooks/pre-push:521`
引句:「pp_record_block anchor-baseline "" "查不出簽名檔有沒有提交,git status 失敗" "git status -- $_BASELINE"」

鄰居的寫法是一道閘只走一條路：`anchor` 那道是 if 記擋下、else 記通過（`scripts/hooks/pre-push` 第 488、490 行附近）。

新分支記完擋下後，在第 505 行把 `_BASELINE_DIRTY` 清成空字串。接著掉進第 520–521 行的 `elif`，又記一筆 `passed "簽名檔跟提交的一樣"`。查不出結果，卻留下「跟提交的一樣」這句話。

使用者看到的彙總不受影響。我用 `_push_summary_rows` 和 `_push_summary_gate_status` 餵同樣兩行，`anchor-baseline` 的結果仍是 `blocked`。不一致只在掛鉤的記錄寫法。

歸因：有證據的修復回歸（指這個寫法是本次修補引入的，不是使用者可見的行為壞掉）。`git show 3f5c3539:scripts/hooks/pre-push | grep -c 查不出簽名檔` 得 0；修後第 501–505 行有這段。修後 `-k t_tsplit_prepush_unsaved_signature` 是 5 過 0 紅，但它只驗有擋下，沒驗有沒有多記一筆通過。

## F2 一檔一份模式把處置提示混進擋下原因清單
severity: minor
blocking: 否
依據: file: `scripts/lumos:50685`
引句:「msgs += more + extra + (["掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可"] if extra else []) + _anchor_layout_problems(root)」

單檔模式的 `_anchor_single_report`（`scripts/lumos` 約第 50665–50690 行）把兩種東西分開：
- `_anchor_hook_roster` 回的原因放進 JSON 的 `roster` 和擋下帳。
- 「把它加進 ANCHOR_FILES 再重新核可」這類提示，只在給人看的分支 `print`。

新模式重用了同一支 roster 函式（這點一致），但把提示句當成一筆原因塞進 `msgs`（第 48019 行）。結果 `anchor verify --json` 的 `roster` 多一條不是原因的字串，它也會進 `_anchor_blocked` 的帳。

歸因：有證據的修復回歸（寫法由本次修補引入）。`git show 3f5c3539:scripts/lumos | grep -c 掛鉤是自己加的` 得 0，修後為第 48019 行。
- 掛鉤名單這道檢查本身有效：`-k t_tsplit_tamper_each_blocked` 修後 35 過 0 紅。
- 同一支測試配修前原始碼是 31 過 4 紅，紅的正是多出 `post-merge` 與 `claude/extra.py` 的四個案例。

## F3 重演工具在同一支檔裡放兩份幾乎相同的 git 呼叫
severity: minor
blocking: 否
依據: file: `scripts/suite_split.py:157`
引句:「"""一定要成功的 git 呼叫:失敗就停下講原因,不能拿空的結果去數(會印出一排 0)。"""」

同一批新碼裡的 `suite_split._git` 是一支函式加 `check=` 旗標。`governance/eval/merge_replay.py` 則是 `git()`（第 29 行）之外另寫 `must()`（第 34 行），`subprocess.run` 那一整行逐字重複。之後改 git 參數（例如 `core.quotePath`）要改兩處。

失敗時丟 `SystemExit` 並帶原因，跟同檔 `replay()` 原有寫法一致，結構沒問題。

歸因：有證據的修復回歸（重複由本次修補引入）。`git show 3f5c3539:governance/eval/merge_replay.py | grep -c 'def must'` 得 0，修後在第 34 行。
- 修復效果有行為證據：`-k t_tsplit_replay_reads_names` 修後 2 過 0 紅。
- 配修前原始碼是 0 過 2 紅：字串裡的假定義被算成名字；git 失敗時照樣印「合併 0 次」。

## 三問

**第一問：分層與依賴方向。對齊。**
- `suite_split._part_rels` 用 `SourceFileLoader` 載入隔壁的 `scripts/lumos`，借用收檔規則。這跟 `scripts/push_queue.py:41-45`、`governance/eval/k1_stop_replay.py:11-15` 是同一種做法。
- `test_lumos.py` 的 `_keys_suite_select` 改用既有的 `_load_lumos_inproc()._suite_part_rels`。
- `merge_replay.owners` 改用 `suite_split.units` 解析名字，方向仍是 eval 依賴 scripts。
- 沒看到跨層直呼。

**第二問：命名與錯誤處理。大致對齊，不對齊的是 F1、F2。**
- 路徑檢查沿用 `_repo_ref_token_unsafe`。
- 控制字元跳脫沿用 `_kill_esc(hidden=True, wide=True)`（`scripts/lumos:34217`）。
- 寫簽章仍走 `_write_bytes_atomic`。
- `_anchor_write_sig` 越界時丟 `SuitePartsError`，跟同一組核可函式既有的丟法一致（`scripts/lumos:48110-48116`）。
- 掛鉤判斷工具鏈 repo 用 `-d skills/lumos-project-notes`，跟 `scripts/hooks/pre-push` 第 420、1084、1112 行一致。

**第三問：第二種做法。沒有引入，只有 F3 這個檔內重複。**
- `_is_toolchain_repo`、`_anchor_hook_roster`、`_suite_part_rels` 都是重用。
- `suite_split._write_all` 的還原用 `write_bytes`，跟同檔 `_write`（第 136 行）一致。
- 衝突標記計數 `_marks`：我搜了 `scripts/lumos`、`governance/eval`、`push_queue.py`，沒找到既有的同功能函式。

**表態記錄：** 六題裡沒有 `status=tension`，沒有四欄要查。

不對齊共 3 條，其中 major 0 條。

## 驗證範圍

- 只跑了三支單支測試：`t_tsplit_tamper_each_blocked`、`t_tsplit_prepush_unsaved_signature`、`t_tsplit_replay_reads_names`。
- 「修前」的做法：測試檔用 `646ff807`，只把 `scripts/lumos`、`scripts/hooks/pre-push`、`governance/eval/merge_replay.py` 換回 `3f5c3539`。
- `t_tsplit_prepush_unsaved_signature` 配修前原始碼是 3 過 2 紅（git 查不出狀態那條、消費專案提交指令那條），修後 5 過。
- 未驗：`carry`／`suite_split` 那組修補、舊清單壞檔名那組、全套測試。這些的行為與整體無回歸都是未判定。
- 臨時目錄已用指定的那行指令刪除。

## 固定席

- **Issues/code-loop守衛main-direct盲區**：修補對 `pre-push` 只動簽章提示與簽名檔提交檢查，沒碰 code-loop 守衛那段。
- **Systems/anchor-integrity**：本次修補補了掛鉤名單、壞檔名、分檔資料夾觸發一檔一份模式，筆記同步加了一條 WHY 和兩條 PITFALL。寫法上的落差見 F2。
- **Systems/lumos-cli-lifecycle**（re-inject 保留 sentinel 外內容）：修補差異的 hunk 沒碰 re-inject。
- **Systems/測試執行器**：`test_lumos.py` 的相關改動是 `_keys_suite_select` 改用主程式收檔規則，方向一致。
- **Systems/bound-tests-gate**（合約綁定測試真跑）：修補沒碰 `code-loop check` 的判定。
- **Systems/guard-kill**（rc 優先序、`--json` 一行 JSON）：修補沒碰 `guard kill`。
- **Systems/lumos-cli-read**（search 預設排除 superseded）：修補沒碰 `search`。
- **Systems/pitfalls-code-loop**：修補沒碰分級邏輯。
- **只列名的其餘節點**（測試假綠形態、loop-convergence-recording、design-loop 等）：我沒有逐篇打開，未判定。
- **本次新增的殘留**：範圍 `837ae934..646ff807` 內，`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 沒有差異，`docs/.ledger` 的差異裡 `residual` 字串出現 0 次。因此沒看到需要回答「換編號或改字重問」或「第二個代理」的殘留列。
