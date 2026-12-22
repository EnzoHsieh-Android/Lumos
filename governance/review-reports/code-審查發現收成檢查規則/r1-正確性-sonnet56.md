severity: major

## F1 檔名含空白時,`--diff` 整支靜靜漏掉
severity: major
blocking: 是
引句:「for rel, lines in sorted(_diff_added_lines(r.stdout.decode("utf-8", errors="replace")).items()):」
file: `scripts/lumos:55568`
- 輸入:範圍裡新增 `my tool.py` 與 `plain.py`,兩支都有 `return x.startswith(root)`。
- git 在含空白的檔名後面加一個 TAB(`+++ b/my tool.py\t`)。`_diff_added_lines` 取 `line[6:]`,把 TAB 一起留在路徑裡。
- 接著 `git show HEAD:my tool.py\t` 失敗,走到 `s.returncode != 0` 直接 `continue`。這支檔沒有列進 `skipped`。
- 結果:`hits` 只有 `plain.py`,`skipped` 是空的,看起來像全部檢查過。
依據: repro: `lumos finding-rules check --diff HEAD~1..HEAD --repo <臨時 repo> --json`
```
{"hits": [{"rule": "fr/path-prefix-startswith", "file": "plain.py", "line": 2, ...}], "skipped": [], "warnings": []}
```

## F2 使用者設了 `diff.noprefix` 時,`--diff` 永遠回「沒有命中」
severity: major
blocking: 是
引句:「r = _fr_git(repo_root, "-c", "core.quotePath=false", "diff", "-U0", "--no-color", "--no-ext-diff", rng, "--")」
file: `scripts/lumos:55563`
- 輸入:repo 或 `~/.gitconfig` 設 `diff.noprefix=true`,範圍裡有明顯命中的寫法。
- 輸出的檔頭變成 `+++ plain.py`。`_diff_added_lines` 只認 `+++ b/`,回空字典。
- 結果:印「三條規則都沒有命中」,rc 0。代碼審前置步驟會把它當成乾淨。
- 同一支檔別處已有固定做法(`--src-prefix=a/ --dst-prefix=b/`,例如 `_NOTE_REREAD_DIFF_ARGS`),這裡沒帶,也沒帶 `--no-textconv`。
依據: repro: `git config diff.noprefix true` 後跑 `lumos finding-rules check --diff HEAD~1..HEAD`
```
三條規則都沒有命中(只看範圍裡改到的行)。
rc=0
```

## F3 分類正規式沒有詞界,Traceback 被算成併發競態、csharp 被算成留痕綁定
severity: major
blocking: 是
引句:「("lock-race", "併發競態", r"鎖|併發|競態|race|TOCTOU|同時(跑|寫|執行)|並行寫", False, "架構/型別", "", "concurrency"),」
file: `scripts/lumos:54755`
- `race` 配合 `re.I` 會中 `Traceback`、`Trace`。真實卷證裡 lock-race 共 211 條,其中 40 條只靠這種子字串命中。
- `sha` 會中 `csharp`、`shape`、`shallow`、`share`。ledger-binding 共 393 條,約 37 條是這樣進來的。
- `UTC` 會中 `outcome`,算進 time-tz;`ANSI` 會中 `transient`,算進 control-char;`BOM` 會中 `bomb`。
- time-tz、control-char、crlf-bom 是「可機械」類。這些假命中會墊高它們的迴圈數,讓不該列的類別過候選門檻。
- `stats` 的類別條數與迴圈數因此是錯的。
- S15 只驗每類一個會中、一個「錯字」不中,抓不到這種。
依據: repro: 對下列標題呼叫 `_fr_classify`
```
讀到空檔噴 Traceback ['crash-uncaught', 'lock-race']
shallow clone 失敗 ['ledger-binding', 'git-range']
outcome 帳漏列 ['time-tz']
transient 錯誤重試 ['control-char']
shape 檢查漏掉 ['ledger-binding']
```

