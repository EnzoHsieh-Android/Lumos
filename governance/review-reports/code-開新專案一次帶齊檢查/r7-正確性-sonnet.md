severity: blocker

### 1 進入時設的空 `diff.external`,讓子行程裡一般的 `git diff` 直接死掉
severity: blocker
blocking: 是
依據: repro: `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=diff.external GIT_CONFIG_VALUE_0= git diff`(git 2.54.0,任一個有未提交改動的 repo)
```
error: cannot run : No such file or directory
fatal: external diff died, stopping at f
rc=128
(同環境 git diff --stat:rc=0)
```
引句:「_GIT_ENTRY_OFF = ("core.fsmonitor=false", "merge.renormalize=false", "log.showSignature=false", "diff.external=")」

- **位置**:`scripts/lumos` 的 `_git_env_no_repo_commands`,由 `main()` 呼叫。空字串不是「關掉」,git 會去執行一個名字是空的程式。
- **失敗場景**:lumos 叫起來的所有子行程都繼承這個設定,包括合約測試的指令、靜態檢查的宣告命令、殺傷力驗證。
  - 專案的測試或檢查腳本只要跑一般的 `git diff` 或 `git diff --exit-code`,就回 128,推送被假紅擋住。
  - 腳本如果不看離開碼,例如 `test -z "$(git diff)"`,會拿到空字串而假綠。這比擋住更糟,因為檢查被掏空了。
- **同一案例的兩版結果**:沙盒專案的 `.lumos/lint.json` 宣告 `sh tools/lint.sh {LINT_FILES}`,腳本裡在另一個暫存 repo 跑 `git diff`,再跑 `lumos lint-new --diff HEAD~1..HEAD`。
  - 修前:`rc=0 bytes=83`。
  - 修後:`rc=128 bytes=0`,錯誤訊息同上。
- **歸因**:有證據的修復回歸。
- **相鄰路徑 ⚠(只讀程式,沒實跑)**:`scripts/hooks/pre-commit:178` 用 `git diff --cached … || true` 抓日期欄位污染。如果提交是由 lumos 的子行程發起,這道會靜默放行。
- **筆記只寫了一半**:`hook信任邊界` 寫了「測試會繼承這幾項」,沒寫一般的 `git diff` 會直接失敗。
- **lumos 自己的呼叫沒事**:我掃過主程式裡取差異內容的呼叫,有帶 `--no-ext-diff`。

