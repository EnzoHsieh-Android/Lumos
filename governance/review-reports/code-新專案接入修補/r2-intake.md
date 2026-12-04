# code-新專案接入修補 r2 收貨紀錄

七席全回(正確性、資源、邊界、合約與圖譜、通才、架構對齊、資安),都是 sonnet,沒派外家席(使用者裁)。審材:r2-snapshot.patch(96297778a..2f7378c2,1457 行,排除卷證目錄)、修補差異 r2-repair-review.patch(ef8f2072 → 2f7378c2,441 行)、來源紀錄 r2-repair-binding.json、待驗案例 r2-behavior-cases.json。報告從各席逐字稿原樣存檔。

格式退回兩席:資源席第一版等級寫成 `severity: none`(收貨只收 clean/minor/major/blocker);合約與圖譜席第一版結尾寫 `max severity: major`。兩席各自原樣重交、只改那兩行,存檔的是重交版。收貨時 repo 沒被席位動過(`git status` 只有治理帳與本卷證目錄)。

本輪發現共 18 條:正1、正2、邊1–邊5、合1–合3、通1–通5、架1、架2、安1;資源席 clean(0 條)。

## 機械重現(quote-check 錨不到的)

| id | 錨不到的引句 | 重現 | 判定 |
|---|---|---|---|
| 合1 | 跑 lumos init 補齊(不自動動) | `grep -n '跑 \`lumos init\` 補齊(不自動動)' scripts/lumos` → 第 39316 行(cmd_bootstrap 中間態分支,不在 diff hunk) | HIT,採信 |
| 合2 | 退出碼 1 擋、0 乾淨、3 沒檢查到(不算乾淨) | `grep -n` 同字樣 `skills/lumos-project-notes/commands/06-代碼審與推送.md` → 第 14 行(不在 diff) | HIT,採信 |
| 通2 | 細節與修法:lumos enforcement(多半是在專案根跑 lumos install --force) | `grep -n` 同字樣 `scripts/hooks/claude/lumos-entry-hook.py` → 第 191 行(不在 diff) | HIT,採信 |

refcheck 的 missing 都是席位自己造的假專案路徑(`docs/z-knowledge`、`scripts/lumos/lumos`、`docs/h-knowledge/Systems/`),不影響引句與 `scripts/lumos` 佐證。

## 根因分組與處置

同輪有 major(邊1、合1、合2、架1),原報 major 全折;原報 minor 折 8 條、附理由放行 6 條(載體帶 `--finding-source`)。

- **G1 接上判準的邊界與同一判準的其他出口**(邊1、邊4、合1、合3、通4、安1):
  - 邊1 根目錄本身就是圖譜的獨立圖譜 repo(`_vault_in` 也認得它)被判成「有圖譜、缺工具檔」,提示 `lumos init --force`,照做會在裡面再長一個 `docs/<名>-knowledge`。→ `_project_wire_cmd` 遇到圖譜就是根目錄本身時回「已接上」。
  - 合1 `lumos bootstrap` 的「有圖譜、缺工具檔」中間態還教不帶 --force 的 `lumos init`,跟同一趟 install 印的新提示打架。→ 改用同一判準;獨立圖譜 repo 另一分支說「本身就是圖譜 repo,不裝專案層」。
  - 合3 bootstrap 第 2 步的 install 子行程在專案目錄跑,印「還沒接上」,第 3 步卻自己 init。→ 子行程改在來源目錄跑,專案層只由第 3 步處理。
  - 邊4 目前目錄已被刪掉時 `Path.cwd()` 在 try 之外丟例外,install 裝完才回 1。→ 取目前目錄移進提示函式的 try。
  - 通4 「工具來源 repo 本身不提示」的分支碰不到(來源 repo 三樣都齊,判準本來就回已接上),改壞也沒測試紅。→ 照手冊「存活落在碰不到的分支就刪掉那段」刪除,docstring 改寫成「已接上的專案(含來源 repo 本身)」。
  - 安1 提示把 `git rev-parse --show-toplevel` 的路徑原樣印出,目錄名的換行與 ESC 會進終端、在「照這句跑」旁偽造一行。→ 路徑過既有的 `_kill_esc(hidden=True, wide=True)`(bootstrap 那兩句一起)。
