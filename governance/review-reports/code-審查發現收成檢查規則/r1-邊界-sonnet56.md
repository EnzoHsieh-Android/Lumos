severity: major

## F1 檔名含空白或引號的 Python 檔,在 `check --diff` 裡整支不見,也不列進「沒檢查」
severity: major
blocking: 是
引句:「for rel, lines in sorted(_diff_added_lines(r.stdout.decode("utf-8", errors="replace")).items()):」
`scripts/lumos:55568`
- 輸入:範圍裡新增 `a b.py` 與 `plain.py`,兩支都是 `return src.startswith(root)`。
- git 對含空白的路徑輸出 `+++ b/a b.py<TAB>`。`_diff_added_lines` 取 `line[6:]`,檔名尾端帶著 TAB。
- `git show HEAD:a b.py<TAB>` 回非 0,走到 `if s.returncode != 0 or ...: continue`,靜默跳過。`skipped` 裡沒有這支。
- 含 `"` 或反斜線的檔名,即使設了 `core.quotePath=false`,git 仍輸出 `+++ "b/q\"z.py"`。這行不符 `+++ b/`,`cur_file` 停在前一支檔,新增行號記到前一支檔上(這一點是讀碼所得),那支檔本身沒被檢查。
- 結果:有命中卻不報。只改了這類檔時,輸出是「三條規則都沒有命中」。
依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <臨時 repo>`
```
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  plain.py:2  fr/path-prefix-startswith  路徑用 startswith 比前綴、…
(a b.py 同樣內容,沒有列出,也沒有列在沒檢查)
$ git diff -U0 ... | grep '^+++' | cat -vet
+++ b/a b.py^I$
+++ b/plain.py$
```

## F2 使用者 git 設了 `diff.noprefix` 時,`--diff` 一支檔都沒看,卻回報沒有命中
severity: major
blocking: 是
引句:「r = _fr_git(repo_root, "-c", "core.quotePath=false", "diff", "-U0", "--no-color", "--no-ext-diff", rng, "--")」
`scripts/lumos:55563`
- 這支指令沒有固定前綴(沒帶 `--src-prefix`、`--dst-prefix`,也沒帶 `-c diff.noprefix=false`)。
- 設了 `diff.noprefix=true` 後,輸出是 `+++ plain.py`。`_diff_added_lines` 只認 `+++ b/`,回空字典。
- 迴圈一次都沒跑,印「三條規則都沒有命中(只看範圍裡改到的行)」,rc 0。
- 這是常見的個人 git 設定。代碼審前置步驟會把這個假的乾淨貼給審查席。
依據: repro: `git -C <臨時 repo> config diff.noprefix true` 後跑同一條 `finding-rules check --diff HEAD~1..HEAD`(前一次不設時報 1 處)
```
三條規則都沒有命中(只看範圍裡改到的行)。
rc=0
```

## F3 命令列接線與 `--sarif` 完全沒有測試:接受與拒絕對調,12 支測試照綠
severity: major
blocking: 是
引句:「return cmd_finding_rules_decide(args.fr_class, accept=args.fr_accept, reject=args.fr_reject, rule=args.fr_rule,」
`scripts/lumos:55673`
- 新測試全部直接呼叫 `cmd_finding_rules_*`,沒有任何一支經過 argparse 與 `_fr_dispatch`。
- 我在副本同時做三個改壞:`_fr_dispatch` 的 `accept` 與 `reject` 對調;`candidates` 寫死 `min_loops=3, show_all=False`;`_fr_write_sarif` 開頭直接 `return`。
- 結果 148 passed、0 failed。
- 實際後果:`decide ... --accept` 會被當成拒絕(反向亦然),決策帳記反;`--min-loops`、`--all` 失效;`--sarif` 不寫檔。
依據: repro: `python3.14 <改壞的副本>/scripts/test_lumos.py -k finding_rules`
```
148 passed, 0 failed
```

## F4 `--sarif .` 或 `--sarif /` 直接噴 traceback,命中結果也沒印出來
severity: minor
blocking: 否
引句:「_write_bytes_atomic(Path(path), (_json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))」
`scripts/lumos:55620`
- `Path(".").with_name(...)` 丟 `ValueError`,呼叫端只接 `OSError`。
- 寫 SARIF 在印結果之前,所以整次檢查沒有任何輸出,rc 非 0。這違反「找到幾條都 rc 0」。
依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check <檔> --sarif . --repo <臨時 repo>`
```
  File ".../pathlib/__init__.py", line 413, in with_name
ValueError: PosixPath('.') has an empty name
```

