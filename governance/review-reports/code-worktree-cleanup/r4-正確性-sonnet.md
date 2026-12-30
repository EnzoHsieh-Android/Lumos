severity: major

以下指令共用這段載入前置,只讀 repo,不寫任何檔。指令裡寫 `$L` 的地方就是它:

```
L='import re,ast;s=open("/Users/enzo/orca/workspaces/lumos-toolchain/safe-worktree-cleanup/scripts/lumos_tests/test_worktree_cleanup.py",encoding="utf-8").read();n={"_wtc_re":re,"_wtc_ast":ast};exec(s[s.index("_WTC_OK = "):s.index("def _wtc_files()")],n);T=n["_wtc_scan_text"];P=n["_wtc_scan_py"]'
```

### F1 修補新增的三處守衛行為沒有考題,改壞後照綠
severity: major
blocking: 是
引句:「if not mark or _wtc_re.search(r"(?i)(?<![a-z])git(?![a-z])", code[:mark.start()]):」
依據: repro: 在 2263a969 的複本逐項改壞,各跑 `python3.14 scripts/test_lumos.py -k t_wtclean_guard_cases` 與 `-k t_wtclean_guard_repo_is_clean`
```
base cases          rc0  7 passed, 0 failed
no_ignorecase cases rc0  7 passed / repo 2 passed   (拿掉 (?i))
binop_X cases       rc0  7 passed / repo 2 passed   (BinOp 的 "$X" 改回 "X")
no_exe cases        rc0  7 passed / repo 2 passed   (拿掉 (?:\.exe)?)
icase mutated:   '"$GIT" -C r gc # wtclean-ok: abcdef'      -> []
binop mutated:   'os.system(exe + " -C " + r + " gc")'      -> []
```
- **拿掉 `(?i)`**:shell 最常見的 `"$GIT" … gc` 寫了放行理由就過。考題裡「真的是 git 還寫了放行」只用小寫的 `_lens_git`。
- **BinOp 的 `$X` 改回 `X`**:執行檔放變數、用加號串字的整批清理整個漏掉。「加號串字」那題本身寫了字面 `git`,守不到這條。
- **`git.exe`**:新增的樣式沒有任何一題用到。
- 目前程式行為是對的,缺的是考題。
- 另外,JS 放行名單裡的 `list`、`lock`、`unlock` 拿掉只留 `add`,兩題同樣全綠(這項只會造成誤擋)。

歸因:有證據的修補回歸

### F2 「看得到 git 的行不准放行」認不出 GitExe、gitBin、gitExe 這類名字
severity: minor
blocking: 否
引句:「拿掉在那一行尾端寫明「不是 git 指令」加理由的;那一行(說明之前)看得到 git 這個字的不准這樣放行。」
依據: repro: `python3.14 -c "$L;print(T('& \$GitExe maintenance run # wtclean-ok: abcdef\n'),T('\"\$gitBin\" gc # wtclean-ok: abcdef\n'),P('run([gitExe, \"gc\"])  # wtclean-ok: abcdef'))"`
```
[] [] []
```
- `(?i)` 讓 `[a-z]` 也吃大寫,`git` 後面緊接 `E`、`B` 就不算看得到 git。
- `$GitExe` 正是上一輪(丁)點名的寫法。偵測抓得到,但加一句理由就放行了。`git_exe` 則照擋。
- 要有人刻意寫放行理由才會發生。

歸因:有證據的修補回歸

### F3 多行寫法只看起始那一行,真的 git 在下一行時照樣放行
severity: minor
blocking: 否
引句:「code, mark = lines[ln - 1], _WTC_WHY.search(lines[ln - 1])」
依據: repro: `python3.14 -c "$L;print(P('subprocess.run([  # wtclean-ok: abcdef\n    \"git\", \"-C\", r, \"gc\"])\n'),P('SH = \"\"\"# wtclean-ok: abcdef\ngit -C x gc\n\"\"\"\n'))"`
```
[] []
```
- 清單和三引號字串回報的行號是開頭那一行。「看得到 git」也只檢查那一行,後面行的 `git` 看不到。
- 反過來,shell 的反斜線接續行回報第一行,而那一行尾端不能寫註解。把理由寫在第二行不認:`x="$a" \` 換行 `gc  # wtclean-ok: abcdef` 仍回 `[(1, '$a" gc')]`。

歸因:有證據的修補回歸

