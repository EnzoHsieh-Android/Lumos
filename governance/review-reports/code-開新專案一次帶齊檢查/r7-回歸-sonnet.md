severity: blocker

### F1 只提醒模式下整道沒跑成，總表卻說「有跑而且放行」，秘密掃描還多寫「有發現」
severity: blocker
blocking: 是
依據: repro: `secret_scan.gate` 設 `warn`，用假的 gitleaks 讓掃描以離開碼 1 結束，帶 `LUMOS_PUSH_ATTEMPT=P1` 跑 `lumos secret-scan --diff <base>..HEAD`，再跑 `lumos enforcement`
```
帳上:{"gate":"secret-scan","kind":"warned","note":"工具以離開碼 1 結束;它最後印的是:boom",
      "attempt_id":"P1","reason":"not-scanned","undecided":null}
修前 3d71e47d:🕒 設定好了,還沒有真的檢查過的紀錄
修後 217efe48:◐ 最近一次有跑而且放行,但有幾項沒查到
      秘密掃描 — 最近一次是 2026-12-26 10:18(提交 400e90779);有發現,只提醒沒擋;有一段整段沒查;設成只提醒,不會擋
```
引句:「return (e.get("gate") == gate and e.get("kind") not in _HARMLESS) or also(e)」
- **位置**：`scripts/new_project.py:334`、`scripts/new_project.py:341`。
- **畫面上兩句都是假的**：掃描一筆都沒掃完，卻說「有跑而且放行」，也說「有發現」。
- **原因**：
  - 沒掃成時，寫下的紀錄種類是 `warned`，沒查到的項數是空值。
  - 修前把空值當成沒查成。修後刪掉了那條判斷，`warned` 又算在「放行」裡，空值只被當成「有漏查」。
- **同一根因的其他寫入點**（只讀程式，沒逐一重現）：
  - 介面契約整份沒比到時：`scripts/lumos` 第 73560 行附近。
  - 撤除條件檢查出例外時：`scripts/lumos` 第 86855 行附近。
  - 新增告警整道沒被檢查時：`_lint_new_ledger_row` 寫 `warned`、項數至少 1。新測試還把「命令清單是空的」固定成 `partial`。
- **違反的要求**：條款 S4「沒放行或沒查成應分得出」，以及使用者底線「總表不准有任何一句話說得比證據多」。
- **歸因：有證據的修復回歸**。兩版跑同一案例，結果如上。

### F2 換掉 git status 之後，子模組與符號連結的改動從「工作目錄乾淨」判定裡消失
severity: major
blocking: 是
依據: repro: 同一組 repo 在兩版各呼叫 `_e2e_precheck(p)` 與 `_dirty_non_bookkeeping(p)`，過濾器用 `HOME/.gitconfig` 裡的 `[filter "lfs"]` 模擬
```
                                  修前            修後
沒有過濾器
  子模組裡有沒提交的改動          擋下(sub)       None(放行)
全域有 filter.lfs
  子模組裡有沒提交的改動          擋下(sub)       None
  子模組指到的提交變了(未暫存)    擋下(sub)       None
  子模組指到的提交變了(已暫存)    擋下(sub)       None
  符號連結改指向(未暫存/已暫存)   擋下(link)      None
```
引句:「return _lint_wt_changed(repo_root, paths)」
- **位置**：`scripts/lumos:66686`（有過濾器那條路）、`scripts/lumos:66687`（`--ignore-submodules=dirty`）。
- **觸發面很廣**：`_has_content_filter` 讀的是含全域設定的清單。機器上跑過 `git lfs install`，每個專案都走「不看符號連結與子模組」那條路。
- **原本靠這個判定擋的東西**：
  - Android 端到端驗收紀錄的開跑前檢查（紀錄要綁提交）。
  - 殺傷力驗證與情境規則的「工作目錄要乾淨」。
  - 隔離工作樹能不能重用。
  - 總表的「之後又有幾個沒提交的改動」。改了卻會什麼都不說。
- **跟合約衝突**：
  - 條款 S15 寫「改了哪些檔應跟沒設過濾器時講的一樣」，實際不一樣。
  - 案例檔的保留項明列「子模組指到的提交變了」，有過濾器時看不到。
