severity: minor

我只對照了 `scripts/lumos`(工作樹是改後的版本)和計劃筆記。沒有找到 major:新碼沒有繞過既有入口,也沒有引進第二種做法。

## 三問

**1. 分層與依賴方向:對齊,有兩處小偏差。**
- 選擇點端沒有自己重算分組。`_choice_gkeys`(`scripts/lumos:96538`)和人裁的 `_situation_rule_test_entry`(`scripts/lumos:93460`)都叫引擎的 `_kill_module_group`(`scripts/lumos:31591`)。
- 引擎內部改用既有的 `_dirty_non_bookkeeping(proot, untracked=True)`(`scripts/lumos:27937`),不再自己跑 `git status`。這跟 `scripts/lumos:17944`、`57852` 的用法一致。
- 取模組平台資料都走 `_platform_module_entry`(`scripts/lumos:7266`),Android 任務檢查沿用 `_gradle_blocked_tasks`。
- 編號 jg2、jg3 是結構對、細節不一致的小處。

**2. 命名與錯誤處理:大致對齊,有三處小偏差。**
- 回傳慣例跟既有的一樣:
  - `_situation_rule_test_entry` 回 (值, 值, 錯誤),像 `_kill_module_group` 回 (值, 原因)。
  - `_choice_gkeys` 用 `return say(...)`,像 `_choice_kill_guard`。
  - `_situation_rule_entry_pick` 印完原因就回 None,像 `_situation_rule_platform_for`。
- 訊息都帶 `_MODULE_CMDS_TAG`,消毒走 `_module_cmds_show` 和 `_kill_esc`,擋下訊息走 `_situation_rule_say`。
- `_choice_kill_cross_hint` 的串流選法(被中斷印標準錯誤、否則標準輸出)照抄 `_choice_kill_unrun_hint`(`scripts/lumos:99556`)。
- 偏差見 jg1、jg4、jg5。

**3. 第二種做法:`ExitStack` 不算第二種做法。**
- `ExitStack` 全檔本來是 0 處(`grep` 確認)。
- 它處理的是「樹的壽命跨過別的平台的組」,既有的巢狀 `with` 套不進來。專案裡原本沒有另一套可對照的機制。
- 外層 `_cm()` 加 `@contextlib.contextmanager`、函式內 `import contextlib`,跟 `_isolated_worktree`(`scripts/lumos:33039`)的寫法一致。
- 計劃〈共用工作樹〉和〈依據來源〉有寫理由,程式碼那一處也有註解。
- 這是新寫法首次出現,但只有一處、理由明確,我判對齊。
- ⚠ 交編排者:`close_all` 是手寫的遞迴加 `try/finally`,用 `ExitStack` 的 `pop_all` 或外層 `callback` 也能寫成同樣效果。這是風格偏好,我不列為 finding。

## Findings

### jg1
severity: minor
blocking: 否
依據: file: `scripts/lumos:7054-7059`、`scripts/lumos:102822-102828`
引句:「warned, mwarned = set(_PLATFORM_ROOT_WARNED), set(_MODULE_CMDS_WARNED)」
- 既有:`_MODULE_CMDS_WARNED` 的註解明講它的規則跟 `_PLATFORM_ROOT_WARNED` 不同。它靠 `_stderr_is_real` 判斷,「收聲的那一次照印不記」,所以不需要逐處備份還原,也不需要 `finally`。`_unseen_decl` 只備份還原舊集合。
- 這次:`_choice_gkeys` 是第六個收聲點,卻連 `_MODULE_CMDS_WARNED` 也備份再還原。
- 這是死碼,因為收聲期間那個集合本來就不會被寫入。
- 之後的人會猜錯:看到這一處,會以為 `_stderr_is_real` 不夠用,或以為每個新收聲點都要還原兩個集合。建議刪掉 `mwarned` 那四行。

