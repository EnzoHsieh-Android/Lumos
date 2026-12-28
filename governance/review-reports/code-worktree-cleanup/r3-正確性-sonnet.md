severity: major

### F1 守衛收窄後,透過包裝函式下的 `gc --prune=…`(f 字串或加號串)抓不到了
severity: major
blocking: 是
引句:「    sure = named or i > start or then == "*" or then.startswith("-") or (words[i] == "maintenance" and then in ("run", "start"))」
依據: repro: 用 `_wtc_scan_py` 分別掃修後與修前(4db82cdad)的測試檔
```
_testmap_git(root, ["gc", f"--prune={when}"])      修後 []   修前 [(1, 'git gc')]
_testmap_git(root, ["gc", "--prune=" + when])      修後 []   修前 [(1, 'git gc')]
_testmap_git(root, ["gc", "-q" if q else "--auto"]) 修後 []
_testmap_git(root, ["gc", flag])                   修後 []   修前 [(1, 'git gc')]
_testmap_git(root, ["maintenance", "register"])    修後 []   修前 [(1, 'git maintenance')]
_testmap_git(root, ["maintenance", task])          修後 []   修前 [(1, 'git maintenance')]
```
- 位置是 `scripts/lumos_tests/test_worktree_cleanup.py:549`。
- 清單交給包一層的函式時,整串沒有 `git`,而且 `i == start`。
- 下一個參數不是字串常數時,`then` 變成 `""`,於是放行。
- `--prune=<時間>` 正是清工作樹登記最直接的寫法,用 f 字串帶時間很自然。
- `_WTC_TEXT` 也救不回來,因為清單裡沒有 `git` 字樣。

歸因:有證據的修補回歸。

### F2 沒有考題守著「沒看到 git 時的 remove、move」,拿掉照綠
severity: major
blocking: 是
引句:「_WTC_BAD = {"prune", "remove", "move"}      # 整串裡沒看到 git 時只認這幾個:普通清單也會有 worktree 這個字」
依據: repro: 在複本把該行改成 `_WTC_BAD = {"prune"}`,再跑兩支守衛測試
```
t_wtclean_guard_cases          7 passed, 0 failed
t_wtclean_guard_repo_is_clean  2 passed, 0 failed
```
- 這樣改壞之後,`_testmap_git(root, ["worktree", "remove", "--force", p])` 和 `[git, "-C", r, "worktree", "remove", p]` 會整個放行。
- 現行程式抓得到這兩種,我實跑確認過。
- `red` 裡的「列出來逐筆移除」整串帶 `git`,走不到這個分支。
- 這個分支是本次修補新增的,考題是它唯一的驗證。

歸因:有證據的修補回歸(新增的分支沒有考題)。

### F3 舊 git 那一題沒有前置斷言證明真的走進退路
severity: minor
blocking: 否
引句:「    _wtc_old_git(shim, "locked")」
依據: repro: 讓假 git 的 `case` 永遠不命中,再拿掉退路裡 unlock 的 `unset=unset`
```
t_wtclean_sweep_asks_the_right_repo   10 passed, 0 failed
```
- 位置是 `test_worktree_cleanup.py:431`。`_wtc_old_git` 回傳的呼叫紀錄檔沒被拿來斷言。
- 假 git 靠 `$3 $4` 比對子指令。以後收尾的呼叫在 `-C` 後面多帶一個全域選項(例如 `quote=True`),假 git 就會直接放行。這一題會照綠,退路失去守衛。
- 現在這一版有走進退路,見下方(甲)。
- 固定席「測試假綠形態」的合約要求配前置斷言,建議斷言紀錄裡出現 `worktree unlock`。

歸因:有證據的修補回歸(新考題缺前置斷言)。

### F4 shell 執行檔放變數仍有漏掉的寫法
severity: minor
blocking: 否
引句:「_WTC_TEXT_RM = _wtc_re.compile(r"(?:\bgit\b|\$\{?(?:\w*_)?(?:git|GIT))[^\n]*\bworktree\s+(?:remove|move)\b")」
依據: repro: `_wtc_scan_text(<字串>)`
```
'"${GIT:-git}" -C "$r" gc'    []
'${GIT:-git} gc --auto'       []
'"${git[@]}" gc'              []
'& $Git -C $r gc'             []
'"$GitExe" maintenance run'   []
```
- `${GIT:-git}` 是很常見的 shell 寫法。
- 後兩種是 PowerShell 的大小寫寫法,而守衛有掃 `.ps1`。
- 這幾種修前也抓不到。我在 `scripts`、`slim`、安裝腳本裡沒搜到現有用例。

