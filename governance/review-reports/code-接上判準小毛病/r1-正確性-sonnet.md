severity: major

我這一輪找到一個會讓推送前全套測試翻紅的 major,和兩個 minor。⚠ 我在 repo 根跑 `-k verbatim` 與 `-k lwt` 時,那兩次紅燈各留下一個 `gctl-run-*` 現場。`$TMPDIR` 裡有幾百個同名目錄屬於別的會談,我認不出哪兩個是我的,沒有刪。我只刪了第一次紅燈留下、我記下路徑的那一個。這兩個現場請編排者自行判斷要不要清。

## F1 `_wt_changed_nofilter` 只改了主程式那一份,逐字複本守衛翻紅

severity: major
blocking: 是

- **位置:** `scripts/lumos:44903-44905`,對照 `scripts/hooks/claude/check-graph-sync.py:369-372`。
- **走法:** diff 把主程式的 `_wt_changed_nofilter` 裡兩行 `t[:-1] if t.endswith(b"\n") else t` 換成 `_git_line(...)`。收工點名鉤子裡有一份「整段一字不差」的複本,沒改,而且鉤子是獨立檔、匯入不到 `_git_line`。
- **守衛:** `t_lwt_r3_nofilter_verbatim` 用 `ast.get_source_segment` 比兩份函式全文,現在兩份不同。
- **重現:** 在 repo 根跑 `python3.14 scripts/test_lumos.py -k verbatim`。輸出:

```
✗ r3甲 兩份 _wt_changed_nofilter 一字不差  ['lumos', 'check-graph-sync.py']
✗ FAILED t_lwt_r3_nofilter_verbatim(1 條斷言)
41 passed, 1 failed
```

- **為什麼是 major:** 推送前全套會擋下,作者沒跑到它。原本那兩行本來就只去一個換行,改它沒有行為收益,只是拆掉了「安全邏輯走逐字複本加守衛」的契約。
- **處理方向:** 要嘛還原那兩行,要嘛兩份一起改成同一段內嵌寫法。
- **引句:** 引句:「收工點名鉤子的找改動(_wt_changed_nofilter)是逐字複本、匯入不到這支,自己取根。」

## F2 `scripts/hooks/claude/` 下四處取 git 根仍用 strip,結構守衛沒掃到

severity: minor
blocking: 否

- **位置:** `lumos-entry-hook.py:22` 的 `Path(r.stdout.strip())`、`ci-status-hook.py:30`、`_hookevent.py:149`、`check-graph-sync.py:541` 的 `rstrip("\n")`。
- **輸入:** 目錄名為 `nl\n` 的 git repo。我載入開場掛鉤執行 `_repo_root(d)`,回的是 `.../nl`,`exists()` 為 False;正確的根是 `.../nl\n`。
- **為什麼守衛漏掉:** `t_git_toplevel_keeps_dir_name_trailing_newline` 的結構掃描只讀 `GRAPHCTL`(也就是 `scripts/lumos`),不掃這四支掛鉤。
- **影響:** 開場提醒在這種怪名 repo 裡讀不到專案,靜默略過。
- **不報成問題的類似處:** `_events_root` 的 `--git-common-dir` 和 `--absolute-git-dir` 兩處仍用 strip,但路徑以 `.git` 結尾,走不出錯。
- **引句:** 引句:「全檔取 git 根一律過這支;t_git_toplevel_keeps_dir_name_trailing_newline 掃每個 --show-toplevel 取用點守著。」

## F3 結構守衛的視窗與字面比對有縫,行為測試只蓋五個指令

severity: minor
blocking: 否

- **視窗與字面:** 守衛只認雙引號的 `"--show-toplevel"` 這個字面,且只往後看 8 行。取用點若把輸出拖過 8 行才 strip,或用單引號寫旗標,守衛不會報。
- **行為測試:** 行為測試只在換行目錄名 repo 跑 install 提示、init、deinit `--dry-run`、teardown、bootstrap。其餘約 15 處(`_dispatch_lens_graph`、`cmd_home_check`、`_note_audit_root`、`_testmap_*` 等)沒有行為覆蓋。
- **具體可過的改壞寫法:** 把任一處改成 `r.stdout.splitlines()[0]` 或 `.split("\n")[0]`,測試照綠。正則 `\.r?strip\(` 只擋 strip 和 rstrip。
- **引句:** 引句:「if j > i and '"rev-parse"' in src[j]:    # 後面另一個 git 查詢(例:查 HEAD)的輸出不是路徑,不歸這條管」

## 第 4 點兩題逐題答

### ① `_project_wire_cmd` 的每個呼叫者

我用 grep 找到的呼叫者有四個,另外 enforcement 讀 `_enforcement_root`。

| 呼叫者 | 位置 | 新判準下的結果 |
|---|---|---|
| install 結尾提示 | `scripts/lumos:36726` | 缺 hooks 目錄的半裝專案新增提示 `lumos init --force`,其他情況不變 |
| bootstrap 分流 | `scripts/lumos:39470` | 缺 hooks 目錄時從「接 hooks」變成印「補齊」、不設 `core.hooksPath`,這是修補本意 |
| bootstrap auto-init 後驗 | `scripts/lumos:39504` | 全量 init 會建 `scripts/hooks`,後驗仍成立 |
| enforcement 建議 | `scripts/lumos:41941` | 多包 OSError,行為相同 |

