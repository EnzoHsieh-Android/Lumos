severity: major

### F1 新的 `_changedfiles.py` 照字面寫，過不了主線的入口防護守衛
severity: major
blocking: 是 — 照字面寫，守衛一定紅。實作者只能加例外或改守衛，兩個人會做出兩種東西。
引句:「寫法照它們要求的來,不為了過關把新掛鉤加進例外」
佐證:
- file: `scripts/lumos_tests/test_git_entry_env.py:967`、`:1028`。`_gee_hardened_first` 逐檔判斷，從模組層出發，「沒有人叫的函式不算」。
- 我把 `_gee_*` 抽出來實跑：
  - 一支在公開函式開頭先呼叫 `_harden_git_env()`、再跑 `ls-files` 和 `ls-tree` 的純函式庫，仍被判為 `[(7,'scan','ls-files'), (8,'scan','ls-tree')]`。
  - 單拿 `_wt_changed_nofilter` 的原文來判，`ls-files`、`ls-tree`、`hash-object` 共五處全紅。

情境:`_changedfiles.py` 是只被別支匯入的函式庫，檔內沒有模組層呼叫，所以「設好防護之後」的行號集合是空的。守衛掃 `hooks/claude/*.py` 全部，逐字複本裡的 `ok("ls-tree", …)` 等呼叫必紅。這支是另一支檔設的防護，守衛看不到。
建議:先定一種做法並寫進計劃。例如守衛認得「由某掛鉤設好防護後才匯入的函式庫」這條明列規則，並附一個改壞會紅的樣本。

### F2 工作區比對的逐字複本自己直接開 git，跟「只能從入口開」打架
severity: major
blocking: 是 — 逐字相同的考題和清單守衛不能同時照字面成立。放寬准許表的話，這一處就沒有執行期的旗標檢查。
引句:「新掛鉤的 git 只能從上面那個入口開;」
佐證:file: `scripts/hooks/claude/impact-hook.py:809`。`_sibling_worktree_root` 內層的 `_common` 直接 `subprocess.run(["git","-C",str(d),"rev-parse","--path-format=absolute","--git-common-dir"], …)`。
情境:設計要在 `_changedfiles.py` 放它的逐字複本，同時要求該檔「只有一個開 git 的入口」。複本一放進去就有第二個開 git 的地方。改成走入口，逐字相同的考題就紅；保留原文，S27 就紅。准許表只列了 `impact-hook.py` 與 `_hookevent.py` 可直接開 `rev-parse`。
建議:寫明准許表包含 `_changedfiles.py` 的這支複本函式（只准 `rev-parse`），「只有一個入口」改成「除這支逐字複本外」。

### F3 新版 lumos 一次查多支時，卡住的那支和沒輪到的分不開
severity: major
blocking: 是 — 一支卡住的檔會讓同批其他檔一起被記失敗，兩次後整批放棄，筆記從沒出現過。
引句:「查了但失敗或逾時的照第 5 點,排到最後面,才不會一支卡住就擋掉後面的。」
佐證:
- file: `scripts/hooks/claude/impact-hook.py:1110-1115`。整批逾時時，沒收到的全部補 `None`，只記一個 `timeout`。
- `scripts/lumos` 的 `cmd_impact_files` 按輸入順序逐支算、逐行送出。
- S28 的卡住考題只配舊版假 lumos。

情境:新版 lumos，一次認領 5 支，第一支永遠卡住，整批被砍，一行都沒收到。
- 照現有函式，5 支都是失敗，〈推〉第 5 點讓 5 支都加一次。
- 「排到最後面」寫在〈裝著的 lumos 是舊版〉那段，新版這條路要不要重排沒寫。就算重排，5 支一起失敗，相對順序不變。
- 下一條指令同樣結果，5 支全部變成「試了兩次都沒確認送到」。

〈借用推筆記那支〉的表要求逐檔回「時間不夠、沒輪到」，但沒說整批模式怎麼判。
建議:寫明整批逾時時，第一支沒收到的算失敗並排最後，其餘算沒輪到、不加次數。S28 加一題新版整批、第一支永遠卡住。