- **測試沒抓到**：`t_worktree_status_same_with_filter` 18 項全綠，但它沒有子模組與符號連結的案例。
- **歸因：有證據的修復回歸**。

### F3 入口把 `diff.external` 設成空字串，lumos 叫起來的命令裡 `git diff` 直接失敗
severity: major
blocking: 是
依據: repro: 兩版各載入 `scripts/lumos`，修後版先呼叫 `_git_env_no_repo_commands()`，再用 `_lint_spawn("git diff -- f > out; echo $? > rc", repo)`
```
before rc=0   輸出 7 行
wc(修後) rc=128 輸出 0 行  error: cannot run : No such file or directory | fatal: external diff died, stopping at f
```
引句:「_GIT_ENTRY_OFF = ("core.fsmonitor=false", "merge.renormalize=false", "log.showSignature=false", "diff.external=")」
- **位置**：`scripts/lumos:54543`、`scripts/lumos:119389`。
- **原因**：空字串不是「關掉」。git 2.54 會把它當成一支要執行的程式，沒帶 `--no-ext-diff` 的 `git diff` 就失敗。
- **影響面**：環境變數會傳給所有子行程，包括專案宣告的靜態檢查、合約測試和殺傷力驗證。這些命令裡有普通的 `git diff`，推送時就會紅。
- **更危險的寫法**：`x="$(git diff … | grep … || true)"` 這種寫法會拿到空字串，檢查就安靜通過。
- **計劃的代價欄沒涵蓋**：那裡只說測試要清掉 `GIT_` 變數，沒說使用者專案的命令會壞。
- **歸因：有證據的修復回歸**。

### F4 專案在子資料夾、或還沒有第一個提交時，沒提交的檔不再被看到
severity: major
blocking: 是
依據: repro: 兩版各呼叫 `_dirty_non_bookkeeping(p, untracked=True)`
```
專案在 app/，隔壁 lib/ 有沒追蹤的新檔:  修前 ['lib/']   修後 []
沒有 HEAD、a.cs 已 git add:            修前 ['a.cs']   修後 []
```
引句:「new = _fix_git_z(rr, "ls-files", "--others", "--exclude-standard", "--directory", "--no-empty-directory", "-z") if untracked else []」
- **位置**：`scripts/lumos:30556`、`scripts/lumos:30557`。
- **原因**：
  - `git ls-files --others` 只列目前資料夾底下，`git status` 列整個 repo。
  - 沒有 HEAD 時改成只看「索引對工作目錄」，已暫存的檔整批漏掉。
- **後果**：同一個「工作目錄乾淨」守衛，在這兩種專案上放行了原本會擋的狀態。
- **歸因：有證據的修復回歸**。

### F5 新增的 f-string 寫法讓本 repo 的新增告警閘擋下這次改動
severity: major
blocking: 是
依據: E5f3c941256b1
引句:「which = f"{names};最近一次結果是 {when.replace("T", " ")}(提交 {sha[:9] or '沒記'})"」
- **位置**：`scripts/new_project.py:473`。
- **重現**：`lumos lint-new --diff 3d71e47d..217efe48`
```
擋下:…帶進了新的問題(1 條新增告警)(狀態 blocked)
  - scripts/new_project.py:473 [invalid-syntax] Cannot reuse outer quote character in f-strings on Python 3.9
rc=1
```
- **範圍**：用 3.14 跑不會壞。問題在本 repo 宣告的檢查以 py39 為目標，推送會被擋。
- **歸因：有證據的修復回歸**。這一行是這次修補加的；修前版同一支檔用 `ruff check --target-version py311 --select E9` 是全過，修後版報錯。
- 這筆證據不是誤報。

## 三個問題

**① 原問題修好了嗎**
- **「已生效」拿掉了**：修後跑 `t_newproj_row_says_last_result`，17 過 0 敗。同一案例的修前版印的是「真的跑過並通過」那套說法。
- **「沒查完卻說查過」沒有修好**：換了一種說法又出現，見 F1。
- **手動檢查不執行對方設定的指令**：修後跑 `t_manual_checks_run_no_repo_commands`，11 過 0 敗，含「直接跑 git 就會執行」的對照。修前版我沒跑同一支，所以前後差異未判定。
- **秘密掃描照檔名略過**：只確認修後總表印出那段說明。實際掃描行為的測試沒跑。

