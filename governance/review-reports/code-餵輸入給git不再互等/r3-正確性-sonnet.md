severity: minor

審查範圍是修前 `b2f913cd` 到修後 `533c2ce9`。修補只動了 `_hookshared.py`、`test_git_fed_input.py`、三篇筆記和帳本類檔案,沒有改 `scripts/lumos`。沒有發現 blocker 或 major。

## 發現

### F1:守衛放寬後,會把條件式裡的 `or` 誤判成「讀不到當成空的」
severity: minor
依據: repro: `python3.14 -B -c`(從 `git show <版本>:scripts/lumos_tests/test_git_fed_input.py` 取出 `_gfi_bad_spots`,分別餵同一段字串;輸出是命中筆數)
```
cond old 0 new 1      # b = _nodehome_cat_blobs(r, s); if b or extra: pass
fallback old 0 new 1  # b = _nodehome_cat_blobs(r, s); x = b or slow_read()
```
引句：「if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or) and not (isinstance(n.values[-1], ast.BinOp) and isinstance(n.values[-1].op, ast.Mult)):」

- **位置**:`scripts/lumos_tests/test_git_fed_input.py`,`_gfi_bad_spots`。
- **失敗場景**:有人寫「讀不到就改用逐支讀」,或在讀完後寫 `if b or extra:`,測試會紅,訊息卻說把讀不到當成空的。這時只能改寫法或把它加進准許名單。
- **目前影響**:沒有。掃描名單裡 14 支檔,新舊守衛的命中結果完全相同。
- **歸因**:有證據的修復回歸(修前 0 筆、修後 1 筆)。

### F2:直接寫 `(b := 讀取) or []` 這一支沒有測試守
severity: minor
依據: repro: 同 F1 的指令,另把 `ast.IfExp, ast.NamedExpr)` 換成 `ast.IfExp)` 當改壞版
```
inline old 0 new 1 mutant 0            # x = (b := _nodehome_cat_blobs(r, s)) or []
walrus_test_case old 0 new 1 mutant 1  # if (b := ...): x = b or []
```
引句：「if isinstance(one, (ast.Call, ast.IfExp, ast.NamedExpr)) and "_nodehome_cat_" in ast.unparse(one)」

- **失敗場景**:把這個 `ast.NamedExpr` 拿掉,守衛就認不出直接寫法。測試裡唯一的 `:=` 案例走的是「先收變數」那條路,所以照綠。
- **定級理由**:這是原始碼掃描的一個少見寫法分支,不是程序清理、唯讀、權限那類守衛,所以列 minor。
- **歸因**:未判定。這是修補新增的分支,修前沒有這個行為可比。

### F3:`run_fed` 說明裡省下的啟動時間講大了
severity: minor
依據: file: `scripts/hooks/claude/check-graph-sync.py:35`
引句：「兩個模組用到才載入:放檔頭會讓每一支鉤子每次啟動都多花十幾毫秒,多數時候根本不餵輸入。」

- **問題**:匯入 `_hookshared` 的鉤子有 `check-graph-sync`、`deploy-verify`、`stop-lint`、`memory-sweep`、`impact-hook`。它們本來就在檔頭 `import subprocess`,`impact-hook` 連 `tempfile` 也是。
- **實際省下**:最多只有 `tempfile` 那一份。本機量 `import time: 499 | 7500 | tempfile`,約 7 毫秒,不是「十幾毫秒」,也不是「每一支鉤子」。
- **影響**:行為不受影響,只是日後有人會照這句話做取捨。
- **歸因**:有證據的修復回歸(這句是修補新增的,修前不存在)。

### F4:筆記「認不出的」只列了一種寫法
severity: minor
依據: repro: 同 F1 的指令
```
cross old 0 new 0   # def g(): return _nodehome_cat_blobs(r, s)  /  def f(): return g() or []
```
引句：『★認不出的★:先判斷再給空的(例如「是空的就設成空清單」)』

- **位置**:`docs/lumos-toolchain-knowledge/Issues/餵輸入給git時兩邊互等卡死逾時失效.md`。
- **問題**:跨函式回傳後再 `or []`,以及 `a, b = 讀取, 1` 這種解包,守衛也認不出。讀筆記的人會以為只有「先判斷」那一類要靠自己的測試守。
- **歸因**:未判定。守衛的這些漏抓修前就有,這句描述則是修補新增的。

## 上一輪改動的三問

**① 修復效果有沒有行為證據**
- **repair 1(守衛補認寫法)**:有。`list()`、型別註記、`:=` 三種,修前命中 0、修後命中 1。`[None] * len(s)` 兩版都是 0。原本抓得到的寫法沒有變少(14 支掃描檔命中相同;從條件看也是放寬,不是收窄)。`t_git_fed_input_one_entry` 19 passed。
- **repair 2(改成用到才載入)**:有。全 `scripts/` 搜不到經由 `_hookshared` 取 `subprocess` 或 `tempfile` 的寫法。
- **repair 3(三篇筆記)**:
  - 「收工點名與改檔提醒在用 `run_fed`」與 `check-graph-sync.py`、`impact-hook.py` 相符。
  - 「守衛另外認……`list()` 都認得」與上面的實測相符,例外見 F4。
  - `筆記內容閘` 拿掉「記進帳」後,剩下的句子沒有講錯。
  - `Issues` 那篇拿掉的那條,我只確認刪掉沒有造成錯誤陳述,沒有追查刪除原因。

**② 正常、錯誤與相鄰路徑**
- 把修前、修後兩版 `_hookshared.py` 各載入,跑 8 個案例,結果全部相同。案例包括:文字、位元組、空輸入、逾時(`TimeoutExpired`)、指令不存在(`FileNotFoundError`)、編不出的字(`UnicodeEncodeError`)、`surrogateescape`、300 萬字元。
- 以下測試都通過:

| 測試 | 結果 |
|---|---|
| `t_git_fed_input_same_result` | 12 passed |
| `t_git_fed_input_timeout_works` | 5 passed |
| `t_git_fed_input_hook_without_shared_module` | 2 passed |
| `t_git_fed_input_unread_is_said` | 11 passed |
| `t_hookshared_move_keeps_graph_sync` | 26 passed |

- **未驗**:磁碟滿、執行中被中斷或 kill(這次沒改到那段程式)、整套測試。

**③ 新發現在兩版的結果**:見各條的歸因。

## 證據包、工具命中、固定席
- **證據包**:派工訊息裡沒附上,我讀了 `r3-evidence.json`。
  - 誤報: Efd5da2dd1c6e 理由:修補差異沒有任何 `async` 程式或輪詢。
  - 誤報: E876b46d7022a 理由:修補沒有新增外呼,`run_fed` 照舊透傳 `timeout`,逾時行為兩版相同。
  - 秘密掃描標為 partial(有 1 支檔太大或讀不到),那一支我沒有另外查。
- **lint 三筆**:`test_git_entry_env.py:460` 與 `test_git_fed_input.py:170` 不在這次修補裡。`_gfi_bad_spots` 複雜度超標是風格問題,擋不擋由新增告警閘判。
- **架構對齊的 `suite_split.py` 那題**:與這次修補無關。
- **固定席**:
  - `guard-kill`、`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle` 的合約都落在 `scripts/lumos` 的行為上,這次修補沒改它,判不影響。
  - `測試假綠形態`:新增的守衛案例各自斷言命中結果,缺口只有 F2 那一支。
  - 其餘列名節點牽連的是主程式,同樣不受這次修補影響。

本席臨時目錄已刪除,repo 內沒有改任何檔。

最高嚴重度:minor
