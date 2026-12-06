severity: minor

## 發現

### F1 修補把守衛的來源判定收窄,旗標只要不是直接放在參數清單字面裡就漏掉
severity: minor
blocking: 否
引句:「if isinstance(a, (_ast.List, _ast.Tuple, _ast.Starred)):」
file: `scripts/test_lumos.py`(新增的 `_gp_flag_call`,在 diff 的 `t_git_path_strip_guard_cases` 之前)
- **失敗場景:** 輸入是 `run(['git','rev-parse']+['--show-toplevel']).stdout.strip()`。`_gp_flag_call` 只往 List、Tuple、Starred 裡追旗標,碰到 BinOp(清單相加)就停。這個寫法在修前會被點到,修後不再被點到,守衛照綠。
- **證據:** 我把修前與修後兩版的 `_git_path_strip_sites` 抽出來,對同一批探針跑。
  - 修前版(2bcc74d84)是 HIT,修後版(a3e23eb12)是 miss。
  - 同批裡「`_git_line(run([…flag]).stdout)` 之後讀檔再 `.strip()`」也是修前 HIT、修後 miss。這個是 G2 要修的正確放行。
  - 探針一共 15 條,修前修後只差這 3 條。
- **repo 影響:** repo 真檔裡沒有這種寫法。對 scripts/lumos 加 `scripts/hooks/claude/*.py` 實跑,修前修後守衛都是 0 筆,所以只是假想漏網,判 minor。
- **歸因:** 有證據的修復回歸。
- **同批探針兩版都漏的寫法(原有、非回歸):** `str.strip(r.stdout)`、`re.sub`、`partition`、`[:-1]` 不判斷就切。另外還有:
  - 旗標放在 `args=` 關鍵字、變數或常數清單裡。
  - `try: r=run(flag)` 後在 `except` 把 `r` 綁成 `None`,再 `r.stdout.strip()`。
  - 巢狀函式或模組層的污染。
  - 這些都在 docstring 的「不認」範圍,或是「最近一次綁定」規則的副作用。

### F2 外掛的 Python 端形狀守衛,擋不住換個寫法的去尾
severity: minor
blocking: 否
引句:「trims = _re.findall(r"\.stdout\s*\.\s*(?:trim|trimEnd|trimStart|split)\s*\(", src)」
file: `scripts/test_lumos.py`(新增的 `t_ledger_mod_git_paths_one_newline`)
- **失敗場景:** 我在自己的 clone 裡改壞 `register.ts`,跑 `-k ledger_mod_git_paths`,結果如下:

| 改壞方式 | 結果 |
|---|---|
| 改回一次問兩個旗標 | 紅 |
| `top = r.stdout.trim()` | 紅 |
| `gitLine` 改成 `s.trimEnd()` | 紅 |
| `top = r.stdout.replace(/\s+$/, '')` | 4 passed, 0 failed(照綠) |
| `common = c.stdout.slice(0, -1)` | 4 passed, 0 failed(照綠) |

- **為何要緊:** 後兩種改壞會重新做出「吃掉目錄名結尾換行與空白」的錯,這正是修補要擋的錯。CI 沒有任何地方跑外掛測試。`git grep "plugin test"` 在 .github、scripts/hooks、scripts/lumos 都是 0 筆。所以 CI 上唯一的驗證就是這個形狀測試。
- **為何不判 major:** 筆記已寫明這是 CI 跑不了外掛測試的替代,行為由 `ledger.test.ts` 守,而且前三種常見改壞都擋得住。
- **歸因:** 未判定(測試是本輪新增)。

### F3 筆記自己前後矛盾:說全 repo 只剩外掛這處,下一句又列出其他處
severity: minor
blocking: 否
引句:「全 repo 各語言(git grep 旗標字面,不限副檔名)只剩這處、已改」
file: `docs/lumos-toolchain-knowledge/Issues/取git路徑去尾寫法剩餘不一致.md`(〈進度〉r4 補那條與其後一條)
- **失敗場景:** 照這句字面跑 `git grep` 旗標字面,實際還有三批沒改。
  - `scripts/hooks/pre-push`、`pre-commit`、`post-commit`,以及 `slim/hooks/` 兩支、`scripts/fetch-notesmd.sh`、`scripts/graph-rename.sh`。
  - `scripts/scenario_probe.py:708` 與 `:741`。
  - `scripts/hooks/claude/bypass-ask-hook.py:662`。
