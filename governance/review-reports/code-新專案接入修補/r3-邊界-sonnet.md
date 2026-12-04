severity: major

我讀完整份 diff,實驗在隔離的 clone 與沙箱 HOME 下跑。實驗的暫存目錄已刪。

### finding 1:bootstrap 的 install 子行程改在來源目錄跑後,相對路徑的來源位置會讓 install 整步失敗

severity: major
blocking: 是
引句:「                         cwd=str(home)).returncode    # 在來源目錄跑:專案層歸下面第 3 步,install 結尾不再對同一個專案另提示一次」
file: `scripts/lumos:39295`

失敗場景:
- `home = Path(lumos_home or os.environ.get("LUMOS_HOME") ...).expanduser()` 沒有轉成絕對路徑。
- 子行程的命令是 `[sys.executable, str(home/"scripts"/"lumos"), "install", "--force"]`,環境變數是 `LUMOS_HOME=str(home)`。
- 現在子行程多了 `cwd=str(home)`,上面兩個相對路徑會改以 home 為基準解讀,指到不存在的位置。
- 後果是全域指令與 user-scope skills 整個沒裝。在 cwd 是專案時,也沒有任何一步會補裝。

重現(HOME 指到沙箱,專案在 `rel/p`,來源在 `repo`):
```
cd rel/p && python3.14 <修後>/scripts/lumos bootstrap --lumos-home ../../repo </dev/null
```
- 修後:印出 `can't open file '.../repo/../../repo/scripts/lumos': [Errno 2]`、`提醒:重新安裝(install --force)失敗,回傳碼 2`、`✗ bootstrap 部分失敗:install`,bootstrap rc=1。
- 修前(2f7378c 的 scripts/lumos):同一指令 install 成功,rc=0。
- 用環境變數 `LUMOS_HOME=../../repo` 代替旗標,結果相同:修後 rc=1、修前 rc=0。
- 現有測試 `t_bootstrap_autoinit` 和 `t_wire_cmd_edges_standalone_vault_and_odd_paths`(`-k` 子集)都綠,因為測試都傳絕對路徑,沒測相對路徑。

歸因:有證據的修復回歸。`git log -S'cwd=str(home)'` 只在 d7e02266d 找到這行,修前版沒有。

### finding 2:install 提示對尾端有空白的目錄名,路徑被截掉,已接上的專案也會被誤報「沒有圖譜」

severity: minor
blocking: 否
引句:「    root = Path(top.stdout.strip())」
file: `scripts/lumos:36572`

失敗場景:
- 專案目錄名以空白、換行或全形空白結尾(例如 `wired `、`trailfw　`)。
- `git rev-parse --show-toplevel` 的輸出被 `.strip()` 削掉尾端,路徑變成不存在的 `.../wired`。
- `_vault_in` 回 None,提示說「沒有圖譜」並教 `lumos init`,即使該專案的 `docs/x-knowledge`、`scripts/lumos`、`CLAUDE.md` 三樣都齊。
- 提示裡的路徑也少了尾端空白。

重現:建一個 `wired ` 目錄,放好上述三樣後呼叫 `_install_project_hint(Path)`。修前與修後輸出相同,都是「這個專案還沒接上(…/odd2/wired,沒有圖譜)… lumos init」。
- `.rstrip("\n")` 才是正確的處理。

歸因:有證據的原有漏查。修前版 `_install_project_hint` 已有同一行 `.strip()`,r3 修補沒碰它。`bootstrap` 的 `rev-parse` 也有相同寫法。

### 三問

**① 原問題的修復效果**
- 獨立圖譜 repo(根目錄有 MOC/ + Systems/):`_project_wire_cmd` 在 `d`、`d+"/"`、相對路徑、捷徑四種寫法下都回 `(None, "")`,不提示。
- 一般專案只有圖譜時,三種寫法都回 `lumos init --force`,並列出缺工具檔與缺 CLAUDE.md。
- 根目錄同時有 `docs/x-knowledge` 與 MOC/Systems 時,`_vault_in` 先回 docs 那個,算消費專案,回 `init --force`。這是判準順序造成的,我認為可接受,沒標 finding。
- `_kill_esc` 對下列目錄名都印得對:中文、空白、全形空白(`\u3000`)、零寬(`\u200b`)、雙向覆寫(`\u202e`)、tab、換行加假指令(提示恰好兩行)、U+E0041 標記字元(印成 `\U000e0041`)。emoji 照原樣印出。
- 從專案子目錄跑,提示與在根目錄跑相同。
- `-k wire_cmd_edges`(7 項)與 `-k t_bootstrap_autoinit`(13 項)全綠。
- 上面兩條是 install 提示路徑的證據。bootstrap 子行程改 cwd 的修復有 finding 1 的回歸。

**② 修補處的正常、錯誤與相鄰呼叫路徑**
- 絕對路徑的 bootstrap 正常。
- 相對路徑的 bootstrap 失敗,見 finding 1。
- 空殼判法:範本形式的摘要(只有已知前綴、冒號後空)回 True。有內容的行、全形冒號 `RULE：`、行前有 `-`、小寫 `rule:`、正文有 `##` 標題或內文,都回 False,即照舊唸。
- 空殼判法的一個邊角:摘要寫成 YAML 清單(非字串)而且正文只有標題時,會被當空殼而不唸。現有 111 篇 Systems 全是 `|-` 字串形式,沒有這種寫法,所以我沒標 finding。
- `lint-new`:`--diff` 與 `--json` 在 no-config 時都印出新增的說明並回 rc0。`--worktree` 在未提交的空設定下回 rc3,不會被誤認成乾淨。
- anchor:對消費專案,`approve` 與 `verify` 在修前修後行為一致(相同的「不存在」提醒、0 個錨點、rc0)。我沒有造出會被排除的「工具鏈專用檔」輸入,所以這項的修復效果未驗。

**③ 新發現的同一案例在修前、修後各是什麼結果**
- finding 1:修前 rc=0、install 成功;修後 rc=1、install 沒裝。
- finding 2:修前與修後相同。

### 圖譜與 manifest

- 固定席的 lifecycle 合約 `t_reinject_preserves_outside`:本輪沒有動 reinject 的程式。
- 其他固定席節點:除空殼判法與 hook 提醒的文字外,沒有看到與合約衝突的改動。
- 行長:ruff 對 hook 回報 10 個告警,我沒有逐條比對是否都是既有的。
- Issue 〈enforcement 對新 clone 專案教 install --force 接不上掛鉤〉已登記為既有問題,這輪沒修,我也沒重複標。
- 引用的 pitfalls manifest(`lint:ruff` 整檔既有告警,`lint-new` rc0)我沒有重跑;只確認 `lint-new --diff` 在 no-config 下 rc0。

### 未驗範圍

- Windows 路徑。
- install 在 `LUMOS_HOME` 與 cwd 不同、且 home 本身在別的 git repo 內的組合。
- `vault.name` 在 bootstrap 提示裡沒有過 `_kill_esc`,屬外來文字回顯,我依專案的威脅模型沒標。
- 兩個保留案例 `t_wire_suggestion_actually_wires_half_project` 與 `t_install_hints_init_in_uninit_repo` 我沒跑。

總結:最高等級 major