## F5 `--diff ""` 或什麼都不給時,沒檢查任何檔卻印「沒有命中」
severity: minor
blocking: 否
引句:「elif not _fr_check_paths(repo_root, paths, helpers, hits, skipped) and paths:」
`scripts/lumos:55651`
- `--diff "$RANGE"` 而變數是空的:`if diff:` 為假,改走路徑分支,`paths` 是空的。
- `and paths` 為假,不擋,印「三條規則都沒有命中。」,rc 0。
依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check --diff "" --repo <臨時 repo>`
```
三條規則都沒有命中。
rc=0
```

## F6 真實卷證裡很多標題寫法抽不到,`stats` 與 `candidates` 沒有任何提示
severity: minor
blocking: 否
引句:「_FR_HEAD_RE = re.compile(r"#{2,4}\s*(?:\*\*)?\s*\[?([A-Za-z]{1,3}\d{1,3})\]?(?![A-Za-z0-9])[\s:：.、)\-—]*(.*)$")」
`scripts/lumos:54788`
- 拿本 repo 卷證實測:首行合格的席報告裡,段內帶等級宣告行的段落共 15816 段,只有 11645 段的標題抽得到。
- 代碼審沒抽到的有 1920 段。其中 `## Finding 1` 型 332 段(50 個迴圈),`### 1. …` 型 679 段(68 個迴圈),另有 `### R2S1 …` 型。這些分類裡可能混有非發現的段落。
- 這個編號格式照計劃條文寫,所以不是實作偏離。但迴圈數與條數偏低,輸出沒講漏了多少。
依據: repro: 用 `_FR_HEAD_RE`、`_visible_lines`、`_report_severity_lines` 掃 `governance/review-reports/*/r*.md` 的臨時腳本
```
reports 7037 nofirstline 367 sections with severity 15816 matched 11645
Finding <n> 332 loops 50
number. 679 loops 68
```

## F7 `check` 對大檔又慢又吃記憶體,某些寫法是平方級
severity: minor
blocking: 否
引句:「for n in sx.nodes_in(sc):」
`scripts/lumos:55445`
- 每個指派型 `json.loads`,以及每個 `startswith(名字)`(經 `_fr_assigned_value`),都把整個作用域的節點重掃一遍。
- 模組層 1000、2000、4000 筆時,CPU 時間是 0.62、2.9、11.2 秒。檔案只有 84–115KB,遠低於 20MB 上限。
- 拿這次自己的範圍跑 `--diff`:53 秒,最大常駐記憶體 2.8GB(機器負載約 14)。`scripts/test_lumos.py` 已 16.2MB,超過 20MB 就會整支不檢查。
- S12 的大輸入測試只壓席報告,`check` 只試了兩個很小的字串。
依據: repro: `/usr/bin/time -l python3.14 <副本>/scripts/lumos finding-rules check --diff 359309ad3..25a9945b6 --repo <副本>`
```
       52.90 real        51.01 user         1.56 sys
          2779529216  maximum resident set size
json 4000 84KB 11.19s cpu
startswith 4000 115KB 11.79s cpu
```

## 逐條判定

**manifest 與證據包**
- `pitfalls-builtin` / E006a64da8557(第 54802 行的 `open(`,檔案 handle 有沒有關):誤報。`_fr_read_head` 用 `with open(...)`,錯誤路徑也會關。
- 併發類(鎖、交易):範圍外,視為誤報。
- 秘密掃描在證據包裡是 `not_checked`(off),我沒有另外掃。

**固定席筆記**(判斷依據是讀 diff;我只跑了 `-k finding_rules`,沒跑這些節點綁定的測試)
- `guard-kill`:不影響。diff 沒動 `guard kill` 的結束碼與 JSON 輸出路徑。
- `lumos-cli-read`:不影響。沒動 `search` 的過濾。
- `bound-tests-gate`:不影響。沒動 `code-loop check`。
- `lumos-cli-lifecycle`:不影響。沒動 re-inject 的區塊覆寫。
- `測試假綠形態`:不違反那條合約,它管的是修 bug 的還原翻紅釘。不過 F3 是同類的覆蓋缺口。
- `design-loop`:不影響。沒動處置閘,只改了技能文件。
- `pitfalls-code-loop`、`loop-convergence-recording`:簿記清單多一支 `docs/.finding-rules-log.jsonl`,留痕失效豁免跟著多一支。這支是紀錄檔,不影響合約。
- 其餘只列名的節點沒有逐篇打開。

**殘留那一題**
- 這次沒有新增殘留。`git diff 359309ad3..25a9945b6` 的治理帳新增 21 行,其中 `residual-ask` 是 0 行,`governance/residual-index.json` 不在差異裡。
- 所以沒有可比對的換編號或改字重問,也沒有第二代理要核對。

**其他**
- 實驗都在我那一層臨時目錄做,做完已用指定的字面指令刪掉。repo 裡沒有改任何檔。

最高等級是 major(F1、F2、F3)。