- **G2 文件與提醒還講舊說法**(合2、通2、通5):
  - 合2 指令速查 06 還寫「lint-new 退出碼 0 乾淨」,沒宣告檢查工具的 no-config 也是 0。→ 改寫成「0 乾淨或刻意不查(no-config…派工詞寫明)」。
  - 通2 開場掛鉤的「防護沒生效」提醒一律說「多半是在專案根跑 lumos install --force」。→ 改成看 `lumos enforcement` 照專案狀態給的那一句(還沒接上的專案是 lumos init)。
  - 通5 第 1 輪修補把「代碼審 r1」這種輪次寫進 Systems 筆記與 Issue。→ 拿掉,改寫成規則本身。
- **G3 空殼判法另寫一套**(架1):`_nodehome_is_skeleton` 用自寫的 `[A-Z][A-Z-]*:` 判佔位行,同一份 diff 的 `_ns_tag_hints_collect` 與既有 `context_marker_warnings` 都用 `SYMBOL_RE` 加「冒號後 strip 為空」。→ 改用同一判法(不認得的前綴如 `TODO:` 不算佔位行)。
- **G4 測試缺口**(通3):「兩道掛鉤都 inactive」條件只測了拿掉 pre-push 那半。→ 補「只有 pre-push inactive」案例。
- **G5 第一次裝的判法**(通1):「第一次裝」看任一工具檔路徑在不在,專案自己剛好有同路徑檔(例 `scripts/hooks/pre-commit`)時第一次裝被說成「補齊缺的」,而且蓋掉專案原檔沒講。→ 改看有沒有工具本體 `scripts/lumos`;第一次裝撞到同路徑檔時另一行講蓋掉了哪幾支。
- **放行**:
  - 正1 專案層齊了、只有 `core.hooksPath` 沒設(例:新 clone)時 enforcement 教 install --force 接不上。這是修補前就有的行為,修前修後輸出逐字相同;改成一律教 `lumos init --force` 會不出聲地蓋掉專案自己的 `core.hooksPath`(見邊2),要另外設計。延後到 [[Issues/enforcement對新clone專案教install--force接不上掛鉤]](本輪新開)。
  - 正2 `lint-new --worktree`(寫完當下的掛鉤路徑)在 no-config 時沒印新那句。Issue 的範圍是派審前的 `--diff` 檢查;`--worktree` 是每次編輯的掛鉤出口,多印一句會變成每次編輯都響的噪音,不修。
  - 邊2 照提示跑 `lumos init --force` 會把專案自己的 `core.hooksPath`(例 `.husky`)改成 `scripts/hooks` 不出聲。這是 init 一直以來設掛鉤的行為,要接上 lumos 的掛鉤就要改它;不出聲的部分併入正1 那篇 Issue 的〈什麼條件算修好〉一起處理。
  - 邊3 `CLAUDE.md` 或 `scripts/lumos` 是目錄時照提示跑會炸或原地打轉。檔案類型壞掉不是照常操作會出現的中間態,炸的是 init 既有的複製與讀檔路徑,不在這次範圍。
  - 邊5 在家目錄是 dotfiles git repo 的子目錄跑 install 會多印提示;`enforcement --repo <子目錄>` 判錯根。前者分不出「不打算接 lumos 的 git repo」,提示只是一句、照做無害;後者是 `_enforcement_root` 不往上找的既有行為(修補前同樣輸出)。
  - 架2 `_enforcement_root` 跟 `_anchor_repo_root` 各一份往上找 `.git`。席位自己判兩者語意不同(找不到時一個回 None 印錯、一個退回目前目錄)、不能直接共用,而且是把既有內嵌那份抽成函式,沒有多一份。

## 先查世界

- G1 `PRIOR-ART:` 終端輸出的控制字元注入是 CWE-150;2026 年 broot 的檔名與目錄名直接印到樹狀視圖、tracing-subscriber 0.3.20 前的 ANSI 注入、onefetch 印 repo 資訊不去控制字元,修法都是在輸出到終端那一刻把控制字元跳脫掉。採用:印路徑那一刻過本 repo 既有的 `_kill_esc(hidden=True, wide=True)`,不另寫。來源:https://cwe.mitre.org/data/definitions/150.html 、 https://www.vulncheck.com/advisories/broot-terminal-escape-sequence-injection-via-unsanitized-file-and-directory-names-in-the-tree-view 。提示指令要照狀態給、照做要能解(第 1 輪已查的 CLI 指引同樣適用):https://lbnl-ucb-sti.github.io/consist/cli-error-style
- G2 `PRIOR-ART:` 同一說法有多處出處時一次改完(第 1 輪的〈先列出處清單〉);這輪用 grep 列出「多半是在專案根跑 lumos install --force」「0 乾淨」「代碼審 r1」的全部出處。沒有外部做法要借。
- G3 `PRIOR-ART:` 判佔位行沿用專案既有 `SYMBOL_RE` 與 lint 那條路的判法(架構對齊席點名的鄰居),不另寫正規式。
- G4 `PRIOR-ART:` 同第 1 輪 G2 的變異測試做法(PIT RemoveConditionals:讓那個運算元單獨決定結果):https://pitest.org/quickstart/mutators
- G5 `PRIOR-ART:` 判「第一次裝」改看安裝的主體檔在不在,同類安裝器(例 Homebrew 判 keg 是否已裝看主程式所在)以主體為準;沒有查到更直接的規範,照本 repo `_vendored_manifest_write`、`_vendored_state` 以工具本體為準的慣例。