- **文內矛盾:** 下一條 bullet 自己就承認了這三批,而且各自說明為什麼不改、另開了 Issue。
- **影響:** 這是措辭精度問題,讀的人照做不會做錯操作。status 寫 resolved,但這句會讓下一個 session 誤以為已掃乾淨。
- **歸因:** 有證據的修復造成(文字是這輪補的)。

## 第 4 點逐題答

### a. 四支掛鉤取根與 impact 的 `_common`
我真造了目錄,在子目錄用 `python3.14 -c` 載入每支掛鉤檔,呼叫取根函式。修前版取自 2263c81cf,修後版取自 a3e23eb12。

結果表(每格依序是 lumos-entry、ci-status、_hookevent、check-graph-sync;OK 代表拿到的根正確):

| 目錄名 | 修前版 | 修後版 |
|---|---|---|
| `h` 加一個換行 | 四支全壞(得到 `…/h`) | 四支 OK |
| `h` 加兩個換行 | 四支全壞 | 四支 OK |
| `h` 加空白 | 前三支壞,check-graph-sync 的 `rstrip("\n")` 恰好 OK | 四支 OK |
| `h` 加空白再換行 | 四支全壞 | 四支 OK |
| 一般目錄 | OK | OK |
| 目錄名中間有換行 | OK | OK |
| 不在 git repo | 前三支回 None | 前三支回 None |

- **不在 git repo 的補充:** check-graph-sync 的 `_repo_top` 照設計退回 `project_root`,修前修後行為相同。
- **git 失敗:** 設 `GIT_DIR=/nonexistent/zz`,修後版前三支回 None,`_repo_top` 退回 `project_root`。
- **macOS 捷徑:** 預期值用 `os.path.realpath`,已處理 /tmp 到 /private/tmp。
- **impact-hook `_common`:** 用 `-k sibling_worktree_common_dir` 實跑,4 passed。
  - 我把 impact-hook 那行改回 `strip()` 後,該測試變成 3 passed, 1 failed。
  - 所以兩個名字只差結尾換行的裸庫,不會被當成同一個 repo。
- **改壞驗證:** 六處逐一改回 strip 或 rstrip,各跑 `hooks_git_root`、`sibling_worktree_common_dir`、`git_toplevel_keeps`、`nofilter_verbatim` 四組:

| 改壞處 | 紅掉的測試 |
|---|---|
| lumos-entry、ci-status、_hookevent、check-graph-sync 的 `_repo_top` | `hooks_git_root` 紅 1,`git_toplevel_keeps` 的結構守衛也紅 1 |
| impact-hook | `sibling_worktree_common_dir` 紅 1,結構守衛紅 1 |
| 只改 check-graph-sync 的 `gp.rstrip` | `nofilter_verbatim` 紅 1,結構守衛紅 1 |

- **`--git-path index` 的限制:** 只改 check-graph-sync 那一份時,行為測試不紅,只有逐字守衛和結構守衛紅。因為 index 路徑結尾固定是 `index`,去尾寫法不影響結果。這不是缺口。

### b. `_wt_changed_nofilter` 兩份
- 我用 ast 取出兩份函式原文,逐字比對:True,長度都是 6536。
- `t_lwt_r3_nofilter_verbatim` 比的是兩個檔各自的 `_wt_changed_nofilter` 的 `ast.get_source_segment`,要求整段(含說明)一字不差、每檔恰好一個定義。它也檢查鉤子沒有 `_git(…, "status"…)` 呼叫。
- `-k nofilter_verbatim` 修後 7 passed。
- 只改一份會讓它紅(6 passed, 1 failed)。

### c. 新守衛的召回與誤報
- **對修前的真實取用點(召回):** 對 2263c81cf 的 scripts/lumos 與五支掛鉤,守衛點到 14 筆:
  - scripts/lumos:`_events_root`、`--git-path index`、`_lint_wt_unready`、`--absolute-git-dir`、`--show-prefix` 共 5 筆。
  - 五支掛鉤共 9 筆。
  - 這些就是本案修掉的全部取用點,召回完整。
