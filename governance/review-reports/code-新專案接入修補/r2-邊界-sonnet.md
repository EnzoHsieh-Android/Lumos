severity: major

以下用 `python3.14 scripts/lumos` 在 clone 上實跑(HOME 與 LUMOS_HOME 都指到沙箱),對照版本為 A=9629777(基底)、B=ef8f207(r2 修補前)、after=2f7378c。

**1.** 在「獨立 vault repo」(根目錄有 MOC/ 與 Systems/,沒有 docs/*-knowledge)跑 `lumos install`,會被叫去跑 `lumos init --force`。照做會在 vault repo 裡再長出第二個 vault。
severity: major
blocking: 是
引句:「return ("lumos init --force", "、".join(lack)) if lack else (None, "")」
file: `scripts/lumos:36551`
- 失敗場景:`_vault_in` 把「根目錄本身就是 vault」也算成有圖譜,但這種 repo 本來就沒有 `scripts/lumos` 與 `CLAUDE.md`。重現步驟如下:
  1. `mkdir -p core/MOC core/Systems; git -C core init`
  2. 在 core 裡跑 `lumos install --force`,stderr 印出「⚠ 這個專案還沒接上(…,沒有工具檔 scripts/lumos、沒有 CLAUDE.md)… `lumos init --force`」。
  3. 照跑 `lumos init --force --no-pull`,輸出「✓ scaffold …/core/docs/core-knowledge」與「裝入工具檔 34 支」,並新增 AGENTS.md、CLAUDE.md、`.lumos/`、`governance/`、`scripts/`、`core.hooksPath`。
- 修前後對照:
  - A:install 不印提示。
  - B:提示是 `lumos init`,照做只印「此 repo 已有 vault: .」,另外只多了 `.lumos/` 與 `governance/` 兩個資料夾。
  - after:提示改成 `--force`,照做就造出巢狀 vault。
- 歸因:有證據的修復回歸。「對獨立 vault repo 也提示」是 r1 引入,r2 把指令改成 `--force`,才讓照做的後果從無害變成汙染。
- 修法方向:`_project_wire_cmd` 要把 `_vault_in(root) == root`(獨立 vault)排除,回 `(None, "")`。

**2.** 照提示跑 `lumos init --force`,會悄悄把使用者原本的 `core.hooksPath` 改掉。
severity: minor
blocking: 否
引句:「print(f"這個專案還沒接上 lumos({_why},專案掛鉤也沒裝)→ 在專案根跑一次\n    {_cmd}\n"」
file: `scripts/lumos:41774`
- 失敗場景:
  1. 專案有 `docs/z-knowledge`、`core.hooksPath=.husky`、`.husky/pre-commit` 與使用者自己的 CLAUDE.md,但沒有 `scripts/lumos`。
  2. `lumos enforcement` 印「沒有工具檔 scripts/lumos,專案掛鉤也沒裝 → `lumos init --force`」。
  3. 照跑後 `git config core.hooksPath` 變成 `scripts/hooks`,輸出沒有任何「覆蓋了原本的 .husky」警告,husky 的 hook 不再執行。使用者的 CLAUDE.md 規則保留(INVARIANT `t_reinject_preserves_outside` 跑過,3 passed)。
- 對照:A 的建議是 `install --force`,不碰專案的 hooksPath。
- 歸因:有證據的原有漏查。覆蓋 hooksPath 是 `_install_hooks_py` 一直以來的行為(`scripts/lumos:39090`),這次新提示把更多專案導向它。

**3.** 提示指到的指令在兩種壞掉的中間態會原地打轉:`CLAUDE.md` 是目錄,或 `scripts/lumos` 是目錄。
severity: minor
blocking: 否
引句:「(("沒有工具檔 scripts/lumos", (root / "scripts" / "lumos").is_file()),」
file: `scripts/lumos:36548`
- 失敗場景一:`CLAUDE.md` 是目錄,同時有 vault 與 `scripts/lumos`。
  - 提示是 `lumos init --force`(缺 CLAUDE.md),照跑後工具檔先複製了(「補齊缺的 33 支…換新 1 支」),隨後 `IsADirectoryError` traceback,rc=1。
- 失敗場景二:`scripts/lumos` 是目錄。
  - 照跑 rc=0,印「換新 1 支工具檔 → scripts/lumos」,實際是複製進 `scripts/lumos/lumos`。
  - 之後 `_project_wire_cmd` 仍回 `('lumos init --force', '沒有工具檔 scripts/lumos')`,永遠不收斂,「換新」的說法也是假的。
- 斷掉的 `CLAUDE.md` 捷徑照跑能建出新檔,正常。
- 歸因:未判定。init 自己的複製與讀檔路徑沒擋這兩種輸入,與新提示無關,但新提示把使用者導向這裡。

**4.** `cmd_install` 在目前目錄已被刪除時,安裝完才 traceback,rc=1。
severity: minor
blocking: 否
引句:「_hint = _install_project_hint(Path.cwd())」
file: `scripts/lumos:36532`
- 失敗場景:在已被 `rmdir` 的目錄裡跑 `lumos install --force`。
- 命令與結果:
  - A:rc=0。
  - B 與 after:`Path.cwd()` 丟 `FileNotFoundError`(位置在 `cmd_install` 內,`try` 之外),rc=1。機器層已裝好,但退出碼讓自動化以為失敗。
- 歸因:有證據的原有漏查。r1 引入,r2 修補前後行為相同,相對基底是新回歸。

**5.** 提示對不是工作專案的 git repo 也會印,屬雜訊。
severity: minor
blocking: 否
引句:「top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(cwd), capture_output=True,」
file: `scripts/lumos:36559`
- 失敗場景:`$HOME` 是 dotfiles git repo,在 `~/Downloads` 跑 `lumos install --force`,after 印「這個專案還沒接上(…/home,沒有圖譜)… `lumos init`」,A 沒有。
- 同一類:`lumos enforcement --repo <專案子目錄>` 也會印錯。
  - 範例:`--repo e3/src/deep`,而 e3 已接上。after 與 B 都印「還沒接上 lumos(沒有圖譜,…)→ `lumos init`」;A 是 `install --force`。
  - 原因:`_enforcement_root(repo)` 不往上找 repo 根,`enforcement_status` 本身的 root 也一樣,所以掛鉤列也錯報 inactive。
  - 照著跑 `lumos init` 只會印「已有 vault」,無害。
- 歸因:`--repo` 子目錄這一類,B 與 after 同一輸出,是有證據的原有漏查(r1 引入);dotfiles 那一例相對基底是新增。

## 三問、圖譜、manifest

**三問**

1. 原問題的修復效果:
   - 缺口一:install 在未接上的 git 專案根會提示。
     - input:無圖譜的 git repo。
     - expected:印 `lumos init`。
     - case_source:`t_install_hints_init_in_uninit_repo`。
     - before:A 不印提示。
     - after:我自己造的「有圖譜、無工具檔、無 CLAUDE.md」現場印出 `lumos init --force`。
     - 該測試 6 passed。
     - attribution:修復成立。
   - 缺口二:`init --force` 能補齊只建圖譜的半成品專案。
     - case_source:`t_wire_suggestion_actually_wires_half_project`,5 passed。
     - 判斷:對一般專案成立;對獨立 vault repo 不成立,見 1。
   - 其餘修復的行為證據(各 `-k` 子集全綠):
     - `newsys_` 13 passed。
     - `vendor_message` 8 passed。
     - `anchor_consumer` 5 passed。
     - `doctor_stack_skips` 4 passed。
     - `lint_new_no_config` 5 passed。
   - 空殼豁免:舊空殼節點用 `lumos append` 與手改 `about_code` 多掛檔,實跑結果一致,都照唸(「Systems/空殼 這次多管了 c.py…沒提到」)。
   - `*.gradle.kts` 與 `ANCHOR_FILES`:未做額外實跑,只讀碼;`ANCHOR_FILES` 在消費專案只丟掉 `scripts/test_autonomous_loop.py`。
2. 修補處的正常、錯誤、相鄰路徑:
   - `_project_wire_cmd` 的十種中間態,分類都符合預期:無圖譜、只有圖譜、圖譜+CLAUDE.md、圖譜+工具檔、工具檔+CLAUDE.md 但無圖譜、CLAUDE.md 是目錄、CLAUDE.md 是斷捷徑、`scripts/lumos` 是目錄、已接上、空工具檔。
   - 已接上專案的附加 worktree(路徑含空白與中文)不誤報。
   - 非 git 目錄不提示。
   - 壞掉的路徑見 1、3、4。
3. 新發現的同一案例修前後:
   - 1:A 無提示,B 提示 `init`(無害),after 提示 `--force`(汙染)。
   - 4:A rc0,B 與 after rc1。
   - 5:`--repo` 子目錄一例,B 與 after 同,A 不同。

**圖譜鏡頭(逐條)**

- `lumos-cli-lifecycle` ★INVARIANT★:`re-inject` 只覆蓋 sentinel 之間、之外 byte-equal。實測 `init --force` 後使用者的 CLAUDE.md 首行保留,綁定測試 3 passed,未被破壞。
- `lumos-cli-read`、`pitfalls-code-loop`、`bound-tests-gate`、`guard-kill`、`design-loop`、`loop-convergence-recording`、`reversibility-governance-ledger` 等:本次 diff 的行為沒有碰到這些合約的字面條款,不另判。

**表態記錄**:各題標 na 的說法與我看到的一致,沒有 async 或並行,但 `_install_project_hint` 的 `Path.cwd()` 例外路徑(見 4)沒被涵蓋。

**manifest**:整檔既有 ruff 告警,與本席的發現無關。

**未驗範圍**
- 沒有跑不帶 `-k` 的全套。
- 沒有跑 hook 實際擋提交的整條路徑,只用 `_nodehome_is_skeleton` 與一次 commit 實跑驗空殼豁免。
- 沒有對照 A 的 anchor 行為,也沒有對 `_nodehome_evaluate` 在 pre-push 範圍的 B 基底做實驗。
- 沒有驗只裝一道 hook 的情況,只讀測試。
- 我的臨時目錄已用 `rm -rf /tmp/lumos-seat-work/code-新專案接入修補/邊界-sonnet` 清掉。

severity: major
