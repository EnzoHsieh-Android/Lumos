severity: major

凍結材料讀完了。下面 5 條發現裡，4 條在守衛與測試（major），1 條是小的行為退步（minor）。收樹本體（只解除自己那一筆）我沒找到會誤刪使用者登記的輸入。

### F1 原文守衛抓不到 TS/JS 的陣列式 git 呼叫，`mods/` 裡加整批清理照綠
severity: major
blocking: 是
引句:「_WTC_TEXT = _wtc_re.compile(r"\bworktree\s+prune\b|\bgit\s+(?:-[cC]\s+\S+\s+)*(?:gc|maintenance)\b")」
依據: repro: 在複本的 `mods/claude/lumos-ledger/hooks/register.ts` 末尾加 `export const tidy = (io: any, cwd: string) => io.run(['git', 'worktree', 'prune'], cwd)`，再跑 `python3.14 scripts/test_lumos.py -k t_wtclean_guard_repo_is_clean`（同一次也加了 F2、F3 的三處）
```
 M get.sh
 M install.sh
 M mods/claude/lumos-ledger/hooks/register.ts
 M scripts/hooks/pre-push
  ✓ ★前置★ 掃到主程式、獨立腳本、掛鉤、流程檔
  ✓ 沒有任何一處對使用者的專案下整批清理(要收自己的樹走 _isolated_worktree,見 [[Systems/暫存工作樹收尾]])
2 passed, 0 failed
```
- `.ts`、`.js`、`.mjs` 只用「`worktree` 空白 `prune`」的正則掃。
- 這個 repo 的 mods 跑 git 正是陣列寫法，例如同一支檔的 `io.run(['git', 'rev-parse', …], cwd)`。照現有寫法新增一個清理，守衛看不到。
- 單獨餵掃描函式，`execFileSync('git', ['worktree', 'prune'])` 與 `spawnSync('git',['-C',r,'worktree','remove','--force',p])` 都回 `[]`。
- 筆記〈看不出來的〉只寫了變數與拼字串，沒寫這一種。

### F2 根目錄的 `install.sh`、`get.sh` 不在掃描範圍
severity: major
blocking: 是
引句:「for d in ("scripts", "governance", "mods", ".github"):」
依據: repro: 在複本的 `get.sh`、`install.sh` 末尾各加 `git -C "$PWD" worktree prune`，跑 `python3.14 scripts/test_lumos.py -k t_wtclean_guard_repo_is_clean`
```
  ✓ 沒有任何一處對使用者的專案下整批清理(…)
2 passed, 0 failed
```
- `_wtc_files` 只走四個資料夾，再加 `skills/**.md`。
- 使用者實際執行的安裝腳本在根目錄，一支都沒掃。根目錄的 `get.ps1` 也沒掃，而且 `.ps1` 不在副檔名清單裡。
- 筆記寫「掃產品程式、掛鉤、shell、流程檔、技能檔」，跟實際範圍不符。

### F3 shell、掛鉤、流程檔裡的 `git worktree remove` 完全不擋
severity: major
blocking: 是
引句:「def _wtc_scan_text(src, rule=_WTC_TEXT, comments=True):」
依據: repro: 在複本的 `scripts/hooks/pre-push` 末尾加 `git -C "$PWD" worktree remove --force "$1"`，跑 `python3.14 scripts/test_lumos.py -k t_wtclean_guard_repo_is_clean`
```
  ✓ 沒有任何一處對使用者的專案下整批清理(…)
2 passed, 0 failed
```
- 文字檔的預設規則只有 `_WTC_TEXT`（prune、gc、maintenance）。`_WTC_TEXT_RM` 只用在 Python 字串上。
- 所以在掛鉤裡列出工作區再逐筆移除，照樣綠。同一種寫法在 Python 考題裡是「該紅」（「列出來逐筆移除」）。
- 筆記寫「移除要在放行清單的函式裡」，shell 沒有執行這一條。
- shell 用反斜線換行拆開的 `worktree \` 加 `prune`，同樣回 `[]`。

### F4 清殘骸認 `initializing` 鎖的那個分支沒有任何測試
severity: major
blocking: 是
引句:「if lock is not None and lock != "initializing" and not lock.startswith(_ISOLATED_WT_OWNER + " "):」
依據: repro: 在複本把 `lock != "initializing" and ` 刪掉，跑 `python3.14 scripts/test_lumos.py -k t_wtclean_killed_leftovers_collected`
```
     4.8s  t_wtclean_killed_leftovers_collected  (餘裕 37x)