- **對修後真檔(誤報):** `scripts/lumos` 加 `scripts/hooks/claude/` 全部 10 支 `.py`,0 筆。
- **真的在 repo 裡漏掉的取用點:**
  - `git grep` 旗標字面逐筆讀完,scripts/lumos 與 hooks/claude 的所有取用點都走 `_git_line` 或手寫只去一個換行。
  - 守衛範圍外還剩 `scripts/scenario_probe.py:708`(`--absolute-git-dir` 用 `.strip()`)與 `:741`(三旗標用 `.splitlines()`),以及 `bypass-ask-hook.py:662`(經 `_git_out`)。
  - 這三處筆記都有講理由。我另外核對過:`:741` 讀的是工具自己建的暫存副本,名字不含換行;`:708` 取的結尾固定是 `.git`。三處都沒有行為差,不判 major。
  - shell 掛鉤另開了 Issue,不屬於本守衛。
- **假想寫法漏網:** 見 F1 末段。

## 配對案例三問(repair 與 preserve)

### G1 事件帳外掛(TypeScript)

**可驗與不可驗**
- `claude plugin test mods/claude/lumos-ledger` 在我的 Bash 被護欄擋下(指令含 claude 這個詞)。外掛自己的 TypeScript 測試,包括 S2/S3/S12/S13 和新增案例,我這席沒能跑。
- 我改用 Python 重現同一組 git 輸出做對照。這是模擬 `resolve` 的邏輯,不是真的跑外掛。

**修前與修後的同一案例**(目錄名依序為 `wt` 加一個換行、加兩個換行、加空白、加空白再換行、一般名;用主 checkout 加 worktree 實造):

| 目錄名 | 修前(一次問兩個旗標,trim 再 split) | 修後(分兩次問,各只去一個結尾換行) |
|---|---|---|
| 一個換行 | 根錯 | 根對,共用目錄對 |
| 兩個換行 | 根錯 | 根對 |
| 空白 | 根錯 | 根對 |
| 空白再換行 | 根錯 | 根對 |
| 一般名 | 對 | 對 |

- **靜態核對修後 `resolve`:** 第一次問的 exitCode 非 0 時,「not a git repository」判 skip,其他(含 dubious)判 temp,與修前語意一致。第二次丟例外會進 catch 判 temp。第二次若失敗,git 不印 stdout,空字串落到 `!common` 判 temp。
- **效能面:** 兩次呼叫各自逾時 3 秒,最壞約 6 秒才判 temp。我沒找到會讓它出錯的路徑,不報。
- **修復有效的證據:** Python 端 `t_ledger_mod_git_paths_one_newline` 修後 4 passed。形狀測試的覆蓋洞見 F2。
- **preserve:** S2/S3/S12/S13 無法實跑,未判定。
- **未驗範圍:** TS 型別檢查沒跑。我只讀到 `let c: RunResult` 在 try 內賦值、catch 一律 return,應過得了流程分析。

### G2 結構守衛的來源判定
- **修復有效(修前誤報、修後放行):** 內聯 `_git_line(run([...]).stdout)` 之後讀檔再 `.strip()`,修前 HIT、修後 miss。守衛自己的案例 `-k git_path_strip_guard` 40 passed。
- **新的收窄:** 見 F1。
- **preserve:** `t_git_path_strip_guard_cases` 的點到案例(含條件式綁定、元組、星號、單引號、`walrus`、`-C` 加 `text=True`)都 HIT。對 repo 真檔 0 筆,與上面一致。
- **未驗範圍:** 沒測 `-C` 與 `--path-format=absolute` 的所有排列。已驗的是 `-C` 在前,和 `--path-format=absolute` 在旗標前(`impact-hook` 真檔)。

### 筆記
- `Systems/lumos事件帳` 的 PITFALL 行,跟程式與 Python 形狀測試一致。
- 它寫的防回歸命令是我這席沒能執行的那條。
- 另一篇〈進度〉的矛盾見 F3。

## 其他三處 scripts/lumos 改動(正常與邊界路徑)
- **`_events_root`:** `_lens_git` 是文字模式(`errors="replace"`)。對輸出 `…/.git\n`,新舊結果相同。主 checkout 目錄名以換行結尾時,`parent` 現在可被找到,修前會算錯。
- **`_lint_wt_unready`:** `_lint_wt_git` 回位元組,`_git_line` 收位元組,`os.fsdecode` 後接得上。
- **`_note_reread_git`:** 文字模式。git 目錄名以換行結尾的裸庫現在能走裸庫分支,修前會被判成不存在而退回工作樹。
- **`cmd_spec_freeze`:** `--show-prefix` 結尾固定是 `/`,新舊結果相同。
- **文字模式吃 CR:** 屬另一個根因,已另開 Issue,本席不重報。