**② 修補有沒有弄壞別的**
- **有**：F2、F3、F4、F5。
- **仍成立的（附同案證據）**：
  - 改、刪、改名、新增、沒追蹤這幾種，有無過濾器講的一樣：`t_worktree_status_same_with_filter` 18 過。
  - 使用者用環境變數給的 git 設定照留：兩版同一支腳本，修後 `user.name` 仍是 `envuser`。
  - 推送掛鉤叫的時候不設 `GIT_NO_LAZY_FETCH`：同一支腳本印出 `None`。
  - 秘密掃描只提醒模式沒掃成時，離開碼兩版都是 0。
  - 沒追蹤的筆記，`drift fix` 兩版都拒絕，訊息相同。
  - 秘密掃描紀錄的項數改成照畫面算：`t_newproj_undone_said_in_secret_scan` 6 過（只跑修後版）。
  - 被刪掉的函式與測試名，在圖譜、`scripts`、`skills` 裡沒有殘留引用。

**③ 新發現在兩版的結果**：F1 到 F5 都附了同一案例的修前、修後結果。

## 刪掉與換掉的東西，現在誰守

| 刪掉或換掉的 | 原本守什麼 | 現在誰守 |
|---|---|---|
| `_unfinished` 與「沒寫就當沒查完」 | 整道沒判不能算通過 | 沒有人守，見 F1 |
| 設定與工具檔指紋比對 | 通過之後改過設定要看得出來 | 改由「提交不同或有沒提交改動」那句守；子模組、符號連結、子資料夾外的檔有洞（F2、F4）。被忽略的設定檔改了也看不到（只讀程式，沒重現） |
| 掃「沒查的句子有沒有走計數出口」的測試 | 以後新加的句子不能忘了記 | 沒有人守；計劃已寫明改成盡量記 |
| 圖片與字型判斷、重做合併 | 少報固定盲點 | 改成全部計入，只會更嚴 |
| `git status` 與 `git diff` | 工作目錄改了什麼 | 換成共用函式，見 F2、F4 |

## 固定席筆記與殘留
- **合約測試閘**：擋不擋的判定沒改，只改沒查到的計數。合約測試命令會受 F3 影響。
- **殺傷力驗證**：離開碼順序與 `--json` 那兩條合約的程式沒動。它的乾淨判定受 F2 影響，測試命令受 F3 影響。
- **測試假綠形態**：新的過濾器測試缺子模組與符號連結的現場，所以 F2 照綠。
- **查詢預設排除作廢節點、設計審處置閘、治理帳可逆性、main 直推盲區**：這次修補沒動到相關程式與推送掛鉤，判不影響。
- **超出上限只列名的節點**：沒逐篇讀。
- **新增殘留**：`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 在附件給的範圍內沒有任何含殘留的新增行，所以沒有要比對的問答編號或第二代理。

## 證據包其他項
- **非同步與並行兩題**：同意不適用，改動都是同步命令列程式。
- **外部呼叫、記憶體兩題**：沒看到問題。
- **熱路徑那題**：總表內有快取。但裝了全域過濾器的機器每次都走慢路徑；計劃自己寫是 1.1 到 1.4 秒，我沒量。

## 沒驗的部分
- 沒跑整套測試。`t_push_checks_run_no_repo_commands`、`t_git_reads_run_no_repo_commands` 沒跑。
- 衝突中狀態、檔名有空白或中文、部分複本實際補抓物件，都沒造現場，未判定。
- 這次修補以外的舊問題沒另外找。

## 清理
- **我的沙盒沒刪掉**：照指定的整行指令執行，被權限保險絲擋下。我沒改用別的方式繞過，要請編排者刪（約 320 MB，只有我自己的複本與沙盒）：

`/tmp/lumos-seat-work/code-開新專案一次帶齊檢查/回歸-sonnet`

- **共用的 repo**：我沒改任何檔。裡面那筆未追蹤的帳本是 10:17 的 `loop-retro` 紀錄，不是我的指令寫的；另一支改動中的 `cap-retro.json` 在我開始跑實驗前就在。