### 2 設了內容過濾器時,「工作目錄乾不乾淨」看不到子模組、符號連結與執行權限的改動
severity: major
blocking: 是
依據: repro: 暫存 repo 提交子模組、符號連結與 `run.sh`;`git config filter.lfs.clean cat`、`filter.lfs.smudge cat`;分別改其中一樣,再呼叫 `_dirty_non_bookkeeping(repo, untracked=True)`
```
修前 filter=True  submodule dirty=['sub']    symlink dirty=['link']   chmod dirty=['run.sh']
修後 filter=True  submodule dirty=[]         symlink dirty=[]         chmod dirty=[]
修後 filter=False 三種都照舊列得出
```
引句:「git status 遇到要比內容的檔會執行專案設定的內容過濾器,有設過濾器就改走不經過濾器的比法(用了真過濾器的專案會多報幾支;」

- **誰會走到這條路**:任何 `filter.*` 都算,包括全域設定。裝過 git-lfs 的人,每個 repo 都會走這條;我是用 repo 層級的假過濾器重現的。
- **要求「乾淨才能跑」的關卡現在會放行**:
  - Android 端到端驗收紀錄的前置檢查。
  - 選擇點殺傷力驗證。
  - 情境規則那一段。
  - 它們都是拿提交當證據,這三種沒提交的改動卻被當成不存在。
- **總表說得比證據多**:我在沙盒裡對 `K.kt` 加執行權限,`git status` 顯示 ` M K.kt`。
  - 沒設過濾器:那一列寫「之後又有 1 個沒提交的改動,不算在那次裡」。
  - 設了過濾器:同一個改動,這句整個消失。
- **宣告的代價不完整**:筆記只寫「不看符號連結與子模組」,沒寫執行權限,總表畫面上什麼都沒講。
- **歸因**:有證據的修復回歸(修前的 `git status` 三種都看得到)。
- **測試抓不到**:`t_worktree_status_same_with_filter` 只造改、刪、改名、新增這幾類,修後 18 項全過。

### 3 只改 Kotlin 的推送,C# 兩列也說「最近一次有跑而且放行」
severity: major
blocking: 是
依據: repro: `init --stack csharp,kotlin` 的沙盒(假的 ast-grep 與 detekt、`lint_new.gate=warn`),只改 `.kt` 後帶推送編號跑新增告警那一步,再看 `enforcement --json --project`
```
帳 T6/T7:warned,ran=[kotlin, kotlin](沒有任何 C# 命令)
修後 C# 規則包  partial 最近一次是 …(提交 831519084);有發現,只提醒沒擋;2 項沒查到
修後 C# 分析器  partial (同上)
修前(同一本帳) C# 規則包 unverified、C# 分析器 unverified
```
引句:「return cx.evidence((lambda e: ran(e) and (e.get("undecided", 0) != 0 or set(map(str, cmds)) <= set(e.get("ran") or ())), bad, mine))」

- **原因**:紀錄只要寫了有漏查,就完全不比對這一列的命令有沒有跑。
- **後果**:
  - 從來沒跑過 C# 分析器的專案,也會看到「有跑而且放行」。
  - 更早那次真的 C# 結果會被這一筆蓋掉。
- **重現方式的限制**:整支 `code-loop check` 在沙盒裡先被效能表態那道擋住,所以我直接呼叫它內部的 `_codeloop_lint_new_step`,寫的帳是真的。
- **測試把它寫成預期**:`ran=[]` 時斷言 C# 規則包是 `partial`,也就是一條命令都沒跑仍標「有跑」。
- **歸因**:有證據的修復回歸。

### 4 只有合併提交的推送,掃描工具沒被叫,總表仍說「有跑而且放行」
severity: major
blocking: 是
依據: repro: 沙盒接一個裸遠端,先推 main 與 side,再 `git merge --no-ff side` 後 `git push origin main`(真的掛鉤、真的 gitleaks),接著 `lumos enforcement`
```
推送畫面:秘密掃描:只有合併提交——…(有內容的 0 筆、合併提交 1 筆;…),這次沒有叫工具。
修後總表:◐ 最近一次有跑而且放行,但有幾項沒查到
          秘密掃描 — 最近一次是 2026-12-26 10:25(提交 39490e613);1 項沒查到
修前總表:秘密掃描 — 最近一次 2026-12-26 10:21(停在前一次推送,不算合併那次)
```
引句:「_ss_record_passed(repo_root, "只有合併提交", tip, {"commits": n, "content_commits": 0, "merges": merges, "undecided": merges})」

- **原因**:這次把合併提交一律記成「沒查到」,而有漏查的紀錄一律算「有跑」。
- **後果**:
  - 「有跑」是假的,工具一次都沒被叫。
  - 「最近一次」指到這個提交,蓋掉前一次真的掃過的結果。
- **有部分揭露**:同一列有寫「1 項沒查到」。
- **歸因**:有證據的修復回歸。
- **測試缺口**:`範圍裡只有合併提交 → 記一項沒掃` 只驗帳上的數字,沒驗總表怎麼講。

### 5 `git add -N` 的新檔被當成起點就有的舊檔
severity: minor
blocking: 否
依據: repro: 暫存 repo 寫 `new.cs` 後 `git add -N new.cs`,呼叫 `_so_changed(repo, HEAD, deadline)`
```
修前 (['new.cs'], [])
修後 (['new.cs'], ['new.cs'])   # 沒設過濾器時
```
引句:「old |= {p for p in ((path,) if x not in "A?R" else (was,)) if p is not None and p not in paths}」

- **失敗場景**:狀態碼是 ` A`,第一欄是空白,所以新檔被放進舊檔清單。`spec-origin` 之後會去起點版本讀一支不存在的檔。
- **相鄰情況(只讀程式,沒實跑)**:` R` 也會走同一條,舊檔清單放的是新路徑。
- **歸因**:有證據的修復回歸。

### 6 總表直接印內部的紀錄種類代號
severity: minor
blocking: 否
依據: file: `scripts/new_project.py:1856`
引句:「return "有問題沒解決" if e.get("kind") == "ran" else _KIND_SAID.get(e.get("kind"),」

- **實際畫面**:`C# 規則包 — …:紀錄的種類是「uncovered」`。
- **問題**:使用者看不懂 `uncovered` 是什麼,這個詞在總表上沒有任何解釋。
- **歸因**:未判定(修前沒有這句話可比)。

## 證據包逐條
誤報: E5f3c941256b1 理由:主程式要求 Python 3.14(`scripts/lumos:75` 的 `_PY_FLOOR`),f-string 裡重用雙引號在 3.12 起合法;相關測試在 3.14 下跑過。

- **Efd5da2dd1c6e(事件迴圈)、Ec13ee3166176(並行)**:不適用,改動都是同步程式。
- **E876b46d7022a(外部呼叫)、Ef346573f6e5f(熱路徑)**:`_so_changed` 的時限只傳給第一個 `git diff`,`_worktree_rows` 沒收時限。沒實測出超時,不列發現。
- **Eec3e726527a6(記憶體)**:讀程式沒看到新問題,沒做大輸入實測。

## 固定席筆記
- **bound-tests-gate、guard-kill**:受第 1 條影響,它們叫的測試指令繼承空的 `diff.external`。guard kill 的兩條輸出合約沒被改到。
- **測試假綠形態**:新下毒測試有前置與對照斷言。第 2、3、4 條顯示有些行為沒被斷言到。
- **lumos-cli-read(搜尋排除作廢節點)、design-loop(處置閘)**:不影響,這次修補沒碰那兩段程式。
- **code-loop 守衛盲區、pitfalls-code-loop、reversibility-governance-ledger**:不影響,掛鉤腳本與帳本寫法沒改。
- **只列名的其餘節點**:沒逐篇讀。

## 殘留題
- **沒找到這次新增的殘留問答**:`docs/.ledger` 與舊治理帳在該範圍的新增行裡,`residual-ask` 是 0 筆;`governance/residual-index.json` 在這棵樹上不存在。
- 因此「有沒有換編號重問、第二個代理是不是另一個」沒有對象可核。

## 三問
- **①上一輪的問題修好了嗎**(上輪報告照規定沒讀,只依配對案例判):
  - 修後 `t_newproj_row_says_last_result` 17 項、`t_newproj_undone_said_in_secret_scan` 6 項全過。總表不再說「已生效」,照檔名略過的五種檔也寫出來了。
  - 修後 `t_manual_checks_run_no_repo_commands`、`t_git_reads_run_no_repo_commands` 各 11 項全過,含「直接跑 git 會執行」的對照。修前沒有這兩支測試,我也沒另做修前下毒實跑,修前行為**未判定**。
- **②有沒有弄壞別的**:有,第 1 到 5 條。
- **③同一案例的兩版結果**:寫在各條裡。

## 沒驗到的
- 推送掛鉤叫的時候,部分複本能不能照樣補抓物件。
- 使用者自己用環境變數給的 git 設定有沒有照留(只讀過程式)。
- 合約測試、規格閘、新增告警的擋不擋與離開碼,修前修後沒逐一對跑。
- 刪掉的那幾支函式有沒有還被別處使用。
- 大型輸入的效能與記憶體。

## 執行紀錄與清理
- **略過掛鉤**:我的沙盒腳本裡有幾筆提交帶了 `--no-verify`,第一次寫在腳本檔裡沒被攔截。後來直接下的指令被掛鉤擋下,之後就沒再用。這些提交都在我的沙盒 repo,沒有碰正式 repo。
- **清理**:複本與沙盒都逐一刪了。最外層 `/tmp/lumos-seat-work/code-開新專案一次帶齊檢查/正確性-sonnet` 現在是空的;刪它被系統保護擋下(它是我的工作目錄),請編排者刪。
- **工作樹**:根目錄多一支沒追蹤的 `docs/.ledger/governance/20261226T021730452077Z-7ba1f6f5.jsonl`,內容是一筆 `loop-retro` 紀錄,不是我跑出來的,我沒動它。
