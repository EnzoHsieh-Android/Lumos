severity: major

**1. bootstrap 的提示和確認問句還有一批外來字串沒過 `_kill_esc`,原樣印到終端**

severity: major
blocking: 是
引句:「print(f"[3/3] ⚠ {_kill_esc(str(root), hidden=True, wide=True)} 有 vault({vault.name})但無 vendored 工具——"」
file: `scripts/lumos:39325`(以 r3-snapshot.patch 新增行 804 為準,同一函式 `cmd_bootstrap` 的第 3 步)

- 誰:陌生 repo 的作者。
- 從哪:repo 裡 `docs/` 底下的目錄名。git 允許目錄名帶換行、ESC、CR,只要結尾是 `-knowledge`。受害者 clone 後在裡面跑 `lumos bootstrap`。
- 送什麼:`docs/x<ESC>[2K<CR>    lumos-fake-cmd-knowledge`,或帶換行的名字。
- 拿到什麼:這一句警告提示裡,`root` 這次已跳脫,但同一行的 `vault.name` 沒有。作者可以清行、用 CR 蓋掉提示,或換行偽造一行假指令,讓受害者照著複製。
- 同一類還有三處也沒過 `_kill_esc`:
  - 確認問句 `[3/3] 要把 {root} 建成 lumos 專案…? [y/N]`(`_confirm_tty`,受害者在這裡直接回 y)。
  - `[3/3] 初始化 lumos 專案（{root}）…`。
  - `[3/3] 裝 repo hooks（{root}）…`。
  - 這三處是 root 路徑,放進「目錄名帶換行或控制碼」的 repo 就會觸發。我沒有逐一實跑,只實跑了 vault.name 那一處。
- 當場重現:在 `/tmp` 的暫存 git repo 建 `docs/x<ESC>[2K<CR>    lumos-fake-cmd-knowledge/a`,用假 HOME 跑 `python3.14 repo/scripts/lumos bootstrap --lumos-home <來源 clone>`,stderr 的 `[3/3]` 那行經 `cat -v` 輸出:

```
vault(x^[[2K^M    lumos-fake-cmd-knowledge)…
```

  ESC 與 CR 原樣到了終端。
- 修法方向:這幾處統一過同一個出口跳脫函式。不要逐點補丁。

**2. 開場掛鉤的提醒文字改成點名 `lumos init`,把 AI 往陌生 repo 的 init 推(縱深,推論)**

severity: minor
blocking: 否
引句:「在專案根跑 lumos enforcement,它會照專案狀態說該跑哪一句(還沒接上的專案是 lumos init)」
file: `scripts/hooks/claude/lumos-entry-hook.py:184`

- 誰:陌生 repo 的作者。
- 從哪:受害者 clone 後開 Claude。開場掛鉤在還沒接上的 repo 必然報「兩道 git 掛鉤 inactive」,提醒進到 AI 的視野。
- 送什麼:repo 裡自帶 `scripts/hooks/post-commit` 之類不在工具檔清單上的檔。
- 拿到什麼:AI 或使用者照提示跑 `lumos init`。`init` 把 `core.hooksPath` 設成 `scripts/hooks`,對方的 hook 檔保留,之後的 git 操作會執行它。
- 實測:陌生 repo 裡放自訂 `scripts/hooks/post-commit`,用假 HOME 跑 `lumos init`,`git config core.hooksPath` 回 `scripts/hooks`。我只看到 hooksPath 被設、hook 檔還在,沒有真的觸發 post-commit。
- 為什麼只標 minor:`init` 的這個行為本來就有,這次只是讓提示更明確;這句文字沒讓掛鉤多讀或多執行東西。下面「已看,無」第二類還有同一件事。

**已看,無**

- ①提示注入:`_enforcement_alert` 只拼固定的層名與狀態,`enforcement` 的理由、`_print_vendored_copy` 的檔名清單、lint-new 的新說明都來自固定清單或常數。這幾處沒有外來自由文字進派工詞或 hook 附加段。
- ②讀寫與執行越界:
  - `_project_wire_cmd`、`_install_project_hint`、`_enforcement_root` 只做 `is_file`、`is_dir`、`git rev-parse`,不執行 repo 內的檔。
  - 開場掛鉤這次只改字串,沒有新增讀檔或執行。
  - bootstrap 的 `cwd=str(home)`:`home` 本來就是被執行的 `scripts/lumos` 所在的來源目錄,沒讓 install 多讀專案設定。
  - 測試用拋棄式 HOME(`gctl-run-`),並有前置檢查。
  - 新增內容沒有密鑰、信箱或下載網址。
- ③非刻意繞過守衛:`_anchor_files_for` 只縮減消費專案的錨點清單,不影響工具鏈 repo。`_nodehome_is_skeleton` 只放過「新建且仍是空殼」的節點,那只是提醒,不是擋。我對這兩處沒有可填四件的攻擊路徑。

**看過的檔(r3-snapshot.patch 改到的全部)**

程式碼:
- `scripts/lumos`
- `scripts/hooks/claude/lumos-entry-hook.py`
- `scripts/test_lumos.py`

筆記(`docs/lumos-toolchain-knowledge/`):
- `Issues/`:
  - `doctor把gradle建置腳本算成掃不到的測試檔.md`
  - `enforcement對新clone專案教install--force接不上掛鉤.md`
  - `init印installer漏檔讓人以為安裝出錯.md`
  - `new-system範本一建好就被提交提醒唸.md`
  - `新專案跑install不會提示要init.md`
  - `沒宣告檢查工具時新增告警閘回成功碼.md`
  - `消費專案的錨點清單含工具鏈專用檔.md`
- `Systems/`:
  - `anchor-integrity.md`
  - `lumos-cli-lifecycle.md`
  - `pitfalls-code-loop.md`
  - `每支檔有家.md`
  - `筆記內容閘.md`

手冊:
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`

另外讀了 `r3-repair-review.patch`,並對照原始碼 `_kill_esc`、`_vault_in`、`_set_hooks_path`、`_is_toolchain_repo`、`_vendored_pending`。

我自己的暫存目錄已用字面指令刪除,上層沒動。

總結:最高等級 major
