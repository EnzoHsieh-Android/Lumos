severity: major

1. 引入第二種「專案接上了沒」的判準,而且跟 `cmd_bootstrap` 自己那一支並存
severity: major
blocking: 否
引句:「_cmd = _project_wire_cmd(root)[0] or "lumos init --force"」
對照佐證:新碼 `scripts/lumos:39326`(判準在 `scripts/lumos:36541-36560` 的 `_project_wire_cmd`:看 `scripts/lumos` 與 `CLAUDE.md`)
對照佐證:既有鄰居 `scripts/lumos:39311`(同一個函式裡的 `vendored = (root / "scripts" / "merge-claude-settings.py").exists()`,決定走 ① 接 hooks 還是 ② 中間態)
- `cmd_bootstrap` 判分支用 `merge-claude-settings.py` 在不在。這次新增的 `_project_wire_cmd` 判「接上了沒」改用 `scripts/lumos` 與 `CLAUDE.md`。
- 兩套判準現在在同一個函式裡並存。diff 的註解說訊息「跟 install 結尾、enforcement 同一判準」,但分支本身沒換。
- 這兩個標記一個專案可以只有其中一個。有圖譜、有 `scripts/lumos`、有 `CLAUDE.md`,但沒有 `merge-claude-settings.py`:分支判成 ②「無 vendored 工具」,訊息卻要叫人補齊。這時 `_project_wire_cmd` 回 None,只靠 `or "lumos init --force"` 的後備字串補上。
- 反過來,有 `merge-claude-settings.py` 卻缺 `scripts/lumos` 或 `CLAUDE.md`:bootstrap 走 ① 去裝 hooks,而 `install`、`enforcement` 會說「還沒接上」。
- 那個 `or` 後備本身就是兩套判準對不上的痕跡。
- 同檔 `scripts/lumos:39347` 也用 `merge-claude-settings.py` 當「裝了沒」的標記,所以 `_project_wire_cmd` 比起鄰居的慣例是另起的一套。

2. `_nodehome_is_skeleton` 另外手寫了一份「frontmatter → 摘要字串」,失敗語意跟同家族的 `_home_scan_text` 不同
severity: minor
blocking: 否
引句:「v = parse_frontmatter(fm)[0].get("summary")」
對照佐證:新碼 `scripts/lumos:52591`(例外時 `return False`)
對照佐證:既有鄰居 `scripts/lumos:71615-71626`(`_home_scan_text`,例外時 `summ = ""`,兩支都是 nodehome 家族)
- 結構還算對:都是 `split_frontmatter` 加 `parse_frontmatter`。差別只在例外時的處理。
- 專案另有 `_ns_summary_logical` 與 `_note_summary_entries`(`scripts/lumos:4490`)這種共用的摘要讀法。skeleton 判法得抓「摘要裡有非前綴行」,這兩支做不到,所以只列 minor。

**三問**

1. 分層與依賴方向:新碼都放在 `scripts/lumos` 同檔,依賴方向跟鄰居一樣,沒有跨層直呼。
   - `_project_wire_cmd` 在 `scripts/lumos:36541`,被 `_install_project_hint`、`cmd_enforcement`、`cmd_bootstrap` 往下呼叫。
   - `_print_vendored_copy` 抽在 `_vendor_toolchain` 前面。
   - `_anchor_files_for` 用 `_is_toolchain_repo` 與 `_VENDORED_ALL`(`scripts/lumos:37426`、`37512`)。
   - 開場掛鉤 `lumos-entry-hook.py` 只改提醒字串,仍是用子程序問 `lumos enforcement`,沒有 import 主程式。
   - 唯一的結構落差是 finding 1:判準的來源不止一個。

2. 命名與錯誤處理:大致一致。
   - 命名:`_project_wire_cmd`、`_enforcement_root`、`_anchor_files_for`、`_print_vendored_copy` 都是底線開頭的私有函式,跟 `_vault_in`、`_anchor_repo_root` 同風格。
   - 出口消毒:`_kill_esc(..., hidden=True, wide=True)` 跟 `scripts/lumos:8533`、`15449`、`27645`、`40961` 同一組參數。
   - stdout/stderr:install 的 ⚠ 走 stderr,跟同函式的 PATH 提醒一致(`scripts/lumos:36532`)。同函式的 `_sync_msg` 的 ⚠ 是走 stdout。diff 註解寫的「⚠ 一律走 stderr」說得比實況滿,但新碼本身跟最近的鄰居對齊。
   - enforcement 的建議印 stdout,跟同函式其他輸出一致。
   - `_install_project_hint` 的 `timeout=10` 是字面值,同區 `scripts/lumos:36469` 也是,所以不列。
   - 嚴格解碼並吞掉例外,跟 `cmd_init`、`cmd_bootstrap` 的「解不了就當不在專案」一致。
   - 測試:`t_wire_cmd_edges_standalone_vault_and_odd_paths` 與 `t_newsys_skeleton_exemption_only_new_and_empty` 用 `_load_lumos()`,同檔大多數鄰居用 `_load_lumos_inproc()`。兩支輔助函式都是既有的,不列 finding。

3. 第二種做法:
   - 有一處,就是 finding 1。
   - 另有兩處同形狀但程度輕:
     - `_enforcement_root` 是「往上找 `.git`」的又一份,和 `_anchor_repo_root`(`scripts/lumos:39514`)失敗語意不同。這種寫法全檔有十幾份,屬既有慣例。
     - `_nodehome_is_skeleton` 就是 finding 2。
   - 棧別檢核題:這次沒有表態記錄,我沒有發現哪一題答了 satisfied 卻跟既有做法不一樣。

不對齊共 2 條,其中 major 1 條
總結:最高等級 major