### F4 有一條資安類發現,細節待修好後補
severity: minor
blocking: 否
引句:「它叫起來的 lumos 繼承同一組環境,所以裝著的 lumos 是舊版也一樣。」
(編排者遮蔽:原文不進版本庫,整份原文的 sha256 是 0fcaa1ef1c721584fd05c01b7c51639ff6c485c4ff1668a8f6caaeb5f3f31f2d。其他各條逐字保留。)

### F5 舊版提示在「只改一支」時永遠發不出來，跟 S29 的說法打架
severity: minor
blocking: 否
引句:「當裝著的 lumos 是舊版,應講一次是舊版與怎麼更新」
佐證:〈裝著的 lumos 是舊版〉寫「只有一支待推時本來就用單檔查法,不必退」；S28 預期「只改一支時沒有試那個旗標」。
情境:舊版 lumos，整個會談每次只改一支。掛鉤從不試那個旗標，無從知道是舊版。S29 預期列「單檔查詢各換成…」又要求「是舊版」出現一次，這題要改兩支以上才做得到，表裡沒寫改幾支。
建議:條款改成「退回一支一支查時講一次」，S29 寫明這題改幾支。

### F6 改程式時的守衛有認不出的開子程序寫法
severity: minor
blocking: 否
引句:「多一處、看不出開的是什麼、或子指令不在清單,就紅。」
佐證:file: `scripts/lumos_tests/test_git_entry_env.py:444-461`。實跑 `_gee_is_spawn` 與 `_gee_git_calls`，下列四種都是「不算開子程序、也抓不到 git」：
- `r=subprocess.run; r(cmd)`
- `getattr(subprocess,"run")(…)`
- `from subprocess import *` 之後的 `run(cmd)`
- `asyncio.create_subprocess_exec("git","status")`

情境:`impact-hook.py` 沒有執行期入口，只靠這層。用上面任一寫法加 `status`，守衛不紅。設計說動工只補 `run_fed`。
建議:守衛另外擋掉這幾種寫法（別名指派、`getattr`、星號匯入、`asyncio` 子程序），或寫成限制。

### 併發、效能、資源、回退與風險類
- **併發**：認領、到期、序號的形狀沒看到新洞。整批逾時的歸因是 F3。
- **效能**：0.3 秒線與改前改後相減照字面量得出來。同一事件取最慢那支，量到的是使用者實際多等的時間，新掛鉤自身時間另列。
- **資源釋放**：逾時的兩個 git 都砍都等，沒看到問題。
- **回退**：這次沒改回退段。共用檔不見時，改檔前掛鉤講明並回 0，`impact-hook.py` 模組層沒有匯入共用檔，做得到。
- **信任邊界／資安**：見 F4；既有那條資安發現不重報。
- **相容性**：舊版退路可沿用 `_run_one_by_one`，缺口是 F3 與 F5。
- **部分下載、開頭先修（S26）**：沒找到要報的問題。`_lens_hunks_base_ranges` 只有一個呼叫點。部分下載的行為我沒有另外實跑。

### 附上的合約與事故筆記
我只看了這些筆記的摘要行，不是全文。
- **改檔前推播**：只認同 repo 工作區、沒跑成要出聲，設計沒有破壞。
- **派審附筆記取改到哪幾行失敗**：S26 對應它的修好條件，沒有破壞。
- **hook 信任邊界**：不執行對方東西的方向一致；F2、F4、F6 是落實上的缺口。
- **codex-harness**：共用腳本加轉換表的做法沒有破壞。
- **派工鏡頭**：只改備援的失敗表示，沒有破壞。
- **graph-sync-coverage**：載入另一支鉤子是明寫的例外，收工點名不受影響。
- **hook 逾時預算**：外 30、內 21 符合；砍掉逾時的 git 屬於結果不快取的情形，跟「超時放手不殺」的既有例外同理。
- **派審走背景計算缺內容看不出原因**：明寫這次不修，沒有加重。

實驗目錄 `/tmp/lumos-seat-work/cmdpush-r5/seat` 已刪，repo 沒有改動。

blocking 共 3 條（F1、F2、F3）。