歸因:有證據的原有漏查。

### F5 放寬後的 shell 樣式把 `$GITHUB_…` 當成 git
severity: minor
blocking: 否
引句:「_WTC_TEXT = _wtc_re.compile(r"""\bworktree\s+prune\b|(?:\bgit|\$\{?(?:\w*_)?(?:git|GIT)\w*\}?"?)」
依據: repro: `_wtc_scan_text('echo "$GITHUB_REPOSITORY" gc')`
```
修後 [(1, '$GITHUB_REPOSITORY" gc')]    修前 []
```
流程檔裡 `$GITHUB_*` 很常見。後面剛好接 `gc` 或 `maintenance` 這個字時,推送會被誤擋。現在整個 repo 掃過是綠的。

歸因:有證據的修補回歸。

### F6 一般清單仍有被當指令的,筆記的說法比實際寬
severity: minor
blocking: 否
引句:「- **會不會誤擋**:句子裡看不到 git 時,只有 prune 這類有破壞力的字接在 worktree 後面才算,一般的字串清單不算。」
依據: repro: `_wtc_scan_py(<字串>)`
```
'KINDS = ("gc",)'                        [(1, 'git gc')]
'K = ("maintenance",)'                   [(1, 'git maintenance')]
'P = (name, "gc")'                       [(1, 'git gc')]
'if x in (None, "maintenance"):\n pass'  [(1, 'git maintenance')]
'L=[k, "gc", 1]'                         [(1, 'git gc')]
```
筆記那句只講對了 `worktree` 那一半。`gc`、`maintenance` 的一般清單仍會紅,修前也一樣會紅。

歸因:有證據的原有漏查。

## 逐題

**(甲)修好了。** 拿掉退路裡任一個關鍵呼叫的 `unset` 都會紅:
```
拿掉 unlock 的 unset:     8 passed, 2 failed
拿掉第二次 remove 的 unset:9 passed, 1 failed
原版:                     10 passed, 0 failed
```
- 拿掉第一次 remove 的 `unset` 仍是 10 passed。這時退路會接手,收得掉,行為相同,不算洞。
- 另用真的 git 2.17.1 帶 `GIT_DIR` 跑清殘骸:原版結果 `tree False regs []`;拿掉 unlock 的 `unset` 後剩 `['wt1','wt']`;拿掉第二次 remove 的 `unset` 後剩 `['wt']`。
- 剩下的缺口只有 F3 的前置斷言。

**(乙)按「寫成已知限制」處置,筆記已寫。** 產品程式沒改。筆記說「現在的版本自己寫理由,不受影響」,這句依賴程式註解「2.33 起才翻譯」。我沒有查 git 原始碼核對,這一點未判定。

**(丙)舉的三個例子修好了。** `("maintenance", "feature")`、`["worktree", "path"]`、`d.pop("gc")` 都在 `green` 考題裡,`t_wtclean_guard_cases` 7 passed。殘留的誤擋見 F6。收窄帶來的新漏見 F1、F2。被排除的方法名裡,我在 `scripts` 裡沒看到會拿來包 git `gc` 或清理指令的同名函式。`scripts/lumos` 裡的 `def add(*lock)` 只包 `worktree add`。

**(丁)舉的例子修好了。** `'"$GIT" -C "$r" gc'` 修後抓到,修前是 `[]`。其他變數寫法見 F4,新的誤擋見 F5。

## 固定席筆記
- guard-kill(rc 優先序、`--json` 純度)、lumos-cli-read(search 預設排除)、lumos-cli-lifecycle(re-inject 保留)、bound-tests-gate、design-loop:本次修補只動一支測試檔和一篇筆記,不會破壞。
- 測試假綠形態:合約要求還原翻紅的測試配前置斷言,舊 git 那一題沒做到,見 F3。
- 測試執行器、pitfalls-code-loop,以及其餘只列名的節點:沒看到會受影響。
- 證據 Ef699fedc6d8b(讀鎖的併發提示)指的是產品程式,與這次修補無關。

我自己的臨時目錄已刪除,沒有改動原 repo。