## 圖譜固定席逐條

**改檔前推播**
- **牽連:** impact-hook、_hookevent、check-graph-sync、scripts/lumos。
- **判定:** 不影響行為合約。只改取根的去尾寫法,推播條件與輸出格式不變。
- **相容與授權題:** 見下面「角色卡」。

**CI 回流開場提醒**
- **牽連:** ci-status-hook 等四支。
- **判定:** 不影響。`_repo_root` 回傳型別仍是 Path 或 None,失敗仍是 None。

**掛鉤存活事件、graph-sync-coverage**
- **牽連:** _hookevent 取根。
- **判定:** 不影響。`_root_from_cwd` 在 git 失敗時仍回 None,與修前一致,我已實測 `GIT_DIR` 壞掉的情形。

**lumos-cli-lifecycle(INVARIANT:re-inject 只覆蓋 sentinel 之間 body)、lumos-cli-read(INVARIANT:search 預設排除 superseded 但不排除 stale)**
- **判定:** 不影響。diff 沒碰 re-inject 或 search 的任何程式。

**codex-harness、測試假綠形態(INVARIANT:修 bug 的還原翻紅釘必須配前置斷言)**
- **codex-harness:** 不影響。diff 沒碰 Codex 路徑。
- **測試假綠形態:** 新測試各自有 ★前置★ 斷言。
  - 掛鉤測試:先確認 git 印的根是 `h\n` 加一個換行。
  - impact 測試:確認共用目錄以 `b\n` 結尾、worktree 真的建起來。
  - 外掛形狀測試:確認找得到 rev-parse 呼叫。
  - 守衛案例:確認掃描檔案清單含 scripts/lumos 與四支掛鉤。
- 我逐一改回舊寫法,上面各自轉紅。

**「超出上限只列名」的那些節點**
- **判定:** 我只看其中是否牽到被改檔的家,未逐篇展開。
- **理由:** 本案只是路徑去尾寫法,不動合約文字。

**殘留**
- **查證:** 範圍 2263c81cf 到 a3e23eb12 內 `governance/residual-index.json` 沒有變動。`docs/.governance-log.jsonl` 新增 22 列,內容裡找不到 residual 字樣。
- **判定:** 沒有新增的殘留問答,「換編號或改字重問」不成立。

## manifest 判定
- **效能檢核題(事件迴圈、外呼與重試、記憶體與資料量):**
  - 這次改動沒有新增 async 阻塞或外呼迴圈。
  - 外掛從一次 git 變兩次,各自逾時 3 秒,在 F2 之前的 G1 段已評過,不構成問題。
  - 不報。
- **併發類(鎖、交易):** 本案沒有,依派工詞判範圍外。

## 角色卡

**be-api-compat**
- **改了什麼:** 沒有對外欄位或預設值變動。掛鉤的 JSON 輸出與 lumos 指令輸出格式沒動。
- **具體走一遍:** `_root_from_cwd` 在目錄名以換行結尾時,從修前回少一個換行的路徑,變成修後回原路徑。這是修正,不是相容性破壞。舊版呼叫端拿到的是一般目錄時,回傳完全相同,我在「一般目錄」實測確認。
- **不採用的疑點:** 沒有。

**be-authz**
- **沒有新增或改動端點。**
- **最接近授權邊界的點:** impact-hook 的 `_sibling_worktree_root` 判斷「這個檔屬不屬於同一個 repo 的另一個 worktree」,決定要不要把別處的筆記推進對話。
- **具體走一遍:** 兩個裸庫名字只差結尾換行(`b` 和 `b` 加換行)。修前版 `strip()` 把它們當同一個 repo,陌生 repo 的筆記會被推進來;修後版不會。
- **實測:** `-k sibling_worktree_common_dir` 修後 4 passed。把該行改回 `strip()` 則紅 1,證明測試真的在守這條。

## 暫存
- 紅掉的測試只在我自己的 clone 裡(六次掛鉤改壞、六次外掛改壞)。我試著在 `gctl-run-*` 裡搜我的路徑字樣,沒找到屬於我這席的現場,所以沒有可列給編排者的完整路徑。系統暫存目錄裡有別的 `gctl-run-*`,不是我這席的,我沒動。
- 我的臨時目錄已用整行字面指令刪除。刪前 `lsof +D` 沒有程序開著。

全份最高:minor