## F4 「不同迴圈數」門檻改成「條數」,測試照綠
severity: major
blocking: 是
引句:「if not mech or not r or r["loops"] < min_loops:」
file: `scripts/lumos:55098`
- 驗收條款 S3 要的是「出現在至少 N 個不同代碼審迴圈」。
- 把 `r["loops"]` 改成 `r["findings"]`,12 支 `t_finding_rules_*` 全綠。
- 原因:`_fr_spread` 每個迴圈只放一條發現,迴圈數永遠等於條數。
- 改壞後,單一迴圈裡挑了 3 次的類別就會被列成候選。
- 缺的案例:一個代碼審迴圈放 3 條以上同類發現,預期不列。
依據: repro: 在副本做上述一行替換後跑 `python3.14 scripts/test_lumos.py -k t_finding_rules`
```
148 passed, 0 failed
```

## F5 `--diff ""` 或什麼都不給,印「沒有命中」而且 rc 0
severity: minor
blocking: 否
引句:「elif not _fr_check_paths(repo_root, paths, helpers, hits, skipped) and paths:」
file: `scripts/lumos:55651`
- 輸入:`check --diff "$RANGE"` 而 `RANGE` 是空的,或 `check` 不帶任何引數。
- `if diff:` 為假,走路徑分支;`paths` 是空的,所以不擋。
- 結果:一支檔都沒讀,卻印「三條規則都沒有命中。」
- 同一段還有一點:同時給路徑和 `--diff` 時,路徑被默默丟掉。
依據: repro: `lumos finding-rules check --diff ""`
```
三條規則都沒有命中。
rc=0
```

## F6 前綴變數分兩步補分隔符時誤報
severity: minor
blocking: 否
引句:「if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name.id for t in n.targets):」
file: `scripts/lumos:55379`
- `_fr_assigned_value` 只看第一個 `ast.Assign`。
- 三種已經補了分隔符的寫法都被報:
  - `pre = str(root)` 後接 `pre = pre + os.sep`。
  - `pre = str(root)` 後接 `pre += os.sep`。
  - `pre: str = str(root) + os.sep`。
- 反向也成立:第一次指派有分隔符、之後改成沒有的,會漏報(這一點是讀碼推得,沒有另外跑)。
依據: repro: 三個函式各寫一種,跑 `lumos finding-rules check aug.py`
```
aug.py:6  fr/path-prefix-startswith
aug.py:10 fr/path-prefix-startswith
aug.py:15 fr/path-prefix-startswith
```

## 逐條判定

**pitfalls manifest 與證據包**
- E006a64da8557(資源,`open(`):誤報。它在 `_fr_read_head`,用 `with open(...)`,`OSError` 回 `None`。
- 併發類題目:本次判範圍外。決策帳追加走既有的 `_jsonl_append_line_verified`,截斷的尾列會先補換行。

**固定席節點**
- guard-kill:不影響。diff 沒碰 guard kill 的結束碼與 JSON 輸出路徑。
- lumos-cli-read:不影響。沒改 `search` 的過濾。
- bound-tests-gate:不影響。`code-loop check` 跑綁定測試的路徑沒改。
- lumos-cli-lifecycle:不影響。沒改 re-inject 的 sentinel 處理。
- 測試假綠形態:合約本身不受影響。但本次測試有 F4 這個照綠缺口。
- design-loop:不影響。處置閘第五步沒改,config 只多了 `finding_rules` 段。
- pitfalls-code-loop、loop-convergence-recording 與只列名的節點:簿記清單多一個決策帳檔名、共變排除多一項,沒看到破壞宣稱行為的地方。其餘是新增子指令。只列名的節點我沒有逐篇打開。

**殘留問答**
- 這個範圍的 `governance/residual-index.json` 沒有變動。
- `docs/.governance-log.jsonl` 新增的行裡,我看到的是 spec-gate、design-loop、anchor 類,搜 diff 沒有 `residual-ask`。所以沒有「換編號重問」或「換代理」要核對的對象。

**其他查過的事**
- 效能:我量到 `check` 掃整支 `scripts/lumos` 約 22 到 34 秒(機器有負載,含 profile 開銷),多半花在 `ast.parse`。計劃寫約 14 秒,回頭條件的門檻是 30 秒。不列發現。
- 同一次量測,整支 `scripts/lumos` 有 72 個命中,讀的人要自己濾。
- 抽取覆蓋:卷證裡很多報告用 `## Findings`、`## 發現` 等非「編號標題」格式,抽不出來。這符合計劃寫的切法,不列發現。但 `stats` 的輸出沒有講漏了多少。
- 實驗都在我自己的臨時目錄做,做完已刪。repo 裡的檔沒有改。

最高等級是 major。