## 出處清單(修前先列)

- G1 接上判準的讀者:`_install_project_hint`(install 結尾)、`cmd_enforcement` 建議段、`cmd_bootstrap` 第 3 步中間態分支(新接上同一判準);印專案路徑給人看的出口:install 提示、bootstrap 中間態與獨立圖譜兩句。反向案例:一般專案只有圖譜仍提示 `--force`;已接上不提示;非 git 不提示。
- G2 出處:`grep -rn '多半是在專案根跑 lumos install --force'` 只有開場掛鉤一處;`grep -rn '0 乾淨' skills/ docs/…/Systems` 只有指令速查 06 一處;「代碼審 r1」在這次新寫的筆記行與 Issue 修法段兩處(既有節點的舊輪次字樣不在這次範圍)。
- G3 同一判法的出處:`context_marker_warnings`、`_ns_tag_hints_collect`、`_nodehome_is_skeleton`。
- G5 「第一次裝」只有 `_vendor_toolchain` 一處算,`_print_vendored_copy` 印。

## 修前紅、修後綠

把修後的測試檔放到修前版本(2f7378c2)的乾淨複本跑:
- `t_wire_cmd_edges_standalone_vault_and_odd_paths` 5 紅(獨立圖譜回 init --force、提示出現;提示含原樣 ESC、路徑換行撐出第三行;目前目錄被刪 rc=1 traceback)、2 綠(前置)。
- `t_bootstrap_autoinit` 3 紅(--init 時另印還沒接上;中間態沒教 --force;獨立圖譜 repo 沒說本身就是圖譜)。
- `t_newsys_skeleton_exemption_only_new_and_empty` 1 紅(`TODO:` 被當佔位行)。
- `t_vendor_message_first_init_vs_refill` 2 紅(撞名時說補齊、沒講蓋掉哪一支)。
- `t_entry_hook_enforcement_alert` 1 紅(提醒仍說 install --force)。
- 通3 只補測試:修後程式把條件的 pre-commit 那半拿掉,`t_enforcement_suggestion_follows_each_condition` 7 passed 1 failed(只有 pre-push 沒裝那條紅);原樣 8 passed。
修後工作樹以上各支全綠;相關子集結果見 r2-repro.txt。

保留案例:install 提示(沒圖譜給 `lumos init`、已接上與非 git 不提示)、enforcement 只缺機器層照舊 install --force、剛建的空殼不唸、新節點寫了正文照唸、lint-new no-config 照舊 rc0 並明講——修後照綠。

## 修補因果核對(第 1 輪修補 ef8f2072 → 2f7378c2)

| id | 歸因 | 證據 |
|---|---|---|
| 邊1 | 修補造成 | 修前(ef8f2072)獨立圖譜 repo 的提示是 `lumos init`,照做只印已有 vault、無害;修後提示變 `lumos init --force`,照做長出第二個圖譜(席位兩版實跑) |
| 通5 | 修補造成 | 「代碼審 r1」字樣是第 1 輪修補新寫進筆記的(r2-repair-review.patch 可見) |
| 通3 | 非回歸 | 第 1 輪修補補的測試沒涵蓋 pre-commit 那半;條件本身修補前就有,行為沒變 |
| 邊4、合3、通4、安1、架1、通1 | 非回歸 | 對應程式在 ef8f2072(第 1 輪被審版本)就已存在,修補沒有動到那幾行 |
| 合1、合2、通2、正1、正2、邊2、邊3、邊5、架2 | 非回歸 | 修補前後同文或同輸出(席位兩版查證) |

`--regression-set` 填 邊1,通5。
