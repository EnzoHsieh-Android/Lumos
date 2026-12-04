severity: minor

這輪程式包我逐 hunk 讀完。實跑了兩個修補點,抓到兩個小問題,都不是 blocker。

**1.**
severity: minor
blocking: 否
引句:「root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"],」
file: `scripts/lumos:39290`(bootstrap 取 git 根那行,結尾改成 `.rstrip("\n")`;`_install_project_hint` 的 `top.stdout.rstrip("\n")` 在約 36581 行,同一缺陷)
失敗場景:
- `git rev-parse` 輸出是「路徑加一個換行」,但 `rstrip("\n")` 會把所有結尾換行都去掉。
- 目錄名本身以換行結尾時,root 會少掉那個換行,指到不存在的路徑。
- 實測:在目錄 `proj\n` 裡放齊 `docs/w-knowledge`、`scripts/lumos`、`CLAUDE.md`,呼叫 `_install_project_hint`,回傳「還沒接上(…/proj,沒有圖譜)」,把已接上的專案誤報成沒有圖譜。
- bootstrap 走同樣算法,會走到「無 vault」那條,提示或自動 init 都落在錯的路徑。
- 這次改動宣稱「只去結尾換行」,新增測試只涵蓋結尾空白(`"wired "`),沒涵蓋結尾換行。
- 要精確只去一個換行,應改成 `s[:-1] if s.endswith("\n") else s`。

歸因:
- 修補在 bootstrap 取根那行引入了新的不精確。修前的 `.strip()` 對結尾換行本來就一樣錯。
- `_install_project_hint` 修前也是 `.strip()`,所以對結尾換行並沒有新回歸,只是「只去結尾換行」這個承諾沒做到。
- 同族漏查:`cmd_teardown` 與 `cmd_deinit` 取根(修前 `scripts/lumos:36667`、`36734`)仍用 `.strip()`,對結尾空白的目錄名同樣會算錯根。
- 查證命令:在 `9be80f404` 跑沙箱腳本,呼叫 `_install_project_hint(Path("…/proj\n"))`,結果如上。修前版本我只讀碼確認是 `.strip()`,沒實跑。

**2.**
severity: minor
blocking: 否
引句:「if vault is not None and wire_cmd is None and vault != root:   # ① 已是專案 → 接 hooks(git config 每機器要重接)」
file: `scripts/lumos:39301`
失敗場景:
- 被刪掉的行為:修前用 `scripts/merge-claude-settings.py` 是否存在,當作「工具已 vendored(含 hooks)」的判準。
- 新判準 `_project_wire_cmd` 只看 `scripts/lumos` 和 `CLAUDE.md`,沒有任何一處檢查 `scripts/hooks`,這條守衛沒在別處補回。
- 實測:專案只有 `docs/w-knowledge/Systems`、`scripts/lumos`、`CLAUDE.md`,沒有 `scripts/hooks`。
  - 修後跑 bootstrap:印出「裝 repo hooks…✓ hooks:core.hooksPath 已設」和「✓ bootstrap 完成」,實際 `core.hooksPath` 被設成不存在的 `scripts/hooks`,git 掛鉤全不生效。
  - 修前(`d7e02266d`)同一現場不會設 `hooksPath`(輸出裡沒有「core.hooksPath 已設」,`git config core.hooksPath` 為空)。
- 新增測試 `t_bootstrap_relative_home_wired_judgment_and_odd_names` 的 p2 現場刻意 `mkdir scripts/hooks`,恰好蓋掉這個洞。
- init 後驗證 `_project_wire_cmd(root)[0] is not None` 同樣不查 hooks。
- 嚴重度壓在 minor:正常 init 一定會把 hooks 與 scripts/lumos 一起複製,只有半殘的 vendored 狀態會踩到。

歸因:有證據的修復回歸(兩版同一現場結果不同)。

**其餘讀過但沒列的**
- `_nodehome_is_skeleton`:`SYMBOL_RE` 要求冒號緊接前綴,`t[len(m.group(1))+1:]` 的切法成立。
- `_anchor_files_for`:消費專案與 `ANCHOR_FILES` 的差集實跑只有 `scripts/test_autonomous_loop.py`;`ANCHOR_FILES` 只剩 approve 與註解在用,verify 不受影響。
- `.gradle.kts` 跳過只影響 `_stack_ext_counts`。
- `_print_vendored_copy` 的 `fresh` 判準在 `_scaffold_project` 前後一致(`_scaffold_project` 不複製工具檔)。
- 所有文字出口(提示、bootstrap 訊息)都過 `_kill_esc`。
- 沒查到呼叫端因 `_print_vendored_copy` 改字而壞:專案裡解析「結尾自癒/installer 漏」字樣的,只有已同步更新的 `t_update_dry_run_lists_vendored_changes`。

**三問**
1. 原問題的修復效果:
   - 驗證了:對結尾空白目錄名,取根不再被 `.strip()` 吃掉。這是我的推論,沒另跑兩版對照。
   - 驗證了:bootstrap 的 resolve 與 cwd 改法讓相對 `--lumos-home` 可用。實跑時 `[2/3]` 與 `[3/3]` 都正常走完,絕對路徑的 `--lumos-home` 沒問題;我沒實跑相對路徑那一支。
   - 其餘修補只靠讀碼與審閱新增測試,沒有逐項實跑。
2. 修補處的相鄰路徑:
   - 正常路徑(已接上專案)、獨立圖譜根(`vault == root`)、無圖譜,讀碼都成立。
   - 錯誤路徑有兩處失守,即 finding 1 與 2:結尾換行目錄名、半殘 vendored(缺 `scripts/hooks`)。
3. 新發現同一案例的修前、修後:
   - finding 2:修前沒設 `hooksPath`、修後設到不存在的目錄並回報成功。
   - finding 1:修前後都算錯,屬原有漏查;修前版本我只讀碼,沒實跑。
   - 未驗範圍:Windows 路徑、`resolve()` 對符號連結來源目錄的影響、`_nodehome_is_skeleton` 遇 CRLF 內容、全套測試(依規定不跑)。

**圖譜與 manifest**
- 固定席節點都屬 `lumos-cli-lifecycle` 的 `re-inject sentinel` 這類不變量。這份程式包沒動 sentinel 與 reinject 邏輯,只有 `_vendor_toolchain` 的輸出字樣變了,所以與該 INVARIANT 無衝突。
- 其餘固定席節點(`codex-harness`、`lumos-cli-read`、`bound-tests-gate`、`guard-kill` 等)與這份程式包無直接牽連。
- 整檔既有 ruff 告警,我沒另外發現新增項。
- 我沒讀 `lumos-entry-hook.py` 那段長行對行長設定的影響:repo 根沒有 ruff 設定檔,無從判斷。

總結:最高等級 minor