### jg2
severity: minor
blocking: 否
依據: file: `scripts/lumos:33947`(引擎各組一律用 `_guard_kill_cfg` 載入的那份資料)
引句:「return (guard["pdata"].get("platforms") or {}).get(gkey[0])」
- 這支 `_choice_gkey_entry` 對無模組組讀 `guard["pdata"]`,對模組組讀 `guard["kpdata"]`。
- 兩份是不同根載入的設定,`_choice_gkeys` 自己的 docstring 也承認「知識庫放在 repo 子資料夾時兩個根不同」。
- 引擎對無模組組也用 `kpdata`。所以同一次執行裡,覆蓋、編譯旗標、指令這幾項,無模組組讀的來源跟引擎實際跑的來源可能不同,模組組則相同。
- `_choice_kill_precheck` 的 `guard["pdata"] if mod is None else guard["kpdata"]` 是同一個分岔。
- 無模組組讀 `pdata` 是改動前就有的行為,所以我判 minor。之後的人要猜「這一組的設定到底看哪份」。⚠ 這可能是計劃有意保留的舊行為,交編排者裁。

### jg3
severity: minor
blocking: 否
依據: file: `scripts/lumos:33947`
引句:「return (pe if mod is None else _platform_module_entry(pdata, plat, mod) or pe), mod, None」
- 既有:引擎對 `_platform_module_entry` 回 None 的處理是記錯誤列,不往下跑。
- 這次:人裁的 `_situation_rule_test_entry` 在查不到模組資料時安靜退回平台資料(`or pe`)。
- `_situation_rule_android_cmd_problem` 的 `or pdata["platforms"][plat]` 也是同樣寫法。
- 同一批的 `_choice_gkeys` 對同樣的查不到卻會擋下。三處對「查不到」的處理不一致,其中兩處會安靜用平台指令。

### jg4
severity: minor
blocking: 否
依據: file: `scripts/lumos:33951`
引句:「return pe, None, _MODULE_CMDS_TAG + str(_module_cmd_items(pdata, plat, "", cache)[1])」
- 同一個「表有錯的原因句」拼法(`_MODULE_CMDS_TAG` 加 `_module_cmd_items(...)[1]`)現在有三處:引擎 `scripts/lumos:33951`、人裁 `scripts/lumos:93469`,和 `_choice_gkeys` 的 `scripts/lumos:96566`(後面接不同尾巴)。
- 三處是各抄一份,沒有抽成共用小函式。之後表錯的措辭要改,得改三處。

### jg5
severity: minor
blocking: 否
依據: file: `scripts/lumos:34730`(同一批裡 `_cache_path(self, gkey, name)` 已改名)
引句:「p["plats"].add(gk)   # 欄位名照舊叫 plats,元素是組鍵」
- 這批改了一半的名字。`_cache_path`、`_KillPrep`、`_KillCompile` 的 `c.gkey` 都改成 `gkey`。
- 但 `on_prep(self, plat, lines)`(`scripts/lumos:97720`)、`_kill_merge_off(mg, plat, …)`(`scripts/lumos:35749`)、`p["plats"]`、`cov_plats`,參數或欄位名還叫 `plat`,實際裝的是組鍵。
- 作者靠 docstring 開頭的括號補一句說明。這幾個 docstring 的第一行因此變成括號註記,不是摘要。
- 另外 `_choice_gkeys` 這個名字像取值函式,實際回 None 或 rc 2。同類既有的 `_choice_kill_precheck` 名字就讓人知道它會回 rc。
- 之後的人讀到 `plat` 可能當成平台名字串,拿去 `.get(plat)` 或比對 `tk[0]` 而踩錯。

## ⚠ 交編排者(沒有既有做法可對,不硬判)

- 新的清單欄位 `modules`、`module_merge_kind`、`module_groups` 沒有交給 `_gate_event_fit` 縮。既有的 `aborted`、`tests`、`reach_clauses`、`infect_tests` 都走 `list_key`。
- 計劃〈治理帳〉型別表與縮帳那一條(`選擇點與人裁依模組換指令_計劃.md:267`)明講這是刻意的,理由是 `modules` 丟了會讓舊帳比對判錯。所以這不是繞過,是計劃有意的例外。
- 我沒有找到既有的類似取捨可以對照。

不對齊共 5 條,其中 major 0 條
