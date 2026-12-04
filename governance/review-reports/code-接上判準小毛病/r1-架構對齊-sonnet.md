severity: minor

三問答案如下。對照的行號是 `/Users/enzo/harness/lumos-wire-nits` 工作樹現況(套上本 diff 之後)的 `scripts/lumos`。

**問 1:分層與依賴方向。對齊。**
- `_git_line`(`scripts/lumos:36681`)是純字串函式,不呼叫任何東西,放在 `_install_project_hint`(`scripts/lumos:36711`)前面。
- 它只被同檔的取根點呼叫,例如 `scripts/lumos:36718`、`scripts/lumos:45037`、`scripts/lumos:53012`、`scripts/lumos:75264`。包裝層(`_lens_git`、`_lint_wt_git`、`_testmap_git`)仍負責跑 git,`_git_line` 只處理輸出,沒有跨層直呼。
- `_project_wire_cmd` 多判 `scripts/hooks`(`scripts/lumos:36705` 起)的寫法,與同函式既有的「工具檔、CLAUDE.md」兩項同形:一個 `(說明, 條件)` 元組,缺的合成 `lack`。
- `scripts/hooks/claude/lumos-entry-hook.py` 只改提醒字樣,沒有新依賴。

**問 2:命名與錯誤處理。大致對齊,有兩處不一致。**
- 命名:同檔的 git 包裝是「功能前綴 + `_git`」,例如 `_lens_git`(`scripts/lumos:73508`)、`_lint_wt_git`(`scripts/lumos:45019`)、`_testmap_git`(`scripts/lumos:70247`)。`_git_line` 是通用字串整理,不是 git 呼叫包裝,用 `_git_` 前綴不會跟包裝混淆。它單獨放在檔中段,不跟那些包裝放一起,檔內本來就沒有統一擺法,這點不列。
- 錯誤處理:`cmd_enforcement` 新增的 `except OSError` 與 `_install_project_hint` 同形。
  - 兩處都是用 `try` 只包 `_project_wire_cmd(...)` 一句,註解都說明是唯讀查詢或提示不能 traceback。
  - 差別只在退回值:install 提示回 `None`,enforcement 退成 `_cmd, _why = None, ""`。這是兩個呼叫端的後續流程不同造成的,結構同形,不列。
- 不一致點見下方 A1、A2。

**問 3:第二種做法。有殘留的兩套並存,沒有重複造輪子。**
- `scripts/lumos` 裡沒有早就存在、做同一件事(只去一個結尾換行)的函式。
  - `grep` 函式名(含 strip、chomp、nl、line)沒有對應項。
  - 其他 `endswith("\n")` 的出現點都是無關用途,如寫帳本、補換行。
  - 既有的 `_git_toplevel`(`scripts/lumos:45026`)與 `_lens_repo_root` 是「跑 git 取根」,它們自己的輸出整理現在也走 `_git_line`,不是同一層的功能。
- 改寫後,`--show-toplevel` 取用點在 `scripts/lumos` 內已全數走 `_git_line`。
- 仍有三個同族取用點沒走它,見 A1、A2。
- 本 diff 範圍外,四支獨立 hook 檔仍用 `strip()`/`rstrip("\n")`,見 A3。

**A1(`--git-common-dir` 取用點漏改)**
severity: minor
blocking: 否

`_git_line` 的說明明寫涵蓋 `--git-common-dir`,但這個取用點沒改。同一檔內 `scripts/lumos:37084` 的 `_rev` 已經走 `_git_line` 讀同一個旗標,這處卻還是 `strip()`,同檔同旗標兩套寫法並存。`.git` 的上層目錄名若以空白結尾,算出的路徑會錯。

引句:「        common = Path(r.stdout.strip())」
file: `scripts/lumos:41320`

**A2(`--git-path`、`--show-prefix` 取用點未走 `_git_line`)**
severity: minor
blocking: 否

`_git_line` 的說明寫「全檔取 git 根一律過這支」,並列出 `--show-prefix` 是適用對象。同一檔裡 `scripts/lumos:44903`、`scripts/lumos:45036` 的 `--show-prefix` 已改走 `_git_line`,但下面兩處還是手寫去尾:

引句:「    rel = _spec_freeze_rel(top, (prefix or "").rstrip("\n"), str(plan)) if prefix is not None else None」
file: `scripts/lumos:76454`

引句:「        p = _under_root(repo_root, os.fsdecode(g.stdout).strip())」
file: `scripts/lumos:45079`

- `scripts/lumos:76454` 的 `rstrip("\n")` 會吃掉全部結尾換行。`--show-prefix` 結尾必是 `/`,所以結果恰好對,但與已改的同旗標處不同寫法。
- `scripts/lumos:45079` 的 `strip()` 會吃掉路徑結尾空白,與 `_git_line` 的規則相反。

**A3(獨立 hook 檔仍是舊寫法)**
severity: minor
blocking: 否

⚠ 交編排者判斷。hook 是獨立複製檔,檔內註解寫明彼此 import 不到,不能直接用 `_git_line`,所以這不算引入第二種做法。但「取 git 根只去一個換行」這條規則現在只在 `scripts/lumos` 成立。`lumos-entry-hook.py` 同一個 diff 有改動,卻保留 `strip()`。`check-graph-sync.py:369` 已有位元組版的手寫「只去一個換行」,卻沒有被當成對照來源。`t_git_toplevel_keeps_dir_name_trailing_newline` 的結構守衛只掃 `GRAPHCTL`(`scripts/lumos`),不掃 hook。

引句:「    return Path(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None」
file: `scripts/hooks/claude/lumos-entry-hook.py:26`

其餘兩處同形:`scripts/hooks/claude/ci-status-hook.py:33` 用 `.strip()`,`scripts/hooks/claude/_hookevent.py:151` 用 `.strip() or None`。`scripts/hooks/claude/check-graph-sync.py:542` 是 `rstrip("\n")`。

不對齊共 3 條,其中 major 0 條。