22 passed, 0 failed
```
- 刪掉之後，舊 git 或改版前的 lumos 在建樹途中被強殺留下的資料夾（鎖是 `initializing`），清殘骸會永遠跳過。
- 全測試目錄裡寫 `initializing` 鎖的只有 `scripts/lumos_tests/test_120_cs_gate.py:1674`。它走的是建樹被打斷後的 `_isolated_worktree_drop`，不經過清殘骸。
- 我只實跑了上面這一支。其他呼叫 `_isolated_worktree_sweep` 的測試，是讀原文確認都沒造出這種鎖。

### F5 git 的 `initializing` 有翻譯，中文語系下改版前的半成品殘骸變成永遠不刪
severity: minor
blocking: 否
引句:「兩種不動:有保留標記的(_ISOLATED_WT_KEEP_MARK,keep=True 時寫的,例:guard kill --keep-worktree)、鎖的理由不是 lumos 也不是 git 建樹中的」
依據: repro: 暫存區造兩個超過一天的 `lumos-kill-*/wt`，分別用 `git worktree lock --reason initializing` 與 `--reason 初始化中` 上鎖，再呼叫 `_isolated_worktree_sweep`
```
'initializing' 已收 | 登記: 0
'初始化中' 資料夾還在 | 登記: 1
```
- git 2.33 起寫的是 `_("initializing")`（查過 v2.33.0、v2.54.0 的 `builtin/worktree.c`）。v2.54.0 的 `zh_TW.po` 譯成「正在初始化」，`zh_CN.po` 譯成「初始化」。2.32 以前不翻譯。
- 觸發條件：改版前的 lumos（不帶 `--reason`）用有翻譯的 git 2.33 以上建樹，取檔中途被強殺。
- 改版前：`remove --force` 失敗，但資料夾照樣刪掉。改版後：直接 `continue`，資料夾永遠留在暫存區。
- ⚠ 我是手動寫鎖理由模擬的。本機的 Apple git 沒實跑出翻譯後的鎖。

### 其他查過、沒發現問題的
- **救援步驟**：`reference.md` 新增的那套（借登記、蓋 `.git`、`repair`、`reset`）我在自建專案走過一遍。`repair` 印一行 `gitdir incorrect` 後修好，工作區認得回來，已加入的檔變成未追蹤，跟文件寫的一致。
- **`safe.bareRepository=explicit`**：`git -C <repo>/.git worktree list` 仍可用。
- **證據 `Ecf8ba2b6cebf`**：
  - 誤報: Ecf8ba2b6cebf 理由: 該處的「鎖」是 `git worktree lock` 的登記標記，不是程式內共享狀態的併發保護。

### 固定席筆記
| 節點 | 這次會不會破壞 |
|---|---|
| guard-kill：rc 優先序、`--json` stdout 恰一行 | 不會。新增的 git 呼叫都有接走輸出，判定與 rc 路徑沒動。 |
| lumos-cli-lifecycle：re-inject 保留 sentinel 外內容 | 不會，沒碰。 |
| bound-tests-gate：固定席合約測試真跑 | 不會。它只經由清殘骸用到這次的改動，判定邏輯沒動。 |
| lumos-cli-read：search 排除 superseded | 不會，沒碰。 |
| 測試假綠形態：還原翻紅要配前置斷言 | 新測試有 `★前置★`。缺口是 F1–F4。 |
| 其餘 `★RISK★` 節點與只列名的節點 | 這次改動沒動到它們描述的行為。 |

實驗目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/正確性-sonnet` 已刪。審查的 repo 沒改動。

最高等級：major。