- **獨立圖譜 repo:** 不動。`vault == root` 先於缺項判斷回 `(None, "")`,bootstrap 仍走 `elif vault == root`。
- **無圖譜:** 不變。
- **已接上、三樣都齊:** 不變。
- **對舊專案的影響:** 缺 hooks 目錄的舊專案從「已接上」變成「中間態」。這是刻意的、方向正確的改變,因為舊判準會把 `core.hooksPath` 設到不存在的目錄。
- **只建圖譜的 `init --no-hooks` 專案:** 本來就缺 `scripts/lumos`,判準早就回 `init --force`,不變。
- **照提示做的實測:** 我在複本上做 `init --force --no-pull`,三種缺法跑完判準都翻成 `(None, '')`:

| 缺法 | init 後判準 | `scripts/hooks` |
|---|---|---|
| 缺 `scripts/hooks` | `(None, '')`,已接上 | 建出 |
| 缺 `CLAUDE.md` | `(None, '')`,已接上 | 在 |
| 缺 `scripts/lumos` | `(None, '')`,已接上 | 在 |

- **帶 `--no-hooks` 的情況:** 缺 hooks 目錄、缺 `CLAUDE.md`、缺 `scripts/lumos` 三種都不會被補。但提示本身不帶 `--no-hooks`,所以不原地打轉。
- **其餘測試:** `-k wire` 127 條全過,新增的 `t_wire_judgment_counts_missing_hooks_dir`、`t_bootstrap_vendored_project_missing_only_claude_md`、`t_enforcement_survives_unreadable_docs`、`t_git_toplevel_keeps_dir_name_trailing_newline` 都綠。這些測試守衛的是新判準與換行目錄名,不含 F1。

### ② 取用點改寫逐處比對

- **去除的內容:** 原本 `.strip()` 會一併去前導空白和 `\r`,`_git_line` 只去一個 `\n`。git 在 POSIX 印的路徑不會有前導空白,Windows 上 `text=True` 會把 `\r\n` 轉成 `\n`,所以我沒看到會出錯的情況。
- **判空:** 原本 `not x.strip()` 改成 `not _git_line(x)` 後,對空字串、`"\n"`、位元組 `b"\n"` 的判法都回空,結果不變。「只有空白」的輸出路徑不可能出現。
- **位元組與字串:** `_lint_wt_git` 走位元組、`_lens_git` 走字串,`_git_line` 兩種都收,後面接的 `os.fsdecode` 和 `Path` 都對。
- **None:** `_lens_git` 和 `_testmap_git` 的呼叫端都先判 `r is None` 或 `returncode`。`cmd_spec_freeze` 是 `g(...) or ""`。`check_output` 失敗走例外路徑。我沒找到 `stdout` 為 None 而被傳進 `_git_line` 的情況。
- **漏改:** 主程式 `--show-toplevel` 取用點都已改。`--show-prefix` 剩 `cmd_spec_freeze` 的 `rstrip("\n")`,prefix 以 `/` 結尾所以無害。`--git-common-dir` 與 `--absolute-git-dir` 見 F2。
- **結構守衛的漏洞:** 見 F3。

## 固定席圖譜節點

這份 diff 沒有走進任何一條合約的壞法;任務提示裡沒有殘留徽章,也沒有新增殘留段。

- **`lumos-cli-read` 的 search 排除 superseded 合約:** 不影響,diff 沒碰 search 路徑。
- **`lumos-cli-lifecycle` 的 re-inject 只覆蓋 sentinel 之間合約:** 不影響。diff 改了 `cmd_init` 取根,但從 `.strip()` 改成 `_git_line` 只讓換行目錄名拿到正確根,沒碰 reinject 寫入邏輯。這條合約的綁定測試是 `t_reinject_preserves_outside`,我沒有單獨跑它。
- **`guard-kill` 的 rc 優先序與 JSON 純度合約:** 不影響。`_kill_plat_top` 只改取 top 的去尾,rc 優先序和輸出純度不受牽動。
- **`bound-tests-gate`:** 這次沒動閘邏輯。F1 的紅燈是全套測試的紅,不是固定席綁定測試的紅。
- **`pitfalls-code-loop`、`loop-convergence-recording`、`reversibility-governance-ledger`、`codex-harness` 等其餘節點:** 不影響。
- **`lumos-cli-lifecycle` 的 bootstrap 分流 KEY 行:** 與程式相符。
- **`lumos-cli-lifecycle` 的 WHY 行:** 開頭仍寫「沒圖譜或沒 vendored scripts/lumos」,沒更新成含 hooks 目錄,這是措辭精度,不影響行為。
- **`lumos lint` 驗證:** `lumos lint docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md` 回 0 問題。

## manifest、角色卡與表態

- **manifest:** `pitfalls-builtin` 沒有題目。`lint:ruff` 的 4059 條是既有整檔告警,機械已判 `lint-new` 無新增,我不報。
- **表態:** 表態記錄那 5 題 `na` 對這個 diff 為真,全是同步命令列流程。
- **角色卡:** `be-api-compat` 與 `be-authz` 不適用。改動是 CLI 的內部判準與取路徑,沒有對外 API 欄位,也沒有端點授權。

總結:本報告最高等級 major