### F4 放寬後的樣式是平方時間,現有的一支壓縮 JS 從 0.11 秒變 7.4 秒
severity: minor
blocking: 否
引句:「_WTC_TEXT_RM = _wtc_re.compile(r"(?:\bgit\b|\$)[^\n]*\bworktree\s+(?:remove|move)\b")」
依據: repro: 新舊兩版守衛各跑 `_wtc_scan_text`(`js=True` 或 shell),用 `time.process_time` 計時
```
scripts/vendor/3d-force-graph.min.js (1,313,893 字,1222 個 $):新 7.39s / 舊 0.11s
合成 JS(每行一個 `${v}`) 87KB 1.47s、175KB 5.9s、357KB 23.82s(舊版皆 ≤0.03s)
shell 單行 80KB:一串 "$a" 5.69s、一串 ${  5.56s(舊版 0.01s)
```
- JS 那條路把換行換掉,整個檔變成一行。每個 `$` 都掃到檔尾再回溯。
- shell 的長行,`\$\{[^}\n]*\}` 與 `\$[^\n]*` 同樣是平方。
- 目前 `t_wtclean_guard_repo_is_clean` 約 20–28 秒,上限 180 秒,還沒超時。

歸因:有證據的修補回歸

### F5 任意變數現在跨行、跨整檔配對,誤擋到無關的行
severity: minor
blocking: 否
引句:「_WTC_VAR = r"""\$(?:\w+|\{[^}\n]*\}|\([^)\n]*\))"?"""      # shell 的變數或代換」
依據: repro: `python3.14 -c "$L;print(T('echo \"\$name\"\nmaintenance:\n'),T('cd \"\$dir\"\ngc -l\n'),T('const u = \`\${a}\`;\nfoo();\nlog(\'see worktree remove docs\')\n',js=True))"`
```
舊版(c0ff3002): [] [] []
新版: [(1, '$name" maintenance')] [(1, '$dir" gc')] [(1, '$ a ; foo ; log see worktree remove')]
```
- `\s+` 會吃換行。上一行結尾的任何變數,加下一行開頭的 `gc`,就配成一條。
- JS 只要前面有一個 `$`,後面任何地方出現 `worktree remove` 就紅,回報的行號是 `$` 那行。在上面那支 1.3MB 的檔尾端加一句訊息,回報 `(2, 長度 1256916 的字串)`。舊版回報第 8 行、19 字。
- 這不在「刻意看到字就擋」的範圍:被回報的那一行沒有那些字。

歸因:有證據的修補回歸

### F6 原文含垂直定位字元時行號超界,守衛直接丟例外
severity: minor
blocking: 否
引句:「return _wtc_unexcused(sorted(set(bad)), whole)」
依據: repro: `python3.14 -c "$L;T('\v\v\ngit gc\n')"`
```
IndexError: list index out of range
```
- 行號把 `\n` 和 `\v` 都算進去,`_wtc_unexcused` 只用 `\n` 切行。原檔本來就有的 `\x0b` 會讓行號變大。
- 輕則拿到別行的理由,重則超界。
- 目前 repo 沒有這種檔,CRLF 與接續行實測行號正確。

歸因:有證據的修補回歸

### F7 驗證筆記的檔數少一支
severity: minor
blocking: 否
引句:「掃 537 個檔(產品 Python 113、shell 與流程檔等 157、說明檔 87、測試 180)」
依據: repro: 在 2263a969 的複本呼叫 `_wtc_files()`,印四類長度與總和
```
113 157 87 181 538
```
- 考題數 36、11、5 對得上。「一處都不用寫」也對得上:掃到的檔裡,考題檔以外沒有 `wtclean-ok`。

歸因:未判定

## 上一輪五題
- **(甲)修好了。** `gc` 帶 f 字串值、`gc` 帶變數、`maintenance register` 三題都在 red 清單,`t_wtclean_guard_cases` 7 passed。`_wtc_judge` 現在只要第一個非選項字是 `gc` 或 `maintenance` 就回報。
- **(乙)修好了。** 我把「沒看到 git 時放過 remove 和 move」改回去,`t_wtclean_guard_cases` 變成 6 passed、1 failed。
- **(丙)修好了。** 把那一題的 `old=True` 改成 `old=False`,`t_wtclean_sweep_asks_the_right_repo` 變成 5 passed、1 failed。
- **(丁)點名的四種寫法偵測修好了。** shell 那題 11 個行號全中。放行檢查對 `$GitExe` 有洞(F2)。`$env:GitExe`、`$script:GitExe`、`%GIT%` 仍抓不到,不在上一輪點名的範圍。
- **(戊)修好了。** 有了 `# wtclean-ok:` 出路,筆記改成「會,而且是故意的」。限制見 F3。

## 固定席與證據
- **固定席節點(全部一組):不會破壞。** 修補只動一支測試檔和兩篇筆記,`scripts/lumos` 沒改,guard kill、search、re-inject、bound-tests、處置閘的合約都沒被碰到。
- **測試假綠形態的前置斷言合約:** (丙)新增的前置斷言符合。
- **Ef699fedc6d8b:** 指向 `scripts/lumos`,與這次修補無關,屬併發類,照共用規則判範圍外。

## 殘留
- 我的實驗目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/正確性-sonnet` 已刪。
- 兩次故意改紅的測試留下了現場,在我的目錄之外,依派工限制沒有刪,請編排者處理:
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-yrigo5se`
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-dfydvwxi`
